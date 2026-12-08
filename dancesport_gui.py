#!/usr/bin/env python3
"""
dancesport_gui.py  –  PySide6 GUI for the Dancesport Playlist Planner

Run:  py dancesport_gui.py
CLI:  py dancesport_planner.py
"""
import io
import logging
import os
import sys
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING

# 📝 A frozen build starts itself again as the lyrics transcriber
# (planner.lyrics.worker): that process must branch off before Qt loads and
# before run_gui takes the single-instance lock. The switch is written out:
# importing the worker first would load the word lists, which the player
# build does not ship, on every start with an argument.
if __name__ == "__main__" and sys.argv[1:2] == ["--lyrics-worker"]:   # worker.SWITCH
    from planner.lyrics import worker
    sys.exit(worker.main())

# The log goes to stdout with emoji in it. A Windows console is cp1252, so switch
# it to UTF-8; a windowed build has no stdout at all (sys.stdout is None).
if (isinstance(sys.stdout, io.TextIOWrapper) and sys.stdout.encoding
        and sys.stdout.encoding.lower() not in ('utf-8', 'utf-8-sig')):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

try:
    from PySide6.QtCore import (
        Qt,
        QThread,
        QTimer,
    )
    from PySide6.QtGui import QCursor
    from PySide6.QtWidgets import (
        QApplication,
        QMainWindow,
        QSplitter,
        QVBoxLayout,
        QWidget,
    )
except ImportError as e:
    print(f"PySide6 not found: {e}")
    print("Install with:  pip install PySide6")
    sys.exit(1)


if TYPE_CHECKING:
    from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer
    HAS_MULTIMEDIA = True
else:
    try:
        from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer
        HAS_MULTIMEDIA = True
    except ImportError:
        QAudioOutput = QMediaDevices = QMediaPlayer = None
        HAS_MULTIMEDIA = False

# FFmpeg — Qt's own default on Windows since 6.5, and the one that has never
# misbehaved here. Windows Media Foundation worked too on Qt 6.10.2, and it is
# what the app ran on for months; on 6.11.1 its plugin cuts the first play of a
# freshly loaded track after about a second and resets it, which is why
# requirements.txt pins the version rather than trusting the backend choice
# alone (6.12.0 there now, its WMF not yet heard). Even working, WMF re-emits LoadedMedia mid-playback,
# never reports EndOfMedia for a clip that runs to its own end (see
# player/audio/announce.py), reports position 0 at a pause, and is the backend the ⏭
# access violation was seen on. So the default is ffmpeg on merit, not as a
# workaround — WMF stays reachable in ⚙ Settings → 🔊 Audio backend.
#
# Naming a backend on any other platform asks Qt for one that does not exist
# there and leaves the app with no audio at all, so everywhere else Qt picks its
# own — AVFoundation on macOS, gstreamer on Linux. The default set here; the
# Settings choice overrides it in run_gui(), still long before anything plays.
if sys.platform == "win32":
    os.environ["QT_MEDIA_BACKEND"] = "ffmpeg"   # alt. windows (WMF)

import planner.config
import planner.playlist.m3u
from planner.models import (
    ceremony_words_of,
    set_ceremony_match,
    set_hidden_folders,
    set_no_class_exclusion,
)

# Before anything can start a child process (ffmpeg, gsettings, xdg-open).
planner.config.restore_system_library_path()
from planner.dances import BEATS_PER_BAR
from planner.music.cache_writer import CACHE_WRITER
from planner.music.db_upkeep import apply_settings as apply_backup_folder
from planner.music.db_upkeep import backup_safely
from planner.music.paths import set_own_shares
from planner.version import app_version
from shared import ask

log = logging.getLogger("dancesport.gui")


def exit_app(code: int):
    """Leave the process once the event loop has returned.

    Without tearing anything down: every save already ran in `closeEvent`, and
    the interpreter taking every Python and Qt object apart one by one cost
    1.0-1.2 s of each quit (~0.2 s this way). It would also destroy the workers
    `adopt_running` holds, and destroying a running QThread aborts the process
    (0xC0000409). A worker's open SQLite transaction rolls back as it would
    after a power cut."""
    logging.shutdown()
    # A windowed build has no console: both streams are None there.
    for stream in (sys.stdout, sys.stderr):
        if stream is not None:
            stream.flush()
    os._exit(code)


# ── Shared GUI modules (light split) ─────────────────────────────────────────
# Background workers and all dialogs/shared widgets live in their own modules;
# the names are re-imported here so the rest of this file keeps using them
# unchanged.
from gui import screen_mode, settings_save_report
from gui.analysis_workers import (
    AudioAnalyzer,
    LoudnessAnalyzer,
    PdHighlightAnalyzer,
    SilenceAnalyzer,
    SimilarFromFileWorker,
    VocalShareAnalyzer,
)
from gui.app_start import (
    already_running,
    install_crash_log,
    open_session_log,
    quit_on_ctrl_c,
    route_qt_messages,
    set_taskbar_identity,
    show_previous_crash,
    take_instance_lock,
)
from gui.common import (
    BusyDialog,
    LoadingDialog,
    install_plain_title_hook,
    set_dblclick_action,
)
from gui.config_panel import ConfigPanel  # noqa: F401  (facade re-export)
from gui.decks.deck import DeckContext, DeckField, DeckPlaylist
from gui.decks.deck_grid import DeckGrid
from gui.decks.deck_set import DeckSet
from gui.dialogs import app_mode_of, app_title, apply_media_backend, load_settings
from gui.dialogs.first_run import (
    ensure_app_mode,
    ensure_error_reports_choice,
    ensure_library_dir,
    ensure_update_check_choice,
)
from gui.dialogs.update_notice import UpdateNotice
from gui.library_browser import LibraryBrowser  # noqa: F401  (facade re-export)
from gui.library_load_bar import LibraryLoadBar
from gui.library_parts import (  # noqa: F401  (facade re-export)
    LibPlayItem,
    LibSortItem,
    LibTable,
)

# ── View widgets (light split) ───────────────────────────────────────────────
# Each standalone widget class lives in its own gui_* module; the names are
# re-imported here so MainWindow and the smoke scripts keep using them unchanged.
# === split re-exports ===
from gui.table.playlist_table import (  # facade re-export
    PlaylistTable,
)
from gui.tournament_store import (  # noqa: F401  (facade re-export)
    load_tree,
    normalize_nodes,
    save_tree,
)
from gui.tournament_tree import TournamentTree  # noqa: F401  (facade re-export)
from gui.window.library_service import LibraryService
from gui.window.main_app_mode import AppModeMixin
from gui.window.main_build import WindowBuildMixin
from gui.window.main_deck_setup import DeckSetupMixin

# ─────────────────────────────────────────────────────────────────────────────
# Main Window
# ─────────────────────────────────────────────────────────────────────────────
# MainWindow is assembled from concern mixins (see gui_main_*):
from gui.window.main_decks import DeckLayoutMixin
from gui.window.main_drives import DriveWatchMixin
from gui.window.main_fullscreen import FullscreenMixin
from gui.window.main_generate import GenerateMixin
from gui.window.main_global import GlobalIndexMixin
from gui.window.main_import import ImportMixin
from gui.window.main_keys import KeysMixin
from gui.window.main_menus import MenusMixin
from gui.window.main_notepad import NotepadMixin
from gui.window.main_persist import PendingAutosave, PersistenceMixin, first_window_rect
from gui.window.main_toolbar import ToolbarMixin
from gui.window.undo_timeline import UndoTimeline
from gui.workers import LibraryLoader, adopt_running
from planner import i18n, system_info, terms
from planner.event import venue_pack
from planner.settings_defaults import setting
from planner.store import state_dir
from player.audio.announce import (  # noqa: F401  (facade re-export)
    DanceAnnouncer,
    announce_text,
)
from player.audio.between_dances import BetweenDances
from player.audio.fade_now import FadeNow
from player.audio.mix import desk_duck_pct
from player.audio.mp3_repair import prune_copies
from player.audio.on_air_note import NOTE
from player.audio.pending_work import PendingWork
from player.audio.resume_marks import ResumeMarks
from player.audio.wake_hold import WakeHold
from player.dialogs.play_log_dialog import PlayLogDialog
from player.presenter.presenter import (  # facade re-export
    PresenterWindow,
)
from player.widgets.play_mode_panel import (  # facade re-export
    PlayModePanel,
)
from player.widgets.player import (  # noqa: F401  (facade re-export)
    BigPlayerWidget,
    PreviewOverlay,
)
from player.widgets.player_parts import (  # noqa: F401  (facade re-export)
    ClickSlider,
    _round_half_up,
    fmt_ms,
)
from player.widgets.taskbar import (  # facade re-export
    TaskbarPlayer,
)
from player.window.main_cartwall import CartwallMixin
from player.window.main_controller import ControllerMixin
from player.window.main_guest import GuestMixin
from player.window.main_player import PlayerControlMixin
from player.window.main_remote import RemoteMixin
from player.window.main_resume import EVENING
from player.window.main_sound_out import SoundOutMixin
from shared import app_logging, error_reports, plain_text
from shared.appearance import look_icons, theme, user_looks
from shared.audio import profiles
from shared.audio.audio_files import (
    set_browse_dir,
)
from shared.audio.audio_probes import LoudnessWorker, SilenceWorker
from shared.stores import (
    SETTINGS_WRITER,
    save_settings,
)
from shared.widgets import (
    app_icon,
)


class MainWindow(MenusMixin, KeysMixin, AppModeMixin, ToolbarMixin, SoundOutMixin, DeckSetupMixin, DeckLayoutMixin, GenerateMixin, ImportMixin, PersistenceMixin, PlayerControlMixin, GlobalIndexMixin, CartwallMixin, NotepadMixin, RemoteMixin, GuestMixin, ControllerMixin, FullscreenMixin, DriveWatchMixin, WindowBuildMixin, QMainWindow):
    space_at = 0.0   # when Space last toggled the big player — see eventFilter

    def __init__(self):
        super().__init__()
        self.setWindowTitle("DanceSport Planner & Player")
        self.setAcceptDrops(True)   # a .dpvenue venue pack dropped on the window
        # Before any size was saved: 1500 × 900, fitted into the free area of
        # the screen under the pointer (a 13″ laptop has less). A saved size
        # replaces it in _restore_layout.
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        self.setGeometry(first_window_rect(screen.availableGeometry()))
        free_height = screen.availableGeometry().height()
        # A 🎨 look draws the deck title strips and the mode switch its own way.
        self.look_parts = theme.look_parts()
        if self.look_parts:
            self.DECK_HDR_IDLE = self.look_parts["deck_idle"]
            self.DECK_HDR_ACTIVE = self.look_parts["deck_active"]

        # Undo/redo: snapshot-based timeline of full-UI env dicts (see _build_env).
        self.undo_timeline = UndoTimeline(limit=50)
        self.restoring = False             # guards edit hooks during _apply_env
        # A grid edit's snapshot waiting for its disk write (gui.window.main_persist).
        self.autosave = PendingAutosave(self, self._flush_autosave)

        # 📚 The libraries and the threads loading them (gui.window.library_service).
        self.library = LibraryService(self)
        # 🗂 The boxes and splitters the decks sit in (gui.decks.deck_grid).
        self.grid = DeckGrid()
        # 🎛 The decks, day decks, wishlists and their Decks (gui.decks.deck_set).
        self._deckset = DeckSet()
        # Deck A's generation context, read and written through the DeckFields
        # (_style, _playlist …) until the decks exist to hold it.
        self.boot_ctx = DeckContext()
        self.iteration = 0
        # Per-competition worked playlists, so switching the competition combo keeps
        # each one's edits. Keyed by combo index; reset when a new schedule is parsed.
        self.replay_work: dict[int, dict] = {}

        # Settings + lazily-built whole-repo library (for global search)
        self._settings = load_settings()
        # 📐 Compact or not: decided here, and again under Auto when the
        # window moves to another screen (showEvent).
        screen_mode.apply_settings(self._settings, free_height)
        # 🎧 Main and Rehearsal always exist; a settings file from before them
        # gets both, seeded from the outputs it already had, and keeps them. A
        # vanished active profile falls back to Main, Main's outputs with it.
        if profiles.ensure_builtin(self._settings):
            save_settings(self._settings)
            log.info("🎧 Built-in audio profiles added or Main made active\n"
                     "profiles: %s\n"
                     "active: %s", ", ".join(profiles.profile_names(self._settings)),
                     profiles.active_profile(self._settings))
        set_own_shares(self._settings)
        # Point the popularity learning at the configured tournament-playlists
        # folder BEFORE the library scan learns from it.
        if self._settings.get("playlist_dir"):
            planner.config.set_playlist_dir(self._settings["playlist_dir"])
        planner.playlist.m3u.set_m3u_format(self._settings.get("m3u_format"))
        set_no_class_exclusion(self._settings.get("exclude_no_class"))
        set_dblclick_action(self._settings.get("dblclick_action"))
        set_hidden_folders(self._settings.get("hidden_folders"))
        set_ceremony_match(ceremony_words_of(self._settings),
                           self._settings.get("ceremony_folders"))
        # Every open/add picker starts where the last one ended.
        set_browse_dir(setting(self._settings, "open_dir"),
                       self._remember_open_dir)
        self.preload_busy: BusyDialog | None = None
        self.whole_waiting = False
        self.index_analyzer: AudioAnalyzer | None = None
        self.emb_idx_worker = None
        self.allcache = None
        self.allcache_worker = None   # the probe step running inside it
        # 🔌 Its memo of which titles are there is read by the row fills.
        self._create_drive_hub()

        # The scan needs nothing the window builds, so it runs while the window
        # is built instead of after it.
        self._setup_library_load()
        self.setWindowIcon(app_icon())
        self._setup_media_player()
        self._setup_timed_play()
        splitter = self._setup_left_panel()
        right, rl, saved_cols, saved_widths = self._setup_decks()
        self._setup_deck_toolbar(rl)
        self._setup_deck_grids()
        self._setup_lower_panes(rl, saved_cols, saved_widths)
        self._setup_shortcuts()
        self._setup_player_bar(right, rl, splitter)
        # 🎛 Last: a press arriving at once must find the player and the wall.
        self._init_controller()
        self.ctl_hub.changed.connect(self._sync_controller_badge)
        self._sync_controller_badge()
        self._sync_sound_badge()
        settings_save_report.install_report(self)   # 💾 a save that does not land is told
        # 🧹 Repaired mp3 copies unused for a week: file I/O, so beside the
        # start, not in it. Daemon: an unlink cut short at exit is redone next time.
        threading.Thread(target=prune_copies, name="prune-repaired-copies",
                         daemon=True).start()
        self._init_drive_watch()   # 🔌 a stick pulled mid-evening is noticed


    def _setup_timed_play(self):
        """▶ The timed-play engine's tick and the state of the running title."""
        # Timed-play engine (▶ Playing mode): a 200 ms tick drives the countdown,
        # the fade-out ramp and the end-of-play-length stop. Position-based, so
        # pausing/seeking behaves naturally.
        self._fade_timer = QTimer(self)
        self._fade_timer.setInterval(200)
        self._fade_timer.timeout.connect(self._on_play_tick)
        # 🔉 Level changes that happen DURING a title ride their own fast timer:
        # the announcement duck and a loudness gain that only arrives once the
        # track is already running. How far each step moves is player.audio.mix's, so
        # the tick length is too.
        self.ramp_timer = QTimer(self)
        self.ramp_timer.setInterval(self._mix.step_ms)
        self.ramp_timer.timeout.connect(self._step_volume_ramp)
        # Skipping ⏭ ⏭ ⏭ as fast as the finger goes used to hand the backend a
        # full media-session teardown + rebuild per press. Windows Media
        # Foundation does not survive that reliably (the app's own reload
        # watchdog was written for it hanging mid-switch, and it can take the
        # process down with an access violation). So loads are coalesced: the
        # first press goes through at once, presses inside the gap only move the
        # target, and one load runs when the burst settles.
        self.last_load_at = 0.0            # monotonic time of the last real load
        self.pending_load: tuple[Path | None, bool] | None = None
        self.load_timer = QTimer(self)
        self.load_timer.setSingleShot(True)
        self.load_timer.timeout.connect(self._flush_pending_load)
        # Volume is persisted, but a slider drag fires per 1 % step — debounce so
        # one drag is one settings write instead of a hundred.
        self.vol_save_timer = QTimer(self)
        self.vol_save_timer.setSingleShot(True)
        self.vol_save_timer.setInterval(600)
        self.vol_save_timer.timeout.connect(self._save_master_volume)
        # 🎧 The fader came to rest (600 ms after the last move): a headset
        # must not be left loud, whoever moved it — slider, key or phone.
        self.vol_save_timer.timeout.connect(self._guard_headset_volume)
        # ⏸ Auto-advance: the pause after a song ends and the title it leads
        # into (or, after a 🏁 round-end stop, the next round's first song).
        self._between = BetweenDances()
        # Spoken "next dance" cue during that pause — the engine inside is built
        # on first use, so nothing is loaded unless the operator switches it on.
        self.announcer = DanceAnnouncer(
            self, self._on_announcer_speaking,
            voice=str(setting(self._settings, "announce_voice")))
        self.audio_device.sync_eq()   # 🎚 the voice's EQ, built after the outputs
        # Manual "fade out now" (🔉↓ on the card) and the 🛑 panic fade.
        self._fade_now = FadeNow()
        # 🕘 (dance, title) of the title before the running one — the presenter
        # screen shows it when asked to; None until a second title starts.
        self.last_played: tuple[str, str] | None = None
        # A track counts as "played" (greyed) once it has actually been heard
        # for this many ms — robust against the operator skipping rows around.
        self.PLAYED_AFTER_MS = 10_000
        self.played_marked = False   # current track already marked played?
        # ↩ Where each title was left (player.audio.resume_marks), for this session.
        self.resume = ResumeMarks()
        # Where the title now loading has to be put once its media is open —
        # a seek issued before that is dropped by the backend.
        self.resume_seek_ms: int | None = None
        # Paso Doble highlight stop: detected highlight times per path
        # (in-memory, session-scoped) and the armed stop position (seconds) —
        # None = play to the natural end.
        self.pd_highlights: dict = {}
        self.pd_stop_at: float | None = None
        # Set when ✏️ edit mode is switched off: the next time the highlight stop
        # is reached, pause there so the fresh mark can be checked by ear.
        self._pd_verify_stop = False
        self.pending = PendingWork()
        # 🐂 The wait between the call and the first bar, while it runs:
        # (play token, path, deadline) plus its countdown ticker.
        self.pd_hold: tuple | None = None
        self.pd_hold_timer: QTimer | None = None
        # ⏯ Loaded but never started (start=False): the next ⏯ runs the full
        # start — call, pitch, hold — instead of a bare play().
        self.cued = False
        # 🔇 Stillness skip: silence spans of tracks seen this session, probed
        # in the background on first play (or read from the DB cache).
        self.silences: dict = {}
        self.silence_worker: SilenceWorker | None = None
        # …and the ⚙ Settings bulk pass that fills the same table up front.
        self.silence_analyzer: SilenceAnalyzer | None = None
        # 📊 Loudness of a track nobody measured yet: probed on first play, with
        # its start held back briefly so the floor never hears the wrong level.
        self.lufs_worker: LoudnessWorker | None = None
        self.lufs_pending: Path | None = None   # the title waiting to start
        self.lufs_token = 0    # the playback token that wait belongs to
        self.lufs_failed: set = set()   # ffmpeg said no — don't wait for these

        # Mini preview player floating over the deck (toggle in ⚙ Settings).
        self.preview: PreviewOverlay | None = None
        self.preview_src: PlaylistTable | None = None   # deck whose ▶ started playback
        if self.player and self.audio_out is not None:
            self.preview = PreviewOverlay(self.player, self.audio_out,
                                           get_vol=lambda: self._mix.base,
                                           set_vol=self._set_base_volume)
            self.preview.closeRequested.connect(self._on_stop_btn)
            self.preview.disableRequested.connect(self._disable_preview)
            self.preview.prevRequested.connect(lambda: self._preview_skip(-1))
            self.preview.nextRequested.connect(lambda: self._preview_skip(+1))
            self.preview.duckPressed.connect(self._cycle_desk_duck)
            self.preview.duckLifted.connect(self._lift_desk_duck)
            self.preview.set_duck_level(desk_duck_pct(self._settings))

    def _setup_left_panel(self):
        """📝/▶ The left side: config panel, mode switch and the Playing panel."""
        # ── Central layout ──
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter = splitter
        outer.addWidget(splitter, stretch=1)

        self._setup_config_panel()
        self.analyzer: AudioAnalyzer | None = None
        self.sim_worker: SimilarFromFileWorker | None = None
        self._busy: BusyDialog | None = None

        # Mode switch above the panel: 📝 Planning (combos, generate, settings)
        # ⇄ ▶ Playing (timed-play controls for the tournament floor). The whole
        # left side flips via a QStackedWidget; playback keeps running across it.
        self.play_panel = PlayModePanel(self._settings)
        self.play_panel.settingsChanged.connect(self._save_play_settings)
        self.play_panel.settingsChanged.connect(self._refresh_set_lights)
        self.play_panel.settingsChanged.connect(self._sync_dance_len)
        self.play_panel.danceLenChanged.connect(self._on_dance_len_changed)
        self.play_panel.roundPdPicked.connect(self._on_round_pd_picked)
        self._wire_advance_switch()
        self.play_panel.settingsRequested.connect(self._open_settings)
        self._setup_big_player()
        self.loudness_worker: LoudnessAnalyzer | None = None
        self.vocals_worker: VocalShareAnalyzer | None = None
        self.play_panel.pdLearnRequested.connect(self._learn_pd_highlight)
        self.play_panel.pdClearRequested.connect(self._clear_pd_highlight)
        self.play_panel.pdEditToggled.connect(self._on_pd_edit_toggled)
        self.play_panel.pdMarkDeleteRequested.connect(self._delete_pd_mark)
        self.play_panel.pdMarkNudgeRequested.connect(self._nudge_pd_mark)
        # 🖥 Presenter screen — created on first use, closed with the app.
        self.presenter: PresenterWindow | None = None
        # 🕒 How far the running order's clock is set from this machine's, when
        # the evening is behind. Deliberately not persisted — see
        # TimetableDialog.now_offset().
        self.now_offset = None
        # ☀ Whether the screensaver is currently held off (see _refresh_wake_lock).
        self._wake_hold = WakeHold(self)
        self.play_panel.presenterToggled.connect(self._toggle_presenter)
        self.play_panel.presenterScreenChanged.connect(self._move_presenter)
        # The monitor a presenter stands on can be unplugged mid-evening.
        self.presenter_lost: str | None = None
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.screenRemoved.connect(self._on_screen_removed)
            app.screenAdded.connect(self._on_screen_added)
        self.play_panel.timetableRequested.connect(self._edit_timetable)
        # 🪟 ⏮ ⏯ ⏭ under the taskbar thumbnail on hover.
        self.taskbar: TaskbarPlayer | None = None
        self._init_taskbar()
        # 📱 The phone remote: off at every launch, switched in its window.
        # An older build saved Start / Stop in the settings — drop that.
        self._settings.pop("phone_remote", None)
        self.remote_wanted = False
        self.remote = None
        self.remote_timer = None
        self.remote_bridge = None
        self.remote_pad_keys = []
        # 🏆/🎉 lights: read off the controls, which the settings restored
        # a moment ago — so they need no memory of their own.
        self._refresh_set_lights()
        self.play_panel.partySetToggled.connect(self._set_party_mode)
        self.play_panel.trainingSetToggled.connect(self._set_training_mode)
        self.play_panel.celebrateToggled.connect(self._on_celebrate_toggled)
        self.play_panel.tournamentSetRequested.connect(self._apply_tournament_set)
        self.play_panel.rememberToggled.connect(self._set_remember_pos)
        self.play_panel.announceDanceWanted.connect(self._say_the_dance_too)
        self.play_panel.stopRuleChanged.connect(self._refresh_next_up)
        # 🖼 〰 Cover art and waveform on the player card, as ⚙ Settings left them.
        self._set_artwork_shown(bool(setting(self._settings, "show_artwork")))
        self._set_waveform_shown(bool(setting(self._settings, "show_waveform")))
        self._set_time_format(self._settings.get("time_format"))
        self._set_vol_buttons_shown(setting(self._settings, "vol_buttons") is not False)
        self._set_button_scale(theme.button_scale())
        self.pd_analyzer: PdHighlightAnalyzer | None = None
        splitter.addWidget(self._build_left_column())
        return splitter

    def _setup_big_player(self):
        """▶ The big master player on the Playing panel, when there is a player."""
        # Big master player on top of the Playing-mode panel (UltraMixer-style).
        self._big_player: BigPlayerWidget | None = None
        if self.player:
            self._big_player = BigPlayerWidget(
                self.player, self.audio_out,
                get_vol=lambda: self._mix.base,
                set_vol=self._set_base_volume,
                cache_of=lambda: self.library.cache)
            self.player.playbackStateChanged.connect(self._on_playback_state)
            self.player.playbackStateChanged.connect(self._cart_follow_deck)
            self._big_player.prevRequested.connect(lambda: self._preview_skip(-1))
            self._big_player.nextRequested.connect(self._on_player_next)
            self._big_player.toStartRequested.connect(self._on_back_to_start)
            self._big_player.extendPauseRequested.connect(self._extend_pause)
            self._big_player.toPauseRequested.connect(self._on_to_pause)
            self._big_player.fadeOutRequested.connect(self._fade_out_now)
            self._big_player.louderAtTop.connect(self._take_back_cut)
            self._big_player.panicRequested.connect(self._fade_and_hold)
            self._big_player.duckPressed.connect(self._cycle_desk_duck)
            self._big_player.duckLifted.connect(self._lift_desk_duck)
            self._big_player.set_duck_level(desk_duck_pct(self._settings))
            self._big_player.fileDropped.connect(self._on_player_drop)
            self._big_player.resume_cb = self._resume_tap
            self._big_player.set_pause_available(
                self.play_panel.pause_available())
            self._big_player.set_tempo_reset_on_track(
                bool(setting(self._settings, "tempo_reset_per_track")))
            self._big_player.tempoResetModeChanged.connect(
                self._on_tempo_reset_mode)
            self._big_player.set_tso_mode(
                bool(setting(self._settings, "tso_equalize")))
            self._big_player.tsoModeChanged.connect(self._on_tso_mode)
            self._big_player.gemuetlichModeChanged.connect(self._on_gemuetlich_mode)
            self._big_player.tempoChanging.connect(self._on_tempo_changing)
            self._big_player.floor_secs_at = self._floor_secs_at
            self._big_player.tempoApplied.connect(self._sync_big_player_limit)
            self._big_player.loopModeChanged.connect(self._on_loop_mode)
            # 🎚 One card behind the player's button and the pre-listen's
            # (the desk's cue view and the planning mini player).
            from player.widgets.eq_card import EqCardController
            eq_card = EqCardController(self, self.audio_device, lambda: self._settings)
            self._big_player.eqRequested.connect(eq_card.toggle)
            self.audio_device.eq_lit = self._big_player.set_eq_on
            self.audio_device.sync_eq()   # ♪ lit from the start when the EQ is on
            if self.audio_device.cue is not None:
                self.audio_device.cue.view.eqRequested.connect(eq_card.toggle)
            if self.preview is not None:
                self.preview.eqRequested.connect(eq_card.toggle)
            self.play_panel.set_player_widget(self._big_player)


    def _setup_library_load(self):
        """⏳ The loading dialog and the background library loader."""
        # ── Loading dialog (shown while the background thread scans files) ──
        self.loading_dlg = LoadingDialog(app_title(app_mode_of(self._settings)),
                                          f"Version {app_version()}")
        self.loading_dlg.setWindowModality(Qt.WindowModality.ApplicationModal)
        # Painted now, before the window's own build keeps the GUI thread busy.
        # This is the last event pump before app.exec(): the loader's signals
        # are queued, and nothing may deliver them to a half-built window.
        self.loading_dlg.show()
        QApplication.processEvents()

        # ── Load library in background ──
        # Parented, so _stop_workers finds it: an unparented loader is nobody's
        # child, outlives the window that started it and is destroyed mid-scan
        # when the process ends — which Qt answers by aborting.
        self.library.loader = LibraryLoader(music_dir=self._settings.get("library_dir"),
                                             parent=self)
        self.library.loader.status.connect(self.loading_dlg.set_status)
        # The window opens on the cache, before the scan; the scan's progress
        # then shows in the status bar (gui.library_load_bar).
        self.library.load_bar = LibraryLoadBar()
        self.statusBar().addPermanentWidget(self.library.load_bar)
        self.library.loader.cache_ready.connect(self._on_cache_ready)
        self.library.loader.progress.connect(self.library.load_bar.set_progress)
        self.library.load_bar.paused.connect(self.library.loader.pause)
        self.library.load_bar.stop_requested.connect(self.library.loader.stop)
        # 🔄 The repository walk's bar: visible only while that walk runs, so
        # the loader its buttons reach is the one running.
        self.library.repo_bar = LibraryLoadBar(repository=True)
        self.statusBar().addPermanentWidget(self.library.repo_bar)
        def pause_walk(on: bool):
            if self.library.global_loader is not None:
                self.library.global_loader.pause(on)

        def stop_walk():
            if self.library.global_loader is not None:
                self.library.global_loader.stop()
        self.library.repo_bar.paused.connect(pause_walk)
        self.library.repo_bar.stop_requested.connect(stop_walk)
        self.library.loader.finished_ok.connect(self._on_library_loaded)
        # After _on_library_loaded (slots run in connection order): 📨 a guest
        # server started during the scan offers the scanned titles too.
        self.library.loader.finished_ok.connect(self._guest_library_changed)
        self.library.loader.error.connect(self._on_library_error)
        self.library.loader.start()

    # ── App mode (planner / player / both) ──────────────────────────────────────


    # ── Multi-deck layout (two playlists + wishlist) ────────────────────────────

    DECK_HDR_IDLE = ("background:#eceff4; color:#555; border:1px solid #d4d9e0;"
                      "border-radius:4px; padding:2px 8px; font-size:11px; font-weight:bold;")
    DECK_HDR_ACTIVE = ("background:#2d6cdf; color:#fff; border:1px solid #2456b8;"
                        "border-radius:4px; padding:2px 8px; font-size:11px; font-weight:bold;")


    WARMUP_LOGO = "🤸"

    # Wishlist-area cycle labels, indexed by _wish_state (0 off · 1..4 wishlists).
    # No ⭐ in front: the button paints it, with the count in its corner.
    WISH_LABELS = ("No wishlist", "1 wishlist", "2 wishlists",
                    "3 wishlists", "4 wishlists")


    # The focused deck's generation context (gui.decks.deck.DeckContext), read and
    # written as window attributes. The window holds no copy of its own.
    mode = DeckField()
    ui_mode = DeckField()
    _style = DeckField()
    age = DeckField()
    dance_class = DeckField()
    dances = DeckField()
    playlist = DeckPlaylist()
    replay_label = DeckField()
    replay_active = DeckField()
    replay_rounds = DeckField()
    replay_pools = DeckField()
    replay_use_timbre = DeckField()
    active_replay_idx = DeckField()
    theme_entries = DeckField()
    theme_label = DeckField()
    suggester = DeckField()


    # ── Library callbacks ─────────────────────────────────────────────────────


    # ── In-progress playlist autosave / restore ─────────────────────────────────

    # ── Per-competition work preservation (Past Competitions) ────────────────────


        # When turned off the browser just stops consulting the set; nothing to do.


    # Beats per bar by dance: filename BPM values are BARS per minute, librosa
    # measures BEATS per minute — the product of the two bridges them.
    BEATS_PER_BAR = BEATS_PER_BAR
    # Metric levels a beat tracker commonly locks onto instead of the true
    # beat: octaves (×2, ×4), the bar of triple meters (×3) and the dotted /
    # compound groupings (×1.5). Any of these counts as "matching the label".
    # (Samba's old ×0.75 slip excuse was dropped once the analyzer gained a
    # dance-seeded tempo prior — see planner.music.analysis._tempo_prior.)
    TEMPO_RATIOS = (1.0, 2.0, 0.5, 3.0, 1 / 3, 4.0, 0.25, 1.5, 2 / 3)
    # Check-music length thresholds — DEFAULTS only; the live values come from
    # Settings → 🎵 Checks (check_min_play_secs / check_max_play_secs).
    # Shortest a competition cut may run and still cover the 1:30–1:45 play time
    # (TSO heat length). At or below this (no margin at all) the song would fade
    # out / loop mid-heat.
    MIN_PLAY_SECS = 105   # 1:45
    # Longest a cut should run — past this it drags and wastes floor time
    # (mirrors the Java checkIfLongLength threshold of 4:00).
    MAX_PLAY_SECS = 240   # 4:00
    # 🔇 Loudest noise floor a track may have before it counts as hissy. Over
    # 150 random library tracks the median floor is −78 dB and only ~3 % stay
    # above −50 dB — old medleys and anthem rips (Settings → 🎵 Checks).
    _NOISE_FLOOR_DB = -50.0


    def closeEvent(self, event):
        """Save the working playlist and the window layout before quitting."""
        if not self._fade_now.quitting and not self._may_quit():
            event.ignore()
            return
        if self._quit_after_fade():   # 🔉 the music fades out first
            event.ignore()
            return
        # One step failing must not skip the rest: a QThread still running when
        # its window goes down aborts the process (see _stop_workers).
        step = self._quitStep
        # Only True is a session on disk: None is a save that raised (the
        # step logged it), and that loses the edits just as surely as False.
        if step(self._save_on_quit) is not True and not self._quit_unsaved_ok():
            # The window stays: no quit fade or ⚙ restart is under way any more.
            self._fade_now.quitting = False
            self._fade_now.restart = None
            event.ignore()
            return
        step(NOTE.remove)   # 🆘 a clean quit: nothing to pick up next start
        step(NOTE.flush)
        step(EVENING.flush)   # ▶ the evening's last greyed title
        # 📜 The last plays: the writer thread is not joined by os._exit, and
        # the backup at the end of the quit should hold them. Made lazily.
        plays = getattr(self, "play_log_writer", None)
        if plays is not None:
            step(plays.drain, 2.0)
        # Before the widgets go: the announcer's engine is a child of this
        # window and reports one last state change as it is torn down, and a
        # looping cartwall pad still holds its file open.
        step(self.announcer.shutdown)
        # A window of its own, so it does not follow this one down by itself.
        log_dlg = getattr(self, "ai_log", None)
        if log_dlg:
            step(log_dlg.close)
        step(self._cartwall_shutdown)
        step(self._notepad_shutdown)   # 📝 the last typed lines
        step(self._taskbar_shutdown)
        step(self._stop_remote)
        step(self._guest_shutdown)
        step(self._controller_shutdown)
        step(self._drive_watch_shutdown)
        step(self.audio_device.hold_system_sounds, False)
        step(self._stop_workers)
        # 🎚 An EQ edit of the last 800 ms still waits on its save timer.
        from player.widgets.eq_card import EqCardController
        eq_card = self.findChild(EqCardController)
        if eq_card is not None:
            step(eq_card.flush)
        step(SETTINGS_WRITER.flush)   # 💾 the last settings, written off-thread
        # 💾 The audio cache's last GUI-thread puts: os._exit joins no thread,
        # and the backup below should hold them.
        step(CACHE_WRITER.flush)
        # The start's backup is from before this session: write today's again,
        # with the evening's plays, once nothing else is writing to the DB.
        step(backup_safely, refresh=True)
        super().closeEvent(event)
        self._restart_if_asked()   # ⚙ a setting that needs a fresh start

    @staticmethod
    def _quitStep(fn, *args, **kwargs):
        """Run one step of closing; a failure is logged, not allowed to skip
        the steps behind it."""
        try:
            return fn(*args, **kwargs)
        except Exception:
            log.exception("⚠ Closing: %s failed", getattr(fn, "__name__", fn))
            return None

    def _quit_unsaved_ok(self) -> bool:
        """The last autosave did not land: the file on disk is the one from before
        the latest edits. Say so and let the window stay open to try again."""
        answer = ask.confirm(self, i18n.t("Session not saved"),
            i18n.t("The session could not be saved: the autosave file could "
                   "not be written. Quit anyway and lose the latest changes?"), default=False)
        return answer

    def _stop_workers(self):
        """Let every background worker finish before this window takes its
        children down with it. Qt aborts the process outright — no traceback,
        just 0xC0000409 — if a QThread is destroyed while it is still running,
        and every play of an un-analyzed track arms a 🔇 silence probe.
        All are told to stop first, so they share one 5 s wait between them."""
        running = [w for w in self.findChildren(QThread) if w.isRunning()]
        for worker in running:
            cancel = getattr(worker, "cancel", None)
            if callable(cancel):
                cancel()
        deadline = time.monotonic() + 5.0
        for worker in running:
            left_ms = max(0, int((deadline - time.monotonic()) * 1000))
            if not worker.wait(left_ms):
                log.warning("🧵 Worker would not stop at quit\n"
                            "worker: %s", type(worker).__name__)
                # Qt aborts the process if a running QThread is destroyed, and
                # the window is about to destroy its children.
                adopt_running(worker)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_toolbar_compact()

    def showEvent(self, event):
        super().showEvent(event)
        # 📐 Auto follows the window onto another screen. The handle exists
        # once shown; a property on it keeps a second show from wiring twice.
        handle = self.windowHandle()
        if handle is not None and not handle.property("dpScreenWatch"):
            handle.setProperty("dpScreenWatch", True)
            handle.screenChanged.connect(self._on_screen_changed)


    def _show_play_log(self):
        """📜 Played titles — see `player.dialogs.play_log_dialog`."""
        PlayLogDialog(self).exec()


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────
def run_gui():
    # Planner diagnostics (scans, migrations, analysis errors) go through logging;
    # show them on the console the GUI was launched from (loguru is the sink, see
    # shared/app_logging.py). Under pythonw there is no console (sys.stdout is
    # None): the session log is then the only sink.
    app_logging.setupLogging()

    instance_lock = take_instance_lock()      # held for the whole run
    if already_running(instance_lock):
        exit_app(0)
    prev_crash = install_crash_log()
    prev_session = open_session_log()
    route_qt_messages()
    # 📥 A venue pack imported in the last session takes over now — before the
    # first read of the settings, and after the last window that could have
    # written over them has closed.
    try:
        venue_pack.apply_pending(state_dir())
    except Exception as exc:
        log.error("⚠️ Venue pack could not be applied: %s", exc)
    # ⚙ Settings → 🔊 Audio backend overrides the platform default picked at the
    # top of this file. Here and nowhere later: Qt loads the backend plugin the
    # first time something plays and never reads the variable again — which is
    # also why the setting only takes effect on the next start.
    apply_media_backend(load_settings())
    # 🐞 Opt-in error reports. After sys.excepthook is set above: the client
    # wraps the hook it finds, so crash.log keeps getting the traceback too.
    error_reports.apply_settings(load_settings())
    # 💾 The backup folder before the first database open: that open is what
    # writes the day's backup.
    apply_backup_folder(load_settings())
    log.info("🚀 Session start\n"
             "version: %s\n"
             "python: %s\n"
             "media backend: %s\n"
             "%s", app_version(), sys.version.split()[0],
             os.environ.get("QT_MEDIA_BACKEND", "default"), system_info.machine_lines())
    system_info.raise_process_priority()
    set_taskbar_identity()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # App-wide icon → every window + the taskbar button use it.
    app.setWindowIcon(app_icon())
    # The title bar already shows that icon: "⚙  Settings" would be two.
    install_plain_title_hook()

    # 🎨 The theme, before a single widget exists: the hook has to be in place
    # before the first stylesheet is set, and the shared QColor constants have
    # to be re-shaded before the first table paints a row. Light with the
    # default accent leaves every colour exactly as it was.
    startup_settings = load_settings()
    # The looks of your own first, or a stored own look reads as unknown.
    user_looks.load_looks()
    theme.apply_settings(startup_settings)
    theme.install_stylesheet_hook()
    theme.sync_shared_colors()
    theme.install_titlebar_hook()
    theme.install_button_scale_hook()
    theme.apply_app(app)
    # Under a 🎨 look the chrome's emoji become one icon set; the classic
    # themes keep them. Before i18n, so it splits the translated caption.
    look_icons.install()

    # 🌐 …and the language for the same reason: a label built in English is not
    # revisited later. This has to come before ensure_app_mode(), which is the
    # first thing that puts a dialog on screen. English patches nothing.
    i18n.apply_settings(startup_settings)
    terms.apply_settings(startup_settings)
    # 🔒 Text from tags, playlists and packs is text in a message box. Before the
    # i18n hook, so that one translates first and this one escapes the result.
    plain_text.install_message_boxes()
    i18n.install_text_hook()
    i18n.install_qt_translator(app)

    # First start only: planner, player or both. Asked before the window exists,
    # so MainWindow simply reads the answer out of the settings like any other.
    ensure_app_mode()
    # 📂 …and where the music is, before the scan that reads every file in it.
    ensure_library_dir()
    # 🐞 Asked once too, right after it; a yes starts the client now rather
    # than on the next start.
    if ensure_error_reports_choice():
        error_reports.apply_settings(load_settings())
    # 🔔 Its own question, whatever was answered above.
    ensure_update_check_choice()

    window = MainWindow()  # kept until app.exec() returns; shows itself after library loads
    quit_on_ctrl_c(window)
    update_notice = UpdateNotice(window)
    update_notice.start(load_settings())

    if prev_crash:
        # Deferred into the event loop so the library keeps loading behind the
        # notice instead of startup blocking on the dialog.
        QTimer.singleShot(0, lambda: show_previous_crash(
            window, prev_crash, prev_session))

    exit_app(app.exec())


if __name__ == "__main__":
    run_gui()
