"""📝 Transcripts in audio_features.db, keyed by the content fingerprint like
every other analysis: the text zlib-compressed, a word index over it, the
derived data as JSON with the model that made it, and the operator's own
kid flag beside it.

Tables (planner.music.db_schema.ensure_schema):
  lyrics          (id, fp UNIQUE, text zlib, derived JSON, model, status, analysed_at)
  lyrics_fts      FTS5 over the text, rowid = lyrics.id. Contentless: the
                  text is kept once, compressed, and not a second time in the
                  index (about 700 B of index per track in the spike).
  lyrics_override (fp, kid_unsuitable) — the manual flag. A table of its own,
                  so writing a new analysis never touches it.
  lyrics_ai       (fp, model, answers JSON, checked_at) — the AI's kid check
                  (planner.lyrics.ai_check), apart for the same reason.
  lyrics_translation (fp, text zlib, source, translated_at) — the transcript
                  in English (planner.lyrics.translate); `source` is the hash
                  of the transcript it was made from.

The model tag lets a later, better model re-run only what an older one made.
"""
import contextlib
import hashlib
import json
import logging
import sqlite3
import time
import zlib
from dataclasses import dataclass, field
from pathlib import PurePath

from planner.lyrics.search_phrases import phrases
from planner.music.db import db
from planner.music.paths import foreign_name

log = logging.getLogger("dancesport.lyrics")

STATUS_OK = "ok"


# The loop guard stopped the transcriber. What it heard until then is kept:
# a swear word sung before the loop is still a hit.
STATUS_LOOP = "loop"


# Skipped by its name ("instrumental", "karaoke"): nothing was transcribed.
STATUS_SKIPPED = "skipped"


# The transcriber could not read the file.
STATUS_FAILED = "failed"


# Failed, and the operator chose to leave the file out of later runs: one that
# kills or hangs the transcriber costs its full wait on every run otherwise.
# A repaired or re-encoded file has new content, so a new fingerprint, and is
# transcribed afresh. Nothing was heard: it counts as unchecked for kids.
STATUS_EXCLUDED = "excluded"



@dataclass
class Lyrics:
    text: str
    derived: dict = field(default_factory=dict)
    model: str = ""
    status: str = STATUS_OK


@contextlib.contextmanager
def _transaction(conn: sqlite3.Connection):
    """One transaction for the row and its index entry, unless the caller
    already holds one (a bulk write)."""
    if conn.in_transaction:
        yield
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def put(fp: str, lyrics: Lyrics) -> None:
    """Store one track's analysis, replacing the one before. The manual kid
    flag is not touched."""
    conn = db()
    with _transaction(conn):
        _unindex(conn, fp)
        conn.execute(
            "INSERT INTO lyrics (fp, text, derived, model, status, analysed_at) "
            "VALUES (?,?,?,?,?,?) ON CONFLICT(fp) DO UPDATE SET text = excluded.text, "
            "derived = excluded.derived, model = excluded.model, status = excluded.status, "
            "analysed_at = excluded.analysed_at",
            (fp, zlib.compress(lyrics.text.encode("utf-8"), 9),
             json.dumps(lyrics.derived, ensure_ascii=False, separators=(",", ":")),
             lyrics.model, lyrics.status, time.time()))
        _index(conn, fp)


def _unindex(conn: sqlite3.Connection, fp: str) -> None:
    row = conn.execute("SELECT id FROM lyrics WHERE fp = ?", (fp,)).fetchone()
    if row is not None:
        conn.execute("DELETE FROM lyrics_fts WHERE rowid = ?", row)


def _index(conn: sqlite3.Connection, fp: str) -> None:
    row = conn.execute("SELECT id, text FROM lyrics WHERE fp = ?", (fp,)).fetchone()
    if row is None or not row[1]:
        return
    text = unpacked(row[1])
    if text:
        conn.execute("INSERT INTO lyrics_fts (rowid, text) VALUES (?, ?)", (row[0], text))


def reindex(fp: str) -> None:
    """Put a track into the word index again. A re-tagged file's row was
    copied under its new fingerprint with a new id, which the index does not
    know yet (planner.music.audio_cache._reattach_retagged)."""
    conn = db()
    with _transaction(conn):
        _unindex(conn, fp)
        _index(conn, fp)


def json_object(raw: str | None, fp: str) -> dict | None:
    """A stored JSON object, {} for an empty cell. None when the cell is
    damaged: its row then counts as not analysed, and the others stay."""
    try:
        found = json.loads(raw or "{}")
    except (TypeError, ValueError):
        found = None
    if isinstance(found, dict):
        return found
    log.warning("📝 Lyrics: stored data unreadable, the title counts as not analysed\n"
                "fp: %s", fp)
    return None


def get(fp: str) -> Lyrics | None:
    row = db().execute("SELECT text, derived, model, status FROM lyrics WHERE fp = ?",
                       (fp,)).fetchone()
    if row is None:
        return None
    text = unpacked(row[0]) if row[0] else ""
    derived = json_object(row[1], fp)
    if text is None or derived is None:
        return None
    return Lyrics(text=text, derived=derived, model=row[2] or "", status=row[3] or STATUS_OK)


def derived_all() -> dict[str, dict]:
    """{fp: derived data} of every analysed track, for a filter over the
    whole library in one read."""
    rows = db().execute("SELECT fp, derived FROM lyrics").fetchall()
    return {fp: derived for fp, d in rows if (derived := json_object(d, fp)) is not None}


def derivable() -> list[tuple[str, str, dict]]:
    """(fp, text, derived data) of every row whose flags come from its text:
    a transcript that heard the song, whole or up to a loop, and a title
    skipped by its name, whose empty text leaves only its name to read."""
    rows = db().execute("SELECT fp, text, derived FROM lyrics WHERE status IN (?, ?, ?)",
                        (STATUS_OK, STATUS_LOOP, STATUS_SKIPPED)).fetchall()
    out = []
    for fp, blob, d in rows:
        text = unpacked(blob) if blob else ""
        if text is None:   # one damaged row must not stop the rest (review 12-07 F49)
            log.warning("📝 Lyrics: transcript unreadable, left as it is\n"
                        "fp: %s", fp)
            continue
        derived = json_object(d, fp)
        if derived is not None:
            out.append((fp, text, derived))
    return out


def unpacked(blob: bytes) -> str | None:
    """A stored transcript's text, or None when zlib or UTF-8 cannot read the
    blob: a damaged row, or one merged from a damaged database."""
    try:
        return zlib.decompress(blob).decode("utf-8")
    except (zlib.error, UnicodeDecodeError):
        return None


def file_titles() -> dict[str, list[str]]:
    """{fp: the names, without folder and extension, of the files this
    database knows for a transcript}: the title its kid flags read when it is
    derived again. One recording can have several names."""
    rows = db().execute("SELECT g.fp, f.path FROM fingerprints g JOIN files f ON f.id = g.file_id"
                        " WHERE g.fp IN (SELECT fp FROM lyrics)").fetchall()
    out: dict[str, list[str]] = {}
    for fp, path in rows:
        stem = PurePath(foreign_name(path)).stem    # a Mac path read on Windows too
        names = out.setdefault(fp, [])
        if stem not in names:
            names.append(stem)
    return out


def put_derived(rows: dict[str, dict]) -> None:
    """Replace the derived data of these tracks in one transaction. The text
    and its word index stay as they are."""
    conn = db()
    with _transaction(conn):
        conn.executemany("UPDATE lyrics SET derived = ? WHERE fp = ?",
                         [(json.dumps(d, ensure_ascii=False, separators=(",", ":")), fp)
                          for fp, d in rows.items()])


def transcripts() -> tuple[int, int]:
    """(how many transcripts are stored, their compressed text in bytes)."""
    count, size = db().execute(
        "SELECT COUNT(*), COALESCE(SUM(LENGTH(text)), 0) FROM lyrics").fetchone()
    return count, size


def exclude(fps: list[str]) -> None:
    """Leave these failed tracks out of later lyrics runs (STATUS_EXCLUDED)."""
    db().executemany("UPDATE lyrics SET status = ? WHERE fp = ? AND status = ?",
                     [(STATUS_EXCLUDED, fp, STATUS_FAILED) for fp in fps])


def languages() -> dict[str, str]:
    """{fp: language code} of every track sung in a language the transcriber
    was sure of; a guess below its threshold is left out, as Ask AI does."""
    return {fp: d["lang"] for fp, d in derived_all().items()
            if d.get("lang") and not d.get("lang_uncertain")}


def analysed() -> dict[str, tuple[str, str]]:
    """{fp: (model, status)} of every analysed track: what still needs a run.
    One whose derived data is damaged is not among them, so a run repairs it."""
    return {fp: (model or "", status or STATUS_OK) for fp, model, status, derived
            in db().execute("SELECT fp, model, status, derived FROM lyrics")
            if json_object(derived, fp) is not None}


def search(query: str) -> set[str]:
    """The fingerprints whose lyrics sing `query`, its words in that order.

    The query may come from the model, so it is never read as FTS syntax:
    only its words go in, as quoted phrases, with and without an apostrophe
    ("dont" and "don't" find each other). No word, no hit."""
    return _singing([_quoted(p.words) for p in phrases(query or "")])


def search_typed(query: str) -> set[str]:
    """`search` for a box that searches while it is typed in: the last word
    may be unfinished, "midni" finds "midnight"."""
    return _singing([_quoted(p.words) + ("*" if p.open_end else "")
                     for p in phrases(query)])


def _quoted(words: tuple[str, ...]) -> str:
    return '"' + " ".join(words) + '"'


def _singing(wanted: list[str]) -> set[str]:
    """The fingerprints whose lyrics hold one of these FTS phrases."""
    if not wanted:
        return set()
    rows = db().execute("SELECT l.fp FROM lyrics_fts f JOIN lyrics l ON l.id = f.rowid "
                        "WHERE lyrics_fts MATCH ?", (" OR ".join(wanted),)).fetchall()
    return {fp for (fp,) in rows}


def set_kid_override(fp: str, value: bool | None) -> None:
    """The operator's own word on a title: True not for kids, False fine for
    kids, None back to what the analysis says."""
    conn = db()
    if value is None:
        conn.execute("DELETE FROM lyrics_override WHERE fp = ?", (fp,))
    else:
        conn.execute("INSERT OR REPLACE INTO lyrics_override (fp, kid_unsuitable) VALUES (?,?)",
                     (fp, int(value)))


def kid_override(fp: str) -> bool | None:
    row = db().execute("SELECT kid_unsuitable FROM lyrics_override WHERE fp = ?",
                       (fp,)).fetchone()
    return None if row is None or row[0] is None else bool(row[0])


def kid_overrides() -> dict[str, bool]:
    return {fp: bool(v) for fp, v in
            db().execute("SELECT fp, kid_unsuitable FROM lyrics_override") if v is not None}


def put_ai(fp: str, model: str, answers: dict) -> None:
    """Store the AI's answers on one track, replacing the ones before."""
    db().execute("INSERT OR REPLACE INTO lyrics_ai (fp, model, answers, checked_at) "
                 "VALUES (?,?,?,?)", (fp, model, json.dumps(answers), time.time()))


def drop_ai(fp: str) -> None:
    """Forget the AI's answers on one track: they were about a transcript
    that has since been replaced."""
    db().execute("DELETE FROM lyrics_ai WHERE fp = ?", (fp,))


def ai_model(fp: str) -> str | None:
    """The model that checked this track, None when none did."""
    found = ai_of(fp)
    return None if found is None else found[0]


def ai_of(fp: str) -> tuple[str, dict] | None:
    """(model, answers) of the AI check on one track, None when it had none."""
    row = db().execute("SELECT model, answers FROM lyrics_ai WHERE fp = ?", (fp,)).fetchone()
    if row is None:
        return None
    answers = json_object(row[1], fp)
    return None if answers is None else (row[0] or "", answers)


def put_translation(fp: str, transcript: str, english: str) -> None:
    """Keep `transcript`'s English translation, replacing the one before."""
    db().execute("INSERT OR REPLACE INTO lyrics_translation (fp, text, source, translated_at) "
                 "VALUES (?,?,?,?)", (fp, zlib.compress(english.encode("utf-8"), 9),
                                      _source_hash(transcript), time.time()))


def translation(fp: str, transcript: str) -> str | None:
    """The English translation of `transcript`, None when there is none or
    it was made from another transcript of the track."""
    row = db().execute("SELECT text, source FROM lyrics_translation WHERE fp = ?",
                       (fp,)).fetchone()
    if row is None or row[1] != _source_hash(transcript):
        return None
    return unpacked(row[0])


def _source_hash(transcript: str) -> str:
    return hashlib.sha1(transcript.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]


def ai_all() -> dict[str, tuple[str, dict]]:
    """{fp: (model, answers)} of every track the AI checked."""
    return {fp: (model or "", answers)
            for fp, model, raw in db().execute("SELECT fp, model, answers FROM lyrics_ai")
            if (answers := json_object(raw, fp)) is not None}


def kid_rows() -> dict[str, tuple[dict, str]]:
    """{fp: (derived data, status)} of every analysed track: what the kid
    verdict (planner.lyrics.verdict) is decided from, in one read."""
    return {fp: (derived, status or STATUS_OK) for fp, raw, status
            in db().execute("SELECT fp, derived, status FROM lyrics")
            if (derived := json_object(raw, fp)) is not None}
