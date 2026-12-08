"""Ending a child process together with every process it started."""
import os
import subprocess
import sys

SIGTERM = 15
SIGKILL = 9


def kill_tree(proc: subprocess.Popen, posix_signal: int = SIGKILL) -> None:
    """The child and every process it started: a grandchild that inherited the
    output pipe keeps it open, and reading it would wait for that one too.
    Outside Windows the child must have been started with
    `start_new_session=True`, so its process group is its own; `posix_signal`
    is sent to that group. Windows has no such signal: taskkill /T /F ends the
    tree."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        os.killpg(proc.pid, posix_signal)
