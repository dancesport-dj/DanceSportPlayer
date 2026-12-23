"""📜 What actually ran: every title heard in playing mode, kept per evening.

The player records a title once it has played for 10 s (the point the deck
greys it). A run of plays with no gap over GAP_HOURS is one evening, so a party
that goes past midnight stays one. The report for a music rights society (GEMA
and the like) is a CSV of one evening.

How long a title ran is not recorded but worked out: until the next title
started, at most the track's own length. A cut at 1:30 reads 1:30, a title
followed by a break reads its full length.

`started_at` is the local time with its UTC offset ("2026-10-25T02:10:00+01:00"),
so the night the clocks go back keeps its order and its gaps: ordering and
gaps go by the instant, what is shown is the local time it was then. Plays
logged before the offset have none and are read as local time.
"""

import csv
import datetime as dt
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from mutagen import File as MutagenFile

from planner import i18n
from planner.music.db import db
from planner.music.path_text import file_name
from planner.music.paths import is_foreign_network
from planner.playlist.planned import path_key
from planner.terms import dance_name

GAP_HOURS = 4
# The List value of a cartwall pad: a pad fires over whatever else is playing.
CARTWALL_LIST = "Cartwall"
COLS = "started_at, path, artist, title, dance, list_name, length, composer, list_folder"

log = logging.getLogger("dancesport.play_log")

@dataclass(frozen=True)
class Play:
    started_at: dt.datetime     # the local time it was then, as shown
    path: str
    artist: str
    title: str
    dance: str
    list_name: str
    length: float
    composer: str = ""
    list_folder: str = ""   # the folder of the list's .m3u, "" without one
    instant: dt.datetime | None = None   # with its offset: for order and gaps


@dataclass(frozen=True)
class Evening:
    start: dt.datetime    # the first title's start, local time
    end: dt.datetime      # the last title's start, local time
    count: int
    first_at: dt.datetime | None = None   # start and end as instants
    last_at: dt.datetime | None = None


def _stamp(when: dt.datetime) -> str:
    """The stored form: local time with its UTC offset. A time without one
    is the local time."""
    if when.tzinfo is None:
        when = when.astimezone()
    return when.replace(microsecond=0).isoformat()


def _instant(raw) -> dt.datetime:
    """A stored start as a point in time; one without an offset (logged
    before it was stored) is read as local time. ValueError/TypeError when bad."""
    when = dt.datetime.fromisoformat(raw)
    return when if when.tzinfo is not None else when.astimezone()


def _local(instant: dt.datetime) -> dt.datetime:
    """The local time it was then, without the offset: what is shown."""
    return instant.replace(tzinfo=None)


def _rows(sql: str, params=()) -> list[tuple]:
    """(instant, id, *columns) of the play_log rows `sql` selects (id first,
    started_at second), bad stamps left out, in the order they ran."""
    out = []
    for row_id, raw, *rest in db().execute(sql, params):
        try:      # one bad row must not lose the whole report
            out.append((_instant(raw), row_id, *rest))
        except (TypeError, ValueError):
            continue
    out.sort(key=lambda r: r[0])
    return out


def _evening_rows(evening: Evening, columns: str) -> list[tuple]:
    """The rows of one evening. The SQL narrows it by date, which every
    stamp starts with; the instants decide."""
    first = evening.first_at or evening.start.astimezone()
    last = evening.last_at or evening.end.astimezone()
    day = dt.timedelta(days=1)
    rows = _rows(f"SELECT id, {columns} FROM play_log "   # nosec B608: constant names
                 "WHERE substr(started_at, 1, 10) BETWEEN ? AND ?",
                 ((evening.start - day).date().isoformat(),
                  (evening.end + day).date().isoformat()))
    return [r for r in rows if first <= r[0] <= last]


def record(started_at: dt.datetime, path, artist: str, title: str, dance: str,
           list_name: str, length: float, composer: str = "",
           list_folder: str = "") -> None:
    """Log one play. The same file at the same second is logged once."""
    db().execute(f"INSERT OR IGNORE INTO play_log ({COLS}) VALUES (?,?,?,?,?,?,?,?,?)",
                  (_stamp(started_at), str(path), artist or "", title or "",
                   dance or "", list_name or "", float(length or 0), composer or "",
                   list_folder or ""))


def composer_of(path) -> str:
    """The composer tag of the file (TCOM, or its FLAC/M4A twin), "" without
    one. No library row carries it, so the play reads it from the file, but
    never from someone else's share: opening it would log on to that host."""
    if is_foreign_network(path):
        return ""
    try:
        audio = MutagenFile(path, easy=True)
    except Exception:
        log.debug("📜 No composer read\n"
                  "file: %s", path, exc_info=True)
        return ""
    if audio is None or audio.tags is None:
        return ""
    return "; ".join(audio.tags.get("composer", []))


def evenings(gap_hours: float = GAP_HOURS) -> list[Evening]:
    """Every evening in the log, newest first."""
    gap = dt.timedelta(hours=gap_hours)
    out = []
    first = last = None
    count = 0
    for when, _id in _rows("SELECT id, started_at FROM play_log"):
        if first is not None and last is not None and when - last > gap:
            out.append(_evening(first, last, count))
            first, count = None, 0
        first = first or when
        last = when
        count += 1
    if first is not None and last is not None:
        out.append(_evening(first, last, count))
    return out[::-1]


def _evening(first: dt.datetime, last: dt.datetime, count: int) -> Evening:
    return Evening(_local(first), _local(last), count, first, last)


def plays(evening: Evening) -> list[Play]:
    """The titles of one evening, in the order they ran."""
    return [Play(_local(when), r[0], r[1], r[2], r[3], r[4], r[5] or 0.0, r[6] or "",
                 r[7] or "", when)
            for when, _id, *r in _evening_rows(evening, COLS)]


def last_heard(evenings: list[Evening] | None = None) -> dict[str, dt.datetime]:
    """When each file last played, by path key: on the given evenings only,
    or anywhere in the log when none are given."""
    if evenings is not None:
        return _last_heard_on(evenings)
    latest: dict[str, dt.datetime] = {}
    for when, _id, path in _rows("SELECT id, started_at, path FROM play_log"):
        latest[path_key(path)] = when       # in order: the last one stays
    return {key: _local(when) for key, when in latest.items()}


def _last_heard_on(evenings: list[Evening]) -> dict[str, dt.datetime]:
    out: dict[str, dt.datetime] = {}
    for evening in evenings:
        for p in plays(evening):
            key = path_key(p.path)
            out[key] = max(out.get(key, p.started_at), p.started_at)
    return out


def same_event(names, folders, list_label: str, list_folder: str) -> bool:
    """Whether the guests of an evening are the guests of this list.

    Where both sides know their folder, it decides: a word they share
    ("Lakeside", not the date) is the same place. An evening logged before
    folders were, or a list that is no file, goes by the list names: a
    party list, or one named like this one."""
    if folders and list_folder:
        here = _place_words(list_folder)
        return any(here & _place_words(f) for f in folders)
    label = _plain_name(list_label)
    return any(_named_alike(_plain_name(n), label) for n in names)


def _place_words(folder: str) -> set[str]:
    """The words of a folder's name, dates and short bits left out."""
    return {w.casefold() for w in re.findall(r"[^\W\d_]{4,}", file_name(folder))}


def _plain_name(name: str) -> str:
    """A list name without its 🤸 / ⭐ logo, spaces and case."""
    return re.sub(r"[\W_]+", "", name).casefold()


def _named_alike(name: str, label: str) -> bool:
    if not name:
        return False
    return "party" in name or bool(label) and (name in label or label in name)


def delete(evening: Evening) -> None:
    db().executemany("DELETE FROM play_log WHERE id = ?",
                     [(row_id,) for _when, row_id in _evening_rows(evening, "started_at")])


def list_names(plays_: list[Play]) -> list[str]:
    """The distinct, non-empty List values, in order of first appearance."""
    return list(dict.fromkeys(p.list_name for p in plays_ if p.list_name))


def durations(plays_: list[Play]) -> list[float]:
    """Seconds each title ran: up to the next start, at most its own length.

    A cartwall pad fires over a running title, so it is neither the next start
    of that title nor cut short by one: it ran as long as it was heard."""
    songs = [i for i, p in enumerate(plays_) if p.list_name != CARTWALL_LIST]
    nxt = dict(zip(songs, songs[1:], strict=False))
    out = []
    for i, p in enumerate(plays_):
        own = p.length or 0.0
        if i in nxt:
            gap = (_when(plays_[nxt[i]]) - _when(p)).total_seconds()
            own = min(gap, own) if own else gap
        out.append(own)
    return out


def _when(play: Play) -> dt.datetime:
    return play.instant or play.started_at


def _mss(secs: float) -> str:
    s = int(round(secs))
    return f"{s // 60}:{s % 60:02d}"


def _text(value: str | None) -> str:
    """A tag as a cell Excel shows as text: one starting like a formula
    (=, +, -, @, tab, CR) gets a leading ' — a tag is whatever the file says.
    The columns may be NULL; that stays an empty cell."""
    value = value or ""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def to_csv(plays_: list[Play], file: Path, only_list: str | None = None) -> None:
    """The evening as a `;`-separated UTF-8 file with BOM, so Excel opens it
    with the umlauts intact on a German Windows. `only_list` keeps just that
    List's rows; durations are worked out on the whole evening first."""
    secs_of = durations(plays_)
    rows = [(p, s) for p, s in zip(plays_, secs_of, strict=True)
            if only_list is None or p.list_name == only_list]
    with Path(file).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([i18n.t(c) for c in
                    ("Date", "Start", "Artist", "Title", "Composer", "Dance", "List",
                     "Duration")])
        for p, secs in rows:
            w.writerow([p.started_at.date().isoformat(),
                        p.started_at.time().isoformat("seconds"),
                        _text(p.artist), _text(p.title), _text(p.composer),
                        _text(dance_name(p.dance, p.dance) or ""),
                        _text(p.list_name), _mss(secs)])
