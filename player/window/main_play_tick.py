"""🕒 The 200 ms heartbeat while a title plays: the countdown, the fade-out
ramp over its last seconds, the stop at play length, the ⏸ pause and the
🐂 PD stop counting down, and the 🧊 stall watch.

A desk mixin (item 31): player.window.desk.Desk inherits it. The output mix,
the fade ramp's timer, the library, the settings and the window's PendingWork
it reads on `self.win`, which also parents the stall toast.
"""
import logging
import time
from datetime import datetime
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QUrl,
)

from planner import i18n
from player.audio.between_dances import ASLEEP_SECS
from player.audio.mix import hard_end_fade_secs
from player.window.main_audio import (
    pendingWork,
)
from shared.widgets import (
    show_toast,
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


# ✂️ A file that stops in full sound is taken down over `hard_end_fade_secs` (a
# setting), and is gone this long before it stops: aimed at the end itself, the
# last tick could leave the cut standing at a fifth of the level.
HARD_END_LEAD_SECS = 0.2

# 🧊 How long the position may stand still while the player says it plays
# before _watch_stall steps in.
STALL_MS = 5000
# 🧊 How long a file may stay opening (a NAS or USB disk spinning up) before
# the stall watch takes a load that never finishes for a stall after all.
LOAD_GRACE_MS = 30_000

class PlayTickMixin(DeskHost):
    """The heartbeat while a title plays and what it drives."""

    def _on_play_tick(self):
        """200 ms heartbeat while a song is playing: drives the countdown, the
        fade-out ramp over the last N seconds, and the stop at play length."""
        if not self.player:
            return
        # Each tick says afresh which ramp the fine steps follow; a branch
        # that leaves it unsaid stops them.
        self._fade_now.follow = None
        # Between-songs pause: count down, then fire the queued next song.
        if self._between.pending is not None:
            self._between_tick(self.player, self._between.pending)
            return
        # 🔇 Stillness skip — in EVERY mode (preview too): jump over silent
        # stretches, end the song when only dead air is left. Deliberate fades
        # (🔉↓) keep priority — no skipping mid-fade.
        if (self.player.playbackState()
                == QMediaPlayer.PlaybackState.PlayingState
                and not self._fade_now.running
                and self._maybe_skip_silence()):
            return
        if (self.player.playbackState()
                != QMediaPlayer.PlaybackState.PlayingState):
            return
        if self._watch_stall():
            return
        self._step_fade_in()
        # Manual "fade out now" (🔉↓): takes priority over the normal timed/PD
        # logic below. On either side of the desk: the 📱 phone sends it
        # whichever one is showing.
        if self._fade_now.running:
            self._hand_fade_tick(self.player)
            return
        if not self.win._is_playing_mode():
            return
        if self._closing_tick():
            return
        self._note_on_air()
        self._rewind_tempo()
        self._mark_heard_once()
        # ⏹ An "At …" stop set to fade: the time has come, so the title on air
        # fades out now — its end is then the planned stop. Not while a
        # crossfade has the next title coming in already.
        if (not self._between.xfade.fading
                and self.play_panel.stop_fade_due(datetime.now(), self._heard_secs())
                and self._playing_advance()):
            self._fade_out_now()
            return
        if self._celebration_tick():
            return
        # 🔀 Near the end of a title the list walks straight on from, the next
        # one comes in under it. The tick goes on below: until the tail player
        # takes over, the running title keeps its own fade and cut.
        self._maybe_crossfade()
        if self._pd_runs_to_its_highlight():
            self._pd_tick(self.player)
            return
        if not self._play_limit_secs() > 0:
            self._tick_to_its_end()
            return
        self._tick_to_play_length()

    def _hand_fade_tick(self, player):
        """🔉↓ One tick of the manual fade-out: ramp to silence, then end like
        a timed cut, or 🛑 hold the title where it is."""
        hold = self._fade_now.hold
        remaining = self._fade_now.remaining()
        if remaining <= 0:
            self._fade_now.cancel()
            self._set_fade_indicator(False)
            if hold:
                self._hold_after_panic(player)
                return
            self._on_timed_end("fade-out finished")
            return
        self.win._mix.fade = self._fade_now.level(remaining)
        self._apply_volume()
        self._follow_fade(("hand",))
        self._set_countdown(f"{'🛑' if hold else '🔉↓'}  {remaining:.0f} s")

    def _hold_after_panic(self, player):
        """🛑 Panic: stay on this song at this position. ⏯ brings it back up
        like a time-marker start — the level is pushed when it runs again, not
        here: the pause lands late and the buffer would play it loud."""
        self._fade_now.hold = False
        # 🔀 A hold ends a running crossfade (Marcel): the outgoing title
        # stops now, not when the pause lands, and ⏯ brings the incoming one
        # back alone with the pickup fade-in below. Ended first: it puts the
        # deck's level back to whole, which the pickup then takes to silence.
        if self._between.xfade.fading:
            self._end_crossfade()
            log.info("🔀 Crossfade ended by a 🛑 hold")
        self._arm_pickup_fade_in()
        self._playback.panic_held = True   # set before the pause tells the wall
        player.pause()
        self.win._mix.fade = 1.0
        self.level_owed = True
        self._set_countdown("🛑  held")

    def _mark_heard_once(self):
        """Grey the track once it has truly been heard for >10 s (any dance):
        not silence skipped over, nor the ground a ↩ resume jumped past."""
        if (not self.played_marked
                and self._playback.path is not None
                and self._heard_secs() >= self.win.PLAYED_AFTER_MS / 1000):
            self.played_marked = True
            self.win._mark_path_played(self._playback.path)
            self._log_play(self._playback.path)
            self.win._note_session()   # ▶ for picking the evening up after a crash

    def _tick_to_play_length(self):
        """⏳ The play tick of a title cut at its play length: the countdown,
        the fade over its last seconds, and the end when the length is reached."""
        limit = self._play_end_secs()
        fade = float(self._pv("fade"))
        # Wall-clock music heard so far: skipped silence doesn't count and the
        # tempo fader is divided out, so "1:45" is 1:45 on the floor.
        remaining = limit - self._heard_secs()
        if remaining <= 0:
            # 🥇 …unless a title of the final comes back up instead.
            if not self._begin_celebration():
                self._on_timed_end("play length reached")
            return
        x = min(1.0, remaining / fade) if fade > 0 else 1.0
        # 🥇 A title that comes back up is faded only down to its dip.
        floor = self._cut_fade_floor() if x < 1.0 else 0.0
        self.win._mix.fade = min(floor + (1.0 - floor) * x, self._hard_end_level())
        self._apply_volume()
        if 0.0 < self.win._mix.fade < 1.0:
            # Fade off: only the ✂️ hard end pulls the level down, so its
            # ramp is the one to follow (a timed one of 0 s divides by it).
            self._follow_fade(("timed", remaining, fade, floor, time.monotonic())
                              if fade > 0 else ("hard",))
        r = int(remaining + 0.999)
        self._set_countdown(f"⏳  {r // 60}:{r % 60:02d}")

    def _tick_to_its_end(self):
        """The play tick of a title with no play length to cut it. Back up
        as well when the length was toggled off mid-fade. 🔁 at full length
        counts down to the file's own end; a title let run to its end
        (runs_to_end) counts down too and fades out over its last seconds."""
        level = self._hard_end_level()
        left = self._secs_to_its_end()
        fade = float(self._pv("fade")) if self._playback.runs_to_end else 0.0
        fading = left is not None and fade > 0
        if fading and left is not None:
            level = min(level, max(0.0, min(1.0, left / fade)))
        if self.win._mix.fade != level:
            self.win._mix.fade = level
            self._apply_volume()
        if fading and 0.0 < level < 1.0:
            self._follow_fade(("timed", left, fade, 0.0, time.monotonic()))
        elif 0.0 < level < 1.0:
            self._follow_fade(("hard",))
        if left is None:
            self._set_countdown("")
            return
        r = int(left + 0.999)
        tag = "⏳" if self._playback.runs_to_end else "🔁"
        self._set_countdown(f"{tag}  {r // 60}:{r % 60:02d}")

    def _secs_to_its_end(self) -> float | None:
        """Floor seconds until the title's own end (the file's, or the 🔇
        dead air behind its last note), while 🔁 runs it full or it was let
        run to its end; None otherwise, or with no length known yet."""
        if not (self._looping() or self._playback.runs_to_end):
            return None
        player = self.player
        if player is None:
            return None
        dur = player.duration()
        if dur <= 0:
            return None
        sil_ms = self._silence_stop_ms()
        end_ms = dur if sil_ms is None else min(sil_ms, dur)
        return max(0.0, (end_ms - player.position()) / 1000
                   / max(0.01, player.playbackRate()))

    def _follow_fade(self, follow: tuple | None) -> None:
        """Let the mix's fine ramp steps carry the fade-out ramp `follow`
        until the next tick (see _step_fade_out), or nothing (None)."""
        self._fade_now.follow = follow
        if follow is not None and not self.win.ramp_timer.isActive():
            self.win.ramp_timer.start()

    def _step_fade_out(self) -> bool:
        """🔉 One fine step of the fade-out between two play ticks, on the
        mix's ramp timer (the caller pushes the level). True while there is a
        ramp to follow, so the timer keeps running for it.

        On the 200 ms tick alone the last step before silence was up to a
        fifteenth of full level on a 3 s fade, about -23 dB, cut off by the
        stop. The tick still decides which ramp runs and when the title ends;
        this only moves the level along it. The ⏳ timed ramp goes on by the
        clock from where the tick measured it."""
        follow = self._fade_now.follow
        player = self.player
        if follow is None:
            return False
        if (player is None
                or player.playbackState() != QMediaPlayer.PlaybackState.PlayingState
                or (follow[0] == "hand" and not self._fade_now.running)):
            self._fade_now.follow = None
            return False
        if follow[0] == "hand":
            level = self._fade_now.level(max(0.0, self._fade_now.remaining()))
        elif follow[0] == "hard":
            level = self._hard_end_level()
        else:
            _kind, remaining, fade, floor, at = follow
            x = max(0.0, min(1.0, (remaining - (time.monotonic() - at)) / fade))
            level = min(floor + (1.0 - floor) * x, self._hard_end_level())
        self.win._mix.fade = level
        return True

    def _hard_end_level(self) -> float:
        """✂️ The level the end of the file allows (0…1): full, unless it stops in
        full sound. A loop is left alone, its seam is meant to run through, and
        so is every title while the fade is set to off."""
        if (not self._playback.hard_ends.get(str(self._playback.path))
                or self._looping()):
            return 1.0
        fade = hard_end_fade_secs(self.win._settings)
        if fade == 0:
            return 1.0
        player = self.player
        if player is None:
            return 1.0
        dur = player.duration()
        if dur <= 0:
            return 1.0
        # Wall-clock seconds, as the fade is: the tempo fader stretches them.
        left = ((dur - player.position()) / 1000 / max(0.01, player.playbackRate())
                - HARD_END_LEAD_SECS)
        return max(0.0, min(1.0, left / fade))

    def _watch_stall(self) -> bool:
        """Playing, but the position has not moved for STALL_MS — a decoder
        hang, the output device gone. The title is reloaded where it stood and
        the operator told; a second stall of the same title gives it up like
        one that would not play (→ the next title of a running round). True
        when it stepped in."""
        player = self.player
        if player is None:
            return False
        pb = self._playback
        token, pos, now = pb.token, player.position(), time.monotonic()
        seen_token, seen_pos, since = pb.stall_seen
        slept = now - pb.stall_looked > ASLEEP_SECS
        pb.stall_looked = now
        if token != seen_token or pos != seen_pos or slept:
            pb.stall_seen = (token, pos, now)
            return False
        path = pb.path
        if 1000 * (now - since) < STALL_MS or path is None:
            return False
        if (player.mediaStatus() == QMediaPlayer.MediaStatus.LoadingMedia
                and self._still_in_load_grace(token, since, now)):
            # A file still opening is not a frozen decoder: a sleeping NAS or
            # USB disk takes seconds to spin up. The clock starts over.
            pb.stall_seen = (token, pos, now)
            return False
        pb.stall_seen = (None, 0, 0.0)
        if pb.stall_reloaded == token:
            log.error("🧊 Playback stalled again — giving up\n"
                      "file: %s", path)
            self._playback_failed(path, i18n.t("stalled"),
                                  i18n.t("⚠ Could not play: %s") % path.name)
            return True
        pb.stall_reloaded = token
        pb.loading_seen = (None, 0.0)   # the reload opens the file anew
        at = f"{pos // 60_000}:{pos // 1000 % 60:02d}"
        log.warning("🧊 Playback stalled — reloading\n"
                    "file: %s\n"
                    "at: %s", path, at)
        show_toast(self.win, i18n.t("⚠ Playback stalled — “%s” reloaded at %s.")
                    % (path.stem, at), error=True)
        player.stop()
        player.setSource(QUrl())
        # ↩ The seek waits for the media (see _on_media_status), which books it
        # as skipped ground. This ground was heard: the ⏳ play length goes on.
        pb.offset_ms -= pos
        self.resume_seek_ms = pos
        # Errors the stalled source queued on its way out are not the
        # reload's (see _load_track).
        self._set_deck_source(self._source_url(path))
        player.play()
        return True

    def _still_in_load_grace(self, token, since: float, now: float) -> bool:
        """🧊 True while this title has been opening for less than
        LOAD_GRACE_MS, counted from when the watch first saw it stand."""
        pb = self._playback
        if pb.loading_seen[0] != token:
            pb.loading_seen = (token, since)
        return 1000 * (now - pb.loading_seen[1]) < LOAD_GRACE_MS

    def _between_tick(self, player, pending):
        """⏸ The pause between two songs: its countdown, fade and advance."""
        # The deck the pause is running for, not the panel: its own switch
        # is what armed this, so its own switch is what can call it off —
        # unless 🔁 armed it, which never asked that switch (see
        # _queue_auto_advance).
        if not (self._deck_advance(pending[0]) or self._looping()):
            self._stop_play_timer()   # turned off during the pause → cancel
            player.setSource(QUrl())   # release the preloaded file
            self._set_fade_indicator(False)   # no ⏭ ramp runs on into nothing
            return
        self._between.wake(time.monotonic())
        if not self._follow_the_list():
            return
        if not self.win._is_playing_mode():
            # Planning opened over the pause holds it: nothing starts by itself
            # there, and back in Playing it counts on from the seconds it had
            # left, into the same next title (Marcel, 2026-11-14).
            self._between.hold(time.monotonic())
            self._set_fade_indicator(False)
            return
        self._between.count_on()
        # 🔉 The quit fade: the wall's beds go down, no next title follows.
        if self.win.closing.quitting:
            return
        remaining = self._between.advance_at - time.monotonic()
        if remaining > 0:
            if remaining <= self._announce_lead():
                self._maybe_announce_next()
            r = int(remaining + 0.999)
            self._set_countdown(f"⏸  {r} s")
            # 🟧 Blinks like the 🐂 wait while it counts. Every tick: the halt
            # of the title before stops the card's blink (see _on_state).
            self._set_fade_indicator(True)
            return
        if self._hold_for_announcement():
            return
        self._fire_pending_advance()

    def _pd_tick(self, player):
        """🐂 A Paso Doble danced to its highlights: no fade, only the stop."""
        # Under the 🐂 stop a Paso Doble is never faded and never cut at
        # the play length — it is danced to its highlights. Only the armed
        # highlight stop (or the natural end) may end it.
        if self.win._mix.fade != 1.0:
            self.win._mix.fade = 1.0
            self._apply_volume()
        pos = player.position() / 1000.0
        # Seeked past the mark, not played through it: disarmed, plays on.
        self._pd_drop_jumped_stop(pos, player.playbackRate())
        if self.pd_stop_at is not None:
            # The mark is a fixed musical spot in the file, so the STOP is
            # compared against the raw position — but how long until the gong
            # is wall-clock, hence the tempo rate on the countdown only.
            remaining = self.pd_stop_at - pos
            if remaining <= 0:
                if self._pd_verify_stop:
                    # ✔ Just left edit mode: pause ON the mark so it can be
                    # checked by ear instead of advancing to the next title.
                    self._pd_verify_stop = False
                    player.pause()
                    self._set_countdown("🎯  stop reached — ⏯ to go on")
                    return
                self._on_timed_end("PD highlight stop")
                return
            remaining /= max(0.01, player.playbackRate())
            r = int(remaining + 0.999)
            tag = ("🎯" if (self.win.library.cache and self._playback.path
                            and self.win.library.cache.is_pd_manual(self._playback.path))
                   else "🐂")
            self._set_countdown(f"{tag}  {r // 60}:{r % 60:02d}")
        elif (self._playback.path is not None
                and (worker := pendingWork(self.win).pd_workers.get(str(self._playback.path)))
                is not None and worker.isRunning()):
            self._set_countdown("🐂  detecting highlights…")
        else:
            self._set_countdown("🐂  plays to the end")
