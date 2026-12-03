import copy
import json
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.compiler import render
from app.domain import CompileInput
from app.direction import CameraDirection, camera_instruction
from app.interpreter import OllamaClient, input_hash, model_context
from app.narrative import NarrativePlan
from app.shots import CameraPreset
from app.subjects import draft_subject_numbers, remap_subjects
from test_inline_direction import block, plan
from test_m0 import data
from test_shots import preset


def rack(**extra):
    return dict(mode='rack', from_target=dict(subject=1, detail='eyes'),
        to_target=dict(subject=2, detail='face'), duration_s=1.0, **extra)


class CameraOpticsTests(unittest.TestCase):
    def inputs(self, cameras, request=None, **extra):
        raw = data().model_dump() | dict(dialogues=[], declared_duration_s=8.0) | extra
        raw.update(camera_blocks=[block(f'c{i+1}', **camera) for i, camera in enumerate(cameras)],
            request=request or ' '.join(f'[[regia:c{i+1}]] <Subject 1> attende.' for i in range(len(cameras))))
        return CompileInput.model_validate(raw)

    def parts(self, count):
        return [part for i in range(count) for part in [dict(segment_id=f'r{i+1}'), dict(action_en='<Subject 1> waits.')]]

    def test_optics_and_focus_are_program_inserted_once_with_static_camera(self):
        inputs = self.inputs([dict(movement='static', optics=dict(lens='normal', focal_mm=50.0,
            character='vintage', look='film', aperture=2.8, camera_model='Camera test 35'),
            focus=dict(depth='shallow', **rack()))])
        text = render(inputs, plan(self.parts(1)).interpretation(), 'all-settings').prompt
        for phrase in ['holds a static shot', 'normal field of view', '50 mm full-frame-equivalent',
            'soft vintage optical rendering', 'fine-grain film image rendering', 'f/2.8 aperture look',
            '"Camera test 35"', 'shallow depth of field', 'Shift focus continuously',
            'the eyes of <Subject 1> to the face of <Subject 2> over 1 second.',
            'keep the face of <Subject 2> in focus until explicitly changed']:
            self.assertEqual(text.count(phrase), 1, phrase)
        self.assertEqual(text.split('detailed_description:\n')[1].count('[Shot '), 1)

    def test_later_movement_and_depth_changes_do_not_restart_rack_focus_or_reset_optics(self):
        inputs = self.inputs([dict(optics=dict(lens='tele', focal_mm=85.0), focus=rack()),
            dict(movement='pedestal_up', speed='slow'), dict(focus=dict(depth='deep'))])
        text = render(inputs, plan(self.parts(3)).interpretation(), 'continue').prompt
        self.assertEqual(text.count('Shift focus continuously'), 1)
        self.assertEqual(text.count('85 mm full-frame-equivalent'), 1)
        self.assertEqual(text.count('moves upward in a pedestal move at slow speed'), 1)
        self.assertLess(text.index('Shift focus continuously'), text.index('moves upward'))
        self.assertIn('deep depth of field until explicitly changed', text)

    def test_focus_target_is_independent_of_framing_target_and_plane_is_distinct_from_following(self):
        camera = CameraDirection(subject=1, framing='medium', focus=dict(mode='subject', target=dict(subject=2)))
        text = camera_instruction(camera)
        self.assertIn('medium shot of <Subject 1>', text)
        self.assertIn('Keep <Subject 2> in focus as the subject moves', text)
        plane = camera_instruction(camera.model_copy(update={'focus': camera.focus.model_copy(update={'mode': 'plane'})}))
        self.assertIn('Lock the focus plane at the current depth of <Subject 2>', plane)
        self.assertNotIn('in focus as the subject moves', plane)

    def test_explicit_resets_end_only_selected_instructions_without_automatic_replacement(self):
        inputs = self.inputs([dict(optics=dict(lens='wide', focal_mm=24.0), focus=dict(depth='shallow')),
            dict(optics=dict(lens='reset', reset_fields=['focal_mm']), focus=dict(depth='reset', mode='reset'))])
        text = render(inputs, plan(self.parts(2)).interpretation(), 'resets').prompt
        for name in ['lens-category', 'focal-length', 'depth-of-field', 'focus-target']:
            self.assertIn(f'The previous explicit {name} instruction ends here.', text)
        self.assertNotIn('deep depth of field', text)
        self.assertEqual(text.split('detailed_description:\n')[1].count('[Shot '), 1)

    def test_invalid_pairs_and_incomplete_transitions_fail_before_inference(self):
        invalid = [dict(optics=dict(lens='wide', focal_mm=85.0)), dict(optics=dict(camera_model='summary: injected')),
            dict(optics=dict(focal_mm=50.0, reset_fields=['focal_mm'])),
            dict(focus=dict(mode='rack')), dict(focus=dict(mode='subject')),
            dict(focus=dict(mode='plane', target=dict(subject=1), speed='slow')),
            dict(focus=rack(speed='slow')), dict(focus=dict(mode='rack', from_target=dict(subject=1), to_target=dict(subject=1))),
            dict(focus=dict(mode='reset', target=dict(subject=1))), dict(focus=dict(duration_s=1.0)),
            dict(focus=dict(mode='rack', from_target=dict(subject=1), to_target=dict(subject=2), duration_s=0.0))]
        for camera in invalid:
            with self.subTest(camera=camera), self.assertRaises(ValidationError):
                self.inputs([camera])

    def test_same_subject_different_explicit_details_is_valid_rack_focus(self):
        inputs = self.inputs([dict(focus=dict(mode='rack', from_target=dict(subject=1, detail='eyes'),
            to_target=dict(subject=1, detail='face'), speed='slow'))])
        text = render(inputs, plan(self.parts(1)).interpretation(), 'detail').prompt
        self.assertIn('the eyes of <Subject 1> to the face of <Subject 1> at a slow pace', text)
        self.assertNotIn('over 1 second', text)

    def test_removed_excluded_or_noncharacter_face_targets_are_rejected(self):
        for target in [dict(subject=999), dict(subject=3, detail='eyes')]:
            with self.subTest(target=target), self.assertRaises(ValidationError):
                self.inputs([dict(focus=dict(mode='subject', target=target))])
        raw = self.inputs([dict(focus=rack())]).model_dump()
        raw['active_units'][1]['excluded'] = True
        with self.assertRaisesRegex(ValidationError, 'Subject attivo'):
            CompileInput.model_validate(raw)

    def test_absolute_relative_and_shot_time_bounds_are_checked_without_guessing_action_lengths(self):
        for request in ['A 7 secondi, [[regia:c1]] <Subject 1> attende.',
                        'Dopo 7 secondi [[regia:c1]] <Subject 1> attende.',
                        '[Shot 1] <Subject 1> attende. [Shot 2] At 00:07.000, [[regia:c1]] <Subject 1> attende.']:
            with self.subTest(request=request), self.assertRaisesRegex(ValidationError, 'cambio di fuoco deve terminare'):
                self.inputs([dict(focus=dict(rack(), duration_s=2.0))], request=request)
        inputs = self.inputs([dict(focus=dict(rack(), duration_s=2.0))], request='A 6 secondi, [[regia:c1]] <Subject 1> attende.')
        self.assertEqual(inputs.camera_blocks[0].camera.focus.duration_s, 2.0)

    def test_model_estimate_too_short_preserves_proposal_and_blocks_confirmation(self):
        inputs = self.inputs([dict(focus=dict(rack(), duration_s=3.0))],
            request='A 4 secondi, [[regia:c1]] <Subject 1> attende.', declared_duration_s=None)
        p = plan(self.parts(1)).model_copy(update={'estimated_duration_s': 6.0}).interpretation()
        result = render(inputs, p, 'too-short')
        self.assertEqual(result.status, 'proposal')
        self.assertFalse(result.confirmation_allowed)
        self.assertIn('Il cambio di fuoco deve terminare entro la durata utile del cut. Rivedi inizio e durata.', result.issues)

    def test_empty_new_fields_preserve_historical_input_hashes(self):
        old = data().model_dump() | dict(camera=dict(movement='static'))
        original = CompileInput.model_validate(old)
        for optics, focus in [(None, None), ({}, {}), (dict(camera_model='', reset_fields=[]), dict(mode=None, depth=None))]:
            updated = copy.deepcopy(old);updated['camera'].update(optics=optics, focus=focus)
            self.assertEqual(input_hash(original), input_hash(CompileInput.model_validate(updated)))

    def test_shared_presets_retain_optics_and_depth_but_never_bind_scene_subject_numbers(self):
        saved = preset('normal', 'medium').model_dump()
        saved['camera'].update(optics=dict(focal_mm=50.0, look='cinematic'), focus=dict(depth='shallow'))
        inputs = CompileInput.model_validate(data().model_dump() | dict(dialogues=[], request='#normal <Subject 1> attende.', shot_presets=[saved]))
        p = NarrativePlan(narrative_parts=[dict(shot_id='s1'), dict(action_en='<Subject 1> waits.')], summary_en='<Subject 1> waits.', estimated_duration_s=8.0, question=None)
        text = render(inputs, p.interpretation(), 'preset').prompt
        self.assertIn('50 mm full-frame-equivalent', text)
        self.assertIn('shallow depth of field', text)
        saved['camera']['focus'] = rack()
        with self.assertRaisesRegex(ValidationError, 'bersagli del fuoco'):
            CameraPreset.model_validate(saved)

    def test_scene_renumbering_moves_all_focus_references_without_altering_marker_ids(self):
        raw = self.inputs([dict(subject=1, focus=rack())]).model_dump()
        self.assertTrue({1, 2}.issubset(draft_subject_numbers(raw)))
        changed = remap_subjects(raw, {1: 4, 2: 7})
        camera = changed['camera_blocks'][0]['camera']
        self.assertEqual(camera['subject'], 4)
        self.assertEqual(camera['focus']['from_target']['subject'], 4)
        self.assertEqual(camera['focus']['to_target']['subject'], 7)
        self.assertIn('[[regia:c1]]', changed['request'])
        self.assertEqual(raw['camera_blocks'][0]['camera']['focus']['to_target']['subject'], 2)

    def test_camera_choices_and_focus_are_rendered_with_one_model_call(self):
        inputs = self.inputs([dict(optics=dict(lens='normal'), focus=rack())])
        self.assertEqual(model_context(inputs)['request_segments'][0]['events'][0]['camera']['focus']['mode'], 'rack')
        wire = plan(self.parts(1)).model_dump()
        with patch.object(OllamaClient, '_request', side_effect=[dict(models=[dict(name='test', digest='fixture')]),
                dict(done=True, done_reason='stop', message=dict(content=json.dumps(wire)))]) as request:
            result = OllamaClient().compile(inputs, 'test')
        self.assertEqual(result.status, 'proposal')
        self.assertEqual(result.metrics.inference_calls, 1)
        self.assertEqual(request.call_count, 2)
        self.assertEqual(result.prompt.count('Shift focus continuously'), 1)


if __name__ == '__main__':unittest.main()
