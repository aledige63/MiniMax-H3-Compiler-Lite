"""Piano ordinato del modello: azioni ed eventi restano elementi distinti."""
from typing import Literal

from pydantic import Field, ValidationInfo, model_validator

from app.compiler import StructuralError
from app.direction import guide_key
from app.domain import CompileInput, CurrentInterpretation, DTO, PhysicalDetailTranslation, ScaleTranslation
from app.physical import detail_entries
from app.scale import scale_entries
from app.shots import shot_cues
from app.inline_direction import request_segments
from app.voice import voice_translations
from app.camera_notes import camera_note_entries, camera_note_constraints
from app.stage_guides import motion_guide_segments, motion_guide_prefix


class ActionPart(DTO):
    action_en: str = Field(min_length=1)


class DialoguePart(DTO):
    dialogue_id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    performance_en: str | None = None


class OffScreenAudioPart(DTO):
    off_screen_audio_id: str = Field(pattern=r"^a[1-9][0-9]*$")
    listener_subject: int | None = Field(default=None, ge=1)
    performance_en: str | None = None


class ShotPart(DTO):
    shot_id: str = Field(pattern=r"^s[1-9][0-9]*$")


class GuidePart(DTO):
    guide_id: str = Field(pattern=r"^(picture|video)_[1-9][0-9]*$")


class CameraPart(DTO):
    camera_id: Literal['main']


class RequestSegmentPart(DTO):
    segment_id: str = Field(pattern=r'^r[1-9][0-9]*$')


class NarrativePlan(DTO):
    narrative_parts: list[ActionPart | DialoguePart | OffScreenAudioPart | ShotPart | GuidePart | CameraPart | RequestSegmentPart] | None = Field(min_length=1)
    summary_en: str | None = Field(min_length=1, max_length=700)
    soundscape_en: str | None = None
    voice_tones_en: dict[str, str] | None = None
    camera_notes_en: dict[str, str] | None = None
    physical_details_en: dict[str, PhysicalDetailTranslation] | None = None
    scales_en: dict[str, ScaleTranslation] | None = None
    estimated_duration_s: float | None = Field(ge=0, allow_inf_nan=False)
    question: str | None

    @model_validator(mode="before")
    @classmethod
    def source_segment_parts(cls, value, info: ValidationInfo):
        """New wire format only: boundaries come from the input, never from prose.

        Stored interpretations and historical flat plans keep their existing form.
        This assembles declared groups; it never fills or relocates missing text.
        """
        if not isinstance(value, dict):
            return value
        prefix = (info.context or {}).get('guide_prefix', [])
        if prefix and isinstance(value.get('narrative_parts'), list):
            parts = value['narrative_parts']
            if not parts:
                return value
            if any(isinstance(part, dict) and part.get('guide_id') in prefix for part in parts):
                raise ValueError('La guida Stage completa viene inserita dal programma all’apertura.')
            # Keep leading declared Shot/camera events in place; the guide is
            # a complete instruction, never embedded in translated action text.
            at = 0
            while at < len(parts) and isinstance(parts[at], dict) and set(parts[at]) in ({'shot_id'}, {'camera_id'}):
                at += 1
            return value | {'narrative_parts': parts[:at] + [dict(guide_id=key) for key in prefix] + parts[at:]}
        if not isinstance(value.get('narrative_parts'), dict):
            return value
        segments = (info.context or {}).get('request_segments')
        groups = value['narrative_parts']
        if not segments or set(groups) != {segment['id'] for segment in segments}:
            raise ValueError('La risposta richiede tutti e soli i tratti della richiesta.')
        parts = []
        guide_segments = (info.context or {}).get('guide_segments', {})
        reserved_events = {'segment_id', 'shot_id'}
        if not (info.context or {}).get('allow_general_camera'):
            reserved_events.add('camera_id')
        for segment in segments:
            group = groups[segment['id']]
            if not isinstance(group, list) or (segment['text'].strip() and not group):
                raise ValueError('Ogni tratto non vuoto richiede il proprio contenuto.')
            if any(not isinstance(part, dict) or set(part) & reserved_events for part in group):
                raise ValueError('I confini di regia e Shot vengono inseriti dal programma.')
            if any(part.get('guide_id') in guide_segments for part in group):
                raise ValueError('La guida Stage completa viene inserita dal programma nel primo tratto della richiesta.')
            fixed_guides = [dict(guide_id=key) for key, owner in guide_segments.items() if owner == segment['id']]
            parts.extend([dict(segment_id=segment['id']), *fixed_guides, *group])
        result = value | {'narrative_parts': parts}
        # Short, speech-free Stage requests already have a complete translated
        # action recap. Reuse those sentences instead of a second interpretation
        # that could invent camera motion absent from the source and controls.
        actions = ' '.join(part['action_en'].strip() for part in parts if 'action_en' in part)
        if (guide_segments and actions and len(actions) <= 700
                and not any('dialogue_id' in part or 'off_screen_audio_id' in part for part in parts)):
            result['summary_en'] = actions
        return result

    @model_validator(mode="after")
    def proposal_or_question(self):
        if self.question is not None:
            if not self.question.strip() or any(value is not None for value in
                    (self.narrative_parts, self.summary_en, self.soundscape_en, self.voice_tones_en, self.camera_notes_en, self.physical_details_en, self.scales_en, self.estimated_duration_s)):
                raise ValueError("Una domanda non contiene una proposta parziale.")
        elif not self.narrative_parts or not (self.summary_en or "").strip() or self.estimated_duration_s is None:
            raise ValueError("La proposta richiede azioni ordinate, riassunto e stima.")
        return self

    def interpretation(self) -> CurrentInterpretation:
        performances = {}
        if self.narrative_parts is None:
            narrative = None
        else:
            pieces = []
            for part in self.narrative_parts:
                if isinstance(part, ActionPart):
                    if not part.action_en.strip() or any(marker in part.action_en for marker in ("{{", "}}")):
                        raise StructuralError("Il modello ha inserito un evento o un’azione vuota nel campo delle azioni. Le battute, le guide e le inquadrature devono essere elementi separati.")
                    pieces.append(part.action_en)
                elif isinstance(part, DialoguePart):
                    pieces.append("{{dialogue:" + part.dialogue_id + "}}")
                    if part.performance_en is not None:
                        performances[part.dialogue_id] = part.performance_en
                elif isinstance(part, OffScreenAudioPart):
                    listener = f":{part.listener_subject}" if part.listener_subject is not None else ""
                    pieces.append("{{dialogue:" + part.off_screen_audio_id + ":off_screen" + listener + "}}")
                    if part.performance_en is not None:
                        performances[part.off_screen_audio_id] = part.performance_en
                elif isinstance(part, ShotPart):
                    pieces.append("{{shot:" + part.shot_id + "}}")
                elif isinstance(part, CameraPart):
                    pieces.append('{{camera:main}}')
                elif isinstance(part, RequestSegmentPart):
                    pieces.append('{{segment:' + part.segment_id + '}}')
                else:
                    pieces.append("{{guide:" + part.guide_id + "}}")
            # Concatenazione in ordine, senza aggiungere punti o riscrivere azioni.
            narrative = " ".join(pieces)
        return CurrentInterpretation(narrative_en=narrative, summary_en=self.summary_en,
            soundscape_en=self.soundscape_en, voice_tones_en=self.voice_tones_en,
            camera_notes_en=self.camera_notes_en,
            dialogue_performances_en=performances or None,
            physical_details_en=self.physical_details_en,
            scales_en=self.scales_en,
            estimated_duration_s=self.estimated_duration_s, question=self.question)


def response_schema(data: CompileInput) -> dict:
    data = data.effective()
    """Il decoder può scegliere solo gli eventi realmente disponibili nel cut."""
    schema = NarrativePlan.model_json_schema()
    segments = request_segments(data)
    speech_audio_ids = [audio.id for audio in data.audio_references if audio.role == "speech"]
    choices = {
        "DialoguePart": ("dialogue_id", [d.id for d in data.dialogues] + speech_audio_ids),
        "OffScreenAudioPart": ("off_screen_audio_id", speech_audio_ids),
        "ShotPart": ("shot_id", [] if segments else [cue["id"] for cue in shot_cues(data.request, data.shot_presets, data.declared_duration_s)]),
        "GuidePart": ("guide_id", [guide_key(ref, kind) for kind, refs in
            [("picture", data.active_picture_guides), ("video", data.active_video_guides)] for ref in refs
            if guide_key(ref, kind) not in motion_guide_prefix(data)]),
        "CameraPart": ('camera_id', ['main'] if data.camera and data.camera.active else []),
        "RequestSegmentPart": ('segment_id', [segment['id'] for segment in segments]),
    }
    array = next(branch for branch in schema["properties"]["narrative_parts"]["anyOf"] if branch.get("type") == "array")
    allowed = []
    for branch in array["items"]["anyOf"]:
        name = branch["$ref"].rsplit("/", 1)[-1]
        if name in choices:
            field, ids = choices[name]
            if not ids:
                continue
            schema["$defs"][name]["properties"][field]["enum"] = ids
        allowed.append(branch)
    array["items"]["anyOf"] = allowed
    narrative_schema = array
    if segments:
        # A required field per source span prevents an empty gap between two
        # freely generated segment markers. Assembly preserves source order.
        content = [branch for branch in allowed if branch['$ref'] != '#/$defs/RequestSegmentPart']
        narrative_schema = dict(type='object', additionalProperties=False,
            required=[segment['id'] for segment in segments],
            properties={segment['id']: dict(type='array', minItems=1 if segment['text'].strip() else 0,
                items={'anyOf': content if segment['text'].strip() else
                    [branch for branch in content if branch['$ref'] != '#/$defs/ActionPart']})
                for segment in segments})
        # A camera-only empty span can have no content events at all.
        bindings = motion_guide_segments(data)
        for segment in segments:
            node = narrative_schema['properties'][segment['id']]
            if bindings:
                choices = []
                for branch in node['items']['anyOf']:
                    if branch['$ref'] != '#/$defs/GuidePart':
                        choices.append(branch)
                        continue
                    ids = [key for key in schema['$defs']['GuidePart']['properties']['guide_id']['enum'] if key not in bindings]
                    if ids:
                        choices.append(dict(type='object', additionalProperties=False, required=['guide_id'],
                                            properties={'guide_id': dict(type='string', enum=ids)}))
                node['items']['anyOf'] = choices
            if not node['items']['anyOf']:
                node.update(items={'$ref': '#/$defs/ActionPart'}, maxItems=0)
    # Metadato della singola battuta: nessun evento aggiunto né seconda inferenza.
    for name in ('DialoguePart', 'OffScreenAudioPart'):
        event_schema = schema['$defs'][name]
        event_schema['required'].append('performance_en')
        event_schema['properties']['performance_en'] = {'anyOf': [dict(type='null'),
            dict(type='string', minLength=1, maxLength=500)]}
    if speech_audio_ids:
        off_screen = schema["$defs"]["OffScreenAudioPart"]
        off_screen["required"].append("listener_subject")
        off_screen["properties"]["listener_subject"] = {
            "enum": [None] + [unit.subject for unit in data.active_units if unit.role == "character"],
        }
    properties = schema["properties"]
    note_constraints = camera_note_constraints(data)
    tones = voice_translations(data)
    tone_schema = dict(type='object', additionalProperties=False, required=list(tones),
                       properties={id:dict(type='string', minLength=1, maxLength=500) for id in tones}) if tones else dict(type='null')
    proposal = {
        "type": "object", "additionalProperties": False,
        "required": list(properties),
        "properties": {
            "narrative_parts": narrative_schema,
            "summary_en": dict(type="string", minLength=1, maxLength=700),
            "soundscape_en": dict(type="string", minLength=1) if data.custom_soundscape else dict(type="null"),
            "voice_tones_en": tone_schema,
            "camera_notes_en": dict(type='object', additionalProperties=False,
                required=list(camera_note_entries(data)), properties={key: dict(type='string', minLength=1)
                    | ({'enum': [note_constraints[key]]} if key in note_constraints else {})
                    for key in camera_note_entries(data)}) if camera_note_entries(data) else dict(type='null'),
            "physical_details_en": dict(type='object', additionalProperties=False,
                required=list(detail_entries(data)), properties={key: {'$ref': '#/$defs/PhysicalDetailTranslation'}
                    for key in detail_entries(data)}) if detail_entries(data) else dict(type='null'),
            "scales_en": dict(type='object', additionalProperties=False,
                required=list(scale_entries(data)), properties={key: {'$ref': '#/$defs/ScaleTranslation'}
                    for key in scale_entries(data)}) if scale_entries(data) else dict(type='null'),
            "estimated_duration_s": dict(type="number", minimum=0),
            "question": dict(type="null"),
        },
    }
    question = {
        "type": "object", "additionalProperties": False,
        "required": list(properties),
        "properties": {field: (dict(type="string", minLength=1) if field == "question" else dict(type="null"))
                       for field in properties},
    }
    # Il decoder sceglie una proposta completa oppure una sola domanda: mai
    # una risposta parziale con suoni obbligatori omessi o posti a null.
    return {"$defs": schema["$defs"], "anyOf": [proposal, question]}
