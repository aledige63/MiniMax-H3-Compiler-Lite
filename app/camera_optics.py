"""Ottica e fuoco dichiarati: nessuna simulazione fisica o inferenza aggiuntiva."""
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_core import PydanticCustomError

OPTIONS = json.loads(Path(__file__).with_name('static').joinpath('direction-options.json').read_text(encoding='utf-8'))


class CameraSettings(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)


class CameraOptics(CameraSettings):
    lens: Literal['wide', 'normal', 'tele', 'reset'] | None = None
    character: Literal['neutral', 'vintage', 'anamorphic', 'reset'] | None = None
    look: Literal['digital', 'cinematic', 'film', 'reset'] | None = None
    focal_mm: float | None = Field(default=None, ge=8, le=600, allow_inf_nan=False)
    aperture: float | None = Field(default=None, ge=0.7, le=64, allow_inf_nan=False)
    camera_model: str = Field(default='', max_length=200, exclude_if=lambda value: not value)
    reset_fields: list[Literal['focal_mm', 'aperture', 'camera_model']] = Field(default_factory=list, exclude_if=lambda value: not value)

    @property
    def active(self):
        return any([self.lens, self.character, self.look, self.focal_mm, self.aperture, self.camera_model.strip(), self.reset_fields])

    @model_validator(mode='after')
    def consistent(self):
        if len(set(self.reset_fields)) != len(self.reset_fields) or any(getattr(self, field) for field in self.reset_fields):
            raise PydanticCustomError('direction_error', 'Scegli un valore oppure rimuovi l’indicazione ottica da questo punto, senza entrambe le scelte.')
        if self.focal_mm and self.lens not in (None, 'reset'):
            family = 'wide' if self.focal_mm < 40 else 'tele' if self.focal_mm > 70 else 'normal'
            if family != self.lens:
                raise PydanticCustomError('direction_error', 'La focale equivalente non corrisponde alla categoria dell’ottica. Rivedi Ottica e resa.')
        if any(c in self.camera_model for c in '<>{}\r\n') or re.search(r'\[Shot|\[\[|\b\w+_\w+\s*:|\bsummary\s*:', self.camera_model):
            raise PydanticCustomError('direction_error', 'Il riferimento camera/obiettivo deve essere un nome su una riga, senza tag o sezioni.')
        return self


class FocusTarget(CameraSettings):
    subject: int = Field(ge=1)
    detail: Literal['subject', 'face', 'eyes', 'as_requested'] = Field(default='subject', exclude_if=lambda value: value == 'subject')


class CameraFocus(CameraSettings):
    depth: Literal['deep', 'medium', 'shallow', 'very_shallow', 'reset'] | None = None
    mode: Literal['subject', 'plane', 'rack', 'reset'] | None = None
    target: FocusTarget | None = None
    from_target: FocusTarget | None = None
    to_target: FocusTarget | None = None
    duration_s: float | None = Field(default=None, gt=0, le=15, allow_inf_nan=False)
    speed: Literal['slow', 'normal', 'fast'] | None = None

    @property
    def active(self):
        return bool(self.depth or self.mode)

    @model_validator(mode='after')
    def complete(self):
        if self.mode == 'rack':
            if self.target or not self.from_target or not self.to_target or self.from_target == self.to_target:
                raise PydanticCustomError('direction_error', 'Il cambio di fuoco richiede partenza e destinazione distinte, senza un terzo bersaglio.')
            if self.duration_s is not None and self.speed:
                raise PydanticCustomError('direction_error', 'Scegli durata oppure velocità del cambio di fuoco.')
        else:
            if self.from_target or self.to_target or self.duration_s is not None or self.speed:
                raise PydanticCustomError('direction_error', 'Partenza, arrivo e transizione si usano soltanto per il cambio di fuoco.')
            if bool(self.target) != (self.mode in {'subject', 'plane'}):
                raise PydanticCustomError('direction_error', 'Scegli un bersaglio per mantenere il soggetto o il piano a fuoco.')
        return self


def focus_targets(camera):
    focus = camera.focus
    return [target for target in (focus.target, focus.from_target, focus.to_target) if target] if focus else []


def validate_focus(camera, units):
    for target in focus_targets(camera):
        if target.subject not in units:
            raise PydanticCustomError('direction_error', 'Il bersaglio del fuoco deve essere un Subject attivo.')
        if target.detail in {'face', 'eyes'} and units[target.subject].role != 'character':
            raise PydanticCustomError('direction_error', 'Volto e occhi richiedono un Subject Personaggio. Scegli un altro dettaglio per questo bersaglio.')


def option(group, value):
    return next(item['en'] for item in OPTIONS[group] if item['value'] == value)


def target_phrase(target):
    token = f'<Subject {target.subject}>'
    return {'subject': token, 'face': f'the face of {token}', 'eyes': f'the eyes of {token}',
            'as_requested': f'the requested detail of {token}'}[target.detail]


def optics_instruction(optics):
    if not optics:
        return ''
    phrases = []
    for field, group, template in [('lens', 'optics_lens', 'Use a {}.'),
            ('character', 'optics_character', 'Use {} optical rendering.'), ('look', 'camera_look', 'Use {} image rendering.')]:
        value = getattr(optics, field)
        if value == 'reset':
            label = {'lens': 'lens-category', 'character': 'optical-character', 'look': 'image-rendering'}[field]
            phrases.append(f'The previous explicit {label} instruction ends here.')
        elif value:
            phrases.append(template.format(option(group, value)) + ' Keep this choice until explicitly changed.')
    if optics.focal_mm:
        phrases.append(f'Begin with a {optics.focal_mm:g} mm full-frame-equivalent field of view.')
    if optics.aperture:
        phrases.append(f'Use an f/{optics.aperture:g} aperture look until explicitly changed.')
    if optics.camera_model.strip():
        phrases.append(f'Use "{optics.camera_model.strip()}" as a visual camera/lens reference until explicitly changed.')
    for field in optics.reset_fields:
        label = {'focal_mm': 'focal-length', 'aperture': 'aperture', 'camera_model': 'camera/lens-reference'}[field]
        phrases.append(f'The previous explicit {label} instruction ends here.')
    return ' '.join(phrases)


def focus_instruction(focus):
    if not focus:
        return ''
    phrases = []
    if focus.depth == 'reset':
        phrases.append('The previous explicit depth-of-field instruction ends here.')
    elif focus.depth:
        phrases.append(f'Use {option("depth_of_field", focus.depth)} depth of field until explicitly changed.')
    if focus.mode == 'subject':
        phrases.append(f'Keep {target_phrase(focus.target)} in focus as the subject moves, until explicitly changed.')
    elif focus.mode == 'plane':
        phrases.append(f'Lock the focus plane at the current depth of {target_phrase(focus.target)}. '
            'Keep that focus plane fixed until explicitly changed; do not refocus to follow a subject leaving that plane.')
    elif focus.mode == 'rack':
        timing = f' over {focus.duration_s:g} ' + ('second' if focus.duration_s == 1 else 'seconds') if focus.duration_s is not None else (
            ' ' + option('focus_speed', focus.speed) if focus.speed else '')
        phrases.append(f'Shift focus continuously from {target_phrase(focus.from_target)} to {target_phrase(focus.to_target)}{timing}. '
            f'After this transition, keep {target_phrase(focus.to_target)} in focus until explicitly changed. '
            'This focus transition does not introduce a cut, zoom or camera movement.')
    elif focus.mode == 'reset':
        phrases.append('The previous explicit focus-target instruction ends here.')
    return ' '.join(phrases)
