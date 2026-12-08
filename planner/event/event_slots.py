"""The last word on a planned event: what the comparison window changes in
one variant - a slot's pick, its alternatives, putting a title in, swapping
two slots - and the day rules every change is checked against.

Split off planner.event.event_plan.
"""
from dataclasses import replace

from planner.event.event_plan import EventCandidates, Pick, PlannedCompetition, RefusedSwap
from planner.models import ALLOW_REPEAT


def grid_picks(comp: PlannedCompetition):
    """(round index, heat, dance index, pick) for every filled slot."""
    for r, rc in enumerate(comp.rounds):
        for h, heat in enumerate(comp.grid[rc.name]):
            for j, p in enumerate(heat):
                if p is not None:
                    yield r, h, j, p


def day_conflict(comps: list[PlannedCompetition], key: tuple,
                  suggests: bool) -> str:
    """Why the title a swap put into slot `key` (competition, round, heat,
    dance) breaks its variant's day — '' when it does not. The rules are
    plan_variant's: no title twice (Paso Doble only not twice in a round), and
    a title offered as a replacement is played and offered nowhere else."""
    i, r, h, j = key
    slot = comps[i].grid[comps[i].rounds[r].name][h][j]
    mine = slot.suggestion if suggests else slot
    path = str(mine.entry.path)
    for k, other in enumerate(comps):
        for r2, h2, j2, p in grid_picks(other):
            here = (k, r2, h2, j2) == key
            if (p.suggestion is not None and not (here and suggests)
                    and str(p.suggestion.entry.path) == path):
                return "is offered for another slot"
            if here and not suggests or str(p.entry.path) != path:
                continue
            if suggests or mine.entry.dance not in ALLOW_REPEAT:
                return "already plays that day"
            if (k, r2) == (i, r):
                return "already plays in that round"
    return ""


# ── The last word: what the comparison window changes ───────────────────────
# A slot is addressed as (competition, round index, heat, dance index) — the
# key day_conflict takes — within one variant's list of competitions.
ALT_ROWS = 8     # free titles offered per tier for a slot


def slot_pick(comps: list[PlannedCompetition], key: tuple) -> Pick | None:
    i, r, h, j = key
    return comps[i].grid[comps[i].rounds[r].name][h][j]


def slot_refused(comp: PlannedCompetition, key: tuple) -> list[RefusedSwap]:
    """The swaps the AI wanted in this slot and did not get."""
    _i, r, h, j = key
    name = comp.rounds[r].name
    return [x for x in comp.refused if (x.round, x.heat, x.dance) == (name, h, j)]


def slot_alternatives(c: EventCandidates, comps: list[PlannedCompetition],
                      key: tuple, *, limit: int = ALT_ROWS) -> dict[str, list[Pick]]:
    """Per tier, up to `limit` titles of the slot's dance that do not play in
    this variant's day yet (Paso Doble: not in the same round) — the event and
    class lists of the slot's round first, then the nearer rounds."""
    i, r, _h, j = key
    dance = c.spec.dances[j]
    taken = {str(p.entry.path) for comp in comps for _r, _h, _j, p in grid_picks(comp)}
    in_round = {str(p.entry.path) for r2, _h, _j, p in grid_picks(comps[i]) if r2 == r}
    near = sorted(range(len(c.rounds)), key=lambda x: (abs(x - r), -x))
    pools = {
        "event": [p for x in near for p in c.event[x].get(dance, [])],
        "class": [p for x in near for p in c.klass[x].get(dance, [])],
        "new": c.new.get(dance, []),
        "rare": c.rare.get(dance, []),
        "library": c.library.get(dance, []),
    }
    seen: set[str] = set()
    out: dict[str, list[Pick]] = {}
    for tier, pool in pools.items():
        free = []
        for p in pool:
            path = str(p.entry.path)
            busy = in_round if dance in ALLOW_REPEAT else taken
            if path in seen or path in busy:
                continue
            seen.add(path)
            free.append(p)
            if len(free) >= limit:
                break
        if free:
            out[tier] = free
    return out


def slot_conflict(comps: list[PlannedCompetition], key: tuple, pick: Pick) -> str:
    """Why `pick` in slot `key` would break the variant's day — '' when not."""
    i, r, h, j = key
    heat = comps[i].grid[comps[i].rounds[r].name][h]
    before = heat[j]
    heat[j] = replace(pick, suggestion=None)
    try:
        return day_conflict(comps, key, False)
    finally:
        heat[j] = before


def put_slot(comps: list[PlannedCompetition], key: tuple, pick: Pick) -> None:
    """Put `pick` into the slot. The replacement offered for the title it
    replaces goes with it, and a refused swap for this title is settled; what
    it sounded like in its old round's first heat, and the title of last year
    it stood in for, stay behind."""
    i, r, h, j = key
    comp = comps[i]
    comp.grid[comp.rounds[r].name][h][j] = replace(pick, suggestion=None, like_heat="",
                                                   replaces=None)
    path = str(pick.entry.path)
    comp.refused = [x for x in comp.refused
                    if not (x in slot_refused(comp, key)
                            and str(x.pick.entry.path) == path)]


def _heat_of(comps: list[PlannedCompetition], key: tuple) -> list:
    i, r, h, _j = key
    return comps[i].grid[comps[i].rounds[r].name][h]


def swap_conflict(comps: list[PlannedCompetition], a: tuple, b: tuple) -> str:
    """Why swapping the titles of slots `a` and `b` breaks the variant's day —
    '' when not. The day keeps its titles, so only a Paso Doble landing twice
    in a round can."""
    heat_a, heat_b = _heat_of(comps, a), _heat_of(comps, b)
    pick_a, pick_b = heat_a[a[3]], heat_b[b[3]]
    heat_a[a[3]], heat_b[b[3]] = pick_b, pick_a
    try:
        return day_conflict(comps, a, False) or day_conflict(comps, b, False)
    finally:
        heat_a[a[3]], heat_b[b[3]] = pick_a, pick_b


def swap_slots(comps: list[PlannedCompetition], a: tuple, b: tuple) -> None:
    """Swap the titles of slots `a` and `b`, each with the replacement offered
    for it; a refused swap for a title into the slot it now fills is settled."""
    pick_a, pick_b = slot_pick(comps, a), slot_pick(comps, b)
    if pick_a is None or pick_b is None:
        return
    for key, pick in ((a, pick_b), (b, pick_a)):
        put_slot(comps, key, pick)
        _heat_of(comps, key)[key[3]] = replace(pick, like_heat="") if pick.like_heat else pick
