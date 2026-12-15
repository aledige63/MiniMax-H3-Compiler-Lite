"""Optional, authenticated source coverage. Never interprets model prose or pixels."""
import copy
import hashlib
import math

from app.stage_package import read_json, fail, plain
from app.stage_description import compose
from app.store import StoreError, digest


REFERENCES = {
    'own_body': "left/right of the figure's own body",
    'frame': 'position in the video frame (left, center, right)',
    'camera_at_interval_start': 'toward/away from and left/right of the camera at the start of the interval',
    'opening_view': 'foreground/background and left/right as seen in the opening frame',
    'subject_facing': 'where the camera stands relative to the way the subject faces',
    'world_vertical': 'up/down along the world vertical axis',
}
CONVENTIONS = {
    'time': 'seconds of the exported timeline, from 0; rounded to 0.1 s as in the texts',
    'identity': 'two expressions share a fact id only when subject, time, property, value and reference are all equal; a different value is a different fact',
    'coverage': 'segments[].fact_ids lists every fact the segment expresses; content the map does not model is listed as an "unmodeled_content" fact of that source, so such a segment is never fully covered by the other source',
    'utf8_byte_range': '[start_byte, end_byte) in the exact guide file declared in sources; a segment is one line and owns the line break that ends it',
    'part_range': '[part_start, part_end) in the parts array of the scene description declared in sources; a segment is one sentence and owns the line break that ends it',
    'references': REFERENCES,
    'units': 'distances in meters, angles in degrees, focal lengths in millimeters (full-frame equivalent), speeds in m/s',
}
# Unknown fields/topics/properties/references are valid metadata, never deletion evidence.
PROPERTIES = {
    'shot_format': {'duration_s', 'aspect_ratio', 'cuts'},
    'opening': {'angle', 'dutch_roll_deg', 'focal_mm', 'facing', 'frame_presence', 'frame_side', 'shot_size', 'start_motion', 'view_side'},
    'final_framing': {'angle', 'dutch_roll_deg', 'focal_mm', 'facing', 'frame_presence', 'frame_side', 'shot_size', 'view_side'},
    'camera_move': {'motion', 'truck', 'easing', 'stability'},
    'posture': {'pose', 'pose_static', 'support'},
    'props': {'represents', 'size_m', 'frame_side'},
    'subject_path': {'depth_direction', 'lateral_direction', 'distance_depth', 'distance_lateral', 'speed_mps', 'easing'},
    'turn': {'turn', 'easing'}, 'still': {'motion'},
}
FACT_FIELDS = {'id', 'topic', 'figure_ids', 'object_ids', 'time_scope', 'time_s', 'start_s', 'end_s', 'property', 'value', 'reference'}


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def bounded_list(value, maximum, nonempty=True):
    if not isinstance(value, list) or not (int(nonempty) <= len(value) <= maximum):
        fail('Elenco della mappa semantica Stage non valido.')
    return value


def identities(value, allowed):
    bounded_list(value, 512, False)
    if any(not isinstance(v, str) or v not in allowed for v in value) or len(set(value)) != len(value):
        fail('Riferimenti della mappa semantica Stage non validi.')


def validate_map(data, sources, guide_id, description_id, guide, description, figures, objects, duration):
    """Strict v1 selectors and full coverage; unknown semantics remain protected."""
    if (not isinstance(data, dict) or data.get('format') != 'stage-semantic-map'
            or type(data.get('schema_version')) is not int or data['schema_version'] != 1
            or data.get('conventions') != CONVENTIONS):
        fail('Formato, versione o convenzioni della mappa semantica Stage non supportati.')
    declared = bounded_list(data.get('sources'), 2)
    if len(declared) != 2 or any(not isinstance(s, dict) for s in declared):
        fail('Servono le due fonti originali della mappa semantica Stage.')
    if {s.get('asset_id') for s in declared if isinstance(s.get('asset_id'), str)} != {guide_id, description_id}:
        fail('Fonti della mappa semantica Stage incoerenti.')
    for source in declared:
        if source != {k: sources[source['asset_id']][k] for k in ('asset_id', 'path', 'sha256')}:
            fail('Percorso o hash delle fonti semantiche Stage non corrispondenti al manifest.')
    facts = {}
    for fact in bounded_list(data.get('facts'), 512):
        if not isinstance(fact, dict): fail('Fatto semantico Stage non valido.')
        identity = plain(fact.get('id'), 'ID fatto semantico', 250)
        if identity in facts: fail('ID fatto semantico Stage duplicato.')
        plain(fact.get('topic'), 'Tema semantico', 120)
        plain(fact.get('property'), 'Proprietà semantica', 120)
        if 'value' not in fact or fact['value'] is None: fail('Valore del fatto semantico Stage assente.')
        identities(fact.get('figure_ids'), figures); identities(fact.get('object_ids'), objects)
        scope = fact.get('time_scope')
        keys = {'instant': {'time_s'}, 'interval': {'start_s', 'end_s'}, 'throughout': set()}.get(scope)
        if keys is None or {k for k in ('time_s', 'start_s', 'end_s') if k in fact} != keys:
            fail('Scope temporale semantico Stage non valido.')
        for key in keys:
            value = fact[key]
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= duration:
                fail('Tempo semantico Stage fuori dalla timeline.')
        if scope == 'interval' and fact['start_s'] >= fact['end_s']: fail('Intervallo semantico Stage vuoto.')
        if 'reference' in fact: plain(fact['reference'], 'Riferimento spaziale semantico', 120)
        facts[identity] = fact
    guide_bytes = guide.encode('utf-8')
    line_ranges, cursor = [], 0
    for line in guide_bytes.splitlines(keepends=True):
        line_ranges.append((cursor, cursor + len(line))); cursor += len(line)
    parts = description['parts']
    boundaries = [0] + [i + 1 for i, p in enumerate(parts) if p['kind'] == 'text' and p['text'].endswith('\n')]
    if boundaries[-1] != len(parts): boundaries.append(len(parts))
    part_ranges = list(zip(boundaries, boundaries[1:]))
    expected = {guide_id: line_ranges, description_id: part_ranges}
    positions = {guide_id: 0, description_id: 0}; ids = set()
    for segment in bounded_list(data.get('segments'), 1024):
        if not isinstance(segment, dict) or set(segment) != {'id', 'asset_id', 'selector', 'fact_ids'}: fail('Segmento semantico Stage non valido.')
        identity = plain(segment.get('id'), 'ID segmento semantico', 250)
        if identity in ids: fail('ID segmento semantico Stage duplicato.')
        ids.add(identity)
        asset_id = segment.get('asset_id')
        if not isinstance(asset_id, str) or asset_id not in positions: fail('Fonte del segmento Stage sconosciuta.')
        selector = segment.get('selector')
        kind, start, end = ('utf8_byte_range', 'start_byte', 'end_byte') if asset_id == guide_id else ('part_range', 'part_start', 'part_end')
        if (not isinstance(selector, dict) or set(selector) != {'type', start, end} or selector.get('type') != kind
                or type(selector[start]) is not int or type(selector[end]) is not int):
            fail('Selettore semantico Stage non valido.')
        position = positions[asset_id]
        if position >= len(expected[asset_id]) or (selector[start], selector[end]) != expected[asset_id][position]:
            fail('I segmenti semantici Stage devono coprire righe e frasi intere, in ordine e senza buchi.')
        positions[asset_id] += 1
        bounded_list(segment.get('fact_ids'), 512)
        identities(segment['fact_ids'], facts)
    if any(positions[k] != len(v) for k, v in expected.items()): fail('Copertura semantica Stage incompleta.')
    return facts


def inspect_semantic_map(record):
    extension = record['manifest'].get('extensions', {}).get('stage.semantic_map')
    if extension is None: return None
    if not isinstance(extension, dict) or type(extension.get('version')) is not int or extension['version'] != 1:
        fail('Versione della mappa semantica Stage non supportata.')
    identity = extension.get('asset_id')
    asset = record['assets'].get(identity) if isinstance(identity, str) else None
    if not asset or asset['kind'] != 'json' or asset['mime_type'] != 'application/json' or asset['bytes'] > 256 * 1024:
        fail('Asset della mappa semantica Stage assente o oltre 256 KiB.')
    if record.get('description') is None: fail('La mappa semantica richiede una descrizione Stage valida.')
    raw = (record['folder'] / asset['path']).read_bytes()
    data = read_json(raw)
    description_id = record['manifest']['extensions']['stage.scene_description']['asset_id']
    videos = [g for g in record['manifest']['guides'] if record['assets'][g['asset_id']]['kind'] == 'video']
    if len(videos) != 1 or not videos[0].get('prompt_asset_id'): fail('Fonte Video della mappa semantica Stage non supportata.')
    guide_id = videos[0]['prompt_asset_id']
    guide = record['texts'][guide_id]
    sources = {i: dict(asset_id=i, path=record['assets'][i]['path'], sha256=record['assets'][i]['sha256']) for i in (guide_id, description_id)}
    validate_map(data, sources, guide_id, description_id, guide, record['description'],
                 {f['id'] for f in record['manifest']['figures']},
                 {o['id'] for o in record['manifest'].get('extensions', {}).get('stage.scene_objects', [])},
                 record['manifest']['timeline']['scene_duration_s'])
    return dict(data=data, sha256=asset['sha256'], guide_asset_id=guide_id,
                sources=sources, source_json=raw.decode('utf-8'))


def supported(fact):
    if (set(fact) - FACT_FIELDS or fact['property'] not in PROPERTIES.get(fact['topic'], set())
            or ('reference' in fact and fact['reference'] not in REFERENCES)):
        return False
    prop, value = fact['property'], fact['value']
    numeric = lambda v: type(v) in (int, float) and math.isfinite(v)
    if prop in {'duration_s', 'dutch_roll_deg', 'focal_mm', 'speed_mps'}: return numeric(value)
    if prop == 'pose_static': return type(value) is bool
    shapes = {'pose': {'posture': str, 'pose_en': str}, 'size_m': {'length': numeric, 'width': numeric, 'height': numeric},
              'turn': {'angle_deg': numeric, 'direction': str}, 'truck': {'direction': str, 'distance_m': numeric},
              'distance_depth': {'direction': str, 'distance_m': numeric}, 'distance_lateral': {'direction': str, 'distance_m': numeric}}
    if prop in shapes:
        shape = shapes[prop]
        return (isinstance(value, dict) and set(value) == set(shape)
                and all(isinstance(value[k], check) if check is str else check(value[k]) for k, check in shape.items()))
    return isinstance(value, str)


def protected_facts(description, semantic, description_id):
    """Use declared limitation scope, never infer certainty from English prose."""
    facts = {f['id']: f for f in semantic['facts']}
    protected = set()
    for segment in semantic['segments']:
        if segment['asset_id'] != description_id: continue
        selector = segment['selector']
        parts = description['parts'][selector['part_start']:selector['part_end']]
        selected = [facts[i] for i in segment['fact_ids']]
        figures = {p['figure_id'] for p in parts if p['kind'] == 'figure'} | {i for f in selected for i in f['figure_ids']}
        objects = {p['object_id'] for p in parts if p['kind'] == 'scene_object'} | {i for f in selected for i in f['object_ids']}
        for limitation in description['limitations']:
            code = limitation['code']
            if (code not in {'frame_change_depends_on_camera', 'camera_subject_relation_approximate'}
                    and not any(p['section'] == limitation['section'] for p in parts)): continue
            if limitation.get('figure_id') and figures and limitation['figure_id'] not in figures: continue
            if limitation.get('object_id') and objects and limitation['object_id'] not in objects: continue
            if code == 'frame_change_depends_on_camera':
                affected = any(f['property'] in {'frame_presence', 'frame_presence_change', 'frame_cut'} for f in selected)
            elif code == 'camera_subject_relation_approximate':
                affected = any(f['figure_ids'] and (f.get('reference') in {'frame', 'camera_at_interval_start', 'subject_facing'}
                               or f['property'] in {'frame_presence', 'frame_presence_change', 'frame_cut', 'shot_size', 'facing'}) for f in selected)
            else:
                # Unknown limitations protect the whole matching sentence. For an
                # unscoped sentence, disjoint identity cannot be established.
                affected = True
            if affected:
                protected.update(segment['fact_ids'])
    return protected


def make_binding(record, command, source, compose_segment):
    """Snapshot exactly which description segments survive the import transforms."""
    semantic = record.get('semantic_map')
    description = record['description']
    if (not semantic or not command.base_include_camera or description['completeness'] not in {'complete', 'approximate'}
            or any(item['blocking'] for item in description['limitations'])): return None
    description_id = record['manifest']['extensions']['stage.scene_description']['asset_id']
    protected = protected_facts(description, semantic['data'], description_id)
    covered = set()
    for segment in semantic['data']['segments']:
        if segment['asset_id'] != description_id: continue
        selector = segment['selector']
        partial = record['description'] | dict(parts=record['description']['parts'][selector['part_start']:selector['part_end']])
        if protected.intersection(segment['fact_ids']): continue
        try:
            if compose(partial, command.mappings, True) == compose_segment(partial):
                covered.update(segment['fact_ids'])
        except StoreError:
            # A blank sentence or an unsupported partial composition proves nothing.
            continue
    result = dict(version=1, map_sha256=semantic['sha256'], sources=copy.deepcopy(semantic['sources']),
                  map_source=semantic['source_json'],
                  description_source=(record['folder'] / record['assets'][description_id]['path']).read_bytes().decode('utf-8'),
                  guide_asset_id=semantic['guide_asset_id'], description_asset_id=description_id,
                  request_source=source, covered_fact_ids=sorted(covered - protected),
                  protected_fact_ids=sorted(protected), description_completeness=description['completeness'],
                  mappings=[dict(figure=f['guide_label'], subject=command.mappings[f['id']]) for f in record['manifest']['figures'] if f['id'] in command.mappings])
    result['fingerprint'] = digest(result)
    return result


def retained_guide(source, binding, base, reference):
    """Return a working copy or None; offsets only ever address original UTF-8."""
    proof = binding.get('semantic_map')
    if (not isinstance(proof, dict) or not isinstance(base, dict)
            or not binding.get('semantic_media_id') or binding['semantic_media_id'] != reference.media_id): return None
    try:
        if proof.get('version') != 1 or proof.get('fingerprint') != digest({k: v for k, v in proof.items() if k != 'fingerprint'}): return None
        guide_id, desc_id = proof['guide_asset_id'], proof['description_asset_id']
        if (sha_bytes(source.encode()) != proof['sources'][guide_id]['sha256']
                or sha_bytes(proof['map_source'].encode()) != proof['map_sha256']
                or sha_bytes(proof['description_source'].encode()) != proof['sources'][desc_id]['sha256']
                or base.get('source_asset_sha256') != proof['sources'][desc_id]['sha256']
                or base.get('semantic_map_sha256') != proof['map_sha256']
                or base.get('source_text') != proof['request_source']): return None
        current = [dict(figure=m.figure, subject=m.subject) for m in reference.guidance.mappings]
        if current != proof['mappings']: return None
        semantic = read_json(proof['map_source'].encode())
        facts = {f['id']: f for f in semantic['facts']}
        covered = set(proof['covered_fact_ids']) - set(proof.get('protected_fact_ids', []))
        chunks = []
        original = source.encode()
        for segment in semantic['segments']:
            if segment['asset_id'] != guide_id: continue
            ids = segment['fact_ids']
            if segment['selector']['start_byte'] > 0 and ids and all(i in covered and supported(facts[i]) for i in ids): continue
            selector = segment['selector']
            chunks.append(original[selector['start_byte']:selector['end_byte']])
        return b''.join(chunks).decode('utf-8')
    except (StoreError, KeyError, TypeError, ValueError, UnicodeError):
        return None
