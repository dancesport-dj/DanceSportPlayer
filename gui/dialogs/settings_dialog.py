"""The settings dialog: library paths and global search, the analyses and
index builds, playback, the look and the app mode, one tab each.

Split out of gui/dialogs/__init__.py, which keeps the settings persistence
(load_settings, the path fallbacks, the choice tables) this dialog reads.
The 🎨 Look tab is a mixin of its own, in gui/dialogs/settings_look.py,
and so are 🔊 Sound & player, 🎛 Playsets and 🤖 AI, in settings_sound.py,
settings_play_sets.py and settings_ai.py.
"""
import logging
import os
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
)
from gui.dialogs.settings_ai import AiTabMixin
from gui.dialogs.settings_analysis import AnalysisTabMixin
from gui.dialogs.settings_cartwall import CartwallTabMixin
from gui.dialogs.settings_look import LookTabMixin
from gui.dialogs.settings_play_sets import PlaySetsTabMixin
from gui.dialogs.settings_sound import SoundTabMixin, kept_if_untouched
from planner import i18n
from planner.models import ceremony_words_of
from planner.music.paths import parse_remap_paths
from shared import ask, error_reports, update_check
from shared.appearance.icons import DANGER
from shared.audio.audio_files import (
    music_browse_dir,
)
from shared.widgets import (
    guard_wheel,
    hsep,
)

log = logging.getLogger("dancesport.gui")


def _int_setting(settings: dict, key: str, default: int) -> int:
    """A stored whole number, or the default when the file holds something
    else — a hand-edited or damaged value must not stop Settings opening."""
    try:
        return int(settings.get(key, default))
    except (TypeError, ValueError):
        return default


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


class SettingsDialog(LookTabMixin, SoundTabMixin, CartwallTabMixin,
                     PlaySetsTabMixin, AiTabMixin, AnalysisTabMixin, QDialog):
    """Configure the library paths + global search (tab 1) and run every
    analysis / index build, grouped light vs heavy (tab 2)."""

    # The tab the last Settings closed on, for this run of the app only.
    last_tab: int | None = None

    def __init__(self, settings: dict, parent=None,
                 callbacks: SettingsCallbacks | None = None,
                 index_summary=None, n_unanalyzed: int = 0,
                 open_tab: str = ""):
        """`open_tab` "sound" or "cartwall" opens on that tab."""
        cb = callbacks or SettingsCallbacks()
        super().__init__(parent)
        self.setWindowTitle("⚙  Settings")
        self.setMinimumWidth(560)
        self.settings_in = dict(settings)
        self.profiles_cb = cb.profiles_cb
        # 🎚 Every EQ edit, heard on what plays at once; Cancel sends back
        # what the dialog opened with (SoundTabMixin._eq_edited).
        self.eq_live_cb = cb.eq_live_cb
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
        lyt.addWidget(tabs)
        self._setup_general_tab(settings, tabs)
        self._setup_paths_tab(cb.relearn_cb, settings, tabs)
        self._setup_look_tab(settings, tabs)
        sound_idx = self._setup_sound_tab(settings, tabs)
        cart_idx = self._setup_cartwall_tab(settings, tabs)
        self._setup_analysis_tab(cb, n_unanalyzed, summ, tabs)
        sets_idx = self._setup_play_sets_tab(settings, tabs)
        chk_idx = self._setup_checks_tab(cb.gaps_cb, settings, tabs)
        ai_idx = self._setup_ai_tab(tabs)
        self._setup_venue_tab(tabs)
        self._setup_tab_visibility(chk_idx, lyt, sets_idx, cart_idx, ai_idx, tabs)
        self._scroll_the_pages(tabs)
        self.tabs = tabs
        last = SettingsDialog.last_tab
        # The tab the last Settings closed on — unless the app mode hides it.
        if last is not None and tabs.isTabVisible(last):
            tabs.setCurrentIndex(last)
        # 🚦 Check → choose outputs: they are picked on "sound";
        # 🎛 the pad's right-click → the wall's settings on "cartwall".
        opened = {"sound": sound_idx, "cartwall": cart_idx}.get(open_tab)
        if opened is not None:
            tabs.setCurrentIndex(opened)

    def done(self, result):
        """OK, Cancel or ✕: the next Settings of this session opens on the
        tab this one closes on. 🤖 The AI tab has its own file, written on OK."""
        SettingsDialog.last_tab = self.tabs.currentIndex()
        if result == QDialog.DialogCode.Accepted:
            self._save_ai_config()
        else:
            self._eq_take_back()
        super().done(result)

    def _setup_general_tab(self, settings, tabs):
        """⚙ General: app mode, the 📱 phone remote, global search and error
        reports."""
        gen_tab = QWidget()
        plyt = QVBoxLayout(gen_tab)
        plyt.setSpacing(10)

        self._add_app_mode_row(plyt, settings)

        self._add_remote_box(plyt)

        self._add_controller_box(plyt)

        # ── Global search opt-in ──
        self.global_chk = QCheckBox(
            "🌐  Global search — match dropped files against the whole repository "
            "(default: favorites library only)")
        self.global_chk.setChecked(bool(settings.get("global_search", False)))
        plyt.addWidget(self.global_chk)

        note = QLabel(
            "Global search needs the repo's audio analyzed once (⚗ Analysis tab). "
            "Analysis only <i>reads</i> your files — it never modifies them. "
            "Results are cached, so repeat searches are fast.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#666; font-size:11px;")
        plyt.addWidget(note)

        # ── 🏷 Untagged titles out of generation, opt-in ──
        self.exclude_no_class_chk = QCheckBox(
            "🏷  Leave titles without a class out of generated playlists")
        self.exclude_no_class_chk.setToolTip(
            "Competition titles whose comment carries no class tag are listed\n"
            "under the '🏷 No class' library category either way. Ticked, they\n"
            "also stay out of the generated playlists, the warm-up and the AI search.")
        self.exclude_no_class_chk.setChecked(
            bool(settings.get("exclude_no_class", False)))
        plyt.addWidget(self.exclude_no_class_chk)

        # ── 🐞 Opt-in error reports, only where the build can send them ──
        self.error_reports_chk = None
        if error_reports.available():
            self.error_reports_chk = QCheckBox(
                "🐞  Send error reports — when the app hits an error, send its "
                "technical details to the developer")
            self.error_reports_chk.setChecked(
                bool(settings.get("error_reports", False)))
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
            bool(settings.get(update_check.SETTING, False)))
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
        plyt.addStretch()
        tabs.addTab(paths_tab, "📁 Paths")

    def _add_library_path_rows(self, relearn_cb, settings, plyt):
        """The folders the app reads and writes, and the playlist file format."""
        # ── Favorites library path ──
        plyt.addWidget(QLabel(
            "<b>Favorites library</b> — scanned on start (your tanzcds folder):"))
        self.lib_edit = QLineEdit(settings.get("library_dir", ""))
        plyt.addLayout(self._path_row(self.lib_edit))

        # ── Whole-repo path ──
        plyt.addWidget(QLabel(
            "<b>Whole music repository</b> — used by global search (e.g. F:\\my music):"))
        self.glob_edit = QLineEdit(settings.get("global_dir", ""))
        plyt.addLayout(self._path_row(self.glob_edit))
        self.rescan_btn = QPushButton("🔄  Scan repository for new titles")
        self.rescan_btn.setToolTip(
            "Walk the whole music repository folder and read the tags of new and\n"
            "changed files, so 🌐 Whole library in the library pane and the global\n"
            "search know every title. No audio analysis; the scan runs in the\n"
            "background, its progress in the status bar.")
        self.rescan_btn.clicked.connect(self._on_rescan_clicked)
        self.rescan_btn.setEnabled(self.rescan_cb is not None)
        plyt.addWidget(self.rescan_btn)

        # ── Save-as default folder ──
        plyt.addWidget(QLabel(
            "<b>Save-as folder</b> — where 'Save as M3U…' starts (e.g. D:\\Playlists):"))
        self.save_edit = QLineEdit(settings.get("save_dir", ""))
        plyt.addLayout(self._path_row(self.save_edit))

        # ── Playlist file format (every M3U export) ──
        plyt.addWidget(QLabel(
            "<b>Playlist file format</b> — what 'Save as M3U' and the exports write:"))
        self.m3u_format_combo = QComboBox()
        for key, caption in M3U_FORMAT_CHOICES:
            self.m3u_format_combo.addItem(caption, key)
        self.m3u_format_combo.setCurrentIndex(
            max(0, self.m3u_format_combo.findData(settings.get("m3u_format", "utf-8"))))
        self.m3u_format_combo.setToolTip(
            "UTF-8 keeps every umlaut and is what current players read.\n"
            "Pick the BOM variant only if an older Windows tool shows 'Ã¼' instead\n"
            "of 'ü'; .m3u8 is the same UTF-8 under the extension some players expect.")
        plyt.addWidget(self.m3u_format_combo)

        # ── Tournament playlists folder (popularity learning) ──
        plyt.addWidget(QLabel(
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
        """Where 🧭 Fix paths looks for a moved track, and the excluded folders."""
        # ── Reference path (Fix paths) ──
        plyt.addWidget(QLabel(
            "<b>Reference path</b> — base folder the playlist files live in on THIS PC; "
            "🧭 Fix paths re-roots broken references here (e.g. "
            "C:\\Users\\…\\my music\\tanzcds):"))
        self.ref_edit = QLineEdit(settings.get("reference_path", ""))
        plyt.addLayout(self._path_row(self.ref_edit))

        # ── Extra search folders (Fix paths) ──
        plyt.addWidget(QLabel(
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

        # ── Excluded folders (both libraries) ──
        plyt.addWidget(QLabel(
            "<b>Excluded folders</b> — titles in these folders and below stay out "
            "of the library, one folder per line:"))
        self.hidden_edit = QPlainTextEdit(
            "\n".join(parse_remap_paths(settings.get("hidden_folders"))))
        self.hidden_edit.setPlaceholderText("F:\\my music\\Party\nF:\\my music\\Hörbücher")  # i18n: data
        self.hidden_edit.setFixedHeight(66)
        self.hidden_edit.setToolTip(
            "Left out of ⭐ Favorites and 🌐 Whole library alike: not shown, not\n"
            "searched, never suggested. Nothing on disk changes, and the tags\n"
            "read so far stay cached, so a folder taken off the list is back\n"
            "after a restart.")
        hidden_row = QHBoxLayout()
        hidden_row.addWidget(self.hidden_edit, stretch=1)
        hidden_add = QPushButton("Add…")
        hidden_add.clicked.connect(lambda: self._append_folder(
            self.hidden_edit, "Hide a folder from the library"))
        hidden_col = QVBoxLayout()
        hidden_col.addWidget(hidden_add)
        hidden_col.addStretch(1)
        hidden_row.addLayout(hidden_col)
        plyt.addLayout(hidden_row)

        # ── 🏅 Entrance and award music (a library category) ──
        plyt.addWidget(QLabel(
            "<b>🏅 Background: entrance & awards</b> — a title with one of these "
            "words in its file or folder name, title or comment, comma-separated:"))
        self.ceremony_words_edit = QLineEdit(", ".join(ceremony_words_of(settings)))
        self.ceremony_words_edit.setToolTip(
            "Upper or lower case does not matter, and a part of a word is\n"
            "enough: 'Award' also finds '(Background Award)'. Shown under\n"
            "🏅 in the library's category filter and kept out of generated\n"
            "playlists. Leave it empty to go by the folders below only.")
        plyt.addWidget(self.ceremony_words_edit)
        plyt.addWidget(QLabel(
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
            e.setTimeRange(QTime(0, lo // 60, lo % 60), QTime(0, hi // 60, hi % 60))
            e.setTime(QTime(0, secs // 60, secs % 60))
            return e

        self.min_time = mmss_edit(
            _int_setting(settings, "check_min_play_secs", 105), 30, 600)
        spin_row("⏱  Too short — at or below:", self.min_time,
                 "The cut must cover the 1:30–1:45 TSO play time; default 1:45.")

        self.max_time = mmss_edit(
            _int_setting(settings, "check_max_play_secs", 240), 60, 900)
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
        self.noise_spin.setValue(_int_setting(settings, "check_noise_floor_db", -50))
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

    def _setup_tab_visibility(self, chk_idx, lyt, sets_idx, cart_idx, ai_idx, tabs):
        """Tabs that follow the app mode, and the OK/Cancel buttons."""
        # A player-only install never runs the planning checks — and the tab
        # follows the combo above right away, so the dialog stays consistent
        # with what the user just picked.
        # …and the mirror image: a planner-only install has no Playing panel, so
        # the two buttons the play sets configure are nowhere to be pressed, and
        # there is no 🎛 cartwall either.
        def _sync_checks_tab():
            mode = self.app_mode_combo.currentData()
            tabs.setTabVisible(chk_idx, mode != "player")
            tabs.setTabVisible(ai_idx, mode != "player")
            tabs.setTabVisible(sets_idx, mode != "planner")
            tabs.setTabVisible(cart_idx, mode != "planner")
        _sync_checks_tab()
        self.app_mode_combo.currentIndexChanged.connect(_sync_checks_tab)

        bb = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lyt.addWidget(bb)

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
        bar was noise. An empty field means the folder in use, `in_use`."""
        note = QLabel("📁 This folder is not there — no playlist history is learned.")
        note.setObjectName("missingFolderNote")
        note.setStyleSheet(f"color:{DANGER};")
        lyt.addWidget(note)   # first: shown without a parent it is a window

        def show_state():
            text = edit.text().strip()
            folder = Path(text).expanduser() if text else in_use
            note.setVisible(not folder.is_dir())
        edit.textChanged.connect(show_state)
        show_state()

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
        return vals
