"""The party's round order: which rounds follow each other, and how long.

A round order like "S3 M1 L3 M1" lists blocks of Standard (S), Latin (L)
and social (M, Modetänze) titles, played in turn and then again from the
top. Read by the warm-up builder, the party dialog and the party check.
"""
import re
from dataclasses import dataclass

# A social round of "1-2" titles is a draw: two rounds in three a single
# (see warmup_mode_round). Any other social round holds a fixed number.
SOCIAL_TITLES_MIXED = "1-2"


# The party's round order: blocks of Standard (S), Latin (L) and social (M,
# Modetänze) titles, played in turn and then again from the top. Marcel,
# 2026-12-01: "the 3 1 3 1 format or the 3 3 2 format maybe also the 5 5 2
# format, so flexible to configure how much ballroom, latin and social dances
# and in which reihenfolge".
ROUND_PATTERN_DEFAULT = "S3 L3 M1-2"
ROUND_PATTERN_PRESETS = ("S3 L3 M1-2", "S3 M1-2 L3 M1-2", "S3 M1 L3 M1",
                         "S3 L3 M2", "S5 L5 M2", "L5 S5 M2")
# A section has five dances, so a round holds at most five of them.
MAX_ROUND_TITLES = 5
MAX_SOCIAL_TITLES = 4
PATTERN_TOKEN = re.compile(r"([SLM])(\d)(?:-(\d))?", re.IGNORECASE)


@dataclass(frozen=True)
class RoundBlock:
    """One block of the round order: `section` "S", "L" or "M", and how many
    titles it holds ("3", or "1-2" for a social draw)."""
    section: str
    titles: str


class RoundPatternError(ValueError):
    """A round order that can't be read. `template` % `values` says why, so a
    dialog can translate the template before filling it in."""

    def __init__(self, template: str, *values):
        super().__init__(template % values)
        self.template = template
        self.values = values


def parse_round_pattern(text: str) -> list[RoundBlock]:
    """The blocks of a round order like "S3 M1 L3 M1". Commas, semicolons
    and arrows between blocks are allowed. Raises RoundPatternError."""
    words = re.split(r"[\s,;→>]+", text.strip())
    blocks = []
    for word in filter(None, words):
        m = PATTERN_TOKEN.fullmatch(word)
        if not m:
            raise RoundPatternError("“%s” is not a block like S3, L3 or M1-2", word)
        section, low, high = m.group(1).upper(), int(m.group(2)), m.group(3)
        if high is not None:
            if section != "M" or (low, int(high)) != (1, 2):
                raise RoundPatternError("“%s”: only a social block may be 1-2", word)
            blocks.append(RoundBlock(section, SOCIAL_TITLES_MIXED))
            continue
        top = MAX_SOCIAL_TITLES if section == "M" else MAX_ROUND_TITLES
        if not 1 <= low <= top:
            raise RoundPatternError("“%s”: 1 to %d titles", word, top)
        blocks.append(RoundBlock(section, str(low)))
    if not any(b.section in "SL" for b in blocks):
        raise RoundPatternError("needs at least one Standard (S) or Latin (L) block")
    for section in "SL":
        if len({b.titles for b in blocks if b.section == section}) > 1:
            raise RoundPatternError(
                "all Standard rounds hold the same number of titles, "
                "and so do all Latin rounds")
    # Standard and Latin take turns, also across the wrap back to the start:
    # the round view cuts rounds at a section change, and the party check
    # reads two of a section in a row as an edited list.
    turns = [b.section for b in blocks if b.section in "SL"]
    if len(set(turns)) == 2 and any(
            a == b for a, b in zip(turns, turns[1:] + turns[:1], strict=True)):
        raise RoundPatternError("Standard and Latin rounds take turns")
    return blocks


def round_sizes(text: str | None) -> dict[str, int]:
    """Titles per Standard ("S") and Latin ("L") round of a round order; 3
    for a section it leaves out, or for no or an unreadable order."""
    sizes = {"S": 3, "L": 3}
    try:
        blocks = parse_round_pattern(text or ROUND_PATTERN_DEFAULT)
    except RoundPatternError:
        return sizes
    for b in blocks:
        if b.section in sizes:
            sizes[b.section] = int(b.titles)
    return sizes


def opens_with_latin(round_pattern: str) -> bool:
    """Whether the round order's first competition round is a Latin one."""
    return next(b.section for b in parse_round_pattern(round_pattern)
                if b.section in "SL") == "L"


def swap_sections(round_pattern: str) -> str:
    """The round order with its Standard and Latin blocks swapped."""
    return " ".join(
        ({"S": "L", "L": "S"}.get(b.section, b.section)) + b.titles
        for b in parse_round_pattern(round_pattern))
