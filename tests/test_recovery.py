"""Regression checks for the integrated recovery and retention paths."""
from dataclasses import replace
import json
import os
import shutil
import unittest
from unittest.mock import patch

from backup_pilot.backup import execute_backup, plan_backup
from backup_pilot.cli import main
from backup_pilot.errors import BackupPilotError
from backup_pilot.locking import profile_lock
from backup_pilot.profiles import load_profile
from backup_pilot.publish import publish_new
from backup_pilot.restore import restore_snapshot
from backup_pilot.retention import plan_retention, apply_retention
from backup_pilot.scheduler import read_drop_in
from helpers import ProfileCase


class RecoveryTest(ProfileCase):
    def setUp(self):
        super().setUp()
        self.profile = replace(load_profile(self.config), keep_last=1)
        self.target = self.root / 'recovered'
        (self.source / 'empty').mkdir()
        (self.source / 'binary').write_bytes(bytes(range(256)))
        self.saved = execute_backup(plan_backup(self.profile))

    def test_missing_source_and_empty_folder(self):
        self.source.rename(self.root / 'offline')
        cli = ['--profiles-dir', str(self.profiles)]
        for args in (['snapshots', 'demo'], ['verify', 'demo', self.saved.name],
                     ['restore', 'demo', self.saved.name, '--to', str(self.target)]):
            self.assertEqual(main(cli + args), 0)
        self.assertTrue((self.target / 'empty').is_dir())
        self.assertEqual((self.target / 'binary').read_bytes(), bytes(range(256)))
        self.assertFalse(self.source.exists())
        self.assertEqual(main(cli + ['run', 'demo']), 2)

    def test_restore_shares_lock(self):
        with profile_lock(self.profile), self.assertRaises(BackupPilotError) as error:
            restore_snapshot(self.profile, self.saved.name, self.target)
        self.assertEqual(error.exception.code, 6)
        self.assertFalse(self.target.exists())

    @unittest.skipUnless(os.name == 'posix', 'POSIX byte names')
    def test_roundtrip_non_utf8_names(self):
        folder = os.fsdecode(b'dir_\xfe')
        name = os.fsdecode(b'file_\xff.txt')
        (self.source / folder).mkdir()
        (self.source / folder / name).write_bytes(b'payload')
        saved = execute_backup(plan_backup(self.profile))
        restore_snapshot(self.profile, saved.name, self.target)
        self.assertEqual((self.target / folder / name).read_bytes(), b'payload')

    def test_corrupt_json_is_skipped_by_prune_and_rejected_by_verify(self):
        cli = ['--profiles-dir', str(self.profiles)]
        broken = execute_backup(plan_backup(self.profile))
        manifest = json.loads((broken / 'manifest.json').read_text(encoding='utf-8'))
        malformed = []
        for name in ('\ud800', 'binary/sub', 'a' * 256):
            manifest['files'][0]['path'] = name
            malformed.append(('manifest.json', json.dumps(manifest)))
        nested = '[' * 3000 + ']' * 3000
        for filename, value in malformed + [('manifest.json', nested), ('snapshot.json', nested)]:
            with self.subTest(filename=filename, length=len(value)):
                path = broken / filename
                original = path.read_bytes()
                path.write_text(value, encoding='utf-8')
                self.assertEqual(main(cli + ['verify', 'demo', broken.name]), 5)
                self.assertEqual(main(cli + ['restore', 'demo', broken.name, '--to', str(self.target)]), 5)
                self.assertFalse(self.target.exists())
                plan = plan_retention(self.profile)
                self.assertEqual(plan.keep, (self.saved,))
                self.assertFalse(plan.remove)
                self.assertTrue(broken.exists())
                path.write_bytes(original)

    def test_concurrent_target_not_replaced(self):
        def race(partial, target):
            target.mkdir()
            publish_new(partial, target)
        with patch('backup_pilot.restore.publish_new', race), self.assertRaises(OSError):
            restore_snapshot(self.profile, self.saved.name, self.target)
        self.assertEqual(list(self.target.iterdir()), [])

    def test_corruption_does_not_displace_last_good_copy(self):
        newest = execute_backup(plan_backup(self.profile))
        (newest / 'data' / 'binary').write_bytes(b'x')
        self.assertEqual(plan_retention(self.profile).keep, (self.saved,))
        if shutil.rmtree.avoids_symlink_attacks:
            apply_retention(self.profile)
            self.assertTrue(self.saved.exists())
            self.assertTrue(newest.exists())

    def test_deep_toml_reports_invalid_profile(self):
        self.config.write_text('exclude = ' + '[' * 3000 + ']' * 3000, encoding='utf-8')
        self.assertEqual(main(['profiles', 'validate', '--config', str(self.config)]), 2)

    def test_foreign_file_preserved(self):
        execute_backup(plan_backup(self.profile))
        (self.saved / 'unrelated').touch()
        self.assertNotIn(self.saved, plan_retention(self.profile).remove)

    def test_interrupted_restore_is_not_published(self):
        with patch('backup_pilot.restore._copy_verified', side_effect=OSError('full')):
            with self.assertRaises(OSError):
                restore_snapshot(self.profile, self.saved.name, self.target)
        self.assertFalse(self.target.exists())
        restore_snapshot(self.profile, self.saved.name, self.target)

    @unittest.skipUnless(os.name == 'posix', 'POSIX modes')
    def test_unsafe_drop_in_directory_without_file(self):
        directory = self.root / 'demo.timer.d'
        directory.mkdir()
        directory.chmod(0o777)
        with self.assertRaises(BackupPilotError) as error:
            read_drop_in(directory / 'missing.conf')
        self.assertEqual(error.exception.code, 3)
