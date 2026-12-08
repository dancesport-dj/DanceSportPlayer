"""📝 A transcript for reading: the words that set the kid flag marked, the
"maybe" words apart, so the operator sees why a title is flagged before giving
their own word on it, and what the library's 📝 lyrics search found. Pure: the
library's row menu shows the result.
"""
import html
import re
import unicodedata

from planner.lyrics.store import SEARCH_WORD
from planner.lyrics.text_checks import lists_language, masked_hits, maybe_hits, profanity_hits

# Each mark sets its own text colour: a dark theme's text is light.
SEARCH_STYLE = "background:#ffe600; color:#000000; font-weight:bold"
SWEAR_STYLE = "background:#ffd0d0; color:#8b0000; font-weight:bold"
MAYBE_STYLE = "background:#ffd8a8; color:#5c3300"

# Where two marks overlap, the one first here wins.
PRECEDENCE = (SEARCH_STYLE, SWEAR_STYLE, MAYBE_STYLE)

# A sung word, a masked one ("f**k") included.
TOKEN = re.compile(r"[\w'’*]+")


def marked_html(text: str, derived: dict, search: str = "") -> str:
    """`text` as HTML, its hits marked, checked against the same word lists
    the analysis used (text_checks.derive), and `search` marked where the
    library's lyrics search finds it."""
    lang = lists_language(derived.get("lang"), bool(derived.get("lang_uncertain")))
    spans = (_spans(text, profanity_hits(text, lang) + masked_hits(text), SWEAR_STYLE)
             + _spans(text, maybe_hits(text, lang), MAYBE_STYLE)
             + _search_spans(text, search))
    out, at = [], 0
    for start, end, style in sorted(spans, key=lambda s: (s[0], PRECEDENCE.index(s[2]))):
        if start < at:   # overlaps a mark already made
            continue
        out += [_escaped(text[at:start]),
                f'<span style="{style}">{_escaped(text[start:end])}</span>']
        at = end
    out.append(_escaped(text[at:]))
    return "".join(out)


def _spans(text: str, hits: list[str], style: str) -> list[tuple[int, int, str]]:
    """Where `hits` stand in `text`. A hit is casefolded ("Scheiße" comes back
    as "scheisse"), so single words are found token by token; phrases by a
    search that ignores case."""
    words = {h for h in hits if " " not in h and "-" not in h}
    spans = [(m.start(), m.end(), style) for m in TOKEN.finditer(text)
             if m.group().casefold() in words]
    for phrase in set(hits) - words:
        spans += [(m.start(), m.end(), style)
                  for m in re.finditer(re.escape(phrase), text, re.IGNORECASE)]
    return spans


def _search_spans(text: str, search: str) -> list[tuple[int, int, str]]:
    """Where `search`'s words stand in `text` one after the other, compared as
    the search index does (FTS5 unicode61 remove_diacritics): case and
    accents aside."""
    wanted = [_folded(w) for w in SEARCH_WORD.findall(search)]
    if not wanted:
        return []
    words = list(SEARCH_WORD.finditer(text))
    folded = [_folded(m.group()) for m in words]
    n = len(wanted)
    return [(words[i].start(), words[i + n - 1].end(), SEARCH_STYLE)
            for i in range(len(words) - n + 1) if folded[i:i + n] == wanted]


def _folded(word: str) -> str:
    bare = unicodedata.normalize("NFKD", word)
    return "".join(c for c in bare if not unicodedata.combining(c)).casefold()


def _escaped(part: str) -> str:
    return html.escape(part, quote=False).replace("\n", "<br>")
