import copy
import json
import threading
import time
import unittest
from unittest.mock import patch
from contextlib import closing
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api import create_app
from app.contracts import EnhancementCommand, EnhancementApplyCommand
from app.enhancement import INSTRUCTION, LEVELS, context_for, validate_additions, validate_plan, enhancement_schema, source_anchors, validate_pose_review
from app.repository import Repository
from app.store import StoreError
import test_m2 as m2
from test_api import FakeOllama


class EnhancementClient(FakeOllama):
    keep_alive='0'
    def __init__(self):
        super().__init__();self.chat_calls=0;self.payloads=[];self.enhance_entered=threading.Event()
        self.enhance_release=threading.Event();self.enhance_release.set();self.reply=None;self.thinking=False
    def _request(self,path,payload):
        if path=='/api/show':return dict(capabilities=['completion','vision']+(['thinking'] if self.thinking else []))
        if path!='/api/chat':raise AssertionError(path)
        self.chat_calls+=1;self.payloads.append(payload)
        if 'parts' in payload['format']['properties']:
            self.enhance_entered.set();self.enhance_release.wait(timeout=4)
            if self.reply is not None:return self.reply
            level=next(level for level,instruction in LEVELS.items() if instruction in payload['messages'][0]['content'])
            parts=[dict(kind='description',focus='appearance',text='La trama del copriletto è visibile.')]
            if level in {'alto','massimo'}:parts.append(dict(kind='action',focus='mouth',text='Un lieve sorriso compare sulle labbra.'))
            if level in {'alto','massimo'}:parts.append(dict(kind='reaction',focus='mouth',text='Il sorriso si attenua lentamente, in un momento di quiete.'))
            if level=='massimo':
                parts.append(dict(kind='action',focus='environment',text='La luce sul tessuto si fa più intensa.'))
                parts=[dict(kind='creative',focus='narrative',text=p['text']) for p in parts]
                anchors=json.loads(payload['messages'][-1]['content'])['source_anchors']
                parts[0:0]=[dict(kind='source',source_id=anchor['id']) for anchor in anchors]
            data=dict(parts=parts,issue=None)
            if level=='massimo':data['concept']='Un cambiamento espressivo coerente con la scena.'
            if 'pose_review' in payload['format']['properties']:
                data['pose_review']=dict(status='preserved',source_quote=None,proposal_quote=None,note=None)
        else:data=dict(red_square=True,blue_circle=True)
        return dict(done=True,done_reason='stop',message=dict(content=json.dumps(data)))


class EnhancementTests(unittest.TestCase):
    command=m2.M2Tests.command
    prepare=m2.M2Tests.prepare
    create_cut=m2.M2Tests.create_cut
    cut_command=m2.M2Tests.cut_command
    def setUp(self):
        import tempfile
        self.temp=tempfile.TemporaryDirectory();self.fake=EnhancementClient()
        self.app=create_app(self.temp.name,self.fake)
        self.client=TestClient(self.app,base_url='http://127.0.0.1:8767');self.client.__enter__()
        self.cut=self.client.get('/api/workspace').json()['id']
    def tearDown(self):
        self.fake.enhance_release.set();self.fake.release.set();self.client.__exit__(None,None,None);self.temp.cleanup()
    def view(self):return self.client.get('/api/workspace').json()
    def raw(self):
        raw=self.view()['draft_input']
        raw.update(request='[[regia:c1]] <Subject 1> resta sdraiato sul fianco destro per tutti gli 8 secondi. {{dialogue:d1}}',
            camera_blocks=[dict(id='c1',camera=dict(framing='close',movement='static',notes='Mantieni il primo piano sui piedi.'))],
            declared_duration_s=8.0,dialogues=[dict(id='d1',text='PRIVATE NATIVE WORDS',speaker_subject=1,delivery='on_screen')])
        # Unsaved snapshots may be incomplete for ordinary compilation.
        return raw
    def submit(self,level='medio',raw=None,payload=None):
        payload=payload or self.command(level=level,input=raw or self.raw(),model='local-test')
        return self.client.post(f'/api/cuts/{self.cut}/enhancement',json=payload)
    def completed(self,id):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            job=self.client.get(f'/api/assistance/jobs/{id}').json()
            if job['status'] not in {'queued','running'}:return job
            time.sleep(.01)
        self.fail('Enhancement did not complete')
    def apply(self,id,additions='La luce è morbida.'):
        return self.client.post(f'/api/cuts/{self.cut}/enhancement/{id}/apply',json=self.command(additions=additions))
    def dismiss(self,id):
        return self.client.post(f'/api/cuts/{self.cut}/enhancement/{id}/dismiss',json=self.command())
    def snapshot(self):
        with closing(self.app.state.repository.connect()) as db:
            return {table:[tuple(row) for row in db.execute(f'SELECT * FROM {table} ORDER BY 1')]
                    for table in ['cuts','versions','project_references','project_units','scene_subjects','reference_proxies','media']}

    def test_four_levels_each_use_one_call_and_preserve_unsaved_source_native_words_and_constraints(self):
        raw=self.raw();before=copy.deepcopy(raw);stored=self.snapshot()
        for level in LEVELS:
            response=self.submit(level,raw);self.assertEqual(response.status_code,202,response.text)
            job=self.completed(response.json()['id']);self.assertEqual(job['status'],'succeeded',job)
            self.assertFalse(job['stale']);self.assertEqual(job['result']['metrics']['inference_calls'],1)
            payload=self.fake.payloads[-1]
            self.assertIn(LEVELS[level],payload['messages'][0]['content'])
            context=json.loads(payload['messages'][-1]['content'])
            self.assertEqual(context['source_request'],raw['request']);self.assertEqual(context['camera_blocks'],raw['camera_blocks'])
            if level=='massimo':self.assertIn('PRIVATE NATIVE WORDS',json.dumps(payload))
            else:self.assertNotIn('PRIVATE NATIVE WORDS',json.dumps(payload))
            self.assertEqual(raw,before);self.assertEqual(self.snapshot(),stored)
        self.assertEqual(self.fake.chat_calls,4);self.assertEqual(self.fake.calls,0)

    def test_apply_returns_edited_proposal_without_saving_cut_or_versions_and_is_idempotent(self):
        self.prepare();self.client.put(f'/api/cuts/{self.cut}/manual',json=self.command(text='Exact historical prompt.'))
        raw=self.raw();stored=self.snapshot()
        payload=self.command(level='medio',input=raw,model='local-test')
        first=self.submit(payload=payload);id=first.json()['id'];self.completed(id)
        replay=self.submit(payload=payload);self.assertEqual(replay.json()['id'],id)
        self.app.state.worker.pending.join();self.assertEqual(self.fake.chat_calls,1)
        apply=self.command(additions='Dettagli modificati manualmente.')
        path=f'/api/cuts/{self.cut}/enhancement/{id}/apply'
        response=self.client.post(path,json=apply);self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['request'],raw['request']+'\n\nDettagli modificati manualmente.')
        self.assertEqual(self.client.post(path,json=apply).json(),response.json())
        self.assertEqual(self.snapshot(),stored)
        self.assertEqual(self.fake.chat_calls,1);self.assertEqual(self.fake.calls,0)

    def test_bad_levels_empty_source_and_missing_model_do_not_start_inference(self):
        for level,raw,model in [('unknown',self.raw(),'local-test'),('medio',dict(request=' '),'local-test'),('medio',self.raw(),'missing')]:
            response=self.submit(payload=self.command(level=level,input=raw,model=model))
            self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(self.fake.chat_calls,0)

    def test_structural_violations_truncation_and_invalid_response_never_produce_a_proposal_or_retry(self):
        replies=[dict(done=True,done_reason='length',message=dict(content='partial private prose')),
                 dict(done=True,done_reason='stop',message=dict(content='not json'))]
        for text in ['[[regia:c9]]','[Shot 2]','{{dialogue:d2}}','#newpreset','<Subject 99> entra.','<d>New words</d>',self.raw()['request']]:
            replies.append(dict(done=True,done_reason='stop',message=dict(content=json.dumps(dict(parts=[dict(kind='description',focus='appearance',text=text)],issue=None)))))
        for reply in replies:
            with self.subTest(reply=reply):
                self.fake.reply=reply;before=self.fake.chat_calls;stored=self.snapshot()
                response=self.submit();job=self.completed(response.json()['id'])
                self.assertEqual(job['status'],'failed',job);self.assertIsNone(job['result']['text'])
                self.assertEqual(self.fake.chat_calls,before+1);self.assertEqual(self.snapshot(),stored)
                self.assertEqual(self.apply(job['id']).status_code,422)

    def test_edited_additions_cannot_introduce_shots_dialogues_or_foreign_references(self):
        job=self.completed(self.submit().json()['id']);stored=self.snapshot()
        for text in ['[[regia:c2]]','{{dialogue:d2}}','[Shot 2] At 00:02.000','#other','<Subject 99> enters.']:
            response=self.apply(job['id'],text);self.assertEqual(response.status_code,422,response.text)
            self.assertEqual(self.snapshot(),stored)
        self.assertEqual(self.fake.chat_calls,1)

    def test_description_only_is_not_accepted_as_high_or_maximum_and_does_not_retry(self):
        self.fake.reply=dict(done=True,done_reason='stop',message=dict(content=json.dumps(dict(
            parts=[dict(kind='description',focus='appearance',text='La luce mette in risalto il tessuto.')],issue=None))))
        for level in ['alto','massimo']:
            before=self.fake.chat_calls;stored=self.snapshot()
            data=dict(parts=[dict(kind='description',focus='appearance',text='La luce è morbida.')],issue=None,pose_review=dict(status='preserved',source_quote=None,proposal_quote=None,note=None))
            if level=='massimo':data['concept']='Idea'
            self.fake.reply['message']['content']=json.dumps(data)
            job=self.completed(self.submit(level).json()['id'])
            self.assertEqual(job['status'],'failed')
            self.assertEqual(job['result']['metrics']['error_code'],'invalid_enhancement_level')
            self.assertIsNone(job['result']['text'])
            self.assertEqual(self.fake.chat_calls,before+1);self.assertEqual(self.snapshot(),stored)

    def test_plans_have_distinct_structures_and_retain_the_generated_parts(self):
        for level,kinds in [('basso',['description']),('medio',['description']),
                            ('alto',['description','action','reaction']),('massimo',['description','source','action','reaction','action'])]:
            job=self.completed(self.submit(level).json()['id'])
            actual=[part['kind'] for part in job['result']['enhancement_parts']]
            if level=='massimo':
                self.assertEqual([k for k in actual if k!='source'],['creative']*4)
                self.assertEqual(job['result']['enhancement_mode'],'integrated')
                self.assertIn('quiete',job['result']['warnings'][0])
                self.assertTrue(job['result']['enhancement_concept'])
            else:self.assertEqual(actual,kinds)
            self.assertEqual(job['result']['text'],('\n\n' if level=='massimo' else ' ').join(part['text'] for part in job['result']['enhancement_parts']))
        source=self.raw()
        desc=dict(kind='description',focus='appearance',text='La luce è morbida.')
        action=dict(kind='action',focus='mouth',text='Un sorriso compare sulle labbra.')
        reaction=dict(kind='reaction',focus='mouth',text='Un sorriso compare sulle labbra.')
        for level,parts in [('medio',[action]),('alto',[desc]),('alto',[action]),
                            ('massimo',[desc,action]),('massimo',[action,desc,reaction])]:
            with self.subTest(level=level,parts=parts),self.assertRaises(StoreError):validate_plan(parts,level,source)
        for level in ['basso','medio']:
            items=enhancement_schema(level)['properties']['parts']['anyOf'][0]['items']
            self.assertEqual(items['properties']['kind']['enum'],['description'])

    def test_body_mentions_and_existing_action_details_are_allowed_but_new_camera_is_not(self):
        raw=self.raw();raw['request']='La persona è sul fianco destro. La mano regge la testa e la gamba sinistra è piegata.'
        desc=dict(kind='description',focus='appearance',text='La luce mette in risalto le pieghe del tessuto vicino alle caviglie.')
        action=dict(kind='action',focus='hand',text='La presa delle mani rimane invariata.')
        reaction=dict(kind='reaction',focus='mouth',text='Il sorriso si attenua lentamente.')
        text,_=validate_plan([desc,action,reaction],'alto',raw)
        self.assertIn('caviglie',text);self.assertIn('rimane invariata',text)
        for text in ['La telecamera si muove verso l’alto.', 'The camera moves upward.']:
            with self.subTest(text=text),self.assertRaises(StoreError):
                validate_plan([desc,dict(action,text=text),reaction],'alto',raw)
        validate_plan([dict(kind='description',focus='appearance',text='Le pareti della camera da letto sono chiare.')],'medio',raw)

    def reply(self,parts,review,*,concept=None):
        data=dict(parts=parts,pose_review=review,issue=None)
        if concept is not None:data['concept']=concept
        self.fake.reply=dict(done=True,done_reason='stop',message=dict(content=json.dumps(data)))

    def test_pose_review_allows_static_body_detail_and_the_same_prescribed_action(self):
        raw=self.raw();raw['request']='[[regia:c1]] <Subject 1> mantiene la mano destra sotto la testa per tutta la clip, con la gamba sinistra piegata.'
        added=[dict(kind='creative',focus='narrative',text=text) for text in [
            'La presa delle mani rimane invariata.',
            'La luce rende visibile il tessuto vicino alle caviglie.',
            'La gamba sinistra resta piegata senza cambiare appoggio.']]
        preserved=dict(status='preserved',source_quote=None,proposal_quote=None,note=None)
        source=[dict(kind='source',source_id=a['id']) for a in source_anchors(raw)]
        self.reply([*source,*added],preserved,concept='Dettagli della stessa posa.')
        before=self.snapshot();job=self.completed(self.submit('massimo',raw).json()['id'])
        self.assertEqual(job['status'],'succeeded',job)
        self.assertEqual(job['result']['enhancement_pose_review']['status'],'preserved')
        self.assertEqual(''.join(p['text'] for p in job['result']['enhancement_parts'] if p['kind']=='source'),raw['request'])
        self.assertEqual(self.fake.chat_calls,1);self.assertEqual(self.snapshot(),before)

    def test_identified_conflict_requires_exact_evidence_and_blocks_without_retry(self):
        raw=self.raw();raw['request']='[[regia:c1]] La mano destra sostiene la testa per tutta la clip.'
        action=dict(kind='action',focus='hand',text='La mano destra lascia la testa e si abbassa.')
        reaction=dict(kind='reaction',focus='mouth',text='Compare un sorriso.')
        review=dict(status='conflict',source_quote='La mano destra sostiene la testa per tutta la clip.',
                    proposal_quote=action['text'],note='Il sostegno obbligatorio viene interrotto.')
        self.reply([action,reaction],review)
        before=self.snapshot();job=self.completed(self.submit('alto',raw).json()['id'])
        self.assertEqual(job['status'],'failed',job)
        self.assertEqual(job['result']['metrics']['error_code'],'enhancement_pose_conflict')
        self.assertEqual(job['result']['enhancement_pose_review'],review)
        self.assertIsNone(job['result']['text']);self.assertEqual(self.apply(job['id']).status_code,422)
        self.assertEqual(self.fake.chat_calls,1);self.assertEqual(self.snapshot(),before)

    def test_pose_review_does_not_accept_fabricated_evidence_or_missing_assessment(self):
        raw=self.raw();parts=[dict(kind='action',focus='hand',text='La mano si abbassa.'),dict(kind='reaction',focus='mouth',text='Compare un sorriso.')]
        for review in [dict(status='conflict',source_quote='Invented source',proposal_quote=parts[0]['text'],note='Contrasto'),
                       dict(status='conflict',source_quote=raw['request'],proposal_quote='Invented proposal',note='Contrasto'),
                       dict(status='conflict',source_quote=None,proposal_quote=None,note='Contrasto'),
                       dict(status='uncertain',source_quote=None,proposal_quote=None,note=None)]:
            self.reply(parts,review);job=self.completed(self.submit('alto',raw).json()['id'])
            self.assertEqual(job['status'],'failed',job)
            self.assertEqual(job['result']['metrics']['error_code'],'invalid_enhancement_review')
        self.fake.reply=dict(done=True,done_reason='stop',message=dict(content=json.dumps(dict(parts=parts,issue=None))))
        job=self.completed(self.submit('alto',raw).json()['id']);self.assertEqual(job['status'],'failed')
        self.assertEqual(self.fake.chat_calls,5)

    def test_uncertain_pose_is_a_review_warning_not_a_claim_of_contradiction(self):
        raw=self.raw();parts=[dict(kind='action',focus='head',text='Il capo si inclina appena.'),dict(kind='reaction',focus='mouth',text='Compare un sorriso.')]
        review=dict(status='uncertain',source_quote=None,proposal_quote=None,note='Non è chiaro se l’appoggio consenta questo movimento.')
        self.reply(parts,review);job=self.completed(self.submit('alto',raw).json()['id'])
        self.assertEqual(job['status'],'succeeded',job)
        self.assertEqual(job['result']['enhancement_pose_review'],review)
        self.assertTrue(any('non è sicuro' in warning for warning in job['result']['warnings']))
        self.assertIn(review['note'],job['result']['warnings'])
        self.assertEqual(self.fake.chat_calls,1)

    def test_description_levels_cannot_add_expression_focus_disguised_as_description(self):
        for level in ['basso','medio']:
            for focus in ['eyes','mouth','hand']:
                with self.subTest(level=level,focus=focus),self.assertRaises(StoreError):
                    validate_plan([dict(kind='description',focus=focus,text='Le palpebre sono socchiuse.')],level,self.raw())
            item=enhancement_schema(level,self.raw())['properties']['parts']['anyOf'][0]['items']
            self.assertEqual(item['properties']['focus']['enum'],['appearance','environment'])

    def test_maximum_integrates_exact_source_anchors_and_only_new_passages_can_be_edited(self):
        raw=self.raw();raw['request']='[[regia:c1]] <Subject 1> resta sul fianco destro. Dopo due secondi, {{dialogue:d1}}'
        job=self.completed(self.submit('massimo',raw).json()['id'])
        self.assertEqual(job['status'],'succeeded',job)
        parts=job['result']['enhancement_parts'];stored=self.snapshot()
        original=[p['text'] for p in parts if p['kind']=='source']
        self.assertEqual(''.join(original),raw['request'])
        for p in parts:
            if p['kind']!='source':p['text']='Testo modificato da me.'
        path=f"/api/cuts/{self.cut}/enhancement/{job['id']}/apply"
        with patch('app.enhancement.source_anchors',return_value=[dict(id='p1',text='Future parser layout')]):
            response=self.client.post(path,json=self.command(additions='Edited',parts=parts))
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['request'],'\n\n'.join(p['text'] for p in parts))
        self.assertEqual(self.snapshot(),stored)
        for bad in [parts[:-1],list(reversed(parts)),[dict(p,text='Changed') if p['kind']=='source' else p for p in parts]]:
            response=self.client.post(path,json=self.command(additions='Edited',parts=bad))
            self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(self.snapshot(),stored);self.assertEqual(self.fake.chat_calls,1)

    def test_maximum_rejects_missing_duplicate_reordered_anchors_and_new_markers(self):
        raw=self.raw();raw['request']='[[regia:c1]] Resta seduta. Dopo due secondi, [[regia:c2]] Sorride.'
        anchors=source_anchors(raw)
        self.assertEqual(''.join(a['text'] for a in anchors),raw['request'])
        original=[dict(kind='source',source_id=a['id']) for a in anchors]
        added=[dict(kind='creative',focus='narrative',text='La luce è diffusa.')]+[dict(kind='creative',focus='narrative',text='Il sorriso cambia.') for _ in range(3)]
        text,parts=validate_plan([*original,*added],'massimo',raw,integrated=True)
        self.assertEqual([p.source_id for p in parts if p.kind=='source'],[a['id'] for a in anchors])
        with self.assertRaises(StoreError):validate_plan([added[0],*original,*added[1:]],'massimo',raw,integrated=True)
        for source in [original[:-1],original+original[:1],list(reversed(original)),[dict(kind='source',source_id='p99')]]:
            with self.assertRaises(StoreError):validate_plan([*source,*added],'massimo',raw,integrated=True)
        for value in ['[[regia:c3]]','{{dialogue:d2}}','<Subject 99> arriva.']:
            bad=copy.deepcopy(added);bad[0]['text']=value
            with self.assertRaises(StoreError):validate_plan([*original,*bad],'massimo',raw,integrated=True)
        for source in ['Dice "Ciao. Poi torno." Dopo due secondi, [[regia:c2]] Resta ferma.',
                       'At 2.5 seconds, [[regia:c1]] Keep still. At 00:04.000 [[regia:c2]] Smile.',
                       '«Guarda! Non muoverti.» [[regia:c1]] Resta ferma.',
                       "Dice 'Ciao. Poi torno.' Dopo due secondi, [[regia:c1]] Resta ferma.",
                       "Dice ‘L’amore. Poi torno.’ Dopo due secondi, [[regia:c1]] Resta ferma."]:
            anchors=source_anchors(dict(request=source));self.assertEqual(''.join(a['text'] for a in anchors),source)
        self.assertIn('Ciao. Poi torno.',source_anchors(dict(request='Dice "Ciao. Poi torno." Poi resta.'))[0]['text'])
        self.assertIn('Ciao. Poi torno.',source_anchors(dict(request="Dice 'Ciao. Poi torno.' Poi resta."))[0]['text'])
        self.assertIn('L’amore. Poi torno.',source_anchors(dict(request="Dice ‘L’amore. Poi torno.’ Poi resta."))[0]['text'])


    def test_historical_append_maximum_keeps_its_original_application_contract(self):
        self.assertNotIn('parts',EnhancementApplyCommand.model_validate_json(json.dumps(self.command(additions='Edited'))).model_dump(mode='json'))
        job=self.completed(self.submit().json()['id'])
        with self.app.state.repository.transaction() as db:
            row=json.loads(db.execute('SELECT data FROM assistance_jobs WHERE id=?',(job['id'],)).fetchone()[0])
            row['level']='massimo';row.pop('composition',None)
            db.execute('UPDATE assistance_jobs SET data=? WHERE id=?',(json.dumps(row),job['id']))
        response=self.apply(job['id'],'Vecchia proposta modificata.')
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['request'],self.raw()['request']+'\n\nVecchia proposta modificata.')

    def test_focus_labels_are_not_movement_permissions_and_speech_guards_remain(self):
        raw=self.raw();self.assertIn('head',context_for(raw)['available_development_focus'])
        raw['request']+=' La testa resta immobile.'
        self.assertIn('head',context_for(raw)['available_development_focus'])
        self.assertIn('head/neck',context_for(raw)['mentioned_pose_groups'])
        action=dict(kind='action',focus='mouth',text='Le labbra si aprono per pronunciare d1.')
        reaction=dict(kind='reaction',focus='mouth',text='Un sorriso si attenua.')
        with self.assertRaises(StoreError):validate_plan([action,reaction],'alto',raw)
        with self.assertRaises(StoreError):validate_plan([dict(action,text='Articola le parole.'),reaction],'alto',raw)
        validate_plan([dict(action,text='Le labbra si curvano in un sorriso mentre pronuncia la battuta.'),reaction],'alto',raw)
        for text in ['Her mouth moves deliberately, shaping the final syllables.', 'The focus tightens on the expression.']:
            with self.assertRaises(StoreError):validate_plan([dict(action,text=text),reaction],'alto',raw)
        raw['active_units']=[dict(subject=1,name='Arianna',role='character')]
        with self.assertRaises(StoreError):validate_plan([dict(action,text='Arianna inclina il capo.'),reaction],'alto',raw)


    def test_maximum_uses_one_call_with_more_output_space_and_never_uses_thinking_as_text(self):
        self.fake.thinking=True
        for level in ['medio','alto','massimo']:
            before=self.fake.chat_calls;job=self.completed(self.submit(level).json()['id'])
            self.assertEqual(job['status'],'succeeded',job)
            self.assertEqual(self.fake.chat_calls,before+1)
            payload=self.fake.payloads[-1]
            self.assertFalse(payload['think'])
            self.assertEqual(payload['options']['num_predict'],4096 if level=='massimo' else 2048)
        self.fake.reply=dict(done=True,done_reason='length',message=dict(content='',thinking='PRIVATE INTERNAL TEXT'))
        job=self.completed(self.submit('massimo').json()['id'])
        self.assertEqual(job['status'],'failed');self.assertIsNone(job['result']['text'])
        self.assertNotIn('PRIVATE INTERNAL TEXT',json.dumps(job))

    def test_source_change_and_scene_closure_block_apply_without_touching_newer_work(self):
        job=self.completed(self.submit().json()['id'])
        raw=self.view()['draft_input'];raw['request']='A newer saved request.'
        self.assertEqual(self.client.put(f'/api/cuts/{self.cut}/draft',json=self.command(input=raw)).status_code,200)
        stored=self.snapshot();self.assertEqual(self.apply(job['id']).status_code,409);self.assertEqual(self.snapshot(),stored)
        self.assertTrue(self.client.get(f"/api/assistance/jobs/{job['id']}").json()['stale'])
        with self.app.state.repository.transaction() as db:db.execute('UPDATE scenes SET finalized=1')
        self.assertEqual(self.submit().status_code,409)

    def test_discard_running_or_completed_proposal_preserves_draft_and_ignores_late_results(self):
        for running in [True,False]:
            if running:self.fake.enhance_release.clear();self.fake.enhance_entered.clear()
            response=self.submit();id=response.json()['id']
            if running:self.assertTrue(self.fake.enhance_entered.wait(timeout=2))
            else:self.completed(id)
            stored=self.snapshot();self.assertEqual(self.dismiss(id).status_code,200)
            self.fake.enhance_release.set();self.app.state.worker.pending.join()
            job=self.completed(id);self.assertTrue(job['discarded'])
            self.assertEqual(self.apply(id).status_code,422);self.assertEqual(self.snapshot(),stored)
            if running:self.assertEqual(job['status'],'cancelled');self.assertIsNone(job['result'])

    def test_enrichment_and_vision_share_one_queue_and_a_stale_queued_job_does_not_infer(self):
        self.fake.enhance_release.clear()
        first=self.submit().json();self.assertTrue(self.fake.enhance_entered.wait(timeout=2))
        vision=self.client.post(f'/api/cuts/{self.cut}/assistance',json=self.command(kind='vision_trial',model='local-test')).json()
        queued=self.submit('alto').json();self.assertEqual(self.fake.chat_calls,1)
        raw=self.view()['draft_input'];raw['request']='New request while jobs wait.'
        self.client.put(f'/api/cuts/{self.cut}/draft',json=self.command(input=raw))
        self.fake.enhance_release.set();self.app.state.worker.pending.join()
        self.assertEqual(self.completed(first['id'])['status'],'succeeded')
        self.assertEqual(self.completed(vision['id'])['status'],'succeeded')
        self.assertEqual(self.completed(queued['id'])['status'],'failed')
        self.assertEqual(self.fake.chat_calls,2)

    def test_cross_cut_apply_is_rejected_and_restart_recovers_unstarted_work_without_inference(self):
        job=self.completed(self.submit().json()['id']);other=self.create_cut()
        response=self.client.post(f"/api/cuts/{other}/enhancement/{job['id']}/apply",json=self.cut_command(other,additions='A detail.'))
        self.assertEqual(response.status_code,404)
        command=EnhancementCommand.model_validate_json(json.dumps(self.command(level='medio',input=self.raw(),model='local-test')))
        pending=self.app.state.enhancement.create(self.cut,command)
        before=self.fake.chat_calls
        other_app=create_app(self.temp.name,self.fake)
        with TestClient(other_app,base_url='http://127.0.0.1:8767') as client:
            job=client.get(f'/api/assistance/jobs/{pending}').json();self.assertEqual(job['status'],'failed')
        self.assertEqual(self.fake.chat_calls,before)

    def test_reference_context_excludes_unused_and_excluded_images_and_subjects(self):
        raw=self.raw();raw['pictures']=[dict(id='used',slot=1,name='Used',description_en='A red coat.'),
            dict(id='unused',slot=2,name='Unused person',description_en='A second person.'),dict(id='excluded',slot=3,excluded=True)]
        raw['active_units']=[dict(subject=1,name='Person',role='character',sources=[dict(picture_id='used',attribute='identity')]),
                             dict(subject=2,name='Excluded',excluded=True)]
        context=context_for(raw)
        self.assertEqual([u['token'] for u in context['references']],['<Subject 1>'])
        self.assertEqual([p['slot'] for p in context['pictures']],[1])
        self.assertEqual(validate_additions('La trama di <Picture 1> è visibile.',raw),raw['request']+'\n\nLa trama di <Picture 1> è visibile.')
        for text in ['<Subject 2> entra.','<Picture 2> è visibile.','<Picture 3> è visibile.']:
            with self.assertRaises(StoreError):validate_additions(text,raw)
        self.assertIn('left/right',INSTRUCTION);self.assertIn('No new',LEVELS['basso'])


if __name__=='__main__':unittest.main()
