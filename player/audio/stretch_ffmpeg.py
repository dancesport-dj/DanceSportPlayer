"""⏩ Rubber Band for a tapped player, through ffmpeg's `rubberband` filter.

Rubber Band is GPL, so it is not linked into the app: it runs inside an
ffmpeg process. That is the ffmpeg.exe shipped next to the app on Windows,
the user's own (Homebrew, apt) on macOS and Linux; `available()` asks it
once whether it has the filter.

One process per stream:
- the title goes in over a local TCP socket (ffmpeg connects to us),
- the stretched title comes back on its stdout,
- the tempo is on its command line, so the title is right from its first
  frame. A spare process is kept waiting at the current tempo; a tempo
  change while nothing plays replaces the spare (on a thread of its own:
  starting ffmpeg takes ~150 ms).
- A change mid-title goes in on stdin as ffmpeg's interactive command
  "c" + "rubberband -1 tempo X" (the filter's tempo is runtime-changeable).
  ffmpeg only reads it once audio flows through the filter, and only once
  per -stats_period, hence the short one; it is sent once output has come
  back, which proves the filter is there.

Measured (scratchpad probes, ffmpeg 9.0.2): exact frame counts, the start
within ±4 ms, ~150 ms of the title held back (190 at most), a change
mid-title ~16 ms late, the tail drained in ~12 ms.

Same calls as player.audio.stretch.TimeStretch. Nothing waits for ffmpeg
except the drain at a title's end. A title that starts while no spare is
ready at its tempo, or whose process dies, goes through the stand-in
(Signalsmith from player.audio.stretch_engines) instead; a dead process
also sets `failed`, so the next streams get another engine.
"""
import contextlib
import logging
import socket
import subprocess
import sys
import threading
import time
from typing import IO, cast

import numpy as np

from player.audio.tcp_peer import parent_pid, peer_pid

log = logging.getLogger("dancesport.gui.audio")

# Held back at most, in seconds of the title (measured 0.19; margin on top).
LOOKAHEAD_S = 0.25
CONNECT_TIMEOUT_S = 5.0
# The tail drains in ~12 ms (measured); a hung ffmpeg must not hold the
# audio thread for long.
DRAIN_TIMEOUT_S = 0.5
# An ffmpeg that stops reading must not hold the audio thread, which feeds
# every tapped output: past this the stand-in takes over (one dropout, not
# silence for good). A healthy one holds a send back up to ~260 ms (measured,
# at its start and when fed faster than real time), more on a busy machine:
# at 0.5 s a loaded test run lost Rubber Band titles. A false alarm costs it
# for the evening; any hold past the 200 ms prebuffer is a dropout anyway.
SEND_TIMEOUT_S = 1.0
# An ffmpeg that takes the title but sends nothing back (its filter stuck)
# leaves the output silent: once this much wall time AND this much of the
# title have gone in without a frame back, the stand-in takes over. Both, so
# neither a burst at a title's start (a healthy ffmpeg is behind on the wall
# clock) nor a pause (no title goes in) is taken for it. A healthy one
# answers after ~150 ms of the title.
FIRST_OUTPUT_S = 1.0

def _ffmpeg() -> str | None:
    from shared.audio.audio_probes import find_ffmpeg
    return find_ffmpeg()


def _no_window() -> int:
    return subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


def available(name: str = "rubberband") -> bool:
    """Whether the ffmpeg this app uses has the filter (asked once)."""
    from shared.audio.audio_probes import ffmpeg_has_filter
    return ffmpeg_has_filter(name)


class _Process:
    """One running ffmpeg at tempo `rate`: a socket in, stdout out, stdin
    for tempo changes. Starting it takes ~150 ms: not on the audio thread."""

    def __init__(self, exe: str, name: str, sample_rate: int, channels: int, rate: float):
        self.rate = rate
        self.width = 4 * channels
        self.out = bytearray()
        self.lock = threading.Lock()
        self.closed = threading.Event()
        self.output_started = False
        self.conn: socket.socket | None = None
        self.connected = threading.Event()
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        server.settimeout(CONNECT_TIMEOUT_S)
        raw = ["-f", "f32le", "-ar", str(sample_rate), "-ac", str(channels)]
        # No "-fflags nobuffer": with it ffmpeg throws away the packets it reads
        # to probe the input, and ffmpeg 8.0 (Ubuntu's) probes one, so every
        # title lost its first 4096 frames. It gained no start time on 9.0.
        cmd = [exe, "-hide_banner", "-loglevel", "error", "-nostats", "-stats_period", "0.05",
               "-probesize", "32", "-analyzeduration", "0",
               *raw, "-i", "tcp://127.0.0.1:%d" % server.getsockname()[1],
               "-af", "%s=tempo=%.6f" % (name, rate), "-flush_packets", "1", *raw, "pipe:1"]
        try:
            self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, bufsize=0,
                                         creationflags=_no_window())
        except OSError:
            server.close()
            raise
        # Both are PIPE above.
        self.stdin = cast(IO[bytes], self.proc.stdin)
        self.stdout = cast(IO[bytes], self.proc.stdout)
        self.server = server
        self.name = name
        threading.Thread(target=self._accept, daemon=True).start()
        threading.Thread(target=self._read, daemon=True).start()

    def _accept(self):
        try:
            conn = self._accept_ours()
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            conn.settimeout(SEND_TIMEOUT_S)   # a timeout is an OSError: see process()
            self.conn = conn
        except OSError:
            self.conn = None
        finally:
            self.server.close()
            self.connected.set()

    def _accept_ours(self) -> socket.socket:
        """The connection of the ffmpeg we started: any program on the machine
        can reach the port, and one that came first would get the title while
        ffmpeg found nobody listening. Its child counts too (an ffmpeg behind a
        shim). Where the far end can't be told (not
        Windows), the first one is taken, as before."""
        while True:
            conn, _ = self.server.accept()
            pid = peer_pid(conn)
            if pid is None or self.proc.pid in (pid, parent_pid(pid)):
                return conn
            log.warning("⏩ A program other than ffmpeg connected to the stretch\n"
                        "process id: %s", pid)
            conn.close()

    def _read(self):
        while True:
            chunk = self.stdout.read(16384)
            if not chunk:
                break
            with self.lock:
                self.out += chunk
            self.output_started = True
        self.closed.set()

    def ready(self, timeout: float = 0) -> bool:
        """Connected and running (waits up to `timeout` seconds)."""
        self.connected.wait(timeout)
        return self.conn is not None and self.alive()

    def alive(self) -> bool:
        return self.proc.poll() is None

    def lost(self) -> bool:
        """It will never be ready: gone, or it did not connect in time."""
        return not self.alive() or (self.connected.is_set() and self.conn is None)

    def send(self, frames: np.ndarray) -> None:
        if self.conn is None:   # sent only once ready(): ffmpeg never connected
            raise OSError("ffmpeg is not connected")
        self.conn.sendall(frames.tobytes())

    def tempo(self, rate: float) -> None:
        self.stdin.write(b"c")
        self.stdin.write(b"%s -1 tempo %.6f\n" % (self.name.encode(), rate))
        self.stdin.flush()

    def take(self) -> bytes:
        with self.lock:
            n = len(self.out) // self.width * self.width
            data = bytes(self.out[:n])
            del self.out[:n]
        return data

    def finish(self) -> bytes:
        """No more title: let ffmpeg drain, and what is left."""
        if self.conn is not None:
            with contextlib.suppress(OSError):
                self.conn.shutdown(socket.SHUT_WR)
        self.closed.wait(DRAIN_TIMEOUT_S)
        rest = self.take()
        self.kill()
        return rest

    def kill(self) -> None:
        """Ends the process at once. Waiting for it to go happens aside: the
        caller is the audio-tap thread every tapped route shares, and a second
        spent waiting there is a dropout on the others."""
        if self.conn is not None:
            with contextlib.suppress(OSError):
                self.conn.close()
        with contextlib.suppress(OSError):
            self.stdin.close()
        if self.proc.poll() is None:
            with contextlib.suppress(OSError):
                self.proc.kill()
        threading.Thread(target=self._reap, name="ffmpeg-stretch-reap", daemon=True).start()

    def _reap(self) -> None:
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            self.proc.wait(1)
        with contextlib.suppress(OSError):
            self.stdout.close()


class FfmpegStretch:
    """One stream's tempo through an ffmpeg filter (rubberband): `process`
    each piece in order, `reset` when the stream jumps, `set_rate` any time.
    `standin` builds the stretch for a title ffmpeg cannot take (default:
    numpy's)."""

    # The engine that built it, as player.audio.stretch_engines.make names it.
    engine: str = "rubberband"

    def __init__(self, sample_rate: int = 48000, channels: int = 2, name: str = "rubberband",
                 standin=None):
        exe = _ffmpeg()
        if not exe or not available(name):
            raise RuntimeError("ffmpeg with the %s filter is not available" % name)
        self.exe, self.name = exe, name
        self.sample_rate, self.channels = sample_rate, channels
        self.make_standin = standin or self._numpy_standin
        self._rate = 1.0
        self.sent_rate = 1.0
        self.started = False
        self.failed = False
        self.closed = False
        self.proc: _Process | None = None
        # The running title's frames sent, and when the first went: see _silent.
        self.fed = 0
        self.first_sent: float | None = None
        self.standin = None
        # The spare and its spawning are shared with the spawn thread.
        self.lock = threading.Lock()
        self.spare: _Process | None = None
        self.spawning = False
        self._want_spare()

    def __del__(self):
        self.close()

    def close(self) -> None:
        """Every process gone; a spawn still under way is killed when done."""
        self.closed = True
        lock = getattr(self, "lock", None)
        if lock is None:   # __init__ stopped before anything was started
            return
        with lock:
            spare, self.spare = self.spare, None
        for proc in (self.proc, spare):
            if proc is not None:
                proc.kill()

    def _numpy_standin(self):
        from player.audio.stretch import TimeStretch
        return TimeStretch(self.sample_rate, self.channels)

    # ── the spare ────────────────────────────────────────────────────────────

    def _want_spare(self) -> None:
        """A spare at the current tempo, started unless one is (one spawn at a
        time: a fader drag spawns once more at its end, not on every step)."""
        with self.lock:
            if self.closed or self.failed or self.spawning:
                return
            if (self.spare is not None and self.spare.rate == self._rate
                    and not self.spare.lost()):
                return
            self.spawning = True
        threading.Thread(target=self._spawn, args=(self._rate,), daemon=True,
                         name="ffmpeg-stretch-spawn").start()

    def _spawn(self, rate: float) -> None:
        try:
            proc = _Process(self.exe, self.name, self.sample_rate, self.channels, rate)
        except OSError as exc:
            proc = None
            self._fail("could not start ffmpeg: %s" % exc)
        with self.lock:
            self.spawning = False
            old, self.spare = self.spare, proc
            if self.closed:
                self.spare, old = None, proc
        if old is not None:
            old.kill()
        if proc is not None and not self.closed and rate != self._rate:
            self._want_spare()

    def ready(self, timeout: float = 0) -> bool:
        """Whether the next title gets ffmpeg: a spare at the current tempo,
        connected (waits up to `timeout` seconds for it)."""
        deadline = time.monotonic() + timeout
        while True:
            with self.lock:
                spare = self.spare
            if spare is not None and spare.rate == self._rate:
                return spare.ready(max(0.0, deadline - time.monotonic()))
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.02)

    # ── the stream ───────────────────────────────────────────────────────────

    def _fail(self, why: str) -> None:
        if not self.failed:
            log.warning("⏩ %s stretch stopped, Signalsmith takes over\n"
                        "reason: %s", self.name, why)
        self.failed = True

    @property
    def rate(self) -> float:
        return self._rate

    def set_rate(self, rate: float) -> None:
        """The tempo: 1.04 plays 4 % faster. A running title gets it on its
        next piece; the spare is replaced to start the next title right."""
        self._rate = float(rate) if rate and rate > 0 else 1.0
        if self.standin is not None:
            self.standin.set_rate(self._rate)
        self._want_spare()

    @property
    def lookahead(self) -> int:
        """Title frames it holds back at most before they are heard."""
        return int(LOOKAHEAD_S * self.sample_rate)

    @property
    def holding(self) -> bool:
        return self.started or (self.standin is not None and self.standin.holding)

    def reset(self) -> None:
        """Start afresh: the running process is dropped, the spare takes over."""
        if self.proc is not None:
            self.proc.kill()
            self.proc = None
        self.standin = None
        self.started = False
        self._want_spare()

    def process(self, frames: np.ndarray) -> np.ndarray:
        frames = np.ascontiguousarray(frames, dtype=np.float32)
        if self.standin is not None:
            return self.standin.process(frames)
        proc = self.proc
        if proc is None:
            with self.lock:
                proc = self.spare
                if (proc is None or proc.rate != self._rate or not proc.ready()
                        or self.failed):
                    proc = None
                else:
                    self.spare = None
            if proc is None:
                if not self.failed:
                    log.info("⏩ %s not ready at tempo %.3f, Signalsmith takes this title",
                             self.name, self._rate)
                return self._stand_in(frames)
            self.proc, self.sent_rate = proc, proc.rate
            self.fed, self.first_sent = 0, None
            self._want_spare()
        try:
            if self.sent_rate != self._rate and proc.output_started:
                proc.tempo(self._rate)
                self.sent_rate = self._rate
            if len(frames):
                proc.send(frames)
                self.started = True
        except OSError as exc:
            return self._hand_over(proc, frames, str(exc))
        if not proc.alive():
            return self._hand_over(proc, frames, "ffmpeg exited")
        if not proc.output_started and self._silent(len(frames)):
            return self._hand_over(proc, frames, "no output from ffmpeg")
        return self._frames(proc.take())

    def _silent(self, sent: int) -> bool:
        """Past the first-output deadline without a frame back."""
        now = time.monotonic()
        if self.first_sent is None:
            self.first_sent = now
        self.fed += sent
        return (self.fed >= FIRST_OUTPUT_S * self.sample_rate
                and now - self.first_sent >= FIRST_OUTPUT_S)

    def _stand_in(self, frames: np.ndarray) -> np.ndarray:
        self.standin = self.make_standin()
        self.standin.set_rate(self._rate)
        return self.standin.process(frames)

    def _hand_over(self, proc: _Process, frames: np.ndarray, why: str) -> np.ndarray:
        """The process died mid-title: the rest of it through the stand-in
        (what ffmpeg still held is lost, a short skip). Passing the title on
        unstretched would pile up `rate` × real time on the card."""
        self._fail(why)
        self.proc = None
        rest = self._frames(proc.take())
        proc.kill()
        self.started = False
        return np.vstack([rest, self._stand_in(frames)])

    def flush(self) -> np.ndarray:
        """The title ran out: what is still held, and a spare for the next."""
        if self.standin is not None:
            rest = self.standin.flush()
            self.standin = None
        else:
            proc, self.proc = self.proc, None
            rest = self._frames(proc.finish()) if proc is not None else self._frames(b"")
        self.started = False
        self._want_spare()
        return rest

    def _frames(self, data: bytes) -> np.ndarray:
        return np.frombuffer(data, dtype=np.float32).reshape(-1, self.channels).copy()
