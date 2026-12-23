"""🏆 The event plan side by side: the last word before the day decks.

One tab per competition, the variants as columns and the slots as rows. A
badge says where a title comes from (🟦 this event, 🟩 the class lists,
🟨 new, 🟧 rarely played, ⬜ library); the tooltip adds its source and the AI's why. A click on
a slot offers the replacement "like last year" suggests, the swaps the AI
wanted and did not get, and the free titles of each tier; one that breaks the
day goes in only after a warning. The window edits the plan the main window
keeps, so asking the AI again starts from what is shown here. A cell's ▶,
Space and a Ctrl+click in the menu prehear a title on the main window's
player, a cell with the mini player below its row; a double
click opens `SlotPicker`, where every choice has its own ▶; a title
dragged onto the same dance of another variant goes in there, within its
variant the two swap. The picker and the tier badges live in
gui.dialogs.event_slot_picker."""
import html
from pathlib import Path

from PySide6.QtCore import QMimeData, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QColor,
    QDrag,
    QKeySequence,
    QPainter,
    QPen,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QStyle,
    QTabBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from gui.dialogs.event_slot_picker import TIER_BADGES, TIER_NAMES, PrehearMenu, SlotPicker, pick_tooltip
from planner import i18n
from planner.event import event_plan, event_refine, event_slots
from shared import ask
from shared.plain_text import plain_tip

SLOT_MIME = "application/x-dancesport-event-slot"   # "competition,row,col"

NO_HISTORY = ("The earlier editions had no list of this competition — "
              "'like similar competitions' fills it from the class lists 🟩")
# What "Like last year" is called there — Marcel: label it like similar comps.
LIKE_SIMILAR = "Like similar competitions"

# "Last year, renewed" next to its reference: what it changed is coloured,
# and where it changed nothing it is not shown twice.
REFERENCE, RENEWED = "like_last_year", "last_year_renewed"
CHANGED = QColor(255, 226, 150)
SAME_AS_REFERENCE = ("'Last year, renewed' found no sound-alike to swap here — "
                     "the same as 'Like last year'")


def _data_action(menu: QMenu, text: str):
    """A menu entry whose text is a title — data, not a catalog key."""
    with i18n.verbatim():
        return menu.addAction(text.replace("&", "&&"))   # not a mnemonic


class _MarkedTabBar(QTabBar):
    """Tabs, the ones in `marked` orange — Marcel: the ∅ of a competition the
    event never had is too inconspicuous on its own."""
    FILL = QColor(255, 152, 0, 150)
    EDGE = QColor(245, 124, 0)

    def __init__(self):
        super().__init__()
        self.marked: set[int] = set()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        for k in self.marked:
            if k < self.count():
                rect = self.tabRect(k).adjusted(1, 1, -1, 0)
                painter.fillRect(rect, self.FILL)
                painter.fillRect(rect.adjusted(0, rect.height() - 3, 0, 0), self.EDGE)
        painter.end()


class _SlotTable(QTableWidget):
    """A competition's slots; Space and a click on a cell's icon prehear it
    (`icon_cb(row, col)`), and a title dragged onto a slot goes in when
    `can_drop(src, dst)` lets it — src and dst as (row, col). The slot it
    would go into is coloured while the drag is over it. A drag also carries
    the title's file (`path_of(row, col)`), which the decks and wishlists
    take like one from Explorer."""

    DROP_FILL = QColor(33, 150, 243, 110)
    DROP_EDGE = QColor(33, 150, 243)

    def __init__(self, rows: int, cols: int, comp: int, space_cb=None,
                 can_drop=None, drop=None, icon_cb=None, path_of=None):
        super().__init__(rows, cols)
        self.comp = comp
        self.path_of = path_of
        self.space_cb = space_cb
        self.icon_cb = icon_cb
        self.can_drop = can_drop
        self.drop = drop
        self.over = None                # (row, col) a drag would drop into
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)

    def _slot_mime(self, row: int, col: int) -> QMimeData:
        mime = QMimeData()
        mime.setData(SLOT_MIME, f"{self.comp},{row},{col}".encode())
        path = self.path_of(row, col) if self.path_of else None
        if path is not None:
            mime.setUrls([QUrl.fromLocalFile(str(path))])
            mime.setText(str(path))
        return mime

    def startDrag(self, actions):
        row, col = self.currentRow(), self.currentColumn()
        if row < 0 or col < 0:
            return
        drag = QDrag(self)
        drag.setMimeData(self._slot_mime(row, col))
        drag.exec(Qt.DropAction.CopyAction)

    def _target(self, e):
        """(src, dst) of a drag over this table, None when it cannot go there."""
        if not self.can_drop or not e.mimeData().hasFormat(SLOT_MIME):
            return None
        try:
            comp, row, col = map(int, bytes(e.mimeData().data(SLOT_MIME)).decode().split(","))
        except ValueError:      # not three numbers, or not text at all
            return None
        index = self.indexAt(e.position().toPoint())
        if comp != self.comp or not index.isValid():
            return None
        src, dst = (row, col), (index.row(), index.column())
        return (src, dst) if self.can_drop(src, dst) else None

    def dragEnterEvent(self, e):
        if e.mimeData().hasFormat(SLOT_MIME):
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        super().dragMoveEvent(e)                    # scrolls at the edges
        target = self._target(e)
        self._set_over(target[1] if target else None)
        if target:
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragLeaveEvent(self, e):
        self._set_over(None)
        super().dragLeaveEvent(e)

    def _set_over(self, cell):
        # Painted over the cell, not into it: the renewed column's own
        # background stays as it was.
        if cell != self.over:
            self.over = cell
            self.viewport().update()

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.over is None:
            return
        rect = self.visualRect(self.model().index(*self.over))
        painter = QPainter(self.viewport())
        painter.fillRect(rect, self.DROP_FILL)
        painter.setPen(QPen(self.DROP_EDGE, 2))
        painter.drawRect(rect.adjusted(1, 1, -1, -1))
        painter.end()

    def dropEvent(self, e):
        self._set_over(None)
        target = self._target(e)
        drop = self.drop
        if not target or drop is None:
            e.ignore()
            return
        e.acceptProposedAction()
        # After the drag has ended: a warning must not open inside it.
        QTimer.singleShot(0, self, lambda: drop(*target))

    def keyPressEvent(self, e):
        if (self.space_cb and e.key() == Qt.Key.Key_Space
                and e.modifiers() == Qt.KeyboardModifier.NoModifier):
            self.space_cb()
            return
        super().keyPressEvent(e)

    def _on_icon(self, e):
        """The index whose ▶/■ a plain left click hit, else None."""
        if (not self.icon_cb or e.button() != Qt.MouseButton.LeftButton
                or e.modifiers() != Qt.KeyboardModifier.NoModifier):
            return None
        pos = e.position().toPoint()
        index = self.indexAt(pos)
        item = self.itemFromIndex(index) if index.isValid() else None
        if item is None or item.icon().isNull():
            return None
        size = self.style().pixelMetric(QStyle.PixelMetric.PM_SmallIconSize)
        return index if pos.x() - self.visualRect(index).left() <= size + 10 else None

    def mousePressEvent(self, e):
        index = self._on_icon(e)
        if index is None or self.icon_cb is None:
            super().mousePressEvent(e)
            return
        self.setCurrentCell(index.row(), index.column())
        self.icon_cb(index.row(), index.column())
        e.accept()

    def mouseDoubleClickEvent(self, e):
        # The second click on the icon is not a double click on the slot:
        # the first one already played it, the picker stays shut.
        if self._on_icon(e) is not None:
            e.accept()
            return
        super().mouseDoubleClickEvent(e)


class EventCompareDialog(QDialog):
    continueRequested = Signal(object)    # list[int]: the competitions to ask again
    applyRequested = Signal(object)       # list[str]: each competition's variant for the day decks
    prehearing = Signal(object, int, str)  # a cell plays: its table, row, title
    tablesReplaced = Signal()             # the tables are about to be deleted

    def __init__(self, result, cands_list, parent=None, play_cb=None, seek_cb=None):
        super().__init__(parent)
        self.setWindowTitle("🏆 Event plan")
        # Esc rejects, and reject() sends no closeEvent.
        self.finished.connect(lambda _=0: self._stop_own_preview())
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self._busy = False
        self.play_cb = play_cb
        self.seek_cb = seek_cb
        self.started = None      # the title this window put on the player
        self.tables = []
        self.notes: list[QLabel] = []
        self.playing = None      # (competition, row, col) of the cell that plays
        self.icons = {playing: self.style().standardIcon(
            QStyle.StandardPixmap.SP_MediaStop if playing
            else QStyle.StandardPixmap.SP_MediaPlay) for playing in (False, True)}

        self.lay = lay = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.tab_bar = _MarkedTabBar()
        self.tabs.setTabBar(self.tab_bar)
        lay.addWidget(self.tabs, 1)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        lay.addWidget(self.status)

        row = QHBoxLayout()
        self.later_btn = QPushButton("⏳ Ask about the held back now")
        self.later_btn.clicked.connect(
            lambda: self._ask_again(self._result.pending))
        self.second_btn = QPushButton("🔁 Second round")
        self.second_btn.setToolTip(
            "Ask the AI again where a swap was lost, to fill or improve those slots.")
        self.second_btn.clicked.connect(
            lambda: self._ask_again(self._result.second_round))
        row.addWidget(self.later_btn)
        row.addWidget(self.second_btn)
        row.addStretch(1)
        # Marcel: choose the variant per tab, then copy everything into the
        # decks — the combo shows and sets the variant of the tab in front.
        self.choice: dict[int, str] = {}
        row.addWidget(QLabel("Variant:"))
        self.variant = QComboBox()
        self.variant.setToolTip("The variant of the competition in front — "
                                 "each tab keeps its own, ✔ in its header; a "
                                 "click on a column header chooses it too")
        self.variant.currentIndexChanged.connect(self._variant_chosen)
        self.tabs.currentChanged.connect(self._show_choice)
        row.addWidget(self.variant)
        self.apply_btn = QPushButton("📅 Into the tournament-day decks")
        self.apply_btn.clicked.connect(
            lambda: self.applyRequested.emit([self.chosen(i)
                                              for i in range(len(self.cands))]))
        row.addWidget(self.apply_btn)
        close = QPushButton("Close")
        close.clicked.connect(self.close)
        row.addWidget(close)
        lay.addLayout(row)

        # Ctrl+Z takes the last choice, swap or drop back; Ctrl+Y and
        # Ctrl+Shift+Z put it in again — the main window's keys.
        self._undo, self._redo = [], []
        self.undo_sc = QShortcut(QKeySequence.StandardKey.Undo, self)
        self.undo_sc.activated.connect(self.undo)
        self.redo_sc = QShortcut(QKeySequence.StandardKey.Redo, self)
        self.redo_sc.activated.connect(self.redo)
        self.redo_sc2 = QShortcut(QKeySequence("Ctrl+Shift+Z"), self)
        self.redo_sc2.activated.connect(self.redo)

        self.set_result(result, cands_list)
        # Marcel: every variant's column side by side from the start.
        self.resize(min(max(self._fit_width(), 1100),
                        self.screen().availableGeometry().width()), 720)

    def _fit_width(self) -> int:
        """The window width that shows every variant's column in full."""
        if not self.tables:
            return 0
        table = self.tables[0]
        page = table.parentWidget().layout().contentsMargins()
        outer = self.lay.contentsMargins()
        return (max(sum(t.columnWidth(c) for c in range(t.columnCount())
                        if not t.isColumnHidden(c)) for t in self.tables)
                + table.verticalHeader().sizeHint().width()
                + table.verticalScrollBar().sizeHint().width()
                + 2 * table.frameWidth() + page.left() + page.right()
                + outer.left() + outer.right() + 8)    # the tab pane's frame

    # ── showing a result ──────────────────────────────────────────────────

    def set_result(self, result: event_refine.RefineResult, cands_list):
        """Show `result` — also the answer to asking again, in place."""
        if result is not getattr(self, "_result", None):
            self._undo, self._redo = [], []   # its steps were taken in the plan before
        if [c.spec for c in cands_list] != [c.spec for c in getattr(self, "cands", [])]:
            self.choice.clear()   # a tab's number is another competition now
        self._result = result
        self.cands = cands_list
        self.profiles = list(result.variants)
        keep = self.tabs.currentIndex()
        if self.tables:
            self.tablesReplaced.emit()
        self._close_picker()
        self.playing = None
        for k in range(self.tabs.count()):
            page = self.tabs.widget(k)
            if page is not None:
                page.deleteLater()
        self.tabs.clear()
        self.tables = []
        self.notes = []
        self.slots = []
        self.tab_bar.marked = {i for i in range(len(cands_list))
                                      if not self._has_history(i)}
        for i, c in enumerate(cands_list):
            page = QWidget()
            v = QVBoxLayout(page)
            table = self._table(i)
            v.addWidget(table, 1)
            notes = QLabel(self._notes(i))
            notes.setWordWrap(True)
            v.addWidget(notes)
            self.notes.append(notes)
            mark = ("⏳ " if i in result.pending
                    else "⚠ " if i in result.failed else "")
            if not self._has_history(i):
                mark += "∅ "
            with i18n.verbatim():
                self.tabs.addTab(page, mark + c.spec.label.replace("&", "&&"))
            if not self._has_history(i):
                self.tabs.setTabToolTip(i, i18n.t(NO_HISTORY))
            self.tables.append(table)
        if 0 <= keep < self.tabs.count():
            self.tabs.setCurrentIndex(keep)

        self.variant.blockSignals(True)
        self.variant.clear()
        for p in self.profiles:
            self.variant.addItem(event_plan.PROFILE_NAMES.get(p, p), p)
        self.variant.blockSignals(False)
        self._show_choice(self.tabs.currentIndex())
        self.status.setText(self._status_text())
        self.set_busy(self._busy)

    def chosen(self, i: int) -> str:
        """The variant competition `i` goes into the day decks with."""
        p = self.choice.get(i)
        return p if p in self.profiles else self.profiles[0]

    def _show_choice(self, i: int):
        """The combo follows the tab in front."""
        k = self.variant.findData(self.chosen(i)) if i >= 0 else -1
        if k >= 0:
            self.variant.blockSignals(True)
            self.variant.setCurrentIndex(k)
            self.variant.blockSignals(False)

    def _variant_chosen(self):
        i = self.tabs.currentIndex()
        if i < 0 or self.variant.currentData() is None:
            return
        self.choice[i] = self.variant.currentData()
        self._head(i, self.tables[i])

    def _choose_variant(self, i: int, col: int):
        """A click on a column header chooses that variant for the tab."""
        self.choice[i] = self.profiles[col]
        self._head(i, self.tables[i])
        if i == self.tabs.currentIndex():
            self._show_choice(i)

    def _head(self, i: int, table: QTableWidget):
        """The variants' names over the columns, the tab's chosen one ticked."""
        names = [("✔ " if p == self.chosen(i) else "") + i18n.t(self._name(i, p))
                 for p in self.profiles]
        with i18n.verbatim():
            table.setHorizontalHeaderLabels(names)

    def _table(self, i: int) -> QTableWidget:
        comp0 = self._result.variants[self.profiles[0]][i]
        # Dance by dance, its heats together — the order the playlist runs in.
        slots = [(r, h, j) for r, rc in enumerate(comp0.rounds)
                 for j in range(len(comp0.spec.dances)) for h in range(rc.heats)]
        self.slots.append(slots)
        table = _SlotTable(len(slots), len(self.profiles), i,
                           (lambda: self._prehear_slot(i)) if self.play_cb else None,
                           lambda src, dst: self.can_drop(i, src, dst),
                           lambda src, dst: self._drop_slot(i, src, dst),
                           (lambda row, col: self._prehear_cell(i, row, col))
                           if self.play_cb else None,
                           lambda row, col: self._path_at(i, row, col))
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._head(i, table)
        table.horizontalHeader().sectionClicked.connect(
            lambda col, i=i: self._choose_variant(i, col))
        heads = []
        for r, h, j in slots:
            rc = comp0.rounds[r]
            heat = f" {h + 1}" if rc.heats > 1 else ""
            heads.append(f"{rc.name}{heat} · {comp0.spec.dances[j]}")
        table.setVerticalHeaderLabels(heads)
        table.horizontalHeader().setStretchLastSection(True)
        for col in range(len(self.profiles)):
            table.setColumnWidth(col, 300)
            for row in range(len(slots)):
                self._fill(i, row, col, table)
        if self._renews_nothing(i):
            table.setColumnHidden(self.profiles.index(RENEWED), True)
        table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        table.customContextMenuRequested.connect(
            lambda pos, i=i, t=table: self._menu_at(i, t.indexAt(pos),
                                                    t.viewport().mapToGlobal(pos)))
        table.cellDoubleClicked.connect(
            lambda row, col, i=i: self._open_picker(i, row, col))
        return table

    def _fill(self, i: int, row: int, col: int, table: QTableWidget | None = None):
        table = table or self.tables[i]
        comps = self._result.variants[self.profiles[col]]
        key = (i, *self.slots[i][row])
        pick = event_slots.slot_pick(comps, key)
        refused = event_slots.slot_refused(comps[i], key)
        if pick is None:
            item = QTableWidgetItem("—")
        else:
            text = f"{TIER_BADGES[pick.tier]} {pick.entry.title}"
            if pick.replaces is not None:
                text += "   ↺"
            if pick.suggestion is not None:
                text += "   ↻"
            if refused:
                text += f"   ✋{len(refused)}"
            item = QTableWidgetItem(text)
            item.setToolTip(pick_tooltip(pick, refused))
            if col == self._renewed_col() and self._changed(i, row):
                item.setBackground(CHANGED)
            if self.play_cb:
                item.setIcon(self.icons[self.playing == (i, row, col)])
        table.setItem(row, col, item)

    def _renewed_col(self) -> int | None:
        """The column of "Last year, renewed" when its reference is shown too."""
        if REFERENCE in self.profiles and RENEWED in self.profiles:
            return self.profiles.index(RENEWED)
        return None

    def _changed(self, i: int, row: int) -> bool:
        """Whether "Last year, renewed" plays another title there than its reference."""
        key = (i, *self.slots[i][row])
        path = lambda p: str(p.entry.path) if p else None
        return (path(event_slots.slot_pick(self._result.variants[RENEWED], key))
                != path(event_slots.slot_pick(self._result.variants[REFERENCE], key)))

    def _renews_nothing(self, i: int) -> bool:
        return (self._renewed_col() is not None
                and not any(self._changed(i, row) for row in range(len(self.slots[i]))))

    def _refill(self, i: int, row: int, col: int):
        """Show the slot anew — and its renewed title, whose colour follows the reference."""
        self._fill(i, row, col)
        renewed = self._renewed_col()
        if renewed is None:
            return
        if col == self.profiles.index(REFERENCE):
            self._fill(i, row, renewed)
        self.tables[i].setColumnHidden(renewed, self._renews_nothing(i))
        self.notes[i].setText(self._notes(i))

    def _has_history(self, i: int) -> bool:
        """Whether the event's earlier editions had a list of competition `i`."""
        return any(picks for rnd in self.cands[i].event for picks in rnd.values())

    def _name(self, i: int, p: str) -> str:
        """The variant's name in competition `i`'s tab."""
        if p == REFERENCE and not self._has_history(i):
            return LIKE_SIMILAR
        return event_plan.PROFILE_NAMES.get(p, p)

    def _notes(self, i: int) -> str:
        lines = [] if self._has_history(i) else [f"∅ {i18n.t(NO_HISTORY)}"]
        if self._renews_nothing(i):
            lines.append(i18n.t(SAME_AS_REFERENCE))
        for p in self.profiles:
            note = self._result.variants[p][i].notes
            if note:
                lines.append(f"<b>{i18n.t(self._name(i, p))}:</b> {html.escape(note, quote=False)}")
        return "<br>".join(lines)

    def _status_text(self) -> str:
        r = self._result
        names = lambda idx: ", ".join(self.cands[i].spec.label for i in idx)
        lines = []
        if r.pending:
            lines.append(i18n.t("⏳ Held back by the AI's limit: %s") % names(r.pending)
                         + (f" — {r.limit}" if r.limit else ""))
        if r.failed:
            lines.append(i18n.t("⚠ The AI could not check: %s — the plan stands")
                         % names(r.failed))
        if r.second_round:
            lines.append(i18n.t("🔁 A swap was lost at: %s — a second round can "
                                "fill or improve those slots") % names(r.second_round))
        lines.append(i18n.t("Double-click or right-click a title for what else fits "
                            "there.  🟦 event  🟩 class lists  🟨 new  "
                            "🟧 rarely played  ⬜ library  "
                            "↺ replaces last year's title  ↻ a replacement is offered  "
                            "✋ the AI wanted another"))
        # The orange tabs explained without a hover (critique 2026-12-11).
        if any(not self._has_history(i) for i in range(len(self.cands))):
            lines.append(i18n.t("∅ orange tab: the earlier editions had no "
                                "list of this competition"))
        lines.append(i18n.t("Drag a title onto the same dance in another "
                            "variant to take it over there, within its variant "
                            "to swap the two"))
        if self.play_cb:
            lines.append(i18n.t("▶ A title's ▶ or Space plays it, again stops it; "
                                "Ctrl+click in the menu one to choose from"))
        return "\n".join(lines)

    def set_busy(self, busy: bool):
        """While the AI is asked again the plan is not edited here."""
        self._busy = busy
        if busy:                # the AI works on a copy: a title taken now is lost
            self._close_picker()
        self.later_btn.setVisible(bool(self._result.pending))
        self.second_btn.setVisible(bool(self._result.second_round))
        for w in (self.later_btn, self.second_btn, self.apply_btn):
            w.setEnabled(not busy)

    def _ask_again(self, only):
        if only and not self._busy:
            self.continueRequested.emit(list(only))

    # ── the last word on a slot ───────────────────────────────────────────

    def _slot_choices(self, i: int, row: int, col: int) -> list[tuple[str, str, event_plan.Pick]]:
        """What the slot's menu offers, as (group, text, pick): group '' for
        the suggestion and the AI's lost swaps, else the tier."""
        comps = self._result.variants[self.profiles[col]]
        key = (i, *self.slots[i][row])
        pick = event_slots.slot_pick(comps, key)
        out = []
        if pick is not None and pick.replaces is not None:
            out.append(("", i18n.t("↺ Back to last year: %s")
                        % pick.replaces.entry.title, pick.replaces))
        if pick is not None and pick.suggestion is not None:
            out.append(("", i18n.t("↻ Take the suggestion: %s")
                        % pick.suggestion.entry.title, pick.suggestion))
        out.extend(("", i18n.t("✋ The AI wanted: %s (%s)")
                    % (x.pick.entry.title, i18n.t(x.reason)), x.pick)
                   for x in event_slots.slot_refused(comps[i], key))
        for tier, picks in event_slots.slot_alternatives(self.cands[i], comps, key).items():
            out += [(tier, p.entry.title, p) for p in picks]
        return out

    def _slot_menu(self, i: int, row: int, col: int):
        """The slot's menu and its actions → the pick each one puts in."""
        actions = {}
        prehear = self.prehear if self.play_cb else None
        menu = PrehearMenu(self, actions, prehear)
        self.picker_action = menu.addAction(i18n.t("🎧 Hear and choose…"))
        menu.addSeparator()
        subs = {}
        for group, text, pick in self._slot_choices(i, row, col):
            if group and group not in subs:
                if not subs and actions:
                    menu.addSeparator()
                sub = PrehearMenu(menu, actions, prehear)
                sub.setTitle(i18n.t(TIER_NAMES[group]))
                sub.setToolTipsVisible(True)
                menu.addMenu(sub)
                subs[group] = sub
            action = _data_action(subs[group] if group else menu, text)
            if group:
                action.setToolTip(plain_tip(pick.source))
            actions[action] = pick
        menu.setToolTipsVisible(True)
        return menu, actions

    def _menu_at(self, i: int, index, global_pos):
        if self._busy or not index.isValid():
            return
        row, col = index.row(), index.column()
        menu, actions = self._slot_menu(i, row, col)
        chosen = menu.exec(global_pos)
        menu.deleteLater()
        if chosen is not None and chosen is self.picker_action:
            self._open_picker(i, row, col)
        elif chosen in actions:
            self.choose(i, row, col, actions[chosen])

    def _slot_picker(self, i: int, row: int, col: int) -> SlotPicker:
        """The picker of a slot: its choices, each to be heard first."""
        table = self.tables[i]
        title = "%s · %s" % (self.tabs.tabText(i).replace("&&", "&"),
                             table.verticalHeaderItem(row).text())
        variant = table.horizontalHeaderItem(col).text()
        return SlotPicker(
            self, f"{title} · {variant}", self._pick(i, row, col),
            self._slot_choices(i, row, col),
            self.prehear if self.play_cb else None,
            lambda: self.started if self.started and self._playing_ours() else None,
            self.seek_cb)

    def _open_picker(self, i: int, row: int, col: int):
        """Let the slot's title be chosen in `SlotPicker`, heard first. Not
        modal: Qt refuses a drop onto a window a modal one blocks, and a title
        of the picker is to be dragged into the playlists too. One at a time,
        gone when the tables are."""
        if self._busy or row < 0 or col < 0:
            return
        self._close_picker()
        picker = self.picker = self._slot_picker(i, row, col)
        picker.finished.connect(lambda code: self._picker_done(picker, i, row, col, code))
        picker.show()

    def _picker_done(self, picker, i, row, col, code):
        if self.picker is picker:
            self.picker = None
        picker.deleteLater()
        if code == QDialog.DialogCode.Accepted and picker.chosen is not None:
            self.choose(i, row, col, picker.chosen)

    def _close_picker(self):
        picker, self.picker = getattr(self, "picker", None), None
        if picker is not None:
            picker.reject()

    def choose(self, i: int, row: int, col: int, pick) -> bool:
        """Put `pick` into the slot, after a warning if it breaks the day."""
        if self._busy:
            return False
        comps = self._result.variants[self.profiles[col]]
        key = (i, *self.slots[i][row])
        conflict = event_slots.slot_conflict(comps, key, pick)
        if conflict:
            ret = ask.confirm(self, "Event plan",
                i18n.t("'%s' %s.\n\nPut it in anyway?")
                % (pick.entry.title, i18n.t(conflict)), default=False)
            if not ret:
                return False
        self._remember(i, col, (row,))
        event_slots.put_slot(comps, key, pick)
        self._refill(i, row, col)
        return True

    def _pick(self, i: int, row: int, col: int):
        return event_slots.slot_pick(self._result.variants[self.profiles[col]],
                                    (i, *self.slots[i][row]))

    def _path_at(self, i: int, row: int, col: int):
        pick = self._pick(i, row, col)
        return pick.entry.path if pick is not None else None

    def can_drop(self, i: int, src: tuple, dst: tuple) -> bool:
        """A title may be dragged onto the same dance in another variant, or
        in its own onto another slot with a title to swap with."""
        (src_row, src_col), (dst_row, dst_col) = src, dst
        slots = self.slots[i]
        # A forged or stale position is no slot (-1 would be the last row).
        if not all(0 <= r < len(slots) and 0 <= c < len(self.profiles)
                   for r, c in (src, dst)):
            return False
        return (not self._busy and src != dst
                and slots[src_row][2] == slots[dst_row][2]
                and self._pick(i, src_row, src_col) is not None
                and (src_col != dst_col or self._pick(i, dst_row, dst_col) is not None))

    def _drop_slot(self, i: int, src: tuple, dst: tuple) -> bool:
        """Put the title of slot `src` into slot `dst`, like a menu choice —
        within one variant the two titles swap."""
        if not self.can_drop(i, src, dst):
            return False
        if src[1] == dst[1]:
            return self.swap(i, src[0], dst[0], src[1])
        dst_row, dst_col = dst
        return self.choose(i, dst_row, dst_col, self._pick(i, *src))

    def swap(self, i: int, row_a: int, row_b: int, col: int) -> bool:
        """Swap two slots' titles, after a warning if that breaks the day."""
        comps = self._result.variants[self.profiles[col]]
        a, b = (i, *self.slots[i][row_a]), (i, *self.slots[i][row_b])
        pick_a, pick_b = self._pick(i, row_a, col), self._pick(i, row_b, col)
        if pick_a is None or pick_b is None:
            return False
        conflict = event_slots.swap_conflict(comps, a, b)
        if conflict:
            ret = ask.confirm(self, "Event plan",
                i18n.t("'%s' ⇄ '%s': %s.\n\nSwap anyway?")
                % (pick_a.entry.title, pick_b.entry.title, i18n.t(conflict)), default=False)
            if not ret:
                return False
        self._remember(i, col, (row_a, row_b))
        event_slots.swap_slots(comps, a, b)
        self._refill(i, row_a, col)
        self._refill(i, row_b, col)
        return True

    def _kept(self, i: int, col: int, rows) -> tuple:
        """The slots' titles and the competition's refused swaps — a choice
        settles those — as Ctrl+Z and Ctrl+Y put them back."""
        comp = self._result.variants[self.profiles[col]][i]
        return (i, col, [(row, self._pick(i, row, col)) for row in rows],
                list(comp.refused))

    def _remember(self, i: int, col: int, rows: tuple):
        self._undo.append(self._kept(i, col, rows))
        self._redo = []

    def undo(self):
        """Take the last choice, swap or drop back, and show where it was."""
        self._step(self._undo, self._redo)

    def redo(self):
        """Put in again what Ctrl+Z took back."""
        self._step(self._redo, self._undo)

    def _step(self, source: list, target: list):
        """Put the slots back as the last step of `source` kept them; how
        they are now goes to `target`."""
        if self._busy or not source:
            return
        i, col, picks, refused = source.pop()
        target.append(self._kept(i, col, [row for row, _pick in picks]))
        comp = self._result.variants[self.profiles[col]][i]
        for row, pick in picks:
            r, h, j = self.slots[i][row]
            comp.grid[comp.rounds[r].name][h][j] = pick
        comp.refused = refused
        for row, _pick in picks:
            self._refill(i, row, col)
        self.tabs.setCurrentIndex(i)
        self.tables[i].setCurrentCell(picks[0][0], col)

    # ── prehearing ────────────────────────────────────────────────────────

    def _prehear_slot(self, i: int):
        """Prehear the selected title of competition `i`, or stop it."""
        if not 0 <= i < len(self.tables):
            return
        table = self.tables[i]
        row, col = table.currentRow(), table.currentColumn()
        if row >= 0 and col >= 0:
            self._prehear_cell(i, row, col)

    def _prehear_cell(self, i: int, row: int, col: int):
        """Prehear the title of a slot, or stop it; ■ marks the cell."""
        pick = self._pick(i, row, col)
        if pick is not None:
            self.prehear(pick.entry.path, (i, row, col))

    def prehear(self, path, cell=None):
        """Play `path` on the main window's player — or stop it, when this
        window already put it there and it still plays. A `cell` (competition,
        row, col) it came from gets the ■ and asks for the mini player."""
        if not self.play_cb:
            return
        if path == self.started and self._playing_ours():
            self._stop_own_preview()
            return
        self.started = path
        self.play_cb(path)
        self._mark(cell)
        if cell is not None:
            self.prehearing.emit(self.tables[cell[0]], cell[1], Path(path).stem)

    def _mark(self, cell):
        """■ on `cell` (None: on no cell), ▶ back on the one before."""
        old, self.playing = self.playing, cell
        for c in {old, cell} - {None}:
            i, row, col = c
            item = self.tables[i].item(row, col) if i < len(self.tables) else None
            if item is not None and not item.icon().isNull():
                item.setIcon(self.icons[c == cell])

    def on_playback_stopped(self):
        """The shared player stopped, or someone else took it over."""
        self._mark(None)

    def skip_prehear(self, step: int) -> bool:
        """⏮/⏭ of the mini player: the next titled slot up or down the
        column that plays. False when no cell plays or the column ends."""
        if self.playing is None:
            return False
        i, row, col = self.playing
        table = self.tables[i]
        row += step
        while 0 <= row < table.rowCount():
            if self._pick(i, row, col) is not None:
                table.setCurrentCell(row, col)
                table.scrollToItem(table.item(row, col))
                self._prehear_cell(i, row, col)
                return True
            row += step
        return False

    def _playing_ours(self) -> bool:
        host = self.parentWidget()
        win = host.window() if host else None
        # 🎧 prehear_sounding: the pre-listen title while that is what ▶ plays.
        deck_path = (getattr(win, "prehear_sounding", None)
                     or getattr(win, "deck_path", None))
        return deck_path is None or deck_path() == self.started

    def _stop_own_preview(self):
        """Stop the player, but only while it is still on the title this window
        started: the decks share the player, and a title the operator started
        since is the live music."""
        if self.started is not None and self.play_cb and self._playing_ours():
            self.play_cb(None)
        self.started = None
        self._mark(None)

    def closeEvent(self, e):
        self._stop_own_preview()
        super().closeEvent(e)
