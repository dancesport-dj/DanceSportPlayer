#!/usr/bin/env python3
"""Shared SQLite layer of the Dancesport Playlist Planner.

Extracted from dancesport_planner.py (light split): the normalized schema +
migrations, the thread-local connection factory `db`, the content
fingerprint and the metadata row packing. The caches built on it are
elsewhere: AudioCache, which stores what planner.music.analysis measures,
in audio_cache, the side caches in scan_caches; orphan cleanup, backups
and maintenance in db_upkeep.
"""

import contextlib
import hashlib
import json
import logging
import math
import os
import sqlite3
import threading
import time
from collections.abc import Iterator
from pathlib import Path

from planner.config import (
    audio_db_file,
)
from planner.music.db_schema import (  # noqa: F401 (moved; kept importable here)
    _add_missing_column,
    drop_path_derived_meta,
    ensure_schema,
    insert_legacy,
    invalidate_stale_metadata,
    invalidate_stale_silences,
    migrate_custom,
    migrate_features_gauss,
    migrate_files_first_seen,
    migrate_loudness_tp,
    migrate_meta_album,
    migrate_meta_comment_tags,
    migrate_meta_duration,
    migrate_meta_rating,
    migrate_meta_tag_bpm,
    migrate_meta_tag_comment,
    migrate_meta_tag_genre,
    migrate_pd_manual,
    migrate_play_log_composer,
    migrate_play_log_list_folder,
    migrate_playlist_index_finals,
    migrate_scan_meta_v3,
    migrate_tag_edits_db_fields,
    migrate_waveforms_average,
    read_and_drop_legacy,
)
from planner.music.paths import is_foreign_network

log = logging.getLogger("dancesport.db")

# ── Content fingerprint (duplicate detection) ──────────────────────────────────
FP_SAMPLE = 256 * 1024   # bytes read from head + tail for the content hash
AFP_WINDOW = 64 * 1024   # bytes of AUDIO hashed at each end, tag blocks skipped
AFP_TAIL_PROBE = 256     # short file: bytes read from the end to spot a trailing tag


def _synchsafe(b: bytes) -> int:
    """The 7-bits-per-byte integer ID3v2 stores its tag size in."""
    return (b[0] << 21) | (b[1] << 14) | (b[2] << 7) | b[3]


def tag_offsets(head: bytes, tail: bytes) -> tuple[int, int]:
    """(tag bytes in front of the audio, tag bytes behind it).

    Covers what a tag editor actually writes: an ID3v2 header at the front, an
    ID3v1 block and/or an APEv2 tag at the back. Anything unrecognised counts as
    zero — that only leaves tag bytes inside the audio hash, which costs a missed
    re-attach, never a wrong one.
    """
    front = 0
    if head[:3] == b"ID3" and len(head) >= 10 and all(b < 0x80 for b in head[6:10]):
        front = 10 + _synchsafe(head[6:10])
        if head[5] & 0x10:      # a footer repeats the 10-byte header behind the tag
            front += 10
    back = 0
    if len(tail) >= 128 and tail[-128:-125] == b"TAG":
        back = 128
    start = len(tail) - back - 32
    ape = tail[start:start + 32] if start >= 0 else b""
    if ape[:8] == b"APETAGEX":
        back += int.from_bytes(ape[12:16], "little")        # items + footer
        if int.from_bytes(ape[20:24], "little") & 0x80000000:
            back += 32                                      # … plus the header
    return front, back


def _window(f, off: int, want: int, head: bytes, tail: bytes, tail_off: int) -> bytes:
    """`want` bytes of the file from `off`, out of a buffer we already hold if possible."""
    for buf, base in ((head, 0), (tail, tail_off)):
        if base <= off and off + want <= base + len(buf):
            return buf[off - base:off - base + want]
    f.seek(off)
    return f.read(want)


def _audio_fingerprint(f, size: int, head: bytes, tail: bytes, tail_off: int) -> str:
    """Fingerprint of the AUDIO alone — unchanged when only the tags are rewritten.

    Same idea as the content fingerprint (length + a window from each end), but
    measured from the first byte AFTER the ID3v2 header to the last byte before
    the trailing tags, so an mp3tag round-trip leaves it alone. `f` is the file
    the caller already has open; it is only read from again when a window falls
    outside the buffers (a cover-art tag bigger than the head sample).
    """
    front, back = tag_offsets(head, tail)
    if front + back >= size:
        # A broken header claiming the whole file: believed, it left no audio
        # and every such file one shared fingerprint. Unrecognised, then.
        front = back = 0
    audio_len = size - front - back
    want = min(AFP_WINDOW, audio_len)
    h = hashlib.sha1(usedforsecurity=False)
    h.update(str(audio_len).encode())
    h.update(_window(f, front, want, head, tail, tail_off))
    h.update(_window(f, max(front, size - back - want), want, head, tail, tail_off))
    return f"{audio_len}_{h.hexdigest()[:20]}"


def fingerprints(path: Path) -> tuple[str, str]:
    """(content fingerprint, audio fingerprint) of a music file, from one read.

    The content fingerprint is the cheap byte identity: file size + sha1 of a head
    & tail sample. Byte-identical copies (same song in several folders) share it, so
    their MFCC vector is analyzed + stored only ONCE, and different files virtually
    never collide (same size AND same first/last 256 KB). It is also the key to
    every analysed row — and a tag editor changes it, which is what the audio
    fingerprint beside it is for (see `AudioCache._reattach_retagged`).

    Read-only — opens the file 'rb'. Never a path on someone else's share:
    that would offer the Windows login to the host (see planner.music.paths).
    """
    if is_foreign_network(path):
        raise OSError(f"not opened, someone else's share: {path}")
    size = path.stat().st_size
    h = hashlib.sha1(usedforsecurity=False)
    h.update(str(size).encode())
    with path.open('rb') as f:
        head = f.read(FP_SAMPLE)
        h.update(head)
        if size > FP_SAMPLE * 2:
            f.seek(-FP_SAMPLE, os.SEEK_END)
            tail = f.read(FP_SAMPLE)
            tail_off = size - len(tail)
            h.update(tail)
        else:
            # A short file (a cartwall jingle) is hashed whole: from its head
            # alone, an in-place ID3v1/APE edit at the end kept the key. A file
            # within the head sample has no rest, so its key is what it was.
            rest = f.read()
            h.update(rest)
            # Enough of the end to see a trailing ID3v1/APE tag.
            data = head + rest
            tail_off = max(0, len(data) - AFP_TAIL_PROBE)
            tail = data[tail_off:]
        fp = f"{size}_{h.hexdigest()[:20]}"
        afp = _audio_fingerprint(f, size, head, tail, tail_off)
    return fp, afp


# Tables keyed by the content fingerprint, with the columns that travel with it
# when a re-tagged file gets a new key. `scan_meta` is deliberately absent: it
# caches what the TAGS say, and after a tag edit re-reading them is the point.
FP_TABLES = {
    "features": "bpm, centroid, rms, mfcc, mfcc_mean, mfcc_cov",
    "embeddings": "model, vec",
    "loudness": "lufs, tp",
    "pd_highlights": "times, manual",
    "silences": "spans",
    "waveforms": "peaks, average",
    "vocals": "vocal_share",
    "noise": "floor_db",
    "chroma_fps": "words, duration",
    "tag_edits": "rating, classes_ok, is_instrumental, comment_tags, custom, "
                 "title, tag_artist, tag_album, year, genre, tag_comment",
    "lyrics": "text, derived, model, status, analysed_at",
    "lyrics_override": "kid_unsuitable",
    "lyrics_ai": "model, answers, checked_at",
    "lyrics_translation": "text, source, translated_at",
}

# Of these, the ones holding nothing but the user's own word. They follow the
# file from its last key (`AudioCache._move_user_rows`), as do the PD marks set
# by hand; the others are measurements, right for every file with this audio.
USER_TABLES = ("tag_edits", "lyrics_override")


# ── Shared application database (SQLite, normalized schema) ────────────────────
# One DB file holds everything. NORMALIZED (schema v2): paths live ONCE in `files`
# (id ↔ path), and every other table references that id instead of repeating the full
# Windows path string (paths were ~18 MB duplicated across 3-4 tables before). Metadata
# is stored as real COLUMNS (not a JSON blob) so the field names aren't re-stored on
# every one of ~110k rows (~12 MB of repeated JSON keys before).
#
#   files        (id, path UNIQUE)                         – canonical path registry
#   features     (fp, bpm, centroid, rms, mfcc)            – deduped by content fingerprint
#   fingerprints (file_id, mtime, fp)                      – path::mtime → fingerprint
#   audio_fps    (fp, afp)                                 – fingerprint → TAG-FREE audio hash
#   scan_meta    (ckey, <10 metadata columns>)            – competition lib, CONTENT-addressed
#   global_meta  (file_id, mtime, <10 metadata columns>)  – global repo (mtime-invalidated)
#
# scan_meta is keyed by `ckey = "{fingerprint}::{filename stem}"` (schema v3), NOT by path:
# the detected dance/title/bpm/year are a pure function of the file CONTENT plus its
# filename, so the same audio at a new path (or a renamed-back copy) reuses the cached
# ID3-derived metadata instead of re-reading tags — and it's stored once, not per path.
#
# Connections are THREAD-LOCAL: the loader QThread, the main thread and the
# AudioAnalyzer thread each get their own connection (sqlite3's default
# check_same_thread=True stays on). WAL mode + busy_timeout make concurrent
# access safe; schema creation/migrations run exactly once under a lock.
# A thread's connection is closed when the thread ends (_ThreadConnCloser), not
# left to the garbage collector with an "unclosed database" ResourceWarning.
DB_LOCAL = threading.local()
DB_INIT_LOCK = threading.Lock()
DB_INITIALIZED: str | bool = False   # the file whose migrations ran (str), False before
# A long run of writes (the library scan) commits every this many items, or
# after this many seconds: a commit per row costs more than the row, and one
# transaction for all of it would hold the write lock past busy_timeout.
COMMIT_EVERY = 250
COMMIT_SECONDS = 2.0
# The pause between two chunks, long enough for one retry of a waiting writer.
WRITE_GAP_S = 0.1
SCHEMA_VERSION = 3   # v3: scan_meta re-keyed from file_id → content fingerprint (+ stem)
# Bump when dance/BPM/metadata DETECTION logic changes, to invalidate the cached
# scan_meta/global_meta dance values (which carry no per-row version of their own).
#   v1 → genre tag now wins over the filename guess (fixes 'Ta' → Tango false match)
#   v2 → class tag now read from the STANDARD comment, skipping iTunes/UltraMixer
#        technical COMM frames that previously shadowed it (e.g. 'D;C;B;vocal_f')
#   v3 → is_instrumental now also set by a filename/title marker ('(Instr.)',
#        '(inst)'), not just the COMM tag
#   v4 → a slug filename (Store_Download_Name_29BPM) takes the spaced ID3 title
#   v5 → + the POPM star rating, and a Songs-DB class floor ('ab C' = C and up)
#   v6 → + the ID3 BPM tag (TBPM), a tempo source between file name and title tag
#   v7 → SW = Slow Waltz, 'Ballroom SW' genres, UltraMixer's TXXX dance style
#   v8 → a comment leading with the instr word ('Instr AS') is instrumental
#   v9 → glued class codes ('vocal AS', 'BAS', 'DCB') are classes
#   v10 → a word ending in 't' before a number ('Hit50', 'Best40') is no takt
#   v11 → + the raw genre tag (tag_genre), the Dance column's last fallback
#   v12 → Boogie Woogie and Line Dance are dances (BW, LD), from tag or path
#   v13 → 'Instruction' / 'Instrument' in a name is no instrumental marker;
#         more dance spellings ('Samba_X', 'Tango29', 'Slow Foxtrott', 'RB_25');
#         genre values separated by '/' ('Tango/Show')
#   v14 → social dances by name in the genre tag ('Disco Fox', 'Salsa'), more
#         waltz spellings, a number before the dance ('08-Rumba'), commas
# (A dance or social label read off the folder is no longer cached: that one
# drops only the rows it can concern, see drop_path_derived_meta.)
#
# A bump no longer reads every file again: each scan_meta row keeps the tag
# values it was worked out from (scan_raw, planner.music.raw_tags), and the
# scan works the row out anew from those (library.derive_meta). Only rows
# without stored values are read from their files. Bump THIS for a change in
# what is made of the values; bump TAG_READ_VERSION for a change in how
# they are taken out of the file.
DANCE_DETECT_VERSION = 14
# Bump when what RawTags holds is READ differently (another frame, another
# text cleanup, APEv2 or foreign tags converted otherwise): the stored values
# are then not what a read gives, and every file is read again. A field ADDED
# to RawTags needs no bump: rows without it are read again by themselves.
TAG_READ_VERSION = 1

# How quiet a stretch has to be before it counts as silence (ffmpeg
# silencedetect). −30 dB was a fade-out still playing to the floor — “Fare Thee
# Well” fades under it for twenty seconds — and every one of those reads as
# dead air the player cuts away. Real silence is down at the noise floor of a
# tape rip, so that is where the line sits. Stored spans note the threshold they
# were probed at (invalidate_stale_silences); moving it re-probes the library.
SILENCE_NOISE_DB = -50
# The shortest stillness that counts when it runs to the end of the file. No
# break can sit there, and “A New Life” fades 1.9 s under the threshold. Below
# 1.5 s the skip has no moment left to act in (its 0.3 s and 0.7 s margins).
SILENCE_TAIL_MIN_SECS = 1.5
# What a stored span was probed with; anything else is probed again.
SILENCE_PROBE_KEY = f"{SILENCE_NOISE_DB}/{SILENCE_TAIL_MIN_SECS}"

# Metadata columns shared by scan_meta + global_meta (order matters for row packing).
# `duration` (track length, whole seconds) and `tag_album` were appended later —
# `migrate_meta_duration` / `migrate_meta_album` ALTER them onto existing tables, so
# any newly appended column MUST stay at the end (ALTER always appends).
META_COLS = ("title", "dance", "bpm", "year", "other_genre", "classes_ok",
              "is_instrumental", "is_xmas", "tag_title", "tag_artist", "duration",
              "tag_album", "comment_tags", "rating", "custom", "tag_bpm",
              "tag_comment", "tag_genre")

# SQL column declarations for the metadata columns above (kept in one place so the
# scan_meta / global_meta DDL and the v3 migration can't drift apart).
META_COLS_SQL = (
    "title TEXT, dance TEXT, bpm INTEGER, year INTEGER, other_genre TEXT, "
    "classes_ok TEXT, is_instrumental INTEGER, is_xmas INTEGER, "
    "tag_title TEXT, tag_artist TEXT, duration INTEGER, tag_album TEXT, "
    "comment_tags TEXT, rating INTEGER, custom TEXT, tag_bpm REAL, "
    "tag_comment TEXT, tag_genre TEXT"
)


def meta_to_row(d: dict) -> tuple:
    """Pack a metadata dict into a column tuple (lists→JSON text, bools→0/1)."""
    classes = d.get('classes_ok')
    markers = d.get('comment_tags')
    return (
        d.get('title'), d.get('dance'), d.get('bpm'), d.get('year'),
        d.get('other_genre'),
        json.dumps(classes, ensure_ascii=False) if classes is not None else None,
        1 if d.get('is_instrumental') else 0,
        1 if d.get('is_xmas') else 0,
        d.get('tag_title'), d.get('tag_artist'),
        d.get('duration') or 0,
        d.get('tag_album'),
        json.dumps(markers, ensure_ascii=False) if markers is not None else None,
        d.get('rating'),
        d.get('custom'),
        d.get('tag_bpm'),
        d.get('tag_comment'),
        d.get('tag_genre'),
    )


def json_list(text) -> list | None:
    """A JSON list from a cell, or None when the cell is empty or damaged.
    None reads as "not read yet", so the file is simply read again."""
    if not text:
        return None
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, list) else None


def row_to_meta(row) -> dict:
    """Unpack a column tuple back into the metadata dict (exact original types)."""
    (title, dance, bpm, year, other_genre, classes_ok,
     is_instr, is_xmas, tag_title, tag_artist, duration, tag_album,
     comment_tags, rating, custom, tag_bpm, tag_comment, tag_genre) = row
    return {
        'title': title, 'dance': dance, 'bpm': bpm, 'year': year,
        'other_genre': other_genre,
        'classes_ok': json_list(classes_ok),
        'is_instrumental': bool(is_instr),
        'is_xmas': bool(is_xmas),
        'tag_title': tag_title, 'tag_artist': tag_artist,
        'duration': duration or 0,   # NULL (pre-duration rows) → 0 = "unknown, re-probe"
        'tag_album': tag_album,
        # NULL → None ("this row predates the column"), '[]' → [] ("read, no
        # markers"). _make_entry heals the None rows one ID3 read at a time.
        'comment_tags': json_list(comment_tags),
        'rating': rating,   # 1–5 stars from POPM, None = unrated
        # The mapped frame's text (planner.music.custom_field); NULL = not read
        # under the current mapping yet, '' = read, the file has none.
        'custom': custom,
        # The TBPM frame as written; None = the file has none (the v6 detect
        # bump re-reads every row, so no row predates the column).
        'tag_bpm': tag_bpm,
        # The COMM text as written, for the Comment column; NULL = a row
        # cached before the column existed, '' = read, the file has none.
        'tag_comment': tag_comment,
        # The TCON text as written - what the Dance column falls back to when
        # neither a dance nor a social genre could be determined.
        'tag_genre': tag_genre,
    }


def key_mtime(mt: str) -> int:
    """The mtime part of a "path::mtime" key. Negative too: NTFS allows dates
    before 1970, and the key written must read back as the key it was.
    """
    return int(mt) if mt.lstrip('-').isdigit() else 0


def file_id(path_str: str, create: bool = True) -> int | None:
    """Resolve (or create) the files.id for a path string."""
    conn = db()
    row = conn.execute("SELECT id FROM files WHERE path = ?", (path_str,)).fetchone()
    if row:
        return row[0]
    if not create:
        return None
    conn.execute("INSERT OR IGNORE INTO files (path, first_seen) VALUES (?, ?)",
                 (path_str, time.time()))
    return conn.execute("SELECT id FROM files WHERE path = ?", (path_str,)).fetchone()[0]


def first_seen_by_path() -> dict[str, float]:
    """str(path) -> when the library first registered the file (unix time).

    Files known before the column existed have no time and are left out."""
    return dict(db().execute(
        "SELECT path, first_seen FROM files WHERE first_seen IS NOT NULL"))


# The columns the 🏷 editor's database mode stores (planner.music.tag_edits.DB_FIELDS).
TAG_EDIT_DB_COLS = (("title", "TEXT"), ("tag_artist", "TEXT"), ("tag_album", "TEXT"),
                     ("year", "INTEGER"), ("genre", "TEXT"), ("tag_comment", "TEXT"))


class _ThreadConnCloser:
    """Closes a thread's connection when that thread's `DB_LOCAL` dict is dropped.

    CPython drops a thread's threading.local values on that same thread as it
    ends, so close() runs where sqlite3 allows it."""

    # Bound when the class is made: at interpreter exit the module's globals can
    # already be None when the main thread's DB_LOCAL is freed.
    CLOSE_ERRORS = (sqlite3.ProgrammingError,)

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def __del__(self):
        # Dropped on another thread (e.g. a swapped DB_LOCAL): the collector
        # closes it. No contextlib.suppress: contextlib may be None by then.
        try:  # noqa: SIM105
            self.conn.close()
        except self.CLOSE_ERRORS:
            pass


def db() -> sqlite3.Connection:
    """Thread-local connection to the shared DB; first caller runs the migrations."""
    conn = getattr(DB_LOCAL, 'conn', None)
    if conn is not None:
        return conn
    audio_db_file().parent.mkdir(parents=True, exist_ok=True)
    # isolation_level=None → autocommit: every write commits immediately instead of
    # leaving a deferred transaction open on this thread's connection. The caches are
    # shared across threads (main + loader + analyzer) but each thread has its OWN
    # connection; a thread that wrote (e.g. the main thread fingerprinting a track on
    # playback) used to sit on an uncommitted write transaction forever — never paired
    # with a save() on that thread — holding the write lock and making the loudness /
    # audio worker's INSERTs fail with 'database is locked'. Autocommit + WAL fixes it;
    # the explicit commit()/save() calls become harmless no-ops, and bulk executemany
    # in the one-time migrations still commits in a single batch.
    conn = sqlite3.connect(str(audio_db_file()), isolation_level=None)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout = 10000")   # wait instead of 'database is locked'
    # NORMAL (not FULL) so autocommit doesn't fsync on every write — safe under WAL
    # (only the last commit can be lost on a power cut, never corruption); keeps the
    # per-write commits from the autocommit mode above cheap during a full scan.
    conn.execute("PRAGMA synchronous=NORMAL")
    DB_LOCAL.conn = conn                       # set first: _file_id/helpers call db()
    DB_LOCAL.closer = _ThreadConnCloser(conn)
    try:
        _init_db(conn)
    except BaseException:
        # Not cached on a failed migration: the next call must retry it, not
        # get this connection back with the schema never built.
        DB_LOCAL.conn = None
        DB_LOCAL.closer = None
        conn.close()
        raise
    return conn


# Cleared while Database maintenance writes: a long write loop then commits and
# waits at its next item. Taking the write lock back the moment it committed, it
# left SQLite's busy wait no gap, and the cleanup gave up with 'database is locked'.
BULK_WRITES_FREE = threading.Event()
BULK_WRITES_FREE.set()
# How many holds are open: nested or overlapping ones free the writers only
# when the last of them ends.
bulk_holds = 0
BULK_HOLDS_LOCK = threading.Lock()


@contextlib.contextmanager
def bulk_writes_held() -> Iterator[None]:
    """Hold every `ChunkedWrites` loop at its next item while the block runs."""
    global bulk_holds
    with BULK_HOLDS_LOCK:
        bulk_holds += 1
        BULK_WRITES_FREE.clear()
    try:
        yield
    finally:
        with BULK_HOLDS_LOCK:
            bulk_holds -= 1
            if not bulk_holds:
                BULK_WRITES_FREE.set()


class ChunkedWrites:
    """Groups the writes of a long loop into transactions of `COMMIT_EVERY` items.

    Call `step()` before each item. BEGIN IMMEDIATE takes the write lock up
    front: a deferred transaction that reads first (`_file_id` does) fails
    with 'database is locked', without waiting, once another thread commits
    before it writes. A chunk also ends after `COMMIT_SECONDS`, so a slow
    disk does not keep the other threads waiting. On a cancel or an error the
    rows written so far are committed, not rolled back: each is a valid cache
    row, as it was under plain autocommit."""

    def __enter__(self):
        self.conn = db()
        self._begin()
        return self

    def _begin(self) -> None:
        self.conn.execute("BEGIN IMMEDIATE")
        self.items = 0
        self.started = time.monotonic()

    def step(self) -> None:
        if not BULK_WRITES_FREE.is_set():      # Database maintenance goes first
            self.release()
            BULK_WRITES_FREE.wait()
        if not self.conn.in_transaction:      # after release()
            self._begin()
        elif (self.items >= COMMIT_EVERY
                or time.monotonic() - self.started >= COMMIT_SECONDS):
            self.conn.commit()
            # A writer in SQLite's busy wait retries on its own clock, every
            # 100 ms at most: taking the lock back at once, the loop left it
            # no gap to land in, and it gave up 'database is locked'.
            time.sleep(WRITE_GAP_S)
            self._begin()
        self.items += 1

    def release(self) -> None:
        """Commit now and hold no lock until the next `step()` — for a loop
        that waits (a paused scan)."""
        if self.conn.in_transaction:
            self.conn.commit()

    def __exit__(self, *exc) -> None:
        if self.conn.in_transaction:
            self.conn.commit()


def _init_db(conn: sqlite3.Connection) -> None:
    """Run the one-time migrations on the first connection of the process."""
    global DB_INITIALIZED
    # The file this connection really is, not audio_db_file(): a thread that
    # connected before the file was moved must not mark the new one as done.
    path = conn.execute("PRAGMA database_list").fetchone()[2]
    with DB_INIT_LOCK:
        migrated = path != DB_INITIALIZED
        if migrated:
            # One transaction for all of it: the legacy tables are DROPPED before
            # their rows go back in, and scan_meta is dropped before it is re-filled.
            # Committed step by step, a crash in between lost those rows for good.
            # IMMEDIATE: it always ends in a write, and a deferred BEGIN that read
            # first fails at once when the other app (Planner and Player starting
            # together) commits in between; this one waits for the lock instead.
            conn.execute("BEGIN IMMEDIATE")
            try:
                legacy = read_and_drop_legacy(conn)    # pull out old key/JSON tables if present
                ensure_schema(conn)                    # create normalized tables (no-op if exist)
                migrate_meta_duration(conn)            # add duration col BEFORE inserts/migrations
                migrate_meta_album(conn)               # add tag_album col (stays last, after duration)
                migrate_meta_comment_tags(conn)        # add comment_tags col (after tag_album)
                migrate_meta_rating(conn)              # add rating col (after comment_tags)
                migrate_custom(conn)                   # add custom col (after rating), tag_edits too
                migrate_meta_tag_bpm(conn)             # add tag_bpm col (after custom)
                migrate_meta_tag_comment(conn)         # add tag_comment col (after tag_bpm)
                migrate_meta_tag_genre(conn)           # add tag_genre col (after tag_comment)
                migrate_files_first_seen(conn)         # add first_seen to files
                migrate_pd_manual(conn)                # add manual flag to pd_highlights
                migrate_loudness_tp(conn)              # add tp col to loudness
                migrate_waveforms_average(conn)        # add average col to waveforms
                migrate_playlist_index_finals(conn)    # add fkeys col to playlist_index
                migrate_play_log_composer(conn)        # add composer col to play_log
                migrate_play_log_list_folder(conn)     # add list_folder col (after composer)
                migrate_tag_edits_db_fields(conn)      # add title … tag_comment to tag_edits
                if legacy:
                    insert_legacy(conn, legacy)
                migrate_scan_meta_v3(conn)             # v2→v3: scan_meta → content-addressed
                migrate_features_gauss(conn)           # v9: add mfcc_mean/mfcc_cov columns
                conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
                invalidate_stale_metadata(conn)        # re-detect dance if logic version bumped
                drop_path_derived_meta(conn)           # once: rows that may hold a folder dance
                invalidate_stale_silences(conn)        # re-probe if the silence threshold moved
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            conn.execute("COMMIT")
            DB_INITIALIZED = path
    if migrated:
        # Outside the lock: the backup may write to a slow Dropbox or network
        # folder, and other threads' first db() call must not wait for it.
        # db_upkeep builds on this module, so it is looked up at call time.
        from planner.music.db_upkeep import backup_safely
        backup_safely()


# ── Audio Feature Cache ────────────────────────────────────────────────────────
MAX_MARK_TIMES = 64     # a Paso Doble has a handful of highlights
MAX_FP_LEN = 128


def valid_pd_mark(fp, times, afp=None) -> bool:
    """Whether a Paso Doble mark that came from outside (a transfer file, a
    backup) may be stored: non-empty fingerprint strings of sane length and a
    short list of finite, non-negative times."""
    return (isinstance(fp, str) and 0 < len(fp) <= MAX_FP_LEN
            and (afp is None or (isinstance(afp, str) and len(afp) <= MAX_FP_LEN))
            and isinstance(times, list) and len(times) <= MAX_MARK_TIMES
            and all(isinstance(t, (int, float)) and not isinstance(t, bool)
                    and math.isfinite(t) and t >= 0 for t in times))
