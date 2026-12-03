"""Local supervisor and recoverable update transaction (Python standard library)."""
import json
import os
import secrets
import signal
import threading
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from app.workspace_lock import workspace_lock, WorkspaceInUse

UPDATE_EXIT = 75


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    try:
        with temporary.open('x', encoding='utf-8') as file:
            if os.name != 'nt':
                os.chmod(temporary, 0o600)
            json.dump(value, file, ensure_ascii=False)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
        if os.name != 'nt':
            fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    finally:
        temporary.unlink(missing_ok=True)


def durable_rename(source, destination):
    source, destination = Path(source), Path(destination)
    source.rename(destination)
    if os.name != 'nt':
        for parent in {source.parent, destination.parent}:
            fd = os.open(parent, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)


def read_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    if path.is_symlink() or path.stat().st_size > 1024 * 1024:
        raise ValueError('Stato dell’aggiornamento non valido.')
    return json.loads(path.read_text(encoding='utf-8'))


class Installation:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.directory = self.root / '.updates'
        self.state_path = self.directory / 'state.json'
        self.pointer_path = self.directory / 'current.json'
        if self.directory.is_symlink():
            raise ValueError('La cartella degli aggiornamenti non può essere un collegamento.')

    def initialize(self):
        self.directory.mkdir(mode=0o700, exist_ok=True)

    def code_path(self, relative):
        if relative == '.':
            return self.root
        parts = Path(relative).parts
        if len(parts) != 3 or parts[:2] != ('.updates', 'releases') or not all(c in '0123456789abcdef-' for c in parts[2]):
            raise ValueError('Percorso della versione installata non valido.')
        path = self.root / relative
        if any(p.is_symlink() for p in (path, path.parent)) or not path.is_dir():
            raise ValueError('Versione installata non disponibile.')
        return path

    def current(self):
        pointer = read_json(self.pointer_path, {'path': '.'})
        return self.code_path(pointer['path'])

    def state(self):
        return read_json(self.state_path, {})

    def write(self, **fields):
        state = self.state()
        state.update(fields)
        atomic_json(self.state_path, state)
        return state

    def select(self, path):
        relative = str(Path(path).resolve().relative_to(self.root))
        self.code_path(relative)
        atomic_json(self.pointer_path, {'path': relative})

    def recover(self, data):
        """Never reopen the previous code on data changed by an unaccepted update."""
        state = self.state()
        if state.get('phase') in {'preparing', 'restart'}:
            self.write(phase='failed', message='update_interrupted')
            return
        if state.get('phase') not in {'backup', 'trial', 'switching', 'starting'}:
            return
        data = Path(data).resolve()
        if state.get('data') != str(data):
            raise ValueError('Riprendi l’aggiornamento con lo stesso archivio dati.')
        tx = state['transaction']
        if not isinstance(tx, str) or len(tx) != 32 or any(c not in '0123456789abcdef' for c in tx):
            raise ValueError('Identificatore di recupero non valido.')
        previous = data.with_name(data.name + '.minimax-previous-' + tx)
        if previous.exists():
            if previous.is_symlink() or data.is_symlink():
                raise ValueError('Percorso dei dati di recupero non valido.')
            if data.exists():
                with workspace_lock(data):
                    pass
                failed = data.with_name(data.name + '.minimax-failed-' + tx)
                if failed.exists():
                    raise ValueError('Dati della prova già conservati: recupero da verificare.')
                durable_rename(data, failed)
            durable_rename(previous, data)
        self.select(self.code_path(state['previous_code']))
        self.write(phase='failed', message='update_recovered')


def control(port, token, action='readiness'):
    request = urllib.request.Request(f'http://127.0.0.1:{port}/api/updates/{action}',
        data=b'{}' if action == 'accept-startup' else None, headers={'X-H3-Startup': token, 'Content-Type': 'application/json'})
    # Ignore proxy environment variables for the private loopback handshake.
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=1) as response:
        return json.load(response)


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


def ready(process, port, token, expected, timeout=45):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise ValueError('La nuova versione non si è avviata.')
        try:
            status = control(port, token)
            if status.get('token') == token and status.get('version') == expected and status.get('schema') == 8:
                return status
        except (OSError, ValueError, urllib.error.URLError):
            pass
        time.sleep(.15)
    raise ValueError('Il controllo di avvio non è riuscito entro il tempo previsto.')


class Supervisor:
    def __init__(self, installation, data, port, setup, *, host='127.0.0.1', allowed_hosts=(),
                 spawn=None, readiness=ready, accept=control):
        self.installation, self.data, self.port, self.setup = installation, Path(data).resolve(), port, setup
        self.host, self.allowed_hosts = host, tuple(allowed_hosts)
        self.spawn_override, self.readiness, self.accept = spawn, readiness, accept

    def spawn(self, code, data, port, *, trial=False):
        token = secrets.token_urlsafe(32)
        if self.spawn_override:
            return self.spawn_override(code, data, port, token, trial), token
        python = self.setup(code)
        env = dict(os.environ, MINIMAX_UPDATE_ROOT=str(self.installation.root), MINIMAX_STARTUP_TOKEN=token,
                   MINIMAX_STARTUP_PENDING='1', MINIMAX_TRIAL='1' if trial else '0')
        command = [str(python), '-X', 'utf8', '-m', 'scripts.guided_server', '--port', str(port),
                   '--data-dir', str(data), '--no-browser', '--host', '127.0.0.1' if trial else self.host]
        if not trial:
            for name in self.allowed_hosts:
                command += ['--allowed-host', name]
        return subprocess.Popen(command, cwd=code, env=env), token

    def start(self, code, data=None, port=None, *, trial=False):
        data, port = self.data if data is None else data, self.port if port is None else port
        process, token = self.spawn(code, data, port, trial=trial)
        try:
            self.readiness(process, port, token, (code / 'VERSION').read_text().strip())
            return process, token
        except BaseException:
            stop(process)
            raise

    def apply(self):
        """Caller has stopped the server and holds the installation lock."""
        from scripts.backup_workspace import create, restore, verify, database_report
        state = self.installation.state()
        previous_code = self.installation.code_path(state['previous_code'])
        candidate = self.installation.code_path(state['candidate_code'])
        tx = state['transaction']
        data = self.data
        previous_data = data.with_name(data.name + '.minimax-previous-' + tx)
        trial_root = data.with_name(data.name + '.minimax-trial-' + tx)
        backup = self.installation.root.parent / (self.installation.root.name + '-backups') / tx
        child = None
        try:
            # Refuse symlinks, active jobs and inadequate free space before copying or renaming data.
            if data.is_symlink() or previous_data.exists() or trial_root.exists():
                raise ValueError('Percorso dati non disponibile per l’aggiornamento.')
            with workspace_lock(data):
                pass
            size = sum(p.stat().st_size for p in data.rglob('*') if p.is_file())
            if data == previous_code / 'data' and (previous_code / 'models').exists():
                size += sum(p.stat().st_size for p in (previous_code / 'models').rglob('*') if p.is_file())
            if min(shutil.disk_usage(data.parent).free, shutil.disk_usage(self.installation.root.parent).free) < size * 2 + 64 * 1024 * 1024:
                raise ValueError('Spazio insufficiente per copia e recupero dei dati.')
            self.installation.write(phase='backup')
            create(previous_code, backup, data_dir=data)
            verify(backup)
            restore(backup, trial_root)
            self.installation.write(phase='trial', backup=str(backup))
            with socket.socket() as listener:
                listener.bind(('127.0.0.1', 0))
                trial_port = listener.getsockname()[1]
            child, token = self.start(candidate, trial_root / 'data', trial_port, trial=True)
            stop(child)
            child = None
            # The real archive stays untouched until the candidate passed isolated startup.
            self.installation.write(phase='switching')
            durable_rename(data, previous_data)
            durable_rename(trial_root / 'data', data)
            self.installation.write(phase='starting')
            child, token = self.start(candidate)
            # Durable commit precedes admission of user writes. Never roll back after this point.
            self.installation.select(candidate)
            self.installation.write(phase='complete', message='update_complete', installed_version=state['target_version'])
            for attempt in range(5):
                try:
                    self.accept(self.port, token, 'accept-startup')
                    return child
                except (OSError, ValueError, urllib.error.URLError):
                    time.sleep(.2)
            # Current code/data are already committed; keep them, never restore an old snapshot.
            raise RuntimeError('Versione installata. Chiudi e riapri Avvia per completare l’avvio.')
        except BaseException as error:
            if child:
                stop(child)
            if self.installation.state().get('phase') == 'complete':
                raise
            self.installation.recover(data)
            self.installation.write(phase='failed', message='update_failed')
            if isinstance(error, (KeyboardInterrupt, SystemExit)):
                raise
            # Data are the original pre-update archive, with the old code selected.
            child, token = self.start(previous_code)
            self.accept(self.port, token, 'accept-startup')
            return child

    def run(self, *, open_browser=True):
        # Terminal/service shutdown must close our child before releasing installation ownership.
        previous = {}
        if threading.current_thread() is threading.main_thread():
            def interrupt(signum, frame):
                raise KeyboardInterrupt()
            for name in ('SIGTERM', 'SIGHUP'):
                if hasattr(signal, name):
                    value = getattr(signal, name)
                    previous[value] = signal.signal(value, interrupt)
        try:
            return self._run(open_browser=open_browser)
        finally:
            for value, handler in previous.items():
                signal.signal(value, handler)

    def _run(self, *, open_browser=True):
        import webbrowser
        self.installation.initialize()
        with workspace_lock(self.installation.directory):
            self.installation.recover(self.data)
            code = self.installation.current()
            child, token = self.start(code)
            try:
                self.accept(self.port, token, 'accept-startup')
            except BaseException:
                stop(child)
                raise
            print(f'Pronto: http://127.0.0.1:{self.port}/\nLascia aperta questa finestra. Per fermare premi Ctrl+C.', flush=True)
            if open_browser:
                webbrowser.open(f'http://127.0.0.1:{self.port}/')
            try:
                while True:
                    try:
                        result = child.wait()
                    except KeyboardInterrupt:
                        stop(child)
                        return 0
                    if result != UPDATE_EXIT or self.installation.state().get('phase') != 'restart':
                        return result
                    child = self.apply()
            finally:
                stop(child)
