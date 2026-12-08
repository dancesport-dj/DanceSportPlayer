"""🌐 A transcript in English, online and free: Google Translate's web page
(deep-translator's GoogleTranslator), and MyMemory when Google refuses (it
answers 429 to a whole computer at times). Only the lyrics text leaves the
machine, never a title or path, so the dialog's button says "online".

Google takes 5000 characters a request, MyMemory 500 and about 5000 a day
without an account: longer lyrics go in pieces, cut at line ends where a
line allows it. MyMemory has no "auto": it needs the sung language.

The failure the user sees is one of the four messages below, in our words;
the service's own text (deep-translator's is broken English) goes to the log.
"""
import logging
import threading
import time

from planner import tls

log = logging.getLogger(__name__)

GOOGLE_CHARS = 4500
MYMEMORY_CHARS = 480
MYMEMORY_URL = "https://api.mymemory.translated.net/get"
TIMEOUT = 15        # one request's wait for the server
# One translation in all: long lyrics go in many requests, and Google's
# failure falls back to MyMemory, so 15 s a request alone added up to minutes.
TOTAL_SECS = 60
clock = time.monotonic

REFUSED = ("The online translators are refusing requests from this computer "
           "for now. Try again later.")
NO_CONNECTION = "No connection to the online translators. Check the internet connection."
SERVER_ERROR = "The online translators answered with an error. Try again later."
NOTHING_BACK = "The online translators sent no translation back."
TOO_SLOW = "The online translators took too long. Try again later."


class TranslateError(Exception):
    """`str()` is one of the messages above; `detail` the service's own words."""

    def __init__(self, message: str, detail: str = ""):
        super().__init__(message)
        self.detail = detail


def to_english(text: str, lang: str | None) -> str:
    """`text` in English. `lang` is the sung language, for MyMemory; without
    it only Google is asked."""
    text = text.strip()
    if not text:
        return ""
    tls.use_os_certificates()
    deadline = Deadline(TOTAL_SECS)
    try:
        return _in_pieces(text, GOOGLE_CHARS, _google(deadline))
    except TranslateError as exc:
        if not lang or str(exc) == TOO_SLOW:
            raise
        log.info("📝🌐 Google Translate failed, asking MyMemory\nerror: %s", exc.detail)
    return _in_pieces(text, MYMEMORY_CHARS, lambda piece: _mymemory(piece, lang, deadline))


class Deadline:
    """The end of one translation's TOTAL_SECS, shared by all its requests."""

    def __init__(self, secs: float):
        self.secs = secs
        self.at = clock() + secs

    def timeout(self) -> float:
        """The next request's wait: TIMEOUT, or less when the end is nearer.
        Past the end it raises TOO_SLOW instead of asking again."""
        left = self.at - clock()
        if left <= 0:
            raise TranslateError(TOO_SLOW, f"no translation within {self.secs:g} s")
        return min(TIMEOUT, left)


def _in_pieces(text: str, size: int, one_piece) -> str:
    return "\n".join("".join(one_piece(piece) for piece in _cut(block, size))
                     for block in _blocks(text, size))


def _google(deadline: Deadline):
    """GoogleTranslator.translate, its errors as TranslateError."""
    # Here, not at the top: requests and bs4 load at the first translation, not at start.
    import requests
    from deep_translator import GoogleTranslator
    from deep_translator import google as google_module
    from deep_translator.exceptions import (
        BaseError,
        RequestError,
        ServerException,
        TooManyRequests,
    )
    wrapper = google_module.requests
    if not isinstance(wrapper, _RequestsWithTimeout):
        wrapper = _RequestsWithTimeout(requests)
        google_module.requests = wrapper
    google = GoogleTranslator(source="auto", target="en")
    # deep-translator's exceptions share no base: each kind by name.
    messages = ((TooManyRequests, REFUSED), (requests.RequestException, NO_CONNECTION),
                (RequestError, SERVER_ERROR), (ServerException, SERVER_ERROR),
                (BaseError, NOTHING_BACK))

    def translate(piece: str) -> str:
        wrapper.local.deadline = deadline
        deadline.timeout()      # past the end: TOO_SLOW, before Google is asked
        try:
            return google.translate(piece)
        except tuple(kind for kind, _ in messages) as exc:
            message = next(m for kind, m in messages if isinstance(exc, kind))
            raise TranslateError(message, str(exc) or type(exc).__name__) from exc
    return translate


class _RequestsWithTimeout:
    """The `requests` module as deep-translator's Google module sees it: its
    GoogleTranslator calls requests.get with no timeout and takes none, so a
    stalled connection hung the translation for good. The wait is the current
    translation's Deadline, per thread: the wrapper is installed once."""

    def __init__(self, requests):
        self.requests = requests
        self.local = threading.local()

    def __getattr__(self, name):
        return getattr(self.requests, name)

    def get(self, *args, **kwargs):
        deadline = getattr(self.local, "deadline", None)
        kwargs.setdefault("timeout", TIMEOUT if deadline is None else deadline.timeout())
        return self.requests.get(*args, **kwargs)


def _mymemory(piece: str, lang: str, deadline: Deadline) -> str:
    """One piece through MyMemory's API, asked directly: it answers HTTP 200
    also when it refuses, with its complaint as the "translation", which
    deep-translator's MyMemoryTranslator hands on as the text."""
    import requests
    timeout = deadline.timeout()
    try:
        resp = requests.get(MYMEMORY_URL, params={"q": piece, "langpair": f"{lang}|en"},
                            timeout=timeout)
    except requests.RequestException as exc:
        raise TranslateError(NO_CONNECTION, str(exc)) from exc
    if resp.status_code != 200:
        raise TranslateError(SERVER_ERROR, f"MyMemory HTTP {resp.status_code}")
    try:
        answer = resp.json()
        status = str(answer.get("responseStatus"))
        english = (answer.get("responseData") or {}).get("translatedText") or ""
    except (ValueError, AttributeError) as exc:
        raise TranslateError(SERVER_ERROR, f"MyMemory sent no JSON: {exc}") from exc
    if status == "429":
        raise TranslateError(REFUSED, english)
    if status != "200":
        raise TranslateError(SERVER_ERROR, f"MyMemory {status}: {english}")
    if not english:
        raise TranslateError(NOTHING_BACK, "MyMemory: empty translation")
    return english


def _blocks(text: str, size: int) -> list[str]:
    """Whole lines, gathered up to `size` characters a block; a longer line
    is a block of its own."""
    blocks, block = [], ""
    for line in text.split("\n"):
        if block and len(block) + 1 + len(line) > size:
            blocks.append(block)
            block = line
        else:
            block = f"{block}\n{line}" if block else line
    blocks.append(block)
    return blocks


def _cut(block: str, size: int) -> list[str]:
    """A block in requests of at most `size` characters."""
    return [block[i:i + size] for i in range(0, len(block), size)]
