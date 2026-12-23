"""AI dialogs: OpenRouter song suggestions.

Extracted 1:1 from gui/dialogs/__init__.py in the big-module split; gui.dialogs
re-exports the class(es), so existing importers keep working unchanged.
The transcript window (the chat bubbles) lives in gui.dialogs.ai_transcript."""
import datetime
import logging
import re
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import (
    Qt,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSlider,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gui.ai_workers import OpenRouterModelsWorker, SuggestionMatchWorker, TieredChatWorker
from gui.common import (  # noqa: F401  (shared primitives)
    C_DANCE_BG,
    C_DANCE_FG,
    C_DEFAULT,
    C_NEW_FG,
    C_POP_FG,
    C_ROUND_BG,
    C_ROUND_FG,
    C_ROW_EVEN,
    C_ROW_ODD,
    C_SIM_FG,
    C_WARN_FG,
    BusyDialog,
    LoadingDialog,
    apply_taskbar_icon,
    entry_tooltip,
    fmt_duration,
    fmt_track_secs,
    lbl,
    open_folder,
    open_in_default_player,
    reveal_in_explorer,
    sanitize_filename,
)
from gui.drop_widgets import DragTable, DroppedFilesList, DropZone, MultiFileDropZone, PathListWidget  # noqa: F401
from gui.workers import adopt_running_children
from planner import i18n
from planner.event import event_plan
from planner.event.competition import CompetitionSpec, parse_competition_schedule
from planner.generate import llm, llm_backend
from planner.generate.ai import (
    DEFAULT_API_BASE,
    FREE_MODELS_FALLBACK,
    api_host,
    build_track_prompt,
    load_openrouter_config,
    parse_ai_suggestions,
    save_openrouter_config,
)
from planner.models import DANCE_NAMES, DEFAULT_DANCES
from planner.settings_defaults import setting
from shared import ask

log = logging.getLogger("dancesport.gui")


# ─────────────────────────────────────────────────────────────────────────────
# AI Suggestions Dialog
# ─────────────────────────────────────────────────────────────────────────────
class AiSuggestDialog(QDialog):
    """Ask a model for song ideas, cross-referenced with the library: the CLI
    and the OpenAI-compatible host below, in the order ⚙ Settings → 🤖 AI sets."""

    COLS = ["▶", "Lib", "Artist", "Title", "Local match"]

    def __init__(self, lib, parent=None, play_cb=None,
                 dance=None, seed_title=None, theme=None, cli_model="", config_dir=""):
        super().__init__(parent)
        self.setWindowTitle("AI Song Suggestions")
        self.resize(620, 520)
        self.lib = lib
        self.play_cb = play_cb
        self.dance = dance
        self.theme = theme
        self.cli_model = cli_model or llm_backend.CLAUDE_MODEL
        self.config_dir = config_dir
        self.row_paths: list[Path | None] = []
        self.cur_row = -1
        self.chat: TieredChatWorker | None = None
        self.matcher: SuggestionMatchWorker | None = None
        self.models: OpenRouterModelsWorker | None = None
        # "Close" accepts and Esc rejects; neither sends a closeEvent.
        self.finished.connect(lambda _=0: self._stop_preview())

        cfg = load_openrouter_config()
        lyt = QVBoxLayout(self)

        # Where to ask — OpenRouter unless another OpenAI-compatible host is named
        brow = QHBoxLayout()
        brow.addWidget(QLabel("API base URL:"))
        self.base_edit = QComboBox()
        self.base_edit.setEditable(True)
        self.base_edit.addItems([DEFAULT_API_BASE, "https://api.mammouth.ai/v1"])
        self.base_edit.setCurrentText(cfg.get("base_url", "") or DEFAULT_API_BASE)
        self.base_edit.setToolTip(
            i18n.t("Any OpenAI-compatible /chat/completions host.") + "\n"
            "OpenRouter: " + DEFAULT_API_BASE + "\n"
            "Mammouth:   https://api.mammouth.ai/v1")  # i18n: data
        brow.addWidget(self.base_edit, stretch=1)
        lyt.addLayout(brow)

        # API key
        lyt.addWidget(QLabel("API key  (free OpenRouter key from openrouter.ai/keys):"))
        # The key as it opened: it may come from the environment (9.A).
        self.key_given = cfg.get("api_key", "")
        self.key_edit = QLineEdit(self.key_given)
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("sk-or-…")
        lyt.addWidget(self.key_edit)

        # Model + load-free-models
        mrow = QHBoxLayout()
        mrow.addWidget(QLabel("Model:"))
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        models = list(dict.fromkeys(FREE_MODELS_FALLBACK + [cfg.get("model", "")]))
        self.model_combo.addItems([m for m in models if m])
        self.model_combo.setCurrentText(cfg.get("model", FREE_MODELS_FALLBACK[0]))
        mrow.addWidget(self.model_combo, stretch=1)
        self.load_btn = QPushButton("Load models")
        self.load_btn.clicked.connect(self._load_models)
        mrow.addWidget(self.load_btn)
        lyt.addLayout(mrow)

        # Context / seed
        crow = QHBoxLayout()
        crow.addWidget(QLabel("Context:"))
        seed = seed_title or (DANCE_NAMES.get(dance, dance) if dance else "") or (theme or "")
        self.ctx_edit = QLineEdit(seed)
        self.ctx_edit.setPlaceholderText("e.g. a song title, mood, or leave blank")
        crow.addWidget(self.ctx_edit, stretch=1)
        crow.addWidget(QLabel("Count:"))
        self.count = QSpinBox()
        self.count.setRange(3, 40)
        self.count.setValue(12)
        crow.addWidget(self.count)
        lyt.addLayout(crow)

        # Get button + status
        grow = QHBoxLayout()
        self.get_btn = QPushButton("🤖  Get Suggestions")
        self.get_btn.clicked.connect(self._get)
        grow.addWidget(self.get_btn)
        self.status = QLabel("")
        self.status.setStyleSheet("color:#666; font-size:11px;")
        grow.addWidget(self.status, stretch=1)
        lyt.addLayout(grow)

        # Results table
        self.table = DragTable(self.row_paths)
        self.table.setColumnCount(len(self.COLS))
        self.table.setHorizontalHeaderLabels(self.COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setShowGrid(False)
        self.table.setDragEnabled(True)
        self.table.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        lyt.addWidget(self.table, stretch=1)

        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        lyt.addWidget(close)

    # ── Free model list ────────────────────────────────────────────────────────
    def _load_models(self):
        self.load_btn.setEnabled(False)
        self.status.setText("Fetching the model list…")
        self.models = OpenRouterModelsWorker(self.key_edit.text().strip(), self,
                                              base_url=self._base_url())
        self.models.done.connect(self._on_models)
        self.models.error.connect(self._on_models_error)
        self.models.start()

    def _on_models(self, models):
        cur = self.model_combo.currentText()
        self.model_combo.clear()
        self.model_combo.addItems(models or FREE_MODELS_FALLBACK)
        if cur:
            self.model_combo.setCurrentText(cur)
        self.status.setText(i18n.t("%d models loaded.") % len(models))
        self.load_btn.setEnabled(True)

    def _on_models_error(self, msg):
        self.status.setText("Could not fetch models (using fallback list).")
        self.load_btn.setEnabled(True)

    def _base_url(self) -> str:
        return self.base_edit.currentText().strip() or DEFAULT_API_BASE

    # ── Get suggestions ──────────────────────────────────────────────────────────
    def _get(self):
        key = self.key_edit.text().strip()
        model = self.model_combo.currentText().strip()
        # No key is no stop: the CLI may answer, and when it cannot either the
        # error names both failures.
        # An untouched key stays where it came from, as in Settings (#38).
        if not save_openrouter_config(key if key != self.key_given else None,
                                      model, self._base_url()):
            self._warn_config_not_saved(model)
        ctx = self.ctx_edit.text().strip()
        system, user = build_track_prompt(
            dance=self.dance, seed_title=ctx or None,
            theme=self.theme, n=self.count.value(),
        )
        self.get_btn.setEnabled(False)
        self.status.setText("Asking the model…")
        # What the dialog shows goes along, so a failed save costs nothing now.
        self.chat = TieredChatWorker(system, user, model=self.cli_model,
                                     config_dir=self.config_dir, parent=self,
                                     host=dict(api_key=key, model=model,
                                               base_url=self._base_url()))
        self.chat.done.connect(self._on_reply)
        self.chat.error.connect(self._on_reply_error)
        self.chat.start()

    def _warn_config_not_saved(self, model: str):
        # The request still goes out with the typed key; only the next start
        # would not find it.
        log.warning("🤖 AI suggestion settings were not saved completely\n"
                    "model: %s\n"
                    "host: %s", model, api_host(self._base_url()))
        ask.warn(
            self, i18n.t("AI settings"),
            i18n.t("The AI settings could not be saved completely: the "
                   "file could not be written, or the old API key is still "
                   "in the credential store. Check the session log."))

    def _on_reply_error(self, msg):
        self.get_btn.setEnabled(True)
        self.status.setText("Failed.")
        if not self.isVisible():
            # The worker outlives a closed dialog: no modal over the desk for it.
            log.warning("🤖 AI suggestion failed after the dialog was closed\n"
                        "error: %s", msg)
            return
        ask.error(self, "AI Error", msg)

    def _on_reply(self, text: str):
        suggestions = parse_ai_suggestions(text)
        if not suggestions:
            self.get_btn.setEnabled(True)
            self.status.setText("No parseable suggestions returned.")
            return
        self.status.setText("Matching against your library…")
        self.matcher = SuggestionMatchWorker(self.lib, suggestions, self)
        self.matcher.done.connect(self._on_matched)
        self.matcher.error.connect(self._on_reply_error)
        self.matcher.start()

    def _on_matched(self, matched):
        self.get_btn.setEnabled(True)
        owned = sum(1 for m in matched if m["entry"])
        self.status.setText(i18n.t("%d suggestions — %d in your library.") % (len(matched), owned))
        self._populate(matched)

    def _populate(self, matched):
        # The playing row is gone with the old list: kept as current, the new
        # list's ▶ in that row would stop instead of play.
        self._stop_preview()
        self.row_paths = []
        self.table.setRowCount(len(matched))
        ctr = Qt.AlignmentFlag.AlignCenter
        for r, m in enumerate(matched):
            s = m["suggestion"]
            entry = m["entry"]
            self.row_paths.append(entry.path if entry else None)

            play_btn = QPushButton("▶")
            play_btn.setAccessibleName(i18n.t("Play / stop this title"))
            play_btn.setFixedSize(26, 20)
            play_btn.setStyleSheet("padding: 0;")
            if entry and self.play_cb:
                play_btn.clicked.connect(lambda _, rr=r: self._toggle_play(rr))
            else:
                play_btn.setEnabled(False)
            self.table.setCellWidget(r, 0, play_btn)

            lib_it = QTableWidgetItem("✓" if entry else "–")
            lib_it.setTextAlignment(ctr)
            lib_it.setForeground(C_SIM_FG if entry else C_DEFAULT)
            self.table.setItem(r, 1, lib_it)
            self.table.setItem(r, 2, QTableWidgetItem(s.get("artist", "")[:30]))
            self.table.setItem(r, 3, QTableWidgetItem(s.get("title", "")[:50]))
            # Whose song matched: the title alone can be another artist's.
            match_txt = entry.title[:40] if entry else ""
            if entry and entry.tag_artist:
                match_txt = f"{entry.tag_artist[:30]} – {match_txt}"
            mi = QTableWidgetItem(match_txt)
            mi.setForeground(C_SIM_FG if entry else C_DEFAULT)
            self.table.setItem(r, 4, mi)
        self.table.paths = self.row_paths
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        for c in (0, 1, 2, 4):
            self.table.horizontalHeader().setSectionResizeMode(
                c, QHeaderView.ResizeMode.ResizeToContents)

    def _toggle_play(self, row: int):
        if not self.play_cb:
            return
        path = self.row_paths[row] if 0 <= row < len(self.row_paths) else None
        if path is None:
            return
        if row == self.cur_row:
            self._set_btn(row, "▶")
            self.cur_row = -1
            self.play_cb(None)
            return
        if self.cur_row >= 0:
            self._set_btn(self.cur_row, "▶")
        self.cur_row = row
        self._set_btn(row, "■")
        self.play_cb(path)

    def _set_btn(self, row, text):
        w = self.table.cellWidget(row, 0)
        if isinstance(w, QPushButton):
            w.setText(text)

    def _stop_preview(self):
        if self.cur_row >= 0 and self.play_cb:
            self.play_cb(None)
        self.cur_row = -1

    def closeEvent(self, event):
        self._stop_preview()
        super().closeEvent(event)

    def done(self, result: int):
        """Close and Esc end here. The opener deletes the dialog after
        `exec()`: a chat, match or model request still running would go down
        with it and abort the process, so it runs out on its own."""
        adopt_running_children(self)
        super().done(result)


# ─────────────────────────────────────────────────────────────────────────────
# 🏆 Event: a whole day of competitions, planned from its history
# ─────────────────────────────────────────────────────────────────────────────
EVENT_CLASSES = ("S", "A", "B", "C", "D")
# The variants offered before "Last year, renewed" came: a choice saved then
# did not leave that one out on purpose.
VARIANTS_BEFORE_RENEWED = ("like_last_year", "proven_fresh", "variety")
STD_CODES = set(DEFAULT_DANCES['Standard']['S'])
LAT_CODES = set(DEFAULT_DANCES['Latin']['S'])


def _edited_spec(base: CompetitionSpec, label: str, cls: str, dances: str,
                 heats: str) -> CompetitionSpec:
    """`base` with what the user corrected in its table row. A cell that reads
    as nothing sensible keeps what the schedule said."""
    label = label.strip() or base.label
    cls = cls.strip().upper()
    if cls not in EVENT_CLASSES:
        cls = base.dance_class
    codes = list(dict.fromkeys(t.upper() for t in re.split(r'[\s;,/]+', dances) if t))
    if not codes or not set(codes) <= STD_CODES | LAT_CODES:
        codes = list(base.dances)
    style = ('Standard' if set(codes) <= STD_CODES else
             'Latin' if set(codes) <= LAT_CODES else None)
    counts = [int(n) for n in re.findall(r'\d+', heats)]
    if not counts or 0 in counts:
        counts = list(base.heats)
    per_round = base.couples_per_round if counts == base.heats else None
    return replace(base, label=label, style=style, dance_class=cls,
                   dances=codes, heats=counts, couples_per_round=per_round)


class _EventPanel(QWidget):
    """The 🏆 Event mode's own controls: the schedule, what was read from it,
    where the titles may come from and which variants to plan."""

    def __init__(self, settings: dict, parent=None):
        super().__init__(parent)
        self._specs: list[CompetitionSpec] = []
        self.parsed_cells: list[tuple] = []     # what the parser wrote, to spot corrections
        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(18, 0, 0, 0)

        self.schedule = QPlainTextEdit()
        self.schedule.setPlaceholderText(i18n.t(
            "Paste the event's schedule, one competition per line:\n"
            "\n"
            "Sa: 10:00 HGR S STD 3-2-1\n"
            "So: 14:00 SEN I S STD (24) 2-1\n"
            "J & J (LW; TG; CC; RB) VR ZR ER 24 - 12 - 6"))
        self.schedule.setMaximumHeight(90)
        lyt.addWidget(self.schedule)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            ["Competition", "Class", "Dances", "Heats per round"])
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch)
        for col in (1, 2, 3):
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setMaximumHeight(150)
        self.table.setToolTip(
            "What was read from the schedule. Double-click a cell to correct\n"
            "it — the class (S, A … D), the dance codes, the heats per round.")
        lyt.addWidget(self.table)
        self.schedule.textChanged.connect(self._reparse)
        self.schedule.setPlainText(setting(settings, "ai_event_schedule"))

        row = QHBoxLayout()
        row.addWidget(lbl("Event:"))
        self.series = QComboBox()
        self.series.setEditable(True)
        for _key, name, editions in event_plan.event_series_list():
            self.series.addItem(name)
            self.series.setItemData(self.series.count() - 1,
                                     i18n.t("%d editions") % editions,
                                     Qt.ItemDataRole.ToolTipRole)
        self.series.setCurrentText(setting(settings, "ai_event_series"))
        self.series.setToolTip(
            "The event whose earlier editions are its history — the folders\n"
            "of that name in the playlist folder, whatever the year.")
        row.addWidget(self.series, stretch=1)
        row.addWidget(lbl("Year planned:"))
        self.year = QSpinBox()
        self.year.setRange(2000, 2100)
        self.year.setValue(datetime.date.today().year)
        self.year.setToolTip(
            "Editions of this year and later are not used as history.")
        row.addWidget(self.year)
        lyt.addLayout(row)

        self.use_event = QCheckBox("Earlier editions of the event")
        self.use_event.setChecked(setting(settings, "ai_event_use_event"))
        self.use_class = QCheckBox("Lists of the same class from other events")
        self.use_class.setChecked(setting(settings, "ai_event_use_class"))
        src = QHBoxLayout()
        src.addWidget(self.use_event)
        src.addWidget(self.use_class)
        src.addStretch(1)
        lyt.addLayout(src)

        self._add_share_rows(lyt, settings)

        row = QHBoxLayout()
        row.addWidget(lbl("Variants:"))
        wanted = settings.get("ai_event_variants", list(event_plan.PROFILE_ORDER))
        # A variant the saved choice never offered starts on.
        offered = settings.get("ai_event_variants_offered", VARIANTS_BEFORE_RENEWED)
        self.variants = {}
        for profile in event_plan.PROFILE_ORDER:
            cb = QCheckBox(event_plan.PROFILE_NAMES[profile])
            cb.setChecked(profile in wanted or profile not in offered)
            self.variants[profile] = cb
            row.addWidget(cb)
        row.addStretch(1)
        lyt.addLayout(row)

        self.ai_check = QCheckBox("🤖  Let the AI check the drafts")
        self.ai_check.setChecked(setting(settings, "ai_event_ai_check"))
        self.ai_check.setToolTip(
            "The model reads every draft and proposes swaps; each one is\n"
            "checked against the day before it goes in. Without it the\n"
            "computed plan is shown as it is.")
        lyt.addWidget(self.ai_check)

    def _add_share_rows(self, lyt, settings):
        """The new-titles and rarely-played shares, each a slider with its box."""
        row = QHBoxLayout()
        row.addWidget(lbl("New titles:"))
        self.new_share = QSlider(Qt.Orientation.Horizontal)
        self.new_share.setRange(0, 50)
        self.new_share.setSingleStep(5)
        self.new_share.setPageStep(10)
        self.new_share.setValue(int(setting(settings, "ai_event_new_share")))
        self.new_share.setToolTip(
            "How much of a variant may be titles that came into the archive in\n"
            "the last 24 months and were never played at the class. \"Like last\n"
            "year\" takes none — it offers them as replacements instead.")
        self.new_share_box = QSpinBox()
        self.new_share_box.setRange(0, 50)
        self.new_share_box.setSuffix(" %")
        self.new_share_box.setValue(self.new_share.value())
        self.new_share.valueChanged.connect(self.new_share_box.setValue)
        self.new_share_box.valueChanged.connect(self.new_share.setValue)
        row.addWidget(self.new_share, stretch=1)
        row.addWidget(self.new_share_box)
        lyt.addLayout(row)

        row = QHBoxLayout()
        row.addWidget(lbl("Rarely played:"))
        self.rare_share = QSlider(Qt.Orientation.Horizontal)
        self.rare_share.setRange(0, 50)
        self.rare_share.setSingleStep(5)
        self.rare_share.setPageStep(10)
        self.rare_share.setValue(int(setting(settings, "ai_event_rare_share")))
        self.rare_share.setToolTip(
            "How much of a variant may be titles played at most twice at the\n"
            "class so far, new ones included, the ones that sound like the\n"
            "played ones first. \"Like last year\" takes none.")
        self.rare_share_box = QSpinBox()
        self.rare_share_box.setRange(0, 50)
        self.rare_share_box.setSuffix(" %")
        self.rare_share_box.setValue(self.rare_share.value())
        self.rare_share.valueChanged.connect(self.rare_share_box.setValue)
        self.rare_share_box.valueChanged.connect(self.rare_share.setValue)
        row.addWidget(self.rare_share, stretch=1)
        row.addWidget(self.rare_share_box)
        lyt.addLayout(row)

    def _reparse(self):
        # Cells the user corrected, by the label the parser gave that row and how
        # many rows before it share that label (Sa and So may both run "HGR S STD"):
        # they are input, and a keystroke in the schedule box must not throw them
        # away or move them to the other row.
        corrections = {}
        seen = {}
        for r, shown in enumerate(self.parsed_cells):
            key = (shown[0], seen.get(shown[0], 0))
            seen[shown[0]] = key[1] + 1
            for c, text in enumerate(shown):
                item = self.table.item(r, c)
                if item is not None and item.text() != text:
                    corrections.setdefault(key, {})[c] = item.text()
        self._specs = parse_competition_schedule(self.schedule.toPlainText())
        self.table.setRowCount(len(self._specs))
        self.parsed_cells = []
        seen = {}
        for r, spec in enumerate(self._specs):
            cells = (spec.label, spec.dance_class, " ".join(spec.dances),
                     "-".join(str(h) for h in spec.heats))
            self.parsed_cells.append(cells)
            key = (spec.label, seen.get(spec.label, 0))
            seen[spec.label] = key[1] + 1
            fixed = corrections.pop(key, {})
            for c, text in enumerate(cells):
                self.table.setItem(r, c, QTableWidgetItem(fixed.get(c, text)))

    def specs(self) -> list[CompetitionSpec]:
        def cell(r, c):
            item = self.table.item(r, c)
            return item.text() if item is not None else ""
        return [_edited_spec(base, *(cell(r, c) for c in range(4)))
                for r, base in enumerate(self._specs)]

    def values(self) -> dict:
        name = self.series.currentText().strip()
        return dict(
            schedule=self.schedule.toPlainText().strip(),
            specs=self.specs(),
            series=event_plan.event_series(name),
            series_name=name,
            year=self.year.value(),
            use_event=self.use_event.isChecked(),
            use_class=self.use_class.isChecked(),
            new_share=self.new_share.value() / 100,
            rare_share=self.rare_share.value() / 100,
            variants=[p for p, cb in self.variants.items() if cb.isChecked()],
            ai_check=self.ai_check.isChecked(),
        )


# ─────────────────────────────────────────────────────────────────────────────
# AI Playlist Dialog (claude -p, OpenRouter as fallback)
# ─────────────────────────────────────────────────────────────────────────────
class AiPlaylistDialog(QDialog):
    """Ask an LLM to assemble the playlist instead of the scoring algorithm.

    The user owns the RULES — the editable block that says what a good playlist
    is — while the output contract, the tempo table and the candidate catalog
    are appended by llm. Rules and model are remembered in the settings
    dict handed in; the caller persists it."""

    REOPEN_PLAN = 2    # exec() result: show the kept 🏆 event plan again

    def __init__(self, settings: dict, parent=None, *, event_plan_kept=False):
        super().__init__(parent)
        self.setWindowTitle("🤖  AI playlist")
        self.resize(660, 720)
        self._settings = settings

        lyt = QVBoxLayout(self)

        grp = self._add_mode_box(lyt, settings)

        # ── The brief ──────────────────────────────────────────────────────
        self.brief_lbl = lbl(
            "In your own words — what this list is for (optional):")
        lyt.addWidget(self.brief_lbl)
        self.brief = QPlainTextEdit(setting(settings, "ai_brief"))
        self.brief.setPlaceholderText(
            "e.g. 'club evening, keep it modern', 'no covers in the final',\n"
            "'the wishes are for a show — put the two marked ones last'")
        self.brief.setMaximumHeight(76)
        lyt.addWidget(self.brief)

        # The prompt of the flat list's kind: it sits under the rules, which it
        # adds to, and each kind keeps its own text.
        # The competition and the wish list have one of their own, so the box
        # follows the chosen mode and its label says whose text it is.
        saved = {**(settings.get("ai_flat_prompts") or {}),
                 **(settings.get("ai_mode_prompts") or {})}
        shipped = {**llm.FLAT_PROMPTS, "competition": llm.COMPETITION_PROMPT,
                   "wishes": llm.WISH_PROMPT}
        self.kind_prompts = {k: saved.get(k) or v.strip() for k, v in shipped.items()}
        self.shown_kind = self._prompt_key()
        self.kind_lbl = lbl("")
        self.kind_prompt = QPlainTextEdit(self.kind_prompts[self.shown_kind])
        self.kind_prompt.setMaximumHeight(150)
        self._swap_kind_prompt()
        self.flat_kind.currentIndexChanged.connect(self._swap_kind_prompt)
        self.rb_comp.toggled.connect(lambda *_: self._swap_kind_prompt())
        self.rb_wish.toggled.connect(lambda *_: self._swap_kind_prompt())
        self.rb_flat.toggled.connect(lambda *_: self._swap_kind_prompt())

        def sync_mode():
            self.count_spin.setEnabled(self.rb_flat.isChecked())
            self.flat_kind.setEnabled(self.rb_flat.isChecked())
            event = self.rb_event.isChecked()
            self.kind_lbl.setVisible(not event)
            self.kind_prompt.setVisible(not event)
            # Only the mode that uses it gets to take up the room.
            self.wishes.setVisible(self.rb_wish.isChecked())
            self._event.setVisible(event)
            # The event's variants say what they are for; there is no brief.
            self.brief_lbl.setVisible(not event)
            self.brief.setVisible(not event)
        grp.idToggled.connect(lambda *_: sync_mode())
        sync_mode()

        # ── The rules ──────────────────────────────────────────────────────
        rules_row = QHBoxLayout()
        rules_row.addWidget(lbl("Rules the model has to follow:"), stretch=1)
        reset_btn = QPushButton("↺  Default rules")
        reset_btn.setToolTip("Put the shipped rule set back.")
        reset_btn.clicked.connect(
            lambda: self.rules.setPlainText(llm.DEFAULT_RULES))
        rules_row.addWidget(reset_btn)
        lyt.addLayout(rules_row)
        self.rules = QPlainTextEdit(
            settings.get("ai_rules") or llm.DEFAULT_RULES)
        self.rules.setToolTip(
            "Free text. The tempo table, the track catalog and the answer\n"
            "format are added automatically — describe only what makes a\n"
            "playlist good in your eyes.")
        lyt.addWidget(self.rules, stretch=1)
        lyt.addWidget(self.kind_lbl)
        lyt.addWidget(self.kind_prompt)

        self._add_model_rows(lyt, settings)

        # ── Buttons ────────────────────────────────────────────────────────
        bb = QHBoxLayout()
        self.reopen_btn = QPushButton("🏆  Open the last plan")
        self.reopen_btn.setToolTip(
            "Show the last event plan side by side again, as you left it —\n"
            "nothing is planned or asked anew.")
        self.reopen_btn.clicked.connect(lambda: self.done(self.REOPEN_PLAN))
        bb.addWidget(self.reopen_btn)
        self.reopen_btn.setVisible(False)
        if event_plan_kept:
            self.rb_event.toggled.connect(self.reopen_btn.setVisible)
            self.reopen_btn.setVisible(self.rb_event.isChecked())
        bb.addStretch(1)
        cancel = QPushButton("Cancel")
        ok = QPushButton("🤖  Build")
        ok.setDefault(True)
        cancel.clicked.connect(self.reject)
        ok.clicked.connect(self.accept)
        bb.addWidget(cancel)
        bb.addWidget(ok)
        lyt.addLayout(bb)

    PROMPT_TEXT = {
        "competition": (
            "🏆 Competition prompt (added to the rules, sent for the B, A and S classes only):",
            "Which tracks suit a higher-class event. It is sent with the task,\n"
            "after the rules, for the B, A and S classes; the lower classes get\n"
            "none. The rounds, heats, dances and tempos are added automatically."),
        "wishes": (
            "📝 Wish-list prompt (added to the rules):",
            "How the pasted wishes are read and when a wish may be answered with\n"
            "something else. The search steps are added automatically, because\n"
            "the code depends on them."),
        "party": (
            "🎉 Party-list prompt (added to the rules):",
            "What a party list is for. It is sent with the task, after the rules,\n"
            "and says which of the rules do not apply. Each mode keeps its own text."),
        "warmup": (
            "🤸 Warm-up-list prompt (added to the rules):",
            "What a warm-up list is for. It is sent with the task, after the\n"
            "rules, and says which of the rules do not apply. Each mode keeps\n"
            "its own text."),
    }

    def _prompt_key(self) -> str:
        """Whose prompt the box shows: the mode's, or the list kind's."""
        if self.rb_comp.isChecked():
            return "competition"
        if self.rb_wish.isChecked():
            return "wishes"
        return self.flat_kind.currentData()

    def _swap_kind_prompt(self):
        """Another mode or kind: keep the text of the old one, show the new."""
        self.kind_prompts[self.shown_kind] = self.kind_prompt.toPlainText().strip()
        self.shown_kind = self._prompt_key()
        self.kind_prompt.setPlainText(self.kind_prompts[self.shown_kind])
        label, tip = self.PROMPT_TEXT[self.shown_kind]
        self.kind_lbl.setText(i18n.t(label))
        self.kind_prompt.setToolTip(i18n.t(tip))

    def _add_mode_box(self, lyt, settings):
        """🏆 🎵 📝 What to build, each mode with its own controls."""
        # ── What to build ──────────────────────────────────────────────────
        mode_box = QGroupBox("What to build")
        mode_lyt = QVBoxLayout(mode_box)
        self.rb_comp = QRadioButton(
            "🏆  Competition playlist — rounds and heats from the left panel")
        self.rb_comp.setToolTip(
            "Style, age, start class, dances and the round pattern come from\n"
            "the panel on the left. The model only picks and orders the music.")
        self.rb_flat = QRadioButton("🎵  One flat list of")
        self.rb_comp.setChecked(True)
        grp = QButtonGroup(self)
        grp.addButton(self.rb_comp, 0)
        grp.addButton(self.rb_flat, 1)
        mode_lyt.addWidget(self.rb_comp)
        flat_row = QHBoxLayout()
        flat_row.addWidget(self.rb_flat)
        self.count_spin = QSpinBox()
        self.count_spin.setRange(5, 500)
        self.count_spin.setValue(int(setting(settings, "ai_flat_count")))
        self.count_spin.setSuffix(" tracks")
        flat_row.addWidget(self.count_spin)
        self.flat_kind = QComboBox()
        self.flat_kind.addItem("🎉  Party list", "party")
        self.flat_kind.addItem("🤸  Warm-up list", "warmup")
        self.flat_kind.setToolTip(
            "Each kind asks the model for something else: a party list for a\n"
            "full floor, a warm-up list for couples before their competition.")
        self.flat_kind.setCurrentIndex(
            max(0, self.flat_kind.findData(settings.get("ai_flat_kind"))))
        flat_row.addWidget(self.flat_kind)
        flat_row.addStretch(1)
        mode_lyt.addLayout(flat_row)

        self.rb_wish = QRadioButton(
            "📝  Wish list — the titles below, in that order")
        self.rb_wish.setToolTip(
            "Name the tracks yourself. The model does the looking up: it finds\n"
            "the library title behind every shortened or mistyped wish.")
        grp.addButton(self.rb_wish, 2)
        mode_lyt.addWidget(self.rb_wish)
        self.wishes = QPlainTextEdit(setting(settings, "ai_wishes"))
        self.wishes.setPlaceholderText(
            "Write the wishes however you like — one per line, a sentence, or "
            "a whole sheet pasted in with a column per dance:\n"
            "\n"
            "lw            t               ww        qs\n"
            "White wings   a new life      Willow    quit playing games !!\n"
            "melancolia !  Dance of love   Kiss me   youre so fine\n"
            "\n"
            "Short names and typos are fine. A two-letter code beside a title "
            "names its dance, ! or !! marks the ones you really want, and "
            "anything else you write here is read as an instruction.")
        self.wishes.setMinimumHeight(96)
        # Into the layout first, hidden second — a widget made visible while
        # it still hangs off nothing flashes as a window of its own.
        mode_lyt.addWidget(self.wishes)
        self.wishes.setVisible(False)

        self.rb_event = QRadioButton(
            "🏆  Event — a whole day of competitions, planned from its history")
        self.rb_event.setToolTip(
            "Paste the event's schedule. Every competition gets up to three\n"
            "variants, drawn from the event's earlier editions, the class's\n"
            "lists at other events and titles that sound like those.")
        grp.addButton(self.rb_event, 3)
        mode_lyt.addWidget(self.rb_event)
        self._event = _EventPanel(settings)
        mode_lyt.addWidget(self._event)
        self._event.setVisible(False)
        lyt.addWidget(mode_box)
        return grp

    def _add_model_rows(self, lyt, settings):
        """The model, the claude login and the note on which one runs."""
        # ── Model ──────────────────────────────────────────────────────────
        mrow = QHBoxLayout()
        mrow.addWidget(lbl("Model:"))
        # The CLI's aliases for the latest of each; a full model id can be typed.
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.addItems(["opus", "sonnet"])
        self.model.setCurrentText(settings.get("ai_model") or llm_backend.CLAUDE_MODEL)
        mrow.addWidget(self.model, stretch=1)
        lyt.addLayout(mrow)

        # ── Which login ────────────────────────────────────────────────────
        # A shell exports CLAUDE_CONFIG_DIR; a GUI started from the desktop has
        # no such variable, so `claude -p` would take ~/.claude — which is not
        # necessarily the profile that is logged in.
        lrow = QHBoxLayout()
        lrow.addWidget(lbl("Claude login:"))
        self.config_dir = QComboBox()
        self.config_dir.setEditable(True)
        self.config_dir.addItem("")                     # = the CLI's own default
        for path in llm_backend.claude_config_dirs():
            self.config_dir.addItem(path)
        chosen = (settings.get("ai_claude_config_dir")
                  or llm_backend.default_claude_config_dir())
        if chosen and self.config_dir.findText(chosen) < 0:
            self.config_dir.addItem(chosen)
        self.config_dir.setCurrentText(chosen)
        self.config_dir.setToolTip(
            "CLAUDE_CONFIG_DIR — which claude login the CLI uses.\n"
            "Empty leaves it to the CLI (~/.claude).")
        lrow.addWidget(self.config_dir, stretch=1)
        lyt.addLayout(lrow)

        cfg = load_openrouter_config()
        cli = cfg.get("cli") if cfg.get("cli") in llm_backend.CLI_NAMES else "claude"
        if cfg.get("ask_first") and cfg.get("api_key"):
            hint = i18n.t("Asks %s on %s first, the %s CLI after that. "
                          "⚙ Settings → 🤖 AI changes it.") % (
                cfg["model"], api_host(cfg.get("base_url", "")), cli)
        elif cli != "claude":
            hint = i18n.t("Runs through the %s CLI set in ⚙ Settings → 🤖 AI, "
                          "OpenRouter after that. The model and login here only "
                          "apply to claude.") % cli
        elif llm_backend.claude_available():
            hint = ("Runs through the claude CLI on your Claude subscription — "
                    "no API key. Falls back to OpenRouter if that fails.")
        else:
            hint = ("⚠ claude CLI not found — OpenRouter will be used. Set the "
                    "CLAUDE_BIN environment variable to use your subscription.")
        note = lbl(hint)
        note.setWordWrap(True)
        lyt.addWidget(note)

    def values(self) -> dict:
        if self.rb_comp.isChecked():
            mode = "competition"
        elif self.rb_wish.isChecked():
            mode = "wishes"
        elif self.rb_event.isChecked():
            mode = "event"
        else:
            mode = "flat"
        kind = self.flat_kind.currentData()
        prompts = dict(self.kind_prompts)
        prompts[self.shown_kind] = self.kind_prompt.toPlainText().strip()
        shipped = {**llm.FLAT_PROMPTS, "competition": llm.COMPETITION_PROMPT,
                   "wishes": llm.WISH_PROMPT}
        for k, text in prompts.items():
            prompts[k] = text or shipped[k].strip()
        return dict(
            mode=mode,
            event=self._event.values(),
            count=self.count_spin.value(),
            flat_kind=kind,
            flat_prompt=prompts[kind],
            flat_prompts={k: prompts[k] for k in llm.FLAT_PROMPTS},
            mode_prompts={k: prompts[k] for k in ("competition", "wishes")},
            wishes=self.wishes.toPlainText().strip(),
            brief=self.brief.toPlainText().strip(),
            rules=self.rules.toPlainText().strip() or llm.DEFAULT_RULES,
            model=self.model.currentText().strip() or llm_backend.CLAUDE_MODEL,
            config_dir=self.config_dir.currentText().strip(),
        )
