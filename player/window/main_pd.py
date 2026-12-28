"""🐂 The Paso Doble highlight stop: where the highlights are, and stopping on one.

A desk mixin (item 31): player.window.desk.Desk inherits PdStopMixin. A PD is played to a
highlight — the crash the choreography lands on — not to a play length, so
where those sit is worth its own detection, its own hand-marking and its own
memory.

The highlights known this session, the library, the settings, the status
bar and the now-playing line it reads on `self.win`, which also parents
the wait's timer and the detection worker. PdStopWindowMixin keeps the
highlight memory, the takt and the bed's dip on the window, under
PlayerControlMixin.
"""
import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer, QUrl

from planner import i18n
from planner.dances import Dance
from planner.music.paths import resolve_file
from planner.playing import cartwall as pc
from player.audio.between_dances import ASLEEP_SECS
from player.audio.pd_stop import pd_stop_at
from player.window.main_audio import pendingWork
from shared import ask
from shared.audio.audio_probes import PdHighlightWorker  # auto-resolved

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost, MainWindowHost
else:
    DeskHost = MainWindowHost = object

log = logging.getLogger("dancesport.gui.pd")

# 🐂 How often the wait after the call repaints its countdown.
PD_HOLD_TICK_MS = 200
# 🎯 Hand-marking: a new mark this close to an existing one MOVES it (a second
# tap corrects the first) instead of stacking two marks on the same crash.
PD_MARK_SNAP = 3.0
# 🎯 A stop less than this far ahead of the playhead counts as passed: armed
# there, the next tick would cut the title mid-phrase.
PD_STOP_AHEAD = 1.0


class PdStopMixin(DeskHost):
    """🐂 Paso Doble highlights: detect, hand-mark, remember, stop on one —
    and the wait between the call and the first bar."""

    def _pd_runs_to_its_highlight(self) -> bool:
        """Whether the playing title is a Paso Doble that ends on its own terms.

        Under the 🐂 stop a Paso Doble is never faded and ignores the play
        length — it is danced to its choreographed highlights, and only one of
        those (or the file's own end) may end it. With the stop switched off
        there is nothing musical left to end it, so it goes back to being an
        ordinary title: the play length cuts it and the fade takes it out, like
        every other dance.
        """
        return self._playback.dance == Dance.PD and self._pd_highlight()[0]

    def _pd_drop_jumped_stop(self, pos: float, rate: float):
        """Disarm a stop the playhead got past by a seek (↩ resume, ⏩
        pre-roll, a scrub) rather than by playing through it: it must not
        cut, and left armed behind the playhead the card and the presenter
        would still count down to it. The title plays on, as for a stop armed
        behind the playhead (_arm_pd_stop). Called on every 🐂 tick, so it
        also keeps the last playhead it saw. ✔ Done editing is exempt: that
        stop pauses on any reach, it never cuts."""
        stop = self.pd_stop_at
        now = time.monotonic()
        key = str(self._playback.path)
        seen, self._playback.pd_seen = self._playback.pd_seen, (key, pos, now)
        if stop is None or pos < stop or self._pd_verify_stop:
            return
        if seen is not None and seen[0] == key and now - seen[2] <= 2.0:
            # A tick right before: past the mark by more than the music could
            # have played since then is a jump.
            jumped = seen[1] < stop and pos - seen[1] > (now - seen[2]) * rate + PD_STOP_AHEAD
        else:
            # No tick right before (title start, pause, a busy GUI): only a
            # playhead just past the mark has played onto it.
            jumped = pos - stop > PD_STOP_AHEAD
        if jumped:
            log.info("🎯 Highlight stop jumped past — the title plays on\n"
                     "stop: %.1fs\n"
                     "playhead: %.1fs", stop, pos)
            self.pd_stop_at = None
            self._sync_big_player_limit()

    # ── The wait after the call ───────────────────────────────────────────────

    def _pd_start_hold(self) -> float:
        """Seconds this start has to wait, or 0 to start now.

        Only a Paso Doble, only in Playing mode: a preview while planning is an
        audition, and holding it back for five silent seconds would read as a
        player that isn't working.

        Only from the top: a title picked up at its ↩ mark was stopped
        mid-dance, and the couples are still standing on the floor.
        """
        if not self.win._is_playing_mode() or self._playback.dance != Dance.PD:
            return 0.0
        if getattr(self, "resume_seek_ms", None):
            return 0.0
        return max(0.0, float(self.play_panel.pd_start_delay()))

    def _pd_call_wanted(self) -> bool:
        """Whether the app itself calls the dance at the head of the wait.

        The same switch as everywhere else — 🔈 Announce next dance. Off, the
        hall has its own announcer and the wait simply runs silently. ✋ Manual
        under the deck in play says the same thing for that list alone.

        Not when a pause has just announced it: `_maybe_announce_next` speaks
        into the last seconds of the pause, and the wait then does what it is
        there for — it follows that call. Two calls in a row would only say the
        same thing twice.
        """
        if not self._pv("announce") or not self._playing_advance():
            return False
        return not self._playback.called_in_pause

    def _hold_pd_start(self, secs: float, path: Path):
        """Call the Paso Doble (or let the hall's announcer do it) and start the
        music `secs` later.

        The couples walk on and take position on the call; a Paso Doble that
        starts on the word is danced from the wrong bar. The file is already
        loaded and pitched at this point — the wait costs nothing but silence,
        and the release is a bare play().
        """
        self._end_pd_hold()   # a wait still running: its ticker goes with it
        spoken = self._pd_call_wanted()
        if spoken:
            # `now=True` — the bare "Paso Doble", not "Nächster Tanz: …". The
            # couples are already walking on when this is called; it is the
            # hall announcer's word for the dance that starts here, and the
            # seconds run from it.
            self._playback.called_at_start = self.announcer.speak(
                "PD", now=True, heat=self._heat_of(*self.win._playing_row()),
                heat_only=self.play_panel.announce_heat_only())
        # 🎶 A bed still heard (✋ Manual: it came up after the last title)
        # dips out first: the wait is the couples' sign that the music comes
        # in a few seconds, so its seconds are silent ones.
        bed_ms = self.win._pd_wait_bed_ms()
        secs += bed_ms / 1000.0
        self.pd_hold_looked_at = time.monotonic()
        self.pd_hold = (self._playback.token, path, self.pd_hold_looked_at + secs)
        self.pd_hold_timer = QTimer(self.win)
        self.pd_hold_timer.setInterval(PD_HOLD_TICK_MS)
        self.pd_hold_timer.timeout.connect(self._pd_hold_tick)
        self.pd_hold_timer.start()
        self.win._cart_follow_deck(None)  # 🎶 the bed stays down through the wait
        self._pd_hold_tick()          # paint the first second without a delay
        log.info("🐂 Paso Doble held back after the call\n"
                 "file: %s\n"
                 "wait: %.1f s\n"
                 "of it the bed dipping out: %.1f s\n"
                 "called by: %s", path.name, secs, bed_ms / 1000.0,
                 "the app" if spoken else "the hall")

    def _pd_hold_tick(self):
        """Count the wait down on the left Playing panel.

        Nothing is on the speakers while it runs — with the call left to the
        hall there is no sound at all — so the panel says what is coming and in
        how long, the way the between-songs pause does.
        """
        if self.pd_hold is None:
            return
        token, path, until = self.pd_hold
        if token != self._playback.token:
            self._end_pd_hold()       # a stop / the next title took the player
            return
        now = time.monotonic()
        # 💤 After a sleep of the PC the wait has the seconds it had left.
        if now - self.pd_hold_looked_at > ASLEEP_SECS:
            until += now - self.pd_hold_looked_at
            self.pd_hold = (token, path, until)
        self.pd_hold_looked_at = now
        remaining = until - now
        if remaining > 0:
            r = int(remaining + 0.999)
            self._set_countdown(i18n.t("🐂  Paso Doble in %d s") % r)
            if self._big_player:
                takt = self._big_player.played_takt()
                self._big_player.set_wait(
                    i18n.t("🐂  PD %s in") % takt if takt else i18n.t("🐂  PD in"),
                    f"{r} s")
                # 🟧 Blinks like a 🔉↓ fade while it counts. Every tick: a halt
                # of the title before stops the card's blink (see _on_state).
                self._big_player.set_fading(True)
            self.win.now_playing.setText(f"🐂  {r} s  —  {path.stem[:70]}")
            return
        self._end_pd_hold()
        self._release_held_start(token, path)

    def _skip_pd_hold(self) -> bool:
        """⏯ while the wait is counting: start the music now.

        The count is an estimate of how long the couples need; the operator
        watching them is the better judge. Tapping play cuts the rest of it —
        the same start the wait would have made, just earlier. Returns True
        when a wait was actually running — not for one that has already lost
        the player and only waits for its next tick to be dropped.
        """
        if self.pd_hold is None:
            return False
        token, path, _until = self.pd_hold
        self._end_pd_hold()
        if token != self._playback.token:
            return False
        log.info("🐂 Paso Doble wait cut short by ⏯\n"
                 "file: %s", path.name)
        self._release_held_start(token, path)
        return True

    def _end_pd_hold(self):
        """Drop the wait and its ticker — it has run out, or lost the player."""
        held = self.pd_hold is not None
        self.pd_hold = None
        if held:
            self.win._cart_follow_deck(None)   # 🎶 the music or the stop decides now
        if self._big_player:
            self._big_player.set_wait("", "")   # the title's stats come back
            if held:
                self._big_player.set_fading(False)
        if self.pd_hold_timer is not None:
            self.pd_hold_timer.stop()
            self.pd_hold_timer.deleteLater()   # a child of the window: one per hold
            self.pd_hold_timer = None

    def _release_held_start(self, token: int, path: Path):
        """The wait is over — start the music, unless something else has taken
        the player since (a stop, the next title, another deck)."""
        if not self.player or token != self._playback.token:
            return
        if self._is_player_stopped():
            self.player.play()      # …⏯ during the wait started it, or paused it again
        self._fade_timer.start()
        # No `_maybe_announce_start` here: the dance has been called ALREADY —
        # at the head of the wait (or by the pause before it, or by the hall).
        # Naming it a second time over the first bars is the call arriving after
        # the music it was counted from.
        self.win.now_playing.setText(f"▶\ufe0f  {path.stem[:80]}")
        self._set_countdown("")
        QTimer.singleShot(2000, self.win, lambda: self._check_playback(token, path))

    # ── Highlights ────────────────────────────────────────────────────────────

    def _ensure_pd_highlights(self, path: Path):
        """Arm the highlight stop for a playing Paso Doble: use the session
        cache or the DB (filled by 🐂 Analyze PD highlights) if we can, else
        run the detection in the background and arm once the result lands
        (the song keeps playing meanwhile)."""
        if str(path) in self.win.pd_highlights:
            self._arm_pd_stop(path)
            return
        if self.win.library.cache:
            stored = self.win.library.cache.get_pd_highlights(path)
            if stored is not None:
                self.win.pd_highlights[str(path)] = list(stored)
                self._arm_pd_stop(path)
                return
        # Nothing known yet: arm the standard phrase positions now so the track
        # has a stop while the detection runs (re-armed for real when it lands).
        self._arm_pd_stop(path)
        running = pendingWork(self.win).pd_workers.get(str(path))
        if running is not None and running.isRunning():
            return   # this very track is already being detected
        # Another track's detection may still run: this one needs its own, or it
        # keeps the generic guess for its whole playback. Each reports under its
        # path, and is kept under it, so a replay finds its own (#11, #81).
        self._start_pd_detection(path)

    def _start_pd_detection(self, path: Path):
        """Run the 🐂 detection for `path` in the background; the result
        lands in `_on_pd_highlights`."""
        pendingWork(self.win).pd_workers = {k: v for k, v in pendingWork(self.win).pd_workers.items()
                                    if v.isRunning()}
        # The file the deck plays: not at the stored path when it was found on
        # another drive or as a copy. Reported under the stored path.
        w = PdHighlightWorker(resolve_file(path, self.win._settings) or path,
                              key=str(path), parent=self.win)
        w.done.connect(self._on_pd_highlights)
        w.error.connect(self.win._on_pd_error)
        pendingWork(self.win).pd_workers[str(path)] = w
        w.start()

    def _arm_pd_stop(self, path: Path):
        """Set the stop position from the highlights and the chosen highlight
        number — `pd_stop_at` has the policy."""
        if self.play_panel.pd_editing():
            # ✏️ Hand-marking: nothing cuts the title, so a later crash can be
            # reached, heard and marked — otherwise the mark just set becomes
            # the stop and the song ends the moment it's made.
            self.pd_stop_at = None
        elif not self._pd_highlight()[0]:
            self.pd_stop_at = None
        else:
            self.pd_stop_at = pd_stop_at(
                self.win.pd_highlights.get(str(path)) or [],
                self._pd_highlight()[1],
                manual=bool(self.win.library.cache and self.win.library.cache.is_pd_manual(path)),
                duration=self._track_duration(path),
                takt=self.win._track_takt(path),
                name=path.name)
            player = self.player
            if (self.pd_stop_at is not None and player is not None
                    and str(path) == str(self._playback.path)
                    and not self._pd_verify_stop
                    and self.pd_stop_at <= player.position() / 1000.0 + PD_STOP_AHEAD):
                # A mark tapped live (with a later highlight chosen), or a
                # re-arm mid-song, can land where the music already is — the
                # next tick would hard-cut the title. It plays on instead.
                # ✔ Done editing is exempt: that stop pauses, it never cuts.
                log.info("🎯 Highlight stop already passed — the title plays on\n"
                         "file: %s\n"
                         "stop: %.1fs\n"
                         "playhead: %.1fs", path.name, self.pd_stop_at,
                         player.position() / 1000.0)
                self.pd_stop_at = None
        self._sync_big_player_limit()

    def _track_duration(self, path: Path) -> float:
        """Best-effort track length in seconds: the player's reported duration
        when it holds this track, else the scanned entry's metadata.

        Holds, not "is the playing title": while a title is being loaded,
        `_playback.path` names it already but the player still has the one
        before, and its duration is that one's."""
        player = self.player
        ms = player.duration() if player is not None else 0
        if (player is not None and ms > 0 and str(path) == str(self._playback.path)
                and player.source() == QUrl.fromLocalFile(str(path))):
            return ms / 1000.0
        ent = self.win._resolve_entry(str(path))
        return float(getattr(ent, "duration", 0) or 0)

    def _learn_pd_highlight(self):
        """🎯 Mark the current playhead as a Paso Doble highlight (flagged manual
        so 🐂 auto-detection never overwrites it). The first manual mark on a
        track replaces any auto guess; further marks add the 2nd / 3rd."""
        path = self._playback.path
        if (self._playback.dance != Dance.PD or path is None or not self.win.library.cache
                or self.player is None):
            self.win.statusBar().showMessage(
                "🎯 Play a Paso Doble first, then click when a highlight hits.", 4000)
            return
        pos = self.player.position() / 1000.0
        if pos <= 0:
            return
        if self.win.library.cache.is_pd_manual(path):
            base = [t for t in (self.win.pd_highlights.get(str(path)) or [])
                    if t is not None]
        else:
            base = []   # first manual mark wipes the auto guess
        marks = self.win._merge_pd_mark(base, round(pos, 1))
        self._store_pd_marks(path, marks)
        mmss = f"{int(pos) // 60}:{int(pos) % 60:02d}"
        log.info("🎯 Manual Paso Doble highlight set\n"
                 "file: %s\n"
                 "highlights: %s", path.name,
                 ", ".join(f"{t:.1f}s" for t in marks))
        if self.play_panel.pd_editing():
            self.win.statusBar().showMessage(
                i18n.t("🎯 Highlight at %s — %d mark(s). ✔ Done editing arms the stop.")
                % (mmss, len(marks)), 4000)
        else:
            self.win.statusBar().showMessage(
                i18n.t("🎯 PD highlight %d marked at %s (stop set to #%s)")
                % (len(marks), mmss, self._pd_highlight()[1]), 4000)

    def _store_pd_marks(self, path: Path, marks: list[float]):
        """Persist a hand-edited mark list, re-arm the stop and refresh the
        chips. An empty list means 'forget it' — auto-detection takes over."""
        cache = self.win.library.cache
        if cache is None:
            return      # both callers check the cache first
        if marks:
            self.win.pd_highlights[str(path)] = marks
            cache.put_pd_highlights(path, marks, manual=True)
        else:
            self.win.pd_highlights.pop(str(path), None)
            cache.clear_pd_highlights(path)
        cache.save()
        self._arm_pd_stop(path)
        self._refresh_pd_chips()

    def _delete_pd_mark(self, secs: float):
        """✕ on a mark chip. Dropping the last one reverts the track to 🐂
        auto-detection rather than leaving it with no highlights at all."""
        path = self._playback.path
        if path is None or not self.win.library.cache:
            return
        marks = [t for t in (self.win.pd_highlights.get(str(path)) or [])
                 if t is not None and abs(t - secs) >= 0.05]
        self._store_pd_marks(path, marks)
        if not marks:
            self.win.statusBar().showMessage(
                "🎯 Last mark deleted — 🐂 auto-detection takes over again.", 4000)

    def _nudge_pd_mark(self, secs: float, delta: float):
        """−/+ beside a mark chip: move that one mark by `delta` (±0.1 s) —
        a fine correction of a tap, never below a tenth from the start."""
        path = self._playback.path
        if path is None or not self.win.library.cache:
            return
        marks = [t for t in (self.win.pd_highlights.get(str(path)) or [])
                 if t is not None]
        i = next((i for i, t in enumerate(marks) if abs(t - secs) < 0.05), None)
        if i is None:
            return
        marks[i] = round(max(0.1, marks[i] + delta), 1)
        self._store_pd_marks(path, sorted(marks))

    def _unarmed_pd_marks(self) -> list[float]:
        """What the bar shows for a title the 🐂 stop doesn't end: a Paso
        Doble played in full keeps its highlights in view, anything else none."""
        if self._playback.dance != Dance.PD:
            return []
        return self.win._known_pd_marks(self._playback.path)

    def _refresh_pd_chips(self):
        """Push the current track's marks onto the panel's chip row."""
        self.play_panel.set_pd_marks(self.win._known_pd_marks(self._playback.path))

    def _on_pd_edit_toggled(self, on: bool):
        """✏️ Edit highlights on/off. On: the stop is suspended (see
        _arm_pd_stop) and the whole title is reachable. Off: the stop is armed
        again and the next time it's reached playback PAUSES there instead of
        advancing, so the mark can be checked by ear."""
        self._pd_verify_stop = not on
        self._refresh_pd_chips()
        if on and self.player:
            # Hold the music the moment editing starts: the stop is suspended,
            # so otherwise the title would just run on through the hall while
            # the marks are being sorted out. ⏯ / the scrubber resume it.
            self.player.pause()
        if self._playback.path is not None and self._playback.dance == Dance.PD:
            self._arm_pd_stop(self._playback.path)
        else:
            self._sync_big_player_limit()
        self.win.statusBar().showMessage(
            "✏️ Editing highlights — playback paused; scrub to a crash, ⏯ to "
            "listen, 🎯 sets a mark at the playhead." if on else
            "✔ Highlights armed — playback pauses at the stop once so you can "
            "check it.", 6000)

    def _clear_pd_highlight(self):
        """✖ Forget the current track's highlights (manual or auto) and let
        auto-detection find them again: at once for a Paso Doble on the deck,
        with the highlight stop off too, so ✏️ edit mode's chips show what it
        finds."""
        path = self._playback.path
        if path is None or not self.win.library.cache:
            return
        if not ask.confirm(self.win, i18n.t("Clear highlights"),
                i18n.t("Forget the highlights of this title?\n\n"
                       "Manual marks are lost; 🐂 auto-detection runs again.")):
            return
        self.win.library.cache.clear_pd_highlights(path)
        self.win.library.cache.save()
        self.win.pd_highlights.pop(str(path), None)
        on_deck = self._playback.path == path   # the list walks on under the question
        if on_deck:
            self.pd_stop_at = None
        self._refresh_pd_chips()
        self.win.statusBar().showMessage(
            "🎯 Highlights cleared — 🐂 auto-detection will run again.", 4000)
        if not on_deck:
            return
        if self._playback.dance == Dance.PD and self._pd_highlight()[0]:
            self._ensure_pd_highlights(path)
        elif self._playback.dance == Dance.PD:
            running = pendingWork(self.win).pd_workers.get(str(path))
            if running is None or not running.isRunning():
                self._start_pd_detection(path)
        self._sync_big_player_limit()

    def _on_pd_highlights(self, path_str: str, times: list):
        if self.win._hand_marked(path_str):
            return
        self.win.pd_highlights[path_str] = list(times)
        if self.win.library.cache:   # persist, so the next session arms instantly
            self.win.library.cache.put_pd_highlights(Path(path_str), times)
            self.win.library.cache.save()
        log.info("🐂 Paso Doble highlights detected\n"
                 "file: %s\n"
                 "highlights: %s", Path(path_str).name,
                 ", ".join("?" if t is None else f"{t:.1f}s" for t in times)
                 or "none")
        # Arm only if that very track is still the one playing.
        if (self._playback.path is not None
                and str(self._playback.path) == path_str
                and self._playback.dance == Dance.PD):
            self._arm_pd_stop(self._playback.path)
        if self._playback.path is not None and str(self._playback.path) == path_str:
            self._refresh_pd_chips()   # ✏️ edit mode shows what was found


class PdStopWindowMixin(MainWindowHost):
    """The 🐂 stop's window half: the highlights known across the decks, a title's takt and the wall's bed."""

    def _pd_wait_bed_ms(self) -> int:
        """How long the 🎶 bed still needs to dip out before the wait's silent
        seconds can run; 0 with no bed heard, or when ⚙ Settings ▸ 🎛 Cartwall
        lets it play on through the wait."""
        voices = getattr(self, "cart_voices", None)
        if voices is None or not pc.background_quiet_in_pd_wait(
                getattr(self, "_settings", {})):
            return 0
        return voices.background_down_in_ms()

    def _track_takt(self, path: Path) -> float:
        """The track's takt in bars per minute (0 = unknown). `MusicEntry.bpm`
        is bars, not beats — a Paso Doble at "T60" has bpm 60."""
        ent = self._resolve_entry(str(path))
        return float(getattr(ent, "bpm", 0) or 0)

    @staticmethod
    def _merge_pd_mark(marks: list[float], pos: float) -> list[float]:
        """The mark list after setting one at `pos`: a mark within PD_MARK_SNAP
        seconds MOVES there (correcting an early/late tap instead of stacking a
        second mark on the same crash), a fourth mark replaces the nearest one,
        and the result stays sorted. Same rule as the iOS ruler."""
        out = list(marks)
        near = next((i for i, t in enumerate(out)
                     if abs(t - pos) <= PD_MARK_SNAP), None)
        if near is not None:
            out[near] = pos
        elif len(out) < 3:
            out.append(pos)
        else:
            out[min(range(len(out)), key=lambda i: abs(out[i] - pos))] = pos
        return sorted(out)

    def _known_pd_marks(self, path) -> list[float]:
        """The highlights known for `path` — the session's copy, else the
        database's — to show, with nothing armed and nothing detected. A
        Paso Doble played in full never asks for a stop, so without this its
        stored highlights would read as none. A title never analyzed is not
        remembered as having none: a later stop still runs the detection."""
        if path is None:
            return []
        key = str(path)
        if key not in self.pd_highlights and self.library.cache:
            stored = self.library.cache.get_pd_highlights(Path(path))
            if stored is not None:
                self.pd_highlights[key] = list(stored)
        return [t for t in (self.pd_highlights.get(key) or []) if t is not None]

    def _hand_marked(self, path_str: str) -> bool:
        """A 🎯 mark set while the detection ran: it wins, as in the database."""
        return bool(self.library.cache and self.library.cache.is_pd_manual(Path(path_str)))

    def _on_pd_error(self, path_str: str, _msg: str):
        # Remember the failure so we don't re-analyze on every play.
        if not self._hand_marked(path_str):
            self.pd_highlights[path_str] = []
