import copy
import json
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api import create_app
from app.compiler import StructuralError, render
from app.connections import strict_schema
from app.domain import CompileInput, CurrentInterpretation
from app.inline_direction import request_segments
from app.interpreter import OllamaClient, input_hash, model_context
from app.narrative import NarrativePlan, response_schema
from app.subjects import draft_subject_numbers, remap_subjects
from test_api import FakeOllama
from test_m0 import data
from test_shots import preset


def block(id, **camera):
    return dict(id=id, camera=camera)


def plan(parts):
    return NarrativePlan(narrative_parts=parts, summary_en='A woman sits and then stands.',
                         estimated_duration_s=8.0, question=None)


class InlineDirectionTests(unittest.TestCase):
    def setUp(self):
        self.raw = data().model_dump()
        self.raw.update(dialogues=[], request=(
            '[[regia:c1]] <Subject 1> è seduta. A 2 secondi, '
            '[[regia:c2]] <Subject 1> si alza. [[regia:c3]] La camera si ferma.'),
            camera_blocks=[block('c1', framing='medium_close', movement='static', subject=1),
                           block('c2', movement='pedestal_up', framing='medium_close', subject=1),
                           block('c3', movement='static')])
        self.parts = [dict(segment_id='r1'), dict(action_en='<Subject 1> is seated.'),
                      dict(segment_id='r2'), dict(action_en='<Subject 1> stands up.'),
                      dict(segment_id='r3'), dict(action_en='The camera stops moving.')]

    def detailed(self, raw=None, parts=None, notes=None):
        result=render(CompileInput.model_validate(raw or self.raw), plan(parts or self.parts).model_copy(update={'camera_notes_en':notes}).interpretation(), 'test')
        return result.prompt.split('detailed_description:\n')[1].split('\n\noverall_soundscape:')[0]

    def test_local_changes_without_dialogue_stay_in_one_shot_at_the_source_boundaries(self):
        detailed=self.detailed()
        self.assertEqual(detailed.count('[Shot'),1)
        self.assertLess(detailed.index('holds a static medium close-up'),detailed.index('is seated'))
        self.assertLess(detailed.index('At 2 seconds,'),detailed.index('moves upward in a pedestal move'))
        self.assertLess(detailed.index('moves upward in a pedestal move'),detailed.index('stands up'))
        self.assertEqual(detailed.count('medium close-up of <Subject 1>'),2)
        self.assertEqual(detailed.count('holds a static'),2)
        self.assertNotIn('throughout the cut',detailed)
        self.assertNotIn('{{',detailed)
        self.assertNotIn('[[regia:',detailed)
        self.assertEqual(detailed.count('At 2 seconds,'),1)

    def test_first_frame_and_configured_delivery_appear_once(self):
        line = data().dialogues[0].model_dump()
        line.update(voice_emotion='calm', voice_mode='normal', text='Ciao come stai oggi?')
        raw = self.raw | dict(request='[[regia:c1]] <Subject 1> è seduta e dice battuta d1.',
                              dialogues=[line], camera_blocks=[block('c1', framing='medium_close',
                              angle='high', movement='static', subject=1)])
        parts = [dict(segment_id='r1'), dict(action_en='Initially, <Subject 1> is seated.'),
                 dict(dialogue_id='d1', performance_en='in a calm tone at a normal speaking volume and pace')]
        expected = ('[Shot 1] From the first frame, the camera holds a static, high-angle medium close-up '
                    'of <Subject 1>. <Subject 1> is seated. <Subject 1> (S1) says, in a calm tone, '
                    'at a normal speaking volume and pace: <d>[Italian] Ciao come stai oggi?</d>.')
        self.assertEqual(self.detailed(raw, parts), expected)
        parts[-1]['performance_en'] = 'In a calm tone, and at a normal speaking volume and pace, reassuringly'
        self.assertEqual(self.detailed(raw, parts), expected.replace('pace:', 'pace, reassuringly:'))

    def test_leading_camera_duplicate_is_removed_without_losing_actions_or_later_camera(self):
        raw = self.raw | dict(request='[[regia:c1]] <Subject 1> attende. Poi la camera avanza.',
                              camera_blocks=[block('c1', framing='medium', angle='high', movement='static', subject=1)])
        camera = 'The camera holds a static medium shot from a high angle, targeting <Subject 1>.'
        action = '<Subject 1> waits. Then the camera pushes in slowly.'
        detail = self.detailed(raw, [dict(segment_id='r1'), dict(action_en=camera + ' ' + action)])
        self.assertEqual(detail, '[Shot 1] From the first frame, the camera holds a static, high-angle medium shot of <Subject 1>. ' + action)
        for unique in (camera.replace('targeting <Subject 1>', 'targeting <Subject 2>'),
                       camera.replace('medium shot', 'wide shot'),
                       camera.removesuffix('.') + ' for three seconds.'):
            with self.subTest(unique=unique):
                detail = self.detailed(raw, [dict(segment_id='r1'), dict(action_en=unique + ' ' + action)])
                self.assertIn(unique, detail)
        with self.assertRaisesRegex(StructuralError, 'senza tradurre l’azione'):
            self.detailed(raw, [dict(segment_id='r1'), dict(action_en=camera)])

    def test_static_shot_on_and_of_are_equivalent_only_for_the_same_target(self):
        raw = self.raw | dict(request='[[regia:c1]] <Subject 2> attende.',
                              camera_blocks=[block('c1', framing='medium', movement='static', subject=2)])
        camera = 'The camera holds a static medium shot on <Subject 2>.'
        action = '<Subject 2> waits.'
        def detail(sentence):
            return self.detailed(raw, [dict(segment_id='r1'), dict(action_en=sentence + ' ' + action)])
        self.assertEqual(detail(camera), '[Shot 1] From the first frame, the camera holds a static medium shot of <Subject 2>. ' + action)
        for unique in (camera.replace('Subject 2', 'Subject 1'), camera[:-1] + ' for three seconds.'):
            self.assertIn(unique, detail(unique))

    def test_menu_camera_stays_out_of_translation_and_only_full_restatements_are_removed(self):
        action = '<Subject 2> waits.'
        for angle, view, suffix in [('side', 'side view', 'the side'),
                                    ('three_quarter', 'three-quarter view', 'a three-quarter angle')]:
            raw = self.raw | dict(request='[[regia:c1]] <Subject 2> attende.',
                                  camera_blocks=[block('c1', framing='medium', angle=angle,
                                                       movement='static', subject=2)])
            events = model_context(CompileInput.model_validate(raw))['request_segments'][0]['events']
            self.assertEqual(events, [{'camera_id': 'c1'}])
            camera = f'The camera holds a static medium shot from a {view}, targeting <Subject 2>.'
            def detail(text):
                return self.detailed(raw, [dict(segment_id='r1'), dict(action_en=text)])
            expected = f'[Shot 1] From the first frame, the camera holds a static medium shot of <Subject 2> from {suffix}. '
            self.assertEqual(detail(camera + ' ' + action), expected + action)
            self.assertEqual(detail(action + ' ' + camera), expected + action + ' ' + camera)
            for change in (camera.replace(view, 'low angle'), camera.replace('medium', 'wide'),
                           camera.replace('static', 'moving'), camera.replace('Subject 2', 'Subject 1'),
                           camera[:-1] + ' for three seconds.', camera.replace(', targeting <Subject 2>', '')):
                self.assertIn(change, detail(change + ' ' + action))

    def test_explicit_camera_times_are_program_owned_and_relative_delays_stay_relative(self):
        for prefix,field,phrase in [('A 2 secondi,','at_s','At 2 seconds,'),('At 00:02.500,','at_s','At 2.5 seconds,'),
                                     ('dopo 2 secondi','delay_s','After 2 seconds,'),('After 2 seconds,','delay_s','After 2 seconds,')]:
            raw=self.raw|dict(request=f'[[regia:c1]] <Subject 1> è seduta. {prefix} [[regia:c2]] <Subject 1> si alza.',camera_blocks=self.raw['camera_blocks'][:2])
            inputs=CompileInput.model_validate(raw);segments=request_segments(inputs)
            event=segments[1]['events'][0]
            self.assertIn(field,event)
            self.assertNotIn('2',segments[0]['text'])
            detailed=self.detailed(raw,self.parts[:4])
            self.assertEqual(detailed.count(phrase),1)
            self.assertLess(detailed.index(phrase),detailed.index('moves upward in a pedestal move'))
            self.assertEqual(detailed.count('[Shot'),1)
        for prefix in ['A 15 secondi,','At 00:63.000,','Dopo 20 secondi,']:
            with self.subTest(prefix=prefix),self.assertRaises(ValidationError):
                CompileInput.model_validate(self.raw|dict(request=f'[[regia:c1]] <Subject 1> attende. {prefix} [[regia:c2]] Si alza.',camera_blocks=self.raw['camera_blocks'][:2]))

    def test_camera_time_beyond_model_estimate_keeps_proposal_but_prevents_confirmation(self):
        for prefix in ['A 6 secondi,','Dopo 6 secondi,']:
            raw=self.raw|dict(request=f'[[regia:c1]] <Subject 1> attende. {prefix} [[regia:c2]] Si alza.',camera_blocks=self.raw['camera_blocks'][:2],declared_duration_s=None)
            result=render(CompileInput.model_validate(raw),plan(self.parts[:4]).model_copy(update={'estimated_duration_s':5.0}).interpretation(),'short')
            self.assertEqual(result.status,'proposal')
            self.assertFalse(result.confirmation_allowed)
            self.assertIn('Il tempo del blocco Regia deve precedere la fine del cut.',result.issues)

    def test_action_time_is_rendered_at_its_segment_without_creating_a_shot(self):
        raw = self.raw | dict(request='<Subject 1> è seduta. [Tempo 00:03.500] <Subject 1> si alza.',
                              camera_blocks=[], declared_duration_s=8.0)
        inputs = CompileInput.model_validate(raw)
        segments = model_context(inputs)['request_segments']
        self.assertEqual(segments[1]['events'], [{'action_time': True, 'at_s': 3.5}])
        self.assertNotIn('[Tempo', segments[1]['text'])
        wire = dict(narrative_parts={'r1': [dict(action_en='<Subject 1> is seated.')],
                                     'r2': [dict(action_en='<Subject 1> stands up.')]},
                    summary_en='<Subject 1> stands up.', estimated_duration_s=8.0, question=None)
        interpretation = NarrativePlan.model_validate(wire, context={'request_segments': segments}).interpretation()
        rendered = render(inputs, interpretation, 'action-time')
        self.assertTrue(rendered.confirmation_allowed)
        self.assertIn('detailed_description:\n[Shot 1] From the first frame, <Subject 1> is seated. At 00:03.500, <Subject 1> stands up.', rendered.prompt)
        self.assertNotIn('[Shot 2]', rendered.prompt)
        self.assertEqual(rendered.prompt.count('At 00:03.500,'), 1)

    def test_action_time_validates_opening_and_coexists_with_existing_general_camera(self):
        raw = self.raw | dict(request='[Tempo 00:00.000] <Subject 1> attende. [Tempo 00:03.500] <Subject 1> entra.',
                              camera_blocks=[], declared_duration_s=8.0,
                              camera=dict(movement='static', placement='opening'))
        inputs = CompileInput.model_validate(raw)
        wire = dict(narrative_parts={'r1': [dict(camera_id='main'), dict(action_en='<Subject 1> waits.')],
                                     'r2': [dict(action_en='<Subject 1> enters.')]},
                    summary_en='<Subject 1> waits, then enters.', estimated_duration_s=8.0, question=None)
        context = {'request_segments': request_segments(inputs), 'allow_general_camera': True}
        interpretation = NarrativePlan.model_validate(wire, context=context).interpretation()
        detailed = render(inputs, interpretation, 'opening-time').prompt.split('detailed_description:\n')[1]
        self.assertTrue(detailed.startswith('[Shot 1] From the first frame, the camera'))
        self.assertIn('At 00:00.000, <Subject 1> waits. At 00:03.500, <Subject 1> enters.', detailed)
        for request in ('[Tempo 00:08.000] <Subject 1> attende.', '[Tempo 00:02.500]',
                        '[Tempo 00:02.500] [Tempo 00:03.500] <Subject 1> attende.',
                        '[Tempo 00:04.000] <Subject 1> attende. [Tempo 00:03.000] <Subject 1> entra.',
                        '[Shot 1] <Subject 1> attende. [Shot 2] At 00:03.000, [Tempo 00:02.000] <Subject 1> entra.'):
            with self.subTest(request=request), self.assertRaises(ValidationError):
                CompileInput.model_validate(raw | {'request': request, 'camera': None})

    def test_spelled_out_italian_and_english_times_match_the_Alex_regression(self):
        for phrase,field,value,expected in [
            ('dopo due secondi','delay_s',2.0,'After 2 seconds,'),
            ('Dopo DUE secondi,','delay_s',2.0,'After 2 seconds,'),
            ('After two seconds,','delay_s',2.0,'After 2 seconds,'),
            ('dopo un secondo','delay_s',1.0,'After 1 second,'),
            ('After a second','delay_s',1.0,'After 1 second,'),
            ('a due secondi','at_s',2.0,'At 2 seconds,'),
            ('At three seconds,','at_s',3.0,'At 3 seconds,'),
            ('al secondo quattro','at_s',4.0,'At 4 seconds,'),
        ]:
            raw=self.raw|dict(request=f'[[regia:c1]] <Subject 1> seduta sul divano. {phrase} [[regia:c2]] <Subject 1> che si alza in piedi.',camera_blocks=self.raw['camera_blocks'][:2])
            with self.subTest(phrase=phrase):
                segment=request_segments(CompileInput.model_validate(raw))[1]
                self.assertEqual(segment['events'][0][field],value)
                detailed=self.detailed(raw,self.parts[:4])
                self.assertEqual(detailed.count(expected),1)
                self.assertLess(detailed.index(expected),detailed.index('moves upward in a pedestal move'))
                self.assertEqual(detailed.count('[Shot'),1)
        for phrase in ['dopo quindici secondi','After sixteen seconds','a venti secondi']:
            with self.subTest(phrase=phrase),self.assertRaises(ValidationError):
                CompileInput.model_validate(self.raw|dict(request=f'[[regia:c1]] Attende. {phrase} [[regia:c2]] Si alza.',camera_blocks=self.raw['camera_blocks'][:2]))

    def test_time_words_in_ordinary_prose_are_not_consumed_as_a_camera_time(self):
        for text in ['Due persone attendono.', 'After two people enter.', 'Dopo la seconda porta.', 'A due passi dalla camera.']:
            inputs=CompileInput.model_validate(self.raw|dict(request=f'[[regia:c1]] {text} [[regia:c2]] <Subject 1> si alza.',camera_blocks=self.raw['camera_blocks'][:2]))
            segments=request_segments(inputs)
            self.assertIn(text,segments[0]['text'])
            self.assertNotIn('timing_en',segments[1]['events'][0])

    def test_omitted_duplicated_reordered_unknown_or_unanchored_segments_are_rejected(self):
        for parts in [self.parts[2:], self.parts[:2], [*self.parts[:2],*self.parts],
                      [*self.parts[2:],*self.parts[:2]], [dict(segment_id='r9'),*self.parts[1:]],
                      [dict(action_en='An invented opening.'),*self.parts],
                      [dict(segment_id='r1'),*self.parts[2:]],
                      [dict(segment_id='r1'),dict(shot_id='s1'),*self.parts[1:]]]:
            with self.subTest(parts=parts),self.assertRaises(StructuralError):self.detailed(parts=parts)

    def test_plus_shot_boundaries_are_assembled_by_program_and_dialogue_stays_verbatim(self):
        raw=self.raw | dict(request='[Shot 1] [[regia:c1]] <Subject 1> dice d1. [Shot 2] At 00:04.000, [[regia:c2]] <Subject 1> si alza.',
                            camera_blocks=self.raw['camera_blocks'][:2],dialogues=[dict(id='d1',text='  Ciao, Alex!  ',language='Italian',speaker_subject=1,confirmed=True)])
        inputs=CompileInput.model_validate(raw)
        segments=request_segments(inputs)
        self.assertEqual([[event.get('shot_id') for event in s['events']] for s in segments],[['s1',None],['s2',None]])
        parts=[dict(segment_id='r1'),dict(dialogue_id='d1'),dict(segment_id='r2'),dict(action_en='<Subject 1> stands up.')]
        detailed=self.detailed(raw,parts)
        self.assertEqual(detailed.count('[Shot'),2)
        self.assertIn('[Shot 2] At 00:04.000,',detailed)
        self.assertIn('<d>[Italian]   Ciao, Alex!  </d>.',detailed)
        self.assertLess(detailed.index('</d>.'),detailed.index('[Shot 2]'))
        context=model_context(inputs)
        self.assertNotIn('shot_sequence',context)
        self.assertEqual(context['request_segments'],segments)
        self.assertNotIn('Ciao, Alex!',json.dumps(context))

    def test_invalid_blocks_fail_before_a_model_call(self):
        invalid=[dict(request='[[regia:c9]] Una stanza.'),dict(request='[[regia:c1] Una stanza.'),
                 dict(camera_blocks=[*self.raw['camera_blocks'],self.raw['camera_blocks'][0]]),
                 dict(request=self.raw['request']+' [[regia:c1]]'),dict(camera=dict(movement='static'))]
        for change in invalid:
            with self.subTest(change=change),self.assertRaises(ValidationError):CompileInput.model_validate(self.raw|change)
        for camera in [dict(movement='static',subject=999),dict(notes='Usa <Subject 999>.'),
                       dict(movement='static',placement='throughout'),dict()]:
            with self.subTest(camera=camera),self.assertRaises(ValidationError):
                CompileInput.model_validate(self.raw|dict(request='[[regia:c1]] Una stanza.',camera_blocks=[block('c1',**camera)]))

    def test_adjacent_boundaries_are_grouped_empty_tail_cannot_acquire_actions_and_preset_notes_survive(self):
        raw=self.raw|dict(request='[Shot 1] <Subject 1> attende. [[regia:c1]]',camera_blocks=self.raw['camera_blocks'][:1])
        parts=[dict(segment_id='r1'),dict(action_en='<Subject 1> enters.'),dict(segment_id='r2'),dict(action_en='<Subject 1> waits.')]
        with self.assertRaisesRegex(StructuralError,'tratto vuoto'):self.detailed(raw,parts)
        saved=preset('wide','wide').model_copy(update={'camera':preset('wide','wide').camera.model_copy(update={'notes':'Ripresa frontale.'})})
        raw.update(request='[Shot 1] #wide [[regia:c1]] <Subject 1> attende.',shot_presets=[saved.model_dump()])
        context=model_context(CompileInput.model_validate(raw))
        self.assertNotIn('camera', context['request_segments'][0]['events'][0])
        self.assertEqual(context['camera_notes_to_translate']['s1']['text'],'Ripresa frontale.')
        self.assertEqual(len(context['request_segments']),1)
        self.assertIn('The view is frontal.',self.detailed(raw,[dict(segment_id='r1'),dict(action_en='<Subject 1> waits.')],{'s1':'The view is frontal.'}))

    def test_adjacent_camera_blocks_all_survive_in_order_without_artificial_text_segments(self):
        raw=self.raw|dict(request='[[regia:c1]] [[regia:c2]] [[regia:c3]] <Subject 1> attende.')
        segments=request_segments(CompileInput.model_validate(raw))
        self.assertEqual(len(segments),1)
        self.assertEqual([event['camera_id'] for event in segments[0]['events']],['c1','c2','c3'])
        detailed=self.detailed(raw,[dict(segment_id='r1'),dict(action_en='<Subject 1> waits.')])
        self.assertEqual(detailed.count('holds a static'),2)
        self.assertEqual(detailed.count('moves upward in a pedestal move'),1)

    def test_exclusions_and_video_camera_guides_do_not_silently_discard_camera_choices(self):
        raw=copy.deepcopy(self.raw);raw['active_units'][0]['excluded']=True
        with self.assertRaises(ValidationError):CompileInput.model_validate(raw)
        raw=copy.deepcopy(self.raw)
        raw['videos']=[dict(id='v1',slot=1,name='Guide',role='camera',description_en='Camera rises.',duration_s=5.0,
                            file_exists=True,linked_to_h3=True,confirmed=True,guidance=dict(enabled=True))]
        with self.assertRaises(ValidationError):CompileInput.model_validate(raw)

    def test_empty_default_preserves_historical_hash_and_request_markers_do_not_reach_model_as_prose(self):
        original=data()
        self.assertNotIn('camera_blocks',original.model_dump())
        self.assertEqual(input_hash(original),input_hash(CompileInput.model_validate(original.model_dump()|dict(camera_blocks=[]))))
        inputs=CompileInput.model_validate(self.raw)
        context=model_context(inputs)
        self.assertNotIn('[[regia:',json.dumps(context))
        schema=response_schema(inputs)
        groups=schema['anyOf'][0]['properties']['narrative_parts']
        self.assertEqual(groups['type'],'object')
        self.assertEqual(groups['required'],['r1','r2','r3'])
        branches=groups['properties']['r1']['items']['anyOf']
        self.assertNotIn({'$ref':'#/$defs/RequestSegmentPart'},branches)
        self.assertNotIn({'$ref':'#/$defs/ShotPart'},branches)
        self.assertEqual(schema['$defs']['RequestSegmentPart']['properties']['segment_id']['enum'],['r1','r2','r3'])
        wire=plan(self.parts).model_dump()
        with patch.object(OllamaClient,'_request',side_effect=[dict(models=[dict(name='synthetic',digest='test')]),dict(done=True,done_reason='stop',message=dict(content=json.dumps(wire)))]) as request:
            result=OllamaClient().compile(inputs,'synthetic')
        self.assertEqual(result.status,'proposal')
        self.assertEqual(result.metrics.inference_calls,1)
        self.assertEqual(request.call_count,2)  # Inventario e una sola compilazione simulata.
        self.assertEqual(render(inputs,result.interpretation,'replay').prompt,result.prompt)

    def test_grouped_response_preserves_opening_before_delayed_direction_in_one_call(self):
        raw=self.raw|dict(request='<Subject 1> guarda fuori dalla finestra. dopo 3 secondi [[regia:c1]] <Subject 1> si volta e abbassa lo sguardo.',
                          camera_blocks=[block('c1',movement='truck_left',subject=1)])
        inputs=CompileInput.model_validate(raw)
        # Reverse JSON property order: only the source determines narrative order.
        groups={'r2':[dict(action_en='<Subject 1> turns and lowers her gaze.')],
                'r1':[dict(action_en='<Subject 1> looks out of the window.')]}
        wire=plan(self.parts).model_dump()|dict(narrative_parts=groups)
        with patch.object(OllamaClient,'_request',side_effect=[dict(models=[dict(name='synthetic',digest='test')]),
                dict(done=True,done_reason='stop',message=dict(content=json.dumps(wire)))]) as request:
            result=OllamaClient().compile(inputs,'synthetic')
        self.assertEqual(result.status,'proposal',result.issues)
        self.assertEqual(request.call_count,2)
        self.assertEqual(result.metrics.inference_calls,1)
        detailed=result.prompt.split('detailed_description:\n')[1].split('\n\noverall_soundscape:')[0]
        self.assertLess(detailed.index('looks out of the window'),detailed.index('After 3 seconds,'))
        self.assertLess(detailed.index('After 3 seconds,'),detailed.index('turns and lowers her gaze'))
        self.assertEqual(detailed.count('After 3 seconds,'),1)
        self.assertEqual(detailed.count('[Shot'),1)
        self.assertEqual(wire['narrative_parts'],groups)
        for schema in [response_schema(inputs),strict_schema(response_schema(inputs))]:
            proposal=schema.get('anyOf',[schema])[0]
            node=proposal['properties']['narrative_parts']
            if 'anyOf' in node:node=node['anyOf'][0]
            self.assertEqual(node['required'],['r1','r2'])
            self.assertFalse(node['additionalProperties'])

    def test_grouped_response_rejects_missing_empty_unknown_and_injected_boundaries(self):
        inputs=CompileInput.model_validate(self.raw)
        valid={f'r{i+1}':[self.parts[2*i+1]] for i in range(3)}
        for invalid in [dict(r1=valid['r1']),valid|dict(r1=[]),valid|dict(r4=[]),
                        valid|dict(r1='not an event list'),valid|dict(r1=[dict(segment_id='r2')]),
                        valid|dict(r1=[dict(shot_id='s1')]),valid|dict(r1=[dict(camera_id='main')])]:
            with self.subTest(groups=invalid),self.assertRaises(ValidationError):
                NarrativePlan.model_validate(plan(self.parts).model_dump()|dict(narrative_parts=invalid),
                                             context={'request_segments':request_segments(inputs)})
        with self.assertRaises(ValidationError):
            NarrativePlan.model_validate(plan(self.parts).model_dump()|dict(narrative_parts=valid))
        # Historical plans still use their original flat representation.
        self.assertEqual(NarrativePlan.model_validate(plan(self.parts).model_dump()),plan(self.parts))

    def test_grouped_dialogue_and_empty_camera_tail_keep_existing_render_guards(self):
        raw=self.raw|dict(request='[[regia:c1]] battuta d1. [[regia:c2]]',
                          camera_blocks=self.raw['camera_blocks'][:2],dialogues=[dict(id='d1',text='  Eccomi!  ',language='Italian',speaker_subject=1,confirmed=True)])
        inputs=CompileInput.model_validate(raw)
        wire=plan(self.parts).model_dump()|dict(narrative_parts={'r1':[dict(dialogue_id='d1')],'r2':[]})
        parsed=NarrativePlan.model_validate(wire,context={'request_segments':request_segments(inputs)})
        result=render(inputs,parsed.interpretation(),'grouped')
        self.assertIn('<d>[Italian]   Eccomi!  </d>.',result.prompt)
        self.assertEqual(result.prompt.count('moves upward in a pedestal move'),1)
        wire['narrative_parts']['r2']=[dict(action_en='<Subject 1> runs away.')]
        with self.assertRaisesRegex(StructuralError,'tratto vuoto'):
            render(inputs,NarrativePlan.model_validate(wire,context={'request_segments':request_segments(inputs)}).interpretation(),'invention')

    def test_scene_renumbering_updates_block_subject_and_notes_without_changing_marker_identity(self):
        raw=copy.deepcopy(self.raw);raw['camera_blocks'][0]['camera']['notes']='Segui <Subject 1>.'
        raw['pictures']=[]
        self.assertIn(1,draft_subject_numbers(raw))
        remapped=remap_subjects(raw,{1:4})
        self.assertEqual(remapped['camera_blocks'][0]['camera']['subject'],4)
        self.assertEqual(remapped['camera_blocks'][0]['camera']['notes'],'Segui <Subject 4>.')
        self.assertIn('[[regia:c1]]',remapped['request'])

    def test_draft_reopen_and_historical_snapshot_survive_later_camera_edits(self):
        with tempfile.TemporaryDirectory() as directory:
            fake=FakeOllama();fake.plan=CurrentInterpretation(narrative_en='{{segment:r1}} The room is empty.',summary_en='An empty room is shown.',estimated_duration_s=5.0,question=None,camera_notes_en={'c1':'Use a symmetrical composition.'})
            app=create_app(directory,fake)
            with TestClient(app,base_url='http://127.0.0.1:8767') as client:
                cut=client.get('/api/workspace').json()['id']
                raw=dict(request='[[regia:c1]] La stanza è vuota.',pictures=[],camera_blocks=[block('c1',framing='wide',movement='static',notes='Composizione simmetrica.')])
                def command(**extra):
                    view=client.get(f'/api/cuts/{cut}').json()
                    return dict(command_id=str(uuid4()),expected_revision=view['revision'],**extra)
                response=client.put(f'/api/cuts/{cut}/draft',json=command(input=raw));self.assertEqual(response.status_code,200,response.text)
                self.assertEqual(client.get(f'/api/cuts/{cut}').json()['draft_input']['camera_blocks'],raw['camera_blocks'])
                response=client.post(f'/api/cuts/{cut}/compile',json=command(input=raw,cut_id=cut,model='local-test'));self.assertEqual(response.status_code,202,response.text)
                app.state.worker.pending.join()
                before=client.get(f'/api/cuts/{cut}').json()['versions'][-1]
                raw['camera_blocks'][0]['camera']['framing']='close'
                raw['camera_blocks'][0]['camera']['notes']='Nuova nota.'
                self.assertEqual(client.put(f'/api/cuts/{cut}/draft',json=command(input=raw)).status_code,200)
                after=client.get(f'/api/cuts/{cut}').json()['versions'][-1]
                self.assertEqual(after,before)
                self.assertEqual(after['input_snapshot']['camera_blocks'][0]['camera']['framing'],'wide')
                self.assertEqual(after['input_snapshot']['camera_blocks'][0]['camera']['notes'],'Composizione simmetrica.')
                self.assertIn('Use a symmetrical composition.',after['text'])
                self.assertIn('From the first frame, the camera holds a static wide shot.',after['text'])
                self.assertEqual(fake.calls,1)


if __name__=='__main__':unittest.main()
