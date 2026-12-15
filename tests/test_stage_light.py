import copy
import json
import math
import unittest
from uuid import uuid4

import test_stage_description as descriptions
import test_stage_import as imports
from test_stage_groups import structure, group_object
from test_picture_registry import catalogue_input
from test_m5 import plan
from app.compiler import render
from app.domain import CompileInput
from app.interpreter import model_context, input_hash
from app.stage_package import inspect_light, LIGHT_CONVENTION


def light(source='manual', azimuth=120, elevation=40):
    az, el = math.radians(azimuth), math.radians(elevation)
    result = dict(version=1, azimuth_deg=azimuth, elevation_deg=elevation,
                  direction_to_light_world=[round(v, 6) for v in
                      [math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]],
                  source=source, convention=copy.deepcopy(LIGHT_CONVENTION))
    if source == 'photo_shadow':
        result['photo_shadow'] = dict(points_uv=dict(object_base=[0.42, 0.78], object_top=[0.42, 0.46], shadow_tip=[0.63, 0.83]),
                                      uv_origin='top_left', uv_range='0..1 of the photo width and height')
    return result


class StageLightImportTests(unittest.TestCase):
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
        cls.template['extensions']['stage.light'] = light()

    def test_manual_light_is_preserved_in_media_import_and_explicit_reimport(self):
        preview = self.preview().json(); before = self.state()
        response, _ = self.apply(preview, self.data())
        self.assertEqual(response.status_code, 200, response.text)
        saved = self.view()['draft_input']
        self.assertEqual(saved['stage_imports'][-1]['light'], light())
        self.assertEqual(self.state()['versions'], before['versions'])
        preview = self.preview().json(); data = self.data(); data['replace_previous'] = True
        response, _ = self.apply(preview, data)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.view()['draft_input']['stage_imports'][-1]['light'], light())
        self.assertEqual(len(self.view()['draft_input']['videos']), 1)

    def test_shadow_description_import_preserves_points_with_optional_photo_id(self):
        self.manifest['extensions']['stage.light'] = light('photo_shadow', 250, 35)
        self.manifest['extensions']['stage.light']['photo_id'] = 'synthetic-photo-id'
        preview = self.preview().json(); data = descriptions.StageDescriptionTests.data(self)
        data.update(include_camera=False, mappings={'anna': 1})
        response, _ = self.apply(preview, data)
        self.assertEqual(response.status_code, 200, response.text)
        saved = self.view()['draft_input']
        self.assertEqual(saved['stage_imports'][-1]['light'], self.manifest['extensions']['stage.light'])
        self.assertFalse(saved['pictures']); self.assertFalse(saved.get('videos', []))
        self.assertNotIn('photo_shadow', saved['request']); self.assertNotIn('250', saved['request'])

    def test_shadow_to_manual_reimport_does_not_inherit_stale_photo_attribution(self):
        self.manifest['extensions']['stage.light'] = light('photo_shadow', 250, 35)
        preview = self.preview().json(); response, _ = self.apply(preview, self.data())
        self.assertEqual(response.status_code, 200, response.text)
        old = copy.deepcopy(self.view()['draft_input']['stage_imports'][-1])
        self.manifest['export_id'] = str(uuid4()); self.manifest['extensions']['stage.light'] = light()
        preview = self.preview().json(); data = self.data(); data['replace_previous'] = True
        response, _ = self.apply(preview, data)
        self.assertEqual(response.status_code, 200, response.text)
        receipts = self.view()['draft_input']['stage_imports']
        self.assertEqual(receipts[0], old)
        self.assertEqual(receipts[-1]['light']['source'], 'manual')
        self.assertNotIn('photo_shadow', receipts[-1]['light'])

    def test_absent_light_omits_receipt_field_and_same_export_light_change_is_rejected(self):
        self.manifest['extensions'].pop('stage.light')
        preview = self.preview().json(); response, _ = self.apply(preview, self.data())
        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn('light', self.view()['draft_input']['stage_imports'][-1])
        before = self.state(); self.manifest['extensions']['stage.light'] = light()
        response = self.preview()
        self.assertEqual(response.status_code, 422); self.assertEqual(self.state(), before)

    def test_invalid_light_rejects_preview_without_changing_draft_media_or_history(self):
        mutations = [
            lambda l: l.update(version=2), lambda l: l.update(version=True),
            lambda l: l.update(source='viewport_default'), lambda l: l.update(azimuth_deg=360),
            lambda l: l.update(azimuth_deg=-1), lambda l: l.update(elevation_deg=91),
            lambda l: l.update(elevation_deg=-91), lambda l: l.update(azimuth_deg=True),
            lambda l: l.update(direction_to_light_world=[0, 0, 0]),
            lambda l: l.update(direction_to_light_world=[-v for v in l['direction_to_light_world']]),
            lambda l: l.update(direction_to_light_world=[0, 1]),
            lambda l: l['convention'].update(up_axis='+Z'),
            lambda l: l['convention'].update(vector='the direction the rays travel'),
            lambda l: l.update(photo_id='stale-photo-id'),
            lambda l: l.update(photo_shadow={}), lambda l: l.update(source='photo_shadow'),
            lambda l: l.update(direction_to_light_world=[float('nan'), 0, 1]),
        ]
        before = self.state()
        for mutate in mutations:
            manifest = copy.deepcopy(self.manifest); mutate(manifest['extensions']['stage.light'])
            with self.subTest(light=manifest['extensions']['stage.light']):
                response = self.preview(manifest)
                self.assertEqual(response.status_code, 422, response.text)
                self.assertEqual(self.state(), before)
        for point in [[1.1, 0], [True, 0], [0], 'bad']:
            manifest = copy.deepcopy(self.manifest)
            manifest['extensions']['stage.light'] = light('photo_shadow', 250, 35)
            manifest['extensions']['stage.light']['photo_shadow']['points_uv']['object_top'] = point
            self.assertEqual(self.preview(manifest).status_code, 422)
            self.assertEqual(self.state(), before)


class StageLightRenderingTests(unittest.TestCase):
    def test_metadata_does_not_change_context_prompt_or_source_values(self):
        raw = catalogue_input(); baseline = CompileInput.model_validate(raw)
        for value in [light(), light('photo_shadow', 250, 35)]:
            with self.subTest(source=value['source']):
                candidate = copy.deepcopy(raw)
                candidate['stage_imports'] = [dict(producer=dict(name='Stage'), references={}, light=value)]
                data = CompileInput.model_validate(candidate); before = data.model_dump(); key = input_hash(data)
                self.assertEqual(model_context(data), model_context(baseline))
                self.assertEqual(render(data, plan(), 'light').prompt, render(baseline, plan(), 'light').prompt)
                self.assertEqual(data.model_dump(), before); self.assertEqual(input_hash(data), key)
                self.assertEqual(CompileInput.model_validate(data.model_dump()).stage_imports[0]['light'], value)

    def test_axis_boundaries_and_synthetic_shadow_without_photo_id_are_valid(self):
        for azimuth, elevation in [(0, 0), (90, 0), (180, 0), (270, 0), (359.999999, 90), (0, -90)]:
            value = light(azimuth=azimuth, elevation=elevation)
            inspect_light(dict(extensions={'stage.light': value}))
        value = light('photo_shadow', 250, 35)
        self.assertNotIn('photo_id', value)
        inspect_light(dict(extensions={'stage.light': value}))
