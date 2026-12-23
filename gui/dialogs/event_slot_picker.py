"""The slot picker of the event comparison: every title a slot can take,
grouped by where it comes from (the tier badges and names), each with
its own prehear button, and the tooltip a pick shows.

Split off gui.dialogs.event_compare.
"""
import html

from PySide6.QtCore import QMimeData, Qt, QUrl
from PySide6.QtGui import QDrag, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from gui.common import entry_tooltip
from gui.dialogs.preview import PREVIEW_NEWS
from planner import i18n
from shared.plain_text import plain_label
from shared.widgets import name_by_tip

TIER_BADGES = {"event": "🟦", "class": "🟩", "new": "🟨", "rare": "🟧",
               "library": "⬜"}


TIER_NAMES = {"event": "🟦 This event's lists", "class": "🟩 The class lists",
              "new": "🟨 New titles", "rare": "🟧 Rarely played",
              "library": "⬜ Library"}


class PrehearMenu(QMenu):
    """A slot's menu: a Ctrl+click prehears a title and leaves the menu open,
    a plain click chooses it."""

    def __init__(self, parent, picks: dict, prehear=None):
        super().__init__(parent)
        self.picks = picks          # shared with the submenus: action → pick
        self.prehear = prehear

    def mouseReleaseEvent(self, e):
        action = self.actionAt(e.position().toPoint())
        if (self.prehear and action in self.picks
                and e.modifiers() & Qt.KeyboardModifier.ControlModifier):
            self.prehear(self.picks[action].entry.path)
            e.accept()
            return
        super().mouseReleaseEvent(e)


class _PickerTable(QTableWidget):
    """The picker's list, with the keys of the decks: Space plays the selected
    title, Ctrl+←/→ seeks ∓30 s in it (`seek_cb(ms)`), Ctrl+Shift+←/→ skips
    to the title before or after it (`skip_cb(step)`). A row drags its file
    (`path_of(row)`) into the decks and wishlists, as from Explorer."""

    def __init__(self, space_cb, skip_cb, seek_cb=None, path_of=None):
        super().__init__(0, 3)
        self.space_cb = space_cb
        self.skip_cb = skip_cb
        self.seek_cb = seek_cb
        self.path_of = path_of
        self.setDragEnabled(path_of is not None)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)

    def _row_mime(self, row: int):
        """The file of the title in `row`; None on a heading."""
        path = self.path_of(row) if self.path_of else None
        if path is None:
            return None
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(path))])
        mime.setText(str(path))
        return mime

    def startDrag(self, actions):
        mime = self._row_mime(self.currentRow())
        if mime is None:
            return
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.CopyAction)

    def keyPressEvent(self, e):
        ctrl = Qt.KeyboardModifier.ControlModifier
        if (e.key() == Qt.Key.Key_Space
                and e.modifiers() == Qt.KeyboardModifier.NoModifier):
            self.space_cb()
            return
        if e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            back = e.key() == Qt.Key.Key_Left
            if e.modifiers() == ctrl | Qt.KeyboardModifier.ShiftModifier:
                # Held, the key would throw away a title per repeat — as the
                # player's ⏭ does not repeat either.
                if not e.isAutoRepeat():
                    self.skip_cb(-1 if back else 1)
                return
            if e.modifiers() == ctrl:
                if self.seek_cb:
                    self.seek_cb(-30000 if back else 30000)
                return
        super().keyPressEvent(e)


class SlotPicker(QDialog):
    """A slot's choices on top of the compare window, each with a ▶ to hear
    it first — Marcel: only names are not good enough. Grouped like the menu:
    the suggestion and the AI's lost swaps, then tier by tier. A double click
    or "Take" chooses; `chosen` is then the pick.

    `prehear(path)` plays or stops a title, `playing()` names the one this
    window's owner has on the player, `seek(ms)` moves the player — all None
    without a player."""

    def __init__(self, parent, title: str, now, choices, prehear=None, playing=None,
                 seek=None):
        super().__init__(parent)
        self.setWindowTitle(i18n.t("🎧 Hear and choose — %s") % title)
        self.resize(760, 560)
        self.prehear = prehear
        self.playing = playing or (lambda: None)
        self._picks = []                 # in the order shown
        self.rows = []                  # table row of each pick
        self.buttons = []               # ▶ of each pick
        self._headings = []
        self.chosen = None

        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.now_btn = self._play_button(now.entry.path if now else None)
        self.now_btn.setVisible(bool(prehear and now))
        row.addWidget(self.now_btn)
        now_text = (i18n.t("Now: %s") % now.entry.title if now
                    else i18n.t("Now: —"))
        with i18n.verbatim():
            self._now = plain_label(now_text)
        self._now.setWordWrap(True)
        row.addWidget(self._now, 1)
        lay.addLayout(row)

        self._table = _PickerTable(self._space, self.skip, seek, self._path_of_row)
        table = self._table
        table.setHorizontalHeaderLabels(["", i18n.t("Title"), i18n.t("Where from")])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        head = table.horizontalHeader()
        head.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        head.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        head.setStretchLastSection(True)
        table.setColumnWidth(1, 300)
        bold = QFont()
        bold.setBold(True)
        group_of = None
        for group, text, pick in choices:
            if group != group_of or not self.rows:
                group_of = group
                heading = i18n.t(TIER_NAMES[group]) if group else i18n.t(
                    "Offered for this slot")
                r = table.rowCount()
                table.insertRow(r)
                item = QTableWidgetItem(heading)
                item.setFont(bold)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                table.setItem(r, 0, item)
                table.setSpan(r, 0, 1, 3)
                self._headings.append(heading)
            r = table.rowCount()
            table.insertRow(r)
            btn = self._play_button(pick.entry.path)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)   # the keys stay with the list
            table.setCellWidget(r, 0, btn)
            btn.setVisible(bool(prehear))           # after: setCellWidget shows it
            name = text if not group else f"{TIER_BADGES[pick.tier]} {text}"
            source = " · ".join(s for s in (pick.source, pick.like_heat) if s)
            tip = pick_tooltip(pick, [])
            for col, cell in ((1, name), (2, source)):
                with i18n.verbatim():
                    item = QTableWidgetItem(cell)
                item.setToolTip(tip)
                table.setItem(r, col, item)
            self._picks.append(pick)
            self.rows.append(r)
            self.buttons.append(btn)
        table.cellDoubleClicked.connect(lambda r, _c: self._take_row(r))
        lay.addWidget(table, 1)

        hint = QLabel(i18n.t("▶ or Space plays a title, again stops it, Ctrl+←/→ "
                             "seeks 30 s, Ctrl+Shift+←/→ plays the title before "
                             "or after it; a double click or \"Take\" puts it "
                             "into the slot."))
        hint.setWordWrap(True)
        lay.addWidget(hint)
        box = QDialogButtonBox()
        self.take_btn = box.addButton(i18n.t("Take"), QDialogButtonBox.ButtonRole.AcceptRole)
        box.addButton(QDialogButtonBox.StandardButton.Cancel)
        box.accepted.connect(self.take)
        box.rejected.connect(self.reject)
        lay.addWidget(box)
        if self.rows:
            table.selectRow(self.rows[0])
        self._refresh()
        PREVIEW_NEWS.stopped.connect(self._refresh)

    def _play_button(self, path) -> QPushButton:
        btn = QPushButton("▶")
        btn.setFixedSize(26, 20)
        btn.setStyleSheet("padding: 0;")
        btn.setToolTip(i18n.t("Play / stop this title"))
        name_by_tip(btn)
        btn.clicked.connect(lambda: self._play(path))
        btn.setProperty("path", str(path) if path else "")
        return btn

    def _play(self, path):
        if self.prehear and path is not None:
            self.prehear(path)
        self._refresh()

    def _refresh(self):
        """■ on the title that plays, ▶ on all others."""
        now = self.playing()
        now = str(now) if now else None
        for btn in (self.now_btn, *self.buttons):
            btn.setText("■" if now and btn.property("path") == now else "▶")

    def _space(self):
        k = self._selected()
        if k is not None:
            self._play(self._picks[k].entry.path)

    def skip(self, step: int):
        """Select the title `step` places down (up) the list and play it —
        headings skipped. Nothing at the list's end."""
        k = self._selected()
        k = (0 if step > 0 else len(self._picks) - 1) if k is None else k + step
        if 0 <= k < len(self._picks):
            self.select(k)
            self._play(self._picks[k].entry.path)

    def _path_of_row(self, row: int):
        if row not in self.rows:
            return None
        return self._picks[self.rows.index(row)].entry.path

    def _selected(self):
        row = self._table.currentRow()
        return self.rows.index(row) if row in self.rows else None

    def _take_row(self, row: int):
        if row in self.rows:
            self.select(self.rows.index(row))
            self.take()

    # ── for the compare window and the tests ─────────────────────────────

    def picks(self) -> list:
        return list(self._picks)

    def table(self) -> QTableWidget:
        return self._table

    def select(self, k: int):
        self._table.setCurrentCell(self.rows[k], 1)

    def take(self):
        """Choose the selected title, when there is one."""
        k = self._selected()
        if k is None:
            return
        self.chosen = self._picks[k]
        self.accept()


def pick_tooltip(pick, refused) -> str:
    """Where a title comes from, why the AI chose it, what is offered instead
    — above what a playlist row's tooltip tells about it (rich text)."""
    lines = ["%s — %s" % (i18n.t(TIER_NAMES[pick.tier]), pick.source)]
    if pick.like_heat:
        lines.append("≈ " + pick.like_heat)
    if pick.why:
        lines.append(i18n.t("AI: %s") % pick.why)
    if pick.replaces is not None:
        lines.append(i18n.t("↺ Replaces '%s' of last year — %s")
                     % (pick.replaces.entry.title, pick.replaces.source))
    if pick.suggestion is not None:
        lines.append(i18n.t("↻ Suggested instead: %s — %s")
                     % (pick.suggestion.entry.title, pick.suggestion.source))
    lines.extend(i18n.t("✋ The AI wanted '%s': %s")
                 % (x.pick.entry.title, i18n.t(x.reason)) for x in refused)
    plan = "<br>".join(html.escape(line, quote=False) for line in lines)
    return f"<div>{plan}</div><hr>" + entry_tooltip(pick.entry)
