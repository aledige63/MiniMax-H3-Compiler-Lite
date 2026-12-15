"""Read and compose Stage's autonomous description without an AI call."""
import re

from app.stage_package import read_json, fail, plain

SECTIONS = {'composition', 'action', 'camera'}
MAX_TEXT = 10000


def text_value(value):
    if (not isinstance(value, str) or not value or len(value) > MAX_TEXT
            or any(ord(c) < 32 and c not in '\n\t' for c in value)
            or any(c in value for c in '<>{}') or '[[' in value
            or re.search(r'\[(?:Shot|s\d|d\d)\b', value, re.I)):
        fail('La descrizione Stage contiene testo o marcatori non validi.')
    return value


def inspect_description(record):
    """Invalid optional descriptions disable text mode, not the existing media path."""
    extension = record['manifest'].get('extensions', {}).get('stage.scene_description')
    if extension is None:
        return None
    if not isinstance(extension, dict) or type(extension.get('version')) is not int or extension['version'] != 1:
        fail('Versione della descrizione Stage non supportata.')
    asset = record['assets'].get(extension.get('asset_id'))
    if not asset or asset['kind'] != 'json' or asset['mime_type'] != 'application/json' or asset['bytes'] > 256 * 1024:
        fail('Asset JSON della descrizione Stage assente o oltre 256 KiB.')
    data = read_json((record['folder'] / asset['path']).read_bytes())
    if (not isinstance(data, dict) or data.get('format') != 'stage-scene-description'
            or type(data.get('schema_version')) is not int or data['schema_version'] != 1
            or data.get('language') != 'English' or type(data.get('duration_s')) not in (int, float)
            or data['duration_s'] != record['manifest']['timeline']['scene_duration_s']):
        fail('Formato, lingua o durata della descrizione Stage non validi.')
    figures = {f['id'] for f in record['manifest']['figures']}
    objects = {o['id'] for o in record['manifest'].get('extensions', {}).get('stage.scene_objects', [])}
    parts = data.get('parts')
    if not isinstance(parts, list) or not 1 <= len(parts) <= 512:
        fail('La descrizione Stage deve avere da 1 a 512 parti.')
    figure_ids, object_ids = [], []
    previous = None
    for part in parts:
        if not isinstance(part, dict) or part.get('section') not in SECTIONS:
            fail('Sezione della descrizione Stage non supportata.')
        if previous and part['section'] != previous['section'] and not (previous['kind'] == 'text' and previous['text'].endswith('\n')):
            fail('Le sezioni Stage devono separare frasi complete.')
        kind = part.get('kind')
        if kind == 'text': text_value(part.get('text'))
        elif kind == 'figure':
            if part.get('figure_id') not in figures: fail('Figura della descrizione Stage sconosciuta.')
            if part['figure_id'] not in figure_ids: figure_ids.append(part['figure_id'])
        elif kind == 'scene_object':
            if part.get('object_id') not in objects: fail('Oggetto della descrizione Stage sconosciuto.')
            text_value(part.get('text_en'))
            if part['object_id'] not in object_ids: object_ids.append(part['object_id'])
        else: fail('Tipo di parte della descrizione Stage non supportato.')
        previous = part
    if (extension.get('figure_ids') != figure_ids or extension.get('scene_object_ids') != object_ids
            or type(data.get('includes_camera')) is not bool
            or data['includes_camera'] != any(p['section'] == 'camera' for p in parts)):
        fail('Indici o dichiarazione camera della descrizione Stage incoerenti.')
    limitations = data.get('limitations')
    if not isinstance(limitations, list) or len(limitations) > 512: fail('Limitazioni Stage non valide.')
    for item in limitations:
        if not isinstance(item, dict) or item.get('section') not in SECTIONS or type(item.get('blocking')) is not bool:
            fail('Gravità o sezione della limitazione Stage non valida.')
        plain(item.get('code'), 'Codice limitazione', 120)
        text_value(item.get('text_en'))
        if item.get('figure_id') is not None and item['figure_id'] not in figures: fail('Figura della limitazione sconosciuta.')
        if item.get('object_id') is not None and item['object_id'] not in objects: fail('Oggetto della limitazione sconosciuto.')
        if item['code'] == 'group_part_moves':
            group = next((o for o in record['manifest'].get('extensions', {}).get('stage.scene_objects', []) if o['id'] == item.get('object_id')), None)
            if (not group or group.get('object_type') != 'group' or group.get('parts_move_during_shot') is not True
                    or item['section'] != 'composition' or item['blocking']):
                fail('La limitazione sui membri in movimento non corrisponde al gruppo Stage.')
    for group in record['manifest'].get('extensions', {}).get('stage.scene_objects', []):
        if group.get('parts_move_during_shot') is True and sum(l['code'] == 'group_part_moves' and l.get('object_id') == group['id'] for l in limitations) != 1:
            fail('Serve una sola limitazione group_part_moves per ogni gruppo Stage con membri in movimento.')
    expected = 'incomplete' if any(l['blocking'] for l in limitations) else 'approximate' if limitations else 'complete'
    if data.get('completeness') != expected: fail('Completezza e limitazioni Stage incoerenti.')
    if extension.get('text_asset_id') is not None:
        txt = record['assets'].get(extension['text_asset_id'])
        if not txt or txt['kind'] != 'text': fail('TXT di consultazione Stage non valido.')
    # Validate the composed length before and after the actual Subject mapping.
    original_length = sum(len(p['text']) if p['kind'] == 'text' else len(p['text_en']) if p['kind'] == 'scene_object'
                          else len(next(f.get('name') or f['guide_label'] for f in record['manifest']['figures'] if f['id'] == p['figure_id'])) for p in parts)
    if original_length > MAX_TEXT: fail('La descrizione Stage supera 10.000 caratteri.')
    return data


def group_warnings(record):
    """Use explicit manifest flags even when optional text mode is unavailable."""
    limitations = (record.get('description') or {}).get('limitations', [])
    result = []
    for group in record['manifest'].get('extensions', {}).get('stage.scene_objects', []):
        if group.get('parts_move_during_shot') is not True: continue
        item = next((l for l in limitations if l['code'] == 'group_part_moves' and l.get('object_id') == group['id']), None)
        fallback = dict(code='group_part_moves', section='composition', blocking=False, object_id=group['id'],
                        text_en=f'A piece of "{group["name"]}" moves during the shot: its size and description refer to the opening (time 0) only, not to its later positions.')
        result.append(dict(item or fallback, name=group['name'], source='description' if item else 'manifest'))
    return result


def selected_parts(description, include_camera):
    return [p for p in description['parts'] if include_camera or p['section'] != 'camera']


def compose(description, mappings, include_camera):
    output = []
    for part in selected_parts(description, include_camera):
        if part['kind'] == 'text': output.append(part['text'])
        elif part['kind'] == 'scene_object': output.append(part['text_en'])
        else: output.append(f'<Subject {mappings[part["figure_id"]]}>')
    text = ''.join(output).rstrip('\n')
    if not text.strip() or len(text) > MAX_TEXT: fail('La descrizione composta deve contenere da 1 a 10.000 caratteri.')
    return text


def compose_request(description, mappings, human_subjects=(), existing_objects=(), motion=False, include_camera=False):
    """Base request from declared composition/action, never inferred from pixels.

    Only the exact seated proxy preset is relaxed for human motion guides.
    Custom poses, support contacts, presence and timed actions remain verbatim.
    """
    text = compose(description, mappings, include_camera)
    if motion:
        for number in human_subjects:
            text = text.replace(
                f'<Subject {number}> starts in this pose: seated upright with their knees bent at a right angle, '
                'both feet on the floor and their arms lowered at their sides, sitting on ',
                f'<Subject {number}> starts seated upright with both feet on the floor, sitting on ')
    # A proxy's standard dimensions do not size furniture in a separate photo.
    for name in existing_objects:
        text = re.sub(r'(The ' + re.escape(name) + r') \(about [\d.]+ m long, [\d.]+ m wide and [\d.]+ m tall\)( is in [^\n]+)', r'\1\2', text)
    return text


def validate_edit(text, subjects, picture_slots=()):
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
        fail('La proposta modificata deve contenere da 1 a 10.000 caratteri.')
    for number in re.findall(r'<Subject (\d+)>', text):
        if int(number) not in subjects or number != str(int(number)): fail('La proposta contiene un Subject non associato.')
    remaining = re.sub(r'<Subject \d+>', 'subject', text)
    for number in re.findall(r'<Picture (\d+)>', remaining):
        if int(number) not in picture_slots or number != str(int(number)): fail('La proposta contiene un’immagine di sfondo non disponibile.')
    remaining = re.sub(r'<Picture \d+>', 'environment picture', remaining)
    text_value(remaining)
    return text
