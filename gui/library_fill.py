"""📚 Filling the library pane's table: the first rows at once, the rest in
chunks between turns of the event loop, a finished fill kept for the next
filter, the sort keys, and the 🔁 Plays cells brought up to date.

Mixin of LibraryBrowser, split off gui.library_browser.
"""
import gc
import time
from collections.abc import Callable, Iterable
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, NamedTuple

from PySide6.QtCore import QItemSelection, QItemSelectionModel, Qt, QTimer

from gui.common import C_NEW_FG, C_POP_FG, display_title, fmt_track_secs
from gui.library_columns import (
    LIB_COL_ADDED,
    LIB_COL_ALBUM,
    LIB_COL_ARTIST,
    LIB_COL_BPM,
    LIB_COL_CLASS,
    LIB_COL_COMMENT,
    LIB_COL_CREATED,
    LIB_COL_CUSTOM,
    LIB_COL_DANCE,
    LIB_COL_FILE,
    LIB_COL_KIDS,
    LIB_COL_LAST,
    LIB_COL_LAST_PLAYED,
    LIB_COL_LEN,
    LIB_COL_MODIFIED,
    LIB_COL_PLAY,
    LIB_COL_PLAYS,
    LIB_COL_POP,
    LIB_COL_RATING,
    LIB_COL_TITLE,
    LIB_COL_YEAR,
    file_time_text,
)
from gui.library_parts import LibTable, LoadOverlay
from planner import i18n
from planner.lyrics.kids import KID_COLUMN
from planner.models import MusicEntry
from planner.playing import play_counts
from planner.playlist.planned import path_key

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget as WidgetHost
else:
    WidgetHost = object


# 📚 A fill writes this many rows at once (a filtered list is all there before
# the call returns), then the rest in chunks between turns of the event loop,
# as many per turn as fit in the budget (seconds).
FILL_FIRST = 500
FILL_CHUNK = 250
FILL_BUDGET = 0.025
# A fill still running after this long shows its count at the table's foot;
# a short one (the favorites) never flashes it.
PROGRESS_AFTER = 0.3
# A finished fill of at least this many rows stays on the table: a filter then
# hides the rows it drops and shows them again, instead of writing them anew
# (54 000 titles = ~5 s). A short list is written again, which is instant.
HIDE_MIN_ROWS = 2000


class FillPass(NamedTuple):
    """One fill of the table, written step by step: its number (a newer
    fill drops it), the titles in row order and the clock the "Added" column
    counts from."""
    gen: int
    entries: list[MusicEntry]
    now: float


class Filled(NamedTuple):
    """What a finished fill left on the table, and what it is good for."""
    src: list            # the library list it was written from (identity)
    sort: tuple          # header sort section and order it was written in
    marked: frozenset    # the ♊ marking its Title cells were written with
    entries: list        # the rows, in row order
    paths: list          # …their paths
    row_of: dict         # path -> row


def _classes_label(e: MusicEntry) -> str:
    classes = getattr(e, "classes_ok", None) or []
    return f"[{','.join(classes)}]" if classes else ""


class LibraryFillMixin(WidgetHost):
    """The fill of the library table."""

    # built by LibraryBrowser
    table: LibTable
    overlay: LoadOverlay
    entries: list[MusicEntry]
    marked: set
    shown_place: dict[int, int] | None
    playing_path: str | None
    unwritten_picks: set[str]
    own_selecting: bool
    DUPLICATE_MARK: str
    _whole_shown: bool
    _date_only: bool

    if TYPE_CHECKING:
        def _dance_label(self, e) -> str: ...
        def _put_tag_cells(self, row: int, e: MusicEntry) -> None: ...
        def _wanted_rows_arrived(self) -> None: ...

    def _populate(self, entries: list[MusicEntry], selected: Iterable[str] = frozenset()):
        """Show `entries`: the first FILL_FIRST rows at once, the rest in steps.

        The whole repository (54 000 titles) takes ~5 s to write, so it is
        written between turns of the event loop: the rows appear as they come,
        the window keeps working, and a newer fill (the next filter) drops this
        one. Only written rows exist, so whatever reads the table never meets
        an empty one. A sorted header orders the list before it is written;
        `selected` = the paths to select again. They and the title playing are
        looked up as each row is written, so what the user does meanwhile counts."""
        t = self.table
        self.fill_gen += 1
        hh = t.horizontalHeader()
        col = hh.sortIndicatorSection()
        sorted_by = col if 0 <= col < t.columnCount() else -1
        sort = (sorted_by, hh.sortIndicatorOrder())
        if self._reuse_fill(entries, sort, selected):
            return
        if sorted_by >= 0:
            entries = sorted(entries, key=self._sort_key(col),
                             reverse=hh.sortIndicatorOrder() == Qt.SortOrder.DescendingOrder)
        self.filled = None
        self.fill_meta = (self.entries, sort, frozenset(self.marked))
        # Emptying the table deletes plain C++ items, no Python wrappers
        # (those made a 54 000-row table take 1.2 s to clear).
        with self._selecting_itself():
            t.setRowCount(0)
        self.unwritten_picks = set(selected)
        self.shown_place = None
        self.shown = entries
        self.row_entries = entries
        self.plays_rows = None
        self.by_path = {str(e.path): e for e in entries}   # for cell_tooltip
        self.fill_started = time.perf_counter()
        self._fill_step(FillPass(self.fill_gen, entries, time.time()), 0)

    @contextmanager
    def _selecting_itself(self):
        """The selection changes in here are the fill's, not the user's."""
        self.own_selecting = True
        try:
            yield
        finally:
            self.own_selecting = False

    def _on_selection_changed(self, *_):
        """A pick of the user's while rows are still coming replaces the old
        selection, the part of it not written yet included."""
        if not self.own_selecting:
            self.unwritten_picks = set()

    def _reuse_fill(self, entries: list[MusicEntry], sort: tuple, kept) -> bool:
        """The rows of the last finished fill still hold `entries`: hide the rest.

        Good while the list, the sort and the ♊ marking are the ones the rows were
        written with, and every wanted title has its row. Hiding 54 000 rows takes
        0.04 s with the view's repaints held back (1.2 s with them); writing them
        again takes ~5 s and shows the progress bar. A hidden row keeps its ■
        marker and its place, so clearing the filter brings everything back."""
        filled = self.filled
        if (filled is None or filled.src is not self.entries or filled.sort != sort
                or filled.marked != frozenset(self.marked)):
            return False
        # The very entries that were written, not just their paths.
        want = set()
        for e in entries:
            row = filled.row_of.get(str(e.path))
            if row is None or filled.entries[row] is not e:
                return False
            want.add(row)
        t = self.table
        t.setUpdatesEnabled(False)
        try:
            for row in range(len(filled.entries)):
                t.setRowHidden(row, row not in want)
            t.clearSelection()
            if kept:
                sel = QItemSelection()
                model = t.model()
                for path in kept:
                    row = filled.row_of.get(path)
                    if row is not None and row in want:
                        sel.select(model.index(row, LIB_COL_PLAY), model.index(row, LIB_COL_LAST))
                t.selectionModel().select(sel, QItemSelectionModel.SelectionFlag.Select)
        finally:
            t.setUpdatesEnabled(True)
        self.shown = [e for row, e in enumerate(filled.entries) if row in want]
        self.shown_place = {row: place for place, row in enumerate(sorted(want), 1)}
        self.overlay.finish(covering=False)
        return True

    def row_number_label(self, row: int) -> str:
        """🔢 The Nb. text of a table row: the title's place among the rows shown."""
        if self.shown_place is None:
            return str(row + 1)
        place = self.shown_place.get(row)
        return "" if place is None else str(place)

    def _sort_key(self, col: int) -> Callable[[MusicEntry], Any]:
        """What column `col` sorts by: the text it shows, or for the number
        columns the number behind the text (▶ by path, not by its marker)."""
        return {
            LIB_COL_PLAY: lambda e: str(e.path),
            LIB_COL_DANCE: self._dance_label,
            LIB_COL_ARTIST: lambda e: (getattr(e, "tag_artist", None) or "").casefold(),
            LIB_COL_TITLE: lambda e: display_title(e).casefold(),
            LIB_COL_BPM: lambda e: e.bpm or -1,
            LIB_COL_LEN: lambda e: int(getattr(e, "duration", 0) or 0),
            LIB_COL_POP: lambda e: e.popularity or 0,
            LIB_COL_CLASS: _classes_label,
            LIB_COL_ADDED: lambda e: getattr(e, "added", None) or 0,
            LIB_COL_LAST_PLAYED: lambda e: getattr(e, "last_played", None) or 0,
            LIB_COL_RATING: lambda e: int(getattr(e, "rating", 0) or 0),
            LIB_COL_CUSTOM: lambda e: (e.custom or "").casefold(),
            LIB_COL_FILE: lambda e: (e.title or "").casefold(),
            LIB_COL_ALBUM: lambda e: (getattr(e, "tag_album", None) or "").casefold(),
            LIB_COL_COMMENT: lambda e: (getattr(e, "tag_comment", None) or "").lower(),
            LIB_COL_PLAYS: lambda e: play_counts.count(e.path),
            LIB_COL_CREATED: lambda e: getattr(e, "created", None) or 0,
            LIB_COL_MODIFIED: lambda e: getattr(e, "modified", None) or 0,
            LIB_COL_YEAR: lambda e: getattr(e, "year", None) or 0,
            LIB_COL_KIDS: lambda e: KID_COLUMN.mark(e.path),
        }[col]

    def _fill_step(self, fill: FillPass, start: int):
        if fill.gen != self.fill_gen:
            return   # a newer fill took over
        end, selected = self._fill_chunks(fill, start)
        model = self.table.model()
        if end > start:
            model.dataChanged.emit(model.index(start, LIB_COL_PLAY),
                                   model.index(end - 1, LIB_COL_LAST))
        self._select_rows(selected)
        if end < len(fill.entries):
            self._show_fill_progress(end, len(fill.entries))
            QTimer.singleShot(0, self, lambda: self._fill_step(fill, end))
        else:
            self._fill_done(fill.entries)

    def _fill_chunks(self, fill: FillPass, start: int) -> tuple[int, list[int]]:
        """Fill chunks of rows from `start` until the step's time budget is
        spent (one chunk at least). The row reached and the rows to select."""
        end, selected = start, []
        total = len(fill.entries)
        began = time.perf_counter()
        # No cyclic GC pass inside a step: a gen-2 one is a 0.5 s stall.
        # Given back as found: whoever had switched it off keeps it off.
        gc_was_on = gc.isenabled()
        gc.disable()
        try:
            while end < total and (
                    end == start or time.perf_counter() - began < FILL_BUDGET):
                stop = min(total, end + (FILL_FIRST if end == 0 else FILL_CHUNK))
                selected += self._fill_chunk(fill, end, stop)
                end = stop
        finally:
            if gc_was_on:
                gc.enable()
        return end, selected

    def _fill_chunk(self, fill: FillPass, first_row: int, stop: int) -> list[int]:
        """Rows `first_row` up to `stop`, written with the model quiet."""
        chunk = fill.entries[first_row:stop]
        t = self.table
        model = t.model()
        # setRowCount stays outside the quiet model: rowsInserted must
        # reach the view or its own row bookkeeping goes stale.
        t.setRowCount(first_row + len(chunk))
        # Every setData emits dataChanged, ~30 per track; on macOS
        # each one walks the Cocoa accessibility bridge and the app
        # beachballs. The step's rows are told once, in _fill_step.
        model.blockSignals(True)
        try:
            self._fill_rows(chunk, first_row, fill.now)
            return self._mark_kept_rows(chunk, first_row)
        finally:
            model.blockSignals(False)

    def _mark_kept_rows(self, chunk: list[MusicEntry], first_row: int) -> list[int]:
        """The rows whose title was selected before the refill; the title
        playing gets its ■ back."""
        kept, playing = self.unwritten_picks, self.playing_path
        if not (kept or playing):
            return []
        model = self.table.model()
        selected = []
        for r, e in enumerate(chunk, first_row):
            path = str(e.path)
            if path in kept:
                selected.append(r)
            if path == playing:
                model.setData(model.index(r, LIB_COL_PLAY), "■")
        return selected

    def _select_rows(self, rows: list[int]):
        if not rows:
            return
        model = self.table.model()
        sel = QItemSelection()
        for r in rows:
            sel.select(model.index(r, LIB_COL_PLAY), model.index(r, LIB_COL_LAST))
        with self._selecting_itself():
            self.table.selectionModel().select(sel, QItemSelectionModel.SelectionFlag.Select)

    def _show_fill_progress(self, done: int, total: int):
        """The overlay's count, once the fill has run long enough to need one."""
        if time.perf_counter() - self.fill_started < PROGRESS_AFTER:
            return
        self.overlay.show_progress(
            (i18n.t("🌐 Listing the whole library: %s / %s titles")
             if self._whole_shown else
             i18n.t("📚 Listing the library: %s / %s titles"))
            % (f"{done:,}", f"{total:,}"), done, total)

    def _fill_done(self, entries: list[MusicEntry]):
        """The last step: the overlay goes, and a big fill is kept for hiding rows."""
        self.overlay.finish(covering=False)
        self.unwritten_picks = set()
        self._wanted_rows_arrived()
        if self.fill_meta is None:
            return
        src, sort, marked = self.fill_meta
        if len(entries) >= HIDE_MIN_ROWS:
            paths = [str(e.path) for e in entries]
            self.filled = Filled(src, sort, marked, entries, paths,
                                 {p: r for r, p in enumerate(paths)})

    def _fill_rows(self, entries: list[MusicEntry], first_row: int, now: float):
        """Write the rows through the model, as plain C++ items: an item handed
        to setItem keeps a Python wrapper alive per cell."""
        model = self.table.model()
        idx, put = model.index, model.setData
        display, user = Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.UserRole
        align, fg = Qt.ItemDataRole.TextAlignmentRole, Qt.ItemDataRole.ForegroundRole
        center = int(Qt.AlignmentFlag.AlignCenter)

        def cell(r, c, text, value=None, color=None):
            i = idx(r, c)
            put(i, text, display)
            if value is not None:
                put(i, value, user)
                put(i, center, align)
            if color is not None:
                put(i, color, fg)

        for r, e in enumerate(entries, first_row):
            i = idx(r, LIB_COL_PLAY)
            put(i, "▶", display)
            put(i, e.path, user)
            put(i, center, align)
            cell(r, LIB_COL_DANCE, self._dance_label(e))
            cell(r, LIB_COL_ARTIST, getattr(e, "tag_artist", None) or "")   # Artist sits LEFT of Title
            marked = self.marked and path_key(e.path) in self.marked
            cell(r, LIB_COL_TITLE, f"{self.DUPLICATE_MARK} {display_title(e)}" if marked
                 else display_title(e))
            cell(r, LIB_COL_BPM, str(e.bpm) if e.bpm else "", e.bpm or -1)
            secs = int(getattr(e, "duration", 0) or 0)
            cell(r, LIB_COL_LEN, fmt_track_secs(secs) if secs else "", secs)
            pop = e.popularity or 0
            cell(r, LIB_COL_POP, f"★{pop}" if pop else "✦", pop, C_POP_FG if pop else C_NEW_FG)
            cell(r, LIB_COL_CLASS, _classes_label(e))
            put(idx(r, LIB_COL_CLASS), center, align)
            ts = getattr(e, "added", None) or 0
            cell(r, LIB_COL_ADDED, file_time_text(ts, self._date_only), ts,
                 C_NEW_FG if ts and ts >= now - 90 * 86400 else None)   # new: last 3 months
            last = getattr(e, "last_played", None)
            cell(r, LIB_COL_LAST_PLAYED, str(last) if last else ("—" if not pop else "?"), last or 0,
                 None if last else C_NEW_FG)
            self._put_tag_cells(r, e)
            cell(r, LIB_COL_FILE, e.title or "")
            cell(r, LIB_COL_ALBUM, getattr(e, "tag_album", None) or "")
            cell(r, LIB_COL_COMMENT, getattr(e, "tag_comment", None) or "")
            plays = play_counts.count(e.path)
            cell(r, LIB_COL_PLAYS, str(plays) if plays else "", plays)
            created = getattr(e, "created", None)
            cell(r, LIB_COL_CREATED, file_time_text(created, self._date_only), created or 0)
            modified = getattr(e, "modified", None)
            cell(r, LIB_COL_MODIFIED, file_time_text(modified, self._date_only), modified or 0)
            year = getattr(e, "year", None)
            cell(r, LIB_COL_YEAR, str(year) if year else "", year or 0)
            mark = KID_COLUMN.mark(e.path)
            cell(r, LIB_COL_KIDS, mark, mark)

    def refresh_kid_marks(self, changed: set[str]):
        """Rewrite the 🧒 Kids cells of the titles whose fingerprint is in
        `changed`: a flag set by hand, or a lyrics run that ended. A reused
        fill (a filter) does not write its rows again, so it has to be told."""
        fp_of = KID_COLUMN.fp_of
        if not changed or fp_of is None:   # None: no window installed the lookup
            return
        model = self.table.model()
        for r, e in enumerate(self.row_entries[:self.table.rowCount()]):
            if fp_of(e.path) in changed:
                mark = KID_COLUMN.mark(e.path)
                model.setData(model.index(r, LIB_COL_KIDS), mark, Qt.ItemDataRole.DisplayRole)
                model.setData(model.index(r, LIB_COL_KIDS), mark, Qt.ItemDataRole.UserRole)

    def _rows_by_path_key(self) -> dict[str, list[int]]:
        """The rows of the last fill by `path_key`, built once per fill on first
        use. A row past `rowCount()` is not written yet."""
        if self.plays_rows is None:
            rows: dict[str, list[int]] = {}
            for r, e in enumerate(self.row_entries):
                rows.setdefault(path_key(e.path), []).append(r)
            self.plays_rows = rows
        return self.plays_rows

    def refresh_play_counts(self):
        """Rewrite the 🔁 Plays cells: a title has just played, or the counters
        were reset. Only the text changes, so no row is filled again.

        Only the titles whose count changed: walking all 54 000 rows of the
        whole library took 0.53 s, inside the play tick, for the one title
        that had just played."""
        counts = play_counts.counts()
        shown, self.plays_shown = self.plays_shown, counts
        changed = [k for k in counts.keys() | shown.keys()
                   if counts.get(k, 0) != shown.get(k, 0)]
        if not changed:
            return
        rows_of = self._rows_by_path_key()
        model = self.table.model()
        written = self.table.rowCount()
        for key in changed:
            plays = counts.get(key, 0)
            for r in rows_of.get(key, ()):
                if r >= written:
                    continue   # the chunked fill writes it with today's count
                i = model.index(r, LIB_COL_PLAYS)
                model.setData(i, str(plays) if plays else "", Qt.ItemDataRole.DisplayRole)
                model.setData(i, plays, Qt.ItemDataRole.UserRole)
