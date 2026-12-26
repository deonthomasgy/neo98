# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise NeoMe without a Windows CD or a real product key."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import setup_winme as me
import run_winme


class MeSetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'NeoMe'

    def test_existing_installation_is_untouched(self):
        self.root.mkdir()
        disk = self.root / 'disk.raw'
        disk.write_bytes(b'keep')
        with self.assertRaisesRegex(RuntimeError, 'overwrite'):
            me.install(None, None, self.root)
        self.assertEqual(disk.read_bytes(), b'keep')

    def test_native_command_uses_folder_without_disk_image(self):
        host = self.root.parent / "NeoMe-host"
        with self.assertRaises(FileNotFoundError):
            run_winme.command(self.root, host)
        (self.root / 'C/WINDOWS').mkdir(parents=True)
        for path in ('C/.neo98-setup.json', 'C/WINDOWS/CLASSES.DAT', 'C.registry'):
            (self.root / path).touch()
        self.assertEqual(run_winme.command(self.root, host), [str(host), '--machine', str(self.root)])

    def test_class_hive_import_preserves_empty_keys_and_binary_data(self):
        tree = {'file': ('File', 'File', '', [('', 1, b'Document'), ('data', 3, b'\x00\x01')]),
                'file\\open': ('File\\Open', 'Open', 'File', [])}
        body = me.class_records(tree)
        base = r'HKEY_LOCAL_MACHINE\Software\Classes\File'
        self.assertEqual(list(me.win98_folder.journal_walk(body)), [
            (3, base, ''), (3, base, 'data'), (1, base + r'\Open', '')])
        self.assertIn(b'Document\0', body)
        self.assertIn(b'\x03\0\0\0\x02\0\0\0\x00\x01', body)

    def test_import_refuses_to_replace_either_half_of_the_drive(self):
        self.root.mkdir()
        for name in ('C', 'C.registry'):
            existing = self.root / name
            existing.write_bytes(b'keep')
            with self.assertRaisesRegex(RuntimeError, 'overwrite'):
                me.import_disk(self.root / 'unused.raw', self.root)
            self.assertEqual(existing.read_bytes(), b'keep')
            existing.unlink()

    def test_wrong_cd_rejected_before_requesting_a_key(self):
        iso = self.root.parent / 'other.iso'
        iso.write_bytes(b'wrong')
        with self.assertRaisesRegex(RuntimeError, 'Retail Full'):
            me.install(iso, None, self.root)
        self.assertFalse(self.root.exists())

    def test_failed_setup_removes_private_staging_disk(self):
        with patch.object(me, 'check_media'), patch.object(me.setup, 'check_iso'), \
             patch.object(me.setup, 'require_commands'), patch.object(me.sys.stdin, 'isatty', return_value=True), \
             patch.object(me.getpass, 'getpass', return_value='X' * 25), \
             patch.object(me.setup, 'prepare_disk', side_effect=lambda disk: disk.touch()), \
             patch.object(me.setup, 'stage_finish'), patch.object(me.win98_boot, 'prepare_bootstrap') as boot, \
             patch.object(me.setup, 'run_setup', side_effect=me.setup.KeyRejected):
            with self.assertRaises(me.setup.KeyRejected):
                me.install('me.iso', 'boot.iso', self.root)
        self.assertEqual(boot.call_args.args[0], 'boot.iso')
        self.assertTrue(boot.call_args.kwargs['winme'])
        self.assertIn(b'ComputerName="NeoMe"', boot.call_args.args[3])
        self.assertEqual(list(self.root.parent.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
