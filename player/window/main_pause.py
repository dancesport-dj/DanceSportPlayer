"""⏸ Between the rounds: the pause and the spoken next dance.

Nothing here plays a heat — this is the time in between, which the hall
still hears.

A desk mixin (item 31): player.window.desk.Desk inherits PauseMusicMixin.
The settings, the status bar, the now-playing line, the wall, the row
playing and the Playing mode it reads on `self.win`, which is also the
context of the announcement's poll timer. PauseMusicWindowMixin keeps the
row playing and the heat by order on the window, under PlayerControlMixin.
"""
import itertools
import logging
import time
from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer

from planner import i18n
from planner.dances import TOURNAMENT_ORDER
from planner.playing.announce_style import AnnounceStyle
from planner.settings_defaults import setting
from player.audio import announce
from player.audio.announce import announce_secs, clip_language
from shared.stores import save_settings

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost, MainWindowHost
    from player.audio.between_dances import ListPlace
else:
    DeskHost = MainWindowHost = object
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

log = logging.getLogger("dancesport.gui.pause")

# Speak the next dance this many seconds before the pause ends — late enough
# that the couples are already on the floor. Shorter pauses announce at once.
# A FLOOR, not the whole answer: a long announcement ("Nächster Tanz: West
# Coast Swing, Heat 5" runs past six seconds) starts earlier than this, see
# `_announce_lead`.
ANNOUNCE_LEAD = 5.0
# …and the music waits this long after the last word. The hall should hear the
# call end, not have the next title come in on its tail.
ANNOUNCE_TAIL = 1.2
# ⏳ …but the held-back start waits only this long. There the tail is not
# covered by anything: the pause has its 🎶 beds running underneath, where
# 1.2s is inaudible, while a held start is silence from the last word to the
# first bar — and 1.2s of silence in a hall is a hole, not a breath. Nudge
# this, not _ANNOUNCE_TAIL, if the call and the music sit too close.
# 0.35 was the first nudge and the hall still heard it as a wait, so it is
# 0.20 now: a breath, not a beat.
START_TAIL = 0.20
# ⏳ How often the held-back start looks to see whether the voice is done.
# Granularity, so it is added to START_TAIL on top: kept well under it.
ANNOUNCE_POLL_MS = 25
# 🔈 Test in ⚙ Settings walks the ten dances, and the heats 1-8 (all that
# were recorded) beside them, so each click is another call.
test_calls = itertools.count()


def live_target(nxt, place: ListPlace | None = None):
    """An armed (table, row, path) advance, with the row re-found by its path.

    The row number was right when the advance was armed; a re-render during
    the pause (a reorder, a regen, a heat added above) moves the title while
    the number stays. The title is what was meant, so it is looked up again —
    the nearest copy when the list holds it twice. None once it is gone.

    `place`, where the title was last seen in this list, tells two copies
    apart: with it only that very one counts, not a copy further on."""
    if nxt is None:
        return None
    t, row, path = nxt
    if place is not None and place.same_list(t.row_meta):
        now = t.row_meta.row_of(place.uid)
        held = t.row_meta.at(now)
        return (t, now, path) if held is not None and held.path_str == str(path) else None
    now = t.row_meta.refind(row, str(path))
    if now is None:
        return None
    return nxt if now == row else (t, now, path)


def slot_target(nxt, place: ListPlace | None):
    """`live_target`, or the title ↺ put on the row of the one that waited."""
    there = live_target(nxt, place)
    if there is not None or nxt is None or place is None:
        return there
    order = nxt[0].row_meta
    row = order.row_of(place.uid)
    entry = order.entry_at(row) if row >= 0 else None
    return (nxt[0], row, entry.path) if entry is not None else None


class PauseMusicMixin(DeskHost):
    """⏸ The pause between rounds and the spoken next dance."""

    def _heat_of(self, table, row) -> int | None:
        """The heat number a row sits in, or None when there is none to call.

        A generated round grid states its heat outright (h_idx). Every other
        list — a normal running order, a party set, an imported .m3u — has no
        grid, so the heat is read off the ORDER instead: three Sambas in the
        Vorrunde are heats 1, 2 and 3, and the count restarts with the next
        round strip. None when the operator didn't ask for the heat at all
        (…with heat off, and no 🔢 heat-only call either).
        """
        panel = self.play_panel
        if table is None or not (panel.announce_heat()
                                 or panel.announce_heat_only()):
            return None
        if not (0 <= row < len(table.row_meta)):
            return None
        meta = table.row_meta[row]
        if not meta:
            return None
        if meta.round_name:
            return int(meta.h_idx) + 1
        return self.win._heat_by_order(table, row, meta)

    def _say_the_dance_too(self, with_heat):
        """🔢 → 🔈 The panel's question was answered with the dance: the call
        names it again, with its heat or without, and the setting that said
        "only the heat" is saved off."""
        self.win._settings["announce_heat_only"] = False
        self.win._settings["announce_heat"] = bool(with_heat)
        save_settings(self.win._settings)
        self.play_panel.set_announce_style(AnnounceStyle.from_settings(self.win._settings))

    def _announce_dance_of(self, nxt) -> tuple[str, int | None]:
        """(dance code, heat) of a (table, row, path) advance target."""
        nxt = live_target(nxt)
        if nxt is None:
            return "", None
        t, nrow, _npath = nxt
        meta = t.row_meta[nrow] if 0 <= nrow < len(t.row_meta) else None
        if not meta:
            return "", None
        return meta.dance or "", self._heat_of(t, nrow)

    def _announce_lead(self) -> float:
        """How far before the end of the pause the voice has to start.

        Measured from the clips that will actually play, plus the quiet the
        hall gets afterwards. `_ANNOUNCE_LEAD` stays the floor: a short call
        keeps the settled timing, a long one simply starts earlier instead of
        running into the music.

        Falls back to the floor whenever the length cannot be known — a dance
        that was never recorded.
        """
        if self._between.pending is None:
            return ANNOUNCE_LEAD
        code, heat = self._announce_dance_of(self._between.pending)
        now = not self.play_panel.announce_lead()
        heat_only = self.play_panel.announce_heat_only()
        # The pause tick asks 5× a second; timing the clips walks the voice
        # folders and files, so it is done once per pause and what is said —
        # in which language, and with how many clips the trim probe has
        # measured by now (it only ever adds to BOUNDS).
        key = (self._between.pending, code, heat, now, heat_only,
               clip_language(), len(announce.BOUNDS))
        memo = self._between.announce_lead_memo
        if memo is not None and memo[0] == key:
            return memo[1]
        secs = announce_secs(code, now=now, heat=heat, heat_only=heat_only)
        lead = max(ANNOUNCE_LEAD, secs + ANNOUNCE_TAIL) if secs else ANNOUNCE_LEAD
        self._between.announce_lead_memo = (key, lead)
        return lead

    def _hold_for_announcement(self) -> bool:
        """The pause has run out but the voice has not — True to keep waiting.

        The lead above is an estimate; this is the measurement behind it. A
        clip that ran longer than its trim said, a synthesiser nobody can time
        beforehand, an announcement that only started late — either way the
        next title must not come in over the last word.

        It cannot hold the evening: the announcer gives `speaking` up after its
        own 8 s watchdog even when the engine never reports back.
        """
        if self._between.pending is None:
            return False
        now = time.monotonic()
        if self.announcer.speaking:
            self._between.quiet_until = now + ANNOUNCE_TAIL
        if now >= self._between.quiet_until:
            return False
        self._set_countdown("🔈  announcing…")
        return True

    def _pending_announces(self) -> bool:
        """🔈 as the list of the armed advance has it: the one the next title
        is from, not a tab the operator clicked meanwhile."""
        pending = self._between.pending
        return pending is not None and self._list_vals(pending[0])["announce"]

    def _maybe_announce_next(self):
        """Speak the coming dance once per pause, shortly before it ends."""
        if (self._between.announced or self._between.pending is None
                or not self._pending_announces()
                # ✋ Manual under THIS deck stops its announcement too — 🔁 can
                # reach a pause with the switch off, so it is asked here again.
                or not self._deck_advance(self._between.pending[0])):
            return
        self._between.announced = True   # set first: a dead engine must not retry per tick
        code, heat = self._announce_dance_of(self._between.pending)
        if not code:
            return
        # 📣 "Nächster Tanz" off in ⚙ Settings: the bare dance, as over the music.
        self.announcer.speak(code, now=not self.play_panel.announce_lead(),
                              heat=heat,
                              heat_only=self.play_panel.announce_heat_only())

    def _skip_to_call(self) -> bool:
        """⏭ in a pause whose call is still to come: the call starts at once
        instead of being skipped along with the wait (Marcel: "when i click
        next dance i miss the announcement, i only want skip the play lenht
        of the pause music"), and not put off to a lead of 5 s or more ("why
        does the cut the pause short goes down to 5s pause? not fade out and
        play immediatly?"). The pause music fades out under it, and the
        title starts once the call is through: the pause tick holds for the
        voice (`_hold_for_announcement`).

        False when there is no call left to wait for: announcements off, ✋
        Manual or already spoken — ⏭ then goes on at once, as before."""
        b = self._between
        if (b.announced or b.pending is None
                or not self._pending_announces()
                or not self._deck_advance(b.pending[0])
                or not self._announce_dance_of(b.pending)[0]):
            return False
        b.advance_at = min(b.advance_at, time.monotonic())
        voices = getattr(self.win, "cart_voices", None)
        if voices is not None:
            voices.set_music_playing(True, reason="announcement of the next dance")   # 🎶 the beds dip, as under a title
        self._maybe_announce_next()
        return True

    def _wants_start_call(self) -> bool:
        """Whether this start names its dance at all.

        Playing mode (a preview while planning is an audition), 🔈 on, and the
        list in play on ⏭ Auto — ✋ Manual means the hall has its own announcer.
        And not out of a pause: that call went INTO the pause, a gap of its
        own timed by `_announce_lead`. A title no pause came before, the
        first of a list or a click on a row, has had no call yet, whatever
        the pause is set to. And no 🔀 crossfade mixing the
        title in: the call would run over both, it comes when the crossover
        is through (`_step_crossfade`)."""
        return bool(self.win._is_playing_mode()
                    and self._pv("announce")
                    and self._playing_advance()
                    and not self._playback.called_in_pause
                    and not self._between.xfade.fading
                    and self._playback.dance)

    def _speak_start_call(self) -> bool:
        """Name the dance that is starting ("Langsamer Walzer", not "Nächster
        Tanz: …"). False when nothing was said."""
        self._playback.called_at_start = self.announcer.speak(
            self._playback.dance, now=True,
            heat=self._heat_of(*self.win._playing_row()),
            heat_only=self.play_panel.announce_heat_only())
        return self._playback.called_at_start

    def _announce_start_first(self, ent) -> bool:
        """⏳ Call the dance into silence and hold the music for it.

        Without a pause the call has no gap of its own, so by default it runs
        over the first bars with the music ducked under it — in the hall that
        is the dance being named and the dance being played at the same time.
        This is the other answer: the voice first, the music after it.

        True when the call was actually made and the music is now waiting. A
        call that could not be made (no clips, no speech engine) holds nothing
        back — a title that never starts is worse than one announced over."""
        # The saved choice, not the one the panel names under a crossfade: a
        # title that starts here is one no crossover mixes in (`_wants_start_call`
        # leaves those out), the first of a list among them.
        if (not self.play_panel.announce_wait_setting_on()
                or not self._wants_start_call()):
            return False
        return bool(self._speak_start_call())

    def _wait_for_announcement(self, path):
        """Hold the music until the call is over, then start it.

        Nothing counts down and nothing is on the speakers: what the hall gets
        is the dance named, a breath, and the music — which is the whole point
        of asking for it. The wait is measured, not estimated, the same way the
        pause measures it in `_hold_for_announcement`."""
        self._between.quiet_until = time.monotonic() + START_TAIL
        self._poll_announcement(self._playback.token, path)

    def _poll_announcement(self, token: int, path):
        """Is the voice done? Start the music; else look again in a moment.

        It cannot hold the evening: the announcer gives `speaking` up after its
        own watchdog even when the engine never reports back."""
        if token != self._playback.token:
            self._release_after_call(token, path)   # ■, or the next title took
            return                                  # the player meanwhile
        now = time.monotonic()
        if self.announcer.speaking:
            self._between.quiet_until = now + START_TAIL
        if now < self._between.quiet_until:
            QTimer.singleShot(ANNOUNCE_POLL_MS, self.win,
                              lambda: self._poll_announcement(token, path))
            return
        self._release_after_call(token, path)

    def _release_after_call(self, token: int, path):
        """The call is over: the music starts and the bed's hold ends. A stop or
        the next title meanwhile hands the bed back to the wall instead, as
        `_release_after_bed` does."""
        if self._playback.bed_wait == token:
            self._playback.bed_wait = None
        if token != self._playback.token:
            self.win._cart_follow_deck(None)
            return
        self._release_held_start(token, path)

    def _maybe_announce_start(self, ent):
        """No break configured → no pause to announce into, so name the dance
        over the first bars of the music instead (the music ducks under it).

        Not under ⏳: there the call was made before the music started, by
        `_announce_start_first`, and naming it again would be the call arriving
        after the thing it announced."""
        if (self.play_panel.announce_wait_setting_on()
                or not self._wants_start_call()):
            return
        self._speak_start_call()

    def _announce_test(self, style: AnnounceStyle):
        """🔈 Test in ⚙ Settings — hear voice and level before the round.

        Speaks the dialog's unsaved pick, then puts the saved voice back: the
        clips are chosen as `speak` starts, so the sample keeps its voice, and
        a Cancel afterwards leaves the evening announcing as before. Each
        click says another dance and heat."""
        n = next(test_calls)
        self.announcer.set_voice(style.voice)
        try:
            spoken = self.announcer.speak(
                TOURNAMENT_ORDER[n % len(TOURNAMENT_ORDER)], now=not style.lead,
                heat=n % 8 + 1 if style.heat or style.heat_only else None,
                heat_only=style.heat_only)
        finally:
            self.announcer.set_voice(
                str(setting(self.win._settings, "announce_voice")))
        if not spoken:
            self.win.statusBar().showMessage(
                "🔈 No announcement recordings found for this voice.", 6000)

    def _on_to_pause(self):
        """⏸♪ on the big player: end the playing song and go into the
        between-songs pause (countdown, 🎶 beds), exactly as a timed
        play-length end would. A playing song goes down over the fade time
        first, the 🔉↓ ramp, whose end opens the pause (Marcel: "if i use the
        [cup] button to get into pause i want the title fade out before").
        Needs Playing mode + auto-advance + a next song; otherwise it just
        stops the song."""
        if self._between.pending is not None:
            return   # already in the pause
        if self.cued:
            return   # nothing played yet: the title waits for ⏯
        if not self.win._is_playing_mode() or self._playback.path is None:
            return
        if (self.player is not None and self.player.playbackState()
                == QMediaPlayer.PlaybackState.PlayingState):
            self._fade_out_now()
            return
        self._on_timed_end()
        if self._between.pending is None:
            self.win.statusBar().showMessage(
                "No pause started — enable auto-advance and have a next song "
                "queued.", 5000)

    def _extend_pause(self):
        """⏱➕: lengthen the running auto-advance pause by one more pause
        length, so a heat change that runs long doesn't cut to the next song
        too soon."""
        if self._between.pending is None:
            self.win.statusBar().showMessage(
                "No auto-advance pause is running to extend.", 4000)
            return
        extra = max(4, self._engine_pause_secs())
        self._between.extend(extra)   # 🖥 held by hand — now the hall should see it
        r = int(self._between.advance_at - time.monotonic() + 0.999)
        self._set_countdown(f"⏸  {r} s")
        self.win.statusBar().showMessage(
            i18n.t("⏱ Auto-advance pause extended by %ss.") % extra, 3000)

    def _start_next_round(self) -> bool:
        """⏯ on the big player after a 🏁 round-end stop: start the next
        round's first song. Returns True when the tap was handled. A title
        with a ↩ time marker asks where it starts, like its own ▶ does; on
        Cancel the round stays armed for the next tap."""
        nxt = slot_target(self._between.round_start, self._between.round_place)
        # Passes by a title without a file here, as the auto-advance does.
        nrow, npath = nxt[0].next_song_row(nxt[1] - 1, +1) if nxt else (-1, None)
        if nxt is None or npath is None:
            self._between.round_start = None
            return False    # its title left the deck: ⏯ does what it always does
        t = nxt[0]
        if not t.confirm_marked_start(nrow, npath):
            return True
        self._between.round_start = None
        t.on_play_click(nrow, npath)
        t.scroll_row_into_play_view(nrow)
        return True

    def _show_pause_status(self):
        """Pause display: the title line and the card say 'Auto-advance'."""
        self.win.now_playing.setText("⏸  Auto-advance…")
        if self._big_player:
            self._big_player.set_now("", status="Auto-advance…",
                                     sub_icon="pause_circle")
        self._refresh_next_up()   # set_now("") cleared it — the pause needs it most


class PauseMusicWindowMixin(MainWindowHost):
    """The pause's window half: the row playing across the decks, and a dance's heat by order."""

    def _heat_by_order(self, table, row, meta) -> int | None:
        """How often this dance has come up in this section, this row included.

        The section is the ─── strip the row hangs under (the round, where the
        list knows its rounds; the whole list where it doesn't), so a Vorrunde
        and a Finale each count their heats from one.
        """
        dance = meta.dance or ""
        if not dance:
            return None
        section = table.row_round_hdr.get(row, -1)
        return sum(1 for r in range(row + 1)
                   for m in (table.row_meta[r],)
                   if m and (m.dance or "") == dance
                   and table.row_round_hdr.get(r, -1) == section) or None

    def _playing_row(self):
        """(deck, row) of the row that is actually playing (the one with a
        marked ▶), or (None, -1)."""
        t = next((t for t in self._deckset.all_tables if t.current_play_row >= 0), None)
        return (t, t.current_play_row) if t is not None else (None, -1)
