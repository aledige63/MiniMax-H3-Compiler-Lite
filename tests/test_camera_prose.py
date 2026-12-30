"""Camera prose preserves selected semantics without inventing motion or framing."""
import itertools
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
from app.api import create_app
from app.direction import CameraDirection, OPTIONS, camera_instruction
from app.camera_optics import optics_instruction, focus_instruction
from app.domain import CompileInput, CurrentInterpretation
from app.compiler import render
from app.interpreter import input_hash, model_context
from app.shots import CameraPreset, shot_instruction
from test_inline_direction import block, plan
from test_m0 import data
from test_api import FakeOllama


class CameraProseTests(unittest.TestCase):
    def test_temporary_archive_keeps_old_version_bytes_and_uses_new_wording_only_for_new_compile(self):
        fake=FakeOllama()
        fake.plan=CurrentInterpretation(narrative_en='{{segment:r1}} The room is empty.',
            summary_en='An empty room is shown.',estimated_duration_s=5.0,question=None)
        with tempfile.TemporaryDirectory() as directory:
            app=create_app(directory,fake)
            with TestClient(app,base_url='http://127.0.0.1:8767') as client:
                cut=client.get('/api/workspace').json()['id']
                raw=dict(request='[[regia:c1]] La stanza è vuota.',pictures=[],
                    camera_blocks=[block('c1',framing='medium',angle='eye_level',movement='static')])
                def compile_version():
                    view=client.get(f'/api/cuts/{cut}').json()
                    command=dict(command_id=str(uuid4()),expected_revision=view['revision'],cut_id=cut,input=raw,model='local-test')
                    response=client.post(f'/api/cuts/{cut}/compile',json=command)
                    self.assertEqual(response.status_code,202,response.text)
                    app.state.worker.pending.join()
                    return client.get(f'/api/cuts/{cut}').json()['versions']
                legacy='use a medium shot. Use an eye-level angle. The camera holds a static shot.'
                with patch('app.inline_direction.camera_instruction',return_value=legacy):
                    old=compile_version()[-1]
                self.assertIn(legacy,old['text'])
                self.assertEqual(client.get(f'/api/cuts/{cut}').json()['versions'][-1],old)
                versions=compile_version()
                self.assertEqual(len(versions),2)
                self.assertEqual(versions[0],old)
                self.assertEqual(versions[-1]['input_snapshot']['camera_blocks'],old['input_snapshot']['camera_blocks'])
                self.assertIn('From the first frame, the camera holds a static, eye-level medium shot.',versions[-1]['text'])
                self.assertNotIn(legacy,versions[-1]['text'])
                self.assertEqual(fake.calls,2)

    def test_requested_static_example_is_one_sentence_and_does_not_change_choices(self):
        camera=CameraDirection(framing='medium',angle='eye_level',movement='static')
        before=camera.model_dump()
        self.assertEqual(camera_instruction(camera),'The camera holds a static, eye-level medium shot.')
        self.assertEqual(camera.model_dump(),before)
        self.assertEqual(camera.context()['angle'],'eye-level angle')

    def test_unspecified_controls_never_become_defaults_or_a_cut(self):
        for framing,angle,static in itertools.product((False,True),repeat=3):
            with self.subTest(framing=framing,angle=angle,static=static):
                values={key:value for key,value,on in [('framing','medium',framing),('angle','eye_level',angle),('movement','static',static)] if on}
                text=camera_instruction(CameraDirection(**values))
                self.assertEqual('medium shot' in text,framing)
                self.assertEqual('eye-level' in text,angle)
                self.assertEqual('static' in text,static)
                self.assertNotIn('cuts to',text)
                self.assertNotIn('targets',text)
        self.assertEqual(camera_instruction(CameraDirection(notes='Senza altre scelte.')),'')

    def test_every_moving_camera_preserves_its_motion_amplitude_speed_and_target(self):
        for option in OPTIONS['movement']:
            if option['value']=='static':continue
            for amplitude,speed in [('small','slow'),('large','fast'),(None,None)]:
                camera=CameraDirection(framing='close',angle='low',movement=option['value'],
                    subject=3,amplitude=amplitude,speed=speed)
                with self.subTest(movement=option['value'],amplitude=amplitude,speed=speed):
                    text=camera_instruction(camera)
                    self.assertTrue(text.startswith('In a low-angle close-up of <Subject 3>, the camera '))
                    self.assertEqual(text.count(option['en']),1)
                    self.assertEqual(text.count('<Subject 3>'),1)
                    self.assertEqual('with small amplitude' in text,amplitude=='small')
                    self.assertEqual('with large amplitude' in text,amplitude=='large')
                    self.assertEqual('at slow speed' in text,speed=='slow')
                    self.assertEqual('at fast speed' in text,speed=='fast')
                    self.assertNotIn('static',text)
                    self.assertNotIn('cuts to',text)
        text=camera_instruction(CameraDirection(movement='tracking',subject=2))
        self.assertEqual(text,'The camera tracks the moving subject, targeting <Subject 2>.')

    def test_all_angles_and_frame_sizes_remain_distinct_including_knee_limit(self):
        angles={'eye_level':'eye-level','low':'low-angle','high':'high-angle','bird_eye':'overhead',
                'worm_eye':'ground-level low-angle','dutch':'Dutch-angle','over_shoulder':'over-the-shoulder','pov':'point-of-view',
                'side':'from the side','three_quarter':'from a three-quarter angle'}
        self.assertEqual(set(angles),{v['value'] for v in OPTIONS['angle']})
        for angle,expected in angles.items():
            text=camera_instruction(CameraDirection(angle=angle))
            self.assertIn(expected,text)
            self.assertNotIn('static',text)
            self.assertNotIn('roll',text)
        for angle in ('side', 'three_quarter'):
            camera = CameraDirection(framing='medium', angle=angle, movement='static', subject=3)
            self.assertEqual(camera_instruction(camera), f'The camera holds a static medium shot of <Subject 3> {angles[angle]}.')
        for frame in OPTIONS['framing']:
            camera=CameraDirection(framing=frame['value'],subject=1)
            text=camera_instruction(camera)
            if frame['value']=='american':
                self.assertIn('an American shot of <Subject 1>, framed from the knees up',text)
            else:self.assertIn(frame['en']+' of <Subject 1>',text)
            self.assertNotIn('static',text)
            self.assertNotIn('eye-level',text)

    def test_scope_focus_and_optics_remain_separate_and_no_target_is_invented(self):
        camera=CameraDirection(framing='medium',angle='eye_level',movement='static',
            optics=dict(lens='normal',focal_mm=50.0,aperture=2.8),
            focus=dict(mode='rack',from_target=dict(subject=1,detail='eyes'),to_target=dict(subject=2,detail='face'),duration_s=2.0))
        suffix=optics_instruction(camera.optics)+' '+focus_instruction(camera.focus)
        self.assertEqual(camera_instruction(camera),'The camera holds a static, eye-level medium shot. '+suffix)
        self.assertNotIn('of <Subject',camera_instruction(camera).split('Use a normal')[0])
        for placement,prefix in [('throughout','Maintain the following camera setup throughout the cut.'),
                                 ('opening','Use the following camera setup at the opening.'),
                                 ('during_dialogue','Use the following camera setup during the following dialogue.')]:
            update=dict(placement=placement,dialogue_id='d1' if placement=='during_dialogue' else None)
            scoped=CameraDirection(**(camera.model_dump()|update))
            self.assertTrue(camera_instruction(scoped).startswith(prefix+' The camera holds a static, eye-level medium shot.'))
        only=CameraDirection(optics=camera.optics,focus=camera.focus)
        self.assertEqual(camera_instruction(only),suffix)

    def test_timing_notes_actions_and_input_hash_stay_intact_with_static_then_pedestal(self):
        raw=data().model_dump()|dict(dialogues=[],declared_duration_s=8.0,
            request='[[regia:c1]] <Subject 1> è seduta. Dopo due secondi [[regia:c2]] <Subject 1> si alza.',
            camera_blocks=[block('c1',framing='medium_close',angle='eye_level',movement='static',subject=1),
                           block('c2',framing='medium_close',angle='eye_level',movement='pedestal_up',speed='slow',subject=1,
                                 notes='Fino a quando <Subject 1> si ferma.')])
        inputs=CompileInput.model_validate(raw);before=inputs.model_dump();digest=input_hash(inputs);context=model_context(inputs)
        narrative=plan([dict(segment_id='r1'),dict(action_en='<Subject 1> is seated.'),
                        dict(segment_id='r2'),dict(action_en='<Subject 1> stands up.')]).model_copy(
                        update={'camera_notes_en':{'c2':'Until <Subject 1> stops.'}}).interpretation()
        output=render(inputs,narrative,'isolated-organic-camera')
        self.assertTrue(output.structural_checks_passed)
        detailed=output.prompt.split('detailed_description:\n')[1].split('\n\noverall_soundscape:')[0]
        self.assertEqual(detailed.count('[Shot '),1)
        self.assertTrue(detailed.startswith('[Shot 1] From the first frame, the camera holds a static, eye-level medium close-up of <Subject 1>.'))
        self.assertIn('After 2 seconds, in an eye-level medium close-up of <Subject 1>, the camera moves upward in a pedestal move at slow speed.',detailed)
        self.assertEqual(detailed.count('Until <Subject 1> stops.'),1)
        self.assertLess(detailed.index('is seated'),detailed.index('After 2 seconds'))
        self.assertLess(detailed.index('Until <Subject 1> stops.'),detailed.index('stands up'))
        self.assertEqual(inputs.model_dump(),before);self.assertEqual(input_hash(inputs),digest);self.assertEqual(model_context(inputs),context)

    def test_shot_presets_keep_real_cuts_times_and_single_focus_or_optics_application(self):
        preset=CameraPreset(id='test',tag='test',name='Test',revision=1,camera=dict(framing='american',angle='high',
            movement='push_in',speed='slow',optics=dict(lens='tele',focal_mm=85.0),focus=dict(depth='deep')))
        cue=dict(preset=preset,at_s=3.5)
        opening=shot_instruction(cue,0);later=shot_instruction(cue,1)
        self.assertTrue(opening.startswith('[Shot 1] In a high-angle American shot, framed from the knees up, the camera pushes in at slow speed.'))
        self.assertTrue(later.startswith('[Shot 2] At 00:03.500, the camera cuts to a high-angle American shot, framed from the knees up, and pushes in at slow speed.'))
        for text in (opening,later):
            self.assertEqual(text.count('85 mm full-frame-equivalent'),1)
            self.assertEqual(text.count('deep depth of field'),1)
        self.assertEqual(shot_instruction(dict(preset=None,at_s=3.5),1),'[Shot 2] At 00:03.500, the shot changes. ')
