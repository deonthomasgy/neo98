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

    def test_boot_requires_disk_and_uses_install_hardware_without_cd(self):
        with self.assertRaises(FileNotFoundError):
            run_winme.command(self.root, 'qemu')
        root = self.root.with_name('Windows, Me')
        root.mkdir()
        (root / 'disk.raw').touch()
        args = run_winme.command(root, 'qemu')
        hardware = me.setup.qemu_machine_args()
        self.assertEqual(args[1:1 + len(hardware)], hardware)
        self.assertEqual(args.count('-drive'), 1)
        self.assertIn('Windows,, Me/disk.raw,format=raw', args[args.index('-drive') + 1])
        self.assertNotIn('-no-reboot', args)
        self.assertNotIn('-display', args)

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
