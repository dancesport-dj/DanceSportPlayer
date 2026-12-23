"""What the model is shown of the library: the candidate pool, the numbered
catalog rows, the per-dance summary and the played-together appendix; and the
search round, whose queries pick the rows the model gets to see.

Split off planner.generate.llm. The numbering is the position in the full pool,
in every turn (see that module's docstring).
"""
import calendar
import contextlib
import logging
import random
import re
import time
from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from planner.generate.llm_backend import raise_if_cancelled
from planner.generate.scoring import class_focused, effective_popularity
from planner.generate.training import class_warmup_pool
from planner.generate.warmup import warmup_code
from planner.models import is_non_turnier
from planner.music.parsing import CODE_ALIAS
from planner.music.song_titles import norm_title
from planner.music.sound import code_text
from planner.playlist.planned import path_key

if TYPE_CHECKING:
    from planner.models import MusicEntry

log = logging.getLogger("dancesport.llm")


# Safety bound on the pool itself. The real library is ~3600 tracks, of which a
# competition pool is a fraction, so this never bites — it only stops a
# pathological library from building an endless summary.
MAX_CANDIDATES = 6000


# What a search round may cost. `QUERY_LIMIT` rows unless the model says
# otherwise, `QUERY_MAX` however loudly it asks, `ROWS_MAX` over all its
# queries together — roughly 8k tokens, which every backend takes comfortably.
# `QUERIES_MAX` queries at most: the answer must not decide how much work runs.
QUERY_LIMIT = 60


QUERY_MAX = 200


ROWS_MAX = 600


QUERIES_MAX = 60


# How much of the played-together appendix is worth its room: at most this many
# rows get a line, each naming at most `PAIRS_PER_ROW` partners, and a pair has
# to share at least `PAIRS_MIN_SHARED` past playlists to count at all. One
# shared list is a coincidence — two is a habit.
PAIR_ROWS = 150


PAIRS_PER_ROW = 4


PAIRS_MIN_SHARED = 2


# From how many plays a track counts as "proven" in the summary (the same
# threshold the round strategies use to separate proven from fresh).
PROVEN_PLAYS = 3


MARKERS_SHOWN = 25


# ── The pool the model picks from ────────────────────────────────
def competition_candidates(entries: Sequence[MusicEntry], style: str, dance_class: str,
                           dances: list[str], *,
                           cap: int = MAX_CANDIDATES) -> list[MusicEntry]:
    """Every TSO-conform candidate per dance for a competition, most-played
    first. Nothing is sampled away: the model no longer reads this list, it
    queries it, so the pool may as well be complete."""
    per_dance = max(10, cap // max(1, len(dances)))
    out: list = []
    for dance in dances:
        pool = class_warmup_pool(entries, style, dance, dance_class)
        pool.sort(key=lambda e: -effective_popularity(e, dance_class))
        out.extend(pool[:per_dance])
    return out


def flat_candidates(entries: Sequence[MusicEntry], *,
                    cap: int = MAX_CANDIDATES) -> list[MusicEntry]:
    """Candidates for a free-form list: everything danceable, junk categories
    (seasonal / duplicates / wrong tempo) left out."""
    by_dance: dict[str, list] = {}
    for e in entries:
        if getattr(e, "is_xmas", False) or is_non_turnier(e):
            continue
        code = warmup_code(e)
        if code:
            by_dance.setdefault(code, []).append(e)
    if not by_dance:
        return []
    per_dance = max(10, cap // len(by_dance))
    out: list = []
    for pool in by_dance.values():
        pool.sort(key=lambda e: -effective_popularity(e, None))
        out.extend(pool[:per_dance])
    return out


# ── One track, as the model sees it ──────────────────────────────
# The columns the library pane shows, minus what cannot help a choice. "tags"
# is what the ID3 comment carried: the start classes the track is cleared for,
# 'instr' when the comment (or the filename) marks it instrumental, and then the
# free markers the user typed (vocal_f, classic, eintanzen, …) — about three in
# four library files have one and they say things no other column does.
ROW_HEADER = ("   n | dance | bpm | snd | pop | fin | sem | used | tags | year | "
               "artist – title")


# What 'fin' and 'sem' mean. Sent with every table — unlike 'snd' they cost no
# analysis, and without it the model reads the columns as a second play count.
ROUND_LEGEND = (
    "fin / sem = of those past events, how many danced this track in their "
    "FINAL round and how many in their SEMIFINAL. Both are a different thing "
    "from 'pop': a title can lead the library on play count and still be heat "
    "music — played in every preliminary, never in an Endrunde. Those two "
    "rounds are the ones a DJ picks by hand, one track per dance, so a track "
    "that has been in them has been chosen for exactly that moment. Build the "
    "final from the 'fin' tracks and the semifinal from the 'sem' ones — "
    "keeping them apart, so the final is not handed what the semifinal just "
    "used — and leave the rest to the preliminaries."
)


# What the 'snd' digits mean. Only sent when the pool actually has analysed
# tracks in it — an unanalysed library would just be a column of dashes.
ROW_LEGEND = (
    ROUND_LEGEND + "\n"
    "snd = how this track sits among others of its own dance, measured from "
    "the audio:\n"
    "  first digit  energy (1 quiet … 5 loud)\n"
    "  second digit brightness (1 dark … 5 bright)\n"
    "  third digit  drive, how hard the beat pushes (1 soft … 5 hard)\n"
    "  '---' means that track has not been analysed."
)


def _used_set(used_paths) -> set:
    """The planned-paths index, case-folded — `deck_dedup_index` lower-cases
    what it collects and a MusicEntry keeps the path as it was written."""
    return {path_key(p) for p in used_paths}


def _is_used(entry, used: set) -> bool:
    return path_key(entry.path) in used


def _pop_of(entry, dance_class) -> int:
    """The play count as the app ranks by it — weighted for the start class."""
    return int(round(effective_popularity(entry, dance_class)))


def _fin_of(entry) -> int:
    """How many of those past events danced this track in their FINAL round."""
    return int(getattr(entry, "final_plays", 0) or 0)


def _sem_of(entry) -> int:
    """…and how many in their SEMIFINAL."""
    return int(getattr(entry, "semi_plays", 0) or 0)


MARKER_MAX = 40     # characters of one free comment marker in the prompt


MARKERS_MAX = 8     # markers of one track in the prompt


def _prompt_marker(marker) -> str:
    """A free comment marker as the prompt shows it. It comes from the music
    file's own comment: a short single-line word, so it cannot grow the prompt
    or start a row of its own."""
    return " ".join(str(marker).replace("|", "/").split())[:MARKER_MAX]


def entry_tags(entry) -> str:
    """The whole COMM comment in one cell: 'B,A,S+instr;vocal_f;classic'.

    The class codes come first, '+instr' rides on them, and the free markers
    follow after semicolons in the order they were typed. '*' means the comment
    carried no class codes; a bare '*' means it said nothing at all."""
    parts = list(getattr(entry, "classes_ok", None) or [])
    out = ",".join(parts) if parts else "*"
    if getattr(entry, "is_instrumental", False):
        out += "+instr"
    for marker in (getattr(entry, "comment_tags", None) or [])[:MARKERS_MAX]:
        out += ";" + _prompt_marker(marker)
    return out


def pool_dance(entry) -> str:
    """The dance code a track is grouped under everywhere in this module."""
    return entry.dance or warmup_code(entry) or "??"


def _row(n: int, entry, dance_class, used_paths, sound=None) -> str:
    bpm = entry.bpm if entry.bpm is not None else "?"
    year = entry.year if entry.year else "?"
    used = "yes" if _is_used(entry, used_paths) else "no"
    artist = (getattr(entry, "tag_artist", None) or "").strip()
    name = f"{artist} – {entry.title}" if artist else entry.title
    name = " ".join(name.split())    # a newline would start a fake catalog row
    snd = code_text((sound or {}).get(str(entry.path)))
    return (f"{n:4d} | {pool_dance(entry)} | {bpm} | {snd} | "
            f"{_pop_of(entry, dance_class)} | {_fin_of(entry)} | "
            f"{_sem_of(entry)} | {used} | "
            f"{entry_tags(entry)} | {year} | {name[:70]}")


def catalog_rows(candidates, numbers, *, dance_class=None, used_paths=(),
                 sound=None) -> str:
    """The rows for `numbers` — 1-based positions in the FULL pool, which is the
    only handle the model ever gets on a track.

    `sound` is the {path: code} map from `planner.music.sound.sound_codes`; without it
    every row simply says '---' in the snd column."""
    used = _used_set(used_paths)
    lines = ([ROW_LEGEND, "", ROW_HEADER] if sound
             else [ROUND_LEGEND, "", ROW_HEADER])
    lines.extend(_row(n, candidates[n - 1], dance_class, used, sound)
                 for n in numbers)
    return "\n".join(lines)


def catalog_text(candidates, *, dance_class=None, used_paths=(), sound=None) -> str:
    """Every candidate, numbered by position — for a pool small enough that
    searching it would be silly."""
    return catalog_rows(candidates, range(1, len(candidates) + 1),
                        dance_class=dance_class, used_paths=used_paths,
                        sound=sound)


def played_together(numbers, candidates, playlists_of) -> str:
    """Which of the rows on the table have been played in the same events.

    The library knows, for every track, which of the ~2000 saved M3U playlists
    it turns up in — that is the same data 'Similar tracks → by playlist' ranks
    on. Two tracks that keep appearing in the same lists have worked together in
    a real room, which is knowledge no audio feature carries.

    Only pairs where BOTH rows were sent are listed, best overlap first, so the
    model can act on every number it reads. Empty string when nothing qualifies
    — the block is then left out of the prompt entirely.

    `playlists_of(entry) -> set[str]` is handed in (MusicLibrary.playlists_for)
    so this module stays free of the library.
    """
    if not playlists_of:
        return ""
    sets: dict[int, set] = {}
    for n in numbers:
        try:
            pls = playlists_of(candidates[n - 1])
        except Exception as exc:          # a broken index must not kill the run
            log.debug("🤝 no playlist history for row %d: %s", n, exc)
            continue
        if pls:
            sets[n] = pls

    rows = sorted(sets)
    partners: dict[int, list[tuple[float, int]]] = {}
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            shared = len(sets[a] & sets[b])
            if shared < PAIRS_MIN_SHARED:
                continue
            score = shared / len(sets[a] | sets[b])
            partners.setdefault(a, []).append((score, b))
            partners.setdefault(b, []).append((score, a))
    if not partners:
        return ""

    # The rows with the most history first: if the budget cuts the block off,
    # what survives is the part with something to say.
    ranked = sorted(partners, key=lambda n: (-len(partners[n]), n))[:PAIR_ROWS]
    lines = ["tracks you have played in the same events before — a row, then "
             "the rows it shares past playlists with, strongest first:"]
    for n in sorted(ranked):
        best = sorted(partners[n], key=lambda p: -p[0])[:PAIRS_PER_ROW]
        lines.append(f"  {n} with " + ", ".join(str(b) for _, b in best))
    return "\n".join(lines)


# ── Step 1: what is in there ──────────────────────────────────
def library_summary(candidates, *, dance_class=None, used_paths=(),
                    sound=None) -> str:
    """One line per dance: how much there is and what shape it is in. This is
    all the model sees of the library before it decides what to ask for."""
    used = _used_set(used_paths)
    order: list[str] = []
    stats: dict[str, dict] = {}
    for e in candidates:
        code = e.dance or warmup_code(e) or "??"
        if code not in stats:
            order.append(code)
            stats[code] = {"n": 0, "bpm": [], "proven": 0, "finals": 0,
                       "semis": 0, "fresh": 0, "unused": 0}
        st = stats[code]
        st["n"] += 1
        if e.bpm is not None:
            st["bpm"].append(e.bpm)
        pop = _pop_of(e, dance_class)
        if pop >= PROVEN_PLAYS:
            st["proven"] += 1
        elif pop == 0:
            st["fresh"] += 1
        if _fin_of(e):
            st["finals"] += 1
        if _sem_of(e):
            st["semis"] += 1
        if not _is_used(e, used):
            st["unused"] += 1

    lines = ["dance | pool | bpm   | proven | finalists | semifinalists | "
             "fresh | unplanned"]
    for code in order:
        st = stats[code]
        span = f"{min(st['bpm'])}-{max(st['bpm'])}" if st["bpm"] else "?"
        lines.append(f"{code:>5} | {st['n']:>4} | {span:>5} | {st['proven']:>6} | "
                     f"{st['finals']:>9} | {st['semis']:>13} | "
                     f"{st['fresh']:>5} | {st['unused']:>9}")
    lines.append("")
    lines.append("'finalists' / 'semifinalists' = tracks that a past event danced "
                 "in its FINAL or its SEMIFINAL round (the \"min_fin\" and "
                 "\"min_sem\" filters). Play count alone does not say that: the "
                 "most-played titles are often heat music.")
    markers = marker_counts(candidates)
    if markers:
        lines.append("")
        lines.append("comment markers in this pool (searchable with \"tag\"):")
        lines.append("  " + ", ".join(f"{_prompt_marker(name)} ({n})"
                                      for name, n in markers))
    if sound:
        # Coverage matters: a half-analysed library would leave every "energy"
        # query quietly short, and the model should know that before it spends
        # a query on one.
        known = sum(1 for e in candidates if str(e.path) in sound)
        lines.append("")
        lines.append(
            f"sound analysis: {known} of {len(candidates)} tracks are analysed."
            " Each carries energy, brightness and drive, 1-5 among tracks of"
            " its own dance (searchable with \"energy\", \"bright\", \"drive\").")
    return "\n".join(lines)


def marker_counts(candidates, *, top: int = MARKERS_SHOWN) -> list[tuple[str, int]]:
    """The most common free comment markers in a pool, commonest first.

    The model cannot guess that 'vocal_f' or 'eintanzen' exist, so step 1 is told
    which markers are actually in front of it — the long rare tail is cut off."""
    counts: dict[str, int] = {}
    for e in candidates:
        for marker in (getattr(e, "comment_tags", None) or []):
            counts[marker] = counts.get(marker, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return ranked[:top]


# ── Step 1: the queries that come back ───────────────────────────
SEARCH_CONTRACT = f"""\
This is step 1 of 2. The library is far too big to show you whole, so tell me
what you want to see. Answer with ONE JSON object and nothing else:

{{"queries": [{{"dance": "LW", "min_pop": 3, "limit": 60}},
             {{"dance": "LW", "sort": "fresh", "limit": 20}}]}}

Query keys — "dance" is the only one you must give:
  dance    dance code from the summary, e.g. "LW"
  bpm      "28-30" or 29 — bars per minute, the tempo column
  min_pop  / max_pop   play count in past events (0 = never played)
  min_fin  how many past events danced it in their FINAL round (1 = only
           tracks that have been in a final)
  min_sem  the same for the SEMIFINAL — the other round that is picked by
           hand rather than filled
  unused   true → only tracks no open playlist has already taken
  class    only tracks the comment tag clears for this start class, e.g. "S"
  tag      one of the comment markers listed under the summary, e.g. "classic"
  instr    true → instrumentals only, false → exclude them
  focus    true → only tracks whose class tag is limited to the higher
           classes (no D and no C in it) — music chosen for that level,
           rather than music the lower classes also dance well to
  energy   "4-5" or 3 — how loud a track sits among its own dance, 1 quiet
           to 5 loud, measured from the audio
  bright   the same 1-5 scale for how much high end it carries, 1 dark
  drive    the same 1-5 scale for how hard the beat pushes, 1 soft
  search   substring of the artist or the title (accents and punctuation
           are ignored: "senorita" finds "Señorita", "dont stop" finds
           "Don't Stop")
  sort     "pop" (most played first, the default), "finals" (most finals
           first), "semis" (most semifinals first), "fresh" (least played
           first), "random"
  limit    rows for this query, at most {QUERY_MAX} (default {QUERY_LIMIT})

You get ONE search round of at most {QUERIES_MAX} queries (any beyond that
are dropped) and at most {ROWS_MAX} rows over all queries together, so spend
them well: ask per dance, and pair a proven query with a
fresh or random one wherever you want room to surprise. You cannot pick a
track you did not ask to see.
"""


def _bpm_span(value):
    """'28-30' / 29 / '29' -> (lo, hi). None when it is not a tempo at all."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value), float(value)
    text = str(value or "").strip()
    if not text:
        return None
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)", text)
    if match:
        return float(match.group(1)), float(match.group(2))
    try:
        return float(text), float(text)
    except ValueError:
        return None


def _flag(value) -> bool:
    """A yes/no a model wrote: the string "false" is not a yes."""
    if isinstance(value, str):
        return value.strip().lower() not in ("", "false", "no", "0", "none", "null")
    return bool(value)


def _bound(value):
    """A numeric query bound, or None when the model wrote something else."""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


SOUND_KEYS = ("energy", "bright", "drive")


def _sound_ok(entry, query: dict, sound) -> bool:
    """The energy / bright / drive filters, read off the track's sound code.

    A query on a digit can only be answered for an analysed track, so the
    unanalysed ones drop out of such a query rather than slipping through."""
    wanted = [(i, _bpm_span(query[k]))          # same "1-2" or 3 shape as bpm
              for i, k in enumerate(SOUND_KEYS) if k in query]
    wanted = [(i, span) for i, span in wanted if span]
    if not wanted:
        return True
    code = (sound or {}).get(str(entry.path))
    if not code:
        return False
    return all(span[0] <= code[i] <= span[1] for i, span in wanted)


def _search_key(s: str) -> str:
    """A title boiled down to what a half-remembered spelling of it can match.

    The normaliser folds accents and turns punctuation into spaces; dropping
    the spaces on top of that lets a wished "dont stop" find "Don't Stop" and
    "mas que nada" find "Mas Que Nada (Radio Edit)"."""
    return norm_title(s).replace(" ", "")


def _codes(value) -> set[str]:
    """Dance codes a model wrote: "LW", "LW, CC" or ["LW", "CC"], each as the
    library's code (the official "JV" is the library's "JI")."""
    items = value if isinstance(value, (list, tuple)) else str(value or "").split(",")
    return {_library_code(str(v)) for v in items if str(v).strip()}


def _library_code(code: str) -> str:
    code = code.strip().upper()
    return CODE_ALIAS.get(code, code)


def _markers(value) -> list[str]:
    """Comment markers a model wrote: one, or a list that must all be there."""
    items = value if isinstance(value, (list, tuple)) else [value]
    return [str(v).strip().lower() for v in items if str(v or "").strip()]


# ── Time frames: "added since", "created since" ─────────────────────────────
SINCE_KEYS = {"added_since": "added", "created_since": "created"}


SINCE_UNITS = {"d": 1, "day": 1, "days": 1, "w": 7, "week": 7, "weeks": 7}


def _months_back(now: datetime, months: int) -> datetime:
    """`now` moved back by whole calendar months, the day clamped to the month."""
    year, month = divmod(now.year * 12 + now.month - 1 - months, 12)
    day = min(now.day, calendar.monthrange(year, month + 1)[1])
    return now.replace(year=year, month=month + 1, day=day)


def _unix_time(moment: datetime) -> float:
    """`moment` as a unix time, 0.0 for one before the epoch: no file is older,
    and Windows cannot convert it. Raises ValueError past the last year it can."""
    if moment < datetime(1970, 1, 3):   # Windows needs a day more than the epoch, in any time zone
        return 0.0
    try:
        return moment.timestamp()
    except (OSError, OverflowError) as exc:
        raise ValueError(f"not a time frame: {moment}") from exc


def since_cutoff(value, now: float) -> float:
    """The unix time a frame like "2025-05-29", "18 months" or "2 years" starts.

    Raises ValueError for anything else: a frame nobody can read must not turn
    into "since forever"."""
    text = str(value or "").strip().lower()
    with contextlib.suppress(ValueError):
        return _unix_time(datetime.strptime(text, "%Y-%m-%d"))
    match = re.fullmatch(r"(\d{1,4})\s*([a-z]+)", text)
    if not match:
        raise ValueError(f"not a time frame: {value!r}")
    n, unit = int(match.group(1)), match.group(2)
    today = datetime.fromtimestamp(now)
    if unit in ("m", "month", "months"):
        return _unix_time(_months_back(today, n))
    if unit in ("y", "year", "years"):
        return _unix_time(_months_back(today, 12 * n))
    if unit in SINCE_UNITS:
        return _unix_time(today - timedelta(days=n * SINCE_UNITS[unit]))
    raise ValueError(f"not a time frame: {value!r}")


def since_bounds(query: dict, now: float) -> dict[str, float]:
    """{"added": cutoff, "created": cutoff} for the time keys a query names.
    Raises ValueError when one of them cannot be read."""
    return {field: since_cutoff(query[key], now)
            for key, field in SINCE_KEYS.items() if query.get(key)}


def _since_ok(entry, since: dict[str, float]) -> bool:
    """A track without the date a frame asks about is not inside it."""
    for field, cutoff in since.items():
        stamp = getattr(entry, field, None)
        if stamp is None or stamp < cutoff:
            return False
    return True


def _year_ok(entry, query: dict) -> bool:
    """The release year from the tag; only the year is stored, so a whole year
    counts, and a track without one drops out of a year query."""
    span = _bpm_span(query.get("year"))
    if not span:
        return True
    return bool(entry.year) and span[0] <= entry.year <= span[1]


def _matches(entry, query: dict, dance_class, used_paths, sound=None,
             since=None) -> bool:
    dances = _codes(query.get("dance"))
    if dances and _library_code(entry.dance or warmup_code(entry) or "") not in dances:
        return False

    if not _since_ok(entry, since or {}) or not _year_ok(entry, query):
        return False

    span = _bpm_span(query.get("bpm"))
    if span and (entry.bpm is None or not span[0] <= entry.bpm <= span[1]):
        return False

    pop = _pop_of(entry, dance_class)
    lo, hi = _bound(query.get("min_pop")), _bound(query.get("max_pop"))
    if lo is not None and pop < lo:
        return False
    if hi is not None and pop > hi:
        return False

    min_fin = _bound(query.get("min_fin"))
    if min_fin is not None and _fin_of(entry) < min_fin:
        return False
    min_sem = _bound(query.get("min_sem"))
    if min_sem is not None and _sem_of(entry) < min_sem:
        return False

    if _flag(query.get("unused")) and _is_used(entry, used_paths):
        return False
    if "used" in query and _flag(query["used"]) != _is_used(entry, used_paths):
        return False

    allowed = getattr(entry, "classes_ok", None)
    if allowed and any(c.upper() not in allowed for c in _markers(query.get("class"))):
        return False

    if "instr" in query and (
            _flag(query["instr"]) != bool(getattr(entry, "is_instrumental", False))):
        return False

    if _flag(query.get("focus")) and not class_focused(entry):
        return False

    tags = getattr(entry, "comment_tags", None) or []
    if any(tag not in tags for tag in _markers(query.get("tag"))):
        return False

    needle = _search_key(str(query.get("search") or ""))
    if needle:
        hay = _search_key(f"{getattr(entry, 'tag_artist', '') or ''} "
                          f"{entry.title}")
        if needle not in hay:
            return False

    return _sound_ok(entry, query, sound)


def run_queries(queries: list[dict], candidates, *, dance_class=None,
                used_paths=(), rows_max: int = ROWS_MAX,
                query_max: int = QUERY_MAX, now: float | None = None,
                sound=None, cancel=None) -> list[int]:
    """The 1-based pool positions the queries select, in the order asked for.

    Every query keeps its own limit (at most `query_max`), a number already
    sent is never sent twice, and `rows_max` is the hard budget over all of
    them together. A time frame ("added_since") counts back from `now`; a
    query whose frame cannot be read selects nothing."""
    used = _used_set(used_paths)
    now = time.time() if now is None else now
    picked: list[int] = []
    seen: set[int] = set()
    for query in queries:
        raise_if_cancelled(cancel)
        try:
            limit = int(query.get("limit") or QUERY_LIMIT)
        except (TypeError, ValueError, OverflowError):
            limit = QUERY_LIMIT
        limit = max(1, min(limit, query_max))
        try:
            since = since_bounds(query, now)
        except ValueError as exc:
            log.warning("🕰 query skipped, its time frame is unreadable\n"
                        "reason: %s", exc)
            continue

        hits = [i for i, e in enumerate(candidates, start=1)
                if i not in seen
                and _matches(e, query, dance_class, used, sound, since)]
        sort = str(query.get("sort") or "pop").strip().lower()
        if sort == "semis":
            hits.sort(key=lambda i: (-_sem_of(candidates[i - 1]),
                                     -_pop_of(candidates[i - 1], dance_class)))
        elif sort == "finals":
            hits.sort(key=lambda i: (-_fin_of(candidates[i - 1]),
                                     -_pop_of(candidates[i - 1], dance_class)))
        elif sort == "fresh":
            hits.sort(key=lambda i: _pop_of(candidates[i - 1], dance_class))
        elif sort == "random":
            random.shuffle(hits)
        else:
            hits.sort(key=lambda i: -_pop_of(candidates[i - 1], dance_class))

        for i in hits[:limit]:
            if len(picked) >= rows_max:
                return picked
            picked.append(i)
            seen.add(i)
    return picked


def default_queries(candidates, *, rows_max: int = ROWS_MAX) -> list[dict]:
    """The sweep used when step 1 gives nothing usable: a proven and a fresh
    slice of every dance, so a failed search round still yields a playlist."""
    dances: list[str] = []
    for e in candidates:
        code = e.dance or warmup_code(e) or "??"
        if code not in dances:
            dances.append(code)
    if not dances:
        return []
    share = max(4, rows_max // (len(dances) * 2))
    out: list[dict] = []
    for code in dances:
        out.append({"dance": code, "sort": "pop", "limit": share})
        out.append({"dance": code, "sort": "fresh", "limit": max(2, share // 3)})
    return out
