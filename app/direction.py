"""Regia dichiarata e guide: metadati brevi, nessuna inferenza o geometria dedotta."""
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_core import PydanticCustomError
from app.camera_optics import CameraOptics, CameraFocus, optics_instruction, focus_instruction, validate_focus

OPTIONS = json.loads(Path(__file__).with_name('static').joinpath('direction-options.json').read_text(encoding='utf-8'))
GUIDE_PROMPT_MAX_CHARS = OPTIONS['guide_prompt_max_chars']  # Limite del Compiler, non MiniMax.
IMAGE_GUIDE_ROLES = {'style','spatial_map','composition_previz','initial_composition','frame_anchor'}
VIDEO_GUIDE_ROLES = {'camera','subject_motion','camera_and_subject_motion'}
GUIDE_EVENT = re.compile(r'\{\{guide:((?:picture|video)_[1-9][0-9]*)\}\}(?:[ \t]*\.+)?')
CAMERA_EVENT = re.compile(r'\{\{camera:main\}\}(?:[ \t]*\.+)?')


def video_cut_usage(video, continuation_id=None):
    """An old positive activation is explicit use; absence is never exclusion."""
    if isinstance(video, dict):
        choice = video.get('cut_usage')
        identity = video.get('id')
        guidance = video.get('guidance')
        enabled = isinstance(guidance, dict) and guidance.get('enabled') is True
    else:
        choice, identity = video.cut_usage, video.id
        enabled = bool(video.guidance and video.guidance.enabled)
    if choice is not None: return choice
    return 'use' if enabled or identity == continuation_id and continuation_id is not None else None


ANGLE_MODIFIERS = {
    'eye_level': 'eye-level', 'low': 'low-angle', 'high': 'high-angle',
    'bird_eye': 'overhead', 'worm_eye': 'ground-level low-angle',
    'dutch': 'Dutch-angle', 'over_shoulder': 'over-the-shoulder', 'pov': 'point-of-view',
}
ANGLE_VIEW_SUFFIXES = {'side': ' from the side', 'three_quarter': ' from a three-quarter angle'}


def camera_shot_phrase(camera):
    """One noun phrase, with only explicitly selected framing/angle/target."""
    context = camera.context()
    modifiers = []
    if camera.movement == 'static':
        modifiers.append('static')
    viewpoint = ANGLE_VIEW_SUFFIXES.get(camera.angle, '')
    if camera.angle and not viewpoint:
        modifiers.append(ANGLE_MODIFIERS[camera.angle])
    framing = context.get('framing', 'shot')
    # Keep the anatomical limit attached to the framing, after any target.
    detail = ''
    if camera.framing == 'american':
        framing, detail = framing.split(', ', 1)
    description = (', '.join(modifiers) + ' ' if modifiers else '') + framing
    article = 'an' if description[0].lower() in 'aeiou' else 'a'
    target = f" of {context['target']}" if camera.subject else ''
    return f'{article} {description}{target}{viewpoint}' + (f', {detail}' if detail else '')


def camera_instruction(camera, *, cut=False):
    context = camera.context()
    phrases = []
    scope = {'throughout': 'Maintain the following camera setup throughout the cut.',
             'opening': 'Use the following camera setup at the opening.',
             'during_dialogue': 'Use the following camera setup during the following dialogue.'}
    if camera.placement in scope:
        phrases.append(scope[camera.placement])
    motion = ' '.join(context[key] for key in ('movement', 'amplitude', 'speed') if key in context)
    view = camera_shot_phrase(camera) if camera.framing or camera.angle or camera.movement == 'static' else None
    if cut and view:
        separator = ',' if camera.framing == 'american' else ''
        movement = f'{separator} and {motion}' if camera.movement and camera.movement != 'static' else ''
        phrases.append(f'The camera cuts to {view}{movement}.')
    else:
        if cut:
            phrases.append('The shot changes.')
        if camera.movement == 'static':
            phrases.append(f'The camera holds {view}.')
        elif camera.movement:
            if view:
                phrases.append(f'In {view}, the camera {motion}.')
            else:
                target = f", targeting {context['target']}" if camera.subject else ''
                phrases.append(f'The camera {motion}{target}.')
        elif view:
            phrases.append(f'The scene is shown in {view}.')
    if camera.subject and not view and not camera.movement:
        phrases.append(f"The camera targets {context['target']}.")
    phrases.extend(filter(None, [optics_instruction(camera.optics), focus_instruction(camera.focus)]))
    return ' '.join(phrases)


class DirectionDTO(BaseModel):
    model_config = ConfigDict(extra='forbid',frozen=True,strict=True)


class CameraDirection(DirectionDTO):
    framing: str | None = None
    angle: str | None = None
    movement: str | None = None
    amplitude: str | None = None
    speed: str | None = None
    subject: int | None = Field(default=None,ge=1)
    placement: Literal['as_requested','throughout','opening','during_dialogue','after_dialogue'] = 'as_requested'
    dialogue_id: str | None = None
    notes: str = Field(default='',max_length=1200)
    optics: CameraOptics | None = Field(default=None, exclude_if=lambda value: value is None or not value.active)
    focus: CameraFocus | None = Field(default=None, exclude_if=lambda value: value is None or not value.active)

    @model_validator(mode='after')
    def valid_choices(self):
        for key in ['framing','angle','movement','amplitude','speed']:
            value=getattr(self,key)
            if value is not None and value not in {v['value'] for v in OPTIONS[key]}:
                raise PydanticCustomError('direction_error','Scelta di regia non disponibile: {field}.',{'field':key})
        if (self.amplitude or self.speed) and (not self.movement or self.movement=='static'):
            raise PydanticCustomError('direction_error','Ampiezza e velocità richiedono un movimento, distinto dalla camera fissa.')
        if self.placement in {'during_dialogue','after_dialogue'} and not self.dialogue_id:
            raise PydanticCustomError('direction_error','Scegli la battuta a cui collegare il movimento della camera.')
        if self.dialogue_id and self.placement not in {'during_dialogue','after_dialogue'}:
            raise PydanticCustomError('direction_error','La battuta si usa soltanto per la regia durante/dopo il dialogo.')
        return self

    @property
    def active(self):
        return bool(self.framing or self.angle or self.movement or self.notes.strip()
            or self.optics and self.optics.active or self.focus and self.focus.active)

    def context(self):
        value={key:next(v['en'] for v in OPTIONS[key] if v['value']==getattr(self,key)) for key in ['framing','angle','movement','amplitude','speed'] if getattr(self,key)}
        value['placement']=self.placement
        if self.subject:value['target']=f'<Subject {self.subject}>'
        if self.dialogue_id:value['dialogue_id']=self.dialogue_id
        if self.notes.strip():value['notes']=self.notes
        if self.optics and self.optics.active:value['optics']=self.optics.model_dump(exclude_none=True)
        if self.focus and self.focus.active:value['focus']=self.focus.model_dump(exclude_none=True)
        return value


class GuideMapping(DirectionDTO):
    figure: str = Field(default='',max_length=200)
    role: Literal['figure','start','destination','camera_start','camera_direction','motion'] = 'figure'
    subject: int | None = Field(default=None,ge=1)

    @model_validator(mode='after')
    def explicit_target(self):
        if any(c in self.figure for c in '<>{}\r\n'):
            raise PydanticCustomError('guide_error','Descrivi la figura/segno della guida su una riga, senza token H3.')
        return self


class SceneProp(DirectionDTO):
    name: str = Field(min_length=1, max_length=120)
    shape: str = Field(min_length=1, max_length=200)
    relation: Literal['existing', 'additional', 'no_environment_reference']
    source_picture_id: str | None = Field(default=None, max_length=36)
    locator_en: str = Field(default='', max_length=600)
    environment_layout: Literal['adapt_to_stage'] | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode='after')
    def plain_fields(self):
        if any(any(ord(c) < 32 or c in '<>{}[]' for c in value) or re.search(r'(?:subject_definitions|summary|retention_analysis|detailed_description|overall_soundscape|non_diegetic_music)\s*:',value,re.I) for value in [self.name, self.shape, self.locator_en]):
            raise PydanticCustomError('guide_error', 'Props: usa nomi e precisazioni inglesi senza marcatori o a capo.')
        if self.relation != 'existing' and self.source_picture_id:
            raise PydanticCustomError('guide_error', 'L’immagine di sfondo appartiene solo a un prop già presente.')
        if self.relation == 'existing' and not self.source_picture_id and not self.locator_en.strip():
            raise PydanticCustomError('guide_error', 'Props: scegli l’immagine di sfondo oppure identifica in inglese l’oggetto già presente.')
        if self.environment_layout and (self.relation != 'existing' or not self.source_picture_id):
            raise PydanticCustomError('guide_error', 'L’adattamento dello sfondo richiede un prop già presente e un’immagine Ambiente esplicita.')
        return self


class GuideUsage(DirectionDTO):
    enabled: bool = False
    mappings: list[GuideMapping] = Field(default_factory=list,max_length=12)
    prompt_en: str = Field(default='',max_length=GUIDE_PROMPT_MAX_CHARS)
    anchor: Literal['first','last','keyframe'] | None = None
    at_s: float | None = Field(default=None,ge=0,le=15,allow_inf_nan=False)
    workflow: str = Field(default='',max_length=400)
    continuity_checked: bool = False
    scene_props: list[SceneProp] = Field(default_factory=list, max_length=64, exclude_if=lambda value: not value)

    @model_validator(mode='after')
    def safe_template(self):
        if self.enabled and ('{{' in self.prompt_en or re.search(r'<d>|</d>|\[Shot\s|(?:subject_definitions|summary|retention_analysis|detailed_description|overall_soundscape|non_diegetic_music)\s*:',self.prompt_en)):
            raise PydanticCustomError('guide_error','Il prompt guida non può contenere dialoghi, nuove sezioni, shot o segnaposto riservati.')
        if self.enabled and len({m.figure.strip().casefold() for m in self.mappings})!=len(self.mappings):
            raise PydanticCustomError('guide_error','Ogni figura della guida deve avere un mapping univoco.')
        return self


def guide_key(reference,kind):return f'{kind}_{reference.slot}'


def subject_motion_bindings(data):
    """Associazioni dichiarate delle sole guide Video attive, senza leggere i video."""
    bindings = {}
    for reference in data.active_video_guides:
        if reference.role not in {'subject_motion', 'camera_and_subject_motion'}:
            continue
        for mapping in reference.guidance.mappings:
            bindings.setdefault(mapping.subject, []).append((reference, mapping))
    return bindings


def guide_opening(reference):
    """Legge l'etichetta esplicita del testo guida, senza dedurne presenze o tempi."""
    if reference.role not in {'subject_motion', 'camera_and_subject_motion'}:
        return None
    for line in reference.guidance.prompt_en.splitlines():
        match = re.match(r'^\s*Opening(?:\s+(?:frame|composition))?\s*:\s*(\S.*)$', line, re.IGNORECASE)
        if match:
            return match[1].strip()
    return None


def opening_facts(text):
    """Only explicit, recognizable facts; absence of a match is not a conflict.

    This is not a semantic parser. In particular, future actions, negations
    and unknown wording must not become guessed initial facts.
    """
    text = text.lower()
    if re.search(r'\b(?:later|will|after|not yet)\b', text): return {}
    facts = {}
    outside = r'(?:out of|outside) (?:the )?frame|off[- ]screen|not visible'
    if re.search(r'\b(?:not|never)\b', text) and not re.search(outside, text): return {}
    if re.search(r'\b(?:not|never) (?:out of|outside|off[- ]screen)', text): return {}
    if re.search(outside, text): facts['presence'] = 'out_of_frame'
    elif re.search(r'\b(?:visible|in (?:the )?frame|full shot|partial view|shown|walking|walks|standing|stands|seated|sitting|sits|waiting|waits|approaches|arriving|enters)\b', text): facts['presence'] = 'in_frame'
    pose = re.search(r'\b(seated|sitting|standing|sits|stands)\b(?!\s+(?:up|down)\b)', text)
    if pose and not re.search(r'\b(?:not|never)\s+(?:\w+\s+){0,2}$', text[:pose.start()]):
        facts['pose'] = 'seated' if pose[1] in {'seated','sitting','sits'} else 'standing'
    position = re.search(r'\b(?:on|at|in) (?:the )?(center|centre|left|right)(?: side)?(?: of (?:the )?(?:frame|screen|image))?(?=[,.!?;]|$)', text)
    if position: facts['position'] = 'center' if position[1]=='centre' else position[1]
    if position: facts.setdefault('presence','in_frame')
    if re.search(r'\bfacing (?:away from|with (?:\w+ )?back to) (?:the )?camera|\bback (?:is )?(?:toward|to) (?:the )?camera', text): facts['orientation']='away'
    elif re.search(r'\bfacing (?:the )?camera', text): facts['orientation']='camera'
    if facts.get('pose') == 'seated':
        # A support surface is different from screen placement. Ignore body
        # contacts such as hands on thighs when locating the seated support.
        for support in re.finditer(r'\bon (?:the |a |an )?((?:[\w-]+ ){0,3}(?:armrest|chair|sofa|couch|bed|floor|bench|stool|cushion))(?:\b|$)', text):
            if re.search(r'\b(?:hands|hand|feet|foot)\s*(?:(?:resting|placed|supported)\s*)?$', text[:support.start()]): continue
            words = support[1].split()
            facts['support'] = 'armrest' if 'armrest' in words else 'sofa' if words[-1]=='couch' else words[-1]
            break
    return facts


def guide_opening_constraints(data, reference):
    """One initial-state view for both model context and renderer checks.

    Read Opening and start-pose declarations, never closing/outgoing states.
    New Stage receipts carry structured initial states; legacy/custom guides
    retain conservative text-based facts. No narrative is rewritten.
    """
    from app.stage_guides import request_overrides_stage
    if request_overrides_stage(data, reference):
        return {}
    opening = guide_opening(reference)
    if not opening: return {}
    mappings = reference.guidance.mappings
    def resolve(text):
        for mapping in sorted(mappings, key=lambda m:len(m.figure.strip()), reverse=True):
            text = text.replace(mapping.figure.strip(), f'<Subject {mapping.subject}>')
        return text
    opening = resolve(opening); source = resolve(reference.guidance.prompt_en)
    imported = None
    from app.stage_guides import stage_source, environment_token
    authenticated = stage_source(data, reference, 'video')
    if authenticated:
        binding = authenticated[2]
        imported = next((r for r in reversed(data.stage_imports) if any(b == binding for b in r.get('references', {}).values())), None)
    result = {}
    for mapping in mappings:
        if mapping.subject is None: continue
        token = f'<Subject {mapping.subject}>'; target = re.escape(token); facts = {}
        for clause in re.split(r'(?<=[.!?;])\s+', opening):
            at = clause.find(token)
            if at < 0: continue
            body = clause[at+len(token):].split('<Subject ',1)[0]
            prefix = clause[:at] if '<Subject ' not in clause[:at] else ''
            facts.update(opening_facts(prefix+' '+body))
        subject_prefix = r'(?:The (?:character|subject) (?:of |mapped to ))?'
        pose = re.search(r'^'+subject_prefix+target+r' (?:starts in this pose:|starts|is) ([^\n]+)', source, re.M)
        if pose: facts.update({k:v for k,v in opening_facts(pose[1]).items() if k != 'presence'})
        # An explicit delayed entry is initial absence; a later exit or a
        # closing-frame absence cannot change the opening presence.
        actor = subject_prefix + target + (r'|[Tt]he character' if len(mappings)==1 else '')
        delayed = re.search(r'^(?:' + actor + r') (?:is|remains) (?:outside|out of) the frame until [\d.]+\s*s\b', source, re.M)
        if imported:
            states = authenticated[2].get('opening_states', {})
            state = states.get(mapping.figure.strip(), {})
            if state.get('presence') in {'in_frame','partially_in_frame','out_of_frame'}:
                facts['presence'] = 'out_of_frame' if state['presence']=='out_of_frame' else 'in_frame'
            if isinstance(state.get('pose_en'),str):
                facts.update({k:v for k,v in opening_facts(state['pose_en']).items() if k in {'pose','support','orientation'}})
            base = imported.get('request_base', {})
            if isinstance(base, dict) and isinstance(base.get('source_text'),str) and re.search(r'^At the opening, '+target, base['source_text'], re.M):
                current = re.search(r'^At the opening, '+target+r' is ([^\n]+)', data.request, re.M)
                if current:
                    # The current request may refine a placement not expressed
                    # in the guide, including an explicit user edit to the base.
                    for key, value in opening_facts(current[1]).items(): facts.setdefault(key,value)
                declared_pose = re.search(r'^'+target+r' (?:starts in this pose:|starts|is) ([^\n]+)', data.request, re.M)
                if declared_pose:
                    for key,value in opening_facts(declared_pose[1]).items():
                        if key in {'pose','support'}: facts.setdefault(key,value)
        environments = {environment_token(data, p.model_dump()) for p in reference.guidance.scene_props if p.relation=='existing'} - {None}
        if len(environments)==1: facts['environment']=next(iter(environments))
        if delayed: facts['presence']='out_of_frame'
        result[token]=facts
    return result


def guide_text(reference,kind,data=None):
    if data is not None:
        from app.stage_guides import compact_stage_guide
        compact = compact_stage_guide(data, reference, kind)
        if compact is not None: return compact
    token=f'<{kind.title()} {reference.slot}>';g=reference.guidance
    if kind=='video':
        instruction={'camera':f'Use only the camera movement from {token}.',
                     'subject_motion':f'Use the mapped Subject motion from {token}.',
                     'camera_and_subject_motion':f'Use the camera movement and mapped Subject motion from {token}.'}[reference.role]
    else:
        instruction={'style':f'Use {token} as the visual-style guide.',
            'spatial_map':f'Use the declared spatial mapping in {token}.',
            'composition_previz':f'Use {token} as a composition reference.',
            'initial_composition':f'Use {token} for the initial composition.',
            'frame_anchor':f'The shot {"begins from" if g.anchor=="first" else "ends on" if g.anchor=="last" else "has its keyframe at "+str(g.at_s)+"s corresponding to"} {token}.'}[reference.role]
    instructions=[instruction]
    for mapping in g.mappings:
        if mapping.role in {'camera_start','camera_direction'}:
            meaning='the camera starting position' if mapping.role=='camera_start' else 'the camera direction'
        else:
            subject=f'<Subject {mapping.subject}>'
            meaning={'figure':subject,'start':f'the starting position of {subject}','destination':f'the destination of {subject}','motion':f'the motion of {subject}'}[mapping.role]
        instructions.append(f'In {token}, "{mapping.figure.strip()}" identifies {meaning}.')
    if kind == 'video' and reference.role in {'subject_motion', 'camera_and_subject_motion'}:
        instructions.append('Each mapped Subject replaces its guide proxy in place from the proxy’s first visible appearance, '
            'using the Subject’s declared appearance. Preserve the proxy’s placement, orientation, trajectory and entry/exit timing. '
            'The proxy shapes are not additional scene objects.')
        if guide_opening(reference):
            instructions.append('The following declared opening governs initial presence and placement. '
                'A Subject whose proxy enters later remains outside the frame until that entry.')
    if g.prompt_en:instructions.append(g.prompt_en)
    if data is not None and g.scene_props:
        from app.stage_guides import prop_instruction
        instructions.extend(prop_instruction(prop.model_dump(), data) for prop in g.scene_props)
    text=' '.join(instructions)
    return text if text.rstrip().endswith(('.', '!', '?')) else text+'.'


def validate_direction(data):
    """Vincoli fra scelte certe; il modello chiarisce i conflitti nel testo libero."""
    units={u.subject for u in data.included_units}
    dialogues={d.id for d in data.dialogues}|{a.id for a in data.audio_references if a.role=='speech'}
    camera=data.camera
    if camera:
        validate_focus(camera, {u.subject: u for u in data.included_units})
        if camera.focus and camera.focus.duration_s is not None and camera.focus.duration_s > (data.declared_duration_s or 15):
            raise PydanticCustomError('direction_error', 'Il cambio di fuoco deve terminare entro la durata utile del cut. Rivedi inizio e durata.')
    if camera and camera.active:
        if camera.subject is not None and camera.subject not in units:
            raise PydanticCustomError('direction_error','Il destinatario della camera deve essere un Subject attivo.')
        if camera.dialogue_id and camera.dialogue_id not in dialogues:
            raise PydanticCustomError('direction_error','La battuta selezionata per la camera non è disponibile nel cut.')
    pictures=data.active_picture_guides
    videos=data.active_video_guides
    camera_videos=[v for v in videos if v.role in {'camera','camera_and_subject_motion'}]
    if len(camera_videos)>1 or camera_videos and camera and camera.movement:
        raise PydanticCustomError('direction_error','Scegli una sola sorgente per il movimento camera: menu oppure un Video guida. Inquadratura e angolazione restano combinabili.')
    motion_targets=set()
    environment_layouts = {}
    for ref in [*pictures,*videos]:
        g=ref.guidance
        if any(not m.figure.strip() or (m.role in {'camera_start','camera_direction'}) == (m.subject is not None) for m in g.mappings):
            raise PydanticCustomError('guide_error','Completa ogni figura: testo del segno e Subject esplicito; i segni della camera non identificano un Subject.')
        if ref.role=='style' and g.mappings:raise PydanticCustomError('guide_error','La guida di stile non assegna figure ai Subject.')
        if ref.role!='frame_anchor' and (g.anchor is not None or g.at_s is not None or g.workflow or g.continuity_checked):
            raise PydanticCustomError('guide_error','I parametri frame anchor richiedono il ruolo Frame anchor.')
        if not (ref.confirmed and ref.linked_to_h3 and ref.description_en.strip()):
            raise PydanticCustomError('guide_error','Conferma descrizione, mapping e collegamento della guida attiva.')
        if any(m.subject is not None and m.subject not in units for m in g.mappings):
            raise PydanticCustomError('guide_error','Il mapping della guida richiama un Subject non attivo.')
        if ref.role in {'spatial_map','composition_previz','initial_composition','subject_motion','camera_and_subject_motion'} and not g.mappings:
            raise PydanticCustomError('guide_error','La guida richiede un mapping esplicito delle figure o dei segni.')
        if ref.role in {'subject_motion','camera_and_subject_motion'}:
            if any(m.role!='motion' for m in g.mappings):raise PydanticCustomError('guide_error','Il Video guida di movimento richiede mapping di tipo Movimento Subject.')
            targets={m.subject for m in g.mappings}
            if targets & motion_targets:raise PydanticCustomError('guide_error','Un Subject non può ricevere il movimento da due Video guida attivi.')
            motion_targets |= targets
        if ref.role=='camera' and g.mappings:raise PydanticCustomError('guide_error','Una guida sola camera non assegna figure ai Subject.')
        if ref.role=='frame_anchor':
            if not g.anchor or not g.workflow.strip():raise PydanticCustomError('guide_error','Il frame anchor richiede posizione del frame e workflow compatibile dichiarato.')
            if g.anchor=='keyframe' and (g.at_s is None or g.at_s<=0):raise PydanticCustomError('guide_error','Il keyframe richiede un tempo esplicito maggiore di zero.')
            if g.anchor!='keyframe' and g.at_s is not None:raise PydanticCustomError('guide_error','Il tempo esplicito appartiene al keyframe; primo/ultimo frame seguono gli estremi del cut.')
            if data.continuity.seamless and not g.continuity_checked:raise PydanticCustomError('guide_error','Verifica e dichiara la compatibilità del frame anchor con il raccordo seamless.')
    anchors=[p.guidance.anchor for p in pictures if p.role=='frame_anchor']
    if any(anchors.count(a)>1 for a in ['first','last']):raise PydanticCustomError('guide_error','Scegli un solo primo frame e un solo ultimo frame per il cut.')
    known={f'<Subject {u}>' for u in units}|{f'<Picture {p.slot}>' for p in data.active_pictures}|{v.token for v in data.active_videos}|{a.token for a in data.audio_references}
    for ref in [*pictures,*videos]:
        if set(re.findall(r'<[^>]*>',ref.guidance.prompt_en))-known or '<' in re.sub(r'<[^>]*>','',ref.guidance.prompt_en):raise PydanticCustomError('guide_error','Il prompt guida usa riferimenti H3 non attivi o malformati.')
        for prop in ref.guidance.scene_props:
            if prop.source_picture_id and not any(p.id == prop.source_picture_id and p.role == 'environment' for p in data.active_pictures):
                raise PydanticCustomError('guide_error', f'Prop {prop.name}: l’immagine di sfondo è assente, esclusa o non ha ruolo Ambiente.')
            if prop.source_picture_id:
                previous = environment_layouts.setdefault(prop.source_picture_id, prop.environment_layout)
                if previous != prop.environment_layout:
                    raise PydanticCustomError('guide_error', 'La stessa immagine Ambiente richiede una sola scelta di disposizione in tutte le guide attive.')
