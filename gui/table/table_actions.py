"""PlaylistTable keyboard shortcuts and the row actions they share with the menu.

Mixin of PlaylistTable — extracted 1:1 from gui/table/playlist_table.py in the
big-module split; behaviour unchanged. The right-click menu itself is a mixin
of its own, in gui/table/table_menu.py."""
import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    Qt,
)
from PySide6.QtGui import (
    QColor,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
)

from gui.common import (
    display_title,
    row_stripe,
)
from gui.table.table_drop_resolve import TableDropResolveMixin
from gui.table.table_find import TableFindMixin
from planner import i18n
from planner.generate.warmup import WARMUP_ORDER, warmup_code
from planner.lyrics.kids import KID_COLUMN
from planner.models import DANCE_NAMES, MusicEntry
from planner.music.audio_cache import path_case_key
from planner.playing import play_counts
from planner.terms import dance_name, genre_name
from shared import ask
from shared.columns import (
    COL_ALBUM,
    COL_ARTIST,
    COL_BPM,
    COL_CLASS,
    COL_COMMENT,
    COL_CUSTOM,
    COL_DANCE,
    COL_FILE,
    COL_KIDS,
    COL_LEN,
    COL_PLAYS,
    COL_POP,
    COL_RATING,
    COL_TITLE,
)
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.decks.running_order import Row
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object

# `PlaylistTable` is late-bound into this module by gui.table.playlist_table after
# the class is defined (a top-level import would be circular): the methods
# here isinstance-check drag sources against it at call time.
PlaylistTable = None

log = logging.getLogger("dancesport.gui.table_actions")


def _dance_sort_key(e):
    """Sort key for the dance-column sort: Standard, then Latin, then the social
    dances (Discofox, Salsa, …) in running order, then any other genre —
    alphabetically by name, then by title.

    A social track carries no competition dance; its genre sits in `other_genre`,
    so the code comes from `warmup_code`. Keyed on `e.dance` alone, every social
    track shared one blank rank and the dances came out mixed, sorted by title."""
    code = warmup_code(e) or ""
    rank = WARMUP_ORDER.get(code, len(WARMUP_ORDER))
    name = DANCE_NAMES.get(code) or getattr(e, "other_genre", None) or code
    return (rank, name.lower(), (e.title or "").lower())


class TableActionsMixin(TableFindMixin, TableDropResolveMixin):
    """User-action concern: every keyboard shortcut of the grid and the row
    actions (replace, mark, remove, …) the right-click menu shares with it."""

    space_at = 0.0   # when Space last played/stopped — a quick second tap is the same press

    # ── Selection ──────────────────────────────────────────────────────────────

    def _selected_song_rows(self) -> list[int]:
        """The selected rows that hold a title, top to bottom."""
        selected = {ix.row() for ix in self.selectedIndexes()}
        return [r for r in self.row_meta.song_rows() if r in selected]

    def _swap_rows(self) -> list[int]:
        """The selected rows ⇅ Swap may take. On a deck only its heat slots: a
        ↳ backup row carries its primary's slot, as in a drag."""
        rows = self._selected_song_rows()
        if self.warmup:
            return rows
        return [r for r in rows if not self.row_meta[r].backup]

    def _two_songs_selected(self) -> bool:
        """Exactly two titles selected on a deck, an Eintanzen or party list or
        a running order: what ⇅ Swap needs. A wishlist and a free-order deck
        have no dance slots; they reorder by drag."""
        return ((self.warmup or not self.flat_mode)
                and len(self._swap_rows()) == 2)

    def _swap_dance(self, row: int) -> str:
        """The dance a row's place is for: a deck's slot names it, a list's
        title carries it."""
        meta = self.row_meta[row]
        return (meta.dance if not self.warmup else warmup_code(meta.entry)) or ""

    def _swappable_pair(self) -> tuple[int, int] | None:
        """The two selected rows when ⇅ Swap may change their places: both
        hold the same dance, so every round keeps its dances. None otherwise."""
        if not self._two_songs_selected():
            return None
        a, b = self._swap_rows()
        dance = self._swap_dance(a)
        if not dance or dance != self._swap_dance(b):
            return None
        return a, b

    def _swap_selected(self):
        """⇅ Swap (context menu, Alt+S): the two selected titles change places.
        Anything but two titles of one dance gets a dialog that says why not."""
        if not self._two_songs_selected():
            ask.inform(
                self, "Swap titles",
                "Select exactly two titles of the same dance to swap them.")
            return
        pair = self._swappable_pair()
        if pair is None:
            def label(row):
                e = self.row_meta[row].entry
                name = (dance_name(self._swap_dance(row))
                        or genre_name(e.other_genre) or "?")
                return f"„{e.title}“ ({name})"

            a, b = self._swap_rows()
            ask.warn(
                self, "Swap titles",
                i18n.t("%s and %s are different dances.\n\n"
                       "Only titles of the same dance can swap places, so every round "
                       "keeps its dances.") % (label(a), label(b)))
            return
        if not self.warmup:
            self._move_or_swap_rows(*pair)      # a deck: the slots, as a drag does
            return
        if self.player_list:
            self._swap_rounds(*pair)
        self._swap_song_rows(*pair)

    def _swap_rounds(self, a: int, b: int) -> None:
        """A running order's strips follow the tracks' paths: the two titles
        trade rounds too, so each strip stays where it was."""
        sections = self.player_sections
        pa, pb = (str(self.row_meta[r].entry.path) for r in (a, b))
        ra, rb = sections.pop(pa, None), sections.pop(pb, None)
        if rb is not None:
            sections[pa] = rb
        if ra is not None:
            sections[pb] = ra


    # ── Keyboard shortcuts ─────────────────────────────────────────────────────

    def selected_song_row(self) -> tuple[int, Path | None]:
        """Return (row, path) of the first selected row that holds a real song,
        or (-1, None) if the selection is a header/empty row."""
        rows: list[int] = []
        sm = self.selectionModel()
        if sm:
            rows = [idx.row() for idx in sm.selectedRows()]
        if not rows and self.currentRow() >= 0:
            rows = [self.currentRow()]
        for r in rows:
            if 0 <= r < len(self.row_meta) and self.row_meta[r]:
                entry = self.row_meta[r].entry
                if entry is not None:
                    return r, entry.path
        return -1, None

    def _marks_allowed(self) -> bool:
        """May this deck carry 🔁 "potential replace" marks?

        Both modes that let the operator rearrange the list themselves: the
        dynamic grid and the free running order. Noting "this one should go" is
        the same job in either — you are looking at the evening as it will be
        played and flagging what to come back to. A static grid is excluded
        because it is planned output, not a working list.
        """
        return bool(self.dynamic or self.plays_flat())

    def is_row_marked(self, row: int) -> bool:
        """True when this row's song is flagged 'for potential replace'."""
        if 0 <= row < len(self.row_meta) and self.row_meta[row]:
            e = self.row_meta[row].entry
            return bool(e is not None and getattr(e, "path", None)
                        and str(e.path) in self.marked_paths)
        return False

    def is_row_pinned(self, row: int) -> bool:
        """True when this row's title is 📌 pinned (sits out the re-rolls)."""
        if 0 <= row < len(self.row_meta) and self.row_meta[row]:
            e = self.row_meta[row].entry
            return bool(e is not None and getattr(e, "path", None)
                        and str(e.path) in self.pinned_paths)
        return False

    def _toggle_pin(self, rows) -> bool:
        """📌 Pin or unpin the titles in `rows` (slots of a round only), keyed by
        path like the 🔁 marks. If any of them is unpinned, pin them all;
        otherwise unpin them all."""
        paths = []
        for r in rows:
            if 0 <= r < len(self.row_meta) and self.row_meta[r]:
                m = self.row_meta[r]
                if (m.entry is not None and getattr(m.entry, "path", None)
                        and m.round_name and not m.theme):
                    paths.append(str(m.entry.path))
        if not paths:
            return False
        pinning = any(p not in self.pinned_paths for p in paths)
        if pinning:
            self.pinned_paths.update(paths)
        else:
            self.pinned_paths.difference_update(paths)
        affected = set(paths)
        for r in range(min(self.rowCount(), len(self.row_meta))):
            m = self.row_meta[r]
            if m and m.entry is not None and str(getattr(m.entry, "path", "")) in affected:
                self._refill_row(r, m)
        n = len(affected)
        if pinning:
            show_toast(self, (i18n.t("📌  Pinned %d title — the round's ↻ keeps it") if n == 1
                               else i18n.t("📌  Pinned %d titles — the round's ↻ keeps them")) % n)
        else:
            show_toast(self, (i18n.t("📌  Unpinned %d title") if n == 1
                               else i18n.t("📌  Unpinned %d titles")) % n)
        self.notify_changed()
        return True

    def _row_base_bg(self, row: int, meta: Row | None) -> QColor:
        """The row's normal (unmarked) background — heat-parity alternating colour.
        A running-order or wishlist row has no heat (its h_idx stays 0): it
        alternates by its place among the songs, as its first fill did."""
        if meta is None:
            parity = row
        elif meta.warmup or meta.theme:
            parity = sum(1 for m in self.row_meta.rows[:row] if m is not None)
        else:
            parity = meta.h_idx
        return row_stripe(parity)

    def _refill_row(self, row: int, meta: Row):
        """Re-render one song row (picks up its current mark state), restoring the ■
        marker if it's the row that's currently playing (a fresh fill resets it to ▶)."""
        self.fill_song_row(row, meta, self._row_base_bg(row, meta))
        if row == self.current_play_row:
            self.sync_play_glyph()

    def _toggle_mark(self, rows) -> bool:
        """Toggle the 'potential replace' mark on the songs in `rows`. Marks are keyed
        by file path (so they survive re-renders and span every slot a track sits in).
        If any targeted song is unmarked, mark them all; otherwise unmark them all."""
        paths = []
        for r in rows:
            if 0 <= r < len(self.row_meta) and self.row_meta[r]:
                e = self.row_meta[r].entry
                if e is not None and getattr(e, "path", None):
                    paths.append(str(e.path))
        if not paths:
            return False
        marking = any(p not in self.marked_paths for p in paths)
        if marking:
            self.marked_paths.update(paths)
        else:
            for p in paths:
                self.marked_paths.discard(p)
        affected = set(paths)
        for r in range(min(self.rowCount(), len(self.row_meta))):
            m = self.row_meta[r]
            if m and m.entry is not None and str(getattr(m.entry, "path", "")) in affected:
                self._refill_row(r, m)
        n = len(affected)
        if marking:
            show_toast(self, (i18n.t("🔁  Marked %d track for replace") if n == 1
                               else i18n.t("🔁  Marked %d tracks for replace")) % n)
        else:
            show_toast(self, (i18n.t("🔁  Unmarked %d track") if n == 1
                               else i18n.t("🔁  Unmarked %d tracks")) % n)
        self.notify_changed()
        return True

    def _reset_all_marks(self):
        """Clear every 'potential replace' mark in this playlist."""
        if not self.marked_paths:
            return
        cleared = self.marked_paths
        self.marked_paths = set()
        for r in range(min(self.rowCount(), len(self.row_meta))):
            m = self.row_meta[r]
            if m and m.entry is not None and str(getattr(m.entry, "path", "")) in cleared:
                self._refill_row(r, m)
        show_toast(self, "🔁  Cleared all replacement marks")
        self.notify_changed()

    def _play_selected_by_key(self, row: int, path) -> None:
        """Space / Enter on the selected title: start it, after the time-marker
        question when it has one."""
        if self._start_refused(row, path):
            return
        # A double tap is one press: the second would stop the title
        # the first just started (still loading, so it looked idle).
        now = time.monotonic()
        if now - self.space_at >= QApplication.doubleClickInterval() / 1000:
            self.space_at = now
            if self.confirm_marked_start(row, path):
                self.on_play_click(row, path)

    def keyPressEvent(self, event):
        """Space / Enter: play/stop the selected song.  Ctrl+←/→: seek ∓30 s.
        Ctrl+F: find a title in this list.
        Ctrl+R / Ctrl+N: re-roll (regenerate) the selected song.
        Alt+S: swap the two selected titles of one dance (not on a wishlist).
        Alt+End: send the selected titles to the end of the list.
        Ctrl+M / Ctrl+1: mark/unmark for potential replace (dynamic + free order).
        Ctrl+Del: remove the whole heat (dynamic decks)."""
        key = event.key()
        mods = event.modifiers()
        # A held key repeats at the system rate, and every action below is either a
        # toggle or throws something away: held Space plays/stops/plays, a held
        # Ctrl+R re-rolls the same song over and over, a held Del keeps clearing.
        # Only the ∓30 s seek is meant to repeat — holding it to run through a song
        # is the point. Everything else goes to the base class, which is what makes
        # a held arrow key still scroll the list.
        if event.isAutoRepeat() and not (
                key in (Qt.Key.Key_Left, Qt.Key.Key_Right)
                and (mods & Qt.KeyboardModifier.ControlModifier)):
            super().keyPressEvent(event)
            self._scroll_to_cursor_after(key)
            return
        if (key == Qt.Key.Key_Escape and self.find_bar is not None
                and self.find_bar.isVisible()):
            self.find_bar.dismiss()     # Esc closes the bar from the list too
            event.accept()
            return
        if (key == Qt.Key.Key_X and (mods & Qt.KeyboardModifier.ControlModifier)
                and self.find_bar is not None and self.find_bar.isVisible()):
            self.find_bar.clearFields()     # Ctrl+X from the list clears the search
            event.accept()
            return
        if self._menu_key(key, mods):
            event.accept()
            return
        # Enter too: in Playing mode the window keeps Space for the player's
        # play / pause in the list playing, and Enter still starts the selection.
        if ((key == Qt.Key.Key_Space and mods == Qt.KeyboardModifier.NoModifier)
                or (key in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                    and mods in (Qt.KeyboardModifier.NoModifier,
                                 Qt.KeyboardModifier.KeypadModifier))):
            row, path = self.selected_song_row()
            if row >= 0:
                self._play_selected_by_key(row, path)
                event.accept()
                return
        elif (key in (Qt.Key.Key_R, Qt.Key.Key_N)
              and (mods & Qt.KeyboardModifier.ControlModifier)):
            row, _ = self.selected_song_row()
            if row >= 0:
                self._regen(row)
                event.accept()
                return
        elif (key == Qt.Key.Key_S and mods == Qt.KeyboardModifier.AltModifier
              and (self.warmup or not self.flat_mode)):
            self._swap_selected()
            event.accept()
            return
        elif (key in (Qt.Key.Key_Left, Qt.Key.Key_Right)
              and (mods & Qt.KeyboardModifier.ControlModifier)):
            if self.seek_cb:
                self.seek_cb(-30000 if key == Qt.Key.Key_Left else 30000)
                event.accept()
                return
        elif (key in (Qt.Key.Key_M, Qt.Key.Key_1)
              and (mods & Qt.KeyboardModifier.ControlModifier)
              and self._marks_allowed()):
            # Ctrl+M / Ctrl+1: toggle the orange "potential replace" mark on the
            # selected song row(s). Same combo again unmarks.
            rows = {ix.row() for ix in self.selectedIndexes()}
            if not rows and self.currentRow() >= 0:
                rows = {self.currentRow()}
            if self._toggle_mark(rows):
                event.accept()
                return
        elif (key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace)
              and (mods & Qt.KeyboardModifier.ControlModifier)
              and self.dynamic):
            if self._remove_heat_under_cursor():
                event.accept()
                return
        elif (key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace)
              and mods in (Qt.KeyboardModifier.NoModifier,
                           Qt.KeyboardModifier.KeypadModifier)):
            has_sel = bool(self.selectedIndexes())
            # Selecting EVERY song (e.g. Ctrl+A) then Del = empty the whole list,
            # same as Del on the header — wiping it back to blank (after a confirm).
            if has_sel and self._all_songs_selected():
                if self.clear_entire():
                    event.accept()
                    return
            elif self.flat_mode:
                # Wishlist: Del on selected rows removes them; Del with nothing
                # selected (header focused) clears the WHOLE wishlist (after a confirm).
                if (self._remove_selected_rows() if has_sel else self.clear_entire()):
                    event.accept()
                    return
            else:
                # Deck: Del on selected rows empties those heat slots (slot stays as
                # "⚠ No song found"); Del with nothing selected (header focused) wipes
                # the ENTIRE playlist back to a blank/white table (after a confirm).
                if (self._clear_selected_slots() if has_sel else self.clear_entire()):
                    event.accept()
                    return
        super().keyPressEvent(event)
        self._scroll_to_cursor_after(key)

    CURSOR_KEYS = (Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_PageUp,
                    Qt.Key.Key_PageDown, Qt.Key.Key_Home, Qt.Key.Key_End)

    def _scroll_to_cursor_after(self, key) -> None:
        """Bring the cursor row into view after a navigation key. Qt's own
        follow-the-cursor scroll hangs on `autoScroll`, which is off here (our
        drag auto-scroll is the only one), so without this the selection walks
        out of the visible part of the list on Up/Down/PageUp/PageDown/Home/End.
        Only these keys: a selection set from code must not move the view."""
        if key not in self.CURSOR_KEYS:
            return
        item = self.currentItem()
        if item is not None:
            self.scrollToItem(item, QAbstractItemView.ScrollHint.EnsureVisible)

    def _remove_heat_under_cursor(self) -> bool:
        """True when Ctrl+Del took something away."""
        # Ctrl+Del: remove the whole heat under the cursor (dynamic decks only —
        # static strategies have a fixed heat grid). On a '↳ backup N' row only
        # that backup goes.
        row = self.currentRow()
        if 0 <= row < len(self.row_meta):
            m = self.row_meta[row]
            if m and m.round_name:
                if m.backup:
                    self._remove_dynamic_backup(row)
                else:
                    self._remove_dynamic_heat(row)
                return True
        return False

    def _all_songs_selected(self) -> bool:
        """True when every song (entry-bearing row) in the list is currently selected
        — so Del should empty the whole list, not just clear those slots. False when
        the list holds no songs at all (nothing to empty)."""
        song_rows = set(self.row_meta.song_rows())
        if not song_rows:
            return False
        sel = {ix.row() for ix in self.selectedIndexes()}
        return song_rows <= sel

    def _remove_selected_rows(self) -> bool:
        """Wishlist helper: drop every selected song row. Returns True if any went."""
        return self.remove_rows({ix.row() for ix in self.selectedIndexes()},
                                 select_after=True)


    def _apply_song_reorder(self, order: list[int], select=None) -> bool:
        """Re-order a reorderable list (wishlist / warm-up) IN PLACE: only the song
        rows whose track actually changed get re-filled — unchanged rows keep their
        widgets, so the table is never torn down. That means the scroll position
        survives the drop (no jump back to the top) and there's no per-row widget
        churn (no lag). `order` is the song rows in their new order (each title
        takes its id along, and the ■ marker with it); `select` is the list of
        entries to (re)select + focus afterwards so the dropped track stays
        highlighted where it landed. Returns True if the order actually changed."""
        song_rows = self.row_meta.song_rows()
        if len(song_rows) != len(order):
            return False
        cur = [self.row_meta[r].entry for r in song_rows]
        final_entries = [self.row_meta[r].entry for r in order]
        ids = [self.row_meta[r].uid for r in order]
        if order == song_rows:
            return False   # dropped back where it already was → no-op
        sel_paths = {str(e.path) for e in select if e is not None} if select else set()
        if self.warmup and self._strip_shape(final_entries) != self._strip_shape(cur):
            # The ─── strips are cut from the order (see _warmup_sections), and
            # this order cuts them elsewhere: only a redraw puts them there.
            self.reload_warmup(final_entries, ids=ids)
            self._focus_rows([r for r, m in self.row_meta.numbered()
                              if str(m.entry.path) in sel_paths])
            return True
        select_rows = []
        # The grey of an already-played row is remembered by (row, column), and
        # the tracks are about to change rows: give every row its own colour
        # back while those numbers still mean the rows they were taken from.
        self._ungrey_played_rows()
        with self._rebuilding_rows(ids):
            for pos, (r, e) in enumerate(zip(song_rows, final_entries, strict=True)):
                m = self.row_meta[r]
                if order[pos] != r:
                    m.entry = e
                    # A social track has no .dance — in a warm-up list its genre
                    # names the dance, exactly as both render paths there read it.
                    # (The flat wishlist leaves those blank and keeps doing so.)
                    code = (warmup_code(e) if self.warmup else None) if e else None
                    m.dance = (code or e.dance or "") if e is not None else ""
                    # Warm-up song rows count parity from 0 (header sits above them);
                    # the flat wishlist counts it straight from the table row.
                    parity = pos if self.warmup else r
                    bg = row_stripe(parity)
                    self.fill_song_row(r, m, bg)
                if e is not None and str(e.path) in sel_paths:
                    select_rows.append(r)
        # …and grey the played ones again, on the rows they now sit on — the
        # running one, which keeps its own colours, has just been found.
        self._grey_played_rows()
        if self.warmup:
            self._retitle_strips(final_entries)
        self._focus_rows(select_rows)
        self.notify_changed()
        return True

    def _strip_shape(self, entries) -> list:
        """Where the ─── strips of a warm-up list fall for `entries`, and what
        they are named: the song rows only as places, not as titles."""
        return [v if kind == "H" else "S" for kind, v in self._warmup_plan(entries)]

    def _retitle_strips(self, entries) -> None:
        """The strips stayed on their rows, but a title moved across them
        changes what each one counts up to."""
        named = [(s, songs) for s, songs in self._warmup_sections(entries)
                 if s and not self.nogroup]
        for row, (section, songs) in zip(sorted(self.round_hdr_rows), named,
                                         strict=False):
            self.hdr_base_text[row] = self._section_title(section, songs)
            self._set_header_text(row)

    def _focus_rows(self, rows) -> None:
        """Select the given rows and scroll the first into view (without jumping the
        viewport when it's already visible). Used to keep a just-dropped track
        highlighted where it landed."""
        rows = [r for r in rows if 0 <= r < self.rowCount()]
        if not rows:
            return
        self.clearSelection()
        first = self.item(rows[0], COL_TITLE)
        if first is not None:
            self.setCurrentItem(first)        # current → first dropped row
        for r in rows:
            self.selectRow(r)                 # extend to the rest of the moved block
        if first is not None:
            self.scrollToItem(first, QAbstractItemView.ScrollHint.EnsureVisible)

    def _restore_scroll(self, offset: int) -> None:
        """Put the viewport back at `offset` after a re-render threw every row
        away — so an edit in the middle of a long list doesn't send the operator
        scrolling their place back.

        The scrollbar's range is only recomputed during the view's delayed
        layout. Asked before that runs, it still reports the old range — or none
        at all, and the offset is clamped away to the top."""
        self.executeDelayedItemsLayout()
        self.updateGeometries()
        bar = self.verticalScrollBar()
        bar.setValue(min(offset, bar.maximum()))

    def _reorder_flat(self, drop_index: int) -> bool:
        """Wishlist helper: move the dragged rows (`_drag_src_rows`) to the insert
        gap `drop_index` (0..rowCount, as returned by `_drop_index`). Returns True
        if the order actually changed."""
        src = sorted({r for r in self.drag_src_rows if 0 <= r < len(self.row_meta)})
        if not src:
            return False
        rows = self.row_meta.song_rows()
        if len(rows) != len(self.row_meta):
            return False   # safety: flat rows map 1:1 to entries
        remaining = [r for r in rows if r not in src]
        # Translate the drop gap into the shrunken (post-removal) list: every
        # dragged row before the gap shifts it one place left.
        before = sum(1 for r in src if r < drop_index)
        insert_at = max(0, min(drop_index - before, len(remaining)))
        return self._apply_song_reorder(remaining[:insert_at] + src + remaining[insert_at:],
                                        select=[self.row_meta[r].entry for r in src])

    def _reorder_warmup(self, drop_index: int) -> bool:
        """Warm-up ("Eintanzen") helper: move the dragged song rows to the insert
        gap `drop_index` (table-row index, as returned by `_drop_index`), keeping
        the ═══ header pinned at the top and every row's warm-up tag intact. The
        rows are re-filled in place; only an order that cuts the ─── strips
        elsewhere is drawn again (see `_apply_song_reorder`).
        Returns True if the order actually changed."""
        # Song rows = rows with a real entry (the ═══ header span carries None).
        song_rows = self.row_meta.song_rows()
        if not song_rows:
            return False
        src_set = {r for r in self.drag_src_rows if r in set(song_rows)}
        if not src_set:
            return False
        moved = sorted(src_set)
        keep = [r for r in song_rows if r not in src_set]
        # Translate the table-row gap into the entries list, then account for the
        # dragged rows that sat before it (each shifts the gap one place left).
        gap = self._song_pos_at(drop_index)
        before = sum(1 for r in moved if r < drop_index)
        insert_at = max(0, min(gap - before, len(keep)))
        return self._apply_song_reorder(keep[:insert_at] + moved + keep[insert_at:],
                                        select=[self.row_meta[r].entry for r in moved])

    def _swap_reorder(self, dst_row: int) -> bool:
        """Ctrl-drag within a reorderable list (wishlist / warm-up): SWAP the dragged
        track with the one at `dst_row` — both keep their slots, only the titles
        exchange — instead of moving the dragged track to a gap. Mirrors a playlist
        deck's in-place replace. Returns True if a swap happened."""
        src = self._swap_reorder_src(dst_row)
        if src is None:
            return False
        dragged = self.row_meta[src].entry     # the track being dropped onto dst_row
        return self._apply_song_reorder(self._swapped_order(src, dst_row), select=[dragged])

    def _swapped_order(self, a: int, b: int) -> list[int]:
        """The song rows with `a` and `b` in each other's place."""
        return [b if r == a else a if r == b else r for r in self.row_meta.song_rows()]

    def _swap_reorder_src(self, dst_row: int) -> int | None:
        """The dragged song row a Ctrl-swap onto `dst_row` would exchange, or None
        when there is no swap. Asked by the drag highlight and by the drop alike,
        so what is shown is what happens. Every row of a wishlist is a theme row,
        so any song row counts here, unlike a deck's slot drag."""
        song_rows = self.row_meta.song_rows()
        if dst_row not in song_rows:
            return None
        src = next((r for r in self.drag_src_rows if r in song_rows), None)
        return None if src == dst_row else src

    def _at_the_end(self, rows) -> bool:
        """True when `rows` are the last song rows, so a move there does nothing."""
        return set(rows) == set(self.row_meta.song_rows()[-len(rows):])

    def _move_to_end(self, rows) -> bool:
        """The titles on `rows` go last, in the order they stood."""
        song_rows = self.row_meta.song_rows()
        moved = [r for r in song_rows if r in rows]
        keep = [r for r in song_rows if r not in rows]
        # The focus stays where the work is: on the title that now holds the
        # first moved row's place, so the next one can follow it to the end
        # without the list scrolling down after it. (That place is never past
        # `keep`: the moved titles would be at the end already.)
        place = sum(1 for r in song_rows if r not in rows and r < min(rows))
        return self._apply_song_reorder(keep + moved,
                                        select=[self.row_meta[keep[place]].entry])

    def _play_next_order(self, rows) -> list | None:
        """The song rows with the titles on `rows` right after the playing one:
        a guest's wish played next. With nothing playing they follow the last
        played title, with nothing played yet they open the list. None when they
        would come next anyway; the playing title itself never moves."""
        song_rows = self.row_meta.song_rows()
        moved = self._play_next_moved(rows)
        if not moved:
            return None
        keep = [r for r in song_rows if r not in moved]
        anchor = self._play_next_anchor(keep)
        at = keep.index(anchor) + 1 if anchor is not None else 0
        order = keep[:at] + moved + keep[at:]
        return None if order == song_rows else order

    def _play_next_moved(self, rows) -> list:
        """The song rows Play next moves: the ones on `rows` but the playing title."""
        return [r for r in self.row_meta.song_rows()
                if r in rows and r != self.current_play_row]

    def _play_next_anchor(self, keep) -> int | None:
        """The row Play next puts the titles after: the playing one, else the
        last played one among `keep`; None means the top of the list."""
        if self.current_play_row in keep:
            return self.current_play_row
        return max((r for r in keep
                    if self.row_meta[r].path_str in self.played_paths), default=None)

    def _play_next_goes_down(self, rows) -> bool:
        """True when every title Play next moves stands above where it lands
        (picked from the titles already played): the menu says ⤵ Move down."""
        moved = self._play_next_moved(rows)
        keep = [r for r in self.row_meta.song_rows() if r not in moved]
        anchor = self._play_next_anchor(keep)
        return anchor is not None and all(r < anchor for r in moved)

    def _play_next(self, rows) -> bool:
        """The titles on `rows` come right after the playing one, in the order
        they stood (see _play_next_order)."""
        order = self._play_next_order(rows)
        if order is None:
            return False
        picked = [self.row_meta[r].entry for r in sorted(rows)]
        return self._apply_song_reorder(order, select=picked)

    def _move_selection_to_end(self) -> bool:
        """Alt+End: the selected titles go last, like the context menu's entry."""
        rows = set(self._selected_song_rows())
        if not (self.flat_mode or self.warmup) or not rows or self._at_the_end(rows):
            return False
        return self._move_to_end(rows)

    def _not_yet_held(self, cur: list, new_entries: list) -> list:
        """The `new_entries` whose audio is neither in `cur` nor earlier in the batch
        — a copy of a held title on another drive is the same title (`_audio_keys`)."""
        seen: set = set()
        for e in cur:
            seen |= self._audio_keys(e)
        out: list[MusicEntry] = []
        for ent in new_entries:
            keys = self._audio_keys(ent)
            if keys & seen:
                continue
            seen |= keys
            out.append(ent)
        return out

    def _split_drop(self, cur: list, new_entries: list):
        """(to_add, replaced) for a drop into a list holding `cur`, or None when
        the user cancelled. Titles the list holds already (by audio, name, title
        or Chromaprint, read silently) are asked about once, before anything is
        added: Replace (the old file leaves), Add too, or Skip. A Replace of the
        title that is playing by then is skipped (`keep_on_air`). One exact copy
        of a held title is refused as ever."""
        batch = self._not_yet_held([], new_entries)
        pairs = self._drop_dup_pairs(batch, cur)
        if pairs is None:
            return None
        # The very file the list holds: a list takes a file once, so there is
        # nothing to ask, and "Keep both" would have added nothing.
        same_file = {id(new) for new, held, _same in pairs
                     if path_case_key(new.path) == path_case_key(held.path)}
        if same_file:
            batch = [e for e in batch if id(e) not in same_file]
            pairs = [p for p in pairs if id(p[0]) not in same_file]
        if len(new_entries) == 1 and pairs and pairs[0][2]:
            return [], []
        answers = self._ask_drop_duplicates(pairs)
        if answers is None:
            return None
        chosen = {id(p[0]): (a, p[1]) for p, a in zip(pairs, answers, strict=True)}
        for new, (answer, held) in list(chosen.items()):
            if answer == "replace" and self.keep_on_air(held):
                chosen[new] = ("skip", held)
        to_add = [e for e in batch if chosen.get(id(e), ("",))[0] != "skip"]
        replaced = [chosen[id(e)][1] for e in to_add if chosen.get(id(e), ("",))[0] == "replace"]
        return to_add, replaced

    def _merged_drop(self, new_entries: list, pos: int):
        """(entries, ids, added) of this list with `new_entries` put in front of
        its title number `pos`, or None when the user cancelled. Read after the
        question: the music goes on behind it, and a title it took out of the
        list meanwhile must not come back."""
        behind = set(self.row_meta.song_ids()[pos:])
        plan = self._split_drop(self.row_meta.entries(), new_entries)
        if plan is None:
            return None
        added, replaced = plan
        gone = {id(e) for e in replaced}
        rest = [m for m in self.row_meta.songs() if id(m.entry) not in gone]
        at = next((i for i, m in enumerate(rest) if m.uid in behind), len(rest))
        entries, ids = [m.entry for m in rest], [m.uid for m in rest]
        return (entries[:at] + added + entries[at:],
                ids[:at] + [None] * len(added) + ids[at:], added)

    def insert_drop_files(self, files: list[Path], at: int) -> int:
        """Insert dropped files into the flat Wishlist at gap `at` (0..rowCount),
        skipping tracks already present. Returns how many NEW tracks were inserted;
        `_drop_added` / `_drop_held` keep which, and how many were skipped."""
        self.drop_added, self.drop_held = [], 0
        new_entries = self._resolve_drop_entries(files)
        if not new_entries:
            return 0
        merged = self._merged_drop(new_entries, max(0, at))
        if merged is None:
            return 0
        entries, ids, to_add = merged
        self.drop_added = to_add
        self.drop_held = len(new_entries) - len(to_add)
        if not to_add:
            return 0
        at = ids.index(None)
        self.render_flat_entries(entries, ids=ids)
        # The rebuild resets the scroll to the top — bring the just-dropped rows back
        # into view and select them so the focus stays where the user dropped them.
        self._focus_rows(range(at, at + len(to_add)))
        return len(to_add)

    def _song_pos_at(self, at: int) -> int:
        """Table-row gap `at` → position in the SONG list: the ─── round headers
        sitting between the songs don't count. Measuring from the first song row
        instead drifts one place per header the gap sits below — with a warm-up
        list carrying a header per round that's most of the list."""
        return sum(1 for r in self.row_meta.song_rows() if r < at)

    def _insert_warmup_files(self, files: list[Path], at: int) -> int:
        """Insert dropped tracks into the warm-up / ETDS party list at the table-row
        gap `at` (as returned by `_drop_index`), then re-render.

        The ─── round headers are derived from the track ORDER, so a wish dropped
        into the middle re-cuts the rounds around it — that IS the point: during a
        party the floor decides, not the plan. Tracks already in the list are
        skipped (`drop_held` counts them). Returns how many were inserted."""
        self.drop_held = 0
        new_entries = self._resolve_drop_entries(files)
        if not new_entries:
            return 0
        merged = self._merged_drop(new_entries, self._song_pos_at(at))
        if merged is None:
            return 0
        entries, ids, to_add = merged
        self.drop_held = len(new_entries) - len(to_add)
        if not to_add:
            return 0
        self.reload_warmup(entries, ids=ids)
        # Show the wishes where they landed.
        self._focus_rows([r for r, m in self.row_meta.numbered()
                          if any(m.entry is en for en in to_add)])
        return len(to_add)

    def reload_warmup(self, entries: list[MusicEntry] | None = None,
                       rebuild: bool = False, ids: list | None = None):
        """Re-render the warm-up / ETDS party list (default: from its current
        tracks) — the ─── headers are derived during the load, so any change of
        order or of the grouping view has to go through here.

        Keeps the current scroll offset, like `_rebuild_dynamic`: the rebuild
        throws every row away and the bar would fall back to the top, leaving the
        operator to scroll their place back after each edit.

        An edit that only adds or drops tracks doesn't get that far — see
        `_warmup_edit_in_place`, which moves the rows under it instead of
        building the list again. `rebuild` skips that: a 🏷 re-tag changes the
        dance of a title already in the list, which no row move shows. `ids`: each
        track's row id, None for a new one, from an edit that knows them; a title
        that stands twice in the list is told apart by nothing else."""
        if entries is None:
            entries = self.row_meta.entries()
        scroll = self.verticalScrollBar().value()
        # The greyed-out played rows are remembered by (row, column), and the
        # edit moves rows: give every one of them its own colour back FIRST,
        # while those numbers still mean the rows they were taken from.
        self._ungrey_played_rows()
        if rebuild or not self._warmup_edit_in_place(entries, ids):
            self.load_warmup(entries, self.warmup_label, self.warmup_style,
                             self.warmup_class, self.warmup_relax,
                             self.play_cb, self.suggester,
                             running_order=self.player_list,
                             heat_plan=self.heat_plan, ids=ids)
        self._restore_scroll(scroll)
        # A rebuild dropped every row widget, and an in-place edit moved the rows
        # under the change — either way the ■ marker goes back on the track that
        # is still playing. The ids were handed on with the rows: done again
        # here, a new title would change its own after the undo step was taken.
        self._follow_play_row()
        # …and grey the played ones again, now that the rows — and the running
        # one, which keeps its own colours — sit where they finally sit.
        self._grey_played_rows()

    # Columns that can be sorted, each with a sort key over a MusicEntry.
    # (Heat / ▶ / ↺ carry no orderable value, so clicking them does nothing.)
    FLAT_SORT_KEYS = {
        COL_DANCE: _dance_sort_key,
        COL_TITLE: lambda e: display_title(e).lower(),
        COL_ARTIST: lambda e: ((getattr(e, "tag_artist", None) or "").lower(),
                                (e.title or "").lower()),
        COL_BPM: lambda e: (e.bpm if e.bpm is not None else -1, (e.title or "").lower()),
        COL_LEN: lambda e: (getattr(e, "duration", 0) or 0, (e.title or "").lower()),
        COL_POP: lambda e: (e.popularity or 0, (e.title or "").lower()),
        COL_CLASS: lambda e: (",".join(e.classes_ok) if getattr(e, "classes_ok", None)
                               else "", (e.title or "").lower()),
        COL_RATING: lambda e: (getattr(e, "rating", None) or 0, (e.title or "").lower()),
        COL_CUSTOM: lambda e: ((getattr(e, "custom", None) or "").lower(),
                                (e.title or "").lower()),
        COL_FILE: lambda e: (e.title or "").lower(),
        COL_ALBUM: lambda e: ((getattr(e, "tag_album", None) or "").lower(),
                               (e.title or "").lower()),
        COL_COMMENT: lambda e: ((getattr(e, "tag_comment", None) or "").lower(),
                                 (e.title or "").lower()),
        COL_PLAYS: lambda e: (play_counts.count(e.path), (e.title or "").lower()),
        COL_KIDS: lambda e: (KID_COLUMN.mark(e.path), (e.title or "").lower()),
    }

    def _sortable_as_list(self) -> bool:
        """True where the rows are a plain list the user owns the order of: the
        Wishlist, and a deck in ✋ free order. A static or dynamic deck says no —
        there the row order IS the round/heat plan, not a view of it."""
        return bool(self.flat_mode or self.player_list)

    def _on_header_section_double_clicked(self, col: int):
        """Sort the list by the double-clicked column (no-op on a planned deck)."""
        if not self._sortable_as_list():
            return
        self._sort_flat_by_column(col)

    def _sort_flat_by_column(self, col: int):
        keyfn = self.FLAT_SORT_KEYS.get(col)
        if keyfn is None:
            return
        entries = self.row_meta.entries()
        if len(entries) < 2:
            return
        # Sorting the same column again flips ascending ↔ descending. The state
        # follows only a sort that worked, or the next click goes the wrong way.
        desc = not self.flat_sort_desc if col == self.flat_sort_col else False
        try:
            entries.sort(key=keyfn, reverse=desc)
        except Exception as exc:
            log.warning("↕ A list could not be sorted\n"
                        "column: %d\n"
                        "error: %s", col, exc)
            return
        self.flat_sort_col, self.flat_sort_desc = col, desc
        if self.flat_mode:
            self.render_flat_entries(entries)
        else:
            # A running order carries ─── headers derived from the order itself,
            # so its rebuild has to go the load_warmup way.
            self.reload_warmup(entries)
        arrow = "▼" if self.flat_sort_desc else "▲"
        what = "Wishlist" if self.flat_mode else (self.warmup_label or "List")
        hdr = self.horizontalHeaderItem(col)
        self.statusBar_message(
            f"↕ {what} sorted by {hdr.text() if hdr is not None else ''} {arrow}")

    def statusBar_message(self, msg: str):
        """Surface a short status note via the main window's status bar, if reachable."""
        self.host.show_status(msg)

    def render_flat_entries(self, entries, ids: list | None = None):
        """Rebuild the flat (wishlist) table from an ordered entry list, keeping
        play_cb/suggester intact and the ■ marker on the playing track, wherever
        it lands (`ids` as in `reload_warmup`). The scroll offset is kept too — see
        `_restore_scroll`."""
        placed = self.row_meta.placements()
        scroll = self.verticalScrollBar().value()
        self.row_meta.clear()
        self.setRowCount(0)
        self._append_entries(entries)
        self._restore_scroll(scroll)
        self.row_meta.adopt(placed, ids)
        self._follow_play_row()
        self.notify_changed()


