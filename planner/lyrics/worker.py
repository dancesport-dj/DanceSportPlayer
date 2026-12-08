"""📝 The transcriber's own process.

The app raises itself to ABOVE_NORMAL for glitch-free playback
(planner.system_info.raise_process_priority), and CTranslate2's native
threads would run at that priority inside it. So the model runs here, in a
process at normal priority, loaded once and fed one track at a time over
JSON lines. Normal, not below (Marcel: the pass is a blocking dialog, so
nothing else waits for the CPU, and below normal it only got slower):

  out  {"ready": true}             model loaded   | {"error": "..."} it did not
  in   {"path": "..."}             one track
  out  {"path": "...", "lyrics": {text, derived, model, status}} | {"error": "..."}

Started as `python -m planner.lyrics.worker`, or in a frozen build as the
app itself with SWITCH (dancesport_gui.py branches off before Qt loads).
Nothing here touches the database: the app stores what comes back.
"""
import json
import os
import subprocess
import sys
from dataclasses import asdict

from planner.lyrics import analysis, transcriber

SWITCH = "--lyrics-worker"


NORMAL_PRIORITY_CLASS = 0x20


def available() -> bool:
    return transcriber.available()


def command(frozen: bool | None = None, executable: str | None = None) -> list[str]:
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    executable = executable or sys.executable
    return [executable, SWITCH] if frozen else [executable, "-m", "planner.lyrics.worker"]


def popen_priority() -> dict:
    """The Popen arguments that start the process at normal priority. On
    Windows it is said outright: the app runs above normal. Elsewhere the
    app never raised itself, so the process has its normal priority."""
    if sys.platform == "win32":
        return {"creationflags": NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW}
    return {}


def _send(out, message: dict) -> None:
    out.write(json.dumps(message, ensure_ascii=False) + "\n")
    out.flush()


def serve(stdin, stdout, load) -> None:
    """Answer requests from `stdin` until it closes. `load` makes the
    transcriber; whatever the libraries print goes to stderr, so it cannot
    break a protocol line."""
    real_stdout, sys.stdout = sys.stdout, sys.stderr or open(os.devnull, "w")  # noqa: SIM115
    try:
        try:
            engine = load()
        except Exception as exc:  # noqa: BLE001 - reported to the app, which shows it
            _send(stdout, {"error": f"{type(exc).__name__}: {exc}"})
            return
        _send(stdout, {"ready": True})
        for line in stdin:
            if not line.strip():
                continue
            try:
                path = json.loads(line)["path"]
            except (ValueError, KeyError, TypeError) as exc:
                _send(stdout, {"error": f"bad request: {exc}"})
                continue
            _send(stdout, {"path": path, "lyrics": asdict(analysis.analyse(path, engine))})
    finally:
        sys.stdout = real_stdout


def main(load=None) -> int:
    # The pipes by their numbers: a windowed build may have no sys.stdin at all.
    stdin = open(0, encoding="utf-8", closefd=False)  # noqa: SIM115
    stdout = open(1, "w", encoding="utf-8", closefd=False)  # noqa: SIM115
    serve(stdin, stdout, load or transcriber.load)
    return 0


if __name__ == "__main__":
    sys.exit(main())
