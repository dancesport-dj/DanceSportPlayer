"""The library status's index counts as a rich-text table, every short
"done/total" count amber.

Split off gui/config_panel.py (module size limit): the 📋 planning panel and
⚙ Settings › ⚗ Analysis both show these counts.
"""
import html
import re

# "1,234/3,638" — an "analyzed / total" count in the status block.
COUNT_PAIR = re.compile(r"(\d[\d,]*)/(\d[\d,]*)")
# "Favorites 1,234/3,638": one library's count on an index line.
SCOPED_PAIR = re.compile(r"^(.*\S) (\d[\d,]*/\d[\d,]*)$")
PAIR_SEPARATOR = " · "


def mark_index_gaps(msg: str) -> str:
    """The library status as a rich-text table, every short count amber.

    One row per line. An index line ('librosa: Favorites 3/3 · Repository
    1/9') gets a cell per library, under a header naming them, so a count
    never wraps away from its library on the narrow panel (Marcel,
    2026-12-12: "the breaks there are not nicely formatted"). Any other line
    spans those columns.

    Only the number that asks for an action is coloured: a finished index
    stays grey, and the total it is measured against never changes colour.
    """
    lines = msg.split("\n")
    scopes = _scopes_of(lines)
    rows = "".join(_status_row(line, scopes) for line in lines)
    return f'<table width="100%" cellspacing="0" cellpadding="1">{rows}</table>'


def _scoped_counts(text: str) -> list[tuple[str, str]] | None:
    """[(library, 'done/total')] when `text` is nothing but such pairs."""
    found = [SCOPED_PAIR.match(part) for part in text.split(PAIR_SEPARATOR)]
    if not all(found):
        return None
    return [(m.group(1), m.group(2)) for m in found if m]


def _scopes_of(lines: list[str]) -> list[str]:
    """The libraries the index lines count, in the order they first appear."""
    scopes: list[str] = []
    for line in lines:
        _label, _sep, rest = line.partition(": ")
        for scope, _pair in _scoped_counts(rest) or []:
            if scope not in scopes:
                scopes.append(scope)
    return scopes


def paint_index_gaps(text: str) -> str:
    """`text` as rich text, each short "done/total" count's done amber."""
    def paint(m):
        done, total = (int(g.replace(",", "")) for g in m.groups())
        if done >= total:
            return m.group(0)
        return f'<span style="color:#c77700">{m.group(1)}</span>/{m.group(2)}'

    return COUNT_PAIR.sub(paint, html.escape(text))


def _status_row(line: str, scopes: list[str]) -> str:
    """One `<tr>`: the index header, an index line, or a line spanning."""
    span = max(len(scopes), 1)
    if line.startswith("—") and line.endswith("—"):
        heads = "".join(f'<th align="right">{html.escape(s)}</th>' for s in scopes)
        title = html.escape(line.strip("— "))
        return f'<tr><th align="left">{title}</th>{heads}</tr>'
    label, sep, rest = line.partition(": ")
    counts = dict(_scoped_counts(rest) or []) if sep else {}
    if counts:
        cells = "".join(f'<td nowrap align="right">{paint_index_gaps(counts.get(s, ""))}</td>'
                        for s in scopes)
        return f"<tr><td>{html.escape(label)}</td>{cells}</tr>"
    if sep:
        return (f"<tr><td>{html.escape(label)}</td>"
                f'<td colspan="{span}">{paint_index_gaps(rest)}</td></tr>')
    return f'<tr><td colspan="{span + 1}">{paint_index_gaps(line)}</td></tr>'
