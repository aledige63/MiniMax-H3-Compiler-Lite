"""Full-cut Stage guide insertion never depends on model marker recall."""
import copy
import json
import unittest
from unittest.mock import patch
from pydantic import ValidationError
from app.compiler import render
from app.domain import CompileInput
from app.interpreter import OllamaClient, model_context
from app.narrative import NarrativePlan, response_schema
from app.stage_guides import motion_guide_prefix, motion_guide_segments
from test_stage_motion_natural import single_actor
from test_m5 import picture


class StageGuidePrefixTests(unittest.TestCase):
    def data(self):
        raw, _, _ = single_actor()
        raw['request'] = '<Subject 1> turns to her own right, toward screen left, and walks along <Video 1> until she exits at 4s.'
        return CompileInput.model_validate(raw)

    def wire(self, parts=None):
        return dict(narrative_parts=parts if parts is not None else [dict(action_en=(
            '<Subject 1> turns to her own right, toward screen left, and walks along <Video 1> until she exits at 4s.'))],
            summary_en='<Subject 1> walks to screen left along <Video 1>.', estimated_duration_s=5, question=None)

    def assemble(self, data, wire):
        return NarrativePlan.model_validate(wire, context={'guide_prefix': motion_guide_prefix(data)}).interpretation()

    def test_literal_video_reference_is_preserved_and_full_guide_is_inserted_once(self):
        data=self.data(); before=copy.deepcopy(data.model_dump()); wire=self.wire(); original=copy.deepcopy(wire)
        context=model_context(data)['direction_guides'][0]
        self.assertTrue(context['inserted_by_program']); self.assertEqual(context['placement'],'opening')
        self.assertNotIn('segment_id',context); self.assertEqual(motion_guide_segments(data),{})
        schema=response_schema(data); self.assertNotIn('#/$defs/GuidePart',json.dumps(schema['anyOf'][0]))
        interpretation=self.assemble(data,wire)
        self.assertEqual(interpretation.narrative_en.count('{{guide:video_1}}'),1)
        self.assertIn(wire['narrative_parts'][0]['action_en'],interpretation.narrative_en)
        detail=render(data,interpretation,'prefix').prompt.split('detailed_description:\n')[1]
        self.assertEqual(detail.count('No proxy figures'),1)
        for kept in ['own right','screen left','along <Video 1>','4s']:
            self.assertIn(kept,detail)
        self.assertEqual(data.model_dump(),before); self.assertEqual(wire,original)

    def test_real_client_path_needs_one_call_and_no_model_guide_event(self):
        client=OllamaClient(); data=self.data()
        with patch.object(client,'_request',side_effect=[dict(models=[dict(name='fixture',digest='fixture')]),
                dict(done=True,done_reason='stop',message=dict(content=json.dumps(self.wire())))]) as mocked:
            result=client.compile(data,'fixture')
        self.assertEqual(result.status,'proposal'); self.assertEqual(result.metrics.inference_calls,1)
        self.assertEqual(mocked.call_count,2); self.assertIn('toward screen left',result.prompt)

    def test_missing_actions_and_explicit_duplicate_are_rejected_without_filling_prose(self):
        for parts in [[],[dict(guide_id='video_1')],[dict(guide_id='video_1'),dict(action_en='<Subject 1> walks.')]]:
            with self.subTest(parts=parts), self.assertRaises(ValidationError):
                self.assemble(self.data(),self.wire(parts))

    def test_leading_shot_and_camera_events_keep_their_order(self):
        parts=[dict(shot_id='s1'),dict(camera_id='main'),dict(action_en='<Subject 1> walks.'),dict(shot_id='s2'),dict(action_en='<Subject 1> stops.')]
        narrative=self.assemble(self.data(),self.wire(parts)).narrative_en
        self.assertEqual(narrative,'{{shot:s1}} {{camera:main}} {{guide:video_1}} <Subject 1> walks. {{shot:s2}} <Subject 1> stops.')

    def test_other_guides_still_require_their_explicit_events(self):
        raw=self.data().model_dump(); raw['pictures'].append(picture(id='style',slot=8,role='style'))
        data=CompileInput.model_validate(raw); schema=response_schema(data)
        self.assertEqual(schema['$defs']['GuidePart']['properties']['guide_id']['enum'],['picture_8'])
        parts=[dict(guide_id='picture_8'),dict(action_en='<Subject 1> walks along <Video 1>.')]
        interpretation=self.assemble(data,self.wire(parts))
        self.assertIn('{{guide:picture_8}}',interpretation.narrative_en)
        self.assertTrue(render(data,interpretation,'mixed').structural_checks_passed)

    def test_historical_plans_questions_and_unrecognized_guides_are_unchanged(self):
        wire=self.wire([dict(guide_id='video_1'),dict(action_en='<Subject 1> walks.')])
        self.assertEqual(NarrativePlan.model_validate(wire).interpretation().narrative_en,
                         '{{guide:video_1}} <Subject 1> walks.')
        question=dict(narrative_parts=None,summary_en=None,estimated_duration_s=None,question='Which direction?')
        self.assertEqual(self.assemble(self.data(),question).question,'Which direction?')
        raw=self.data().model_dump();raw['stage_imports']=[];data=CompileInput.model_validate(raw)
        self.assertEqual(motion_guide_prefix(data),[])
        self.assertFalse(model_context(data)['direction_guides'][0].get('inserted_by_program',False))
        self.assertIn('#/$defs/GuidePart',json.dumps(response_schema(data)['anyOf'][0]))


if __name__ == '__main__': unittest.main()
