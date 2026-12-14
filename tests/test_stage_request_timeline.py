"""One imported action/camera sequence, without editing model prose or history."""
import copy
import hashlib
import json
import unittest
from unittest.mock import patch

from app.compiler import render, StructuralError
from app.domain import CompileInput
from app.interpreter import input_hash, model_context, OllamaClient
from app.stage_guides import compact_stage_guide, request_timeline_source, request_overrides_stage
from app.store import digest
from test_stage_motion_natural import single_actor
from test_m5 import plan


def imported_camera_base():
    raw, ref, original = single_actor()
    proxy = 'the character of the red mannequin named "A"'
    mapped = 'the character mapped to the red mannequin named "A"'
    camera = 'Preserve the changing relationship between the camera and the moving character shown in the reference.'
    source = '\n'.join(original.splitlines()[:5] + [
        'A 10-second continuous shot in horizontal 16:9 framing, with no cuts.',
        f'Opening: an eye-level view with a 35mm lens. {mapped} is initially outside the frame.',
        f'{proxy} starts in this pose: standing upright with its arms relaxed at its sides.',
        f'From 0.0s to 1.8s, the camera stays almost static. {camera}',
        f'From 1.0s to 4.6s, {mapped} follows the reference trajectory. Preserve its changing screen position and distance from the camera as shown in the reference.',
        f'At approximately 1.3s, {proxy} begins entering the frame from the right.',
        f'From 1.8s to 4.6s, the camera trucks left by about 2.6 m with a smooth ease-in and ease-out. {camera}',
        f'From 4.6s to 6.8s, the camera stays almost static. {camera}',
        f'From 4.6s to 5.6s, {proxy} gradually turns approximately 90 degrees to its own left.',
        f'From 6.0s to 7.2s, {proxy} sits down on the sofa, ending seated upright with its knees bent at a right angle, both feet on the floor and its arms lowered at its sides.',
        f'From 6.8s to 10.0s, the camera physically dollies forward, {proxy} getting closer and larger in frame with a smooth ease-in and ease-out. {camera}',
        f'From 7.2s onward, {mapped} remains stationary in the scene while the camera continues moving until 10.0s.',
        'Final composition: eye-level, 35mm lens; medium close-up, from the front, facing the camera, matching the reference.',
        'Maintain smooth, stable camera movement.',
    ])
    ref['guidance']['prompt_en'] = source
    ref['duration_s'] = raw['declared_duration_s'] = 10
    receipt = raw['stage_imports'][0]
    receipt['references']['g']['source_prompt_sha256'] = hashlib.sha256(source.encode()).hexdigest()
    base = '\n'.join([
        'At the opening, <Subject 1> is outside the frame.',
        'From 0.0s to 1.8s, the camera stays almost static.',
        'From 1.0s to 4.6s, <Subject 1> moves about 4.4 m to the left (as seen in the opening frame, about 1.2 m/s), at constant speed.',
        'At approximately 1.3s, <Subject 1> begins entering the frame from the right.',
        'From 1.8s to 4.6s, the camera trucks left by about 2.6 m with a smooth ease-in and ease-out.',
        'From 4.6s to 6.8s, the camera stays almost static.',
        'From 4.6s to 5.6s, <Subject 1> turns about 90 degrees to their own left, at constant speed.',
        'From 5.6s to 6.0s, <Subject 1> pauses.',
        'From 6.0s to 7.2s, <Subject 1> sits down on the sofa, ending seated upright with their knees bent at a right angle, both feet on the floor and their arms lowered at their sides.',
        'From 6.8s to 10.0s, the camera physically dollies forward, <Subject 1> getting closer and larger in frame with a smooth ease-in and ease-out.',
        'From 7.2s to 10.0s, <Subject 1> stays still.',
    ])
    raw['request'] = base
    receipt.update(origin=['synthetic-scene', 'main'], request_base=dict(source_text=base, edited_text=base,
        inserted_text=base, include_camera=True, source_asset_sha256='a'*64,
        request_before_sha256=digest(''), request_after_sha256=digest(base)))
    return raw, ref, source


class StageRequestTimelineTests(unittest.TestCase):
    def test_complete_base_renders_each_phase_once_and_keeps_model_prose_exact(self):
        raw, ref, source = imported_camera_base()
        ref['guidance']['prompt_en'] += '\nKeep the left hand raised after 8 seconds.'
        data = CompileInput.model_validate(raw); before = copy.deepcopy(data.model_dump()); key = input_hash(data)
        prose = raw['request'].replace('\n', ' ')
        interpretation = plan('{{guide:video_1}} ' + prose)
        original = copy.deepcopy(interpretation.model_dump())
        result = render(data, interpretation, key)
        self.assertIn(prose, result.prompt)
        for phase in ['From 0.0s to 1.8s', 'From 1.0s to 4.6s', 'At approximately 1.3s',
                      'From 1.8s to 4.6s', 'From 4.6s to 6.8s', 'From 4.6s to 5.6s',
                      'From 6.0s to 7.2s', 'From 6.8s to 10.0s']:
            self.assertEqual(result.prompt.count(phase), 1, phase)
        self.assertNotIn('From 7.2s onward', result.prompt)
        for preserved in ['35mm', 'Final composition:', 'medium close-up', 'both feet on the floor',
                          'natural human performance', 'Keep the left hand raised after 8 seconds.',
                          'fully_preserved - camera viewpoint', 'Preserve the changing relationship']:
            self.assertIn(preserved, result.prompt)
        self.assertEqual(interpretation.model_dump(), original)
        self.assertEqual(data.model_dump(), before); self.assertEqual(input_hash(data), key)
        self.assertTrue(data.videos[0].guidance.prompt_en.startswith(source))

    def test_context_assigns_translation_to_current_request_without_changing_priority(self):
        raw, _, _ = imported_camera_base(); data = CompileInput.model_validate(raw)
        guide = model_context(data)['direction_guides'][0]
        self.assertEqual(guide['request_timeline'], 'complete_imported_base')
        self.assertNotIn('request_priority', guide)
        self.assertTrue(guide['opening_constraints']); self.assertTrue(guide['inserted_by_program'])
        self.assertFalse(request_overrides_stage(data, data.videos[0]))
        self.assertIn('Translate every source instruction once', guide['request_translation'])
        self.assertEqual(model_context(data)['request'], raw['request'])

    def test_no_camera_or_missing_source_evidence_keeps_previous_guide(self):
        for edit in ['camera_off', 'missing_hash', 'missing_baseline', 'source_changed']:
            raw, ref, _ = imported_camera_base(); base = raw['stage_imports'][0]['request_base']
            if edit == 'camera_off': base['include_camera'] = False
            if edit == 'missing_hash': base.pop('source_asset_sha256')
            if edit == 'missing_baseline': raw['stage_imports'][0].pop('request_base')
            if edit == 'source_changed': ref['guidance']['prompt_en'] = ref['guidance']['prompt_en'].replace('35mm', '50mm')
            data = CompileInput.model_validate(raw)
            self.assertIsNone(request_timeline_source(data, data.videos[0]), edit)
            if edit in {'camera_off', 'missing_hash'}:
                self.assertIn('From 1.8s to 4.6s', compact_stage_guide(data, data.videos[0], 'video'))

    def test_unknown_and_non_equivalent_guide_instructions_are_preserved(self):
        for before, after in [('the camera trucks left by about 2.6 m', 'the camera trucks right by about 2.6 m'),
                              ('From 1.8s to 4.6s', 'From 1.8s to 4.7s'),
                              ('both feet on the floor', 'one foot on the floor'),
                              ('to its own left', 'to its own right')]:
            raw, ref, source = imported_camera_base()
            changed = source.replace(before, after)
            ref['guidance']['prompt_en'] = changed
            raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(changed.encode()).hexdigest()
            data = CompileInput.model_validate(raw)
            self.assertIn(after, compact_stage_guide(data, data.videos[0], 'video'))
        raw, ref, source = imported_camera_base()
        unknown = 'From 8.0s to 8.5s, preserve the unusual reflection across the window.'
        ref['guidance']['prompt_en'] = source + '\n' + unknown
        data = CompileInput.model_validate(raw)
        self.assertIn(unknown, compact_stage_guide(data, data.videos[0], 'video'))

    def test_edited_request_keeps_user_priority_and_custom_notes(self):
        for change in ['request', 'preview']:
            raw, ref, _ = imported_camera_base()
            raw['request'] = '<Subject 1> walks naturally after 3 seconds. The camera pushes in after 8 seconds.'
            if change == 'preview': raw['stage_imports'][0]['request_base']['inserted_text'] = raw['request']
            ref['guidance']['prompt_en'] += '\nFrom 9.0s onward, preserve the selected room lighting.'
            data = CompileInput.model_validate(raw)
            self.assertTrue(request_overrides_stage(data, data.videos[0]))
            self.assertIsNone(request_timeline_source(data, data.videos[0]))
            text = compact_stage_guide(data, data.videos[0], 'video')
            self.assertNotIn('From 1.8s to 4.6s', text)
            self.assertIn('From 9.0s onward', text)
            self.assertEqual(model_context(data)['direction_guides'][0]['request_priority'], 'current_request')

    def test_same_origin_reimport_and_whitespace_keep_coverage_other_origins_do_not(self):
        raw, _, _ = imported_camera_base(); receipt = raw['stage_imports'][0]
        latest = copy.deepcopy(receipt); latest.pop('request_base'); raw['stage_imports'].append(latest)
        raw['request'] = raw['request'].replace(' ', '  ') + '\n'
        data = CompileInput.model_validate(raw)
        self.assertIsNotNone(request_timeline_source(data, data.videos[0]))
        latest['origin'] = ['different-scene', 'main']
        data = CompileInput.model_validate(raw)
        self.assertIsNone(request_timeline_source(data, data.videos[0]))

    def test_missing_camera_or_body_phase_keeps_that_guide_instruction(self):
        for line in ['From 1.8s to 4.6s, the camera trucks left by about 2.6 m with a smooth ease-in and ease-out.',
                     'From 7.2s to 10.0s, <Subject 1> stays still.']:
            raw, _, _ = imported_camera_base(); base = raw['stage_imports'][0]['request_base']
            raw['request'] = raw['request'].replace(line, '')
            base.update(source_text=raw['request'], inserted_text=raw['request'], edited_text=raw['request'], request_after_sha256=digest(raw['request']))
            data = CompileInput.model_validate(raw); guide = compact_stage_guide(data, data.videos[0], 'video')
            self.assertIn('From 1.8s to 4.6s' if 'trucks' in line else 'From 7.2s onward', guide)

    def test_client_uses_one_call_and_guide_only_output_is_still_rejected(self):
        raw, _, _ = imported_camera_base(); data = CompileInput.model_validate(raw)
        wire = dict(narrative_parts=[dict(action_en=raw['request'].replace('\n', ' '))], summary_en='<Subject 1> enters and sits, following <Video 1>.', estimated_duration_s=10, question=None)
        client = OllamaClient()
        with patch.object(client, '_request', side_effect=[dict(models=[dict(name='fixture', digest='fixture')]),
                dict(done=True, done_reason='stop', message=dict(content=json.dumps(wire)))]) as mocked:
            result = client.compile(data, 'fixture')
        self.assertEqual(result.status, 'proposal'); self.assertEqual(result.metrics.inference_calls, 1)
        self.assertEqual(mocked.call_count, 2)
        self.assertEqual(result.prompt.count('From 1.8s to 4.6s'), 1)
        with self.assertRaises(StructuralError): render(data, plan('{{guide:video_1}}'), input_hash(data))


if __name__ == '__main__': unittest.main()
