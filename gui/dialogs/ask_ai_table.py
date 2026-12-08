"""✨ Ask AI's result table: the library pane's columns and ways (▶ in the
first column, a header click sorts, Space plays the selected row), plus the
AI hint, the reference mark and the ✔ to pick titles.

The rows are written through the model as plain items, as the library fills
its own (gui.library_fill): a cell widget per row made 5000 rows take over a
minute. Row order is the order of `shown`; a header click sorts that list and
writes the rows again, so a row always maps to its item.
"""
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView

from gui.common import C_NEW_FG, C_POP_FG, display_title, fmt_track_secs
from gui.library_browser import LibraryBrowser
from gui.library_columns import file_time_text
from gui.library_parts import LibTable, fill_track_columns
from gui.library_rows import cell_tooltip
from planner import i18n
from planner.generate import ask_plan
from planner.generate.warmup import warmup_code
from planner.models import MusicEntry
from planner.terms import dance_name
from shared.plain_text import plain_tip

COLUMNS = ("▶", "Dance", "Artist", "Title", "BPM", "⏱", "Pop", "Class", "Added",
           "AI hint", "Last year", "✔")


COL_PLAY, COL_DANCE, COL_ARTIST, COL_TITLE = 0, 1, 2, 3


COL_ADDED, COL_HINT, COL_LAST_YEAR, COL_CHECK = 8, 9, 10, 11


# The narrow columns keep their width, Artist and Title share the rest.
FIXED_W = {COL_PLAY: 30, COL_DANCE: 90, 4: 52, 5: 52, 6: 52, 7: 70, COL_ADDED: 82,
           COL_HINT: 240, COL_LAST_YEAR: 70, COL_CHECK: 30}


# "Added" in green for a title from the last three months, as in the library.
NEW_DAYS = 90


def hint_text(item: ask_plan.AskItem) -> str:
    """The AI hint cell: the score and the model's line (unrated: what the
    title matched), and a duplicate warning."""
    parts = []
    if item.unknown:
        parts.append("? · " + (item.hint or i18n.t("unknown")))
    elif item.rating is not None:
        parts.append(f"{item.rating}/5 · {item.hint}".rstrip(" ·"))
    elif matched := ask_plan.match_hint(item):
        parts.append(matched)
    if item.twin:
        parts.append("≈ " + item.twin)
    if item.kid_note:
        parts.append(item.kid_note)
    return "   ".join(parts)


def dance_label(e: MusicEntry) -> str:
    """The Dance column as the library writes it: the full name, a social
    track's genre."""
    return dance_name(warmup_code(e), e.dance or e.other_genre or e.tag_genre or "")


def _classes(e: MusicEntry) -> str:
    classes = getattr(e, "classes_ok", None) or []
    return f"[{','.join(classes)}]" if classes else ""


SORT_KEYS: dict[int, Callable[[ask_plan.AskItem], Any]] = {
    COL_PLAY: lambda it: str(it.entry.path),
    COL_DANCE: lambda it: dance_label(it.entry),
    COL_ARTIST: lambda it: (it.entry.tag_artist or "").casefold(),
    COL_TITLE: lambda it: display_title(it.entry).casefold(),
    4: lambda it: it.entry.bpm or -1,
    5: lambda it: int(getattr(it.entry, "duration", 0) or 0),
    6: lambda it: it.entry.popularity or 0,
    7: lambda it: _classes(it.entry),
    COL_ADDED: lambda it: it.entry.added or 0,
    COL_HINT: lambda it: hint_text(it).casefold(),
    COL_LAST_YEAR: lambda it: it.last_year,
}


class AskResultTable(LibTable):
    """The result, one row per AskItem of `shown`."""

    def __init__(self, play_cb: Callable[[int], None], parent=None):
        super().__init__(0, len(COLUMNS), parent)
        self.setHorizontalHeaderLabels(list(COLUMNS))
        self.verticalHeader().setDefaultSectionSize(22)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setDragEnabled(True)
        self.shown: list[ask_plan.AskItem] = []
        self.rows_of: dict[Path, list[int]] = {}   # a title's rows, for its ▶ / ■
        self.family = ""                      # "", "Standard" or "Latin"
        self.playing: Path | None = None
        hh = self.horizontalHeader()
        hh.setSectionsClickable(True)
        hh.setSortIndicatorShown(True)
        hh.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        hh.sortIndicatorChanged.connect(lambda *_: self.show_items(self.shown))
        self.cellClicked.connect(lambda row, col: play_cb(row) if col == COL_PLAY else None)
        self.space_cb = play_cb
        self.resize_cb = self.fit_columns
        self.tooltip_cb = self._cell_tooltip

    def clear_sort(self):
        """No header sort: a new result shows in the plan's own order. Quietly,
        or the old rows would be written once more first."""
        hh = self.horizontalHeader()
        hh.blockSignals(True)
        hh.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        hh.blockSignals(False)

    def _cell_tooltip(self, row: int, col: int) -> str:
        """The library's hover text for the columns the two tables share, the
        whole AI hint on its own column."""
        if not 0 <= row < len(self.shown):
            return ""
        item = self.shown[row]
        if col == COL_PLAY:
            return i18n.t("Play / stop this track")
        if col == COL_HINT:
            return plain_tip(hint_text(item))
        return cell_tooltip(item.entry, col) if col < COL_HINT else ""

    def entry_at(self, row: int) -> MusicEntry:
        return self.shown[row].entry

    def show_items(self, items: list[ask_plan.AskItem]):
        """Write `items` in the header's sort order; the ticks stay with their titles."""
        ticked = self._ticked_paths()   # hidden rows too: the filter only hides them
        hh = self.horizontalHeader()
        key = SORT_KEYS.get(hh.sortIndicatorSection())
        items = list(items)
        if key is not None:
            items.sort(key=key, reverse=hh.sortIndicatorOrder() == Qt.SortOrder.DescendingOrder)
        self.shown = items
        self.rows_of = {}
        for row, item in enumerate(items):
            self.rows_of.setdefault(item.entry.path, []).append(row)
        self.setRowCount(0)
        self.setRowCount(len(items))
        model = self.model()
        model.blockSignals(True)
        try:
            for row, item in enumerate(items):
                self._write_row(row, item, str(item.entry.path) in ticked)
        finally:
            model.blockSignals(False)
        if items:
            model.dataChanged.emit(model.index(0, 0),
                                   model.index(len(items) - 1, COL_CHECK))
        hinted = any(cell.text() for r in range(len(items))
                     if (cell := self.item(r, COL_HINT)) is not None)
        self.setColumnHidden(COL_HINT, not hinted)
        self.set_family(self.family)
        self.fit_columns()

    def _write_row(self, row: int, item: ask_plan.AskItem, ticked: bool):
        model = self.model()
        idx, put = model.index, model.setData
        display, user = Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.UserRole
        align, fg = Qt.ItemDataRole.TextAlignmentRole, Qt.ItemDataRole.ForegroundRole
        center = int(Qt.AlignmentFlag.AlignCenter)
        e = item.entry

        def cell(col, text, color=None, centered=False):
            i = idx(row, col)
            put(i, text, display)
            if centered:
                put(i, center, align)
            if color is not None:
                put(i, color, fg)

        cell(COL_PLAY, "■" if self.playing == e.path else "▶", centered=True)
        put(idx(row, COL_PLAY), e.path, user)     # LibTable drags the rows out by it
        cell(COL_DANCE, dance_label(e))
        cell(COL_ARTIST, e.tag_artist or "")
        cell(COL_TITLE, display_title(e))
        cell(4, str(e.bpm) if e.bpm else "", centered=True)
        secs = int(getattr(e, "duration", 0) or 0)
        cell(5, fmt_track_secs(secs) if secs else "", centered=True)
        pop = e.popularity or 0
        cell(6, f"★{pop}" if pop else "✦", C_POP_FG if pop else C_NEW_FG, centered=True)
        cell(7, _classes(e), centered=True)
        new = bool(e.added) and e.added >= time.time() - NEW_DAYS * 86400
        cell(COL_ADDED, file_time_text(e.added, True), C_NEW_FG if new else None)
        cell(COL_HINT, hint_text(item))
        cell(COL_LAST_YEAR, "✔" if item.last_year else "", centered=True)
        put(idx(row, COL_CHECK),
            Qt.CheckState.Checked if ticked else Qt.CheckState.Unchecked,
            Qt.ItemDataRole.CheckStateRole)

    def keyPressEvent(self, event):
        """Space on the ✔ column ticks the title, as a checkbox does; Space
        elsewhere and Enter everywhere play it, as in the library."""
        if (event.key() == Qt.Key.Key_Space and self.currentColumn() == COL_CHECK
                and event.modifiers() == Qt.KeyboardModifier.NoModifier
                and (cell := self.item(self.currentRow(), COL_CHECK)) is not None):
            ticked = cell.checkState() == Qt.CheckState.Checked
            cell.setCheckState(Qt.CheckState.Unchecked if ticked else Qt.CheckState.Checked)
            event.accept()
            return
        super().keyPressEvent(event)

    def _ticked_paths(self) -> set[str]:
        return {str(it.entry.path) for row, it in enumerate(self.shown)
                if (cell := self.item(row, COL_CHECK)) is not None
                and cell.checkState() == Qt.CheckState.Checked}

    def checked_entries(self) -> list[MusicEntry]:
        """The ticked titles on show, in row order; a row the style filter
        hides is not taken."""
        return [it.entry for row, it in enumerate(self.shown)
                if not self.isRowHidden(row) and (cell := self.item(row, COL_CHECK)) is not None
                and cell.checkState() == Qt.CheckState.Checked]

    def mark_playing(self, path: Path | None):
        """■ on the row of `path`, ▶ back on the one that played: only those
        two rows are written, not the whole table."""
        old, self.playing = self.playing, path
        for marked, glyph in ((old, "▶"), (path, "■")):
            for row in self.rows_of.get(marked, ()) if marked is not None else ():
                if (cell := self.item(row, COL_PLAY)) is not None:
                    cell.setText(glyph)

    def set_family(self, family: str):
        """Show one dance family, by the library's own Standard / Latin sets."""
        self.family = family
        dances = LibraryBrowser.STYLE_DANCES.get(family)
        labels, on_show = [], 0
        for row, it in enumerate(self.shown):
            hidden = dances is not None and (it.entry.dance or "") not in dances
            self.setRowHidden(row, hidden)
            on_show += not hidden
            labels.append("" if hidden else str(on_show))
        # The numbers count the rows on show, so they read 1..n under any filter.
        self.setVerticalHeaderLabels(labels)

    def fit_columns(self):
        fill_track_columns(self, fixed=FIXED_W, artist_col=COL_ARTIST, title_col=COL_TITLE)
