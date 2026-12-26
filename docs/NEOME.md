# NeoMe

This branch adds an experimental Windows Millennium Edition installer.
It creates a private virtual disk in a new directory, separate from Neo98's
Windows 98 drive. The graphical Neo98 setup assistant still installs Windows
98 SE only.

## Install from the command line

Use the same Python and setup tools as Neo98 (QEMU for x86, mtools,
cabextract and English Tesseract). If using a local setup toolkit, set
`NEO98_TOOLKIT` to its directory containing `bin` and `share`.

The Windows Me 4.90.3000 English Retail Full CD tested here has no boot
image. Supply a supported Windows 98 SE CD for its DOS boot files.
The virtual PC boots DOS and runs `D:\WIN9X\SETUP.EXE` from the read-only
Me CD. Neither CD is modified.

```sh
python3 tools/setup_winme.py \
  --iso "/path/to/Windows Me (101 - Retail Full).iso" \
  --boot-iso "/path/to/Windows 98 SE (101 - Retail Full).iso"
```

Enter your Windows Me retail product key at the hidden terminal prompt.
The installer recognizes the Me CD by SHA-256
`147316e775bb7f9394f8847fced5a082920278a9244d8fa124010eff20a7783a`.
It requires 8 GiB free for staging. Use `--root` to choose a new directory
instead of `~/NeoMe`. Its parent must exist. Setup refuses an existing
destination and discards temporary disks when installation fails.

Keep the installation private. The disk contains Windows files and may
contain licensing information. Keep it outside the repository.

## Start the installed disk

Once Setup reaches the desktop and validates the disk, launch it with a
graphical build of QEMU for x86. The installer toolkit is headless.

```sh
python3 tools/run_winme.py
```

Use the same `--root` if you chose another destination. You can pass
`--qemu /path/to/qemu-system-i386` and `--firmware /path/to/share/qemu`
for a standalone build. The launcher boots `disk.raw` with the same virtual
hardware used during setup, with networking off and no CD attached. Shut
down from the Windows Start menu to save disk changes.

This command boots the full OS in QEMU. The Neo98 user-mode runtime has
separate requirements for its registry importer and desktop components.
