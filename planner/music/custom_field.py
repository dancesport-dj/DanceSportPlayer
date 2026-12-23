"""The one free "Custom" field of a track, and the MP3 frame that can fill it.

The DJ types what they like into it in the 🏷 editor; that is kept in the app
like the classes (planner.music.tag_edits). It can also be mapped to a frame the
files already carry — UltraMixer's TXXX "ultramixer_last_played", a MediaMonkey
comment, the grouping — and then the frame fills it: what the scan reads from
there is the file's value, and a value typed in the app wins over it.

ID3v1 has no frames to map, only a comment; V1 names that one. It is read
only: 28 Latin-1 characters, and where many older files keep their classes.

The mapping is one per database, in app_meta, as "TXXX:description" or a bare
frame id. The scan cache keeps the mapped frame's value per file (scan_meta
`custom`), so a new mapping clears that column: NULL there is "not read under
this mapping yet", and _make_entry reads it on the next look.
"""
import time
from pathlib import Path

from mutagen import MutagenError
from mutagen.id3 import ID3, Frame

from planner.music.db import db
from planner.music.parsing import UNREAD, read_id3v1_comment

KEY = "custom_source"
V1 = "ID3v1"    # the old tag's comment, in the last 128 bytes of the file
WITH_DESC = ("TXXX", "COMM")
SEP = "; "


# A scan asks for the mapping two or three times per file, 100 000 SELECTs
# over the whole repository for one row that hardly ever changes. So the row is
# remembered per connection (a scratch database is another one) for a moment:
# set_source() forgets it at once, a change by the other app (Planner and
# Player share the database) is seen within REMEMBER_SECONDS.
REMEMBER_SECONDS = 2.0
remembered: tuple = (None, 0.0, None)   # (connection, read at, value)


def _stored_source() -> str | None:
    global remembered
    conn = db()
    known_conn, read_at, value = remembered
    now = time.monotonic()
    if known_conn is conn and now - read_at < REMEMBER_SECONDS:
        return value
    row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (KEY,)).fetchone()
    value = row[0] if row and row[0] else None
    remembered = (conn, now, value)
    return value


def _forget_stored_source() -> None:
    global remembered
    remembered = (None, 0.0, None)


def source() -> tuple[str, str] | None:
    """(frame id, description) the Custom field is mapped to, or None."""
    value = _stored_source()
    if value is None:
        return None
    frame, _, desc = value.partition(":")
    return frame, desc


def writable() -> bool:
    """Whether a value typed in the app can go into the file on Save: into
    any mapped frame of the ID3v2 tag, never into the old tag's comment."""
    src = source()
    return src is not None and src[0] != V1


def set_source(frame: str | None, desc: str = "") -> bool:
    """Map the Custom field to `frame` (with `desc` for TXXX/COMM), or to
    nothing with None. True when that changed the mapping — the values read
    for the old one are dropped then."""
    value = None
    if frame:
        value = f"{frame}:{desc.strip()}" if frame in WITH_DESC else frame
    if value == _stored_source():
        return False
    conn = db()
    # All or nothing: a mapping stored without its values cleared would keep
    # them for good, as setting it again changes nothing.
    conn.execute("BEGIN IMMEDIATE")
    try:
        if value is None:
            conn.execute("DELETE FROM app_meta WHERE key = ?", (KEY,))
        else:
            conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES (?, ?)",
                         (KEY, value))
        conn.execute("UPDATE scan_meta SET custom = NULL")
        conn.execute("UPDATE global_meta SET custom = NULL")
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    _forget_stored_source()
    return True


def find(tags, src: tuple[str, str] | None = None) -> Frame | None:
    """The frame of `tags` the mapping names, or None. A description matches
    in any case: taggers disagree on it, the frame is the same."""
    src = src or source()
    if src is None or tags is None:
        return None
    frame_id, desc = src
    for frame in tags.values():
        if frame.FrameID != frame_id:
            continue
        if frame_id not in WITH_DESC or frame.desc.lower() == desc.lower():
            return frame
    return None


def value_of(tags, path=None, v1=UNREAD) -> str:
    """The mapped frame's text in `tags`; '' without a mapping or the frame.
    The old tag's comment is not in `tags`: it is `v1` when handed in, else
    read from `path`."""
    src = source()
    if src is not None and src[0] == V1:
        if v1 is not UNREAD:
            return v1 if isinstance(v1, str) else ""
        return (read_id3v1_comment(Path(path)) or "") if path is not None else ""
    frame = find(tags, src)
    if frame is None:
        return ""
    return SEP.join(str(t) for t in getattr(frame, "text", ()))


def read_file(path) -> str:
    """The mapped frame's text in the MP3 at `path`; '' when there is no
    mapping, no such frame or no readable tag. Opens the file only when
    something is mapped."""
    src = source()
    if src is None:
        return ""
    if src[0] == V1:
        return read_id3v1_comment(Path(path)) or ""
    try:
        tags = ID3(Path(path))
    except (MutagenError, OSError, ValueError):     # no tag, not an MP3, gone
        return ""
    return value_of(tags)
