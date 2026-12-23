# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build spec for the Dancesport Playlist Planner GUI.

One spec, two flavors (same split as requirements.txt vs requirements-full.txt):

  LITE (default, ~0.7 GB):
      .venv\\Scripts\\pyinstaller.exe dancesport.spec --noconfirm
      → dist\\DanceSport-Planner-Player\\DanceSport-Planner-Player.exe
      Core app only; the Demucs and MERT controls are hidden.

  FULL (~4 GB, adds the torch stack → 🎙️ Demucs vocals, 🧠 MERT):
      set DANCESPORT_BUILD=full  (PowerShell: $env:DANCESPORT_BUILD='full')
      .venv\\Scripts\\pyinstaller.exe dancesport.spec --noconfirm
      → dist\\DanceSport-Planner-Player-Full\\DanceSport-Planner-Player-Full.exe

  Or simply:  build_exe.bat  /  build_exe.bat full

macOS (same spec, run it ON a Mac — PyInstaller cannot cross-build):
      ./build_app.sh          → dist/DanceSport-Planner-Player.app
      ./build_app.sh full     → dist/DanceSport-Planner-Player-Full.app
      ./build_app.sh lite dmg → plus a DanceSport-Planner-Player.dmg to hand around
  The .app is built for the architecture of the Mac that builds it (no
  universal2: llvmlite/numba/soundfile have no universal wheels), and it keeps
  its data in ~/Library/Application Support/DanceSport-Planner-Player rather than inside
  the bundle — see planner.config._in_app_bundle.

MERT ships in the FULL flavor only: it runs on the torch Demucs already
brings, plus transformers. Its weights (~380 MB) download on first use.

The app keeps its database + JSON files NEXT TO the .exe (planner.config._app_dir
switches to the executable's folder when frozen), so audio_features.db,
gui_settings.json, the caches and the playlists\\ output all live in the dist
folder. PyInstaller empties that folder on every build, so a build stops while
such files are in it (tools/dev/dist_guard.py). To use the app for real, copy
the folder somewhere else. Model weights (htdemucs) are still downloaded on
first use into the user's cache, not bundled.
"""

import os
import sys

from PyInstaller.utils.hooks import collect_all

FLAVOR = os.environ.get("DANCESPORT_BUILD", "lite").strip().lower()
FULL = FLAVOR == "full"
PLAYER = FLAVOR == "player"
MACOS = sys.platform == "darwin"
app_name = ("DanceSport-Planner-Player-Full" if FULL else
            "DanceSport-Player" if PLAYER else "DanceSport-Planner-Player")
# What Finder, the Dock and the permission prompts show: the name the app gives
# itself (gui.dialogs.app_title). The bundle id below stays the old one, so a Mac
# keeps the permissions it already granted.
display_name = "DanceSport Player" if PLAYER else "DanceSport Planner & Player"
_flavor_caption = ("FULL (Demucs)" if FULL else
                   "PLAYER (no analysis stack)" if PLAYER else "LITE")
# Plain ASCII — PyInstaller prints this through a cp1252 Windows console.
print(f"Building the {_flavor_caption} flavor -> "
      f"dist{os.sep}{app_name}{'.app' if MACOS else ''}")

# Before anything is built: PyInstaller deletes the output folder further down.
sys.path.insert(0, SPECPATH)
from tools.dev.dist_guard import refuse_user_data  # noqa: E402

refuse_user_data(DISTPATH, app_name)

datas = []
binaries = []
hiddenimports = []

# Packages whose data files / dynamic submodules PyInstaller can't fully infer.
# librosa (+ its numba/sklearn/scipy/soundfile stack) is the important one.
collect_pkgs = [] if PLAYER else [
    "librosa",
    "numba",
    "llvmlite",
    "scipy",
    "soundfile",
    "audioread",
    "soxr",
    "pooch",
    "lazy_loader",
    "joblib",
    "msgpack",
    "decorator",
]
# 📝 The lyrics transcriber (planner/lyrics/transcriber.py), in every build:
# the player's library search finds what a title sings (Marcel, 2026-11-30:
# "make sure we can also use it in player build"). ctranslate2 and av carry
# native libraries, tokenizers a Rust extension, faster_whisper its own data files.
# A Mac runs whisper.cpp with Metal instead (pywhispercpp: the extension, the
# ggml/whisper dylibs and the Metal library inside them); av decodes for both.
WHISPER_PKGS = (["pywhispercpp", "av"] if MACOS
                else ["faster_whisper", "ctranslate2", "tokenizers", "av"])
collect_pkgs += WHISPER_PKGS
if FULL:
    # demucs ships the remote-model listing its weight download reads. torch
    # itself is handled by the pyinstaller-hooks-contrib torch hook.
    collect_pkgs += ["demucs"]

for _pkg in collect_pkgs:
    _d, _b, _h = collect_all(_pkg)
    datas += _d
    binaries += _b
    # A package's own test suite is never run from the .exe. scipy alone brings
    # ~20 MB of test fixtures along.
    hiddenimports += [_m for _m in _h if ".tests" not in _m]

# Read-only app resources that the code loads relative to its own folder.
datas += [("icon.ico", "."), ("icon.png", ".")]
# The pictures ⚙ Settings shows for each theme (shared/appearance/looks.py PREVIEW_DIR,
# rendered by tools/assets/theme_previews.py).
datas += [(os.path.join(SPECPATH, "assets", "themes", "*.png"),
           os.path.join("assets", "themes"))]
# Signalsmith Stretch, the tempo of a tapped player (player/audio/stretch_signalsmith.py
# loads it from player/audio/native/). The Windows DLL is in git; macOS and Linux
# build theirs in build_app.sh / build_linux.sh (build_sstretch.sh). Without it
# the tapped tempo falls back to the numpy stretch.
_sstretch = os.path.join(SPECPATH, "player", "audio", "native", {
    "win32": "sstretch.dll", "darwin": "libsstretch.dylib"}.get(sys.platform, "libsstretch.so"))
if os.path.isfile(_sstretch):
    binaries += [(_sstretch, os.path.join("player", "audio", "native"))]
# The manual as a PDF, English and German, for the app to open from its ❔
# menu. Built by tools/build_manual_pdf and not in git; a build without one
# has no manual in that language.
for _dest in (os.path.join("docs", "manual"), os.path.join("docs", "manual", "de")):
    _manual = os.path.join(SPECPATH, _dest, "manual.pdf")
    if os.path.isfile(_manual):
        datas += [(_manual, _dest)]
        print(f"Manual: {_dest}/manual.pdf bundled")
    else:
        print(f"NOTE: no {_dest}/manual.pdf, the build has no manual there "
              "(py -m tools.docs.build_manual_pdf)")
# 📝 The swear-word lists the lyrics checks read (planner/lyrics/text_checks.py
# finds them next to itself). Data files, which PyInstaller does not follow
# from an import; every build checks its transcripts against them.
datas += [(os.path.join(SPECPATH, "planner", "lyrics", "wordlists", "*.txt"),
           os.path.join("planner", "lyrics", "wordlists"))]
# 📝 The Whisper small model (~465 MB) in the planner builds, so they never
# download it at first use (Marcel). The build scripts fetch it into
# models/whisper-small, on a Mac the ggml file in models/whisper-small-ggml
# (tools/assets/fetch_whisper_model.py, transcriber.ENGINE);
# transcriber.model_dir finds it under _MEIPASS. The player build downloads it
# into the data folder after asking ("dont bundle model but download with a
# ask dialog"), and so does a planner build that was made without it.
WHISPER_DIR, WHISPER_FILE = (("whisper-small-ggml", "ggml-small.bin") if MACOS
                             else ("whisper-small", "model.bin"))
if not PLAYER:
    if os.path.isfile(os.path.join(SPECPATH, "models", WHISPER_DIR, WHISPER_FILE)):
        datas += [(os.path.join(SPECPATH, "models", WHISPER_DIR, "*"),
                   os.path.join("models", WHISPER_DIR))]
    else:
        print(f"NOTE: no models/{WHISPER_DIR}, the build downloads it at first use "
              "(py -m tools.assets.fetch_whisper_model)")
# The licence texts: the app's own MIT licence, the icons' (Icons8, Bootstrap,
# Twemoji), every bundled library's and the ElevenLabs voices'. MIT, CC-BY and
# the voices' terms want the notice in every copy, the .app included. The GPL
# and LGPL want their full text; the packages' own copies don't get bundled.
for _licence in ("LICENSE", "ICONS-LICENSE.txt", "THIRD_PARTY_LICENSES.md",
                 "speech/LICENSE-AUDIO.md", "licenses/GPL-2.0.txt",
                 "licenses/GPL-3.0.txt", "licenses/LGPL-2.1.txt",
                 "licenses/LGPL-3.0.txt", "licenses/PYTHON-LICENSE.txt"):
    datas += [(os.path.join(SPECPATH, _licence), "licenses")]
if FULL:
    # torch's own third-party libraries (pybind11, protobuf, sleef, ...): the
    # wheel keeps their texts in its dist-info, which the bundle leaves out.
    datas += [(os.path.join(SPECPATH, "licenses/TORCH-THIRD-PARTY.txt"), "licenses")]
    # Pillow stays in this flavor only, with a dozen C libraries of its own
    # (FreeType, libjpeg-turbo, zlib-ng, ...) named in its wheel's LICENSE.
    datas += [(os.path.join(SPECPATH, "licenses/PILLOW-LICENSE.txt"), "licenses")]
# A presenter theme's mark, resolved by player/presenter/presenter_theme.py relative to
# the repo root — so it has to land in the bundle under the same folder name.
# The wedding marks are a couple's names and stay out of git: a clone has none,
# and the theme then simply shows no mark. Where the folder does exist, they
# still go in only when asked (set DANCESPORT_WEDDING_MARKS=1), so an
# installer built for anyone else never carries them.
WEDDING_MARKS = os.environ.get("DANCESPORT_WEDDING_MARKS", "").strip() == "1"
_marks = os.path.join(SPECPATH, "assets", "hochzeit")
if WEDDING_MARKS and os.path.isdir(_marks):
    datas += [(os.path.join(_marks, "*.png"), os.path.join("assets", "hochzeit"))]
# The recorded dance announcements, one folder per language and voice. Missing
# ones only cost the hall the German clip or the announcement, so an
# incomplete set still builds. A folder without a clip in it is skipped too:
# PyInstaller fails on a pattern that matches nothing.
for _language in ("german", "english"):
    for _gender in ("female", "male"):
        _clips = os.path.join(SPECPATH, "speech", "announcements",
                              _language, _gender)
        if os.path.isdir(_clips) and any(n.endswith(".mp3")
                                         for n in os.listdir(_clips)):
            datas += [(os.path.join(_clips, "*.mp3"),
                       os.path.join("speech", "announcements",
                                    _language, _gender))]

# Finder wants .icns and refuses an .ico. Ship an icon.icns next to this spec
# for a crisp Dock icon (`sips -s format icns icon.png --out icon.icns`);
# without one PyInstaller converts the PNG itself when Pillow is installed.
if MACOS:
    app_icon = "icon.icns" if os.path.exists(os.path.join(SPECPATH, "icon.icns")) \
               else "icon.png"
else:
    app_icon = "icon.ico"

# Build-flavor marker: lets the app know which flavor it is at runtime
# (planner.config.build_flavor), so the GUI can hide the heavy AI features
# the lite exe doesn't bundle instead of showing dead "not installed" hints.
_flavor_file = os.path.join(SPECPATH, "build_flavor.txt")
with open(_flavor_file, "w", encoding="utf-8") as _f:
    _f.write("full" if FULL else "player" if PLAYER else "lite")
datas += [(_flavor_file, ".")]

# Which release this is (planner.version): the tag CI builds from, else
# VERSION in the code. The app shows it in the title bar and 🐞 error reports carry it, so
# a report names the build it came from. Into the build folder, like the DSN.
from planner.version import VERSION_FILE, build_version, numbers  # noqa: E402
VERSION = build_version()
VERSION_NUMBERS = ".".join(map(str, numbers(VERSION)))
os.makedirs(workpath, exist_ok=True)
_version_file = os.path.join(workpath, VERSION_FILE)
with open(_version_file, "w", encoding="utf-8") as _f:
    _f.write(VERSION)
datas += [(_version_file, ".")]
print(f"Version: {VERSION}")

# The same on the .exe itself (Properties → Details), where Windows wants
# numbers: 1.2.0 is file version 1.2.0.0, the full text is the product version.
exe_version_info = None
if sys.platform == "win32":
    _n = numbers(VERSION) + (0,)
    exe_version_info = os.path.join(workpath, "exe_version_info.txt")
    with open(exe_version_info, "w", encoding="utf-8") as _f:
        _f.write(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={_n}, prodvers={_n}, mask=0x3f, flags=0x0,
                    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('ProductName', {display_name!r}),
      StringStruct('FileDescription', {display_name!r}),
      StringStruct('ProductVersion', {VERSION!r}),
      StringStruct('FileVersion', {VERSION!r}),
      StringStruct('OriginalFilename', {app_name + '.exe'!r}),
    ])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])]),
  ])
""")

# 🐞 Where opt-in error reports go (shared.error_reports). Not in the source:
# the repository is public. CI passes it from a secret, a local build takes it
# from the git-ignored .env; a build with neither ships no address, and the app
# then offers no reports at all. Written into the build folder, not next to
# this spec, so the address never lands in the working tree.
ERROR_DSN = os.environ.get("DANCEPLAYLIST_ERROR_DSN", "").strip()
if not ERROR_DSN and os.path.exists(os.path.join(SPECPATH, ".env")):
    # Same reading as shared.error_reports.envFileValue, without importing
    # the app (planner.config resolves data folders on import).
    with open(os.path.join(SPECPATH, ".env"), encoding="utf-8") as _f:
        for _line in _f.read().splitlines():
            _name, _sep, _value = _line.partition("=")
            if _sep and _name.strip() == "DANCEPLAYLIST_ERROR_DSN":
                ERROR_DSN = _value.strip().strip("\"'")
if ERROR_DSN:
    os.makedirs(workpath, exist_ok=True)
    _dsn_file = os.path.join(workpath, "error_report_dsn.txt")
    with open(_dsn_file, "w", encoding="utf-8") as _f:
        _f.write(ERROR_DSN)
    datas += [(_dsn_file, ".")]

# The optional AI modules are imported lazily; keep the modules so the buttons
# exist, their heavy backends are flavor-gated (below). A player build shows
# none of those buttons, so it does not need the module pulled in by name —
# the GUI modules that import it at module scope still bring it along, and it
# imports fine with nothing behind it.
if not PLAYER:
    hiddenimports += ["planner.music.embeddings"]
if FULL:
    # 🧠 MERT's model code is downloaded with its weights and imported from the
    # Hugging Face cache, so PyInstaller never sees what it imports. These are
    # its imports, at the pinned revision (planner.music.embeddings._MERT_REVISION).
    hiddenimports += ["transformers.models.hubert.modeling_hubert",
                      "transformers.models.wav2vec2.feature_extraction_wav2vec2",
                      "transformers.modeling_outputs"]

# planner.i18n loads a language's catalog by name (importlib), which PyInstaller
# cannot follow — without this every build falls back to English. One module per
# language in planner.i18n.LANGUAGES, English excepted (it has no catalog).
hiddenimports += ["planner.i18n.lang_de", "planner.i18n.lang_es", "planner.i18n.lang_nl",
                  "planner.i18n.lang_ru"]

# Never pull these in — a second ML framework in any flavor, plus
# general build hygiene. (PyInstaller follows even the lazy function-level
# imports in planner.music.vocals/planner.music.embeddings, so the optional backends must be
# excluded explicitly in the lite flavor.)
excludes = [
    "tensorflow", "tensorboard", "keras", "jax", "flax", "clang",
    "torchvision", "timm",
    "skimage", "matplotlib", "IPython", "notebook", "pytest",
    # 28 MB nobody imports: librosa reaches for sklearn only in decompose() and
    # segment(), and the app calls neither (load, get_duration, beat, feature,
    # onset, util.localmax). joblib is NOT in here — librosa.beat needs it.
    "sklearn",
    # 49 MB that only faster-whisper's VAD filter imports, and the lyrics
    # transcriber runs with the VAD off (planner/lyrics/transcriber.py).
    "onnxruntime",
]
if not sys.platform.startswith("linux"):
    # Only the Linux wake lock speaks D-Bus (shared.audio.playback._awake_linux);
    # its import is inside a function, which PyInstaller follows anyway.
    excludes += ["PySide6.QtDBus"]
if PLAYER:
    # The player build runs prepared playlists and never analyses anything, so
    # the entire librosa stack goes — 215 MB of the 483 MB lite build, and by
    # far the biggest single win here. Nothing breaks: every import of these is
    # either try/except-guarded (planner.music.analysis's HAS_NUMPY / HAS_LIBROSA,
    # planner.music.audio_cache's HAS_NUMPY, planner.music.similarity) or inside a function that this build never reaches,
    # so the similarity subsystem simply reports itself unavailable.
    #
    # numpy STAYS. The three features a player build must keep are loudness
    # (ffmpeg ebur128), tempo/pitch (Qt's own media backend) and the Paso Doble
    # highlight detection — and that last one computes its RMS envelope with
    # numpy after decoding through ffmpeg (shared.audio.audio_probes._rms_envelope).
    excludes += ["librosa", "numba", "llvmlite", "scipy", "soundfile", "soxr",
                 "audioread", "pooch", "lazy_loader", "joblib", "msgpack",
                 "decorator"]
    # ssl stays: the 📝 speech model is downloaded over HTTPS, and with it the
    # 🔔 update check and the 🐞 error reports are there too.
if not FULL:
    # The torch stack only exists in the full flavor. (sympy is a torch
    # dependency, so it must stay IN when FULL.)
    excludes += ["torch", "torchaudio", "demucs", "sympy", "transformers"]
    # Demucs pulls its weights through huggingface_hub, which lands on hf_xet
    # (9 MB) + PIL (13 MB, via a TYPE_CHECKING import) + safetensors. The lite
    # flavor hides the 🎙 vocals button outright, so none of it can ever run,
    # and planner.music.vocals imports torch inside a function — it still imports fine
    # without any of them. huggingface_hub itself stays: faster_whisper.utils
    # imports it at module level, even for the bundled model it never downloads.
    excludes += ["hf_xet", "safetensors", "PIL"]

a = Analysis(
    ["dancesport_gui.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

# ── Trimming what the app provably never opens ───────────────────────────────
# Qt's software OpenGL renderer (Mesa llvmpipe) is a 20 MB fallback for machines
# with no GL driver — it is loaded by Qt Quick / QOpenGLWidget, and this app is
# QtWidgets throughout (the raster engine).
_DROP_BINARIES = {"opengl32sw.dll"}

# The player build is QtWidgets and audio only, so three more groups of Qt go.
# The av*/swresample DLLs are NOT among them — that is Qt's own media backend,
# i.e. playback, the tempo fader and the pitch-preserving time stretch.
if PLAYER:
    _DROP_BINARIES |= {
        # PDF rendering, reached only by the printed running order — a control
        # the player build hides (MainWindow.player_build_hidden,
        # gui/window/main_deck_setup.py).
        "qt6pdf.dll",
        # Qt Quick / QML: pulled in for QML video output. This app has no video
        # and draws every widget through the raster engine.
        "qt6quick.dll", "qt6qml.dll", "qt6qmlmodels.dll", "qt6qmlmeta.dll",
    }

# The languages the announcements are made in. Qt ships 124 .qm files, ~7 MB,
# for the text of its own dialogs; every other language is dead weight in a
# German tournament hall.
_KEEP_LANGS = ("_de.qm", "_en.qm")


def _keep_binary(dest):
    return os.path.basename(dest).lower() not in _DROP_BINARIES


def _keep_data(dest):
    parts = dest.replace("\\", "/").lower().split("/")
    if "tests" in parts:          # scipy/numpy test fixtures, ~20 MB
        return False
    if dest.endswith(".qm"):
        return dest.endswith(_KEEP_LANGS)
    return True


a.binaries = [entry for entry in a.binaries if _keep_binary(entry[0])]
a.datas = [entry for entry in a.datas if _keep_data(entry[0])]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=app_name,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,          # GUI app — no console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=app_icon,
    version=exe_version_info,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=app_name,
)

if MACOS:
    # Wrap the one-folder build into a real .app so it can be double-clicked and
    # dragged to /Applications. The usage strings are the text macOS shows in
    # its permission prompts — without them the app is KILLED instead of asked
    # about. Removable volumes is the one that matters here: the music library
    # and the 🧳 venue bundle both live on a stick. Desktop / Downloads /
    # Network volumes take the same NS…UsageDescription form if a library ends
    # up there.
    app = BUNDLE(
        coll,
        name=f"{app_name}.app",
        icon=app_icon,
        bundle_identifier="de.marcelkb.danceplaylist",
        info_plist={
            "CFBundleName": app_name,
            "CFBundleDisplayName": display_name,
            # Numbers only, as macOS wants them; the full text is in the app.
            "CFBundleShortVersionString": VERSION_NUMBERS,
            "CFBundleVersion": VERSION_NUMBERS,
            # What the av wheel needs (requirements.txt), every flavor bundles it.
            "LSMinimumSystemVersion": "14.0",
            "NSHighResolutionCapable": True,
            "NSRemovableVolumesUsageDescription":
                f"{display_name} reads your music from external drives and writes "
                "the venue bundle to a USB stick.",
            "NSDocumentsFolderUsageDescription":
                f"{display_name} reads your music library and writes the generated "
                "playlists.",
        },
    )
