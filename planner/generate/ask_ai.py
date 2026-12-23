"""✨ Ask AI: free questions about the music library.

The operator types a request ("all new favorites for LW CC RB JV that suit
kids, mark last year's Kinder list"). The model does not search the library
itself and never writes code: it answers with a plan built from a fixed set of
operations (PLAN_CONTRACT), or with a question back when the request leaves
the time frame unclear. planner.generate.ask_plan runs the plan here.

Same backends and the same model / login choice as the 🤖 AI playlist
(`llm._ask`). Only catalog rows go out (dance, tempo, sound, popularity, year,
artist – title), never a file path.
"""
import logging
from dataclasses import dataclass

from planner import i18n
from planner.generate import llm
from planner.generate.ask_plan import AskItem, AskRun
from planner.generate.llm_backend import CLAUDE_MODEL, raise_if_cancelled
from planner.generate.llm_catalog import catalog_rows
from planner.generate.llm_reply import parse_plan, parse_ratings

log = logging.getLogger("dancesport.ask_ai")


PLAN_CONTRACT = """\
You help a dancesport DJ find music in their library. You never see the files:
you answer with a PLAN that the app runs on the library. Answer with ONE JSON
object and nothing else, either a plan:

{"plan": [{"op": "filter", "root": "favorites", "dances": ["LW", "CC"],
           "added_since": "18 months"},
          {"op": "reference", "year": 2025, "age_class": "Kinder", "use": "mark"},
          {"op": "rate", "criteria": "suits children"},
          {"op": "sort", "by": "rating"}],
 "notes": "one sentence on how you read the request"}

or, when the request leaves something open that changes the result, a
question back instead of a guess:

{"clarify": "Since when: added to the library, or released? And how far back?"}

Operations, run in the order you list them:
  filter      pick titles. "root": "favorites" (the favorites library, the
              default), "repository" (the whole music repository),
              "previous" (the result of the previous request) or
              "reference" (the titles of the playlists a reference step
              before it loaded: to build a list from earlier events). A second
              filter without a root narrows the result so far; in a
              follow-up, the first one narrows the previous result. Keys:
                dances         list of dance codes from the summary
                added_since    when the title came into the library: an
                               ISO date "2025-05-29" or "18 months",
                               "2 years", "6 weeks", "30 days"
                created_since  the same, for the file's creation time
                year           release year from the tag, 2023 or
                               "2020-2024" (only the year is known)
                tempo          bars per minute, 29 or "28-30"
                energy / bright / drive   1-5 among tracks of its dance, "4-5"
                tags           comment markers from the summary, all must fit
                used           true = only titles an open playlist already
                               has, false = only the others
                class          start classes the comment tag clears, "S"
                               or ["C", "D"], all must fit (class letters
                               go here, never into "tags")
                instr          true = instrumentals only, false = none
                text           part of the artist or the title
                min_lists      with root "reference": only titles on at
                               least that many of the loaded playlists
              From the lyrics, transcribed on the DJ's computer (only the
              titles analysed so far have them; the plan line says how many):
                lyrics         words the song sings, in that order, "feliz navidad"
                not_for_kids   true = only titles known not to suit children
                               (swear words, an explicit version, or the DJ's
                               own flag), false = only titles the lyrics
                               analysis or the DJ found fine for children,
                               those in doubt last with the reason. Use false
                               for any request "for kids": a title not
                               analysed yet is left out.
                theme          "christmas", "love", "alcohol_drugs",
                               "violence" or "sexual"
                lyrics_lang    the language sung, "en", "de", "es", "ru" ...
  reference   load saved playlists to compare with or to start from. Find
              them in the DJ's event folders (listed below the library) by
              these keys, all of them optional, all must fit:
                events   parts of event folder names, ["widafe"] or
                         ["Widafe 2024", "Kids and Teen"]; put every event
                         wanted into ONE reference step
                names    parts of the playlist file names, which carry the
                         age class and the style: KIN (children), JUN, JUG,
                         HGR (adults), SEN, YOUTH, Bambini, Kids, Teens, STD,
                         LAT, eintanzen (warm-up); a name matches from the
                         start of a word, ["KIN", "JUN", "Kids", "Teens"]
                years    the event's year, 2024 or "2022-2025"
                drafts   true also reads the draft subfolders and leftover
                         lists ("reste", "ExportUnused"), left out otherwise
              Or "year" and "age_class" ("Kinder", "Junioren", "Hgr" ...)
              find one list, or "file": "picked" uses the ones the DJ picked
              (named below the library, read as one list). Several lists
              make one; a title on two counts once. "use": "mark" (shown in a "last
              year" column, the default), "exclude" (left out) or "examples"
              (you get them as examples of what fits when you rate).
  compare     "keep": "in" or "not_in" the reference list.
  duplicates  mark titles that repeat another one of the result or the
              reference (same file, same song, same recording);
              "exclude": true leaves them out.
  rate        you score every title 1-5 against "criteria" in a second
              turn. Use it only when the request asks for a judgement.
  sort        "by": rating, added, created, year, pop, bpm, title, artist,
              dance, lists (on how many loaded playlists); "desc": true / false.
  limit       "n": how many to keep.

A new list from earlier events: reference with "events" and "names", then
filter with root "reference", then duplicates with "exclude": true.

Time frames: "new", "newly added" and "recent" mean the "added_since" frame.
Use "created_since" or "year" only when the request says so. When the
request names no frame, or it is unclear which date it means, ask back with
"clarify" instead of picking a window yourself.
"""


@dataclass
class AskSetup:
    """What every Ask AI question carries: the backend choice, the operator's
    saved house rules, today's date and what the library holds."""
    model: str = CLAUDE_MODEL
    config_dir: str = ""
    house_rules: str = ""
    today: str = ""
    summary: str = ""
    previous: str = ""        # the previous request and its result, as text
    picked: tuple[str, ...] = ()   # the names of the reference files the DJ picked
    events: tuple[str, ...] = ()   # the event folder names in the playlist folder
    timeout: int = 600


def build_plan_prompt(request: str, setup: AskSetup) -> tuple[str, str]:
    """(system, user) for the plan turn."""
    system = PLAN_CONTRACT + house_rules_text(setup.house_rules)
    parts = [f"Today is {setup.today}.", "", "The library, per dance:", setup.summary]
    if setup.picked:
        parts += ["", 'Reference playlists the DJ picked ("file": "picked"): '
                  + ", ".join(setup.picked)]
    if setup.events:
        parts += ["", 'The event folders ("events" picks them): ' + "; ".join(setup.events)]
    if setup.previous.strip():
        parts += ["", setup.previous.strip()]
    parts += ["", "The request:", request.strip()]
    return system, "\n".join(parts)


PREVIOUS_ROWS = 30


def previous_text(request: str, run: AskRun) -> str:
    """The previous request and its result, as a follow-up carries them: the
    plan lines, then the first rows with their ratings."""
    shown = run.items[:PREVIOUS_ROWS]
    parts = [f"Previous request: {request.strip()}", "Its plan: " + "; ".join(run.lines),
             f"Its result ({len(run.items)} titles, filter root \"previous\" "
             f"starts from it), the first {len(shown)}:",
             catalog_rows([it.entry for it in shown], range(1, len(shown) + 1))]
    parts += [f"{n}: rated {it.rating or 'unknown'} — {it.hint}"
              for n, it in enumerate(shown, start=1) if it.hint or it.rating]
    return "\n".join(parts)


def house_rules_text(rules: str) -> str:
    """The operator's "My rules", appended to every Ask AI request."""
    rules = (rules or "").strip()
    return f"\n\nThe DJ's own rules, always apply them:\n{rules}\n" if rules else ""


def ask_for_plan(request: str, setup: AskSetup, *, on_step=None, cancel=None) -> dict:
    """The model's plan for `request`: {"plan": [...], "notes": str}, or
    {"clarify": question}. Raises when the answer is neither."""
    system, user = build_plan_prompt(request, setup)
    llm._step(on_step, "sent", "1 · The request", system + "\n\n" + user)
    raw, backend = llm._ask(system, user, model=setup.model, config_dir=setup.config_dir,
                            timeout=setup.timeout, on_step=on_step, cancel=cancel)
    llm._step(on_step, "received", f"1 · Its plan — {backend}", raw)
    reply = parse_plan(raw)
    log.info("✨ Ask AI plan via %s\n"
             "steps: %d\n"
             "question back: %s", backend, len(reply.get("plan", ())),
             "yes" if "clarify" in reply else "no")
    return reply


# ── The rate turn ────────────────────────────────────────────────────────────
# Titles per question, and per run. A bigger result is said, never cut silently.
RATE_BATCH = 50


RATE_MAX = 200


EXAMPLES_MAX = 30


RATE_CONTRACT = """\
Rate how well each numbered title below fits the criteria, from your own
knowledge of the song plus the measured data and tags in its row. Answer with
ONE JSON object and nothing else:

{"ratings": [{"n": 1, "score": 4, "hint": "cheerful, clean lyrics"},
             {"n": 2, "score": "unknown", "hint": "I do not know this song"}]}

score 1 (does not fit) to 5 (fits perfectly), hint one short line. A song you
do not know gets "unknown" with that hint: never guess a good score for it.
Rate every row.
"""


def rate_count_message(count: int) -> str:
    """What the dialog says when more titles match than one run rates."""
    if count <= RATE_MAX:
        return ""
    return i18n.t("%d titles match; the first %d are rated. "
                  "Narrow the request to rate the rest.") % (count, RATE_MAX)


def build_rate_prompt(request: str, criteria: str, entries, setup: AskSetup, *,
                      examples=(), sound=None, lyrics=None) -> tuple[str, str]:
    """(system, user) for one batch of the rate turn: catalog rows only, and
    what the lyrics analysis says of them as short flags (never the text)."""
    system = RATE_CONTRACT + house_rules_text(setup.house_rules)
    parts = [f"The DJ asked: {request.strip()}", f"Criteria: {criteria or request.strip()}"]
    if examples:
        shown = list(examples)[:EXAMPLES_MAX]
        parts += ["", "Examples of what fits (do not rate these):",
                  catalog_rows(shown, range(1, len(shown) + 1))]
    parts += ["", "The titles to rate:",
              catalog_rows(list(entries), range(1, len(entries) + 1), sound=sound)]
    flags = [f"{n}: {line}" for n, e in enumerate(entries, start=1)
             if lyrics is not None and (line := lyrics.flags(e))]
    if flags:
        parts += ["", "What their lyrics say (transcribed here; a row not listed was "
                  "not analysed or showed nothing):", *flags]
    return system, "\n".join(parts)


def rate_items(run: AskRun, request: str, setup: AskSetup, *, sound=None, lyrics=None,
               on_step=None, cancel=None) -> str:
    """Let the model score the result's titles, at most RATE_MAX of them in
    batches of RATE_BATCH. Returns what to tell the operator about the cap."""
    todo = run.items[:RATE_MAX]
    criteria = str((run.rate or {}).get("criteria") or "")
    examples = run.reference if run.reference_use == "examples" else ()
    for start in range(0, len(todo), RATE_BATCH):
        batch = todo[start:start + RATE_BATCH]
        system, user = build_rate_prompt(request, criteria, [it.entry for it in batch],
                                         setup, examples=examples, sound=sound,
                                         lyrics=lyrics)
        title = f"2 · Rating {start + 1}-{start + len(batch)} of {len(todo)}"
        llm._step(on_step, "sent", title, system + "\n\n" + user)
        raw, backend = llm._ask(system, user, model=setup.model, config_dir=setup.config_dir,
                                timeout=setup.timeout, on_step=on_step, cancel=cancel)
        raise_if_cancelled(cancel)   # the dialog has put the old scores back by now
        llm._step(on_step, "received", f"{title} — {backend}", raw)
        _apply_ratings(batch, parse_ratings(raw))
    log.info("✨ Ask AI rated\n"
             "titles: %d of %d", len(todo), len(run.items))
    return rate_count_message(len(run.items))


def _apply_ratings(batch: list[AskItem], ratings: dict) -> None:
    """A row the model skipped counts as unknown, like one it did not know."""
    for n, item in enumerate(batch, start=1):
        score, hint = ratings.get(n, (None, ""))
        item.rating, item.unknown = score, score is None
        item.hint = hint or ("unknown" if score is None else "")
