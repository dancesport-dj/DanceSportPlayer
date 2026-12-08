"""PlaylistTable find: step through titles or genres matching the find bar,
marking the hits and bringing each into view."""

from bisect import bisect_left
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtGui import (
    QColor,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
)

from gui.table.find_bar import FindBar
from gui.table.table_remove import TableRemoveMixin
from planner import i18n
from planner.generate.warmup import warmup_code
from planner.models import fold_text
from planner.terms import dance_name
from shared.columns import (
    COL_TITLE,
)
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object

# The find tint: the same warm amber the app flashes changed rows with, so a
# row that a search found reads as found wherever it appears.
C_FIND_BG = QColor(255, 236, 160)


def _loose(text: str) -> str:
    """The comparison form of a search term: lower case, accents folded away and
    every separator dropped, so 'Cha-Cha', 'chacha' and 'cha cha' are one word.
    Letters of any script are kept, only punctuation and spaces go."""
    return "".join(ch for ch in fold_text(str(text or "")) if ch.isalnum())


class TableFindMixin(TableRemoveMixin):
    """The find bar of a PlaylistTable: matches marked and stepped through."""

    def _search_title(self):
        """Ctrl+F: the 🔍 find bar over this list; it keeps its last search."""
        if self.find_bar is None:
            self.find_bar = FindBar(self)
            self.find_bar.stepped.connect(self._find_step)
            self.find_bar.edited.connect(lambda: self._find_step(1, jump=False))
            self.find_bar.dismissed.connect(self._close_find)
        elif self.find_bar.isVisible():
            self.find_bar.dismiss()     # Ctrl+F again closes it
            return
        self.find_bar.open()

    def _close_find(self) -> None:
        """The bar went: so do its tint and the stepping run; the keyboard is back
        on the list, on the row it found."""
        self.last_find_query = None
        self._clear_find_marks()
        self.setFocus()

    def _find_step(self, step: int, jump: bool = True) -> None:
        """Find what the bar holds: a title and/or a genre, `step` 1 forward, -1 back.

        A title steps to the next matching song row and tints every match, so
        the operator sees the whole set at once (tag title and file name count
        too). A fresh search always lands on the FIRST match, or going back on
        the last, whatever row the list happened to sit on; running the same
        search again steps on, wrapping around. Punctuation does not matter: 'chacha'
        finds a 'Cha-Cha'. A title search that finds no title falls through to
        the dance / genre - 'CC' names a dance, not a title - and a genre
        highlights ALL its matches at once, every Paso Doble of a party list,
        say. With both filled, the genre narrows the rows the title steps
        through.

        `jump` False is typing: it only tints the matches, with no toast, no
        stepping and no jump; Enter (jump True) then goes to the match."""
        bar = self.find_bar
        assert bar is not None   # the bar's own signals run this
        text = bar.title()
        genre = bar.genre()
        query = (text, genre)
        # The same search again walks on to the next match; any other starts at
        # the top of its set - the current row is no head start, it is only
        # where the operator happened to look before.
        repeat = jump and query == self.last_find_query
        if jump:
            self.last_find_query = query
        matches = self._genre_match_rows(genre) if genre else []
        if genre and not matches:
            self._clear_find_marks()
            if jump:
                show_toast(self, i18n.t("🔍  No title of “%s” in this list") % genre)
            return
        if not text:
            if not genre:
                self._clear_find_marks()
                return
            hits = matches            # every match of the genre at once
        else:
            pool = matches if genre else self.row_meta.song_rows()
            hits = self._title_match_rows(text, pool)
            if not hits and not genre:
                # No title carries the term: it may name a dance instead, so
                # 'CC' or 'chacha' finds the Cha-Chas from either field.
                hits = self._genre_match_rows(text)
        if not hits:
            self._clear_find_marks()
            if jump:
                show_toast(self, i18n.t("🔍  No title matching “%s”") % text)
            return
        self._mark_find_rows(hits)
        if not jump:
            return
        order = hits if step > 0 else hits[::-1]
        if repeat:
            # Past the end of the set `order` itself is the way round.
            cur = self.currentRow()
            order = [r for r in order if (r - cur) * step > 0] or order
        self._focus_row(order[0], focus=False)   # the cursor stays in the bar

    def _title_match_rows(self, query: str, pool) -> list[int]:
        """The song rows of `pool` whose title matches `query`, in row order.

        Case, accents and punctuation are ignored, so 'chacha' finds 'Cha-Cha'
        and 'cha cha' finds it too."""
        term = _loose(query)
        if not term:
            return []
        rows = []
        for r in pool:
            meta = self.row_meta[r]
            entry = meta.entry if meta else None
            if entry is None:
                continue
            hay = " ".join(filter(None, [
                entry.title or "",
                getattr(entry, "tag_title", "") or "",
                Path(entry.path).name if getattr(entry, "path", None) else "",
            ]))
            if term in _loose(hay):
                rows.append(r)
        return rows

    def _genre_match_rows(self, query: str) -> list[int]:
        """The song rows whose dance matches `query`: its code, its full name, the
        social genre label or the plain genre tag. Matching is accent-, case- and
        punctuation-insensitive, so 'paso', 'Paso Doble', 'PD' and 'chacha' all
        find their dance."""
        term = _loose(query)
        rows = []
        for r in self.row_meta.song_rows():
            meta = self.row_meta[r]
            entry = meta.entry
            if entry is None or not term:
                continue
            code = warmup_code(entry)
            hay = [meta.dance, entry.dance, code,
                   getattr(entry, "other_genre", None),
                   getattr(entry, "tag_genre", None)]
            hay += [dance_name(c, c) for c in (meta.dance, entry.dance, code) if c]
            if any(term in _loose(str(t)) for t in hay if t):
                rows.append(r)
        return rows

    def _mark_find_rows(self, rows) -> None:
        """Tint every row a find matched in the search amber, remembering the
        backgrounds to put back when the next find runs. The rows are tinted
        rather than selected, so all findings stay visible at once."""
        self._clear_find_marks()
        rows = [r for r in rows if 0 <= r < self.rowCount()]
        for r in rows:
            for c in range(self.columnCount()):
                it = self.item(r, c)
                if it is None:
                    continue
                self.find_saved[(r, c)] = it.background()
                it.setBackground(C_FIND_BG)
        self.find_rows = rows

    def _clear_find_marks(self) -> None:
        """Take the last find's amber back off the rows it tinted."""
        for (r, c), brush in self.find_saved.items():
            it = self.item(r, c)
            if it is not None:
                it.setBackground(brush)
        self.find_saved.clear()
        self.find_rows = []

    def _find_rows_removed(self, removed) -> None:
        """Rows `removed` (their indexes before the removal) are about to go:
        forget their saved colours, and move the rest of the find, keys and
        found rows, up with the rows that stay. The matches that stay keep
        their tint, and the next find takes it back off the right cells."""
        gone = set(removed)
        in_order = sorted(gone)

        def moved(r: int) -> int:
            return r - bisect_left(in_order, r)
        self.find_saved = {(moved(r), c): brush for (r, c), brush in self.find_saved.items()
                           if r not in gone}
        self.find_rows = [moved(r) for r in self.find_rows if r not in gone]

    def _drop_find_marks(self) -> None:
        """Forget the find tint without restoring it: the rows are being rebuilt."""
        self.find_saved.clear()
        self.find_rows = []

    def _focus_row(self, row: int, focus: bool = True):
        """Select, centre-scroll and focus `row` so a found / targeted song stands out.

        `focus=False` leaves the keyboard focus where it is: a re-render that puts
        the selection back on the same song must not pull focus over from whatever
        deck the user was working in."""
        item = self.item(row, COL_TITLE)
        if item is not None:
            self.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtCenter)
        self.clearSelection()
        self.setCurrentCell(row, COL_TITLE)
        self.selectRow(row)
        if focus:
            self.setFocus()
