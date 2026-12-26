#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Launch the Windows Me folder with the native NeoMe host."""
import argparse
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_BINARY = Path("Contents/MacOS/NeoMe")


def command(root, host=None):
    drive = root / "C"
    for path in (drive / ".neo98-setup.json", drive / "WINDOWS/CLASSES.DAT", root / "C.registry"):
        if not path.is_file():
            raise FileNotFoundError(f"Missing {path}. Run tools/setup_winme.py first.")
    if host is None:
        candidates = (ROOT / "build/NeoMe.app" / APP_BINARY, Path("/Applications/NeoMe.app") / APP_BINARY,
                      ROOT / "build/native-app/neo98-host")
        host = next((p for p in candidates if p.is_file()), None)
        if not host:
            raise FileNotFoundError("Build NeoMe.app or specify --host")
    if (host.parent / "qemu-system-i386").exists() and host.name == "NeoMe":
        raise RuntimeError("Replace the old virtual disk launcher with a native NeoMe build.")
    return [str(host), "--machine", str(root)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "NeoMe")
    parser.add_argument("--host", type=Path, help="Native host executable")
    args = parser.parse_args()
    try:
        root = args.root.resolve()
        argv = command(root, args.host)
        if Path(argv[0]).name != "NeoMe":
            os.environ.setdefault("NEO98_SETTINGS_DIR", str(root / "settings"))
            os.environ.setdefault("NEO98_LOG_DIR", str(root / "logs"))
        os.execvp(argv[0], argv)
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"Could not start Windows Me: {error}\n")
