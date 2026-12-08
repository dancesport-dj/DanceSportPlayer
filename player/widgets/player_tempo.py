"""🎚 The big player's tempo: the knob and its steps, the 📌 reset per title,
TSO and 🛋 Gemütlich, the ∞ loop, and applying a tempo to the player.

Mixin of BigPlayerWidget, split off player/widgets/player.py, which keeps the
card's state, its labels, the time line and the transport.
"""
import logging
from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QToolButton

from planner import i18n
from player.widgets.player_parts import TEMPO_SETTLE_MS, TEMPO_STEP, TEMPO_STEP_SETTLE_MS, TempoSlider

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QMediaPlayer
else:
    try:
        from PySide6.QtMultimedia import QMediaPlayer
    except ImportError:
        QMediaPlayer = None

if TYPE_CHECKING:
    from gui.window.hosts import BigPlayerHost
    from player.widgets.takt_meter import TaktMeterOverlay
else:
    BigPlayerHost = object

log = logging.getLogger("dancesport.gui.player")


class TempoPitchMixin(BigPlayerHost):
    """🎚 Pitching the playing title."""

    # built by BigPlayerWidget and BigPlayerSetupMixin
    tempo_player: QMediaPlayer
    takt: int | None
    takt_overlay: TaktMeterOverlay | None
    tempo: TempoSlider
    tempo_apply: QTimer
    tso_btn: QToolButton
    gem_btn: QToolButton
    gem_tip: str
    loop_btn: QToolButton
    tempo_pin: QToolButton

    def set_tempo_reset_on_track(self, on: bool):
        """Restore the reset-per-title preference (no signal) — the 📌 pin is
        its opposite: pinned means the tempo is NOT reset."""
        self.tempo_pin.blockSignals(True)
        self.tempo_pin.setChecked(not bool(on))
        self.tempo_pin.blockSignals(False)
        self._sync_tempo_pin()

    def _tempo_reset_on_track(self) -> bool:
        return not self.tempo_pin.isChecked()

    def _sync_tempo_pin(self):
        """TSO owns the pitch while it runs, so the pin has nothing to hold: it
        comes off — and stays off and greyed out — until TSO is switched off."""
        on = self.tso_btn.isChecked()
        if on and self.tempo_pin.isChecked():
            self.tempo_pin.setChecked(False)   # the preference follows the pin
        self.tempo_pin.setEnabled(not on)

    def set_tso_mode(self, on: bool):
        """Restore the TSO auto-equalize toggle (no signal)."""
        self.tso_btn.blockSignals(True)
        self.tso_btn.setChecked(bool(on))
        self.tso_btn.blockSignals(False)
        self._sync_tempo_pin()

    def toggle_tso(self):
        """TSO from a desk key or a controller: a click on the button, but
        only where it is on show (a party list has 🛋 in its place)."""
        if not self.tso_btn.isHidden():
            self.tso_btn.click()

    def toggle_tempo_pin(self):
        """📌 from a desk key or a controller: a click on the pin, but not
        while TSO pitches each title and the pin is greyed out."""
        if self.tempo_pin.isEnabled():
            self.tempo_pin.click()

    def tso_mode(self) -> bool:
        """The stored toggle value, hidden button or not (it is what is saved
        per list)."""
        return self.tso_btn.isChecked()

    def tso_applies(self) -> bool:
        """Whether the TSO pitch may run: the toggle is on AND on show. The party
        list swaps it for 🛋, so a checked but hidden TSO must do nothing there."""
        return self.tso_btn.isChecked() and not self.tso_btn.isHidden()

    def set_gemuetlich_mode(self, on: bool):
        """Restore the 🛋 gemütlich toggle (no signal)."""
        self.gem_btn.blockSignals(True)
        self.gem_btn.setChecked(bool(on))
        self.gem_btn.blockSignals(False)

    def gemuetlich_mode(self) -> bool:
        """The stored toggle value, hidden button or not (it is what is saved
        per list)."""
        return self.gem_btn.isChecked()

    def gemuetlich_applies(self) -> bool:
        """Whether the gemuetlich pitch may run: the toggle is on AND on show. A
        tournament list shows TSO in its place, so a checked but hidden gemuetlich must do
        nothing there (the mirror of `tso_applies`)."""
        return self.gem_btn.isChecked() and not self.gem_btn.isHidden()

    def toggle_gemuetlich(self):
        """🛋 The desk key: flips the toggle, but only where it is on show."""
        if not self.gem_btn.isHidden():
            self.gem_btn.toggle()

    def set_gemuetlich_key(self, key: str):
        """🛋 The icon alone does not say what it is: the tooltip names it and
        the desk key that flips it."""
        self.gem_btn.setToolTip(
            self.gem_tip + (i18n.t("\nKey: %s") % key if key else ""))

    def show_gemuetlich(self, on: bool):
        """🛋 instead of TSO: a party has no round to pitch to the mean of,
        so the list that plays shows the gemütlich button in its place."""
        self.gem_btn.setVisible(bool(on))
        self.tso_btn.setVisible(not on)

    def set_loop_mode(self, on: bool):
        """Put the 🔁 button where the caller wants it (the keyboard and the
        taskbar reach the loop through here, as they do the rest)."""
        self.loop_btn.setChecked(bool(on))

    def toggle_loop(self):
        """🔁 from a desk key or a controller: a click on the button, so the
        window asks about the play length exactly as for a click."""
        self.loop_btn.click()

    def set_loop_cut(self, on: bool):
        self._loop_cut = bool(on)

    def loop_cut(self) -> bool:
        """Whether a looping title is still cut at the play length."""
        return self._loop_cut

    def loop_mode(self) -> bool:
        """Whether the running title starts again instead of the next one.

        Deliberately not persisted anywhere: it is a decision about THIS
        moment, and an app that came back from a restart still looping one
        title would be a trap."""
        return self.loop_btn.isChecked()

    def on_new_track(self):
        """A new title is about to play — zero the fader if the user asked for
        it, so the next track starts at its natural tempo, and end any ♪ Takt
        measurement that is still standing: those taps were tapped along to the
        title that just went, and averaging the next ones against them would
        read a tempo neither track has."""
        if self._tempo_reset_on_track() and self.tempo.value() != 0:
            self.tempo.setValue(0)   # apply_tempo() right after pushes rate 1.0
        if self.takt_overlay is not None:
            self.takt_overlay.reset()

    def set_tempo_to_target(self, target_bpm: float) -> float | None:
        """Move the fader so the playing title (its takt = self.takt) is pitched
        to target_bpm, clamped to the fader's ±16 % range. Returns the takt the
        title now actually plays at — a half takt is a real answer here, so it
        is not rounded — or None when no takt / target is known."""
        if not self.takt or target_bpm <= 0:
            return None
        pct = (target_bpm / self.takt - 1.0) * 100.0
        val = max(-160, min(160, round(pct * 10)))   # fader steps are 0.1 %
        self.tempo.setValue(val)
        self.apply_tempo()   # apply at once — this is a deliberate, single set
        return self.takt * (1.0 + val / 1000.0)

    def _apply_takt_correction(self, pct: float):
        """Push the fader by the ♪ Takt overlay's measured correction. The
        current fader position already contributed to the tapped tempo, so
        the correction compounds onto it rather than replacing it."""
        current_rate = 1.0 + self.tempo.value() / 1000.0
        new_rate = current_rate * (1.0 + pct / 100.0)
        val = max(-160, min(160, round((new_rate - 1.0) * 1000)))
        self.tempo.setValue(val)
        self.apply_tempo()   # apply at once — this is a deliberate, single set

    def step_tempo(self, up: bool):
        """⌨ / 🎛 One − / + step from a desk key or a controller button."""
        self._nudge_tempo(TEMPO_STEP if up else -TEMPO_STEP)

    def set_tempo_from_knob(self, offset: float):
        """🎛 A controller's tempo knob, −1…+1 across the fader's whole range.
        Through setValue like a − / + step, so the rate lands once the knob
        stops turning (the debounce in _on_tempo), not at every one of its
        readings."""
        self.tempo.setValue(round(offset * self.tempo.maximum()))

    def _nudge_tempo(self, delta: int):
        """Step the fader by one − / + click. setValue clamps to the range, so
        holding a button at either end simply stops there."""
        self.stepping = True        # the wait for a button run, see _on_tempo
        try:
            self.tempo.setValue(self.tempo.value() + delta)
        finally:
            self.stepping = False

    def _on_tempo(self, _value: int):
        self._refresh_tempo_lbl()   # readout follows the fader instantly
        # While the handle is held, hold off. Applying the rate as the fader
        # moves was tried and is worse: every setPlaybackRate re-inits the
        # backend's resampler, so the music breaks up under the thumb for the
        # whole length of the drag. The readout is what follows live; the sound
        # changes once, when the handle is let go. Only non-drag changes
        # (wheel / arrow keys / the − + buttons) go through the timer.
        if self.tempo.isSliderDown():
            self.tempo_apply.stop()
        else:
            # A click on the groove jumps the fader there but may still turn into
            # a double-click reset — hold the rate change until that is ruled
            # out, so the reset isn't preceded by a gap at a tempo nobody asked
            # for. Wheel / arrow keys keep the short debounce.
            self.tempo_apply.start(
                QApplication.doubleClickInterval() + 60
                if self.tempo.click_pending()
                else TEMPO_STEP_SETTLE_MS if getattr(self, "stepping", False)
                else TEMPO_SETTLE_MS)

    def _on_tempo_released(self):
        self.tempo_apply.stop()
        if self.tempo.click_pending():
            # Let go this fast and it was a click, not a drag — and a click can
            # still become the double-click reset. Same hold-off as above: wait
            # it out rather than pitch the song to a value about to be undone.
            self.tempo_apply.start(QApplication.doubleClickInterval() + 60)
            return
        self.apply_tempo()   # one rate change per drag, so one short gap at most

    def reset_tempo(self):
        """Back to the track's natural tempo — the 0 button and a double-click
        on the fader. Applied at once, not debounced: this is a deliberate
        single set, usually made because the pitch is audibly wrong."""
        self.tempo_apply.stop()
        self.tempo.setValue(0)
        self.apply_tempo()

    def apply_tempo(self):
        """Push the fader's rate to the MAIN player — debounced after fader
        moves and re-asserted when a track starts (a rate set while idle can
        be dropped). If the backend hiccups and halts on the rate change,
        kick playback straight back on."""
        p = self.tempo_player
        target = 1.0 + self.tempo.value() / 1000.0
        # The ffmpeg backend re-inits its resampler on every setPlaybackRate,
        # which is the audible gap. Skip the call when the rate is already what
        # we want, so the _on_state re-assert and idle kicks don't hiccup the
        # sound for no reason.
        if abs(p.playbackRate() - target) < 0.0005:
            return
        was_playing = (p.playbackState()
                       == QMediaPlayer.PlaybackState.PlayingState)
        # The rate change is the one thing we do to a RUNNING track that makes
        # the backend tear its session down and build it again — the gap the
        # comment above warns about. If a title falls silent shortly after it
        # started, this line says whether we asked for that.
        log.info("🎛 Playback rate change\n"
                 "from: %.4f\n"
                 "to: %.4f\n"
                 "playing: %s\n"
                 "position: %d ms", p.playbackRate(), target, was_playing,
                 p.position())
        self.tempoChanging.emit(p.playbackRate(), target, p.position())
        p.setPlaybackRate(target)
        if was_playing and (p.playbackState()
                            != QMediaPlayer.PlaybackState.PlayingState):
            p.play()
        # The timed cut is wall-clock, so the file position it lands on moves
        # with the rate — MainWindow re-computes the ⏳ limit from here.
        self.tempoApplied.emit()
