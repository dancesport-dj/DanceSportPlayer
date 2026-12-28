"""✨ Ask AI: running the plan the model answered with, on the library.

The model never touches the library. It answers with a list of steps from a
fixed toolbox (planner.generate.ask_ai.PLAN_CONTRACT) and this module runs
them here. Read only: nothing in it writes to the database or to a tag.

Every step but `rate` runs at once. `rate` is a second question to the model,
and the operator confirms it first, so `run_plan` stops in front of it and
hands back what is left; `finish_plan` runs the rest once the ratings are in.
"""
import dataclasses
import logging
import os
import re
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from planner import i18n
from planner.generate.llm_catalog import run_queries, since_bounds
from planner.lyrics import ai_check, verdict
from planner.lyrics.lookup import AI_CLEARED, MAYBE_WORDS
from planner.models import MusicEntry
from planner.music.parsing import CLASS_CODES
from planner.music.playlist_index import playlist_year
from planner.music.song_titles import song_title_keys
from planner.playlist import checks
from planner.playlist.m3u_import import read_m3u_tracks
from planner.playlist.planned import path_key
from planner.terms import dance_name

if TYPE_CHECKING:
    from _typeshed import SupportsRichComparison

    from planner.lyrics.lookup import LyricsLookup

log = logging.getLogger("dancesport.ask_ai")


ROOT_FAVORITES = "favorites"


ROOT_REPOSITORY = "repository"


ROOT_PREVIOUS = "previous"


# The titles of the playlists the reference step loaded.
ROOT_REFERENCE = "reference"


ROOT_LABELS = {ROOT_FAVORITES: "Favorites", ROOT_REPOSITORY: "Whole repository",
               ROOT_PREVIOUS: "Previous result", ROOT_REFERENCE: "Playlists"}


SINCE_LABELS = {"added_since": "added since %s", "created_since": "created since %s"}


# What the reference list is for: mark its titles ("last year" column), drop
# them, or show them to the model as examples of what fits. Mark when unsaid.
REFERENCE_USES = ("mark", "exclude", "examples")


# The reference keys that search the event folders of the playlist folder.
SEARCH_KEYS = ("events", "names", "years")


# A list of what was left over or exported unplayed, not of what was played.
LEFTOVER_RE = re.compile(r"^rest|unused|backup", re.I)


# The filter keys the plan may use, and the run_queries key each one is.
FILTER_KEYS = {
    "dances": "dance", "dance": "dance", "tempo": "bpm", "bpm": "bpm",
    "energy": "energy", "bright": "bright", "drive": "drive",
    "tags": "tag", "tag": "tag", "text": "search", "search": "search",
    "used": "used", "unused": "unused", "class": "class", "instr": "instr",
    "min_pop": "min_pop", "max_pop": "max_pop", "min_fin": "min_fin",
    "min_sem": "min_sem", "added_since": "added_since",
    "created_since": "created_since", "year": "year", "sort": "sort",
}


# 📝 The filter keys answered from the transcribed lyrics (planner.lyrics),
# after the catalog keys above.
LYRICS_KEYS = ("lyrics", "not_for_kids", "theme", "lyrics_lang")
# "not_for_kids": false keeps the Kids column's ✅ and 🟡 (planner.lyrics.verdict).
SUITS_KIDS = (verdict.FINE, verdict.MAYBE)


PLAYLIST_SUFFIXES = (".m3u", ".m3u8")


@dataclass(slots=True)
class AskItem:
    """One title of the result, with what the run found out about it."""
    entry: MusicEntry
    rating: int | None = None     # 1-5 from the rate turn
    hint: str = ""                # the model's one line about it
    unknown: bool = False         # the model does not know the song
    last_year: bool = False       # on the reference list
    twin: str = ""                # the title it duplicates, if any
    matched: tuple = ()           # the filter and sort keys it was picked by
    kid_note: str = ""            # "suits kids" kept it in doubt: why
    lists: int = 0                # on how many of the loaded playlists

    def rank_score(self) -> int:
        """Rating for the order: an unknown or unrated title ranks lowest."""
        return 0 if self.unknown or self.rating is None else self.rating


def default_record(entry) -> dict:
    """A track's duplicate keys without the window's fingerprint cache: the
    path, and the song keys of its title tag or file name."""
    name = (getattr(entry, "tag_title", "") or "").strip() or str(entry.path)
    return {"exact": "p:" + path_key(entry.path), "tkeys": song_title_keys(name),
            "dance": getattr(entry, "dance", None) or None, "chroma": None}


@dataclass
class AskSources:
    """What a plan may read: the two library roots, the previous result, the
    saved playlists, and how to match a playlist line to a library track."""
    favorites: Sequence[MusicEntry]
    repository: Sequence[MusicEntry] | None = None
    previous: Sequence[AskItem] = ()
    playlist_dir: Path | None = None
    picked_references: tuple[Path, ...] = ()
    resolve: Callable[[Path], MusicEntry | None] | None = None
    record_of: Callable[[MusicEntry], dict] = default_record
    used_paths: set = field(default_factory=set)
    sound: dict | None = None
    lyrics: LyricsLookup | None = None
    now: float = field(default_factory=time.time)


@dataclass
class AskRun:
    """A plan run so far: the result, the readable plan lines, the reference
    list, and the rating still to come (`rate`, then the steps after it)."""
    items: list[AskItem] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)
    reference: list[MusicEntry] = field(default_factory=list)
    reference_name: str = ""
    reference_use: str = "mark"
    reference_files: list[str] = field(default_factory=list)   # below the playlist folder
    reference_lists: list[int] = field(default_factory=list)   # per reference title
    reference_missing: int = 0    # its titles the library does not know
    rate: dict | None = None
    rest: list[dict] = field(default_factory=list)
    question: str = ""            # a step that cannot run asks the operator
    filtered: bool = False


def needs_repository(plan: list[dict]) -> bool:
    """Whether a plan reads the whole repository, which may still need loading."""
    return any(s.get("op") == "filter" and s.get("root") in (ROOT_REPOSITORY, ROOT_REFERENCE)
               for s in plan)


def run_plan(plan: list[dict], sources: AskSources) -> AskRun:
    """Run the steps up to the first `rate`; the rest waits in `run.rest`.
    A follow-up starts from the previous result: a filter without a root
    narrows it, a sort or limit works on it."""
    run = AskRun()
    if sources.previous:
        run.items = _pool(ROOT_PREVIOUS, run, sources)
        run.filtered = True
    for i, step in enumerate(plan):
        if step["op"] == "rate":
            run.rate = step
            run.rest = list(plan[i + 1:])
            return run
        STEPS[step["op"]](run, step, sources)
        if run.question:
            return run
    return run


def finish_plan(run: AskRun, sources: AskSources) -> AskRun:
    """After the ratings: best first, then whatever steps followed `rate`."""
    run.items.sort(key=lambda it: -it.rank_score())
    _doubts_last(run.items)
    run.lines.append(i18n.t("AI rated"))
    return _run_rest(run, sources)


def skip_rating(run: AskRun, sources: AskSources) -> AskRun:
    """The operator said no to the rating: the steps after it still run."""
    run.lines.append(i18n.t("not rated"))
    return _run_rest(run, sources)


def _run_rest(run: AskRun, sources: AskSources) -> AskRun:
    for step in run.rest:
        if step["op"] != "rate":
            STEPS[step["op"]](run, step, sources)
        if run.question:
            break
    run.rate, run.rest = None, []
    return run


# ── filter ───────────────────────────────────────────────────────────────────
def _filter(run: AskRun, step: dict, sources: AskSources) -> None:
    """The first filter picks from its root; a later one without a root narrows
    the result so far."""
    query = _class_codes_out_of_tags({FILTER_KEYS[k]: v for k, v in step.items()
                                      if k in FILTER_KEYS})
    try:
        since_bounds(query, sources.now)
    except ValueError:
        unread = ", ".join(str(query[k]) for k in ("added_since", "created_since") if k in query)
        run.question = i18n.t("Which time frame do you mean? This one I cannot read: %s") % unread
        return
    root = step.get("root") or (None if run.filtered else ROOT_FAVORITES)
    if root == ROOT_REFERENCE and not run.reference:
        run.question = i18n.t("Which playlists do you mean? Name the event or the playlist.")
        return
    pool = _pool(root, run, sources)
    hits = run_queries([dict(query, limit=len(pool) or 1)], [it.entry for it in pool],
                       used_paths=sources.used_paths, rows_max=len(pool),
                       query_max=len(pool) or 1, now=sources.now, sound=sources.sound)
    run.items = [pool[i - 1] for i in hits]
    if "min_lists" in step:
        run.items = [it for it in run.items if it.lists >= _number(step["min_lists"])]
    lyrics_keys = {k: step[k] for k in LYRICS_KEYS if k in step}
    known = ""
    if lyrics_keys:
        lookup = sources.lyrics
        n_known = sum(1 for it in run.items if lookup and lookup.known(it.entry))
        known = i18n.t(" · lyrics known for %d of %d") % (n_known, len(run.items))
        run.items = _lyrics_filter(run.items, lyrics_keys, lookup)
    run.filtered = True
    _note_matched(run.items, query)
    label = i18n.t(ROOT_LABELS.get(root or "", "Result"))
    described = [*_describe(query), *(f"{k} {v}" for k, v in lyrics_keys.items())]
    if "min_lists" in step:
        described.append(f"min_lists {step['min_lists']}")
    if root == ROOT_REFERENCE:
        run.reference_use = ROOT_REFERENCE
        if run.reference_missing:
            known += i18n.t(" · %d not in the library") % run.reference_missing
    run.lines.append(i18n.t("%s → %d titles") % (" · ".join([label, *described]),
                                                  len(run.items)) + known)
    _apply_reference(run, sources)


def _number(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _class_codes_out_of_tags(query: dict) -> dict:
    """Class letters a model sent as comment markers ("tags": ["C", "D"]) are
    the class tag: a class code never lands among a title's free markers."""
    tags = query.get("tag")
    tags = tags if isinstance(tags, (list, tuple)) else [tags] if tags else []
    codes = [str(t).strip().upper() for t in tags if str(t).strip().upper() in CLASS_CODES]
    if not codes:
        return query
    query = dict(query)
    rest = [t for t in tags if str(t).strip().upper() not in CLASS_CODES]
    if rest:
        query["tag"] = rest
    else:
        del query["tag"]
    old = query.get("class")
    query["class"] = [*(old if isinstance(old, (list, tuple)) else [old] if old else []), *codes]
    return query


def _listed(value) -> list[str]:
    items = value if isinstance(value, (list, tuple)) else str(value).split(",")
    return [str(v).strip().lower() for v in items if str(v).strip()]


def _lyrics_filter(items: list[AskItem], keys: dict, lookup) -> list[AskItem]:
    """The lyrics keys of one filter step. A title nobody analysed has no
    lyrics, no theme and no language, and is not known to be unsuitable."""
    if lookup is None:
        return [] if set(keys) - {"not_for_kids"} or keys["not_for_kids"] is True else items
    if "lyrics" in keys:
        singing = lookup.singing(str(keys["lyrics"]))
        items = [it for it in items if lookup.fp_of(it.entry.path) in singing]
    if "not_for_kids" in keys:
        want = keys["not_for_kids"] is True or str(keys["not_for_kids"]).lower() == "true"
        if want:
            items = [it for it in items if lookup.kid_unsuitable(it.entry) is True]
        else:
            # The Kids column's ✅ and 🟡: a title nobody analysed is left out
            # (Marcel 2026-12-01: "it seems not to be using the kids column").
            items = [it for it in items if lookup.kid_verdict(it.entry) in SUITS_KIDS]
            for it in items:
                it.kid_note = _kid_doubt(it.entry, lookup)
            _doubts_last(items)
    if "theme" in keys:
        themes = set(_listed(keys["theme"]))
        items = [it for it in items if themes & set(lookup.themes(it.entry))]
    if "lyrics_lang" in keys:
        langs = set(_listed(keys["lyrics_lang"]))
        items = [it for it in items if lookup.language(it.entry) in langs]
    return items


def _kid_doubt(entry, lookup) -> str:
    """Why a title that "suits kids" is still in doubt: a maybe word, or the
    AI check's flag. Empty when nothing speaks against it."""
    notes = []
    why = lookup.maybe_why(entry)
    if why == MAYBE_WORDS:
        notes.append(i18n.t("maybe not for kids (a mild or sexual word)"))
    elif why == AI_CLEARED:
        notes.append(i18n.t("maybe not for kids (a swear word heard, the AI check disagrees)"))
    if reasons := lookup.ai_reasons(entry):
        notes.append(i18n.t("AI: not for kids (%s)")
                     % ", ".join(i18n.t(ai_check.REASON_LABELS[r]) for r in reasons))
    return " · ".join(notes)


def _doubts_last(items: list[AskItem]) -> None:
    """The titles kept in doubt go to the end, in the order they had."""
    items.sort(key=lambda it: bool(it.kid_note))


def _pool(root, run: AskRun, sources: AskSources) -> list[AskItem]:
    if root is None:
        return list(run.items)
    if root == ROOT_PREVIOUS:
        return [dataclasses.replace(it) for it in sources.previous]
    if root == ROOT_REPOSITORY:
        return [AskItem(e) for e in (sources.repository or ())]
    if root == ROOT_REFERENCE:
        return [AskItem(e, lists=n) for e, n in zip(run.reference, run.reference_lists, strict=True)]
    return [AskItem(e) for e in sources.favorites]


def _describe(query: dict) -> list[str]:
    """The filter as the plan line says it: "LW CC · added since 2025-05-29"."""
    parts = []
    for key, value in query.items():
        if key == "dance":
            items = value if isinstance(value, (list, tuple)) else str(value).split(",")
            parts.append(" ".join(str(v).strip().upper() for v in items))
        elif key in ("added_since", "created_since"):
            parts.append(i18n.t(SINCE_LABELS[key]) % value)
        elif key != "sort":
            shown = " ".join(map(str, value)) if isinstance(value, (list, tuple)) else value
            parts.append(f"{key} {shown}")
    return parts


# ── reference and compare ────────────────────────────────────────────────────
def _reference(run: AskRun, step: dict, sources: AskSources) -> None:
    paths = _reference_files(step, sources)
    if not paths:
        wanted = " ".join(str(v) for k in (*SEARCH_KEYS, "age_class", "year") if (v := step.get(k)))
        run.question = i18n.t("No reference playlist found for %s. Pick one with 📂 Reference…, "
                              "or name the year and age class.") % wanted
        return
    # Several files make one list; a title on two of them counts once, and
    # how many lists it is on is kept.
    tracks = [{path_key(p): (p, title) for p, title in read_m3u_tracks(path)} for path in paths]
    lines = {key: line for per_file in tracks for key, line in per_file.items()}
    on_lists = Counter(key for per_file in tracks for key in per_file)
    found = [sources.resolve(p) if sources.resolve else None for p, _ in lines.values()]
    run.reference = [hit or MusicEntry(path=p, title=title or p.stem)
                     for hit, (p, title) in zip(found, lines.values(), strict=True)]
    run.reference_lists = [on_lists[key] for key in lines]
    run.reference_missing = found.count(None)
    run.reference_files = [_below(path, sources.playlist_dir) for path in paths]
    run.reference_name = _reference_name(step, paths, sources)
    use = step.get("use")
    run.reference_use = use if use in REFERENCE_USES else "mark"
    _apply_reference(run, sources)


def _reference_files(step: dict, sources: AskSources) -> list[Path]:
    """The operator's picked files, the playlists the search keys find, or the
    saved playlist of that year and age class (the shortest such name, which
    is the plain list, not a variant). A search wins over the picked files."""
    searched = any(step.get(k) for k in SEARCH_KEYS)
    if step.get("file") == "picked" or (sources.picked_references and not searched
                                         and not step.get("year")):
        return list(sources.picked_references)
    if sources.playlist_dir and searched:
        return _searched_files(step, Path(sources.playlist_dir))
    if not sources.playlist_dir or not step.get("year"):
        return []
    year, word = str(step["year"]), str(step.get("age_class") or "").casefold()
    found = [p for p in Path(sources.playlist_dir).rglob("*")
             if p.suffix.lower() in PLAYLIST_SUFFIXES
             and str(playlist_year(p.name) or playlist_year(str(p.parent.name))) == year
             and word in f"{p.parent.name} {p.name}".casefold()]
    best = min(found, key=lambda p: (len(p.name), p.name), default=None)
    return [best] if best is not None else []


def event_folders(playlist_dir) -> list[str]:
    """The event folders right below the playlist folder, by name: what the
    model picks from. One level only: the tree is big and lives on Dropbox."""
    if not playlist_dir or not Path(playlist_dir).is_dir():
        return []
    with os.scandir(playlist_dir) as found:
        names = [d.name for d in found if d.is_dir() and not d.name.startswith(".")]
    return sorted(names, key=str.casefold)


def _searched_files(step: dict, root: Path) -> list[Path]:
    """The playlists of the events the step names. Only the lists directly in
    an event folder count, and no leftover list: its subfolders ("alt",
    "reste") hold drafts. "drafts": true reads those as well."""
    events = _listed(step.get("events") or "")
    years = _year_range(step.get("years"))
    drafts = step.get("drafts") is True
    found = []
    for name in event_folders(root):
        if events and not any(e in name.casefold() for e in events):
            continue
        if years and not years[0] <= (playlist_year(name) or 0) <= years[1]:
            continue
        folder = root / name
        files = folder.rglob("*") if drafts else folder.iterdir()
        found += [p for p in files if p.suffix.lower() in PLAYLIST_SUFFIXES
                  and _wanted_list(p.stem, step, drafts)]
    return sorted(found, key=lambda p: str(p).casefold())


def _wanted_list(stem: str, step: dict, drafts: bool) -> bool:
    """A file name fits when one of the "names" begins a word of it (KIN fits
    KIN_C_STD, Kids fits Bambini_Kids_Teens), and it is no leftover list."""
    if not drafts and LEFTOVER_RE.search(stem):
        return False
    names = _listed(step.get("names") or "")
    return not names or any(re.search(r"(?<![a-z])" + re.escape(n), stem.casefold())
                            for n in names)


def _year_range(value) -> tuple[int, int] | None:
    """2024 or "2022-2025" as (first, last); None for no or an unreadable year."""
    found = re.findall(r"\d{4}", str(value or ""))
    return (int(found[0]), int(found[-1])) if found else None


def _below(path: Path, root) -> str:
    """A playlist's path below the playlist folder, as the plan lines show it."""
    try:
        return path.relative_to(root).as_posix()
    except (TypeError, ValueError):
        return path.name


def _reference_name(step: dict, paths: list[Path], sources: AskSources) -> str:
    """The files by name; the event folders and a count when a search found them."""
    if not any(step.get(k) for k in SEARCH_KEYS) or step.get("file") == "picked":
        return ", ".join(path.name for path in paths)
    events = dict.fromkeys(_below(p, sources.playlist_dir).split("/")[0] for p in paths)
    return i18n.t("%s (%d playlists)") % (", ".join(events), len(paths))


def _reference_keys(run: AskRun, sources: AskSources) -> set:
    return {sources.record_of(e)["exact"] for e in run.reference}


def _apply_reference(run: AskRun, sources: AskSources) -> None:
    """Mark or drop the result's titles that are on the reference list."""
    if not run.reference or run.reference_use in ("examples", ROOT_REFERENCE):
        return
    keys = _reference_keys(run, sources)
    on_list = [sources.record_of(it.entry)["exact"] in keys for it in run.items]
    if run.reference_use == "exclude":
        run.items = [it for it, hit in zip(run.items, on_list, strict=True) if not hit]
        run.lines.append(i18n.t("reference %s → %d left out") % (run.reference_name, sum(on_list)))
        return
    for it, hit in zip(run.items, on_list, strict=True):
        it.last_year = hit
    run.lines.append(i18n.t("reference %s → %d marked") % (run.reference_name, sum(on_list)))


def _compare(run: AskRun, step: dict, sources: AskSources) -> None:
    """Keep only what is (not) on the reference list."""
    if not run.reference:
        run.lines.append(i18n.t("compare skipped: no reference list"))
        return
    keys = _reference_keys(run, sources)
    keep_in = step.get("keep") == "in"
    run.items = [it for it in run.items
                 if (sources.record_of(it.entry)["exact"] in keys) == keep_in]
    line = "on %s → %d titles" if keep_in else "not on %s → %d titles"
    run.lines.append(i18n.t(line) % (run.reference_name, len(run.items)))


# ── duplicates ───────────────────────────────────────────────────────────────
def _duplicates(run: AskRun, step: dict, sources: AskSources) -> None:
    """Mark each title that repeats an earlier one of the result or one of the
    reference list: the same file, the same song by title, the same recording
    by its audio fingerprint. With "exclude" those titles are dropped."""
    recs = [dict(sources.record_of(it.entry), idx=i) for i, it in enumerate(run.items)]
    # A result picked from the reference list repeats that list by itself.
    reference = [] if run.reference_use == ROOT_REFERENCE else run.reference
    refs = [dict(sources.record_of(e), idx=-1 - i) for i, e in enumerate(reference)]
    twins = _twins_within(recs) | _twins_against(recs, refs)
    for i, other in twins.items():
        run.items[i].twin = _name(run.items[other].entry if other >= 0
                                  else run.reference[-1 - other])
    if step.get("exclude"):
        run.items = [it for i, it in enumerate(run.items) if i not in twins]
        run.lines.append(i18n.t("duplicates → %d left out") % len(twins))
    else:
        run.lines.append(i18n.t("duplicates → %d marked") % len(twins))


def _twins_within(recs: list[dict]) -> dict[int, int]:
    """{later index: earlier index} for twins inside the result."""
    out: dict[int, int] = {}
    seen: dict[str, int] = {}
    for r in recs:
        if r["exact"] in seen:
            out[r["idx"]] = seen[r["exact"]]
        seen.setdefault(r["exact"], r["idx"])
    cmap = checks.title_cluster_map([k for r in recs for k in r["tkeys"] or ()])
    for reps in checks.similar_reps(recs, cmap).values():
        group = sorted(reps.values(), key=lambda r: r["idx"])
        for r in group[1:]:
            if checks.dance_compatible(group[0], r):
                out.setdefault(r["idx"], group[0]["idx"])
    for a, b in checks.recording_matches(recs):
        first, later = sorted((a["idx"], b["idx"]))
        out.setdefault(later, first)
    return out


def _twins_against(recs: list[dict], refs: list[dict]) -> dict[int, int]:
    """{result index: negative reference index} for twins of the reference."""
    if not refs:
        return {}
    out = {recs[i]["idx"]: _first_ref_twin(recs[i], refs)
           for i in checks.dup_clashes(recs, refs)}
    side = {id(r) for r in refs}
    for a, b in checks.recording_matches(recs + refs):
        if (id(a) in side) != (id(b) in side):
            mine, theirs = (b, a) if id(a) in side else (a, b)
            out.setdefault(mine["idx"], theirs["idx"])
    return out


def _first_ref_twin(rec: dict, refs: list[dict]) -> int:
    """Which reference title a flagged record repeats, for its hint."""
    for ref in refs:
        if ref["exact"] == rec["exact"] or set(ref["tkeys"] or ()) & set(rec["tkeys"] or ()):
            return ref["idx"]
    return refs[0]["idx"]


def _name(entry) -> str:
    artist = (getattr(entry, "tag_artist", None) or "").strip()
    return f"{artist} – {entry.title}" if artist else entry.title


# ── sort and limit ───────────────────────────────────────────────────────────
SORT_KEYS: dict[str, Callable[[AskItem], SupportsRichComparison]] = {
    "rating": AskItem.rank_score,
    "added": lambda it: it.entry.added or 0,
    "created": lambda it: it.entry.created or 0,
    "year": lambda it: it.entry.year or 0,
    "pop": lambda it: it.entry.popularity or 0,
    "bpm": lambda it: it.entry.bpm or 0,
    "title": lambda it: it.entry.title.casefold(),
    "artist": lambda it: (it.entry.tag_artist or "").casefold(),
    "dance": lambda it: it.entry.dance or "",
    "lists": lambda it: it.lists,
}


# Newest, best and most played first; words in alphabetical order.
DESCENDING = frozenset({"rating", "added", "created", "year", "pop", "lists"})


def _sort(run: AskRun, step: dict, _sources: AskSources) -> None:
    by = step.get("by")
    if not isinstance(by, str) or by not in SORT_KEYS:
        by = "rating"
    desc = step["desc"] if isinstance(step.get("desc"), bool) else by in DESCENDING
    run.items.sort(key=SORT_KEYS[by], reverse=desc)
    _doubts_last(run.items)
    _note_matched(run.items, {SORT_MATCH.get(by, by): True})
    run.lines.append(i18n.t("sorted by %s") % by)


def _limit(run: AskRun, step: dict, _sources: AskSources) -> None:
    raw = step.get("n")
    if raw is None:
        return
    try:
        n = max(0, int(raw))
    except (TypeError, ValueError, OverflowError):
        return
    run.items = run.items[:n]
    run.lines.append(i18n.t("first %d") % n)


STEPS: dict[str, Callable[[AskRun, dict, AskSources], None]] = {
    "filter": _filter, "reference": _reference, "compare": _compare,
    "duplicates": _duplicates, "sort": _sort, "limit": _limit,
}


# ── what a title matched ─────────────────────────────────────────────────────
# The sort keys that are a filter key too, under the filter's name.
SORT_MATCH = {"added": "added_since", "created": "created_since", "pop": "min_pop"}


def _note_matched(items: list[AskItem], query: dict) -> None:
    keys = [k for k in query if k in MATCH_PARTS]
    for it in items:
        it.matched = tuple(dict.fromkeys((*it.matched, *keys)))


def _month(ts) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m") if ts else ""


def _classes(e: MusicEntry) -> str:
    classes = getattr(e, "classes_ok", None) or []
    return f"[{','.join(classes)}]" if classes else ""


MATCH_PARTS: dict[str, Callable[[MusicEntry], str]] = {
    "dance": lambda e: dance_name(e.dance, e.dance or e.other_genre or "") or "",
    "added_since": lambda e: i18n.t("added %s") % _month(e.added) if e.added else "",
    "created_since": lambda e: i18n.t("created %s") % _month(e.created) if e.created else "",
    "year": lambda e: str(e.year) if e.year else "",
    "bpm": lambda e: f"{e.bpm} BPM" if e.bpm else "",
    "min_pop": lambda e: f"★{e.popularity}" if e.popularity else "✦",
    "max_pop": lambda e: f"★{e.popularity}" if e.popularity else "✦",
    "class": _classes,
}


def match_hint(item: AskItem) -> str:
    """A title the model did not rate, said by the filter values it matched:
    "Rumba · added 2025-03 · ★1". Empty when the plan filtered by nothing."""
    parts = (MATCH_PARTS[k](item.entry) for k in item.matched)
    return " · ".join(dict.fromkeys(p for p in parts if p))
