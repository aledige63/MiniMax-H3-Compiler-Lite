"""Coverage is source-specific, complete, conservative and independent of LLM prose."""
import copy
import json
import unittest
from unittest.mock import patch
from hashlib import sha256
from uuid import uuid4

import test_stage_description as descriptions
import test_stage_import as imports
from app.domain import CompileInput
from app.stage_guides import compact_stage_guide, request_timeline_source, stage_request_base, stage_source
from app.stage_semantic import CONVENTIONS, retained_guide, protected_facts
from app.store import digest
from test_picture_registry import catalogue_input


class StageSemanticTests(unittest.TestCase):
    setUp = imports.StageImportTests.setUp
    tearDown = imports.StageImportTests.tearDown
    view = imports.StageImportTests.view
    command = imports.StageImportTests.command
    plan = imports.StageImportTests.plan
    apply = imports.StageImportTests.apply
    state = imports.StageImportTests.state

    @classmethod
    def setUpClass(cls):
        descriptions.StageDescriptionTests.setUpClass()
        cls.template = copy.deepcopy(descriptions.StageDescriptionTests.template)
        cls.files = copy.deepcopy(descriptions.StageDescriptionTests.files)
        cls.description = dict(format='stage-scene-description', schema_version=1, language='English', duration_s=5,
                               includes_camera=True, completeness='complete', limitations=[], parts=[
            dict(kind='text', section='composition', text='A 5-second continuous shot in horizontal 16:9 framing, with no cuts.\n'),
            dict(kind='text', section='action', text='From 1.0s to 2.0s, '),
            dict(kind='figure', section='action', figure_id='anna'),
            dict(kind='text', section='action', text=' turns about 90 degrees to their own left, at constant speed.\n'),
            dict(kind='text', section='camera', text='The camera remains stationary for the whole shot.')])
        cls.template['extensions']['stage.scene_description'].update(figure_ids=['anna'], scene_object_ids=[])
        cls.files['prompts/description.json'] = json.dumps(cls.description).encode()
        header = 'Use the reference video as a combined guide for camera movement and the movement of the mapped characters. Follow its timing, trajectory, changes of orientation and evolving framing.'
        cls.lines = [header + '\n', cls.description['parts'][0]['text'],
                     'From 1.0s to 2.0s, the character mapped to the red mannequin named "Anna" gradually turns approximately 90 degrees to its own left.\n',
                     'The camera remains stationary for the whole shot.\n', 'Preserve the café sign.']
        cls.files['prompts/video.txt'] = ''.join(cls.lines).encode()
        cls.template['assets'].append(dict(id='semantic-map', path='prompts/semantic_map.json', kind='json', mime_type='application/json'))
        cls.template['extensions']['stage.semantic_map'] = dict(version=1, asset_id='semantic-map')

    def semantic(self):
        facts = [dict(id=i, topic=topic, property=prop, value=value, figure_ids=figs, object_ids=[], time_scope='throughout')
                 for i, topic, prop, value, figs in [
                     ('header', 'unmodeled', 'unmodeled_content', 'guide_role', []),
                     ('duration', 'shot_format', 'duration_s', 5, []),
                     ('aspect', 'shot_format', 'aspect_ratio', '16:9', []),
                     ('cuts', 'shot_format', 'cuts', 'none', []),
                     ('turn', 'turn', 'turn', dict(angle_deg=90, direction='left'), ['anna']),
                     ('still', 'camera_move', 'motion', 'stationary', []),
                     ('note', 'unmodeled', 'unmodeled_content', 'café', [])]]
        facts[4].update(time_scope='interval', start_s=1, end_s=2, reference='own_body')
        sources = [dict(asset_id=i, path=p, sha256=sha256(self.blobs[p]).hexdigest()) for i, p in [('video-text','prompts/video.txt'), ('description','prompts/description.json')]]
        segments = []; start = 0
        for n, (line, ids) in enumerate(zip(self.blobs['prompts/video.txt'].decode().splitlines(keepends=True), [['header'], ['duration','aspect','cuts'], ['turn'], ['still'], ['note']])):
            end = start + len(line.encode())
            segments.append(dict(id=f'g{n}', asset_id='video-text', selector=dict(type='utf8_byte_range', start_byte=start, end_byte=end), fact_ids=ids)); start=end
        for n, (start,end,ids) in enumerate([(0,1,['duration','aspect','cuts']), (1,4,['turn']), (4,5,['still'])]):
            segments.append(dict(id=f'd{n}', asset_id='description', selector=dict(type='part_range', part_start=start, part_end=end), fact_ids=ids))
        return dict(format='stage-semantic-map', schema_version=1, conventions=copy.deepcopy(CONVENTIONS), sources=sources, facts=facts, segments=segments)

    def preview(self, mutate=None):
        semantic = self.semantic()
        if mutate: mutate(semantic)
        self.blobs['prompts/semantic_map.json'] = json.dumps(semantic, ensure_ascii=False).encode()
        return imports.StageImportTests.preview(self)

    def data(self):
        data = imports.StageImportTests.data(self)
        data.update(prepare_request=True, base_include_camera=True, placement='append')
        data['input']['request'] = ''
        return data

    def prepared(self, preview, data):
        r=self.client.post(f'/api/cuts/{self.cut}/stage/{preview["id"]}/request-source',json=data)
        self.assertEqual(r.status_code,200,r.text)
        data.update(base_request_text=r.json()['text'],base_source_hash=r.json()['source_hash'])
        return data

    def imported(self, mutate=None):
        preview=self.preview(mutate).json();self.assertEqual(preview['semantic_map_status'],'valid',preview)
        data=self.prepared(preview,self.data());p=self.plan(preview,data);self.assertFalse(p['blockers'],p)
        response,_=self.apply(preview,data,p);self.assertEqual(response.status_code,200,response.text)
        return response.json()['draft_input']

    def working(self, raw):
        check=copy.deepcopy(raw)
        check['pictures']=catalogue_input()['pictures']
        for unit in check['active_units']:
            unit.update(confirmed=True, sources=[dict(picture_id='face',attribute='identity')])
        for video in check['videos']:
            video.update(cut_usage='use',confirmed=True,linked_to_h3=True)
            video['guidance']['enabled']=True
        data=CompileInput.model_validate(check); ref=data.videos[0]
        return data,ref

    def test_exact_coverage_compacts_once_and_preserves_originals(self):
        raw=self.imported();before=copy.deepcopy(raw);data,ref=self.working(raw)
        text=compact_stage_guide(data,ref,'video')
        self.assertNotIn('continuous 5-second',text);self.assertNotIn('turns approximately',text)
        self.assertNotIn('camera remains stationary',text);self.assertIn('Preserve the café sign.',text)
        self.assertEqual(raw,before);self.assertEqual(ref.guidance.prompt_en.splitlines()[:5], ''.join(self.lines).splitlines())
        self.assertEqual(self.fake.calls,0)
        # Only the Video binding carries the source map, never unrelated Pictures.
        self.assertTrue(any('semantic_map' in b for b in raw['stage_imports'][-1]['references'].values()))
        self.assertFalse(any('semantic_map' in b for b in raw['stage_imports'][-1]['references'].values() if b['kind']=='image'))

    def test_invalid_optional_maps_warn_without_blocking_media(self):
        changes=[lambda m:m.update(schema_version=True),lambda m:m.update(sources=[]),
                 lambda m:m['sources'][0].update(sha256='0'*64),
                 lambda m:m['sources'][0].update(path='prompts/other.txt'),
                 lambda m:m['facts'].append(copy.deepcopy(m['facts'][0])),
                 lambda m:m['facts'][4].update(end_s=6),lambda m:m['facts'][4].update(figure_ids=['unknown']),
                 lambda m:m['segments'][1].update(fact_ids=[]),lambda m:m['segments'][1].update(fact_ids=['missing']),
                 lambda m:m['segments'][2]['selector'].update(start_byte=1),
                 lambda m:m['segments'][-1]['selector'].update(part_start=3),
                 lambda m:m['segments'].pop(),lambda m:m.update(facts=[{}]),
                 lambda m:m['conventions'].update(time='different units'),lambda m:m.update(segments=[None])]
        for change in changes:
            with self.subTest(change=changes.index(change)):
                before=self.state();preview=self.preview(change).json()
                self.assertEqual(preview['semantic_map_status'],'invalid');self.assertTrue(preview['semantic_map_error'])
                data=imports.StageImportTests.data(self);p=self.plan(preview,data)
                self.assertFalse(p['blockers']);self.assertTrue(any('semantica non disponibile' in w for w in p['warnings']))
                self.assertEqual(self.state(),before)
                self.client.delete(f'/api/cuts/{self.cut}/stage/{preview["id"]}')

    def test_unknown_semantics_and_unmodeled_never_authorize_removal(self):
        original=self.imported()
        for field,value in [('topic','future'),('property','future'),('reference','future'),('topic','unmodeled'),('property','unmodeled_content'),('value',{'future':True})]:
            with self.subTest(field=field,value=value):
                raw=copy.deepcopy(original);receipt=raw['stage_imports'][-1]
                proof=next(b['semantic_map'] for b in receipt['references'].values() if 'semantic_map' in b)
                semantic=json.loads(proof['map_source']);semantic['facts'][4][field]=value
                proof['map_source']=json.dumps(semantic,ensure_ascii=False)
                proof['map_sha256']=sha256(proof['map_source'].encode()).hexdigest()
                receipt['request_base']['semantic_map_sha256']=proof['map_sha256']
                proof['fingerprint']=digest({k:v for k,v in proof.items() if k!='fingerprint'})
                data,ref=self.working(raw)
                self.assertIn('turns approximately 90',compact_stage_guide(data,ref,'video'))

    def test_provenance_base_camera_mapping_and_manual_tail_gates(self):
        original=self.imported()
        for case in ['no_camera','missing_map','changed_map','description_hash','base_source','edited_request','edited_preview','mapping','source_edit','media','tail','whitespace']:
            raw=copy.deepcopy(original);receipt=raw['stage_imports'][-1];base=receipt['request_base']
            binding=next(b for b in receipt['references'].values() if b['kind']=='video')
            ref=raw['videos'][0]
            if case=='no_camera':base['include_camera']=False
            if case=='missing_map':binding.pop('semantic_map')
            if case=='changed_map':binding['semantic_map']['covered_fact_ids'].append('header')
            if case=='description_hash':base['source_asset_sha256']='0'*64
            if case=='base_source':base['source_text']+=' Extra.'
            if case=='edited_request':raw['request']+=' Manual addition.'
            if case=='edited_preview':base['inserted_text']+=' Manual addition.'
            if case=='mapping':ref['guidance']['mappings'].reverse()
            if case=='media':binding['semantic_media_id']=str(uuid4())
            if case=='source_edit':ref['guidance']['prompt_en']=ref['guidance']['prompt_en'].replace('café','hotel')
            if case=='tail':ref['guidance']['prompt_en']+='\nKeep this manual note.'
            if case=='whitespace':raw['request']=raw['request'].replace('\n','  ')
            data,reference=self.working(raw);source=stage_source(data,reference,'video')
            result=None
            if source and request_timeline_source(data,reference) is not None:
                result=retained_guide(source[0],source[2],stage_request_base(data,source),reference)
            self.assertEqual(result is not None,case in {'tail','whitespace'},case)
            if case=='tail':self.assertIn('Keep this manual note.',compact_stage_guide(data,reference,'video'))

    def test_missing_map_is_legacy_and_invalid_asset_checksum_is_fatal(self):
        self.blobs['prompts/semantic_map.json']=json.dumps(self.semantic()).encode()
        self.manifest['extensions'].pop('stage.semantic_map')
        preview=imports.StageImportTests.preview(self).json();self.assertEqual(preview['semantic_map_status'],'absent')
        self.manifest['extensions']['stage.semantic_map']=dict(version=99,asset_id='semantic-map')
        preview=imports.StageImportTests.preview(self).json();self.assertEqual(preview['semantic_map_status'],'invalid')
        import io
        from zipfile import ZipFile
        blob=imports.archive(self.manifest,self.blobs);out=io.BytesIO()
        with ZipFile(io.BytesIO(blob)) as src, ZipFile(out,'w') as dst:
            for name in src.namelist():dst.writestr(name,b'{}' if name=='prompts/semantic_map.json' else src.read(name))
        response=self.client.post(f'/api/cuts/{self.cut}/stage/preview',headers={'X-Cut-Revision':str(self.view()['revision'])},content=out.getvalue())
        self.assertEqual(response.status_code,422)

    def test_partial_coverage_never_removes_an_entire_segment(self):
        raw=self.imported();receipt=raw['stage_imports'][-1]
        proof=next(b['semantic_map'] for b in receipt['references'].values() if 'semantic_map' in b)
        proof['covered_fact_ids'].remove('cuts')
        proof['fingerprint']=digest({k:v for k,v in proof.items() if k!='fingerprint'})
        data,ref=self.working(raw);text=compact_stage_guide(data,ref,'video')
        self.assertIn('One continuous 5-second',text)
        self.assertNotIn('turns approximately',text)

    def test_equal_topics_do_not_merge_subjects_times_values_or_references(self):
        original=self.imported()
        for field,value in [('figure_ids',['marco']),('start_s',0),('value',dict(angle_deg=90,direction='right')),('reference','opening_view')]:
            with self.subTest(field=field):
                raw=copy.deepcopy(original);receipt=raw['stage_imports'][-1]
                proof=next(b['semantic_map'] for b in receipt['references'].values() if 'semantic_map' in b)
                semantic=json.loads(proof['map_source']);other=copy.deepcopy(semantic['facts'][4]);other.update(id='different_fact');other[field]=value
                semantic['facts'].append(other);semantic['segments'][2]['fact_ids']=['different_fact']
                proof['map_source']=json.dumps(semantic,ensure_ascii=False);proof['map_sha256']=sha256(proof['map_source'].encode()).hexdigest()
                receipt['request_base']['semantic_map_sha256']=proof['map_sha256']
                proof['fingerprint']=digest({k:v for k,v in proof.items() if k!='fingerprint'})
                data,ref=self.working(raw)
                self.assertIn('turns approximately 90',compact_stage_guide(data,ref,'video'))

    def test_human_pose_changed_during_import_does_not_supply_coverage(self):
        description=copy.deepcopy(self.description)
        pose='seated upright with their knees bent at a right angle, both feet on the floor and their arms lowered at their sides'
        description['parts'][1:4]=[dict(kind='figure',section='action',figure_id='anna'),
                                  dict(kind='text',section='action',text=' starts in this pose: '+pose+', sitting on the sofa'),
                                  dict(kind='text',section='action',text='.\n')]
        self.blobs['prompts/description.json']=json.dumps(description).encode()
        self.blobs['prompts/video.txt']=''.join(self.lines[:2]+[
            'The character of the red mannequin named "Anna" starts in this pose: '+pose.replace('their','its')+', sitting on the sofa.\n',
            *self.lines[3:]]).encode()
        # A human Subject invokes the existing natural-pose import transformation.
        data=self.view()['draft_input'];data['active_units'][0]['role']='character'
        self.client.put(f'/api/cuts/{self.cut}/draft',json=self.command(input=data))
        def mutate(m):
            m['facts'][4]=dict(id='turn',topic='posture',property='pose',value=dict(posture='seated',pose_en=pose),
                               figure_ids=['anna'],object_ids=[],time_scope='instant',time_s=0)
        raw=self.imported(mutate)
        proof=next(b['semantic_map'] for b in raw['stage_imports'][-1]['references'].values() if 'semantic_map' in b)
        self.assertNotIn('turn',proof['covered_fact_ids'])
        self.assertNotIn('knees bent',raw['request'])
        data,ref=self.working(raw);self.assertIn('starts seated upright',compact_stage_guide(data,ref,'video'))

    def test_blank_guide_line_and_utf8_boundaries_remain_whole(self):
        self.blobs['prompts/video.txt']=''.join(self.lines[:4]+['\n']).encode()
        raw=self.imported();data,ref=self.working(raw)
        self.assertNotIn('turns approximately',compact_stage_guide(data,ref,'video'))
        # The final segment covers the empty line and has a protected source fact.
        self.blobs['prompts/video.txt']=''.join(self.lines).encode()
        self.manifest['export_id']=str(uuid4())
        def split_character(m):m['segments'][4]['selector']['end_byte']=self.blobs['prompts/video.txt'].index('é'.encode())+1
        preview=self.preview(split_character).json()
        self.assertEqual(preview['semantic_map_status'],'invalid')

    def test_reimport_of_picture_keeps_video_snapshot_and_history(self):
        raw=self.imported();old=copy.deepcopy(raw['stage_imports'])
        preview=self.preview().json();data=imports.StageImportTests.data(self)
        data.update(guides=[dict(index=1,slot=1,name='Stage opening')],replace_previous=True,use_duration=False)
        plan=self.plan(preview,data);self.assertFalse(plan['blockers'],plan)
        response,_=self.apply(preview,data,plan);self.assertEqual(response.status_code,200,response.text)
        saved=response.json()['draft_input'];self.assertEqual(saved['stage_imports'][:-1],old)
        video=lambda r:next(b for b in r['references'].values() if b['kind']=='video')
        self.assertEqual(video(saved['stage_imports'][-1]),video(old[-1]))
        data,ref=self.working(saved)
        self.assertNotIn('turns approximately',compact_stage_guide(data,ref,'video'))

    def approximate(self, limitations):
        description=copy.deepcopy(self.description)
        description.update(completeness='approximate',limitations=limitations)
        self.blobs['prompts/description.json']=json.dumps(description).encode()

    def test_approximate_keeps_stage_warnings_and_removes_only_verified_segments(self):
        warnings=[dict(code='frame_change_depends_on_camera',section='action',blocking=False,figure_id='anna',text_en='Entry time depends on camera movement.'),
                  dict(code='camera_subject_relation_approximate',section='camera',blocking=False,figure_id='anna',text_en='Screen position is approximate.')]
        self.approximate(warnings)
        raw=self.imported();receipt=raw['stage_imports'][-1]
        self.assertEqual(receipt['description_warnings'],warnings)
        for binding in receipt['references'].values():self.assertEqual(binding['description_warnings'],warnings)
        proof=next(b['semantic_map'] for b in receipt['references'].values() if 'semantic_map' in b)
        self.assertEqual(proof['description_completeness'],'approximate')
        self.assertEqual(json.loads(proof['description_source'])['limitations'],warnings)
        data,ref=self.working(raw);text=compact_stage_guide(data,ref,'video')
        self.assertNotIn('turns approximately',text);self.assertNotIn('One continuous 5-second',text)
        self.assertIn('Preserve the café sign.',text)
        self.assertNotIn(warnings[0]['text_en'],text)
        preview=self.preview().json();self.assertEqual(preview['description_warnings'],warnings)
        media=imports.StageImportTests.data(self);media.update(replace_previous=True)
        plan=self.plan(preview,media)
        for warning in warnings:self.assertIn(warning['text_en'],plan['warnings'])

    def test_unknown_approximation_preserves_affected_subject_and_section(self):
        self.approximate([dict(code='future_motion_limit',section='action',blocking=False,figure_id='anna',text_en='The action is approximate.')])
        raw=self.imported();data,ref=self.working(raw);text=compact_stage_guide(data,ref,'video')
        self.assertIn('turns approximately',text)
        self.assertNotIn('One continuous 5-second',text);self.assertNotIn('camera remains stationary',text)
        proof=next(b['semantic_map'] for b in raw['stage_imports'][-1]['references'].values() if 'semantic_map' in b)
        self.assertIn('turn',proof['protected_fact_ids']);self.assertNotIn('turn',proof['covered_fact_ids'])

    def test_unknown_approximation_of_another_subject_does_not_cover_anna(self):
        self.approximate([dict(code='future_motion_limit',section='action',blocking=False,figure_id='marco',text_en='Marco movement is approximate.')])
        raw=self.imported();data,ref=self.working(raw)
        self.assertNotIn('turns approximately',compact_stage_guide(data,ref,'video'))

    def test_known_camera_limit_protects_relations_across_description_sections(self):
        description=copy.deepcopy(self.description)
        description['limitations']=[dict(code='camera_subject_relation_approximate',section='camera',blocking=False,figure_id='anna',text_en='Changing camera relation is approximate.')]
        semantic=self.semantic()
        # A fact stated in an action sentence still depends on the camera;
        # the limitation's declared section must not restrict its effect.
        semantic['facts'][4].update(topic='subject_path',property='depth_direction',value='toward_camera',reference='camera_at_interval_start')
        self.assertIn('turn',protected_facts(description,semantic,'description'))
        semantic['facts'][4]['reference']='opening_view'
        self.assertNotIn('turn',protected_facts(description,semantic,'description'))

    def test_frame_entry_approximation_protects_all_facts_of_its_sentence(self):
        description=copy.deepcopy(self.description)
        description['limitations']=[dict(code='frame_change_depends_on_camera',section='action',blocking=False,figure_id='anna',text_en='Entry time is approximate.')]
        semantic=self.semantic();semantic['facts'][4].update(topic='subject_path',property='frame_presence_change',value='enter')
        semantic['segments'][-2]['fact_ids'].append('aspect')
        self.assertEqual(protected_facts(description,semantic,'description'),{'turn','aspect'})

    def test_incomplete_description_with_resolved_blocker_does_not_enable_map(self):
        description=copy.deepcopy(self.description)
        description.update(completeness='incomplete',limitations=[dict(code='missing_motion',section='action',blocking=True,figure_id='anna',text_en='Missing action information.')])
        self.blobs['prompts/description.json']=json.dumps(description).encode()
        preview=self.preview().json();data=self.prepared(preview,self.data())
        data['resolutions']={'0':'<Subject 1> stops beside the sofa.'}
        plan=self.plan(preview,data);self.assertFalse(plan['blockers'],plan)
        response,_=self.apply(preview,data,plan);self.assertEqual(response.status_code,200,response.text)
        self.assertFalse(any('semantic_map' in b for b in response.json()['draft_input']['stage_imports'][-1]['references'].values()))

    def test_partial_reimport_retains_previous_video_approximation_snapshot(self):
        warning=dict(code='future_motion_limit',section='action',blocking=False,figure_id='anna',text_en='Keep original motion warning.')
        self.approximate([warning]);raw=self.imported();old=copy.deepcopy(raw['stage_imports'])
        self.manifest['export_id']=str(uuid4())
        self.blobs['prompts/description.json']=json.dumps(self.description).encode()
        preview=self.preview().json();data=imports.StageImportTests.data(self)
        data.update(guides=[dict(index=1,slot=1,name='Stage opening')],replace_previous=True,use_duration=False)
        plan=self.plan(preview,data);self.assertFalse(plan['blockers'],plan)
        response,_=self.apply(preview,data,plan);self.assertEqual(response.status_code,200,response.text)
        saved=response.json()['draft_input'];self.assertEqual(saved['stage_imports'][:-1],old)
        current=saved['stage_imports'][-1]
        video=next(b for b in current['references'].values() if b['kind']=='video')
        picture=next(b for b in current['references'].values() if b['asset_id']=='opening')
        self.assertEqual(video['description_warnings'],[warning]);self.assertNotIn('description_warnings',picture)

    def test_explicit_reimport_enables_approximate_map_without_rewriting_old_receipt(self):
        self.approximate([dict(code='camera_subject_relation_approximate',section='camera',blocking=False,figure_id='anna',text_en='Changing screen position is approximate.')])
        with patch('app.stage_import.make_binding',return_value=None):
            raw=self.imported()
        old=copy.deepcopy(raw['stage_imports']);self.assertFalse(any('semantic_map' in b for b in old[-1]['references'].values()))
        preview=self.preview().json();data=imports.StageImportTests.data(self)
        data.update(prepare_request=True,base_include_camera=True,placement='append',replace_previous=True,replace_base_request=True)
        self.prepared(preview,data);plan=self.plan(preview,data);self.assertFalse(plan['blockers'],plan)
        response,_=self.apply(preview,data,plan);self.assertEqual(response.status_code,200,response.text)
        saved=response.json()['draft_input'];self.assertEqual(saved['stage_imports'][:-1],old)
        self.assertEqual(saved['request'],raw['request'])
        data,ref=self.working(saved)
        self.assertNotIn('turns approximately',compact_stage_guide(data,ref,'video'))
