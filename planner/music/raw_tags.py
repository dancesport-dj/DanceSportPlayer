"""🏷 What a file's tags say, as written, before any rule reads a dance out of them.

The scan reads these once per file. Every detected value (dance, classes,
tempo, year, …) is a rule over them plus the file's name, so a changed rule
can be worked out again from these without opening the file.
"""
import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

from planner.music.parsing import (
    HAS_MUTAGEN,
    UNREAD,
    comment_frames,
    get_raw_genre_tag,
    get_title_artist_tags,
    popm_ratings,
    read_id3v1_comment,
    tbpm_text,
    um_style,
    year_frames,
)


@dataclass(frozen=True)
class RawTags:
    """A file's tag values as written; '' and empty are "the file has none"."""
    genre: str = ''                 # TCON, a multi-value frame NUL-joined
    um_style: str = ''              # UltraMixer's TXXX dance style
    comments: tuple[tuple[str, str], ...] = ()     # (description, text) per COMM
    v1_comment: str = ''            # the ID3v1 tail's comment
    title: str = ''
    artist: str = ''
    album: str = ''
    tbpm: str = ''
    years: dict[str, str] = field(default_factory=dict)   # year frame → text
    ratings: tuple[tuple[str, int], ...] = ()      # (e-mail, byte) per POPM


def read_raw(path: Path, tags, v1=UNREAD) -> RawTags:
    """The raw values out of `tags`, the file's parsed tag (None: it has none).
    The ID3v1 tail is not in `tags`: it is read from `path` unless handed in."""
    if v1 is UNREAD:
        v1 = read_id3v1_comment(path) if HAS_MUTAGEN else None
    title, artist, album = get_title_artist_tags(path, tags)
    return RawTags(
        genre=get_raw_genre_tag(path, tags) or '',
        um_style=um_style(tags),
        comments=tuple(comment_frames(tags)),
        v1_comment=v1 if isinstance(v1, str) else '',
        title=title or '',
        artist=artist or '',
        album=album or '',
        tbpm=tbpm_text(tags),
        years=year_frames(tags),
        ratings=tuple(popm_ratings(tags)),
    )


def to_json(raw: RawTags) -> str:
    """The values as the scan cache stores them."""
    return json.dumps(asdict(raw), ensure_ascii=False)


def from_json(text: str | None) -> RawTags | None:
    """The stored values back, or None when any field is missing or not what
    it should be: a field added to RawTags after the row was written makes
    the row one to read from the file again, never one read with a gap."""
    try:
        d = json.loads(text) if text else None
    except ValueError:
        return None
    if not isinstance(d, dict) or any(f.name not in d for f in fields(RawTags)):
        return None
    try:
        # Each field's value was checked against its type in _restored.
        values: dict[str, Any] = {f.name: _restored(f.name, d[f.name]) for f in fields(RawTags)}
    except (TypeError, ValueError):
        return None
    return RawTags(**values)


# What each pair field holds: (description, text) per COMM, (e-mail, byte) per POPM.
PAIRS = {"comments": (str, str), "ratings": (str, int)}


def _restored(name: str, value):
    """A field's stored value as RawTags holds it; ValueError when it is not."""
    if name in PAIRS:
        kinds = PAIRS[name]
        pairs = tuple(tuple(pair) for pair in value)
        if not all(len(p) == 2 and all(isinstance(v, k) for v, k in zip(p, kinds, strict=True))
                   for p in pairs):
            raise ValueError(name)
        return pairs
    if name == "years":
        if not isinstance(value, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
            raise ValueError(name)
        return dict(value)
    if not isinstance(value, str):
        raise ValueError(name)
    return value
