"""📝 What a lyrics search looks for: the typed words as the word index knows
them. The index cuts a sung "don't" into "don" and "t", and people type "dont"
as often, so each word is looked for in both spellings.
"""
import itertools
import re
from typing import NamedTuple

SEARCH_WORD = re.compile(r"\w+")

APOSTROPHES = "'’‘`´"
TYPED_WORD = re.compile(rf"\w+(?:[{APOSTROPHES}]\w+)*")

# What follows the apostrophe of a contraction; the "t" only after an "n"
# (don't), or every "first" would be one.
ENDINGS = frozenset({"t", "s", "m", "d", "re", "ve", "ll"})
CONTRACTION = re.compile(r"(\w*n)(t)|(\w+?)(s|m|d|re|ve|ll)", re.IGNORECASE)

# Each word that may be a contraction doubles the phrases: past this many, the
# spelling typed is the one that counts.
MAX_PHRASES = 64

NO_APOSTROPHES = str.maketrans("", "", APOSTROPHES)


class Phrase(NamedTuple):
    """Words sung one after the other. `open_end`: the last one may be the
    beginning of a longer word, where the search is still being typed."""
    words: tuple[str, ...]
    open_end: bool


def without_apostrophes(text: str) -> str:
    return text.translate(NO_APOSTROPHES)


def phrases(query: str) -> list[Phrase]:
    """Every spelling of `query` to look for, the typed one first; none
    without a word."""
    spelled = [_spellings(word) for word in TYPED_WORD.findall(query)]
    if not spelled:
        return []
    return [Phrase(tuple(itertools.chain.from_iterable(parts)), _may_go_on(parts[-1]))
            for parts in itertools.islice(itertools.product(*spelled), MAX_PHRASES)]


def _spellings(word: str) -> list[tuple[str, ...]]:
    """`word` as the index may hold it: "don't" and "dont" both as don + t
    and as dont."""
    pieces = tuple(SEARCH_WORD.findall(word))
    if len(pieces) > 1:
        return [pieces, ("".join(pieces),)]
    contraction = CONTRACTION.fullmatch(word)
    if contraction is None:
        return [pieces]
    return [pieces, tuple(part for part in contraction.groups() if part)]


def _may_go_on(pieces: tuple[str, ...]) -> bool:
    """Not after a contraction: "it's" would go on as "it seems"."""
    return len(pieces) == 1 or pieces[-1].lower() not in ENDINGS
