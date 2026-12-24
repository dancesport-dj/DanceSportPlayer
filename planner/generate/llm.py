"""Let an LLM build a playlist out of the library.

Two backends, tried in order:

  1. `claude -p` — the Claude Code CLI on the user's own subscription, no API
     key needed. Which login it uses is decided by CLAUDE_CONFIG_DIR.
  2. OpenRouter — the key/model already configured for the 🤖 AI-suggestions
     dialog (planner.generate.ai).

The model never sees or writes file paths: every track it is shown carries a
NUMBER — its position in the candidate pool — and it answers with numbers. A
hallucinated title therefore can never reach a playlist; an unknown number is
simply dropped.

The library is too big to show whole, so a run takes two turns:

  1. SEARCH — the model sees a per-dance summary (how many tracks, what tempi,
     how many proven / fresh / unplanned) and asks for the subsets it wants.
  2. PICK   — it gets only those rows and answers with its picks.

The numbering is the same in both turns: it is the position in the full pool,
never the position in whatever subset was sent.
"""
import logging
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from planner.generate import ai
from planner.generate.llm_backend import (
    CLAUDE_MODEL,
    CLI_LABELS,
    CLI_NAMES,
    PICTURE_OUT,
    Cancelled,
    call_claude_cli,
    call_cli_on_picture,
    call_codex_cli,
    call_opencode_cli,
    call_own_cli,
    is_transient,
    own_program,
    picture_file_name,
    raise_if_cancelled,
)
from planner.generate.llm_catalog import (
    SEARCH_CONTRACT,
    catalog_rows,
    default_queries,
    library_summary,
    played_together,
    pool_dance,
    run_queries,
)
from planner.generate.llm_reply import parse_queries, parse_reply
from planner.generate.scoring import HIGHER_CLASSES
from planner.models import DANCE_NAMES, TEMPO_RANGES
from planner.music.sound import sound_codes

log = logging.getLogger("dancesport.llm")


# The editable half of the prompt: what the user considers a good playlist. Shown
# in the dialog, saved to gui_settings.json, resettable to exactly this text.
DEFAULT_RULES = """\
You are the music director of a dancesport event. Build the playlist a good DJ
would build:

• Tempo first. Every track must sit inside the TSO range given for its dance.
  Prefer the middle of the range; an edge tempo only when nothing better fits.
• Never use the same track twice — Paso Doble is the only exception, there are
  simply too few usable pieces.
• Keep one heat coherent: no jump from a 1930s big band to a 2020s electro
  cover inside the same heat.
• Spread artists, eras and arrangements over the whole event. The same artist
  should not come back within a round.
• The later the round, the stronger the track. Save the crowd-pleasers and the
  well-known recordings for the final. The "fin" and "sem" columns say which
  tracks a past final and semifinal really used — build those two rounds out of
  them, each from its own column, and leave the high-"pop" titles that have
  never been in either to the preliminaries.
• Every Paso Doble must have the classic "España cañí" highlight structure.
• Lean on proven tracks (a high play count) but mix in a few fresh ones, so the
  event does not sound exactly like last year's.
• Watch the energy curve: open friendly, build through the round, do not put
  the two most driving tracks back to back.
"""


# The half the user does NOT edit — how the answer has to come back.
OUTPUT_CONTRACT = """\
Answer with ONE JSON object and nothing else. No prose, no markdown fence.

{"playlist": [{"n": <catalog number>, "round": "<round name>", "heat": <int>,
               "why": "<why THIS track, in a few words>"}],
 "notes": "<two sentences on what you went for>"}

Rules for the answer:
• "n" must be a number from the rows you were shown. Never invent a track,
  and never guess a number you did not see.
• List the tracks in playing order.
• Leave out "round" and "heat" when no round structure was requested.
• Do not repeat a number (Paso Doble excepted).
• "why" is read afterwards by the person running the event, so give the real
  reason — the tempo, the play history, how it sounds, what it follows — not a
  rewording of the title. One short clause is enough.
"""


def rules_to_remember(rules: str) -> str:
    """What to persist for the rule set the user has just run with.

    An UNTOUCHED default is remembered as "" — the dialog reads an empty setting
    as "use DEFAULT_RULES", so this version's wording never gets frozen into the
    settings file where a later change to the shipped rules could not reach it.
    That is not hypothetical: the rules said nothing about the "fin" / "sem"
    columns for a while because a saved copy from before them was shadowing the
    default. Anything the user actually typed comes back verbatim."""
    return "" if rules.strip() == DEFAULT_RULES.strip() else rules


def _tempo_note(dances: list[str], dance_class: str) -> str:
    parts = []
    for d in dances:
        lo, hi = TEMPO_RANGES.get(d, {}).get(dance_class, (0, 0))
        if lo:
            parts.append(f"{DANCE_NAMES.get(d, d)} ({d}) {lo}-{hi}")
    return "TSO tempo (bars/minute) for this class: " + "; ".join(parts) if parts else ""


def build_prompt(rules: str, task: str, catalog: str) -> tuple[str, str]:
    """Step 2 — (system, user) for OpenRouter; the CLI gets them concatenated."""
    system = rules.strip() + "\n\n" + OUTPUT_CONTRACT
    user = (f"{task.strip()}\n\nThe tracks you asked for — pick only from "
            f"these:\n{catalog}\n")
    return system, user


def build_search_prompt(rules: str, task: str, summary: str) -> tuple[str, str]:
    """Step 1 — the same rules, but what is wanted back is a set of queries."""
    system = rules.strip() + "\n\n" + SEARCH_CONTRACT
    user = f"{task.strip()}\n\nWhat the library holds for this job:\n{summary}\n"
    return system, user


# The class tags say which classes a track is cleared for. A tag that names only
# the higher classes was written for this level; one that also carries D and C
# is a title the lower classes dance well to and this one only tolerably. Past
# plays at this level overrule the tag: somebody put that track in a real B/A/S
# list on purpose. Sent for the B, A and S classes only.
COMPETITION_PROMPT = """This is a higher-class event (B, A or S): prefer tracks whose tags name only the
higher classes (no D, no C) — the "focus" query key finds exactly those. Avoid
the ones tagged D or C as well unless their pop count says they have been
played at this level before; those were chosen deliberately and are fine.
"""


def competition_task(style: str, age: str, dance_class: str,
                     dances: list[str], rounds, brief: str,
                     prompt: str = "") -> str:
    """The 'what to build' half for a competition: rounds, heats, dances.

    `prompt` is the user's edit of COMPETITION_PROMPT; empty means the shipped one."""
    lines = [f"Build the music for a {age} {dance_class}-class {style} competition.",
             "Rounds and how many songs of EVERY dance each one needs:"]
    lines.extend(f"  • {rc.name}: {rc.heats} heat(s) × "
                 f"{len(dances)} dances = {rc.heats * len(dances)} songs"
                 for rc in rounds)
    lines.append("Dance order inside every heat: "
                 + ", ".join(f"{DANCE_NAMES.get(d, d)} ({d})" for d in dances))
    total = sum(rc.heats for rc in rounds) * len(dances)
    lines.append(f"That is {total} songs in total. Fill every slot.")
    note = _tempo_note(dances, dance_class)
    if note:
        lines.append(note)
    if dance_class in HIGHER_CLASSES:
        lines.append(prompt.strip() or COMPETITION_PROMPT.strip())
    if brief.strip():
        lines.append(f"\nExtra wishes for this event: {brief.strip()}")
    return "\n".join(lines)


# What a wish list is, in the user's reach: how the sheet is to be read and when
# a wish may be answered with something else. The search steps below it are
# mechanics (they name query keys the code understands), so they stay fixed.
WISH_PROMPT = """The playlist IS the wish list: one track per wish and NOTHING else. Do not add a
track to round the list out, to balance the dances, to fill a heat or to make
it flow better — four wishes are a playlist of four tracks. The rules you were
given say how to choose between the candidates for a wish; in this mode they
never add one of their own.

They are written the way the user found it easiest: one wish per line, a
sentence describing what should be in the list, a whole sheet pasted in with a
column per dance, or any mixture of those. Read them the way a colleague handed
the same note would, and do not expect a fixed layout.

What to look out for:
  • A two-letter code beside a title names its dance, and in a table it can
    stand in the header row for the whole column (lw = Slow Waltz /
    Langsamer Walzer, t / ta = Tango, ww = Viennese Waltz / Wiener Walzer,
    sf = Slowfox, qs = Quickstep, sb / sa = Samba, cc = Cha Cha,
    rb / ru = Rumba, pd = Paso Doble, ji = Jive).
  • The titles are SHORTENED and often misspelt — 'melacol?a lw' is the Slow
    Waltz called Melancolía. Work out what was meant.
  • ! or !! after a title marks one the user especially wants. Those must be in
    the list; if one cannot be found at all, say so in "notes".
  • A wish with no dance code takes the dance of its column, or of the sentence
    it stands in. If nothing says, the track itself does.
  • Anything that is not a title is an instruction about the list — follow it.

Where a wish NAMES a track, pick the ONE catalog row that really is it. A track
that merely sounds similar is not what was asked for — if a named wish is not
in the library, leave it out and say so in "notes" instead of filling the gap
with something else. Where a wish only DESCRIBES what is wanted, the choice is
yours; say in "why" which wish that pick answers. Either way it stays one track
per wish, and the playlist ends where the wishes end.
"""

# How the lookup is done: the query keys here are the ones run_queries reads.
WISH_SEARCH = (
    'Use the "search" query key in step 1 to look each wished title up — a '
    "short, distinctive part of the title (no accents, no punctuation) finds "
    'it, and "dance" narrows it to the right dance. Ask for the wishes you are '
    "least sure about with a wider search rather than a narrower one.\n\n"
    'ONE query per wish, and put "limit": 8 on each of them. The row budget is '
    "shared: at 60 rows a wish the later wishes get nothing back, and a wish "
    "you never saw is a wish you cannot pick.")


def wish_task(wishes: str, brief: str = "", prompt: str = "") -> str:
    """The 'what to build' half for a list of titles the user pasted.

    The wishes come off a sheet of paper, not out of a database: shortened,
    mistyped, sometimes only half a title, with the dance in a code next to it
    and the important ones marked with an exclamation mark. The model's job is
    the lookup — find the library track each line means — and then the order.
    `prompt` is the user's edit of WISH_PROMPT; empty means the shipped one."""
    lines = [
        "Build ONE flat playlist out of the wishes below, in the order they "
        "are written.",
        "",
        prompt.strip() or WISH_PROMPT.strip(),
        "",
        WISH_SEARCH,
        "",
        "The wishes:",
        wishes.strip(),
    ]
    if brief.strip():
        lines.append(f"\nWhat this list is for: {brief.strip()}")
    return "\n".join(lines)


# How many titles the model may swap per variant and competition. The drafts
# are already sound; this is a second opinion, not a rewrite.
EVENT_MAX_SWAPS = 6

# The contract for refining an event day: swaps against drafts it was shown.
EVENT_CONTRACT = """\
Answer with ONE JSON object and nothing else. No prose, no markdown fence.

{"swaps": [{"variant": "<variant key>", "round": "<round name>",
            "heat": <heat number, 1 = first>, "dance": "<dance code>",
            "n": <catalogue number>, "why": "<why THIS track, in a few words>"}],
 "notes": {"<variant key>": "<one sentence on what you changed and why>"}}

Rules for the answer:
• A swap puts row "n" into exactly that slot of that variant's draft. Swap only
  where it clearly makes the slot better; an empty "swaps" list is a fine
  answer when the draft already holds up.
• "n" must be a number from the catalogue you were shown, and the row's dance
  must be the slot's dance. Never invent a track.
• A variant plays no title twice in the whole day (Paso Doble only not twice
  in a round). Do not swap in a title that variant already has in another
  slot, and leave the rows marked used=yes alone — another competition of the
  day has them.
• At most %d swaps per variant.
• For "like_last_year" and "last_year_renewed" last year's titles stay. A
  swap there is only OFFERED next to the title as a replacement, so name the
  one you would really offer in place of the "→ suggested" title.
• "why" is read by the person running the event: the real reason — tempo,
  play history, how it sounds, what it follows — in one short clause.
"""


def event_task(label: str, style: str | None, dance_class: str,
               dances: list[str], rounds, drafts: dict, intents: dict,
               lost: Sequence[str] = ()) -> str:
    """The 'what to check' half for one competition of an event day.

    `drafts` is {variant: [(round, heat, dance, n, tier, source, suggested_n)]}
    in playing order; `intents` says in a sentence what each variant is for.
    `lost` lists the swaps an earlier look proposed that did not go in."""
    kind = f"{style} " if style else "mixed-style "
    lines = [f"An event day is planned in {len(drafts)} variants. Check the "
             f"{kind}competition \"{label}\" ({dance_class}-class) in each of "
             "them and swap titles where a better one is in the catalogue.",
             "Rounds and heats:"]
    lines.extend(f"  • {rc.name}: {rc.heats} heat(s) × {len(dances)} dances"
                 for rc in rounds)
    lines.append("Dance order inside every heat: "
                 + ", ".join(f"{DANCE_NAMES.get(d, d)} ({d})" for d in dances))
    note = _tempo_note(dances, dance_class)
    if note:
        lines.append(note)
    lines += ["",
              "Where a title comes from, its tier:",
              "  event   — this event played it for this competition in an "
              "earlier year",
              "  class   — other events played it for this class",
              "  new     — came into the archive in the last 24 months, never "
              "played at this class; its source says how much it sounds like "
              "one of those (timbre)",
              "  rare    — played at most twice at this class so far, new "
              "titles included; "
              "its source says how often and what it sounds like",
              "  library — the rest of the library that fits the class"]
    for variant, slots in drafts.items():
        lines += ["", f'Draft "{variant}" — {intents.get(variant, "")}']
        for rnd, heat, dance, n, tier, source, suggested in slots:
            if n is None:
                lines.append(f"  {rnd} heat {heat} {dance}: (empty)")
                continue
            line = f"  {rnd} heat {heat} {dance}: #{n} {tier}"
            if source:
                line += f" · {source[:80]}"
            if suggested is not None:
                line += f" → suggested #{suggested}"
            lines.append(line)
    if lost:
        lines += ["", "A second look. These swaps from your first answer did not "
                  "go in — mostly because a more important competition of the "
                  "day took the title first:"]
        lines += [f"  {x}" for x in lost]
        lines.append("Those titles stay out. Where the slot is still weak, find "
                     "another title for it; improve elsewhere only where it "
                     "clearly helps.")
    return "\n".join(lines)


def build_event_prompt(rules: str, task: str, catalog: str) -> tuple[str, str]:
    """(system, user) for the event refine — the rules, then the swap contract."""
    system = rules.strip() + "\n\n" + EVENT_CONTRACT % EVENT_MAX_SWAPS
    user = (f"{task.strip()}\n\nThe catalogue — swap in only these rows:\n"
            f"{catalog}\n")
    return system, user


# What a flat list is for. The rules are written for a competition, so each kind
# says first that their rounds and finals do not apply here.
FLAT_PROMPTS = {
    "party": """\
This is a party list, not a competition: whatever the rules say about rounds,
heats and finals does not apply. People dance for fun and the floor has to stay
full.
• Prefer titles people know and like: a high "pop" count, well-known songs and
  recordings. The strongest tracks are welcome anywhere, not saved for the end.
• Mix the dances: Standard, Latin and social dances such as Discofox or Salsa
  when the catalogue has them. Never more than three tracks of one dance in a
  row, and every couple should get something to dance soon.
• Keep the energy up, with a quieter track now and then so people can breathe.
  Start friendly and let the end of the list be the high point.
""",
    "warmup": """\
This is a warm-up list, not a competition: whatever the rules say about rounds,
heats and finals does not apply. Couples warm up on the floor before their
competition starts, so it has to feel like training and be easy to dance to.
• Competition dances only, drawn in rounds of three dances, taking turns
  between Standard (LW, TG, WW, SF, QS) and Latin (SA, CC, RB, PD, JI), so that
  every dance comes up regularly.
• Steady, moderate tempos from the middle of the TSO range. A clear beat matters
  more than a famous song. A title tagged "eintanzen" is meant for this.
• Keep the energy even, with no build-up and no climax.
• Leave the strongest tracks to the competition: prefer titles with no "fin" or
  "sem" count over the ones a final really used.
""",
}


def flat_task(count: int, brief: str, kind: str, prompt: str = "") -> str:
    """`prompt` is the user's edit of the kind's prompt; empty means the shipped one."""
    lines = [f"Build ONE flat playlist of about {count} tracks, in playing order.",
             "No rounds, no heats — just the order they get played in.",
             "", (prompt.strip() or FLAT_PROMPTS[kind].strip())]
    if brief.strip():
        lines.append(f"\nWhat this list is for: {brief.strip()}")
    return "\n".join(lines)


# How long to wait before asking a wobbling host again. Three tries on top of
# the first one: a 529 usually clears inside a minute, and a run that has
# already spent minutes building its prompt is worth two more.
RETRY_WAITS = (10, 30, 60)


def _try_backend[T](call: Callable[[], T], label: str, *, on_step=None, sleep=time.sleep,
                    cancel=None) -> T:
    """Run one backend, giving a server-side wobble 10s, 30s and 60s to pass.

    Every attempt but the last is followed by a transcript note, so a run that
    is quietly waiting out a 529 does not look like a run that has hung. A
    stop cuts the wait short, and an answer that lands after it is dropped.

    A model that went silent is asked once more at once: that is a stuck request
    more often than a busy host. Silent twice, it is the other backend's turn.
    """
    stalled = False
    for attempt, wait in enumerate(RETRY_WAITS + (None,), start=1):
        raise_if_cancelled(cancel)
        try:
            answer = call()
            raise_if_cancelled(cancel)
            return answer
        except Exception as exc:
            raise_if_cancelled(cancel)      # the stop cut the request short
            if isinstance(exc, ai.NoOutput) and not stalled and wait is not None:
                stalled = True
                log.warning("🤖 %s went silent, asking once more\n"
                            "error: %s", label, exc)
                _step(on_step, "note", f"⏳ {label} — no output",
                      f"{exc}\n\nAsking once more.")
                continue
            if wait is None or not is_transient(exc):
                raise
            log.warning("🤖 %s wobbled, asking again in %ds\n"
                        "attempt: %d of %d\n"
                        "error: %s",
                        label, wait, attempt, len(RETRY_WAITS) + 1, exc)
            _step(on_step, "note",
                  f"⏳ {label} — attempt {attempt} of {len(RETRY_WAITS) + 1}",
                  f"{exc}\n\nServer-side hiccup. Asking again in {wait}s.")
            if cancel is not None:
                cancel.wait(wait)
            else:
                sleep(wait)
    raise AssertionError("the last attempt returns or raises")


def _ask(system: str, user: str, *, model: str, config_dir: str,
         timeout: int, on_step=None, sleep=time.sleep,
         cancel=None, host: dict | None = None) -> tuple[str, str]:
    """One question, whichever backend answers it. Returns (text, backend).

    Tier 1 is the CLI ⚙ Settings → 🤖 AI names (claude, codex, opencode or an own command;
    claude's model comes from the caller, the others' from the config), unless
    the settings put the host first;
    anything that goes wrong there — CLI missing, login expired, a timeout —
    falls through to the other one. The OpenAI-compatible backend is OpenRouter
    unless the config names another host. Each tier gets the retries above
    first, so a passing 529 costs a wait, not the fallback. Only when BOTH fail
    does this raise, and the message then names both failures.

    `host` (api_key, model, base_url) overrides the stored host for this
    question: what a dialog shows, even when saving it failed.
    """
    cfg = {**ai.load_openrouter_config(), **(host or {})}
    base = cfg.get("base_url", "")
    host_name = ai.api_host(base)

    cli, cli_model, extra = _chosen_cli(cfg, model)
    runner = {"claude": call_claude_cli, "codex": call_codex_cli,
              "opencode": call_opencode_cli, "own": call_own_cli}[cli]

    def by_cli() -> str:
        return runner(system + "\n\n" + user, model=cli_model, timeout=timeout,
                      config_dir=config_dir, cancel=cancel, **extra)

    def by_host() -> str:
        return ai.openrouter_chat(cfg["api_key"], cfg["model"], system, user,
                                  timeout=timeout, base_url=base, cancel=cancel)

    tiers = [(CLI_LABELS[cli], by_cli, _cli_backend(cli, cli_model, extra)),
             (host_name, by_host, f"{host_name} ({cfg['model']})")]
    return _first_answer(tiers, cfg.get("ask_first"), on_step=on_step, sleep=sleep,
                         cancel=cancel)


def _chosen_cli(cfg: dict, model: str) -> tuple[str, str, dict]:
    """(cli, its model, what else its runner needs) as ⚙ Settings → 🤖 AI
    names it. claude's model comes from the caller, codex's and opencode's
    from the config; the own command brings its line and shell."""
    cli = str(cfg.get("cli")) if cfg.get("cli") in CLI_NAMES else "claude"
    cli_model = model if cli == "claude" else (cfg.get("cli_models") or {}).get(cli, "")
    extra: dict = {}
    if cli == "own":
        own = cfg.get("own_cli")
        if not isinstance(own, dict):
            own = {}
        extra = {"command": str(own.get("command", "")), "shell": str(own.get("shell", "program"))}
    return cli, cli_model, extra


def _cli_backend(cli: str, cli_model: str, extra: dict) -> str:
    """The tier's name in a result: an own command by its program only, as
    the rest of its line may hold a key."""
    shown = own_program(extra["command"]) if cli == "own" else cli_model
    return f"{CLI_LABELS[cli]} ({shown or 'default'})"


def _first_answer[T](tiers: list[tuple[str, Callable[[], T], str]], host_first, *,
                     on_step=None, sleep=time.sleep, cancel=None) -> tuple[T, str]:
    """The answer of the first of `tiers` (label, call, backend) that gives
    one, CLI first unless `host_first`; with the backend that gave it. Each
    tier gets the retries of _try_backend. Raises naming every failure."""
    if host_first:
        tiers = tiers[::-1]
    failures = []
    for label, call, backend in tiers:
        try:
            return _try_backend(call, label, on_step=on_step, sleep=sleep,
                                cancel=cancel), backend
        except Cancelled:
            raise
        except Exception as exc:
            log.warning("🤖 %s failed: %s", label, exc)
            failures.append(f"{label} — {exc}")

    raise RuntimeError("Both backends failed.\n\n" + "\n\n".join(failures))


# What the CLI is told on top of the painting prompt: it has no image model,
# so it edits the picture with a script.
PAINT_BY_SCRIPT = (
    "\n\nThe picture is the file %(name)s in this folder. Look at it first, "
    "then edit it with a script (Python with Pillow or numpy, whatever is "
    "installed): cover each piece of text with the scenery around it and widen "
    "the picture to 16:9. Save the result as %(out)s in this folder and change "
    "no file outside it. Answer with one line saying what you did.")


def _picture_tiers(cfg: dict, by_cli, by_host, model: str) -> list:
    """The chosen CLI on a copy of the picture, and the host."""
    host = ai.api_host(cfg.get("base_url", ""))
    cli, cli_model, extra = _chosen_cli(cfg, model)
    return [(CLI_LABELS[cli], by_cli, _cli_backend(cli, cli_model, extra)),
            (host, by_host, f"{host} ({cfg.get('model', '')})")]


def _picture_cli(cfg: dict, model: str) -> dict:
    """What call_cli_on_picture needs to run the chosen CLI."""
    cli, cli_model, extra = _chosen_cli(cfg, model)
    return {"cli": cli, "model": cli_model, **extra}


def ask_about_picture(system: str, ask_text: str, host_parts: list, picture: str, *,
                      model: str, config_dir: str, timeout: int = 300,
                      cancel=None, on_step=None) -> tuple[str, str]:
    """One question about the picture at `picture`. Returns (text, backend).

    The claude CLI reads a copy of the picture in a folder of its own; the
    host gets `host_parts` (the text and the picture as a data URL). Tier
    order as in _ask. `on_step` watches the exchange as in search_rows."""
    cfg = ai.load_openrouter_config()
    _step(on_step, "sent", "The picture and the question",
          f"{system}\n\n{ask_text}\n\n[picture: {Path(picture).name}]")

    def by_cli() -> str:
        name = picture_file_name(picture)
        said, _ = call_cli_on_picture(
            prompt=f"{system}\n\n{ask_text}\n\nThe picture is the file {name} in this "
            "folder: read it first.", picture=picture, timeout=timeout,
            config_dir=config_dir, cancel=cancel, **_picture_cli(cfg, model))
        return said

    def by_host() -> str:
        return ai.openrouter_chat(cfg.get("api_key", ""), cfg.get("model", ""), system,
                                  host_parts, timeout=timeout,
                                  base_url=cfg.get("base_url", ""), cancel=cancel)

    text, backend = _first_answer(_picture_tiers(cfg, by_cli, by_host, model),
                                  cfg.get("ask_first"), on_step=on_step, cancel=cancel)
    _step(on_step, "received", f"Its colours and font — {backend}", text)
    return text, backend


def paint_picture(prompt: str, picture: str, references: list, *, image_model: str,
                  check: Callable[[bytes], None], model: str, config_dir: str,
                  timeout: int = 600, cancel=None, on_step=None) -> tuple[bytes, str]:
    """The picture at `picture` painted again as `prompt` says. Returns
    (the new picture's bytes, backend).

    The claude CLI edits a copy with a script; the host's image model paints
    from `references`. `check` raises ValueError for bytes that are no usable
    picture, which sends the run on to the other tier. `on_step` watches the
    exchange as in search_rows."""
    cfg = ai.load_openrouter_config()
    _step(on_step, "sent", "The picture to paint again",
          f"{prompt}\n\n[picture: {Path(picture).name}]")
    told: list[str] = []    # the CLI's one line on what its script did

    def by_cli() -> bytes:
        said, data = call_cli_on_picture(
            prompt=prompt + PAINT_BY_SCRIPT % {"name": picture_file_name(picture),
                                               "out": PICTURE_OUT},
            picture=picture, paint=True, timeout=timeout,
            config_dir=config_dir, cancel=cancel, **_picture_cli(cfg, model))
        if data is None:
            raise RuntimeError(f"saved no {PICTURE_OUT}: {said.strip()[:300]}")
        try:
            check(data)
        except ValueError as exc:
            # Why the picture is refused is its own line ("no text left to cover").
            why = " — ".join(filter(None, [str(exc), said.strip()[:300]]))
            # The watcher sees that answer too, not only the error at the end.
            _step(on_step, "received",
                  f"Its picture, not used — {_cli_backend(*_chosen_cli(cfg, model))}",
                  "\n\n".join(filter(None, [said.strip(), str(exc)])))
            raise ValueError(why) from exc
        told.append(said.strip())
        return data

    def by_host() -> bytes:
        data = ai.openrouter_image(cfg.get("api_key", ""), image_model, prompt, references,
                                   base_url=cfg.get("base_url", ""), cancel=cancel)
        check(data)
        return data

    data, backend = _first_answer(_picture_tiers(cfg, by_cli, by_host, model),
                                  cfg.get("ask_first"), on_step=on_step, cancel=cancel)
    _step(on_step, "received", f"The painted picture — {backend}",
          "\n\n".join([f"{len(data) // 1024} KB", *filter(None, told)]))
    return data, backend


def _step(on_step, role: str, title: str, text: str) -> None:
    """Hand one line of the exchange to whoever is watching, if anyone is.

    `role` is 'sent' (we asked), 'received' (the model answered) or 'note'
    (what the program did in between, e.g. running the queries). A watcher that
    throws must not sink a run that is otherwise fine."""
    if on_step is None:
        return
    try:
        on_step(role, title, text)
    except Exception:
        log.exception("🤖 Transcript watcher failed")


def search_rows(rules: str, task: str, candidates, *, model: str = CLAUDE_MODEL,
                config_dir: str = "", timeout: int = 600, dance_class=None,
                used_paths=(), on_step=None, sound=None,
                cancel=None) -> list[int]:
    """Step 1: let the model say which slice of the library it wants to see.

    Returns the pool positions to show it. A search round that fails outright,
    or answers with nothing usable, falls back to `default_queries` instead of
    sinking the run — the picking turn is the one that matters, and it reports
    a dead backend on its own.
    """
    summary = library_summary(candidates, dance_class=dance_class,
                              used_paths=used_paths, sound=sound)
    system, user = build_search_prompt(rules, task, summary)
    _step(on_step, "sent", "1 · What the model is asked to search",
          system + "\n\n" + user)
    try:
        raw, backend = _ask(system, user, model=model, config_dir=config_dir,
                            timeout=timeout, on_step=on_step, cancel=cancel)
        _step(on_step, "received", f"1 · Its queries — {backend}", raw)
        queries = parse_queries(raw)
        log.info("🤖 search round via %s\n"
                 "queries: %d", backend, len(queries))
    except Cancelled:
        raise
    except Exception as exc:
        log.warning("🤖 search round failed, sweeping instead: %s", exc)
        _step(on_step, "note", "1 · The search round failed",
              f"{exc}\n\nSweeping the pool instead.")
        queries = []

    numbers = run_queries(queries, candidates, dance_class=dance_class,
                          used_paths=used_paths, sound=sound,
                          cancel=cancel) if queries else []
    if not numbers:
        # No queries, or only queries that match nothing. Sweep the pool, or
        # step 2 would be handed an empty catalog and could pick nothing.
        numbers = run_queries(default_queries(candidates), candidates,
                              dance_class=dance_class, used_paths=used_paths,
                              sound=sound, cancel=cancel)
    log.info("🤖 search round done\n"
             "queries: %d\n"
             "rows: %d of %d in the pool", len(queries), len(numbers),
             len(candidates))
    _step(on_step, "note", "1 · What the queries found",
          f"{len(queries)} quer{'y' if len(queries) == 1 else 'ies'} → "
          f"{len(numbers)} of {len(candidates)} tracks in the pool.")
    return numbers


def ask_playlist(rules: str, task: str, candidates, *,
                 model: str = CLAUDE_MODEL, config_dir: str = "",
                 timeout: int = 600, dance_class=None, used_paths=(),
                 on_step=None, playlists_of=None,
                 cancel=None) -> tuple[list[dict], str, str]:
    """Ask for a playlist over `candidates`. Returns (picks, notes, backend).

    Two turns: the model searches the pool, then picks out of what came back.
    The numbers in `picks` are positions in `candidates`, not in the subset it
    was shown, so `assemble_grid` resolves them without knowing about the
    search at all.

    Both turns carry what the database knows about the sound of a track (the
    snd digits, see planner.music.sound) and, if `playlists_of` is given, which of
    the rows on the table have been played in the same events before.

    `on_step(role, title, text)` gets every prompt and every reply as they
    happen, so the window can show the exchange while it runs.
    """
    sound = sound_codes(candidates, dance_of=pool_dance)
    numbers = search_rows(rules, task, candidates, model=model,
                          config_dir=config_dir, timeout=timeout,
                          dance_class=dance_class, used_paths=used_paths,
                          on_step=on_step, sound=sound, cancel=cancel)
    rows = catalog_rows(candidates, numbers, dance_class=dance_class,
                        used_paths=used_paths, sound=sound)
    together = played_together(numbers, candidates, playlists_of)
    if together:
        rows += "\n\n" + together
    system, user = build_prompt(rules, task, rows)
    _step(on_step, "sent", "2 · The tracks it may pick from",
          system + "\n\n" + user)
    raw, backend = _ask(system, user, model=model, config_dir=config_dir,
                        timeout=timeout, on_step=on_step, cancel=cancel)
    _step(on_step, "received", f"2 · Its playlist — {backend}", raw)
    payload = parse_reply(raw)
    # Only the rows it was shown can be picked: any other number is one the
    # model made up, and it would pull a pool track it never saw into the deck.
    offered = set(numbers)
    picks = [p for p in payload["picks"] if p["n"] in offered]
    stray = [p["n"] for p in payload["picks"] if p["n"] not in offered]
    if stray:
        _step(on_step, "note", "Numbers it was never shown",
              "Dropped: " + ", ".join(map(str, stray)))
    if not picks:
        raise RuntimeError("the answer named none of the tracks it was shown")
    log.info("🤖 playlist via %s\n"
             "rows offered: %d\n"
             "picks: %d\n"
             "dropped, not offered: %d",
             backend, len(numbers), len(picks), len(stray))
    return picks, payload["notes"], backend
