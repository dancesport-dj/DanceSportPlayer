#!/usr/bin/env python3
"""⏩ Rubber Band through an ffmpeg pipe (player.audio.stretch_ffmpeg).

Run:  .venv/Scripts/python.exe -m unittest tests.player.audio.test_stretch_ffmpeg -v

Runs the real ffmpeg; skipped where the ffmpeg in use has no rubberband
filter. Output comes back asynchronously, so the checks look at a whole
stream after flush(), not at single pieces.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

import numpy as np

from player.audio import stretch_ffmpeg as sf
from shared.audio import audio_probes

RATE = 48000
PIECE = 1250
# Only ends a test whose ffmpeg never comes up or never answers.
HANG_GUARD_S = 60.0


def _patient(test, *names: str):
    """For the rest of `test`, the player's own deadlines `names` do not cut
    off a healthy ffmpeg that a full machine makes slow."""
    for name in names:
        patcher = mock.patch.object(sf, name, HANG_GUARD_S)
        patcher.start()
        test.addCleanup(patcher.stop)


def _wait_ready(test, stretch):
    test.assertTrue(stretch.ready(HANG_GUARD_S),
                    f"no ffmpeg connected at tempo {stretch.rate} (up to {HANG_GUARD_S:.0f} s)")


def _sine(seconds: float, freq: float = 440.0) -> np.ndarray:
    t = np.arange(int(RATE * seconds)) / RATE
    mono = (0.3 * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    return np.column_stack([mono, mono])


def _run(stretch, frames: np.ndarray) -> np.ndarray:
    out = [stretch.process(frames[i:i + PIECE]) for i in range(0, len(frames), PIECE)]
    return np.vstack(out + [stretch.flush()])


def _peak_hz(mono: np.ndarray) -> float:
    spectrum = np.abs(np.fft.rfft(mono * np.hanning(len(mono))))
    return float(np.fft.rfftfreq(len(mono), 1 / RATE)[np.argmax(spectrum)])


class _Standin:
    """Counts the titles the stand-in took; stretches like numpy's."""

    def __init__(self):
        self.made = 0

    def __call__(self):
        from player.audio.stretch import TimeStretch
        self.made += 1
        return TimeStretch(RATE)


@unittest.skipUnless(sf.available(), "no ffmpeg with the rubberband filter")
class FfmpegStretchTest(unittest.TestCase):

    def setUp(self):
        _patient(self, "CONNECT_TIMEOUT_S", "SEND_TIMEOUT_S", "FIRST_OUTPUT_S", "DRAIN_TIMEOUT_S")
        self.standin = _Standin()
        self.stretch = sf.FfmpegStretch(RATE, standin=self.standin)

    def tearDown(self):
        self.stretch.close()

    def _ready_at(self, rate: float):
        self.stretch.set_rate(rate)
        _wait_ready(self, self.stretch)

    # ===== Acceptance criteria =====

    def test_a_title_comes_out_at_its_tempo_with_its_pitch(self):
        """Rubber Band spreads a pure tone a little (445 Hz measured at 1.10
        offline too), hence the band around 440."""
        self._ready_at(1.05)
        title = _sine(4.0)
        out = _run(self.stretch, title)
        self.assertAlmostEqual(len(out), len(title) / 1.05, delta=RATE * 0.005)
        self.assertAlmostEqual(_peak_hz(out[RATE // 2:-RATE // 2, 0]), 440, delta=6)
        self.assertEqual(self.standin.made, 0)

    def test_nothing_is_put_in_front_of_the_title(self):
        title = np.zeros((3 * RATE, 2), dtype=np.float32)
        title[RATE:RATE + 200] = 0.9
        self._ready_at(1.05)
        out = _run(self.stretch, title)
        onset = int(np.argmax(np.abs(out[:, 0]) > 0.5))
        self.assertAlmostEqual(onset, RATE / 1.05, delta=RATE * 0.01)

    # ===== Core behavior =====

    def test_a_tempo_change_between_titles_starts_a_spare_at_it(self):
        self._ready_at(1.0)
        self.stretch.set_rate(0.95)
        _wait_ready(self, self.stretch)
        self.assertEqual(self.stretch.spare.rate, 0.95)

    def test_a_title_ffmpeg_is_not_ready_for_goes_through_the_standin(self):
        self._ready_at(1.0)
        title = _sine(2.0)
        with mock.patch.object(self.stretch, "_want_spare"):   # no spare at 1.05 yet
            self.stretch.set_rate(1.05)
            out = _run(self.stretch, title)
        self.assertEqual(self.standin.made, 1)
        self.assertAlmostEqual(len(out), len(title) / 1.05, delta=RATE * 0.01)
        self.assertFalse(self.stretch.failed)

    def test_a_tempo_change_mid_title_reaches_the_running_process(self):
        self._ready_at(1.0)
        title = _sine(4.0)
        half = len(title) // 2
        out = [self.stretch.process(title[i:min(i + PIECE, half)])
               for i in range(0, half, PIECE)]
        # The change goes out once ffmpeg has answered: wait for that here.
        deadline = time.monotonic() + HANG_GUARD_S
        while not self.stretch.proc.output_started and time.monotonic() < deadline:
            time.sleep(0.01)
        self.stretch.set_rate(1.25)
        out.append(self.stretch.process(title[half:half + PIECE]))
        # ffmpeg reads the command within a -stats_period (50 ms); played in
        # real time, the rest of the title comes in after that.
        time.sleep(0.2)
        out += [self.stretch.process(title[i:i + PIECE])
                for i in range(half + PIECE, len(title), PIECE)]
        out.append(self.stretch.flush())
        total = sum(len(o) for o in out)
        # Where the change lands depends on how far ffmpeg has got; it lands.
        self.assertLess(total, half + (len(title) - half) / 1.1)
        self.assertGreater(total, half / 1.25 + (len(title) - half) / 1.25)
        self.assertEqual(self.standin.made, 0)

    def test_the_next_title_gets_a_fresh_process(self):
        self._ready_at(1.0)
        _run(self.stretch, _sine(1.0))
        _wait_ready(self, self.stretch)
        out = _run(self.stretch, _sine(1.0))
        self.assertAlmostEqual(len(out), RATE, delta=RATE * 0.005)
        self.assertEqual(self.standin.made, 0)

    def test_a_dead_ffmpeg_hands_the_title_to_the_standin(self):
        """Unstretched, the title would pile up `rate` × real time on the card."""
        self._ready_at(1.05)
        self.stretch.process(_sine(0.1))
        self.stretch.proc.proc.kill()
        self.stretch.proc.proc.wait(5)
        piece = _sine(0.5)
        with self.assertLogs("dancesport.gui.audio", "WARNING"):
            out = np.vstack([self.stretch.process(piece) for _ in range(3)] + [self.stretch.flush()])
        self.assertTrue(self.stretch.failed)
        self.assertEqual(self.standin.made, 1)
        self.assertLess(len(out), 3 * len(piece))

    def _title_after_losing_the_spare(self):
        """One title without the spare, then one more when a new one is up."""
        _run(self.stretch, _sine(0.5))
        self.assertEqual(self.standin.made, 1)
        deadline = time.monotonic() + HANG_GUARD_S
        while not self.stretch.ready() and time.monotonic() < deadline:
            time.sleep(0.02)
        _run(self.stretch, _sine(0.5))
        self.assertEqual(self.standin.made, 1, "the next title went to the stand-in too")

    def test_a_dead_spare_is_replaced_for_the_title_after(self):
        """A killed one was kept: Rubber Band was off until the tempo changed."""
        self._ready_at(1.05)
        self.stretch.spare.proc.kill()
        self.stretch.spare.proc.wait(5)
        self._title_after_losing_the_spare()

    def test_a_spare_that_never_connected_is_replaced_too(self):
        self._ready_at(1.05)
        conn, self.stretch.spare.conn = self.stretch.spare.conn, None
        self.addCleanup(conn.close)
        self._title_after_losing_the_spare()

    # ===== Coverage and null checks =====

    def test_reset_drops_the_stream(self):
        self._ready_at(1.0)
        self.stretch.process(_sine(0.1))
        self.assertTrue(self.stretch.holding)
        self.stretch.reset()
        self.assertFalse(self.stretch.holding)

    def test_a_tempo_of_zero_counts_as_1(self):
        self.stretch.set_rate(0)
        self.assertEqual(self.stretch.rate, 1.0)


# Stands in for an ffmpeg that connects and then never reads its input again.
STALLED_FFMPEG = """
import socket, sys, time
url = sys.argv[sys.argv.index("-i") + 1]
host, port = url[len("tcp://"):].split(":")
conn = socket.socket()
conn.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
conn.connect((host, int(port)))
time.sleep(60)
"""


class StalledFfmpegTest(unittest.TestCase):
    """The tap thread sends the title to ffmpeg, and that thread feeds every
    tapped output: an ffmpeg that stops reading must not hold it."""

    def setUp(self):
        script = os.path.join(tempfile.mkdtemp(), "stalled_ffmpeg.py")
        with open(script, "w") as f:
            f.write(STALLED_FFMPEG)
        real_popen = subprocess.Popen

        def popen(cmd, **kw):
            return real_popen([sys.executable, script, *cmd[1:]], **kw)

        _patient(self, "CONNECT_TIMEOUT_S")
        for patch in (mock.patch.object(sf, "_ffmpeg", return_value="ffmpeg"),
                      mock.patch.object(sf, "available", return_value=True),
                      mock.patch.object(sf.subprocess, "Popen", popen)):
            patch.start()
            self.addCleanup(patch.stop)
        self.standin = _Standin()
        self.stretch = sf.FfmpegStretch(RATE, standin=self.standin)
        self.addCleanup(self.stretch.close)
        self.stretch.set_rate(1.05)
        _wait_ready(self, self.stretch)

    # ===== Acceptance criteria =====

    def test_an_ffmpeg_that_stops_reading_hands_the_title_to_the_standin(self):
        piece = _sine(0.1)
        done = threading.Event()
        slowest = [0.0]

        def feed():
            for _ in range(200):   # 15 MB: far past any socket buffer
                start = time.monotonic()
                self.stretch.process(piece)
                slowest[0] = max(slowest[0], time.monotonic() - start)
            done.set()

        with self.assertLogs("dancesport.gui.audio", "WARNING"):
            threading.Thread(target=feed, daemon=True).start()
            self.assertTrue(done.wait(10), "process() blocked on the stalled ffmpeg")
        self.assertLess(slowest[0], 2.0)
        self.assertTrue(self.stretch.failed)
        self.assertEqual(self.standin.made, 1)


# Stands in for an ffmpeg that connects and reads its input, but never says a word.
SILENT_FFMPEG = """
import socket, sys
url = sys.argv[sys.argv.index("-i") + 1]
host, port = url[len("tcp://"):].split(":")
conn = socket.socket()
conn.connect((host, int(port)))
while conn.recv(65536):
    pass
"""


class SilentFfmpegTest(unittest.TestCase):
    """An ffmpeg that takes the title and gives nothing back would leave the
    output silent for the rest of it: past a deadline the stand-in takes over."""

    def setUp(self):
        script = os.path.join(tempfile.mkdtemp(), "silent_ffmpeg.py")
        with open(script, "w") as f:
            f.write(SILENT_FFMPEG)
        real_popen = subprocess.Popen

        def popen(cmd, **kw):
            return real_popen([sys.executable, script, *cmd[1:]], **kw)

        _patient(self, "CONNECT_TIMEOUT_S", "SEND_TIMEOUT_S")
        for patch in (mock.patch.object(sf, "_ffmpeg", return_value="ffmpeg"),
                      mock.patch.object(sf, "available", return_value=True),
                      mock.patch.object(sf.subprocess, "Popen", popen),
                      mock.patch.object(sf, "FIRST_OUTPUT_S", 0.3)):
            patch.start()
            self.addCleanup(patch.stop)
        self.standin = _Standin()
        self.stretch = sf.FfmpegStretch(RATE, standin=self.standin)
        self.addCleanup(self.stretch.close)
        self.stretch.set_rate(1.05)
        _wait_ready(self, self.stretch)
        # From here on the player's clock goes only when the test moves it.
        self.now = 0.0
        clock = mock.patch.object(sf.time, "monotonic", lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)

    # ===== Acceptance criteria =====

    def test_an_ffmpeg_that_never_answers_hands_the_title_to_the_standin(self):
        piece = _sine(0.05)
        out = []
        with self.assertLogs("dancesport.gui.audio", "WARNING"):
            for _ in range(40):   # 2 s of the title, in about 1 s
                out.append(self.stretch.process(piece))
                self.now += 0.025
        self.assertTrue(self.stretch.failed)
        self.assertEqual(self.standin.made, 1)
        self.assertGreater(len(np.vstack(out)), 0, "the title goes on")

    # ===== Core behavior =====

    def test_a_burst_before_ffmpeg_answers_is_no_failure(self):
        """Fed faster than real time (a title's start), a healthy ffmpeg is
        behind on the wall clock: no title alone makes the deadline."""
        for _ in range(40):
            self.stretch.process(_sine(0.05))
        self.assertFalse(self.stretch.failed)
        self.assertEqual(self.standin.made, 0)

    def test_a_pause_before_ffmpeg_answers_is_no_failure(self):
        """No pieces while paused: the wall clock alone makes no deadline."""
        self.stretch.process(_sine(0.05))
        self.now += 0.4
        self.stretch.process(_sine(0.05))
        self.assertFalse(self.stretch.failed)
        self.assertEqual(self.standin.made, 0)


class AvailabilityTest(unittest.TestCase):

    # ===== Coverage and null checks =====

    def test_no_ffmpeg_means_not_available(self):
        with mock.patch.object(sf, "_ffmpeg", return_value=None), \
                mock.patch.object(audio_probes, "find_ffmpeg", return_value=None), \
                mock.patch.dict(audio_probes.filters, {}, clear=True):
            self.assertFalse(sf.available())
            with self.assertRaises(RuntimeError):
                sf.FfmpegStretch(RATE)


class _SlowToExit:
    """A killed process that is gone only once `exit` is set."""

    def __init__(self):
        self.killed = False
        self.exit = threading.Event()
        self.reaped = threading.Event()

    def poll(self):
        return None if not self.killed else -9

    def kill(self):
        self.killed = True

    def wait(self, timeout=None):
        self.exit.wait(5)     # no longer: a kill() that waits here must come back
        self.reaped.set()
        return -9


class KillTest(unittest.TestCase):
    """REVIEW 2026-12-07: kill() runs on the one audio-tap thread every tapped
    route shares, and waited up to a second for the process: a pad or a
    crossfade on another route dropped out meanwhile."""

    def test_kill_returns_at_once_and_the_process_is_reaped_aside(self):
        proc = object.__new__(sf._Process)
        proc.conn = None
        proc.stdin = mock.Mock()
        proc.stdout = mock.Mock()
        proc.proc = _SlowToExit()

        proc.kill()

        self.assertTrue(proc.proc.killed)
        self.assertFalse(proc.proc.reaped.is_set(), "kill() waited for the process")
        proc.proc.exit.set()
        self.assertTrue(proc.proc.reaped.wait(HANG_GUARD_S), "nobody reaped the process")
        deadline = time.monotonic() + HANG_GUARD_S
        while not proc.stdout.close.called and time.monotonic() < deadline:
            time.sleep(0.01)
        proc.stdout.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
