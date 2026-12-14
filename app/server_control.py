"""Explicit, graceful restart of the current runtime; no updates or model calls."""
from contextlib import closing
from uuid import uuid4

from app.store import StoreError
from app.updates import json_job_active


class ServerControl:
    def __init__(self, repository, updates):
        self.repository, self.updates = repository, updates
        self.instance_id = str(uuid4())
        self.command_id = None
        self.shutdown = None

    @property
    def restarting(self):
        return self.command_id is not None

    def status(self, inference_busy=False):
        with closing(self.repository.connect()) as db:
            active = any(json_job_active(row[0]) for table in ('jobs', 'assistance_jobs')
                         for row in db.execute('SELECT data FROM ' + table))
        busy = bool(active or inference_busy or self.updates.checking or
                    self.updates.installing or self.updates.startup_pending or self.updates.trial)
        return dict(instance_id=self.instance_id, restarting=self.restarting,
                    available=bool(self.shutdown and not self.updates.trial), busy=busy)

    def request(self, command, inference_busy=False):
        # Called under the API mutation barrier and updates/connection locks.
        if str(command.instance_id) != self.instance_id:
            raise StoreError('restart_changed', 'Il Compiler è già stato riavviato. Ricarica la pagina.', 409)
        if self.restarting:
            if self.command_id != str(command.command_id):
                raise StoreError('restart_busy', 'Riavvio già in corso. Attendi il collegamento.', 409)
            return self.status(inference_busy), False
        state = self.status(inference_busy)
        if not state['available']:
            raise StoreError('restart_unavailable', 'Riavvio non disponibile con questo avvio. Usa Avvia, start.py o scripts.serve.', 409)
        if state['busy']:
            raise StoreError('restart_busy', 'Attendi la fine di compilazioni, analisi, verifiche e aggiornamenti prima di riavviare.', 409)
        self.command_id = str(command.command_id)
        return self.status(inference_busy), True
