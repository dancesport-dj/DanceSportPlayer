"""Planning an event from its own history — the lists of earlier editions.

A recurring event keeps one folder per edition under PLAYLIST_DIR
('DanceConvention 2025', 'DanceConvention 2024', 'WiDaFe 2014' … 'Widafe 2025').
The folder name without its dates and years is the event's series; the lists
inside are the competitions it held, named after the class
('HGR_S_STD.m3u', 'MAS_I_S_STD.m3u', 'JACK_AND_JILL.m3u').

No Qt here: the AI event dialog and its tests build on these functions.
The AI pass over a planned event lives in planner.event.event_refine, the
comparison window's slot edits in planner.event.event_slots.
"""
import logging
import re
import time
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from itertools import product
from pathlib import Path
from typing import cast

from planner import i18n
from planner.config import playlist_dir
from planner.event.competition import (
    CompetitionSpec,
    comp_categories,
    competition_matches_file,
    is_side_list,
    is_superseded_playlist,
    round_stages_in_name,
)
from planner.generate.scoring import class_popularity, effective_popularity, is_new_title
from planner.generate.training import class_warmup_pool
from planner.models import ALLOW_REPEAT, DEFAULT_DANCES, MusicEntry, RoundConfig, rounds_from_pattern
from planner.music.similarity import SoundAlike
from planner.music.song_titles import is_version, song_title_keys, song_use_keys, version_base_keys
from planner.playlist.playlist_text import playlist_files, read_playlist_text, split_playlist_lines

log = logging.getLogger("dancesport.event")

DATE_RE = re.compile(r'\d{1,2}[._]\d{1,2}(?:[._]\d{2,4})?')
YEAR_RE = re.compile(r'(?<!\d)(?:19|20)\d{2}(?!\d)')


def event_series(folder_name: str) -> str:
    """'DanceConvention 2025' → 'danceconvention'. Dates, years and the words
    that only join them ('u.', '-') go; case and spacing do not count."""
    name = DATE_RE.sub(' ', folder_name)
    name = YEAR_RE.sub(' ', name)
    words = [w for w in re.split(r'[^0-9A-Za-zÄÖÜäöüß&]+', name.lower())
             if w and w not in ('u', 'und')]
    series = ' '.join(words)
    for pattern, merged, _name in MERGED_SERIES:
        if pattern.search(series):
            return merged
    return series


# Events whose folders are named more than one way (Marcel, 2026-09-27):
# (pattern on the series, the series, the name the event list shows).
MERGED_SERIES = (
    (re.compile(r'^dc$'), 'dancecomp', 'DanceComp'),        # 'dC2013'; 'DC HGR' is a class
    (re.compile(r'\betds\b'), 'etds', 'ETDS'),              # wherever it is held
    (re.compile(r'ball\b'), 'ball', 'Ball'),                # Harbour-Club, Hilltop, Galaball
    (re.compile(r'\brangliste'), 'rangliste bc', 'Ranglisten BC'),
)
MERGED_NAMES = {merged: name for _p, merged, name in MERGED_SERIES}


def edition_year(folder_name: str) -> int:
    """The year an edition folder names, 0 if it names none."""
    years = [int(y) for y in YEAR_RE.findall(folder_name)]
    if not years:
        short = re.findall(r'\d{1,2}[._]\d{1,2}[._](\d{2})(?!\d)', folder_name)
        years = [2000 + int(y) for y in short]
    return max(years, default=0)


def past_editions(series: str, *, root: Path | None = None,
                  before_year: int | None = None) -> list[Path]:
    """Every edition folder of `series` directly under `root`, newest first.
    `before_year` leaves out the edition being planned (and anything later)."""
    root = playlist_dir() if root is None else root
    if not root.is_dir():
        return []
    found = []
    for d in root.iterdir():
        if not d.is_dir() or event_series(d.name) != series:
            continue
        year = edition_year(d.name)
        if before_year is not None and year >= before_year:
            continue
        found.append((year, d.name, d))
    found.sort(key=lambda t: (t[0], t[1]), reverse=True)
    return [d for _y, _n, d in found]


def event_series_list(root: Path | None = None) -> list[tuple[str, str, int]]:
    """Every series under `root` as (series, name, editions), by name. The name
    is the newest edition's folder name without its dates and year; a folder
    that names no year is no edition."""
    root = playlist_dir() if root is None else root
    if not root.is_dir():
        return []
    newest: dict[str, tuple[int, str]] = {}
    count: dict[str, int] = defaultdict(int)
    for d in root.iterdir():
        year = edition_year(d.name) if d.is_dir() else 0
        series = event_series(d.name) if year else ""
        if not series:
            continue
        count[series] += 1
        if (year, d.name) > newest.get(series, (0, "")):
            newest[series] = (year, d.name)
    out = []
    for series, (_year, folder) in newest.items():
        name = MERGED_NAMES.get(series) or YEAR_RE.sub(' ', DATE_RE.sub(' ', folder))
        out.append((series, ' '.join(name.split()), count[series]))
    out.sort(key=lambda t: t[1].lower())
    return out


def edition_lists(spec: CompetitionSpec, edition: Path) -> list[Path]:
    """The lists of one edition that were this competition."""
    out = []
    for m3u in playlist_files(edition):
        if is_superseded_playlist(m3u) or is_side_list(m3u.stem):
            continue
        if competition_matches_file(spec, m3u):
            out.append(m3u)
    return out


def _read_entries(m3u: Path, resolve) -> list:
    try:
        lines = split_playlist_lines(read_playlist_text(m3u)[0])
    except Exception as exc:
        # The plan goes on without it, but not without a trace of why.
        log.warning("📜 A past list could not be read, planning without it\n"
                    "list: %s\n"
                    "error: %s", m3u, exc)
        return []
    out = []
    for line in lines:
        line = line.strip()
        if line and not line.startswith('#'):
            e = resolve(line)
            if e is not None:
                out.append(e)
    return out


def _slice_per_dance(entries, spec: CompetitionSpec, n_rounds: int) -> list[dict]:
    """A plain list, cut round by round from the back — per dance, so a spare
    title only moves its own dance. Earlier titles than the rounds need fall
    into the first round."""
    rounds: list[dict] = [defaultdict(list) for _ in range(n_rounds)]
    by_dance: dict[str, list] = defaultdict(list)
    for e in entries:
        if e.dance in spec.dances:
            by_dance[e.dance].append(e)
    for dance, titles in by_dance.items():
        end = len(titles)
        for r in range(n_rounds - 1, -1, -1):
            take = spec.heats[r] if r > 0 else end
            start = max(0, end - take)
            rounds[r][dance].extend(titles[start:end])
            end = start
            if end <= 0:
                break
    return rounds


def event_round_history(lib, spec: CompetitionSpec,
                        editions: list[Path]) -> list[dict[str, list]]:
    """What the given editions played for `spec`, per round of `spec.heats`.

    One {dance: [(entry, source), …]} per round, the editions in the order
    given (newest first from `past_editions`), each title with the
    'Edition / list' it came from. Round-tagged lists (VR/ZR/ER in the name)
    are aligned from the final upward; plain ones are cut per dance from the
    back. Dances the competition does not dance are left out."""
    n_rounds = len(spec.heats)
    out: list[dict[str, list]] = [defaultdict(list) for _ in range(n_rounds)]
    resolve = lib.line_resolver()
    for edition in editions:
        tagged: dict[int, list] = defaultdict(list)
        for m3u in edition_lists(spec, edition):
            entries = _read_entries(m3u, resolve)
            source = f"{edition.name} / {m3u.stem}"
            stages = round_stages_in_name(m3u.stem)
            if stages:
                for st in stages:
                    tagged[st].extend((e, source) for e in entries)
                continue
            for r, per_dance in enumerate(_slice_per_dance(entries, spec, n_rounds)):
                for dance, titles in per_dance.items():
                    out[r][dance].extend((e, source) for e in titles)
        present = sorted(tagged, reverse=True)          # final-most first
        for rank, st in enumerate(present):
            r = max(0, n_rounds - 1 - rank)
            for e, source in tagged[st]:
                if e.dance in spec.dances:
                    out[r][e.dance].append((e, source))
    return [dict(r) for r in out]


# ── Three variants of a day ───────────────────────────────────────────────────
# Every slot of a competition comes from one of four sources, the tiers:
#   event — what this event played for this competition in earlier years
#   class — what other events played for the same competition class
#   new   — titles that came into the archive lately and were never played
#           at the class, the ones that sound most like those first
#   rare  — titles the class has hardly heard (RARE_MAX_PLAYS), the new ones
#           among them, in the same order
# and, only when all of them run dry, from the rest of the class-valid library.
TIERS = ("event", "class", "new", "rare")

# How much of each tier a variant aims for. "Like last year" takes all of last
# year it can and fills only the slots last year did not have — the reference
# the others are compared with. It offers a replacement for each of its titles
# but puts none in. "Last year, renewed" starts the same, then swaps some of
# last year's titles for new ones that sound like them (RENEW_SHARE) and
# offers a replacement for each title it kept.
PROFILES: dict[str, dict[str, float]] = {
    "like_last_year": {"event": 1.0, "class": 0.0, "new": 0.0, "rare": 0.0},
    "last_year_renewed": {"event": 1.0, "class": 0.0, "new": 0.0, "rare": 0.0},
    "proven_fresh": {"event": 0.5, "class": 0.3, "new": 0.2, "rare": 0.0},
    "variety": {"event": 0.25, "class": 0.45, "new": 0.3, "rare": 0.0},
}
PROFILE_ORDER = ("like_last_year", "last_year_renewed", "proven_fresh", "variety")
PROFILE_NAMES = {"like_last_year": "Like last year",
                 "last_year_renewed": "Last year, renewed",
                 "proven_fresh": "Proven + fresh",
                 "variety": "Variety"}
SUGGESTS_REPLACEMENTS = {"like_last_year", "last_year_renewed"}
# These swap up to this share of a competition's event titles for a new title
# that sounds like that very one (its `anchor`) — the ones the class played
# least first, so the favourites stay. Marcel: keep Grade and Gratitude and
# replace the second waltz from last year.
RENEWS = {"last_year_renewed"}
RENEW_SHARE = 0.30


def profile_quota(profile: str, new_share: float | None = None,
                  rare_share: float | None = None) -> dict[str, float]:
    """The tier shares of a profile, with `new_share` of new and `rare_share`
    of rarely played titles if given — event and class share the rest in the
    profile's proportion. A profile that takes no new titles ("like last
    year") stays as it is."""
    quota = PROFILES[profile]
    if quota["new"] <= 0:
        return dict(quota)
    new = quota["new"] if new_share is None else new_share
    rare = quota["rare"] if rare_share is None else rare_share
    rest = quota["event"] + quota["class"]
    return {"event": (1 - new - rare) * quota["event"] / rest,
            "class": (1 - new - rare) * quota["class"] / rest,
            "new": new, "rare": rare}

# A later heat of a round chooses among this many free titles of its tier the
# one that sounds most like the first heat's title of the dance.
HEAT_LIKE_WINDOW = 10

# A new title that sounds at least this much like an event or class title is
# that title's stand-in (its `anchor`) — "like last year" offers it first.
NEW_MIN_SIM = 0.80
# Event and class titles per dance whose timbre neighbours are looked up.
NEW_ANCHORS = 12
# A rarely played title, of any age, was played at most this often at the
# class — Marcel: 0–2 times, and the new titles belong to it too.
RARE_MAX_PLAYS = 2

STD_DANCES = set(DEFAULT_DANCES['Standard']['S'])


@dataclass
class Pick:
    entry: MusicEntry
    tier: str    # one of TIERS, or 'library'
    source: str  # 'Edition / list', the class lists, or what it sounds like
    anchor: MusicEntry | None = None     # a new title: the title it sounds like
    suggestion: Pick | None = None     # a replacement offered, not applied
    why: str = ""                        # the AI's reason, when it chose this
    like_heat: str = ""                  # a later heat: what it sounds like in the first
    replaces: Pick | None = None       # the title of last year it stands in for


@dataclass
class EventCandidates:
    """Everything one competition may draw from, gathered once for all variants."""
    spec: CompetitionSpec
    rounds: list[RoundConfig]
    event: list[dict[str, list[Pick]]]   # per round: dance → picks
    klass: list[dict[str, list[Pick]]]   # per round: dance → picks
    new: dict[str, list[Pick]]           # dance → picks, most similar first
    library: dict[str, list[Pick]]       # dance → picks, most played first
    own: set[str]                        # paths in this competition's event history
    rare: dict[str, list[Pick]] = field(default_factory=dict)   # like `new`
    sound: SoundAlike | None = None      # the `SoundAlike` a round's heats match by


@dataclass
class RefusedSwap:
    """A title the AI wanted in a slot and did not get, kept for the last word."""
    round: str
    heat: int      # index into the round's heats
    dance: int     # index into the competition's dances
    pick: Pick     # the title, with the AI's why
    reason: str    # why it did not go in


@dataclass
class PlannedCompetition:
    spec: CompetitionSpec
    rounds: list[RoundConfig]
    grid: dict[str, list[list[Pick | None]]]   # round → heats → one pick per dance
    notes: str = ""                            # what the AI changed, in a sentence
    refused: list[RefusedSwap] = field(default_factory=list)

    def playlist(self) -> dict[str, list[list]]:
        """The grid as the {round: [[entry per dance] per heat]} a deck loads."""
        return {name: [[p.entry if p else None for p in heat] for heat in heats]
                for name, heats in self.grid.items()}


def _dance_style(spec: CompetitionSpec, dance: str) -> str:
    """The style a dance is checked in — a mixed programme (J&J) per dance."""
    if spec.style:
        return spec.style
    return 'Standard' if dance in STD_DANCES else 'Latin'


def _dedup(picks: list[Pick]) -> list[Pick]:
    seen: set[str] = set()
    out = []
    for p in picks:
        path = str(p.entry.path)
        if path not in seen:
            seen.add(path)
            out.append(p)
    return out


VIEW_TEXT = {"timbre": "timbre top %d %%", "groove": "groove top %d %%",
              "melody": "melody top %d %%", "mert": "MERT top %d %%"}


def sounds_alike_text(views: dict) -> str:
    """'timbre top 3 %, groove top 10 %, …' — where a title sits among its
    dance in each view of `SoundAlike`."""
    return ", ".join(i18n.t(VIEW_TEXT[v]) % max(1, round((1 - s) * 100))
                     for v, s in views.items() if v in VIEW_TEXT)


def _sounds_like(similar, source: str, anchor, e, sim: float) -> str:
    views = similar.views(anchor, e) if hasattr(similar, "views") else {}
    if views:
        return (i18n.t("%s, sounds like %s (%s)")
                % (source, anchor.title, sounds_alike_text(views)))
    return i18n.t("%s, sounds like %s (%d%%)") % (source, anchor.title, round(sim * 100))


def _original_index(entries) -> tuple[dict, dict]:
    """The library's songs that are no version, by full song key and by the
    keys of their dash parts — what `_original_of` looks a version up in."""
    full: dict[str, list] = {}
    parts: dict[str, list] = {}
    for e in entries:
        if is_version(e.path.name):
            continue
        keys = song_title_keys(e.path.name)
        if keys:
            full.setdefault(keys[0], []).append(e)
            for k in keys[1:]:
                parts.setdefault(k, []).append(e)
    return full, parts


def _original_of(e, index: tuple[dict, dict], cls):
    """The song a remix or cover `e` is a version of, the one played most at
    the class — None when `e` is no version or its song is not in the
    library. Marcel: a remix keeps its own plays, it is only pointed out.
    Full keys match full keys and dash parts, a dash part only a full key:
    two dash parts alike are mostly the same artist, not the same song."""
    base = version_base_keys(e.path.name)
    if not base:
        return None
    full, parts = index
    found = (full.get(base[0], []) + parts.get(base[0], [])
             + [o for k in base[1:] for o in full.get(k, [])])
    return max((o for o in found if o is not e),
               key=lambda o: class_popularity(o, cls), default=None)


def _add_tier_picks(new, rare, d, best, tiers, cls, similar, originals):
    """Dance `d`'s new and rare picks, the most alike first, each saying why."""
    new[d], rare[d] = [], []
    for sim, e, anchor in sorted(best.values(), key=lambda t: t[0], reverse=True):
        for tier in sorted(tiers[str(e.path)]):
            if tier == "new":
                source = (i18n.t("in the archive since %s")
                          % time.strftime("%m/%Y", time.localtime(e.added)))
            else:
                plays = class_popularity(e, cls)
                source = (i18n.t("played %d× at the class") % plays if plays
                          else i18n.t("never played at the class"))
            if anchor is not None:
                source = _sounds_like(similar, source, anchor, e, sim)
            song = _original_of(e, originals, cls)
            if song is not None:
                name = f"{song.title} ({song.dance})" if song.dance else song.title
                song_plays = class_popularity(song, cls)
                source += ", " + (
                    i18n.t("a version of %s, played %d× at the class")
                    % (name, song_plays) if song_plays
                    else i18n.t("a version of %s, never played at the class")
                    % name)
            (new if tier == "new" else rare)[d].append(
                Pick(e, tier, source, anchor if sim >= NEW_MIN_SIM else None))


def gather_candidates(lib, spec: CompetitionSpec, editions: list[Path], *,
                      similar=None, use_class: bool = True) -> EventCandidates:
    """The event, class, new, rare and library candidates of one competition.

    Event titles are trusted as they were played. Class, new, rare and library
    titles must fit the class (tempo, class tag, style folder). A new title
    is new in the library (`is_new_title`) and was never played at this
    class; a rare one, new or not, was played there at most RARE_MAX_PLAYS
    times, on none of the lists gathered here. Both are sorted by how much
    they sound like the event or class titles of their dance (`similar`, by
    default timbre and groove agreeing — `SoundAlike`), and a remix or cover among them
    says whose version it is (`_original_of`). Without
    `use_class` the other events' lists of the class are left out."""
    similar = similar or SoundAlike(lib)
    cls = spec.dance_class
    dances = spec.dances
    fits = {d: class_warmup_pool(lib.entries, _dance_style(spec, d), d, cls)
             for d in dances}
    valid = {d: {str(e.path) for e in fits[d]} for d in dances}

    history = event_round_history(lib, spec, editions)
    event = [{d: _dedup([Pick(e, "event", src) for e, src in rnd.get(d, [])])
              for d in dances} for rnd in history]
    own = {str(p.entry.path) for rnd in event for picks in rnd.values()
           for p in picks}

    def most_played(entries):
        return sorted(entries, key=lambda e: effective_popularity(e, cls),
                      reverse=True)

    if use_class:
        _all, pools, _n, sources = lib.past_competition_round_pools(
            spec, spec.heats, len(dances))
    else:
        pools = [[] for _ in spec.heats]
    klass = []
    for r, pool in enumerate(pools):
        per: dict[str, list[Pick]] = {d: [] for d in dances}
        for e in most_played(pool):
            path = str(e.path)
            if e.dance in per and path not in own and path in valid[e.dance]:
                labels = dict.fromkeys(sources[r].get(id(e), []))
                per[e.dance].append(Pick(e, "class", ", ".join(labels)))
        klass.append(per)

    new: dict[str, list[Pick]] = {}
    rare: dict[str, list[Pick]] = {}
    library: dict[str, list[Pick]] = {}
    originals = _original_index(lib.entries)
    for d in dances:
        known = _dedup([p for rnd in reversed(event) for p in rnd[d]]
                       + [p for rnd in reversed(klass) for p in rnd[d]])
        known_paths = {str(p.entry.path) for p in known}
        # Another copy of a song already played is neither new nor rare.
        known_songs = {k for p in known for k in song_use_keys(p.entry.path.name)}
        tiers: dict[str, set[str]] = {}     # path → {"new", "rare"}
        for e in fits[d]:
            path = str(e.path)
            if (path in own or path in known_paths
                    or known_songs.intersection(song_use_keys(e.path.name))):
                continue
            plays = class_popularity(e, cls)
            if plays <= RARE_MAX_PLAYS:
                tiers[path] = {"rare"}
                if plays == 0 and is_new_title(e):
                    tiers[path].add("new")
        best: dict[str, tuple] = {str(e.path): (0.0, e, None)
                                  for e in fits[d] if str(e.path) in tiers}
        for a in known[:NEW_ANCHORS]:
            for sim, e in similar(a.entry, n=len(fits[d]) + 1, same_dance=True):
                path = str(e.path)
                if path in tiers and sim > best[path][0]:
                    best[path] = (sim, e, a.entry)
        _add_tier_picks(new, rare, d, best, tiers, cls, similar, originals)
        library[d] = [Pick(e, "library", "")
                      for e in most_played(fits[d])
                      if str(e.path) not in own]

    rounds = rounds_from_pattern("-".join(str(h) for h in spec.heats))
    return EventCandidates(spec, rounds, event, klass, new, library, own, rare,
                           similar if hasattr(similar, "agreement") else None)


# Which competition chooses first where two of the same day want a title.
# Marcel: S before A before B…, HGR S first, then Jug A, then SEN I S and on
# with age — younger groups first, so HGR A is third. One class step weighs as
# much as one senior age step; the youth's top class (A) counts as S.
CLASS_STEP = {"S": 0, "A": 1, "B": 2, "C": 3, "D": 4}
YOUTH_GROUPS = ("U21", "YOUTH", "JUN", "KIN")
# The numeral either stands apart ("SEN II", "SENI II", "SEN_II_S") or is glued
# on ("SENIII"); tried in that order, so the letters before a separate numeral
# never eat an I of a glued one. The end is no letter or digit, "_" included.
SENIOR_RE = re.compile(r'\b(?:SEN|MAS)(?:[A-Z]*[\s_]+(IV|V|I{1,3})|(IV|V|I{1,3}))'
                       r'(?![A-Z0-9])', re.IGNORECASE)
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}


def senior_age(found: re.Match) -> str:
    """The age numeral of a SENIOR_RE match, upper case."""
    return (found.group(1) or found.group(2)).upper()


def competition_rank(spec: CompetitionSpec) -> tuple:
    """Sort key: the competition that matters most first. J&J comes last.
    Tolerates the schedule's 'SENI I S' spelling of SEN I S."""
    cats = comp_categories(spec.label)
    if "JJ" in cats:
        return (1, 0, 0)
    step = CLASS_STEP.get(spec.dance_class, len(CLASS_STEP))
    senior = SENIOR_RE.search(spec.label)
    age: float
    if senior:
        age, group = ROMAN[senior_age(senior)], 1 + len(YOUTH_GROUPS)
    elif "HGR" in cats and re.search(r'\bII\b', spec.label):
        age, group = 0.5, 0                       # HGR II: between HGR and SEN I
    elif youth := [g for g in YOUTH_GROUPS if g in cats]:
        age, group, step = 0, 1 + YOUTH_GROUPS.index(youth[0]), max(step - 1, 0)
    else:
        age, group = 0, 0                         # HGR, or no group named
    return (0, step + age, group)


def _candidate(c, n, free, tier: str, r: int, d: str, anchor=None) -> Pick | None:
    """The next free title of `tier` for round `r`, dance `d`; a later heat
    takes the one sounding most like its first heat's `anchor`."""
    if tier in ("event", "class"):
        per_round = c.event if tier == "event" else c.klass
        order = sorted(range(n), key=lambda x: (abs(x - r), -x))
        pools = [per_round[x].get(d, []) for x in order]
    else:
        pools = [{"new": c.new, "rare": c.rare}.get(tier, c.library).get(d, [])]
    window = (1 if anchor is None or c.sound is None or tier == "event"
              else HEAT_LIKE_WINDOW)
    found = []
    for pool in pools:
        for p in pool:
            if free(p, r):
                found.append(p)
                if len(found) >= window:
                    break
        if len(found) >= window:
            break
    sound = c.sound
    if len(found) <= 1 or sound is None or anchor is None:
        return found[0] if found else None
    best = max(found, key=lambda p: sound.agreement(anchor.entry, p.entry))
    views = (sound.views(anchor.entry, best.entry)
             if hasattr(sound, "views") else {})
    return replace(best, like_heat=(
        i18n.t("sounds like '%s' of the first heat (%s)")
        % (anchor.entry.title, sounds_alike_text(views)) if views
        else i18n.t("sounds like '%s' of the first heat") % anchor.entry.title))


def _renew_event_titles(c, grid, n, dances, free, used_round, placed, used_day):
    """RENEWS: swap the least played event titles for a new one sounding like each."""
    cls = c.spec.dance_class
    kept = [(r, heat, j, pick) for r in range(n - 1, -1, -1)
            for heat in grid[c.rounds[r].name]
            for j, pick in enumerate(heat)
            if pick is not None and pick.tier == "event"]
    budget = int(RENEW_SHARE * len(kept))
    for r, heat, j, pick in sorted(
            kept, key=lambda s: class_popularity(s[3].entry, cls)):
        if budget <= 0:
            break
        twin = next((p for p in c.new.get(dances[j], [])
                     if p.anchor is pick.entry and free(p, r)
                     and str(p.entry.path) not in placed), None)
        if twin is None:
            continue
        path = str(twin.entry.path)
        used_round[r].add(path)
        placed.add(path)
        if twin.entry.dance not in ALLOW_REPEAT:
            used_day.add(path)
        heat[j] = replace(twin, replaces=pick)
        # The title it took out plays nowhere now - a later competition whose
        # history holds it may have it. (A repeating dance can still sit in
        # another round, so `placed` keeps it.)
        gone = str(pick.entry.path)
        used_round[r].discard(gone)
        if pick.entry.dance not in ALLOW_REPEAT:
            used_day.discard(gone)
            placed.discard(gone)
        budget -= 1


def _suggest_replacements(c, grid, n, dances, replacement, offered):
    """SUGGESTS_REPLACEMENTS: give every event title left its suggestion."""
    for r in range(n - 1, -1, -1):          # the final's first
        for heat in grid[c.rounds[r].name]:
            for j, pick in enumerate(heat):
                if pick is None or pick.tier != "event":
                    continue
                alt = replacement(pick, r, dances[j])
                if alt is not None:
                    offered.add(str(alt.entry.path))
                    heat[j] = replace(pick, suggestion=alt)


def _choosing_order(cands_list):
    """The competitions by `competition_rank`, and which one each event title is
    reserved for: the first in that order whose history holds it."""
    order = sorted(range(len(cands_list)),
                   key=lambda i: (competition_rank(cands_list[i].spec), i))
    reserved: dict[str, int] = {}
    for i in order:
        for path in cands_list[i].own:
            reserved.setdefault(path, i)
    return order, reserved


def _replacement(c, n, free, placed, pick: Pick, r: int, d: str) -> Pick | None:
    """A free new title sounding like `pick`, else any new or class title."""
    own_sound = [p for p in c.new.get(d, []) if p.anchor is pick.entry]
    order = sorted(range(n), key=lambda x: (abs(x - r), -x))
    for p in (own_sound + c.new.get(d, [])
              + [p for x in order for p in c.klass[x].get(d, [])]):
        if free(p, r) and str(p.entry.path) not in placed:
            return p
    return None


def plan_variant(cands_list: list[EventCandidates],
                 profile: str, *,
                 new_share: float | None = None,
                 rare_share: float | None = None) -> list[PlannedCompetition]:
    """One variant of the whole day, the competitions in the order given.
    They choose by `competition_rank`: the most important takes its titles
    first, whatever time of the day it runs.

    Slots fill final first, heat by heat, dance by dance. Each takes the tier
    furthest behind its share in `PROFILES[profile]` that still has a free
    title — the same round first, then the dance's other rounds — and falls
    back to the other tiers, then the library, when none has. A later heat
    of a round takes, among the tier's next `HEAT_LIKE_WINDOW` free titles,
    the one that sounds most like the first heat's (`EventCandidates.sound`);
    the event's own titles stay as they were played. No title plays
    twice in the day (Paso Doble only not twice in a round), and a title in
    one competition's event history is not given to another as a class, new
    or library title. A profile of RENEWS then swaps up to RENEW_SHARE of the
    event titles, the least played at the class first, for a new title that
    sounds like that very one; the new one `replaces` it. In a profile of
    SUGGESTS_REPLACEMENTS every event title left carries a `suggestion`:
    preferably a new title that sounds like it, else a class title — each
    offered once and played nowhere else that day.
    `new_share` and `rare_share` override the profile's share of new and
    rarely played titles (`profile_quota`)."""
    order, reserved = _choosing_order(cands_list)
    day = _DayPlan(profile, profile_quota(profile, new_share, rare_share), reserved)
    out: list[PlannedCompetition | None] = [None] * len(cands_list)
    for i in order:
        out[i] = _CompetitionFill(cands_list[i], i, day).plan()
    return cast(list[PlannedCompetition], out)  # `order` holds every index


@dataclass
class _DayPlan:
    """The variant being planned, and what its competitions have used so far."""
    profile: str
    quota: dict[str, float]
    reserved: dict[str, int]     # event path → the competition it is kept for
    used_day: set[str] = field(default_factory=set)
    placed: set[str] = field(default_factory=set)     # every path in a grid today, Paso Doble too
    offered: set[str] = field(default_factory=set)    # every path suggested as a replacement

    def tiers_behind(self, counts: dict[str, int], k: int) -> list[str]:
        """The tiers to try for the `k`-th slot: the active ones furthest behind
        their share first, then the tiers the profile gives no share."""
        active = [t for t in TIERS if self.quota[t] > 0]
        behind = sorted(active, key=lambda t: (
            -(self.quota[t] * k - counts[t]), TIERS.index(t)))
        return behind + [t for t in TIERS if t not in active]


class _CompetitionFill:
    """Fills one competition's grid for `plan_variant`, slot by slot."""

    def __init__(self, cands: EventCandidates, index: int, day: _DayPlan):
        self.cands = cands
        self.index = index
        self.day = day
        self.n_rounds = len(cands.rounds)
        self.grid: dict[str, list[list[Pick | None]]] = {
            rc.name: [[None] * len(cands.spec.dances) for _ in range(rc.heats)] for rc in cands.rounds}
        self.counts: dict[str, int] = dict.fromkeys(TIERS, 0)
        self.used_round: list[set[str]] = [set() for _ in range(self.n_rounds)]

    def plan(self) -> PlannedCompetition:
        cands, day = self.cands, self.day
        for k, (r, h, j, d) in enumerate(_slots(cands), 1):
            name = cands.rounds[r].name
            pick = self._pick_for(k, r, d, self.grid[name][0][j] if h else None)
            if pick is not None:
                self._place(pick, r)
                self.grid[name][h][j] = pick
        if day.profile in RENEWS:
            _renew_event_titles(cands, self.grid, self.n_rounds, cands.spec.dances, self._free,
                                self.used_round, day.placed, day.used_day)
        if day.profile in SUGGESTS_REPLACEMENTS:
            _suggest_replacements(cands, self.grid, self.n_rounds, cands.spec.dances,
                                  self._replacement, day.offered)
        return PlannedCompetition(cands.spec, cands.rounds, self.grid)

    def _pick_for(self, k: int, r: int, d: str, anchor) -> Pick | None:
        """The tier furthest behind that has a free title, else the library."""
        for t in self.day.tiers_behind(self.counts, k):
            pick = _candidate(self.cands, self.n_rounds, self._free, t, r, d, anchor)
            if pick is not None:
                self.counts[t] += 1
                return pick
        return _candidate(self.cands, self.n_rounds, self._free, "library", r, d)

    def _place(self, pick: Pick, r: int) -> None:
        path = str(pick.entry.path)
        self.used_round[r].add(path)
        self.day.placed.add(path)
        if pick.entry.dance not in ALLOW_REPEAT:
            self.day.used_day.add(path)

    def _free(self, p: Pick, r: int) -> bool:
        path = str(p.entry.path)
        if path in self.used_round[r]:
            return False
        if p.entry.dance not in ALLOW_REPEAT and path in self.day.used_day:
            return False
        if path in self.day.offered:
            return False
        return p.tier == "event" or self.day.reserved.get(path, self.index) == self.index

    def _replacement(self, pick: Pick, r: int, d: str) -> Pick | None:
        return _replacement(self.cands, self.n_rounds, self._free, self.day.placed, pick, r, d)


def _slots(c: EventCandidates) -> Iterator[tuple[int, int, int, str]]:
    """Every slot of a competition as (round, heat, dance index, dance): the
    final first, then heat by heat, dance by dance."""
    for r in range(len(c.rounds) - 1, -1, -1):
        for h, (j, d) in product(range(c.rounds[r].heats), enumerate(c.spec.dances)):
            yield r, h, j, d
