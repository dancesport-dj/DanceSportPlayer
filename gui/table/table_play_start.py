"""Starting playback from the grid: the play glyph, the double-click and the
row's ▶ button, cueing, and the next song the auto-advance goes to.

Split off gui.table.playlist_table, whose PlaylistTable composes it.
"""
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    Qt,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QMessageBox,
)

from gui.common import (
    dblclick_opens_external,
    fmt_track_secs,
    open_in_default_player,
)
from gui.table.row_buttons import BUTTON_ROLE, LOOK_ROLE, PATH_ROLE
from planner import i18n
from planner.music.paths import is_network_path, is_own_share
from planner.playing.play_sets import dblclick_ask_of
from shared import ask
from shared.columns import (
    COL_PLAY,
    COL_RATING,
    COL_REGEN,
    COL_TITLE,
)
from shared.widgets import WARN_TOAST_MS, show_toast

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object

# How long the auto-play scroll takes to glide to the new row: long enough to
# read as a movement, short enough that the list is settled before the operator
# looks back at it.
SCROLL_MS = 260


def missing_tip(path) -> str:
    """What a ❗ row says, as tooltip and on a refused start: the file, and
    the likely reason it is gone."""
    return (i18n.t("⚠ File not found on disk:\n%s") % path + "\n\n"
            + i18n.t("Is the drive unplugged, or was the file moved or renamed? "
                     "It cannot play until it is back."))


class PlayStartMixin(PlaylistTableHost):
    """Starting playback from the grid, and where the auto-advance goes next."""

    @property
    def current_play_row(self) -> int:
        """The row the playing title sits on, or -1.

        Looked up from the play cursor — the id of the playing placement — so
        an edit that moves rows moves the marker with them: a swap carries the
        id along with its track, a re-render hands it back (RunningOrder.adopt),
        and a removal above just renumbers. Nothing writes a new row number back."""
        if self.play_uid is None:
            return -1
        m = self.row_meta.at(self.play_hint)
        if m is None or m.uid != self.play_uid:
            self.play_hint = self.row_meta.row_of(self.play_uid)
        return self.play_hint

    @current_play_row.setter
    def current_play_row(self, row: int):
        m = self.row_meta.at(row)
        self.play_uid = m.uid if m is not None else None
        self.play_hint = row if m is not None else -1

    def on_air_rows(self) -> set[int]:
        """The rows whose title may not be taken away under the music: the one
        that plays or is paused, and the one a desk waits to go on with. A title
        that is only cued is not one, so `current_play_row >= 0` says too much.
        The music goes on while a question is open: ask this after the answer."""
        rows = {self.row_meta.refind(row, str(path))
                for row, path in self.host.waiting_titles()}
        if not self.host.title_cued():
            rows.add(self.current_play_row)
        return {r for r in rows if r is not None and r >= 0}

    def keep_on_air(self, entry) -> bool:
        """True, with a toast, when `entry` is on the air here (`on_air_rows`):
        a Replace or a clean-up leaves it where it is."""
        if not any(self.row_meta.entry_at(r) is entry for r in self.on_air_rows()):
            return False
        show_toast(self, i18n.t("“%s” is playing or comes next — it stays in the list")
                   % entry.title, WARN_TOAST_MS, error=True)
        return True

    @contextmanager
    def _rebuilding_rows(self, ids=None):
        """Rebuild the rows inside this block and every title keeps the id
        its placement had, so the ■ marker follows the playing one wherever
        it lands; `ids` as in RunningOrder.adopt. Yields whether a title was playing, asked before the rows
        change: the cursor is looked up through them."""
        placed = self.row_meta.placements()
        playing = self.current_play_row >= 0
        yield playing
        self.row_meta.adopt(placed, ids)
        self._follow_play_row()

    def _follow_play_row(self):
        """After the rows were rebuilt and their ids handed back: the ■ goes on
        the row the playing title landed on, or the cursor lets go of a title
        that is no longer in the list."""
        if self.current_play_row >= 0:
            self.sync_play_glyph()
        else:
            self.play_uid = None
        self._grey_played_rows()   # the rows were filled before the ids came back

    def sync_play_glyph(self, playing: bool | None = None):
        """Keep the running row's ■/▶ in step with the player: ■ while the music
        runs, ▶ once it is paused — the grid keeps the two characters it always
        had. `playing=None` asks the window for the live state, which is the path
        every re-render takes. A planning preview has no pause, so its running
        row stays ■ — unless the title is only cued (loaded, never started),
        which shows ▶ like any title that is not playing."""
        row = self.current_play_row
        if row < 0 or not self._play_glyph(row):
            return
        if not self.pauses_on_stop():
            self._set_play_glyph(row, playing is not None or not self._player_stopped())
            return
        if playing is None:
            playing = self.host.is_player_running()
        self._set_play_glyph(row, playing)

    def _play_glyph(self, row: int) -> str:
        """The ▶ / ■ on `row`'s play button, "" where the row has none."""
        it = self.item(row, COL_PLAY)
        return (it.data(BUTTON_ROLE) or "") if it is not None else ""

    def _set_play_glyph(self, row: int, playing: bool):
        it = self.item(row, COL_PLAY)
        if it is not None and it.data(BUTTON_ROLE):
            idle = "❗" if it.data(LOOK_ROLE) == "missing" else "▶"
            it.setData(BUTTON_ROLE, "■" if playing else idle)

    def _player_stopped(self) -> bool:
        """The window's player stands fully stopped — a cued title, not a
        paused one."""
        return self.host.is_player_stopped()

    def mouseDoubleClickEvent(self, event):
        """Route a double-click by the row under the CURSOR, not by Qt's
        cellDoubleClicked signal.

        Qt emits that signal only when the second press lands on the very index
        the first press stored — anything that moves the rows in between (the
        grid scrolling itself, a deck header re-laying out on focus, an internal
        drag starting) makes the whole double-click vanish without a trace. At
        the desk that reads as "double-click is broken", and a title that will
        not start is the one thing playing mode may not do."""
        super().mouseDoubleClickEvent(event)
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position().toPoint()
        row = self.rowAt(pos.y())
        col = self.columnAt(pos.x())
        if col == COL_RATING:
            return          # two quick ★ clicks, not "play this title"
        if row >= 0:
            self._on_row_double_clicked(row, col)

    # ── Double-click → play (playing mode) / open the file (planning mode) ─────
    def dblclick_plays(self) -> bool:
        """True where a double-click STARTS the title, False where it only cues
        it on the player — ⚙ Settings → ▶ Player, one switch for
        every list. Off by default: it cues (a 🏆 heat starts on ⏯, when the
        couples stand)."""
        return bool(self.host.settings().get("dblclick_plays", False))

    def _dblclick_asks(self) -> bool:
        """❓ True where a double-click on another title asks before it stops
        the one on the speakers — part of both play sets (⚙ Settings → 🎛
        Play sets) and on in both. A list saved before it existed asks; a
        window that keeps no list values asks as the 🏆 set does."""
        vals = self.host.list_vals()
        if vals is not None:
            return bool(vals.get("dblclick_ask", True))
        return dblclick_ask_of(self.host.settings(), "tournament")

    def _ask_stop_playing(self, title: str) -> bool:
        """Yes/No: stop the playing title for `title`. Defaults to No, so a
        stray Enter keeps the music on the floor."""
        text = (i18n.t("A title is playing. Stop it and start “%s”?")
                if self.dblclick_plays()
                else i18n.t("A title is playing. Stop it and cue “%s”?"))
        ans = ask.confirm(self, i18n.t("Stop the playing title?"), text % title, default=False)
        return ans

    def ask_resume_mark(self, title: str, ms: int, running: bool = True) -> str | None:
        """`title` has a ↩ time marker at `ms` and is about to start: where does
        it start? "mark", "top" (the marker goes) or None. While another title is
        playing, starting it stops that one, so this one question stands in for
        the stop question. Enter takes "At the marker"; Escape cancels."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(i18n.t("Reset the time marker?"))
        box.setText((i18n.t("A title is playing. “%s” has a time marker at %s.\n"
                            "Stop the playing title and start it from where?")
                     if running else
                     i18n.t("“%s” has a time marker at %s.\nStart it from where?"))
                    % (title, fmt_track_secs(ms // 1000)))
        # From the beginning is the usual case, so it sits first. Both are
        # Accept buttons: the button order then follows the order added here.
        top_btn = box.addButton(i18n.t("From the beginning"),
                                QMessageBox.ButtonRole.AcceptRole)
        mark_btn = box.addButton(i18n.t("At the marker"),
                                 QMessageBox.ButtonRole.AcceptRole)
        cancel_btn = box.addButton(i18n.t("Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(mark_btn)   # Enter = at the marker; Escape still cancels
        box.setEscapeButton(cancel_btn)
        box.exec()
        clicked = box.clickedButton()
        return "mark" if clicked is mark_btn else "top" if clicked is top_btn else None

    def confirm_marked_start(self, row: int, path) -> bool:
        """▶ or Space on a title that carries a ↩ time marker: it would start at
        the marker without a word, so ask where it starts. False when cancelled.
        Only playing mode spends a marker (the planning player starts a title at
        its top), and the row already on the player is paused or stopped, not
        started, so neither asks. A double-click has its own question above."""
        mark_ms = self.resume_marks.get(str(path))
        if not mark_ms or not self.play_hl_enabled or row == self.current_play_row:
            return True
        entry = self.row_meta.entry_at(row)
        choice = self.ask_resume_mark(entry.title if entry else Path(str(path)).stem,
                                       mark_ms, self.host.is_player_running())
        if choice == "top":
            self.host.clear_resume(path)
        return choice is not None

    def _on_row_double_clicked(self, row: int, _col: int):
        """Playing mode PLAYS the row (or cues it — see `dblclick_plays`);
        planning mode plays it here like its ▶ (mini player and all) — or opens
        the file externally when ⚙ Settings say so (`dblclick_opens_external`,
        off by default) — and an EMPTY slot opens 📚 the library on the dance
        that belongs in it.

        At the desk a double-click on a title has to put it on the speakers —
        handing the file to whatever the OS calls a music player, mid-tournament,
        is the one thing it must not do. While planning a double-click auditions
        a track you are unsure about: in the mini player, or in the OS player for
        whoever asked for that (on a Mac it starts Apple's Music app).

        A row that is already playing is left alone rather than toggled off. The
        ■ button is right there, and silence in the middle of a heat is not
        something a stray double-click should be able to cause.

        A double-click on ANOTHER row stops the playing title just the same,
        whether it plays or cues the new one — so while music is on it asks
        first, unless the list's ❓ play value says not to (`dblclick_asks`).
        Where that title has a ↩ marker and would start, the question is where
        it starts (`ask_resume_mark`), and ❓ does not waive that one.
        """
        if not (0 <= row < len(self.row_meta) and self.row_meta[row]):
            return
        meta = self.row_meta[row]
        entry = meta.entry
        if not (entry and entry.path):
            self._browse_for_empty_slot(meta)
            return
        if self._start_refused(row, entry.path):
            return
        if not self.play_hl_enabled:
            if dblclick_opens_external():
                open_in_default_player(Path(entry.path), self)
            elif row != self.current_play_row:   # ▶ would toggle it off
                self.on_play_click(row, entry.path)
            return
        if row == self.current_play_row:
            return          # never touch the title that is on the speakers
        running = self.host.is_player_running()
        mark_ms = self.resume_marks.get(str(entry.path))
        if running and mark_ms and self.dblclick_plays():
            choice = self.ask_resume_mark(entry.title, mark_ms)
            if choice is None:
                return
            if choice == "top":
                self.host.clear_resume(entry.path)
        elif (running and self._dblclick_asks()
                and not self._ask_stop_playing(entry.title)):
            return
        if self.dblclick_plays():
            self.on_play_click(row, entry.path)
            return
        # Cue only: the same route a drop onto the player card takes — load it,
        # show it, leave it silent, and point the playing-row marker here so ⏭
        # walks on from this title.
        self.host.cue(str(entry.path))

    def _browse_for_empty_slot(self, meta):
        """Double-click on an unfilled grid slot → 📚 the library, filtered to the
        dance and class that slot is waiting for.

        The same jump 📊 the gap dashboard makes, taken from the deck side: the
        hole is right there on the screen, so the shortest way to fill it by hand
        is to be shown what could go in it. Playing mode has no holes to fill and
        keeps the double-click to itself.
        """
        if self.play_hl_enabled or not meta.dance:
            return
        self.host.show_library_filtered(dance=meta.dance, cls=self.dance_class)

    def _on_row_button(self, row: int, col: int):
        """A row's ▶ or ↺ was clicked (RowButtonDelegate)."""
        if col == COL_PLAY:
            it = self.item(row, COL_PLAY)
            path = it.data(PATH_ROLE) if it is not None else None
            if (path is not None and not self._start_refused(row, path)
                    and self.confirm_marked_start(row, path)):
                self.on_play_click(row, path)
        elif col == COL_REGEN:
            self._regen(row)

    def scroll_row_into_play_view(self, row: int):
        """Bring a starting title into view — and when it wasn't fully on
        screen, put it at the TOP instead of just barely inside.

        What the operator needs to see once a title starts is what comes after
        it, so the free room belongs below the running row, not above it.
        A row that is already fully visible is left where it is: no jump on
        every auto-advance.

        The move itself is animated. A list that snaps to a new position leaves
        the operator hunting for the row that just started; a short glide keeps
        the eye on it."""
        item = self.item(row, COL_TITLE)
        if item is None:
            return
        rect = self.visualItemRect(item)
        whole = rect.height() > 0 and self.viewport().rect().contains(rect)
        bar = self.verticalScrollBar()
        start = bar.value()
        # Let Qt work out where that hint lands, then put the bar back and
        # travel there ourselves. Both setValue calls happen before the next
        # repaint, so nothing of the jump is ever on screen.
        self.scrollToItem(item, QAbstractItemView.ScrollHint.EnsureVisible
                          if whole else QAbstractItemView.ScrollHint.PositionAtTop)
        target = bar.value()
        if target == start:
            return
        bar.setValue(start)
        if self.scroll_anim is None:
            self.scroll_anim = QPropertyAnimation(bar, b"value", self)
            self.scroll_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
            self.scroll_anim.setDuration(SCROLL_MS)
        self.scroll_anim.stop()
        self.scroll_anim.setStartValue(start)
        self.scroll_anim.setEndValue(target)
        self.scroll_anim.start()

    def _start_refused(self, row: int, path) -> bool:
        """A click, double-click or Enter on a title whose file is gone is
        refused BEFORE anything stops, so the running title plays on. Checked
        at the press, not when the row was filled: a file that came back (drive
        plugged in again) plays, one that vanished since gets its ❗ now."""
        if row == self.current_play_row or self.host.file_there(path):
            return False
        it = self.item(row, COL_PLAY)
        if it is None or it.data(LOOK_ROLE) != "missing":
            self.refresh_paths([path])
        show_toast(self, missing_tip(path), WARN_TOAST_MS, error=True)
        return True

    def on_play_click(self, row: int, path):
        """Toggle play/stop when a row's ▶/■ button is clicked."""
        # A cued row in planning shows ▶, so its click starts it (switch branch)
        # — the plain stop below would unload a title that never played.
        cued = not self.pauses_on_stop() and self._player_stopped()
        if row == self.current_play_row and not cued:
            if self.pauses_on_stop():
                # Desk: pause instead of unloading — position and source stay,
                # exactly like Space and the player card's ⏯ (whose state pushes
                # the glyph back here via sync_play_glyph).
                self.host.toggle_play()
                return
            # Same row → stop
            self._set_play_glyph(row, False)
            self.current_play_row = -1
            if self.play_cb:
                self.play_cb(None)
        else:
            # Different row (or nothing playing) → switch
            if self.current_play_row >= 0:
                self._set_play_glyph(self.current_play_row, False)
            self.current_play_row = row
            self.sync_play_glyph(True)
            # Keep the running title in sight and focused — matters most when
            # auto-advance / ⏭ picked the row, not a click.
            if self.item(row, COL_TITLE) is not None:
                self.scroll_row_into_play_view(row)
                self.setCurrentCell(row, COL_TITLE)
            self.playRequested.emit(self)   # let MainWindow stop the other decks
            if self.play_cb:
                self.play_cb(path)
        self.update_play_row_hl()

    def first_track_path(self) -> Path | None:
        """Path of the first row that holds a real song, or None for an empty
        deck. Round and dance headers carry no meta, so they are skipped."""
        for entry in self.row_meta.entries():
            if getattr(entry, "path", None):
                return Path(entry.path)
        return None

    def cue_row(self, row: int, scroll: bool = True):
        """Make `row` the running row for a title that is cued, not started, so
        ⏭ / ⏮ continue from it. scroll=False marks it without bringing it into
        view — for a cue the operator did not ask for."""
        if self.current_play_row == row:
            return
        if self.current_play_row >= 0:
            self._set_play_glyph(self.current_play_row, False)
        self.current_play_row = row
        self.sync_play_glyph()   # cued, not started → ▶ at the desk
        if scroll:
            self.scroll_row_into_play_view(row)
        self.update_play_row_hl()

    def on_playback_stopped(self):
        """Call this when the media player stops naturally (end of song)."""
        if self.current_play_row >= 0:
            row = self.current_play_row
            self._set_play_glyph(row, False)
            self.current_play_row = -1
            self.update_play_row_hl()

    def next_song_row(self, row: int, step: int) -> tuple[int, Path | None]:
        """First row holding a real song before/after `row` (step = -1 / +1),
        skipping round/dance headers. Returns (-1, None) at either end."""
        r = row + step
        while 0 <= r < len(self.row_meta):
            meta = self.row_meta[r]
            if meta:
                entry = meta.entry
                if entry is not None and not self._foreign_unc(entry.path):
                    return r, entry.path
            r += step
        return -1, None

    def _foreign_unc(self, path) -> bool:
        """A network line from someone else's playlist with no local copy:
        the auto-advance passes it by, as no file is behind it to open."""
        return (is_network_path(path)
                and not is_own_share(path, self.host.settings())
                and not self.host.file_there(path))
