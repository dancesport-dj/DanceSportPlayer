"""🎧 Pre-listen: a second player on an output of its own.

The deck's player is the hall's music — in Playing mode, and in Planning mode
too while a title runs on — so a title heard from the library pane, the 🏆
pane, the Similar window or the event plan must not take it over. With a
pre-listen output chosen in ⚙ Settings → 🔊 Sound, those go to this
player instead — the operator's headphones on a second card (or the second
output pair of one) — and the music keeps running.
"""
import logging
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from player.audio.fade_now import FadeNow
from player.audio.pair_route import PairRoute
from shared.audio.file_write import settled
from shared.audio.playback import device_id, pair_label, prime_disconnect_notify, quiet_ffmpeg_log

if TYPE_CHECKING:
    from player.widgets.player import PreviewOverlay

log = logging.getLogger("dancesport.gui.audio")

# How often the ✕ quit fade steps the volume down.
FADE_STEP_MS = 50


class CuePlayer(QObject):
    """One title at a time on the pre-listen output; `stopped` when it ends
    or is stopped, so the ▶/■ that started it can go back."""

    stopped = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        quiet_ffmpeg_log()
        self.player = QMediaPlayer(self)
        self.out = QAudioOutput(self)
        self.player.setAudioOutput(self.out)
        prime_disconnect_notify(self.player, self.out)
        self.route = PairRoute(self.player, self.out, self)
        self.route.on_gave_up = self._output_lost
        # Told when the card refused the EQ or the channel pair (AudioDevice).
        self.on_output_lost: Callable[[], None] | None = None
        self.player.mediaStatusChanged.connect(self._on_status)
        self.player.errorOccurred.connect(self._on_error)
        self._path: Path | None = None
        # Its own mini player (a PreviewOverlay), set by the window.
        self.view: PreviewOverlay | None = None
        # The mix's volume for this output (the music fader, the desk duck);
        # the ✕ quit fade's ramp is multiplied in.
        self.volume = 1.0
        self.fade = FadeNow()
        self.fade_timer = QTimer(self)
        self.fade_timer.setInterval(FADE_STEP_MS)
        self.fade_timer.timeout.connect(self._on_fade_tick)

    @property
    def path(self) -> Path | None:
        """The title pre-listening, None while nothing does."""
        return self._path

    @property
    def place(self):
        """The device it plays on, and its channel pair there."""
        return self.out.device(), self.route.pair

    @property
    def media_player(self) -> QMediaPlayer:
        return self.player

    @property
    def audio_output(self) -> QAudioOutput:
        return self.out

    def play(self, path: Path, device, pair: int = 0) -> None:
        """Play `path` on `device` (a QAudioDevice), or on its channel pair
        `pair` (player.audio.pair_route), from the top."""
        if (pair or self.route.pair
                or device_id(self.out.device()) != device_id(device)):
            # only on a change: it re-opens the card
            self.route.set_device(device, pair)
        self._path = Path(path)
        self.player.setSource(settled(QUrl.fromLocalFile(str(path))))
        self.player.play()
        log.info("🎧 Pre-listen\n"
                 "title: %s\n"
                 "output: %s\n"
                 "channels: %s", self._path.stem, device.description(),
                 pair_label(pair) if pair else "the whole device")

    def set_volume(self, volume: float) -> None:
        """The mix's volume for the pre-listen; a running quit fade stays
        under it."""
        self.volume = volume
        self._apply_volume()

    def sounding(self) -> bool:
        """A title is pre-listening right now, not paused."""
        return (self._path is not None and self.player.playbackState()
                == QMediaPlayer.PlaybackState.PlayingState)

    def fade_out_to_quit(self, secs: float) -> int:
        """✕ with the pre-listen sounding: ramp it to silence over `secs`, as
        the deck's title does (Desk.fade_out_to_quit). How long it runs, in
        ms; 0 when nothing plays here."""
        if not self.sounding():
            return 0
        if not self.fade.running:
            self.fade.start(secs)
            self.fade_timer.start()
        return round(self.fade.remaining() * 1000)

    def _on_fade_tick(self) -> None:
        if self.fade.remaining() <= 0:
            self.stop()
            return
        self._apply_volume()

    def _apply_volume(self) -> None:
        level = self.fade.level(self.fade.remaining()) if self.fade.running else 1.0
        self.out.setVolume(self.volume * level)

    def set_eq(self, bands) -> None:
        """🎚 The pre-listen output's EQ (see PairRoute.set_eq)."""
        self.route.set_eq(bands)

    def _output_lost(self) -> None:
        if self.on_output_lost is not None:
            self.on_output_lost()

    def seek(self, delta_ms: int) -> None:
        """Ctrl+←/→: move by delta_ms, kept inside the title."""
        dur = self.player.duration()
        pos = max(0, self.player.position() + delta_ms)
        if dur > 0:
            pos = min(pos, dur)
        self.player.setPosition(pos)

    def stop(self) -> None:
        if self._path is None:
            return
        self._path = None
        self.fade_timer.stop()
        self.fade.cancel()
        self._apply_volume()   # a quit backed out of: the next title at full
        self.player.stop()
        # Let go of the file and of the card: nothing is left open on it.
        self.player.setSource(QUrl())
        self.stopped.emit()

    def _on_status(self, status):
        # A file that cannot be decoded never reaches EndOfMedia: without the
        # stop, ▶/■ and the mini player would stay on "playing" for good.
        if status in (QMediaPlayer.MediaStatus.EndOfMedia,
                      QMediaPlayer.MediaStatus.InvalidMedia):
            self.stop()

    def _on_error(self, err, msg: str):
        log.warning("🎧 Pre-listen error\n"
                    "error: %s\n"
                    "detail: %s\n"
                    "title: %s", err, msg, self._path.stem if self._path else "-")
        self.stop()
