"""Regia ancorata alla richiesta: confini certi, traduzione nella stessa chiamata."""
import re

from pydantic import Field, model_validator
from pydantic_core import PydanticCustomError

from app.direction import CameraDirection, DirectionDTO, camera_instruction
from app.camera_optics import validate_focus
from app.shots import TIME_PREFIX, marked_request, shot_cues

CAMERA_BLOCK = re.compile(r'\[\[regia:(c[1-9][0-9]*)\]\]')
SEGMENT_EVENT = re.compile(r'\{\{segment:(r[1-9][0-9]*)\}\}')
BOUNDARY = re.compile(CAMERA_BLOCK.pattern + r'|\{\{shot:(s[1-9][0-9]*)\}\}')
NUMBER_WORDS = {
    word: number
    for words in [
        'zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti',
        'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty',
    ]
    for number, word in enumerate(words.split())
} | {'un': 1, 'una': 1, 'a': 1}
WORD_NUMBER = '(?:' + '|'.join(sorted(NUMBER_WORDS, key=len, reverse=True)) + ')'
RELATIVE_TIME = re.compile(r'\b(?:dopo|after)\s+(?P<time>\d+(?:[.,]\d+)?|' + WORD_NUMBER + r')\s*(?:second[oi]|seconds?|s)\s*[,;:\-]?\s*$', re.IGNORECASE)
WORD_ABSOLUTE_TIME = re.compile(r'\b(?:(?:a|at)\s+(?P<time>' + WORD_NUMBER + r')\s+(?:second[oi]|seconds?|s)|al\s+secondo\s+(?P<index>' + WORD_NUMBER + r'))\s*[,;:\-]?\s*$', re.IGNORECASE)


def camera_timing(text, duration):
    """Solo prefissi temporali espliciti immediatamente prima di un blocco.

    Non dedurre tempi dalle azioni né convertire intervalli relativi in assoluti.
    """
    relative = RELATIVE_TIME.search(text)
    timing = relative or TIME_PREFIX.search(text) or WORD_ABSOLUTE_TIME.search(text)
    if timing is None:
        return text, {}
    value = (timing.groupdict().get('time') or timing.groupdict()['index']).casefold().replace(',', '.')
    if ':' in value:
        minutes, seconds = value.split(':')
        if float(seconds) >= 60:
            raise PydanticCustomError('direction_error', 'Usa tempi nel formato minuti:secondi.millisecondi.')
        seconds = int(minutes) * 60 + float(seconds)
    else:
        seconds = float(NUMBER_WORDS[value]) if value in NUMBER_WORDS else float(value)
    if seconds >= (duration if duration is not None else 15):
        raise PydanticCustomError('direction_error', 'Il tempo del blocco Regia deve precedere la fine del cut.')
    field = 'delay_s' if relative else 'at_s'
    unit = 'second' if seconds == 1 else 'seconds'
    phrase = f'After {seconds:g} {unit}, ' if relative else f'At {seconds:g} {unit}, '
    return text[:timing.start()], {field:seconds, 'timing_en':phrase}


class CameraBlock(DirectionDTO):
    id: str = Field(pattern=r'^c[1-9][0-9]*$')
    camera: CameraDirection

    @model_validator(mode='after')
    def local_camera(self):
        if not self.camera.active:
            raise ValueError('Scegli almeno un’impostazione per il blocco Regia.')
        if self.camera.placement != 'as_requested' or self.camera.dialogue_id is not None:
            raise ValueError('La posizione del blocco nella richiesta determina quando applicare la regia.')
        return self


def validate_camera_blocks(data):
    ids = [block.id for block in data.camera_blocks]
    markers = CAMERA_BLOCK.findall(data.request)
    if len(set(ids)) != len(ids) or len(set(markers)) != len(markers):
        raise PydanticCustomError('direction_error', 'Ogni blocco Regia deve avere un identificatore univoco. Inserisci una copia dal popup.')
    if set(ids) != set(markers) or '[[regia:' in CAMERA_BLOCK.sub('', data.request):
        raise PydanticCustomError('direction_error', 'Un blocco Regia è mancante, incompleto o senza impostazioni. Riaprilo oppure rimuovilo dalla richiesta.')
    if not ids:
        return
    if data.camera and data.camera.active:
        raise PydanticCustomError('direction_error', 'Scegli i blocchi nella richiesta oppure la regia generale. Il popup permette di sostituire esplicitamente la regia generale.')
    subjects = {unit.subject for unit in data.included_units}
    known = {f'<Subject {n}>' for n in subjects}
    known |= {f'<Picture {p.slot}>' for p in data.active_pictures}
    known |= {v.token for v in data.active_videos} | {a.token for a in data.audio_references}
    guided_camera = any(v.role in {'camera', 'camera_and_subject_motion'} for v in data.active_video_guides)
    for block in data.camera_blocks:
        validate_focus(block.camera, {u.subject: u for u in data.included_units})
        if block.camera.subject is not None and block.camera.subject not in subjects:
            raise PydanticCustomError('direction_error', 'Il blocco Regia {block} richiama un Subject rimosso o escluso.', {'block': block.id})
        if set(re.findall(r'<[^>]*>', block.camera.notes)) - known:
            raise PydanticCustomError('direction_error', 'Le note del blocco Regia {block} richiamano riferimenti non disponibili.', {'block': block.id})
        if guided_camera and block.camera.movement:
            raise PydanticCustomError('direction_error', 'Scegli il movimento dei blocchi Regia oppure la guida Video camera; inquadratura e angolazione restano combinabili.')
    request_segments(data)  # Controllare anche i tempi espliciti prima dell'inferenza.
    if focus_duration_exceeds(data, data.declared_duration_s or 15):
        raise PydanticCustomError('direction_error', 'Il cambio di fuoco deve terminare entro la durata utile del cut. Rivedi inizio e durata.')


def focus_duration_exceeds(data, duration):
    cameras = {block.id: block.camera for block in data.camera_blocks}
    if data.camera and data.camera.focus and data.camera.focus.duration_s is not None:
        if data.camera.focus.duration_s > duration:
            return True
    minimum_start = 0
    for segment in request_segments(data):
        for event in segment['events']:
            if 'shot_id' in event:
                minimum_start = event['at_s']
            elif 'camera_id' in event:
                if 'at_s' in event:
                    minimum_start = event['at_s']
                elif 'delay_s' in event:
                    minimum_start += event['delay_s']
                focus = cameras[event['camera_id']].focus
                if focus and focus.duration_s is not None and minimum_start + focus.duration_s > duration:
                    return True
    return False


def request_segments(data):
    """Ogni confine deriva dal testo sorgente, mai dalla posizione scelta dal LLM."""
    if not data.camera_blocks:
        return []
    cues = shot_cues(data.request, data.shot_presets, data.declared_duration_s)
    request = marked_request(data.request, cues)
    blocks = {block.id: block.camera for block in data.camera_blocks}
    shots = {cue['id']: cue for cue in cues}
    segments = []
    previous = 0
    pending = []
    for boundary in BOUNDARY.finditer(request):
        text = request[previous:boundary.start()]
        timing = {}
        if boundary[1]:
            text, timing = camera_timing(text, data.declared_duration_s)
        if text.strip():
            segments.append(dict(id=f'r{len(segments)+1}', text=text, events=pending))
            pending = []
        # Confini adiacenti, ad esempio Shot e Regia, precedono lo stesso testo.
        # Conservare tutti gli eventi in ordine, senza chiedere prosa per un
        # intervallo vuoto artificiale e senza cancellare scelte dell'utente.
        pending.append({'camera_id': boundary[1], **timing} if boundary[1] else {'shot_id': boundary[2]})
        previous = boundary.end()
    segments.append(dict(id=f'r{len(segments)+1}', text=request[previous:], events=pending))
    for segment in segments:
        for event in segment['events']:
            camera = blocks.get(event.get('camera_id'))
            if camera:
                event['camera'] = camera.context()
            cue = shots.get(event.get('shot_id'))
            if cue:
                event['at_s'] = cue['at_s']
                if cue['preset']:
                    event['camera'] = cue['preset'].camera.context()
    return segments


def expand_request_segments(data, narrative, error, camera_notes_en=None):
    segments = request_segments(data)
    if not segments:
        return narrative
    events = list(SEGMENT_EVENT.finditer(narrative))
    if [event[1] for event in events] != [segment['id'] for segment in segments] or not narrative.startswith('{{segment:r1}}'):
        raise error('Il modello ha omesso, duplicato o spostato un tratto della richiesta con blocchi Regia. Ricompila il prompt.')
    if re.search(r'\{\{(?:shot|camera):', narrative):
        raise error('Con i blocchi Regia, camera e Shot sono inseriti dal programma ai confini della richiesta.')
    blocks = {block.id: block.camera for block in data.camera_blocks}
    for index, event in enumerate(events):
        content = narrative[event.end():events[index+1].start() if index+1 < len(events) else len(narrative)]
        if segments[index]['text'].strip() and not content.strip():
            raise error('Il modello ha omesso il contenuto di un tratto della richiesta. Ricompila il prompt.')
        if not segments[index]['text'].strip():
            prose = re.sub(r'\{\{(?:guide|dialogue):[^{}]+\}\}', '', content).strip()
            if prose:
                raise error('Il modello ha aggiunto azioni in un tratto vuoto della richiesta. Ricompila il prompt.')
    by_id = {segment['id']: segment for segment in segments}

    def instruction(match):
        segment = by_id[match[1]]
        instructions = []
        for event in segment['events']:
            if 'shot_id' in event:
                instructions.append('{{shot:' + event['shot_id'] + '}}')
            elif 'camera_id' in event:
                key = event['camera_id']
                camera = blocks[key]
                wording = camera_instruction(camera)
                if event.get('timing_en') and (camera.framing or camera.angle or camera.movement or camera.subject):
                    wording = wording[0].lower() + wording[1:]
                phrases = [wording, (camera_notes_en or {}).get(key, '')]
                instructions.append(event.get('timing_en','') + ' '.join(phrase for phrase in phrases if phrase))
        return ' '.join(instructions)
    return SEGMENT_EVENT.sub(instruction, narrative).strip()
