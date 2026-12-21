"""⏱ Where the big player stops a title: its play length, the 🐂 PD stop,
the trailing silence, and how a tempo change moves that limit.

The first of the window's player mixins that moved onto the desk (item 31):
player.window.desk.Desk inherits it. The window's own `silences` and
`pd_highlights` it reads on `self.win`.
"""
from typing import TYPE_CHECKING

from planner.playing.title_end import EndRules, TitleClock, TitleEnd, title_end
from planner.playlist.checks import trailing_silence_secs
from shared.audio.playback import audible_played_secs, note_tempo_change, rewind_tempo_history

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost
else:
    DeskHost = object


class TitleLimitMixin(DeskHost):
    """⏱ The limit the big player runs a title to."""

    def _silence_stop_ms(self) -> int | None:
        """Where the 🔇 stillness skip will end the playing track, in ms of
        file time, or None — the probe found no dead air behind the last note
        (or hasn't run yet)."""
        if self._playback.path is None:
            return None
        spans = self.win.silences.get(str(self._playback.path))
        if not spans:
            return None
        start = trailing_silence_secs(self._track_duration(self._playback.path),
                                      spans)
        return None if start is None else int(start * 1000)

    def _on_tempo_changing(self, old: float, new: float, position_ms: int):
        """The tempo moves mid-title: what was danced so far stays danced.
        Read at the new rate the same file time would be more (slower) or
        less (faster) floor time — a late −16 % cut the title at once."""
        pb = self._playback
        if pb.path is None:
            return
        pb.tempo_marks, pb.tempo_shift_secs = note_tempo_change(
            pb.tempo_marks, pb.tempo_shift_secs, position_ms, pb.offset_ms, old, new)

    def _rewind_tempo(self):
        """On the play tick: a seek back past a tempo change undoes the
        change's booking, or the start of a title replayed would read the
        tempo history of a later point (rewind_tempo_history)."""
        pb, player = self._playback, self.player
        if not pb.tempo_marks or player is None:
            return
        shift = pb.tempo_shift_secs
        pb.tempo_marks, pb.tempo_shift_secs = rewind_tempo_history(
            pb.tempo_marks, shift, player.position(), pb.offset_ms,
            player.playbackRate() or 1.0)
        if pb.tempo_shift_secs != shift:
            self._sync_big_player_limit()   # the ⏳ cut's file position moved

    def _floor_secs_at(self, position_ms: int) -> float:
        """Floor seconds of this title at file position `position_ms`, as
        the timed cut counts them (the big player's labels)."""
        rate = self.player.playbackRate() if self.player else 1.0
        return audible_played_secs(position_ms, self._playback.offset_ms, rate,
                                   self._playback.tempo_shift_secs)

    def _title_clock(self) -> TitleClock:
        """How file time maps to floor time for the title on air."""
        return TitleClock(self.player.playbackRate() if self.player else 1.0,
                          self._playback.offset_ms, self._playback.tempo_shift_secs)

    def _title_end(self) -> TitleEnd:
        """Where and why the title on air ends — see planner.playing.title_end."""
        return title_end(EndRules(
            celebrating=self._celebrating(),
            pd_runs_to_highlight=self._pd_runs_to_its_highlight(),
            pd_stop_at=self.pd_stop_at,
            play_end_secs=self._play_end_secs() if self._playback.path is not None else 0.0,
            silence_stop_ms=self._silence_stop_ms(),
            celebration_due=self._celebration_due()), self._title_clock())

    def _sync_big_player_limit(self):
        """Tell the big player where playback will ACTUALLY end — ⏳ timed cut,
        🔇 dead air behind the last note, or 🐂 PD highlight stop — so it shows
        the adjusted track time next to the full length and counts down to it."""
        if not self._big_player:
            return
        end, rate = self._title_end(), self._title_clock().rate
        fade_at = None      # 〰 where the timed cut's fade-out begins, file ms
        if end.reason == "trophy":
            # 🥇 Past its cut the title plays on to the file's end: no cut and
            # no fade left to mark, the bar and the waveform span all of it.
            self._big_player.set_limit(None, "trophy", to_end=True)
            self._big_player.set_celebrate_mark(self._playback.celebrate_at_ms)
            self._big_player.set_pd_marks(self._unarmed_pd_marks())
        elif end.reason == "highlight":
            # Auto-detection leaves None where a highlight wasn't found.
            hl = [t for t in (self.win.pd_highlights.get(str(self._playback.path))
                              or []) if t] \
                if self._playback.path is not None else []
            # A stop standing in for an undetected highlight isn't in that list
            # — draw it too, so the bar always shows what will actually fire.
            if (self.pd_stop_at is not None
                    and not any(abs(t - self.pd_stop_at) < 0.5 for t in hl)):
                hl = sorted(hl + [self.pd_stop_at])
            self._big_player.set_pd_marks(hl, self.pd_stop_at)
            if end.end_ms is not None:
                self._big_player.set_limit(int(end.end_ms), "highlight")
            else:
                # The stop is on but it lands on the song's own end (finale
                # highlight at the end) → keep the 🐂 sand clock, "plays through".
                self._big_player.set_limit(None, "highlight", to_end=True)
        else:
            if end.reason == "mute":
                assert end.end_ms is not None   # a mute or a cut has its time
                self._big_player.set_limit(int(end.end_ms), "mute")
            elif end.reason == "cut":
                assert end.end_ms is not None
                # 🥇 …a cut it comes back up after says so beside it.
                self._big_player.set_limit(int(end.end_ms),
                                           then="trophy" if end.then_trophy else None)
            else:
                self._big_player.set_limit(None)
            # A PD played in full shows its highlights, nothing armed.
            self._big_player.set_pd_marks(self._unarmed_pd_marks())
            # The tick fades over the last `fade` wall-clock seconds.
            fade = float(self._pv("fade"))
            if end.cut_ms is not None and fade > 0:
                fade_at = int(end.cut_ms - fade * max(0.01, rate) * 1000)
        spans = (self.win.silences.get(str(self._playback.path))
                 if self._playback.path is not None else None)
        # ⏩ Where the title starts: what was skipped, and a pre-roll still
        # owed until the media is open. 🌅 Its fade-in runs on from there,
        # in music heard, so in file time it stretches with the tempo too.
        start_ms = self._playback.offset_ms + self._playback.pre_roll_ms
        fade_in_end = None
        if self._playback.fade_in_secs > 0:
            rate = self.player.playbackRate() if self.player else 1.0
            fade_in_end = int(start_ms + self._playback.fade_in_secs
                              * max(0.01, rate) * 1000)
        self._big_player.set_wave_overlay(spans or [], fade_at, start_ms,
                                          fade_in_end)
