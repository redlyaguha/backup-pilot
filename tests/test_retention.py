import contextlib
import io
import json
import os
import shutil
import unittest
from dataclasses import replace
from backup_pilot.backup import execute_backup, plan_backup
from backup_pilot.cli import main
from unittest.mock import patch
from backup_pilot.retention import plan_retention, apply_retention
from backup_pilot.profiles import load_profile
from helpers import ProfileCase

class RetentionTest(ProfileCase):
    def setUp(self):
        super().setUp()
        (self.source / 'a').write_bytes(b'original')
        self.profile = replace(load_profile(self.config), keep_last=2)
        self.snapshots = [execute_backup(plan_backup(self.profile)) for _ in range(4)]

    def test_delete_requires_the_full_apply_flag(self):
        self.write_profile(keep_last=2)
        args = ['--profiles-dir', str(self.profiles), 'prune', 'demo']
        for flag in ('--a', '--ap', '--app', '--appl'):
            with self.subTest(flag=flag), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    main([*args, flag])
                self.assertEqual(exc.exception.code, 2)
                for snapshot in self.snapshots:
                    self.assertEqual((snapshot / 'data' / 'a').read_bytes(), b'original')

    def test_retention_skips_overdeep_legacy_tree(self):
        (self.source / 'x').mkdir()
        deep = execute_backup(plan_backup(self.profile))
        with patch('backup_pilot.retention.MAX_DIRECTORY_DEPTH', 0):
            plan = plan_retention(self.profile)
        self.assertNotIn(deep, plan.keep + plan.remove)
        self.assertEqual(plan.keep, tuple(self.snapshots[-2:]))

    def test_plan_keeps_newest_and_never_writes(self):
        before = {p.relative_to(self.destination): p.read_bytes() for p in self.destination.rglob('*') if p.is_file()}
        plan = plan_retention(self.profile)
        self.assertEqual(plan.keep, tuple(self.snapshots[-2:]))
        self.assertEqual(plan.remove, tuple(self.snapshots[:2]))
        self.assertEqual(before, {p.relative_to(self.destination):p.read_bytes() for p in self.destination.rglob('*') if p.is_file()})

    @unittest.skipUnless(shutil.rmtree.avoids_symlink_attacks, 'safe deletion requires dir_fd')
    def test_apply_preserves_foreign_partial_and_minimum_one(self):
        root = self.destination / self.profile.name
        foreign = root / 'foreign'; foreign.mkdir()
        partial = root / '.partial-old'; partial.mkdir()
        apply_retention(replace(self.profile,keep_last=1))
        self.assertTrue(self.snapshots[-1].exists())
        self.assertFalse(self.snapshots[0].exists())
        self.assertTrue(foreign.exists())
        self.assertTrue(partial.exists())
        self.assertEqual((self.source/'a').read_bytes(), b'original')

    def test_malformed_manifest_is_never_candidate(self):
        (self.snapshots[0]/'manifest.json').write_text('{}')
        self.assertNotIn(self.snapshots[0], plan_retention(self.profile).remove)

    def test_other_profile_metadata_is_never_candidate(self):
        path=self.snapshots[0]/'manifest.json'
        manifest=json.loads(path.read_text()); manifest['profile']='other'
        path.write_text(json.dumps(manifest))
        self.assertNotIn(self.snapshots[0], plan_retention(self.profile).remove)
