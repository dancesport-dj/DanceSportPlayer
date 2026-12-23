"""Reading the model's answers: the search queries, the picked playlist, the
event swaps, the per-pick reasons; and laying picks out into the round grid.

Split off planner.generate.llm. Nothing the model writes is trusted: an unknown
number is dropped, and labels and reasons are cut to their caps.
"""
import json
import re

from planner.generate.llm_catalog import QUERIES_MAX, pool_dance
from planner.models import ALLOW_REPEAT
from planner.music.song_titles import song_use_keys

# How much of a per-pick reason is kept. Long enough for a real sentence, short
# enough that a model that decides to write an essay cannot flood the window.
WHY_MAX = 200


# Labels a model names a round, a variant or a dance by: short words, so the
# same cut applies and a hostile answer cannot carry megabytes along.
LABEL_MAX = 40


DANCE_MAX = 8


def parse_queries(text: str) -> list[dict]:
    """Pull the query list out of step 1. [] when there is nothing usable —
    the caller then falls back to a default sweep rather than failing."""
    cleaned = FENCE_RE.sub("", text or "").strip()
    # Each object on its own: a closing sentence with braces, or a corrected
    # second answer, must not turn the whole reply into "nothing usable".
    answers = [o for o in _json_objects(cleaned) if isinstance(o.get("queries"), list)]
    if not answers:
        return []
    queries = answers[-1]["queries"]
    return [q for q in queries if isinstance(q, dict)][:QUERIES_MAX]


# ── Reading the answer back ──────────────────────────────────────────────────
FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.MULTILINE)


def _json_objects(text: str) -> list:
    """Every top-level JSON object in a reply, in order.

    Models do not always answer with exactly one object: one notices a mistake
    halfway ("Wait — that object is broken, here is the corrected answer") and
    writes a second one, or the object is followed by a sentence of commentary.
    Taking the first "{" up to the last "}" then chokes on the whole lot
    ("Extra data"), so each object is decoded on its own and whatever sits
    between them is skipped.
    """
    dec = json.JSONDecoder()
    found: list[dict] = []
    i = 0
    while True:
        i = text.find("{", i)
        if i < 0:
            return found
        try:
            obj, end = dec.raw_decode(text, i)
        except ValueError:
            i += 1                      # not the start of an object after all
            continue
        if isinstance(obj, dict):
            found.append(obj)
        i = end


def parse_reply(text: str) -> dict:
    """Pull the JSON object out of the model's answer. Raises on nonsense."""
    cleaned = FENCE_RE.sub("", text or "").strip()
    objects = _json_objects(cleaned)
    if not objects:
        raise RuntimeError(f"no JSON in the answer: {cleaned[:200]}")
    # More than one playlist means the model corrected itself: the LAST
    # complete answer is the one it stands by, the earlier one it disowned.
    playlists = [o for o in objects
                 if isinstance(o.get("playlist"), list) and o["playlist"]]
    payload = playlists[-1] if playlists else objects[-1]
    picks = payload.get("playlist")
    if not isinstance(picks, list):     # true, 5, "1,2,3": no playlist at all
        picks = []
    if not payload.get("notes"):
        payload = {**payload,
                   "notes": next((o["notes"] for o in reversed(objects)
                                  if o.get("notes")), "")}
    if not picks:
        # A cut-off answer: the wrapper never closed, so only the pick objects
        # inside it survived the decode. They are the useful half anyway.
        picks = [o for o in objects if "n" in o]
    if not picks:
        raise RuntimeError("the answer carried an empty playlist")
    out = []
    for item in picks:
        if isinstance(item, int):
            item = {"n": item}
        if not isinstance(item, dict):
            continue
        try:
            n = int(item["n"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        heat = item.get("heat")
        digits = str(heat) if isinstance(heat, (int, str)) else ""
        out.append({
            "n": n,
            "round": str(item.get("round") or "")[:LABEL_MAX],
            # isdecimal, not isdigit: "²" is a digit int() refuses; a long run of
            # digits is not a heat either.
            "heat": int(digits) if digits.isdecimal() and len(digits) < 6 else 0,
            # Free text from a model: kept short, and never parsed for anything.
            "why": " ".join(str(item.get("why") or "").split())[:WHY_MAX],
        })
    if not out:
        raise RuntimeError("the answer held no usable catalog numbers")
    notes = " ".join(str(payload.get("notes") or "").split())[:WHY_MAX * 2]
    return {"picks": out, "notes": notes}


def parse_swaps(text: str) -> dict:
    """{"swaps": [...], "notes": {variant: str}} out of an event-refine answer.

    Swaps that miss a field are dropped here; whether one may be applied is the
    planner's business. Raises when the answer holds no JSON at all, or none that
    speaks of swaps: a cut-off answer keeps only the swap objects inside it, and
    half a list must not count as the model's answer."""
    cleaned = FENCE_RE.sub("", text or "").strip()
    objects = _json_objects(cleaned)
    if not objects:
        raise RuntimeError(f"no JSON in the answer: {cleaned[:200]}")
    # As with a playlist, the last complete answer is the one it stands by.
    answers = ([o for o in objects if isinstance(o.get("swaps"), list)]
               or [o for o in objects if "swaps" in o or "notes" in o])
    if not answers:
        raise RuntimeError(f"the answer was cut off or held no swaps: {cleaned[:200]}")
    payload = answers[-1]
    swaps = []
    items = payload.get("swaps")
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        try:
            n = int(item["n"])
            heat = int(item.get("heat") or 1)
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        swaps.append({
            "variant": str(item.get("variant") or "")[:LABEL_MAX],
            "round": str(item.get("round") or "")[:LABEL_MAX],
            "heat": heat,
            "dance": str(item.get("dance") or "").upper()[:DANCE_MAX],
            "n": n,
            "why": " ".join(str(item.get("why") or "").split())[:WHY_MAX],
        })
    notes = payload.get("notes")
    notes = ({str(k)[:LABEL_MAX]: " ".join(str(v).split())[:WHY_MAX * 2]
              for k, v in notes.items()} if isinstance(notes, dict) else {})
    return {"swaps": swaps, "notes": notes}


PLAN_OPS = ("filter", "reference", "compare", "duplicates", "rate", "sort", "limit")


PLAN_STEPS_MAX = 20


def parse_plan(text: str) -> dict:
    """✨ Ask AI: {"clarify": question} or {"plan": [steps], "notes": str}.

    A question back wins over a plan in the same answer: the model was not sure
    enough to guess. Steps naming an unknown operation are dropped. Raises when
    the answer holds neither."""
    cleaned = FENCE_RE.sub("", text or "").strip()
    objects = _json_objects(cleaned)
    question = next((o["clarify"] for o in reversed(objects)
                     if isinstance(o.get("clarify"), str) and o["clarify"].strip()), "")
    if question:
        return {"clarify": " ".join(question.split())[:WHY_MAX * 2]}
    answers = [o for o in objects if isinstance(o.get("plan"), list)]
    if not answers:
        raise RuntimeError(f"no plan in the answer: {cleaned[:200]}")
    payload = answers[-1]
    steps = [s for s in payload["plan"]
             if isinstance(s, dict) and s.get("op") in PLAN_OPS][:PLAN_STEPS_MAX]
    if not steps:
        raise RuntimeError("the plan holds no known operation")
    notes = " ".join(str(payload.get("notes") or "").split())[:WHY_MAX * 2]
    return {"plan": steps, "notes": notes}


def parse_ratings(text: str) -> dict[int, tuple[int | None, str]]:
    """✨ Ask AI's rate turn: {row number: (score 1-5, hint)}.

    A score that is not a number from 1 to 5 ("unknown", 0, "great") is None:
    the model did not know the song, and that must never read as a good fit."""
    cleaned = FENCE_RE.sub("", text or "").strip()
    objects = _json_objects(cleaned)
    answers = [o for o in objects if isinstance(o.get("ratings"), list)]
    if not answers:
        raise RuntimeError(f"no ratings in the answer: {cleaned[:200]}")
    out: dict[int, tuple[int | None, str]] = {}
    for item in answers[-1]["ratings"]:
        if not isinstance(item, dict):
            continue
        try:
            n = int(item["n"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        score = item.get("score")
        if isinstance(score, str) and score.strip().isdecimal():
            score = int(score.strip())
        if not (isinstance(score, int) and not isinstance(score, bool) and 1 <= score <= 5):
            score = None
        out[n] = (score,
                  " ".join(str(item.get("hint") or "").split())[:WHY_MAX])
    return out


def pick_reasons(picks, candidates, notes: str = "") -> str:
    """The model's own account of the playlist: its summary, then one line per
    track with the reason it gave for that track.

    This is what the transcript shows at the end of a run — the picks arrive as
    bare numbers everywhere else, and the reasoning behind them would otherwise
    be thrown away the moment the grid is filled.
    """
    lines: list[str] = []
    if notes.strip():
        lines.append(notes.strip())
    body: list[str] = []
    for p in picks:
        n = p.get("n")
        if not isinstance(n, int) or not 1 <= n <= len(candidates):
            continue
        e = candidates[n - 1]
        artist = (getattr(e, "tag_artist", None) or "").strip()
        name = f"{artist} – {e.title}" if artist else e.title
        where = ""
        if p.get("round"):
            where = f"{p['round']}" + (f" h{p['heat']}" if p.get("heat") else "")
            where = f" · {where}"
        body.append(f"{n:>4} · {pool_dance(e)}{where} · {name[:60]}")
        why = (p.get("why") or "").strip()
        if why:
            body.append(f"       {why}")
    if not body:
        return ""
    if lines:
        lines.append("")
    return "\n".join(lines + body)


def song_marks(entry) -> set[str]:
    """What makes two catalog rows the same song: the file, and the song keys
    of its name (a copy of the song in another folder shares those)."""
    return {str(entry.path),
            *("title:" + k for k in song_use_keys(entry.path.name))}


def assemble_grid(picks, candidates, dances: list[str], rounds) -> dict:
    """Model answer → the round → heat → dance grid a deck loads (Playlist).

    A pick that names a round and heat lands there. Anything the model
    mislabelled — an unknown round name, a heat past the end — still gets the
    first free slot of its own dance, so a formatting slip costs no songs. A
    number outside the catalog is dropped: that is the whole point of handing
    out numbers instead of titles."""
    dance_idx = {d: i for i, d in enumerate(dances)}
    grid = {rc.name: [[None] * len(dances) for _ in range(rc.heats)]
            for rc in rounds}
    by_name = {rc.name.lower(): rc.name for rc in rounds}
    used: set[str] = set()
    leftovers = []

    for p in picks:
        n = p["n"]
        if not (1 <= n <= len(candidates)):
            continue
        e = candidates[n - 1]
        if e.dance not in dance_idx:
            continue
        if e.dance not in ALLOW_REPEAT and used & song_marks(e):
            continue
        di = dance_idx[e.dance]
        heats = grid.get(by_name.get(p["round"].strip().lower(), ""))
        h = p["heat"] - 1
        if heats is not None and 0 <= h < len(heats) and heats[h][di] is None:
            heats[h][di] = e
        else:
            leftovers.append(e)
            continue
        used |= song_marks(e)

    for e in leftovers:
        if e.dance not in ALLOW_REPEAT and used & song_marks(e):
            continue
        di = dance_idx[e.dance]
        for rc in rounds:
            placed = False
            for heat in grid[rc.name]:
                if heat[di] is None:
                    heat[di] = e
                    used |= song_marks(e)
                    placed = True
                    break
            if placed:
                break
    return grid
