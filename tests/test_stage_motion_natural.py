"""Single-proxy Stage wording, request preservation and camera boundaries."""
import copy
import hashlib
import json
import unittest
from unittest.mock import patch

from app.compiler import StructuralError, render
from app.domain import CompileInput
from app.interpreter import OllamaClient, input_hash, model_context
from app.narrative import NarrativePlan, response_schema
from app.inline_direction import request_segments
from app.stage_guides import motion_guide_segments
from pydantic import ValidationError
from app.stage_guides import compact_stage_guide
from test_stage_compact import stage_input
from test_m5 import plan


def single_actor():
    raw, ref, _ = stage_input('video')
    source = '\n'.join([
        'Use the reference video as a combined guide for camera movement and the movement of the character mapped to the red mannequin named "A". Follow its timing, trajectory, changes of orientation and evolving framing.',
        'The red mannequin named "A" represents its assigned character\'s movement, position and orientation. Its identity, appearance, clothing and environment come from separate references.',
        'Render the assigned character, not the red mannequin shape.',
        'The white box represents a sofa in the final scene (about 1.8 m long, 0.80 m wide and 0.44 m tall). Replace it with the intended sofa, consistent with the scene\'s visual style; do not reproduce the white box.',
        "Exclude the floor grid and do not transfer the reference video's audio.",
        'A 5-second continuous shot in horizontal 16:9 framing, with no cuts.',
        'Opening: a static eye-level view with a 35mm lens: full shot of the character mapped to the red mannequin named "A", three-quarter view from its left, facing the camera.',
        'The character of the red mannequin named "A" starts in this pose: seated upright with its knees bent at a right angle, both feet on the floor and its arms lowered at its sides, sitting on the sofa.',
        'The camera remains stationary for the whole shot.',
        'From 2.0s to 3.0s, the character of the red mannequin named "A" stands up from the sofa, ending standing upright with its arms relaxed at its sides.',
        'From 3.0s onward, the character mapped to the red mannequin named "A" remains stationary in the scene.',
        'Final composition: eye-level, 35mm lens; full shot, three-quarter view from its left, facing the camera, matching the reference.',
        'Transfer the character’s path and orientation without reproducing the mannequin’s rigid mechanical appearance.',
    ])
    ref['guidance']['prompt_en'] = source
    raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(source.encode()).hexdigest()
    raw['declared_duration_s'] = 5
    raw['request'] = '<Subject 1> è seduta sul divano con le mani appoggiate alle cosce, si guarda intorno e si alza in modo naturale.'
    raw['pictures'].append(dict(id='room', slot=4, role='environment', name='Room',
        description_en='a room with a sofa', confirmed=True, linked_to_h3=True))
    ref['guidance']['scene_props'] = [dict(name='sofa', shape='the white box', relation='existing',
        source_picture_id='room', locator_en='sofa')]
    raw['stage_imports'][0]['request_base'] = dict(source_text=raw['request'], inserted_text=raw['request'],
        request_after_sha256=hashlib.sha256(raw['request'].encode()).hexdigest())
    return raw, ref, source


class StageNaturalMotionTests(unittest.TestCase):
    def test_single_actor_is_compacted_without_losing_timing_pose_or_manual_notes(self):
        raw, ref, source = single_actor()
        ref['guidance']['prompt_en'] += '\nKeep the left hand raised after 4 seconds.'
        before = copy.deepcopy(raw)
        data = CompileInput.model_validate(raw); fingerprint = input_hash(data)
        text = compact_stage_guide(data, data.videos[0], 'video')
        for expected in ['<Subject 1>', '2.0s to 3.0s', '3.0s onward', '35mm',
                         'three-quarter view from its left', 'both feet on the floor',
                         'starts seated upright', 'camera remains stationary',
                         'natural human performance', 'explicit poses, contacts and user direction',
                         'Keep the left hand raised after 4 seconds.']:
            self.assertIn(expected, text)
        for removed in ['1.8 m', 'represents its assigned character', 'Render the assigned character',
                        'whose proxy enters later', 'following declared opening', 'rigid mechanical appearance']:
            self.assertNotIn(removed, text)
        self.assertLess(len(text.split()), 260)
        self.assertEqual(raw, before); self.assertEqual(input_hash(data), fingerprint)
        self.assertEqual(data.videos[0].guidance.prompt_en, ref['guidance']['prompt_en'])

    def test_single_actor_header_is_bound_to_the_imported_mapping_and_source_hash(self):
        for edit in ['mapping', 'source', 'provenance']:
            raw, ref, source = single_actor()
            if edit == 'mapping': ref['guidance']['mappings'][0]['figure'] = 'the blue mannequin named "B"'
            if edit == 'source': ref['guidance']['prompt_en'] = source.replace('35mm', '50mm')
            if edit == 'provenance': raw['stage_imports'] = []
            data = CompileInput.model_validate(raw)
            self.assertIsNone(compact_stage_guide(data, data.videos[0], 'video'))

    def test_delayed_entry_of_one_subject_is_retained_and_no_static_camera_is_invented(self):
        raw, ref, source = single_actor()
        source = source.replace('a static eye-level view', 'an eye-level view').replace('The camera remains stationary for the whole shot.',
            'The character mapped to the red mannequin named "A" remains outside the frame until 1.0s, then enters from the left.')
        ref['guidance']['prompt_en'] = source
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(source.encode()).hexdigest()
        data = CompileInput.model_validate(raw); text = compact_stage_guide(data, data.videos[0], 'video')
        self.assertIn('outside the frame until 1.0s', text); self.assertIn('enters from the left', text)
        self.assertNotIn('static', text); self.assertNotIn('camera remains stationary', text)

    def test_object_motion_does_not_receive_a_human_body_instruction(self):
        raw, _, _ = single_actor()
        raw['active_units'][0]['role'] = 'object'
        raw['active_units'][0]['sources'][0]['attribute'] = 'object'
        raw['active_units'][0]['sources'] = raw['active_units'][0]['sources'][:1]
        raw['pictures'][0]['role'] = 'object'
        data = CompileInput.model_validate(raw)
        self.assertNotIn('natural human performance', compact_stage_guide(data, data.videos[0], 'video'))

    def test_context_requires_request_actions_and_distinguishes_body_details_from_presence(self):
        raw, _, _ = single_actor(); context = model_context(CompileInput.model_validate(raw))
        guide = context['direction_guides'][0]
        self.assertEqual(guide['format'], 'stage_compact_v4')
        self.assertIn('hand/foot contacts, gaze, posture and naturalness', guide['request_translation'])
        self.assertIn('wording alone is not a conflict', guide['opening_authority'])
        self.assertIn('compatible hand/foot contacts', guide['opening_authority'])

    def test_model_cannot_emit_the_program_owned_guide_or_replace_actions_with_it(self):
        raw, _, _ = single_actor(); data = CompileInput.model_validate(raw)
        wire = dict(narrative_parts=[dict(guide_id='video_1')], summary_en='The Subject stands up naturally.', estimated_duration_s=5, question=None)
        with patch.object(OllamaClient, '_request', side_effect=[dict(models=[dict(name='fixture', digest='fixture')]),
                dict(done=True, done_reason='stop', message=dict(content=json.dumps(wire)))]) as mocked:
            result = OllamaClient().compile(data, 'fixture')
        self.assertEqual(result.status, 'error'); self.assertEqual(result.error_code, 'missing_essential_data')
        self.assertTrue(result.issues); self.assertIsNone(result.prompt)
        self.assertEqual(result.metrics.inference_calls, 1); self.assertEqual(mocked.call_count, 2)

    def test_request_details_and_regia_notes_keep_their_source_phase(self):
        raw, _, _ = single_actor()
        raw['request'] = '[[regia:c1]] <Subject 1> tiene le mani sulle cosce e si guarda intorno. Dopo due secondi [[regia:c2]] <Subject 1> si alza in modo naturale.'
        raw['camera_blocks'] = [dict(id='c1', camera=dict(framing='full', angle='eye_level')),
                                dict(id='c2', camera=dict(notes='Fino a quando si ferma.'))]
        data = CompileInput.model_validate(raw); before = data.model_dump()
        narrative = ('{{segment:r1}} {{guide:video_1}} <Subject 1> rests both hands on the thighs and looks around. '
                     '{{segment:r2}} <Subject 1> stands up naturally, shifting weight forward.')
        interpretation = plan(narrative).model_copy(update={'camera_notes_en': {'c2': 'Until the Subject stops.'}})
        output = render(data, interpretation, 'natural').prompt
        detail = output.split('detailed_description:\n')[1].split('overall_soundscape:')[0]
        self.assertLess(detail.index('hands on the thighs'), detail.index('After 2 seconds'))
        self.assertLess(detail.index('After 2 seconds'), detail.index('Until the Subject stops.'))
        self.assertLess(detail.index('Until the Subject stops.'), detail.index('stands up naturally'))
        self.assertIn('eye-level full shot', detail); self.assertEqual(detail.count('[Shot 1]'), 1)
        self.assertNotIn('following declared opening', detail); self.assertEqual(data.model_dump(), before)
        missing = interpretation.model_copy(update={'narrative_en': '{{segment:r1}} {{guide:video_1}} {{segment:r2}} <Subject 1> stands up.'})
        with self.assertRaisesRegex(StructuralError, 'sola guida Stage'):
            render(data, missing, 'missing')

    def test_pure_dialogue_request_remains_a_dialogue_event(self):
        raw, _, _ = single_actor(); raw['request'] = 'd1'
        raw['dialogues'] = [dict(id='d1', text='Hello.', language='English', speaker_subject=1, confirmed=True)]
        result = render(CompileInput.model_validate(raw), plan('{{guide:video_1}} {{dialogue:d1}}'), 'dialogue')
        self.assertEqual(result.prompt.count('<d>[English] Hello.</d>'), 1)

    def test_full_cut_guide_is_available_only_in_the_first_regia_span(self):
        raw, _, _ = single_actor()
        raw.update(request='[[regia:c1]] <Subject 1> attende. Dopo due secondi [[regia:c2]] <Subject 1> si alza.',
                   camera_blocks=[dict(id='c1', camera=dict(framing='full')), dict(id='c2', camera=dict(notes='Fino a quando <Subject 1> si ferma.'))])
        data = CompileInput.model_validate(raw)
        self.assertEqual(model_context(data)['direction_guides'][0]['segment_id'], 'r1')
        schema = response_schema(data)['anyOf'][0]['properties']['narrative_parts']['properties']
        self.assertNotIn('video_1', json.dumps(schema['r1']))
        self.assertNotIn('video_1', json.dumps(schema['r2']))
        wire = dict(narrative_parts={'r1': [dict(guide_id='video_1'), dict(action_en='<Subject 1> waits.')],
                                    'r2': [dict(guide_id='video_1'), dict(action_en='<Subject 1> stands.')]},
                    summary_en='The Subject waits and stands.', estimated_duration_s=5, question=None)
        with self.assertRaisesRegex(ValidationError, 'primo tratto'):
            NarrativePlan.model_validate(wire, context={'request_segments': request_segments(data), 'guide_segments': motion_guide_segments(data)})
        wire['narrative_parts'] = {'r1': [dict(action_en='<Subject 1> waits.')], 'r2': [dict(action_en='<Subject 1> stands.')]}
        wire['summary_en'] = 'The camera follows the Subject.'
        result = NarrativePlan.model_validate(wire, context={'request_segments': request_segments(data), 'guide_segments': motion_guide_segments(data)}).interpretation()
        self.assertEqual(result.narrative_en.count('{{guide:video_1}}'), 1)
        self.assertLess(result.narrative_en.index('{{guide:video_1}}'), result.narrative_en.index('waits.'))
        self.assertEqual(result.summary_en, '<Subject 1> waits. <Subject 1> stands.')
        self.assertEqual(response_schema(data)['anyOf'][0]['properties']['camera_notes_en']['properties']['c2']['enum'], ['Until <Subject 1> stops.'])

    def test_different_camera_endpoints_and_nonstandard_joint_constraints_are_not_merged(self):
        raw, ref, source = single_actor()
        source = source.replace('at a right angle', 'at 70 degrees').replace('Final composition: eye-level, 35mm lens;', 'Final composition: eye-level, 50mm lens;')
        ref['guidance']['prompt_en'] = source
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(source.encode()).hexdigest()
        data = CompileInput.model_validate(raw)
        text = compact_stage_guide(data, data.videos[0], 'video')
        self.assertIn('at 70 degrees', text); self.assertIn('50mm', text); self.assertIn('35mm', text)
        self.assertIn('Final composition:', text); self.assertIn('Opening:', text)
        self.assertNotIn('knees at 90 degrees', text)

    def test_equivalent_seated_opening_keeps_its_body_details(self):
        raw, _, _ = single_actor(); data = CompileInput.model_validate(raw)
        narrative = '{{guide:video_1}} The scene opens with <Subject 1> sitting on the sofa with her hands resting on her thighs. <Subject 1> looks around and stands up naturally.'
        result = render(data, plan(narrative), 'equivalent')
        detail = result.prompt.split('detailed_description:\n')[1].split('overall_soundscape:')[0]
        self.assertIn('<Subject 1> is sitting on the sofa with her hands resting on her thighs.', detail)
        self.assertIn('<Subject 1> looks around and stands up naturally.', detail)
        self.assertEqual(result.interpretation.narrative_en, narrative)
        for changed in ['standing beside the sofa', 'sitting on the chair']:
            with self.assertRaisesRegex(StructuralError, 'incompatibile'):
                render(data, plan(narrative.replace('sitting on the sofa', changed)), 'different')
        raw['videos'][0]['guidance']['prompt_en'] += '\n<Subject 1> is outside the frame until 1s.'
        with self.assertRaisesRegex(StructuralError, 'incompatibile'):
            render(CompileInput.model_validate(raw), plan(narrative), 'late')

    def body_opening(self):
        raw, ref, source = single_actor()
        raw['active_units'].append(dict(subject=2, name='Room', role='environment', confirmed=True,
            sources=[dict(picture_id='room', attribute='environment')]))
        narrative = ('{{guide:video_1}} The scene opens with <Subject 1> seated in a natural pose '
            'with her hands on her thighs on the sofa in <Subject 2>. After 2 seconds, <Subject 1> stands up.')
        return raw, ref, source, narrative

    def test_body_details_before_the_support_object_keep_every_constraint(self):
        raw, ref, _, narrative = self.body_opening()
        ref['guidance']['prompt_en'] += '\nKeep the left hand raised after 4 seconds.'
        data = CompileInput.model_validate(raw); before = data.model_dump(); key = input_hash(data)
        interpretation = plan(narrative); original = interpretation.model_dump()
        result = render(data, interpretation, key)
        detail = result.prompt.split('detailed_description:\n')[1].split('overall_soundscape:')[0]
        exact = '<Subject 1> is seated in a natural pose with her hands on her thighs on the sofa in <Subject 2>.'
        for value in [exact, 'After 2 seconds, <Subject 1> stands up.', '35mm',
                      'camera remains stationary', '2.0s to 3.0s', 'Keep the left hand raised after 4 seconds.']:
            self.assertIn(value, detail)
        self.assertLess(detail.index(exact), detail.index('After 2 seconds'))
        self.assertEqual(detail.count('The red mannequin'), 0)
        self.assertEqual(data.model_dump(), before); self.assertEqual(input_hash(data), key)
        self.assertEqual(interpretation.model_dump(), original)
        self.assertEqual(result.interpretation.narrative_en, narrative)

    def test_body_refinements_do_not_exempt_incompatible_placements_or_poses(self):
        raw, _, _, narrative = self.body_opening(); data = CompileInput.model_validate(raw)
        for before, after in [('seated in a natural pose', 'standing in a natural pose'),
                              ('on the sofa in', 'on the chair in'),
                              ('on the sofa in', 'on the armrest of the sofa in'),
                              ('on the sofa in', 'on the sofa armrest in'),
                              ('in <Subject 2>.', 'in <Picture 1>.'),
                              ('in <Subject 2>.', 'in <Subject 2>, outside the frame.')]:
            with self.subTest(after=after), self.assertRaisesRegex(StructuralError, 'incompatibile'):
                render(data, plan(narrative.replace(before, after)), 'incompatible')

    def test_compatible_opening_does_not_depend_on_source_template_receipt_or_human_role(self):
        for change in ['delayed', 'edited_source', 'no_receipt', 'object']:
            raw, ref, source, narrative = self.body_opening()
            if change == 'delayed': ref['guidance']['prompt_en'] += '\n<Subject 1> is outside the frame until 1s.'
            if change == 'edited_source': ref['guidance']['prompt_en'] = source.replace('35mm', '50mm')
            if change == 'no_receipt': raw['stage_imports'] = []
            if change == 'object':
                raw['active_units'][0]['role'] = 'object'
                raw['active_units'][0]['sources'] = raw['active_units'][0]['sources'][:1]
                raw['active_units'][0]['sources'][0]['attribute'] = 'object'
                raw['pictures'][0]['role'] = 'object'
            with self.subTest(change=change):
                if change=='delayed':
                    with self.assertRaisesRegex(StructuralError,'presenza in campo incompatibile'):
                        render(CompileInput.model_validate(raw),plan(narrative),'delayed')
                else:
                    result = render(CompileInput.model_validate(raw), plan(narrative), 'compatible')
                    self.assertIn('<Subject 1> is seated in a natural pose with her hands on her thighs on the sofa in <Subject 2>.', result.prompt)
                    self.assertIn('After 2 seconds, <Subject 1> stands up.', result.prompt)


class StageImportedOpeningTests(unittest.TestCase):
    def case(self):
        raw, ref, source = single_actor()
        opening = 'At the opening, <Subject 1> is in the center of the frame, facing the camera.'
        raw['stage_imports'][0]['request_base'] = dict(source_text=opening)
        raw['request'] = opening + '\n<Subject 1> breathes naturally, turns her head left and stands from 2s to 3s.'
        raw['stage_imports'][0]['request_base'] = dict(source_text=raw['request'], inserted_text=raw['request'],
            request_after_sha256=hashlib.sha256(raw['request'].encode()).hexdigest())
        narrative = ('The scene opens with <Subject 1> in the center of the frame, facing the camera. '
                     '<Subject 1> is seated upright on the sofa, breathing normally and fully relaxed. '
                     '{{guide:video_1}} From 0s to 2s, <Subject 1> turns her head to the left, then faces the camera. '
                     'From 2s to 3s, <Subject 1> stands up and relaxes her arms at her sides.')
        return raw, ref, source, opening, narrative

    def test_imported_opening_keeps_its_body_details_and_timing(self):
        raw, _, _, _, narrative = self.case(); data = CompileInput.model_validate(raw); frozen = data.model_dump()
        interpretation=plan(narrative); original=interpretation.model_dump()
        output = render(data, interpretation, 'imported-opening').prompt
        for value in ['<Subject 1> is in the center of the frame, facing the camera.',
                      'breathing normally','fully relaxed','head to the left','2s to 3s','arms at her sides']:
            self.assertIn(value, output)
        self.assertEqual(data.model_dump(), frozen); self.assertEqual(interpretation.model_dump(),original)

    def test_unchanged_request_still_rejects_different_placement_or_delayed_entry(self):
        for variant in ['position','entry']:
            raw, ref, source, opening, narrative = self.case()
            if variant=='position': narrative=narrative.replace('center of the frame','left of the frame',1)
            if variant=='entry':
                source+='\nThe character remains outside the frame until 1s.';ref['guidance']['prompt_en']=source
                raw['stage_imports'][0]['references']['g']['source_prompt_sha256']=hashlib.sha256(source.encode()).hexdigest()
            with self.subTest(variant=variant), self.assertRaisesRegex(StructuralError,'incompatibile'):
                render(CompileInput.model_validate(raw),plan(narrative),'opening-rejected')

    def test_regia_and_segment_events_and_other_subjects_are_not_rewritten(self):
        from app.compiler import guide_opening_conflicts
        raw, _, _, _, narrative = self.case();data=CompileInput.model_validate(raw)
        tail=' {{camera_block:c1}} {{segment:r2}} At the opening, <Subject 2> enters.'
        self.assertEqual(guide_opening_conflicts(data,'{{segment:r1}} '+narrative+tail),[])
