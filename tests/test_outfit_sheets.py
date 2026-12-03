"""Multiview clothing: temporary images/archives and simulated vision only."""
import io
import json
import unittest
from unittest.mock import Mock
from PIL import Image,ImageDraw
from app.analysis import encoded_image,infer
from app.image_profiles import DEFAULTS,LEVELS,OUTFIT_SHEET_INSTRUCTION,analysis_instruction
import test_m3 as m3


def outfit_sheet():
    image=Image.new('RGB',(1500,900),'white');draw=ImageDraw.Draw(image)
    for x in [0,500,1000]:
        draw.polygon([(x+170,150),(x+80,230),(x+130,330),(x+170,300),(x+170,650),(x+330,650),(x+330,300),(x+370,330),(x+420,230),(x+330,150)],fill='#171717')
    draw.rectangle((1180,560,1300,620),fill='#b34234')
    draw.text((1200,580),'ROSE',fill='white')
    output=io.BytesIO();image.save(output,format='PNG');return output.getvalue()


class OutfitSheetTests(unittest.TestCase):
    def response(self,text):
        client=Mock(keep_alive='0');client._request.return_value=dict(done=True,done_reason='stop',message=dict(content=json.dumps(dict(description=text))))
        result=infer(client,'image_outfit_sheet','vision-test','digest','hash',role='outfit',content=outfit_sheet(),analysis=dict(DEFAULTS,category='clothing',level='medium'))
        return result,client

    def test_all_profiles_consolidate_item_and_distinguish_garment_parts_from_layout(self):
        for category in ['clothing','footwear','accessory']:
            for level in LEVELS:
                prompt=analysis_instruction(dict(DEFAULTS,category=category,level=level),'',outfit_sheet=True)
                self.assertTrue(prompt.startswith(OUTFIT_SHEET_INSTRUCTION))
                for text in ['SAME item','ALL visible regions','lower rows','no fixed panel count','front waistband','not duplicated on the rear','Exclude wearer identity']:
                    self.assertIn(text,prompt)
                self.assertNotIn('ONE person',prompt)
        ordinary=analysis_instruction(dict(DEFAULTS,category='clothing'),'')
        self.assertNotIn(OUTFIT_SHEET_INSTRUCTION,ordinary)
        selected=analysis_instruction(dict(DEFAULTS,category='clothing',view='back'),'',outfit_sheet=True)
        self.assertIn('User-selected reference view: back',selected)

    def test_whole_image_one_call_and_front_rear_garment_parts_are_valid(self):
        text='A black lace thong with a small bow on the front waistband, a narrow rear panel and elastic binding around the leg openings.'
        result,client=self.response(text)
        self.assertEqual(result.status,'proposal',result);self.assertEqual(result.text,text)
        self.assertEqual(result.metrics.task,'image_outfit_sheet');self.assertEqual(result.metrics.inference_calls,1)
        client._request.assert_called_once()
        self.assertEqual(client._request.call_args.args[1]['messages'][-1]['images'],[encoded_image(outfit_sheet())])

    def test_sheet_layout_commentary_is_rejected_without_repair(self):
        for text in ['The clothing sheet shows a black thong.','In the rear view, the garment is narrow.',
                     'Three panels show the same dress.','A black dress is shown from three angles.']:
            result,client=self.response(text);self.assertEqual(result.status,'error',text)
            self.assertIsNone(result.text);self.assertEqual(result.metrics.error_code,'outfit_sheet_layout_description')
            client._request.assert_called_once()


class OutfitSheetApiTests(unittest.TestCase):
    setUp=m3.M3ApiTests.setUp;tearDown=m3.M3ApiTests.tearDown
    view=m3.M3ApiTests.view;command=m3.M3ApiTests.command;save=m3.M3ApiTests.save
    completed=m3.M3ApiTests.completed;run_job=m3.M3ApiTests.run_job;trial=m3.M3ApiTests.trial
    picture=m3.M3ApiTests.picture;apply=m3.M3ApiTests.apply

    def outfit_picture(self):
        id,media=self.picture();raw=self.view()['draft_input']
        raw['pictures'][0].update(role='outfit',analysis=dict(level='medium'));self.save(raw);return id,media

    def test_original_not_proxy_separate_cache_explicit_apply_and_no_subject_creation(self):
        id,_=self.outfit_picture();self.trial();before=self.view()['draft_input']
        ordinary=self.run_job('image_analyze',id)
        proxy=self.client.post('/api/media',content=m3.png('blue')).json()
        attached=self.client.put(f'/api/cuts/{self.cut}/pictures/{id}/proxy',json=self.command(media_id=proxy['id']));self.assertEqual(attached.status_code,200)
        first=self.run_job('image_outfit_sheet',id);self.assertEqual(first['status'],'succeeded',first)
        self.assertEqual(first['analysis']['category'],'clothing')
        self.assertEqual(self.fake.last_payload['messages'][-1]['images'],[encoded_image(m3.png())])
        self.assertIn('SAME item',self.fake.last_payload['messages'][0]['content'])
        self.assertEqual(first['result']['metrics']['inference_calls'],1)
        calls=self.fake.chat_calls;cached=self.run_job('image_outfit_sheet',id)
        self.assertEqual(cached['result']['metrics']['inference_calls'],0);self.assertEqual(calls,self.fake.chat_calls)
        fresh=self.run_job('image_outfit_sheet',id,force=True);self.assertEqual(self.fake.chat_calls,calls+1)
        self.assertEqual(self.view()['draft_input'],before);self.assertEqual(self.view()['draft_input']['active_units'],[])
        applied=self.apply(fresh);self.assertEqual(applied.status_code,200,applied.text)
        picture=applied.json()['draft_input']['pictures'][0];self.assertEqual(picture['role'],'outfit');self.assertFalse(picture['confirmed'])
        self.assertEqual(applied.json()['draft_input']['active_units'],[]);self.assertEqual(ordinary['kind'],'image_analyze')

    def test_compatible_roles_categories_and_wrong_sheet_types_do_not_infer(self):
        id,_=self.outfit_picture();self.trial()
        for role,category in [('identity','clothing'),('object','clothing'),('outfit','footwear'),('shoes','clothing'),('appearance','character')]:
            raw=self.view()['draft_input'];raw['pictures'][0].update(role=role,analysis=dict(category=category));self.save(raw)
            response=self.client.post(f'/api/cuts/{self.cut}/assistance',json=self.command(kind='image_outfit_sheet',target_id=id,model='vision-test'))
            self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(self.fake.chat_calls,1)
        for role,category in [('outfit','auto'),('outfit','accessory'),('shoes','auto'),('appearance','clothing'),('appearance','footwear'),('appearance','accessory')]:
            raw=self.view()['draft_input'];raw['pictures'][0].update(role=role,analysis=dict(category=category));self.save(raw)
            job=self.run_job('image_outfit_sheet',id,force=True);self.assertEqual(job['status'],'succeeded',job)
        raw=self.view()['draft_input'];raw['pictures'][0].update(role='outfit',analysis=dict(category='auto'));self.save(raw)
        before=self.fake.chat_calls
        for kind in ['image_object_sheet','image_character_sheet']:
            response=self.client.post(f'/api/cuts/{self.cut}/assistance',json=self.command(kind=kind,target_id=id,model='vision-test'))
            self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(before,self.fake.chat_calls)

    def test_proxy_only_is_not_accepted_as_the_complete_sheet(self):
        created=self.client.post(f'/api/cuts/{self.cut}/items',json=self.command(kind='picture',name='Scheda senza originale')).json()
        raw=created['draft_input'];id=raw['pictures'][0]['id'];raw['pictures'][0]['role']='outfit';self.save(raw)
        proxy=self.client.post('/api/media',content=m3.png('blue')).json()
        self.client.put(f'/api/cuts/{self.cut}/pictures/{id}/proxy',json=self.command(media_id=proxy['id']));self.trial()
        response=self.client.post(f'/api/cuts/{self.cut}/assistance',json=self.command(kind='image_outfit_sheet',target_id=id,model='vision-test'))
        self.assertEqual(response.status_code,422,response.text);self.assertIn('originale',response.json()['detail']['message'])
        self.assertEqual(self.fake.chat_calls,1)

    def test_shared_three_result_history_discard_and_versions_remain_intact(self):
        id,media=self.outfit_picture();self.trial()
        saved=self.client.put(f'/api/cuts/{self.cut}/manual',json=self.command(text='Exact historical prompt.')).json()
        before=self.view()['draft_input'];version=saved['versions'][-1]
        self.run_job('image_analyze',id)
        jobs=[self.run_job('image_outfit_sheet',id,force=True) for _ in range(4)]
        current=self.view();self.assertEqual([j['id'] for j in current['assistance_jobs'] if j['target_id']==id],[j['id'] for j in jobs[-3:]])
        response=self.client.post(f"/api/cuts/{self.cut}/assistance/{jobs[-1]['id']}/dismiss",json=self.command());self.assertEqual(response.status_code,200)
        self.assertEqual(self.apply(jobs[-1]).status_code,422)
        self.assertEqual(self.view()['draft_input'],before);self.assertEqual(self.view()['versions'][-1],version)
        self.assertEqual(self.client.get('/api/media/'+media['id']).content,m3.png())

    def test_late_proposal_cannot_replace_newer_manual_description(self):
        id,_=self.outfit_picture();self.trial();self.fake.vision_entered.clear();self.fake.vision_release.clear()
        response=self.client.post(f'/api/cuts/{self.cut}/assistance',json=self.command(kind='image_outfit_sheet',target_id=id,model='vision-test'))
        self.assertEqual(response.status_code,202);self.assertTrue(self.fake.vision_entered.wait(timeout=2))
        raw=self.view()['draft_input'];raw['pictures'][0].update(description_en='My corrected clothing description.',confirmed=True);self.save(raw)
        self.fake.vision_release.set();job=self.completed(response.json());self.assertTrue(job['stale'])
        self.assertEqual(self.apply(job).status_code,409);self.assertEqual(self.view()['draft_input']['pictures'][0]['description_en'],'My corrected clothing description.')

if __name__=='__main__':unittest.main()
