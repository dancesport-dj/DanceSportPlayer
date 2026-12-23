"""MainWindow's desk-side builders: the settings panel, the left column and
the player bar. The builders that create player/ objects stay in the
launcher, the one module that may wire gui/ and player/ together.

Split off dancesport_gui as a MainWindow mixin.
"""
import importlib.util
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from gui import screen_mode
from gui.config_panel import ConfigPanel
from gui.dialogs import PLAYER_FIRST_START
from gui.hints_label import HintsLabel
from gui.window.layout_store import DEFAULT_SPLITTER_SIZES
from planner import i18n
from shared.appearance import theme

HAS_MULTIMEDIA = importlib.util.find_spec("PySide6.QtMultimedia") is not None

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


class WindowBuildMixin(MainWindowHost):
    """Builds the window's panels and bars; called from MainWindow.__init__."""

    def _setup_config_panel(self):
        """📝 The Planning side's config panel and what its buttons ask for."""
        self.cfg = ConfigPanel()
        self.cfg.generate_requested.connect(self._generate)
        self.cfg.import_requested.connect(self._import_playlist)
        self.cfg.save_btn.clicked.connect(self._save_m3u)
        self.cfg.ai_requested.connect(self._open_ai_dialog)
        self.cfg.ai_playlist_requested.connect(self._generate_ai_playlist)
        self.cfg.ask_ai_requested.connect(self._open_ask_ai)
        self.cfg.ai_log_requested.connect(self._show_ai_log)
        self.cfg.settings_requested.connect(self._open_settings)
        self.cfg.build_all_requested.connect(self._build_all_caches)
        self.cfg.m3u_source_requested.connect(self._browse_source_m3u)
        self.cfg.folders_source_requested.connect(self._choose_source_folders)
        self.cfg.round_strategy_changed.connect(self._on_strategy_changed)
        self.cfg.replay_competition_changed.connect(self._on_replay_competition_changed)
        self.cfg.schedule_parsed.connect(self._on_schedule_parsed)
        self.cfg.timbre_check.toggled.connect(self._on_timbre_toggled)

    def _build_left_column(self):
        """📝/▶ The left column: the mode switch over the two stacked panels."""
        left_box = QWidget()
        left_box.setMinimumWidth(250)
        left_box.setMaximumWidth(640)
        # …kept: with the wide strip the whole of Playing mode stands in the
        # strip, and this column steps aside (see _apply_player_layout).
        self.left_box = left_box
        self.left_col = ll = QVBoxLayout(left_box)
        ll.setContentsMargins(0, 4, 0, 0)
        ll.setSpacing(4)
        mode_row = QHBoxLayout()
        mode_row.setContentsMargins(8, 0, 8, 0)
        mode_row.setSpacing(0)
        self.mode_plan_btn = QPushButton("📝  Planning")
        self.mode_play_btn = QPushButton("▶  Playing")
        for b in (self.mode_plan_btn, self.mode_play_btn):
            b.setCheckable(True)
            b.setFixedHeight(28)
            # Down the column they stretch to its width anyway; in the wide
            # strip they stand on their own and must not squeeze their labels.
            b.setMinimumWidth(112)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setStyleSheet(self.look_parts.get("mode_btn") or (
                "QPushButton{border:1px solid #b9d4f2; background:#f4f7fb;}"
                "QPushButton:checked{background:#1565c0; color:white;"
                " font-weight:bold;}"))
            mode_row.addWidget(b)
        self.mode_plan_btn.setChecked(True)
        self.mode_plan_btn.clicked.connect(lambda: self._set_play_mode(False))
        self.mode_play_btn.clicked.connect(lambda: self._set_play_mode(True))
        # In its own widget so a single-sided install can hide the switch whole
        # (see _apply_app_mode) — there is nothing to switch between there.
        self.mode_row_w = QWidget()
        self.mode_row_w.setLayout(mode_row)
        self.mode_switch_shown = True
        ll.addWidget(self.mode_row_w)
        self.left_stack = QStackedWidget()
        # Index 0 — planning, behind a scroll area for the same reason as the
        # playing panel below: it wants 873 px, and on a 650 px column the
        # layout took the difference out of its children — the style/age/class
        # combos came out 12 px tall, at 450 px 2 px, and the dance checkboxes
        # 2 px instead of 89.
        self.cfg_scroll = QScrollArea()
        self.cfg_scroll.setWidgetResizable(True)
        self.cfg_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.cfg_scroll.setWidget(self.cfg)
        self.cfg.watch_room(self.cfg_scroll.viewport())
        self.left_stack.addWidget(self.cfg_scroll)
        # Index 1 — playing, behind a scroll area rather than straight in the
        # stack. The panel wants ~900 px; on a screen with less than that the
        # layout took the difference out of its children, and the player card —
        # the one thing an operator needs whole — went from 247 px to 26: no
        # transport, no time, no fader. Scrolled, everything keeps its full size
        # and what doesn't fit moves under a scrollbar.
        self.play_scroll = QScrollArea()
        self.play_scroll.setWidgetResizable(True)   # …but still fill a tall screen
        self.play_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.play_scroll.setWidget(self.desks[0].play_panel)
        self.left_stack.addWidget(self.play_scroll)
        ll.addWidget(self.left_stack, stretch=1)
        # ⚡ Generate, 💾 Save, 📂 Import and 🤖 AI under the planning scroll
        # area, not in it: only the setup fields scroll. They go with the
        # planning page (_set_play_mode).
        ll.addWidget(self.cfg.actions_box)
        self.cfg.actions_box.show()
        return left_box

    def _setup_player_bar(self, right, rl, splitter):
        """Hints bar, player bar, undo/redo and the persisted dividers."""
        # Hints bar (between table and player) — hidden until there's something to say
        # 📐 Compact folds them to one line.
        self.hints_lbl = HintsLabel(compact=screen_mode.compact())
        rl.addWidget(self.hints_lbl)

        # Player bar (bottom of right panel)
        player_bar = QWidget()
        player_bar.setFixedHeight(34)
        pb = QHBoxLayout(player_bar)
        # No left margin: the ◂ fold lines up with the panes' left edge above.
        pb.setContentsMargins(0, 2, 4, 2)

        # Undo / redo buttons (mirror Ctrl+Z / Ctrl+Y) for discoverability. They show
        # the number of available steps and go blue⇄grey so it's obvious at a glance
        # whether an undo / redo is possible right now.
        _undo_style = (
            "QToolButton{font-weight:bold; padding:2px 9px; border-radius:4px;}"
            "QToolButton:enabled{color:#1565c0; background:#e7f0fb;"
            " border:1px solid #b9d4f2;}"
            "QToolButton:enabled:hover{background:#d6e6fa;}"
            "QToolButton:disabled{color:#bdbdbd; background:transparent;"
            " border:1px solid #e2e2e2;}")
        # ◂ First in the bar: the 📝/▶ panel's fold (gui.window.main_fold).
        pb.addWidget(self._build_left_fold_btn())
        self.undo_btn = QToolButton()
        self.undo_btn.setText("↶")
        self.undo_btn.setAccessibleName(i18n.t("Undo"))
        self.undo_btn.setStyleSheet(_undo_style)
        self.undo_btn.setEnabled(False)
        self.undo_btn.clicked.connect(self._undo)
        pb.addWidget(self.undo_btn)
        self.redo_btn = QToolButton()
        self.redo_btn.setText("↷")
        self.redo_btn.setAccessibleName(i18n.t("Redo"))
        self.redo_btn.setStyleSheet(_undo_style)
        self.redo_btn.setEnabled(False)
        self.redo_btn.clicked.connect(self._redo)
        pb.addWidget(self.redo_btn)

        self.now_playing = QLabel("No song selected")
        # A file name shows as typed ("Song <Remix>", "Rock & Roll"). Under a 🎨
        # look the label stays auto: the hook swaps the glyph for its icon and
        # escapes the rest itself (shared.appearance.look_icons, 1.2).
        if theme.active_look() is None:
            self.now_playing.setTextFormat(Qt.TextFormat.PlainText)
        self.now_playing.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        pb.addWidget(self.now_playing)

        if not HAS_MULTIMEDIA:
            pb.addWidget(QLabel("(multimedia unavailable)"))

        rl.addWidget(player_bar)
        splitter.addWidget(right)
        splitter.setSizes(list(DEFAULT_SPLITTER_SIZES["main"]))
        # Growing the window (e.g. maximizing) must widen the DECKS, not the left
        # panel — without stretch factors the splitter grows both proportionally.
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        # Neither side folds to nothing: a deck column at width 0 (dragged
        # shut, or a window briefly too narrow for both) was saved with the
        # layout and came back on every start as a window without playlists,
        # and a 📝/▶ panel dragged shut stayed shut, its divider lost at the
        # window's edge. A saved 0 is left out on restore (shuts_a_fixed_pane).
        splitter.setCollapsible(0, False)
        splitter.setCollapsible(1, False)

        # Every draggable divider whose position we persist across sessions, so the
        # user's layout (wishlist height, deck column widths, config-panel width, …)
        # comes back exactly as they left it. Restored at the end of construction.
        self.persist_splitters = {
            "main": self.main_splitter,
            "right": self.grid.right_split,
            "cols": self.grid.decks_split,
            "col1": self.grid.decks_col1,
            "col2": self.grid.decks_col2,
            "cols2": self.grid.decks_split2,
            "col3": self.grid.decks_col3,
            "col4": self.grid.decks_col4,
            # NOTE: _wish_split is NOT here — its layout is persisted per wish-state
            # via _wish_sizes (layout/wish_sizes), replayed by _update_wish_area.
        }
        self._restore_layout()
        self._apply_player_layout()   # …before the mode decides who shows
        if self._settings.get("play_mode") == "playing":
            self._set_play_mode(True)
        # Last, so it overrides the restored 📝/▶ side where the mode demands it.
        self._apply_app_mode()
        if self._settings.pop(PLAYER_FIRST_START, False):
            self._apply_player_first_start()

        self.statusBar().showMessage("Loading library…")
