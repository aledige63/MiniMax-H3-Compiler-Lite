import hashlib
import os
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.workspace_lock import workspace_lock
from scripts.backup_workspace import create, restore, verify


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.project = self.root / 'project'
        self.data = self.project / 'data'
        (self.data / 'media').mkdir(parents=True)
        self.media = self.data / 'media/original.bin'
        self.media.write_bytes(b'original media bytes')
        (self.data / 'access.json').write_text('{"fixture":"private settings"}')
        (self.project / 'models').mkdir()
        (self.project / 'models/weights.bin').write_bytes(b'local model fixture')
        self.db = sqlite3.connect(self.data / 'workspace.sqlite3')
        self.db.executescript('PRAGMA journal_mode=WAL; CREATE TABLE entries(id INTEGER PRIMARY KEY,value TEXT);'
                             'CREATE TABLE media(id TEXT PRIMARY KEY,relative_path TEXT,sha256 TEXT);')
        self.db.execute('INSERT INTO entries VALUES (?,?)', (1, 'saved in the WAL'))
        self.db.execute('INSERT INTO media VALUES (?,?,?)', ('media-id', 'media/original.bin', hashlib.sha256(self.media.read_bytes()).hexdigest()))
        self.db.commit()
        self.backup = self.root / 'backup'

    def tearDown(self):
        self.db.close()
        self.temporary.cleanup()

    def test_full_roundtrip_includes_wal_content_media_settings_and_local_weights(self):
        self.assertGreater((self.data / 'workspace.sqlite3-wal').stat().st_size, 0)
        report = create(self.project, self.backup)
        self.assertTrue(report['verified'])
        self.assertEqual(report['media_files_checked'], 1)
        self.assertFalse((self.backup / 'data/workspace.sqlite3-wal').exists())
        self.assertFalse((self.backup / 'data/service.lock').exists())
        if os.name != 'nt':
            self.assertEqual(self.backup.stat().st_mode & 0o777, 0o700)
            self.assertEqual((self.backup / 'data/access.json').stat().st_mode & 0o777, 0o600)
        destination = self.root / 'recovered'
        self.assertTrue(restore(self.backup, destination)['restored'])
        with closing(sqlite3.connect(destination / 'data/workspace.sqlite3')) as db:
            self.assertEqual(db.execute('SELECT value FROM entries').fetchone()[0], 'saved in the WAL')
        self.assertEqual((destination / 'data/media/original.bin').read_bytes(), self.media.read_bytes())
        self.assertEqual((destination / 'data/access.json').read_bytes(), (self.data / 'access.json').read_bytes())
        self.assertEqual((destination / 'models/weights.bin').read_bytes(), b'local model fixture')

    def test_running_server_or_active_jobs_prevent_copying(self):
        with workspace_lock(self.data):
            with self.assertRaisesRegex(ValueError, 'Ferma prima il servizio'):
                create(self.project, self.backup)
        self.assertFalse(self.backup.exists())
        self.db.executescript("CREATE TABLE jobs(data TEXT); INSERT INTO jobs VALUES ('{\"status\":\"running\"}');")
        with self.assertRaisesRegex(ValueError, 'Lavori attivi'):
            create(self.project, self.backup)
        self.assertFalse(self.backup.exists())

    def test_corruption_or_missing_files_block_restore_before_destination_is_created(self):
        create(self.project, self.backup)
        path = self.backup / 'data/media/original.bin'
        path.write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'Integrità'):
            restore(self.backup, self.root / 'recovered')
        self.assertFalse((self.root / 'recovered').exists())
        path.unlink()
        with self.assertRaisesRegex(ValueError, 'elenco dei file'):
            verify(self.backup)

    def test_existing_destinations_and_nested_sources_are_never_overwritten(self):
        with self.assertRaises(ValueError):create(self.project, self.data / 'nested')
        create(self.project, self.backup)
        existing = self.root / 'existing'
        existing.mkdir(); (existing / 'keep.txt').write_text('keep')
        with self.assertRaises(ValueError):restore(self.backup, existing)
        self.assertEqual((existing / 'keep.txt').read_text(), 'keep')
        with self.assertRaises(ValueError):create(self.project, self.backup)

    def test_symlink_source_is_rejected(self):
        try:
            (self.data / 'external-link').symlink_to(self.media)
        except OSError as error:
            if getattr(error, 'winerror', None) == 1314:
                self.skipTest('Windows account cannot create symbolic links')
            raise
        with self.assertRaisesRegex(ValueError, 'Link simbolico'):
            create(self.project, self.backup)

    def test_registered_missing_media_cannot_be_declared_a_verified_backup(self):
        self.media.unlink()
        with self.assertRaisesRegex(ValueError, 'Media mancante'):
            create(self.project, self.backup)

    def test_external_archive_roundtrip_does_not_take_the_checkouts_data_or_models(self):
        external = self.root / 'personal archive'
        external.mkdir()
        with closing(sqlite3.connect(external / 'workspace.sqlite3')) as db:
            db.execute('CREATE TABLE entries(value TEXT)')
            db.execute('INSERT INTO entries VALUES (?)', ('caffè esterno',))
            db.commit()
        (external / 'settings.json').write_text('{"private":"external"}', encoding='utf-8')
        report = create(self.project, self.backup, data_dir=external)
        self.assertTrue(report['verified'])
        self.assertFalse((self.backup / 'models').exists())
        self.assertFalse((self.backup / 'data/media').exists())
        restored = self.root / 'restored'
        restore(self.backup, restored)
        with closing(sqlite3.connect(restored / 'data/workspace.sqlite3')) as db:
            self.assertEqual(db.execute('SELECT value FROM entries').fetchone()[0], 'caffè esterno')
        with workspace_lock(external):
            with self.assertRaisesRegex(ValueError, 'Ferma prima il servizio'):
                create(self.project, self.root / 'other-backup', data_dir=external)
        with self.assertRaises(ValueError):
            create(self.project, external / 'nested', data_dir=external)
        self.assertEqual(self.media.read_bytes(), b'original media bytes')


class BackupRotationTests(unittest.TestCase):
    setUp = BackupTests.setUp
    tearDown = BackupTests.tearDown
    def make_snapshots(self, count):
        from scripts.backup_workspace import configure_rotation
        self.folder = self.root / 'snapshots'; self.folder.mkdir()
        names = []
        for n in range(count):
            name = f'snapshot-{n}'; create(self.project, self.folder / name)
            path = self.folder / name / 'manifest.json'; value = json.loads(path.read_text())
            value['created_utc'] = f'2026-12-{n+1:02d}T12:00:00+00:00'; path.write_text(json.dumps(value))
            names.append(name)
        configure_rotation(self.project, self.folder, names, pinned=[names[0]], keep=3)
        return names

    def test_rotation_keeps_checkpoint_and_newest_two_without_touching_unmanaged_archives(self):
        from scripts.backup_workspace import rotate
        names = self.make_snapshots(6)
        historical = self.folder / 'historical'; historical.mkdir(); (historical / 'keep').write_text('history')
        report = rotate(self.project, self.folder)
        self.assertEqual(set(report['kept']), {names[0], names[-1], names[-2]})
        self.assertEqual(set(report['removed']), set(names[1:4]))
        self.assertEqual((historical / 'keep').read_text(), 'history')
        self.assertEqual(self.media.read_bytes(), b'original media bytes')

    def test_successful_create_rotates_only_after_new_snapshot_verifies(self):
        names = self.make_snapshots(3)
        for n in names[1:]:
            path = self.folder / n / 'manifest.json'; value = json.loads(path.read_text())
            value['created_utc'] = '2100-01-01T12:00:00+00:00'; path.write_text(json.dumps(value))
        report = create(self.project, self.folder / 'newest')
        self.assertTrue(report['verified'])
        self.assertFalse((self.folder / names[1]).exists())
        self.assertTrue((self.folder / names[0]).exists())
        self.assertTrue(verify(self.folder / 'newest')['verified'])

    def test_corrupt_retained_backup_or_unexpected_candidate_file_prevents_all_deletion(self):
        from scripts.backup_workspace import rotate
        names = self.make_snapshots(4)
        target = self.folder / names[-1] / 'models/weights.bin'; target.write_bytes(b'changed')
        with self.assertRaises(ValueError): rotate(self.project, self.folder)

        self.assertTrue(all((self.folder / n).exists() for n in names))
        target.write_bytes(b'local model fixture')
        (self.folder / names[1] / 'unexpected.txt').write_text('preserve')
        with self.assertRaises(ValueError): rotate(self.project, self.folder)
        self.assertTrue(all((self.folder / n).exists() for n in names))

    def test_foreign_project_and_invalid_configuration_cannot_expand_deletion_scope(self):
        from scripts.backup_workspace import rotate
        names = self.make_snapshots(4)
        config_path = self.folder / '.rotation.json'; config = json.loads(config_path.read_text())
        config['managed'].append('../project'); config_path.write_text(json.dumps(config))
        with self.assertRaises(ValueError): rotate(self.project, self.folder)
        self.assertTrue(self.data.exists()); self.assertTrue(all((self.folder / n).exists() for n in names))
        config['managed'] = names; config['project'] = str(self.root / 'other'); config_path.write_text(json.dumps(config))
        with self.assertRaises(ValueError): rotate(self.project, self.folder)


if __name__ == '__main__':unittest.main()
