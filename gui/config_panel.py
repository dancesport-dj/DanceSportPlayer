"""The left-side configuration panel (style/age/class, dances, rounds, strategy).

Extracted from dancesport_gui.py (view split).
"""
import html
import logging

from PySide6.QtCore import (
    QEvent,
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from gui import screen_mode
from gui.common import lbl
from gui.index_gaps import mark_index_gaps
from gui.pool_source import Source
from planner import i18n, terms
from planner.event.competition import CompetitionSpec, parse_competition_schedule
from planner.generate.scoring import FRESH_STRATEGIES, STRATEGIES, STRATEGY_HELP, STRATEGY_LABELS, resolve_strategy
from planner.models import (
    DANCE_STYLES,
    DEFAULT_DANCES,
    RoundConfig,
    RoundTier,
    Strategy,
    best_style_for_dances,
    rounds_from_pattern,
    style_covers_dances,
)
from planner.terms import dance_name
from planner.themes import all_themes
from shared import ask
from shared.plain_text import plain_label
from shared.widgets import hsep, name_by_tip, section_heading

log = logging.getLogger("dancesport.gui.config_panel")

# ─────────────────────────────────────────────────────────────────────────────
# Config Panel (left side)
# ─────────────────────────────────────────────────────────────────────────────
class ConfigPanel(QWidget):
    generate_requested = Signal()
    import_requested = Signal()
    ai_requested = Signal()
    ai_playlist_requested = Signal()
    ask_ai_requested = Signal()
    ai_log_requested = Signal()
    settings_requested = Signal()
    build_all_requested = Signal()       # 🧱 next to the status counts
    m3u_source_requested = Signal()      # 'Browse…' next to the .m3u source
    folders_source_requested = Signal()  # 'Choose…' next to the folder source
    round_strategy_changed = Signal(str, str)   # (round_name, strategy_key)
    replay_competition_changed = Signal(int)    # selected competition index
    schedule_parsed = Signal()        # a fresh schedule was parsed

    def __init__(self, parent=None):
        super().__init__(parent)
        # Resizable via the main splitter (was a hard setFixedWidth, which froze the
        # handle). Keep a sensible min so the controls stay usable and a max so it
        # can't swallow the playlist area; initial width set by splitter.setSizes.
        self.setMinimumWidth(250)
        self.setMaximumWidth(640)
        self.round_cfgs: list[RoundConfig] = []
        self.strategy_combos: dict[str, QComboBox] = {}
        self.scope_checks: dict[str, QCheckBox] = {}   # per-round 🎯 same-comp toggle
        self.last_parsed_rounds: str = ""   # guard against redundant re-parse
        self.rounds_valid = True   # False while the rounds text does not parse (#76)
        # Will be populated in _update_dances
        self.dance_checks: dict[str, QCheckBox] = {}
        # The scroll area's viewport the setup fields fit in (`watch_room`);
        # whether the operator folded or opened the counts by hand; and the
        # viewport height at which they last folded by themselves.
        self.room: QWidget | None = None
        self.details_chosen = False
        self.folded_at = 0

        layout = QVBoxLayout(self)
        self.apply_density()

        # ── Mode switch ──
        layout.addWidget(lbl("Mode:"))
        self.mode_combo = QComboBox()
        # (caption, value) pairs, never addItems: the caption is translated and
        # the value is not. These three strings ARE the mode — fourteen sites
        # compare against them and an autosaved deck carries one in its "mode"
        # field — so everything reads currentData(), never currentText().
        for _mode in ("Favorites", "Theme", "Past Competitions"):
            self.mode_combo.addItem(_mode, _mode)
        layout.addWidget(self.mode_combo)
        layout.addWidget(hsep())

        # The order a competition is thought through: which one, its rounds,
        # then where the music comes from (critique 2026-12-11, issue 3).
        self._build_competition_box(layout)
        self._build_rounds_box()
        self._build_replay_box()
        # Order: replay box sits ABOVE the shared rounds/strategy box
        layout.addWidget(self.replay_box)
        layout.addWidget(self.rounds_box)
        self._build_source_box(layout)

        self._build_theme_box(layout)

        layout.addWidget(hsep())

        # The action buttons sit in a box of their own, which the window pins
        # under the scroll area (`actions_box`): in the panel Generate came at
        # y≈742, below the fold of a 720 px laptop. Hidden until it is placed.
        self.actions_box = QWidget(self)
        actions = QVBoxLayout(self.actions_box)
        actions.setContentsMargins(8, 4, 8, 8)
        actions.setSpacing(5)
        actions.addWidget(hsep())
        self._build_actions(actions)
        # The library status comes last, under the buttons it feeds. Marcel,
        # 2026-12-12: "should the library statistic not better be at end? and
        # generate playlist etc above?"
        actions.addWidget(hsep())
        self._build_status_row(actions)
        self.actions_box.hide()

        layout.addStretch()

        # Connect signals after all widgets exist
        self.style_combo.currentTextChanged.connect(self._update_dances)
        self.class_combo.currentTextChanged.connect(self._update_dances)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)

        # Populate dances + parse default rounds
        self._update_dances()
        self.parse_rounds()

    def apply_density(self):
        """📐 Compact closes the fields up: a row more of them in sight."""
        layout = self.layout()
        if layout is None:
            return
        if screen_mode.compact():
            layout.setContentsMargins(6, 4, 6, 4)
            layout.setSpacing(2)
        else:
            layout.setContentsMargins(8, 8, 8, 8)
            layout.setSpacing(5)

    def _build_source_box(self, layout):
        """Where ⚡ Generate draws from (Favorites mode, like the competition)."""
        self.source_box = QWidget()
        clyt = QVBoxLayout(self.source_box)
        clyt.setContentsMargins(0, 0, 0, 0)
        clyt.setSpacing(5)
        layout.addWidget(self.source_box)
        clyt.addWidget(section_heading("Music source"))

        # ── Where the titles come from ──
        # Default: the scored Favorites library. The other two draw from a
        # hand-picked pool instead — what is parked in the open ⭐ wishlists, or
        # one .m3u file — and then only from it: a dance the pool has no track
        # for stays blank rather than being filled from the whole library.
        clyt.addWidget(lbl("Draw tracks from:"))
        self.source_combo = QComboBox()
        self.source_combo.addItem("⭐  Favorites library", Source.LIBRARY.value)
        self.source_combo.addItem("⭐  Open wishlists", Source.WISHLISTS.value)
        self.source_combo.addItem("📂  An .m3u playlist file", Source.M3U.value)
        self.source_combo.addItem("📁  Chosen library folders", Source.FOLDERS.value)
        self.source_combo.setToolTip(
            "Which titles ⚡ Generate may pick from.\n"
            "Favorites library — everything scanned from your library folder.\n"
            "Open wishlists — only what you parked in the ⭐ wishlists.\n"
            "An .m3u file — only the tracks in that one playlist.\n"
            "With the last two, a dance the pool cannot cover stays blank.")
        clyt.addWidget(self.source_combo)
        self.source_m3u_row = QWidget()
        m3u_hl = QHBoxLayout(self.source_m3u_row)
        m3u_hl.setContentsMargins(0, 0, 0, 0)
        self.source_m3u_edit = QLineEdit()
        self.source_m3u_edit.setPlaceholderText("Choose an .m3u file…")
        m3u_hl.addWidget(self.source_m3u_edit, stretch=1)
        source_m3u_btn = QPushButton("Browse…")
        source_m3u_btn.setFixedWidth(70)
        source_m3u_btn.clicked.connect(self.m3u_source_requested)
        m3u_hl.addWidget(source_m3u_btn)
        self.source_m3u_row.setVisible(False)
        clyt.addWidget(self.source_m3u_row)
        self.source_folders: list[str] = []
        self.source_folders_row = QWidget()
        fol_hl = QHBoxLayout(self.source_folders_row)
        fol_hl.setContentsMargins(0, 0, 0, 0)
        self.source_folders_lbl = QLabel()
        fol_hl.addWidget(self.source_folders_lbl, stretch=1)
        source_folders_btn = QPushButton("Choose…")
        source_folders_btn.setFixedWidth(70)
        source_folders_btn.clicked.connect(self.folders_source_requested)
        fol_hl.addWidget(source_folders_btn)
        self.source_folders_row.setVisible(False)
        clyt.addWidget(self.source_folders_row)
        self.source_combo.currentIndexChanged.connect(self._on_source_changed)
        self.skip_planned_cb = QCheckBox("Skip greyed titles")
        self.skip_planned_cb.setToolTip(
            "Leave out the titles another deck already holds — planned or\n"
            "played (played ones stay in their deck, greyed). The deck this\n"
            "run fills does not count: its content is being replaced.")
        clyt.addWidget(self.skip_planned_cb)

    def _build_competition_box(self, layout):
        """Style, age, class and the dance checkboxes (Favorites mode)."""
        # ── Favorites config (hidden in Theme mode) ──
        self.comp = QWidget()
        clyt = QVBoxLayout(self.comp)
        clyt.setContentsMargins(0, 0, 0, 0)
        clyt.setSpacing(5)
        layout.addWidget(self.comp)
        clyt.addWidget(section_heading("Competition"))

        # ── Dance style ──
        clyt.addWidget(lbl("Dance Style:"))
        self.style_combo = QComboBox()
        self.style_combo.addItems(list(DANCE_STYLES))
        self.style_combo.setCurrentText("Latin")
        clyt.addWidget(self.style_combo)

        # ── Age class ──
        clyt.addWidget(lbl("Age Class:"))
        self.age_combo = QComboBox()
        self.age_combo.addItems([
            "Kinder", "Junioren", "Jugend",
            "Hauptgruppe", "Senioren I", "Senioren II", "Senioren III",
            "Senioren IV", "Senioren V",
        ])
        self.age_combo.setCurrentText("Hauptgruppe")
        clyt.addWidget(self.age_combo)

        # ── Start class ──
        clyt.addWidget(lbl("Start Class:"))
        self.class_combo = QComboBox()
        self.class_combo.addItems(["D", "C", "B", "A", "S"])
        self.class_combo.setCurrentText("S")
        clyt.addWidget(self.class_combo)

        # ── Dances ──
        clyt.addWidget(lbl("Dances:"))
        self.dances_box = QWidget()
        self.dances_layout = QVBoxLayout(self.dances_box)
        self.dances_layout.setContentsMargins(4, 0, 4, 0)
        self.dances_layout.setSpacing(1)
        clyt.addWidget(self.dances_box)
        clyt.addWidget(hsep())

    def _build_rounds_box(self):
        """Rounds, round strategy, auto re-roll and timbre (Favorites + Past Competitions)."""
        # ── Rounds + strategy + options (shared by Favorites & Past Competitions) ──
        self.rounds_box = QWidget()
        rlyt = QVBoxLayout(self.rounds_box)
        rlyt.setContentsMargins(0, 0, 0, 0)
        rlyt.setSpacing(5)

        # ── Rounds ──
        rlyt.addWidget(section_heading("Rounds"))
        rlyt.addWidget(lbl("Heats per round  (e.g. 6-3-2-1):"))
        row_w = QWidget()
        row_hl = QHBoxLayout(row_w)
        row_hl.setContentsMargins(0, 0, 0, 0)
        self.rounds_edit = QLineEdit("6-3-2-1")
        row_hl.addWidget(self.rounds_edit)
        rlyt.addWidget(row_w)
        # The rounds follow the typing; leaving the field judges what is left.
        # textEdited, not textChanged: a deck's own rounds set in code rebuild
        # with that deck's strategies, and must not inherit the last deck's.
        self.rounds_edit.textEdited.connect(self._parse_rounds_while_typing)
        self.rounds_edit.editingFinished.connect(self.parse_rounds)

        # ── Round strategy ──
        self.strategy_group = QGroupBox("Round Strategy")
        self.strategy_lyt = QVBoxLayout(self.strategy_group)
        self.strategy_lyt.setContentsMargins(6, 4, 6, 4)
        self.strategy_lyt.setSpacing(10)
        rlyt.addWidget(self.strategy_group)

        # Contextual explanation of what "Proven"/"New" mean here, updated per mode.
        self.strategy_note = QLabel()
        self.strategy_note.setWordWrap(True)
        self.strategy_note.setStyleSheet("color:#888; font-size:10px;")
        rlyt.addWidget(self.strategy_note)

        # When ticked, changing a strategy combo immediately re-rolls that whole
        # round (live). Untick to only store the new strategy: the generated grid
        # stays as-is and you fix individual slots with the per-song / per-dance ↺
        # buttons (which then draw from the new strategy's pool).
        self.auto_reroll_check = QCheckBox("Auto re-roll round on strategy change")
        self.auto_reroll_check.setChecked(False)
        self.auto_reroll_check.setToolTip(
            "On: changing a round's strategy re-rolls that whole round.\n"
            "Off: keep the current grid and change only the songs you want\n"
            "via the ↺ buttons (they use the newly selected strategy)."
        )
        rlyt.addWidget(self.auto_reroll_check)

        rlyt.addWidget(hsep())

        # ── Options ──
        self.timbre_check = QCheckBox("Use Timbre Similarity")
        self.timbre_check.setChecked(True)
        self.timbre_check.setToolTip(
            "When enabled, songs within a round are scored for\n"
            "timbral similarity to the round's first song.\n"
            "Disable for more varied song choices."
        )
        rlyt.addWidget(self.timbre_check)

    def _build_replay_box(self):
        """Schedule paste, parse and competition pick (Past Competitions mode)."""
        # ── Past Competitions config (above the rounds box; hidden in Favorites mode) ──
        self.replay_box = QWidget()
        plyt = QVBoxLayout(self.replay_box)
        plyt.setContentsMargins(0, 0, 0, 0)
        plyt.setSpacing(5)
        plyt.addWidget(lbl("Paste competition schedule:"))
        self.replay_text = QPlainTextEdit()
        # i18n: data — an example of the schedule the parser reads
        self.replay_text.setPlaceholderText(
            "Fr: U21 STD (50) 4 - 4 - 3 - 2 - 1\n"
            "    SEN I LAT (38) 4 - 3 - 2 - 1\n"
            "So: Youth STD (21) 2 - 2 - 1"
        )
        self.replay_text.setFixedHeight(90)
        plyt.addWidget(self.replay_text)
        replay_parse_btn = QPushButton("Parse schedule")
        replay_parse_btn.clicked.connect(self._parse_schedule)
        plyt.addWidget(replay_parse_btn)
        plyt.addWidget(lbl("Competition:"))
        self.replay_combo = QComboBox()
        self.replay_combo.currentIndexChanged.connect(self._on_replay_selected)
        plyt.addWidget(self.replay_combo)
        plyt.addWidget(lbl(
            "Seeds the grid from songs you played at this\n"
            "class before (matching per-class M3U files)."
        ))
        plyt.addWidget(hsep())
        self.replay_specs: list[CompetitionSpec] = []
        self.replay_box.setVisible(False)

    def _build_theme_box(self, layout):
        """Theme pick and track count (Theme mode)."""
        # ── Theme config (hidden in Favorites mode) ──
        self.theme_box = QWidget()
        tlyt = QVBoxLayout(self.theme_box)
        tlyt.setContentsMargins(0, 0, 0, 0)
        tlyt.setSpacing(5)
        tlyt.addWidget(lbl("Theme:"))
        self.theme_combo = QComboBox()
        self.theme_keys: list[str] = []
        for key, spec in all_themes().items():
            self.theme_keys.append(key)
            self.theme_combo.addItem(spec.get("label", key))
        tlyt.addWidget(self.theme_combo)
        tlyt.addWidget(lbl("Number of tracks:"))
        self.theme_count = QSpinBox()
        self.theme_count.setRange(5, 200)
        self.theme_count.setValue(30)
        tlyt.addWidget(self.theme_count)
        tlyt.addWidget(lbl(
            "Themes use ID3 year tags + themes.json overrides.\n"
            "Decade themes need year data in your MP3s."
        ))
        self.theme_box.setVisible(False)
        layout.addWidget(self.theme_box)

    def _build_actions(self, layout):
        """Generate, Save, Import and the AI playlist row."""
        # ── Action buttons ──
        # Generate replaces the focused deck; with four on screen, say which.
        self.target_lbl = QLabel()
        self.target_lbl.setObjectName("generateTarget")
        self.target_lbl.setWordWrap(True)
        layout.addWidget(self.target_lbl)

        self.generate_btn = QPushButton("⚡  Generate Playlist")
        self.generate_btn.setEnabled(False)
        self.generate_btn.setMinimumHeight(32)
        self.generate_btn.clicked.connect(self.generate_requested)
        layout.addWidget(self.generate_btn)

        self.save_btn = QPushButton("💾  Save M3U")
        self.save_btn.setEnabled(False)
        layout.addWidget(self.save_btn)

        self.import_btn = QPushButton("📂  Import M3U…")
        self.import_btn.setEnabled(False)
        self.import_btn.setToolTip(
            "Load an existing .m3u into the focused deck or wishlist.\n"
            "Decks detect rounds, dances and heats automatically — a final\n"
            "with extra backup variants (e.g. two Sambas) is handled too.\n"
            "A focused wishlist appends the tracks flat."
        )
        self.import_btn.clicked.connect(self.import_requested)
        layout.addWidget(self.import_btn)

        self.ai_playlist_btn = QPushButton("🤖  AI Playlist…")
        self.ai_playlist_btn.setEnabled(False)
        self.ai_playlist_btn.setToolTip(
            "Let a model build the playlist instead of the scoring algorithm.\n"
            "You give it the rules (a default set is filled in), it picks and\n"
            "orders the music — either into the rounds/heats configured above\n"
            "or as one flat list.\n"
            "Runs on your Claude subscription via the claude CLI, with\n"
            "OpenRouter as fallback."
        )
        self.ai_playlist_btn.clicked.connect(self.ai_playlist_requested)

        self.ask_ai_btn = QPushButton("✨  Ask AI…")
        self.ask_ai_btn.setEnabled(False)
        self.ask_ai_btn.setToolTip(
            "Ask anything about your music, e.g. new favorites for a dance\n"
            "that suit kids, or what last year's list lacks. The model plans,\n"
            "the library is searched here, and the result can be rated."
        )
        self.ask_ai_btn.clicked.connect(self.ask_ai_requested)

        # The last conversation is kept until the next run replaces it, so it
        # needs a way back once its window has been closed. Hidden until there
        # is something to reopen.
        self.ai_log_btn = QPushButton("💬")
        self.ai_log_btn.setToolTip(
            "Open the last conversation with the model again.\n"
            "It is kept until the next AI run starts.")
        self.ai_log_btn.setFixedWidth(36)
        self.ai_log_btn.setVisible(False)
        self.ai_log_btn.clicked.connect(self.ai_log_requested)
        ai_row = QHBoxLayout()
        ai_row.setContentsMargins(0, 0, 0, 0)
        ai_row.setSpacing(4)
        ai_row.addWidget(self.ai_playlist_btn, stretch=1)
        ai_row.addWidget(self.ask_ai_btn, stretch=1)
        ai_row.addWidget(self.ai_log_btn)
        layout.addLayout(ai_row)

        # self.ai_btn = QPushButton("🤖  AI Suggestions…")
        # self.ai_btn.setToolTip(
        #     "Ask a free OpenRouter model for song ideas for the selected dance,\n"
        #     "cross-referenced with your library."
        # )
        # self.ai_btn.clicked.connect(self.ai_requested)
        # layout.addWidget(self.ai_btn)

    def _build_status_row(self, layout):
        """The library counts with the 🧱 build and ⚙ settings buttons."""
        # ── Library status (+ settings gear) ──
        status_row = QHBoxLayout()
        status_row.setContentsMargins(0, 0, 0, 0)
        # The one line, and the per-index counts under it: open by default,
        # since Marcel wants to "see all stats there"; ▾ folds them.
        self.details_btn = QToolButton()
        self.details_btn.setArrowType(Qt.ArrowType.RightArrow)
        self.details_btn.setAutoRaise(True)
        self.details_btn.setCheckable(True)
        self.details_btn.setToolTip("Index details (analyzed / total)")
        self.details_btn.toggled.connect(self._toggle_index_details)
        self.details_btn.clicked.connect(self._on_details_chosen)
        status_row.addWidget(self.details_btn, alignment=Qt.AlignmentFlag.AlignTop)
        self.status_lbl = QLabel("Library: loading…")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setTextFormat(Qt.TextFormat.RichText)   # amber when short
        self.status_lbl.setStyleSheet("color: #555; font-size: 11px;")
        status_row.addWidget(self.status_lbl, stretch=1)
        # Straight from the amber counts to the job that fixes them — the same
        # build the ⚙ Settings dialog offers, three clicks deeper.
        self.build_all_btn = QPushButton("🧱")
        self.build_all_btn.setFixedSize(26, 26)
        self.build_all_btn.setVisible(False)
        self.build_all_btn.clicked.connect(self.build_all_requested)
        status_row.addWidget(self.build_all_btn, alignment=Qt.AlignmentFlag.AlignTop)
        self.settings_btn = QPushButton("⚙")
        self.settings_btn.setFixedSize(26, 26)
        self.settings_btn.setToolTip("Settings — library paths, global search & analysis")
        self.settings_btn.clicked.connect(self.settings_requested)
        status_row.addWidget(self.settings_btn, alignment=Qt.AlignmentFlag.AlignTop)
        self.build_all_btn.setAccessibleName(i18n.t("Build all caches"))
        name_by_tip(self.ai_log_btn, self.details_btn, self.settings_btn)
        layout.addLayout(status_row)
        self.details_lbl = QLabel()
        self.details_lbl.setWordWrap(True)
        self.details_lbl.setTextFormat(Qt.TextFormat.RichText)   # coloured count pairs
        self.details_lbl.setStyleSheet("color: #555; font-size: 11px;")
        layout.addWidget(self.details_lbl)
        # Open, except under 📐 Compact: pinned under the buttons, the table
        # would take its rows from the setup fields of a 13" laptop. A start-up
        # choice, so a screen change never undoes the operator's own fold.
        self.details_btn.setChecked(not screen_mode.compact())

    def watch_room(self, viewport: QWidget):
        """Fold the counts while the setup fields would not fit beside them.

        `viewport` is the planning scroll area's: the counts are pinned under
        the buttons below it, so open they take their height from it. Marcel,
        2026-12-12: "keep statistic collaped even if not in compact mode if
        heigh not enough in planning to show it without scrolling".
        """
        self.room = viewport
        viewport.installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj is self.room and event.type() == QEvent.Type.Resize:
            self._fit_index_details()
        return super().eventFilter(obj, event)

    def _on_details_chosen(self, _checked: bool):
        self.details_chosen = True

    def _fit_index_details(self):
        """Open the counts only where the setup fields still fit without a
        scrollbar; leave them alone once the operator chose, and folded
        under 📐 Compact."""
        if self.room is None or self.details_chosen or screen_mode.compact():
            return
        room = self.room.height()
        needed = self.minimumSizeHint().height()
        if self.details_btn.isChecked():
            if self.details_lbl.isVisible() and room < needed:
                self.folded_at = room
                self.details_btn.setChecked(False)
            return
        # Reopen only once the column grew past where the counts folded: an
        # estimate that is a few pixels short would otherwise open and fold
        # them on every resize at the border.
        if room > self.folded_at and room - self._details_height() >= needed:
            self.details_btn.setChecked(True)

    def _details_height(self) -> int:
        """How much the open counts take from the viewport above them."""
        if not self.details_lbl.text():
            return 0
        lay = self.actions_box.layout()
        if lay is None:
            return 0
        margins = lay.contentsMargins()
        width = self.actions_box.width() - margins.left() - margins.right()
        height = (self.details_lbl.heightForWidth(width) if width > 0
                  else self.details_lbl.sizeHint().height())
        return height + lay.spacing()

    def _toggle_index_details(self, shown: bool):
        self.details_btn.setArrowType(
            Qt.ArrowType.DownArrow if shown else Qt.ArrowType.RightArrow)
        # Before the library is loaded there is nothing to show yet.
        self.details_lbl.setVisible(shown and bool(self.details_lbl.text()))

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _on_mode_changed(self, _index=None):
        mode = self.mode_combo.currentData()
        is_theme = (mode == "Theme")
        is_replay = (mode == "Past Competitions")
        # style/age/class/dances only make sense in Favorites mode
        self.comp.setVisible(not is_theme and not is_replay)
        self.source_box.setVisible(not is_theme and not is_replay)
        # rounds + strategy combos shared by Favorites & Past Competitions
        self.rounds_box.setVisible(not is_theme)
        self.replay_box.setVisible(is_replay)
        self.theme_box.setVisible(is_theme)
        if is_theme:
            text = "⚡  Generate Theme Playlist"
        elif is_replay:
            text = "⚡  Generate from History"
        else:
            text = "⚡  Generate Playlist"
        self.generate_btn.setText(text)
        # Strategy defaults differ per mode (replay → all 'proven'); force a rebuild
        if not is_theme:
            self.last_parsed_rounds = ""
            self.parse_rounds()
        self._update_strategy_note()

    def _parse_schedule(self):
        """Parse the pasted schedule into CompetitionSpecs and fill the dropdown."""
        text = self.replay_text.toPlainText()
        specs = parse_competition_schedule(text)
        self.replay_specs = specs
        # New schedule → drop any per-competition work stashes (they no longer match).
        self.schedule_parsed.emit()
        self.replay_combo.blockSignals(True)
        self.replay_combo.clear()
        for spec in specs:
            self.replay_combo.addItem(f"{spec.label}  ({'-'.join(map(str, spec.heats))})")
        self.replay_combo.blockSignals(False)
        if specs:
            self.replay_combo.setCurrentIndex(0)
            self._on_replay_selected(0)
        else:
            ask.warn(
                self, "No competitions parsed",
                "Could not parse any competition lines from the pasted text.\n"
                "Each line needs a class label, a style (STD/LAT) and the\n"
                "heat counts, e.g.  'U21 STD (50) 4 - 4 - 3 - 2 - 1'."
            )

    def _on_replay_selected(self, idx: int):
        if not (0 <= idx < len(self.replay_specs)):
            return
        spec = self.replay_specs[idx]
        self.rounds_edit.setText("-".join(str(h) for h in spec.heats))
        self.last_parsed_rounds = ""   # force rebuild so 'proven' defaults apply
        self.parse_rounds()
        # Let the main window swap the visible grid to this competition's saved work.
        self.replay_competition_changed.emit(idx)


    def _update_dances(self):
        """Rebuild the dance boxes for the style/class on screen and tick that
        class's default set: all five dances from C upwards, four in D (no Wiener
        Walzer in Standard, no Paso Doble in Latin). Switching either combo
        starts from those defaults again -- a hand-picked subset belongs to the
        style it was picked in, not to the one being switched to."""
        style = self.style_combo.currentText()
        cls = self.class_combo.currentText()
        defaults = DEFAULT_DANCES.get(style, {}).get(cls, [])
        all_d = list(DEFAULT_DANCES.get(style, {}).get("S", []))

        # Clear existing checkboxes
        while self.dances_layout.count():
            item = self.dances_layout.takeAt(0)
            w = item.widget() if item is not None else None
            if w:
                w.setParent(None)
        self.dance_checks.clear()

        for d in all_d:
            cb = QCheckBox(dance_name(d, d))
            cb.setChecked(d in defaults)
            self.dance_checks[d] = cb
            self.dances_layout.addWidget(cb)

    def _flag_rounds(self, ok: bool):
        """Mark the rounds field red when its text is not a round pattern."""
        self.rounds_valid = ok
        self.rounds_edit.setStyleSheet("" if ok else "border:1px solid #c0392b;")
        self.rounds_edit.setToolTip("" if ok else i18n.t("Not a round pattern — fix it (e.g. 6-3-2-1)."))

    def _parse_rounds_while_typing(self, text: str):
        """Rebuild on every valid pattern, keeping the strategy and the 🎯 tick
        a round still present had (by name), without a re-roll. A half-typed
        pattern waits for editingFinished to be flagged."""
        if not rounds_from_pattern(text.strip()):
            return
        picked = {name: combo.currentData()
                  for name, combo in self.strategy_combos.items()}
        scoped = {name: box.isChecked() for name, box in self.scope_checks.items()}
        self.parse_rounds()
        for name, box in self.scope_checks.items():
            box.blockSignals(True)
            box.setChecked(scoped.get(name, True))
            box.blockSignals(False)
        for name, combo in self.strategy_combos.items():
            if name in picked:
                combo.blockSignals(True)   # a carried pick is not a user change
                combo.setCurrentIndex(combo.findData(picked[name]))
                combo.blockSignals(False)
                combo.setToolTip(STRATEGY_HELP[combo.currentData()])

    def parse_rounds(self):
        raw = self.rounds_edit.text().strip()
        if raw == self.last_parsed_rounds:
            self._flag_rounds(True)
            return   # text unchanged – keep existing combo selections
        cfgs = rounds_from_pattern(raw)
        if not cfgs:
            self._flag_rounds(False)   # the old rounds stay on screen, but generate refuses
            return   # not remembered: retyping it must be judged again (#76)
        self._flag_rounds(True)
        self.last_parsed_rounds = raw
        self.round_cfgs = cfgs

        # Rebuild strategy UI
        while self.strategy_lyt.count():
            item = self.strategy_lyt.takeAt(0)
            w = item.widget() if item is not None else None
            if w:
                w.setParent(None)
        self.strategy_combos.clear()
        self.scope_checks.clear()

        # Past Competitions seeds per-round from the matching history (final↔final,
        # semi↔semi). Final + semi reuse the perennial finalist songs (top_proven);
        # every earlier round stays 'proven'. Changing a combo live re-rolls that
        # round from its history pool (timbre-matched, library fallback). The 🎯
        # checkbox restricts a round's "proven" pool to THIS competition; unticked,
        # it draws from all your playlists.
        is_replay = (self.mode_combo.currentData() == "Past Competitions")

        def _replay_default(i: int, tier: RoundTier) -> Strategy:
            return (Strategy.TOP_PROVEN if tier in (RoundTier.FINAL, RoundTier.SEMI)
                    else Strategy.PROVEN)

        # As wide as the longest name of these rounds, so every combo lines
        # up in one column and keeps the rest of a narrow panel.
        name_width = max(self.fontMetrics().horizontalAdvance(
            terms.round_name(rc.name)[:20]) for rc in cfgs) + 8
        for i, rc in enumerate(cfgs):
            rw = QWidget()
            rhl = QHBoxLayout(rw)
            rhl.setContentsMargins(0, 0, 0, 0)
            rhl.setSpacing(4)
            lbl = plain_label(terms.round_name(rc.name)[:20])
            # Fixed (not just minimum) width so long names like "2. Zwischenrunde"
            # don't shove their combo further right than short rows ("Finale") —
            # every round's combo then lines up in one clean column.
            lbl.setFixedWidth(name_width)
            rhl.addWidget(lbl)
            combo = QComboBox()
            for j, key in enumerate(STRATEGIES):
                combo.addItem(STRATEGY_LABELS[key], key)
                # addItem's caption goes through the hook; setItemData does
                # not — it carries arbitrary data for arbitrary roles, so it
                # cannot be patched without translating data too. The one
                # tooltip that IS chrome therefore asks for itself.
                combo.setItemData(j, i18n.t(STRATEGY_HELP[key]),
                                  Qt.ItemDataRole.ToolTipRole)
            if is_replay:
                default = _replay_default(i, rc.tier)
            elif rc.strategy:
                # An explicit (restored / user-picked) strategy always wins.
                default = resolve_strategy(rc.tier, rc.prefer_fresh, rc.strategy)
            elif i == 0:
                default = Strategy.ALL    # 1st round → Even Mix (maximum variety)
            elif i == 1:
                default = Strategy.MIXED  # 2nd round → Mostly Proven
            else:
                default = resolve_strategy(rc.tier, rc.prefer_fresh, None)
            combo.setCurrentIndex(STRATEGIES.index(default))
            combo.setToolTip(STRATEGY_HELP[default])
            # Connect AFTER setCurrentIndex so the initial build doesn't fire a
            # spurious live re-roll; only genuine user changes emit.
            combo.currentIndexChanged.connect(
                lambda _i, c=combo: c.setToolTip(STRATEGY_HELP[c.currentData()]))
            combo.currentIndexChanged.connect(
                lambda _i, rn=rc.name, c=combo:
                    self.round_strategy_changed.emit(rn, c.currentData() or ""))
            # Uniform native sizing: a CSS stylesheet (padding) drops Windows combos off
            # native rendering and makes their heights inconsistent — use a fixed height
            # instead so every round's combo is identical. The width may shrink: at a
            # fixed width a narrow panel cut the arrow off.
            combo.setFixedHeight(26)
            combo.setMinimumWidth(80)
            combo.setMaximumWidth(110 if is_replay else 130)
            self.strategy_combos[rc.name] = combo
            rhl.addWidget(combo)

            if is_replay:
                scope = QCheckBox("🎯")
                scope.setChecked(True)   # default: this competition only
                scope.setToolTip(
                    "🎯 ticked: draw this round's songs from THIS competition's "
                    "past lists only.\nUnticked: draw from ALL your playlists."
                )
                # Connect after setChecked so the initial build doesn't re-roll.
                scope.toggled.connect(
                    lambda _on, rn=rc.name, c=combo:
                        self.round_strategy_changed.emit(rn, c.currentData() or ""))
                self.scope_checks[rc.name] = scope
                rhl.addWidget(scope)

            self.strategy_lyt.addWidget(rw)

        self._update_strategy_note()

    def _update_strategy_note(self):
        mode = self.mode_combo.currentData()
        if mode == "Past Competitions":
            self.strategy_note.setText(
                "“Proven” = songs you played in THIS competition's past lists · "
                "“New” = never played.  🎯 keeps a round to this competition; "
                "untick it to draw that round from ALL your playlists."
            )
            self.strategy_note.setVisible(True)
        elif mode == "Theme":
            self.strategy_note.setVisible(False)
        else:
            self.strategy_note.setText(
                "“Proven” = songs in any of your playlists · “New” = in none."
            )
            self.strategy_note.setVisible(True)

    def round_scope(self, round_name: str) -> bool:
        """True if this round should pull 'proven' from THIS competition only
        (🎯 ticked); False to draw from all playlists. Defaults to True."""
        cb = self.scope_checks.get(round_name)
        return cb.isChecked() if cb else True

    # ── Public API ────────────────────────────────────────────────────────────

    def get_config(self) -> tuple[str, str, str, list[str], list[RoundConfig], bool]:
        self.parse_rounds()   # ensure rounds reflect any unsaved edits
        style = self.style_combo.currentText()
        age = self.age_combo.currentText()
        cls = self.class_combo.currentText()
        dances = [d for d, cb in self.dance_checks.items() if cb.isChecked()]
        # Apply user-chosen strategies
        for rc in self.round_cfgs:
            combo = self.strategy_combos.get(rc.name)
            if combo:
                rc.strategy = Strategy.of(combo.currentData())
                rc.prefer_fresh = (rc.strategy in FRESH_STRATEGIES)   # keep legacy flag in sync
        use_timbre = self.timbre_check.isChecked()
        return style, age, cls, dances, self.round_cfgs, use_timbre

    def show_target(self, letter: str, name: str):
        """Name the deck ⚡ Generate will fill: its badge and its title."""
        deck = " ".join(part for part in (letter, name) if part)
        self.target_lbl.setText(i18n.t("Target deck: %s") % deck)

    def apply_config(self, mode=None, style=None, age=None, cls=None, dances=None,
                     replay_idx=None):
        """Push a deck's stored generation settings back into the visible combos.

        Used when switching the active deck so the controls follow the focused
        playlist (e.g. flip back to an 'HGR S Latin' deck and the class combo
        returns to S instead of keeping the other deck's A). Each combo is set
        via findText/setCurrentIndex so the natural signals still fire and the
        dependent dance checkboxes / strategy rows rebuild for the deck.
        """
        if mode:
            i = self.mode_combo.findData(mode)
            if i >= 0:
                self.mode_combo.setCurrentIndex(i)   # → _on_mode_changed (panel toggle)
        # Restore which past-competition this deck was working on. Block signals so
        # we don't re-run the grid-swap (_on_replay_competition_changed) — the deck's
        # rows are already in its own table; we only need the combo to match.
        if (replay_idx is not None and self.replay_specs
                and 0 <= replay_idx < self.replay_combo.count()):
            self.replay_combo.blockSignals(True)
            self.replay_combo.setCurrentIndex(replay_idx)
            self.replay_combo.blockSignals(False)
            spec = self.replay_specs[replay_idx]
            self.rounds_edit.setText("-".join(str(h) for h in spec.heats))
            self.last_parsed_rounds = ""
            self.parse_rounds()
        # When an explicit dance set is given, the style must be one whose checkbox
        # list can actually hold those dances — otherwise a mismatch (e.g. a Latin
        # deck whose `_dances` slipped to Standard codes) would silently drop dances
        # from the panel. Override a non-covering style with the best-fitting one.
        if dances and style and not style_covers_dances(style, dances):
            style = best_style_for_dances(dances) or style
        if style:
            i = self.style_combo.findText(style)
            if i >= 0:
                self.style_combo.setCurrentIndex(i)  # → _update_dances
        if age:
            i = self.age_combo.findText(age)
            if i >= 0:
                self.age_combo.setCurrentIndex(i)
        if cls:
            i = self.class_combo.findText(cls)
            if i >= 0:
                self.class_combo.setCurrentIndex(i)  # → _update_dances
        # Reconcile the dance checkboxes with the deck's actual dance set (the
        # style/class change above already rebuilt them to that style's defaults).
        # An EMPTY list means "this deck has no dance set of its own" — a Theme
        # or player deck never fills `_dances` — and must NOT untick everything:
        # those modes hide the dance box, so the empty panel could not be seen,
        # let alone fixed, and the next Generate / 🤖 AI run refused to start.
        if dances:
            for d, cb in self.dance_checks.items():
                cb.setChecked(d in dances)
            if not any(cb.isChecked() for cb in self.dance_checks.values()):
                # Not one of them fits the style on screen (a stored set of codes
                # no style covers, so the override above found nothing better).
                # Fall back to this class's defaults rather than show an empty
                # box: Generate would refuse to start and nothing would say why.
                self._update_dances()

    def reset_to_defaults(self):
        """Restore the combos/toggles to their initial state (used when a deck is
        cleared): Favorites · Latin · Hauptgruppe · S · 6-3-2-1, style-default dances."""
        # dances=None → the style/class rebuild leaves that style's default checks.
        self.apply_config(mode="Favorites", style="Latin", age="Hauptgruppe", cls="S")
        self._reset_source()
        self.rounds_edit.setText("6-3-2-1")
        self.parse_rounds()

    def _on_source_changed(self, _idx: int = 0):
        """Only the .m3u source needs a path, so its row shows with it."""
        kind = self.get_source()[0]
        self.source_m3u_row.setVisible(kind == Source.M3U)
        self.source_folders_row.setVisible(kind == Source.FOLDERS)

    def skip_planned(self) -> bool:
        """Whether ⚡ Generate leaves out the titles other decks already hold."""
        return self.skip_planned_cb.isChecked()

    def get_source(self) -> tuple[str, str]:
        """(kind, m3u_path) for ⚡ Generate: kind is 'library' (the default),
        'wishlists' or 'm3u'; the path is empty unless kind is 'm3u'."""
        kind = self.source_combo.currentData() or Source.LIBRARY
        path = self.source_m3u_edit.text().strip() if kind == Source.M3U else ""
        return kind, path

    def get_source_folders(self) -> list[str]:
        """The library folders picked for the 'folders' source (names relative
        to the library, "" being its main folder)."""
        return list(self.source_folders)

    def set_source_folders(self, folders: list[str]):
        """Fill in the folders picked in the dialog and select that source."""
        self.source_folders = list(folders)
        n = len(self.source_folders)
        self.source_folders_lbl.setText(
            i18n.t("%d folders chosen") % n if n else i18n.t("No folder chosen"))
        i = self.source_combo.findData(Source.FOLDERS.value)
        if i >= 0:
            self.source_combo.setCurrentIndex(i)

    def set_source_m3u(self, path: str):
        """Fill in a browsed/dropped .m3u and select that source."""
        self.source_m3u_edit.setText(path)
        i = self.source_combo.findData(Source.M3U.value)
        if i >= 0:
            self.source_combo.setCurrentIndex(i)

    def _reset_source(self):
        """Back to the Favorites library — a fresh start never plans from a
        pool the user picked in some earlier session."""
        self.source_combo.setCurrentIndex(0)
        self.source_m3u_edit.clear()
        self.source_folders = []
        self.source_folders_lbl.setText(i18n.t("No folder chosen"))

    def get_mode(self) -> str:
        return self.mode_combo.currentData()

    def get_theme_config(self) -> tuple[str, str, int]:
        """Return (theme_key, theme_label, count) for the selected theme."""
        idx = self.theme_combo.currentIndex()
        key = self.theme_keys[idx] if 0 <= idx < len(self.theme_keys) else ""
        return key, self.theme_combo.currentText(), self.theme_count.value()

    def get_replay_config(self) -> tuple[CompetitionSpec, list[RoundConfig], bool] | None:
        """Return (spec, rounds, use_timbre) for the selected past competition.

        Rounds reflect the strategy-combo choices, so the user can tune how each
        round draws from the matched history pool.
        """
        idx = self.replay_combo.currentIndex()
        if not (0 <= idx < len(self.replay_specs)):
            return None
        spec = self.replay_specs[idx]
        self.parse_rounds()
        for rc in self.round_cfgs:
            combo = self.strategy_combos.get(rc.name)
            if combo:
                rc.strategy = Strategy.of(combo.currentData())
                rc.prefer_fresh = (rc.strategy in FRESH_STRATEGIES)
        return spec, self.round_cfgs, self.timbre_check.isChecked()

    def set_library_status(self, msg: str, enable_generate: bool = False,
                           n_unanalyzed: int = 0, needs_build: bool = False,
                           details: str = ""):
        """`msg` is the one line on show, `details` the per-index counts under
        ▸. `needs_build`: any index of the FAVORITES library is still short
        (see `_index_summary`) — the 🧱 shortcut only offers to fix that scope,
        so a half-built repository index must not put a button on screen."""
        show_build = needs_build or n_unanalyzed > 0
        line = html.escape(msg).replace("\n", "<br>")
        if show_build:
            line = f'<span style="color:#c77700">{line}</span>'
        self.status_lbl.setText(line)
        self.details_lbl.setText(mark_index_gaps(details) if details else "")
        self.details_btn.setVisible(bool(details))
        self._toggle_index_details(self.details_btn.isChecked())
        self._fit_index_details()
        self.build_all_btn.setVisible(show_build)
        if show_build:
            missing = (i18n.t("%s file(s) in the favorites library have no\n"
                              "analysis yet") % f"{n_unanalyzed:,}"
                       if n_unanalyzed > 0 else
                       i18n.t("an index of the favorites library is not complete yet"))
            self.build_all_btn.setToolTip(
                i18n.t("🧱 Build ALL caches — %s. Asks for the scope\n"
                       "first; reuses everything already cached and can be "
                       "cancelled.") % missing)
        if enable_generate:
            self.generate_btn.setEnabled(True)
            self.import_btn.setEnabled(True)
            self.ai_playlist_btn.setEnabled(True)
            self.ask_ai_btn.setEnabled(True)
