"""Guide labels and grid scope: literal mappings, no real model calls."""
import copy
import json
import unittest
from unittest.mock import patch

from app.compiler import StructuralError, render
from app.domain import CompileInput
from app.interpreter import OllamaClient, input_hash
import test_m5 as m5
from test_motion_guide_bindings import guided_input, plan, GUIDE


class GuideSummaryTokenTests(unittest.TestCase):
    def test_summary_uses_active_guide_h3_token_and_preserves_input_and_original_plan(self):
        data=CompileInput.model_validate(guided_input());before=data.model_dump();hash_before=input_hash(data)
        source=plan(summary='<Subject 5> enters following the video_3 guide.');original=source.model_dump()
        result=render(data,source,hash_before)
        expected='<Subject 5> enters following the <Video 3> guide.'
        self.assertIn(expected,result.prompt)
        self.assertEqual(result.interpretation.summary_en,expected)
        self.assertEqual(source.model_dump(),original)
        self.assertEqual(data.model_dump(),before)
        self.assertEqual(input_hash(data),hash_before)
        self.assertEqual(result.prompt.count(GUIDE),1)
        self.assertIn('no appearance, background, floor grid or audio transfer',result.prompt)
        self.assertEqual(render(data,result.interpretation,hash_before).prompt,result.prompt)

    def test_picture_and_video_guide_ids_use_exact_active_slots_not_unit_or_filename_ids(self):
        raw=guided_input();raw['pictures'].append(m5.picture(id='style',slot=2,role='style'))
        data=CompileInput.model_validate(raw)
        summary='Use the video_3 guide with the picture_2 style guide and <Picture 4> for appearance.'
        source=plan(narrative='{{guide:video_3}} {{guide:picture_2}}',summary=summary)
        result=render(data,source,'labels')
        self.assertEqual(result.interpretation.summary_en,'Use the <Video 3> guide with the <Picture 2> style guide and <Picture 4> for appearance.')
        self.assertNotIn('<Video 1>',result.prompt)
        self.assertNotIn('video_3 guide',result.prompt)

    def test_unavailable_aliases_are_rejected_without_guessing_or_exposing_prose(self):
        for alias in ['video_1','video_30','picture_4']:
            with self.subTest(alias=alias),self.assertRaises(StructuralError) as error:
                render(CompileInput.model_validate(guided_input()),plan(summary='PRIVATE_PROSE follows '+alias+' guide.'),'unknown')
            self.assertIn('guida non disponibile',str(error.exception))
            self.assertNotIn('PRIVATE_PROSE',str(error.exception))
        raw=guided_input();raw['videos'][0]['guidance']['enabled']=False
        raw['videos'][0]['cut_usage']='exclude'
        with self.assertRaisesRegex(StructuralError,'guida non disponibile'):
            render(CompileInput.model_validate(raw),plan(narrative='<Subject 5> waits.',summary='Use video_3 guide.'),'inactive')

    def test_existing_tokens_filenames_and_larger_words_are_not_rewritten(self):
        data=CompileInput.model_validate(guided_input())
        summary='The <Video 3> guide is used; video_3.mp4, my_video_3 and video_3_suffix are labels.'
        result=render(data,plan(summary=summary),'exact')
        self.assertEqual(result.interpretation.summary_en,summary)
        self.assertEqual(render(data,plan(summary='The VIDEO_3 guide is used.'),'case').interpretation.summary_en,'The <Video 3> guide is used.')
        for malformed in ['<video_3> guide','{{guide:video_3}} guide']:
            with self.assertRaises(StructuralError):render(data,plan(summary=malformed),'invalid')
        summary='x' * 692 + ' video_3'
        self.assertEqual(len(summary),700)
        with self.assertRaisesRegex(StructuralError,'limite di lunghezza'):
            render(data,plan(summary=summary),'length')

    def test_grid_exclusion_is_for_motion_guides_not_continuation_sources_or_target_pictures(self):
        for role in ['camera','subject_motion','camera_and_subject_motion']:
            raw=guided_input();raw['videos'][0]['role']=role
            if role=='camera':raw['videos'][0]['guidance']['mappings']=[]
            result=render(CompileInput.model_validate(raw),plan(),'grid')
            retention=result.prompt.split('retention_analysis:\n')[1].split('\n\ndetailed_description:')[0]
            self.assertIn('no appearance, background, floor grid or audio transfer',retention)
            self.assertEqual(result.prompt.count(GUIDE),1)
        raw=guided_input();raw['videos'][0].update(role='continuation',guidance=None)
        raw['continuity']=dict(mode='video_reference',video_id='v3',declared_state='<Subject 5> attende.')
        result=render(CompileInput.model_validate(raw),plan(narrative='<Subject 5> waits.',summary='<Subject 5> waits using <Video 3> as continuation.'),'continuation')
        self.assertNotIn('floor grid',result.prompt)
        self.assertIn('declared continuation relationship',result.prompt)

    def test_compilation_canonicalizes_only_the_label_in_the_same_single_response(self):
        data=CompileInput.model_validate(guided_input())
        wire=dict(narrative_parts=[dict(guide_id='video_3')],summary_en='<Subject 5> moves using video_3 guide.',
                  estimated_duration_s=8.,question=None)
        with patch.object(OllamaClient,'_request',side_effect=[dict(models=[dict(name='synthetic',digest='test')]),
                dict(done=True,done_reason='stop',message=dict(content=json.dumps(wire)))]) as request:
            result=OllamaClient().compile(data,'synthetic')
        self.assertEqual(result.status,'proposal',result.issues)
        self.assertEqual(result.metrics.inference_calls,1)
        self.assertEqual(request.call_count,2)
        self.assertEqual(result.interpretation.summary_en,'<Subject 5> moves using <Video 3> guide.')
        self.assertEqual(result.prompt.count(GUIDE),1)
