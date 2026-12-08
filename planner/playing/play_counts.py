"""🔁 How often each title has played today, whichever list played it.

Read off the 📜 play log, so a play is what the log calls one (heard 10 s in
playing mode). "Today" is the last 24 hours (Marcel: "play count for day is
24h not 4h"), not the log's evening: a play stops counting a day after it ran.
Kept by file, not by list: the same track played from deck A and from the
party list counts twice.

A reset only moves the point the counting starts from (kept in app_meta, so a
restart does not bring the old counts back). The log itself — the report for
the music rights society — stays as it is.
"""

import contextlib
import datetime as dt

from planner.music.db import db
from planner.playlist.planned import path_key

DAY = dt.timedelta(hours=24)
RESET_KEY = "play_counts_reset"

plays: dict[str, list[dt.datetime]] = {}   # path key → when it was heard

def clear() -> None:
    """Forget every count (the window starting over, or a test)."""
    plays.clear()


def load(now: dt.datetime | None = None) -> None:
    """Read the last day's plays from the log, since the last reset."""
    clear()
    now = now or dt.datetime.now()
    row = db().execute("SELECT value FROM app_meta WHERE key = ?",
                        (RESET_KEY,)).fetchone()
    since = now - DAY
    if row:
        with contextlib.suppress(TypeError, ValueError):
            since = max(since, dt.datetime.fromisoformat(row[0]).replace(tzinfo=None))
    for raw, path in db().execute(
            "SELECT started_at, path FROM play_log WHERE started_at >= ?",
            (since.replace(microsecond=0).isoformat(),)):
        try:      # one bad row must not leave the counts empty
            when = dt.datetime.fromisoformat(raw).replace(tzinfo=None)
        except (TypeError, ValueError):
            continue
        plays.setdefault(path_key(path), []).append(when)


def count(path, now: dt.datetime | None = None) -> int:
    since = (now or dt.datetime.now()) - DAY
    return sum(1 for when in plays.get(path_key(path), ()) if when >= since)


def counts(now: dt.datetime | None = None) -> dict[str, int]:
    """Every title that counts today, by path key: what a list compares with
    what it shows, to rewrite only the cells that changed."""
    since = (now or dt.datetime.now()) - DAY
    out = {}
    for key, times in plays.items():
        n = sum(1 for when in times if when >= since)
        if n:
            out[key] = n
    return out


def any_counted(now: dt.datetime | None = None) -> bool:
    since = (now or dt.datetime.now()) - DAY
    return any(when >= since for times in plays.values() for when in times)


def bump(path, now: dt.datetime | None = None) -> None:
    """One more play of `path`, heard `now`."""
    plays.setdefault(path_key(path), []).append(now or dt.datetime.now())


def reset(now: dt.datetime | None = None) -> None:
    """Every counter back to zero, from `now` on."""
    clear()
    stamp = (now or dt.datetime.now()).replace(microsecond=0).isoformat()
    db().execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES (?, ?)",
                  (RESET_KEY, stamp))
