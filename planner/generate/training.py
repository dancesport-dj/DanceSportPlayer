"""Practice playlists for one class and competition training: the
class- and style-scoped pools, and the rounds and heats of a
training run picked so a heat does not repeat a sound.

Split off planner.generate.warmup, whose pools and style test it uses.
"""
import random
from collections import deque
from dataclasses import dataclass
from types import ModuleType

from planner.generate.scoring import effective_popularity, is_new_title, prefer_late_rounds
from planner.generate.warmup import entry_in_style, one_per_song
from planner.models import BELOW_TEMPO_EXT, DEFAULT_DANCES, TEMPO_RANGES, MusicEntry, is_non_turnier, round_half_up
from planner.music.similarity import timbre_similarity


def class_warmup_pool(entries, style, dance, dance_class, *,
                      relax=True) -> list[MusicEntry]:
    """TSO-conform, class- and style-scoped candidate list for one dance of a
    tournament-class warm-up. Uses the competition pool's tempo/class/style
    filters, but its class filter is hard: a title tagged for other classes
    stays out even when no title of the dance fits, where the suggester falls
    back to the unfiltered pool rather than leave a slot blank. `relax` keeps the slight pitch-up margin (BELOW_TEMPO_EXT, e.g.
    T30 Tango) the normal playlist also allows. rb23 stays out."""
    lo, hi = TEMPO_RANGES.get(dance, {}).get(dance_class, (20, 70))
    ext = BELOW_TEMPO_EXT.get(dance, 0) if relax else 0
    out = []
    for e in entries:
        if getattr(e, 'is_xmas', False) or is_non_turnier(e):
            continue
        if getattr(e, 'dance', None) != dance:
            continue
        if not entry_in_style(e, style):
            continue
        bpm = getattr(e, 'bpm', None)
        if bpm is not None and not ((lo - ext) <= bpm <= hi):
            continue
        cok = getattr(e, 'classes_ok', None)
        if cok and dance_class not in cok:
            continue
        out.append(e)
    return out


def build_class_warmup(entries, style, dance_class, *, max_tracks=200,
                       fresh_ratio=0.25, relax=True,
                       progress_cb=None, twins=None, rng: random.Random | ModuleType = random) -> list[MusicEntry]:
    """Warm-up playlist for ONE tournament class (e.g. Latin 'S'): the class's
    dances (DEFAULT_DANCES[style][dance_class]) repeated round-robin —
    SA, CC, RB, PD, JI, SA, CC, … — each track used once, every track TSO-conform.

    `fresh_ratio` (0..1) is the share of slots that should lean FRESH. Each dance
    keeps ONE queue ordered by class-weighted popularity (most-played first); a
    proven-leaning slot takes the popular FRONT, a fresh-leaning slot the
    least-played BACK. So fresh_ratio≈1.0 really does pull in the never/barely-
    played tracks (and falls back through the rest from least to most popular when
    the truly-fresh ones run out) instead of just topping up the favourites — the
    old hard proven/fresh split capped "fresh" at however few pop<5 tracks existed.
    Stops at `max_tracks` or when the pools run dry. `progress_cb(done, total)` is
    called as slots fill. A song is on the list once: a second recording with
    the same title, or a Chroma twin (`twins`), is left out.
    """
    dances = DEFAULT_DANCES.get(style, {}).get(dance_class)
    if not dances:
        return []
    fresh_ratio = max(0.0, min(1.0, float(fresh_ratio)))

    # One queue per dance, ordered by class-weighted popularity DESC (with a little
    # jitter so two runs aren't byte-identical). Proven picks come off the left
    # (most-played), fresh picks off the right (least-played / never used).
    queues: dict[str, deque] = {}
    seen: set = set()
    for d in dances:
        pool = class_warmup_pool(entries, style, d, dance_class, relax=relax)
        pool.sort(key=lambda e: (effective_popularity(e, dance_class),
                                 rng.random()), reverse=True)
        queues[d] = deque(one_per_song(pool, seen, twins))

    avail_total = sum(len(q) for q in queues.values())
    total = min(int(max_tracks), avail_total)
    if total <= 0:
        if progress_cb:
            progress_cb(0, 0)
        return []

    result: list = []
    guard = total * 4 + 50
    while len(result) < total and guard > 0:
        guard -= 1
        progressed = False
        for d in dances:
            if len(result) >= total:
                break
            q = queues[d]
            if not q:
                continue
            # Fresh-leaning slot → least-played end; otherwise → most-played end.
            pick = q.pop() if rng.random() < fresh_ratio else q.popleft()
            result.append(pick)
            progressed = True
            if progress_cb:
                progress_cb(len(result), total)
        if not progressed:
            break
    if progress_cb:
        progress_cb(len(result), total)
    return result


def competition_rounds(heats, rounds, final_heats):
    """The heats of each round, as [(name, heats)]: `rounds` rounds of `heats`
    heats, the last of them the final with `final_heats`. The names are the
    German ones the screen translates ('Runde 1', 'Finale')."""
    rounds = max(1, int(rounds))
    plan = [(f"Runde {i}", max(1, int(heats))) for i in range(1, rounds)]
    plan.append(("Finale", max(1, int(final_heats))))
    return plan


def competition_plan(dances, heats, rounds, final_heats, built):
    """How `built` tracks of a competition training list fall into its rounds,
    as [(name, heats, songs)] — a pool that ran dry cuts the plan on the last
    whole heat. The heats there are go to the Finale first, then to the rounds
    before it from the latest back, as a smaller competition has fewer rounds,
    never no final."""
    per_heat = len(dances)
    left = built // per_heat if per_heat else 0
    plan = []
    for name, n in reversed(competition_rounds(heats, rounds, final_heats)):
        n = min(n, left)
        if n:
            plan.append((name, n, n * per_heat))
        left -= n
    return plan[::-1]


@dataclass(frozen=True)
class CompetitionTraining:
    """What a competition training is: the class and its dances, the heat
    plan (`rounds` rounds of `heats` heats, a final of `final_heats`), and how
    its titles are picked. The competition page of the 🤸 dialog, field for
    field (see build_competition_training)."""
    style: str
    dance_class: str
    dances: list[str]
    heats: int
    rounds: int = 2
    final_heats: int = 1
    relax: bool = True
    use_timbre: bool = True
    fresh_ratio: float = 0.0
    fresh_mode: str = "fresh"


def build_competition_training(entries, training: CompetitionTraining, *,
                               progress_cb=None, twins=None, rng: random.Random | ModuleType = random) -> list[MusicEntry]:
    """Training list shaped like a competition: `rounds` rounds of `heats`
    heats each, the last round being the final with `final_heats`. One heat is
    one pass through `dances` with a track each, so 6 dances in a round of 3
    heats and a final of 1 heat is 24 tracks. Every pick is TSO-conform for the
    class, each track is used once and the most-played come first. A dance
    whose pool runs dry ends the list on the last whole heat.

    Inside a round the heats of one dance are played together, as at a
    competition: SA SA SA CC CC CC … for three heats, not SA CC SA CC SA CC.

    The heats of a dance in a round sound alike (`use_timbre`: the first
    track is the anchor, the rest are its nearest by timbre). The final, and
    the semifinal from three rounds on, prefer the titles played in that
    round before (`prefer_late_rounds`); they are filled first so the earlier
    rounds do not take those titles. `fresh_ratio` (0..1) is the share of the
    heats in the earlier rounds that go to the least-played titles instead:
    with `fresh_mode` "fresh" only new ones (at most two years in the
    library), with "rarely" any age.

    A song is on the list once, whoever recorded it: a second file with the
    same title, or one of the `twins` (planner.music.chroma_twins), is left out."""
    t = training
    style, dance_class, dances, relax = t.style, t.dance_class, t.dances, t.relax
    heats, rounds, final_heats = t.heats, t.rounds, t.final_heats
    full = competition_rounds(heats, rounds, final_heats)
    wanted = sum(n for _name, n in full)
    queues: dict[str, deque] = {}
    seen: set = set()
    for d in dances:
        pool = class_warmup_pool(entries, style, d, dance_class, relax=relax)
        pool.sort(key=lambda e: (effective_popularity(e, dance_class),
                                 rng.random()), reverse=True)
        queues[d] = deque(one_per_song(pool, seen, twins))
    # Whole heats only: the shortest pool decides how many can be filled.
    wanted = min([wanted] + [len(q) for q in queues.values()]) if queues else 0
    total = wanted * len(queues)
    plan = competition_plan(dances, heats, rounds, final_heats, total)
    picked: dict[int, list] = {}
    done = 0
    # The tier by the round's name, not its place in a plan a dry pool cut:
    # the semifinal is the round before the Finale from three rounds on.
    tiers = {full[-1][0]: "final"}
    if len(full) >= 3:
        tiers[full[-2][0]] = "semi"
    tier_of = [tiers.get(name, "early") for name, _n, _songs in plan]
    # The semifinal first, as the planner does: each asks for its own history
    # before the other's, and the final must not find its shelf emptied.
    late = [i for t in ("semi", "final") for i, x in enumerate(tier_of) if x == t]
    order = late + [i for i in reversed(range(len(plan))) if i not in late]
    for i in order:
        tier = tier_of[i]
        round_tracks = []
        for d in dances:
            round_tracks += _pick_heats(queues[d], plan[i][1], tier, training)
            done += plan[i][1]
            if progress_cb:
                progress_cb(done, total)
        picked[i] = round_tracks
    result = [e for i in range(len(plan)) for e in picked[i]]
    if progress_cb:
        progress_cb(len(result), total)
    return result


TIMBRE_CANDIDATES = 80   # the most played tracks left that a heat compares


def _ranked_by_timbre(anchor, tracks: list) -> list:
    """`tracks` with the most alike to `anchor` first, as far as the timbre
    metric reaches (the first `TIMBRE_CANDIDATES`); the rest keep their order."""
    if anchor.features is None:
        return tracks
    near = tracks[:TIMBRE_CANDIDATES]
    sims = timbre_similarity(anchor.features, near)
    near = sorted(near, key=lambda e: -sims.get(str(e.path), 0.0))
    return near + tracks[TIMBRE_CANDIDATES:]


def _pick_heats(queue: deque, n: int, tier: str, training: CompetitionTraining) -> list:
    """The `n` tracks of one dance in one round, taken out of `queue` (the
    most-played first): the round's best title, then the ones that sound most
    like it. A final or semifinal picks from the titles played there before.
    An early round gives `fresh_ratio` (0..1) of its heats to the least-played
    titles instead, the nearest of those to the anchor."""
    use_timbre, fresh_mode = training.use_timbre, training.fresh_mode
    fresh = training.fresh_ratio
    pool = list(queue)
    cand = prefer_late_rounds(pool, tier)
    n_fresh = round_half_up(n * fresh) if tier == "early" else 0
    if n_fresh >= n:   # a full fresh share: not even the anchor is a known title
        young = [e for e in reversed(pool) if fresh_mode == "rarely" or is_new_title(e)]
        if young:
            first = young[0]
            rest = young[1:TIMBRE_CANDIDATES + 1]
            if n > 1 and use_timbre:
                rest = _ranked_by_timbre(first, rest)
            chosen = ([first] + rest)[:n]
            taken = {id(e) for e in chosen}
            chosen += [e for e in pool if id(e) not in taken][:n - len(chosen)]
            taken = {id(e) for e in chosen}
            queue.clear()
            queue.extend(e for e in pool if id(e) not in taken)
            return chosen
    if n > 1:
        n_fresh = min(n_fresh, n - 1)   # the anchor stays a title you know
    first, rest = cand[0], cand[1:]
    newest = []
    if n > 1 and n_fresh:
        tail = [e for e in reversed(pool) if e is not first
                and (fresh_mode == "rarely" or is_new_title(e))][:TIMBRE_CANDIDATES]
        if use_timbre:
            tail = _ranked_by_timbre(first, tail)
        newest = tail[:n_fresh]
        gone = {id(e) for e in newest}
        rest = [e for e in rest if id(e) not in gone]
    if n > 1 and use_timbre:
        rest = _ranked_by_timbre(first, rest)
    seen = {id(first)} | {id(e) for e in rest} | {id(e) for e in newest}
    more = rest + [e for e in pool if id(e) not in seen]
    chosen = [first] + newest + more[:n - 1 - len(newest)]
    taken = {id(e) for e in chosen}
    queue.clear()
    queue.extend(e for e in pool if id(e) not in taken)
    return chosen
