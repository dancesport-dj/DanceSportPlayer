"""Audio-cache schema: table creation, column migrations and the one-time legacy import, run by planner.music.db._init_db."""
import json
import sqlite3
from pathlib import Path

from planner.config import (
    audio_db_file,
)
from planner.models import DANCE_NAMES
from planner.music.others_dance import others_dance_from_path
from planner.music.parsing import detect_dance


def ensure_schema(conn: sqlite3.Connection) -> None:
    # Statement by statement, not executescript: that COMMITs whatever
    # transaction is open first, and this runs inside the migration's one.
    script = (
        "CREATE TABLE IF NOT EXISTS files ("
        "  id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL);"
        "CREATE TABLE IF NOT EXISTS features ("
        "  fp TEXT PRIMARY KEY, bpm REAL, centroid REAL, rms REAL, mfcc BLOB,"
        "  mfcc_mean BLOB, mfcc_cov BLOB);"
        "CREATE TABLE IF NOT EXISTS fingerprints ("
        "  file_id INTEGER PRIMARY KEY REFERENCES files(id), mtime INTEGER, fp TEXT);"
        # Copies and orphans are found by fp, not by file: without this every
        # such lookup scans the whole table.
        "CREATE INDEX IF NOT EXISTS idx_fingerprints_fp ON fingerprints(fp);"
        f"CREATE TABLE IF NOT EXISTS scan_meta ("
        f"  ckey TEXT PRIMARY KEY, {db.META_COLS_SQL});"
        # The tag values a scan_meta row was worked out from, and the
        # DANCE_DETECT_VERSION it was worked out with (raw_tags.RawTags).
        "CREATE TABLE IF NOT EXISTS scan_raw ("
        "  ckey TEXT PRIMARY KEY, raw TEXT NOT NULL, detect INTEGER NOT NULL);"
        f"CREATE TABLE IF NOT EXISTS global_meta ("
        f"  file_id INTEGER PRIMARY KEY REFERENCES files(id), mtime INTEGER, {db.META_COLS_SQL});"
        "CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY, value TEXT);"
        # One row per learned playlist (an .m3u file OR a tournament folder), with
        # the match keys its lines derive. `sig` is the file's mtime+size, so an
        # untouched playlist is never re-read. See PlaylistIndexCache.
        "CREATE TABLE IF NOT EXISTS playlist_index ("
        "  root TEXT NOT NULL, pl_id TEXT NOT NULL, sig TEXT NOT NULL,"
        "  cls TEXT, mkeys TEXT NOT NULL, fkeys TEXT, skeys TEXT,"
        "  PRIMARY KEY (root, pl_id));"
        # The match keys a library title derives (`_match_keys`), by what they
        # are derived from: key version, file stem, dance, tag title and artist.
        # See MatchKeyCache.
        "CREATE TABLE IF NOT EXISTS match_keys (inputs TEXT PRIMARY KEY, mkeys TEXT NOT NULL);"
        # EBU R128 integrated loudness, content-addressed like `features` (byte-identical
        # copies share one measurement). Filled by the GUI's ffmpeg loudness pass.
        # `tp` is the true peak (dBTP) from the same run; NULL where it was
        # measured before the column, which puts the track back on the pass.
        "CREATE TABLE IF NOT EXISTS loudness (fp TEXT PRIMARY KEY, lufs REAL, tp REAL);"
        # Paso Doble highlight times, content-addressed too. `times` is a JSON
        # array [h1,h2,h3] in seconds; h1/h2 may be null (no clear candidate).
        # Filled by the GUI's 🐂 highlight pass / on-the-fly during playback.
        "CREATE TABLE IF NOT EXISTS pd_highlights ("
        "  fp TEXT PRIMARY KEY, times TEXT, manual INTEGER DEFAULT 0);"
        # Silent stretches inside a track, content-addressed too. `spans` is a
        # JSON array of [start, end] pairs in seconds (ffmpeg silencedetect).
        # Used to measure the REAL play length and to skip stillness in playback.
        "CREATE TABLE IF NOT EXISTS silences (fp TEXT PRIMARY KEY, spans TEXT);"
        # The 〰 outline the player card draws above its seek bar, content-
        # addressed too: `average` level and `peaks`, each float32 0..1, one
        # per slice (600, ~2.4 KB).
        # Decoding a title takes about a second; a stored one draws at once.
        "CREATE TABLE IF NOT EXISTS waveforms (fp TEXT PRIMARY KEY, peaks BLOB,"
        "  average BLOB);"
        # Vocal-stem energy share (0..1), content-addressed too. Measured by the
        # optional Demucs source separation (🎙️ Analyze vocals); a track whose
        # vocal stem carries almost no energy is instrumental (planner.music.vocals).
        "CREATE TABLE IF NOT EXISTS vocals (fp TEXT PRIMARY KEY, vocal_share REAL);"
        # Noise floor in dBFS, content-addressed too: the quietest moment a track
        # ever reaches (ffmpeg astats). A clean digital file gets down to its
        # lead-in silence, a tape or vinyl rip never gets below its own hiss —
        # that's the 🔇 Check-Music warning.
        "CREATE TABLE IF NOT EXISTS noise (fp TEXT PRIMARY KEY, floor_db REAL);"
        "CREATE TABLE IF NOT EXISTS chroma_fps (fp TEXT PRIMARY KEY, words BLOB, duration REAL);"
        # Stars / classes / markers changed in the app's tag editor; they win over
        # the file's own tags (planner.music.tag_edits). NULL = the file's value.
        "CREATE TABLE IF NOT EXISTS tag_edits (fp TEXT PRIMARY KEY, rating INTEGER, "
        "  classes_ok TEXT, is_instrumental INTEGER, comment_tags TEXT, custom TEXT, "
        "  title TEXT, tag_artist TEXT, tag_album TEXT, year INTEGER, genre TEXT, "
        "  tag_comment TEXT);"
        # The tag-independent audio fingerprint behind each content fingerprint,
        # written whenever a file is hashed. A tag editor rewrites the file and
        # with it `fp`, the key to every analysed row; this is what still matches,
        # so the analysis under the old key is copied onto the new one instead of
        # decoding the library again (AudioCache._reattach_retagged).
        "CREATE TABLE IF NOT EXISTS audio_fps (fp TEXT PRIMARY KEY, afp TEXT NOT NULL);"
        "CREATE INDEX IF NOT EXISTS idx_audio_fps_afp ON audio_fps(afp);"
        # 📜 What actually ran in playing mode, one row per title heard >10 s
        # (planner.playing.play_log). `started_at` is local ISO time with its UTC
        # offset (older rows have none); `length` the track's own duration, so
        # the report can work out how long it ran.
        "CREATE TABLE IF NOT EXISTS play_log ("
        "  id INTEGER PRIMARY KEY, started_at TEXT NOT NULL, path TEXT NOT NULL,"
        "  artist TEXT, title TEXT, dance TEXT, list_name TEXT, length REAL,"
        "  composer TEXT, list_folder TEXT, UNIQUE (started_at, path));"
        # 📝 Transcribed lyrics, content-addressed too (planner.lyrics.store):
        # `text` zlib, `derived` JSON, `model` what made it. The word index is
        # contentless, keyed by lyrics.id, so the text is not stored twice.
        "CREATE TABLE IF NOT EXISTS lyrics (id INTEGER PRIMARY KEY, fp TEXT UNIQUE NOT NULL,"
        "  text BLOB, derived TEXT, model TEXT, status TEXT, analysed_at REAL);"
        "CREATE VIRTUAL TABLE IF NOT EXISTS lyrics_fts USING fts5(text, content='',"
        "  contentless_delete=1, tokenize='unicode61 remove_diacritics 2');"
        # The operator's own kid flag, kept apart so a new analysis never touches it.
        "CREATE TABLE IF NOT EXISTS lyrics_override (fp TEXT PRIMARY KEY, kid_unsuitable INTEGER);"
        # The AI's kid check of the transcript (planner.lyrics.ai_check): its
        # probabilities as JSON, with the model that gave them. Apart too, so a
        # new transcript does not throw away a check that cost a request.
        "CREATE TABLE IF NOT EXISTS lyrics_ai (fp TEXT PRIMARY KEY, model TEXT, answers TEXT,"
        "  checked_at REAL);"
        # The transcript in English (planner.lyrics.translate), zlib, with a
        # hash of the transcript it was made from: a new one is not its source.
        "CREATE TABLE IF NOT EXISTS lyrics_translation (fp TEXT PRIMARY KEY, text BLOB,"
        "  source TEXT, translated_at REAL);"
    )
    for statement in script.split(";"):
        if statement.strip():
            conn.execute(statement)

def _add_missing_column(conn: sqlite3.Connection, table: str, column: str, kind: str,
                note: str = "") -> None:
    """ALTER `column` onto `table` when the table exists without it.

    A missing table is left alone: the CREATE script already has every column."""
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if cols and column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")
        db.log.info("  ♻️  %s: added %s column%s", table, column, note)

def migrate_meta_duration(conn: sqlite3.Connection) -> None:
    """Append the `duration` column to pre-existing scan_meta / global_meta tables.

    Older DBs predate track lengths; ALTER keeps the expensive cached metadata and
    leaves duration NULL — `_make_entry` then re-probes just the length (cheap mutagen
    header read) once per file and heals the row in place."""
    for table in ("scan_meta", "global_meta"):
        _add_missing_column(conn, table, "duration", "INTEGER", " (track lengths fill in lazily)")

def migrate_files_first_seen(conn: sqlite3.Connection) -> None:
    """Append `first_seen` to `files`: when the library first registered a path.

    Rows from before the column stay NULL (nobody knows), which the library
    shows as the file's creation time instead."""
    _add_missing_column(conn, "files", "first_seen", "REAL")

def migrate_pd_manual(conn: sqlite3.Connection) -> None:
    """Append the `manual` flag column to a pre-existing pd_highlights table.

    Manually learned Paso Doble highlights (set by the user at the playhead) are
    flagged so the 🐂 auto-detection never overwrites them."""
    _add_missing_column(conn, "pd_highlights", "manual", "INTEGER DEFAULT 0")

def migrate_loudness_tp(conn: sqlite3.Connection) -> None:
    """Append the true-peak column to a pre-existing loudness table.

    Left NULL: the 📊 loudness pass measures those tracks once more, and the
    gain cap leaves a track alone until its peak is on record."""
    _add_missing_column(conn, "loudness", "tp", "REAL")

def migrate_waveforms_average(conn: sqlite3.Connection) -> None:
    """Append the average level to a pre-existing waveforms table.

    Left NULL: such a title is decoded once more when it next plays."""
    _add_missing_column(conn, "waveforms", "average", "BLOB")

def migrate_playlist_index_finals(conn: sqlite3.Connection) -> None:
    """Append the `fkeys` / `skeys` columns to a pre-existing playlist_index table.

    Which of a playlist's keys were danced in its FINAL and in its SEMIFINAL came
    later than the index itself. The columns are left NULL here and the rows are
    dropped by the cache's own VERSION bump anyway — this only keeps the INSERT
    from failing on a table that predates them."""
    for col in ('fkeys', 'skeys'):
        _add_missing_column(conn, "playlist_index", col, "TEXT",
                    " (the late rounds are re-derived on the next start)")

def migrate_play_log_composer(conn: sqlite3.Connection) -> None:
    """Append the `composer` column to a pre-existing play_log table.

    The GEMA report names who wrote each title; the plays logged before the
    column came keep an empty one."""
    _add_missing_column(conn, "play_log", "composer", "TEXT")

def migrate_play_log_list_folder(conn: sqlite3.Connection) -> None:
    """Append the `list_folder` column to play_log. MUST run after
    `migrate_play_log_composer`: the fresh DDL has it last.

    The folder of the list's .m3u ("31.10.2030 Autumn Ball Lakeside") tells a
    later evening at the same place what its guests heard; older plays keep
    an empty one."""
    _add_missing_column(conn, "play_log", "list_folder", "TEXT")

def migrate_tag_edits_db_fields(conn: sqlite3.Connection) -> None:
    """Append the database mode's columns to a pre-existing tag_edits table;
    the edits made before it stay as they were (NULL = the file's value)."""
    for col, kind in db.TAG_EDIT_DB_COLS:
        _add_missing_column(conn, "tag_edits", col, kind)

def migrate_meta_album(conn: sqlite3.Connection) -> None:
    """Append the `tag_album` column to pre-existing scan_meta / global_meta tables.

    Album (ID3 TALB) was added after duration; ALTER keeps the cached metadata and
    leaves tag_album NULL — `_make_entry` heals the row in place once it re-reads the
    file's tags. MUST run after `migrate_meta_duration` so tag_album stays last."""
    for table in ("scan_meta", "global_meta"):
        _add_missing_column(conn, table, "tag_album", "TEXT", " (album names fill in lazily)")

def migrate_meta_comment_tags(conn: sqlite3.Connection) -> None:
    """Append the `comment_tags` column to pre-existing scan_meta / global_meta.

    The free COMM markers (vocal_f, classic, eintanzen, …) were added after
    tag_album; ALTER keeps the cached metadata and leaves the column NULL, which
    reads back as "no markers". Those rows only heal when the file is re-read, so
    a full re-scan is what actually fills them in. MUST run after
    `migrate_meta_album` so the column order matches _META_COLS."""
    for table in ("scan_meta", "global_meta"):
        _add_missing_column(conn, table, "comment_tags", "TEXT",
                    " (markers fill in on the next full scan)")

def migrate_meta_rating(conn: sqlite3.Connection) -> None:
    """Append the `rating` column (POPM stars) to pre-existing scan_meta /
    global_meta. MUST run after `migrate_meta_comment_tags` so the column order
    matches _META_COLS. The v5 detect bump re-reads every file, which fills it."""
    for table in ("scan_meta", "global_meta"):
        _add_missing_column(conn, table, "rating", "INTEGER")

def migrate_custom(conn: sqlite3.Connection) -> None:
    """Append the `custom` column (planner.music.custom_field) to pre-existing
    scan_meta / global_meta — after `rating`, so the order matches _META_COLS —
    and to tag_edits. NULL in the meta tables is "not read yet": the scan
    reads the mapped frame the next time it looks at the file."""
    for table in ("scan_meta", "global_meta", "tag_edits"):
        _add_missing_column(conn, table, "custom", "TEXT")

def migrate_meta_tag_bpm(conn: sqlite3.Connection) -> None:
    """Append the `tag_bpm` column (the ID3 TBPM frame) to pre-existing
    scan_meta / global_meta — after `custom`, so the order matches _META_COLS.
    The v6 detect bump clears both tables, so every row is read anew."""
    for table in ("scan_meta", "global_meta"):
        _add_missing_column(conn, table, "tag_bpm", "REAL")

def migrate_meta_tag_comment(conn: sqlite3.Connection) -> None:
    """Append the `tag_comment` column (the COMM text as written) to
    pre-existing scan_meta / global_meta — after `tag_bpm`, so the order matches
    _META_COLS. Old rows stay NULL; `_make_entry` reads the comment once."""
    for table in ("scan_meta", "global_meta"):
        _add_missing_column(conn, table, "tag_comment", "TEXT")

def migrate_meta_tag_genre(conn: sqlite3.Connection) -> None:
    """Append the `tag_genre` column (the raw TCON text) to pre-existing
    scan_meta / global_meta — after `tag_comment`, so the order matches
    _META_COLS. The v11 detect bump re-reads every file, which fills it."""
    for table in ("scan_meta", "global_meta"):
        _add_missing_column(conn, table, "tag_genre", "TEXT")

def migrate_scan_meta_v3(conn: sqlite3.Connection) -> None:
    """v2 → v3: re-key scan_meta from `file_id` to a content fingerprint + filename stem.

    The old normalized scan_meta was `(file_id, size, <meta>)`. We rebuild it as
    `(ckey, <meta>)` where ckey = "{fingerprint}::{stem}" so the metadata is reused
    by CONTENT (a relocated/renamed-back file no longer re-reads its ID3 tags). Rows
    whose file has no fingerprint yet are dropped — they're re-derived cheaply from the
    ID3 tags on the next scan. The expensive `features` table is never touched.
    """
    cols = [r[1] for r in conn.execute("PRAGMA table_info(scan_meta)").fetchall()]
    if not cols or 'ckey' in cols or 'file_id' not in cols:
        return   # fresh db (no table / already new schema) or an unexpected shape

    meta = ",".join(db.META_COLS)
    rows = conn.execute(
        f"SELECT f.path, fp.fp, {meta} FROM scan_meta m "  # nosec B608: constant names
        f"JOIN files f        ON f.id = m.file_id "
        f"JOIN fingerprints fp ON fp.file_id = m.file_id").fetchall()
    conn.execute("DROP TABLE scan_meta")
    conn.execute(f"CREATE TABLE scan_meta (ckey TEXT PRIMARY KEY, {db.META_COLS_SQL})")
    placeholders = ",".join("?" * (1 + len(db.META_COLS)))
    seen: set = set()
    for row in rows:
        ckey = f"{row[1]}::{Path(row[0]).stem}"
        if ckey in seen:
            continue
        seen.add(ckey)
        conn.execute(
            f"INSERT OR REPLACE INTO scan_meta (ckey, {meta}) VALUES ({placeholders})",
            (ckey, *row[2:]))
    db.log.info("  ♻️  scan_meta re-keyed to content fingerprint (schema v3): "
             "%s rows kept", f"{len(seen):,}")

def migrate_features_gauss(conn: sqlite3.Connection) -> None:
    """Add the mfcc_mean / mfcc_cov columns to an existing `features` table (schema v9).

    The Gaussian timbre model (Mandel-Ellis) needs per-song MFCC mean + covariance.
    Existing rows get NULL columns; `AudioCache.get` then treats them as un-analyzed so
    `analyze_missing` recomputes the richer features in place. Cheap ALTER, no data loss.
    """
    cols = [r[1] for r in conn.execute("PRAGMA table_info(features)").fetchall()]
    if not cols:
        return   # fresh db – CREATE already includes the columns
    if 'mfcc_mean' not in cols:
        conn.execute("ALTER TABLE features ADD COLUMN mfcc_mean BLOB")
    if 'mfcc_cov' not in cols:
        conn.execute("ALTER TABLE features ADD COLUMN mfcc_cov BLOB")

def invalidate_stale_silences(conn: sqlite3.Connection) -> None:
    """Drop silence spans probed at a different threshold.

    Like the dance detection above, `silences` rows carry no version of their
    own — and a span is not merely stale when the threshold moves, it is wrong:
    at −30 dB a fade-out reads as silence, so the track was cut where it was
    still playing. The next play (or the bulk probe) fills them in again."""
    row = conn.execute(
        "SELECT value FROM app_meta WHERE key = 'silence_noise_db'").fetchone()
    current = db.SILENCE_PROBE_KEY
    if row is not None and row[0] == current:
        return
    n = conn.execute("SELECT COUNT(*) FROM silences").fetchone()[0]
    conn.execute("DELETE FROM silences")
    if n:
        db.log.info("  ♻️  Silence probe %s: cleared %s probed tracks "
                 "→ will re-probe on play", current, n)
    conn.execute(
        "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('silence_noise_db', ?)",
        (current,))

def invalidate_stale_metadata(conn: sqlite3.Connection) -> None:
    """Drop the cached scan rows a version bump leaves stale.

    A new `TAG_READ_VERSION` clears scan_meta, scan_raw and global_meta: no
    stored tag value can be trusted, every file is read again. A new
    `DANCE_DETECT_VERSION` keeps the scan_meta rows that have their tag values
    in scan_raw (the scan works them out anew, see ScanCache.outdated_raw) and
    clears the rest, and global_meta, whose entries are put together from the
    scan rows. Audio features/fingerprints are untouched."""
    if _version_changed(conn, 'tag_read_version', db.TAG_READ_VERSION):
        n = conn.execute("SELECT COUNT(*) FROM scan_meta").fetchone()[0]
        for table in ("scan_meta", "scan_raw", "global_meta"):
            conn.execute(f"DELETE FROM {table}")  # nosec B608: constant names
        if n:
            db.log.info("  ♻️  Tag reading changed\n"
                        "version: %s\n"
                        "cleared rows: %s\n"
                        "next scan: reads every file's tags", db.TAG_READ_VERSION, n)
    if _version_changed(conn, 'dance_detect_version', db.DANCE_DETECT_VERSION):
        gone = conn.execute(
            "DELETE FROM scan_meta WHERE ckey NOT IN (SELECT ckey FROM scan_raw)").rowcount
        conn.execute("DELETE FROM global_meta")
        kept = conn.execute("SELECT COUNT(*) FROM scan_meta").fetchone()[0]
        if gone or kept:
            db.log.info("  ♻️  Dance detection changed\n"
                        "version: %s\n"
                        "worked out anew from stored tags: %s\n"
                        "cleared, read again on next scan: %s",
                        db.DANCE_DETECT_VERSION, kept, gone)

def _version_changed(conn: sqlite3.Connection, key: str, current: int) -> bool:
    """Whether app_meta held another value for `key`, which then becomes
    `current`. A missing key is a database from before the key: for the tag
    read version that means no tag values are stored yet, nothing to clear.

    A higher stored value is a newer app's database (the player build on the
    venue laptop is often older): it is left as it is, or each switch between
    the two would clear the cache twice."""
    row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (key,)).fetchone()
    if row is not None and (row[0] == str(current) or _is_newer(row[0], current)):
        return False
    conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES (?, ?)",
                 (key, str(current)))
    return row is not None or key == 'dance_detect_version'

def _is_newer(stored: str, current: int) -> bool:
    return stored.isdigit() and int(stored) > current

def drop_path_derived_meta(conn: sqlite3.Connection) -> None:
    """Drop, once, the scan_meta rows that may hold a dance or social label
    read off the folder.

    Those values are no longer stored (they follow the file's current path,
    BUG_REVIEW B6.2), but rows written before carry them as if a tag had named
    them. A row whose file name gives the same value is safe, as is a row with
    neither value; only the rest are read from their tags again, not the whole
    library. global_meta is keyed by path, so its rows can't be stale this way.
    """
    if conn.execute("SELECT 1 FROM app_meta WHERE key = 'path_meta_dropped'"
                    ).fetchone():
        return
    stale = []
    for ckey, dance, other in conn.execute(
            "SELECT ckey, dance, other_genre FROM scan_meta").fetchall():
        name = Path(ckey.partition("::")[2] + ".mp3")
        if dance and not detect_dance(name.stem):
            stale.append((ckey,))
        elif not dance and other:
            code = others_dance_from_path(name)
            if not code or DANCE_NAMES[code] != other:
                stale.append((ckey,))
    conn.executemany("DELETE FROM scan_meta WHERE ckey = ?", stale)
    if stale:
        db.log.info("  ♻️  Folder dances: cleared %s cached metadata rows "
                 "→ will re-read their ID3 tags on next scan", len(stale))
    conn.execute(
        "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('path_meta_dropped', '1')")

def read_and_drop_legacy(conn: sqlite3.Connection) -> dict | None:
    """If the DB still has the old (key/JSON) tables, read them out and drop them.

    Returns the raw legacy rows for re-insertion into the normalized tables, or None
    when there is nothing to migrate (fresh DB or already normalized).
    """
    if conn.execute("PRAGMA user_version").fetchone()[0] >= db.SCHEMA_VERSION:
        return None

    def cols(table: str) -> list:
        return [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]

    fp_legacy = 'key'  in cols('fingerprints')   # old: (key=path::mtime, fp)
    sm_legacy = 'data' in cols('scan_meta')      # old: (key=path::size, data=JSON)
    gm_legacy = 'data' in cols('global_meta')    # old: (path, mtime, data=JSON)
    if not (fp_legacy or sm_legacy or gm_legacy):
        return None

    legacy: dict = {}
    if fp_legacy:
        legacy['fp'] = conn.execute("SELECT key, fp FROM fingerprints").fetchall()
        conn.execute("DROP TABLE fingerprints")
    if sm_legacy:
        legacy['sm'] = conn.execute("SELECT key, data FROM scan_meta").fetchall()
        conn.execute("DROP TABLE scan_meta")
    if gm_legacy:
        legacy['gm'] = conn.execute("SELECT path, mtime, data FROM global_meta").fetchall()
        conn.execute("DROP TABLE global_meta")
    return legacy

def insert_legacy(conn: sqlite3.Connection, legacy: dict) -> None:
    """Re-insert legacy rows into the normalized tables, registering paths in `files`."""
    ids: dict[str, int] = {}

    def gid(path: str) -> int:
        rid = ids.get(path)
        if rid is None:
            conn.execute("INSERT OR IGNORE INTO files (path) VALUES (?)", (path,))
            rid = conn.execute("SELECT id FROM files WHERE path = ?", (path,)).fetchone()[0]
            ids[path] = rid
        return rid

    n_fp = n_sm = n_gm = 0
    for key, fp in legacy.get('fp', []):
        path, _, mt = key.rpartition('::')
        path = path or key
        conn.execute("INSERT OR REPLACE INTO fingerprints (file_id, mtime, fp) VALUES (?,?,?)",
                     (gid(path), db.key_mtime(mt), fp))
        n_fp += 1
    placeholders = ",".join("?" * (2 + len(db.META_COLS)))   # file_id, mtime, + 10 cols
    # NOTE: legacy scan_meta (sm) is intentionally NOT migrated — the new schema is keyed
    # by content fingerprint (unavailable here without re-hashing every file), and the
    # ID3-derived metadata is cheap to rebuild on the next scan. global_meta still imports.
    for path, mtime, data in legacy.get('gm', []):
        try:
            d = json.loads(data)   # legacy global_meta.data held the flat entry dict
        except Exception:
            db.log.debug("♻️ Legacy global_meta row skipped\n"
                      "file: %s", path, exc_info=True)
            continue
        if not isinstance(d, dict):   # valid JSON, but no entry ("null", "[]")
            db.log.debug("♻️ Legacy global_meta row skipped\n"
                         "file: %s", path)
            continue
        conn.execute(
            f"INSERT OR REPLACE INTO global_meta (file_id, mtime, {','.join(db.META_COLS)}) "
            f"VALUES ({placeholders})",
            (gid(path), mtime or 0, *db.meta_to_row(d)))
        n_gm += 1
    db.log.info("  ♻️  DB normalized to schema v%s: "
             "%s unique paths · %s fingerprints · "
             "%s scan_meta · %s global_meta → %s",
             db.SCHEMA_VERSION, f"{len(ids):,}", f"{n_fp:,}",
             f"{n_sm:,}", f"{n_gm:,}", audio_db_file().name)


# Imported last: planner.music.db imports this module's functions back, and the
# functions above read db's constants only when they run, so either module can
# be imported first.
from planner.music import db  # noqa: E402
