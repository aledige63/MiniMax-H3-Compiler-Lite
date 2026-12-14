import copy
import json
import unittest
from uuid import uuid4

import test_stage_import as media_tests


class StageDescriptionTests(unittest.TestCase):
    def test_text_description_uses_an_existing_background_without_a_prop_subject(self):
        self.client.post(f'/api/cuts/{self.cut}/items',json=self.command(kind='picture',name='Room'))
        preview=self.preview().json();data=self.data();background=data['input']['pictures'][0]
        background.update(role='environment',description_en='A room with a sofa.',confirmed=True,linked_to_h3=True)
        data['scene_objects']={'sofa':dict(relation='existing',source_picture_id=background['id'])}
        plan=self.plan(preview,data);self.assertFalse(plan['blockers']);self.assertIn(f'<Picture {background["slot"]}>',plan['request_after'])
        self.assertEqual(self.apply(preview,data,plan)[0].status_code,200)
        self.assertEqual(len(self.view()['draft_input']['active_units']),2)

    setUp = media_tests.StageImportTests.setUp
    tearDown = media_tests.StageImportTests.tearDown
    view = media_tests.StageImportTests.view
    command = media_tests.StageImportTests.command
    preview = media_tests.StageImportTests.preview
    plan = media_tests.StageImportTests.plan
    apply = media_tests.StageImportTests.apply
    state = media_tests.StageImportTests.state

    @classmethod
    def setUpClass(cls):
        cls.template, cls.files = media_tests.package_fixture()
        cls.description = dict(format='stage-scene-description', schema_version=1, language='English', duration_s=5,
                               includes_camera=True, completeness='complete', limitations=[], parts=[
                                   dict(kind='figure', section='composition', figure_id='anna'),
                                   dict(kind='text', section='composition', text=' sits on '),
                                   dict(kind='scene_object', section='composition', object_id='sofa', text_en='the sofa'),
                                   dict(kind='text', section='composition', text='.\n'),
                                   dict(kind='text', section='action', text='From 0.5s to 3.0s, '),
                                   dict(kind='figure', section='action', figure_id='anna'),
                                   dict(kind='text', section='action', text=' moves left.\n'),
                                   dict(kind='text', section='camera', text='The camera follows '),
                                   dict(kind='figure', section='camera', figure_id='marco'),
                                   dict(kind='text', section='camera', text='.')])
        cls.template['assets'].append(dict(id='description', path='prompts/description.json', kind='json', mime_type='application/json'))
        cls.template['extensions']['stage.scene_description'] = dict(version=1, asset_id='description', figure_ids=['anna', 'marco'], scene_object_ids=['sofa'])
        cls.files['prompts/description.json'] = json.dumps(cls.description).encode()

    def update_description(self, **kw):
        description = copy.deepcopy(self.description); description.update(kw)
        self.blobs['prompts/description.json'] = json.dumps(description).encode()

    def data(self, **kw):
        data = dict(expected_revision=self.view()['revision'], input=copy.deepcopy(self.view()['draft_input']),
                    mappings={'anna': 1, 'marco': 2}, guides=[], scene_objects={'sofa': dict(relation='additional')},
                    mode='description', placement='append', use_duration=True)
        data.update(kw); return data

    def test_text_import_saves_no_media_and_preserves_every_other_field(self):
        self.client.put(f'/api/cuts/{self.cut}/manual', json=self.command(text='Exact manual'))
        before=self.view(); preview=self.preview().json();data=self.data()
        data['input']['request']='Local text. [[regia:c1]]'
        data['input']['camera']=dict(movement='static')
        plan=self.plan(preview,data);self.assertEqual(plan['blockers'],[])
        self.assertIn('<Subject 1> sits on the sofa.',plan['request_after'])
        self.assertIn('From 0.5s to 3.0s, <Subject 1> moves left.',plan['request_after'])
        response,body=self.apply(preview,data,plan);self.assertEqual(response.status_code,200,response.text)
        raw=response.json()['draft_input'];self.assertEqual(raw['pictures'],data['input']['pictures']);self.assertEqual(raw.get('videos',[]),[])
        self.assertEqual(raw['active_units'],data['input']['active_units']);self.assertEqual(raw['camera'],data['input']['camera'])
        self.assertEqual(raw['declared_duration_s'],5);self.assertTrue(raw['request'].startswith('Local text. [[regia:c1]]'))
        self.assertEqual(self.state()['media'],[]);self.assertEqual(self.state()['video_media'],[])
        self.assertEqual(response.json()['versions'],before['versions'])
        receipt=raw['stage_imports'][-1];self.assertEqual(receipt['mode'],'description');self.assertEqual(receipt['references'],{})
        self.assertEqual(receipt['description']['source_text'],plan['description_source'])
        self.assertEqual(self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/apply',json=body).json(),response.json())
        self.assertEqual(self.preview().json()['description_already_imported'],True)
        self.assertEqual(self.preview().json()['already_imported'],False)

    def test_camera_filter_only_requires_remaining_figures_and_keeps_actions(self):
        self.update_description(completeness='incomplete',limitations=[dict(code='future_code',section='camera',blocking=True,text_en='Missing camera target.')])
        preview=self.preview().json();data=self.data(include_camera=False,mappings={'anna':1})
        plan=self.plan(preview,data);self.assertEqual(plan['blockers'],[])
        self.assertNotIn('camera follows',plan['request_after']);self.assertIn('0.5s to 3.0s',plan['request_after'])
        self.assertNotIn('<Subject 2>',plan['request_after']);self.assertEqual(plan['limitations'],[])

    def test_incomplete_requires_actual_missing_information_not_generic_acceptance(self):
        self.update_description(completeness='incomplete',limitations=[dict(code='future_code',section='action',blocking=True,text_en='Missing action for Anna.')])
        preview=self.preview().json();data=self.data();plan=self.plan(preview,data)
        self.assertTrue(plan['blockers']);before=self.state()
        response,_=self.apply(preview,data,plan);self.assertEqual(response.status_code,422);self.assertEqual(self.state(),before)
        data['resolutions']={'0':'<Subject 1> stops beside the sofa at 3.0s.'}
        plan=self.plan(preview,data);self.assertFalse(plan['blockers']);self.assertIn('stops beside',plan['request_after'])
        self.assertEqual(self.apply(preview,data,plan)[0].status_code,200)

    def test_unknown_nonblocking_limitation_is_shown_without_entering_request(self):
        self.update_description(completeness='approximate',limitations=[dict(code='future_code',section='action',blocking=False,text_en='Motion precision is limited.')])
        plan=self.plan(self.preview().json(),self.data());self.assertFalse(plan['blockers'])
        self.assertIn('Motion precision is limited.',plan['warnings']);self.assertNotIn('precision',plan['request_after'])

    def test_invalid_optional_description_does_not_break_media_import(self):
        for invalid in [dict(schema_version=2),dict(parts=[dict(kind='future',section='action')]),dict(includes_camera=False),dict(limitations=[{}]),dict(parts=None)]:
            with self.subTest(invalid=invalid):
                self.update_description(**invalid);preview=self.preview().json();self.assertIsNone(preview['description']);self.assertTrue(preview['description_error'])
                media=media_tests.StageImportTests.data(self);self.assertFalse(self.plan(preview,media)['blockers'])
                self.client.delete(f'/api/cuts/{self.cut}/stage/{preview["id"]}')

    def test_mapping_is_by_id_and_subject_must_be_active(self):
        preview=self.preview().json();data=self.data(mappings={'anna':2,'marco':1})
        plan=self.plan(preview,data);self.assertIn('<Subject 2> sits',plan['request_after']);self.assertIn('follows <Subject 1>',plan['request_after'])
        data['mappings']={'anna':99,'marco':1}
        response=self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/plan',json=data);self.assertEqual(response.status_code,422)

    def test_edits_and_final_length_and_markers_are_checked(self):
        preview=self.preview().json()
        for text in ['x'*10001,'Unknown <Subject 12>.','<Video 1> guide.','[[regia:new]]','<d1>hello</d1>']:
            data=self.data(description_text=text)
            response=self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/plan',json=data);self.assertEqual(response.status_code,422,response.text)
        data=self.data(description_text='<Subject 1> sits quietly.');plan=self.plan(preview,data)
        self.assertIn('sits quietly',plan['request_after']);self.assertNotEqual(plan['description_source'],plan['description_proposal'])

    def test_explicit_placement_and_protected_request(self):
        preview=self.preview().json();data=self.data(placement=None);self.assertTrue(self.plan(preview,data)['blockers'])
        data=self.data(placement='replace');data['input']['request']='Manual text.'
        self.assertTrue(self.plan(preview,data)['blockers']);data['replace_request']=True;self.assertFalse(self.plan(preview,data)['blockers'])
        data['input']['request']='[[regia:c1]] Manual text.';self.assertTrue(self.plan(preview,data)['blockers'])
        data=self.data(placement='insert',insert_at=2);data['input']['request']='ABCD'
        plan=self.plan(preview,data);self.assertTrue(plan['request_after'].startswith('AB\n'));self.assertTrue(plan['request_after'].endswith('\nCD'))
        data['input']['request']='[[regia:c1]]';self.assertTrue(self.plan(preview,data)['blockers'])

    def test_existing_object_does_not_add_proxy_or_duplicate_and_needs_locator(self):
        preview=self.preview().json();data=self.data(scene_objects={'sofa':dict(relation='existing')})
        self.assertTrue(self.plan(preview,data)['blockers']);data['scene_objects']['sofa']['locator_en']='the sofa against the back wall'
        plan=self.plan(preview,data);self.assertFalse(plan['blockers']);self.assertIn('do not add a duplicate',plan['request_after']);self.assertNotIn('white box',plan['request_after'])

    def test_new_export_replaces_only_previous_imported_passage(self):
        preview=self.preview().json();data=self.data();data['input']['request']='Keep my text.'
        self.assertEqual(self.apply(preview,data)[0].status_code,200)
        self.manifest['export_id']=str(uuid4());self.update_description(parts=[{**p,'text':' moves right.\n'} if p.get('text')==' moves left.\n' else p for p in self.description['parts']])
        preview=self.preview().json();data=self.data();self.assertTrue(self.plan(preview,data)['blockers'])
        data['replace_previous']=True;plan=self.plan(preview,data);self.assertFalse(plan['blockers']);self.assertTrue(plan['request_after'].startswith('Keep my text.'))
        self.assertEqual(plan['request_after'].count('sits on'),1);self.assertIn('moves right',plan['request_after'])

    def test_same_export_can_replace_the_prior_passage_without_duplication(self):
        preview=self.preview().json();data=self.data();data['input']['request']='Keep my introduction.'
        self.assertEqual(self.apply(preview,data)[0].status_code,200)
        preview=self.preview().json();data=self.data();self.assertTrue(self.plan(preview,data)['already_imported'])
        data['replace_previous']=True;plan=self.plan(preview,data);self.assertFalse(plan['blockers'])
        self.assertEqual(plan['request_after'],plan['request_before'])
        response,_=self.apply(preview,data,plan);self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['draft_input']['request'].count('sits on'),1)

    def test_same_export_edited_passage_requires_explicit_request_and_edit_replacement(self):
        preview=self.preview().json();self.assertEqual(self.apply(preview,self.data())[0].status_code,200)
        raw=self.view()['draft_input'];raw['request']='Manually corrected text.'
        self.client.put(f'/api/cuts/{self.cut}/draft',json=self.command(input=raw))
        preview=self.preview().json();data=self.data();data['replace_previous']=True
        self.assertTrue(self.plan(preview,data)['blockers'])
        data.update(placement='replace',replace_request=True)
        self.assertTrue(self.plan(preview,data)['blockers'])
        data['replace_edited']=True;plan=self.plan(preview,data);self.assertFalse(plan['blockers'])
        self.assertEqual(plan['request_before'],'Manually corrected text.')
        self.assertEqual(self.apply(preview,data,plan)[0].status_code,200)

    def test_switching_modes_requires_explicit_review_and_keeps_existing_content(self):
        preview=self.preview().json();self.assertEqual(self.apply(preview,self.data())[0].status_code,200)
        preview=self.preview().json();media=media_tests.StageImportTests.data(self)
        self.assertTrue(self.plan(preview,media)['blockers']);media['mode_change_confirmed']=True
        self.assertFalse(self.plan(preview,media)['blockers']);self.assertEqual(self.apply(preview,media)[0].status_code,200)
        self.assertEqual(self.view()['draft_input']['stage_imports'][-1]['mode'],'media')

    def test_duplicate_and_invalid_json_schema_cannot_be_applied_as_text(self):
        self.blobs['prompts/description.json']=b'{"schema_version":1,"schema_version":1}'
        preview=self.preview().json();self.assertIsNone(preview['description'])
        response=self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/plan',json=self.data());self.assertEqual(response.status_code,422)
