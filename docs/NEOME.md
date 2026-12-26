# NeoMe

NeoMe runs the Windows Me desktop with Neo98's native user-mode runtime.
The writable drive is `~/NeoMe/C` and the registry journal is
`~/NeoMe/C.registry`. Keep them together when backing up the machine.
NeoMe uses its own settings and logs in `~/Library/Application Support/NeoMe`
and `~/Library/Logs/NeoMe`. The Windows 98 drive stays separate.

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

QEMU runs only during the initial setup. The importer copies the installed
files, preserves their FAT aliases and attributes, and imports the separate
Me `CLASSES.DAT` into the registry journal. Normal starts read the folder
directly. Keep the machine private because it contains licensed Windows
files and registration data.

## Convert an existing NeoMe disk

If you already ran the earlier disk-based installer, shut down that virtual
machine first. Import the disk once without reinstalling Windows.

```sh
python3 tools/setup_winme.py --import-disk "$HOME/NeoMe/disk.raw"
```

The importer refuses to replace an existing `C` or `C.registry`. Keep the
old image as a backup. Changes made after the import live in the folder.

## Build and start on Apple silicon

Follow the [build prerequisites](BUILDING.md) and build the Me bundle
from the root of the checkout.

```sh
python3 tools/mac_app.py app --output "$PWD/build/NeoMe.app"
open build/NeoMe.app
```

You can also run `python3 tools/run_winme.py` with the same `--root` you used
during installation. The launcher looks for the built app, the installed
app in `/Applications`, then the development host. Use `--host` to specify
a native executable.

The supported Me media is the English retail build above. The graphical
setup assistant is for Windows 98 SE. Use the command-line installer for Me.
