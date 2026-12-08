"""The ⏭ auto-advance toggle in the list's corner, and the marks of the playing
and the already-played rows.

Split off gui.table.playlist_table, whose PlaylistTable composes it.
"""
from typing import TYPE_CHECKING

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QPushButton

from gui.decks.running_order import Row
from planner import i18n

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object


class PlayMarksMixin(PlaylistTableHost):
    """The ⏭ toggle and the playing / played row marks."""

    def advance_toggle(self) -> QPushButton:
        """The ⏭/✋ switch itself, for the deck box to put in its badge bar.

        Adding it to a layout reparents it out of the table, which is the
        point: it is a control ABOUT this deck, not something drawn over it."""
        return self.advance_btn

    def set_advance_toggle(self, get_cb, set_cb):
        """Hand the ⏭/✋ switch the setting it stands for: `get_cb()` reads
        auto-advance for THIS list, `set_cb(on)` flips it. MainWindow owns the
        value (per deck, falling back to the play panel) — the deck only shows
        it."""
        self.advance_get = get_cb
        self.advance_set = set_cb
        self._apply_advance_visible()

    def set_advance_toggle_visible(self, on: bool):
        """Only playing mode has anything to advance (MainWindow flips this on
        the mode switch, like the play highlight)."""
        self.advance_on = bool(on)
        self._apply_advance_visible()

    def _apply_advance_visible(self):
        self.advance_btn.setVisible(self.advance_on
                                     and self.advance_get is not None)
        self.refresh_advance_toggle()

    def set_advance_live(self, on: bool):
        """Mark this list's switch as the one that counts: a title was last
        started from this list (MainWindow clears it on the others)."""
        if self.advance_live == bool(on):
            return
        self.advance_live = bool(on)
        self.advance_btn.setProperty("live", self.advance_live)
        # A property selector is only re-read on a fresh polish.
        self.advance_btn.style().unpolish(self.advance_btn)
        self.advance_btn.style().polish(self.advance_btn)
        self.refresh_advance_toggle()

    def refresh_advance_toggle(self):
        """Caption follows the setting, whichever deck or the panel changed it."""
        if self.advance_get is None or not self.advance_on:
            return
        auto = bool(self.advance_get())
        self.advance_btn.setText("⏭  Auto" if auto else "✋  Manual")
        tip = i18n.t(
            "Auto: a finished song is followed by the next row of the deck, so\n"
            "a whole round runs hands-free.\n"
            "Manual: every song is started by the operator, and 🔈 Announce\n"
            "next dance stops with it — back on Auto it returns.\n\n"
            "This playlist's own answer, remembered for it: the party list can\n"
            "run hands-free while the round next to it is started by hand.\n"
            "⏭ Auto-advance on the play panel is the same answer while this\n"
            "list is the one last clicked.") if auto else i18n.t(
            "Manual: every song is started by the operator, and 🔈 Announce\n"
            "next dance is off with it.\n"
            "Auto: a finished song is followed by the next row of the deck, so\n"
            "a whole round runs hands-free — and the announcement returns.\n\n"
            "This playlist's own answer, remembered for it: the party list can\n"
            "run hands-free while the round next to it is started by hand.\n"
            "⏭ Auto-advance on the play panel is the same answer while this\n"
            "list is the one last clicked.")
        if self.advance_live:
            tip = i18n.t("▶ This list is playing: this switch decides what "
                         "follows the title.") + "\n\n" + tip
        self.advance_btn.setToolTip(tip)

    def _on_advance_clicked(self):
        if self.advance_get is None or self.advance_set is None:
            return
        self.advance_set(not bool(self.advance_get()))

    def set_play_highlight_enabled(self, on: bool):
        """Playing mode shows a blue marker on the playing row and greys out
        already-played tracks (MainWindow flips this on the mode switch)."""
        self.play_hl_enabled = bool(on)
        self.update_play_row_hl()
        if on:
            self._grey_played_rows()
        else:
            self._ungrey_played_rows()

    def mark_path_played(self, path_str: str):
        """Playing mode: mark a track (by path) as played — greys every copy of
        it in this deck. Driven by MainWindow once a song has actually been
        heard for >10 s, so it never depends on which row came before/after."""
        if not self.play_hl_enabled or not path_str:
            return
        self.played_paths.add(path_str)
        self._grey_played_rows()

    def restore_played_paths(self, paths):
        """▶ An evening picked up after a crash: grey what it had played."""
        self.played_paths |= set(paths)
        self._grey_played_rows()

    def _grey_played_rows(self):
        """Grey out every row holding an already-played track (any copy)."""
        if not self.play_hl_enabled or not self.played_paths:
            return
        for r, m in self.row_meta.numbered():
            self._grey_row_if_played(r, m)

    def _grey_row_if_played(self, r: int, m: Row):
        if not self.play_hl_enabled or m.path_str not in self.played_paths:
            return
        if r == self.current_play_row:
            # The running row keeps its colors (blue marker). A title played
            # before, or one a re-fill greyed before its id came back, gets
            # them back here.
            self._ungrey_row(r)
            return
        grey = QColor("#a8aeb8")
        for c in range(self.columnCount()):
            it = self.item(r, c)
            if it is not None and (r, c) not in self.played_saved:
                self.played_saved[(r, c)] = it.foreground()
                it.setForeground(grey)

    def _ungrey_row(self, r: int):
        for c in range(self.columnCount()):
            brush = self.played_saved.pop((r, c), None)
            it = self.item(r, c)
            if brush is not None and it is not None:
                it.setForeground(brush)

    def _ungrey_played_rows(self):
        """Back to planning mode: restore the original row colors."""
        for (r, c), brush in self.played_saved.items():
            it = self.item(r, c)
            if it is not None:
                it.setForeground(brush)
        self.played_saved.clear()

    def reset_played_marks(self):
        """Forget every played mark (fresh session / new tournament)."""
        self.played_paths.clear()
        self._ungrey_played_rows()

    def update_play_row_hl(self):
        # Whenever the playing row changes, re-grey played rows so the one we
        # just left greys at once (it's no longer skipped as the current row).
        self._grey_played_rows()
        row = self.current_play_row
        if (not self.play_hl_enabled or not (0 <= row < self.rowCount())):
            self.play_row_hl.hide()
            return
        y = self.rowViewportPosition(row)
        self.play_row_hl.setGeometry(
            0, y, self.viewport().width(), self.rowHeight(row))
        self.play_row_hl.raise_()
        self.play_row_hl.show()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fill_title_column()
        self.update_play_row_hl()
        if self.find_bar is not None:
            self.find_bar.place()
