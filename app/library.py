"""Cestino della libreria: visibilità distinta dagli usi conservati nei cut."""
import json
import unicodedata
from contextlib import closing

from app.store import StoreError


def reference_name_key(name):
    """Compare labels without changing their saved spelling or identity."""
    return ' '.join(unicodedata.normalize('NFKC', name).casefold().split()) if isinstance(name, str) else ''


def require_reference_name(kind, name):
    if not reference_name_key(name):
        message = 'Scegli un nome per l’immagine.' if kind == 'picture' else 'Scegli un nome per il Subject.'
        raise StoreError('reference_name_required', message, 422)


def duplicate_reference_name(kind, name):
    label = 'un’immagine' if kind == 'picture' else 'un Subject'
    reuse = 'Riusala' if kind == 'picture' else 'Riusalo'
    raise StoreError('reference_name_duplicate',
                     f'Esiste già {label} con il nome «{name}» nella libreria del progetto. '
                     f'{reuse} dalla libreria oppure scegli un nome diverso. Anche il cestino riserva i nomi.', 422)


class LibraryOperations:
    def check_library_name(self, project_id, kind, name):
        with closing(self.connect()) as db:
            self._entity(db, 'projects', project_id)
            require_reference_name(kind, name)
            table = 'project_references' if kind == 'picture' else 'project_units'
            for row in db.execute(f'SELECT data FROM {table} WHERE project_id=?', (str(project_id),)):
                if reference_name_key(json.loads(row['data']).get('name')) == reference_name_key(name):
                    duplicate_reference_name(kind, name)
        return {'available': True}

    def _validate_catalogue_names(self, db, state):
        # Validate the final batch before any catalogue writes. This permits
        # atomic name swaps, checks every scene and serializes concurrent writers.
        # Existing invalid/duplicate labels are readable and reusable by UUID;
        # only a new identity or a changed label must satisfy the new rules.
        for kind, key, table in [('picture', 'pictures', 'project_references'),
                                 ('unit', 'active_units', 'project_units')]:
            names = {row['id']: json.loads(row['data']).get('name') for row in db.execute(
                f'SELECT id,data FROM {table} WHERE project_id=?', (state['project_id'],))}
            changed = []
            for index, item in enumerate(state['draft_input'].get(key, [])):
                row = self._scene_unit(db, state['scene_id'], item['subject']) if kind == 'unit' else None
                identity = (row['id'] if row else ('new', index)) if kind == 'unit' else item['id']
                name = item.get('name')
                exists = identity in names
                before = names.get(identity)
                if not exists or name != before:
                    require_reference_name(kind, name)
                    if not exists or reference_name_key(name) != reference_name_key(before):
                        changed.append((identity, name))
                names[identity] = name
            for identity, name in changed:
                if any(other != identity and reference_name_key(value) == reference_name_key(name)
                       for other, value in names.items()):
                    duplicate_reference_name(kind, name)

    def _library_trashed(self, db, project_id):
        return {(row['kind'], row['reference_id']) for row in db.execute(
            'SELECT kind,reference_id FROM library_trash WHERE project_id=?', (str(project_id),))}

    def _check_library_reuse(self, db, project_id, kind, reference_id):
        if (kind, str(reference_id)) in self._library_trashed(db, project_id):
            label = 'Il Subject' if kind == 'unit' else 'L’immagine'
            raise StoreError('library_trashed', label + ' è nel cestino della libreria. Ripristina il riferimento prima del riuso.', 409)

    def trash_library(self, project_id, kind, reference_id, command):
        def action(db):
            from app.repository import now
            project = self._entity(db, 'projects', project_id, command.expected_revision)
            table = {'picture': 'project_references', 'unit': 'project_units'}[kind]
            row = db.execute(f'SELECT * FROM {table} WHERE id=? AND project_id=?',
                             (str(reference_id), str(project_id))).fetchone()
            if row is None:
                raise StoreError('not_found', 'Riferimento non trovato nella libreria del progetto.', 404)
            if row['revision'] != command.expected_reference_revision:
                raise StoreError('reference_conflict', 'Il riferimento è cambiato. Ricarica la libreria prima di modificarne il cestino.', 409)
            current = (kind, str(reference_id)) in self._library_trashed(db, project_id)
            revision = project['revision']
            if current != command.trashed:
                if command.trashed:
                    db.execute('INSERT INTO library_trash VALUES (?,?,?,?)',
                               (str(project_id), kind, str(reference_id), now()))
                    if kind == 'unit':
                        db.execute('UPDATE project_units SET retained=1 WHERE id=?', (str(reference_id),))
                else:
                    db.execute('DELETE FROM library_trash WHERE project_id=? AND kind=? AND reference_id=?',
                               (str(project_id), kind, str(reference_id)))
                db.execute('UPDATE projects SET revision=revision+1,updated_at=? WHERE id=?', (now(), str(project_id)))
                revision += 1
            return dict(revision=revision, kind=kind, reference_id=str(reference_id), trashed=command.trashed)
        return self._entity_command(f'library_trash:{kind}:{reference_id}', project_id, command, action)
