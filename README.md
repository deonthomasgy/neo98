<h1 align="center">
  <img src="docs/images/neome.svg" width="350" alt="NeoMe">
</h1>

<p align="center"><strong>Run Windows Millennium Edition on an Apple silicon Mac.</strong></p>
<p align="center">
  <a href="#getting-started">Get started</a> ·
  <a href="#neo-web">Neo Web</a> ·
  <a href="#games">Games</a> ·
  <a href="#idle-cpu">Idle CPU</a> ·
  <a href="docs/NEOME.md">Installation guide</a>
</p>

NeoMe runs Explorer, the Start menu and applications from your own Windows Me CD. QEMU runs Windows Setup once. After installation, the native [Neo98](https://github.com/horvath456/neo98) runtime launches the desktop directly from `~/NeoMe/C`. You can open that folder in Finder and see the same files as Windows.

![Windows Me at 1152 × 864 in NeoMe, with the Start menu, Calculator and My Pictures showing an iceberg preview](docs/images/neome-desktop.png)

## What changed

- **Desktop** — Minimize, maximize, restore and close symbols appear on Windows Me title bars. Display Properties offers 1152 × 864, 1280 × 1024 and 1920 × 1080.
- **Networking** — Ethernet and dial-up share the installed Microsoft network client. The existing dial-up settings stay intact.
- **Neo Web** — Browse with macOS WebKit from the Windows desktop. Typing in the address bar and on webpages no longer repeats keystrokes. Picture downloads appear in Explorer on the active Windows drive.
- **Performance** — NeoMe reuses unchanged desktop frames and wakes for input and Windows timers. This [reduced idle CPU use](#idle-cpu) by 74% on the test Mac.
- **Games** — Shadow Warrior gets Sound Blaster effects on a fresh install. The branch also includes display and exit fixes for Blood, Duke Nukem 3D and the Moto Racer games.

## Getting started

You need an **Apple silicon Mac running macOS 13 or later**, Xcode Command Line Tools, [Homebrew](https://brew.sh) and **8 GiB free for setup**. The installer supports the **Windows Me 4.90.3000 English Retail Full** CD and its matching product key. This CD needs a supported **Windows 98 SE** image for DOS boot files. Supply both images yourself.

### 1. Build the NeoMe branch

```sh
brew install llvm lld cmake ninja pkg-config sdl2 qemu mtools cabextract tesseract
git clone --branch NeoMe --single-branch https://github.com/deonthomasgy/neo98.git
cd neo98
python3 tools/mac_app.py app --output "$PWD/build/NeoMe.app"
```

### 2. Install Windows Me once

Use the command-line installer for Windows Me. The graphical setup assistant installs Windows 98 SE. Replace the paths below with your CD images and enter the key at the hidden prompt.

```sh
python3 tools/setup_winme.py \
  --iso "/path/to/Windows Me.iso" \
  --boot-iso "/path/to/Windows 98 SE.iso"
```

<p align="center"><img src="docs/images/neome-setup.png" width="480" alt="Windows Millennium Edition Setup copying files from the CD"></p>

**Already using NeoMe?** Keep your existing `C` folder and `C.registry` together. Skip installation when updating the app. For an older `disk.raw` installation, follow the [one-time import instructions](docs/NEOME.md#convert-an-existing-neome-disk).

### 3. Add Neo Web and start the desktop

With NeoMe closed, build the Windows launcher and copy it and its shortcuts to the installed drive. These commands use the default installation folder. If you chose a different `--root`, use that folder's `C` directory and start with `python3 tools/run_winme.py --root "/path/to/NeoMe"`.

```sh
PATH="$(brew --prefix llvm)/bin:$(brew --prefix lld)/bin:$PATH" python3 tools/build_neoweb.py
ditto build/neoweb/C "$HOME/NeoMe/C"
open build/NeoMe.app
```

For everyday use, drag `build/NeoMe.app` to **Applications**. The Windows files stay in your home folder. See the [installation guide](docs/NEOME.md) for media identification, backups and custom locations.

## Neo Web

Turn on **Network → Internet connected**, then double-click **Neo Web** on the Windows desktop. WebKit handles the page and text input. Windows manages the window, taskbar and saved files. Closing Neo Web clears its browsing session. Saved pictures stay on disk.

![Neo Web showing the NeoMe icon with Save Picture and My Pictures at the bottom right](docs/images/neome-web.png)

- **Save a picture** by opening it and clicking **Save Picture** or pressing **⌘S**. On a page with several images, right-click the one you want and choose **Save Image to My Pictures**.
- **Save a full-size Wallhaven wallpaper** by right-clicking a gallery thumbnail and choosing **Save Full Picture to My Pictures**. Neo Web retrieves the original image from its detail page.
- **Find the file** by clicking **My Pictures**. The status bar shows the filename after Windows can see it. Duplicate names get a numbered suffix.

| Windows Me | Finder with the default installation |
| --- | --- |
| `C:\` | `~/NeoMe/C/` |
| `C:\My Documents\My Pictures` | `~/NeoMe/C/My Documents/My Pictures/` |

Neo Web supports image downloads. Use Finder to copy other files into the Windows folder.

## Games

Open a program from Windows or choose **File → Open program**. To insert a disc, choose **Machine → Mount ISO or folder as CD-ROM**.

| Game | What NeoMe does |
| --- | --- |
| Shadow Warrior 1.2 | Enables Sound Blaster 16 effects when `SW.EXE` starts with a missing or factory-silent `SW.CFG` and the standard card. Preserves custom audio settings. |
| Blood | Fixes the DOS/4GW startup hang, a gameplay crash and the false crash report after the shareware exit screens. Uses 4 MB of video memory at 1024 × 768 or 1152 × 864, and 8 MB at 1280 × 1024. |
| Duke Nukem 3D | Applies `cycles_max=500000` at 800 × 600 to reduce weapon flicker. Some tearing can remain during turns. |
| Moto Racer and Moto Racer 2 | Uses a 16-bit display mode and defaults to software rendering. An explicit renderer choice takes priority. Moto Racer 2 also has a fix for a crash on exit. |

The automatic Blood and Duke settings apply when starting the executable directly with **S3 Trio64** and **VESA 2.0** (`ScreenMode = 1`). NeoMe reads the game's `[Screen Setup]` section and leaves its CFG and PIF unchanged. Custom video memory and CPU settings take priority. Use **File → DOS program settings** to override them. When launching from a DOS prompt or batch file, configure those settings manually.

## Idle CPU

On an M4 Mac mini, the updated host spent less time redrawing an unchanged desktop and polling idle Windows programs.

| Idle workload | Before | After | Reduction |
| --- | ---: | ---: | ---: |
| Windows Me desktop | 38.8% | 9.9% | 74% |
| Neo Web on its home page | 35.6% | 8.3% | 77% |

Each value averages two 10-second samples at 1152 × 864 with CoreAudio enabled. The measurements cover the NeoMe process, where 100% equals one CPU core. Separate WebKit helper processes are excluded. Results vary with hardware and page activity.

## Controls and troubleshooting

| Action | Mac shortcut |
| --- | --- |
| Enter or leave fullscreen | Control + Command + F |
| Show or hide the menu bar in fullscreen | Control + Shift + M |
| Release a captured mouse | Control + Option |
| Focus the Neo Web address bar | Command + L |

For a problem report, include your macOS version, the program and the steps that reproduce it. Check `~/Library/Logs/NeoMe/host-session.log` and remove personal information from any excerpts you share. Keep Windows files, the registry and product keys private.

## License

NeoMe is a fork of [Neo98](https://github.com/horvath456/neo98) distributed under the [GNU GPL version 2 or later](COPYING). See [third-party credits](THIRD_PARTY.md). NeoMe is independent of Microsoft. Windows is a Microsoft trademark.
