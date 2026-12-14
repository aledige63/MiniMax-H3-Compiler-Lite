"""Note di regia: traduzioni obbligatorie, associate all'evento sorgente."""
import re
from app.shots import shot_cues


def camera_note_entries(data):
    cameras = {block.id: block.camera for block in data.camera_blocks}
    if data.camera and data.camera.active:
        cameras['main'] = data.camera
    cameras.update({cue['id']: cue['preset'].camera for cue in
        shot_cues(data.request, data.shot_presets, data.declared_duration_s) if cue['preset']})
    return {key: camera for key, camera in cameras.items() if camera.notes.strip()}


def camera_note_context(data):
    constraints = camera_note_constraints(data)
    return {key: dict(text=camera.notes, **({'literal_translation_en': constraints[key]} if key in constraints else {}), camera={field: value for field, value in
        camera.context().items() if field != 'notes'})
        for key, camera in camera_note_entries(data).items()}


def camera_note_constraints(data):
    """A known stop-condition fragment cannot authorize unselected camera motion."""
    result = {}
    for key, camera in camera_note_entries(data).items():
        if camera.movement not in {None, 'static'}:
            continue
        match = re.fullmatch(r'\s*fino a quando\s+(?:<Subject ([1-9][0-9]*)>|Subject ([1-9][0-9]*))\s+si ferma\.?\s*', camera.notes, re.I)
        if match:
            result[key] = f'Until <Subject {match[1] or match[2]}> stops.'
    return result
