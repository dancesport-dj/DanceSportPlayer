# Building the app

The GUI can be packaged into a standalone application with PyInstaller — a
Windows `.exe` folder, a macOS `.app` bundle or a Linux folder, all from the
same spec.

## Build (Windows)

Build from a venv installed from the lock file, so the bundle holds the
versions the suite passed on (see *Locked dependencies* below):

```powershell
py -3.14 -m venv .venv; .venv\Scripts\pip install -r requirements.lock
.venv\Scripts\pyinstaller.exe dancesport.spec --noconfirm
```

Output is a **one-folder** build at `dist\DanceSport-Planner-Player\` with `DanceSport-Planner-Player.exe`
inside. Ship the whole `DanceSport-Planner-Player` folder (the `_internal\` subfolder holds
the Python runtime, PySide6, librosa, etc.).

Or drive it through `build_exe.bat`, which picks the flavor, checks the venv and
copies `ffmpeg.exe` into the result:

```powershell
build_exe.bat            rem lite   -> dist\DanceSport-Planner-Player          (~483 MB)
build_exe.bat full       rem full   -> dist\DanceSport-Planner-Player-Full     (+ Demucs)
build_exe.bat player     rem player -> dist\DanceSport-Player   (~220 MB, see below)
```

## Installer (Windows)

`build_installer.bat [lite|full|player]` wraps a finished build into a setup
with [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`winget install
JRSoftware.InnoSetup`). It wraps `dist\<name>` when `build_exe.bat` built it
from the current commit (`build_commit.txt` beside the .exe) and builds it again
first otherwise, also while a tracked file has uncommitted changes and without
git, so a setup never ships an older build under today's version; the
setup lands in `dist\installer\<name>-<version>-setup.exe` (the player's 220 MB
folder packs to ~66 MB). The script is `installer\dancesport.iss`.

- The install folder is the user's pick. The default is *all users*,
  `C:\Program Files\<name>`, which needs admin rights for the setup only; the
  start offers a per-user install to `%LOCALAPPDATA%\Programs\<name>` instead.
  Program Files takes no writes, so the app keeps its data in
  `%LOCALAPPDATA%\DanceSport-Planner-Player` (see *Data files* below); the
  per-user folder does, so there the data stays next to the .exe. The setup's
  closing *Launch* starts the app without admin rights (`runasoriginaluser`):
  as admin it would find Program Files writable and put its data there.
- Each flavor has its own AppId: they install side by side, and an update finds
  the folder the flavor is already in. Never change an AppId.
- An update deletes `_internal\` first, so no library of the old version is left
  behind; the uninstall removes only what the setup installed. The database,
  settings and playlists survive both.
- The files are listed one by one in the script, never `dist\<name>\*`: a
  build folder the app has been started from holds that user's data.
- 🔔 The app's own update (`shared/update_install.py`) runs the *new* release's
  setup with `/SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /RELAUNCH=1`
  plus `/DIR=<its folder>` and `/ALLUSERS` or `/CURRENTUSER`, read from the
  uninstall entry of the player's AppId (HKLM or HKCU; Inno finds an earlier
  copy only in the same mode). The second `[Run]` entry starts the app again only for that
  `/RELAUNCH=1`; a plain silent deployment starts nothing. It picks the release
  asset `DanceSport-Player-<version>-windows-setup-<hash>.exe` and needs the
  `digest` GitHub's API lists for it, so keep that name.
- 🔔 On Linux the same update picks `DanceSport-Player-<version>-linux-<arch>-<hash>.tar.gz`
  (`x86_64` or `arm64`), unpacks it beside the download and, once the app has
  exited, lets a shell script (`LINUX_SCRIPT`) swap `DanceSport-Player` and
  `_internal/` in the app folder and start it again. It relies on the tar's
  one top folder `DanceSport-Player/` with the program of that name in it
  (`build_linux.sh`), so keep both names.
- 🔔 On an Apple silicon Mac it picks `DanceSport-Player-<version>-macos-<hash>.dmg`
  and, while the app still runs and shows the progress, mounts it and copies
  `DanceSport-Player.app` out of it beside the installed bundle
  (`MAC_PREPARE_SCRIPT`, into `DanceSport-Player.app.new`). Once the app has
  exited, `MAC_SCRIPT` swaps the two by renaming, clears the quarantine mark,
  starts the new one and logs each step to `update.log`; when it is not running after 15 s,
  System Settings opens at Privacy & Security. It relies on the .dmg holding
  `DanceSport-Player.app` at its top (`build_app.sh player dmg`), and on the
  release .dmg being built for arm64 only.

## Build (macOS)

**Must run on a Mac.** PyInstaller does not cross-build: it bundles the
interpreter and the compiled wheels of the machine it runs on, so there is no
way to produce a `.app` from Windows.

Needs **Python 3.14 or newer**. The code writes forward references unquoted and
leans on PEP 649 lazy annotations for them, so anything older raises `NameError`
on import — and `numpy>=2.4` has no wheels below 3.11 anyway. Apple's bundled
`/usr/bin/python3` is 3.9 — do not build against it, or you get an `.app` that
launches and immediately quits with "PySide6 not found". Install a current
Python from <https://www.python.org/downloads/macos/> and use it by name:

```sh
python3.14 -m venv .venv && .venv/bin/pip install -r requirements.lock
./build_app.sh            # dist/DanceSport-Planner-Player.app
./build_app.sh full       # dist/DanceSport-Planner-Player-Full.app  (+ Demucs)
./build_app.sh lite dmg   # plus dist/DanceSport-Planner-Player.dmg
```

The script builds, ad-hoc signs the bundle (`codesign --sign -`; without a
signature Apple silicon refuses to launch it and reports the app as "damaged")
and optionally wraps it in a .dmg. It is built for the architecture of the Mac
that builds it — no `universal2`, because llvmlite/numba/soundfile have no
universal wheels.

The .dmg window holds the app, a link to Applications and, for the player, the
macOS install guide as `README.txt`. With `create-dmg` installed
(`brew install create-dmg`), the icons sit on a background drawn by
`tools/assets/dmg_background.py`: an arrow onto Applications and the way past
Gatekeeper on the first start (Privacy & Security, Open Anyway). Without it, or
if it fails, the script makes the same .dmg without the background.

For a crisp Dock icon, make an `icon.icns` once:
`sips -s format icns icon.png --out icon.icns`. Without it PyInstaller converts
`icon.png` when Pillow is installed.

📝 *Lyrics* runs whisper.cpp on a Mac (`pywhispercpp`, Apple's GPU through
Metal), not faster-whisper: CTranslate2 under faster-whisper has no Metal and
stays on the CPU there. The model is `models/whisper-small-ggml/ggml-small.bin`
(the same Whisper small, ggml f16, 488 MB), fetched by the build script like the
Windows one. The audio is decoded with PyAV, so no `ffmpeg` command is needed
for it. Check Metal once in the venv before the first build:

```sh
.venv/bin/python -c "from pywhispercpp.model import Model; print(Model.system_info())"
```

It must show `METAL = 1`. Transcripts from either engine count as done on both
platforms, so a database merged between a Mac and Windows is not transcribed
again.

☀ *Keep the screen awake* runs `caffeinate -d -i -w <pid>` on macOS — part of
the system, nothing to install, and the helper dies with the app instead of
pinning the screen on after a crash. Windows uses `SetThreadExecutionState`.
Linux asks the desktop through D-Bus (`org.freedesktop.ScreenSaver.Inhibit`,
answered by GNOME, KDE, Xfce, Cinnamon and MATE) on a connection of its own;
closing it, or the app dying, releases the hold.

Untested, and it is where trouble would show first: the media backend. Qt picks
AVFoundation on macOS, while every timing decision in the player — the 250 ms
load coalescing, the fade ramps, the `EndOfMedia` loop — was measured against
Windows Media Foundation.

## Build (Linux)

**Must run on Linux**, for the same reason as macOS. `build_linux.sh` checks
the venv, runs the spec and, asked to, packs the result. Only the player flavor
has been built on Linux so far.

```sh
sudo apt install libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 \
  libxcb-render-util0 libxcb-xkb1 libxkbcommon-x11-0 libegl1 libpulse0 \
  libxcb-shape0 libva2 libva-drm2
python3.14 -m venv .venv
.venv/bin/pip install -r requirements-player.lock
./build_linux.sh player        # dist/DanceSport-Player
./build_linux.sh player tar    # plus dist/DanceSport-Player-linux-x86_64.tar.gz
./build_linux.sh               # lite / full like build_app.sh, not tried yet
```

The libraries are what Qt's X11 platform plugin and its audio output link
against; PyInstaller bundles them from the build machine. Output is
`dist/DanceSport-Player/` with the executable `DanceSport-Player` inside. `tar`
packs it with the install guide as `README.txt`; a tar keeps the executable
bit, which a zip drops. Its name carries the machine's architecture (`x86_64`,
or `arm64` for uname's `aarch64`): a build runs only on its own. Pack before
starting it: a start writes its settings and logs next to the executable. The build runs on
every distribution whose glibc is at least as new as the build machine's, so
build on an old one (CI uses Ubuntu 22.04, and 24.04 for ARM, whose PySide6
wheels need glibc 2.39). ffmpeg is not bundled:
`sudo apt install ffmpeg`. How users install and start it:
[docs/install/linux.md](docs/install/linux.md).

## Player build

The flavor for the venue: the same code, packaged without the analysis stack and
locked to player mode.

```powershell
build_player.bat            rem or: build_exe.bat player
./build_app.sh player       # macOS
./build_linux.sh player     # Linux
```

GitHub builds all three as well: `.github/workflows/build-player.yml`,
started by hand (*Run workflow*) or by pushing a `v*` tag. It runs the same three
scripts, fetches ffmpeg 9.0.2 for the Windows folder and passes the
`DANCEPLAYLIST_ERROR_DSN` secret. Linux builds twice: x86_64 on `ubuntu-22.04`
(the oldest glibc on offer, so the build runs on more distributions) and arm64
on `ubuntu-24.04-arm`; each packs its tar.gz and then starts the result once
offscreen. ffmpeg is not bundled there. The Windows folder, the macOS `.dmg` and
the two Linux tar.gz are the run's artifacts, and so is the Windows setup
(`build_installer.bat player`, with Inno Setup from Chocolatey when the runner
has none). A `v*` tag also publishes them as that tag's GitHub release
(`DanceSport-Player-1.2.0-windows-<hash>.zip`, `…-windows-setup-<hash>.exe`,
`…-macos-<hash>.dmg`, `…-linux-x86_64-<hash>.tar.gz` and
`…-linux-arm64-<hash>.tar.gz` for the tag `v1.2.0`, so the names carry no v
either), with the tagged commit's message as the release text.

`<hash>` is the first 12 hex digits of the file's own SHA-256, computed by the
release job after every download is renamed: the full hashes go into a
`SHA256SUMS` asset and a checksum block in the release text. The builds are
unsigned, so a user's only proof that a download is the published one is its
hash; the release notes and `docs/install/windows.md` say how to check it.

The runners pin `python-version: "3.14.9"`, not `"3.14"`: a floating minor
version makes every patch release of CPython rebuild the whole stdlib inside the
bundle, which shows up as ~25 changed binaries in a release diff for no reason.

The version number is `VERSION` in `planner/version.py` (`2.4.3`), and a build
without a tag gets it. A `v*` tag overrides it, so name the tag
`vMAJOR.MINOR.PATCH` (`v1.2.0`); the app in the release then says `1.2.0`, the
tag without its v. Keep `VERSION` in step after a release, so desk builds carry
the newest number. Every build bakes it in: the splash and the title bar show
it, every 🐞 error report carries it as its `release`, the `.exe` has it as its file version and the `.app` as
its bundle version. A source run is `dev`.

Output is `dist\DanceSport-Player\`, around **220 MB** against the lite
build's 483 MB — the bulk of the difference is librosa and the numba / llvmlite /
scipy / soundfile stack it pulls in. numpy stays.

**Kept**, because it is what a tournament actually runs on:

- playback, the ±16 % tempo fader (pitch held, Qt's ffmpeg media backend)
- 🔊 Equalize volume — loudness measurement is ffmpeg `ebur128`, not librosa
- Paso Doble highlight detection — the decoder is ffmpeg
  (`shared.audio.audio_probes.decode_pcm_mono`), the envelope and the thresholds are unchanged
- silence detection, 🎛 Cartwall, 📚 Library browser, 🗣 dance announcements

**Dropped**: timbre similarity, the BPM/MFCC analysis, the chroma
indexes, the AI suggestions, and the printed running order (Qt6Pdf goes with it).
Qt Quick/QML goes too, this build is QtWidgets throughout. Python's `ssl` stays: the
speech model download, the 🔔 update check and the 🐞 error reports need HTTPS.

Two consequences of the locked flavor, both driven by the `build_flavor.txt`
marker PyInstaller ships inside the app:

- the startup mode chooser never appears — `app_mode_of()` returns `"player"`
  whatever a carried-over `gui_settings.json` says, and ⚙ Settings hides the
  mode combo;
- the 🎵 Analysis tab keeps only its ffmpeg entries (loudness, PD highlights,
  silences); the librosa ones are hidden rather than shown disabled;
- ⧉ stops at four playlist decks instead of eight — a venue runs one
  competition at a time, and a layout carried over from a planner install is
  clamped down on open.

**Analyse at home, play at the venue.** Copy a pre-analysed `audio_features.db`
next to `DanceSport-Player.exe` and this build reads the stored PD highlights
and LUFS values verbatim — no analysis run on tournament day. It can also produce
them itself, since all three of those scans are ffmpeg-only.

The build venv needs less as well: `requirements-player.lock` (the locked
requirements-player.txt, i.e. requirements.txt without librosa) instead of
`requirements.lock`. `build_exe.bat` knows this and does not
demand librosa for this flavor.

## Locked dependencies

`requirements.txt` and `requirements-player.txt` pin the direct dependencies;
`requirements.lock` and `requirements-player.lock` pin everything they pull in,
with hashes, for Windows, macOS and Linux — plus the build tools from
`requirements-build.txt` (PyInstaller and its hooks decide what lands in the
bundle). Every build script and CI job installs from a lock, so the same tag
built weeks apart bundles the same binaries. The test suite runs on
`requirements.lock` only, so the player and full locks pin the packages they
share with it at the same versions. Two in the full lock differ, `tokenizers` and
`huggingface-hub`, because transformers needs older ones; those reach the
testers untested.

To move a pin: change it in the `.txt`, regenerate the lock with the command
in its header (`uv pip compile … --universal --python-version 3.14
--generate-hashes`; uv keeps every other pin the lock already has), run the
suite and commit both files. `tests/app/test_build_flavor.py` fails while a lock
and its `.txt` disagree, and while another lock pins a shared package at a
version the suite did not run on.

## The manual (PDF)

The user manual lives in `docs/manual` (English) and `docs/manual/de`
(German) as Markdown. Both are printed to `manual.pdf` in their own folder,
with a cover naming the version, a contents page with page numbers and every
chapter on a new page:

```powershell
.venv\Scripts\python.exe -m tools.docs.build_manual_pdf    # both languages, also rebuilds manual.html
.venv\Scripts\python.exe -m tools.docs.build_manual_html   # only the web pages
```

The printing needs Chrome, Chromium or Edge (headless), or the browser named in
`DANCEPLAYLIST_CHROME`. The PDFs are not in git. Every build script runs the tool
first. A PDF newer than every chapter, screenshot and the tool itself is kept
as it is, and a failed print keeps the last good one; without any PDF the
build goes on, only without a manual. `dancesport.spec` bundles both PDFs for
❔ → 📖 Manual, which opens the one in the app's language (English as the
fallback). The player's downloads also carry them beside `README.txt` as
`Manual.pdf` and `Handbuch.pdf`.

In CI a `manual` job prints both once on `ubuntu-latest`, with the release tag
on the cover, and hands them to the build jobs as the `manual-pdf` artifact.
Their build scripts find the PDFs up to date and only copy them. Each build
job fails if a PDF is missing from its build.

## The licence texts

`dancesport.spec` bundles `LICENSE`, `ICONS-LICENSE.txt`,
`THIRD_PARTY_LICENSES.md` and `speech/LICENSE-AUDIO.md` into `licenses/` in
every build, so the macOS `.app` carries them too. The Windows and Linux player
downloads also show them in a `Licenses` folder beside the manual.

## Data files live NEXT TO the .exe

When frozen, the app resolves its data directory to the folder the `.exe` sits in
(`planner.config._app_dir()` switches from `__file__` to `sys.executable` under
PyInstaller). Started from the build folder, these all read/write in
`dist\DanceSport-Planner-Player\`:

- `audio_features.db` — the analysed-features / caches database
- `gui_settings.json`, `autosave_playlist.json`, `themes.json`
- `planner_config.json`, `openrouter_config.json`
- `scan_cache.json`, `global_scan_cache.json`
- `playlists\` — generated M3U output
- `crash.log`

**Do not keep your data in `dist\`.** PyInstaller deletes the whole output folder
on every build. A build therefore stops with a list of the files while that folder
holds anything the build did not make (`tools/dev/dist_guard.py`, called by
`dancesport.spec`): move them away, or delete them yourself. To use a build for
real, install it with the setup or copy the folder somewhere else.

To reuse an already-analysed library, **copy your existing `audio_features.db`**
(and optionally `gui_settings.json`) next to `DanceSport-Planner-Player.exe` in that
copy.

The build used to be called `DancePlaylist` (and `DancePlaylist-Full`). A new
build goes to a new folder and leaves `dist\DancePlaylist\` in place, so the
files listed above have to be copied from there once.

Two exceptions, both handled by `planner.config._data_dir()`: a folder that
refuses writes (`C:\Program Files`) and a macOS `.app` — a bundle is a
replaceable artefact and writing inside it breaks its signature. There the same
files go to the per-user folder instead:

| | |
|---|---|
| macOS | `~/Library/Application Support/DanceSport-Planner-Player` |
| Windows | `%LOCALAPPDATA%\DanceSport-Planner-Player` |
| Linux | `$XDG_DATA_HOME/DanceSport-Planner-Player`, else `~/.local/share/DanceSport-Planner-Player` |

That folder used to be called `DancePlaylist`. The first start under the new
name renames an existing `DancePlaylist` folder in place, as long as no
`DanceSport-Planner-Player` folder exists yet. If the rename fails, the app
keeps using the old folder.

Files shipped *with* the app (`ffmpeg.exe`, `build_flavor.txt`) are looked up
under `INSTALL_DIR` and stay next to the executable either way.

## fpcalc (same-recording duplicates)

🔁 Check duplicates can find one recording under different files (another
encode, a cut copy) through its Chromaprint. That needs `fpcalc` from
<https://acoustid.org/chromaprint> (the release zip
`chromaprint-fpcalc-<version>-windows-x86_64`). It is not in the repository
(gitignored). `find_fpcalc()` (shared/audio/chromaprint.py) checks next to the
app / .exe, then an unpacked `chromaprint-fpcalc-*\` folder in the project
root, then `PATH`, then the macOS package-manager prefixes. Without it the
check simply does not offer the search. `build_exe.bat` copies `fpcalc.exe`
next to the app like ffmpeg, and the GitHub Windows build fetches the pinned
v1.6.2 zip (SHA-256 checked, `Fetch fpcalc` in `build-player.yml`, `build-rc.yml` and
`build-tester.yml`; a new version needs its own hash in all three). macOS: not bundled,
`brew install chromaprint`.

## Signalsmith Stretch (the tempo of a tapped player)

A player whose sound goes through the 🎚 equalizer or a channel pair makes its
tempo itself, with the same Signalsmith Stretch that Qt's FFmpeg backend uses.
The headers are vendored in `player/audio/native/signalsmith/` (1.1.0, the
copy qtmultimedia 6.12 bundles, MIT) behind a small C door, `sstretch.cpp`.

- Windows: `player/audio/native/sstretch.dll` is in git. Rebuild it with
  `build_sstretch.bat` (MinGW-w64 g++ on PATH) after changing the C++.
- macOS / Linux: `build_app.sh` and `build_linux.sh` run
  `player/audio/native/build_sstretch.sh` (clang++ / g++), and so does the CI
  test job. From source, run it once yourself.

Without the library the tapped tempo falls back to a numpy stretch, a little
less clear.

## ffmpeg (analysis / loudness / silence)

ffmpeg is **not** in the repository — it's a 300 MB third-party build, so it is
gitignored and has to be fetched once per machine. Grab the *essentials* build
from <https://www.gyan.dev/ffmpeg/builds/> and either

- put it on `PATH`, or
- unpack it into the project root as it comes, e.g. `ffmpeg-9.0.2-essentials_build\`
  (a run from source takes any version, with several the newest; `build_exe.bat` copies
  only this one into a build), or
- drop a bare `ffmpeg.exe` into the project root.

`find_ffmpeg()` (shared/audio/audio_probes.py) checks `PATH` first, then next to the app /
.exe, then that unpacked folder, then the macOS package-manager prefixes.
Without it the library analysis, the loudness EQ and the silence detection stay
disabled; everything else runs.

For the packaged build `ffmpeg.exe` belongs next to `DanceSport-Planner-Player.exe`;
`build_exe.bat` copies it there after every build (from the project root, or
out of the unpacked essentials folder). PyInstaller deletes `dist\DanceSport-Planner-Player`
each time, so a build driven by `pyinstaller` directly needs that copy by hand.
On macOS
nothing is bundled — `brew install ffmpeg`. Note that `PATH` alone is **not**
enough there: a `.app` started from Finder or the Dock inherits launchd's
`/usr/bin:/bin:/usr/sbin:/sbin` and never sees `/opt/homebrew/bin`, so
`find_ffmpeg()` also probes `/opt/homebrew/bin`, `/usr/local/bin` and
`/opt/local/bin` directly.

## Error reports (GlitchTip)

The opt-in error reports (⚙ Settings → 🐞, `shared/error_reports.py`) need the
project's address, the DSN. It is not in the repository. It comes from
`DANCEPLAYLIST_ERROR_DSN`: in CI from the GitHub secret of that name, locally
from the environment or from a line in the git-ignored `.env` in the project root:

```
DANCEPLAYLIST_ERROR_DSN=https://<key>@app.glitchtip.com/<project>
```

A source run reads it from there. `dancesport.spec` bundles it into the build
as `error_report_dsn.txt`. A build without it offers no reports at all.
`tests.shared.test_error_reports.LiveServerTest` sends one real event (tagged
`test: unittest`). It runs only with `DANCEPLAYLIST_LIVE_TESTS=1` and an
address, and skips otherwise. In CI, tick *live_tests* when starting the
tests workflow by hand.

## What's excluded

The lite build leaves out the torch stack (`torch`, `transformers`,
`demucs`), so 🎙️ Demucs vocals and the 🧠 MERT sounds-alike index are hidden
there. Everything else — the librosa MFCC similarity, BPM detection, and the
full GUI — works. The FULL build bundles both; MERT downloads its weights
(~380 MB) the first time an index is built.
