"""The levels of the cartwall's audio pool: each pad's volume, the music's
duck under the pads, one pad pulling the others down (pad duck), and the
background pads dipping under a running title and coming back after it.

Split off player.audio.cart_voices as a mixin of CartVoices.
"""
import logging
from dataclasses import replace
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, QTimer, Signal

from planner.playing import cartwall as pc
from shared.audio.playback import CUT_TAKE_BACK_DB

if TYPE_CHECKING:
    from player.audio.cart_voices import Voice

    QObjectHost = QObject
else:
    QObjectHost = object

log = logging.getLogger("dancesport.gui.cartwall")

RAMP_MS = 25           # a level change coarser than this is an audible click
PAD_DUCK_DOWN_MS = 150
PAD_DUCK_UP_MS = 1000


class CartLevelsMixin(QObjectHost):
    """Pad volume, ducking and the background dip of CartVoices."""

    pool: list[Voice]
    if TYPE_CHECKING:
        bedsBack = Signal(list)       # CartVoices' own signal
    _level: float
    _muted: bool
    bed_duck: float
    loop_mode: str
    # Pads on their way out for the whole wall's silence or another pad's
    # floor: an endless one among them brings no pause music (_hush_pads).
    hushed: frozenset = frozenset()
    # The pad the open pad dialog's ▶ started, to stop with it.
    previewed: tuple[int, int, int] | None = None
    wall_cross: int
    wall_fade: int
    pad_duck_level: float
    pad_duck: float
    pad_duck_target: float
    pad_duck_step: float
    pad_duck_ramp: QTimer
    bg_pauses: bool
    bg_up_ms: int
    bg_down_ms: int
    bg_fire_ms: int
    bg: float
    bg_target: float
    music_paused: bool
    bed_verdict: tuple
    bg_ramp: QTimer
    bg_hold: QTimer
    gains: dict[str, float]
    cut_back: dict[str, float]

    if TYPE_CHECKING:
        def _voice_for(self, key) -> Voice | None: ...
        def _set_held(self, voice: Voice, held: bool) -> None: ...
        def _apply(self, voice: Voice) -> None: ...
        def _sync(self) -> None: ...

    # ── levels ───────────────────────────────────────────────────────────────
    def _bed_gain(self, path: str) -> float:
        """A 🎶 file's equalizing gain, with what + at 100 % gave back of its
        cut, never past the file's own level."""
        gain = self.gains.get(path, 1.0)
        if gain >= 1.0:
            return gain
        return min(1.0, gain * 10 ** (self.cut_back.get(path, 0.0) / 20))

    def take_back_cut(self) -> bool:
        """+ at 100 %: 1 dB of each playing 🎶 bed's cut back, as the player
        card does for its title. False when no bed playing had any cut left."""
        beds = {str(v.pad.path) for v in self.pool
                if v.pad is not None and v.pad.background and v.fade_step <= 0}
        cut = [path for path in beds if self._bed_gain(path) < 1.0]
        for path in cut:
            self.cut_back[path] = self.cut_back.get(path, 0.0) + CUT_TAKE_BACK_DB
        for voice in self.pool:
            if voice.pad is not None and str(voice.pad.path) in cut:
                self._apply(voice)
        return bool(cut)

    def set_level(self, level: float) -> None:
        """The desk's master × duck-button product, pushed in from _apply_volume."""
        self._level = max(0.0, min(1.0, level))
        for voice in self.pool:
            if voice.busy:
                self._apply(voice)

    def set_bed_duck(self, duck: float) -> None:
        """🔈 The duck the music takes under a spoken call (or a ducking pad),
        pushed in from _apply_volume. The 🎶 background pads are the pause
        music now, so they take it too; a one-shot pad does not."""
        self.bed_duck = max(0.0, min(1.0, duck))
        for voice in self.pool:
            if voice.busy and voice.pad is not None and voice.pad.background:
                self._apply(voice)

    def set_pad_duck_level(self, level: float) -> None:
        """🔈 The level the other pads are pulled to under a `duck_pads` pad;
        a duck that is on moves to it."""
        self.pad_duck_level = max(0.0, min(1.0, level))
        self._sync()

    def _aim_pad_duck(self, target: float) -> None:
        # The pace is set once per new target, from the way still to go: every
        # move takes its direction's span. Taken from the depth setting, a
        # depth turned to 100 % mid-duck gave a step of 0 and the duck stuck.
        if target != self.pad_duck_target:
            span = PAD_DUCK_DOWN_MS if target < self.pad_duck else PAD_DUCK_UP_MS
            self.pad_duck_step = RAMP_MS * abs(target - self.pad_duck) / span
        self.pad_duck_target = target
        if self.pad_duck != target and not self.pad_duck_ramp.isActive():
            self.pad_duck_ramp.start()

    def _step_pad_duck(self) -> None:
        down = self.pad_duck_target < self.pad_duck
        step = self.pad_duck_step
        if abs(self.pad_duck_target - self.pad_duck) <= step:
            self.pad_duck = self.pad_duck_target
            self.pad_duck_ramp.stop()
        else:
            self.pad_duck += -step if down else step
        for voice in self.pool:
            if voice.busy:
                self._apply(voice)

    def set_muted(self, muted: bool) -> None:
        """🔇 silences the wall without losing where anything is — the point of
        having it next to ⏹, which cannot bring a bed back mid-track."""
        self._muted = bool(muted)
        for voice in self.pool:
            if voice.busy:
                self._apply(voice)
        self._sync()   # a muted wall is not heard, so it cannot duck the music

    def muted(self) -> bool:
        return self._muted

    def set_loop_mode(self, mode: str) -> None:
        """🔁 How a looping pad meets the end of its file: "crossover" blends
        into its next round, "fade" dips to silence and restarts, "hard" wraps
        at once. Anything else is the default."""
        self.loop_mode = mode if mode in pc.LOOP_MODES else pc.LOOP_MODES[0]

    def set_wall_cross(self, ms: int) -> None:
        """The crossover length a looping pad follows unless it has its own."""
        self.wall_cross = max(0, min(pc.MAX_CROSS_MS, int(ms)))

    def set_wall_fade(self, ms: int) -> None:
        """The wall-wide fade-out. Pads with a fade of their own ignore it."""
        self.wall_fade = max(0, min(pc.MAX_FADE_MS, int(ms)))

    def set_background_pauses(self, pauses: bool) -> None:
        """🎶 Whether a starting title pauses the background pads (True) or
        only dips them to silence, still running, until the music stops (False)."""
        self.bg_pauses = bool(pauses)

    def set_background_fade_in(self, ms: int) -> None:
        """🎶 How long the background pads take to come back up once the music
        stops; 0 = at once. A swell already under way carries on at the new pace."""
        self.bg_up_ms = max(0, min(pc.MAX_FADE_MS, int(ms)))

    def set_background_fade_out(self, ms: int) -> None:
        """🎶 How long the background pads take to dip to silence when a title
        starts; 0 = at once."""
        self.bg_down_ms = max(0, min(pc.MAX_FADE_MS, int(ms)))

    def set_background_fire_fade(self, ms: int) -> None:
        """🎶 How long a background pad takes to come up from silence when it
        is fired; 0 = full volume at once. Only the next fire follows it."""
        self.bg_fire_ms = max(0, min(pc.MAX_FADE_MS, int(ms)))

    def set_background_hold(self, ms: int) -> None:
        """🎶 How long the music has to stay stopped before the background
        pads come back; 0 = straight away."""
        self.bg_hold.setInterval(max(0, min(pc.MAX_FADE_MS, int(ms))))

    def set_music_playing(self, playing: bool, paused: bool = False,
                          reason: str = "") -> None:
        """The deck started or stopped: 🎶 background pads dip or come back.
        Set to pause, they hold once they are down (see _hold_background).
        `paused`: the deck is only paused, its title waits. The beds stay down
        as for playing music, but a bed tapped by hand still sounds.
        `reason`: why, for the log (which rule keeps the bed down)."""
        self.music_paused = playing and paused
        verdict = (playing, paused, reason)
        changed = verdict != self.bed_verdict
        self.bed_verdict = verdict
        if playing:
            self.bg_hold.stop()
            self._aim_background(0.0)
            if changed:
                self._log_bed("🎶⬇ Background pads go down")
        elif self.bg_target < 1.0 and not self.bg_hold.isActive():
            self.bg_hold.start()
            if changed:
                self._log_bed(f"🎶⏳ Background pads come back in {self.bg_hold.interval()} ms")
        elif changed:
            self._log_bed("🎶 Music stopped, background pads stay as they are")

    def _bed_running(self) -> bool:
        return any(v.busy and v.pad is not None and v.pad.background for v in self.pool)

    def _log_bed(self, what: str) -> None:
        """One line on the 🎶 bed with the last reason the window gave, only
        while a bed runs: a night without one logs nothing here."""
        if not self._bed_running():
            return
        playing, paused, reason = self.bed_verdict or (False, False, "")
        log.info("%s\n"
                 "reason: %s\n"
                 "music: %s\n"
                 "level: %d%% (aim %d%%)",
                 what, reason or "-",
                 "paused" if playing and paused else "on" if playing else "off",
                 round(self.bg * 100), round(self.bg_target * 100))

    def background_down_in_ms(self) -> int:
        """How long the 🎶 background pads heard now still need to dip to
        silence at the fade-out pace; 0 when none is (no bed, already down,
        held, or the wall muted). A starting title waits that long unless
        the operator lets it overlap (see pc.background_overlaps)."""
        if self._muted or self._level <= 0.0 or self.bg <= 0.0:
            return 0
        if not any(v.busy and v.pad is not None and v.pad.background
                   and v.fade_step <= 0 and not v.held for v in self.pool):
            return 0
        return round(self.bg * self.bg_down_ms)

    def _beds_come_back(self) -> None:
        """The music stayed stopped through the hold: the beds come back, and
        the wall hears which, to show them. Marcel 2026-12-06: only a bed's
        first start turned the wall to it; one coming back after a title
        played on a page not shown."""
        self._lift_background()
        back = [voice.key for voice in self.pool
                if voice.busy and voice.pad is not None and voice.pad.background
                and voice.fade_step <= 0]
        if back:
            self.bedsBack.emit(back)

    def _lift_background(self) -> None:
        # Whatever the setting says now: a bed held under the title never
        # comes back otherwise.
        held = [voice for voice in self.pool if voice.held]
        for voice in held:
            self._set_held(voice, False)
            voice.player.play()
        self._aim_background(1.0)
        self._log_bed(f"🎶⬆ Background pads come back (held ones resumed: {len(held)})")

    def _hold_background(self) -> None:
        """Set to pause: the background pads are silent now, so stop them where
        they are — on the dip, never before it, or the bed cuts off audibly."""
        if not self.bg_pauses:
            return
        for voice in self.pool:
            if (voice.busy and voice.pad is not None and voice.pad.background
                    and voice.fade_step <= 0 and not voice.held):
                self._set_held(voice, True)
                voice.player.pause()

    def _aim_background(self, target: float) -> None:
        self.bg_target = target
        if self.bg != target and not self.bg_ramp.isActive():
            self.bg_ramp.start()

    def _step_background(self) -> None:
        span = self.bg_down_ms if self.bg_target < self.bg else self.bg_up_ms
        step = RAMP_MS / span if span > 0 else 1.0
        if abs(self.bg_target - self.bg) <= step:
            self.bg = self.bg_target
            self.bg_ramp.stop()
            self._log_bed("🎶 Background pads arrived")
        else:
            self.bg += step if self.bg_target > self.bg else -step
        for voice in self.pool:
            if voice.busy and voice.pad is not None and voice.pad.background:
                self._apply(voice)
        if self.bg <= 0.0:
            self._hold_background()

    def preview_volume(self, key, volume: float) -> None:
        """The pad dialog's slider, heard while it is dragged. The stored pad is
        untouched — Cancel has to leave the wall exactly as it was."""
        voice = self._voice_for(key)
        if voice is not None and voice.pad is not None:
            voice.pad = replace(voice.pad, volume=max(0.0, min(1.0, volume)))
            self._apply(voice)

    def refresh_pad(self, key, pad: pc.CartPad) -> None:
        """Settings changed while the pad runs — a volume drag has to be audible
        at once, not on the next tap."""
        voice = self._voice_for(key)
        if voice is not None:
            # The dialog's pad carries the stored path; the voice keeps the
            # resolved one it was fired with, which the edge tables are keyed by (D.B).
            voice.pad = (replace(pad, path=voice.pad.path)
                         if voice.pad is not None else pad)
            self._apply(voice)
            self._sync()
