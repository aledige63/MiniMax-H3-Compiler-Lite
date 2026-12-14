import copy
import hashlib
import unittest

from pydantic import ValidationError

from app.compiler import render
from app.direction import SceneProp
from app.domain import CompileInput
from app.interpreter import input_hash, model_context
from app.stage_guides import compact_stage_guide
from test_m5 import plan
from test_stage_motion_natural import single_actor


class StageEnvironmentLayoutTests(unittest.TestCase):
    def fixture(self, bound=False, adapt=True):
        raw, ref, source = single_actor()
        if adapt:
            ref['guidance']['scene_props'][0]['environment_layout'] = 'adapt_to_stage'
        if bound:
            raw['active_units'].append(dict(subject=2, name='Room', role='environment', confirmed=True,
                sources=[dict(picture_id='room', attribute='environment')]))
        return raw, ref, source

    def test_explicit_adaptation_is_consistent_in_context_definition_retention_and_guide(self):
        for bound in [False, True]:
            with self.subTest(bound=bound):
                raw, _, _ = self.fixture(bound); before = copy.deepcopy(raw)
                data = CompileInput.model_validate(raw)
                context = model_context(data)
                self.assertEqual(context['stage_environment_layout'][0]['picture'], '<Picture 4>')
                output = render(data, plan('{{guide:video_1}} <Subject 1> rests her hands on her thighs, looks around and stands up naturally.'), 'layout').prompt
                sections = dict(part.split(':\n', 1) for part in output.split('\n\n') if ':\n' in part)
                self.assertIn('photo does not fix the screen layout', sections['subject_definitions'])
                self.assertIn('partially_preserved', sections['retention_analysis'])
                self.assertIn('placement and perspective adapt to the Stage guide', sections['retention_analysis'])
                self.assertIn('adapt its placement and perspective to the guide', sections['detailed_description'])
                self.assertIn('without adding a duplicate', output)
                self.assertIn('2.0s to 3.0s', output)
                self.assertIn('rests her hands on her thighs', output)
                self.assertNotIn('additional to', output)
                self.assertEqual(raw, before)

    def test_default_preserves_reference_scope_and_omits_new_field(self):
        raw, ref, _ = self.fixture(adapt=False)
        data = CompileInput.model_validate(raw); key = input_hash(data)
        self.assertNotIn('environment_layout', data.videos[0].guidance.scene_props[0].model_dump())
        self.assertNotIn('stage_environment_layout', model_context(data))
        result = render(data, plan('{{guide:video_1}} <Subject 1> waits.'), key)
        self.assertIn('fully_preserved - the referenced environment and its existing props', result.prompt)
        self.assertNotIn('photo does not fix', result.prompt)
        self.assertEqual(input_hash(CompileInput.model_validate(data.model_dump())), key)

    def test_same_photo_cannot_receive_conflicting_layout_choices(self):
        raw, ref, _ = self.fixture()
        prop = copy.deepcopy(ref['guidance']['scene_props'][0]); prop.pop('environment_layout')
        prop['name'] = 'table'; ref['guidance']['scene_props'].append(prop)
        with self.assertRaisesRegex(ValidationError, 'una sola scelta'):
            CompileInput.model_validate(raw)

    def test_adaptation_requires_an_existing_prop_and_an_active_environment_image(self):
        for changes in [dict(relation='additional', source_picture_id=None), dict(source_picture_id=None, locator_en='the sofa')]:
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                SceneProp.model_validate(dict(name='sofa', shape='the box', relation='existing',
                    source_picture_id='room', environment_layout='adapt_to_stage') | changes)
        for edit in ['excluded', 'identity', 'missing']:
            raw, _, _ = self.fixture()
            if edit == 'excluded': raw['pictures'][-1]['excluded'] = True
            if edit == 'identity': raw['pictures'][-1]['role'] = 'identity'
            if edit == 'missing': raw['pictures'].pop()
            with self.subTest(edit=edit), self.assertRaises(ValidationError):
                CompileInput.model_validate(raw)

    def test_inactive_guides_do_not_relax_an_environment_reference(self):
        raw, ref, _ = self.fixture(bound=True)
        ref['cut_usage'] = 'exclude'; ref['guidance']['enabled'] = False
        data = CompileInput.model_validate(raw)
        self.assertNotIn('stage_environment_layout', model_context(data))
        self.assertNotIn('photo does not fix', render(data, plan(), 'inactive').prompt)

    def test_human_joint_reference_is_scoped_separately_from_strict_motion(self):
        raw, _, _ = self.fixture(adapt=False)
        data = CompileInput.model_validate(raw)
        output = render(data, plan('{{guide:video_1}} <Subject 1> stands up naturally.'), 'body').prompt
        retention = output.split('retention_analysis:\n')[1].split('\n\ndetailed_description:')[0]
        self.assertIn('fully_preserved - camera viewpoint, framing and lens perspective', retention)
        self.assertIn('weak_reference for proxy joint angles and transition mechanics of <Subject 1>', retention)
        self.assertIn('starts seated upright on the sofa, with both feet on the floor', output)
        self.assertNotIn('knees at 90 degrees', output)
        self.assertNotIn('video editing', output)

    def test_custom_joint_constraints_and_notes_are_never_removed(self):
        raw, ref, source = self.fixture()
        source = source.replace('at a right angle', 'at 70 degrees')
        ref['guidance']['prompt_en'] = source + '\nKeep the left hand raised after 4 seconds.'
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(source.encode()).hexdigest()
        data = CompileInput.model_validate(raw)
        output = compact_stage_guide(data, data.videos[0], 'video')
        self.assertIn('at 70 degrees', output)
        self.assertIn('arms lowered at its sides', output)
        self.assertIn('Keep the left hand raised after 4 seconds.', output)

    def test_object_motion_gets_no_human_transition_policy(self):
        raw, _, _ = self.fixture()
        raw['active_units'][0]['role'] = 'object'
        raw['active_units'][0]['sources'] = raw['active_units'][0]['sources'][:1]
        raw['active_units'][0]['sources'][0]['attribute'] = 'object'
        raw['pictures'][0]['role'] = 'object'
        data = CompileInput.model_validate(raw)
        output = render(data, plan('{{guide:video_1}} <Subject 1> moves.'), 'object').prompt
        self.assertNotIn('weak_reference for proxy joint angles', output)
        self.assertNotIn('natural human performance', output)

    def test_picture_stage_layout_uses_the_same_explicit_policy(self):
        from test_stage_compact import StageValidatedWordingTests
        raw, ref = StageValidatedWordingTests().fixture()
        ref['guidance']['scene_props'][0]['environment_layout'] = 'adapt_to_stage'
        data = CompileInput.model_validate(raw)
        output = render(data, plan('{{guide:picture_3}} <Subject 1> waits.'), 'image').prompt
        self.assertIn('photo does not fix the screen layout', output)
        self.assertIn('adapt its placement and perspective', output)
        self.assertIn('knees at 90 degrees', output)  # Image guides keep their explicit poses.

    def test_equivalent_upright_opening_keeps_body_details_without_a_false_rejection(self):
        raw, _, _ = self.fixture()
        data = CompileInput.model_validate(raw)
        output = render(data, plan('{{guide:video_1}} The scene opens with <Subject 1> seated upright on the sofa, with both feet on the floor and hands resting on her thighs. <Subject 1> looks around the room. <Subject 1> stands up from the sofa in a natural and casual manner.'), 'upright').prompt
        detail = output.split('detailed_description:\n')[1]
        self.assertIn('The scene opens with <Subject 1> seated upright on the sofa, with both feet on the floor and hands resting on her thighs.', detail)
        self.assertIn('looks around the room', detail)
        self.assertIn('2.0s to 3.0s', detail)
        self.assertIn('The scene opens with', detail)

