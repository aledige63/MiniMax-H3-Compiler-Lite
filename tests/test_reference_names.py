"""Project-wide labels: required on creation, unique per kind, UUIDs preserved."""
import copy
import json
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from uuid import uuid4

from app.contracts import AddItemCommand
from app.repository import Repository
from app.store import StoreError
import test_m2 as m2


class ReferenceNameTests(unittest.TestCase):
    setUp = m2.M2Tests.setUp
    tearDown = m2.M2Tests.tearDown
    create_cut = m2.M2Tests.create_cut

    def view(self, cut=None):
        return self.client.get(f'/api/cuts/{cut or self.cut}').json()

    def command(self, cut=None, **extra):
        return dict(command_id=str(uuid4()), expected_revision=self.view(cut)['revision'], **extra)

    def add(self, kind, name=None, cut=None):
        payload = self.command(cut, kind=kind)
        if name is not None:
            payload['name'] = name
        return self.client.post(f'/api/cuts/{cut or self.cut}/items', json=payload)

    def save(self, raw, cut=None):
        return self.client.put(f'/api/cuts/{cut or self.cut}/draft', json=self.command(cut, input=raw))

    def check(self, kind, name, project=None):
        project = project or self.view()['project_id']
        return self.client.get(f'/api/projects/{project}/library/name-check', params=dict(kind=kind, name=name))

    def snapshot(self):
        with closing(self.app.state.repository.connect()) as db:
            return {table: [tuple(row) for row in db.execute(f'SELECT * FROM {table} ORDER BY 1')]
                    for table in ['cuts', 'commands', 'versions', 'project_references', 'project_units', 'scene_subjects']}

    def test_creation_requires_an_explicit_nonblank_name_and_rolls_back_allocations(self):
        before = self.snapshot()
        for kind in ['picture', 'unit']:
            for name in [None, '', ' \t\n\u00a0\u3000']:
                with self.subTest(kind=kind, name=name):
                    response = self.add(kind, name)
                    self.assertEqual(response.status_code, 422, response.text)
                    self.assertEqual(response.json()['detail']['code'], 'reference_name_required')
                    self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.fake.calls, 0)

    def test_duplicate_creation_normalizes_case_unicode_and_spaces_but_keeps_saved_spelling(self):
        for kind in ['picture', 'unit']:
            response = self.add(kind, ' Fabiána   Intro ')
            self.assertEqual(response.status_code, 200, response.text)
            key = 'pictures' if kind == 'picture' else 'active_units'
            self.assertEqual(response.json()['draft_input'][key][-1]['name'], ' Fabiána   Intro ')
            before = self.snapshot()
            for name in ['fabiána intro', '  FABIA\u0301NA\u00a0INTRO ', 'ＦＡＢＩÁＮＡ INTRO']:
                response = self.add(kind, name)
                self.assertEqual(response.status_code, 422, response.text)
                self.assertEqual(response.json()['detail']['code'], 'reference_name_duplicate')
                self.assertIn(name, response.json()['detail']['message'])
                self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.fake.calls, 0)

    def test_picture_and_subject_namespaces_and_projects_are_distinct(self):
        self.assertEqual(self.add('picture', 'Arianna').status_code, 200)
        self.assertEqual(self.add('unit', 'Arianna').status_code, 200)
        other = self.client.post('/api/projects', json=dict(command_id=str(uuid4()), expected_revision=0, name='Other')).json()
        cut = other['scenes'][0]['cuts'][0]['id']
        for kind in ['picture', 'unit']:
            self.assertEqual(self.check(kind, 'Arianna', other['id']).status_code, 200)
            self.assertEqual(self.add(kind, 'Arianna', cut).status_code, 200)

    def test_check_is_readonly_and_duplicates_are_rejected_across_scenes(self):
        self.add('picture', 'Arianna'); self.add('unit', 'Arianna')
        second = self.create_cut(new_scene=True)
        before = self.snapshot()
        for kind in ['picture', 'unit']:
            self.assertEqual(self.check(kind, 'Arianna').status_code, 422)
            self.assertEqual(self.check(kind, 'New name').status_code, 200)
            self.assertEqual(self.check(kind, '  ').status_code, 422)
            self.assertEqual(self.add(kind, 'ARIANNA', second).status_code, 422)
        self.assertEqual(self.snapshot(), before)

    def test_invalid_renames_preserve_the_entire_saved_cut_and_library(self):
        for kind in ['picture', 'unit']:
            self.add(kind, 'First'); self.add(kind, 'Second')
        self.client.put(f'/api/cuts/{self.cut}/manual', json=self.command(text='Exact historical text.'))
        for key in ['pictures', 'active_units']:
            for name in ['', ' \u00a0 ', None, 12, 'first']:
                before = self.snapshot(); raw = copy.deepcopy(self.view()['draft_input'])
                raw[key][1]['name'] = name
                raw['request'] = 'This edit must remain local on failure.'
                response = self.save(raw)
                self.assertEqual(response.status_code, 422, response.text)
                self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.fake.calls, 0)

    def test_final_batch_allows_name_swaps_without_intermediate_collisions(self):
        self.add('picture', 'First'); self.add('picture', 'Second')
        raw = self.view()['draft_input']
        raw['pictures'][0]['name'], raw['pictures'][1]['name'] = 'Second', 'First'
        response = self.save(raw)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['draft_input'], raw)
        raw['pictures'][0]['name'] = 'FIRST'
        before = self.snapshot()
        self.assertEqual(self.save(raw).status_code, 422)
        self.assertEqual(self.snapshot(), before)

    def test_trashed_references_reserve_names_and_restore_keeps_identity(self):
        self.add('picture', 'Arianna'); self.add('unit', 'Arianna')
        project = self.view()['project_id']
        for kind, key in [('picture', 'pictures'), ('unit', 'units')]:
            library = self.client.get(f'/api/projects/{project}/library').json(); item = library[key][0]
            def trash(value):
                revision = self.client.get(f'/api/projects/{project}/library').json()['revision']
                return self.client.put(f"/api/projects/{project}/library/{kind}/{item['id']}/trash", json=dict(
                    command_id=str(uuid4()), expected_revision=revision, expected_reference_revision=item['revision'], trashed=value))
            self.assertEqual(trash(True).status_code, 200)
            self.assertEqual(self.add(kind, 'ARIANNA').status_code, 422)
            self.assertEqual(self.check(kind, 'arianna').status_code, 422)
            self.assertEqual(trash(False).status_code, 200)
            restored = self.client.get(f'/api/projects/{project}/library').json()[key][0]
            self.assertEqual(restored['id'], item['id'])

    def test_same_reference_can_be_reused_in_another_scene_without_duplicate_identity(self):
        self.add('picture', 'Arianna'); self.add('unit', 'Arianna')
        view = self.view(); picture = view['draft_input']['pictures'][0]
        raw = view['draft_input']; raw['active_units'][0]['sources'] = [dict(picture_id=picture['id'], attribute='identity')]
        self.assertEqual(self.save(raw).status_code, 200)
        identity = self.view()['unit_ids']['1']; other = self.create_cut(new_scene=True)
        response = self.client.post(f'/api/cuts/{other}/reuse', json=self.command(other,
            kind='unit', reference_id=identity, slots={picture['id']: 3}))
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['unit_ids']['1'], identity)
        self.assertEqual(response.json()['draft_input']['pictures'][0]['id'], picture['id'])

    def test_existing_duplicates_and_empty_names_are_not_rewritten_or_blocked_on_unrelated_edits(self):
        for kind in ['picture', 'unit']:
            for name in ['One', 'Two', 'Empty']:
                self.assertEqual(self.add(kind, name).status_code, 200)
        # Reconstruct a pre-feature archive only in this test's temporary DB.
        with self.app.state.repository.transaction() as db:
            state = self.app.state.repository._load(db, self.cut)
            for kind, key, table in [('picture', 'pictures', 'project_references'), ('unit', 'active_units', 'project_units')]:
                for item, name in zip(state['draft_input'][key], ['Arianna', 'Arianna', '']):
                    item['name'] = name
                    identity = item['id'] if kind == 'picture' else state['unit_bindings'][str(item['subject'])]
                    data = json.loads(db.execute(f'SELECT data FROM {table} WHERE id=?', (identity,)).fetchone()[0]); data['name'] = name
                    db.execute(f'UPDATE {table} SET data=? WHERE id=?', (json.dumps(data), identity))
            self.app.state.repository._write_cut(db, state)
        self.client.put(f'/api/cuts/{self.cut}/manual', json=self.command(text='Historical text kept exactly.'))
        before = self.view(); raw = copy.deepcopy(before['draft_input']); raw['request'] = 'New local request.'
        self.assertEqual(self.save(raw).status_code, 200)
        self.assertEqual(self.view()['versions'], before['versions'])
        for kind, key in [('picture', 'pictures'), ('unit', 'active_units')]:
            self.assertEqual(self.add(kind, 'Arianna').status_code, 422)
            raw = self.view()['draft_input']; raw[key][1]['name'] = 'Arianna alternate'; raw[key][2]['name'] = 'Named now'
            response = self.save(raw)
            self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.view()['versions'], before['versions'])
        self.assertEqual(self.fake.calls, 0)

    def test_concurrent_writers_cannot_create_duplicate_names_in_different_cuts(self):
        other = self.create_cut(new_scene=True)
        repo1 = Repository(self.temp.name); repo2 = Repository(self.temp.name)
        barrier = threading.Barrier(2)
        def add(repo, cut, name):
            command = AddItemCommand(command_id=uuid4(), expected_revision=0, kind='picture', name=name)
            barrier.wait(timeout=5)
            try:
                repo.add_item(cut, command)
                return 'created'
            except StoreError as exc:
                return exc.code
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(add, repo1, self.cut, 'Arianna')
            second = pool.submit(add, repo2, other, ' ARIANNA ')
            self.assertCountEqual([first.result(), second.result()], ['created', 'reference_name_duplicate'])
        library = self.client.get(f"/api/projects/{self.view()['project_id']}/library").json()
        self.assertEqual(len(library['pictures']), 1)

    def test_named_creation_is_idempotent_and_other_item_types_need_no_name(self):
        payload = self.command(kind='picture', name='Arianna')
        first = self.client.post(f'/api/cuts/{self.cut}/items', json=payload)
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(self.client.post(f'/api/cuts/{self.cut}/items', json=payload).json(), first.json())
        for kind in ['dialogue', 'audio', 'video']:
            response = self.add(kind)
            self.assertEqual(response.status_code, 200, response.text)


if __name__ == '__main__':
    unittest.main()
