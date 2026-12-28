"""Playing mode, the desk's half: the ⏹/⏯ buttons, the play timer and
countdown, the 🔉 fade stop and 🛑 hold, the play log and the cued title.

Split off player.window.main_player for item 31: PlayerDeskMixin is a base
of player.window.desk.Desk and reads the window on `self.win`; the window
half, PlayerControlMixin, stays in main_player.
"""
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QUrl,
)
from PySide6.QtWidgets import (
    QMessageBox,
)

from planner import i18n
from planner.dances import Dance
from planner.playing.celebration import (
    celebrate_down_secs,
)
from player.audio.between_dances import ListPlace
from player.audio.mix import hand_fade_secs
from player.audio.play_log_writer import Play, post_play
from player.window.main_pause import slot_target
from shared.audio.playback import (
    audible_played_secs,
)
from shared.columns import (
    COL_TITLE,
)
from shared.stores import (  # auto-resolved
    save_settings,
)

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QMediaPlayer
    HAS_MULTIMEDIA = True
else:
    try:
        from PySide6.QtMultimedia import QMediaPlayer
        HAS_MULTIMEDIA = True
    except ImportError:
        QMediaPlayer = None
        HAS_MULTIMEDIA = False

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost
else:
    DeskHost = object

log = logging.getLogger("dancesport.gui.player")


def log_song_action(host, what: str, *extra: str):
    """The one line for something the operator did with the song: what, which
    file, where it stood, then `extra` lines (a fade's length). A function, not
    a method: the desk fakes of the tests borrow the mixin's methods one by one.
    A log line must never be what breaks a fade, so what is missing reads 00:00."""
    player = getattr(host, "player", None)

    def ms(name: str) -> int:
        read = getattr(player, name, None)
        return read() if read is not None else -1

    path = host._playback.path
    log.info("%s\nfile: %s\nposition: %s / %s" + "\n%s" * len(extra),
             what, path.name if path else "?", fmt_clock(ms("position")),
             fmt_clock(ms("duration")), *extra)


def skip_step_target(tables, step: int):
    """(table, row, path) a ⏮/⏭ by `step` lands on, None with no playing row."""
    for t in tables:
        if t.current_play_row >= 0:
            return (t, *t.next_song_row(t.current_play_row, step))
    return None


def _list_folder(table) -> str:
    """The folder of the .m3u a list was loaded from or saved to, "" for none."""
    m3u = getattr(table, "m3u_path", None) if table is not None else None
    return str(Path(m3u).parent) if m3u else ""


def fmt_clock(ms: int) -> str:
    """Milliseconds → mm:ss.mmm for the log (h:mm:ss.mmm from an hour on). The
    player's own labels (`fmt_ms`) drop the milliseconds; a log has to keep them,
    since a fade or a cut is reconstructed to the tenth of a second."""
    ms = max(0, int(ms))
    secs, milli = divmod(ms, 1000)
    mins, sec = divmod(secs, 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}:{mins:02d}:{sec:02d}.{milli:03d}"
    return f"{mins:02d}:{sec:02d}.{milli:03d}"


def fade_state_lines(host) -> tuple[str, ...]:
    """The fades under way when the song was played or paused, one line each:
    the 🌅 fade-in with its length and how far up it is, the 🔉↓ fade-out with its
    length and what is left, the 🔀 crossfade with its length and how far the
    incoming title is up. "fade: none" when none runs, so a line without one
    is never a question. Reads with getattr: a log line must not break."""
    lines = []
    xfade = getattr(getattr(host, "_between", None), "xfade", None)
    if xfade is not None and getattr(xfade, "fading", False):
        up = getattr(getattr(getattr(host, "win", host), "_mix", None), "fade_in", 1.0)
        lines.append("crossfade: %.1fs, %d%% in" % (xfade.length, round(up * 100)))
    playback = getattr(host, "_playback", None)
    secs = getattr(playback, "fade_in_secs", 0.0) or 0.0
    if getattr(playback, "fade_in_from", None) is not None and secs > 0:
        up = getattr(getattr(getattr(host, "win", host), "_mix", None), "fade_in", 1.0)
        lines.append("fade in: %.1fs, %d%% up" % (secs, round(up * 100)))
    fade = getattr(host, "_fade_now", None)
    if fade is not None and getattr(fade, "running", False):
        lines.append("fade out: %.1fs, %.1fs left" % (fade.total, max(0.0, fade.remaining())))
    return tuple(lines) or ("fade: none",)

class PlayerDeskMixin(DeskHost):
    """The playing desk's own part of playing mode: the ⏹/⏯ buttons, the play
    timer and countdown, the 🔉 fade stop and 🛑 hold, the play log, the cued
    title and its marker questions, and the play settings of its panel."""

    # A stop or a 🛑 hold left the output where the fade took it; the next start
    # puts the level back (see _on_playback_state).
    level_owed = False

    def _save_play_settings(self):
        # The set values belong to the list on the panel. The copies below are
        # only what a fresh panel starts on before any list is shown.
        self._store_panel_into_list()
        self.win._settings["play_secs"] = self.play_panel.play_secs()
        self.win._settings["fade_secs"] = self.play_panel.fade_secs()
        self.win._settings["fade_inside"] = self.play_panel.fade_inside()
        # The seconds as set, also while the switch is off — like the pause's.
        self.win._settings["xfade_secs"] = self.play_panel.xfade_setting_secs()
        self.win._settings["xfade_on"] = self.play_panel.xfade_on()
        self.win._settings["xfade_curve"] = self.play_panel.xfade_curve()
        self.win._settings["timed_enabled"] = self.play_panel.timed_enabled()
        self.win._settings["auto_advance"] = self.play_panel.auto_advance()
        self.win._settings["stop_at_mode"] = self.play_panel.stop_at_mode()
        self.win._settings["closing_song"] = self.play_panel.closing_song()
        # The configured seconds, not the effective 0 of a switched-off pause —
        # so the number is still there when it's switched back on.
        self.win._settings["pause_secs"] = self.play_panel.pause_setting_secs()
        self.win._settings["pause_enabled"] = self.play_panel.pause_enabled()
        # ⏸♪ can only jump into a pause that is going to happen.
        if self._big_player:
            self._big_player.set_pause_available(
                self._engine_pause_available())
        self.win._settings["pd_highlight_stop"] = self.play_panel.pd_highlight_stop()
        self.win._settings["pd_highlight_n"] = self.play_panel.pd_highlight_n()
        self.win._settings["pd_start_delay"] = self.play_panel.pd_start_delay()
        self.win._settings["announce_next"] = self.play_panel.announce_next()
        # The waveform or the seek bar, never both: no choice left to keep.
        self.win._settings.pop("replace_seek_bar", None)
        self.win._settings.pop("hide_seek_bar", None)
        self.win._settings["presenter_screen"] = self.play_panel.presenter_screen()
        self.win._settings["presenter_screen_name"] = \
            self.play_panel.presenter_screen_name()
        self.win._settings["keep_awake"] = self.play_panel.keep_awake()
        self.win._refresh_wake_lock()
        save_settings(self.win._settings)
        # Toggling the PD options mid-song must re-arm (or disarm) the stop.
        if self._playback.dance == Dance.PD and self._playback.path is not None:
            if self._pd_highlight()[0]:
                self._ensure_pd_highlights(self._playback.path)
            else:
                self.pd_stop_at = None
        # Play length / timed toggle changed → refresh the ⏳ display too.
        self._sync_big_player_limit()

    def _stop_play_timer(self):
        """Halt the tick engine, cancel any pending auto-advance and restore
        full volume for the next song."""
        self._fade_timer.stop()
        self._drop_on_air()
        paused = self._between.pending is not None
        self._between.cancel()
        if paused and getattr(self.win, "cart_voices", None) is not None:
            self.win._cart_follow_deck(None)   # 🎶 no Paso Doble is coming now
        self.pd_stop_at = None
        self._fade_now.cancel()
        self._follow_fade(None)
        self._set_fade_indicator(False)
        # The level goes back only when the next song starts (see
        # _on_playback_state): every caller stops the player now, and a full
        # level pushed before that stop lands is heard as a blip after a fade.
        self.win._mix.fade = 1.0
        self.level_owed = True
        self._set_countdown("")
        if self._big_player:
            self._big_player.set_pause_active(False)

    def _set_countdown(self, text: str):
        """Show the countdown/status on the left Playing panel; mirror it onto
        the big-player card ONLY during the between-songs pause — nothing
        sounds then, and the card is where the desk looks. The 🐂 wait before
        a Paso Doble has its own place there (`set_wait`). In normal play the
        panel's sand clock + the card's adjusted-time line already cover it,
        so a card countdown would double the ⏳. An empty text brings back
        the ⏹ planned-stop note while the next title waits for ⏯."""
        self.play_panel.set_countdown(text or self._between.stop_note)
        if self._big_player:
            self._big_player.set_countdown(
                text if self._between.pending is not None else "")

    def _set_fade_indicator(self, on: bool):
        """Blink the big player orange while a fade-out ramps the song down --
        a fade is otherwise a silent thing to watch happen."""
        if self._big_player:
            self._big_player.set_fading(on)

    def fade_out_to_quit(self) -> int:
        """✕ with music sounding: the title on this desk over its list's fade
        time, HELD at silence — a fade ending like a timed cut would start the
        next title on the way out. How long it runs, in ms; 0 when nothing
        plays here."""
        if (self.player is None or self._playback.path is None
                or self.player.playbackState()
                != QMediaPlayer.PlaybackState.PlayingState):
            return 0
        if not self._fade_now.running:
            self._fade_now.start(
                hand_fade_secs(self.win._settings, self._pv("fade")),
                level=self.win._mix.fade)
            self._set_fade_indicator(True)
            self._fade_timer.start()
        self._fade_now.hold = True
        return round(self._fade_now.remaining() * 1000)

    def _fade_out_now(self):
        """🔉↓ on the big player: ramp the playing song to silence over the
        configured fade time, then end it like a timed cut. In planning mode
        too: the 📱 phone has the button whichever side the desk shows."""
        if (self._playback.path is None
                or self.player is None
                or self.player.playbackState()
                != QMediaPlayer.PlaybackState.PlayingState):
            return
        if self._fade_now.running:
            # A second press must not restart the ramp: that put the volume
            # back to full. On a 🛑 ramp it only turns the hold into an end.
            if self._fade_now.hold:
                log_song_action(self, "🔉 Fade stop turned into a fade out")
            self._fade_now.hold = False
            return
        if self._celebrating():
            # 🥇 A final's title playing on goes down over its own seconds,
            # all of them, from the level it plays at.
            level = max(0.01, self.win._mix.fade)
            self._fade_now.start(celebrate_down_secs(self.win._settings) / level,
                                 level=level)
        else:
            self._fade_now.start(hand_fade_secs(self.win._settings, self._pv("fade")),
                                 level=self.win._mix.fade)
        log_song_action(self, "🔉 Fade out", "fade: %.1fs" % self._fade_now.total)
        self._set_fade_indicator(True)
        self._fade_timer.start()   # make sure the tick is running to drive it

    def _fade_and_hold(self):
        """🛑 on the big player: ramp the song to silence over the fade time and
        PAUSE it there. Unlike 🔉↓ nothing ends and nothing advances — ⏯ picks
        the song back up at exactly the spot it went quiet. For an announcement
        or an incident on the floor, where the round must continue afterwards.
        In the pause the countdown ends: from the 📱 phone, a controller, or
        the card where 🛑 has its place in the volume row."""
        if self._between.pending is not None:
            self._hold_the_pause()
            return
        if (self.player is None or self._playback.path is None
                or self.player.playbackState()
                != QMediaPlayer.PlaybackState.PlayingState):
            return
        if self._fade_now.running:
            # Not restarted (that put the volume back up); a 🔉↓ under way
            # now ends in the hold instead of the next title.
            if not self._fade_now.hold:
                log_song_action(self, "🛑 Fade out turned into a hold")
            self._fade_now.hold = True
            return
        self._fade_now.start(hand_fade_secs(self.win._settings, self._pv("fade")),
                             hold=True, level=self.win._mix.fade)
        log.info("🛑 Panic fade — holding playback in place\n"
                 "file: %s\n"
                 "fade: %.1fs", self._playback.path.name, self._fade_now.total)
        self._set_fade_indicator(True)
        self._fade_timer.start()

    def _log_play(self, path: Path):
        """📜 Put a title heard in playing mode into the play log — called at
        the same point it greys, so once per play. Pre-listening in planning
        mode is not a play; a desk without a database logs nothing."""
        if self.win.library.cache is None or self.player is None or not self.win._is_playing_mode():
            return
        deck = next((t for t in self.win._deckset.all_tables if t.current_play_row >= 0), None)
        meta = deck.row_meta[deck.current_play_row] if deck else None
        ent = meta.entry if meta else None
        if ent is None or Path(ent.path) != Path(path):
            # Played from a dialog or a file: no row knows more than the name.
            deck, ent = None, None
        heard = audible_played_secs(self.player.position(), self._playback.offset_ms,
                                    self.player.playbackRate(),
                                    self._playback.tempo_shift_secs)
        # With its UTC offset (astimezone on now(), before the arithmetic,
        # which would drop the fold): the night the clocks go back (B21).
        started = datetime.now().astimezone() - timedelta(seconds=heard)
        # The composer read and the INSERT run on the writer's thread: neither
        # may hold up the tick that runs the ramps (review P2).
        post_play(self.win, Play(
            started, path,
            (ent.tag_artist or "") if ent else "",
            ent.title if ent else Path(path).stem,
            self._playback.dance, self.win.deck(deck).title if deck else "",
            ent.duration if ent else 0, _list_folder(deck)))

    def _reset_played_titles(self):
        """The header menu's reset: nothing is grey any more, in any list, and
        the evening on disk forgets too, or a restart would offer it back. The
        title on air stays if it has counted: it will not be marked again."""
        for t in self.win._deckset.all_tables:
            t.reset_played_marks()
        if self.played_marked and self._playback.path is not None:
            self.win._mark_path_played(self._playback.path)
        self.win._note_session()

    def _stop_if_playing_from(self, table):
        """A new playlist landed in the deck the music is coming from — stop it.

        Only when the running title is GONE from the deck. A re-render reloads
        the same deck with the same tracks (a drop, a sort, a grid turning into
        a running order) and must never cut the floor off mid-song — nor when
        the playing row got another title (↺) and the deck no longer holds the
        file: its slot is still there, and the evening goes on from it. A genuinely
        new list is the other case: the player would keep working through a
        playlist nobody can see any more, and its next auto-advance would land
        on whatever row now sits at that index. Loading into ANOTHER deck is
        left alone — planning the next round while the floor dances is normal.

        An undo asks by its own rule (`_stop_if_undone_from`).
        """
        self._stop_if_gone_from(table, ListPlace.only_lost_titles)

    def _stop_if_undone_from(self, table):
        """The same question after an undo or redo. It may put titles back as
        well as take them out, so a list that kept any title is still the one
        the pause came from."""
        self._pause_follows_undo(table)
        self._cue_follows_undo(table)
        self._stop_if_gone_from(table, ListPlace.same_list)

    def _stop_if_gone_from(self, table, still_the_list):
        """Stop the music or the pause whose title `table` no longer holds.
        The pause goes on when `still_the_list(place, order)`: the tick takes
        what stands in the title's slot now, or the one after it."""
        if not self.player:
            return

        def holds(path) -> bool:
            target = str(path)
            return any(m and m.entry is not None and str(m.entry.path) == target
                       for m in table.row_meta)

        # ⏯ after a finished round would start a title this deck no longer has.
        # Only deleted, it waits on: an undo may put it back.
        nrs, was = self._between.round_start, self._between.round_place
        if nrs is not None and nrs[0] is table and not holds(nrs[2]):
            only_out = was is not None and still_the_list(was, table.row_meta)
            self._between.round_start = slot_target(nrs, was) or (nrs if only_out else None)
        # During the between-songs pause no row runs, but the armed advance
        # names the deck the evening is coming from.
        pending = self._between.pending
        pausing_into = (pending is not None and pending[0] is table
                        and not holds(pending[2]))
        place = self._between.place
        if pausing_into and place is not None and still_the_list(place, table.row_meta):
            return
        if not pausing_into:
            if self._playback.path is None:
                return
            if not table.play_dropped:
                return      # its row is still here, or the music is from elsewhere
            if holds(self._playback.path):
                return      # planned twice: its other place is still here
        log.info("⏹ The playing title left its deck\n"
                 "cause: a new list, or its heat / round removed\n"
                 "was playing: %s",
                 self._playback.path.name if self._playback.path else "-")
        self._between.cancel()          # …and the pause it would have run into
        self.announcer.stop()
        self._play_or_stop(None)        # stop, release the file, clear the card
        self._on_stop_btn()             # …and every deck's ▶/■ back to idle
        self.win.statusBar().showMessage(
            "⏹ The playing title is no longer in its deck — the music was "
            "stopped.", 8000)

    def _cue_first_track(self, table):
        """A playlist landed in a deck — put its first title on the player.

        An empty player card next to a full deck is a dead control: you cannot
        press ⏯, the artwork is blank, and nothing says which track is next. So
        the first title is CUED (start=False — loaded, shown, silent) as soon as
        a deck has one.

        Only ever when nothing is loaded at all. Anything else would be a deck
        load reaching into a running tournament, and generating a playlist while
        the floor is dancing is a normal thing to do.
        """
        if not self.player or self._playback.path is not None:
            return
        path = table.first_track_path()
        if path is not None:
            off_card = self._between.off_card
            self._play_or_stop(path, start=False)
            # Only a stopgap for a title deleted from the card, which an undo
            # may still put back (_card_follows_undo).
            self._between.off_card = off_card
            # …and say on the deck WHICH title that is: the same marker a drop
            # onto the card leaves. Without it the first title of the session
            # sits on the player with no row highlighted, and ⏭ has nowhere to
            # walk on from. No scroll to it: `loaded` also fires for an edit —
            # the loaded title dragged out to another deck empties the player
            # — and the deck must stay where the operator was dragging from.
            self.win._mark_cued_row(path, scroll=False)
            row = table.current_play_row
            if row >= 0 and not table.selectionModel().hasSelection():
                # …and pick it, like a click on its ▶ does — never over what
                # the operator selected. No scroll: the decks run autoScroll off.
                table.setCurrentCell(row, COL_TITLE)

    def _preview_skip(self, step: int, asked: bool = False):
        """⏮/⏭ on the preview overlay / big player: play the previous / next
        song row of whichever table is currently playing (headers are skipped).
        Falls back to the event plan's column, then the library pane, when the
        preview started there. `asked`: the ↩ marker question was answered
        already (a crossfade ⏭ asks before it swaps the decks)."""
        target = skip_step_target(self.win._deckset.all_tables, step)
        # The title the skip lands on may carry a ↩ time marker: ask where it
        # starts BEFORE anything is cut, so a Cancel leaves the running title
        # and the announcement alone.
        if not asked and target and target[1] >= 0:
            if not target[0].confirm_marked_start(target[1], target[2]):
                return
            # The play tick runs on under the modal box: the deck may have
            # walked on meanwhile, and the answer was for the row asked about.
            if skip_step_target(self.win._deckset.all_tables, step) != target:
                log.info("⏭ Skip dropped\n"
                         "why: the deck moved on while the ↩ question was open")
                return
        # Whatever is being said belongs to the title we are leaving. Fast
        # skipping used to stack one announcement per step and read them all
        # out over the music that finally stayed.
        self.announcer.stop()
        if self._playback.path is not None:
            log_song_action(self, "⏭ Song skipped", "step: %+d" % step)
        if target:
            t, nrow, npath = target
            if nrow >= 0:
                t.on_play_click(nrow, npath)   # handles ▶/■ markers + playback
                t.scroll_row_into_play_view(nrow)
            return
        compare = getattr(self.win, "event_compare", None)
        if compare is not None and compare.skip_prehear(step):
            return
        self.win.lib_browser.skip(step)

    def _forget_skip_marker(self, step: int):
        """⏮/⏭ from somewhere no question can be seen (the taskbar thumbnail):
        the title the skip lands on loses its ↩ marker first, so it starts from
        the top, as when the list walks on by itself, and nothing asks."""
        if step > 0 and self._failover_waits():
            return   # this ⏭ skips nothing
        target = skip_step_target(self.win._deckset.all_tables, step)
        if target is not None and target[1] >= 0:
            self.win._clear_resume(target[2])

    def _on_playback_state(self, state):
        """(Re)starting via ⏯/▶ in the big player must restart the tick engine
        (countdown, fade ramp, PD highlight stop) if a stop had halted it — and
        the running row's ■/▶ follows the player, whoever pressed pause."""
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        if playing:
            log_song_action(self, "▶ Song playing", *fade_state_lines(self))
        elif state == QMediaPlayer.PlaybackState.PausedState:
            log_song_action(self, "⏸ Song paused", *fade_state_lines(self))
        self._xfade_follow(state)   # 🔀 a fading title pauses and runs with it
        self.win._refresh_wake_lock()
        if playing:
            self.win._stop_background_analysis()
        if playing or state == QMediaPlayer.PlaybackState.PausedState:
            # StoppedState is deliberately skipped: it also fires on every track
            # switch, and the stop paths clear the row markers themselves.
            for t in self.win._deckset.all_tables:
                t.sync_play_glyph(playing)
        if state == QMediaPlayer.PlaybackState.PausedState:
            # 🔉↓ A fade's clock is wall time: paused, it would run out, and
            # the first tick after ⏯ would cut the title with no ramp at all.
            self._fade_now.freeze()
        if not playing:
            return
        self._fade_now.thaw()
        self._playback.panic_held = False   # 🛑 the hold is over
        if not self._closing_on_air():   # 🌙 the closing song still waits for ⏯
            self._between.stop_note = ""
        # 🧊 The stall watch measures from now: the time stood still while
        # paused or held, and the first tick would take it for a stall.
        self._playback.stall_seen = (None, 0, 0.0)
        self.cued = False   # it runs — however it was started
        # ↩ The mark is spent only now. Double-clicking a title merely loads it
        # — the playhead is parked on the mark and the badge has to survive
        # that, or looking at a title would cost the place in it.
        if self._playback.path is not None and self.win._is_playing_mode():
            self.win._clear_resume(self._playback.path)
        if self.level_owed:
            self.level_owed = False
            self._apply_volume()
        self._refresh_loudness_gain()
        if not self._fade_timer.isActive():
            self._fade_timer.start()
        if self._playback.fade_in_from is not None and not self.win.ramp_timer.isActive():
            self.win.ramp_timer.start()   # 🌅 the fine fade-in steps from the first note
        if (self._playback.dance == Dance.PD and self._playback.path is not None
                and self._pd_highlight()[0]
                and self.pd_stop_at is None):
            self._ensure_pd_highlights(self._playback.path)

    def _on_stop_btn(self):
        """Stop button in the player bar — also resets every deck's play buttons."""
        if self.player and self._playback.path is not None:
            self._log_song_end("stopped by hand")
        self._stop_play_timer()
        self._end_crossfade()   # ⏹ is silence: the tail too
        # ⏹ means silence: a load the ⏭ rate limit still holds back must not
        # start after it, and a spoken call must not run on over it.
        self.pending_load = None
        self.win.load_timer.stop()
        self.announcer.stop()
        if self.player:
            self._playback.token += 1
            self.player.stop()
            self.player.setSource(QUrl())   # release the file (see _play_or_stop)
        self._playback.closing = None   # 🌙 the same file next is a title like any other
        if self._playback.paused_unload:
            # ⏹ ends the pause a list edit left behind: the 🎶 bed may come
            # up. The deck was stopped already, so no state change says so.
            self._playback.paused_unload = False
            if getattr(self.win, "cart_voices", None) is not None:
                self.win._cart_follow_deck(None)
        for t in self.win._deckset.all_tables:
            t.on_playback_stopped()
        self.win._reset_aux_play_markers()
        if self.win.preview:
            self.win.preview.hide()
        self.win.now_playing.setText("No song selected")
        if self._big_player:
            self._big_player.set_now("")

    def _seek(self, delta_ms: int):
        """Seek the player by delta_ms (clamped to [0, duration]). Used by the
        Ctrl+←/→ shortcuts in the playlist table."""
        if not self.player:
            return
        dur = self.player.duration()
        pos = max(0, self.player.position() + delta_ms)
        if dur > 0:
            pos = min(pos, dur)
        self.player.setPosition(pos)

    def _is_player_stopped(self) -> bool:
        """Stopped, not paused — a cued title the deck row shows as ▶."""
        return bool(self.player) and (
            self.player.playbackState() == QMediaPlayer.PlaybackState.StoppedState)

    def _is_player_running(self) -> bool:
        """Whether music is coming out right now — the ⏯ glyph follows it."""
        return bool(self.player) and (
            self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState)

    def _resume_tap(self) -> bool:
        """⏯ while the player stands still — from the card, the Space key, the
        presenter or the taskbar, they all come through here.

        Three things can be waiting for it: a Paso Doble held back after the
        call (the couples are in position early — start it now), a 🏁 round-end
        stop (start the next round) and the ⏸ pause between two titles (go on
        to the next one now, like ⏭). And a title that is only cued: it starts
        the way ▶ on its row would — announced, pitched, held — not with a bare
        play(). Returns True when the tap was handled; False leaves the big
        player to restart whatever is loaded."""
        return (self._skip_pd_hold() or self._start_next_round()
                or self._skip_pause() or self._start_cued())

    def _skip_pause(self) -> bool:
        """⏯ in the ⏸ pause: what ⏭ does there. The next file is already open,
        so a bare play() would start it with the pause still counting — and
        start it over when that ran out."""
        if self._between.pending is None:
            return False
        self._on_player_next()
        return True

    def _start_cued(self) -> bool:
        """⏯ on a title that was loaded but never started.

        Its playhead put somewhere by hand (a click on the 〰 strip) is lost
        to the full start, which loads it afresh: so ask first - there, from
        the beginning (its ↩ marker goes too, as in the marker question), or
        Cancel, which leaves it cued. A title with a ↩ time marker asks the
        same way where it starts (its row's ▶ never does: the row is already
        the one on the card). A hand-moved playhead has its own question."""
        if not (self.cued and self._playback.path is not None
                and self._is_player_stopped()):
            return False
        # A newer cue may still wait behind the load limit: that one is meant.
        path = self.win.deck_path() or self._playback.path
        on_card = path == self._playback.path
        spot = self._big_player.hand_spot() if self._big_player and on_card else None
        mark = self.win._resume_mark_for(path)
        if spot is not None:
            choice = self._ask_cued_spot(spot)
            if choice is None:
                return True
            if choice == "top":
                self.win._clear_resume(path)
            else:
                self._playback.spot_ms = spot
        elif mark:
            choice = self._ask_cued_marker(mark)
            if choice is None:
                return True
            if choice == "top":
                self.win._clear_resume(path)
        # Not through its row's ▶, so say which list now plays, as that does.
        # The cue may have left no row marked (a deck re-rendered under it):
        # mark it now, or ⏭ and the auto-advance have no list to walk on in.
        table, _row = self.win._playing_row()
        if table is None and self.win._mark_cued_row(path, scroll=False):
            table, _row = self.win._playing_row()
        self._on_list_play(table)
        self._play_or_stop(path)
        return True

    def _ask_cued_marker(self, ms: int) -> str | None:
        """The cued title has a ↩ time marker at `ms`: "mark" (Enter), "top"
        or None (Escape). The deck's own question, so the wording and the
        buttons are the ones ▶ on a row shows."""
        table, row = self.win._playing_row()
        path = self._playback.path
        if table is None:
            return "mark"   # no deck to ask through: the marker stands, as before
        entry = table.row_meta.entry_at(row)
        title = entry.title if entry else (path.stem if path is not None else "")
        return table.ask_resume_mark(title, ms, running=False)

    def _ask_cued_spot(self, ms: int) -> str | None:
        """The cued title's playhead stands at `ms`: "spot" (Enter), "top" or
        None (Escape)."""
        path = self._playback.path
        at = f"{ms // 60_000}:{ms // 1000 % 60:02d}"
        box = QMessageBox(self.win)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(i18n.t("Start from where?"))
        box.setText(i18n.t("You moved the playhead of “%s” to %s.\n"
                           "Start it from where?")
                    % (path.stem if path is not None else "", at))
        # The same order as the time-marker question: the beginning first.
        top_btn = box.addButton(i18n.t("From the beginning"),
                                QMessageBox.ButtonRole.AcceptRole)
        spot_btn = box.addButton(i18n.t("At %s") % at, QMessageBox.ButtonRole.AcceptRole)
        cancel_btn = box.addButton(i18n.t("Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(spot_btn)
        box.setEscapeButton(cancel_btn)
        box.exec()
        clicked = box.clickedButton()
        return "spot" if clicked is spot_btn else "top" if clicked is top_btn else None
