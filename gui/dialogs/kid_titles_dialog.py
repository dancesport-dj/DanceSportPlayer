"""🧒 The ready check's table of tonight's kids' (or Jugend) titles.

Marcel 2026-12-06: "a dialog which shows a table where we can see which
title markes how", with the lyrics in the row menu and a play button. ▶ is
the 🎧 pre-listen player, not the deck's: this is a check before the event.
Without a pre-listen output it plays on the music's, so the hall hears it.
The rows come from the window (MainWindow._kid_title_rows), counted exactly
like the ready check's line, and are read again after the lyrics dialog,
where a title's flag may change.
"""
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QMenu,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
)

from gui.dialogs.preview import PREVIEW_NEWS
from planner import i18n
from planner.lyrics import kids

COL_PLAY, COL_VERDICT, COL_TITLE, COL_DECK = range(4)

# The words after a title's mark, per kind.
KIND_TEXT = {
    kids.NOT_FOR_KIDS: "Not for kids",
    kids.MAYBE_NOT: "Maybe not for kids",
    kids.NO_TRANSCRIPT: "No transcript",
    kids.FINE: "Fine",
}


class KidTitle(NamedTuple):
    """One row: the file, its kind (kids.KINDS), its Kids-column mark ("" when
    it has none) and the decks it is on."""
    path: Path
    kind: str
    mark: str
    decks: str


class KidTitlesDialog(QDialog):
    """`rows()` gives the titles; `prehear(path)` plays one on the 🎧 pre-listen
    (None stops it), `prehearing(path)` says whether it plays, `show_lyrics`
    opens a title's 📝 dialog and `changed()` says a flag may have changed there."""

    def __init__(self, title: str, rows: Callable[[], list[KidTitle]], *,
                 prehear: Callable[[Path | None], None],
                 prehearing: Callable[[Path], bool],
                 show_lyrics: Callable[[Path], None],
                 changed: Callable[[], None], parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(720, 460)
        self.rows = rows
        self.prehear = prehear
        self.prehearing = prehearing
        self.show_lyrics = show_lyrics
        self.changed = changed
        self.shown: list[KidTitle] = []
        lyt = QVBoxLayout(self)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            ["", i18n.t("Kids"), i18n.t("Title"), i18n.t("Playlist")])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().hide()
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(COL_PLAY, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(COL_VERDICT, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(COL_TITLE, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(COL_DECK, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(
            lambda pos: self._on_menu_at(self.table.rowAt(pos.y()), pos))
        self.table.cellDoubleClicked.connect(lambda row, _col: self._lyrics_of(row))
        lyt.addWidget(self.table)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        lyt.addWidget(buttons)
        self._fill()
        PREVIEW_NEWS.stopped.connect(self._show_listening)

    def _fill(self) -> None:
        """The rows, worst first: not for kids, maybe, no transcript, fine."""
        self.shown = sorted(self.rows(), key=lambda r: kids.KINDS.index(r.kind))
        self.table.setRowCount(len(self.shown))
        for row, title in enumerate(self.shown):
            play = QToolButton()
            play.setAutoRaise(True)
            play.setAccessibleName(i18n.t("Play / stop this title"))
            play.clicked.connect(lambda _c=False, r=row: self._toggle_listen(r))
            self.table.setCellWidget(row, COL_PLAY, play)
            verdict = f"{title.mark or '—'} {i18n.t(KIND_TEXT[title.kind])}"
            for col, text in ((COL_VERDICT, verdict), (COL_TITLE, title.path.stem),
                              (COL_DECK, title.decks)):
                self.table.setItem(row, col, QTableWidgetItem(text))
        self._show_listening()

    def _show_listening(self) -> None:
        """■ on the row the pre-listen plays, ▶ on every other."""
        for row, title in enumerate(self.shown):
            button = self.table.cellWidget(row, COL_PLAY)
            if not isinstance(button, QToolButton):
                continue
            playing = self.prehearing(title.path)
            if playing:
                button.setText("■")
                button.setToolTip(i18n.t("🎧  Stop pre-listening"))
            else:
                button.setText("▶")
                button.setToolTip(i18n.t("🎧  Pre-listen"))

    def _toggle_listen(self, row: int) -> None:
        path = self.shown[row].path
        self.prehear(None if self.prehearing(path) else path)
        self._show_listening()

    def _lyrics_of(self, row: int) -> None:
        """📝 The title's lyrics; its flag may change there, so the rows are
        read again once the dialog closes."""
        self.show_lyrics(self.shown[row].path)
        self._fill()
        self.changed()

    def row_menu(self, row: int) -> tuple[QMenu, dict[str, QAction]]:
        """The right-click menu of `row` and its actions by name."""
        menu = QMenu(self)
        # The lyrics first: the table is for checking the words (Marcel 2026-12-07).
        lyrics = menu.addAction(i18n.t("📝  Show lyrics…"))
        lyrics.triggered.connect(lambda: self._lyrics_of(row))
        playing = self.prehearing(self.shown[row].path)
        listen = menu.addAction(i18n.t("🎧  Stop pre-listening") if playing
                                else i18n.t("🎧  Pre-listen"))
        listen.triggered.connect(lambda: self._toggle_listen(row))
        return menu, {"listen": listen, "lyrics": lyrics}

    def _on_menu_at(self, row: int, pos: QPoint | None = None) -> None:
        if not 0 <= row < len(self.shown):
            return
        menu, _actions = self.row_menu(row)
        menu.exec(self.table.viewport().mapToGlobal(pos or QPoint()))
        menu.deleteLater()

    def done(self, result: int) -> None:
        """Close: a pre-listen this table started stops with it."""
        if any(self.prehearing(title.path) for title in self.shown):
            self.prehear(None)
        super().done(result)
