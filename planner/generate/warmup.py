"""Warm-up ('Eintanzen') playlist generator.

Extracted from dancesport_planner.py (logical split): the ETDS-style shuffled
practice-floor builder plus the 'Others' (social-dance) classification helpers.
Per-class practice and competition training are in planner.generate.training.
"""
import logging
import math
import random
import secrets
import statistics
from dataclasses import dataclass
from types import ModuleType, SimpleNamespace

from planner.dances import TOURNAMENT_ORDER, Dance
from planner.generate.round_pattern import (
    ROUND_PATTERN_DEFAULT,
    SOCIAL_TITLES_MIXED,
    opens_with_latin,
    parse_round_pattern,
    swap_sections,
)
from planner.models import (
    DANCE_NAMES,
    EXCLUDED_FOLDERS,
    RESERVED_STYLE_FOLDERS,
    STYLE_FOLDERS,
    MusicEntry,
    fold_text,
)
from planner.music.others_dance import others_dance_from_path, others_dance_of  # noqa: F401  (re-exported)
from planner.music.path_text import path_parts
from planner.music.song_titles import song_use_keys

log = logging.getLogger("dancesport.suggester")


def seeded_rng(what: str) -> random.Random:
    """A Random of its own for one build, its seed in the log, so a list
    someone reports can be built again (as PlaylistSuggester does)."""
    seed = secrets.randbits(32)
    log.info("🎲 Building a %s list\n"
             "seed: %s", what, seed)
    return random.Random(seed)

# ── Warm-up ("Eintanzen") playlist generator ────────────────────────────────
# A long shuffled practice-floor playlist (NOT competition rounds): dances are
# drawn in 3-dance rounds, alternating Latin / Standard, optionally interleaved
# with social "Modetanz" rounds. Ported in spirit from the Java TurnierCheck
# Analyzer.sortForEintanzen (ETDS party mode) — same constraints, restated
# without the global mutable state.
WARMUP_BALLROOM = ('LW', 'TG', 'WW', 'SF', 'QS')


WARMUP_LATIN = ('SA', 'CC', 'RB', 'PD', 'JI')


WARMUP_MODE = ('DISCOFOX', 'SALSA', 'BACHATA', 'WCS', 'KIZOMBA', 'FORRO')


def section_openers(section, size: int = 3) -> list[str]:
    """The first round of a section, fixed: the competition openers, as many
    as the round holds. A round of four or five also takes the Slow Foxtrot
    or the Samba; the Wiener Walzer and the Paso are left to their gates."""
    if section is WARMUP_LATIN:
        return ['SA', 'CC', 'RB', 'JI'] if size >= 4 else ['CC', 'RB', 'JI'][:size]
    return ['LW', 'TG', 'SF', 'QS'] if size >= 4 else ['LW', 'TG', 'QS'][:size]


# Competition running order, to optionally sort the dances inside a round.
WARMUP_ORDER = {d: i for i, d in enumerate(
    TOURNAMENT_ORDER + WARMUP_MODE + ('TANGOARG',))}


# ETDS appearance weights (Java getEtdsProbability) — each section sums to ~1.
ETDS_PROB = {
    'SA': 0.125, 'CC': 0.2375, 'RB': 0.4, 'PD': 0.025, 'JI': 0.2125,
    'LW': 0.4, 'TG': 0.2, 'WW': 0.05, 'SF': 0.15, 'QS': 0.2,
    'DISCOFOX': 0.5, 'SALSA': 0.1125, 'BACHATA': 0.1125,
    'WCS': 0.15, 'KIZOMBA': 0.075, 'FORRO': 0.05,
}


# Chance that a Latin round owes a Paso Doble while "late PD" is ticked.
# `ETDS_PROB` states a share of the section's TRACKS, so a round of three slots
# owes 3 × 0.025 of one. The three-round spacing then blackens the three rounds
# after every Paso, which would quietly take a quarter of that away again;
# q / (1 - 3q) hands those rounds back, so what comes out is the share the table
# states — about three Pasos in an evening's worth of Latin rounds.
PD_SLOT_SHARE = 3 * ETDS_PROB['PD']
PD_ROUND_RATE = PD_SLOT_SHARE / (1 - 3 * PD_SLOT_SHARE)


# Social-dance display label → code (accent-folded), to bucket library entries
# whose .dance is None but .other_genre names a Modetanz. Tango Argentino,
# Boogie Woogie and Line Dance come in the same way; they are dances, only not
# ones the warm-up builder rotates through.
WARMUP_OTHER_CODE = {fold_text(DANCE_NAMES[c]): c
                      for c in WARMUP_MODE + ('TANGOARG', 'BW', 'LD')}


# Dance code → German section header used to separate warm-up rounds in the list
# view (Standardrunde / Lateinrunde / Socialrunde), so the flat Eintanzen list
# reads as the alternating rounds it was actually built from.
WARMUP_SECTION_LABEL = {
    **dict.fromkeys(WARMUP_BALLROOM, 'Standardrunde'),
    **dict.fromkeys(WARMUP_LATIN, 'Lateinrunde'),
    **dict.fromkeys(WARMUP_MODE, 'Socialrunde'),
}


def warmup_section(entry) -> str | None:
    """Section base label an entry belongs to for warm-up round separators —
    'Standardrunde', 'Lateinrunde' or 'Socialrunde' — or None when its dance
    doesn't map to one of the warm-up sections."""
    code = warmup_code(entry)
    return WARMUP_SECTION_LABEL.get(code) if code is not None else None


def warmup_code(entry) -> str | None:
    """Dance code used to bucket an entry for the warm-up list: the competition
    code when present, else the social-genre code resolved from other_genre."""
    d = getattr(entry, 'dance', None)
    if d:
        return d
    og = getattr(entry, 'other_genre', None)
    if og:
        return WARMUP_OTHER_CODE.get(fold_text(og))
    return None


def warmup_rounds(entries, *, min_rounds: int = 0) -> list[tuple[str, list]]:
    """Cut a flat warm-up list into the rounds it was built from, numbered per
    section: 'Standardrunde 1', 'Lateinrunde 1', 'Standardrunde 2', …

    A new round starts when the section (Standard / Latin / Social) changes OR a
    dance repeats within the current one: an ETDS list alternates its sections,
    while a per-class list round-robins a single one (SA CC RB PD JI, SA CC RB …)
    so the repeat is what marks each fresh pass. A round opened by a track that
    belongs to no warm-up section is named ''.

    `min_rounds` asks whether the list reads as a warm-up / party list at all:
    set it and the result is [] unless there are at least that many rounds,
    every one of them is named and they hold rounds at all (see
    `_holds_real_rounds`) — so a caller can keep whatever it called the
    stretches before. Left at 0 the list is always cut, which is what the
    Eintanzen panel wants: it knows what it is holding."""
    rounds: list[tuple[str | None, list]] = []
    cur_section = None
    cur_codes: set = set()
    for e in entries:
        section = warmup_section(e)
        code = warmup_code(e)
        if (not rounds
                or (section and section != cur_section)
                or (code and code in cur_codes)):
            rounds.append((section, []))
            cur_codes = set()
        rounds[-1][1].append(e)
        if section:
            cur_section = section
        if code:
            cur_codes.add(code)

    counts: dict[str, int] = {}
    named: list[tuple[str, list]] = []
    for section, songs in rounds:
        if not section:
            named.append(("", songs))
            continue
        counts[section] = counts.get(section, 0) + 1
        named.append((f"{section} {counts[section]}", songs))

    if min_rounds and (len(named) < min_rounds
                       or not all(name for name, _ in named)
                       or not _holds_real_rounds(named)):
        return []
    return named


def _holds_real_rounds(named) -> bool:
    """True when at least half the Standard and Latin rounds hold two titles
    or more. The builder makes them three dances long and shrinks one only
    when a dance runs dry, near the end. A list sorted by dance cuts into one
    title per "round" instead (every title repeats the dance before it), and
    writing those as rounds is wrong (Marcel, 2026-12-02: "if you cant
    determine it correctly skip comments"). Social rounds are one title or two
    by design and say nothing either way."""
    core = [songs for name, songs in named
            if name.rsplit(' ', 1)[0] in ('Standardrunde', 'Lateinrunde')]
    return 2 * sum(1 for songs in core if len(songs) >= 2) >= len(core)


def warmup_leftover_start(entries) -> int:
    """Index of the first leftover of a party list, len(entries) when it has none.

    The builder alternates Standard and Latin until one of them runs dry; after
    that the other one plays round after round. Those rounds at the end are the
    leftovers. Read backwards from the end, the tail holds only one of the two
    sections. Its first round still follows the last round of the other section
    as it should, so the leftovers start at its second one. Social rounds don't
    count either way. A list cut short by max_tracks ends on at most one round
    of one section, so it has no leftovers."""
    core = ('Standardrunde', 'Lateinrunde')
    rounds = warmup_rounds(entries)
    starts, pos = [], 0
    for _name, songs in rounds:
        starts.append(pos)
        pos += len(songs)
    sections = [name.rsplit(' ', 1)[0] for name, _songs in rounds]
    if not all(c in sections for c in core):
        return len(entries)
    tail: list[int] = []   # the tail's core rounds, back to front
    for i in range(len(rounds) - 1, -1, -1):
        if sections[i] not in core:
            continue
        if tail and sections[i] != sections[tail[0]]:
            break
        tail.append(i)
    if len(tail) < 2:
        return len(entries)
    return starts[tail[-2]]


def warmup_swap_partner(entries, index, rng: random.Random | ModuleType = random, had=()) -> int | None:
    """Index of the title ↺ swaps entries[index] with on a party list, or None.

    Same dance only. A leftover (see warmup_leftover_start) the row has not
    had yet comes first; `had` are the titles the row held through earlier ↺
    clicks, its first one included. Once every leftover was there they did
    not suit: the pick is then at random among the leftovers and the bottom
    30% of the list together. With none of the dance that late, the last one
    there is: only the title that already is the dance's last has no partner."""
    code = warmup_code(entries[index])
    if not code:
        return None
    same = [i for i, e in enumerate(entries) if i != index and warmup_code(e) == code]
    leftovers = [i for i in same if i >= warmup_leftover_start(entries)]
    had_ids = {id(e) for e in had}
    fresh = [i for i in leftovers if id(entries[i]) not in had_ids]
    if fresh:
        return rng.choice(fresh)
    bottom = (7 * len(entries)) // 10
    pool = sorted(set(leftovers) | {i for i in same if i >= bottom})
    if pool:
        return rng.choice(pool)
    return same[-1] if same and same[-1] > index else None


def warmup_promote_candidates(entries, index) -> list[int]:
    """Indexes of the titles ↺ further up may swap entries[index] up with: every title of
    the same dance above it, top of the list first."""
    code = warmup_code(entries[index])
    if not code:
        return []
    return [i for i in range(index) if warmup_code(entries[i]) == code]


def reshuffle_warmup(entries, *, round_pattern=None, start_with_latin=None,
                     late_ww=True, late_pd=True) -> list[MusicEntry]:
    """🔀 The titles of a party list in a fresh order, as building it again would.

    The sections come from what the list holds, so no title drops out for want
    of a ticked box. `round_pattern` is the round order it was built with (the
    default when None). `start_with_latin` None keeps the section the list
    opens with, by swapping Standard and Latin in that order when they differ.
    Titles the builder can't place follow at the end, in their old order."""
    codes = [warmup_code(e) for e in entries]
    pattern = round_pattern or ROUND_PATTERN_DEFAULT
    if start_with_latin is None:
        first = next((c for c in codes if c in WARMUP_BALLROOM or c in WARMUP_LATIN), None)
        start_with_latin = first in WARMUP_LATIN
    if start_with_latin != opens_with_latin(pattern):
        pattern = swap_sections(pattern)
    order = build_warmup_playlist(entries, WarmupOptions(
        include_standard=any(c in WARMUP_BALLROOM for c in codes),
        include_latin=any(c in WARMUP_LATIN for c in codes),
        include_modetaenze=any(c in WARMUP_MODE for c in codes),
        round_pattern=pattern, late_ww=late_ww, late_pd=late_pd))
    placed = {id(e) for e in order}
    return order + [e for e in entries if id(e) not in placed]


def refresh_warmup_head(entries, head, fresh, rng: random.Random | ModuleType = random, *,
                        last_heard=lambda _e: None) -> tuple[list[MusicEntry], int]:
    """🔀 Refresh: `fresh` of the first `head` titles swapped for titles of the
    same dance from below `head`. Returns the new order and how many were
    swapped, fewer than asked when a dance runs out below.

    The guests should not know the new ones: a title never played comes up
    first (picked at random), then the one `last_heard` says played longest ago.

    Same dance only, so every round, the Standard / Latin alternation and the
    late WW / PD places of the head stay as they were. A swap, not a drop: the
    proven title goes down into its replacement's place and can come back on
    a later evening."""
    order = list(entries)
    supply = _tail_supply(order, head, rng, last_heard)
    positions = list(range(min(head, len(order))))
    rng.shuffle(positions)
    replaced = 0
    for i in positions:
        if replaced == fresh:
            break
        code = warmup_code(order[i])
        pool = supply.get(code) if code else None
        if pool:
            k = pool.pop()
            order[i], order[k] = order[k], order[i]
            replaced += 1
    return order, replaced


def _tail_supply(entries, head, rng, last_heard) -> dict[str, list[int]]:
    """The positions below `head`, per dance, the freshest LAST to pop from:
    the never played in a random order, before them the longest unheard."""
    supply: dict[str, list[int]] = {}
    for i in range(head, len(entries)):
        if code := warmup_code(entries[i]):
            supply.setdefault(code, []).append(i)

    def freshness(i):
        when = last_heard(entries[i])
        return (1, 0.0) if when is None else (0, -when.timestamp())

    for pool in supply.values():
        rng.shuffle(pool)
        pool.sort(key=freshness)
    return supply


def reshuffle_warmup_head(entries, head, *, round_pattern=None, late_ww=True,
                          late_pd=True) -> list[MusicEntry]:
    """The first `head` titles in a fresh order, as building them again would;
    the titles below stay where they are."""
    return (reshuffle_warmup(entries[:head], round_pattern=round_pattern,
                             late_ww=late_ww, late_pd=late_pd)
            + list(entries[head:]))


def _warmup_pick(candidates, pools, exclude=(), rng: random.Random | ModuleType = random):
    """Weighted-random one dance from `candidates` that still has tracks left and
    isn't excluded, using the ETDS weights. None when nothing qualifies."""
    avail = [d for d in candidates if d not in exclude and pools.get(d)]
    if not avail:
        return None
    weights = [(ETDS_PROB.get(d, 0.0) or 0.001) for d in avail]
    return rng.choices(avail, weights=weights, k=1)[0]


def _fresh_pick(candidates, pools, previous, rng: random.Random | ModuleType = random):
    """A weighted pick that is not one of the `previous` dances, else not
    the last of them, else any."""
    for skip in (previous, previous[-1:], ()):
        dance = _warmup_pick(candidates, pools, exclude=skip, rng=rng)
        if dance:
            return dance
    return None


def _rounds_since(rounds, dance):
    """How many complete rounds of this section have gone by since `dance` was
    last played: 0 when it was in the round right before, 1 when it sat that one
    out, and more than the evening is long when it has never been played.

    `rounds` is the section's own round history — a list of the dance-code lists
    each round planned. Counting ROUNDS is the point: the rule this feeds used
    to look back over "the last six tracks of this section", which is two rounds
    only while every round is three tracks long, and a round that came out short
    silently widened the window."""
    for i, rnd in enumerate(reversed(rounds)):
        if dance in rnd:
            return i
    return len(rounds) + 1


def _section_lead(section):
    """The dance whose ETDS weight a 3-of-5 round cannot deliver on its own —
    LW in Standard, RB in Latin, both asked for at 0.40 where a round can give
    at most 1/3. None when no dance in the section is weighted that heavily."""
    top = max(section, key=lambda d: ETDS_PROB.get(d, 0.0))
    return top if ETDS_PROB.get(top, 0.0) > 1 / 3 else None


def _pd_due(pools, is_latin, n_played, late_pd, rounds, rng: random.Random | ModuleType = random):
    """Whether a Latin round places the Paso, drawn on its own percentage."""
    # Does the Paso fall due this round? It is kept out of the weighted fill
    # entirely and placed here instead, on its own percentage.
    #
    # Leaving it in the fill cannot deliver that percentage: `_warmup_pick`
    # renormalises the weights over whoever is still eligible, and with five
    # dances filling three slots the Paso is regularly the last one standing —
    # which is how a weight of 0.025 came to take a sixth of every Latin round.
    # Drawn once per round against the three slots it could have had, it lands
    # where the table asks: a handful of Pasos in an evening, the way the
    # operator's own party lists read. The three-round spacing still comes
    # first, and under "late PD" the 40-track gate ahead of that: the switch
    # says WHEN the Paso may first turn up, not how often — "if I untick late
    # PD it should still use percentage, it not makes sense to enforce PD in 3
    # rounds".
    pd_due = (is_latin and pools.get('PD')
              and (n_played >= 40 or not late_pd)
              and _rounds_since(rounds, 'PD') >= 3
              and rng.random() < PD_ROUND_RATE)
    return pd_due


def _add_due_dances(chosen, pools, rounds, forbidden, is_latin, late_ww, pd_due,
                    lead, last_round, size=3):
    """The overdue dances, stalest first, then the lead dance if it sat out."""
    core = (['SA', 'CC', 'RB', 'JI'] if is_latin
            else ['LW', 'TG', 'SF', 'QS'])
    if not is_latin and not late_ww and pools.get('WW'):
        core.append('WW')
    overdue = sorted((d for d in core if pools.get(d)
                      and d not in chosen
                      and _rounds_since(rounds, d) >= 2
                      and not forbidden(d)),
                     key=lambda d: -_rounds_since(rounds, d))
    if pd_due:
        overdue.insert(0, 'PD')
    for d in overdue:
        if len(chosen) >= size:
            break
        chosen.append(d)
    # The lead dance (LW / RB) is weighted above the third of a round that
    # is even available to it, so it should sit out at most one round. It
    # comes after the coverage picks — those are a promise, this is a
    # tendency — but ahead of the weighted fill.
    if (lead and lead not in last_round and lead not in chosen
            and pools.get(lead) and not forbidden(lead) and len(chosen) < size):
        chosen.append(lead)


@dataclass
class RoundRules:
    """What one Standard/Latin round is picked under: the section's dances, their
    track pools, the rounds already played and the two vetoes. `forbidden` is
    every rule; `late_gated` only the operator's late switches, the part that
    never bends."""
    avail: list
    pools: dict
    rounds: list
    forbidden: object
    late_gated: object
    rng: object = random

    @property
    def last_round(self):
        return self.rounds[-1] if self.rounds else []


def _fill_round(chosen, rules, size=3):
    """Fill the round to `size` dances by weighted pick, bending only the rut rule."""
    avail, pools, rng = rules.avail, rules.pools, rules.rng
    while len(chosen) < size:
        # A round is three dances. Only two things may leave it short of that,
        # in this order: first the rut rule is given up (a dance takes a third
        # round running), and only then does the round shrink.
        #
        # It has to give: the Latin section fills from SA/CC/RB/JI — the Paso
        # is placed on its own percentage, not drawn here — and the Samba may
        # not play two rounds running, so every other round has exactly CC, RB
        # and JI to offer. Two such rounds in a row and all three are in a rut,
        # which is the 28% of Latin rounds that used to come out short.
        #
        # The Samba spacing and the late gates never bend: those are the two
        # the operator asked for by name.
        good = [d for d in avail if d not in chosen and not rules.forbidden(d)]
        if not good:
            good = [d for d in avail if d not in chosen and not rules.late_gated(d)
                    and not (d == 'SA' and 'SA' in rules.last_round)]
        d = _warmup_pick(good, pools, rng=rng) if good else None
        if d is None:
            break
        chosen.append(d)

    if not chosen:
        # Every dance ruled out and tracks still on the shelf: the floor must
        # not go silent, so take the best of a bad lot rather than end the
        # section here (build_warmup_playlist stops as soon as a section stops
        # placing tracks).
        d = _warmup_pick(avail, pools, rng=rng)
        if d:
            chosen.append(d)


def _hand_on_waltz(chosen, rules, deferred):
    """LW then WW: hand one waltz on to the next round and refill its slot."""
    avail, pools, rng = rules.avail, rules.pools, rules.rng
    # No Wiener Walzer directly after a Langsamer Walzer inside the round. This
    # has to be judged AFTER the sort, on the order the round is actually
    # played: _WARMUP_ORDER runs LW, TG, WW, so every round holding both
    # waltzes without a Tango between them comes out of the sort adjacent, in
    # whatever order the picks happened to arrive.
    #
    # The round is NOT rearranged around them. Competition order inside a round
    # is fixed — "i want the order to be fixed in copetition order. in this
    # case where lw ww is shuffled put one of them into the next round" — so
    # the rule is honoured across the round boundary instead: one of the two
    # waltzes is handed to the next round, which opens with it. That is what
    # separates this from dropping a waltz outright, which starves it: it is
    # not lost, it is owed, and the very next round pays it back.
    #
    # WHICH one waits is decided by whose coverage is at stake. Normally the
    # Wiener waits: it was a free draw this round and nothing is owed to it.
    # But once it has sat out two rounds it is the dance the three-round
    # guarantee is about to fail, and a round's delay is exactly what breaks
    # it — so then the Langsamer waits instead. That costs the Langsamer
    # nothing: it is the lead dance, and its own rule ("sits out at most one
    # round") brings it back in the very next round anyway.
    #
    # This also ends the hand-on: a Wiener passed over twice has been sitting
    # out two rounds by definition, so the third collision hands on the
    # Langsamer and the Wiener plays.
    #
    # The freed slot is refilled by the ordinary weighted pick, under the same
    # rules as any other — an earlier version took a stand-in straight from
    # ('QS', 'SF', 'TG') and so could hand a dance the third round running that
    # the fill above had just refused it.
    if 'LW' in chosen and 'WW' in chosen \
            and chosen.index('WW') == chosen.index('LW') + 1:
        hand = ('LW' if _rounds_since(rules.rounds, 'WW') >= 2
                and 'LW' in rules.last_round else 'WW')
        chosen.remove(hand)
        deferred.append(hand)
        fill = _warmup_pick([d for d in avail
                             if d != hand and d not in chosen
                             and not rules.forbidden(d)], pools, rng=rng)
        if fill is None:
            # Two tiers, the same way the fill loop above has them: a round
            # that comes out short is one `check_party_list` reports as broken
            # ("'Standardrunde 3' is 2 titles long, not 3"), so the rut rule
            # gives way before the round does.
            fill = _warmup_pick([d for d in avail
                                 if d != hand and d not in chosen
                                 and not rules.late_gated(d)], pools, rng=rng)
        if fill:
            chosen.append(fill)
            chosen.sort(key=lambda d: WARMUP_ORDER.get(d, 99))


def _draw_round(result, pools, chosen, rounds):
    """One track per chosen dance into `result`; the round joins `rounds`."""
    took = []
    for d in chosen:
        lst = pools.get(d)
        if lst:
            result.append(lst.pop())
            took.append(d)
    # Only what actually got a track counts as played — a dance whose pool ran
    # dry between the choice and the draw must not start a coverage countdown.
    if took:
        rounds.append(took)
    return bool(took)


def warmup_section_round(result, pools, section, *, late_ww, late_pd, rounds,
                          deferred, size=3, rng: random.Random | ModuleType = random) -> bool:
    """Choose `size` distinct dances (three by default) for one Standard/Latin
    round, honouring the opener / coverage / lead / late-WW / late-PD /
    no-Samba-back-to-back rules, then pop one track per chosen dance and append
    to `result`.

    The Samba spacing and the rut rule spread three dances over five. A round
    of four or five holds nearly every dance anyway, so there only the late
    gates hold: such a round is every dance once, the Wiener Walzer and the
    Paso when their gates let them in.

    `rounds` is this section's round history (see `_rounds_since`) and is
    APPENDED to with the round that was planned, so the caller keeps one list
    per section and the rules below can count in rounds.

    `deferred` is this section's hand-on: a dance the LAST round drew but could
    not play in competition order (see the Wiener Walzer rule at the bottom).
    It is a one-slot queue the caller keeps alongside `rounds`, emptied by the
    round that honours it."""
    is_latin = section is WARMUP_LATIN
    avail = [d for d in section if pools.get(d)]
    if not avail:
        return False

    # Very first round of this section gets fixed competition openers.
    first_round = not rounds
    # A dance handed on by the last round opens this one, before every other
    # rule: it was already drawn once and waiting a second round would be the
    # eviction this rule is not.
    owed = deferred.pop() if deferred else None
    if owed and not pools.get(owed):
        owed = None
    chosen = [owed] if owed else []
    if first_round:
        chosen = [d for d in section_openers(section, size) if pools.get(d)]

    last_round = rounds[-1] if rounds else []
    prev_round = rounds[-2] if len(rounds) > 1 else []
    n_played = len(result)
    lead = _section_lead(section)

    pd_due = _pd_due(pools, is_latin, n_played, late_pd, rounds, rng)

    def in_a_rut(d):
        """Two rounds running is a repeat, three is a rut — "a lot of SF, three
        rounds after each other" is what the floor complained about. Only the
        lead dance is asked for more often than a round can hold (LW / RB at
        0.40 against a third of a round), so only it may run on."""
        return d != lead and d in last_round and d in prev_round

    def late_gated(d):
        """Held back by the operator's own "late WW" / "late PD" switch."""
        if d == Dance.PD:
            return True     # never drawn by the fill — see `pd_due` above
        return bool(d == Dance.WW and late_ww
                    and (n_played < 12 or 'WW' in last_round))

    def forbidden(d):
        if late_gated(d):
            return True
        if size > 3:
            return False
        if d == 'SA' and 'SA' in last_round:   # Samba at most every 2nd round
            return True
        return in_a_rut(d)

    # Coverage guarantee: every dance of the section is played within three of
    # its rounds. One that sat out the last two rounds is overdue and goes into
    # this one BEFORE the probabilistic fill — so a Standard round of LW/TG/QS
    # is followed by the Slow Foxtrot, a Latin one of CC/RB/JI by the Samba.
    # Stalest first, because two can fall due at once and a round has 3 slots.
    #
    # The Paso is never in the set, whichever way its switch is set: a dance
    # weighted 0.025 has no business in every third round, and forcing it there
    # the moment its track gate opened turned it from rare into COMMON —
    # measured at a Paso in 27% of all Latin rounds, against 4% in the
    # operator's own party lists. "After the Paso was first planned it should
    # not be FORCED again in the next 3 rounds, but based on his percentage":
    # that is `pd_due`. The Wiener Walzer, weighted twice as heavily and played
    # in 15-28% of the operator's Standard rounds, is in the set as soon as
    # "late WW" is off.
    if not first_round:
        _add_due_dances(chosen, pools, rounds, forbidden, is_latin, late_ww, pd_due,
                        lead, last_round, size)

    rules = RoundRules(avail, pools, rounds, forbidden, late_gated, rng)
    _fill_round(chosen, rules, size)

    if not chosen:
        return False

    chosen = list(dict.fromkeys(chosen))   # de-dupe, keep order
    chosen.sort(key=lambda d: WARMUP_ORDER.get(d, 99))

    _hand_on_waltz(chosen, rules, deferred)

    return _draw_round(result, pools, chosen, rounds)


def warmup_mode_round(result, pools, mode_dances, *, first=False,
                       allow_double=True, titles=SOCIAL_TITLES_MIXED,
                       previous=(), rng: random.Random | ModuleType = random) -> bool:
    """One social-dance interlude: one Modetanz, or two — and a double opens
    with Discofox.

    How LONG the round is gets decided first, because that is what the floor
    feels: two rounds in three hold a single title, so the socials stay the
    breather between the competition rounds instead of becoming a block of
    their own. A double is the one that fills the floor, and Discofox is what
    fills it — it leads, and the second title is a weighted pick from the rest.
    A single is a weighted pick like any other (Discofox may well win it) —
    except the evening's very FIRST social round (`first`), which always leads
    with Discofox: that one has to get the floor filled in the first place.

    With Discofox unticked both slots are plain weighted picks; the round keeps
    its length either way.

    `titles` overrides the draw: "1" is always a single, "2" always a double,
    and so on up to MAX_SOCIAL_TITLES, all different dances while there are
    enough; "1-2" (the default) is the draw above.

    `allow_double` False holds it to a single title whatever the draw says —
    see the Paso rule in `build_warmup_playlist`.

    `previous` are the dances of the social round before. A weighted pick
    leaves them out while another ticked dance has titles, then only the
    last of them. Marcel, 2026-12-01, Discofox drawn twice with Salsa
    ticked: "it makes no sense to play df again even when statistical df
    was drawn"."""
    avail = [d for d in mode_dances if pools.get(d)]
    if not avail:
        return False
    if not allow_double:
        count = 1
    elif titles == SOCIAL_TITLES_MIXED:
        count = 2 if rng.random() < 1 / 3 else 1
    else:
        count = int(titles)
    chosen = (['DISCOFOX'] if (count > 1 or first) and 'DISCOFOX' in avail
              else [_fresh_pick(avail, pools, tuple(previous), rng)])
    while len(chosen) < count:
        more = _warmup_pick(avail, pools, exclude=chosen, rng=rng)
        if not more:
            break
        chosen.append(more)
    took = False
    for d in chosen:
        lst = pools.get(d)
        if lst:
            result.append(lst.pop())
            took = True
    return took


@dataclass
class WarmupOptions:
    """What a warm-up list holds and in which order: the switches of the
    warm-up dialog. `modetaenze` restricts which social dances may appear (a
    subset of WARMUP_MODE codes); None means all of them. Ignored unless
    `include_modetaenze` is set. `round_pattern` is the round order, which
    section comes when and how many titles each round holds (see
    parse_round_pattern); its social blocks play only with the Modetänze on."""
    include_standard: bool = True
    include_latin: bool = True
    include_modetaenze: bool = False
    modetaenze: list[str] | None = None
    round_pattern: str = ROUND_PATTERN_DEFAULT
    no_paso: bool = False
    late_ww: bool = True
    late_pd: bool = True


def _warmup_pools(entries, options: WarmupOptions, twins=None, rng: random.Random | ModuleType = random):
    """The shuffled tracks per warm-up dance, and the Modetänze that may play."""
    pools: dict[str, list] = {}
    for e in entries:
        code = warmup_code(e)
        if code:
            pools.setdefault(code, []).append(e)
    for lst in pools.values():
        rng.shuffle(lst)
    if options.no_paso:
        pools.pop('PD', None)
    if not options.include_standard:
        for d in WARMUP_BALLROOM:
            pools.pop(d, None)
    if not options.include_latin:
        for d in WARMUP_LATIN:
            pools.pop(d, None)
    if options.include_modetaenze:
        allowed = (set(options.modetaenze) if options.modetaenze is not None
                   else set(WARMUP_MODE))
        mode_dances = [d for d in WARMUP_MODE if d in allowed]
    else:
        mode_dances = []
    # One recording per song across the dances that play: one left out above
    # (or a Modetanz not on) must not take a song from one that plays.
    seen: set = set()
    for d, lst in pools.items():
        if d not in WARMUP_MODE or d in mode_dances:
            pools[d] = one_per_song(lst, seen, twins)
    return pools, mode_dances


def build_warmup_playlist(entries, options: WarmupOptions | None = None, *,
                          max_tracks=None, progress_cb=None,
                          twins=None, rng: random.Random | ModuleType = random) -> list[MusicEntry]:
    """Build a warm-up ('Eintanzen') playlist from `entries` — a flat, ordered
    list of MusicEntry, each track used once. Dances are drawn in alternating
    3-dance Standard / Latin rounds with optional Modetanz interludes, as
    `options` (WarmupOptions, the defaults when None) say.

    `max_tracks` caps the list length (mainly to keep a whole-library party list
    manageable); None / 0 means use every eligible track. `progress_cb(done,
    total)` is called as tracks are placed (`total` is the number of tracks the
    active sections can contribute, capped at `max_tracks`), so a big library
    shows a real progress bar instead of an indeterminate pulse.

    A song is on the list once: a second recording with the same title, or a
    Chroma twin (`twins`, planner.music.chroma_twins), is left out."""
    options = options or WarmupOptions()
    pools, mode_dances = _warmup_pools(entries, options, twins, rng)

    def section_has(section):
        return any(pools.get(d) for d in section)

    # Tracks the active sections can contribute — the progress-bar denominator.
    # (Mode pools linger in `pools` when Modetänze are off, so count only what
    # will actually be drawn.)
    drawable = list(WARMUP_BALLROOM) + list(WARMUP_LATIN) + mode_dances
    total = sum(len(pools.get(d, [])) for d in drawable)
    cap = int(max_tracks) if max_tracks else 0
    if cap:
        total = min(total, cap)
    if progress_cb:
        progress_cb(0, total)

    result: list = []
    # The round order, the same on every pass: "S3 L3 M1-2" reads
    # STD → LAT → Social → STD → LAT → Social … The order is NOT flipped
    # every pass; flipping produced the wrong STD LAT | LAT STD | … run.
    blocks = parse_round_pattern(options.round_pattern)
    # One round history per section — what the coverage and no-rut rules count.
    history: dict[tuple, list[list[str]]] = {WARMUP_BALLROOM: [],
                                             WARMUP_LATIN: []}
    # One hand-on slot per section, alongside the history — see
    # _warmup_section_round's `deferred`.
    owing: dict[tuple, list[str]] = {WARMUP_BALLROOM: [], WARMUP_LATIN: []}
    # The first social round of the evening leads with Discofox — see
    # _warmup_mode_round. A round that placed nothing does not count as opened.
    social_opened = False
    # The dances of the social round before, which the next one avoids.
    last_social: tuple[str | None, ...] = ()
    # Cap iterations so a tiny / lopsided pool can never spin forever.
    guard = sum(len(v) for v in pools.values()) * 2 + 50

    def cap_reached():
        """`max_tracks` is a length the operator asked for, not a place to
        cut. The loop therefore stops BETWEEN rounds: a round that has
        started is played out, so the list can run a title or two past the
        cap rather than end on half a round — "i dont want a round run
        short". Slicing the result to the cap instead ended 40 of 40 seeds
        on a one-track round at the spinbox's own default of 100."""
        return bool(cap) and len(result) >= cap

    def included(section):
        return (options.include_standard if section is WARMUP_BALLROOM
                else options.include_latin)

    def social_round(titles):
        """One social interlude of `titles`, if there is one to give.

        A Paso that closes the Latin round opens straight onto the social
        interlude, and two Modetänze behind it empty the floor for two titles
        running right after the evening's rarest dance. So that interlude is
        held to a single title. It is the interlude that gives way, not the
        Paso: moving the Paso instead would eat into the percentage its
        placement was tuned to. A Jive drawn into the same round sorts BEHIND
        the Paso (SA CC RB PD JI) and separates the two, so that round keeps
        its double."""
        nonlocal social_opened, last_social
        after_paso = bool(result) and warmup_code(result[-1]) == Dance.PD
        start = len(result)
        if (cap_reached() or not mode_dances
                or not warmup_mode_round(result, pools, mode_dances,
                                         first=not social_opened,
                                         allow_double=not after_paso,
                                         titles=titles, previous=last_social, rng=rng)):
            return False
        social_opened = True
        last_social = tuple(warmup_code(e) for e in result[start:])
        return True

    def competition_left():
        return any(included(s) and section_has(s)
                   for s in (WARMUP_BALLROOM, WARMUP_LATIN))

    # Two social rounds never touch: a block that follows another social one,
    # because the competition round between them had nothing left or is not
    # ticked, is skipped. Once both competition sections are used up, the
    # social titles still left follow one round after the other, as before.
    last_was_social = False
    while guard > 0 and (section_has(WARMUP_BALLROOM) or section_has(WARMUP_LATIN)
                         or any(pools.get(d) for d in mode_dances)):
        guard -= 1
        progressed = False
        for block in blocks:
            if cap_reached():
                break
            if block.section == "M":
                if ((not last_was_social or not competition_left())
                        and social_round(block.titles)):
                    progressed = last_was_social = True
                continue
            section = WARMUP_BALLROOM if block.section == "S" else WARMUP_LATIN
            if included(section) and warmup_section_round(
                    result, pools, section,
                    late_ww=options.late_ww, late_pd=options.late_pd,
                    rounds=history[section], deferred=owing[section],
                    size=int(block.titles), rng=rng):
                progressed = True
                last_was_social = False
        if progress_cb:
            progress_cb(min(len(result), total), total)
        if cap_reached():
            break
        if not progressed:
            break
    if progress_cb:
        progress_cb(len(result), len(result))
    return result


def warmup_lengths(entries) -> dict[str, list[float]]:
    """Known track lengths (seconds) per warm-up dance code; tracks without a
    length or outside the warm-up dances are left out."""
    lengths: dict[str, list[float]] = {}
    for e in entries:
        code = warmup_code(e)
        secs = getattr(e, 'duration', 0) or 0
        if code and secs > 0:
            lengths.setdefault(code, []).append(secs)
    return lengths


def estimate_warmup_counts(lengths, hours, *, runs=40, fallback_secs=210.0,
                           should_stop=None, **options) -> tuple[dict, tuple[float, int]] | None:
    """⏱ How many songs per dance a party list of `hours` play time needs.

    Builds `runs` lists with the real `build_warmup_playlist` (`options` are the
    WarmupOptions fields, as keywords) from made-up pools, each track's length drawn from that
    dance's `lengths` (see `warmup_lengths`; `fallback_secs` for a dance with
    none), and counts every list up to the target — full length, no pauses.

    Returns `(counts, total)`: `counts` maps each dance that appeared to
    `(mean, stock)`, `total` is the same pair for the whole list. `stock` is the
    count that suffices for 9 of 10 lists. `should_stop()` is asked between runs;
    when it says yes the estimate is abandoned and None comes back."""
    target = hours * 3600
    codes = WARMUP_BALLROOM + WARMUP_LATIN + WARMUP_MODE
    label = {c: k for k, c in WARMUP_OTHER_CODE.items()}
    # The builder slows down with the square of the list length, so build only
    # about as long as the target needs (sized by the shortest typical dance),
    # doubling when a list still falls short. Pools hold `cap` per dance, so no
    # dance ever runs dry and bends the round shape.
    typical = min(statistics.median(lengths.get(c) or [fallback_secs]) for c in codes)
    cap = int(target / typical) + 3
    warmup = WarmupOptions(**options)
    per_run = []
    for _ in range(runs):
        if should_stop and should_stop():
            return None
        while True:
            pool = []
            for c in codes:
                known = lengths.get(c) or [fallback_secs]
                pool += [SimpleNamespace(dance=None if c in label else c,
                                         other_genre=label.get(c),
                                         duration=random.choice(known))
                         for _ in range(cap)]
            tracks = build_warmup_playlist(pool, warmup, max_tracks=cap)
            if len(tracks) < cap or sum(e.duration for e in tracks) >= target:
                break
            cap *= 2
        played = 0.0
        counts: dict[str | None, int] = {}
        for e in tracks:
            if played >= target:
                break
            played += e.duration
            code = warmup_code(e)
            counts[code] = counts.get(code, 0) + 1
        per_run.append(counts)

    def mean_and_stock(values):
        values = sorted(values)
        return sum(values) / len(values), values[max(0, math.ceil(len(values) * 0.9) - 1)]
    seen = {c for counts in per_run for c in counts}
    return ({c: mean_and_stock([counts.get(c, 0) for counts in per_run])
             for c in codes if c in seen},
            mean_and_stock([sum(counts.values()) for counts in per_run]))


def one_per_song(pool: list, seen: set, twins) -> list:
    """`pool` without a second recording of a song: the first of each title
    stays (the most played, as the pool is sorted), and so does nothing whose
    title or whose Chroma twin (`twins`, {path: other paths}) `seen` already
    holds. `seen` is shared across the dances of one list."""
    kept = []
    for e in pool:
        if getattr(e, "path", None) is None:   # the length estimate's stand-ins
            kept.append(e)
            continue
        path = str(e.path)
        keys = {path, *(twins or {}).get(path, ()),
                *("title:" + k for k in song_use_keys(e.path.name))}
        if any(k in seen for k in keys):
            continue
        seen |= keys
        kept.append(e)
    return kept


def entry_in_style(entry: MusicEntry, style: str | None) -> bool:
    """True if `entry` belongs to the given competition style based on its folder.

    Standard/Latin → the track must live under the style's folder. 'Others' →
    the track must live OUTSIDE every Standard/Latin folder. style=None means
    no folder scoping (legacy behaviour: accept everything).
    """
    segs = {p.lower() for p in path_parts(entry.path)}
    if segs & EXCLUDED_FOLDERS:        # hard-excluded folders (e.g. sox) – never used
        return False
    if style is None:
        return True
    folders = STYLE_FOLDERS.get(style)
    if folders is not None:
        return any(f in segs for f in folders)
    return not (segs & RESERVED_STYLE_FOLDERS)   # 'Others' = the complement
