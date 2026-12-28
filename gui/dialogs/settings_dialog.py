"""The settings dialog: library paths and global search, the analyses and
index builds, playback, the look and the app mode, one tab each.

Split out of gui/dialogs/__init__.py, which keeps the settings persistence
(load_settings, the path fallbacks, the choice tables) this dialog reads.
The 🎨 Look tab is a mixin of its own, in gui/dialogs/settings_look.py,
and so are 🔊 Sound, ▶ Player, 🎛 Playsets and 🤖 AI, in settings_sound.py,
settings_play_sets.py and settings_ai.py.
"""
import logging
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import (
    Qt,
    QTime,
    SignalInstance,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

import planner.config
from gui.dialogs import (
    APP_MODE_CHOICES,
    M3U_FORMAT_CHOICES,
    app_mode_of,
    media_backend_of,
    tempo_engine_of,
)
from gui.dialogs.default_marks import ChangedMarks, Default
from gui.dialogs.path_look import PathLook
from gui.dialogs.settings_ai import AiTabMixin
from gui.dialogs.settings_analysis import AnalysisTabMixin
from gui.dialogs.settings_cartwall import CartwallTabMixin
from gui.dialogs.settings_library import LibraryTabMixin, wrapped_label
from gui.dialogs.settings_look import LookTabMixin
from gui.dialogs.settings_play_sets import PlaySetsTabMixin
from gui.dialogs.settings_presenter import PresenterTabMixin
from gui.dialogs.settings_search import SettingsSearch
from gui.dialogs.settings_sound import SoundTabMixin, kept_if_untouched
from gui.dialogs.settings_tree import SettingsTree
from gui.screen_mode import screen_mode_of
from gui.workers import adopt_running_children
from planner import i18n
from planner.models import ceremony_words_of
from planner.music.paths import is_foreign_network, parse_remap_paths
from planner.settings_defaults import DEFAULTS, clock_mode, setting
from shared import ask, error_reports, update_check
from shared.appearance import theme
from shared.appearance.icons import DANGER
from shared.audio.audio_files import (
    music_browse_dir,
)
from shared.audio.playback import loudness_target
from shared.widgets import (
    guard_wheel,
    hsep,
)

log = logging.getLogger("dancesport.gui")
NAV_WIDTH = 260    # the tree and 🔎 Find a setting above it, as in mockup S1


def _int_setting(settings: dict, key: str, default: int) -> int:
    """A stored whole number, or the default when the file holds something
    else — a hand-edited or damaged value must not stop Settings opening."""
    try:
        return int(settings.get(key, default))
    except (TypeError, ValueError):
        return default


def mmss(secs: int) -> QTime:
    """Seconds as the m:ss time a 🎵 Checks length field holds."""
    return QTime(0, secs // 60, secs % 60)


@dataclass
class SettingsCallbacks:
    """What the Settings buttons run, handed in by the main window. A button
    whose callback is None does nothing or is not offered."""
    build_cb: Callable | None = None
    embed_cb: Callable | None = None
    all_cb: Callable | None = None
    maintenance_cb: Callable | None = None
    relearn_cb: Callable | None = None
    rescan_cb: Callable | None = None
    analyze_cb: Callable | None = None
    loudness_cb: Callable | None = None
    silence_cb: Callable | None = None
    pd_cb: Callable | None = None
    lyrics_cb: Callable | None = None
    vocals_cb: Callable | None = None
    gaps_cb: Callable | None = None
    pd_export_cb: Callable | None = None
    pd_import_cb: Callable | None = None
    backup_restore_cb: Callable | None = None
    merge_db_cb: Callable | None = None
    export_db_cb: Callable | None = None
    venue_export_cb: Callable | None = None
    venue_import_cb: Callable | None = None
    remote_cb: Callable | None = None
    remote_running: Callable[[], bool] | None = None
    remote_stop_cb: Callable | None = None
    remote_changed: SignalInstance | None = None   # the phone server's `changed` signal
    guests_cb: Callable | None = None
    controller_cb: Callable | None = None
    desk_keys_cb: Callable | None = None
    announce_test_cb: Callable | None = None
    reset_cb: Callable | None = None
    profiles_cb: Callable | None = None
    eq_live_cb: Callable | None = None
    presenter_live_cb: Callable | None = None
    presenter_preview_cb: Callable | None = None
    layout_reset_cb: Callable | None = None


class SettingsDialog(LibraryTabMixin, LookTabMixin, PresenterTabMixin, SoundTabMixin,
                     CartwallTabMixin, PlaySetsTabMixin, AiTabMixin, AnalysisTabMixin,
                     QDialog):
    """Configure the library paths + global search (tab 1) and run every
    analysis / index build, grouped light vs heavy (tab 2)."""

    # The tab the last Settings closed on, for this run of the app only.
    last_tab: int | None = None

    def __init__(self, settings: dict, parent=None,
                 callbacks: SettingsCallbacks | None = None,
                 index_summary=None, n_unanalyzed: int = 0,
                 open_tab: str = ""):
        """`open_tab` "sound", "player" or "cartwall" opens on that tab."""
        cb = callbacks or SettingsCallbacks()
        super().__init__(parent)
        # Modal to the desk only: exec() alone blocks every window of the app,
        # the presenter screen on the other monitor with its ✕ too. Not on a
        # Mac: there a window-modal dialog hangs off the title bar as a sheet.
        if sys.platform != "darwin":
            self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setWindowTitle("⚙  Settings")
        self.setMinimumWidth(560)
        self.settings_in = dict(settings)
        self.profiles_cb = cb.profiles_cb
        # 🎚 Every EQ edit, heard on what plays at once; Cancel sends back
        # what the dialog opened with (SoundTabMixin._eq_edited).
        self.eq_live_cb = cb.eq_live_cb
        # 🖥 Every presenter theme, picture or AI style picked, shown on an open
        # presenter at once; Cancel shows the one the dialog opened with.
        self.presenter_live_cb = cb.presenter_live_cb
        # 🖥 …and drawn small under the list: (key, picture, style, size) → QPixmap.
        self.presenter_preview_cb = cb.presenter_preview_cb
        # 📐 ↺ Reset window layout on the Look tab: the window's dividers.
        self.layout_reset_cb = cb.layout_reset_cb
        self.gaps_cb = cb.gaps_cb
        self.build_cb = cb.build_cb
        self.embed_cb = cb.embed_cb
        self.all_cb = cb.all_cb
        self.maintenance_cb = cb.maintenance_cb
        self.reset_cb = cb.reset_cb
        self.relearn_cb = cb.relearn_cb
        self.rescan_cb = cb.rescan_cb
        self.analyze_cb = cb.analyze_cb
        self.loudness_cb = cb.loudness_cb
        self.silence_cb = cb.silence_cb
        self.pd_cb = cb.pd_cb
        self.lyrics_cb = cb.lyrics_cb
        self.vocals_cb = cb.vocals_cb
        self.venue_export_cb = cb.venue_export_cb
        self.venue_import_cb = cb.venue_import_cb
        self.remote_cb = cb.remote_cb
        self.remote_running = cb.remote_running or (lambda: False)
        self.remote_stop_cb = cb.remote_stop_cb
        self.remote_changed = cb.remote_changed
        self.guests_cb = cb.guests_cb
        self.controller_cb = cb.controller_cb
        self.desk_keys_cb = cb.desk_keys_cb
        self.announce_test_cb = cb.announce_test_cb
        summ = index_summary or {}
        lyt = QVBoxLayout(self)
        tabs = QTabWidget()
        body = QHBoxLayout()
        body.addWidget(tabs)
        lyt.addLayout(body)
        self._setup_general_tab(settings, tabs)
        self._setup_library_tab(settings, tabs)
        self._setup_paths_tab(cb.relearn_cb, settings, tabs)
        self._setup_look_tab(settings, tabs)
        self._setup_presenter_tab(settings, tabs)
        sound_idx = self._setup_sound_tab(settings, tabs)
        self._setup_eq_tab(settings, tabs)
        player_idx = self._setup_player_tab(settings, tabs)
        cart_idx = self._setup_cartwall_tab(settings, tabs)
        announce_idx = self._setup_announce_tab(settings, tabs)
        self._setup_analysis_tab(cb, n_unanalyzed, summ, tabs)
        self._setup_database_tab(cb, tabs)
        sets_idx = self._setup_play_sets_tab(settings, tabs)
        chk_idx = self._setup_checks_tab(cb.gaps_cb, settings, tabs)
        ai_idx = self._setup_ai_tab(tabs)
        self._setup_venue_tab(tabs)
        self._setup_tab_visibility(lyt, tabs, planning_tabs=(chk_idx, ai_idx),
                                   playing_tabs=(sets_idx, cart_idx, announce_idx))
        self._scroll_the_pages(tabs)
        self.tabs = tabs
        self._replace_the_tab_bar_by_a_tree(body)
        # A value off its default is blue, wherever it sits; the legend says so.
        self.marks = ChangedMarks(self._marked_defaults())
        legend = QLabel(i18n.t("<span style=\"color:%s\">Blue</span>: changed from the default")
                        % theme.qcolor(ChangedMarks.CHANGED_INK, "ink").name())
        legend.setStyleSheet("color:#666; font-size:11px;")
        self.bottom_row.insertWidget(0, legend)
        last = SettingsDialog.last_tab
        # The tab the last Settings closed on — unless the app mode hides it.
        if last is not None and tabs.isTabVisible(last):
            tabs.setCurrentIndex(last)
        # 🚦 Check → choose outputs: they are picked on "sound";
        # 🎛 the pad's right-click → the wall's settings on "cartwall".
        opened = {"sound": sound_idx, "player": player_idx,
                  "cartwall": cart_idx}.get(open_tab)
        if opened is not None:
            tabs.setCurrentIndex(opened)

    def _replace_the_tab_bar_by_a_tree(self, body: QHBoxLayout) -> None:
        """🌳 The tabs as a list on the left, 🔎 Find a setting above it; the
        open tab's name heads the page. The dialog widens by the list, as far
        as the screen allows."""
        self.tabs.tabBar().hide()
        self.tree = SettingsTree(self.tabs, {self.advanced_box: self.advanced_btn})
        self.app_mode_combo.currentIndexChanged.connect(self.tree.rebuild)
        # 🔎 A setting is found by its text, wherever it sits.
        self.search = SettingsSearch(self.tree, self)
        nav = QWidget()
        nav.setFixedWidth(NAV_WIDTH)
        nav_lyt = QVBoxLayout(nav)
        nav_lyt.setContentsMargins(0, 0, 0, 0)
        nav_lyt.addWidget(self.search.field)
        nav_lyt.addWidget(self.search.count)
        nav_lyt.addWidget(self.tree, stretch=1)
        body.insertWidget(0, nav)
        self.page_title = QLabel()
        self.page_title.setStyleSheet("font-size:16px; font-weight:600;")
        self.tabs.currentChanged.connect(
            lambda i: self.page_title.setText(self.tabs.tabText(i)))
        self.page_title.setText(self.tabs.tabText(self.tabs.currentIndex()))
        page_lyt = QVBoxLayout()
        page_lyt.addWidget(self.page_title)
        page_lyt.addWidget(self.tabs, stretch=1)
        body.removeWidget(self.tabs)
        body.addLayout(page_lyt, stretch=1)
        avail = self.screen().availableGeometry().width() * 0.9
        self.resize(int(min(self.width() + NAV_WIDTH, avail)), self.height())

    def _marked_defaults(self) -> list[Default]:
        """Every widget ChangedMarks watches. Left out: what ships without
        a default of its own (app mode, language, outputs, EQ bands, the AI
        model)."""
        none: dict = {}
        computed = [
            Default(self.font_scale_combo, theme.font_scale_of(none)),
            Default(self.screen_mode_combo, screen_mode_of(none)),
            Default(self.fullscreen_clock_combo, clock_mode(none)),
            Default(self.loudness_target_combo, loudness_target(none)),
            Default(self.backend_combo, media_backend_of(none)),
            Default(self.tempo_engine_combo, tempo_engine_of(none)),
            Default(self.min_time, mmss(DEFAULTS["check_min_play_secs"])),
            Default(self.max_time, mmss(DEFAULTS["check_max_play_secs"])),
        ]
        opt_in = [] if self.error_reports_chk is None else [
            Default(self.error_reports_chk, DEFAULTS["error_reports"])]
        keyed = (
            (self.global_chk, "global_search"),
            (self.exclude_no_class_chk, "exclude_no_class"),
            (self.update_check_chk, update_check.SETTING),
            (self.m3u_format_combo, "m3u_format"),
            (self.german_terms_chk, "german_dance_terms"),
            (self.time_format_combo, "time_format"),
            (self.waveform_kind_combo, "waveform_kind"),
            (self.dblclick_combo, "dblclick_action"),
            (self.noise_spin, "check_noise_floor_db"),
            (self.heat_chk, "announce_heat"),
            (self.heat_only_chk, "announce_heat_only"),
            (self.lead_chk, "announce_lead"),
            (self.dblclick_plays_chk, "dblclick_plays"),
            (self.loudness_chk, "loudness_eq"),
            (self.mute_sys_chk, "mute_system_sounds"),
            (self.preview_chk, "preview_player"),
            (self.release_audio_chk, "release_audio_idle"),
            (self.remember_chk, "remember_pos"),
            (self.artwork_chk, "show_artwork"),
            (self.waveform_chk, "show_waveform"),
            (self.single_set_chk, "single_set_button"),
            (self.vol_buttons_chk, "vol_buttons"),
            (self.dev_spin, "check_tempo_dev_pct"),
            (self.voice_combo, "announce_voice"),
            (self.presenter_theme_combo, "presenter_theme"),
            (self.celebrate_mode, "celebrate_mode"),
        )
        return (self._sound_defaults() + self._cartwall_defaults()
                + self._play_set_defaults() + computed + opt_in + [
            Default(widget, DEFAULTS[key]) for widget, key in keyed])

    def done(self, result):
        """OK, Cancel or ✕: the next Settings of this session opens on the
        tab this one closes on. 🤖 The AI tab has its own file, written on OK."""
        SettingsDialog.last_tab = self.tabs.currentIndex()
        if result == QDialog.DialogCode.Accepted:
            self._save_ai_config()
        else:
            self._eq_take_back()
            self._presenter_take_back()
        # 🤖 An AI request of the Look tab still running runs out on its own.
        adopt_running_children(self)
        super().done(result)

    def _setup_general_tab(self, settings, tabs):
        """⚙ General: app mode, the 📱 phone remote and error reports."""
        gen_tab = QWidget()
        plyt = QVBoxLayout(gen_tab)
        plyt.setSpacing(10)

        self._add_app_mode_row(plyt, settings)

        self._add_remote_box(plyt)

        self._add_controller_box(plyt)

        # ── 🏷 Untagged titles out of generation, opt-in ──
        self.exclude_no_class_chk = QCheckBox(
            "🏷  Leave titles without a class out of generated playlists")
        self.exclude_no_class_chk.setToolTip(
            "Competition titles whose comment carries no class tag are listed\n"
            "under the '🏷 No class' library category either way. Ticked, they\n"
            "also stay out of the generated playlists, the warm-up and the AI search.")
        self.exclude_no_class_chk.setChecked(
            bool(setting(settings, "exclude_no_class")))
        plyt.addWidget(self.exclude_no_class_chk)

        # ── 🐞 Opt-in error reports, only where the build can send them ──
        self.error_reports_chk = None
        if error_reports.available():
            self.error_reports_chk = QCheckBox(
                "🐞  Send error reports — when the app hits an error, send its "
                "technical details to the developer")
            self.error_reports_chk.setChecked(
                bool(setting(settings, "error_reports")))
            self.error_reports_chk.setToolTip(
                "Goes to the developer's GlitchTip project (app.glitchtip.com),\n"
                "which also sees the IP address a report comes from.\n\n"
                "Sent: the error and where in the program it happened, the last\n"
                "log lines before it (they can name the title that was playing),\n"
                "the operating system and the app version.\n\n"
                "Not sent: your music, your playlists, your computer's name.\n"
                "Your user folder is cut out of every path.\n\n"
                "Off by default. Applies as soon as you save.")
            plyt.addWidget(self.error_reports_chk)

        # ── 🔔 Opt-in update check ──
        self.update_check_chk = QCheckBox(
            "🔔  Check for new versions — once per start, ask GitHub whether a "
            "newer release is out")
        self.update_check_chk.setChecked(
            bool(setting(settings, update_check.SETTING)))
        self.update_check_chk.setToolTip(
            "Asks api.github.com for the latest release. The request carries\n"
            "nothing about you or your music; GitHub sees the IP address it\n"
            "comes from. A newer version is announced once, with a link to\n"
            "its download page. Nothing is downloaded or installed unless you ask.\n\n"
            "Off by default. Applies from the next start.")
        plyt.addWidget(self.update_check_chk)

        plyt.addStretch()
        tabs.addTab(gen_tab, "⚙ General")

    def _add_app_mode_row(self, plyt, settings):
        """Planner, player or both — hidden where the build fixes it."""
        # ── App mode ──
        # A player-only build fixes the mode, so the row would be a control
        # with one usable entry. It is built either way — values() reads it —
        # and only kept off the screen.
        mode_locked = planner.config.player_build()
        mode_lbl = QLabel("<b>App mode</b> — which side of the app is shown:")
        plyt.addWidget(mode_lbl)
        mode_lbl.setVisible(not mode_locked)
        self.app_mode_combo = QComboBox()
        for key, caption, blurb in APP_MODE_CHOICES:
            self.app_mode_combo.addItem(caption, key)
            # addItem is hooked, setItemData is not — see gui/config_panel.py's
            # strategy combo for why it should stay that way.
            self.app_mode_combo.setItemData(
                self.app_mode_combo.count() - 1, i18n.t(blurb),
                Qt.ItemDataRole.ToolTipRole)
        self.app_mode_combo.setCurrentIndex(
            max(0, self.app_mode_combo.findData(app_mode_of(settings))))
        self.app_mode_combo.setToolTip(
            "Planner only hides the tournament floor's playing panel;\n"
            "Player only hides everything that generates or checks a playlist.\n"
            "Nothing is removed — switching back brings it all straight back.")
        plyt.addWidget(self.app_mode_combo)
        self.app_mode_combo.setVisible(not mode_locked)
        mode_sep = hsep()
        plyt.addWidget(mode_sep)
        mode_sep.setVisible(not mode_locked)

    def _add_remote_box(self, plyt):
        """📱 The phone remote's pane and its server button."""
        # ── 📱 Phone remote: its own pane, switched in its own window ──
        # Starting the server here leaves ⚙ Settings open: the window that
        # shows the address, the QR code and the PIN opens on top of it.
        self.remote_box = QGroupBox("📱  Phone remote")
        rlyt = QHBoxLayout(self.remote_box)
        self.remote_info = QLabel(
            "Play, skip, fade and fire pads from a phone's browser on this "
            "network — no app to install. The server's window shows the "
            "address, a QR code that logs the phone in, and the PIN.")
        self.remote_info.setWordWrap(True)
        self.remote_info.setStyleSheet("color:#666; font-size:11px;")
        rlyt.addWidget(self.remote_info, stretch=1)
        self.remote_window_btn = QPushButton()
        self.remote_window_btn.clicked.connect(self._on_remote_btn)
        rlyt.addWidget(self.remote_window_btn)
        # 📨 Guests' song requests: a page of their own, no PIN, nothing it moves.
        guests_btn = QPushButton("📨  Guest requests…")
        guests_btn.setToolTip(
            "Guests search the library on their phones and ask for a title, or\n"
            "leave a few words — it lands in an inbox, and you put it on the\n"
            "wishlist or dismiss it. Nothing a guest sends is played on its own.")
        guests_cb = self.guests_cb
        if guests_cb is not None:
            guests_btn.clicked.connect(lambda: guests_cb(self))
        # Into the layout first, then visible: a widget shown while it has
        # no parent yet flashes up as a window of its own.
        rlyt.addWidget(guests_btn)
        guests_btn.setVisible(guests_cb is not None)
        plyt.addWidget(self.remote_box)
        self.remote_box.setVisible(self.remote_cb is not None)
        self._sync_remote_btn()
        # Stopped or started from the server's own window: follow it.
        if self.remote_changed is not None:
            self.remote_changed.connect(self._sync_remote_btn)

    def _add_controller_box(self, plyt):
        """🎛 The controller and ⌨ keys windows, where the app offers them."""
        # ── 🎛 Hardware controller: its own window, applied as it is set ──
        ctl_box = QGroupBox("🎛  Controller")
        clyt = QHBoxLayout(ctl_box)
        ctl_info = QLabel(
            "Play, skip, fade, set the volume and fire cartwall pads from a USB "
            "MIDI or HID controller — a profile for the Korg nanoKONTROL2 is "
            "built in, any other is learned by pressing its buttons.")
        ctl_info.setWordWrap(True)
        ctl_info.setStyleSheet("color:#666; font-size:11px;")
        clyt.addWidget(ctl_info, stretch=1)
        ctl_btn = QPushButton("🎛  Set up…")
        controller_cb = self.controller_cb
        if controller_cb is not None:
            ctl_btn.clicked.connect(lambda: controller_cb(self))
        clyt.addWidget(ctl_btn)
        ctl_btn.setVisible(controller_cb is not None)
        # ⌨ The same actions on keys — also a Stream Deck's or a keypad's —
        # and the 🎛 wall's keys, in one window.
        keys_btn = QPushButton("⌨  Keys…")
        desk_keys_cb = self.desk_keys_cb
        if desk_keys_cb is not None:
            keys_btn.clicked.connect(lambda: desk_keys_cb(self))
        clyt.addWidget(keys_btn)
        keys_btn.setVisible(desk_keys_cb is not None)
        plyt.addWidget(ctl_box)
        ctl_box.setVisible(self.controller_cb is not None
                           or self.desk_keys_cb is not None)

    def _on_remote_btn(self):
        if self.remote_running():
            if self.remote_stop_cb is not None:
                self.remote_stop_cb()
        elif self.remote_cb is not None:
            self.remote_cb(self)
        self._sync_remote_btn()

    def _sync_remote_btn(self):
        """The button names what a click does: start the server, or stop the
        one that is running."""
        btn = self.remote_window_btn
        if self.remote_running():
            btn.setText("📱  Stop Server")
            btn.setToolTip("Stops the phone remote's server — "
                           "connected phones lose the remote.")
        else:
            btn.setText("📱  Start Server")
            btn.setToolTip(
                "Starts the server and opens its window — stop it there again.\n\n"
                "Only phones on the same network get in, and only with the PIN;\n"
                "wrong PINs lock the phone out for a while.\n"
                "Windows may ask once whether the app may use the network —\n"
                "allow it for private networks.")

    def _setup_paths_tab(self, relearn_cb, settings, tabs):
        """📁 Paths: the folders, the playlist file format and 🧭 Fix paths."""
        paths_tab = QWidget()
        plyt = QVBoxLayout(paths_tab)
        plyt.setSpacing(10)
        self._add_library_path_rows(relearn_cb, settings, plyt)
        self._add_fix_path_rows(settings, plyt)
        # Stretch 1: the folder lists' rows hold a stretch too, and with
        # a 0 here they took the spare height, each list far below its Add….
        plyt.addStretch(1)
        tabs.addTab(paths_tab, "📁 Paths")

    def _add_library_path_rows(self, relearn_cb, settings, plyt):
        """The folders the app reads and writes, and the playlist file format."""
        # ── Save-as default folder ──
        plyt.addWidget(wrapped_label(
            "<b>Save-as folder</b> — where 'Save as M3U…' starts (e.g. D:\\Playlists):"))
        self.save_edit = QLineEdit(settings.get("save_dir", ""))
        plyt.addLayout(self._path_row(self.save_edit))

        # ── Playlist file format (every M3U export) ──
        plyt.addWidget(wrapped_label(
            "<b>Playlist file format</b> — what 'Save as M3U' and the exports write:"))
        self.m3u_format_combo = QComboBox()
        for key, caption in M3U_FORMAT_CHOICES:
            self.m3u_format_combo.addItem(caption, key)
        self.m3u_format_combo.setCurrentIndex(
            max(0, self.m3u_format_combo.findData(setting(settings, "m3u_format"))))
        self.m3u_format_combo.setToolTip(
            "UTF-8 keeps every umlaut and is what current players read.\n"
            "Pick the BOM variant only if an older Windows tool shows 'Ã¼' instead\n"
            "of 'ü'; .m3u8 is the same UTF-8 under the extension some players expect.")
        plyt.addWidget(self.m3u_format_combo)

        # ── Tournament playlists folder (popularity learning) ──
        plyt.addWidget(wrapped_label(
            "<b>Tournament playlists</b> — learned for popularity: .m3u files "
            "and/or tournament folders with copied music (e.g. "
            "H:\\DM Latein 2026):"))
        self.pl_edit = QLineEdit(settings.get("playlist_dir", ""))
        plyt.addLayout(self._path_row(self.pl_edit))
        self._add_missing_folder_note(plyt, self.pl_edit, planner.config.playlist_dir())

        self.relearn_btn = QPushButton("📜  Re-learn playlist popularity…")
        self.relearn_btn.setToolTip(
            "Re-read every M3U and tournament music folder in the tournament\n"
            "playlist folder and rebuild the popularity / co-occurrence index from\n"
            "it — WITHOUT rescanning files or audio. Use after exporting a played\n"
            "tournament so it counts right away.")
        self.relearn_btn.clicked.connect(self._on_relearn_clicked)
        self.relearn_btn.setEnabled(relearn_cb is not None)
        plyt.addWidget(self.relearn_btn)

    def _add_fix_path_rows(self, settings, plyt):
        """Where 🧭 Fix paths looks for a moved track, and the 🏅 background music."""
        # ── Reference path (Fix paths) ──
        plyt.addWidget(wrapped_label(
            "<b>Reference path</b> — base folder the playlist files live in on THIS PC; "
            "🧭 Fix paths re-roots broken references here (e.g. "
            "C:\\Users\\…\\my music\\tanzcds):"))
        self.ref_edit = QLineEdit(settings.get("reference_path", ""))
        plyt.addLayout(self._path_row(self.ref_edit))

        # ── Extra search folders (Fix paths) ──
        plyt.addWidget(wrapped_label(
            "<b>Search folders</b> — where else to look for a track when a playlist "
            "was written on another PC, one folder per line (e.g. F:\\my music and "
            "C:\\Users\\…\\Documents\\datein\\my music):"))
        self.remap_edit = QPlainTextEdit(
            "\n".join(parse_remap_paths(settings.get("remap_paths"))))
        self.remap_edit.setPlaceholderText("F:\\my music\nC:\\Users\\…\\my music")  # i18n: data
        self.remap_edit.setFixedHeight(66)
        self.remap_edit.setToolTip(
            "🧭 Fix paths tries the Reference path first and then these folders,\n"
            "in order, cutting the foreign path down until what is left lands on a\n"
            "real file underneath one of them. A path is only ever rewritten to a\n"
            "file that is actually there.")
        remap_row = QHBoxLayout()
        remap_row.addWidget(self.remap_edit, stretch=1)
        remap_add = QPushButton("Add…")
        remap_add.clicked.connect(lambda: self._append_folder(
            self.remap_edit, "Add a folder to search for tracks"))
        remap_col = QVBoxLayout()
        remap_col.addWidget(remap_add)
        remap_col.addStretch(1)
        remap_row.addLayout(remap_col)
        plyt.addLayout(remap_row)

        # ── 🏅 Entrance and award music (a library category) ──
        plyt.addWidget(wrapped_label(
            "<b>🏅 Background: entrance & awards</b> — a title with one of these "
            "words in its file or folder name, title or comment, comma-separated:"))
        self.ceremony_words_edit = QLineEdit(", ".join(ceremony_words_of(settings)))
        self.ceremony_words_edit.setToolTip(
            "Upper or lower case does not matter, and a part of a word is\n"
            "enough: 'Award' also finds '(Background Award)'. Shown under\n"
            "🏅 in the library's category filter and kept out of generated\n"
            "playlists. Leave it empty to go by the folders below only.")
        plyt.addWidget(self.ceremony_words_edit)
        plyt.addWidget(wrapped_label(
            "…and every title in these folders and below, one folder per line:"))
        self.ceremony_edit = QPlainTextEdit(
            "\n".join(parse_remap_paths(settings.get("ceremony_folders"))))
        self.ceremony_edit.setPlaceholderText("F:\\my music\\Einmarsch")  # i18n: data
        self.ceremony_edit.setFixedHeight(66)
        ceremony_row = QHBoxLayout()
        ceremony_row.addWidget(self.ceremony_edit, stretch=1)
        ceremony_add = QPushButton("Add…")
        ceremony_add.clicked.connect(lambda: self._append_folder(
            self.ceremony_edit, "Entrance and award music folder"))
        ceremony_col = QVBoxLayout()
        ceremony_col.addWidget(ceremony_add)
        ceremony_col.addStretch(1)
        ceremony_row.addLayout(ceremony_col)
        plyt.addLayout(ceremony_row)

    def _setup_checks_tab(self, gaps_cb, settings, tabs):
        """🎵 Checks: the Check-music thresholds."""
        # ═══ Tab 5: Checks — 🎵 Check-music thresholds ═══
        chk_tab = QWidget()
        klyt = QVBoxLayout(chk_tab)
        klyt.setSpacing(6)
        klyt.addWidget(QLabel(
            "<b>🎵 Check music</b> — thresholds used by the tournament checks "
            "(open decks and dragged-in files):"))

        def spin_row(label: str, edit, hint: str):
            row = QHBoxLayout()
            row.addWidget(QLabel(label))
            row.addWidget(edit)
            row.addStretch(1)
            klyt.addLayout(row)
            h = QLabel(hint)
            h.setWordWrap(True)
            h.setStyleSheet("color:#777; font-size:11px; margin-left:2px;")
            klyt.addWidget(h)

        def mmss_edit(secs: int, lo: int, hi: int) -> QTimeEdit:
            e = QTimeEdit()
            e.setDisplayFormat("m:ss")
            e.setTimeRange(mmss(lo), mmss(hi))
            e.setTime(mmss(secs))
            return e

        self.min_time = mmss_edit(
            _int_setting(settings, "check_min_play_secs", DEFAULTS["check_min_play_secs"]), 30, 600)
        spin_row("⏱  Too short — at or below:", self.min_time,
                 "The cut must cover the 1:30–1:45 TSO play time; default 1:45.")

        self.max_time = mmss_edit(
            _int_setting(settings, "check_max_play_secs", DEFAULTS["check_max_play_secs"]), 60, 900)
        spin_row("⏳  Too long — above:", self.max_time,
                 "Only flagged when the ⏳ checkbox in the Music-check window is "
                 "on (Practice playlists); default 4:00.")
        # "Too long" stays above "too short": at or below it every title would be
        # flagged one or the other. Raising the one pushes the other up.
        def keep_max_above(t: QTime):
            self.max_time.setMinimumTime(max(t.addSecs(1), QTime(0, 1, 0)))
        self.min_time.timeChanged.connect(keep_max_above)
        keep_max_above(self.min_time.time())

        self.dev_spin = QSpinBox()
        self.dev_spin.setRange(1, 50)
        self.dev_spin.setSuffix(" %")
        self.dev_spin.setValue(_int_setting(settings, "check_tempo_dev_pct", 10))
        spin_row("⚡  Tempo mismatch — deviation above:", self.dev_spin,
                 "Measured tempo vs the filename label (detector ×2, ×3, ×1.5 … "
                 "slips are excused first); default 10 %.")

        self.noise_spin = QSpinBox()
        self.noise_spin.setRange(-90, -20)
        self.noise_spin.setSuffix(" dB")
        self.noise_spin.setValue(_int_setting(settings, "check_noise_floor_db", DEFAULTS["check_noise_floor_db"]))
        spin_row("🔇  Hiss — noise floor above:", self.noise_spin,
                 "How quiet a track must get somewhere. A clean file reaches its "
                 "lead-in silence, a tape rip never gets below its own hiss; "
                 "default −50 dB. Only flagged when the 🔇 checkbox in the "
                 "Music-check window is on.")
        self.checks_shown = self._check_numbers()

        klyt.addWidget(hsep())
        self.gaps_btn = QPushButton("📊  Library gaps…")
        self.gaps_btn.setToolTip(
            "Library gap dashboard: per dance × class — pool size, tournament-\n"
            "tempo compliance, proven/fresh split and staleness. Thin pools\n"
            "are marked red.")
        self.gaps_btn.setEnabled(gaps_cb is not None)
        self.gaps_btn.clicked.connect(lambda: self.gaps_cb and self.gaps_cb())
        klyt.addWidget(self.gaps_btn)

        klyt.addStretch()
        chk_idx = tabs.addTab(chk_tab, "🎵 Checks")
        return chk_idx

    def _setup_venue_tab(self, tabs):
        """📦 Venue pack: the whole desk — settings, decks, cartwall and keys,
        the music if wanted — home PC to venue laptop in one file."""
        venue_tab = QWidget()
        vlyt = QVBoxLayout(venue_tab)
        intro = QLabel(
            "Take this desk to another PC in one file: the settings, every deck "
            "and wishlist, the 🎛 cartwall with its pads and keys — and, if you "
            "want, the music they use. Folder settings stay with each PC.")
        intro.setWordWrap(True)
        vlyt.addWidget(intro)
        vrow = QHBoxLayout()
        self.venue_export_btn = QPushButton("📦  Export venue pack…")
        self.venue_export_btn.setToolTip(
            "Save this desk to one file to take to another PC: the settings,\n"
            "every deck and wishlist, the 🎛 cartwall with its pads and keys —\n"
            "and, if you want, the music they use. Folder settings stay with\n"
            "each PC.")
        self.venue_export_btn.clicked.connect(
            lambda: self._run_and_close(self.venue_export_cb))
        self.venue_export_btn.setEnabled(self.venue_export_cb is not None)
        vrow.addWidget(self.venue_export_btn)
        self.venue_import_btn = QPushButton("📥  Import venue pack…")
        self.venue_import_btn.setToolTip(
            "Load a venue pack made on another PC. It replaces this PC's\n"
            "settings, decks and cartwall at the next start; what it replaces\n"
            "is kept in a before-venue-import folder next to them.")
        self.venue_import_btn.clicked.connect(
            lambda: self._run_and_close(self.venue_import_cb))
        self.venue_import_btn.setEnabled(self.venue_import_cb is not None)
        vrow.addWidget(self.venue_import_btn)
        vrow.addStretch(1)
        vlyt.addLayout(vrow)
        vlyt.addStretch()
        return tabs.addTab(venue_tab, "📦 Venue pack")

    def _setup_tab_visibility(self, lyt, tabs, planning_tabs, playing_tabs):
        """Tabs that follow the app mode, and the OK/Cancel buttons."""
        # A player-only install never runs the planning checks — and the tab
        # follows the combo above right away, so the dialog stays consistent
        # with what the user just picked.
        # …and the mirror image: a planner-only install has no Playing panel, so
        # the two buttons the play sets configure are nowhere to be pressed,
        # there is no 🎛 cartwall, and no dance is announced.
        def _sync_checks_tab():
            mode = self.app_mode_combo.currentData()
            for index in planning_tabs:
                tabs.setTabVisible(index, mode != "player")
            for index in playing_tabs:
                tabs.setTabVisible(index, mode != "planner")
        _sync_checks_tab()
        self.app_mode_combo.currentIndexChanged.connect(_sync_checks_tab)

        bb = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        # The legend of the blue marks joins it on the left.
        self.bottom_row = QHBoxLayout()
        self.bottom_row.addStretch(1)
        self.bottom_row.addWidget(bb)
        lyt.addLayout(self.bottom_row)

    def _scroll_the_pages(self, tabs):
        """Each page in a scroll area of its own: on a screen shorter than the
        tallest page the page scrolls, and OK / Cancel below stay on screen.
        The dialog still opens at its full size where the screen has room."""
        full = self.sizeHint()
        for i in range(tabs.count()):
            text, visible = tabs.tabText(i), tabs.isTabVisible(i)
            page = tabs.widget(i)
            tabs.removeTab(i)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setWidget(page)
            tabs.insertTab(i, scroll, text)
            tabs.setTabVisible(i, visible)
        guard_wheel(tabs)
        tabs.setCurrentIndex(0)
        tabs.updateGeometry()     # the layout still holds the unwrapped pages' sizes
        # 90 %: the title bar sits outside the dialog's own size.
        avail = self.screen().availableGeometry().size() * 0.9
        self.resize(full.boundedTo(avail))

    def _check_numbers(self) -> dict:
        return {
            "check_min_play_secs": self._mmss_secs(self.min_time),
            "check_max_play_secs": self._mmss_secs(self.max_time),
            "check_tempo_dev_pct": self.dev_spin.value(),
            "check_noise_floor_db": self.noise_spin.value(),
        }

    def _check_values(self) -> dict:
        """The 🎵 Checks thresholds, for values(). An untouched stored number
        the widget clamped is kept (#78), unless that would leave "too long"
        at or below "too short": that pair is saved the way it was shown. An
        unreadable stored value (#37) is never kept."""
        numbers = self._check_numbers()
        readable = {k: v for k, v in self.settings_in.items() if type(v) is int}
        kept = kept_if_untouched(numbers, self.checks_shown, readable)
        if kept["check_max_play_secs"] > kept["check_min_play_secs"]:
            return kept
        return {**kept, "check_min_play_secs": numbers["check_min_play_secs"],
                "check_max_play_secs": numbers["check_max_play_secs"]}

    @staticmethod
    def _mmss_secs(edit: QTimeEdit) -> int:
        """Total seconds of an m:ss QTimeEdit."""
        t = edit.time()
        return t.minute() * 60 + t.second()

    def _path_row(self, edit: QLineEdit) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addWidget(edit, stretch=1)
        btn = QPushButton("Browse…")
        btn.clicked.connect(lambda: self._browse(edit))
        row.addWidget(btn)
        return row

    def _add_missing_folder_note(self, lyt, edit: QLineEdit, in_use: Path) -> None:
        """📁 A red line under a folder field while its folder is not there.

        Here and not in the main window: on a PC without tournament playlists
        the missing folder is a choice, and a permanent red note on the status
        bar was noise. An empty field means the folder in use, `in_use`. The
        folder is looked for off the window's thread; a network share typed
        here is asked once it is stored, half its name is a stranger's."""
        note = QLabel("📁 This folder is not there — no playlist history is learned.")
        note.setObjectName("missingFolderNote")
        note.setWordWrap(True)
        note.setStyleSheet(f"color:{DANGER};")
        lyt.addWidget(note)   # first: shown without a parent it is a window
        stored = edit.text().strip()
        look = PathLook(self, lambda folder: folder.expanduser().is_dir(),
                        lambda there: note.setVisible(there is False))

        def show_state(*, now: bool = False):
            note.hide()
            text = edit.text().strip()
            if text != stored and is_foreign_network(text):
                look.forget()
            else:
                look.ask(Path(text) if text else in_use, now=now)
        edit.textChanged.connect(lambda _text: show_state())
        show_state(now=True)

    def _browse(self, edit: QLineEdit):
        start = edit.text().strip() or music_browse_dir()
        chosen = ask.pick_folder(self, "Select folder", start)
        if chosen:
            # Qt answers with forward slashes; stored that way, the same folder
            # picked again would compare as a change (a restart, a relearn).
            edit.setText(os.path.normpath(chosen))

    def _append_folder(self, edit: QPlainTextEdit, caption: str):
        """Append a browsed folder to one of the folder lists: the search
        folders, the hidden ones, the 🏅 entrance and award ones. They are
        lists — picking one must not replace the one already there."""
        chosen = ask.pick_folder(self, caption, music_browse_dir())
        if not chosen:
            return
        lines = parse_remap_paths(edit.toPlainText())
        lines.append(os.path.normpath(chosen))
        edit.setPlainText("\n".join(parse_remap_paths(lines)))

    def _on_relearn_clicked(self):
        if self.relearn_cb:
            self.accept()
            self.relearn_cb()

    def _on_rescan_clicked(self):
        if self.rescan_cb:
            vals = self.values()
            self.accept()
            self.rescan_cb(vals)

    def _run_and_close(self, cb):
        if cb:
            self.accept()
            cb()

    def values(self) -> dict:
        # Start from the settings handed in: _open_settings saves this dict as a
        # WHOLE, so keys persisted by other panels (play settings, loudness
        # toggle, …) must ride along instead of being dropped.
        vals = dict(self.settings_in)
        vals.update({
            "app_mode": self.app_mode_combo.currentData(),
            "library_dir": self.lib_edit.text().strip(),
            "global_dir": self.glob_edit.text().strip(),
            "save_dir": self.save_edit.text().strip(),
            "backup_dir": self.backup_edit.text().strip(),
            "m3u_format": self.m3u_format_combo.currentData(),
            "playlist_dir": self.pl_edit.text().strip(),
            "reference_path": self.ref_edit.text().strip(),
            "remap_paths": parse_remap_paths(self.remap_edit.toPlainText()),
            "hidden_folders": parse_remap_paths(self.hidden_edit.toPlainText()),
            "ceremony_words": [w.strip() for w in self.ceremony_words_edit.text().split(",")
                               if w.strip()],
            "ceremony_folders": parse_remap_paths(self.ceremony_edit.toPlainText()),
            "global_search": self.global_chk.isChecked(),
            "exclude_no_class": self.exclude_no_class_chk.isChecked(),
            "fullscreen_clock": self.fullscreen_clock_combo.currentData(),
            "theme": self._selected_theme(),
            "presenter_theme": self.presenter_theme(),
            "presenter_picture": self.presenter_picture(),
            "presenter_picture_style": self.presenter_picture_style(),
            "accent_color": self.accent,
            "font_scale": self.font_scale_combo.currentData(),
            "screen_mode": self.screen_mode_combo.currentData(),
            "language": self.language_combo.currentData(),
            "german_dance_terms": self.german_terms_chk.isChecked(),
            **({"error_reports": self.error_reports_chk.isChecked()}
               if self.error_reports_chk is not None else {}),
            update_check.SETTING: self.update_check_chk.isChecked(),
            **self._check_values(),
        })
        vals.update(self._sound_values())
        vals.update(self._cartwall_values())
        vals.update(self._play_sets_values())
        vals.update(self.ai_cli_values())
        return vals
