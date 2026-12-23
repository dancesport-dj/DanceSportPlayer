"""⏭ What plays next when a title ends: the next title of the list (or the
list again when it loops), the pause armed into it, the ▶ next-up line, and
the 🌙 closing song after a planned stop.

A desk mixin (item 31): player.window.desk.Desk inherits AutoAdvanceMixin.
The decks, the settings, the output mix, the status bar, the wall's pads and
the resume marks it reads on `self.win`. AutoAdvanceWindowMixin keeps the
keyboard hand-off on the window, where PlayerControlMixin inherits it.
"""
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
)
from PySide6.QtWidgets import QApplication

from planner import i18n, terms
from planner.music.paths import resolve_file
from planner.settings_defaults import setting
from planner.terms import dance_name
from player.window.main_pause import live_target
from shared.columns import (
    COL_TITLE,
)

# The desk's table, named in annotations only: the evening is handed one
# and never builds one, so it must not import the desk at runtime.
if TYPE_CHECKING:
    from gui.table.playlist_table import PlaylistTable
    from player.audio.between_dances import ListPlace

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost, MainWindowHost
else:
    DeskHost = MainWindowHost = object

log = logging.getLogger("dancesport.gui.player")

# The ends a title reaches by itself. 🔉↓ by hand ("fade-out finished") and the
# ⏸ break button ("play length") end it too, but someone chose to.
PLAYED_ENDS = frozenset({"end of file", "play length reached", "crossfade",
                         "trailing silence", "PD highlight stop"})


class AutoAdvanceMixin(DeskHost):
    """Which title follows the one that ends, and the pause into it."""

    def _next_song_to_advance(self) -> tuple[PlaylistTable, int, Path] | None:
        """(table, row, path) of the song AFTER the one currently playing, or
        None. Must be resolved BEFORE the play buttons are reset — afterwards
        no table remembers which row was active."""
        for t in self.win._deckset.all_tables:
            row = t.current_play_row
            if row < 0:
                continue
            if self._looping():
                m = t.row_meta.at(row)
                if m is not None and m.entry is not None:
                    return t, row, m.entry.path
            nrow, npath = t.next_song_row(row, +1)
            if nrow >= 0 and npath:
                return t, nrow, npath
            return self._list_starts_again(t)
        return None

    def _drop_played_title(self, reason: str):
        """🗑 ⚙ Remove played titles: the title that just ended by itself
        leaves its list. Called once the advance is armed, which needed its
        row; the armed target is found again by its file (`live_target`).
        A title ended by hand (🔉↓, ⏸) or repeating under 🔁 stays."""
        if (reason not in PLAYED_ENDS or self._looping()
                or not setting(self.win._settings, "remove_played")
                or not self.win._is_playing_mode()):
            return
        table, row = self.win._playing_row()
        if table is None:
            return
        entry = table.row_meta.entry_at(row)
        # The marker first: removing the running row would stop the music.
        table.on_playback_stopped()
        if table.drop_title_rows([row]):
            log.info("🗑 Played title removed\n"
                     "file: %s", Path(entry.path).name if entry else "?")

    def _looping(self) -> bool:
        """🔁 on the player card: this title starts again instead of whatever
        would otherwise follow it."""
        return self._big_player is not None and self._big_player.loop_mode()

    def _loop_runs_full(self) -> bool:
        """🔁 on and not answered with "play length": the title runs its file."""
        bp = self._big_player
        return self._looping() and bp is not None and not bp.loop_cut()

    def _list_starts_again(self, t) -> tuple[PlaylistTable, int, Path] | None:
        """The list has run out: with 🔁 on, its own first song is what comes
        next. Off — the tournament case — nothing does.

        One switch for the whole app (⚙ Settings), but only where the deck
        this list is on advances by itself: with ✋ nothing runs past an end.
        🗑 Remove played titles turns it off: the list empties as it plays."""
        settings = self.win._settings
        if not (setting(settings, "repeat_list") and not setting(settings, "remove_played")
                and self._deck_advance(t)):
            return None
        nrow, npath = t.next_song_row(-1, +1)
        if nrow < 0 or not npath:
            return None
        return t, nrow, npath

    def _refresh_next_up(self):
        """Put what comes AFTER the running song on the big player card — and
        warn one song early when the round ends here, instead of only flashing
        🏁 once it is already over."""
        if not self._big_player:
            return
        # ⏹ A planned stop at the end of this title is what comes next.
        stop = self.play_panel.stop_text() if self._playing_advance() else ""
        if stop and self.play_panel.stop_due(
                datetime.now() + timedelta(seconds=self._music_left() or 0)):
            self._big_player.set_next_up(i18n.t("⏹  Stops after this title"))
            return
        tail = f"  ·  {stop}" if stop else ""
        # During the auto-advance pause nothing is "playing", so no table can
        # resolve a follower — the armed advance IS the next song.
        nxt = self._next_song_to_advance() or live_target(self._between.pending)
        if nxt is None:
            self._big_player.set_next_up(stop)
            return
        t, nrow, npath = nxt
        if self._looping():
            # Nothing "comes after" a looping title — it comes again.
            self._big_player.set_next_up(f"🔁  {npath.stem}  ·  again{tail}")
            return
        row = t.current_play_row
        nmeta = t.row_meta.at(nrow)
        if t.row_meta.ends_round(row, nrow):
            cur = t.row_meta.at(row)
            assert cur is not None   # ends_round: the row is in the list
            self._big_player.set_next_up(f"🏁  {terms.round_name(cur.round_name) or 'Round'} ends here")
            return
        code = nmeta.dance if nmeta is not None else ""
        dance = dance_name(code, code)
        self._big_player.set_next_up(
            (f"⏭  {dance}  ·  {npath.stem}" if dance else f"⏭  {npath.stem}") + tail)

    def _focus_next_song(self):
        """Put the cursor on the song that comes next.

        With auto-advance off nothing starts by itself, so the operator has to
        find the next row and press play on it — the one moment they are busy
        watching the floor. Selecting it (and scrolling it into view) means the
        row is already under the finger, exactly as the 🏁 end-of-round case
        does. Nothing is played; the end cues it (see _cue_next_song).
        """
        nxt = self._next_song_to_advance()
        if nxt is None:
            return
        t, nrow, _npath = nxt
        t.setCurrentCell(nrow, COL_TITLE)   # scrolls it into view by itself
        self.win._hand_keys_to(t)
        self._between.cue_next = nxt


    def _cue_next_song(self):
        """Load the title `_focus_next_song` picked — on the card, silent — so
        ⏯ starts it. Called once the end has released the old title: cued
        before that, the end would unload it again.

        🌙 After a planned stop with a closing song, that song plays first;
        the next title keeps waiting and is cued when the song ends."""
        closing, self._between.closing = self._between.closing, None
        if closing is not None:
            self._playback.closing = closing
            log.info("🌙 Closing song\n"
                     "file: %s", closing.name)
            self._play_or_stop(closing)
            return
        nxt = live_target(self._between.cue_next)
        self._between.cue_next = None
        if nxt is None:
            return
        t, nrow, npath = nxt
        self._play_or_stop(npath, start=False)
        t.cue_row(nrow, scroll=False)

    def _queue_auto_advance(self):
        """Arm the between-songs pause if Playing mode + auto-advance are on.

        Auto-advance as the PLAYING deck has it — every list carries its own
        answer (see `_deck_advance`)."""
        if self._closing_on_air():
            # 🌙 The closing song has ended: the title the stop put under the
            # cursor is still waiting — `_cue_next_song` cues it now.
            self._playback.closing = None
            return
        self._between.cue_next = None
        if not self.win._is_playing_mode():
            return
        advancing = self._playing_advance()
        # 🔁 holds the evening on ONE title. That is not the list walking on, so
        # it does not wait for the switch that walks it.
        if not self._looping() and not advancing:
            self._focus_next_song()
            return
        # ⏹ The planned stop. A 🔀 crossfade has already brought the next
        # title in: that end still counts, but it cannot stop anything.
        crossfading = self._between.xfade.fading
        if advancing and self.play_panel.stop_title_ended(
                datetime.now(), can_stop=not crossfading):
            self._between.stop_note = i18n.t("⏹  Stopped as planned")
            self._set_countdown(self._between.stop_note)
            self._focus_next_song()
            closing = self._between.closing = self._closing_song_path()
            self.win.statusBar().showMessage(
                i18n.t("⏹ Stopped as planned — 🌙 the closing song plays, then ⏯ the next title.")
                if closing is not None else
                i18n.t("⏹ Stopped as planned — ⏯ plays the next title."), 8000)
            log.info("⏹ Stopped as planned\n"
                     "closing song: %s\n"
                     "next title cued, waiting for ⏯",
                     closing.name if closing is not None else "none")
            return
        nxt = self._next_song_to_advance()
        if nxt is None:
            self._report_unreadable()   # the list's end ends its last round
            return
        t, nrow, _npath = nxt
        row = t.current_play_row
        if t.row_meta.ends_round(row, nrow):
            cur = t.row_meta.at(row)
            assert cur is not None   # ends_round: the row is in the list
            self._finish_round(cur.round_name, nxt)
            return
        if self._looping() or nrow <= row:
            log.info("🔁 Repeat\n"
                     "what: %s\n"
                     "next: %s",
                     "this title" if self._looping() else "the list from the top",
                     Path(nxt[2]).name)
        # Both halves, not the seconds alone: 🔁 can reach this line with ⏭
        # auto-advance off, and the panel calls a pause impossible in that
        # state — so a gap here would be one the app says does not exist.
        # `pause_available()` asks the panel's switch; this deck's is what
        # counts.
        gap = self._engine_pause_secs() if advancing else 0
        self._between.arm(nxt, gap, time.monotonic())
        if self._big_player:
            self._big_player.set_pause_active(True)   # show ⏱➕ extend
        # ⏩ Preload: hand the next file to the backend NOW, so the end of the
        # pause is a bare play() instead of a full open-and-probe of the file
        # (the WMF backend takes a noticeable moment for that).
        if self.player:
            url = self._source_url(nxt[2])
            if self.player.source() != url:   # 🔀 a crossfade opened it already
                # Errors still queued for the title that just ended are not
                # this file's (see _load_track): it would be skipped for nothing.
                self._set_deck_source(url)
        # …and measure its loudness in the same breath, if nobody ever did: the
        # pause is exactly the room for that decode, so the advance itself never
        # has to hold the next title back to get its level right.
        self._await_loudness(Path(nxt[2]), False)
        if getattr(self.win, "cart_voices", None) is not None:
            if gap > 0:
                self.win._start_pause_pads()   # ▶ the wall's 🎶 queue fills the pause
            self.win._cart_follow_deck(None)   # 🎶 a Paso Doble next keeps the bed down
        self._fade_timer.start()

    def _finish_round(self, round_name: str, nxt: tuple[PlaylistTable, int, Path]):
        """🏁 The round is over — tournament flow: the couples change, the
        operator starts the next round (`nxt` is its first title) by hand."""
        t, nrow, _npath = nxt
        self._report_unreadable()
        rn = round_name or i18n.t("Round")
        self._set_countdown(i18n.t("🏁  %s finished") % rn)
        self.win.statusBar().showMessage(
            i18n.t("🏁 %s finished — auto-advance stopped.") % rn, 8000)
        # ⏯ on the big player picks up here with the next round.
        self._between.round_start = nxt
        # Point the operator at what comes next: focus + flash the
        # following round's header and its first song row.
        t.setCurrentCell(nrow, COL_TITLE)
        self.win._hand_keys_to(t)
        hdr = t.row_round_hdr.get(nrow, -1)   # -1 = 🚫 no-grouping view
        flash = [hdr, nrow] if hdr >= 0 else [nrow]
        t.flash_rows(flash, QColor(187, 222, 251))

    def _follow_the_list(self) -> bool:
        """The pause's next title may have moved, or been taken out of its
        list: then the one after it comes, or the round is over as after its
        last title. False when that ended the pause."""
        pending = self._between.pending
        assert pending is not None   # both callers are in a pause
        there = live_target(pending)
        if there is not None:
            self._between.keep(there)
            return True
        place = self._between.place
        # No place: gone before it was ever seen in the list.
        nxt = self._after_the_removed(pending, place) if place is not None else None
        if nxt is None or place is None:
            self._reset_playback_ui(
                i18n.t("⏹ The next title was removed during the pause — nothing was started."))
            return False
        t, nrow, npath = nxt
        log.info("⏭ The next title was removed during the pause\n"
                 "removed: %s\n"
                 "next: %s", Path(pending[2]).name, Path(npath).name)
        if nrow >= pending[1] and t.row_meta[nrow].round_name != place.round_name:
            self._reset_playback_ui("")
            self._finish_round(place.round_name, nxt)
            return False
        self._between.retarget(nxt)
        self._set_deck_source(self._source_url(npath))
        self._await_loudness(Path(npath), False)
        self._refresh_next_up()
        return True

    def _after_the_removed(self, gone: tuple[PlaylistTable, int, Path],
                           place: ListPlace) -> tuple[PlaylistTable, int, Path] | None:
        """The title that follows now that the pause's own is gone from its list."""
        t = gone[0]
        row = place.follower_row(t.row_meta, gone[1])
        if row >= 0:
            row, path = t.next_song_row(row - 1, +1)   # passes by what has no file here
            if path:
                return t, row, path
        return self._list_starts_again(t)

    def _fire_pending_advance(self):
        """End the between-songs pause now and start the queued next song."""
        if self._between.pending is None or not self._follow_the_list():
            return
        nxt = self._between.release()
        assert nxt is not None   # the pause goes on, so it has its title
        t, nrow, npath = nxt
        self._set_fade_indicator(False)
        if self._big_player:
            self._big_player.set_pause_active(False)
        self._between.lead_in()
        # ↩ The list walking on has nobody to ask where a marked title starts
        # (a click does): from the top, as "From the beginning" would.
        self.win._clear_resume(npath)
        t.on_play_click(nrow, npath)   # handles the ▶/■ markers + playback
        t.scroll_row_into_play_view(nrow)

    def _on_player_next(self):
        """⏭ on the big player: during a running auto-advance pause, skip the
        rest of the pause and start the next song; the wall's 🎶 beds dip
        under it on their own. A call still to come is kept: it starts at
        once and the title follows it (`_skip_to_call`). Outside a pause,
        just step the deck
        to the next row."""
        if self._between.pending is not None:
            if self._skip_to_call():
                return
            self.announcer.stop()   # the cue was for THIS pause, which is over
            self._fire_pending_advance()
            return
        if self._crossfade_skip():   # 🔀 fades into the next title instead
            return
        self._preview_skip(+1)

    def _closing_song_path(self) -> Path | None:
        """🌙 The closing song set on the ▶ panel, if its file is there."""
        raw = self.play_panel.closing_song()
        if not raw:
            return None
        if resolve_file(raw, self.win._settings) is None:
            log.warning("🌙 Closing song not found\n"
                        "file: %s", raw)
            self.win.statusBar().showMessage(
                i18n.t("🌙 Closing song not found: %s") % Path(raw).name, 8000)
            return None
        return Path(raw)

    def _closing_on_air(self) -> bool:
        """🌙 The closing song is the deck's title."""
        c = self._playback.closing
        return c is not None and c == self._playback.path

    def _closing_tick(self) -> bool:
        """🌙 One tick of the closing song: at the music's level, the
        countdown running to its file's end. True while it plays — no play
        length, no "played" mark, no stop rule applies to it."""
        player = self.player
        if not self._closing_on_air() or player is None:
            return False
        if self.win._mix.fade != 1.0:
            self.win._mix.fade = 1.0
            self._apply_volume()
        left = max(0, player.duration() - player.position()) / 1000.0
        r = int(left / max(0.01, player.playbackRate()) + 0.999)
        self._set_countdown(f"🌙  {r // 60}:{r % 60:02d}")
        return True


class AutoAdvanceWindowMixin(MainWindowHost):
    """The advance's window half: the keyboard for the row put under the finger."""

    def _hand_keys_to(self, table):
        """⏎ Enter is the list's own key (Space is caught app-wide), so the row
        put under the finger needs the keyboard too: a click on the player's
        controls during the title took it away (Marcel, 2026-12-03). Not from
        a field being typed into, and not while another window is in front."""
        fw = QApplication.focusWidget()
        if QApplication.activeWindow() is not self or (
                fw is not None and fw.testAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled)):
            return
        table.setFocus(Qt.FocusReason.OtherFocusReason)
