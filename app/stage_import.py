"""Stage preview and explicit transactional import into a draft; no inference."""
import copy
import hashlib
import json
import re
import shutil
import tempfile
import threading
import time
from contextlib import closing
from pathlib import Path
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import Field

from app.domain import DTO, PictureReference, VideoReference
from app.direction import GuideUsage, GuideMapping, SceneProp
from app.library import reference_name_key
from app.stage_package import inspect_package, sha, plain, prompt_for, MAX_PACKAGE_BYTES
from app.store import StoreError, digest
from app.stage_description import inspect_description, selected_parts, compose, compose_request, validate_edit, group_warnings
from app.stage_semantic import inspect_semantic_map, make_binding


class StageGuideChoice(DTO):
    index: int = Field(ge=0, le=63)
    slot: int = Field(ge=1, le=9)
    name: str = Field(min_length=1, max_length=120)


class StageObjectChoice(DTO):
    relation: Literal['additional', 'existing', 'no_environment_reference']
    locator_en: str = Field(default='', max_length=600)
    source_picture_id: str | None = Field(default=None, max_length=36)
    environment_layout: Literal['adapt_to_stage'] | None = Field(default=None, exclude_if=lambda value: value is None)


class StagePlanCommand(DTO):
    expected_revision: int = Field(ge=0)
    input: dict[str, Any]
    mappings: dict[str, int]
    guides: list[StageGuideChoice] = Field(default_factory=list, max_length=12)
    scene_objects: dict[str, StageObjectChoice] = Field(default_factory=dict)
    use_duration: bool = False
    replace_previous: bool = False
    replace_edited: bool = False
    mode: Literal['media', 'description'] = 'media'
    include_camera: bool = True
    description_text: str | None = Field(default=None, max_length=10000)
    placement: Literal['append', 'insert', 'replace'] | None = None
    insert_at: int | None = Field(default=None, ge=0)
    replace_request: bool = False
    mode_change_confirmed: bool = False
    resolutions: dict[str, str] = Field(default_factory=dict)
    prepare_request: bool = False
    base_include_camera: bool = Field(default=False, exclude_if=lambda value: value is False)
    base_request_text: str | None = Field(default=None, max_length=10000)
    base_source_hash: str | None = Field(default=None, pattern=r'^[a-f0-9]{64}$')
    replace_base_request: bool = False


class StageApplyCommand(StagePlanCommand):
    command_id: UUID
    plan_hash: str = Field(pattern=r'^[a-f0-9]{64}$')
    confirmed: Literal[True]


def guide_identity(guide):
    return digest([guide['asset_id'], guide['role'], guide.get('reference_phase'), guide.get('anchor')])


def origin_key(manifest):
    return [manifest['origin']['project_id'], manifest['origin']['shot_id']]


def content(reference):
    result = copy.deepcopy(reference)
    for key in ['confirmed', 'linked_to_h3', 'cut_usage']: result.pop(key, None)
    for key, default in dict(description_language='English', use_original_language=False, original_description=None,
                             original_language=None, excluded=False, analysis=None).items():
        if result.get(key) == default: result.pop(key, None)
    if result.get('guidance'):
        result['guidance'].pop('enabled', None)
        result['guidance'].pop('continuity_checked', None)
        for key, default in dict(anchor=None, at_s=None, workflow='').items():
            if result['guidance'].get(key) == default: result['guidance'].pop(key, None)
    # JavaScript serializes 5.0 as 5; that is not a manual edit.
    def normalize(value):
        if isinstance(value, dict): return {k: normalize(v) for k, v in value.items()}
        if isinstance(value, list): return [normalize(v) for v in value]
        if isinstance(value, float) and value.is_integer(): return int(value)
        return value
    return normalize(result)


class StageImporter:
    def __init__(self, repository):
        self.repository = repository
        self.lock = threading.RLock()
        self.previews = {}
        self.clock = time.monotonic

    def close(self):
        with self.lock:
            for record in self.previews.values(): record['temporary'].cleanup()
            self.previews.clear()

    def _expire(self):
        for token, record in list(self.previews.items()):
            if self.clock() - record['created'] > 3600:
                self.previews.pop(token)['temporary'].cleanup()

    def upload_directory(self):
        with self.lock:
            self._expire()
            if len(self.previews) >= 4:
                raise StoreError('stage_busy', 'Chiudi un’anteprima Stage prima di caricare un altro pacchetto.', 409)
        return tempfile.TemporaryDirectory(prefix='h3-stage-')

    def _state(self, cut_id, revision=None):
        with closing(self.repository.connect()) as db:
            state = self.repository._load(db, cut_id, active=True)
            if state['finalized']: raise StoreError('scene_finalized', 'Riapri la scena prima di importare da Stage.', 409)
            if revision is not None and revision != state['revision']:
                raise StoreError('revision_conflict', 'La bozza è cambiata. Riapri l’anteprima Stage senza perdere i campi locali.', 409)
            return state

    def prepare(self, cut_id, revision, temporary):
        try:
            state = self._state(cut_id, revision)
            folder = Path(temporary.name)
            record = inspect_package(folder / 'package.zip', folder / 'files')
            try:
                record['description'] = inspect_description(record)
                record['description_error'] = None
            except StoreError as error:
                record['description'] = None
                record['description_error'] = error.message
            except (KeyError, TypeError, ValueError):
                record['description'] = None
                record['description_error'] = 'Struttura della descrizione Stage non valida.'
            record.update(semantic_map=None, semantic_map_error=None)
            try:
                record['semantic_map'] = inspect_semantic_map(record)
            except StoreError as error:
                record['semantic_map_error'] = error.message
            except (KeyError, TypeError, ValueError):
                record['semantic_map_error'] = 'Struttura della mappa semantica Stage non valida.'
            record.update(temporary=temporary, cut_id=str(cut_id), revision=revision, created=self.clock(), ids={})
            history = self._history(state)
            manifest = record['manifest']
            for previous in history:
                same_content = (previous.get('export_fingerprint') == digest(manifest) if previous.get('export_fingerprint')
                                else previous['package_sha256'] == record['package_sha256'])
                if previous['export_id'] == manifest['export_id'] and not same_content:
                    raise StoreError('stage_export_conflict', 'Lo stesso export_id Stage identifica contenuti diversi. Riesporta con un nuovo ID.', 422)
            prior = next((p for p in reversed(history) if p['origin'] == origin_key(manifest) and p.get('mode', 'media') == 'media'), None)
            previous_refs = prior['references'] if prior else {}
            for guide in manifest['guides']:
                key = guide_identity(guide)
                record['ids'][key] = previous_refs.get(key, {}).get('reference_id') or str(uuid4())
            preview = self._preview(record, state)
            token = str(uuid4())
            with self.lock:
                self._expire()
                if len(self.previews) >= 4: raise StoreError('stage_busy', 'Troppe anteprime Stage aperte.', 409)
                self.previews[token] = record
            preview['id'] = token
            return preview
        except (KeyError, TypeError, ValueError):
            temporary.cleanup()
            raise StoreError('stage_invalid', 'Metadati del pacchetto Stage incompleti o non validi.', 422) from None
        except Exception:
            temporary.cleanup()
            raise

    def _get(self, cut_id, token):
        with self.lock:
            self._expire()
            record = self.previews.get(str(token))
            if record is None or record['cut_id'] != str(cut_id):
                raise StoreError('stage_expired', 'L’anteprima Stage è scaduta. Ricarica il pacchetto.', 404)
            return record

    def dismiss(self, cut_id, token):
        with self.repository.lock, self.lock:
            record = self.previews.get(str(token))
            if record and record['cut_id'] == str(cut_id):
                self.previews.pop(str(token))['temporary'].cleanup()
        return {'dismissed': True}

    def invalidate(self, removed_ids):
        with self.repository.lock, self.lock:
            for token, record in list(self.previews.items()):
                if record['cut_id'] in removed_ids:
                    self.previews.pop(token)['temporary'].cleanup()

    def asset(self, cut_id, token, asset_id):
        record = self._get(cut_id, token)
        asset = record['assets'].get(asset_id)
        if not asset or asset['kind'] not in {'image', 'video'}:
            raise StoreError('not_found', 'Anteprima del media Stage non disponibile.', 404)
        return record['folder'] / asset['path'], asset['mime_type']

    @staticmethod
    def _history(state):
        return [r for r in state['draft_input'].get('stage_imports', []) if r.get('cut_id') == state['id']]

    def _preview(self, record, state):
        manifest = record['manifest']; history = self._history(state)
        prior = next((p for p in reversed(history) if p['origin'] == origin_key(manifest) and p.get('mode', 'media') == 'media'), None)
        description_prior = next((p for p in reversed(history) if p['origin'] == origin_key(manifest) and p.get('mode', 'media') == 'description'), None)
        request_prior = next((p.get('request_base') or p.get('description') for p in reversed(history)
                              if p['origin'] == origin_key(manifest) and (p.get('request_base') or p.get('description'))), None)
        same = next((p for p in history if p['export_id'] == manifest['export_id'] and p.get('mode', 'media') == 'media'), None)
        suggestions = {}
        latest = next((p for p in reversed(history) if p['origin'] == origin_key(manifest)), {})
        for identity, binding in latest.get('mappings', {}).items():
            for number, unit_id in state.get('unit_bindings', {}).items():
                if unit_id == binding['unit_id']: suggestions[identity] = int(number)
        objects = manifest.get('extensions', {}).get('stage.scene_objects', [])
        if not isinstance(objects, list) or len(objects) > 64: raise StoreError('stage_invalid', 'Oggetti di scena Stage non validi.', 422)
        object_ids = set()
        for obj in objects:
            identity = plain(obj['id'], 'ID oggetto di scena', 200)
            if identity in object_ids: raise StoreError('stage_invalid', 'ID degli oggetti di scena duplicati.', 422)
            object_ids.add(identity)
            plain(obj['name'], 'Nome oggetto di scena', 120); plain(obj['guide_shape'], 'Sagoma oggetto di scena', 200)
        return dict(manifest=manifest, package_sha256=record['package_sha256'], revision=record['revision'],
                    already_imported=bool(same), previous=prior, suggested_mappings=suggestions, scene_objects=objects,
                    description=record['description'], description_error=record['description_error'], description_previous=description_prior,
                    group_warnings=group_warnings(record),
                    description_warnings=copy.deepcopy([w for w in (record['description'] or {}).get('limitations', []) if not w['blocking']]),
                    semantic_map_status='valid' if record['semantic_map'] else 'invalid' if record['semantic_map_error'] else 'absent',
                    semantic_map_error=record['semantic_map_error'],
                    request_previous=request_prior,
                    description_already_imported=any(p['export_id'] == manifest['export_id'] and p.get('mode') == 'description' for p in history),
                    imported_modes=sorted({p.get('mode', 'media') for p in history if p['origin'] == origin_key(manifest)}),
                    guides=[dict(index=i, key=guide_identity(g), asset=record['assets'][g['asset_id']],
                                 guide=g, prompt_en=prompt_for(record, g),
                                 previous=(prior or {}).get('references', {}).get(guide_identity(g))) for i, g in enumerate(manifest['guides'])])

    def plan(self, cut_id, token, command):
        with self.repository.lock:
            state = self._state(cut_id, command.expected_revision)
            record = self._get(cut_id, token)
            if record['revision'] != command.expected_revision:
                raise StoreError('stage_stale', 'La revisione dell’anteprima Stage è cambiata. Ricarica il pacchetto.', 409)
            result = self._plan(record, state, command)
            return {k: v for k, v in result.items() if not k.startswith('_')}

    def request_source(self, cut_id, token, command):
        """Read-only editable request proposal; no media registration or AI call."""
        with self.repository.lock:
            state = self._state(cut_id, command.expected_revision)
            record = self._get(cut_id, token)
            if record['revision'] != command.expected_revision:
                raise StoreError('stage_stale', 'Riapri l’anteprima Stage.', 409)
            try:
                source = self._request_source(record, state, command)
            except (KeyError, TypeError, ValueError):
                raise StoreError('stage_invalid', 'Controlla le associazioni e il catalogo della bozza prima di preparare la richiesta.', 422) from None
            return dict(text=source, source_hash=digest(source))

    def _request_source(self, record, state, command):
        description = record['description']
        if description is None:
            raise StoreError('stage_description_invalid', record['description_error'] or 'Questo pacchetto non contiene una descrizione autonoma.', 422)
        if not isinstance(command.input.get('active_units'), list) or not all(isinstance(u, dict) for u in command.input['active_units']):
            raise StoreError('stage_invalid', 'Il catalogo della bozza non è valido.', 422)
        if command.base_include_camera and not description['includes_camera']:
            raise StoreError('stage_invalid', 'La descrizione Stage non contiene istruzioni camera da aggiungere alla richiesta.', 422)
        required = {p['figure_id'] for p in selected_parts(description, command.base_include_camera) if p['kind'] == 'figure'}
        units = {u['subject']: u for u in command.input.get('active_units', []) if not u.get('excluded')}
        if (not required.issubset(command.mappings) or any(type(command.mappings[f]) is not int or command.mappings[f] not in units
                or str(command.mappings[f]) not in state.get('unit_bindings', {}) for f in required)
                or len(set(command.mappings.values())) != len(command.mappings)):
            raise StoreError('stage_mapping', 'Associa ogni figura della descrizione a un Subject attivo e distinto, già salvato nel cut.', 422)
        motion = any(0 <= c.index < len(record['manifest']['guides']) and record['manifest']['guides'][c.index]['role'] in
                     {'subject_motion', 'camera_and_subject_motion'} for c in command.guides)
        humans = {n for n, u in units.items() if u.get('role') == 'character'}
        existing = {o['name'] for o in record['manifest'].get('extensions', {}).get('stage.scene_objects', [])
                    if o['id'] in command.scene_objects and command.scene_objects[o['id']].relation == 'existing'}
        return compose_request(description, command.mappings, humans, existing, motion, command.base_include_camera)

    def _plan(self, record, state, command):
        try:
            return self._build_plan(record, state, command)
        except StoreError:
            raise
        except (KeyError, TypeError, ValueError):
            raise StoreError('stage_invalid', 'Controlla catalogo, slot e associazioni nella bozza prima di importare da Stage.', 422) from None

    def _build_plan(self, record, state, command):
        manifest = record['manifest']; preview = self._preview(record, state)
        raw = copy.deepcopy(command.input)
        if any(not isinstance(raw.get(key, []), list) or not all(isinstance(item, dict) for item in raw.get(key, []))
               for key in ['pictures', 'videos', 'active_units']):
            raise StoreError('stage_invalid', 'Il catalogo della bozza non è valido.', 422)
        if raw.get('stage_imports', []) != state['draft_input'].get('stage_imports', []):
            raise StoreError('stage_provenance', 'La provenienza Stage è cambiata. Ricarica la bozza.', 409)
        if command.base_include_camera and (command.mode != 'media' or not command.prepare_request):
            raise StoreError('stage_invalid', 'Per aggiungere la camera alla richiesta attiva la preparazione della base nell’importazione con media.', 422)
        if command.mode == 'description':
            if command.prepare_request:
                raise StoreError('stage_invalid', 'La richiesta di base accompagna l’importazione con media. Usa la proposta della modalità solo descrizione.', 422)
            return self._description_plan(record, state, command, raw, preview)
        blockers, warnings, changes = [], [w['text_en'] for w in preview['group_warnings']], []
        warnings.extend(w['text_en'] for w in preview['description_warnings'])
        if record['semantic_map_error']:
            warnings.append('Ottimizzazione semantica non disponibile: ' + record['semantic_map_error'])
        if preview['already_imported'] and not command.replace_previous:
            return dict(already_imported=True, blockers=[], warnings=warnings + ['Questo pacchetto Stage è già importato. Nessun duplicato creato.'], changes=[], plan_hash=digest([record['package_sha256'], command.model_dump(mode='json')]))
        prior = preview['previous']
        if 'description' in preview['imported_modes'] and not command.mode_change_confirmed:
            blockers.append('Conferma il passaggio a una modalità diversa dopo il confronto con la richiesta e le guide esistenti.')
        if prior and not command.replace_previous: blockers.append('Conferma la sostituzione delle guide precedentemente importate da questa ripresa Stage.')
        units = {u['subject']: u for u in raw.get('active_units', []) if isinstance(u, dict) and not u.get('excluded')}
        selected_indices = [c.index for c in command.guides]
        if not selected_indices: blockers.append('Seleziona almeno una guida da importare.')
        if len(set(selected_indices)) != len(selected_indices) or any(i >= len(manifest['guides']) for i in selected_indices):
            raise StoreError('stage_invalid', 'Selezione delle guide Stage non valida.', 422)
        selected = [(choice, manifest['guides'][choice.index]) for choice in command.guides]
        required = {identity for _, guide in selected for identity in guide['figure_ids']}
        if command.prepare_request and record['description']:
            required |= {p['figure_id'] for p in selected_parts(record['description'], command.base_include_camera) if p['kind'] == 'figure'}
        if set(command.mappings) != required or any(type(n) is not int or n not in units for n in command.mappings.values()):
            blockers.append('Associa ogni figura selezionata a un Subject attivo del cut.')
        if len(set(command.mappings.values())) != len(command.mappings): blockers.append('Figure Stage distinte richiedono Subject distinti.')
        for number in command.mappings.values():
            if str(number) not in state.get('unit_bindings', {}): blockers.append('Salva o aggiungi dalla libreria i Subject prima di associarli alle figure Stage.')
        if not isinstance(raw.get('pictures'), list) or not isinstance(raw.get('videos', []), list):
            raise StoreError('stage_invalid', 'Il catalogo della bozza non è valido.', 422)
        old_pictures = {p['id']: p for p in raw['pictures']}; old_videos = {v['id']: v for v in raw.get('videos', [])}
        refs = copy.deepcopy((prior or {}).get('references', {})); updates = []; used_names = set(); notes = []
        has_objects = any(record['assets'][g['asset_id']]['kind'] == 'image' or g['role'] != 'camera' for _, g in selected)
        base_objects = {p['object_id'] for p in selected_parts(record['description'], command.base_include_camera) if p['kind'] == 'scene_object'} if command.prepare_request and record['description'] else set()
        objects = [o for o in preview['scene_objects'] if has_objects or o['id'] in base_objects]
        if set(command.scene_objects) != {o['id'] for o in objects}: blockers.append('Chiarisci il rapporto di ogni oggetto di scena con l’ambiente finale.')
        for obj in objects:
            choice = command.scene_objects.get(obj['id'])
            if not choice: continue
            self._prop_source(raw, choice, blockers)
            if choice.relation == 'existing':
                if choice.source_picture_id:
                    notes.append(f'The {obj["name"]} represented by {obj["guide_shape"]} is already present in the selected environment image; do not add a duplicate.')
                elif not choice.locator_en.strip(): blockers.append('Descrivi in inglese quale elemento dell’ambiente corrisponde a «' + obj['name'] + '».')
                else:
                    plain(choice.locator_en, 'Corrispondenza nell’ambiente', 600)
                    notes.append(f'The {obj["name"]} represented by {obj["guide_shape"]} corresponds to {choice.locator_en.strip()} in the separately supplied environment; do not add a duplicate.')
            elif choice.relation == 'additional':
                notes.append(f'The {obj["name"]} represented by {obj["guide_shape"]} is additional to the environment supplied by separate references.')
        for choice, guide in selected:
            asset = record['assets'][guide['asset_id']]; kind = asset['kind']; key = guide_identity(guide)
            previous = (prior or {}).get('references', {}).get(key)
            old_ref = (old_pictures if kind == 'image' else old_videos).get(previous['reference_id']) if previous else None
            restoring = bool(previous and not old_ref)
            catalogue_before = None
            if restoring and kind == 'image':
                # Removing a Picture from a cut does not remove its shared library entry.
                # Include that current entry in the review before replacing it.
                with closing(self.repository.connect()) as db:
                    row = db.execute('SELECT r.project_id,r.data,m.sha256 FROM project_references r LEFT JOIN media m ON m.id=r.media_id WHERE r.id=?', (previous['reference_id'],)).fetchone()
                if row:
                    if row['project_id'] != state['project_id']: raise StoreError('stage_invalid', 'Riferimento Stage di un altro progetto.', 422)
                    catalogue_before = dict(json.loads(row['data']), id=previous['reference_id'], slot=choice.slot)
                    warnings.append('Il ripristino riusa l’immagine della libreria condivisa: le eventuali modifiche confermate aggiornano anche quella voce.')
            edited = bool(previous and old_ref and digest(content(old_ref)) != previous['content_hash'])
            if edited and not command.replace_edited:
                blockers.append('Una guida importata è stata modificata a mano. Conferma esplicitamente la sostituzione dopo il confronto.')
            if previous and old_ref and kind == 'image':
                binding = state.get('media_bindings', {}).get(old_ref['id'], {})
                if binding.get('sha256') != previous['media_sha256'] and not command.replace_edited:
                    blockers.append('Il file di una Picture importata è stato sostituito. Conferma la sostituzione delle modifiche manuali.')
                edited = edited or binding.get('sha256') != previous['media_sha256']
            plain(choice.name, 'Nome della guida', 120)
            if kind == 'image':
                name_key = reference_name_key(choice.name)
                if name_key in used_names: blockers.append('Assegna nomi diversi alle Picture da importare.')
                used_names.add(name_key)
            prompt = prompt_for(record, guide)
            if notes and (kind == 'image' or guide['role'] != 'camera'): prompt += '\n' + '\n'.join(notes)
            mappings = [dict(figure=f['guide_label'], role='motion' if kind == 'video' else 'figure', subject=command.mappings[f['id']]) for f in manifest['figures'] if f['id'] in guide['figure_ids'] and f['id'] in command.mappings]
            try: usage = GuideUsage(enabled=False, prompt_en=prompt, mappings=mappings,
                                   anchor=guide.get('anchor'), workflow=guide.get('workflow', ''),
                                   scene_props=[SceneProp(name=o['name'], shape=o['guide_shape'], **command.scene_objects[o['id']].model_dump())
                                                for o in objects if o['id'] in command.scene_objects
                                                and (command.scene_objects[o['id']].relation != 'existing' or command.scene_objects[o['id']].source_picture_id or command.scene_objects[o['id']].locator_en.strip())])
            except ValueError: raise StoreError('stage_invalid', 'Testo finale o mapping Stage oltre i limiti.', 422) from None
            # Validate reserved markers even though imported guides start inactive.
            try: GuideUsage(**{**usage.model_dump(), 'enabled': True})
            except ValueError: raise StoreError('stage_invalid', 'Il testo finale Stage contiene marcatori o mapping non validi.', 422) from None
            reference_id = old_ref['id'] if old_ref else record['ids'][key]
            reference = dict(id=reference_id, slot=choice.slot, name=choice.name, role=guide['role'], description_en=asset['description_en'],
                             confirmed=False, linked_to_h3=False, guidance=usage.model_dump(mode='json'))
            if catalogue_before:
                def shared_content(ref):
                    return {k: v for k, v in self.repository._reference_data(ref).items() if k != 'confirmed'}
                edited = shared_content(catalogue_before) != shared_content(reference) or row['sha256'] != previous['media_sha256']
                if edited and not command.replace_edited:
                    blockers.append('La Picture da ripristinare ha modifiche nella libreria. Conferma la sostituzione delle modifiche manuali dopo il confronto.')
            if kind == 'video':
                if choice.slot > 3: blockers.append('Gli slot Video disponibili sono da 1 a 3.')
                if not old_ref:
                    number = 1
                    occupied = set(old_videos) | set(state.get('video_ids', [])) | {r['id'] for _, r, _, _ in updates}
                    while f'v{number}' in occupied: number += 1
                    reference['id'] = f'v{number}'
                reference.update(media_id=None, duration_s=record['media'][asset['id']]['duration_s'], duration_origin='measured', file_exists=True)
            other_local = raw['pictures'] if kind == 'image' else raw.get('videos', [])
            other_saved = state['draft_input'].get('pictures' if kind == 'image' else 'videos', [])
            own = old_ref['id'] if old_ref else None
            if any(r['slot'] == choice.slot and r['id'] != own for r in [*other_local, *other_saved]):
                blockers.append('Lo slot scelto è occupato nella bozza locale o salvata. Scegli uno slot libero.')
            if any(r['slot'] == choice.slot and k == kind for k, r, _, _ in updates): blockers.append('Due guide non possono occupare lo stesso slot.')
            updates.append((kind, reference, asset, key))
            refs[key] = dict(reference_id=reference['id'], kind=kind, media_sha256=asset['sha256'],
                             content_hash=digest(content(reference)), asset_id=asset['id'], source_prompt_sha256=record['assets'][guide['prompt_asset_id']]['sha256'] if guide.get('prompt_asset_id') else None)
            if preview['group_warnings']:
                refs[key]['group_warnings'] = copy.deepcopy(preview['group_warnings'])
            if preview['description_warnings']:
                refs[key]['description_warnings'] = copy.deepcopy(preview['description_warnings'])
            if kind == 'video' and guide['role'] in {'subject_motion','camera_and_subject_motion'}:
                refs[key]['opening_states'] = {f['guide_label']: dict(presence=f['initial_state']['presence'],
                                              pose_en=(f['initial_state'].get('pose') or {}).get('description_en'))
                                              for f in manifest['figures'] if f['id'] in guide['figure_ids'] and f.get('initial_state')}
            changes.append(dict(kind=kind, action='replace' if old_ref else 'add', reference=reference, previous=old_ref or catalogue_before,
                                restoring=restoring, manually_edited=edited,
                                source_prompt=prompt_for(record, guide), reference_phase=guide.get('reference_phase'), asset_id=asset['id']))
        if sum(k == 'image' for k, _, _, _ in updates) + len(old_pictures) - sum(k == 'image' and r['id'] in old_pictures for k, r, _, _ in updates) > 9:
            blockers.append('Non ci sono abbastanza slot Picture nel cut.')
        if sum(k == 'video' for k, _, _, _ in updates) + len(old_videos) - sum(k == 'video' and r['id'] in old_videos for k, r, _, _ in updates) > 3:
            blockers.append('Non ci sono abbastanza slot Video nel cut.')
        selected_videos = [r for kind, r, _, _ in updates if kind == 'video']
        if command.use_duration:
            if not selected_videos: blockers.append('Le sole immagini Stage non impostano la durata del cut.')
            else:
                duration = selected_videos[0]['duration_s']
                if not 4 <= duration <= 15: blockers.append('La durata dichiarata del cut deve essere tra 4 e 15 secondi.')
                raw['declared_duration_s'] = duration
        if selected_videos and any(raw.get('declared_duration_s') is None or abs(raw['declared_duration_s'] - r['duration_s']) > 0.0001 for r in selected_videos):
            blockers.append('La guida full_action deve coprire il cut. Scegli esplicitamente di adottare la durata Stage oppure escludi il Video.')
        if selected_videos and (raw.get('camera', {}).get('movement') if raw.get('camera') else False) or selected_videos and raw.get('camera_blocks'):
            warnings.append('Sono presenti scelte di regia. Prima di attivare il Video risolvi eventuali conflitti sul movimento camera; nessuna scelta viene rimossa.')
        warnings.append('Le guide vengono importate inattive e da confermare. Collega i file a H3 e attivale solo dopo la verifica di descrizioni e mapping.')
        for kind, reference, _, _ in updates:
            collection = raw.setdefault('pictures' if kind == 'image' else 'videos', [])
            collection[:] = [r for r in collection if r['id'] != reference['id']]
            collection.append(reference)
        if len(raw.get('stage_imports', [])) >= 128: blockers.append('Questo cut ha raggiunto il limite di 128 ricevute Stage.')
        with closing(self.repository.connect()) as db:
            proposed = {r['id']: r['name'] for kind, r, _, _ in updates if kind == 'image'}
            library_names = {r['id']: json.loads(r['data']).get('name') for r in db.execute('SELECT id,data FROM project_references WHERE project_id=?', (state['project_id'],))}
            library_names.update({p['id']: p.get('name') for p in raw['pictures']})
            for identity, name in proposed.items():
                if any(other != identity and reference_name_key(other_name) == reference_name_key(name) for other, other_name in library_names.items()):
                    blockers.append('Il nome di una Picture è già usato nella libreria del progetto, incluso il cestino. Scegli un nome diverso.')
            for kind, reference, _, _ in updates:
                if kind != 'image' or reference['id'] not in old_pictures: continue
                row = db.execute('SELECT data,revision,media_id FROM project_references WHERE id=?', (reference['id'],)).fetchone()
                if row and row['revision'] != state.get('reference_revisions', {}).get(reference['id']):
                    base = next((p for p in state['draft_input'].get('pictures', []) if p['id'] == reference['id']), None)
                    same = (base is not None and self.repository._reference_data(json.loads(row['data'])) == self.repository._reference_data(base)
                            and row['media_id'] == state.get('media_bindings', {}).get(reference['id'], {}).get('id'))
                    if not same: blockers.append('Una Picture è cambiata in un altro cut. Ricaricala dalla libreria prima di sostituirla con Stage.')
        public = dict(already_imported=False, blockers=list(dict.fromkeys(blockers)), warnings=warnings, changes=changes,
                      duration_before=command.input.get('declared_duration_s'), duration_after=raw.get('declared_duration_s'))
        request_base = None
        if command.prepare_request:
            request_base = self._base_request_plan(record, state, command, raw, preview, blockers, warnings)
            semantic = make_binding(record, command, request_base['source_text'],
                                    lambda partial: self._request_source(record | dict(description=partial), state, command))
            if semantic:
                request_base['semantic_map_sha256'] = semantic['map_sha256']
                for kind, _, asset, key in updates:
                    if kind == 'video' and any(g['asset_id'] == asset['id'] and g.get('prompt_asset_id') == semantic['guide_asset_id'] for g in manifest['guides']):
                        refs[key]['semantic_map'] = copy.deepcopy(semantic)
            public.update(request_before=command.input.get('request', ''), request_after=raw.get('request', ''),
                          request_source=request_base['source_text'], request_proposal=request_base['inserted_text'],
                          request_include_camera=request_base['include_camera'],
                          blockers=list(dict.fromkeys(blockers)))
        public['warnings'] = list(dict.fromkeys(warnings))
        public['plan_hash'] = digest([record['package_sha256'], command.model_dump(mode='json', exclude={'command_id', 'plan_hash', 'confirmed'}), public])
        return public | dict(_input=raw, _updates=updates, _references=refs, _request_base=request_base)

    def _base_request_plan(self, record, state, command, raw, preview, blockers, warnings):
        source = self._request_source(record, state, command)
        if command.base_request_text is None or command.base_source_hash != digest(source):
            blockers.append('Prepara nuovamente la richiesta di base dopo aver scelto associazioni, guide, oggetti e inclusione camera.')
        subjects = set(command.mappings.values())
        proposed = validate_edit(command.base_request_text if command.base_request_text is not None else source, subjects,
                                 {p['slot'] for p in command.input.get('pictures', []) if p.get('role') == 'environment' and not p.get('excluded')})
        additions = []
        limitations = [(str(i), item) for i, item in enumerate(record['description']['limitations']) if command.base_include_camera or item['section'] != 'camera']
        if set(command.resolutions) - {i for i, item in limitations if item['blocking']}:
            raise StoreError('stage_invalid', 'Le integrazioni non corrispondono alle limitazioni selezionate.', 422)
        for i, item in limitations:
            if not item['blocking']:
                warnings.append(item['text_en']); continue
            resolution = command.resolutions.get(i, '').strip()
            if len(resolution) < 10 or resolution == item['text_en']:
                blockers.append('Completa in inglese l’informazione mancante: ' + item['text_en'])
            else:
                validate_edit(resolution, subjects); additions.append(resolution)
        inserted = proposed + ('\n' + '\n'.join(additions) if additions else '')
        validate_edit(inserted, subjects, {p['slot'] for p in command.input.get('pictures', []) if p.get('role') == 'environment' and not p.get('excluded')})
        before = command.input.get('request', '')
        prior = preview['request_previous']
        after = before
        if prior:
            old = prior.get('inserted_text', '')
            if not command.replace_base_request:
                blockers.append('Conferma la sostituzione del solo tratto Stage già importato nella richiesta.')
            elif not old or before.count(old) != 1:
                blockers.append('Il tratto Stage nella richiesta è stato modificato o non è individuabile. Conserva il testo attuale disattivando la richiesta di base; nessuna sostituzione automatica.')
            else:
                after = before.replace(old, inserted, 1)
        elif command.placement == 'append':
            after = before + ('\n\n' if before else '') + inserted
        elif command.placement == 'insert':
            at = command.insert_at
            if at is None or at > len(before): raise StoreError('stage_invalid', 'Posizione del cursore non valida.', 422)
            if any(m.start() < at < m.end() for m in re.finditer(r'\[\[.*?\]\]|<[^>]+>|\[Shot[^]]*\]', before)):
                blockers.append('Sposta il cursore fuori dai blocchi e dai riferimenti protetti.')
            else:
                after = before[:at] + ('\n' if at and before[at-1] != '\n' else '') + inserted + ('\n' if at < len(before) and before[at] != '\n' else '') + before[at:]
        else:
            blockers.append('Per conservare il testo attuale scegli Inserisci al cursore oppure Aggiungi in fondo.')
        raw['request'] = after
        warnings.append('Confronta azioni e tempi della richiesta con la guida Stage e + Regia. Il testo esistente è conservato; i conflitti semantici non sono risolti automaticamente.')
        if command.base_include_camera:
            warnings.append('Le istruzioni camera di Stage sono incluse nella richiesta. Confronta movimenti, framing e tempi con la guida Video e + Regia; nessuna scelta viene rimossa automaticamente.')
            if raw.get('camera') or raw.get('camera_blocks') or raw.get('shot_presets'):
                warnings.append('Sono presenti altre scelte di regia nel cut. Verifica eventuali sovrapposizioni con la camera Stage prima di applicare.')
        return dict(source_text=source, edited_text=proposed, inserted_text=inserted, include_camera=command.base_include_camera,
                    source_asset_sha256=record['assets'][record['manifest']['extensions']['stage.scene_description']['asset_id']]['sha256'],
                    placement=command.placement, resolutions=command.resolutions,
                    request_before_sha256=digest(before), request_after_sha256=digest(after))

    @staticmethod
    def _prop_source(raw, choice, blockers):
        if choice.environment_layout and (choice.relation != 'existing' or not choice.source_picture_id):
            blockers.append('L’adattamento dello sfondo richiede un prop già presente e un’immagine Ambiente esplicita.')
        if choice.source_picture_id and (choice.relation != 'existing' or not any(p.get('id') == choice.source_picture_id and p.get('role') == 'environment' and not p.get('excluded') for p in raw.get('pictures', []))):
            blockers.append('Il prop deve riferirsi a un’immagine attiva con ruolo Ambiente, oppure a una precisazione testuale senza immagine.')

    def _description_plan(self, record, state, command, raw, preview):
        description = record['description']
        if description is None:
            raise StoreError('stage_description_invalid', record['description_error'] or 'Questo pacchetto non contiene una descrizione autonoma.', 422)
        if command.guides:
            raise StoreError('stage_invalid', 'La sola descrizione non importa guide o slot.', 422)
        blockers, warnings = [], [w['text_en'] for w in preview['group_warnings']]
        if record['semantic_map_error']:
            warnings.append('Ottimizzazione semantica non disponibile: ' + record['semantic_map_error'])
        if any(choice.environment_layout for choice in command.scene_objects.values()):
            blockers.append('L’adattamento dello sfondo alla guida richiede l’importazione con media Stage.')
        if preview['description_already_imported'] and not command.replace_previous:
            return dict(already_imported=True, blockers=[], warnings=warnings, changes=[], plan_hash=digest([record['package_sha256'], command.model_dump(mode='json')]))
        parts = selected_parts(description, command.include_camera)
        required = {p['figure_id'] for p in parts if p['kind'] == 'figure'}
        units = {u['subject'] for u in raw.get('active_units', []) if not u.get('excluded')}
        valid_mapping = (set(command.mappings) == required and all(type(n) is int and n in units and str(n) in state.get('unit_bindings', {}) for n in command.mappings.values())
                         and len(set(command.mappings.values())) == len(command.mappings))
        if not valid_mapping:
            raise StoreError('stage_mapping', 'Associa ogni figura della descrizione a un Subject attivo e distinto, già salvato nel cut.', 422)
        source = compose(description, command.mappings, command.include_camera)
        background_slots = {p['slot'] for p in raw.get('pictures', []) if p.get('role') == 'environment' and not p.get('excluded')}
        proposed = validate_edit(command.description_text if command.description_text is not None else source, set(command.mappings.values()), background_slots)
        remaining = [(str(i), item) for i, item in enumerate(description['limitations']) if command.include_camera or item['section'] != 'camera']
        allowed = {i for i, item in remaining if item['blocking']}
        if set(command.resolutions) - allowed: raise StoreError('stage_invalid', 'Le integrazioni non corrispondono alle limitazioni selezionate.', 422)
        additions = []
        for i, item in remaining:
            if not item['blocking']:
                warnings.append(item['text_en']); continue
            resolution = command.resolutions.get(i, '').strip()
            if len(resolution) < 10 or resolution == item['text_en']:
                blockers.append('Completa in inglese l’informazione mancante: ' + item['text_en'])
            else:
                validate_edit(resolution, set(command.mappings.values())); additions.append(resolution)
        object_ids = {p['object_id'] for p in parts if p['kind'] == 'scene_object'}
        objects = [o for o in preview['scene_objects'] if o['id'] in object_ids]
        if set(command.scene_objects) != object_ids: blockers.append('Chiarisci il rapporto di ogni oggetto della descrizione con l’ambiente finale.')
        for obj in objects:
            choice = command.scene_objects.get(obj['id'])
            if not choice: continue
            self._prop_source(raw, choice, blockers)
            if choice.relation == 'existing':
                picture = next((p for p in raw.get('pictures', []) if p['id'] == choice.source_picture_id), None)
                if picture:
                    locator = ' (' + plain(choice.locator_en, 'Precisazione del prop', 600) + ')' if choice.locator_en.strip() else ''
                    additions.append(f'The {obj["name"]} is the object already present in <Picture {picture["slot"]}>{locator}; do not add a duplicate.')
                elif not choice.locator_en.strip(): blockers.append('Identifica in inglese l’oggetto già presente nell’ambiente: ' + obj['name'])
                else:
                    plain(choice.locator_en, 'Corrispondenza nell’ambiente', 600)
                    additions.append(f'The {obj["name"]} corresponds to {choice.locator_en.strip()} in the separately supplied environment; do not add a duplicate.')
            elif choice.relation == 'additional': additions.append(f'The {obj["name"]} is additional to the environment supplied by separate references.')
        inserted = proposed + ('\n' + '\n'.join(additions) if additions else '')
        validate_edit(inserted, set(command.mappings.values()), {p['slot'] for p in raw.get('pictures', []) if p.get('role') == 'environment' and not p.get('excluded')})
        before = raw.get('request', '')
        prior = preview['description_previous'] or (dict(description=preview['request_previous']) if preview['request_previous'] else None)
        if 'media' in preview['imported_modes'] and not command.mode_change_confirmed:
            blockers.append('Conferma il passaggio a una modalità diversa dopo il confronto con la richiesta e le guide esistenti.')
        if command.placement is None: blockers.append('Scegli dove applicare la descrizione: al cursore, in fondo o in sostituzione della richiesta.')
        after = before
        if prior and not command.replace_previous: blockers.append('Conferma la sostituzione della descrizione precedentemente importata da questa ripresa.')
        old_text = (prior or {}).get('description', {}).get('inserted_text')
        if prior and old_text and before.count(old_text) == 1 and command.placement != 'replace':
            after = before.replace(old_text, inserted, 1)
        elif prior and command.placement != 'replace':
            blockers.append('Il tratto importato è stato modificato o non è più individuabile. Confronta e scegli una sostituzione esplicita dell’intera richiesta.')
        elif command.placement == 'replace':
            if not command.replace_request: blockers.append('Conferma esplicitamente la sostituzione del testo attuale della richiesta.')
            if prior and before.count(old_text or '\0') != 1 and not command.replace_edited: blockers.append('Conferma la sostituzione della descrizione modificata a mano.')
            if raw.get('dialogues') or raw.get('camera_blocks') or raw.get('shot_presets') or re.search(r'\[\[|\[Shot\b|<d\d|\bd\d+\b', before, re.I):
                blockers.append('La richiesta contiene dialoghi o blocchi protetti. Usa l’inserimento al cursore o l’aggiunta in fondo.')
            after = inserted
        elif command.placement == 'append': after = before + ('\n\n' if before else '') + inserted
        elif command.placement == 'insert':
            at = command.insert_at
            if at is None or at > len(before): raise StoreError('stage_invalid', 'Posizione del cursore non valida.', 422)
            if any(match.start() < at < match.end() for match in re.finditer(r'\[\[.*?\]\]|<[^>]+>|\[Shot[^]]*\]', before)):
                blockers.append('Sposta il cursore fuori dai blocchi e dai riferimenti protetti.')
            after = before[:at] + ('\n' if at and before[at-1] != '\n' else '') + inserted + ('\n' if at < len(before) and before[at] != '\n' else '') + before[at:]
        raw['request'] = after
        if command.use_duration:
            duration = description['duration_s']
            if not 4 <= duration <= 15: blockers.append('La durata dichiarata del cut deve essere tra 4 e 15 secondi.')
            else: raw['declared_duration_s'] = duration
        if len(raw.get('stage_imports', [])) >= 128: blockers.append('Questo cut ha raggiunto il limite di 128 ricevute Stage.')
        if command.include_camera and (raw.get('camera') or raw.get('camera_blocks') or any(v.get('cut_usage')!='exclude' and (v.get('guidance') or {}).get('enabled') for v in raw.get('videos', []))):
            warnings.append('Sono presenti altre istruzioni camera o guide attive. Confrontale con il testo Stage, oppure escludi la camera Stage.')
        warnings.append('Il testo importato diventa parte della richiesta: non richiede immagini o video Stage e non trasferisce il loro aspetto. Le guide già presenti restano invariate.')
        public = dict(already_imported=False, mode='description', blockers=list(dict.fromkeys(blockers)), warnings=warnings, changes=[],
                      description_source=source, description_proposal=inserted, request_before=before, request_after=after,
                      completeness=description['completeness'], limitations=[l for _, l in remaining],
                      duration_before=command.input.get('declared_duration_s'), duration_after=raw.get('declared_duration_s'))
        public['warnings'] = list(dict.fromkeys(warnings))
        public['plan_hash'] = digest([record['package_sha256'], command.model_dump(mode='json', exclude={'command_id', 'plan_hash', 'confirmed'}), public])
        return public | dict(_input=raw, _updates=[], _references={}, _description=dict(source_text=source, edited_text=proposed,
                             inserted_text=inserted, include_camera=command.include_camera, placement=command.placement,
                             source_asset_sha256=record['assets'][record['manifest']['extensions']['stage.scene_description']['asset_id']]['sha256'],
                             resolutions=command.resolutions, request_before_sha256=digest(before), request_after_sha256=digest(after)))

    def _register(self, db, record, asset, created):
        kind = asset['kind']; table = 'media' if kind == 'image' else 'video_media'
        row = db.execute(f'SELECT * FROM {table} WHERE sha256=?', (asset['sha256'],)).fetchone()
        if row:
            path = self.repository.directory / row['relative_path']
            if not path.is_file() or sha(path) != asset['sha256']: raise StoreError('media_unavailable', 'Un media già archiviato non è integro.', 409)
            return dict(row)
        from app.repository import now, encode
        from PIL import Image
        identity = str(uuid4()); actual = record['media'][asset['id']]
        folder = 'media' if kind == 'image' else 'video'
        suffix = '.mp4' if kind == 'video' else {'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp'}[asset['mime_type']]
        relative = f'{folder}/{asset["sha256"]}{suffix}'
        def write(relative_path, source=None, image=None):
            path = self.repository.directory / relative_path; path.parent.mkdir(exist_ok=True)
            if path.exists():
                if source is not None and sha(path) != asset['sha256']: raise StoreError('media_unavailable', 'File gestito non integro.', 409)
                return path
            with path.open('xb') as target:
                created.append(path)
                if source is not None:
                    with source.open('rb') as original: shutil.copyfileobj(original, target, 1024 * 1024)
                else: image.save(target, 'PNG')
            path.chmod(0o600)
            return path
        original = record['folder'] / asset['path']
        if sha(original) != asset['sha256']: raise StoreError('stage_invalid', 'Il media dell’anteprima Stage è cambiato.', 422)
        write(relative, original)
        if kind == 'image':
            db.execute('INSERT INTO media VALUES (?,?,?,?,?,?,?,?,?)', (identity, asset['sha256'], relative, asset['mime_type'], asset['bytes'], actual['width'], actual['height'], Path(asset['path']).name, now()))
        else:
            previews = []
            for label in ['first', 'last']:
                image = actual[label].copy(); image.thumbnail((1280, 1280))
                name = f'video/{asset["sha256"]}.{label}.png'; path = write(name, image=image)
                previews.append((name, sha(path)))
            meta = dict(display_name=Path(asset['path']).name, content_type='video/mp4', byte_size=asset['bytes'],
                        duration_s=actual['duration_s'], frame_count=actual['frame_count'], fps=float(actual['fps']), variable_fps=False,
                        width=actual['width'], height=actual['height'], codec=actual['codec'], has_audio=actual['has_audio'],
                        poster_path=previews[0][0], poster_sha256=previews[0][1], tail_path=previews[1][0], tail_sha256=previews[1][1])
            db.execute('INSERT INTO video_media VALUES (?,?,?,?)', (identity, asset['sha256'], relative, encode(meta)))
        return dict(db.execute(f'SELECT * FROM {table} WHERE id=?', (identity,)).fetchone())

    def apply(self, cut_id, token, command):
        created = []
        with self.repository.lock:
            def action(state):
                record = self._get(cut_id, token)
                if record['revision'] != command.expected_revision: raise StoreError('stage_stale', 'Riapri l’anteprima Stage.', 409)
                db = self.repository._transaction_db
                for table in ['jobs', 'assistance_jobs']:
                    if db.execute(f"SELECT 1 FROM {table} WHERE json_extract(data,'$.status') IN ('queued','running') LIMIT 1").fetchone():
                        raise StoreError('stage_busy', 'Attendi il termine dei lavori prima di importare da Stage.', 409)
                plan = self._plan(record, state, command)
                if plan.get('already_imported'): raise StoreError('stage_already_imported', 'Questo pacchetto Stage è già importato. Nessun duplicato creato.', 409)
                if command.plan_hash != plan['plan_hash']: raise StoreError('stage_stale', 'Il piano Stage è cambiato. Verifica di nuovo l’anteprima.', 409)
                if plan['blockers']: raise StoreError('stage_blocked', '\n'.join(plan['blockers']), 422)
                self.repository._registered(state, command.input)
                # The command carries all current local fields; only reviewed guides change.
                raw = plan['_input']; references = plan['_references']
                for kind, reference, asset, key in plan['_updates']:
                    media = self._register(db, record, asset, created)
                    if kind == 'image':
                        old = db.execute('SELECT project_id,revision FROM project_references WHERE id=?', (reference['id'],)).fetchone()
                        if old and old['project_id'] != state['project_id']: raise StoreError('stage_invalid', 'Riferimento Stage di un altro progetto.', 422)
                        if old:
                            db.execute('UPDATE project_references SET media_id=?,revision=revision+1 WHERE id=?', (media['id'], reference['id']))
                            revision = old['revision'] + 1
                        else:
                            from app.repository import encode
                            db.execute('INSERT INTO project_references VALUES (?,?,?,1,?)', (reference['id'], state['project_id'], encode(self.repository._reference_data(reference)), media['id']))
                            state['picture_ids'].append(reference['id']); revision = 1
                        state.setdefault('media_bindings', {})[reference['id']] = dict(id=media['id'], sha256=media['sha256'])
                        state.setdefault('reference_revisions', {})[reference['id']] = revision
                    else:
                        reference['media_id'] = media['id']
                        if 'semantic_map' in references[key]:
                            references[key]['semantic_media_id'] = media['id']
                        if reference['id'] not in state.setdefault('video_ids', []): state['video_ids'].append(reference['id'])
                    references[key]['content_hash'] = digest(content(reference))
                from app.repository import now
                prior = self._preview(record, state)['description_previous' if command.mode == 'description' else 'previous'] or {}
                remembered_mappings = copy.deepcopy(prior.get('mappings', {}))
                remembered_mappings.update({identity: dict(subject=n, unit_id=state['unit_bindings'][str(n)]) for identity, n in command.mappings.items()})
                receipt = dict(export_id=record['manifest']['export_id'], package_sha256=record['package_sha256'], origin=origin_key(record['manifest']),
                               mode=command.mode,
                               export_fingerprint=digest(record['manifest']),
                               producer=record['manifest']['producer'], imported_at=now(), cut_id=state['id'], references=references,
                               mappings=remembered_mappings,
                               scene_objects={identity: choice.model_dump() for identity, choice in command.scene_objects.items()},
                               full_action={r['id']: dict(media_id=r['media_id'], duration_s=r['duration_s'], tolerance_s=1 / float(record['media'][a['id']]['fps']))
                                            for kind, r, a, _ in plan['_updates'] if kind == 'video'})
                extensions = record['manifest'].get('extensions', {})
                if 'stage.object_structure' in extensions:
                    receipt['object_structure'] = copy.deepcopy(extensions['stage.object_structure'])
                    receipt['source_scene_objects'] = copy.deepcopy(extensions.get('stage.scene_objects', []))
                if 'stage.light' in extensions:
                    receipt['light'] = copy.deepcopy(extensions['stage.light'])
                if group_warnings(record):
                    receipt['group_warnings'] = group_warnings(record)
                description_warnings = [w for w in (record['description'] or {}).get('limitations', []) if not w['blocking']]
                if description_warnings:
                    receipt['description_warnings'] = copy.deepcopy(description_warnings)
                if command.mode == 'description': receipt['description'] = plan['_description']
                elif plan.get('_request_base'): receipt['request_base'] = plan['_request_base']
                raw.setdefault('stage_imports', []).append(receipt)
                state['draft_input'] = raw; state['state'] = 'draft'
            try:
                return self.repository._command('stage_import', cut_id, command, action)[0]
            except Exception:
                for path in reversed(created): path.unlink(missing_ok=True)
                raise
