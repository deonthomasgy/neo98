#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Install English Windows Me Retail Full on a separate NeoMe disk."""
import argparse
import getpass
import hashlib
import os
from pathlib import Path
import sys
import tempfile

import setup_win98 as setup
import win98_boot

# Tested retail CD. Keep this separate from the Windows 98 compatibility list.
ME_SHA256 = "147316e775bb7f9394f8847fced5a082920278a9244d8fa124010eff20a7783a"


def check_media(iso):
    digest = hashlib.sha256()
    with iso.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != ME_SHA256:
        raise RuntimeError("Expected the Windows Me 4.90.3000 English Retail Full CD")


def install(iso, boot_iso, root):
    if root.exists():
        raise RuntimeError(f"Refusing to overwrite {root}")
    check_media(iso)
    setup.require_commands()
    setup.check_iso(boot_iso)
    if not sys.stdin.isatty():
        raise RuntimeError("Run Windows Me Setup in a terminal for hidden key entry")
    try:
        key = setup.read_product_key(getpass.getpass("Windows Me product key (hidden): "))
    except (EOFError, setup.KeyMissing) as error:
        raise RuntimeError("Expected a 25-character Windows Me product key") from error
    # A failed Setup can leave MSBATCH.INF on the disk. Only retain a
    # validated installation, and never reuse or replace an existing drive.
    with tempfile.TemporaryDirectory(dir=root.parent, prefix=".neome-") as temp:
        work = Path(temp)
        disk = work / "disk.raw"
        floppy = work / "boot.img"
        setup.prepare_disk(disk)
        setup.stage_finish(disk, work)
        answer = setup.answer_file(key, computer_name="NeoMe")
        win98_boot.prepare_bootstrap(boot_iso, disk, floppy, answer, work,
                                     partition_offset=setup.PARTITION_OFFSET, winme=True)
        del key, answer
        setup.run_setup(iso, disk, floppy, work, 7200, bootstrap=True)
        setup.validate_disk(disk)
        root.mkdir(mode=0o700, exist_ok=False)
        disk.rename(root / "disk.raw")
    print(f"Windows Me installed in {root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--boot-iso", required=True, type=Path, help="Windows 98 SE CD for DOS boot files")
    parser.add_argument("--root", type=Path, default=Path.home() / "NeoMe")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        install(args.iso.resolve(), args.boot_iso.resolve(), args.root.resolve())
    except setup.KeyRejected:
        parser.exit(1, "Windows Me Setup rejected the product key for this CD.\n")
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"Windows Me Setup failed: {error}\n")
