"""📝 The stored transcripts derived again when the word lists or the rules
changed (planner.lyrics.text_checks.RULES_STAMP).

The flags are derived once, when a track is transcribed, and stored; without
this pass a list edit changed the marks in the lyrics dialog, which checks
live, but not the kid filter, the Kids column or the generators. Only the
stored text is read, so a transcript merged from another machine, with no
file here, is derived again too. 6258 transcripts take about 30 s.

They run in a process of their own (in_process), started by
gui.workers.LyricsRederiveWorker. On a thread of the app, those seconds of
pure-Python text rules held the lock the GUI thread needs, and a busy PC that
left the lowest-priority thread unscheduled with the lock held froze the
window; a process has a lock of its own. Started as `python -m
planner.lyrics.rederive <db>`, or in a frozen build as the app itself with
SWITCH (dancesport_gui.py branches off before Qt loads). Protocol: the app
closes the process's stdin to cancel; the process answers one line,
{"count": n} or {"error": "..."}.
"""
import contextlib
import json
import logging
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from planner import config
from planner.lyrics import store
from planner.lyrics import text_checks as tc
from planner.system_info import (
    lower_thread_priority,
    normal_thread_priority,
    raise_process_priority,
)

log = logging.getLogger("dancesport.lyrics")

SWITCH = "--lyrics-rederive"

# How long a cancelled process may take to store what it derived and end
# before it is killed: the quit waits for it.
STOP_TIMEOUT_SECS = 10.0


class RederiveError(RuntimeError):
    """The process did not start, failed, or ended without an answer."""


def rederive_stale(cancelled: Callable[[], bool] = lambda: False) -> int:
    """Derive every stale transcript again and store it; how many were. A
    cancel stops between two transcripts and keeps the ones done."""
    fresh = {}
    titles = store.file_titles()
    for fp, text, derived in store.derivable():
        if cancelled():
            break
        new = tc.rederived(derived, text, titles.get(fp, ()))
        if new is not None:
            fresh[fp] = new
    if fresh:
        store.put_derived(fresh)
        log.info("📝 Lyrics: derived again under changed word lists\n"
                 "transcripts: %s", len(fresh))
    return len(fresh)


def command(db_file: Path, frozen: bool | None = None,
            executable: str | None = None) -> list[str]:
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    executable = executable or sys.executable
    if frozen:
        return [executable, SWITCH, str(db_file)]
    return [executable, "-m", "planner.lyrics.rederive", str(db_file)]


def in_process(db_file: Path, cancelled: Callable[[], bool] = lambda: False,
               cwd: Path | None = None) -> int:
    """rederive_stale on `db_file`, in a process of its own; how many
    transcripts were derived again. Blocking: call it from a worker thread.
    A cancel ends the process between two transcripts."""
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        proc = subprocess.Popen(
            command(db_file), cwd=str(cwd or config.INSTALL_DIR), stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            encoding="utf-8", creationflags=flags)
    except OSError as exc:
        raise RederiveError(f"the process did not start: {exc}") from exc
    _wait(proc, cancelled)
    answer = _answer(proc.stdout.read() if proc.stdout else "")
    if "count" not in answer:
        raise RederiveError(answer.get("error") or "the process ended without an answer")
    return answer["count"]


def _wait(proc: subprocess.Popen, cancelled: Callable[[], bool]) -> None:
    while proc.poll() is None:
        if cancelled():
            if proc.stdin:
                proc.stdin.close()
            try:
                proc.wait(STOP_TIMEOUT_SECS)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            return
        with contextlib.suppress(subprocess.TimeoutExpired):
            proc.wait(0.1)


def _answer(output: str) -> dict:
    lines = output.strip().splitlines()
    try:
        return json.loads(lines[-1]) if lines else {}
    except ValueError:
        return {}


def main(argv: list[str]) -> int:
    """The process: derive on the database named in `argv`, stop when stdin
    closes, answer one line. Its own lowest priority keeps it below the music;
    the GUI no longer waits on it, as it shares no lock with it."""
    config.AUDIO_DB_FILE = Path(argv[0])
    lower_thread_priority()
    # The pipes by their numbers: a windowed build may have no sys.stdin at all.
    stdin = open(0, encoding="utf-8", closefd=False)  # noqa: SIM115
    stdout = open(1, "w", encoding="utf-8", closefd=False)  # noqa: SIM115
    stop = threading.Event()
    threading.Thread(target=_wait_for_cancel, args=(stdin, stop),
                     name="rederive-stop", daemon=True).start()
    try:
        answer = {"count": rederive_stale(_stopped_at_normal_priority(stop))}
    except Exception as exc:  # noqa: BLE001 - reported to the app, which logs it
        answer = {"error": f"{type(exc).__name__}: {exc}"}
    stdout.write(json.dumps(answer) + "\n")
    stdout.flush()
    return 0 if "count" in answer else 1


def _wait_for_cancel(stdin: TextIO, stop: threading.Event) -> None:
    """Until the app closes stdin, then the process above the other programs:
    the quit waits for it, and with every core busy its start and its
    database reads alone took past STOP_TIMEOUT_SECS, so it was killed."""
    stdin.read()
    stop.set()
    raise_process_priority()


def _stopped_at_normal_priority(stop: threading.Event) -> Callable[[], bool]:
    """The cancel check of the pass. Once it sees the cancel, the thread is
    raised back to normal: at lowest priority on a busy PC, storing what was
    derived took past STOP_TIMEOUT_SECS, and the kill lost the whole pass."""
    raised = False

    def stopped() -> bool:
        nonlocal raised
        if stop.is_set() and not raised:
            normal_thread_priority()
            raised = True
        return stop.is_set()
    return stopped


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
