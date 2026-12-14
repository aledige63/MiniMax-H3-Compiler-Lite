"""Permanent library deletion: synthetic archives only, never real data."""
import json
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from app.contracts import PurgeSelection
from test_m6 import M6Base, image_bytes


class LibraryPurgeTests(M6Base):
    def library(self):
        return self.client.get(f'/api/projects/{self.view()["project_id"]}/library').json()

    def orphan_picture(self, media=None, project=None, proxy=None):
        project=project or self.view()['project_id'];id=str(uuid4())
        media=media or self.client.post('/api/media',content=image_bytes('red')).json()
        with self.repo.transaction() as db:
            db.execute('INSERT INTO project_references VALUES (?,?,?,1,?)',
                (id,project,json.dumps(dict(name='Unused '+id,role='object',description_en='An object.',confirmed=True)),media['id']))
            if proxy:db.execute('INSERT INTO reference_proxies VALUES (?,?)',(id,proxy['id']))
        return id,media

    def orphan_unit(self):
        response=self.client.post(f'/api/cuts/{self.cut}/items',json=self.cmd(kind='unit',name='Unused person'))
        self.assertEqual(response.status_code,200,response.text)
        n=response.json()['draft_input']['active_units'][-1]['subject'];id=response.json()['unit_ids'][str(n)]
        raw=self.view()['draft_input'];raw['active_units']=[];self.save(raw)
        return id,n

    def hide(self,kind,id,trashed=True):
        p=self.view()['project_id'];library=self.library();key='units' if kind=='unit' else 'pictures'
        item=next(i for i in library[key]+library['trashed_'+key] if i['id']==id)
        return self.client.put(f'/api/projects/{p}/library/{kind}/{id}/trash',json=dict(command_id=str(uuid4()),
            expected_revision=library['revision'],expected_reference_revision=item['revision'],trashed=trashed))

    def selection(self,kind,id,**extra):
        return dict(scope='library_'+kind,resource_id=id,project_id=self.view()['project_id'],**extra)

    def plan(self,kind,id):
        response=self.client.post('/api/trash/preview',json=self.selection(kind,id))
        self.assertEqual(response.status_code,200,response.text);return response.json()

    def test_unused_picture_proxy_and_files_are_deleted_only_after_confirmed_plan(self):
        proxy=self.client.post('/api/media',content=image_bytes('blue')).json()
        id,media=self.orphan_picture(proxy=proxy);self.assertEqual(self.hide('picture',id).status_code,200)
        before=self.view();plan=self.plan('picture',id)
        self.assertEqual(plan['blockers'],[]);self.assertEqual((plan['pictures'],plan['subjects'],plan['files_to_remove']),(1,0,2))
        self.assertEqual(self.view(),before)
        command=self.purge_command(plan)
        for invalid in [dict(confirmed=False),dict(confirmation='DELETE')]:
            self.assertEqual(self.client.post('/api/trash/purge',json=command|invalid).status_code,422)
        with closing(self.repo.connect()) as db:
            files=[Path(self.temp.name)/r[0] for r in db.execute('SELECT relative_path FROM media')]
        response=self.client.post('/api/trash/purge',json=command);self.assertEqual(response.status_code,200,response.text)
        self.assertTrue(all(not p.exists() for p in files))
        self.assertEqual(self.library()['trashed_pictures'],[]);self.assertEqual(self.view(),before)
        self.assertEqual(self.client.post('/api/trash/purge',json=command).json(),response.json())
        with closing(self.repo.connect()) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM reference_proxies').fetchone()[0],0)
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
        self.assertEqual(self.fake.calls,0)

    def test_orphan_subject_can_be_deleted_without_rewriting_draft_or_reusing_other_scene_numbers(self):
        id,n=self.orphan_unit();self.hide('unit',id);before=self.view()['draft_input']
        plan=self.plan('unit',id);self.assertEqual(plan['blockers'],[],plan)
        response=self.purge(plan);self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['subjects'],1);self.assertEqual(self.library()['trashed_units'],[])
        self.assertEqual(self.view()['draft_input'],before)
        with closing(self.repo.connect()) as db:
            self.assertIsNone(db.execute('SELECT 1 FROM scene_subjects WHERE unit_id=?',(id,)).fetchone())
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
        self.assertEqual(self.fake.calls,0)

    def test_live_picture_or_subject_is_blocked_and_preserves_cut_and_files(self):
        picture,media=self.picture();unit=self.client.post(f'/api/cuts/{self.cut}/items',json=self.cmd(kind='unit',name='Person')).json()
        uid=unit['unit_ids'][str(unit['draft_input']['active_units'][0]['subject'])]
        for kind,id in [('picture',picture),('unit',uid)]:
            self.hide(kind,id);before=self.view();plan=self.plan(kind,id)
            self.assertTrue(plan['blockers']);self.assertIn('Cut 1',str(plan['blockers']))
            self.assertEqual(self.purge(plan).status_code,409);self.assertEqual(self.view(),before)
        self.assertEqual(self.client.get('/api/media/'+media['id']).status_code,200)

    def test_subject_text_focus_and_version_mappings_protect_identity_after_removal(self):
        id,n=self.orphan_unit();self.hide('unit',id)
        for extra in [dict(request=f'<Subject {n}> attende.'),dict(camera_blocks=[dict(id='c1',camera=dict(
                focus=dict(mode='subject',target=dict(subject=n,detail='face'))))],request='[[regia:c1]] Attende.')]:
            raw=self.view()['draft_input'];raw.update(extra);self.save(raw)
            plan=self.plan('unit',id);self.assertTrue(plan['blockers']);self.assertEqual(self.purge(plan).status_code,409)
        raw=self.view()['draft_input'];raw.update(request='Una stanza vuota.',camera_blocks=[]);self.save(raw)
        version=self.manual()
        # A retained version-to-identity binding is protected even if old snapshot data lacks UUIDs.
        with self.repo.transaction() as db:db.execute('INSERT INTO version_subjects VALUES (?,?,?)',(version['id'],n,id))
        self.assertTrue(self.plan('unit',id)['blockers'])

    def test_picture_used_by_another_library_subject_cannot_be_deleted(self):
        id,_=self.orphan_picture();self.hide('picture',id)
        with self.repo.transaction() as db:
            db.execute('INSERT INTO project_units VALUES (?,?,?,?,1,1)',(str(uuid4()),self.view()['project_id'],1,
                json.dumps(dict(name='Owner',subject=1,role='character',sources=[dict(picture_id=id,attribute='identity')]))))
        plan=self.plan('picture',id);self.assertIn('Owner',str(plan['blockers']));self.assertEqual(self.purge(plan).status_code,409)

    def test_manual_prompt_subject_numbers_and_other_scene_ids_remain_distinct(self):
        id,n=self.orphan_unit();self.hide('unit',id)
        version=self.manual()
        with self.repo.transaction() as db:
            value=json.loads(db.execute('SELECT data FROM versions WHERE id=?',(version['id'],)).fetchone()[0])
            value['text']+=f'\n<Subject {n}> remains at the table.'
            db.execute('UPDATE versions SET data=? WHERE id=?',(json.dumps(value),version['id']))
        self.assertTrue(self.plan('unit',id)['blockers'])
        # A known historical UUID takes precedence over a later scene-number reservation.
        other=str(uuid4())
        with self.repo.transaction() as db:
            db.execute('INSERT INTO project_units VALUES (?,?,?,?,1,1)',(other,self.view()['project_id'],2,
                json.dumps(dict(name='Different identity',subject=2,role='object',sources=[]))))
            db.execute('INSERT INTO version_subjects VALUES (?,?,?)',(version['id'],n,other))
        self.assertEqual(self.plan('unit',id)['blockers'],[])

    def test_shared_media_other_projects_and_history_are_retained(self):
        id,media=self.orphan_picture();self.hide('picture',id)
        other=self.client.post('/api/projects',json=dict(command_id=str(uuid4()),expected_revision=0,name='Other')).json()
        self.orphan_picture(media=media,project=other['id'])
        plan=self.plan('picture',id);self.assertEqual(plan['blockers'],[])
        self.assertEqual(plan['files_to_remove'],0);self.assertEqual(plan['media_retained'],1)
        self.assertEqual(self.purge(plan).status_code,200);self.assertEqual(self.client.get('/api/media/'+media['id']).status_code,200)

    def test_foreign_untrashed_or_stale_selections_never_delete(self):
        id,_=self.orphan_picture()
        self.assertEqual(self.client.post('/api/trash/preview',json=self.selection('picture',id)).status_code,409)
        self.hide('picture',id);plan=self.plan('picture',id)
        self.hide('picture',id,False);self.hide('picture',id)
        self.assertEqual(self.purge(plan).status_code,409)
        other=self.client.post('/api/projects',json=dict(command_id=str(uuid4()),expected_revision=0,name='Other')).json()
        response=self.client.post('/api/trash/preview',json=dict(scope='library_picture',project_id=other['id'],resource_id=id))
        self.assertEqual(response.status_code,404)
        self.assertEqual(self.client.post('/api/trash/preview',json=dict(scope='trash',project_id=other['id'])).status_code,422)
        self.assertEqual(len(self.library()['trashed_pictures']),1)
        self.assertNotIn('project_id',PurgeSelection().model_dump(mode='json'))

    def test_snapshot_without_input_and_ongoing_work_block_purge(self):
        id,_=self.orphan_picture();self.hide('picture',id)
        version=self.manual()
        with self.repo.transaction() as db:
            value=json.loads(db.execute('SELECT data FROM versions WHERE id=?',(version['id'],)).fetchone()[0]);value.pop('input_snapshot',None)
            db.execute('UPDATE versions SET data=? WHERE id=?',(json.dumps(value),version['id']))
        self.assertTrue(self.plan('picture',id)['blockers'])
        with self.repo.transaction() as db:db.execute('DELETE FROM versions WHERE id=?',(version['id'],))
        plan=self.plan('picture',id)
        # API queue guard is checked before invoking the repository transaction.
        with patch.object(self.app.state.worker.pending,'unfinished_tasks',1):
            self.assertEqual(self.purge(plan).status_code,409)

    def test_cleanup_failure_is_retryable_without_restoring_deleted_entry(self):
        id,_=self.orphan_picture();self.hide('picture',id);plan=self.plan('picture',id)
        with patch('app.archive.remove_managed_file',side_effect=OSError('synthetic file lock')):
            response=self.purge(plan)
        self.assertEqual(response.status_code,200,response.text);self.assertEqual(response.json()['pending_files'],1)
        self.assertEqual(self.library()['trashed_pictures'],[])
        response=self.client.post('/api/trash/cleanup',json=dict(command_id=str(uuid4()),expected_revision=0))
        self.assertEqual(response.status_code,200);self.assertEqual(response.json()['pending_files'],0)
