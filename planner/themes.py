"""Theme-mode definitions for the planner.

Extracted from dancesport_planner.py (logical split): the built-in THEMES table
and the loaders that merge user overrides from themes.json.
"""
import logging

from planner.store import USER_THEMES

log = logging.getLogger("dancesport.themes")


# Built-in themes. A track matches a theme when it satisfies ALL present keys:
#   dances      – allowed dance codes (omit → any competition dance)
#   year_range  – inclusive (lo, hi); tracks without a known year are excluded
#   mood        – 'slow' | 'fast' (uses SLOW_DANCES / FAST_DANCES)
#   min_pop     – minimum popularity (proven-ness)
# A track can also be force-included via themes.json → "track_themes".
THEMES: dict[str, dict] = {
    'Hochzeit': {'label': 'Hochzeit (Wedding)', 'dances': ['LW', 'WW', 'SF', 'RB', 'CC'],
                 'mood': 'slow', 'min_pop': 1},
    'Party': {'label': 'Party', 'dances': ['CC', 'SA', 'JI', 'QS', 'TG']},
    'Galaball': {'label': 'Galaball / Ballnacht', 'min_pop': 1},
    '80er': {'label': '80er', 'year_range': (1980, 1989)},
    '90er': {'label': '90er', 'year_range': (1990, 1999)},
    '2000er': {'label': '2000er', 'year_range': (2000, 2009)},
    '2010er': {'label': '2010er', 'year_range': (2010, 2019)},
}


def load_user_themes() -> tuple[dict[str, dict], dict[str, list[str]]]:
    """Load custom theme specs and per-track theme overrides from themes.json.

    Expected JSON shape (all keys optional):
      {
        "custom_themes": { "Schlager": {"min_pop": 1, "mood": "slow"} },
        "track_themes": { "songfilename stem": ["Hochzeit", "90er"] }
      }
    Returns (custom_themes, track_themes) with track stems lower-cased.

    The store answers for the file; this answers for its shape — it is meant
    to be hand-edited, so anything can be in there. A broken part or theme is
    left out on its own; the rest still counts.
    """
    data = USER_THEMES.read({})
    if not isinstance(data, dict):
        _warn_malformed("themes file", "not an object")
        return {}, {}
    return _custom_themes(data.get('custom_themes') or {}), \
        _track_themes(data.get('track_themes') or {})


def _custom_themes(raw) -> dict[str, dict]:
    if not isinstance(raw, dict):
        _warn_malformed("custom_themes", "not an object")
        return {}
    custom: dict[str, dict] = {}
    for name, spec in raw.items():
        problem = _spec_problem(spec)
        if problem:
            _warn_malformed(f"theme {name!r}", problem)
        else:
            custom[name] = spec
    return custom


def _spec_problem(spec) -> str:
    """Why a theme spec would break the theme combo or Generate, or ""."""
    if not isinstance(spec, dict):
        return "not an object"
    if not isinstance(spec.get('label', ''), str):
        return "label is not text"
    years = spec.get('year_range')
    if years is not None and not (
            isinstance(years, (list, tuple)) and len(years) == 2
            and all(_is_number(y) for y in years)):
        return "year_range is not two years"
    dances = spec.get('dances')
    if dances is not None and not (
            isinstance(dances, list) and all(isinstance(d, str) for d in dances)):
        return "dances is not a list of dance codes"
    if not _is_number(spec.get('min_pop', 0)):
        return "min_pop is not a number"
    return ""


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _track_themes(raw) -> dict[str, list[str]]:
    if not isinstance(raw, dict):
        _warn_malformed("track_themes", "not an object")
        return {}
    track: dict[str, list[str]] = {}
    for stem, names in raw.items():
        if isinstance(names, str):
            names = [names]     # list("abc") would split it into letters
        if isinstance(names, list):
            track[stem.lower()] = [n for n in names if isinstance(n, str)]
    return track


def _warn_malformed(part: str, problem: str) -> None:
    log.warning("⚠️ Malformed themes file\n"
                "part: %s\n"
                "error: %s\n"
                "instead: left out", part, problem)


def all_themes() -> dict[str, dict]:
    """Built-in themes merged with user-defined custom themes (themes.json wins)."""
    custom, _ = load_user_themes()
    merged = dict(THEMES)
    merged.update(custom)
    return merged
