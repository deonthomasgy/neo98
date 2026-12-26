#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check the DOS failure prompt with small MZ programs on a private drive.

    build/analysis-venv/bin/python tools/test_dos_exit_host.py
"""
import argparse
import os
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def executable(code):
    # DS = CS, print a line via INT 21h/09h, then exit via INT 21h/4Ch.
    text = b'Exit test$'
    body = bytes.fromhex('0e1f ba0e00 b409 cd21 b8') + bytes([code]) + bytes.fromhex('4c cd21') + text
    header = struct.pack('<14H36x', 0x5a4d, 64 + len(body), 1, 0, 4, 0x1000,
                         0xffff, 0, 0xfffe, 0, 0, 0, 0x1c, 0)
    return header + body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', type=Path, default=ROOT / 'build/native-app/neo98-host')
    parser.add_argument('--system-tree', type=Path)
    args = parser.parse_args()
    if not args.system_tree:
        import win98_c
        args.system_tree = win98_c.use_pristine()
    for name, code, failure in [('BLOOD.EXE', 164, False), ('OTHER.EXE', 164, True),
                                ('BLOOD.EXE', 1, True), ('OTHER.EXE', 0, False)]:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            drive, overlay = root / 'programs', root / 'C'
            drive.mkdir()
            overlay.mkdir()
            (drive / name).write_bytes(executable(code))
            env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy',
                       NEO98_HOST_INPUT='2:menu=quit', NEO98_HOST_DEADLINE='8',
                       NEO98_SETTINGS_DIR=str(root / 'settings'), NEO98_LOG_DIR=str(root / 'logs'),
                       NEO98_DOS_FAILURE_ACTION='close')
            command = [str(args.host.resolve()), '-', r'C:\WINDOWS\FONTS\VGAFIX.FON',
                       '--exe', 'D:\\' + name, '--desktop', '1024x768', '--quiet',
                       '--system-tree', str(args.system_tree.resolve()), '--drive-c', str(overlay),
                       '--drive', 'D=' + str(drive), '--no-registry-file']
            log = subprocess.run(command, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 timeout=15, check=True, text=True).stdout
            assert f'DOSVM finished code={code} crashed=0' in log, log[-1500:]
            assert ('NEO98 HOST DOS failure' in log) == failure, log[-1500:]
            print(f'{name} code={code} failure={failure} PASS')


if __name__ == '__main__':
    main()
