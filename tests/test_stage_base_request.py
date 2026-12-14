import copy
import unittest
from uuid import uuid4

import test_stage_description as description_tests
import test_stage_import as media_tests
from app.stage_description import compose_request


class StageBaseRequestTests(unittest.TestCase):
    setUpClass = classmethod(description_tests.StageDescriptionTests.setUpClass.__func__)
    setUp = media_tests.StageImportTests.setUp
    tearDown = media_tests.StageImportTests.tearDown
    view = media_tests.StageImportTests.view
    command = media_tests.StageImportTests.command
    preview = media_tests.StageImportTests.preview
    plan = media_tests.StageImportTests.plan
    apply = media_tests.StageImportTests.apply
    state = media_tests.StageImportTests.state
    update_description = description_tests.StageDescriptionTests.update_description

    def data(self):
        data = media_tests.StageImportTests.data(self)
        data.update(prepare_request=True, placement='append')
        return data

    def source(self, preview, data):
        response = self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/request-source', json=data)
        self.assertEqual(response.status_code, 200, response.text)
        value = response.json()
        data.update(base_request_text=value['text'], base_source_hash=value['source_hash'])
        return value['text']

    def test_preview_edit_apply_preserve_local_text_regia_dialogues_manual_and_versions(self):
        self.client.put(f'/api/cuts/{self.cut}/manual', json=self.command(text='Exact manual prompt'))
        preview = self.preview().json(); data = self.data(); before = self.state()
        data['input']['request'] = 'Keep this. [[regia:c1]] More text.'
        data['input']['camera'] = dict(movement='static')
        source = self.source(preview, data)
        self.assertIn('<Subject 1> sits on the sofa.', source)
        self.assertIn('0.5s to 3.0s', source); self.assertNotIn('camera follows', source)
        self.assertEqual(self.state(), before)
        data['base_request_text'] += '\n<Subject 1> rests both hands on her thighs.'
        plan = self.plan(preview, data)
        self.assertFalse(plan['blockers']); self.assertEqual(plan['request_before'], data['input']['request'])
        self.assertTrue(plan['request_after'].startswith(data['input']['request'] + '\n\n'))
        response, retry = self.apply(preview, data, plan)
        self.assertEqual(response.status_code, 200, response.text)
        saved = response.json()['draft_input']
        self.assertEqual(saved['request'], plan['request_after'])
        for field in ['camera', 'camera_blocks', 'dialogues', 'shot_presets', 'active_units']:
            self.assertEqual(saved.get(field), data['input'].get(field))
        receipt = saved['stage_imports'][-1]
        self.assertEqual(receipt['mode'], 'media'); self.assertEqual(receipt['request_base']['source_text'], source)
        self.assertIn('both hands', receipt['request_base']['inserted_text'])
        video_binding=next(r for r in receipt['references'].values() if r['kind']=='video')
        self.assertEqual(video_binding['opening_states'][self.manifest['figures'][0]['guide_label']]['presence'],'in_frame')
        self.assertIn('seated',video_binding['opening_states'][self.manifest['figures'][0]['guide_label']]['pose_en'])
        self.assertEqual(self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/apply', json=retry).json(), response.json())
        self.assertEqual(self.state()['versions'], before['versions'])

    def test_empty_request_and_no_base_option_have_distinct_behavior(self):
        preview = self.preview().json(); data = self.data(); data['input']['request'] = ''
        source = self.source(preview, data); plan = self.plan(preview, data)
        self.assertEqual(plan['request_after'], source)
        data['prepare_request'] = False
        plan = self.plan(preview, data); self.assertNotIn('request_after', plan)
        self.assertEqual(self.apply(preview, data, plan)[0].json()['draft_input']['request'], '')

    def test_missing_preview_stale_source_and_bad_tokens_cannot_apply(self):
        preview = self.preview().json(); data = self.data(); before = self.state()
        plan = self.plan(preview, data); self.assertTrue(plan['blockers'])
        self.assertEqual(self.apply(preview, data, plan)[0].status_code, 422)
        self.source(preview, data)
        data['mappings'] = {'anna': 2, 'marco': 1}
        self.assertTrue(self.plan(preview, data)['blockers'])
        self.source(preview, data)
        for text in ['<Subject 99> moves.', '[[regia:new]]', '<Video 1> guide.', 'x' * 10001]:
            data['base_request_text'] = text
            self.assertEqual(self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/plan', json=data).status_code, 422)
        self.assertEqual(self.state(), before)

    def test_reimport_replaces_only_unchanged_passage_and_preserves_surrounding_enrichment(self):
        preview = self.preview().json(); data = self.data(); data['input']['request'] = 'Before. [[regia:c1]]'
        self.source(preview, data); self.assertEqual(self.apply(preview, data)[0].status_code, 200)
        raw = self.view()['draft_input']; raw['request'] += '\nMy extra detail.'
        self.client.put(f'/api/cuts/{self.cut}/draft', json=self.command(input=raw))
        preview = self.preview().json(); data = self.data(); data['replace_previous'] = True
        self.source(preview, data); self.assertTrue(self.plan(preview, data)['blockers'])
        data['replace_base_request'] = True
        data['base_request_text'] += '\n<Subject 1> looks calm.'
        plan = self.plan(preview, data); self.assertFalse(plan['blockers'])
        self.assertEqual(plan['request_after'].count('sits on the sofa'), 1)
        self.assertTrue(plan['request_after'].startswith('Before. [[regia:c1]]'))
        self.assertTrue(plan['request_after'].endswith('My extra detail.'))
        self.assertEqual(self.apply(preview, data, plan)[0].status_code, 200)
        raw = self.view()['draft_input']; raw['request'] = raw['request'].replace('sits on', 'kneels on')
        self.client.put(f'/api/cuts/{self.cut}/draft', json=self.command(input=raw))
        preview = self.preview().json(); data = self.data(); data.update(replace_previous=True, replace_base_request=True)
        self.source(preview, data); plan = self.plan(preview, data); self.assertTrue(plan['blockers'])
        self.assertEqual(plan['request_after'], raw['request'])
        data['prepare_request'] = False; self.assertFalse(self.plan(preview, data)['blockers'])

    def test_cursor_cannot_split_regia_or_subject_and_whole_request_replacement_is_blocked(self):
        preview = self.preview().json(); data = self.data(); data['input']['request'] = '[[regia:c1]] Text.'
        self.source(preview, data); data.update(placement='insert', insert_at=3)
        self.assertTrue(self.plan(preview, data)['blockers'])
        data['insert_at'] = 0; plan = self.plan(preview, data); self.assertFalse(plan['blockers'])
        self.assertTrue(plan['request_after'].endswith(data['input']['request']))
        data.update(placement='replace', replace_request=True)
        self.assertTrue(self.plan(preview, data)['blockers'])

    def test_incomplete_non_camera_information_is_required_in_media_base_too(self):
        self.update_description(completeness='incomplete', limitations=[
            dict(code='missing', section='action', blocking=True, text_en='Missing final action.'),
            dict(code='camera', section='camera', blocking=True, text_en='Missing camera.')])
        preview = self.preview().json(); data = self.data(); self.source(preview, data)
        self.assertTrue(self.plan(preview, data)['blockers'])
        data['resolutions'] = {'0': '<Subject 1> stops beside the sofa.'}
        plan = self.plan(preview, data); self.assertFalse(plan['blockers'])
        self.assertIn('stops beside', plan['request_after']); self.assertNotIn('Missing camera', plan['request_after'])

    def test_camera_only_guide_still_requires_description_subject_and_object_mapping(self):
        self.manifest['guides'][0].update(role='camera', figure_ids=[])
        preview = self.preview().json(); data = self.data(); data['guides'] = data['guides'][:1]
        # Marco occurs only in the excluded camera section of the description.
        data['mappings'] = {'anna': 1}; self.source(preview, data)
        self.assertFalse(self.plan(preview, data)['blockers'])
        data['mappings'] = {}; self.assertEqual(self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/request-source', json=data).status_code, 422)

    def test_known_proxy_preset_relaxes_only_humans_with_motion_and_keeps_custom_poses(self):
        parts = [dict(kind='figure', section='composition', figure_id='anna'), dict(kind='text', section='composition',
            text=' starts in this pose: seated upright with their knees bent at a right angle, both feet on the floor and their arms lowered at their sides, sitting on the sofa.\n')]
        description = dict(parts=parts)
        original = compose_request(description, {'anna': 1})
        self.assertIn('arms lowered', original)
        human = compose_request(description, {'anna': 1}, {1}, motion=True)
        self.assertIn('both feet on the floor', human); self.assertNotIn('arms lowered', human)
        parts[1]['text'] = ' starts in this pose: seated with hands on the cushion.\n'
        self.assertIn('hands on the cushion', compose_request(description, {'anna': 1}, {1}, motion=True))

    def test_description_mode_after_media_base_replaces_passage_instead_of_duplicating_it(self):
        preview = self.preview().json(); data = self.data(); data['input']['request'] = 'Keep this intro.'
        self.source(preview, data); self.assertEqual(self.apply(preview, data)[0].status_code, 200)
        preview = self.preview().json(); text = description_tests.StageDescriptionTests.data(self)
        text.update(mode_change_confirmed=True, include_camera=False, mappings={'anna': 1})
        self.assertTrue(self.plan(preview, text)['blockers'])
        text['replace_previous'] = True; plan = self.plan(preview, text)
        self.assertFalse(plan['blockers']); self.assertEqual(plan['request_after'].count('sits on the sofa'), 1)
        self.assertTrue(plan['request_after'].startswith('Keep this intro.'))

    def test_source_endpoint_reports_invalid_catalogue_or_expired_preview_without_writes(self):
        preview = self.preview().json(); data = self.data(); before = self.state()
        data['input']['active_units'] = [None]
        response = self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/request-source', json=data)
        self.assertEqual(response.status_code, 422)
        self.client.delete(f'/api/cuts/{self.cut}/stage/{preview["id"]}')
        response = self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/request-source', json=self.data())
        self.assertEqual(response.status_code, 404); self.assertEqual(self.state(), before)

    def test_camera_opt_in_preserves_timed_source_preview_regia_and_guide_text(self):
        parts = copy.deepcopy(self.description['parts'])
        parts[-1]['text'] = '. From 1.8s to 4.6s, the camera trucks left. From 6.8s to 10.0s, the camera physically dollies forward to a medium close-up, with a 35mm lens.'
        self.update_description(parts=parts)
        preview = self.preview().json(); data = self.data(); before = self.state()
        data['input']['request'] = 'Keep this. [[regia:c1]]'
        data['input']['camera'] = dict(movement='static')
        original = self.source(preview, data); off = self.plan(preview, data)
        self.assertNotIn('trucks left', original); self.assertFalse(off['request_include_camera'])
        data['base_include_camera'] = True
        self.assertTrue(self.plan(preview, data)['blockers'])
        source = self.source(preview, data)
        self.assertIn('The camera follows <Subject 2>. From 1.8s to 4.6s', source)
        self.assertIn('From 6.8s to 10.0s, the camera physically dollies forward', source)
        self.assertIn('35mm lens', source)
        data['base_request_text'] += '\n<Subject 1> walks naturally.'
        on = self.plan(preview, data)
        self.assertFalse(on['blockers']); self.assertTrue(on['request_include_camera'])
        self.assertEqual(self.state(), before)
        self.assertEqual([c['reference']['guidance']['prompt_en'] for c in off['changes']],
                         [c['reference']['guidance']['prompt_en'] for c in on['changes']])
        self.assertTrue(any('sovrapposizioni' in w for w in on['warnings']))
        response, _ = self.apply(preview, data, on); self.assertEqual(response.status_code, 200, response.text)
        saved = response.json()['draft_input']
        self.assertTrue(saved['request'].startswith('Keep this. [[regia:c1]]'))
        self.assertEqual(saved['request'].count('the camera trucks left'), 1)
        self.assertEqual(saved['camera'], data['input']['camera'])
        self.assertTrue(saved['stage_imports'][-1]['request_base']['include_camera'])
        self.assertEqual(self.state()['versions'], before['versions'])

    def test_camera_opt_in_requires_camera_only_figures_and_keeps_mapping_ids(self):
        self.manifest['guides'][0].update(role='camera', figure_ids=[])
        preview = self.preview().json(); data = self.data()
        data.update(base_include_camera=True, mappings={'anna': 1}, guides=data['guides'][:1])
        response = self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/request-source', json=data)
        self.assertEqual(response.status_code, 422)
        data['mappings']['marco'] = 2
        self.assertIn('The camera follows <Subject 2>', self.source(preview, data))
        self.assertFalse(self.plan(preview, data)['blockers'])

    def test_selected_camera_limitations_need_concrete_resolutions_and_are_saved(self):
        self.update_description(completeness='incomplete', limitations=[
            dict(code='camera', section='camera', blocking=True, text_en='Missing camera stop time.')])
        preview = self.preview().json(); data = self.data(); data['base_include_camera'] = True
        self.source(preview, data); plan = self.plan(preview, data)
        self.assertTrue(plan['blockers']); self.assertEqual(self.apply(preview, data, plan)[0].status_code, 422)
        data['resolutions'] = {'0': 'The camera stops at 4.6 seconds.'}
        plan = self.plan(preview, data); self.assertFalse(plan['blockers'])
        self.assertIn('The camera stops at 4.6 seconds.', plan['request_after'])
        self.assertEqual(self.apply(preview, data, plan)[0].status_code, 200)
        self.assertEqual(self.view()['draft_input']['stage_imports'][-1]['request_base']['resolutions'], data['resolutions'])

    def test_reimport_can_add_camera_only_by_replacing_the_unchanged_base(self):
        preview = self.preview().json(); data = self.data(); data['input']['request'] = 'Intro.'
        self.source(preview, data); self.assertEqual(self.apply(preview, data)[0].status_code, 200)
        self.assertFalse(self.view()['draft_input']['stage_imports'][-1]['request_base']['include_camera'])
        raw = self.view()['draft_input']; raw['request'] += '\nMy extra detail. [[regia:c1]]'
        self.client.put(f'/api/cuts/{self.cut}/draft', json=self.command(input=raw))
        preview = self.preview().json(); data = self.data()
        data.update(replace_previous=True, base_include_camera=True)
        self.source(preview, data); self.assertTrue(self.plan(preview, data)['blockers'])
        data['replace_base_request'] = True
        plan = self.plan(preview, data); self.assertFalse(plan['blockers'])
        self.assertEqual(plan['request_after'].count('sits on the sofa'), 1)
        self.assertEqual(plan['request_after'].count('The camera follows'), 1)
        self.assertTrue(plan['request_after'].endswith('My extra detail. [[regia:c1]]'))
        self.assertEqual(self.apply(preview, data, plan)[0].status_code, 200)

    def test_camera_flag_requires_media_base_and_available_camera_description(self):
        from app.stage_import import StagePlanCommand
        self.assertNotIn('base_include_camera', StagePlanCommand(**self.data()).model_dump(mode='json'))
        preview = self.preview().json(); data = self.data(); before = self.state()
        for change in [dict(prepare_request=False), dict(mode='description')]:
            invalid = dict(data, base_include_camera=True, **change)
            response = self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/plan', json=invalid)
            self.assertEqual(response.status_code, 422)
        self.assertEqual(self.state(), before)
        self.manifest['extensions']['stage.scene_description']['figure_ids'] = ['anna']
        self.update_description(includes_camera=False, parts=[p for p in self.description['parts'] if p['section'] != 'camera'])
        preview = self.preview().json(); data['base_include_camera'] = True
        response = self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/request-source', json=data)
        self.assertEqual(response.status_code, 422)
        self.assertIn('non contiene istruzioni camera', response.text)
