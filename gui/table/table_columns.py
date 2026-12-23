"""A playlist table's columns: which are shown, their widths, the column
menu, short or full dance names, and the Nb. gutter that numbers the titles.
The title column takes the width nobody claimed.

Mixin of PlaylistTable, split off gui/table/playlist_table.py.
"""
from typing import TYPE_CHECKING

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QMenu

from gui.common import DANCE_SHORT, add_custom_mapping_action
from gui.table.number_gutter import NB_COL, NumberGutter
from planner.generate.warmup import warmup_code
from planner.playing import play_counts
from planner.terms import dance_name, genre_name, genre_short
from shared.columns import (
    COL_ALBUM,
    COL_DANCE,
    COL_LEN,
    COL_PLAY,
    COL_RATING,
    COL_REGEN,
    COL_TITLE,
    N_COLS,
)

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object



class TableColumnsMixin(PlaylistTableHost):
    """Shown and hidden columns, their widths and menu, and the Nb. gutter."""

    gutter: NumberGutter   # built by PlaylistTable

    # Readable names for the three columns whose caption is a glyph — a tick list
    # reading "▶ / ⏱ / ↺" says nothing about what would disappear.
    COL_MENU_NAMES = {COL_PLAY: "▶  Play", COL_LEN: "⏱  Length",
                       COL_RATING: "★  Rating", COL_REGEN: "↺  Regenerate"}

    # Whole captions, not the bare noun: the noun on its own cannot be a
    # catalog key, and glueing one into a sentence is how the German would go
    # wrong the first time a kind is added whose article is not "jeder".
    KIND_HEADS = {"wishlist": "Columns in every wishlist",
                   "party": "Columns in every party list"}

    # The left-to-right order a list starts with. The column numbers stay what
    # they are (saved ticks and widths use them); only the header shows Album
    # beside Title, so a ticked-on Album reads Artist · Title · Album.
    DEFAULT_ORDER = [c for c in range(N_COLS) if c != COL_ALBUM]
    DEFAULT_ORDER.insert(DEFAULT_ORDER.index(COL_TITLE) + 1, COL_ALBUM)

    def column_order(self) -> list[int]:
        """The column numbers from left to right, as the header shows them."""
        hh = self.horizontalHeader()
        return [hh.logicalIndex(v) for v in range(hh.count())]

    def set_column_order(self, order):
        """Show the columns in a saved order. One that does not name every
        column exactly once (saved before a column was added) is ignored.
        JSON may hand the numbers back as strings."""
        try:
            order = [int(c) for c in order]
        except (TypeError, ValueError):
            return
        if sorted(order) != list(range(N_COLS)):
            return
        hh = self.horizontalHeader()
        hh.blockSignals(True)       # our own doing, not a drag: don't re-save
        try:
            for visual, logical in enumerate(order):
                cur = hh.visualIndex(logical)
                if cur != visual:
                    hh.moveSection(cur, visual)
        finally:
            hh.blockSignals(False)
        self._replace_header_texts()

    def _on_section_moved(self, *_args):
        """A header was dragged to a new place: move every header row's label to
        the new left edge, then tell the window, which keeps the order for every
        list of this kind. Every column is free to move, Dance included."""
        self._replace_header_texts()
        if self.order_cb:
            self.order_cb(self.list_kind, self.column_order())

    def _replace_header_texts(self):
        """Every header row's label sits in whichever column is leftmost; after a
        column drag that is a different one, so let each header re-place itself."""
        for row in (*getattr(self, "hdr_base_text", {}),
                    *getattr(self, "hdr_plain_text", {})):
            self._set_header_text(row)

    def set_column_order_callback(self, cb):
        """`cb(kind, order)` when the user has dragged a column elsewhere."""
        self.order_cb = cb

    def _fill_title_column(self):
        """Give Title whatever width the other columns leave over.

        What `Stretch` used to do, minus the part that made Title the one column
        the user could not drag. Runs on a table resize and after a neighbour is
        dragged, so there is never an empty gap on the right."""
        if self.filling or self.isColumnHidden(COL_TITLE):
            return
        others = sum(self.columnWidth(c) for c in range(N_COLS)
                     if c != COL_TITLE and not self.isColumnHidden(c))
        want = self.viewport().width() - others
        self.filling = True
        try:
            self.setColumnWidth(
                COL_TITLE, max(self.horizontalHeader().minimumSectionSize(), want))
        finally:
            self.filling = False

    def _on_section_resized(self, idx: int, _old: int, _new: int):
        """A dragged column takes its width from Title, not from the window."""
        if idx == COL_TITLE or self.filling:
            return
        self._fill_title_column()
        # A drag arrives a pixel at a time; save once when it comes to rest.
        self.width_timer.start()

    def notify_widths(self):
        if self.widths_cb:
            self.widths_cb(self.list_kind, self.column_widths())

    def _notify_dance_names(self):
        if self.dance_cb:
            self.dance_cb(self.list_kind, self._short_dances)

    def set_dance_names_callback(self, cb):
        """`cb(kind, short)` when the Dance column is switched between the full
        name and the short code."""
        self.dance_cb = cb

    def _dance_label(self, dance: str) -> str:
        """What the Dance column says for a dance code: the full name, or the
        Σ line's short one when the user has asked for it."""
        if self._short_dances:
            return DANCE_SHORT.get(dance, dance)
        return dance_name(dance, dance)

    def _dance_cell_text(self, meta) -> str:
        """The Dance cell of a song row: the row's dance, and where that cannot
        be determined the track's own genre - the social label, else the plain
        genre tag. So a Boogie Woogie or an unrecognised genre is never blank.

        A grid slot keeps the dance it was planned for; only a row without one
        falls back to what the file says."""
        label = self._dance_label(meta.dance)
        if label:
            return label
        entry = meta.entry
        if entry is None:
            return ""
        code = warmup_code(entry)
        if code:
            return self._dance_label(code)
        fallback = entry.other_genre or entry.tag_genre or ""
        return genre_short(fallback) if self._short_dances else genre_name(fallback)

    def short_dances(self) -> bool:
        return self._short_dances

    def set_short_dances(self, on: bool):
        """Write the Dance column short ("LW", "SB") or in full. Rewrites the
        rows that are already there; the dance HEADER rows keep the full name,
        they span the table and have the room."""
        on = bool(on)
        if on == self._short_dances:
            return
        self._short_dances = on
        for row, meta in enumerate(self.row_meta):
            # A header row carries no dance of its own, and a stacked backup's
            # Dance cell is deliberately blank.
            if meta is None or meta.backup:
                continue
            item = self.item(row, COL_DANCE)
            if item is not None:
                item.setText(self._dance_cell_text(meta))

    def set_columns_callback(self, cb):
        """`cb(kind, hidden_columns)` whenever a tick changes — the window saves it
        and applies it to every other list of the same kind."""
        self.columns_cb = cb

    def set_rating_callback(self, cb):
        """`cb(entry, stars)` when a ★ is clicked — 0 stars = take the rating back."""
        self.rating_cb = cb

    def _on_star_clicked(self, index, stars: int):
        entry = self.row_meta.entry_at(index.row())
        if entry is not None and self.rating_cb is not None:
            self.rating_cb(entry, stars)

    def set_play_counts_callback(self, cb):
        """`cb()` when the header menu resets the 🔁 play counters."""
        self.play_counts_cb = cb

    def set_played_reset_callback(self, cb):
        """`cb()` when the header menu takes the grey off the played titles."""
        self.played_reset_cb = cb

    def set_widths_callback(self, cb):
        """`cb(kind, widths)` when the user has finished dragging a handle."""
        self.widths_cb = cb

    def column_widths(self) -> dict[int, int]:
        """Every column's width except Title's, which is the leftover and is
        recomputed on each resize. A hidden column reports the width it had, not
        the 0 Qt gives a hidden section."""
        widths = {c: (self.col_width.get(c, 0) if self.isColumnHidden(c)
                      else self.columnWidth(c))
                  for c in range(N_COLS) if c != COL_TITLE}
        if self.gutter.user_width is not None:
            widths[NB_COL] = self.gutter.user_width
        return widths

    def set_column_widths(self, widths):
        """Apply saved widths. JSON has no integer keys, so string ones count.
        What is not a number (a damaged settings file) is left out."""
        self.filling = True          # our own doing, not a drag: don't re-save
        nb_width = None
        try:
            for key, saved in (widths.items() if isinstance(widths, dict) else ()):
                try:
                    c, w = int(key), int(saved)
                except (TypeError, ValueError, OverflowError):
                    continue
                if c == NB_COL:
                    nb_width = w
                if c == COL_TITLE or not 0 <= c < N_COLS or w <= 0:
                    continue
                if self.isColumnHidden(c):
                    self.col_width[c] = w
                else:
                    self.setColumnWidth(c, w)
        finally:
            self.filling = False
        self.set_nb_width(nb_width)
        self._fill_title_column()

    def hidden_columns(self) -> list[int]:
        return [c for c in range(N_COLS) if self.isColumnHidden(c)]

    def set_hidden_columns(self, cols):
        """Show exactly the columns not in `cols`. Title is never put away — a row
        without it cannot be told from any other."""
        want = {int(c) for c in cols if int(c) != COL_TITLE}
        for c in range(N_COLS):
            hidden = self.isColumnHidden(c)
            if c in want and not hidden:
                self.col_width[c] = self.columnWidth(c)
                self.setColumnHidden(c, True)
            elif hidden and c not in want:
                self.setColumnHidden(c, False)
                w = self.col_width.pop(c, 0)
                if w:
                    self.setColumnWidth(c, w)
        self._fill_title_column()

    def build_column_menu(self) -> QMenu:
        """The right-click tick list of the header."""
        menu = QMenu(self)
        head = menu.addAction(self.KIND_HEADS.get(
            self.list_kind, "Columns in every playlist"))
        head.setEnabled(False)
        menu.addSeparator()
        for c in range(N_COLS):
            if c == COL_TITLE:
                continue
            item = self.horizontalHeaderItem(c)
            act = menu.addAction(self.COL_MENU_NAMES.get(
                c, item.text() if item else str(c)))
            act.setCheckable(True)
            act.setChecked(not self.isColumnHidden(c))
            act.setData(c)
            act.triggered.connect(lambda on, col=c: self._toggle_column(col, on))
        menu.addSeparator()
        # Not a column but the same kind of choice: how much room the Dance
        # column needs. Carries no data(), which is how a column tick is told
        # apart from it.
        short = menu.addAction("Short dance names  (LW, SB)")
        short.setCheckable(True)
        short.setChecked(self._short_dances)
        short.triggered.connect(self._toggle_short_dances)
        cb = self.play_counts_cb
        if cb is not None:
            reset = menu.addAction("Reset the play counters")
            reset.setEnabled(play_counts.any_counted())
            reset.triggered.connect(lambda: cb())
        played_cb = self.played_reset_cb
        if played_cb is not None:
            played = menu.addAction("Reset the played titles (grey)")
            played.setEnabled(bool(self.played_paths))
            played.triggered.connect(lambda: played_cb())
        add_custom_mapping_action(menu, self)
        return menu

    def _toggle_short_dances(self, on: bool):
        self.set_short_dances(on)
        self._notify_dance_names()

    def _toggle_column(self, col: int, on: bool):
        hidden = set(self.hidden_columns())
        if on:
            hidden.discard(col)
        else:
            hidden.add(col)
        self.set_hidden_columns(sorted(hidden))
        if self.columns_cb:
            self.columns_cb(self.list_kind, self.hidden_columns())

    def _show_column_menu(self, pos: QPoint):
        self.build_column_menu().exec(self.horizontalHeader().mapToGlobal(pos))

    def set_numbered(self, on: bool):
        """Show or hide the Nb. column of the 🔢 Numbers view."""
        self.numbered = on
        self.gutter.set_shown(on)

    def nb_width(self) -> int:
        """The Nb. column's width: the user's, or what the highest number needs."""
        return self.gutter.width()

    def set_nb_width(self, width: int | None):
        """The user's Nb. width; None hands it back to the counter."""
        self.gutter.set_width(width)

    def updateGeometries(self):
        gutter = getattr(self, "gutter", None)
        if gutter is None:           # still being built
            super().updateGeometries()
            return
        gutter.fit_header()
        super().updateGeometries()
        gutter.place()

    def song_number_label(self, row: int) -> str:
        """The Nb. text of a table row: the title's place in the list, counted
        from 1, or blank for a header / empty slot."""
        songs = self.row_meta.song_rows()
        try:
            return str(songs.index(row) + 1)
        except ValueError:
            return ""
