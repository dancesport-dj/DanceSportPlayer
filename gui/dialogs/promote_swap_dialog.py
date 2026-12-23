"""↺ Swap with a title further up: the window that lists the candidates.

A title lower in a party list is promoted by swapping places with one of the
same dance above it. Each candidate has a ▶ to hear it first; double-click,
Enter or ⇅ Swap takes it, and `chosen` names the one taken."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gui.common import fmt_track_secs
from gui.dialogs.preview import PREVIEW_NEWS, preview_over, release_decks, stop_own_preview
from planner import i18n
from planner.terms import dance_name
from shared.plain_text import plain_label


class PromoteSwapDialog(QDialog):
    """Pick the title of the same dance further up that `entry` swaps with.
    `candidates` are (place in the list, title) pairs, top of the list first."""

    def __init__(self, entry, candidates, parent=None, play_cb=None):
        super().__init__(parent)
        self.chosen: int | None = None
        self.candidates = list(candidates)
        self.play_cb = play_cb
        self.playing_row = -1
        dance = dance_name(entry.dance, entry.dance or "")
        self.setWindowTitle(i18n.t("↺  Swap further up"))
        self.resize(520, 360)
        lyt = QVBoxLayout(self)
        lyt.addWidget(plain_label(
            i18n.t("Swap “%s” with a %s further up: ▶ to hear it first, "
                   "double-click or ⇅ Swap to take it.") % (entry.title, dance)))
        self.table = self._build_table()
        lyt.addWidget(self.table)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.swap_btn = buttons.addButton(i18n.t("⇅  Swap"),
                                          QDialogButtonBox.ButtonRole.AcceptRole)
        self.swap_btn.setDefault(True)
        buttons.accepted.connect(self._take_selected)
        buttons.rejected.connect(self.reject)
        lyt.addWidget(buttons)
        self.finished.connect(self._stop_own_preview)
        PREVIEW_NEWS.stopped.connect(self._on_preview_news)

    def _build_table(self) -> QTableWidget:
        table = QTableWidget(len(self.candidates), 4)
        table.setHorizontalHeaderLabels(["▶", "#", i18n.t("Title"), "⏱"])
        table.verticalHeader().setVisible(False)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for row, (place, entry) in enumerate(self.candidates):
            play = QPushButton("▶")
            play.setAccessibleName(i18n.t("Play / stop this title"))
            play.setFixedSize(26, 20)
            play.setEnabled(self.play_cb is not None)
            play.clicked.connect(lambda _=False, r=row: self._toggle_play(r))
            # Centred in its row, as the grid's ↺: Qt puts a bare cell widget top-left.
            holder = QWidget()
            centre = QHBoxLayout(holder)
            centre.setContentsMargins(0, 0, 0, 0)
            centre.addWidget(play, 0, Qt.AlignmentFlag.AlignCenter)
            table.setCellWidget(row, 0, holder)
            num = QTableWidgetItem(str(place))
            num.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            table.setItem(row, 1, num)
            table.setItem(row, 2, QTableWidgetItem(entry.title))
            secs = int(entry.duration or 0)
            table.setItem(row, 3, QTableWidgetItem(fmt_track_secs(secs) if secs else ""))
        header = table.horizontalHeader()
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        for col in (0, 1, 3):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        if self.candidates:
            table.selectRow(0)
        table.cellDoubleClicked.connect(lambda row, _col: self._take(row))
        return table

    def _take_selected(self):
        self._take(self.table.currentRow())

    def _take(self, row: int):
        if 0 <= row < len(self.candidates):
            self.chosen = row
            self.accept()

    def _toggle_play(self, row: int):
        """▶ plays the candidate, ▶ on the one playing stops it."""
        if row == self.playing_row:
            self._stop_own_preview()
            return
        release_decks(self)    # first: it reports the title before as over
        self._set_play_sign(self.playing_row, "▶")
        self.playing_row = row
        self._set_play_sign(row, "■")
        play_cb = self.play_cb
        if play_cb is not None:
            play_cb(self.candidates[row][1].path)

    def _on_preview_news(self):
        """▶ back on the candidate that ran to its end."""
        row = self.playing_row
        if row >= 0 and preview_over(self, self.candidates[row][1].path):
            self._set_play_sign(row, "▶")
            self.playing_row = -1

    def _stop_own_preview(self, _result=0):
        """Stop only what this window started."""
        row, self.playing_row = self.playing_row, -1
        if row < 0:
            return
        self._set_play_sign(row, "▶")
        stop_own_preview(self, self.candidates[row][1].path, self.play_cb)

    def _set_play_sign(self, row: int, sign: str):
        holder = self.table.cellWidget(row, 0) if row >= 0 else None
        button = holder.findChild(QPushButton) if holder is not None else None
        if button is not None:
            button.setText(sign)
