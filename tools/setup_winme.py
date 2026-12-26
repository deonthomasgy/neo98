#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Install English Windows Me Retail Full in a separate NeoMe folder."""
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

import import_registry
import setup_win98 as setup
import win98_boot
import win98_folder

# Tested retail CD. Keep this separate from the Windows 98 compatibility list.
ME_SHA256 = "147316e775bb7f9394f8847fced5a082920278a9244d8fa124010eff20a7783a"


def check_media(iso):
    digest = hashlib.sha256()
    with iso.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != ME_SHA256:
        raise RuntimeError("Expected the Windows Me 4.90.3000 English Retail Full CD")


def class_records(tree):
    r"""Windows Me keeps HKLM\Software\Classes in its own CREG hive."""
    records = bytearray()
    for full, _, _, values in tree.values():
        path = "HKEY_LOCAL_MACHINE\\Software\\Classes\\" + full
        if not values:
            records += win98_folder.journal_record(1, path)
        for label, kind, payload in values:
            if kind in (1, 2) and not payload.endswith(b"\0"):
                payload += b"\0"
            records += win98_folder.journal_record(3, path, label)
            records += struct.pack("<II", kind, len(payload)) + payload
    return records


def import_disk(disk, root):
    """Import once. The native host will use only C and C.registry."""
    setup.use_toolkit()
    drive, journal = root / "C", root / "C.registry"
    if drive.exists() or journal.exists():
        raise RuntimeError(f"Refusing to overwrite {drive} or its registry")
    setup.validate_disk(disk)
    root.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        stage = Path(temp) / "C"
        info = {"name": "Windows Me English Retail Full", "sha256": ME_SHA256,
                "size": 428832768, "os_version": "4.90.3000", "language": "EN"}
        setup.import_folder(disk, info, stage, user=True)
        windows = stage / "WINDOWS"
        system = import_registry.parse(windows / "SYSTEM.DAT")["tree"]
        version = system.get(r"software\microsoft\windows\currentversion")
        if not version or not any(name.lower() == "versionnumber" and data.rstrip(b"\0") == b"4.90.3000"
                                  for name, _, data in version[3]):
            raise RuntimeError("The disk does not contain Windows Me 4.90.3000")
        classes = import_registry.parse(windows / "CLASSES.DAT")["tree"]
        staged_registry = setup.win98_c.journal(stage)
        signature = win98_folder.JOURNAL_SIGNATURE
        existing = staged_registry.read_bytes()
        if not existing.startswith(signature):
            raise RuntimeError("Invalid registry journal")
        staged_registry.write_bytes(signature + class_records(classes) + existing[len(signature):])
        marker = stage / setup.win98_c.MARKER
        metadata = json.loads(marker.read_text())
        metadata["registry_journal"] = str(journal)
        marker.write_text(json.dumps(metadata, indent=2) + "\n")
        # Publish the drive only after both halves are ready. Exclusive
        # creation also protects a concurrent import of the same machine.
        os.link(staged_registry, journal)
        try:
            stage.rename(drive)
        except OSError:
            journal.unlink()
            raise
    print(f"Windows Me ready in {drive}")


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
        import_disk(disk, root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--iso", type=Path)
    source.add_argument("--import-disk", type=Path, help="Import a stopped NeoMe installation once")
    parser.add_argument("--boot-iso", type=Path, help="Windows 98 SE CD for DOS boot files")
    parser.add_argument("--root", type=Path, default=Path.home() / "NeoMe")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        if args.import_disk:
            import_disk(args.import_disk.resolve(), args.root.resolve())
        elif args.boot_iso:
            install(args.iso.resolve(), args.boot_iso.resolve(), args.root.resolve())
        else:
            parser.error("--iso requires --boot-iso")
    except setup.KeyRejected:
        parser.exit(1, "Windows Me Setup rejected the product key for this CD.\n")
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"Windows Me Setup failed: {error}\n")
