"""🧒 Whether a title is for kids: the one rule every reader of the kid flag
asks (the library filter, the Kids column, the generators, Ask AI, the
lyrics dialog).

The operator's own flag wins both ways. Without it the analysis decides: a
swear word heard means not for kids, a "maybe" word (sex) a maybe, and a song
transcribed in full without either is fine. Anything else, a failed or
skipped file or no transcript at all, is unknown: no hit is no proof when
nothing was heard.

Jev (planner.lyrics.ai_check) reads what the lines mean. Where it and the
word lists disagree, the title is a maybe, for the operator to settle
(Marcel 2026-12-01: "if our short list says yes it is profan but not jev
than it is probably an error"): a word hit Jev clears, or a song Jev marks
that the lists heard nothing in. An "(Explicit)" in the file name is the
label's own word, not a misheard one, and Jev does not clear it.
"""
from planner.lyrics import ai_check, store

UNSUITABLE = "unsuitable"
MAYBE = "maybe"
FINE = "fine"

# Why a title is a maybe (maybe_reason).
MAYBE_WORDS = "maybe_words"
MAYBE_TITLE = "maybe_title"
AI_CLEARED = "ai_cleared"
AI_ONLY = "ai_only"


def kid_verdict(derived: dict | None, status: str | None, manual: bool | None,
                jev: dict | None = None) -> str | None:
    """UNSUITABLE, MAYBE, FINE, or None when nothing is known. `jev` is the
    pinned model's answers, None when it did not read the title."""
    if manual is not None:
        return UNSUITABLE if manual else FINE
    if derived is None:
        return None
    jev_says = _jev_says(jev)
    if derived.get("kid_unsuitable") is True:
        cleared = jev_says is False and _heard(derived) and not _printed(derived)
        return MAYBE if cleared else UNSUITABLE
    # The title is known whatever the transcriber did: before the status gate.
    if derived.get("title_maybe"):
        return MAYBE
    if jev_says:
        return MAYBE
    if (status or store.STATUS_OK) != store.STATUS_OK:
        return None
    return MAYBE if derived.get("kid_maybe") else FINE


def maybe_reason(derived: dict | None) -> str:
    """Why a MAYBE verdict is one: AI_CLEARED a swear word heard that Jev
    clears, MAYBE_WORDS a mild or sexual word heard, AI_ONLY Jev marks what
    the word lists heard nothing in."""
    derived = derived or {}
    if derived.get("kid_unsuitable") is True:
        return AI_CLEARED
    if derived.get("maybe"):
        return MAYBE_WORDS
    if derived.get("title_maybe"):
        return MAYBE_TITLE
    return MAYBE_WORDS if derived.get("kid_maybe") else AI_ONLY


def _jev_says(jev: dict | None) -> bool | None:
    """True Jev marks the title, False it answered and marked nothing, None
    it did not read it or refused every question."""
    if not jev or all(p is None for p in jev.values()):
        return None
    return bool(ai_check.unsuitable(jev))


def _heard(derived: dict) -> bool:
    """The flag came from a word in the lyrics, not from the file name."""
    return bool(derived.get("profanity") or derived.get("masked"))


def printed_in_title(derived: dict) -> bool:
    """A swear word the title prints: the label's word, not a misheard one."""
    return bool(derived.get("title_swear"))


def _printed(derived: dict) -> bool:
    """The name flags it too, so Jev clearing a heard word does not clear it."""
    return bool(derived.get("explicit_name")) or printed_in_title(derived)


def _pinned(found: tuple[str, dict] | None) -> dict | None:
    return found[1] if found and found[0] == ai_check.MODEL else None


def jev_of(fp: str) -> dict | None:
    """The pinned model's stored answers for one title, None without them."""
    return _pinned(store.ai_of(fp))


def verdicts() -> dict[str, str]:
    """{fp: verdict} of every title something is known of, in one read."""
    manual = store.kid_overrides()
    jev = store.ai_all()
    found = {fp: kid_verdict(derived, status, manual.get(fp), _pinned(jev.get(fp)))
             for fp, (derived, status) in store.kid_rows().items()}
    found.update({fp: kid_verdict(None, None, flag) for fp, flag in manual.items()})
    return {fp: v for fp, v in found.items() if v is not None}


def with_verdict(*wanted: str) -> set[str]:
    """The fingerprints whose verdict is one of `wanted`."""
    return {fp for fp, v in verdicts().items() if v in wanted}


def verdict_of(fp: str) -> str | None:
    found = store.get(fp)
    return kid_verdict(found.derived if found else None, found.status if found else None,
                       store.kid_override(fp), jev_of(fp))
