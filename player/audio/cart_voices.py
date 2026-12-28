"""🎛 The cartwall's audio pool: the voices its pads sound on.

CartVoices owns its own QMediaPlayer instances, so a pad layers over the
running title instead of replacing it. The wall is in
player.widgets.cartwall, its pads in player.widgets.cart_pad.
Volume, ducking and the background dip are its mixin in
player.audio.cart_levels.
"""

import logging
import os
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, QTimer, QUrl, Signal

from planner.playing import cartwall as pc
from player.audio.cart_levels import RAMP_MS, CartLevelsMixin
from player.audio.mix import CART_DUCK
from shared.audio.file_write import settled
from shared.audio.playback import crossfade_levels, prime_disconnect_notify, quiet_ffmpeg_log

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

    from player.audio.pair_route import PairRoute
    HAS_MULTIMEDIA = True
else:
    try:
        from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

        from player.audio.pair_route import PairRoute
        HAS_MULTIMEDIA = True
    except ImportError:                               # pragma: no cover
        QAudioOutput = QMediaPlayer = PairRoute = None
        HAS_MULTIMEDIA = False

log = logging.getLogger("dancesport.gui.cartwall")


# How many pads can sound at once. Eight rather than a handful because a looping
# background bed occupies a voice for a whole Siegerehrung and the one-shots have
# to layer on top of it. Measured before it was built: ten concurrent WMF media
# sessions (these eight plus the deck and the filler) survive 200 retriggers and
# 80 source swaps on this machine without a single errorOccurred.
VOICES = 8

STEAL_FADE_MS = 120    # a voice being taken over for a different pad
TICK_MS = 100          # countdown refresh — a 3 s sting needs the digit to move
FIRE_GAP_MS = 120      # ignore a re-tap this soon: that is a double-click
# 🔈 A pad that pulls the OTHER PADS down (CartPad.duck_pads): they go down fast
# and come back over a second, like the main duck's defaults.
MIN_CROSSOVER_MS = 100  # a loop crossover shorter than this is a plain restart
# 🔇 Dead air at the edges of a looping pad's file, like the main player's
# silence skip: a stretch this long counts, the music is taken to stop this
# long after the stretch begins and to start this long before it ends.
SILENCE_MIN_S = 1.5
SILENCE_EDGE_S = 0.5    # a leading stretch must start this close to 0
SILENCE_END_SLACK_S = 1.5   # a trailing one must end this close to the end
SILENCE_RELEASE_MS = 300
SILENCE_LEAD_MS = 200
# 🔇 A pad that skips its lead-in (CartPad.skip_silence) starts this long
# before its music, so the attack is not clipped. Not SILENCE_LEAD_MS: of
# a 300 ms gap that would skip a third.
LEAD_PREROLL_MS = 25
LEAD_EDGE_S = 0.05     # the lead-in must start this close to 0
# …and it ends this long after its music stops, so the decay is not cut.
TAIL_RELEASE_MS = 25

# 🎶 A background pad under a running title: down fast, by default as fast as a
# pad pulls the music (player.audio.mix._CART_DUCK), all the way down: under a
# title the bed is silent, not quieter. When the music stops it waits a moment
# for the title switch, then fades in, by default over seconds. All of it is
# set under ⚙ Settings ▸ 🎛 Cartwall (planner.playing.cartwall.background_*_ms).


# ─────────────────────────────────────────────────────────────────────────────
# The audio pool
# ─────────────────────────────────────────────────────────────────────────────
class Voice:
    """One player of the pool, plus what it is currently doing."""

    def __init__(self, player, out, route: PairRoute):
        self.player = player
        self.out = out
        self.route = route       # 🔀 its way to the card, a channel pair or all of it
        # key and pad are set and cleared together: a voice with a pad is busy.
        self.key = None          # (page, row, col) while it is playing
        self.pad: pc.CartPad | None = None
        self.fade = 1.0
        self.fade_step = 0.0     # > 0 while fading out
        self.rise = 1.0          # a fired 🎶 pad coming up from silence
        self.rise_step = 0.0     # > 0 while it does
        # A loop crossover shapes both ramps like the main player's crossfade
        # (equal power) instead of two straight lines: the new round rises on
        # `rise`, the old one falls on `fade`.
        self.blend_in = False
        self.blend_out = False
        self.then: tuple[object, pc.CartPad] | None = None  # (key, pad) to start once the fade finishes
        self.then_manual = False  # was `then` tapped by hand (it ducks only then)
        self.manual = False      # tapped by hand: only such a pad ducks the music
        self.tail = False        # a loop's finished round, fading out under the next one
        self.tail_of = None      # …and the pad cell it belongs to: a stop takes it too
        self.dip = 1.0           # a loop fading itself down before it restarts
        self.dip_step = 0.0      # > 0 while it does; the pad stays the pad
        self.held = False        # a 🎶 pad paused under a title, to carry on later
        # A seek asked for right after a new source: the backend drops it
        # until the media is open, so _on_status performs it then.
        self.pending_ms: int | None = None
        self.started = 0.0      # monotonic, for "steal the oldest"
        self.released = 0.0      # monotonic, for "least recently used"

    @property
    def busy(self) -> bool:
        return self.key is not None

    def reset(self) -> None:
        """Forget the pad and every ramp: idle again, released just now."""
        self.key = None
        self.pad = None
        self.manual = False
        self.tail = False
        self.tail_of = None
        self.dip = 1.0
        self.dip_step = 0.0
        self.fade = 1.0
        self.fade_step = 0.0
        self.rise = 1.0
        self.rise_step = 0.0
        self.blend_in = self.blend_out = False
        self.pending_ms = None
        self.released = time.monotonic()

    def load_at(self, url, ms: int) -> None:
        """Put the voice on `url` at `ms`. A new source cannot seek yet: the
        seek waits for its media to load (see CartVoices._on_status) — and so
        does one on the same source that is still opening."""
        self.pending_ms = None
        if self.player.source() != url:
            self.player.setSource(settled(url))
            self.pending_ms = ms
        elif self.player.mediaStatus() in (QMediaPlayer.MediaStatus.NoMedia,
                                           QMediaPlayer.MediaStatus.LoadingMedia):
            self.pending_ms = ms
        self.player.setPosition(ms)

    # ── One tick of the ramps ────────────────────────────────────────────────
    @property
    def dipping(self) -> bool:
        """A loop fading itself down; a held bed's dip waits."""
        return self.dip_step > 0 and not self.held

    @property
    def rising(self) -> bool:
        return self.rise_step > 0

    @property
    def fading(self) -> bool:
        return self.fade_step > 0

    def step_dip(self) -> bool:
        """One tick down; True once the dip is at the bottom."""
        self.dip -= self.dip_step
        return self.dip <= 0

    def step_rise(self) -> bool:
        """One tick up; True while it is still coming up."""
        self.rise = min(1.0, self.rise + self.rise_step)
        if self.rise < 1.0:
            return True
        self.rise_step = 0.0
        self.blend_in = False
        return False

    def step_fade(self) -> bool:
        """One tick down; True once it is faded out."""
        self.fade -= self.fade_step
        if self.fade > 0:
            return False
        self.fade = 0.0
        self.fade_step = 0.0
        return True

    # ── 🔁 A loop's crossover ────────────────────────────────────────────────
    def can_cross_over(self) -> bool:
        """A looping pad playing on its own: no hold, no ramp, nothing queued."""
        return (self.busy and self.pad is not None and self.pad.loop
                and not self.held and not self.fading and self.dip_step <= 0
                and self.then is None)

    def take_round_from(self, old: Voice, over_ms: int) -> None:
        """This voice becomes `old`'s pad, rising from silence over `over_ms`."""
        self.key, self.pad, self.manual = old.key, old.pad, old.manual
        self.started = old.started
        self.fade = 1.0
        self.fade_step = 0.0
        self.rise = 0.0
        self.rise_step = RAMP_MS / float(over_ms)
        self.blend_in = True

    def heard(self) -> float:   # in seconds; a loop restarts its position: by the clock
        loops = self.pad is not None and self.pad.loop
        return time.monotonic() - self.started if loops else self.player.position() / 1000.0

    def become_tail(self) -> None:
        """The old round is no longer the pad: it keeps sounding, but without
        the key (the wall hears nothing of it) and without the tap (it does
        not duck), and lets go on its own."""
        self.tail_of = self.key
        self.key = None
        self.manual = False
        self.tail = True


class CartVoices(CartLevelsMixin, QObject):
    """The pads' own audio pipeline — independent of the deck and the filler.

    Voices are built once and never destroyed. A voice keeps its last file as
    its source even while idle, so tapping the same Tusch for the fortieth time
    is a setPosition(0) and not a media-session rebuild.
    """

    activeChanged = Signal(int)     # how many pads are audible
    duckChanged = Signal(bool)      # is any *ducking* pad live right now
    padStopped = Signal(object)     # the (page, row, col) that stopped
    # …because it ran out on its own: not stopped, faded, stolen or broken.
    # The ▶ queue's cue for the next pad.
    padEnded = Signal(object)
    padFailed = Signal(object)      # …because its file will not play
    # A pad is over, for whatever reason: the pad and the seconds it was heard.
    # Feeds the play log.
    padPlayed = Signal(object, float)
    padFading = Signal(object, bool)  # key, is it on its way out right now
    padHeld = Signal(object, bool)    # key, is it a 🎶 pad paused under a title
    bedsBack = Signal(list)         # keys of the 🎶 pads coming back after a title
    padTick = Signal(list)          # [(key, ms_left, frac), …]
    wantsDevice = Signal()          # a pad is about to fire — 🔇 device back
    wantsSilences = Signal(str)     # a looping pad's file, whose dead air nobody probed
    wantsEdges = Signal(str)        # a 🔇 pad's file, whose lead-in and tail nobody probed
    wantsLoudness = Signal(str)     # a 🎶 pad's file, whose equalizing gain nobody gave

    def __init__(self, parent=None, voices=VOICES, factory=None):
        super().__init__(parent)
        self._make = factory or self._build_player
        # Told when a card refused a voice's channel pair (AudioDevice).
        self.on_output_lost: Callable[[], None] | None = None
        self.pool: list[Voice] = []
        for _ in range(voices):
            player, out = self._make()
            voice = Voice(player, out, PairRoute(player, out, self))
            voice.route.on_gave_up = self._output_lost
            out.setVolume(0.0)
            player.mediaStatusChanged.connect(
                lambda status, v=voice: self._on_status(v, status))
            player.errorOccurred.connect(
                lambda err, msg, v=voice: self._on_error(v, err, msg))
            self.pool.append(voice)
        self._level = 1.0        # master × desk, pushed in by _apply_volume
        self.bed_duck = 1.0     # 🔈 the music's duck, heard by 🎶 pads only
        self._muted = False
        self.loop_mode = pc.LOOP_MODES[0]   # 🔁 how a looping pad meets its file end
        # 🔈 How far a duck_pads pad pulls the other pads: the level they are
        # at while it plays, the factor now, and where it is headed.
        self.pad_duck_level = CART_DUCK
        self.pad_duck = 1.0
        self.pad_duck_target = 1.0
        self.pad_duck_step = 0.0
        self.pad_duck_ramp = QTimer(self)
        self.pad_duck_ramp.setInterval(RAMP_MS)
        self.pad_duck_ramp.timeout.connect(self._step_pad_duck)
        self.wall_fade = pc.DEFAULT_FADE_MS   # what a pad follows by default
        self.wall_cross = pc.DEFAULT_CROSS_MS   # …and for a loop crossover
        self.silences: dict[str, list[tuple[float, float]]] = {}   # file → dead air, s
        self.silences_asked: set[str] = set()
        self.leads: dict[str, int] = {}   # file → where its music starts, ms
        self.ends: dict[str, int] = {}    # file → where its music stops, ms
        self.edges_asked: set[str] = set()
        self.gains: dict[str, float] = {}   # 🎶 file → its 📊 equalizing factor
        self.cut_back: dict[str, float] = {}   # 🎶 file → dB of it given back by +
        self.loudness_asked: set[str] = set()
        self.bg_pauses = False  # a starting title pauses 🎶 pads instead of muting them
        self.bg_up_ms = pc.DEFAULT_BG_FADE_IN_MS  # 🎶 pads coming back once the music stops
        self.bg_down_ms = pc.DEFAULT_BG_FADE_OUT_MS  # …and dipping when a title starts
        self.bg_fire_ms = pc.DEFAULT_BG_FIRE_FADE_MS  # …and coming up when fired
        self.last_fire: dict[object, float] = {}
        self.active = 0
        self.ducking = False
        self.ramp = QTimer(self)
        self.ramp.setInterval(RAMP_MS)
        self.ramp.timeout.connect(self._step_fades)
        self.tick = QTimer(self)
        self.tick.setInterval(TICK_MS)
        self.tick.timeout.connect(self._emit_tick)
        # Followed even with no background pad running, so one fired under a
        # title starts low instead of blaring for the length of the dip. 1.0 is up,
        # 0.0 is all the way down.
        self.bg = 1.0
        self.bg_target = 1.0
        self.music_paused = False   # the music is down because it is paused
        self.bed_verdict = ()   # the last set_music_playing (playing, paused, reason), for the log
        self.bg_ramp = QTimer(self)
        self.bg_ramp.setInterval(RAMP_MS)
        self.bg_ramp.timeout.connect(self._step_background)
        self.bg_hold = QTimer(self)
        self.bg_hold.setSingleShot(True)
        self.bg_hold.setInterval(pc.DEFAULT_BG_HOLD_MS)
        self.bg_hold.timeout.connect(self._beds_come_back)

    @staticmethod
    def _build_player():
        quiet_ffmpeg_log()
        player = QMediaPlayer()
        out = QAudioOutput()
        player.setAudioOutput(out)
        prime_disconnect_notify(player, out)
        return player, out

    # ── firing and stopping ──────────────────────────────────────────────────
    def seek(self, key, frac: float) -> None:
        """Jump a running pad to `frac` (0…1) of its file — the spot a drag
        across the pad let go of. A pad that is not sounding is left alone."""
        voice = self._voice_for(key)
        if voice is None or not voice.busy:
            return
        total = voice.player.duration()
        if total > 0:
            ms = int(total * max(0.0, min(1.0, frac)))
            if voice.pending_ms is not None:
                voice.pending_ms = ms   # still opening: the drag wins over the start
            voice.player.setPosition(ms)

    def is_playing(self, key) -> bool:
        """True only while the pad is really running — a pad that is fading out
        counts as free, so tapping it again re-fires instead of doing nothing."""
        voice = self._voice_for(key)
        return voice is not None and voice.fade_step <= 0

    def fire(self, key, pad: pc.CartPad, *, tapped: bool = True) -> bool | None:
        """Start `pad` on a voice. True: it plays (or will, once a stolen
        voice has faded); False: no voice was free; None: the second half of
        a double-click, ignored — the first half's outcome stands.
        `tapped=False` is a start nobody clicked (the ▶ queue moving on),
        which no double-click guard may swallow."""
        # The desk first: it holds the released flag for ALL players, and a wall
        # that quietly re-attached only its own voices would leave that flag set
        # — the deck's output would then never be handed back again.
        self.wantsDevice.emit()
        self.restore_outputs()
        now = time.monotonic()
        if tapped and now - self.last_fire.get(key, 0.0) < FIRE_GAP_MS / 1000.0:
            return None         # a double-click is one tap
        self.last_fire[key] = now
        if self.previewed == key:
            self.previewed = None   # started from the wall now, not the dialog's
        if pad.background and not self.is_playing(key):
            self.cut_back.pop(str(pad.path), None)   # fired anew: its whole cut
        if pad.stops_others:
            self._stop_others(key)
        if pad.background and tapped and self.music_paused:
            # The music is only paused, not playing: a bed the operator taps
            # by hand is wanted now, and the pause must not keep it silent.
            self.bg_hold.stop()
            self._lift_background()

        url = QUrl.fromLocalFile(str(pad.path))
        reviving = self._voice_for(key)
        if reviving is not None and reviving.player.source() != url:
            # The cell got another file: the old one fades on without the cell.
            self.padPlayed.emit(reviving.pad, reviving.heard())
            reviving.become_tail()
            self.padFading.emit(key, False)
            reviving = None
        if reviving is not None:
            # It was fading out and the operator changed their mind.
            reviving.fade = 1.0
            reviving.fade_step = 0.0
            reviving.then = None
            reviving.pad = pad
            reviving.manual = tapped
            reviving.started = now
            reviving.player.setPosition(self._first_ms(pad))
            reviving.player.play()
            self._set_held(reviving, False)
            self._arm_rise(reviving, pad)
            if pad.background and self.bg <= 0.0 and self.bg_target <= 0.0:
                self._hold_background()
            if pad.background:
                self._log_bed("🎶 Background pad fired again")
            self._apply(reviving)
            self.padFading.emit(key, False)   # stop the blink: it is back
            self._sync()
            return True

        waiting = next((v for v in self.pool
                        if v.then is not None and v.then[0] == key), None)
        if waiting is not None:
            # Already waiting for a stolen voice to fade: it starts once.
            waiting.then = (key, pad)
            return True

        voice = self._pick(url)
        if voice is None:
            log.warning("🎛 No free cartwall voice\n"
                        "pad: %s\n"
                        "reason: every voice holds a looping pad", pad.path)
            return False
        if voice.busy:
            # Taken over: let the old one down gently, start the new one on it
            # when the ramp gets there.
            voice.then = (key, pad)
            voice.then_manual = tapped
            self._start_fade(voice, STEAL_FADE_MS)
            return True
        self._start(voice, key, pad, url, manual=tapped)
        return True

    def set_silences(self, path, spans) -> None:
        """🔇 The silent stretches [[start, end], …] (seconds) of a pad's file,
        from the probe the main player uses. A looping pad's crossover goes
        from its last audible point into the first one of the next round."""
        self.silences[str(path)] = [(float(s), float(e)) for s, e in spans]

    def _audible(self, pad: pc.CartPad, total_ms: int) -> tuple[int, int]:
        """Where the music of a pad's file starts and stops, in ms: the whole file
        unless a silent stretch of at least 1.5 s sits at its start or runs to
        its end. Silence in the middle is a break the dancers know."""
        lead, end = 0, total_ms
        for start, stop in self.silences.get(str(pad.path), ()):
            if stop - start < SILENCE_MIN_S:
                continue
            if stop >= total_ms / 1000.0 - SILENCE_END_SLACK_S:
                end = min(end, int(start * 1000) + SILENCE_RELEASE_MS)
            elif start <= SILENCE_EDGE_S:
                lead = max(lead, int(stop * 1000) - SILENCE_LEAD_MS)
        return (lead, end) if end > lead else (0, total_ms)

    def ask_edges(self, path) -> None:
        """🔇 A pad that skips its silence wants to know where the music of
        `path` starts and stops. Asked once per file: the window probes it
        (wantsEdges) and answers with set_edges."""
        path = str(path)
        if path in self.leads or path in self.edges_asked:
            return
        self.edges_asked.add(path)
        self.wantsEdges.emit(path)

    def set_edges(self, path, spans) -> None:
        """The silent stretches at the top and the end of a pad's file,
        [[start, end], …] in seconds (shared.audio.audio_probes.
        detect_edge_silence), or []. A stretch from the very top is the
        lead-in, any other the tail. Kept apart from set_silences: a loop's
        crossover counts only long dead air."""
        lead = 0
        end = None
        for start, stop in spans:
            if float(start) <= LEAD_EDGE_S:
                lead = max(lead, int(float(stop) * 1000) - LEAD_PREROLL_MS)
            else:
                end = int(float(start) * 1000) + TAIL_RELEASE_MS
        self.leads[str(path)] = lead
        if end is not None and end > lead:
            self.ends[str(path)] = end
        else:
            self.ends.pop(str(path), None)

    def ask_loudness(self, path) -> None:
        """📊 A 🎶 pad wants the equalizing gain of `path`, like a title on
        the deck. Asked once per file: the window measures it (wantsLoudness)
        and answers with set_gain."""
        path = str(path)
        if path in self.gains or path in self.loudness_asked:
            return
        self.loudness_asked.add(path)
        self.wantsLoudness.emit(path)

    def set_gain(self, path, gain: float) -> None:
        """The factor that brings `path` to the loudness target, 1.0 for
        none. A bed already playing it comes to its new level at once."""
        path = str(path)
        self.gains[path] = gain
        for voice in self.pool:
            if voice.pad is not None and str(voice.pad.path) == path:
                self._apply(voice)

    def _first_ms(self, pad: pc.CartPad) -> int:
        """Where a pad's first round starts: past its lead-in when it asks."""
        if not pad.skip_silence:
            return 0
        return self.leads.get(str(pad.path), 0)

    def _last_ms(self, pad: pc.CartPad, total_ms: int) -> int:
        """Where a pad's music stops, in every loop mode and for a one-shot:
        at its last audible point (`_audible`), or before a skipped tail if
        that is earlier."""
        end = self._audible(pad, total_ms)[1]
        tail = self.ends.get(str(pad.path)) if pad.skip_silence else None
        return min(end, tail) if tail is not None else end

    def _past_tail(self, voice: Voice) -> bool:
        """🔇 Has a pad that skips its tail reached it? The file plays on in
        silence, so the pad ends (or goes round) here instead of at EndOfMedia."""
        pad = voice.pad
        if (pad is None or not pad.skip_silence or voice.tail or voice.held
                or voice.dip_step > 0):
            return False
        tail = self.ends.get(str(pad.path))
        return tail is not None and voice.player.position() >= tail

    def _round_ms(self, pad: pc.CartPad, total_ms: int) -> int:
        """Where a loop's next round starts, in every loop mode: at the first
        audible point (`_audible`), or past a skipped lead-in if that is later."""
        return max(self._audible(pad, total_ms)[0], self._first_ms(pad))

    def _output_lost(self) -> None:
        if self.on_output_lost is not None:
            self.on_output_lost()

    def stop(self, key) -> None:
        voice = self._voice_for(key)
        if voice is not None and voice.pad is not None and voice.fade_step <= 0:
            self._start_fade(voice, pc.fade_for(voice.pad, self.wall_fade))
        for tail in self._tails(lambda of: of == key):
            self._cut_tail(tail, self._tail_fade(tail))

    def stop_all(self) -> int:
        """Fade every pad out. Returns the longest fade started, in ms."""
        longest = 0
        for voice in self.pool:
            # A voice already on its steal ramp keeps fading, but the pad that
            # was waiting for it must not start any more.
            voice.then = None
            if voice.pad is not None and voice.fade_step <= 0:
                span = pc.fade_for(voice.pad, self.wall_fade)
                longest = max(longest, span)
                self._start_fade(voice, span)
        for tail in self._tails(lambda _of: True):
            self._cut_tail(tail, self._tail_fade(tail))
        return longest

    def cut_all(self) -> None:
        """⏹ Every pad silent now: the status bar's red stop. No fade, not even
        a pad's own, and nothing passed by — a voice already fading, a loop's
        tail, a bed held under the title. A pad waiting for a voice is dropped
        first, or it would start on the voice this frees."""
        for voice in self.pool:
            voice.then = None
            voice.then_manual = False
        for voice in self.pool:
            if voice.pad is not None:
                self._finish_fade(voice, "stop all sound")

    def _stop_others(self, key) -> None:
        """A ■ pad takes the floor: every other pad fades out, and one still
        waiting for a voice is not started any more."""
        for voice in self.pool:
            if voice.then is not None and voice.then[0] != key:
                voice.then = None
            if voice.key != key and voice.pad is not None and voice.fade_step <= 0:
                self._start_fade(voice, pc.fade_for(voice.pad, self.wall_fade))
        for tail in self._tails(lambda of: of != key):
            self._cut_tail(tail, self._tail_fade(tail))

    def _tail_fade(self, tail: Voice) -> int:
        """The fade a stop gives a 🔁 tail: its pad's own, else the wall's."""
        return pc.fade_for(tail.pad, self.wall_fade) if tail.pad is not None else 0

    def _tails(self, belongs) -> list[Voice]:
        """🔁 The loop rounds still fading out under their next one whose pad
        cell `belongs(cell)` accepts. They have no key, so the stops above
        would pass them by and leave up to a crossover's length sounding."""
        return [v for v in self.pool
                if v.tail and v.pad is not None and belongs(v.tail_of)]

    def _cut_tail(self, voice: Voice, span_ms: int) -> None:
        """A stop reaches a tail: a hard cut ends it now, a fade makes it go
        no later than the fade does. Never later than its own crossover."""
        if span_ms <= 0:
            self._finish_fade(voice, "stopped during the loop crossover")
            return
        voice.fade_step = max(voice.fade_step, voice.fade * RAMP_MS / float(span_ms))
    def playing_keys(self) -> list[object]:
        return [v.key for v in self.pool if v.busy]

    def rekey(self, moved: dict) -> None:
        """The wall was turned or reshaped: {old cell: new cell}. A sounding
        pad keeps its voice, it only answers to the cell it now sits in — or a
        tap there would start a second copy instead of stopping it."""
        for voice in self.pool:
            if voice.key is not None:
                voice.key = moved.get(voice.key, voice.key)
            if voice.tail_of is not None:
                voice.tail_of = moved.get(voice.tail_of, voice.tail_of)
            if voice.then is not None:
                voice.then = (moved.get(voice.then[0], voice.then[0]), voice.then[1])
        self.hushed = frozenset(moved.get(k, k) for k in self.hushed)
        self.last_fire = {moved.get(k, k): t for k, t in self.last_fire.items()}

    def set_device(self, device, pair: int = 0) -> None:
        for voice in self.pool:
            voice.route.set_device(device, pair)

    def release_outputs(self) -> None:
        """🔇 Idle audio release: let go of the sound device (see
        player.audio.audio_device.AudioDevice.release). A voice pool is built at start-up and
        then holds the card for the whole evening, so the wall has to let go too
        or the hiss stays. Only ever called with every voice silent."""
        for voice in self.pool:
            voice.route.release()

    def restore_outputs(self) -> None:
        """Take the device back before a pad is heard. Called from `fire` — the
        one door every tap goes through."""
        for voice in self.pool:
            voice.route.restore()

    def shutdown(self) -> None:
        """The one place sources ARE cleared: WMF keeps the file open, and a
        looping bed can hold one for an hour."""
        self.ramp.stop()
        self.tick.stop()
        self.bg_ramp.stop()
        self.bg_hold.stop()
        self.pad_duck_ramp.stop()
        for voice in self.pool:
            voice.key = None
            voice.pad = None
            voice.then = None
            voice.player.stop()
            voice.player.setSource(QUrl())

    # ── internals ────────────────────────────────────────────────────────────
    def _voice_for(self, key) -> Voice | None:
        for voice in self.pool:
            if voice.key == key:
                return voice
        return None

    def _idle_for(self, url) -> Voice | None:
        """A free voice, cheapest first: one that already holds `url`, an unused
        one, the least recently used one. None when every voice is taken."""
        idle = [v for v in self.pool if not v.busy and v.fade_step <= 0]
        for voice in idle:
            if voice.player.source() == url:
                return voice
        for voice in idle:
            if voice.player.source().isEmpty():
                return voice
        return min(idle, key=lambda v: v.released) if idle else None

    def _pick(self, url) -> Voice | None:
        """A voice for this file, cheapest first: one that already holds it, an
        unused one, the least recently used one — and only then take one over."""
        idle = self._idle_for(url)
        if idle is not None:
            return idle
        # Everything is busy. Never take a looping bed out from under the
        # operator — that is the one sound they expect to keep running.
        busy = [v for v in self.pool
                if v.pad is not None and v.fade_step <= 0 and not v.pad.loop]
        if busy:
            return min(busy, key=lambda v: v.started)
        # …or on its way out: after ⏹ all every voice fades for up to the wall
        # fade, and a tap in those seconds must still sound. The quietest one,
        # but never one already promised to another pad.
        fading = [v for v in self.pool
                  if v.busy and v.fade_step > 0 and v.then is None]
        return min(fading, key=lambda v: v.fade) if fading else None

    def _start(self, voice: Voice, key, pad: pc.CartPad, url, *,
               manual: bool = True) -> None:
        voice.key = key
        voice.pad = pad
        voice.manual = manual
        voice.fade = 1.0
        voice.fade_step = 0.0
        voice.started = time.monotonic()
        path = str(pad.path)
        if pad.loop and path not in self.silences_asked:
            self.silences_asked.add(path)
            if path not in self.silences:
                self.wantsSilences.emit(path)
        if pad.skip_silence:
            self.ask_edges(path)   # normally asked when the wall loaded
        if pad.background:
            # Every fire, not once: 📊 or its target may have changed since
            # the wall loaded. The window answers from the cache at once.
            self.wantsLoudness.emit(path)
        log.info("🎛 Pad started\n"
                 "file: %s\n"
                 "pad: %s\n"
                 "loop: %s\n"
                 "background: %s\n"
                 "duck: %s",
                 os.path.basename(str(pad.path)), key, pad.loop, pad.background,
                 pad.duck)
        self._arm_rise(voice, pad)
        self._apply(voice)
        voice.load_at(url, self._first_ms(pad))
        voice.player.play()
        if pad.background and self.bg <= 0.0 and self.bg_target <= 0.0:
            self._hold_background()   # fired under a title: it waits for the break
        if pad.background:
            self._log_bed("🎶 Background pad fired")
        if not self.tick.isActive():
            self.tick.start()
        self._sync()

    def _arm_rise(self, voice: Voice, pad: pc.CartPad) -> None:
        """A 🎶 pad fired with a fade-in set starts silent and comes up on the
        fade ramp; every other pad starts at its level."""
        if pad.background and self.bg_fire_ms > 0:
            voice.rise = 0.0
            voice.rise_step = RAMP_MS / float(self.bg_fire_ms)
            if not self.ramp.isActive():
                self.ramp.start()
        else:
            voice.rise = 1.0
            voice.rise_step = 0.0

    def _start_fade(self, voice: Voice, span_ms: int) -> None:
        if span_ms <= 0:
            # A hard cut, because this pad asked for one. It clicks — that is the
            # user's call to make per pad, which is why it is not the default.
            self._finish_fade(voice)
            return
        voice.rise_step = 0.0   # a bed still coming up goes down from where it got
        if voice.blend_in:       # as heard, not as the ramp counts
            voice.rise = crossfade_levels(voice.rise)[1]
            voice.blend_in = False
        voice.fade *= voice.dip   # …and so does a loop already dipping
        voice.dip = 1.0
        voice.dip_step = 0.0
        voice.fade_step = max(0.001, RAMP_MS / float(span_ms))
        if voice.key is not None:
            self.padFading.emit(voice.key, True)
        if not self.ramp.isActive():
            self.ramp.start()

    def _step_fades(self) -> None:
        running = False
        for voice in self.pool:
            running |= self._step_voice(voice)
        if not running:
            self.ramp.stop()

    def _step_voice(self, voice: Voice) -> bool:
        """One ramp tick of `voice`; True while one of its ramps still runs.
        A held bed's dip waits, and so may the timer: _set_held starts it
        again when the hold lifts."""
        running = False
        if voice.dipping:
            running = True
            if voice.step_dip():
                self._restart_loop(voice)
            else:
                self._apply(voice)
        if voice.rising:
            running |= voice.step_rise()
            if not voice.fading:
                self._apply(voice)
        if not voice.fading:
            return running
        if voice.step_fade():
            self._finish_fade(voice)
            return running
        self._apply(voice)
        return True

    def _restart_loop(self, voice: Voice) -> None:
        """A loop's next round: from where its music starts, at its own
        level. The pad keeps its key, so the wall hears nothing of it."""
        voice.dip = 1.0
        voice.dip_step = 0.0
        voice.player.setPosition(
            self._round_ms(voice.pad, voice.player.duration()) if voice.pad else 0)
        voice.player.play()
        self._apply(voice)

    def _finish_fade(self, voice: Voice, reason: str = "faded out") -> None:
        follow = voice.then
        follow_manual = voice.then_manual
        voice.then = None
        voice.then_manual = False
        self._release(voice, reason)
        if follow is not None:
            key, pad = follow
            voice.route.cut_tail()
            self._start(voice, key, pad, QUrl.fromLocalFile(str(pad.path)),
                        manual=follow_manual)

    def _release(self, voice: Voice, reason: str = "faded out") -> None:
        """Silence and rewind, but KEEP the source. The deck clears its source
        because a different title follows and WMF holds the handle; a cart voice
        is pinned to its sample on purpose, so the next tap costs nothing.
        `reason` is only for the log: why this pad ended."""
        key = voice.key
        pad = voice.pad
        if key is not None and pad is not None:
            heard = voice.heard()
            log.info("🎛 Pad ended\n"
                     "file: %s\n"
                     "pad: %s\n"
                     "reason: %s\n"
                     "position: %d / %d ms",
                     os.path.basename(str(pad.path)), key, reason,
                     voice.player.position(), voice.player.duration())
        voice.player.pause()
        voice.player.setPosition(0)
        voice.out.setVolume(0.0)
        self._set_held(voice, False)
        voice.reset()
        if key is not None:
            self.padStopped.emit(key)
            if pad is not None:
                self.padPlayed.emit(pad, heard)
        self._sync()

    def _set_held(self, voice: Voice, held: bool) -> None:
        if voice.held != held:
            voice.held = held
            if not held and voice.dip_step > 0 and not self.ramp.isActive():
                self.ramp.start()
            if voice.key is not None:
                self.padHeld.emit(voice.key, held)

    def _apply(self, voice: Voice) -> None:
        if voice.pad is None:
            return
        fade = (crossfade_levels(1.0 - voice.fade)[0] if voice.blend_out
                else voice.fade)
        rise = crossfade_levels(voice.rise)[1] if voice.blend_in else voice.rise
        vol = self._level * voice.pad.volume * fade * rise * voice.dip
        if voice.pad.background:
            vol *= self.bg * self.bed_duck * self._bed_gain(str(voice.pad.path))
        if not self._pulls_pads(voice):
            vol *= self.pad_duck
        if self._muted:
            vol = 0.0
        voice.out.setVolume(max(0.0, min(1.0, vol)))

    def _on_error(self, voice: Voice, err, msg: str) -> None:
        log.warning("🎛 Cartwall voice error\n"
                    "error: %s\n"
                    "detail: %s", err, msg)
        if voice.busy:
            self._fail(voice, "error")

    def _fail(self, voice: Voice, reason: str) -> None:
        """Its file will not play: free the voice (and duck), and say so."""
        key = voice.key
        self._finish_fade(voice, reason)
        if key is not None:
            self.padFailed.emit(key)

    def _on_status(self, voice: Voice, status) -> None:
        if voice.pad is None:
            return
        if voice.pending_ms is not None and status in (
                QMediaPlayer.MediaStatus.LoadedMedia,
                QMediaPlayer.MediaStatus.BufferedMedia):
            voice.player.setPosition(voice.pending_ms)
            voice.pending_ms = None
            return
        if status == QMediaPlayer.MediaStatus.InvalidMedia:
            # A file that cannot be decoded never reaches EndOfMedia, so it
            # would hold its voice and the duck for good. Not even a loop
            # pad retries it.
            self._fail(voice, "error: invalid media")
            return
        if status != QMediaPlayer.MediaStatus.EndOfMedia:
            return
        self._at_end(voice, "end of file")

    def _at_end(self, voice: Voice, reason: str) -> None:
        """A pad's round is over: at the end of its file, or 🔇 where its
        music stops (`_past_tail`)."""
        if voice.tail:
            self._finish_fade(voice, "loop crossover")   # its round is over
            return
        if voice.pad is not None and voice.pad.loop:
            # Endless repeat by starting the file over. NOT
            # setLoops(Infinite) — this codebase moved off that API on this
            # backend.
            voice.route.play_out()
            self._restart_loop(voice)
            return
        # It ended where it was meant to: no fade — but a pad that stole this
        # voice mid-ramp is still waiting for it.
        key = voice.key
        natural = voice.fade_step <= 0 and voice.then is None
        if natural:
            voice.route.finish()
        self._finish_fade(voice, reason)
        if natural:
            self.padEnded.emit(key)   # after the release: the voice is free again

    def _maybe_crossover(self, voice: Voice) -> None:
        """🔁 A looping pad near the end of its file hands the next round to a
        second voice, which comes up from the top while this one fades out —
        over the pad's own crossover length or the setting's, never more than
        a third of the music (dead air at the file's edges is not counted, see
        `_audible`). A length of 0, a too-short file or no free voice keep
        the plain restart at the end (see _on_status)."""
        pad = voice.pad
        # can_cross_over() already needs a pad; bound here so the type shows it
        if self.loop_mode == "hard" or pad is None or not voice.can_cross_over():
            return
        over = self._crossover_ms(voice, pad)
        if over is None:
            return
        if self.loop_mode == "fade":
            log.info("🔁 Loop fade out and restart\n"
                     "file: %s\n"
                     "pad: %s\n"
                     "over: %d ms",
                     os.path.basename(str(pad.path)), voice.key, over)
            voice.dip_step = RAMP_MS / float(over)
            if not self.ramp.isActive():
                self.ramp.start()
            return
        url = voice.player.source()
        nxt = self._idle_for(url)
        if nxt is None:
            return
        log.info("🔁 Loop crossover\n"
                 "file: %s\n"
                 "pad: %s\n"
                 "over: %d ms",
                 os.path.basename(str(pad.path)), voice.key, over)
        nxt.take_round_from(voice, over)
        self._apply(nxt)
        nxt.load_at(url, self._round_ms(pad, voice.player.duration()))
        nxt.player.play()
        voice.become_tail()
        self._start_fade(voice, over)
        voice.blend_out = True
        if not self.ramp.isActive():
            self.ramp.start()
        self._sync()

    def _crossover_ms(self, voice: Voice, pad: pc.CartPad) -> int | None:
        """How long the crossover of `voice`'s loop (`pad`) lasts when it is
        due now; None while it is not due or the music is too short for one."""
        total = voice.player.duration()
        lead, end = self._audible(pad, total)[0], self._last_ms(pad, total)
        span = min(pc.cross_for(pad, self.wall_cross), (end - lead) // 3)
        left = end - voice.player.position()
        if total <= 0 or span < MIN_CROSSOVER_MS or left > span + TICK_MS:
            return None
        # A tick that came late leaves less than the span: blend in what is
        # left, or the new round is not at full when the old one runs out.
        return max(RAMP_MS, min(span, left))

    def _emit_tick(self) -> None:
        for voice in self.pool:
            if voice.busy and self._past_tail(voice):
                self._at_end(voice, "end of its music")
        for voice in self.pool:
            self._maybe_crossover(voice)
        rows = []
        for voice in self.pool:
            if not voice.busy:
                continue
            total = voice.player.duration()
            if total > 0 and voice.pad is not None and voice.pad.skip_silence:
                total = self._last_ms(voice.pad, total)   # 🔇 down to where the music stops
            pos = voice.player.position()
            left = max(0, total - pos) if total > 0 else -1
            frac = min(1.0, pos / total) if total > 0 else 0.0
            rows.append((voice.key, left, frac))
        if rows:
            self.padTick.emit(rows)
        else:
            self.tick.stop()

    @staticmethod
    def _pulls_pads(voice: Voice) -> bool:
        """Is this voice a pad the operator tapped that pulls the other pads
        down? It is not pulled down itself."""
        return (voice.pad is not None and voice.pad.duck_pads
                and not voice.pad.background and voice.manual)

    def _sync(self) -> None:
        active = sum(1 for v in self.pool if v.busy)
        # 🔈 Only a pad the operator tapped ducks: the queue moving on or a pad
        # filling a pause starts under the music without pulling it down. A muted
        # wall makes no sound to duck for.
        ducking = not self._muted and any(
            v.pad is not None and v.pad.duck and not v.pad.background and v.manual
            for v in self.pool)
        # …and the same for a pad that pulls the OTHER PADS down.
        pulling = not self._muted and any(self._pulls_pads(v) for v in self.pool)
        self._aim_pad_duck(self.pad_duck_level if pulling else 1.0)
        if active != self.active:
            self.active = active
            self.activeChanged.emit(active)
        if ducking != self.ducking:
            self.ducking = ducking
            self.duckChanged.emit(ducking)
