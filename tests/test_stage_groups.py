import copy
import hashlib
import json
import unittest

import test_stage_description as descriptions
import test_stage_import as imports
from test_stage_compact import stage_input
from test_picture_registry import catalogue_input
from test_m5 import plan
from app.compiler import render
from app.direction import guide_text
from app.domain import CompileInput
from app.interpreter import model_context, input_hash
from app.stage_guides import IMAGE_HEADER, compact_stage_guide


def group_object():
    size = dict(length=2.0, width=0.8, height=0.82,
                reference='object_bounds_with_scale', measured_at_scene_time_s=0)
    return dict(id='sofa', name='sofa', role='scene_object', guide_shape='the gray blocks',
                object_type='group', guide_shape_number='plural', count=1, size_m=size,
                parts=[dict(id='seat-base', name='Base', shape='box', size_m=copy.deepcopy(size),
                            position_m=[0, 0.41, 0], rotation_xyzw=[0, 0, 0, 1])])


def structure():
    return dict(version=1, object_types=['group'], scene_time_s=0, nested_groups='not_supported',
                unnamed_groups='not_exported', size_rule='Oriented union in the largest part frame.',
                transform=dict(space='stage_world', units='m', up_axis='+Y', handedness='right',
                               position='center of the part bounds', rotation='quaternion x,y,z,w'))


class StageGroupImportTests(unittest.TestCase):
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
        descriptions.StageDescriptionTests.setUpClass.__func__(cls)
        cls.template['extensions']['stage.scene_objects'] = [group_object()]
        cls.template['extensions']['stage.object_structure'] = structure()

    def test_group_metadata_survives_apply_reopen_and_reimport_without_model_calls(self):
        preview = self.preview().json(); before = self.state(); data = self.data()
        data['input']['request'] = 'Keep the manual request.'
        planned = self.plan(preview, data)
        self.assertFalse(planned['blockers']); self.assertEqual(self.state(), before)
        response, _ = self.apply(preview, data, planned)
        self.assertEqual(response.status_code, 200, response.text)
        saved = self.view()['draft_input']; receipt = saved['stage_imports'][-1]
        self.assertEqual(receipt['object_structure'], structure())
        self.assertEqual(receipt['source_scene_objects'], [group_object()])
        self.assertEqual(saved['request'], 'Keep the manual request.')
        self.assertEqual(len(saved['active_units']), 2)
        self.assertEqual(self.state()['versions'], before['versions'])
        reimport = self.preview().json()
        self.assertEqual(reimport['scene_objects'], [group_object()])
        again = self.data(); again['replace_previous'] = True
        response, _ = self.apply(reimport, again)
        self.assertEqual(response.status_code, 200, response.text)
        reopened = self.view()['draft_input']
        self.assertEqual(reopened['stage_imports'][-1]['source_scene_objects'], [group_object()])
        self.assertEqual([r['id'] for r in reopened['pictures']], [r['id'] for r in saved['pictures']])
        self.assertEqual([r['id'] for r in reopened['videos']], [r['id'] for r in saved['videos']])
        context_source = catalogue_input(); context_source['stage_imports'] = saved['stage_imports']
        self.assertNotIn('source_scene_objects', json.dumps(model_context(CompileInput.model_validate(context_source))))

    def test_description_mode_preserves_group_identity_and_metadata_without_creating_media(self):
        preview = self.preview().json()
        data = descriptions.StageDescriptionTests.data(self)
        planned = self.plan(preview, data); self.assertFalse(planned['blockers'])
        response, _ = self.apply(preview, data, planned)
        self.assertEqual(response.status_code, 200, response.text)
        saved = self.view()['draft_input']
        self.assertIn('the sofa', saved['request'])
        self.assertEqual(saved['stage_imports'][-1]['source_scene_objects'][0]['parts'][0]['id'], 'seat-base')
        self.assertFalse(saved['pictures']); self.assertFalse(saved.get('videos', []))

    def test_invalid_group_identity_quantity_or_transform_rejects_preview_without_writes(self):
        mutations = [
            lambda m: m['extensions'].pop('stage.object_structure'),
            lambda m: m['extensions']['stage.object_structure'].update(version=2),
            lambda m: m['extensions']['stage.object_structure']['transform'].update(units='cm'),
            lambda m: m['extensions']['stage.scene_objects'][0].update(count=3),
            lambda m: m['extensions']['stage.scene_objects'][0].update(count=True),
            lambda m: m['extensions']['stage.scene_objects'][0].update(object_type='repeated_set'),
            lambda m: m['extensions']['stage.scene_objects'][0]['parts'][0].update(id='sofa'),
            lambda m: m['extensions']['stage.scene_objects'][0]['parts'][0].update(id='anna'),
            lambda m: m['extensions']['stage.scene_objects'][0]['parts'][0].update(rotation_xyzw=[0, 0, 0, 0]),
            lambda m: m['extensions']['stage.scene_objects'][0]['parts'][0].update(position_m=[0, True, 0]),
            lambda m: m['extensions']['stage.scene_objects'][0]['size_m'].update(height=-1),
            lambda m: m['extensions']['stage.scene_objects'][0]['parts'].append(copy.deepcopy(m['extensions']['stage.scene_objects'][0]['parts'][0])),
        ]
        before = self.state()
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                manifest = copy.deepcopy(self.manifest); mutate(manifest)
                response = self.preview(manifest)
                self.assertEqual(response.status_code, 422, response.text)
                self.assertEqual(self.state(), before)

    def test_legacy_import_omits_new_receipt_fields(self):
        self.manifest['extensions'].pop('stage.object_structure')
        self.manifest['extensions']['stage.scene_objects'] = [dict(id='sofa', name='sofa', guide_shape='the white box')]
        preview = self.preview().json()
        response, _ = self.apply(preview, self.data())
        self.assertEqual(response.status_code, 200, response.text)
        receipt = self.view()['draft_input']['stage_imports'][-1]
        self.assertNotIn('object_structure', receipt); self.assertNotIn('source_scene_objects', receipt)


class StageGroupRenderingTests(unittest.TestCase):
    def fixture(self, kind='picture', phase='opening', shape='gray blocks'):
        raw, ref, source = stage_input(kind)
        declaration = (f'The {shape} represent a sofa in the final scene (about 2.0 m long, 0.80 m wide and 0.82 m tall). '
                       f'Replace them with the intended sofa, consistent with the scene\'s visual style; do not reproduce the {shape}.')
        source = source.replace(next(line for line in source.splitlines() if 'represents a sofa' in line), declaration)
        label = 'the red mannequin named "A"'
        if kind == 'picture':
            source = source.replace(IMAGE_HEADER.format(phase='opening'), IMAGE_HEADER.format(phase=phase).replace(
                'the mapped characters.', f'the character mapped to {label}.'))
            source = source.replace('The red mannequin named "A" stand in for their assigned characters. Their identity',
                                    'The red mannequin named "A" stands in for its assigned character. Its identity')
            if phase == 'closing': ref['role'] = 'composition_previz'
        else:
            source = source.replace(source.splitlines()[0], 'Use the reference video as a combined guide for camera movement and '
                f'the character mapped to {label}. Follow its timing and evolving framing, and the character’s position and orientation.')
            source = source.replace('The red mannequin named "A" stand in for their assigned characters. Their identity',
                                    'The red mannequin named "A" represents its assigned character\'s position and orientation. Its identity')
        ref['guidance']['prompt_en'] = source
        ref['guidance']['scene_props'] = [dict(name='sofa', shape='the ' + shape, relation='additional')]
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(source.encode()).hexdigest()
        return raw, ref

    def test_single_figure_headers_and_group_declarations_keep_support_dimensions_and_source_hash(self):
        for kind, phase in [('picture', 'opening'), ('picture', 'closing'), ('video', 'opening')]:
            with self.subTest(kind=kind, phase=phase):
                raw, ref = self.fixture(kind, phase); before = copy.deepcopy(raw)
                data = CompileInput.model_validate(raw); key = input_hash(data)
                reference = data.videos[0] if kind == 'video' else data.pictures[-1]
                text = guide_text(reference, kind, data)
                self.assertNotIn('Use this image as a composition guide', text)
                self.assertNotIn('Use the reference video as a combined guide', text)
                self.assertNotIn('Replace them', text)
                self.assertIn('gray blocks mark a sofa', text)
                self.assertNotIn('gray blocks marks', text)
                self.assertIn('0.82 m tall', text); self.assertIn('sofa', text)
                if phase == 'closing': self.assertIn('At the closing frame', text)
                self.assertEqual(raw, before); self.assertEqual(input_hash(data), key)

    def test_group_existing_background_uses_one_sofa_and_preserves_manual_notes(self):
        raw, ref = self.fixture(shape='simple 3D blocks')
        raw['pictures'].append(dict(id='room', slot=7, name='Room', role='environment', description_en='A room with a sofa.', confirmed=True, linked_to_h3=True))
        ref['guidance']['scene_props'][0].update(relation='existing', source_picture_id='room')
        ref['guidance']['prompt_en'] += '\nKeep the left hand on the sofa arm.'
        data = CompileInput.model_validate(raw)
        text = guide_text(data.pictures[2], 'picture', data)
        self.assertIn('simple 3D blocks mark the existing sofa in <Picture 7>', text)
        self.assertNotIn('0.82 m tall', text)
        self.assertIn('Keep the left hand on the sofa arm.', text)
        output = render(data, plan('{{guide:picture_3}} <Subject 1> waits.'), 'group').prompt
        self.assertIn('existing sofa', output); self.assertNotIn('Replace them', output)

    def test_group_source_edit_or_missing_receipt_keeps_verbatim_behavior(self):
        for change in ['source', 'receipt']:
            raw, ref = self.fixture()
            if change == 'source': ref['guidance']['prompt_en'] = ref['guidance']['prompt_en'].replace('35mm', '50mm')
            else: raw.pop('stage_imports')
            data = CompileInput.model_validate(raw)
            self.assertIsNone(compact_stage_guide(data, data.pictures[-1], 'picture'))
            self.assertIn(ref['guidance']['prompt_en'], guide_text(data.pictures[-1], 'picture', data))
