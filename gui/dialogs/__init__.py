#!/usr/bin/env python3
"""Dialogs, shared widgets and small helpers of the Dancesport Playlist Planner GUI.

Extracted from dancesport_gui.py (light split): the splash/busy dialogs, the
Similar-Tracks / AI-suggestions / duplicate dialogs, the
settings dialog + gui_settings.json / autosave persistence, the shared
palette + table-column constants, the drag-enabled result table, the drop
zone and helpers (toasts, tooltips, open-in-player/folder).
"""

import logging
import os
import sys
from pathlib import Path

from PySide6.QtCore import QProcess, QSize, QStandardPaths, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy

import planner.config
from planner.playing.play_sets import migrate_play_sets

log = logging.getLogger("dancesport.gui")

# Only what this module uses itself. The big-module split left a re-export of
# all 47 gui.common names here, which gave the same primitive two import paths
# and made gui.dialogs look like the owner of code it does not own; callers now
# import from gui.common, and the dialog classes below stay because the split
# moved them out from under names that were already gui.dialogs'.
# (gui.common/dialog modules never import gui.dialogs at their top, so there is
# no cycle; the ones split out of this file import it at their end.)
from gui.dialogs.ai_dialogs import (  # noqa: F401
    AiPlaylistDialog,
    AiSuggestDialog,
)
from gui.dialogs.ai_transcript import AiTranscriptDialog  # noqa: F401
from gui.dialogs.autosave import (  # noqa: F401 (moved; kept importable here)
    _autosave_backup_path,
    _prune_kept_copies,
    _rotate_autosave_backups,
    autosave_kept_path,
    keep_autosave_copy,
    load_autosave,
    save_autosave,
    validate_env,
)
from gui.dialogs.duplicate_dialog import DuplicateResolveDialog  # noqa: F401
from gui.dialogs.export_dialogs import (  # noqa: F401 (moved; kept importable here)
    M3uDropDialog,
    PrintExportDialog,
    UsbBundleFolderDialog,
    UsbExportDialog,
    _M3uDroppedList,
    _M3uOnlyDropZone,
)
from gui.dialogs.similar_dialog import SimilarTracksDialog  # noqa: F401
from gui.window.session_env import ALL_DECK_KEYS, WISH_KEYS
from planner import i18n
from planner.settings_defaults import DEFAULTS
from planner.store import JsonStore
from planner.version import DEV
from shared.appearance import looks
from shared.audio.playback import channel_pairs, device_id
from shared.stores import read_settings

# ─────────────────────────────────────────────────────────────────────────────
# Settings (persisted paths + global-search opt-in)
# ─────────────────────────────────────────────────────────────────────────────
# 🏆 The tournament tree (folders of .m3u files). Its own file for the same
# reason: it is the operator's filing of the weekend, not playlist content, and
# it must not be rolled back by an undo on a deck.
TOURNAMENTS = JsonStore("tournaments.json", note="starting with an empty tree")


def _home_dir(loc, name: str) -> Path:
    """The machine's own Music / Documents folder.

    Qt is asked first because it follows a folder the user (or OneDrive) has
    moved elsewhere; ~/<name> is the fallback when it has nothing to say.
    """
    try:
        p = QStandardPaths.writableLocation(loc)
    except Exception:
        p = ""
    return Path(p) if p else Path.home() / name


def _user_music_dir() -> Path:
    return _home_dir(QStandardPaths.StandardLocation.MusicLocation, "Music")


def user_docs_dir() -> Path:
    return _home_dir(QStandardPaths.StandardLocation.DocumentsLocation, "Documents")


def default_library_dir() -> Path:
    """Favorites library default: the planner's music folder when it exists,
    else this machine's own Music folder."""
    if planner.config.MUSIC_DIR.exists():
        return planner.config.MUSIC_DIR
    return _user_music_dir()


def _default_global_dir() -> Path:
    """Whole-repo default: the library's parent when it exists, else this
    machine's own Music folder."""
    parent = default_library_dir().parent
    return parent if parent.exists() else _user_music_dir()


def default_save_dir() -> Path:
    """Default folder for the 'Save as M3U…' file chooser (the user's
    Documents), used until the user picks somewhere else."""
    return user_docs_dir()


# Where each configured folder lands when it isn't there: a drive letter that
# moved, a stick left at home, or simply a second machine that never had the
# path this file was written on. Music for anything holding music, Documents
# for anything holding playlists.
PATH_FALLBACKS = {
    "library_dir": _user_music_dir,
    "global_dir": _user_music_dir,
    "save_dir": user_docs_dir,
    "playlist_dir": user_docs_dir,
    "reference_path": _user_music_dir,
}

# Folders that get no stand-in. Learning walks every folder below the playlist
# folder, so Documents standing in for it was a walk through all of Documents
# (every repo and venv in it). A missing one teaches nothing until it is back.
# Its PATH_FALLBACKS entry stays: it names the stand-in older versions set,
# which is undone on the next start.
NO_STAND_IN = {"playlist_dir"}


# Where the real folder went while a fallback stands in for it: setting key →
# the path that was configured before. Written into gui_settings.json like any
# other setting, so an unplugged drive survives a restart and is put back the
# moment it is plugged in again.
PATHS_OFFLINE = "paths_offline"


def apply_path_fallbacks(s: dict) -> dict:
    """Point every configured folder that does not exist at its fallback, and
    put the real one back as soon as it is there again.

    A settings file travels — between machines, and between a drive being
    plugged in and not. Rather than let the app come up on five dead paths (an
    empty library, a save dialog that opens nowhere), each one falls back to a
    folder this machine actually has, while the configured path is kept aside
    under `paths_offline`. A folder picked by hand in the meantime is a real
    decision and wins: the memory is dropped and nothing gets put back.
    Modifies and returns `s`.
    """
    offline = s.get(PATHS_OFFLINE)
    offline = dict(offline) if isinstance(offline, dict) else {}
    for key, fallback in PATH_FALLBACKS.items():
        configured = str(s.get(key) or "").strip()
        remembered = str(offline.get(key) or "").strip()
        alt = fallback()
        # Asked before "is the old one back": a pick made while the drive was
        # away must win even when the drive is plugged in by the next start.
        if (remembered and configured and configured != str(alt)
                and Path(configured).is_dir()):
            # Not the stand-in any more: picked by hand, so stop waiting.
            log.info("📁 Folder picked by hand — forgetting the old one\n"
                     "setting: %s\n"
                     "now: %s\n"
                     "forgotten: %s", key, configured, remembered)
            offline.pop(key, None)
            continue
        if remembered and Path(remembered).is_dir():
            log.info("📁 The folder is back — using it again\n"
                     "setting: %s\n"
                     "stood in: %s\n"
                     "back to: %s", key, configured or "—", remembered)
            s[key] = remembered
            offline.pop(key, None)
            continue
        if key in NO_STAND_IN:
            if remembered and configured == str(alt):
                log.info("📁 Stand-in folder dropped, the configured one waits\n"
                         "setting: %s\n"
                         "dropped: %s\n"
                         "back to: %s", key, configured, remembered)
                s[key] = remembered
                offline.pop(key, None)
            continue
        if configured and Path(configured).is_dir():
            continue
        if not alt.is_dir():
            continue        # nothing better to offer — keep what is configured
        log.info("📁 Configured folder is not there — falling back\n"
                 "setting: %s\n"
                 "configured: %s\n"
                 "using: %s", key, configured or "—", alt)
        if configured:
            offline.setdefault(key, configured)
        s[key] = str(alt)
    if offline:
        s[PATHS_OFFLINE] = offline
    else:
        s.pop(PATHS_OFFLINE, None)
    return s


def forget_offline(s: dict, edited: dict) -> dict:
    """Drop the remembered folder of every path the operator set in ⚙ Settings.

    `apply_path_fallbacks` sees a pick only when it differs from the stand-in;
    picking exactly the stand-in (Music, Documents) looked like no pick, and
    the old folder came back over it once it was there again. The edit itself
    is the decision. Modifies and returns `s`."""
    offline = s.get(PATHS_OFFLINE)
    if not isinstance(offline, dict):
        return s
    offline = {k: v for k, v in offline.items() if k not in edited}
    if offline:
        s[PATHS_OFFLINE] = offline
    else:
        s.pop(PATHS_OFFLINE, None)
    return s


# Settings without a default in load_settings whose readers still need one type.
SETTING_TYPES = {"column_order": dict, "master_volume": float, "cartwall_volume": float}


def _kind(value) -> type:
    """The type a setting is checked against: a bool is no number, an int and
    a float are the same number."""
    if isinstance(value, bool):
        return bool
    if isinstance(value, (int, float)):
        return float
    return type(value)


def _drop_mistyped(s: dict, defaults: dict) -> None:
    """Put back the default for every stored value of the wrong type, in place.

    The file travels (hand edits, another version, a venue pack from another
    machine), and a list where the window wants a dict or a string where it
    wants a number stopped the window constructor, so the app did not start
    until the file was repaired by hand (review 7.D)."""
    for key in list(s):
        # The keys filled above first, then the shared table every `setting()`
        # reader falls back to (the play values: fade_secs, pause_secs, …).
        want = (_kind(defaults[key]) if key in defaults
                else _kind(DEFAULTS[key]) if key in DEFAULTS
                else SETTING_TYPES.get(key))
        if want is None or _kind(s[key]) is want:
            continue
        log.warning("⚠️ Setting has the wrong type, using the default\n"
                    "setting: %s\n"
                    "stored: %r", key, s[key])
        if key in defaults:
            s[key] = defaults[key]
        else:
            del s[key]


def load_settings() -> dict:
    """Read gui_settings.json, falling back to sensible per-machine defaults."""
    s = {
        "library_dir": str(default_library_dir()),
        "global_dir": str(_default_global_dir()),
        "save_dir": str(default_save_dir()),
        "playlist_dir": str(planner.config.PLAYLIST_DIR),
        "reference_path": str(default_library_dir()),
        # Extra folders 🧭 Fix paths searches when a playlist comes from
        # another PC — empty until the operator names one.
        "remap_paths": [],
        # Columns ticked away per kind of list ("playlist" / "wishlist" /
        # "party") — header right-click. Empty: every list shows them all.
        "hidden_columns": {},
        # …and the width each column was dragged to, per kind. Empty: the
        # seeded defaults. Title is not in here — it takes what is left over.
        "column_widths": {},
        "short_dances": {},
        # The 🎼 library pane keeps the same two choices, but as ONE setting
        # each — it is a single pane, not one list per kind.
        "library_hidden_columns": [],
        "library_short_dances": False,
        "library_date_only": False,
        "library_folder_view": False,
        "global_search": False,
        # 🏷 Titles without a class tag stay in generation unless ticked.
        "exclude_no_class": False,
        # ⛶ The fullscreen clock without its date: "20:45:12".
        "clock_time_only": DEFAULTS["clock_time_only"],
        # 📐 Auto / Normal / Compact — see gui.screen_mode.
        "screen_mode": "auto",
        "preview_player": DEFAULTS["preview_player"],
        # ▸ Advanced on the 🔊 Sound & player tab: left open or folded.
        "sound_advanced_open": DEFAULTS["sound_advanced_open"],
        # Where the master player is docked — see PLAYER_LAYOUT_CHOICES.
        "player_layout": "panel",
        # A double-click CUES the title by default — the desk is a tournament
        # until a party list says otherwise, and there the music starts on ⏯.
        "dblclick_plays": DEFAULTS["dblclick_plays"],
        # 📂 …and while planning, in 📚 the library and the dialogs, does
        # nothing until asked to (see gui.common, DBLCLICK_ACTIONS): the OS
        # player is Apple's Music app on a Mac, which nobody asked for.
        "dblclick_action": "nothing",
        # ↩ Pick a title up where it was left. Off by default: a heat is danced
        # from the top, so the one player starting a title in its middle is a
        # surprise nobody asked for until they ask for it.
        "remember_pos": DEFAULTS["remember_pos"],
        # 🎙 The announcement in both recorded voices, taking turns, and
        # without the heat number until ⚙ Settings asks for it.
        "announce_voice": DEFAULTS["announce_voice"],
        "announce_heat": DEFAULTS["announce_heat"],
        # 📣 …naming the bare dance, not opening with "Nächster Tanz".
        "announce_lead": DEFAULTS["announce_lead"],
        # 🔢 …and naming the dance, not just the heat (a practice evening).
        "announce_heat_only": DEFAULTS["announce_heat_only"],
        # 🗣 …named over the first bars, not into a silence before them.
        "announce_wait": DEFAULTS["announce_wait"],
        # 🔇 Hand the sound device back when nothing is playing. Off by
        # default: it costs the click a sound card makes when the next title
        # re-opens it, which is only worth paying if the hiss is audible.
        "release_audio_idle": DEFAULTS["release_audio_idle"],
        # 🔕 The OS's own dings off the shared sound card while the evening
        # runs (Playing mode, or anything audible) — see player.audio.system_sounds.
        "mute_system_sounds": DEFAULTS["mute_system_sounds"],
        # ⏩ The music's tempo, pitch kept (player.audio.stretch_engines):
        # Qt's own, or the app's Signalsmith / Rubber Band for every title.
        # The key's old name stays: settings files already carry it.
        "tapped_tempo_engine": "qt",
        # ☀ A tournament runs for hours without anyone touching the desk —
        # the screensaver stays off while music plays or the presenter is up.
        "keep_awake": DEFAULTS["keep_awake"],
        # 🎵 Check-music thresholds (Settings → Checks tab)
        "check_min_play_secs": 105,   # ⏱ too short at or below (1:45)
        "check_max_play_secs": 240,   # ⏳ too long above (4:00, opt-in check)
        "check_tempo_dev_pct": DEFAULTS["check_tempo_dev_pct"],    # ⚡ measured-vs-label tolerance
        "check_noise_floor_db": -50,  # 🔇 hissy above this floor (opt-in check)
    }
    defaults = dict(s)
    data = read_settings()
    if isinstance(data, dict):
        # Keep EVERY persisted key (play settings, pause music, loudness
        # toggle, library column order, …) — the defaults above only fill
        # gaps. A whitelist here used to silently drop all of those.
        s.update(data)
        _drop_mistyped(s, defaults)
        # 📂 The double-click checkbox became a choice (dblclick_action).
        if data.get("dblclick_external") and "dblclick_action" not in data:
            s["dblclick_action"] = "external"
        # 🏷 Edit MP3 tag and Edit DB information became the one Edit tags.
        if s.get("dblclick_action") in ("mp3", "db"):
            s["dblclick_action"] = "tags"
    migrate_column_settings(s)
    migrate_play_sets(s)
    return apply_path_fallbacks(s)


def audio_output_choices() -> list[tuple[str, str]]:
    """🔊 Every output the operating system lists: (hex of its id, its name)."""
    try:
        from PySide6.QtMultimedia import QMediaDevices
    except ImportError:
        return []
    return [(device_id(d).hex(), d.description())
            for d in QMediaDevices.audioOutputs()]


def audio_output_pairs() -> dict[str, int]:
    """🔀 How many stereo pairs each output carries (hex of its id → count):
    more than one on a card Windows lists as ONE multichannel device."""
    try:
        from PySide6.QtMultimedia import QMediaDevices
    except ImportError:
        return {}
    return {device_id(d).hex(): channel_pairs(d)
            for d in QMediaDevices.audioOutputs()}


# Bumped when a column is added to the decks or the library: the column ticks,
# widths and the library's order are saved by column INDEX.
COLUMNS_VERSION = 12

# The column each version added: (its index in the decks, in the library —
# None where that side got none).
# v2 ★ Rating, v3 Custom, v4 File name, v5 Album, v6 Comment, v7 Plays in the
# decks, v8 Plays in the library, v9 Created, v10 Modified, v11 Year (library only),
# v12 🧒 Kids in both.
ADDED_COLUMNS = {2: (9, 10), 3: (10, 11), 4: (11, 12), 5: (12, 13), 6: (13, 14),
                  7: (14, None), 8: (None, 15), 9: (None, 16), 10: (None, 17),
                  11: (None, 18), 12: (15, 19)}


def migrate_column_settings(s: dict) -> dict:
    """Bring column choices saved for an older column set up to date, in place.

    Each version added one column: in the decks in front of ↺ (which moves
    one up and stays last), in the library at the end. Every saved deck index
    from the new one on shifts one up, and the new column starts hidden —
    Marcel wanted ★ and Custom out of the way until asked for. A saved library
    order lists exactly the old columns, and one that doesn't list them all
    is thrown away whole, so the new column is appended to it."""
    try:
        version = max(int(s.get("columns_version") or 1), 1)
        for step in range(version + 1, COLUMNS_VERSION + 1):
            _add_column(s, *ADDED_COLUMNS[step])
    except (TypeError, ValueError, AttributeError, OverflowError) as exc:
        # A hand-edited value that names no column (Infinity is one too):
        # the saved layout goes
        # back to the defaults instead of the app failing to start.
        log.warning("⚠️ Saved column layout unreadable, using the defaults\n"
                    "error: %s", exc)
        for key in COLUMN_KEYS:
            s.pop(key, None)
        version = COLUMNS_VERSION
    s["columns_version"] = max(version, COLUMNS_VERSION)
    return s


# The settings migrate_column_settings rewrites by column index.
COLUMN_KEYS = ("hidden_columns", "column_widths", "column_order",
                "library_hidden_columns", "library_columns")


def _add_column(s: dict, added: int | None, lib_added: int | None) -> None:
    """One step of migrate_column_settings."""
    if added is not None:
        _add_deck_column(s, added)
    if lib_added is None:
        return
    lib_hidden = [int(c) for c in s.get("library_hidden_columns") or []]
    s["library_hidden_columns"] = sorted(set(lib_hidden) | {lib_added})
    order = s.get("library_columns")
    if isinstance(order, list) and sorted(int(c) for c in order) == list(range(lib_added)):
        s["library_columns"] = [int(c) for c in order] + [lib_added]


def _add_deck_column(s: dict, added: int) -> None:
    """The decks' half of a migrate_column_settings step."""
    def shift(c):
        c = int(c)                  # JSON keys of the widths come back as str
        return c + 1 if c >= added else c

    hidden = s.get("hidden_columns")
    if isinstance(hidden, dict):
        s["hidden_columns"] = {kind: sorted({shift(c) for c in cols} | {added})
                               for kind, cols in hidden.items()}
    widths = s.get("column_widths")
    if isinstance(widths, dict):
        s["column_widths"] = {kind: {str(shift(c)): w for c, w in (ws or {}).items()}
                              for kind, ws in widths.items()}
    # A dragged deck order names every column once (one that doesn't is
    # ignored), so the new column goes in front of ↺, which stays last.
    orders = s.get("column_order")
    if isinstance(orders, dict):
        s["column_order"] = {kind: [shift(c) for c in order][:-1] + [added, added + 1]
                             if isinstance(order, list) and len(order) == added + 1
                             else order
                             for kind, order in orders.items()}


# ─────────────────────────────────────────────────────────────────────────────
# App mode — which side of the app this install is for
# ─────────────────────────────────────────────────────────────────────────────
APP_MODES = ("planner", "player", "both")
DEFAULT_APP_MODE = "both"
# One-shot settings key: set when the first start picked player-only, consumed
# by MainWindow._apply_player_first_start.
PLAYER_FIRST_START = "player_first_start"
# One-shot settings key: set by the first start's app mode, consumed by
# ensure_library_dir right after it.
ASK_LIBRARY_DIR = "ask_library_dir"

# (key, caption, what it means) — shared by the first-start dialog and the
# ⚙ Settings combo so the two can never describe a mode differently.
APP_MODE_CHOICES = (
    ("both", "🎛  Both — plan and play",
     "The full app: build playlists at home, run them at the tournament."),
    ("planner", "📝  Planner only",
     "Build and curate playlists. The tournament floor's playing panel, "
     "its timed play / announcements and the 🎛 cartwall stay hidden."),
    ("player", "▶  Player only",
     "Run prepared playlists at the venue. Everything that generates or "
     "checks a playlist stays hidden."),
)


def app_mode_of(settings: dict) -> str:
    """The stored mode, or 'both' for anything unrecognised — a settings file
    written before this option existed simply has every side switched on.

    A player-only BUILD overrules the setting: that .exe ships without the
    librosa analysis stack, so the planning half could not generate anything
    even if a settings file carried over from another install asked for it."""
    if planner.config.player_build():
        return "player"
    mode = settings.get("app_mode")
    return mode if mode in APP_MODES else DEFAULT_APP_MODE


def app_title(mode: str, version: str = "") -> str:
    """Product name for a mode: each side names itself, both name both. A
    build adds its version (planner.version), so a screenshot of a problem
    says which release it is; a source run ("dev") stays without."""
    name = {"planner": "DanceSport Planner",
            "player": "DanceSport Player"}.get(mode, "DanceSport Planner & Player")
    return f"{name} {version}" if version and version != DEV else name


# ── 🔊 Audio backend ─────────────────────────────────────────────────────────
# Which engine Qt plays through. FFmpeg is Qt's own and the default everywhere,
# Windows included: Windows Media Foundation announces media oddly (see
# dancesport_gui.py) and a pitch change costs a longer gap. WMF stays on the
# list — it is the OS's own engine and the one to fall back to if FFmpeg ever
# stumbles on a file — and it played correctly on Qt 6.10.2, but on 6.11.1 it
# cuts a track a second in, so a version bump has to be tested
# with this set to "windows". "auto" leaves the choice to Qt (AVFoundation on
# macOS, gstreamer on Linux).
MEDIA_BACKENDS = ("auto", "windows", "ffmpeg")
# (key, caption) per platform — the Windows backend exists ONLY on Windows;
# naming it elsewhere leaves the app with no audio at all.
MEDIA_BACKEND_CHOICES = (
    (("ffmpeg", "🎬  FFmpeg — Qt's own engine (default)"),
     ("windows", "🪟  Windows Media Foundation — the OS's own"))
    if sys.platform == "win32" else
    (("auto", "🔊  Automatic — whatever this system uses (default)"),
     ("ffmpeg", "🎬  FFmpeg — Qt's own engine")))

# (player.audio.stretch_engines key, caption): the music's tempo, pitch kept.
# Every platform: Rubber Band wherever its ffmpeg has the filter.
# The first one is the default.
TEMPO_ENGINE_CHOICES = (
    ("qt", "▶  Qt (standard) — Qt's own stretch, stutters briefly when the tempo changes (default)"),
    ("signalsmith", "〰  Signalsmith — the app's own, a tempo change without a gap"),
    ("rubberband", "🎼  Rubber Band — through ffmpeg, crisp beats, more CPU"),
)


# (planner.playlist.m3u.M3U_FORMATS key, caption) — what 'Save as M3U' and the exports write.
M3U_FORMAT_CHOICES = (
    ("utf-8", "UTF-8 (.m3u) — default"),
    ("utf-8-sig", "UTF-8 with BOM (.m3u) — for Windows tools that guess ANSI"),
    ("m3u8", "UTF-8 (.m3u8) — the encoding named in the extension"),
)


PLAYER_LAYOUT_CHOICES = (
    ("panel", "◧  Beside the playlists — at the head of the ▶ Playing panel",
     "The player card stands in the left panel, above the timed-play "
     "controls."),
    ("wide", "▤  Above the playlists — one wide strip over the decks",
     "The same player, laid out along the width above the decks — the shape "
     "a DJ desk uses. It shows in ▶ Playing mode."),
)


# ── 🎨 Look: theme + accent ───────────────────────────────────────────────────
# The dark theme is derived from the light colours rather than listed as a
# second palette — shared/appearance/theme.py says how and why. Both settings are read once at
# start-up, so changing either offers a restart. The 🎨 looks (shared/appearance/looks.py)
# are listed after these two, in sections of their own.
THEME_CHOICES = (
    ("light", "☀  Light (default)",
     "White decks, dark text: the look every colour in the app was picked for."),
    ("dark", "🌙  Dark",
     "The same colours put through a lightness flip, so a warning stays red "
     "and the ▶ player panel — dark already — is left as it is."),
)


class ThemePreview(QLabel):
    """A theme's picture: 1:1 where it fits, scaled down where it does not —
    never up, which would blur the very text it is there to show."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pix = QPixmap()
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.setMinimumSize(480, 272)

    def show_theme(self, key: str) -> None:
        path = looks.preview_path(key)
        self.pix = QPixmap(str(path)) if path.exists() else QPixmap()
        if self.pix.isNull():
            self.setText(i18n.t("No preview picture for this theme."))
            return
        # Rendered at this screen's scale, so one image pixel per screen pixel.
        self.pix.setDevicePixelRatio(self.devicePixelRatioF())
        self.updateGeometry()
        self._fit()

    def sizeHint(self) -> QSize:
        if self.pix.isNull():
            return super().sizeHint()
        return self.pix.deviceIndependentSize().toSize()

    # Scaled down to the width, the picture is shorter too — so is the label,
    # or the blurb below it would hang under an empty band.
    def hasHeightForWidth(self) -> bool:
        return not self.pix.isNull()

    def heightForWidth(self, width: int) -> int:
        if self.pix.isNull():
            return super().heightForWidth(width)
        size = self.pix.deviceIndependentSize()
        scale = min(1.0, width / size.width())
        return max(self.minimumHeight(), round(size.height() * scale))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit()

    def _fit(self) -> None:
        if self.pix.isNull():
            return
        size = self.pix.deviceIndependentSize()
        if size.width() <= self.width() and size.height() <= self.height():
            self.setPixmap(self.pix)
            return
        ratio = self.pix.devicePixelRatio()
        fitted = self.pix.scaled(
            QSize(self.width(), self.height()) * ratio,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation)
        fitted.setDevicePixelRatio(ratio)
        self.setPixmap(fitted)


def media_backend_of(settings: dict) -> str:
    """The configured audio backend, or this platform's default for anything
    unrecognised (a settings file written before the option existed)."""
    default = "ffmpeg" if sys.platform == "win32" else "auto"
    choice = str(settings.get("media_backend") or "").strip().lower()
    return choice if choice in MEDIA_BACKENDS else default


def tempo_engine_of(settings: dict) -> str:
    """The chosen tempo engine for the music, Qt's own for anything
    unrecognised (a settings file written before the option existed)."""
    choice = str(settings.get("tapped_tempo_engine") or "").strip().lower()
    keys = [key for key, _caption in TEMPO_ENGINE_CHOICES]
    return choice if choice in keys else keys[0]


def media_backend_env(settings: dict) -> str:
    """What QT_MEDIA_BACKEND has to say for that choice — "" meaning: don't set
    it, let Qt pick. Read once at startup; Qt loads the backend plugin the first
    time something plays and never looks at the variable again."""
    choice = media_backend_of(settings)
    return "" if choice == "auto" else choice


def apply_media_backend(settings: dict) -> str:
    """Put that choice into the environment and report what Qt will use. Must
    run before the first title plays — see `media_backend_env`."""
    want = media_backend_env(settings)
    if want:
        os.environ["QT_MEDIA_BACKEND"] = want
    else:
        os.environ.pop("QT_MEDIA_BACKEND", None)
    return want


def restart_command() -> tuple:
    """(program, arguments) that starts this app again exactly as it was
    started. A frozen build IS the program; from source the interpreter is, and
    the script it ran is the first argument."""
    if getattr(sys, "frozen", False):
        return sys.executable, list(sys.argv[1:])
    return sys.executable, list(sys.argv)


def restart_app() -> bool:
    """Launch a fresh instance, detached from this one, and report whether it
    started. The caller closes this window afterwards — never before, or a
    cancelled close leaves two apps fighting over the audio device."""
    return start_detached(*restart_command())


def start_detached(prog: str, args: list) -> bool:
    """Start `prog` apart from this process, so it outlives the app, and
    report whether it started."""
    try:
        ok = QProcess.startDetached(prog, args, os.getcwd())
    except Exception as exc:
        log.error("🔄 Could not restart the app\n"
                  "program: %s\n"
                  "error: %s", prog, exc)
        return False
    log.info("🔄 Restarting the app\n"
             "program: %s\n"
             "args: %s\n"
             "started: %s", prog, args, ok)
    return bool(ok)


def warmup_name(mode: str) -> str:
    """What the 🤸 panel is called. Warming up ('Eintanzen') and running a party
    are the same flat list, but 'Eintanzen' is a tournament-preparation word — a
    player-only install never prepares one, it only plays the party."""
    return "Party" if mode == "player" else i18n.t("Practice / Party")


def wishlist_name(n: int, lang: str | None = None) -> str:
    """The default title of wishlist `n` (1-4), in `lang` or the app's language."""
    word = i18n.t("Wishlist") if lang is None else i18n.translate("Wishlist", lang)
    return f"⭐  {word}" if n == 1 else f"⭐  {word} {n}"


def deck_name(n: int, lang: str | None = None) -> str:
    """The default title of deck `n` (1-8), in `lang` or the app's language."""
    word = i18n.t("Playlist") if lang is None else i18n.translate("Playlist", lang)
    return f"{word} {n}"


def localized_deck_name(n: int, name: str) -> str:
    """A saved deck title that is the default title of any language, put into
    the app's language. A title the user typed comes back as it is."""
    for code, *_ in i18n.LANGUAGES:
        if name == deck_name(n, code):
            return deck_name(n)
    return name


def localized_wishlist_name(n: int, name: str) -> str:
    """A saved wishlist title, with a default title of any language — or one
    named after a loaded playlist, "⭐  Wishlist 2: Finale" — put into the
    app's language. A title the user typed comes back as it is."""
    for code, *_ in i18n.LANGUAGES:
        old = wishlist_name(n, code)
        if name == old or name.startswith(old + ": "):
            return wishlist_name(n) + name[len(old):]
    return name


# In-progress playlist autosave: the working grid is written here after every
# edit (generate / ↺ / move / external drop) and restored on the next start, so a
# closed app reopens with the playlist exactly as it was left.
AUTOSAVE = JsonStore("autosave_playlist.json", note="starting without restore")
# v1 = single playlist; v2 = envelope with deck_a / deck_b / wishlist / dual;
# v3 = adds decks E–H (deck_e … deck_h) for the 8-playlist tabbed mode;
# v4 = adds the eight 📅 day decks (day_a … day_h) on the Tournament-day tab.
AUTOSAVE_VERSION = 4
# Rotating history: autosave_playlist.1.json (newest) … .5.json (oldest). A new
# backup is only cut when the newest one is older than this, so the 5 slots span
# real editing history instead of the last 5 keystrokes.
AUTOSAVE_BACKUPS = 5
AUTOSAVE_BACKUP_MIN_AGE = 300  # seconds


KEPT_RESTORE_COPIES = 5


# The deck keys come from the session itself: a second copy here had no 📅 day decks.
ENV_DICTS = ALL_DECK_KEYS + ("names", "m3u_paths", "deck_modes", "list_play", "deck_advance")
ENV_LISTS = WISH_KEYS
