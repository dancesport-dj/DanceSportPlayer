"""Finding a program on PATH without the trap of Windows' PATH lookup, which
tries the current folder first: a planted exe in a music folder would
otherwise run on every call. No Qt, so the planner (the claude CLI) and
shared/ (ffmpeg, fpcalc, cloudflared) both use it."""
import os
import shutil
from pathlib import Path


def which_outside_cwd(name: str) -> str | None:
    """`name` on PATH, but never one in the current folder. Asked one PATH
    folder at a time, as a full path: Windows' lookup tries the current folder
    first even with `path=` given (unless NoDefaultCurrentDirectoryInExePath
    is set), and a hit there must not end the search. A full path is checked
    as it stands, PATHEXT included."""
    cwd = Path.cwd().resolve()
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        found = shutil.which(os.path.join(folder, name)) if folder else None
        if found and Path(found).resolve().parent != cwd:
            return found
    return None
