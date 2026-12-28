"""PlaylistTable row removal: clear the list, remove rows or titles, empty
slots, duplicates and running-order rows, with the questions asked first."""

import logging
from typing import TYPE_CHECKING

from PySide6.QtWidgets import (
    QDialog,
    QMessageBox,
)

from gui.table.table_menu import TableMenuMixin
from planner import i18n
from shared import ask
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object


log = logging.getLogger("dancesport.gui.playlist_table")


class TableRemoveMixin(TableMenuMixin):
    """Row removal of a PlaylistTable, the questions before it included."""

    def clear_entire(self) -> bool:
        """Del on the header (nothing selected) clears the WHOLE table after a confirm.
        A wishlist is emptied here; a competition deck is wiped back to a blank/white
        table via the `cleared` signal (MainWindow resets the deck's context too).
        Returns True when the key is handled (including a cancelled confirm); False
        when there's nothing to clear."""
        if self.rowCount() == 0:
            return False
        name = self.host.deck_name()
        named = f" “{name}”" if name else ""
        if self.flat_mode:
            if not ask.confirm(
                self, "Clear wishlist",
                i18n.t("Remove all %d track(s) from wishlist%s?") % (len(self.row_meta), named)
                + self._stops_playing_note(),
                default=False,
            ):
                return True   # cancelled, but still consume the key
            if self.current_play_row >= 0 and self.play_cb:
                self.play_cb(None)
            self.render_flat_entries([])
            # Emptying a wishlist drops its custom name back to the default (an empty
            # wishlist named after the playlist it once held would be misleading).
            self.host.reset_wishlist_name()
            return True
        # Competition deck → blank it completely ("white again"); MainWindow does the
        # actual reset (rows + per-deck context + Save button) via the cleared signal.
        if not ask.confirm(
            self, "Clear playlist",
            i18n.t("Remove the entire playlist%s? The table will be blank again.") % named
            + self._stops_playing_note(),
            default=False,
        ):
            return True
        self.cleared.emit(self)
        return True

    def _stops_playing_note(self) -> str:
        """Clearing a list stops the title playing from it; the question says so."""
        if self.current_play_row < 0:
            return ""
        return "\n\n" + i18n.t("The title playing now stops.")

    def remove_rows(self, rows, select_after: bool = False) -> bool:
        """Wishlist helper: drop the given row indices. Returns True if any went.
        select_after → after the removal, select the spot the (first) removed row
        held, so moving a track OUT leaves the source's cursor where it was."""
        rows = sorted({r for r in rows if 0 <= r < len(self.row_meta)}, reverse=True)
        if not rows:
            return False
        gap = rows[-1]   # smallest removed index = the place the track was
        # Only stop playback when the playing row is itself removed; a playing track
        # that survives keeps its ■ marker — its id renumbers with its row.
        if self.current_play_row in rows and self.play_cb:
            self.play_cb(None)
        # The grey of a played row is remembered by (row, column): give every
        # row its own colour back while those numbers still mean its rows.
        self._ungrey_played_rows()
        # The find tint is saved the same way: the removed rows' part goes,
        # the rest moves up with the rows that stay, still tinted.
        self._find_rows_removed(rows)
        for r in rows:
            self.removeRow(r)
            del self.row_meta[r]
        # The frame goes back on the playing row, and the played rows grey
        # again where they now sit.
        self.update_play_row_hl()
        self.notify_changed()
        if select_after and self.rowCount():
            self._focus_rows([min(gap, self.rowCount() - 1)])
        # Removing the last track from a wishlist drops its custom name back to the
        # default — same rationale as clearing it outright (see `clear_entire`).
        if self.flat_mode and self.rowCount() == 0:
            self.host.reset_wishlist_name()
        return True

    def confirm_delete(self, title: str, text: str) -> bool:
        """Yes/No guard for a destructive deck edit (slot / heat / round). Returns
        True only when the user confirms and the list still stands as it did when
        asked; defaults to No so an accidental Enter cancels."""
        return bool(self._ask_about_rows(
            lambda: ask.confirm(self, title, text, default=False)))

    def _ask_about_rows(self, question):
        """The answer of `question`, a call that opens a box or menu about rows
        of this list, or None when the list changed under it: a guest's title or
        a phone's edit shifts the rows, and the answer would hit other titles."""
        before = self.row_meta.layout()
        answer = question()
        if answer and self.row_meta.layout() != before:
            show_toast(self, i18n.t("The list changed meanwhile — nothing done"))
            return None
        return answer

    def _title_rows_for(self, row: int) -> set:
        """Which rows a "remove this title" acts on.

        Right-clicking inside a selection means the selection; right-clicking
        outside one means only the row under the mouse. Shared by the context
        menu of every deck so the two cannot disagree about it."""
        sel = {ix.row() for ix in self.selectedIndexes()}
        if row in sel:
            rows = {r for r in sel
                    if 0 <= r < len(self.row_meta) and self.row_meta[r]
                    and self.row_meta[r].entry is not None}
            if rows:
                return rows
        return {row}

    def _remove_titles_caption(self, n: int) -> str:
        """The menu entry that takes n titles out of this list. Same f-string
        problem as the prompt below, same answer."""
        if self.player_list or self._is_theme_list():
            # Free order, theme: the row itself goes, nothing stays behind.
            return (i18n.t("🗑  Remove %d selected titles") % n
                    if n > 1
                    else i18n.t("🗑  Remove this title"))
        return (i18n.t("🗑  Remove %d selected titles (keep slots)") % n if n > 1
                else i18n.t("🗑  Remove this title (keep slot)"))

    def _remove_slots_caption(self, n: int) -> str:
        """The menu entry that takes n titles out along with their slots."""
        return (i18n.t("🗑  Remove %d selected titles and their slots") % n if n > 1
                else i18n.t("🗑  Remove this title and its slot"))

    def _remove_songs_prompt(self, n: int) -> str:
        """What the confirm asks before n songs are taken out. A planned grid
        keeps the empty slot; a free running order does not, and saying so is
        the difference between "it vanished" and "I meant that".

        Translated here rather than left to the hook: an f-string arrives at
        QMessageBox already assembled and matches no catalog key."""
        if self.player_list:
            return (i18n.t("Remove %d songs from the running order?") % n
                    if n > 1
                    else i18n.t("Remove this song from the running order?"))
        if self._is_theme_list():
            return i18n.t("Remove %d songs?") % n if n > 1 else i18n.t("Remove this song?")
        return (i18n.t("Remove %d songs from their slots? The slots stay empty.") % n
                if n > 1
                else i18n.t("Remove this song from its slot? The slot stays empty."))

    def _remove_slots_prompt(self, n: int) -> str:
        """The confirm before n titles leave a party list with their rows."""
        return (i18n.t("Remove %d songs and their slots?") % n if n > 1
                else i18n.t("Remove this song and its slot?"))

    def _ask_remove_party(self, n: int) -> str | None:
        """Del in a party list: "slots" takes the rows out, "keep" empties them,
        None cancels. Same two ways as the context menu."""
        box = QMessageBox(
            QMessageBox.Icon.Question, "Remove song",
            i18n.t("Remove %d songs?") % n if n > 1 else i18n.t("Remove this song?"),
            parent=self)
        with_slots = box.addButton(i18n.t("Remove with slot"),
                                   QMessageBox.ButtonRole.DestructiveRole)
        keep = box.addButton(i18n.t("Keep slot"), QMessageBox.ButtonRole.AcceptRole)
        cancel = box.addButton(QMessageBox.StandardButton.Cancel)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        clicked = box.clickedButton()
        return "slots" if clicked is with_slots else "keep" if clicked is keep else None

    def _lone_in_round(self, m) -> bool:
        """Is this slot's title the only one of its dance in the round, with no
        backup under it? A grid keeps a row per heat and dance, so a filled slot
        can go by itself only then: the dance leaves the round."""
        if m.backup or self.dynamic_backups.get((m.round_name, m.h_idx, m.d_idx)):
            return False
        heats = (self.playlist or {}).get(m.round_name, [])
        return sum(m.d_idx < len(h) and h[m.d_idx] is not None for h in heats) == 1

    def _clear_selected_slots(self) -> bool:
        """Deck helper: empty every selected heat slot — the track is removed but the
        slot stays in the grid (renders "⚠ No song found"), ready for a new pick or
        drop. A theme list loses the rows. Header rows are skipped. Asks for
        confirmation first. Returns True if the key was handled (incl. a cancelled
        confirm), False if nothing was eligible to clear."""
        # A stacked '↳ backup N' row counts: clear_slots_at drops it from the
        # overlay rather than emptying the slot under it.
        songs = set(self.row_meta.song_rows())
        eligible = {ix.row() for ix in self.selectedIndexes()} & songs
        if not eligible:
            return False
        if self.warmup and not self.player_list:
            choice = self._ask_about_rows(
                lambda: self._ask_remove_party(len(eligible)))
            if choice == "slots":
                self.drop_running_order_rows(eligible, select_after=True)
            elif choice == "keep":
                self.clear_slots_at(eligible, select_after=True)
            return True   # cancelled or done, the key is consumed
        if not self.confirm_delete("Remove song",
                                    self._remove_songs_prompt(len(eligible))):
            return True   # cancelled, but still consume the key
        self.clear_slots_at(eligible, select_after=True)
        return True

    def remove_duplicate_titles(self, on_load: bool = False) -> int:
        """♊ Take out every track whose title this list already holds further up.

        The same recording can sit in the library twice — the C: and the F: copy,
        a copy with edited tags — and an .m3u written from both carries it twice.
        Of identical audio the last copy stays and the earlier ones go — later in
        the rounds the list tends to carry the better title. Another file of the
        same title (a tournament '_cut', a re-encode: same cleaned title in the
        same dance, `_title_key`) is a different recording, so the user picks per
        title which file to keep (`_ask_which_duplicates`), or keeps them all.
        Removed tracks go the way a Del would take them (a wishlist row or a
        running-order row is removed, a deck slot is emptied). Asks first.
        `on_load` is the check right after a list arrived: a clean list then says
        nothing. Returns how many tracks were removed."""
        dups = self._duplicate_rows()
        if not dups:
            if not on_load:
                show_toast(self, "✅  No duplicate titles in this list")
            return 0
        copies: dict[int, list[int]] = {}       # first row -> every row of that audio
        for r, first, same in dups:
            if same:
                copies.setdefault(first, [first]).append(r)
        last = {row: g[-1] for g in copies.values() for row in g}
        identical = [(row, g[-1]) for g in copies.values() for row in g[:-1]]
        by_title: dict[int, set[int]] = {}      # a title's files, each by its copy that stays
        for r, first, same in dups:
            if not same:
                by_title.setdefault(first, {last.get(first, first)}).add(last.get(r, r))
        name = self.host.deck_name()
        if by_title:
            rows = self._ask_about_rows(lambda: self._ask_which_duplicates(
                identical, [sorted(g) for g in by_title.values()]))
            if rows is None:
                return 0
        else:
            n = len(identical)
            lines = [f"•  {self.row_meta[r].entry.title}" for r, _first in identical[:8]]
            if n > 8:
                lines.append(i18n.t("… and %d more") % (n - 8))
            where = f"“{name}”" if name else i18n.t("This list")
            if not self.confirm_delete(
                    "Duplicate titles",
                    (i18n.t("%s holds %d title twice — the same audio, e.g. a copy of the file on another drive:\n\n%s\n\nRemove the earlier copy? The last one stays.") if n == 1
                     else i18n.t("%s holds %d titles twice — the same audio, e.g. a copy of the file on another drive:\n\n%s\n\nRemove the earlier copies? The last one stays."))
                    % (where, n, "\n".join(lines))):
                return 0
            rows = {r for r, _first in identical}
        if not rows:
            show_toast(self, "✅  Kept all titles")
            return 0
        n = len(rows)
        if self.flat_mode:
            gone = self.remove_rows(rows)
        elif self.warmup:
            gone = self.drop_running_order_rows(rows)
        else:
            gone = self.clear_slots_at(rows)
        if not gone:
            return 0
        log.info("♊ Duplicate titles removed\n"
                 "list: %s\n"
                 "removed: %d\n"
                 "trigger: %s", name or "?", n, "load" if on_load else "menu")
        show_toast(self, (i18n.t("🧹  Removed %d duplicate title") if n == 1
                           else i18n.t("🧹  Removed %d duplicate titles")) % n)
        return n

    def _ask_which_duplicates(self, identical, groups) -> set[int] | None:
        """Show `DuplicateTitlesDialog`: `identical` (row, first row) pairs go
        unless the user keeps them, each group (rows of one title) keeps the
        file the user picks.
        Returns every row to remove, or None when cancelled."""
        from gui.dialogs.duplicate_titles_dialog import DuplicateTitlesDialog

        def entry(r):
            return self.row_meta[r].entry
        dlg = DuplicateTitlesDialog(
            self,
            identical=[(entry(r), entry(first)) for r, first in identical],
            groups=[[(r, entry(r)) for r in g] for g in groups],
            play_cb=self.host.preview_cb() or self.play_cb)
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        dlg.deleteLater()
        if not accepted:
            return None
        gone = set() if dlg.keeps_identical() else {r for r, _first in identical}
        return gone | dlg.removed_rows()

    def drop_title_rows(self, rows) -> bool:
        """Take titles out the way this list holds them: a wishlist loses the
        rows, a deck empties the slots (a player list drops the rows, see
        clear_slots_at). Returns True if anything went."""
        if self.flat_mode:
            return self.remove_rows(rows)
        return self.clear_slots_at(rows)

    def clear_slots_at(self, row_set, select_after: bool = False) -> bool:
        """Empty the given heat slots (static: slot stays as "⚠ No song found"; dynamic:
        a '↳ backup N' row drops from the overlay; free order, theme: the row goes altogether).
        Shared by the Del key (selection) and the deck→wishlist MOVE (dragged rows).
        Returns True if anything was cleared. select_after → leave the source's cursor
        on the (first) emptied slot, so moving a track OUT keeps the selection where it
        was."""
        if self.player_list:
            return self.drop_running_order_rows(row_set, select_after)
        if self._is_theme_list():
            return self._drop_theme_rows(row_set, select_after)
        rows = sorted({r for r in row_set if 0 <= r < len(self.row_meta)})
        cleared = False
        dropped_backup = False
        for r in rows:
            if not (0 <= r < len(self.row_meta)):
                continue
            m = self.row_meta[r]
            if not m or m.entry is None:
                continue
            if r == self.current_play_row and self.play_cb:
                self.play_cb(None)
                self.current_play_row = -1
            # A '↳ backup N' row lives in the backups overlay, NOT a grid slot — its
            # h_idx/d_idx point at the PRIMARY slot, so the grid-clear below would wipe
            # the wrong track and leave the backup dangling (it would reappear on the
            # next rebuild). Drop it from the overlay and re-render once at the end.
            if m.backup:
                if self._discard_backup_entry(m):
                    dropped_backup = True
                    cleared = True
                continue
            m.entry = None
            if self.playlist is not None and m.round_name is not None:
                self.playlist[m.round_name][m.h_idx][m.d_idx] = None
            self.fill_song_row(r, m, self._row_base_bg(r, m))
            cleared = True
        if dropped_backup:
            self._rebuild_dynamic()
        elif cleared:
            self.notify_changed()
        if select_after and cleared and rows and self.rowCount():
            self._focus_rows([min(rows[0], self.rowCount() - 1)])
        return cleared

    def _is_empty_party_slot(self, row: int) -> bool:
        """Is this row what "Remove this title (keep slot)" leaves in a party list?"""
        m = self.row_meta.at(row)
        return bool(self.warmup and not self.player_list and not self.dynamic
                    and m is not None and m.entry is None and not m.theme)

    def _drop_empty_party_slot(self, row: int) -> None:
        """A party list's slot is only its row: drop it, the titles stay. The list
        is drawn from its titles, so any slot left empty goes with the redraw —
        as it does with every other edit of the list."""
        if not self._is_empty_party_slot(row):
            return
        self.reload_warmup(self.row_meta.entries())
        if self.rowCount():
            self._focus_rows([min(row, self.rowCount() - 1)])

    def drop_running_order_rows(self, row_set, select_after: bool = False) -> bool:
        """Free order: take the given tracks OUT of the list instead of emptying
        a slot under them.

        There is no grid behind a running order — a title sits where it was
        dropped and the ─── strips are cut from the order itself. An emptied slot
        would be a hole nothing can fill: no pick plans into it, and a dropped
        song lands where it was dropped rather than in the gap. So the row goes,
        and the strips re-cut around what is left."""
        rows = set()
        for r in row_set:
            m = self.row_meta.at(r)
            if m is not None and m.filled:
                rows.add(r)
        if not rows:
            return False
        if self.current_play_row in rows and self.play_cb:
            self.play_cb(None)
            self.current_play_row = -1
        kept = [m for r, m in self.row_meta.numbered() if r not in rows]
        self.reload_warmup([m.entry for m in kept], ids=[m.uid for m in kept])
        if select_after and self.rowCount():
            self._focus_rows([min(min(rows), self.rowCount() - 1)])
        return True
