"""The library pane's columns: their numbers, order and widths, the ones
ticked away, the short dance names and the day-only times, and the header
menu that switches them.

Mixin of LibraryBrowser, split off gui.library_browser, which keeps the
pane's build, the filters and the source buttons.
"""
from datetime import datetime
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QMenu

from gui.common import DANCE_SHORT, add_custom_mapping_action
from gui.library_parts import LibTable, LoadOverlay, fill_track_columns
from gui.table.number_gutter import NB_COL, NumberGutter
from planner.generate.warmup import warmup_code
from planner.models import MusicEntry
from planner.playing import play_counts
from planner.terms import dance_name, genre_short

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget as WidgetHost
else:
    WidgetHost = object

# The pane's own columns, in the order of the header labels.
LIB_COL_PLAY = 0
LIB_COL_DANCE = 1
LIB_COL_ARTIST = 2
LIB_COL_TITLE = 3
LIB_COL_BPM = 4
LIB_COL_LEN = 5
LIB_COL_POP = 6
LIB_COL_CLASS = 7
LIB_COL_ADDED = 8       # when the library first saw the file (hidden; Created shows the disk date)
LIB_COL_LAST_PLAYED = 9
LIB_COL_RATING = 10   # ★ came last: the sections are movable, a saved order is by index
LIB_COL_CUSTOM = 11   # …and Custom after it
LIB_COL_FILE = 12     # …and the cleaned-up file name after that
LIB_COL_ALBUM = 13    # …and the ID3 album tag
LIB_COL_COMMENT = 14  # …and the comment as the file has it
LIB_COL_PLAYS = 15    # …and 🔁 how often it played in the last 24 h
LIB_COL_CREATED = 16  # …and the file's creation date and time
LIB_COL_MODIFIED = 17  # …and when the file was last written (tags included)
LIB_COL_YEAR = 18     # …and the year the tag (else the file name) gives
LIB_COL_KIDS = 19     # …and 🧒 fine for kids or not, last
LIB_COL_LAST = LIB_COL_KIDS   # a selection spans the row up to here


def file_time_text(ts: float | None, date_only: bool = False) -> str:
    """A file time as `2026-11-03 14:05` (`2026-11-03` when only the day is
    wanted), empty when unknown."""
    if not ts:
        return ""
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d" if date_only else "%Y-%m-%d %H:%M")


class LibraryColumnsMixin(WidgetHost):
    """The columns of the library pane."""

    # built by LibraryBrowser
    table: LibTable
    gutter: NumberGutter
    overlay: LoadOverlay
    width_timer: QTimer
    col_width: dict[int, int]
    entries: list[MusicEntry]
    FIXED_COL_W: dict[int, int]
    auto_fill: bool
    filling: bool
    _short_dances: bool
    _date_only: bool

    if TYPE_CHECKING:
        columnsChanged = Signal(list)
        dateOnlyChanged = Signal(bool)
        numbersChanged = Signal(bool)
        danceNamesChanged = Signal(bool)
        playCountsResetWanted = Signal()

    def column_order(self) -> list[int]:
        """Logical column indices in their current visual (left→right) order."""
        hh = self.table.horizontalHeader()
        return [hh.logicalIndex(v) for v in range(hh.count())]

    def apply_column_order(self, order: list[int]):
        """Restore a saved visual order. Ignored if it doesn't list exactly the
        current columns (e.g. a stale order from before a column was added)."""
        hh = self.table.horizontalHeader()
        if sorted(order) != list(range(hh.count())):
            return
        hh.blockSignals(True)   # don't re-emit columnOrderChanged while restoring
        for visual_pos, logical in enumerate(order):
            cur = hh.visualIndex(logical)
            if cur != -1 and cur != visual_pos:
                hh.moveSection(cur, visual_pos)
        hh.blockSignals(False)

    def column_widths(self) -> dict:
        """{logical column index -> current width in px}. A hidden column reports
        the width it HAD, not the 0 Qt gives a hidden section — otherwise ticking
        it back on would bring it back as an invisible sliver."""
        widths = {c: (self.col_width.get(c, 0) if self.table.isColumnHidden(c)
                      else self.table.columnWidth(c))
                  for c in range(self.table.columnCount())}
        if self.gutter.user_width is not None:
            widths[NB_COL] = self.gutter.user_width
        return widths

    def apply_column_widths(self, widths: dict):
        """Restore saved widths. Keys may be ints or strings (JSON round-trip)."""
        hh = self.table.horizontalHeader()
        hh.blockSignals(True)   # don't re-emit columnWidthsChanged while restoring
        applied = False
        for key, w in widths.items():
            try:
                col, px = int(key), int(w)
            except (TypeError, ValueError):
                continue
            if col == NB_COL:
                self.gutter.set_width(px)
            elif 0 <= col < self.table.columnCount() and px >= 24:
                if self.table.isColumnHidden(col):
                    self.col_width[col] = px   # it comes back with this width (#63)
                else:
                    self.table.setColumnWidth(col, px)
                applied = True
        hh.blockSignals(False)
        if applied:   # saved layout wins — stop auto-stretching to the pane
            self.auto_fill = False

    def _on_table_resized(self):
        if self.auto_fill:
            self._fill_columns()
        if self.overlay.isVisible():
            self.overlay.place()

    def _on_section_resized(self, *_):
        # User dragged a handle: freeze the layout and persist it. (Programmatic
        # width changes block the header's signals, so they never land here.)
        if self.filling:
            return
        self.auto_fill = False
        self.width_timer.start()

    def _fill_columns(self):
        self.filling = True
        fill_track_columns(self.table, fixed=self.FIXED_COL_W)
        self.filling = False

    def hidden_columns(self) -> list:
        return [c for c in range(self.table.columnCount())
                if self.table.isColumnHidden(c)]

    def set_hidden_columns(self, cols):
        """Show exactly the columns not in `cols`. Title is never put away — a
        row without it cannot be told from any other."""
        want = {int(c) for c in cols if int(c) != LIB_COL_TITLE}
        t = self.table
        freed = 0
        self.filling = True      # hiding a section resizes it; that is not a drag
        try:
            for c in range(t.columnCount()):
                hidden = t.isColumnHidden(c)
                if c in want and not hidden:
                    self.col_width[c] = t.columnWidth(c)
                    freed += t.columnWidth(c)
                    t.setColumnHidden(c, True)
                elif hidden and c not in want:
                    t.setColumnHidden(c, False)
                    w = self.col_width.pop(c, 0)
                    if w:
                        t.setColumnWidth(c, w)
                    freed -= t.columnWidth(c)
        finally:
            self.filling = False
        if self.auto_fill:
            self._fill_columns()
        elif freed:
            # The user has dragged their own widths and those stand; only the
            # room the column leaves behind changes hands, and Title takes it.
            self.filling = True
            t.setColumnWidth(LIB_COL_TITLE,
                             max(120, t.columnWidth(LIB_COL_TITLE) + freed))
            self.filling = False

    # ── Columns the pane shows, and how it writes a dance (header right-click) ──
    # Readable names for the two columns whose caption is a glyph — a tick list
    # reading "▶ / ⏱" says nothing about what would disappear.
    COL_MENU_NAMES = {LIB_COL_PLAY: "▶  Play", LIB_COL_LEN: "⏱  Length",
                       LIB_COL_RATING: "★  Rating"}

    def short_dances(self) -> bool:
        return self._short_dances

    def set_short_dances(self, on: bool):
        """Write the Dance column short ("LW", "SB") or in full."""
        on = bool(on)
        if on == self._short_dances:
            return
        self._short_dances = on
        t = self.table
        by_path = {str(e.path): e for e in self.entries}
        model = t.model()
        model.blockSignals(True)   # one dataChanged for the column, not one per row
        try:
            for r in range(t.rowCount()):
                play_it = t.item(r, LIB_COL_PLAY)
                cell = t.item(r, LIB_COL_DANCE)
                if play_it is None or cell is None:
                    continue
                e = by_path.get(str(play_it.data(Qt.ItemDataRole.UserRole)))
                if e is not None:
                    cell.setText(self._dance_label(e))
        finally:
            model.blockSignals(False)
        if t.rowCount():
            model.dataChanged.emit(model.index(0, LIB_COL_DANCE),
                                   model.index(t.rowCount() - 1, LIB_COL_DANCE))

    def numbered(self) -> bool:
        """🔢 Is the Nb. column shown in front of the rows?"""
        return self.gutter.shown()

    def set_numbered(self, on: bool):
        """🔢 Show or hide the Nb. column: every title's place in the list."""
        self.gutter.set_shown(bool(on))

    def set_date_only(self, on: bool):
        """Write the Added / Created / Modified columns as the day alone, or
        with the hour."""
        on = bool(on)
        if on == self._date_only:
            return
        self._date_only = on
        t = self.table
        by_path = {str(e.path): e for e in self.entries}
        model = t.model()
        model.blockSignals(True)   # as in set_short_dances
        try:
            for r in range(t.rowCount()):
                play_it = t.item(r, LIB_COL_PLAY)
                if play_it is None:
                    continue
                e = by_path.get(str(play_it.data(Qt.ItemDataRole.UserRole)))
                if e is None:
                    continue
                for col, ts in ((LIB_COL_ADDED, getattr(e, "added", None)),
                                (LIB_COL_CREATED, getattr(e, "created", None)),
                                (LIB_COL_MODIFIED, getattr(e, "modified", None))):
                    cell = t.item(r, col)
                    if cell is not None:
                        cell.setText(file_time_text(ts, on))
        finally:
            model.blockSignals(False)
        if t.rowCount():
            for col in (LIB_COL_ADDED, LIB_COL_CREATED, LIB_COL_MODIFIED):
                model.dataChanged.emit(model.index(0, col),
                                       model.index(t.rowCount() - 1, col))

    def _dance_label(self, e) -> str:
        """What the Dance column says for a track: the full name, or the Σ
        line's short code when the user has asked for it. A social track has no
        .dance at all — its genre names the dance."""
        if not self._short_dances:
            return dance_name(warmup_code(e), e.dance or e.other_genre
                              or e.tag_genre or "")
        code = warmup_code(e)
        if not code:
            return genre_short(e.other_genre or e.tag_genre or "")
        return DANCE_SHORT.get(code, code)

    def build_column_menu(self) -> QMenu:
        """The right-click tick list of the header."""
        menu = QMenu(self.table)
        head = menu.addAction("Columns in the library")
        head.setEnabled(False)
        menu.addSeparator()
        for c in range(self.table.columnCount()):
            if c == LIB_COL_TITLE:
                continue
            item = self.table.horizontalHeaderItem(c)
            act = menu.addAction(self.COL_MENU_NAMES.get(
                c, item.text() if item else str(c)))
            act.setCheckable(True)
            act.setChecked(not self.table.isColumnHidden(c))
            act.setData(c)
            act.triggered.connect(lambda on, col=c: self._toggle_column(col, on))
        menu.addSeparator()
        # Not a column but the same kind of choice: how much room the Dance
        # column needs. Carries no data(), which tells it from a column tick.
        short = menu.addAction("Short dance names  (LW, SB)")
        short.setCheckable(True)
        short.setChecked(self._short_dances)
        short.triggered.connect(self._toggle_short_dances)
        day = menu.addAction("Date only (no hour)")
        day.setCheckable(True)
        day.setChecked(self._date_only)
        day.triggered.connect(self._toggle_date_only)
        numbers = menu.addAction("🔢  Numbers (place in the list)")
        numbers.setCheckable(True)
        numbers.setChecked(self.numbered())
        numbers.triggered.connect(self._toggle_numbers)
        reset = menu.addAction("Reset the play counters")
        reset.setEnabled(play_counts.any_counted())
        reset.triggered.connect(lambda: self.playCountsResetWanted.emit())
        add_custom_mapping_action(menu, self)
        return menu

    def _toggle_column(self, col: int, on: bool):
        hidden = set(self.hidden_columns())
        if on:
            hidden.discard(col)
        else:
            hidden.add(col)
        self.set_hidden_columns(sorted(hidden))
        self.columnsChanged.emit(self.hidden_columns())

    def _toggle_date_only(self, on: bool):
        self.set_date_only(on)
        self.dateOnlyChanged.emit(self._date_only)

    def _toggle_numbers(self, on: bool):
        self.set_numbered(on)
        self.numbersChanged.emit(on)

    def _toggle_short_dances(self, on: bool):
        self.set_short_dances(on)
        self.danceNamesChanged.emit(self._short_dances)

    def _show_column_menu(self, pos):
        hh = self.table.horizontalHeader()
        self.build_column_menu().exec(hh.mapToGlobal(pos))
