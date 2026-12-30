"""Opening compatibility is about known state, not forbidden prose."""
import copy
import hashlib
import unittest
from app.compiler import StructuralError, guide_opening_conflicts, render
from app.direction import guide_opening_constraints, opening_facts
from app.domain import CompileInput
from app.interpreter import model_context
from test_stage_motion_natural import single_actor
from test_motion_guide_bindings import guided_input
from test_m5 import plan


class OpeningPolicyTests(unittest.TestCase):
    def exit_case(self):
        raw, ref, source = single_actor()
        source = source.replace('starts in this pose: seated upright with its knees bent at a right angle, both feet on the floor and its arms lowered at its sides, sitting on the sofa.',
                                'is standing upright with its arms relaxed at its sides.')
        source += '\nAt approximately 3.8s, the character mapped to the red mannequin named "A" leaves the frame on the left.\nFrom 4.6s onward, the character mapped to the red mannequin named "A" remains out of frame.\nFinal composition: the character mapped to the red mannequin named "A" is out of frame.'
        ref['guidance']['prompt_en'] = source
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(source.encode()).hexdigest()
        raw['stage_imports'][0]['request_base'] = dict(source_text='At the opening, <Subject 1> is in the center of the frame, facing the camera.')
        raw['request'] = 'At the opening, <Subject 1> is in the center of the frame, facing the camera.\n<Subject 1> turns right and leaves on the left at 3.8s, then stays out of frame.'
        raw['stage_imports'][0]['request_base'] = dict(source_text=raw['request'], inserted_text=raw['request'],
            request_after_sha256=hashlib.sha256(raw['request'].encode()).hexdigest())
        return raw, ref

    def test_exit_and_final_absence_do_not_change_initial_presence_or_pose(self):
        raw, _=self.exit_case();data=CompileInput.model_validate(raw)
        facts=guide_opening_constraints(data,data.videos[0])['<Subject 1>']
        self.assertEqual(facts['presence'],'in_frame');self.assertEqual(facts['pose'],'standing')
        for prefix in ['The scene opens with','The shot begins with','At the opening,','Initially,','The first frame shows']:
            text=f'{prefix} <Subject 1> standing in the center of the frame, facing the camera.'
            narrative='{{guide:video_1}} '+text+' At 3.8s, <Subject 1> leaves on the left. From 4.6s onward, <Subject 1> stays out of frame.'
            result=render(data,plan(narrative),'exit')
            expected = ('<Subject 1> is standing in the center of the frame, facing the camera.'
                        if prefix == 'The scene opens with' else text.removeprefix('Initially, '))
            for exact in [expected,'At 3.8s, <Subject 1> leaves on the left.','From 4.6s onward, <Subject 1> stays out of frame.']:
                self.assertIn(exact,result.prompt)

    def test_real_state_conflicts_have_specific_diagnostics(self):
        raw, _=self.exit_case();data=CompileInput.model_validate(raw)
        for body,reason in [('seated on the sofa','posa'),('outside the frame','presenza in campo'),
                            ('standing on the left','posizione nel frame'),('standing with her back to the camera','orientamento')]:
            with self.subTest(body=body),self.assertRaisesRegex(StructuralError,reason+' incompatibile'):
                render(data,plan('{{guide:video_1}} The scene opens with <Subject 1> '+body+'.'),'bad')

    def test_delayed_entry_is_protected_per_subject_including_multiple_figures(self):
        data=CompileInput.model_validate(guided_input())
        facts=guide_opening_constraints(data,data.videos[0]);self.assertEqual(facts['<Subject 5>']['presence'],'out_of_frame')
        self.assertEqual(facts['<Subject 8>']['presence'],'in_frame')
        coherent='{{guide:video_3}} The scene opens with <Subject 5> outside the frame. Initially, <Subject 8> is partly visible on the left.'
        self.assertEqual(guide_opening_conflicts(data,coherent),[])
        interpretation = plan(coherent + ' A sign reads "The scene opens here."').model_copy(
            update={'summary_en': '<Subject 5> enters later.'})
        result = render(data, interpretation, 'delayed-entry')
        description = result.prompt.split('detailed_description:\n', 1)[1]
        self.assertTrue(description.startswith('[Shot 1] From the first frame, '))
        self.assertNotIn('the camera frames the scene.', description)
        self.assertIn('<Subject 5> is outside the frame.', description)
        self.assertIn('A sign reads "The scene opens here."', description)
        self.assertTrue(guide_opening_conflicts(data,'{{guide:video_3}} At the opening, <Subject 5> is walking.'))

    def test_structured_initial_state_is_used_without_reading_final_state(self):
        raw,ref=self.exit_case();binding=raw['stage_imports'][0]['references']['g']
        binding['opening_states']={ref['guidance']['mappings'][0]['figure']:dict(presence='in_frame',pose_en='standing upright')}
        data=CompileInput.model_validate(raw)
        self.assertEqual(guide_opening_constraints(data,data.videos[0])['<Subject 1>']['presence'],'in_frame')
        binding['opening_states'][ref['guidance']['mappings'][0]['figure']]['presence']='out_of_frame'
        data=CompileInput.model_validate(raw)
        self.assertTrue(guide_opening_conflicts(data,'Initially, <Subject 1> is standing.'))

    def test_feet_or_hand_contacts_are_not_confused_with_seated_support(self):
        raw,_,_=single_actor();data=CompileInput.model_validate(raw)
        for text in ['seated on the sofa with both feet on the floor',
                     'seated with both feet on the floor and her hands on her thighs, sitting on the sofa',
                     'sitting on the couch with her hands resting on the cushion']:
            self.assertEqual(opening_facts(text)['support'],'sofa')
            self.assertEqual(guide_opening_conflicts(data,'The scene opens with <Subject 1> '+text+'.'),[])
        self.assertEqual(opening_facts('seated on the floor')['support'],'floor')

    def test_unknown_wording_negation_and_future_action_are_not_guessed(self):
        data=CompileInput.model_validate(guided_input())
        for text in ['At the opening, <Subject 5> will enter later.',
                     'Initially, <Subject 5> is not walking.',
                     'The scene opens with <Subject 5> introduced in the soundtrack.']:
            self.assertEqual(guide_opening_conflicts(data,text),[])

    def test_later_shot_opening_and_quoted_text_are_not_the_initial_state(self):
        raw,_,_=single_actor();data=CompileInput.model_validate(raw)
        text='{{shot:s1}} {{guide:video_1}} The scene opens with <Subject 1> seated. {{shot:s2}} The shot begins with <Subject 1> standing.'
        self.assertEqual(guide_opening_conflicts(data,text),[])
        self.assertEqual(guide_opening_conflicts(data,'A sign reads "The scene opens with <Subject 1> standing."'),[])
        self.assertTrue(guide_opening_conflicts(data,'{{guide:video_1}} The scene opens with <Subject 1> standing.'))

    def test_context_and_renderer_share_the_same_constraints_without_changing_input(self):
        raw,_=self.exit_case();data=CompileInput.model_validate(raw);before=copy.deepcopy(data.model_dump())
        guide=model_context(data)['direction_guides'][0]
        self.assertEqual(guide['opening_constraints'],guide_opening_constraints(data,data.videos[0]))
        self.assertIn('later exit',guide['opening_authority'])
        self.assertEqual(data.model_dump(),before)
