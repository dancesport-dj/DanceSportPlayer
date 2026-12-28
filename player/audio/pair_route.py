"""🔀 A source on one channel pair of a multichannel card, or through the 🎚 EQ.

Windows lists some cards as ONE device with four or more channels: a
Behringer UMC404HD is "Speakers (UMC404HD 192k)", its outputs 1–4 all on that
one device. Qt plays a stereo title onto the first two channels and cannot be
asked for others, so outputs 3/4 of such a card are out of reach through a
QAudioOutput. (A card whose driver lists each pair as a device of its own, the
MAYA44's "Ch12" and "Ch34", never needs this.)

So for a pair past the first, the player's decoded audio is taken off before
Qt's output (a QAudioBufferOutput, which Qt hands over in real time), laid
onto the two channels asked for with the others silent, and written to a
QAudioSink as wide as the card. Windows mixes it with whatever else plays on
the card, the music on its outputs 1/2 included.

The 🎚 equalizer (player.audio.eq) needs the same way round, on the whole
device too: QMediaPlayer has no equalizer, so with the EQ on the audio is
taken off, filtered, and written to a stereo sink. Either way the player is
"tapped". QAudioBufferOutput exists on the FFmpeg backend only.

The tapped audio runs on a thread of its own (one for every route), not the
GUI thread: the tap, the EQ, the drift keeping and the card's sink. A GUI busy
for half a second (a rescan, a big dialog) would otherwise starve the card of
its next piece while the hall listens. Measured before it was built: with the
receiver on a worker thread, the pieces kept coming through a 1.5 s busy loop
on the GUI thread, 32 ms the longest gap. The worker never touches the player
or its QAudioOutput; what it needs of them (rate, level, paused) is pushed to
it. GUI → worker goes by signal: queued across the threads, direct in the
tests, which run the worker's half on the GUI thread (`USE_WORKER`).

The tempo fader is the one thing that changes on the way: Qt's pitch-kept
time stretch lives in its output, so what comes off before it is the title
at its own pitch, `rate` seconds of it per second. The route makes the
tempo itself, the pitch kept (player.audio.stretch_engines picks how; by
default the same Signalsmith Stretch Qt uses): on a pair or through the EQ.
Settings say so, and ask first.
Filler, cartwall, announcements and pre-listen have no tempo fader.
"""
import logging
from collections.abc import Callable

import numpy as np
from PySide6.QtCore import QCoreApplication, QObject, QThread, QTimer, Signal, Slot
from PySide6.QtMultimedia import QAudioBuffer, QAudioBufferOutput, QAudioFormat, QAudioSink, QMediaPlayer, QtAudio

from player.audio import stretch_engines
from player.audio.eq import Band, EqFilter
from shared.audio.playback import channel_pairs, device_id, pair_label

log = logging.getLogger("dancesport.gui.audio")

# Qt hands the decoded audio over in pieces, each just as it is due. The card
# starts once this much is in hand, so the next piece is there before the
# last one has played out.
# Deep enough for a tempo engine's first change: the stretch holds back about
# 120 ms when it starts, and at 80 ms the card ran dry (measured on the card).
PREBUFFER_MS = 200
# The sink's own buffer: room for the prebuffer and a piece on top of it.
SINK_MS = 400
# The player runs on the computer's clock, the card on its own; the two drift
# apart by a few seconds a day. What is queued when a piece arrives is held in
# this band by playing one frame of a piece twice, or leaving one out: one
# sample in 4400, nobody hears it. Its floor carries the stretch's hold-back
# too, all evening long, with ~80 ms to spare.
LOW_MS = 200
BAND_MS = 30
# A queue past this (the event loop stalled) is cut back to the prebuffer.
MAX_QUEUED_MS = 600
# A piece that does not start where the last one ended: a seek, or a new title
# without a stop in between. What is queued belongs elsewhere then.
JUMP_US = 50_000
FLUSH_MS = 10
# How long quitting waits for the audio thread to close its cards.
QUIT_WAIT_MS = 2000

# Off in the tests: the worker's half runs on the calling thread, in order.
USE_WORKER = True


# ── the audio thread ─────────────────────────────────────────────────────────

class _Closer(QObject):
    """Lives on the audio thread: closes every route's card there, then ends
    the thread, so no sink is left open for the process's teardown."""

    @Slot()
    def close_all(self):
        for pump in self.findChildren(_Pump):   # every route's (see PairRoute._wire)
            pump.drop("quit")
        QThread.currentThread().quit()


_thread: QThread | None = None
_closer: _Closer | None = None


class _Signals(QObject):
    close = Signal()


_signals: _Signals | None = None

# An audio thread that did not stop in time at quit, with its closer and the
# pumps that closer owns: held here so none of them is destroyed while the
# thread runs (that aborts the process). exit_app's os._exit ends the process
# around them.
LEFT_RUNNING: list[tuple[QThread, _Closer | None]] = []


def _audio_thread() -> tuple[QThread, _Closer]:
    """The one thread every tapped route's audio runs on, started on first use
    and ended when the application quits."""
    global _thread, _closer, _signals
    if _thread is None:
        _thread = QThread()
        _thread.setObjectName("audio-tap")
        _closer = _Closer()
        _closer.moveToThread(_thread)
        _signals = _Signals()
        _signals.close.connect(_closer.close_all)
        _thread.start(QThread.Priority.TimeCriticalPriority)
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(stop_audio_thread)
        log.info("🔀 Audio tap thread started")
    closer = _closer
    if closer is None:   # made together with _thread above
        raise RuntimeError("the audio tap thread has no closer")
    return _thread, closer


def stop_audio_thread() -> None:
    """Close every tapped card and end the audio thread (on quit). A running
    QThread destroyed at exit aborts the process."""
    global _thread, _closer, _signals
    thread, signals, closer = _thread, _signals, _closer
    if thread is None or signals is None:
        return
    signals.close.emit()   # queued: the closer runs on the audio thread
    if not thread.wait(QUIT_WAIT_MS):
        # Not terminate(): that stops it wherever it stands, inside a Python
        # slot holding the interpreter's lock or a card's, and the way out
        # hangs or crashes there.
        log.warning("🔀 Audio tap thread did not stop, left to the process exit\n"
                    "waited: %d ms", QUIT_WAIT_MS)
        LEFT_RUNNING.append((thread, closer))
    _thread = _closer = _signals = None


# ── the worker's half: the audio on its way ─────────────────────────────────

class _Pump(QObject):
    """The tapped audio of one route, from Qt's pieces to the card. Lives on
    the audio thread; everything it is told arrives through its slots."""

    gaveUp = Signal(object, str)   # the format it was to play in, why

    def __init__(self):
        super().__init__()
        self.device = None
        self.pair = 0
        self.fmt: QAudioFormat | None = None
        self.sink: QAudioSink | None = None
        self.io = None
        self.pending = bytearray()
        self.next_us: int | None = None
        self.draining = False
        self.low: float | None = None
        self.rate = 1.0
        self._level = 1.0
        self.paused = False
        self.clip_said = False   # 📝 "over full scale" said for this title
        self.eq = EqFilter()
        self._bands: tuple[Band, ...] = ()
        # A tempo other than 1, its pitch kept: built for the card's rate on
        # the first such tempo (Rubber Band's starts an ffmpeg, and a cart
        # voice or the announcer never leaves tempo 1).
        self.stretch = None
        self.flusher = QTimer(self)
        self.flusher.setInterval(FLUSH_MS)
        self.flusher.timeout.connect(self._flush)

    # ── told by the route ────────────────────────────────────────────────────

    @Slot(object, int, object)
    def configure(self, device, pair: int, fmt):
        """Play on `device` (channel pair `pair`, 0 = the first two) in `fmt`;
        None = nowhere (untapped)."""
        self.drop("output changed")
        self.device, self.pair, self.fmt = device, pair, fmt
        if fmt is not None:
            self.eq.set_bands(self._bands, fmt.sampleRate())
        self.stretch = None
        self._want_stretch()

    @Slot(object)
    def set_bands(self, bands):
        """The EQ's bands, a tuple of player.audio.eq.Band ((): as it is).
        Designed with the next piece: a filter takes 5-20 ms on this thread,
        and a slider drag's steps between two pieces need only the last."""
        self._bands = tuple(bands)

    @Slot(float)
    def set_rate(self, rate: float):
        """The player's tempo. Told to an idle stretch too: Rubber Band
        starts its next title's process at it."""
        self.rate = rate or 1.0
        if self.stretch is not None:
            self.stretch.set_rate(self.rate)
        else:
            self._want_stretch()

    def _want_stretch(self):
        """The stretch, built once the tempo leaves 1. Rubber Band's spare
        starts only then: the title of that first change may go through its
        stand-in."""
        if self.stretch is None and self.fmt is not None and self.rate != 1.0:
            self.stretch = stretch_engines.make(self.fmt.sampleRate())
            self.stretch.set_rate(self.rate)

    @Slot(float)
    def set_level(self, level: float):
        if self.fmt is not None and level - self._level > 0.2:
            queued = self._queued_ms(self.fmt)
            if queued > 20:
                # 📝 A loud bit at a fade's end: the level came back while
                # what was queued (the last title's tail?) still plays.
                log.info("🔀 Level raised over queued audio\n"
                         "from: %.2f\n"
                         "to: %.2f\n"
                         "queued: %.0f ms", self._level, level, queued)
        self._level = level
        if self.sink is not None:
            self.sink.setVolume(level)

    @Slot(bool)
    def set_paused(self, paused: bool):
        self.paused = paused
        if self.sink is None:
            return
        if paused:
            self.sink.suspend()
        elif self.sink.state() == QtAudio.State.SuspendedState:
            self.sink.resume()

    @Slot(str)
    def drop(self, reason: str):
        """Nothing queued is to be heard any more: a stop, a seek, a move."""
        self._say_drop(reason)
        self.clip_said = False
        self.pending.clear()
        self.next_us = None
        self.draining = False
        self.eq.reset()
        if self.stretch is not None:
            self.stretch.reset()
        self._close()
        self.flusher.stop()

    def _say_drop(self, reason: str):
        # 📝 Only a drop that cuts something off: the card restarts after a
        # prebuffer, which mid-title is a gap the hall hears.
        if self.fmt is None or (self.sink is None and not self.pending):
            return
        log.info("🔀 Tapped audio dropped\n"
                 "reason: %s\n"
                 "queued: %d ms", reason, self._queued_ms(self.fmt))

    @Slot()
    def end(self):
        """The title ran out: what is queued is its last bit, to be heard."""
        self.draining = True
        if self.stretch is not None and self.stretch.holding:
            # The stretch's lookahead is the title's last bit: heard as it is.
            self._queue(self.stretch.flush())
        self._flush()
        if self.pending or self.sink is not None:
            self.flusher.start()

    # ── the pieces ───────────────────────────────────────────────────────────

    @Slot(QAudioBuffer)
    def on_buffer(self, buf: QAudioBuffer):
        if self.fmt is None or not buf.isValid() or not buf.byteCount():
            return   # Qt closes a title with an empty piece
        start = buf.startTime()
        if self.draining:
            # A title ran out and the next follows: after its tail, not over it.
            self.draining = False
        elif self.next_us is not None and abs(start - self.next_us) > JUMP_US:
            self.drop("piece gap\ngap: %d ms" % ((start - self.next_us) // 1000))
        self.next_us = start + buf.duration()
        stereo = np.frombuffer(buf.constData(), dtype=np.float32)
        frames = len(stereo) // 2
        if not frames:
            return
        self._queue(self._at_tempo(stereo[:2 * frames].reshape(frames, 2)))

    def _queue(self, stereo):
        """Stereo frames at the heard tempo: through the EQ, onto the card."""
        fmt = self.fmt
        if fmt is None or not len(stereo):
            return
        self.eq.set_bands(self._bands, fmt.sampleRate())   # unchanged: returns at once
        stereo = self.eq.process(stereo)
        if not self.clip_said and len(stereo):
            peak = float(np.abs(stereo).max())
            if peak > 1.0:
                # 📝 Distortion the card makes of it: a stretch or an EQ
                # boost took a loud master past full scale.
                self.clip_said = True
                log.info("🔀 Tapped audio over full scale\n"
                         "peak: %.2f\n"
                         "engine: %s", peak, getattr(self.stretch, "engine", "-"))
        channels = fmt.channelCount()
        if channels == 2:
            wide = np.ascontiguousarray(stereo, dtype=np.float32)
        else:
            wide = np.zeros((len(stereo), channels), dtype=np.float32)
            first = 2 * self.pair
            wide[:, first:first + 2] = stereo
        self.pending += self._keep_pace(wide).tobytes()
        self._flush()
        if not self.flusher.isActive():
            self.flusher.start()

    def _at_tempo(self, stereo):
        """The piece at the player's tempo, its pitch kept (Qt's own stretch
        is past the tap). At tempo 1 nothing is held back, until the stretch
        has started on the title: then it carries on to the next drop, as
        leaving it mid-title would skip its lookahead. An idle stretch takes
        up a newly chosen engine."""
        stretch = self.stretch
        if stretch is None:
            return stereo
        if getattr(stretch, "failed", False):
            stretch_engines.note_broken(stretch.engine)
        if (not stretch.holding and stretch.engine != stretch_engines.current()
                and self.fmt is not None):
            stretch = self.stretch = stretch_engines.make(self.fmt.sampleRate())
            stretch.set_rate(self.rate)
        if self.rate == 1.0 and not stretch.holding:
            return stereo
        stretch.set_rate(self.rate)
        return stretch.process(stereo)

    def _keep_pace(self, wide):
        """One frame more or less while the queue strays from its band: the
        two clocks' drift (see LOW_MS). Measured as a piece arrives, when
        the queue is at its lowest."""
        if self.sink is None or self.fmt is None:
            return wide
        low = self._queued_ms(self.fmt)
        if low <= 0:
            # Ran dry: start over with a full prebuffer rather than limp on.
            # Said every time: a dry card is a dropout the hall heard.
            channels = pair_label(self.pair) if self.pair else "the whole device"
            log.warning("🔀 Tapped audio ran dry\n"
                        "output: %s\n"
                        "channels: %s",
                        self.device.description() if self.device is not None else "-",
                        channels)
            self._close()
            return wide
        self.low = low if self.low is None else self.low + 0.05 * (low - self.low)
        if self.low < LOW_MS - BAND_MS:
            return np.vstack([wide, wide[-1:]])
        if self.low > LOW_MS + BAND_MS and len(wide) > 1:
            return wide[:-1]
        return wide

    def _queued_ms(self, fmt: QAudioFormat) -> float:
        queued = len(self.pending)
        if self.sink is not None:
            queued += self.sink.bufferSize() - self.sink.bytesFree()
        return fmt.durationForBytes(queued) / 1000

    @Slot()
    def _flush(self):
        fmt = self.fmt
        if fmt is None:
            return
        failed = self.sink
        if (failed is not None and failed.state() == QtAudio.State.StoppedState
                and failed.error() != QtAudio.Error.NoError):
            # The card went away mid-title (unplugged). A stopped sink still
            # counts its buffer as queued, so it never runs dry: open again.
            # Polled, not stateChanged: PySide cannot hand its QAudio::State
            # to a Python slot.
            log.warning("🔀 Tapped audio card stopped\n"
                        "output: %s\n"
                        "error: %s",
                        self.device.description() if self.device is not None else "-",
                        failed.error())
            self._close()
        if self.io is None:
            if not self.pending:
                self.flusher.stop()
                return
            if (fmt.durationForBytes(len(self.pending)) < PREBUFFER_MS * 1000
                    and not self.draining):
                return
            if not self._open(fmt):
                return
        sink, io = self.sink, self.io
        if sink is None or io is None:
            return
        if self._queued_ms(fmt) > MAX_QUEUED_MS:
            cut = len(self.pending) - fmt.bytesForDuration(PREBUFFER_MS * 1000)
            cut -= cut % fmt.bytesPerFrame()
            if cut > 0:
                del self.pending[:cut]
                log.info("🔀 Tapped audio queue cut back\n"
                         "dropped: %d ms", fmt.durationForBytes(cut) // 1000)
        n = min(len(self.pending), sink.bytesFree())
        n -= n % fmt.bytesPerFrame()
        if n > 0:
            written = io.write(bytes(self.pending[:n]))
            if written > 0:
                del self.pending[:written]
        if (self.draining and not self.pending
                and sink.state() == QtAudio.State.IdleState):
            self._close()   # the tail has played out: the card is free again

    def _open(self, fmt: QAudioFormat) -> bool:
        device = self.device
        if device is None:
            return False
        if not device.isFormatSupported(fmt):
            self._give_up("the card refuses %d channels" % fmt.channelCount())
            return False
        sink = QAudioSink(device, fmt, self)
        sink.setBufferSize(fmt.bytesForDuration(SINK_MS * 1000))
        sink.setVolume(self._level)
        io = sink.start()
        if io is None or sink.error() != QtAudio.Error.NoError:
            sink.deleteLater()
            self._give_up("the card did not open (%s)" % sink.error())
            return False
        self.sink, self.io, self.low = sink, io, None
        if self.paused:
            sink.suspend()
        return True

    def _give_up(self, why: str):
        """The card cannot be played this way: the route goes back to Qt's
        own output on the whole card rather than silence."""
        self.drop("gave up")
        refused, self.fmt = self.fmt, None
        self.gaveUp.emit(refused, why)

    def _close(self):
        if self.sink is not None:
            self.sink.stop()
            self.sink.deleteLater()
        self.sink = self.io = None
        self.low = None


# ── the GUI's half: the player and its way to the card ──────────────────────

class PairRoute(QObject):
    """One player's way to its output: its QAudioOutput on a whole device
    (Qt's own path, as it always was), or tapped: channel pair `pair` of a
    wider card, and/or through the 🎚 EQ. The QAudioOutput stays the source's
    level either way: the owner fades it as before, and a tapped player's
    sink follows it.

    Nothing of the player is touched until it is first tapped, so a source on
    a whole device without EQ runs exactly the code it did."""

    configure = Signal(object, int, object)
    _bands = Signal(object)
    rate = Signal(float)
    _level = Signal(float)
    paused = Signal(bool)
    drop_now = Signal(str)
    end_now = Signal()

    def __init__(self, player, out, parent=None):
        super().__init__(parent)
        self.player = player
        self.out = out
        self.pair = 0
        self.eq_bands: tuple[Band, ...] | None = None   # None: no EQ path
        self.device = None
        self.released = False
        self.wired = False
        self.watching = False
        self.ended = False
        self.stopped = False   # a stop whose queue has not gone yet
        self.paused_ms = 0   # where the player paused: a move from it is a seek
        self.tap: QAudioBufferOutput | None = None
        self.pump: _Pump | None = None
        self.asked_fmt: QAudioFormat | None = None   # what the pump was last told
        self.sent_level = 0.0   # the level the pump has
        # Told when the card refused this way and the route went back to Qt's.
        self.on_gave_up: Callable[[], None] | None = None

    @property
    def tapped(self) -> bool:
        """Whether the audio is taken off before Qt's output."""
        return bool(self.pair) or self.eq_bands is not None

    @property
    def lag_ms(self) -> int:
        """How long after the player the hall hears it."""
        return LOW_MS if self.tapped else 0

    # An owner that ends a sound says so before it pauses or stops the player:
    # the player is there `lag_ms` before the hall.

    def finish(self) -> None:
        """The sound ends here, as if its file did: what is queued is heard."""
        if self.tapped:
            self._end()

    def play_out(self) -> None:
        """A loop's round ends here: what is queued is heard, then the next."""
        if self.tapped:
            self.end_now.emit()

    def cut_tail(self) -> None:
        """Another sound takes over: nothing queued is to be heard at its level."""
        if self.tapped:
            self.ended = False
            self.drop_now.emit("taken over")

    def set_device(self, device, pair: int = 0) -> None:
        """Play on `device`: the whole of it, or its channels 2·pair+1 and
        2·pair+2. A pair the card does not have is the whole card."""
        if pair and channel_pairs(device) <= pair:
            log.warning("🔀 Channel pair not on this card\n"
                        "output: %s\n"
                        "asked for: %s\n"
                        "playing on: the whole device",
                        device.description(), pair_label(pair))
            pair = 0
        if pair == self.pair == 0 and not self.tapped:
            self.device = device
            self.out.setDevice(device)
            return
        if (pair == self.pair and self.device is not None
                and device_id(self.device) == device_id(device)):
            return
        self.out.setDevice(device)   # so out.device() still says where
        self.device = device
        self.pair = pair
        self._reroute()
        log.info("🔀 Output on a channel pair\n"
                 "output: %s\n"
                 "channels: %s", device.description(),
                 pair_label(pair) if pair else "the whole device")

    def set_eq(self, bands) -> None:
        """🎚 The EQ: a tuple of player.audio.eq.Band to filter through (empty:
        through the EQ path but as it is, the A/B bypass), or None for Qt's
        own output. All of it is heard at once, on the title playing: going
        on or off the path re-opens the card, a short gap, but the operator
        hears what the switch does."""
        bands = None if bands is None else tuple(bands)
        was = self.tapped
        self.eq_bands = bands
        if self.pump is not None and bands is not None:
            self._bands.emit(bands)
        if self.tapped != was:
            if self.device is None:
                self.device = self.out.device()
            self._reroute()

    def release(self) -> None:
        """🔇 Let go of the card (see AudioDevice.release)."""
        self.released = True
        self.player.setAudioOutput(None)
        if self.wired:
            self.player.setAudioBufferOutput(None)
        if self.pump is not None:
            self.drop_now.emit("release")

    def restore(self) -> None:
        """Take the card back before anything is heard."""
        if self.released:
            self.released = False
            # Qt's FFmpeg backend feeds no tap on a player that has neither
            # output when the tap comes: its own first, _attach() trades it.
            self.player.setAudioOutput(self.out)
            self._attach()
        elif not self.tapped and self.player.audioOutput() is None:
            self.player.setAudioOutput(self.out)

    def _reroute(self):
        if self.pump is not None:
            self.drop_now.emit("output changed")
        self.asked_fmt = None   # a refusal still to come is about the card before
        if not self.released:
            self._attach()

    def _attach(self):
        # Never neither output while it plays, not even between two calls:
        # Qt's FFmpeg backend drops the renderer of a playing player left
        # without both, and a tap attached after that hears nothing for the
        # rest of the title. So the new output first, the old one after.
        if not self.tapped:
            self.player.setAudioOutput(self.out)
            if self.wired:
                self.player.setAudioBufferOutput(None)
            self.asked_fmt = None
            if self.pump is not None:
                self.configure.emit(None, 0, None)
            return
        self._wire()
        fmt = self.asked_fmt = self._sink_format(self.device, self.pair)
        self.configure.emit(self.device, self.pair, fmt)
        self._bands.emit(self.eq_bands or ())
        self.rate.emit(self.player.playbackRate() or 1.0)
        self._send_level(self._volume())
        self.paused.emit(self.player.playbackState()
                          == QMediaPlayer.PlaybackState.PausedState)
        tap_fmt = QAudioFormat()
        tap_fmt.setSampleRate(fmt.sampleRate())
        tap_fmt.setChannelCount(2)
        tap_fmt.setSampleFormat(QAudioFormat.SampleFormat.Float)
        # Kept, never deleted while the player lives: Qt 6.12 clears the
        # player's tap when ANY tap it was once given is destroyed, and the
        # title goes silent (scratchpad retap_probe.py, delete_old: 0.00 s).
        # A new one only for a card at another rate; the old stays too. The
        # player's child, so none outlives it: a tap still alive after its
        # player points into freed memory, and destroying it crashes.
        if self.tap is None or self.tap.format() != tap_fmt:
            self.tap = QAudioBufferOutput(tap_fmt, self.player)
            # Emitted on Qt's renderer thread: queued to the pump's own.
            if self.pump is not None:   # _wire() above made it
                self.tap.audioBufferReceived.connect(self.pump.on_buffer)
        self.player.setAudioBufferOutput(self.tap)
        self.player.setAudioOutput(None)

    def _wire(self):
        if self.wired:
            return
        self.wired = True
        pump = self.pump = _Pump()
        if USE_WORKER:
            _thread_, closer = _audio_thread()
            pump.moveToThread(_thread_)
            # Owned on its own thread: with only this route's Python object
            # holding it, that object going away deleted it from the GUI
            # thread, while it could be in a slot on the audio thread. It
            # goes when the route does, deleted on its thread.
            pump.setParent(closer)
            self.destroyed.connect(pump.deleteLater)
        else:
            pump.setParent(self)
        self.configure.connect(pump.configure)
        self._bands.connect(pump.set_bands)
        self.rate.connect(pump.set_rate)
        self._level.connect(pump.set_level)
        self.paused.connect(pump.set_paused)
        self.drop_now.connect(pump.drop)
        self.end_now.connect(pump.end)
        pump.gaveUp.connect(self._on_gave_up)
        self._watch()
        if hasattr(self.player, "playbackRateChanged"):
            self.player.playbackRateChanged.connect(self._on_rate)
        self.out.volumeChanged.connect(self._apply_volume)
        self.out.mutedChanged.connect(self._apply_volume)

    def _watch(self):
        """Follow the player's state once tapped."""
        if self.watching:
            return
        self.watching = True
        self.player.playbackStateChanged.connect(self._on_state)
        self.player.mediaStatusChanged.connect(self._on_status)
        if hasattr(self.player, "positionChanged"):
            self.player.positionChanged.connect(self._on_position)

    @staticmethod
    def _sink_format(device, pair: int) -> QAudioFormat:
        """At the card's own rate, nothing for Windows to resample. For a pair
        as wide as the card; for the whole device (the EQ) stereo."""
        fmt = QAudioFormat()
        fmt.setSampleRate(device.preferredFormat().sampleRate() or 48000)
        fmt.setChannelCount(2 * channel_pairs(device) if pair else 2)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Float)
        return fmt

    @Slot(object, str)
    def _on_gave_up(self, refused: QAudioFormat | None, why: str):
        if refused is not self.asked_fmt:
            return   # queued before the output moved on: about the card before
        device = self.device
        log.warning("🔀 Tapped output unavailable\n"
                    "output: %s\n"
                    "reason: %s\n"
                    "playing on: the whole device, without the EQ",
                    device.description() if device is not None else "-", why)
        self.pair = 0
        self.eq_bands = None
        if not self.released:
            self._attach()
        if self.on_gave_up is not None:
            self.on_gave_up()

    # ── following the player ─────────────────────────────────────────────────

    def _volume(self) -> float:
        return 0.0 if self.out.isMuted() else self.out.volume()

    def _apply_volume(self, *_):
        if not self.tapped:
            return
        if self.ended:
            # The tail keeps the level it was played at: a pad's voice is
            # muted the moment its file ends. The next play sends it.
            return
        level = self._volume()
        if (level > self.sent_level and self.player.playbackState()
                == QMediaPlayer.PlaybackState.StoppedState):
            # Held until the next play: the stop's queue goes a moment later
            # (_after_stop), and a level raised before that played the old
            # title's tail loud.
            return
        self._send_level(level)

    def _send_level(self, level: float):
        self.sent_level = level
        self._level.emit(level)

    def _on_rate(self, rate):
        if self.tapped:
            self.rate.emit(float(rate) or 1.0)

    def _on_state(self, state):
        if not self.tapped:
            return
        if state == QMediaPlayer.PlaybackState.PausedState and self.ended:
            # A pad's voice is paused when its sound ends: the tail plays on,
            # with a piece that still came in after the end.
            self.end_now.emit()
        elif state == QMediaPlayer.PlaybackState.PausedState:
            self.paused_ms = self.player.position()
            self.paused.emit(True)
        elif state == QMediaPlayer.PlaybackState.PlayingState:
            if self.stopped and not self.ended:
                # Stopped and played again before _after_stop ran (the same
                # title, no reload): what the stop left queued goes now, or it
                # plays on at the level the play brings back. Inside play():
                # nothing of the replay is queued yet.
                self.drop_now.emit("replay after stop")
            self.stopped = False
            self.ended = False
            self._send_level(self._volume())   # one held while stopped
            self.paused.emit(False)
        elif 0 < self.player.duration() <= self.player.position():
            # Ran out: known here, before EndOfMedia. The owner's handler for
            # that may be connected before this route's, and pauses the
            # player, plays it again or loads the next title inside it.
            self._end()
        else:
            # Where the position does not tell, only after EndOfMedia has had
            # its turn can a stop be told apart from the title running out.
            self.stopped = True
            QTimer.singleShot(0, self._after_stop)

    def _on_position(self, ms):
        if not self.tapped or self.ended or (self.player.playbackState()
                               != QMediaPlayer.PlaybackState.PausedState):
            return
        if abs(ms - self.paused_ms) > JUMP_US // 1000:
            # A seek while paused: Qt sends the new place's pieces only once
            # it plays again, and the jump they show comes after the card has
            # resumed, so a bit of the old place would be heard first.
            self.paused_ms = ms
            self.drop_now.emit("seek while paused")

    def _after_stop(self):
        self.stopped = False
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            return   # its status may still be the last title's EndOfMedia
        # Ordered with the next title's pieces: a drop sent here goes out
        # while the player is still stopped, before anything new is decoded,
        # and a play that came first leaves the player playing (no drop).
        if self.ended or (self.player.mediaStatus()
                           == QMediaPlayer.MediaStatus.EndOfMedia):
            self._end()
        elif (self.player.playbackState()
                == QMediaPlayer.PlaybackState.StoppedState):
            self.drop_now.emit("stop")

    def _on_status(self, status):
        if not self.tapped:
            return
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            if (self.player.playbackState()
                    != QMediaPlayer.PlaybackState.PlayingState):   # not yet replayed
                self._end()
        elif status == QMediaPlayer.MediaStatus.LoadingMedia and not self.ended:
            # A new title loads over one that was cut off (⏭, a fade's end):
            # what that one still queued goes now. _after_stop would come too
            # late when play() follows at once, and the old tail would play at
            # the level the new title brings back. Before play(): nothing of
            # the new title is queued yet. A title that ran out keeps its tail.
            self.stopped = False
            self.drop_now.emit("new title")

    def _end(self):
        self.ended = True
        self.end_now.emit()
