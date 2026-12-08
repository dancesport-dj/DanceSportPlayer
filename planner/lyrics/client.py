"""📝 The app's side of the transcriber process (planner.lyrics.worker):
start it, send it one track at a time, take the lyrics back, end it.

Blocking: run it from a worker thread. `close()` kills the process, so a
cancel or quit never waits for the track it is on.
"""
import contextlib
import json
import queue
import subprocess
import threading
from pathlib import Path

from planner.config import INSTALL_DIR
from planner.lyrics import worker
from planner.lyrics.store import Lyrics

# How long the process may take to say it is ready: importing the engine and
# loading the model from a cold disk on a slow laptop. The model is never
# downloaded here (planner.lyrics.model_fetch does that first, in the app), so
# no download has to fit in. A hung load is killed instead of holding the
# worker thread for good.
READY_TIMEOUT_SECS = 300.0

# The wait for one track when the caller names none: far beyond a long track's
# transcription, short of forever.
TRACK_TIMEOUT_SECS = 900.0


class WorkerError(RuntimeError):
    """The process did not start, could not load the model, or died."""


class LyricsProcess:

    def __init__(self, command: list[str] | None = None, cwd: Path | None = None):
        self.command = command or worker.command()
        self.cwd = cwd or INSTALL_DIR
        self.popen: subprocess.Popen | None = None
        # The process's answer lines, read on a thread of their own so that a
        # wait for one can end; None once its output closed.
        self.lines: queue.Queue = queue.Queue()

    def start(self) -> None:
        self.popen = subprocess.Popen(
            self.command, cwd=str(self.cwd), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            # What goes wrong is answered over the protocol; the libraries'
            # own chatter is not read by anyone.
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", bufsize=1,
            **worker.popen_priority())
        threading.Thread(target=self._pump, args=(self.popen.stdout,),
                         name="lyrics-answers", daemon=True).start()
        reply = self._read(READY_TIMEOUT_SECS)
        if not reply.get("ready"):
            self.close()
            raise WorkerError(reply.get("error") or "the lyrics process did not start")

    def _pump(self, stdout) -> None:
        with contextlib.suppress(OSError, ValueError):   # closed under us by close()
            for line in stdout:
                self.lines.put(line)
        self.lines.put(None)

    def _read(self, timeout: float) -> dict:
        """The next answer. A process that gives none within `timeout` seconds
        is killed: a hung transcriber would otherwise hold the pass for good."""
        try:
            line = self.lines.get(timeout=timeout)
        except queue.Empty:
            self.close()
            raise WorkerError(
                f"the lyrics process gave no answer within {timeout:.0f} s") from None
        if not line:
            raise WorkerError("the lyrics process ended")
        try:
            return json.loads(line)
        except ValueError as exc:
            raise WorkerError(f"the lyrics process answered {line[:80]!r}") from exc

    def analyse(self, path: Path, timeout: float | None = None) -> Lyrics:
        stdin = self.popen.stdin if self.popen else None
        if stdin is None:
            raise WorkerError("the lyrics process is not running")
        try:
            stdin.write(json.dumps({"path": str(path)}) + "\n")
            stdin.flush()
        except OSError as exc:
            raise WorkerError("the lyrics process ended") from exc
        reply = self._read(timeout or TRACK_TIMEOUT_SECS)
        if "lyrics" not in reply:
            raise WorkerError(reply.get("error") or "no lyrics in the answer")
        return Lyrics(**reply["lyrics"])

    def close(self) -> None:
        if self.popen is None:
            return
        if self.popen.poll() is None:
            self.popen.kill()
        self.popen.wait()
        for stream in (self.popen.stdin, self.popen.stdout):
            if stream is None:
                continue
            with contextlib.suppress(OSError):
                stream.close()
