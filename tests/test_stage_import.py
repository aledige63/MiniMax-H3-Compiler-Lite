import copy
import io
import json
import tempfile
import unittest
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
from zipfile import ZipFile

import av
from PIL import Image
from fastapi.testclient import TestClient

from app.api import create_app
from app.domain import CompileInput
from app.domain import PictureReference, VideoReference
from app.stage_import import content
from app.interpreter import model_context
from app.store import StoreError
from test_api import FakeOllama
from test_picture_registry import catalogue_input
from test_m5 import plan as narrative_plan
from app.compiler import render
from pydantic import ValidationError


def package_fixture():
    image = Image.new('RGB', (160, 90), '#aaccee')
    png = io.BytesIO(); image.save(png, 'PNG')
    output = io.BytesIO()
    with av.open(output, 'w', format='mp4') as container:
        stream = container.add_stream('libx264', rate=24)
        stream.width, stream.height, stream.pix_fmt = 160, 90, 'yuv420p'
        stream.options = {'preset': 'ultrafast'}
        for _ in range(120):
            for packet in stream.encode(av.VideoFrame.from_image(image)): container.mux(packet)
        for packet in stream.encode(): container.mux(packet)
    files = {'media/guide.mp4': output.getvalue(), 'media/opening.png': png.getvalue(), 'media/closing.png': png.getvalue()}
    assets = []
    figures = [dict(id=identity, name=name, guide_label=f'the {color} mannequin named "{name}"', mapping_required=True,
                    initial_state=dict(time_s=0, presence='in_frame', pose=dict(description_en=pose)),
                    final_state=dict(time_s=5, presence='in_frame', pose=dict(description_en=pose)))
               for identity, name, color, pose in [('anna', 'Anna', 'red', 'seated upright'), ('marco', 'Marco', 'blue', 'standing upright')]]
    guides = []
    for identity, kind, role, phase in [('video', 'video', 'camera_and_subject_motion', None), ('opening', 'image', 'initial_composition', 'opening'), ('closing', 'image', 'composition_previz', 'closing')]:
        path = 'media/guide.mp4' if kind == 'video' else f'media/{identity}.png'
        assets.append(dict(id=identity, path=path, kind=kind, mime_type='video/mp4' if kind == 'video' else 'image/png',
                           width=160, height=90, aspect_ratio='16:9', description_en='Two proxy figures in a Stage guide.'))
        text_id = identity + '-text'; text_path = f'prompts/{identity}.txt'
        text = f'Use the reference {kind} as the declared {phase or "full shot"} guide. The white box represents a sofa. '
        text += ' '.join(f'{f["guide_label"]}: {f["initial_state"]["pose"]["description_en"]}.' for f in figures)
        if kind == 'video': text += '\nOpening: both mapped figures are in frame.\nThe camera remains stationary for the whole shot.'
        files[text_path] = text.encode()
        assets.append(dict(id=text_id, path=text_path, kind='text', mime_type='text/plain; charset=utf-8'))
        guide = dict(asset_id=identity, role=role, prompt_asset_id=text_id, figure_ids=['anna', 'marco'])
        if phase:
            guide.update(reference_phase=phase, scene_time_s=0 if phase == 'opening' else 5,
                         source_time_s=0 if phase == 'opening' else 119 / 24, source_frame_index=0 if phase == 'opening' else 119)
        else: guide['clip_scope'] = 'full_action'
        guides.append(guide)
    manifest = dict(format='stage-compiler-package', schema_version=1, export_id=str(uuid4()), created_at='2026-12-11T12:00:00Z',
                    producer=dict(name='Stage', version='0.10.50'), origin=dict(project_id=str(uuid4()), project_name='Synthetic Stage', shot_id='main', shot_name='Synthetic shot'),
                    timeline=dict(duration_s=5, scene_duration_s=5, fps=dict(numerator=24, denominator=1), frame_count=120, sampling='endpoint_inclusive'),
                    camera=dict(motion_intent='static', handheld_enabled=False), assets=assets, guides=guides, figures=figures,
                    extensions={'stage.scene_objects': [dict(id='sofa', name='sofa', guide_shape='the white box')]})
    return manifest, files


def archive(manifest, files, extra=None):
    manifest = copy.deepcopy(manifest)
    for asset in manifest['assets']:
        blob = files[asset['path']]
        asset.update(bytes=len(blob), sha256=sha256(blob).hexdigest())
    output = io.BytesIO()
    with ZipFile(output, 'w') as z:
        z.writestr('manifest.json', json.dumps(manifest))
        for name, blob in files.items(): z.writestr(name, blob)
        for name, blob in (extra or {}).items(): z.writestr(name, blob)
    return output.getvalue()


class StageImportTests(unittest.TestCase):
    def test_adapted_environment_round_trips_through_preview_apply_and_reopen(self):
        response=self.client.post(f'/api/cuts/{self.cut}/items',json=self.command(kind='picture',name='Room'))
        self.assertEqual(response.status_code,200)
        preview=self.preview().json();data=self.data();background=data['input']['pictures'][0]
        background['role']='environment';background['description_en']='A room with a sofa.'
        data['scene_objects']={'sofa':dict(relation='existing',source_picture_id=background['id'],environment_layout='adapt_to_stage')}
        data['guides'][1]['slot']=2;data['guides'][2]['slot']=3
        plan=self.plan(preview,data);self.assertEqual(plan['blockers'],[])
        self.assertEqual(self.apply(preview,data,plan)[0].status_code,200)
        saved=self.view()['draft_input']
        for ref in [*saved['pictures'],*saved['videos']]:
            if ref.get('guidance',{}).get('scene_props'):
                self.assertEqual(ref['guidance']['scene_props'][0]['environment_layout'],'adapt_to_stage')
        self.assertEqual(self.fake.calls,0)

    def test_existing_prop_can_select_a_background_picture_without_a_new_subject(self):
        response=self.client.post(f'/api/cuts/{self.cut}/items',json=self.command(kind='picture',name='Room'))
        self.assertEqual(response.status_code,200)
        preview=self.preview().json();data=self.data();background=data['input']['pictures'][0]
        background['role']='environment';background['description_en']='A room with a sofa.'
        data['scene_objects']={'sofa':dict(relation='existing',source_picture_id=background['id'])}
        data['guides'][1]['slot']=2;data['guides'][2]['slot']=3
        plan=self.plan(preview,data);self.assertEqual(plan['blockers'],[])
        self.assertEqual(len(plan['changes'][0]['reference']['guidance']['scene_props']),1)
        prop=plan['changes'][0]['reference']['guidance']['scene_props'][0]
        self.assertEqual(prop['source_picture_id'],background['id']);self.assertEqual(prop['relation'],'existing')
        self.assertEqual(self.apply(preview,data,plan)[0].status_code,200)
        self.assertEqual(len(self.view()['draft_input']['active_units']),2)

    @classmethod
    def setUpClass(cls): cls.template, cls.files = package_fixture()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.fake = FakeOllama()
        self.app = create_app(self.temp.name, self.fake)
        self.client = TestClient(self.app, base_url='http://127.0.0.1:8767'); self.client.__enter__()
        self.cut = self.client.get('/api/workspace').json()['id']
        for name in ['Character A', 'Character B']:
            self.client.post(f'/api/cuts/{self.cut}/items', json=self.command(kind='unit', name=name))
        self.manifest = copy.deepcopy(self.template); self.blobs = copy.deepcopy(self.files)

    def tearDown(self):
        self.assertEqual(self.fake.calls, 0)
        self.client.__exit__(None, None, None); self.temp.cleanup()

    def view(self): return self.client.get(f'/api/cuts/{self.cut}').json()
    def command(self, **kw): return dict(command_id=str(uuid4()), expected_revision=self.view()['revision'], **kw)
    def preview(self, manifest=None, files=None, extra=None):
        return self.client.post(f'/api/cuts/{self.cut}/stage/preview', headers={'X-Cut-Revision': str(self.view()['revision'])},
                                content=archive(manifest or self.manifest, files or self.blobs, extra))
    def data(self, **kw):
        return dict(expected_revision=self.view()['revision'], input=copy.deepcopy(self.view()['draft_input']),
                    mappings={'anna': 1, 'marco': 2}, guides=[dict(index=0, slot=1, name='Stage Video'), dict(index=1, slot=1, name='Stage opening'), dict(index=2, slot=2, name='Stage closing')],
                    scene_objects={'sofa': dict(relation='additional')}, use_duration=True, **kw)
    def plan(self, preview, data):
        response = self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/plan', json=data)
        self.assertEqual(response.status_code, 200, response.text); return response.json()
    def apply(self, preview, data, plan=None, **kw):
        plan = plan or self.plan(preview, data)
        body = dict(**data, command_id=str(uuid4()), plan_hash=plan['plan_hash'], confirmed=True); body.update(kw)
        return self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/apply', json=body), body
    def state(self):
        with closing(self.app.state.repository.connect()) as db:
            return {name: [tuple(r) for r in db.execute('SELECT * FROM '+name+' ORDER BY rowid')] for name in ['cuts','media','video_media','project_references','commands','versions']}

    def test_preview_plan_cancel_are_read_only_and_scope_private_media(self):
        before = self.state(); preview = self.preview().json()
        self.assertEqual(self.state(), before)
        self.assertEqual(self.client.get(f'/api/cuts/{self.cut}/stage/{preview["id"]}/assets/opening').headers['content-type'], 'image/png')
        self.assertEqual(self.client.get(f'/api/cuts/{uuid4()}/stage/{preview["id"]}/assets/opening').status_code, 404)
        self.assertEqual(self.client.get(f'/api/cuts/{self.cut}/stage/{preview["id"]}/assets/opening-text').status_code, 404)
        plan = self.plan(preview, self.data()); self.assertFalse(plan['blockers'])
        self.assertEqual(self.state(), before)
        self.client.delete(f'/api/cuts/{self.cut}/stage/{preview["id"]}')
        self.assertEqual(self.state(), before)
        self.assertEqual(self.client.get(f'/api/cuts/{self.cut}/stage/{preview["id"]}/assets/opening').status_code, 404)

    def test_atomic_import_keeps_local_text_manual_and_camera_and_deduplicates_bytes(self):
        self.client.put(f'/api/cuts/{self.cut}/manual', json=self.command(text='  EXACT MANUAL\n'))
        history = copy.deepcopy(self.view()['versions'])
        preview = self.preview().json(); data = self.data()
        data['input'].update(request='Local request retained exactly. [[regia:c1]]', soundscape_text='User sound', camera=dict(movement='static'))
        plan = self.plan(preview, data); self.assertTrue(plan['warnings'])
        response, body = self.apply(preview, data, plan); self.assertEqual(response.status_code, 200, response.text)
        view = response.json(); raw = view['draft_input']
        self.assertEqual(raw['request'], data['input']['request']); self.assertEqual(raw['camera'], data['input']['camera'])
        self.assertEqual(raw['soundscape_text'], 'User sound'); self.assertEqual(view['versions'], history)
        self.assertEqual(raw['active_units'], data['input']['active_units']); self.assertEqual(raw['declared_duration_s'], 5)
        self.assertEqual(len(raw['pictures']), 2); self.assertEqual(len(raw['videos']), 1)
        self.assertNotEqual(raw['pictures'][0]['id'], raw['pictures'][1]['id'])
        self.assertEqual(len(self.state()['media']), 1)
        for ref in raw['pictures'] + raw['videos']:
            self.assertFalse(ref['linked_to_h3']); self.assertFalse(ref['confirmed']); self.assertFalse(ref['guidance']['enabled'])
            source = next(c['source_prompt'] for c in plan['changes'] if c['reference']['id'] == ref['id'])
            self.assertEqual(ref['guidance']['prompt_en'].count(source), 1)
        self.assertEqual(raw['stage_imports'][0]['mappings']['anna']['subject'], 1)
        self.client.delete(f'/api/cuts/{self.cut}/stage/{preview["id"]}')
        before = self.state()
        retry = self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/apply', json=body)
        self.assertEqual(retry.status_code, 200); self.assertEqual(self.state(), before)

    def test_mappings_are_explicit_one_to_one_and_may_exceed_nine(self):
        preview = self.preview().json(); data = self.data()
        for mappings in [{}, {'anna': 1, 'marco': 1}, {'anna': 1, 'marco': 99}]:
            data['mappings'] = mappings; self.assertTrue(self.plan(preview, data)['blockers'])
        self.client.delete(f'/api/cuts/{self.cut}/stage/{preview["id"]}')
        for i in range(3, 13): self.client.post(f'/api/cuts/{self.cut}/items', json=self.command(kind='unit', name=f'Character {i}'))
        preview = self.preview().json(); data = self.data(); data['mappings'] = {'anna': 12, 'marco': 2}
        response, _ = self.apply(preview, data); self.assertEqual(response.status_code, 200, response.text)

    def test_environment_relation_is_required_and_existing_locator_enters_exact_preview(self):
        preview = self.preview().json(); data = self.data(); data['scene_objects'] = {}
        self.assertTrue(self.plan(preview, data)['blockers'])
        data['scene_objects'] = {'sofa': dict(relation='existing')}; self.assertTrue(self.plan(preview, data)['blockers'])
        data['scene_objects']['sofa']['locator_en'] = 'the sofa beside the window'
        plan = self.plan(preview, data); self.assertFalse(plan['blockers'])
        for change in plan['changes']:
            self.assertIn('the sofa beside the window', change['reference']['guidance']['prompt_en'])
            self.assertIn('do not add a duplicate', change['reference']['guidance']['prompt_en'])

    def test_reserved_slots_include_unsaved_removals_and_names_are_checked_in_plan(self):
        self.client.post(f'/api/cuts/{self.cut}/items', json=self.command(kind='picture', name='Stage opening'))
        preview = self.preview().json(); data = self.data(); data['input']['pictures'] = []
        plan = self.plan(preview, data)
        self.assertTrue(any('slot' in b for b in plan['blockers']))
        self.assertTrue(any('nome' in b for b in plan['blockers']))

    def test_revision_and_plan_changes_reject_without_writes(self):
        preview = self.preview().json(); data = self.data(); plan = self.plan(preview, data)
        altered = copy.deepcopy(data); altered['input']['request'] = 'Changed locally after review'
        before = self.state(); response, _ = self.apply(preview, altered, plan)
        self.assertEqual(response.status_code, 409); self.assertEqual(self.state(), before)
        self.client.put(f'/api/cuts/{self.cut}/draft', json=self.command(input=self.view()['draft_input']))
        before = self.state(); response, _ = self.apply(preview, data, plan)
        self.assertEqual(response.status_code, 409); self.assertEqual(self.state(), before)

    def test_same_export_is_noop_and_conflicting_export_is_rejected(self):
        preview = self.preview().json(); response, _ = self.apply(preview, self.data()); self.assertEqual(response.status_code, 200)
        before = self.state(); duplicate = self.preview().json(); self.assertTrue(duplicate['already_imported'])
        self.assertEqual(self.state(), before)
        stored = archive(self.manifest, self.blobs)
        compressed = io.BytesIO()
        from zipfile import ZIP_DEFLATED
        with ZipFile(io.BytesIO(stored)) as source, ZipFile(compressed, 'w', compression=ZIP_DEFLATED) as target:
            for name in source.namelist(): target.writestr(name, source.read(name))
        response = self.client.post(f'/api/cuts/{self.cut}/stage/preview', headers={'X-Cut-Revision': str(self.view()['revision'])}, content=compressed.getvalue())
        self.assertEqual(response.status_code, 200); self.assertTrue(response.json()['already_imported'])
        changed = copy.deepcopy(self.blobs); changed['prompts/video.txt'] += b' Different.'
        response = self.preview(files=changed); self.assertEqual(response.status_code, 422); self.assertEqual(self.state(), before)

    def test_same_export_can_restore_a_removed_video_after_explicit_review(self):
        preview=self.preview().json();response,_=self.apply(preview,self.data());self.assertEqual(response.status_code,200)
        raw=self.view()['draft_input'];pictures=copy.deepcopy(raw['pictures']);old_video=raw['videos'][0]
        raw['videos']=[];raw['request']='Keep my local request.'
        response=self.client.put(f'/api/cuts/{self.cut}/draft',json=self.command(input=raw));self.assertEqual(response.status_code,200,response.text)
        preview=self.preview().json();self.assertTrue(preview['already_imported'])
        data=self.data();data['guides']=data['guides'][:1];before=self.state()
        noop=self.plan(preview,data);self.assertTrue(noop['already_imported']);self.assertEqual(self.state(),before)
        self.assertEqual(self.apply(preview,data,noop)[0].status_code,409);self.assertEqual(self.state(),before)
        data['replace_previous']=True;plan=self.plan(preview,data)
        self.assertFalse(plan['blockers']);self.assertTrue(plan['changes'][0]['restoring'])
        self.assertEqual(plan['changes'][0]['reference']['slot'],old_video['slot'])
        response,body=self.apply(preview,data,plan);self.assertEqual(response.status_code,200,response.text)
        saved=response.json()['draft_input'];self.assertEqual(len(saved['videos']),1)
        self.assertEqual(saved['pictures'],pictures);self.assertEqual(saved['request'],'Keep my local request.')
        self.assertEqual(len(saved['stage_imports']),2)
        before=self.state();response,_=self.apply(preview,data,plan,**{'command_id':body['command_id']})
        self.assertEqual(response.status_code,200);self.assertEqual(self.state(),before)

    def test_same_export_manual_edits_still_require_the_second_confirmation(self):
        preview=self.preview().json();self.assertEqual(self.apply(preview,self.data())[0].status_code,200)
        raw=self.view()['draft_input'];raw['videos'][0]['guidance']['prompt_en']+=' Manual correction.'
        raw['videos'][0]['description_en']='Manually corrected description.'
        self.client.put(f'/api/cuts/{self.cut}/draft',json=self.command(input=raw))
        preview=self.preview().json();data=self.data();data.update(replace_previous=True,guides=data['guides'][:1])
        blocked=self.plan(preview,data);self.assertTrue(blocked['blockers']);before=self.state()
        self.assertEqual(self.apply(preview,data,blocked)[0].status_code,422);self.assertEqual(self.state(),before)
        data['replace_edited']=True;plan=self.plan(preview,data)
        self.assertFalse(plan['blockers']);self.assertTrue(plan['changes'][0]['manually_edited'])
        self.assertIn('Manual correction',plan['changes'][0]['previous']['guidance']['prompt_en'])
        response,_=self.apply(preview,data,plan);self.assertEqual(response.status_code,200,response.text)
        saved=response.json()['draft_input'];self.assertEqual(len(saved['videos']),1)
        self.assertNotIn('Manual correction',saved['videos'][0]['guidance']['prompt_en'])

    def test_same_export_partial_replacement_keeps_unselected_manual_guides(self):
        preview=self.preview().json();self.assertEqual(self.apply(preview,self.data())[0].status_code,200)
        raw=self.view()['draft_input'];raw['pictures'][0]['guidance']['prompt_en']+=' Keep this correction.'
        self.client.put(f'/api/cuts/{self.cut}/draft',json=self.command(input=raw))
        expected=copy.deepcopy(self.view()['draft_input']['pictures'])
        preview=self.preview().json();data=self.data();data.update(replace_previous=True,guides=data['guides'][:1])
        response,_=self.apply(preview,data);self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['draft_input']['pictures'],expected)

    def test_restoring_a_removed_picture_reviews_shared_library_edits(self):
        preview=self.preview().json();self.assertEqual(self.apply(preview,self.data())[0].status_code,200)
        raw=self.view()['draft_input'];identity=raw['pictures'][0]['id'];raw['pictures']=raw['pictures'][1:]
        response=self.client.put(f'/api/cuts/{self.cut}/draft',json=self.command(input=raw));self.assertEqual(response.status_code,200,response.text)
        with self.app.state.repository.transaction() as db:
            shared=json.loads(db.execute('SELECT data FROM project_references WHERE id=?',(identity,)).fetchone()[0])
            shared['description_en']='A library correction to review.'
            db.execute('UPDATE project_references SET data=?,revision=revision+1 WHERE id=?',(json.dumps(shared),identity))
        preview=self.preview().json();data=self.data();data.update(replace_previous=True,guides=[data['guides'][1]],use_duration=False)
        plan=self.plan(preview,data);self.assertTrue(plan['blockers'])
        self.assertEqual(plan['changes'][0]['previous']['description_en'],'A library correction to review.')
        data['replace_edited']=True;plan=self.plan(preview,data);self.assertFalse(plan['blockers'])
        response,_=self.apply(preview,data,plan);self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(len(response.json()['draft_input']['pictures']),2)

    def test_reimport_compares_manual_edits_and_reuses_reference_ids(self):
        first = self.preview().json(); response, _ = self.apply(first, self.data()); self.assertEqual(response.status_code, 200)
        raw = self.view()['draft_input']; picture_ids = [p['id'] for p in raw['pictures']]
        raw['pictures'][0]['guidance']['prompt_en'] += ' Manual edit.'
        self.client.put(f'/api/cuts/{self.cut}/draft', json=self.command(input=raw))
        self.manifest['export_id'] = str(uuid4()); self.blobs['prompts/video.txt'] += b' Revised guide.'
        preview = self.preview().json(); data = self.data()
        self.assertEqual(preview['suggested_mappings'], {'anna': 1, 'marco': 2})
        self.assertTrue(self.plan(preview, data)['blockers'])
        data['replace_previous'] = True; self.assertTrue(self.plan(preview, data)['blockers'])
        data['replace_edited'] = True
        response, _ = self.apply(preview, data); self.assertEqual(response.status_code, 200, response.text)
        raw = response.json()['draft_input']; self.assertEqual([p['id'] for p in raw['pictures']], picture_ids)
        self.assertEqual(len(raw['videos']), 1); self.assertEqual(len(raw['stage_imports']), 2)

    def test_failed_apply_rolls_back_cut_catalogue_and_new_media_files(self):
        preview = self.preview().json(); data = self.data(); plan = self.plan(preview, data); before = self.state()
        with patch.object(self.app.state.repository, '_sync_catalogue', side_effect=StoreError('fixture', 'Fail after registration', 422)):
            response, _ = self.apply(preview, data, plan)
        self.assertEqual(response.status_code, 422); self.assertEqual(self.state(), before)
        for folder in ['media', 'video']: self.assertFalse(list(Path(self.temp.name, folder).glob('*')))

    def test_image_only_last_frame_does_not_change_cut_duration_and_supports_no_text(self):
        self.manifest['guides'] = [self.manifest['guides'][2]]
        guide = self.manifest['guides'][0]; guide.pop('prompt_asset_id')
        for key in ['source_time_s', 'source_frame_index']: guide.pop(key)
        self.manifest.pop('timeline')
        self.manifest['assets'] = [a for a in self.manifest['assets'] if a['id'] == 'closing']
        self.blobs = {'media/closing.png': self.blobs['media/closing.png']}
        preview = self.preview().json(); data = self.data()
        data.update(guides=[dict(index=0, slot=1, name='Only last frame')], use_duration=False)
        data['input']['declared_duration_s'] = 9
        response, _ = self.apply(preview, data); self.assertEqual(response.status_code, 200, response.text)
        raw = response.json()['draft_input']; self.assertEqual(raw['declared_duration_s'], 9)
        self.assertEqual(raw['pictures'][0]['role'], 'composition_previz'); self.assertFalse(raw.get('videos'))
        self.assertIn('closing frame', raw['pictures'][0]['guidance']['prompt_en']); self.assertIsNone(raw['pictures'][0]['guidance']['at_s'])

    def test_bad_packages_and_media_mismatches_never_change_archive(self):
        before = self.state()
        for transform in [lambda m: m.update(schema_version=True), lambda m: m['timeline'].update(frame_count=121),
                          lambda m: m['assets'][0].update(mime_type='image/png'),
                          lambda m: m['figures'][1].update(guide_label=m['figures'][0]['guide_label']),
                          lambda m: m['guides'][1].update(source_frame_index=1),
                          lambda m: m['figures'][0]['initial_state'].update(time_s=2),
                          lambda m: m['figures'][0]['final_state'].update(time_s=4),
                          lambda m: m['guides'][1].update(figure_ids=[]),
                          lambda m: m['guides'][0].update(figure_ids=['missing']),
                          lambda m: m['guides'][0].update(prompt_asset_id='missing')]:
            with self.subTest(transform=transform):
                manifest = copy.deepcopy(self.manifest); transform(manifest)
                response = self.preview(manifest=manifest); self.assertEqual(response.status_code, 422, response.text)
                self.assertEqual(self.state(), before)
        for filename in ['../outside', '/absolute', 'media/../outside', 'media/opening.png.', 'media/CON.png']:
            with self.subTest(filename=filename): self.assertEqual(self.preview(extra={filename: b'bad'}).status_code, 422)
        bad = io.BytesIO(archive(self.manifest, self.blobs))
        with ZipFile(bad, 'a') as z:
            m = json.loads(z.read('manifest.json')); m['assets'][0]['sha256'] = '0' * 64
            z.writestr('MANIFEST.JSON', json.dumps(m))
        response = self.client.post(f'/api/cuts/{self.cut}/stage/preview', headers={'X-Cut-Revision': str(self.view()['revision'])}, content=bad.getvalue())
        self.assertEqual(response.status_code, 422); self.assertEqual(self.state(), before)

    def test_provenance_is_not_sent_to_model_and_cannot_be_forged_in_draft(self):
        raw = catalogue_input(); baseline = CompileInput.model_validate(raw)
        raw['stage_imports'] = [dict(export_id='metadata-only')]
        data = CompileInput.model_validate(raw)
        self.assertEqual(model_context(data), model_context(baseline))
        self.assertNotIn('stage_imports', baseline.model_dump())
        incoming = self.view()['draft_input']; incoming['stage_imports'] = raw['stage_imports']
        response = self.client.put(f'/api/cuts/{self.cut}/draft', json=self.command(input=incoming))
        self.assertEqual(response.status_code, 422)

    def test_confirmed_guides_compile_once_and_full_action_duration_cannot_drift(self):
        preview = self.preview().json(); response, _ = self.apply(preview, self.data())
        imported = response.json()['draft_input']
        raw = catalogue_input(); raw['declared_duration_s'] = 5
        second = copy.deepcopy(raw['active_units'][0]); second.update(subject=2, name='Marco'); raw['active_units'].append(second)
        for offset, picture in enumerate(imported['pictures'], 3):
            picture.update(slot=offset, confirmed=True, linked_to_h3=True); picture['guidance']['enabled'] = True
            raw['pictures'].append(picture)
        raw['videos'] = imported['videos']; raw['stage_imports'] = imported['stage_imports']
        raw['videos'][0].update(confirmed=True, linked_to_h3=True); raw['videos'][0]['guidance']['enabled'] = True
        data = CompileInput.model_validate(raw)
        text = render(data, narrative_plan('{{guide:video_1}} {{guide:picture_3}} {{guide:picture_4}}'), 'stage-test').prompt
        for reference in raw['videos'] + raw['pictures'][2:]: self.assertEqual(text.count(reference['guidance']['prompt_en']), 1)
        raw['declared_duration_s'] = 9
        with self.assertRaisesRegex(ValidationError, 'full_action'): CompileInput.model_validate(raw)

    def test_camera_only_package_never_demands_subject_or_scene_object_mapping(self):
        self.manifest['guides'] = [dict(asset_id='video', role='camera', clip_scope='full_action', prompt_asset_id='video-text', figure_ids=[])]
        self.blobs['prompts/video.txt'] = b'Use only the camera from the reference video. The camera remains stationary.'
        preview = self.preview().json(); data = self.data(); data.update(mappings={}, guides=[dict(index=0, slot=1, name='Camera only')], scene_objects={})
        response, _ = self.apply(preview, data); self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['draft_input']['videos'][0]['guidance']['mappings'], [])

    def test_first_and_last_anchors_have_no_intermediate_at_s(self):
        for guide in self.manifest['guides'][1:]:
            guide.update(role='frame_anchor', anchor='first' if guide['reference_phase'] == 'opening' else 'last', workflow='Explicit first and last image workflow')
        preview = self.preview().json(); response, _ = self.apply(preview, self.data()); self.assertEqual(response.status_code, 200, response.text)
        pictures = response.json()['draft_input']['pictures']
        self.assertEqual([p['guidance']['anchor'] for p in pictures], ['first', 'last'])
        self.assertTrue(all(p['guidance']['at_s'] is None and not p['guidance']['continuity_checked'] for p in pictures))

    def test_expired_preview_and_finalized_scene_cannot_apply(self):
        preview = self.preview().json(); data = self.data(); plan = self.plan(preview, data)
        with patch.object(self.app.state.stage_importer, 'clock', return_value=10**12):
            response, _ = self.apply(preview, data, plan); self.assertEqual(response.status_code, 404)
        preview = self.preview().json(); data = self.data(); plan = self.plan(preview, data)
        with self.app.state.repository.transaction() as db: db.execute('UPDATE scenes SET finalized=1')
        before = self.state(); response, _ = self.apply(preview, data, plan)
        self.assertEqual(response.status_code, 409); self.assertEqual(self.state(), before)

    def test_partial_reimport_retains_identity_for_unselected_guides(self):
        preview = self.preview().json(); response, _ = self.apply(preview, self.data())
        ids = [p['id'] for p in response.json()['draft_input']['pictures']]
        self.manifest['export_id'] = str(uuid4()); preview = self.preview().json(); data = self.data()
        data.update(replace_previous=True, guides=data['guides'][:1])
        response, _ = self.apply(preview, data); self.assertEqual(response.status_code, 200, response.text)
        self.manifest['export_id'] = str(uuid4()); preview = self.preview().json(); data = self.data(); data['replace_previous'] = True
        response, _ = self.apply(preview, data); self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual([p['id'] for p in response.json()['draft_input']['pictures']], ids)

    def test_default_dto_fields_and_javascript_numbers_are_not_manual_edits(self):
        preview = self.preview().json(); response, _ = self.apply(preview, self.data())
        raw = response.json()['draft_input']
        for model, references in [(PictureReference, raw['pictures']), (VideoReference, raw['videos'])]:
            for reference in references:
                projected = model.model_validate(reference).model_dump(mode='json')
                if 'duration_s' in projected: projected['duration_s'] = int(projected['duration_s'])
                self.assertEqual(content(reference), content(projected))
