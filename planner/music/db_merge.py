"""🔀 Merge another DancePlaylist database into this one.

Marcel: "usefull if we use mac for audio anaylsis and want it on windows too,
since files are fingerprinted it should work". Every analysed row is keyed by
the content fingerprint, which comes from the file's bytes alone, so a synced
copy of a track has the same key on every PC.

The operator picks the parts (PARTS):
- the analysis, the rows a ⚗ pass would otherwise compute again: features,
  embeddings, loudness, silences, waveforms, vocals, noise, chroma, detected
  PD highlights, the audio fingerprints behind them, and the 📝 lyrics with
  their AI check. A row this database already has is kept, so a merge never
  overwrites what this PC measured;
- the operator's own rows: hand-set PD marks, 🧒 kid flags, tag edits and the
  📜 play log. Marcel 2026-12-01: "for the db merge hand set marks should also
  be merged, if we have two soruces of truth ask the user be file liek a file
  copy dialog on windows would do". Where both databases hold a different
  value, the plan names a Conflict and the caller decides; a hand-set mark
  replaces a detected one without asking, and the play log is a union.

Paths and scan rows stay as they are: the paths differ between the PCs. The
in-memory caches read the new rows on the next start.
"""
import contextlib
import json
import logging
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from planner.config import audio_db_file
from planner.lyrics import store
from planner.music import cache_writer
from planner.music.db import SILENCE_PROBE_KEY, bulk_writes_held, db, valid_pd_mark
from planner.music.db_upkeep import backup_before, read_only_uri
from planner.music.embeddings import EmbeddingStore

log = logging.getLogger("dancesport.db")

# What the operator can tick, in the dialog's order.
PARTS = ("analysis", "pd_marks", "kid_flags", "tag_edits", "play_log")

# table → the WHERE that picks its analysis rows ("" = all of them).
TABLES = {
    "features": "", "embeddings": "", "loudness": "", "silences": "",
    "waveforms": "", "vocals": "", "noise": "", "chroma_fps": "",
    "pd_highlights": "manual = 0", "audio_fps": "", "lyrics_ai": "",
}

# Rows read from the other database at a time.
MERGE_BATCH = 2000

# The operator's own rows: part → (table, the WHERE that picks them).
USER_ROWS = {
    "pd_marks": ("pd_highlights", "manual = 1"),
    "kid_flags": ("lyrics_override", "kid_unsuitable IS NOT NULL"),
    "tag_edits": ("tag_edits", ""),
    "play_log": ("play_log", ""),
}


class MergeError(ValueError):
    """The chosen file is no DancePlaylist database, or this one itself."""


@dataclass(frozen=True)
class TableStats:
    name: str
    columns: int
    rows: int | None     # None: the table could not be counted


@dataclass(frozen=True)
class DbStats:
    """What the dialog shows before a merge: Marcel, "also when merging a
    database that its stats like sizem table and column counts"."""
    size: int
    tables: list[TableStats]
    parts: dict[str, int]    # part → rows the other database offers
    # The titles behind the analysis rows: one title has a row in each analysis
    # table, so the rows alone read as far more music than there is.
    analysis_titles: int = 0


@dataclass(frozen=True)
class Conflict:
    """Both databases hold a different value for the same local title.
    `mine` / `theirs` are what the dialog shows: the PD times, the kid flag,
    or the tag fields that differ."""
    part: str
    fp: str
    name: str
    mine: Any
    theirs: Any

    @property
    def key(self) -> tuple[str, str]:
        return self.part, self.fp


@dataclass
class MergePlan:
    """What a merge of `src` writes: the analysis rows (kept where this
    database has them), the writes that need no question, and the conflicts."""
    src: Path
    # table → (columns, the SELECT that reads them from `src`): the rows stay
    # in the file until the merge streams them (embeddings: hundreds of MB).
    analysis: dict[str, tuple[list[str], str]] = field(default_factory=dict)
    writes: dict[str, list[tuple[str, Any]]] = field(default_factory=dict)
    conflicts: list[Conflict] = field(default_factory=list)
    play_log: tuple[list[str], list] | None = None
    # What an older database could not give (a column it lacks): "<what>: <why>".
    skipped: list[str] = field(default_factory=list)


def inspect(src: Path) -> DbStats:
    """The size of `src`, each of its tables with its column and row count,
    and how many rows each part would offer. Raises MergeError."""
    with _opened(src) as other:
        tables = [TableStats(name, len(_columns(other, name)), _count(other, name))
                  for name in _plain_tables(other)]
        parts = {part: _part_rows(other, part) for part in PARTS}
        titles = _analysis_titles(other)
    return DbStats(Path(src).stat().st_size, tables, parts, titles)


def plan_merge(src: Path, parts) -> MergePlan:
    """Read the ticked `parts` of `src` and work out what a merge writes.
    Raises MergeError for a file that is no DancePlaylist database or is this
    database."""
    cache_writer.CACHE_WRITER.flush()   # a mark just set is one of this PC's rows
    plan = MergePlan(Path(src))
    with _opened(src) as other:
        afps = _audio_fps(other)
        if "analysis" in parts:
            plan.analysis = _read(other, plan.skipped)
        if "pd_marks" in parts and _both_have(other, "pd_highlights"):
            with _skipped_if_older(plan.skipped, "pd_highlights (hand-set marks)"):
                _plan_marks(plan, other, afps)
        if "kid_flags" in parts and _both_have(other, "lyrics_override"):
            with _skipped_if_older(plan.skipped, "lyrics_override (kid flags)"):
                _plan_kid_flags(plan, other, afps)
        if "tag_edits" in parts and _both_have(other, "tag_edits"):
            _plan_tag_edits(plan, other, afps)
        if "play_log" in parts and _both_have(other, "play_log"):
            cols = [c for c in _columns(other, "play_log")
                    if c != "id" and c in set(_columns(db(), "play_log"))]
            plan.play_log = (cols, other.execute(
                f"SELECT {', '.join(cols)} FROM play_log").fetchall())   # nosec B608: names from both schemas
    return plan


OLDER_DB_ERRORS = ("no such column", "no such table")


@contextlib.contextmanager
def _skipped_if_older(skipped: list[str], what: str):
    """A database from an older app may lack a column a part filters on
    (pd_highlights.manual): that part is left out with a note, the rest still
    merges. Uncaught, the error read as "no DancePlaylist database"."""
    try:
        yield
    except sqlite3.OperationalError as exc:
        # Only a missing column or table means an older database; a lock or
        # a disk error is a real failure.
        if not str(exc).startswith(OLDER_DB_ERRORS):
            raise
        skipped.append(f"{what}: {exc}")
        log.warning("🔀 Merge leaves a part out\n"
                    "part: %s\n"
                    "why: %s", what, exc)


def merge_database(plan: MergePlan, replace: set[tuple[str, str]]) -> dict[str, int]:
    """Write `plan`; a conflict whose key is in `replace` takes the other
    database's value, every other one keeps this PC's. Returns {table or
    part: rows written}. This PC's own rows are backed up first when one of
    them is about to be replaced."""
    # A put queued since the plan lands first, not over what the merge writes.
    cache_writer.CACHE_WRITER.flush()
    chosen = [c for c in plan.conflicts if c.key in replace]
    if chosen:
        backup_before("merge")
    writes = {part: list(rows) for part, rows in plan.writes.items()}
    for c in chosen:
        writes[c.part].append((c.fp, c.theirs))
    conn = db()
    with bulk_writes_held():
        # IMMEDIATE: a deferred BEGIN fails at once when another thread
        # committed between its read and its write.
        conn.execute("BEGIN IMMEDIATE")
        try:
            written = {}
            if plan.analysis:
                with _opened(plan.src) as other:
                    written = _write_analysis(conn, other, plan.analysis)
            for part, rows in writes.items():
                written[part] = _write_user_rows(conn, part, rows)
            if plan.play_log is not None:
                written["play_log"] = _write_plays(conn, *plan.play_log)
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")
    return written


# ----- reading the other database -----

@contextlib.contextmanager
def _opened(src: Path):
    """`src` read-only, once it is known to be another DancePlaylist database."""
    src = Path(src)
    if src.resolve() == audio_db_file().resolve():
        raise MergeError("this is the database the app is using")
    # Only the open and the probe speak about `src`: an error of this app's own
    # database inside the `with` body is no reason to blame the other file.
    other = None
    try:
        other = sqlite3.connect(read_only_uri(src), uri=True)
        tables = _tables(other)
    except sqlite3.DatabaseError as exc:
        if other is not None:
            other.close()
        raise MergeError(f"{src} is no DancePlaylist database: {exc}") from exc
    with contextlib.closing(other):
        if "features" not in tables:
            raise MergeError("it has no analysis tables")
        yield other


def _plain_tables(conn: sqlite3.Connection) -> list[str]:
    """The tables a person would count: no SQLite internals, no full-text
    index and none of the shadow tables behind it."""
    rows = conn.execute("SELECT name, sql FROM sqlite_master WHERE type='table' "
                        "ORDER BY name").fetchall()
    virtual = [n for n, sql in rows if (sql or "").upper().startswith("CREATE VIRTUAL")]
    return [n for n, _sql in rows
            if not n.startswith("sqlite_") and n not in virtual
            and not any(n.startswith(v + "_") for v in virtual)]


def _count(conn: sqlite3.Connection, table: str, where: str = "") -> int | None:
    try:
        sql = f"SELECT COUNT(*) FROM {table}" + (f" WHERE {where}" if where else "")  # nosec B608
        return conn.execute(sql).fetchone()[0]
    except sqlite3.Error:
        return None


def _analysis_tables(other: sqlite3.Connection) -> list[tuple[str, str]]:
    """(table, WHERE) of each analysis table `other` has."""
    tables = _tables(other)
    named = [(t, w) for t, w in TABLES.items() if t in tables]
    if "lyrics" in tables:
        named.append(("lyrics", ""))
    return named


def _analysis_titles(other: sqlite3.Connection) -> int:
    """How many titles (fingerprints) have a row in any analysis table."""
    selects = [f"SELECT fp FROM {t}" + (f" WHERE {w}" if w else "")
               for t, w in _analysis_tables(other)]
    if not selects:
        return 0
    try:
        return other.execute(f"SELECT COUNT(*) FROM ({' UNION '.join(selects)})").fetchone()[0]   # nosec B608: names from TABLES
    except sqlite3.Error:
        return 0


def _part_rows(other: sqlite3.Connection, part: str) -> int:
    tables = _tables(other)
    if part == "analysis":
        return sum(_count(other, t, w) or 0 for t, w in _analysis_tables(other))
    table, where = USER_ROWS[part]
    return (_count(other, table, where) or 0) if table in tables else 0


def _both_have(other: sqlite3.Connection, table: str) -> bool:
    return table in _tables(other) and table in _tables(db())


def _audio_fps(other: sqlite3.Connection) -> dict[str, str]:
    if "audio_fps" not in _tables(other):
        return {}
    return dict(other.execute("SELECT fp, afp FROM audio_fps").fetchall())


def _read(other: sqlite3.Connection, skipped: list[str]) -> dict[str, tuple[list[str], str]]:
    """{table: (columns, SELECT)} of the analysis in `other`, in the columns
    both databases have (either one may be from an older app). Each SELECT is
    run once here, so a table that cannot be read that way goes into
    `skipped` now and not halfway through the merge."""
    tables = _tables(other)
    if "embeddings" in tables:
        EmbeddingStore.ensure_schema()   # made on first use; this PC may never have
    local = _tables(db())
    out = {}
    for table, where in TABLES.items():
        if table not in tables or table not in local:
            continue
        with _skipped_if_older(skipped, table):
            if table == "silences" and _silence_key(other) != SILENCE_PROBE_KEY:
                continue     # spans probed at another threshold are wrong here
            cols = [c for c in _columns(other, table) if c in set(_columns(db(), table))]
            sql = (f"SELECT {', '.join(cols)} FROM {table}"   # nosec B608: names from both schemas
                   + (f" WHERE {where}" if where else ""))
            other.execute(sql)
            out[table] = (cols, sql)
    if "lyrics" in tables and "lyrics" in local:
        with _skipped_if_older(skipped, "lyrics"):
            sql = "SELECT fp, text, derived, model, status, analysed_at FROM lyrics"
            other.execute(sql)
            out["lyrics"] = (["fp", "text", "derived", "model", "status", "analysed_at"], sql)
    return out


# ----- planning the operator's own rows -----

def _plan_marks(plan: MergePlan, other: sqlite3.Connection, afps: dict) -> None:
    """A hand-set mark replaces a detected one or none; against another
    hand-set one with other times it is a conflict."""
    rows = []
    for fp, times in other.execute("SELECT fp, times FROM pd_highlights WHERE manual = 1"):
        theirs = _parsed_times(times)
        if theirs is not None and valid_pd_mark(fp, theirs):
            rows.append((fp, theirs))
    local = {fp: (_parsed_times(times), manual) for fp, times, manual in
             db().execute("SELECT fp, times, manual FROM pd_highlights")}

    def mine_of(target):
        times, manual = local.get(target, (None, 0))
        return times if manual else None
    _plan_values(plan, other, afps, "pd_marks", rows, mine_of)


def _plan_kid_flags(plan: MergePlan, other: sqlite3.Connection, afps: dict) -> None:
    rows = [(fp, bool(v)) for fp, v in other.execute(
        "SELECT fp, kid_unsuitable FROM lyrics_override WHERE kid_unsuitable IS NOT NULL")]
    local = {fp: bool(v) for fp, v in db().execute(
        "SELECT fp, kid_unsuitable FROM lyrics_override WHERE kid_unsuitable IS NOT NULL")}
    _plan_values(plan, other, afps, "kid_flags", rows, local.get)


def _plan_values(plan: MergePlan, other: sqlite3.Connection, afps: dict, part: str,
                 rows: list[tuple[str, Any]], mine_of) -> None:
    """One value per title: written where this PC has none, a conflict where
    it has another."""
    conn = db()
    plan.writes[part] = []
    own = {fp for fp, _theirs in rows}
    for fp, theirs in rows:
        for target in _copies_without_own(conn, afps, fp, own):
            mine = mine_of(target)
            if mine is None:
                plan.writes[part].append((target, theirs))
            elif mine != theirs:
                plan.conflicts.append(Conflict(part, target, _name_of(other, target),
                                               mine, theirs))


def _plan_tag_edits(plan: MergePlan, other: sqlite3.Connection, afps: dict) -> None:
    """Field by field: NULL is the file's own value, so a field only one side
    edited is filled in; a field both edited otherwise is a conflict."""
    conn = db()
    cols = [c for c in _columns(other, "tag_edits")
            if c != "fp" and c in set(_columns(conn, "tag_edits"))]
    names = ", ".join(cols)
    local = {row[0]: dict(zip(cols, row[1:], strict=True)) for row in
             conn.execute(f"SELECT fp, {names} FROM tag_edits")}   # nosec B608: names from both schemas
    plan.writes["tag_edits"] = []
    own = {fp for (fp,) in other.execute("SELECT fp FROM tag_edits")}
    for row in other.execute(f"SELECT fp, {names} FROM tag_edits"):   # nosec B608
        theirs = {c: v for c, v in zip(cols, row[1:], strict=True) if v is not None}
        for target in _copies_without_own(conn, afps, row[0], own):
            mine = local.get(target, {})
            fill = {c: v for c, v in theirs.items() if mine.get(c) is None}
            differ = {c: v for c, v in theirs.items()
                      if mine.get(c) is not None and mine[c] != v}
            if fill:
                plan.writes["tag_edits"].append((target, fill))
            if differ:
                plan.conflicts.append(Conflict("tag_edits", target, _name_of(other, target),
                                               {c: mine[c] for c in differ}, differ))


def _parsed_times(times) -> list | None:
    try:
        parsed = json.loads(times)
    except (TypeError, ValueError):
        return None
    return parsed if isinstance(parsed, list) else None


def _name_of(other: sqlite3.Connection, fp: str) -> str:
    """The file name the title has here, else on the other PC, else its fp."""
    sql = ("SELECT f.path FROM fingerprints g JOIN files f ON f.id = g.file_id "
           "WHERE g.fp = ? LIMIT 1")
    for conn in (db(), other):
        with contextlib.suppress(sqlite3.Error):
            row = conn.execute(sql, (fp,)).fetchone()
            if row:
                return Path(row[0]).name
    return fp


# ----- writing -----

def _write_analysis(conn: sqlite3.Connection, other: sqlite3.Connection,
                    queries: dict[str, tuple[list[str], str]]) -> dict[str, int]:
    """Every row under its own key and under each local key with the same
    audio: the content fingerprint covers the tags, so a copy tagged otherwise
    on the other PC has another key (Marcel: "the fingerprint is byte-based:
    what is with metadata like mp3 tags?"). The fp is every table's first column.
    The rows come from `other` in batches, never all at once."""
    afps = dict(other.execute(queries["audio_fps"][1])) if "audio_fps" in queries else {}
    copies: dict[str, list[str]] = {}

    def copies_of(fp: str) -> list[str]:
        if fp not in copies:
            copies[fp] = _same_audio(conn, afps, fp)
        return copies[fp]

    added: dict[str, int] = {}
    for table, (cols, select) in queries.items():
        insert = (f"INSERT OR IGNORE INTO {table} ({', '.join(cols)}) "   # nosec B608
                  f"VALUES ({', '.join('?' * len(cols))})")
        cur = other.execute(select)
        added[table] = 0
        while data := cur.fetchmany(MERGE_BATCH):
            if table != "audio_fps":
                data = [(t, *row[1:]) for row in data for t in copies_of(row[0])]
            if table == "lyrics":
                added[table] += _add_lyrics(conn, data)
            else:
                added[table] += sum(conn.execute(insert, row).rowcount for row in data)
        if table == "audio_fps":
            copies.clear()   # the fingerprints just written find more copies
    return added


def _write_user_rows(conn: sqlite3.Connection, part: str, rows: list[tuple[str, Any]]) -> int:
    for fp, value in rows:
        if part == "pd_marks":
            conn.execute("INSERT OR REPLACE INTO pd_highlights (fp, times, manual) "
                         "VALUES (?,?,1)", (fp, json.dumps(value)))
        elif part == "kid_flags":
            conn.execute("INSERT OR REPLACE INTO lyrics_override (fp, kid_unsuitable) "
                         "VALUES (?,?)", (fp, int(value)))
        else:
            # Only the fields named: an upsert keeps every other field of the row.
            cols = list(value)
            conn.execute(
                f"INSERT INTO tag_edits (fp, {', '.join(cols)}) "   # nosec B608: names from both schemas
                f"VALUES ({', '.join('?' * (len(cols) + 1))}) ON CONFLICT(fp) DO UPDATE SET "
                + ", ".join(f"{c} = excluded.{c}" for c in cols),
                (fp, *value.values()))
    return len(rows)


def _write_plays(conn: sqlite3.Connection, cols: list[str], rows: list) -> int:
    """The plays this log lacks; the same start of the same file is one play."""
    sql = (f"INSERT OR IGNORE INTO play_log ({', '.join(cols)}) "   # nosec B608: names from both schemas
           f"VALUES ({', '.join('?' * len(cols))})")
    return sum(conn.execute(sql, row).rowcount for row in rows)


def _same_audio(conn: sqlite3.Connection, afps: dict[str, str], fp: str) -> list[str]:
    """`fp` and every local fingerprint whose audio fingerprint is fp's."""
    afp = afps.get(fp)
    if not afp:
        return [fp]
    return [fp] + [t for (t,) in conn.execute(
        "SELECT fp FROM audio_fps WHERE afp = ? AND fp <> ?", (afp, fp))]


def _copies_without_own(conn: sqlite3.Connection, afps: dict[str, str], fp: str,
                        own: set[str]) -> list[str]:
    """`_same_audio`, but for the copies the other database has a value of
    their `own` for: two copies of one recording may be edited differently."""
    return [t for t in _same_audio(conn, afps, fp) if t == fp or t not in own]


def _add_lyrics(conn: sqlite3.Connection, data: list) -> int:
    """The transcripts this database has none of, each put into the word
    index too: lyrics_fts is keyed by this database's own lyrics.id."""
    n = 0
    for row in data:
        text = store.unpacked(row[1]) if row[1] else ""
        if text is None:   # one damaged row must not stop the merge (review 12-07 F49)
            log.warning("📝 Merge: transcript unreadable, left out\n"
                        "fp: %s", row[0])
            continue
        if store.json_object(row[2], row[0]) is None:
            continue
        cur = conn.execute("INSERT OR IGNORE INTO lyrics (fp, text, derived, model, status, "
                           "analysed_at) VALUES (?,?,?,?,?,?)", row)
        if not cur.rowcount:
            continue
        n += 1
        if text:
            conn.execute("INSERT INTO lyrics_fts (rowid, text) VALUES (?, ?)",
                         (cur.lastrowid, text))
    return n


def _tables(conn: sqlite3.Connection) -> set[str]:
    return {n for (n,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]


def _silence_key(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT value FROM app_meta WHERE key = 'silence_noise_db'").fetchone()
    return None if row is None else row[0]
