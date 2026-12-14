import copy
import itertools
import tempfile
import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api import create_app
from app.compiler import render
from app.domain import CompileInput
from app.interpreter import model_context
from app.stage_import import content
from app.validation import completion_issues
from test_api import FakeOllama
from test_m5 import video, plan
from test_picture_registry import catalogue_input


class VideoUsageTests(unittest.TestCase):
    def test_inactive_video_requires_choice_regardless_of_other_confirmations(self):
        for flags in itertools.product([False, True], repeat=3):
            raw=catalogue_input(); ref=video(); ref['guidance']['enabled']=False
            ref.update(dict(zip(['file_exists','confirmed','linked_to_h3'],flags)));raw['videos']=[ref]
            with self.subTest(flags=flags),self.assertRaisesRegex(ValidationError,'Usa nel cut.*Escludi dal cut'):
                CompileInput.model_validate(raw)
            self.assertTrue(any('Usa nel cut' in issue for issue in completion_issues(raw)))

    def test_old_positive_activation_remains_valid_without_rewriting_serialization(self):
        raw=catalogue_input();raw['videos']=[video()]
        data=CompileInput.model_validate(raw)
        self.assertNotIn('cut_usage',data.videos[0].model_dump())
        self.assertEqual(len(data.active_videos),1)
        for flag in ['file_exists','confirmed','linked_to_h3']:
            candidate=copy.deepcopy(raw);candidate['videos'][0][flag]=False
            with self.subTest(flag=flag),self.assertRaises(ValidationError):CompileInput.model_validate(candidate)

    def test_use_requires_an_actual_guide_or_continuation_and_all_checks(self):
        raw=catalogue_input();ref=video();raw['videos']=[ref];ref['cut_usage']='use'
        ref['guidance']['enabled']=False
        with self.assertRaisesRegex(ValidationError,'attiva la guida'):CompileInput.model_validate(raw)
        ref['guidance']['enabled']=True
        data=CompileInput.model_validate(raw)
        self.assertIn('<Video 1>',render(data,plan('{{guide:video_1}}'),'use').prompt)

    def test_explicit_exclusion_preserves_data_and_omits_video_from_context_and_prompt(self):
        raw=catalogue_input();ref=video();raw['videos']=[ref]
        ref.update(cut_usage='exclude',confirmed=False,linked_to_h3=False,duration_s=None)
        before=copy.deepcopy(raw);data=CompileInput.model_validate(raw)
        self.assertEqual(raw,before);self.assertEqual(len(data.videos),1)
        self.assertEqual(data.active_videos,[]);self.assertEqual(data.active_video_guides,[])
        self.assertNotIn('videos',model_context(data))
        self.assertNotIn('<Video',render(data,plan(),'exclude').prompt)
        self.assertEqual(content(ref),content({k:v for k,v in ref.items() if k!='cut_usage'}))
        raw['request']+=' <Video 1>'
        with self.assertRaises(ValidationError):CompileInput.model_validate(raw)

    def test_excluded_continuation_source_cannot_silently_disappear(self):
        raw=catalogue_input();raw['videos']=[dict(id='v1',slot=1,cut_usage='exclude')]
        raw['continuity']=dict(mode='video_reference',video_id='v1',declared_state='The room is unchanged.')
        with self.assertRaisesRegex(ValidationError,'escluso.*continuazione'):CompileInput.model_validate(raw)

    def test_pending_choice_saves_as_draft_but_api_rejects_before_creating_a_job(self):
        with tempfile.TemporaryDirectory() as folder:
            fake=FakeOllama();app=create_app(folder,fake)
            with TestClient(app,base_url='http://127.0.0.1:8767') as client:
                state=client.get('/api/workspace').json();cut=state['id']
                state=client.post(f'/api/cuts/{cut}/items',json=dict(command_id=str(uuid4()),expected_revision=state['revision'],kind='video')).json()
                raw=state['draft_input'];raw['request']='An empty room.'
                response=client.put(f'/api/cuts/{cut}/draft',json=dict(command_id=str(uuid4()),expected_revision=state['revision'],input=raw))
                self.assertEqual(response.status_code,200,response.text);state=response.json()
                response=client.post(f'/api/cuts/{cut}/compile',json=dict(command_id=str(uuid4()),cut_id=cut,expected_revision=state['revision'],input=raw,model='local-test'))
                self.assertEqual(response.status_code,422,response.text)
                self.assertIn('Usa nel cut',response.text)
                with app.state.repository.connect() as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)
                    self.assertEqual(db.execute('SELECT count(*) FROM versions').fetchone()[0],0)
                self.assertEqual(fake.calls,0)
