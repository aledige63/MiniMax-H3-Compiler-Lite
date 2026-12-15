import copy
import json
import unittest
from uuid import uuid4

import test_stage_description as descriptions
import test_stage_import as imports
import test_stage_groups as groups
from app.domain import CompileInput
from app.direction import guide_text
from app.interpreter import model_context, input_hash


def warning():
    return dict(code='group_part_moves', section='composition', blocking=False, object_id='sofa',
                text_en='A piece of "sofa" moves during the shot: its size and description refer to the opening (time 0) only, not to its later positions.')


class StageMovingGroupImportTests(unittest.TestCase):
    setUp = imports.StageImportTests.setUp
    tearDown = imports.StageImportTests.tearDown
    view = imports.StageImportTests.view
    command = imports.StageImportTests.command
    preview = imports.StageImportTests.preview
    plan = imports.StageImportTests.plan
    apply = imports.StageImportTests.apply
    state = imports.StageImportTests.state
    data = imports.StageImportTests.data

    @classmethod
    def setUpClass(cls):
        groups.StageGroupImportTests.setUpClass.__func__(cls)
        cls.template['extensions']['stage.scene_objects'][0]['parts_move_during_shot'] = True
        cls.template['extensions']['stage.object_structure']['moving_parts'] = 'Group measures and transforms refer to time 0 only.'
        cls.description['limitations'] = [warning()]; cls.description['completeness'] = 'approximate'
        cls.files['prompts/description.json'] = json.dumps(cls.description).encode()

    def update_description(self, **kw):
        value = copy.deepcopy(self.description); value.update(kw)
        self.blobs['prompts/description.json'] = json.dumps(value).encode()

    def test_media_only_warns_and_preserves_group_warning_on_each_reference_and_reopen(self):
        before = self.state(); preview = self.preview().json()
        self.assertEqual(preview['group_warnings'][0]['source'], 'description')
        self.assertEqual(self.state(), before)
        data = self.data(); proposed = self.plan(preview, data)
        self.assertFalse(proposed['blockers']); self.assertEqual(proposed['warnings'].count(warning()['text_en']), 1)
        response, _ = self.apply(preview, data, proposed)
        self.assertEqual(response.status_code, 200, response.text)
        saved = self.view()['draft_input']; receipt = saved['stage_imports'][-1]
        self.assertEqual(receipt['group_warnings'], preview['group_warnings'])
        for binding in receipt['references'].values(): self.assertEqual(binding['group_warnings'], preview['group_warnings'])
        self.assertEqual(self.preview().json()['group_warnings'], receipt['group_warnings'])
        self.assertEqual(len(saved['active_units']), 2); self.assertEqual(self.state()['versions'], before['versions'])
        data = self.data(); data['replace_previous'] = True
        preview = self.preview().json(); response, _ = self.apply(preview, data)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.view()['draft_input']['stage_imports'][-1]['group_warnings'], receipt['group_warnings'])

    def test_description_mode_warns_once_and_preserves_limit_without_adding_it_to_request(self):
        preview = self.preview().json(); data = descriptions.StageDescriptionTests.data(self)
        proposed = self.plan(preview, data)
        self.assertFalse(proposed['blockers']); self.assertEqual(proposed['warnings'].count(warning()['text_en']), 1)
        self.assertEqual(proposed['completeness'], 'approximate')
        response, _ = self.apply(preview, data, proposed)
        self.assertEqual(response.status_code, 200, response.text)
        saved = self.view()['draft_input']
        self.assertNotIn(warning()['text_en'], saved['request'])
        self.assertEqual(saved['stage_imports'][-1]['group_warnings'][0]['object_id'], 'sofa')
        self.assertFalse(saved['pictures']); self.assertFalse(saved.get('videos', []))

    def test_manifest_flag_still_warns_when_optional_description_is_missing_or_invalid(self):
        for broken in ['missing', 'invalid', 'mismatched']:
            manifest = copy.deepcopy(self.manifest)
            if broken == 'missing': manifest['extensions'].pop('stage.scene_description')
            elif broken == 'invalid': self.update_description(limitations=[], completeness='complete')
            else: self.update_description(limitations=[warning() | dict(object_id='missing')])
            preview = self.preview(manifest).json()
            self.assertIsNone(preview['description'])
            self.assertEqual(preview['group_warnings'][0]['source'], 'manifest')
            proposed = self.plan(preview, self.data())
            self.assertFalse(proposed['blockers']); self.assertIn(warning()['text_en'], proposed['warnings'])
            self.client.delete(f'/api/cuts/{self.cut}/stage/{preview["id"]}')

    def test_bad_motion_flag_or_missing_rule_rejects_preview_without_writes(self):
        before = self.state()
        for value in ['true', 1, None]:
            manifest = copy.deepcopy(self.manifest)
            manifest['extensions']['stage.scene_objects'][0]['parts_move_during_shot'] = value
            self.assertEqual(self.preview(manifest).status_code, 422); self.assertEqual(self.state(), before)
        manifest = copy.deepcopy(self.manifest); manifest['extensions']['stage.object_structure'].pop('moving_parts')
        self.assertEqual(self.preview(manifest).status_code, 422); self.assertEqual(self.state(), before)

    def test_partial_static_reimport_does_not_change_warning_scope_of_unselected_old_guides(self):
        preview = self.preview().json(); response, _ = self.apply(preview, self.data())
        self.assertEqual(response.status_code, 200, response.text)
        first = copy.deepcopy(self.view()['draft_input']['stage_imports'][-1])
        self.manifest['export_id'] = str(uuid4())
        self.manifest['extensions']['stage.scene_objects'][0].pop('parts_move_during_shot')
        self.update_description(limitations=[], completeness='complete')
        preview = self.preview().json(); self.assertEqual(preview['group_warnings'], [])
        data = self.data(); data.update(replace_previous=True, guides=data['guides'][:1])
        response, _ = self.apply(preview, data)
        self.assertEqual(response.status_code, 200, response.text)
        saved = self.view()['draft_input']; current = saved['stage_imports'][-1]
        self.assertEqual(saved['stage_imports'][0], first)
        self.assertNotIn('group_warnings', current)
        for binding in current['references'].values():
            if binding['kind'] == 'video': self.assertNotIn('group_warnings', binding)
            else: self.assertEqual(binding['group_warnings'], first['group_warnings'])


class StageMovingGroupRenderingTests(unittest.TestCase):
    def test_authenticated_moving_group_dimensions_are_initial_only_without_new_action(self):
        for kind in ['picture', 'video']:
            raw, ref = groups.StageGroupRenderingTests.fixture(self, kind)
            binding = raw['stage_imports'][0]['references']['g']
            binding['group_warnings'] = [warning() | dict(name='sofa', source='description')]
            data = CompileInput.model_validate(raw); before = data.model_dump(); key = input_hash(data)
            reference = data.pictures[-1] if kind == 'picture' else data.videos[0]
            text = guide_text(reference, kind, data)
            self.assertIn('At the opening (time 0), the sofa measures about 2.0 m long', text)
            self.assertNotIn('A piece of', text); self.assertNotIn('moves during the shot', text)
            self.assertNotIn('group_warnings', json.dumps(model_context(data)))
            self.assertEqual(data.model_dump(), before); self.assertEqual(input_hash(data), key)

    def test_edited_source_or_unrelated_receipt_does_not_rewrite_dimensions(self):
        raw, ref = groups.StageGroupRenderingTests.fixture(self)
        raw['stage_imports'].append(dict(producer=dict(name='Stage'), references={}, group_warnings=[warning() | dict(name='sofa')]))
        data = CompileInput.model_validate(raw)
        self.assertNotIn('At the opening (time 0), the sofa measures', guide_text(data.pictures[-1], 'picture', data))
        raw['stage_imports'][0]['references']['g']['group_warnings'] = [warning() | dict(name='sofa')]
        ref['guidance']['prompt_en'] = ref['guidance']['prompt_en'].replace('35mm', '50mm')
        data = CompileInput.model_validate(raw); text = guide_text(data.pictures[-1], 'picture', data)
        self.assertIn(ref['guidance']['prompt_en'], text)
        self.assertNotIn('At the opening (time 0), the sofa measures', text)
