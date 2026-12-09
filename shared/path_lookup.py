"""Finding a helper program (ffmpeg, fpcalc, cloudflared) without the trap of
Windows' PATH lookup, which tries the current folder first: a planted exe in a
music folder would otherwise run on every call."""
import os
import shutil
from collections.abc import Iterable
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


def find_tool(name: str, bundled: Iterable[Path], prefixes: Iterable[Path]) -> str | None:
    """The first of `bundled` that exists, else `name` on PATH (see
    which_outside_cwd), else the first of `prefixes` that exists, else None."""
    for cand in bundled:
        if cand.is_file():
            return str(cand)
    exe = which_outside_cwd(name)
    if exe:
        return exe
    for cand in prefixes:
        if cand.is_file():
            return str(cand)
    return None
