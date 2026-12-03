"""Note di regia: traduzioni obbligatorie, associate all'evento sorgente."""
from app.shots import shot_cues


def camera_note_entries(data):
    cameras = {block.id: block.camera for block in data.camera_blocks}
    if data.camera and data.camera.active:
        cameras['main'] = data.camera
    cameras.update({cue['id']: cue['preset'].camera for cue in
        shot_cues(data.request, data.shot_presets, data.declared_duration_s) if cue['preset']})
    return {key: camera for key, camera in cameras.items() if camera.notes.strip()}


def camera_note_context(data):
    return {key: dict(text=camera.notes, camera={field: value for field, value in
        camera.context().items() if field != 'notes'})
        for key, camera in camera_note_entries(data).items()}
