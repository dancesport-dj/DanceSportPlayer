"""Finding a helper program (ffmpeg, fpcalc, cloudflared) without the trap of
Windows' PATH lookup, which tries the current folder first: a planted exe in a
music folder would otherwise run on every call."""
from collections.abc import Iterable
from pathlib import Path

from planner.path_lookup import which_outside_cwd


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
