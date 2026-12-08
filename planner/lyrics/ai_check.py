"""📝🤖 A second opinion on a transcript: Jev, TypeSafe's decision model, asked
through OpenRouter's Decisions API whether the lyrics suit children.

The word lists only see words; Jev reads what the lines mean, so it can
catch innuendo the lists miss. It answers each question with a probability,
no text. Those are stored as they come (planner.lyrics.store.put_ai), and
`unsuitable` decides with THRESHOLD when they are read, so a new threshold
needs no new requests.

Opt-in only (the AI tab's lyrics check): the transcript leaves the PC. The
text and the title (the file name without its folders) are sent, never a
path, which can carry a name. The title is read as well as the lyrics
(Marcel 2026-12-06: "ask jev should do both"): a "Naked" whose transcript is
only "[Music]" is still judged by its name.
"""
import http.client
import json
import urllib.error
import urllib.request

import planner.config
from planner import secret_store
from planner.tls import tls_context

DECISIONS_URL = "https://openrouter.ai/api/alpha/decisions"


# Pinned: probabilities differ between versions, and a stored answer names
# the model that gave it.
MODEL = "typesafe/jev-1.14"


# Above about 32 KB of text Jev switches to a slower, less accurate mode.
# A song is 1-3 KB; a looped transcript is cut, not sent whole.
MAX_BYTES = 30_000


# A question at or above this probability marks the track.
THRESHOLD = 0.7


QUESTIONS = {
    "profanity": "The song title in `title` or the song lyrics in `lyrics` contain "
                 "swearing, slurs or crude insults.",
    "sexual": "The song title in `title` or the song lyrics in `lyrics` describe or "
              "allude to sex, sexual acts, nudity or sexual body parts.",
    "drugs": "The song title in `title` or the song lyrics in `lyrics` celebrate "
             "drug use or getting drunk.",
    "violence": "The song title in `title` or the song lyrics in `lyrics` describe or "
                "celebrate violence, weapons or killing.",
}


# How the window names a question that marked a track.
REASON_LABELS = {"profanity": "swearing", "sexual": "sexual", "drugs": "drugs",
                 "violence": "violence"}


# OpenRouter refuses every further request too: a bad key, no credits, the
# rate limit.
STOP_CODES = (401, 402, 403, 429)


class AiCheckError(RuntimeError):
    """One request failed; the next track may get through."""


class AiCheckStop(AiCheckError):
    """The key or the account cannot ask any more: stop asking for this run."""


# Jev's own OpenRouter key in the OS credential store, for when the chat runs
# on another host's key (Mammouth): the Decisions API is OpenRouter's alone.
JEV_KEY_NAME = "openrouter_jev_key"


def jev_key() -> str | None:
    return secret_store.get(JEV_KEY_NAME)


def save_jev_key(key: str) -> bool:
    """Keep `key`, or forget it when empty; False when that did not land."""
    if key:
        return secret_store.put(JEV_KEY_NAME, key)
    return secret_store.delete(JEV_KEY_NAME) or not secret_store.get(JEV_KEY_NAME)


def configured_key() -> str | None:
    """The key to ask Jev with, when the AI tab switched the lyrics check on:
    Jev's own key, else the chat key if that one is OpenRouter's."""
    from planner.generate import ai
    cfg = ai.load_openrouter_config()
    if not cfg.get("lyrics_check"):
        return None
    if own := jev_key():
        return own
    if cfg.get("api_key") and ai.is_openrouter(cfg.get("base_url", "")):
        return cfg["api_key"]
    return None


def usable_key() -> str | None:
    """configured_key, except in the player build. Marcel: no Jev tagging in
    the player build, its lyrics serve the search."""
    return None if planner.config.player_build() else configured_key()


def _cut(text: str) -> str:
    return text.encode("utf-8")[:MAX_BYTES].decode("utf-8", "ignore")


def ask(api_key: str, text: str, title: str, *, timeout: float = 30,
        urlopen=urllib.request.urlopen) -> dict:
    """{question: probability, or None where Jev refused it}. `title` is the
    file name without its folders."""
    body = json.dumps({
        "model": MODEL,
        "state": {"title": title, "lyrics": _cut(text)},
        "questions": {name: {"type": "noul", "instructions": instructions}
                      for name, instructions in QUESTIONS.items()},
    }).encode("utf-8")
    req = urllib.request.Request(DECISIONS_URL, data=body, method="POST")
    req.add_unredirected_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", "application/json")
    req.add_header("HTTP-Referer", "https://localhost/danceplaylist")
    req.add_header("X-Title", "Dancesport Playlist Planner")
    try:
        with urlopen(req, timeout=timeout, context=tls_context()) as resp:  # nosec B310: fixed URL
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        kind = AiCheckStop if exc.code in STOP_CODES else AiCheckError
        raise kind(f"openrouter.ai HTTP {exc.code}: {detail}") from exc
    except (OSError, ValueError, http.client.HTTPException) as exc:
        # HTTPException: a reply cut short (IncompleteRead) is no OSError.
        raise AiCheckError(f"openrouter.ai: {exc}") from exc
    answers = data.get("answers") if isinstance(data, dict) else None
    if not isinstance(answers, dict):
        raise AiCheckError(f"openrouter.ai sent no answers: {json.dumps(data)[:300]}")
    return {name: _probability(answers.get(name)) for name in QUESTIONS}


def _probability(answer) -> float | None:
    if isinstance(answer, dict) and answer.get("type") == "noul":
        value = answer.get("noul")
        if isinstance(value, (int, float)):
            return float(value)
    return None


def unsuitable(answers: dict) -> bool | None:
    """True when a question reached THRESHOLD; None otherwise. Like the word
    lists, Jev only ever marks a track, it never clears one: it reads a
    transcript Whisper may have misheard."""
    known = [p for p in answers.values() if p is not None]
    return True if known and max(known) >= THRESHOLD else None


def reasons(answers: dict) -> list[str]:
    """The questions that reached THRESHOLD."""
    return [name for name, p in answers.items() if p is not None and p >= THRESHOLD]
