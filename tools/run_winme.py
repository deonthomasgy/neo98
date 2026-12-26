#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Start a Windows Me disk created by setup_winme.py in a QEMU window."""
import argparse
import os
from pathlib import Path

from setup_win98 import qemu_machine_args


def command(root, qemu, firmware=None):
    disk = root / "disk.raw"
    if not disk.is_file():
        raise FileNotFoundError(f"No {disk}. Install Windows Me with tools/setup_winme.py first.")
    # QEMU uses commas between drive options. A doubled comma belongs to the path.
    path = str(disk.resolve()).replace(",", ",,")
    args = [str(qemu), *qemu_machine_args(), "-name", "NeoMe", "-boot", "order=c",
            "-drive", f"file={path},format=raw,if=ide,index=0"]
    if firmware:
        args.extend(["-L", str(firmware)])
    return args


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "NeoMe")
    parser.add_argument("--qemu", default="qemu-system-i386", help="QEMU with a graphical display backend")
    parser.add_argument("--firmware", type=Path, help="Optional BIOS directory for a standalone QEMU build")
    args = parser.parse_args()
    try:
        argv = command(args.root, args.qemu, args.firmware)
        os.execvp(argv[0], argv)
    except OSError as error:
        parser.exit(1, f"Could not start Windows Me: {error}\n")
