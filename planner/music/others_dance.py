"""Which social ('Others') dance a track is, by its path alone.

Used by the scan, the database schema migration, the library and the
generators, so it lives here and not in the warm-up generator it came from.
"""
import functools
from pathlib import Path

from planner.models import OTHERS_DANCES, MusicEntry, fold_text
from planner.music.path_text import path_parts, path_stem


# Per path: a social round asks for every title of the library on every pick,
# and the accent fold of the stem and each folder is the slow part (review P6).
@functools.lru_cache(maxsize=1 << 17)
def others_dance_from_path(path: Path) -> str | None:
    """Classify a social track into one of OTHERS_DANCES by its path alone.

    The filename is checked first so a track inside a mixed-compilation folder
    is classified by its own name; only then do we fall back to the dedicated
    folder name. Both sides are accent-folded, so 'Forró' in any Unicode
    normalization matches the plain 'forro' key. Returns the dance code, or
    None when nothing matches.
    """
    stem = fold_text(path_stem(path))
    for code, spec in OTHERS_DANCES.items():
        if any(len(k) >= 4 and k in stem for k in spec['keys']):
            return code
    segs = [fold_text(p) for p in path_parts(path)[:-1]]   # folders only
    for code, spec in OTHERS_DANCES.items():
        for k in spec['keys']:
            if any(s == k for s in segs):
                return code
            if len(k) >= 4 and any(k in s for s in segs):
                return code
    return None


def others_dance_of(entry: MusicEntry) -> str | None:
    """Classify an 'Others' (social) track into one of OTHERS_DANCES."""
    return others_dance_from_path(entry.path)
