"""Explicit update commands; never touch cut data, invoke models or run on polling."""
import shutil
import threading
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from app.store import StoreError
from app.update_packages import GithubReleases, UpdateError, extract_package, target_platform
from scripts.update_runtime import Installation, atomic_json

MESSAGES = {
    'idle': 'Premi Cerca aggiornamenti per controllare le release stabili.',
    'update_available': 'È disponibile una nuova versione. Puoi leggere le novità prima di aggiornare.',
    'up_to_date': 'Stai usando la versione più recente disponibile per questo canale.',
    'checking': 'Ricerca degli aggiornamenti in corso…',
    'downloading': 'Scaricamento e verifica del pacchetto…',
    'dependencies': 'Preparazione della nuova versione. Il Compiler attuale è conservato.',
    'restart': 'Backup, verifica su copia dei dati e riavvio in corso. Lascia aperta questa pagina.',
    'update_complete': 'Aggiornamento completato. Progetti e impostazioni sono stati conservati.',
    'update_failed': 'Aggiornamento non completato. La versione e i dati precedenti sono stati riaperti.',
    'update_recovered': 'Aggiornamento interrotto: ripristinati la versione e i dati precedenti.',
    'update_interrupted': 'Preparazione interrotta. La versione attuale è conservata; puoi riprovare.',
}
ACTIVE = {'preparing', 'restart', 'backup', 'trial', 'switching', 'starting'}


class Updates:
    def __init__(self, root, repository, *, install_root=None, token=None, pending=False, trial=False, source=None, setup=None):
        self.root, self.repository = Path(root), repository
        self.current_version = (self.root / 'VERSION').read_text().strip()
        self.installation = Installation(install_root or root)
        self.managed = bool(install_root and token and not (self.installation.root / '.git').exists())
        self.token, self.startup_pending, self.trial = token, pending, trial
        self.source = source or GithubReleases()
        self.setup_override = setup
        self.shutdown = None
        self.lock = threading.RLock()
        self.offer = None
        self.checking = False
        self.thread = None
        self.notice, self.error = 'idle', ''

    def state(self):
        try:
            return self.installation.state() if self.managed else {}
        except (ValueError, OSError):
            return {'phase': 'failed', 'message': 'update_interrupted'}

    @property
    def installing(self):
        return self.managed and self.state().get('phase') in ACTIVE

    def status(self, local=True):
        state = self.state()
        phase = state.get('phase', 'idle')
        message = state.get('message') if phase in ACTIVE | {'complete', 'failed'} and self.notice == 'idle' else self.notice
        if phase in ACTIVE:
            message = state.get('message')
        if self.checking:
            message = 'checking'
        message = message or 'idle'
        return {'current_version': self.current_version, 'phase': phase,
                'managed': self.managed, 'local': local,
                'can_install': bool(local and self.managed and self.shutdown and not self.trial and not self.startup_pending),
                'busy': self.installing or self.startup_pending or self.checking,
                'message': MESSAGES.get(message, MESSAGES['idle']), 'error': self.error,
                'offer': {k: v for k, v in self.offer.items() if k in {'version', 'notes', 'offer_id'}} if self.offer else None}

    def check(self):
        with self.lock:
            if self.checking or self.installing or self.startup_pending:
                raise StoreError('update_busy', 'Attendi il completamento dell’operazione in corso.', 409)
            self.checking, self.offer, self.error = True, None, ''
        try:
            offer = self.source.discover(self.current_version, target_platform())
            with self.lock:
                if offer:
                    self.offer = dict(offer, offer_id=str(uuid4()))
                self.notice = 'update_available' if offer else 'up_to_date'
        except (UpdateError, OSError, ValueError) as error:
            with self.lock:
                self.error = str(error) if isinstance(error, UpdateError) else 'Ricerca aggiornamenti non riuscita. Riprova.'
                self.notice = 'idle'
        finally:
            with self.lock:
                self.checking = False
        return self.status()

    def install(self, command, inference_busy=False):
        with self.lock:
            previous = self.state()
            if previous.get('command_id') == str(command.command_id):
                if previous.get('offer_id') != str(command.offer_id) or previous.get('target_version') != command.version:
                    raise StoreError('command_conflict', 'Il comando di aggiornamento è già stato usato per un’altra richiesta.', 409)
                return self.status()
            if not self.managed or not self.shutdown or self.trial:
                raise StoreError('update_unmanaged', 'Per aggiornare automaticamente avvia il pacchetto con Avvia o start.py. I sorgenti di sviluppo restano separati.', 409)
            if self.installing or self.startup_pending or self.checking:
                raise StoreError('update_busy', 'Attendi il completamento dell’operazione in corso.', 409)
            if not self.offer or self.offer['offer_id'] != str(command.offer_id) or self.offer['version'] != command.version:
                raise StoreError('update_offer_changed', 'Cerca di nuovo gli aggiornamenti prima di installare.', 409)
            with closing(self.repository.connect()) as db:
                active = any(json_job_active(row[0]) for table in ('jobs', 'assistance_jobs') for row in db.execute('SELECT data FROM '+table))
                schema = db.execute("SELECT value FROM settings WHERE key='schema_version'").fetchone()
            if active or inference_busy:
                raise StoreError('update_jobs_active', 'Attendi la fine di compilazioni, analisi e verifiche prima di aggiornare.', 409)
            if schema is None or str(schema[0]) != '8':
                raise StoreError('update_schema', 'Archivio non compatibile con questa procedura di aggiornamento.', 409)
            self.installation.initialize()
            tx = uuid4().hex
            stage_relative = '.updates/releases/' + tx
            # Complete journal is durable before download/dependency work begins.
            atomic_json(self.installation.state_path, {'phase': 'preparing', 'message': 'downloading', 'transaction': tx,
                'command_id': str(command.command_id), 'offer_id': str(command.offer_id),
                'target_version': command.version, 'previous_code': str(self.root.resolve().relative_to(self.installation.root)),
                'candidate_code': stage_relative, 'data': str(self.repository.directory.resolve())})
            self.error = ''
            self.thread = threading.Thread(target=self._prepare, args=(dict(self.offer), tx), daemon=True, name='h3-update-prepare')
            self.thread.start()
            return self.status()

    def _prepare(self, offer, tx):
        try:
            archive = self.installation.directory / ('download-' + tx + '.zip')
            if shutil.disk_usage(self.installation.root).free < offer['bytes'] * 5 + 256 * 1024 * 1024:
                raise UpdateError('Spazio insufficiente per preparare l’aggiornamento.')
            self.source.read(offer['url'], offer['bytes'], destination=archive)
            stage = self.installation.root / '.updates/releases' / tx
            extract_package(archive, stage, offer)
            self.installation.write(message='dependencies')
            if self.setup_override:
                self.setup_override(stage)
            else:
                from scripts.launcher import setup
                import importlib.util
                preserve_asr = all(importlib.util.find_spec(name) is not None for name in ('mlx_whisper', 'scipy'))
                setup(stage, preserve_asr=preserve_asr)
            self.installation.write(phase='restart', message='restart')
            self.shutdown()
        except Exception as error:
            with self.lock:
                self.error = str(error) if isinstance(error, UpdateError) else 'Preparazione non riuscita. La versione attuale è conservata; controlla Internet e lo spazio disponibile.'
                self.installation.write(phase='failed', message='update_interrupted')


def json_job_active(content):
    import json
    return json.loads(content).get('status') in {'queued', 'running'}
