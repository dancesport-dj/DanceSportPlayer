"""The AI pass over a planned event: a second opinion on every competition,
the question the model gets, applying its answer, and the summary of
what it changed or could not check.

Split off planner.event.event_plan.
"""
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field, replace

from planner import i18n
from planner.event.event_plan import (
    PROFILE_NAMES,
    SUGGESTS_REPLACEMENTS,
    EventCandidates,
    Pick,
    PlannedCompetition,
    RefusedSwap,
    _dedup,
    competition_rank,
)
from planner.event.event_slots import day_conflict, grid_picks
from planner.generate import llm, llm_backend, llm_catalog, llm_reply
from planner.music.sound import sound_codes

log = logging.getLogger("dancesport.event")


# ── The AI pass: a second opinion on every competition ──────────────────────
# What each variant is for, in the words the model gets.
PROFILE_INTENTS = {
    "like_last_year": "last year's lists as they were — the reference the "
                      "others are compared with. Its titles stay; a swap "
                      "here is only offered next to one as a replacement.",
    "last_year_renewed": "last year's lists with the titles the class played "
                         "least swapped for new titles that sound like them. "
                         "Its titles stay; a swap here is only offered next "
                         "to one as a replacement.",
    "proven_fresh": "mostly this event's and this class's proven titles, "
                    "with about a fifth new titles that sound like them.",
    "variety": "the most change: a quarter from this event's history, the "
               "rest from other events' lists of the class and new titles.",
}


# How much of the class, rare and library tiers the model sees, per dance (and
# per round for the class lists). Event and new titles are few and all go in.
AI_CLASS_ROWS = 15


AI_RARE_ROWS = 10


AI_LIBRARY_ROWS = 10


def _catalogue(c: EventCandidates, drafts: list[PlannedCompetition]) -> list[Pick]:
    """The rows one competition's question offers: every title its drafts
    hold or suggest, then its candidates tier by tier — each title once."""
    picks = []
    for comp in drafts:
        for *_slot, p in grid_picks(comp):
            picks.append(p)
            if p.suggestion is not None:
                picks.append(p.suggestion)
    for rnd in reversed(c.event):
        for d in c.spec.dances:
            picks += rnd.get(d, [])
    for rnd in reversed(c.klass):
        for d in c.spec.dances:
            picks += rnd.get(d, [])[:AI_CLASS_ROWS]
    for d in c.spec.dances:
        picks += c.new.get(d, [])
    for d in c.spec.dances:
        picks += c.rare.get(d, [])[:AI_RARE_ROWS]
    for d in c.spec.dances:
        picks += c.library.get(d, [])[:AI_LIBRARY_ROWS]
    return _dedup(picks)


def _draft_slots(comp: PlannedCompetition, numbers: dict[str, int]) -> list[tuple]:
    """The draft slot by slot in playing order, as `llm.event_task` takes it."""
    out: list[tuple] = []
    for rc in comp.rounds:
        for h, heat in enumerate(comp.grid[rc.name]):
            for j, p in enumerate(heat):
                d = comp.spec.dances[j]
                if p is None:
                    out.append((rc.name, h + 1, d, None, "", "", None))
                    continue
                sug = (numbers.get(str(p.suggestion.entry.path))
                       if p.suggestion is not None else None)
                out.append((rc.name, h + 1, d, numbers[str(p.entry.path)],
                            p.tier, p.source, sug))
    return out


def _provenance(pool: list[Pick]) -> str:
    lines = ["Where each row comes from (n · tier · source):"]
    for n, p in enumerate(pool, 1):
        lines.append(f"{n:4d} · {p.tier} · {(p.source or 'the library')[:100]}")
    return "\n".join(lines)


def _round_index(comp: PlannedCompetition, name: str) -> int | None:
    return next((r for r, rc in enumerate(comp.rounds)
                 if rc.name.lower() == name.lower()), None)


def _swap_refused(swap: dict, i: int, comp: PlannedCompetition,
                  pool: list[Pick], cands_list: list[EventCandidates],
                  suggests: bool) -> str:
    """Why a swap cannot go in on its own — '' when it can. The rules of the
    day are checked once all of an answer's swaps are in (`day_conflict`),
    so two titles may trade places. A reason about the title names no
    number: it is shown under the title, through i18n.t, so it must be a
    fixed text; the line back to the model adds the number."""
    dances = comp.spec.dances
    r = _round_index(comp, swap["round"])
    if r is None:
        return f"no round {swap['round']!r}"
    rc = comp.rounds[r]
    if swap["dance"] not in dances:
        return f"no dance {swap['dance']!r}"
    if not 1 <= swap["heat"] <= rc.heats:
        return f"no heat {swap['heat']} in {rc.name}"
    if not 1 <= swap["n"] <= len(pool):
        return "was not shown"
    cand = pool[swap["n"] - 1]
    if llm_catalog.pool_dance(cand.entry) != swap["dance"]:
        return f"is not a {swap['dance']}"
    path = str(cand.entry.path)
    slot = comp.grid[rc.name][swap["heat"] - 1][dances.index(swap["dance"])]
    if slot is not None and str(slot.entry.path) == path:
        return "is already in that slot"
    if suggests and slot is None:
        return "nothing there to offer a replacement for"
    if path not in cands_list[i].own and any(
            path in c.own for k, c in enumerate(cands_list) if k != i):
        return "belongs to another competition's history"
    return ""


def _wanted(swap: dict, comp: PlannedCompetition,
            pool: list[Pick]) -> RefusedSwap | None:
    """The swap as a slot and a real title of its dance, or None when it
    names no such thing — then there is nothing to show of it."""
    r = _round_index(comp, swap["round"])
    if (r is None or swap["dance"] not in comp.spec.dances
            or not 1 <= swap["heat"] <= comp.rounds[r].heats
            or not 1 <= swap["n"] <= len(pool)):
        return None
    cand = pool[swap["n"] - 1]
    j = comp.spec.dances.index(swap["dance"])
    slot = comp.grid[comp.rounds[r].name][swap["heat"] - 1][j]
    if (llm_catalog.pool_dance(cand.entry) != swap["dance"]
            or slot is not None and str(slot.entry.path) == str(cand.entry.path)):
        return None
    return RefusedSwap(comp.rounds[r].name, swap["heat"] - 1, j,
                       replace(cand, suggestion=None, replaces=None,
                               why=swap["why"]), "")


def _keep_refused(comp: PlannedCompetition, lost: RefusedSwap) -> None:
    """Keep a lost swap once — a second look may propose it again."""
    same = (lost.round, lost.heat, lost.dance, str(lost.pick.entry.path))
    if all((x.round, x.heat, x.dance, str(x.pick.entry.path)) != same
           for x in comp.refused):
        comp.refused.append(lost)


def _settle_refused(comp: PlannedCompetition, key: tuple, got_in: Pick) -> None:
    """A swap lost before that got in now is no longer listed as lost."""
    _i, r, heat, dance = key
    done = (comp.rounds[r].name, heat, dance, str(got_in.entry.path))
    comp.refused = [x for x in comp.refused
                    if (x.round, x.heat, x.dance, str(x.pick.entry.path)) != done]


def _question(c: EventCandidates, i: int,
              out: dict[str, list[PlannedCompetition]],
              rules: str) -> tuple[list[Pick], str, str]:
    """(catalogue, system, user) — the question for competition `i`."""
    pool = _catalogue(c, [comps[i] for comps in out.values()])
    numbers = {str(p.entry.path): n for n, p in enumerate(pool, 1)}
    entries = [p.entry for p in pool]
    elsewhere = {str(p.entry.path) for comps in out.values()
                 for k, comp in enumerate(comps) if k != i
                 for *_slot, p in grid_picks(comp)}
    lost = []
    for v, comps in out.items():
        for x in comps[i].refused:
            n = numbers.get(str(x.pick.entry.path))
            lost.append(f"{v} {x.round} heat {x.heat + 1} {c.spec.dances[x.dance]}: "
                        f"{f'#{n} ' if n else ''}{x.pick.entry.title} — {x.reason}")
    task = llm.event_task(
        c.spec.label, c.spec.style, c.spec.dance_class, c.spec.dances, c.rounds,
        {v: _draft_slots(comps[i], numbers) for v, comps in out.items()},
        {v: PROFILE_INTENTS.get(v, "") for v in out}, lost)
    rows = llm_catalog.catalog_rows(
        entries, range(1, len(entries) + 1), dance_class=c.spec.dance_class,
        used_paths=elsewhere,
        sound=sound_codes(entries, dance_of=llm_catalog.pool_dance))
    system, user = llm.build_event_prompt(rules, task,
                                          rows + "\n\n" + _provenance(pool))
    return pool, system, user


def _apply_answer(out: dict[str, list[PlannedCompetition]], i: int,
                  cands_list: list[EventCandidates], pool: list[Pick],
                  answer: dict) -> tuple[int, list[str]]:
    """Put one competition's swaps in. Returns (applied, why the rest not)."""
    c = cands_list[i]
    swapped: dict[tuple, tuple] = {}   # (variant, slot) → (pick before, swap)
    refused = []
    for swap in answer["swaps"]:
        v = swap["variant"]
        comps = out.get(v)
        suggests = v in SUGGESTS_REPLACEMENTS
        key = None
        if comps is None:
            reason = "no such variant"
        elif sum(w == v for w, _key in swapped) >= llm.EVENT_MAX_SWAPS:
            reason = "too many swaps"
        else:
            reason = _swap_refused(swap, i, comps[i], pool, cands_list, suggests)
            r = _round_index(comps[i], swap["round"])
            if not reason and r is not None:  # no reason: the round is there
                key = (i, r, swap["heat"] - 1, c.spec.dances.index(swap["dance"]))
                if (v, key) in swapped:
                    reason = "that slot is swapped already"
        if reason or comps is None or key is None:
            refused.append(f"{v} {swap['round']} {swap['heat']} "
                           f"{swap['dance']}: #{swap['n']} {reason}")
            if comps is not None and (lost := _wanted(swap, comps[i], pool)):
                _keep_refused(comps[i], replace(lost, reason=reason))
            continue
        row = comps[i].grid[c.rounds[key[1]].name][key[2]]
        before = row[key[3]]
        chosen = replace(pool[swap["n"] - 1], suggestion=None, replaces=None,
                         why=swap["why"])
        row[key[3]] = replace(before, suggestion=chosen) if suggests else chosen
        swapped[(v, key)] = (before, swap)
    # The day's rules on the answer as a whole: the latest swap that breaks
    # them is undone until none does, so half a trade comes out whole.
    while True:
        bad = next(((v, key, why) for v, key in reversed(list(swapped))
                    if (why := day_conflict(out[v], key,
                                             v in SUGGESTS_REPLACEMENTS))),
                   None)
        if bad is None:
            break
        v, key, why = bad
        before, swap = swapped.pop((v, key))
        out[v][i].grid[c.rounds[key[1]].name][key[2]][key[3]] = before
        refused.append(f"{v} {swap['round']} {swap['heat']} "
                       f"{swap['dance']}: #{swap['n']} {why}")
        if lost := _wanted(swap, out[v][i], pool):
            _keep_refused(out[v][i], replace(lost, reason=why))
    for (v, key), (_before, swap) in swapped.items():
        _settle_refused(out[v][i], key, pool[swap["n"] - 1])
    for v, text in answer["notes"].items():
        if v in out:
            out[v][i].notes = text
    return len(swapped), refused


@dataclass
class RefineResult:
    """The variants after the AI pass, and what it could not check."""
    variants: dict[str, list[PlannedCompetition]]
    failed: list[int] = field(default_factory=list)    # asked; the plan stands
    pending: list[int] = field(default_factory=list)   # held back by a rate limit
    limit: str = ""                   # what the backend said about the limit
    reset_at: float | None = None     # when it lifts (epoch s), if it said
    second_round: list[int] = field(default_factory=list)  # lost a swap this time


# How many competitions are asked at once: a whole event day. One question
# took 506 s on the real 2026 plan, so asking them in turn costs the sum.
AI_PARALLEL = 8


def refine_with_ai(variants: dict[str, list[PlannedCompetition]],
                   cands_list: list[EventCandidates], *, rules: str = "",
                   ask=None, model: str = "", config_dir: str = "",
                   timeout: int = 1200, on_step=None, cancel=None,
                   only: list[int] | None = None) -> RefineResult:
    """The variants with the AI's swaps applied, one question per competition.

    The model sees every variant's draft of the competition and a numbered
    catalogue of its candidates, and answers with swaps (`llm_reply.parse_swaps`).
    A swap that breaks a rule of the day is dropped; in a SUGGESTS_REPLACEMENTS
    variant it becomes the slot's `suggestion` instead of replacing the title.

    All questions go out at once, so no answer sees the others. They are
    applied by `competition_rank`: where two want the same title, the more
    important competition gets it and binds the rest. A competition
    whose question fails keeps its drafts — the computed plan always stands.
    One held back by a rate limit is listed in `pending`: hand the result's
    variants back with `only=pending` once the limit has lifted. One that lost
    a swap is listed in `second_round`: asked again with `only=second_round`,
    its question names what did not go in. The variants handed in are not
    changed.

    `ask(system, user) -> (text, backend)` is `llm._ask` unless given."""
    if ask is None:
        def ask_claude(system, user):
            return llm._ask(system, user, model=model or llm_backend.CLAUDE_MODEL,
                            config_dir=config_dir, timeout=timeout,
                            on_step=on_step, cancel=cancel)
        ask = ask_claude
    rules = rules or llm.DEFAULT_RULES
    out = {v: [replace(c, grid={name: [list(h) for h in heats]
                                for name, heats in c.grid.items()},
                       refused=list(c.refused))
               for c in comps]
           for v, comps in variants.items()}
    todo = list(range(len(cands_list))) if only is None else sorted(only)
    result = RefineResult(out)
    if not todo:
        return result

    questions = {}
    for i in todo:
        questions[i] = _question(cands_list[i], i, out, rules)
        _pool, system, user = questions[i]
        llm._step(on_step, "sent", f"{cands_list[i].spec.label} — the drafts to check",
                  system + "\n\n" + user)
    replies: dict[int, tuple | Exception] = {}
    # Not a `with` block: its exit waits for every question still out, so a
    # Cancel would hang until the slowest model call came back (#20.9).
    executor = ThreadPoolExecutor(max_workers=min(len(todo), AI_PARALLEL))
    try:
        asked = {executor.submit(ask, q[1], q[2]): i for i, q in questions.items()}
        for fut in as_completed(asked):
            i = asked[fut]
            label = cands_list[i].spec.label
            try:
                raw, backend = fut.result()
                llm._step(on_step, "received", f"{label} — its swaps — {backend}", raw)
                replies[i] = (llm_reply.parse_swaps(raw), backend)
            except llm_backend.Cancelled:
                raise
            except Exception as exc:
                replies[i] = exc
    except BaseException:
        executor.shutdown(wait=False, cancel_futures=True)
        raise
    executor.shutdown()

    for i in sorted(todo, key=lambda i: (competition_rank(cands_list[i].spec), i)):
        label = cands_list[i].spec.label
        reply = replies[i]
        if isinstance(reply, Exception):
            if llm_backend.is_rate_limited(reply):
                result.pending.append(i)
                result.limit = result.limit or str(reply)
                result.reset_at = result.reset_at or llm_backend.rate_limit_reset(str(reply))
                what = "held back by a rate limit, ask again later"
            else:
                result.failed.append(i)
                what = "the plan stands"
            log.warning("🤖 event refine failed, %s\n"
                        "competition: %s\n"
                        "error: %s", what, label, reply)
            llm._step(on_step, "note", f"{label} — {what}", str(reply))
            continue
        answer, backend = reply
        kept = sum(len(comps[i].refused) for comps in out.values())
        applied, refused = _apply_answer(out, i, cands_list, questions[i][0], answer)
        if sum(len(comps[i].refused) for comps in out.values()) > kept:
            result.second_round.append(i)
        if refused:
            llm._step(on_step, "note", f"{label} — swaps not applied",
                      "\n".join(refused))
        log.info("🤖 event refine via %s\n"
                 "competition: %s\n"
                 "rows shown: %d\n"
                 "swaps applied: %d\n"
                 "swaps refused: %d",
                 backend, label, len(questions[i][0]), applied, len(refused))
    return result


# ── What the window says about a run ────────────────────────────────────────
# A limit that did not say when it lifts is tried again after this long.
RETRY_UNKNOWN_S = 1800


def retry_delay(reset_at: float | None, now: float) -> int:
    """Seconds to wait before asking again: a minute past the reset if the
    limit named one, never less than a minute, else RETRY_UNKNOWN_S."""
    if reset_at is None:
        return RETRY_UNKNOWN_S
    return max(60, int(reset_at - now) + 60)


def describe_result(result: RefineResult, cands_list: list[EventCandidates]) -> str:
    """Every competition with its variants' filled slots and the AI's notes,
    and what the AI pass left open — for the transcript."""
    blocks = []
    for i, c in enumerate(cands_list):
        lines = [c.spec.label]
        refused = 0
        for v, comps in result.variants.items():
            comp = comps[i]
            picks = list(grid_picks(comp))
            total = sum(rc.heats for rc in comp.rounds) * len(comp.spec.dances)
            line = f"  {i18n.t(PROFILE_NAMES.get(v, v))}: {len(picks)}/{total}"
            if comp.notes:
                line += f" — {comp.notes}"
            lines.append(line)
            refused += len(comp.refused)
        if refused:
            lines.append("  " + (i18n.t("1 swap not applied, kept for your choice")
                                 if refused == 1 else
                                 i18n.t("%d swaps not applied, kept for your choice")
                                 % refused))
        if i in result.failed:
            lines.append("  " + i18n.t("the AI could not check it — the plan stands"))
        if i in result.pending:
            lines.append("  " + i18n.t("held back by the AI's limit — ask again later"))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)
