"""AudioCache: the content-addressed store of what planner.music.analysis
measures (MFCC features, loudness, PD highlights, silences, waveforms,
vocal share, chroma, noise floor), keyed by the content fingerprint.

Split off planner.music.db, which keeps the SQLite layer it is built on.

`MusicEntry` lives in dancesport_planner; everything here only duck-types it
(`entry.path` / `entry.features`), so there is no circular import.
"""
import contextlib
import json
import logging
import os
import sqlite3
import threading
import time
import weakref
from array import array
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

from planner.config import CACHE_FILE, audio_db_file
from planner.lyrics import store as lyrics_store
from planner.music import cache_writer, chroma_match
from planner.music.analysis import (
    AUDIO_FEAT_DIM,
    AudioFeatures,
)
from planner.music.audio_cache_analysis import AnalysisRunMixin
from planner.music.chroma_match import Chroma
from planner.music.db import (
    FP_TABLES,
    USER_TABLES,
    db,
    file_id,
    fingerprints,
    json_list,
    key_mtime,
    valid_pd_mark,
)
from planner.music.outline import Outline
from planner.music.paths import is_foreign_network

if TYPE_CHECKING:
    pass

log = logging.getLogger("dancesport.db")


def path_case_key(path) -> str:
    """The path as the in-memory maps know it: on Windows a case variant
    names the same file and must not hash it again (review item 5)."""
    return os.path.normcase(str(path))


def _levels_from(blob: bytes) -> list[float]:
    """The slices of one stored 〰 outline (float32)."""
    levels = array('f')
    levels.frombytes(blob)
    return [round(v, 4) for v in levels]


class Measure(NamedTuple):
    """A per-track measurement kept in an in-memory mirror and one table
    column: the mirror's attribute on AudioCache, the table, the column, and
    how a value is written there when not as it is."""
    mirror: str
    table: str
    column: str
    to_db: Callable[[Any], Any] | None = None


SILENCES = Measure("silences", "silences", "spans", json.dumps)
VOCAL_SHARE = Measure("vocal_share", "vocals", "vocal_share")
NOISE_FLOOR = Measure("noise", "noise", "floor_db")

# A chroma_fps row whose words get_chroma can read: whole 32-bit words, at least one.
USABLE_CHROMA = "length(words) > 0 AND length(words) % 4 = 0"


class ScanMaps(threading.local):
    """What a running library scan lends the cache, kept per thread: the GUI
    and analyzer threads share the cache with a scan that runs for minutes,
    and must key by the file as it is now, not as the walk saw it. Two scans
    at once each keep their own."""

    def __init__(self):
        # str(path) → mtime from a folder listing, used by `_key` instead of a
        # stat while a library scan runs (MusicLibrary.scan sets and clears it).
        self.listed_mtimes: dict[str, int] = {}
        # str(path) → (fp, afp) hashed by the scan's read-ahead pool, taken by
        # `fingerprint` instead of reading the file again (set and cleared
        # like listed_mtimes).
        self.read_ahead: dict[str, tuple[str, str]] = {}


class AudioCache(AnalysisRunMixin):
    """Content-addressed MFCC feature store backed by SQLite.

    SQLite (not JSON) because the global repo holds ~50k files: a JSON store would be
    ~100 MB and every periodic save rewrote the WHOLE file (O(n²) I/O over a build).
    SQLite gives incremental keyed writes — `put` is one INSERT OR REPLACE, `save` is a
    cheap commit — and the float32-packed MFCC blobs cut the on-disk size ~8×.

    Stored in the shared normalized DB: `features` (content fingerprint → vector, deduped)
    and `fingerprints` (file_id + mtime → fingerprint, hashed once). An in-memory mirror
    (`_data`/`_fp`, the latter keyed by 'path::mtime') keeps similarity scoring fast; SQLite
    is the durable, incrementally-written backing store.
    """
    CACHE_VERSION = 9   # v9: + per-song Gaussian (mfcc_mean/cov) & middle-of-track window

    def __init__(self):
        self.data: dict[str, dict] = {}   # content fingerprint → feature dict (deduped)
        # Fingerprints with a features row. `_data` is filled from it on first use
        # (`_features`): the DB holds the whole repository's analysis, and unpacking
        # all of it cost the start a second for titles most sessions never ask for.
        self.feat_fps: set[str] = set()
        self.fp: dict[str, str] = {}   # 'path::mtime' → content fingerprint (hash once)
        self.scan_maps = ScanMaps()
        # The EmbeddingStores open on this cache: `reattach_retagged` hands them
        # the vectors it copied, or their mirrors would miss the new key.
        self.embedding_stores: weakref.WeakSet = weakref.WeakSet()
        # path → its newest 'path::mtime' key: what `recorded_fingerprint` reads
        # without a stat.
        self.path_key: dict[str, str] = {}
        # path_case_key → the spelling its `files` row has: a file met in another
        # spelling must not get a second row.
        self.row_path: dict[str, str] = {}
        self.lufs: dict[str, float] = {}  # content fingerprint → EBU R128 integrated LUFS
        self.tp: dict[str, float] = {}  # content fingerprint → true peak (dBTP), where known
        self.pd_hl: dict[str, list] = {}  # content fingerprint → PD highlight times [h1,h2,h3]
        self.pd_hl_manual: set = set()    # fingerprints whose highlights were learned manually
        self.silences: dict[str, list] = {}  # content fingerprint → silence spans [[start, end], …]
        self.vocal_share: dict[str, float] = {}  # content fingerprint → Demucs vocal-stem share
        self.noise: dict[str, float] = {}  # content fingerprint → noise floor in dBFS
        # Audio (tag-free) fingerprint of the files actually hashed THIS session —
        # the only ones a re-tag can be detected for, see `reattach_retagged`.
        self.afp: dict[str, str] = {}
        # …and the other way round, so a fresh hash asks "was another key of this
        # music hashed this session?" without walking `afp` (another thread writes it).
        self.fps_by_afp: dict[str, set[str]] = {}
        self.dirty = False
        self._load()

    @staticmethod
    def _pack_mfcc(vec) -> bytes:
        """Pack a float sequence (list or ndarray) into a float32 blob."""
        if HAS_NUMPY:
            return np.asarray(vec, dtype=np.float32).tobytes()
        return array('f', vec).tobytes()

    @staticmethod
    def _unpack_mfcc(blob: bytes):
        """Unpack a float32 blob into a numpy array (read-only view, zero-copy).

        numpy arrays instead of Python float lists keep the in-memory mirror
        ~10× smaller (4 bytes/value vs boxed floats) — with ~50k tracks the
        difference is hundreds of MB. Falls back to a list without numpy.
        """
        if len(blob) % 4:       # a cut-off blob: frombuffer/frombytes would raise
            return None
        if HAS_NUMPY:
            return np.frombuffer(blob, dtype=np.float32)
        a = array('f')
        a.frombytes(blob)
        return list(a)

    def _feat_dict(self, row) -> dict | None:
        """One `features` row (without its fp) as the in-memory feature dict, or
        None when its main blob is damaged (the title is then analysed again)."""
        bpm, centroid, rms, blob, mean_blob, cov_blob = row
        mfcc = self._unpack_mfcc(blob)
        if mfcc is None:
            return None
        return {
            'bpm': bpm, 'centroid': centroid, 'rms': rms,
            'mfcc': mfcc,
            'mfcc_mean': self._unpack_mfcc(mean_blob) if mean_blob else None,
            'mfcc_cov': self._unpack_mfcc(cov_blob) if cov_blob else None,
        }

    def _load(self) -> None:
        # A put still queued from the GUI thread belongs in the mirrors read here.
        cache_writer.CACHE_WRITER.flush()
        conn = db()
        self.feat_fps = {r[0] for r in conn.execute("SELECT fp FROM features")}
        for path, mtime, fp in conn.execute(
                "SELECT f.path, fp.mtime, fp.fp FROM fingerprints fp "
                "JOIN files f ON f.id = fp.file_id").fetchall():
            self.fp[f"{path_case_key(path)}::{mtime}"] = fp
            self.row_path[path_case_key(path)] = path
        self.lufs = dict(conn.execute("SELECT fp, lufs FROM loudness").fetchall())
        self.tp = dict(conn.execute(
            "SELECT fp, tp FROM loudness WHERE tp IS NOT NULL").fetchall())
        for fp, times, manual in conn.execute(
                "SELECT fp, times, manual FROM pd_highlights").fetchall():
            hl = json_list(times)
            if hl is None:
                continue
            self.pd_hl[fp] = hl
            if manual:
                self.pd_hl_manual.add(fp)
        for fp, spans in conn.execute("SELECT fp, spans FROM silences").fetchall():
            sp = json_list(spans)
            if sp is not None:
                self.silences[fp] = sp
        self.vocal_share = dict(conn.execute("SELECT fp, vocal_share FROM vocals").fetchall())
        self.noise = dict(conn.execute("SELECT fp, floor_db FROM noise").fetchall())
        if not self.feat_fps and CACHE_FILE.exists():
            self._migrate_json()   # one-time import of the legacy JSON cache
            self.feat_fps.update(self.data)
        newest: dict[str, int] = {}
        for key in self.fp:
            path, _, mt = key.rpartition('::')
            mtime = key_mtime(mt)
            if path and mtime >= newest.get(path, mtime):
                newest[path] = mtime
                self.path_key[path] = key

    def _migrate_json(self) -> None:
        """One-time import of the legacy JSON cache (v5 path::mtime or v6 content-addressed)."""
        try:
            payload = json.loads(CACHE_FILE.read_text(encoding='utf-8'))
        except Exception as exc:
            log.warning("⚠️ Legacy audio cache %s unreadable – skipping migration: %s",
                        CACHE_FILE.name, exc)
            return
        if not isinstance(payload, dict):
            return
        ver = payload.get('version')
        # A section of the wrong type, or a fingerprint that is no string, is
        # left out: an import that fails is met again on every start.
        bad: list[str] = []

        def section(name: str) -> dict:
            value = payload.get(name, {})
            if isinstance(value, dict):
                return value
            bad.append(f"{name}: {type(value).__name__}, not a table")
            return {}

        entries = section('entries')
        kept = dropped = dups = 0
        # 'path::mtime' with the path as written → fingerprint: the files table
        # keeps the real path, only the in-memory key is case-folded.
        imported: dict[str, str] = {}
        if ver == 6:
            self.data = dict(entries)
            fps = section('fingerprints')
            imported = {k: v for k, v in fps.items() if isinstance(v, str)}
            self.fp = {}
            if len(imported) < len(fps):
                bad.append(f"fingerprints: {len(fps) - len(imported)} not a string")
            kept = len(self.data)
        elif ver == 5:
            # Re-key old path::mtime entries by content fingerprint, collapsing dups.
            for key, feat in entries.items():
                path_str = key.rpartition('::')[0] or key
                p = Path(path_str)
                try:
                    fp = fingerprints(p)[0]
                except Exception:
                    dropped += 1
                    continue
                imported[f"{p}::{self._key(p).rpartition('::')[2]}"] = fp
                if fp in self.data:
                    dups += 1
                else:
                    self.data[fp] = feat
                    kept += 1
        else:
            return
        if bad:
            log.warning("⚠️ Legacy audio cache %s partly damaged, left out:\n%s",
                        CACHE_FILE.name, "\n".join(bad))
        # Persist the imported data into SQLite. A damaged vector is left out
        # (analysed again when needed): one bad entry must not stop the import,
        # or every start would meet it again.
        rows = []
        for fp, d in list(self.data.items()):
            try:
                rows.append((fp, d['bpm'], d['centroid'], d['rms'],
                             self._pack_mfcc(d['mfcc'])))
            except (KeyError, TypeError, ValueError):
                del self.data[fp]
                dropped += 1
        conn = db()
        # One transaction: the connection autocommits, so each row below would
        # otherwise be a commit of its own - up to 50k of them.
        conn.execute("BEGIN")
        try:
            conn.executemany(
                "INSERT OR REPLACE INTO features (fp, bpm, centroid, rms, mfcc) VALUES (?,?,?,?,?)",
                rows,
            )
            for key, fp in imported.items():
                path, _, mt = key.rpartition('::')
                conn.execute(
                    "INSERT OR REPLACE INTO fingerprints (file_id, mtime, fp) VALUES (?,?,?)",
                    (file_id(path or key), key_mtime(mt), fp))
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")
        for key, fp in imported.items():
            path, _, mt = key.rpartition('::')
            self.fp[f"{path_case_key(path or key)}::{mt}"] = fp
        with contextlib.suppress(OSError):
            CACHE_FILE.rename(CACHE_FILE.with_suffix('.json.bak'))
        log.info("  ♻️  Audio cache migrated JSON v%s → SQLite v%s: "
                 "%s unique vectors, %s duplicates merged, "
                 "%s missing or damaged entries dropped → %s",
                 ver, self.CACHE_VERSION, kept, dups, dropped, audio_db_file().name)

    @property
    def listed_mtimes(self) -> dict[str, int]:
        return self.scan_maps.listed_mtimes

    @listed_mtimes.setter
    def listed_mtimes(self, mtimes: dict[str, int]) -> None:
        self.scan_maps.listed_mtimes = mtimes

    @property
    def read_ahead(self) -> dict[str, tuple[str, str]]:
        return self.scan_maps.read_ahead

    @read_ahead.setter
    def read_ahead(self, hashed: dict[str, tuple[str, str]]) -> None:
        self.scan_maps.read_ahead = hashed

    def save(self) -> None:
        if self.dirty:
            db().commit()
            self.dirty = False

    def _write(self, sql: str, params: tuple, keep: bool = False) -> None:
        """One write of a measurement or a fingerprint row. The mirrors already
        hold the value, so only the database waits (cache_writer.write)."""
        cache_writer.write(sql, params, keep)

    def _key(self, path: Path, mtime: int | None = None) -> str:
        if mtime is None:
            mtime = self.listed_mtimes.get(str(path))
        if mtime is None and is_foreign_network(path):
            mtime = 0       # someone else's share is never stat-ed (review 7.A)
        if mtime is None:
            try:
                mtime = int(path.stat().st_mtime)
            except OSError:
                mtime = 0
        return f"{path_case_key(path)}::{mtime}"

    def fingerprint(self, path: Path) -> str | None:
        """Content fingerprint for a file, hashed once per (path, mtime) then cached."""
        k = self._key(path)
        read = self.read_ahead.pop(str(path), None)
        fp = self.fp.get(k)
        last = self.path_key.get(path_case_key(path), k)
        if fp is not None and last == k:
            self.path_key[path_case_key(path)] = k
            return fp
        # Hashed anew also when an older date comes back: the user's own rows
        # have moved on to the key in between (`_move_user_rows`).
        before = self.fp.get(last)
        try:
            fp, afp = read or fingerprints(path)
        except OSError:
            return None
        self.fp[k] = fp
        self.path_key[path_case_key(path)] = k
        self._note_afp(fp, afp)
        mt = k.rpartition('::')[2]
        row_path = self.row_path.setdefault(path_case_key(path), str(path))
        # The files row by SQL, not file_id(): that one inserts on the calling
        # thread, and on the GUI thread the INSERT must wait in the writer's queue.
        self._write("INSERT OR IGNORE INTO files (path, first_seen) VALUES (?,?)",
                    (row_path, time.time()))
        self._write(
            "INSERT OR REPLACE INTO fingerprints (file_id, mtime, fp) "
            "SELECT id, ?, ? FROM files WHERE path = ?",
            (key_mtime(mt), fp, row_path))
        self._write("INSERT OR REPLACE INTO audio_fps (fp, afp) VALUES (?,?)", (fp, afp))
        self.dirty = True
        # Freshly hashed: either a new file, or one whose tags were edited since we
        # last saw it. Asked also when the key is analysed already (merged from the
        # other PC): the user's own rows still sit under the last key.
        self._reattach_retagged(fp, before, row_path)
        return fp

    def _note_afp(self, fp: str, afp: str):
        """Record a file's audio fingerprint, hashed this session, both ways."""
        self.afp[fp] = afp
        self.fps_by_afp.setdefault(afp, set()).add(fp)

    def _reattach_retagged(self, fp: str, before: str | None, row_path: str) -> list[str]:
        """Re-key cached analysis onto `fp` after a tag editor rewrote the file.

        mp3tag & co. rewrite the file in place, so its content fingerprint — the key
        to every analysed row — changes while the music itself does not, and a whole
        library can lose its features, loudness and embeddings over an evening of
        tidying tags. The audio fingerprint ignores the tag blocks, so the rows under
        the file's previous key are found and copied onto the new one. `before` is the
        key this file (`row_path`) had last: the user's own rows come from there
        (`_move_user_rows`).

        Only works for a file hashed in THIS session (the audio fingerprint is a
        by-product of that read) and only when the OLD key's audio fingerprint is on
        record — which is what `ensure_audio_fp` is for. Returns the tables copied.
        """
        afp = self.afp.get(fp)
        if not afp:
            return []
        hashed = self.fps_by_afp.get(afp, ())
        if before is not None or len(hashed) - (fp in hashed) > 0:
            # The old key was hashed this session, so its audio_fps and
            # measurement rows may still wait in the GUI writer's queue, and so
            # may a mark set on this file under its last key. Only then: other
            # old keys came from a worker (inline) or an earlier session, and
            # the first play of a new file must not wait here.
            cache_writer.CACHE_WRITER.flush()
        conn = db()
        old = [r[0] for r in conn.execute(
            "SELECT fp FROM audio_fps WHERE afp = ? AND fp <> ? ORDER BY rowid DESC",
            (afp, fp)).fetchall()]
        if not old:
            return []
        copied = self._move_user_rows(fp, before if before in (fp, *old) else None,
                                      old, row_path)
        for table, cols in FP_TABLES.items():
            if table in USER_TABLES:
                continue
            detected = " AND manual = 0" if table == "pd_highlights" else ""
            for prev in old:
                try:
                    cur = conn.execute(
                        f"INSERT OR IGNORE INTO {table} (fp, {cols}) "  # nosec B608: constant names
                        f"SELECT ?, {cols} FROM {table} WHERE fp = ?{detected}", (fp, prev))
                except sqlite3.OperationalError:
                    break     # table not created yet (embeddings before their first use)
                if cur.rowcount:
                    copied.append(table)
                    break
        if not copied:
            return []
        self._refresh_fp_mirrors(fp)
        if "embeddings" in copied:
            for store in list(self.embedding_stores):
                store.reattached(fp)
        if "lyrics" in copied:
            # The copy got a new id, and the word index is keyed by it.
            lyrics_store.reindex(fp)
        self.dirty = True
        log.info("🔗 Tags edited, cached analysis kept\n"
                 "new key: %s\n"
                 "old key: %s\n"
                 "reused: %s", fp, old[0], ", ".join(copied))
        return copied

    def _move_user_rows(self, fp: str, before: str | None, old: list[str],
                        row_path: str) -> list[str]:
        """Bring the user's own rows (tag edits, kid flag, hand-set PD marks) onto `fp`.

        They follow the file: from `before`, the key it had last, and from there
        only. An older key may hold what the user has changed or removed since.
        The row leaves `before` unless another file still has that key. A file
        met for the first time (`before` None) gets a copy of what the
        key last seen with the same audio holds. Returns the tables that had a row.
        """
        conn = db()

        def held(key: str) -> bool:
            """Whether another file has this key now."""
            return conn.execute(
                "SELECT 1 FROM fingerprints g JOIN files f ON f.id = g.file_id "
                "WHERE g.fp = ? AND f.path <> ?", (key, row_path)).fetchone() is not None

        if before == fp or (before is None and held(fp)):
            return []     # only the date is new, or a byte-identical copy of a known file
        moved = []
        for table in (*USER_TABLES, "pd_highlights"):
            cols = FP_TABLES[table]
            by_hand = " AND manual = 1" if table == "pd_highlights" else ""
            # A mark set by hand replaces a detected one, never the other way round.
            clash = ("ON CONFLICT (fp) DO UPDATE SET times = excluded.times, manual = 1 "
                     "WHERE manual = 0" if by_hand else "ON CONFLICT (fp) DO NOTHING")
            for prev in [before] if before else old:
                if conn.execute(
                        f"INSERT INTO {table} (fp, {cols}) "  # nosec B608: constant names
                        f"SELECT ?, {cols} FROM {table} WHERE fp = ?{by_hand} {clash}",
                        (fp, prev)).rowcount > 0:
                    moved.append(table)
                    break
        if before and moved and not held(before):
            for table in moved:
                conn.execute(f"DELETE FROM {table} WHERE fp = ?", (before,))  # nosec B608: constant names
            if "pd_highlights" in moved:
                self.pd_hl.pop(before, None)
                self.pd_hl_manual.discard(before)
        return moved

    def _refresh_fp_mirrors(self, fp: str) -> None:
        """Re-read the in-memory mirrors for one fingerprint after a re-key."""
        conn = db()
        row = conn.execute(
            "SELECT bpm, centroid, rms, mfcc, mfcc_mean, mfcc_cov FROM features "
            "WHERE fp = ?", (fp,)).fetchone()
        if row and (d := self._feat_dict(row)) is not None:
            self.data[fp] = d
            self.feat_fps.add(fp)
        for table, col, mirror in (("loudness", "lufs", self.lufs),
                                   ("loudness", "tp", self.tp),
                                   ("vocals", "vocal_share", self.vocal_share),
                                   ("noise", "floor_db", self.noise)):
            r = conn.execute(f"SELECT {col} FROM {table} WHERE fp = ?", (fp,)).fetchone()  # nosec B608: constant names
            if r is not None and r[0] is not None:
                mirror[fp] = r[0]
        for table, col, lists in (("silences", "spans", self.silences),
                                  ("pd_highlights", "times", self.pd_hl)):
            r = conn.execute(f"SELECT {col} FROM {table} WHERE fp = ?", (fp,)).fetchone()  # nosec B608: constant names
            if r and r[0]:
                try:
                    lists[fp] = json.loads(r[0])
                except (TypeError, ValueError):
                    continue
        r = conn.execute("SELECT manual FROM pd_highlights WHERE fp = ?", (fp,)).fetchone()
        if r and r[0]:
            self.pd_hl_manual.add(fp)

    def ensure_audio_fp(self, path: Path) -> bool:
        """Put the file's tag-free audio fingerprint on record if it isn't already.

        Insurance against a LATER tag edit: what a re-tagged file gets matched
        against is the fingerprint of the audio as it is NOW, and once the editor has
        written, that number can never be recovered. Files hashed before this table
        existed therefore need one pass — two ~64 KB reads each, no decoding.
        Returns True when a fingerprint was written.
        """
        fp = self.fingerprint(path)
        if fp is None or fp in self.afp:
            return False
        if db().execute("SELECT 1 FROM audio_fps WHERE fp = ?", (fp,)).fetchone():
            return False
        try:
            again, afp = fingerprints(path)
        except OSError:
            return False
        if again != fp:
            return False    # written to while we read it; the next hash picks it up
        self._note_afp(fp, afp)
        self._write("INSERT OR REPLACE INTO audio_fps (fp, afp) VALUES (?,?)", (fp, afp))
        self.dirty = True
        return True

    def audio_fingerprint(self, path: Path) -> str | None:
        """The file's tag-free audio fingerprint — the same for two copies of one
        recording even when only one of them had its tags edited.

        Taken from this session's hashes, else from `audio_fps`, else read off the
        file once and put on record (`ensure_audio_fp`). None when unreadable.
        """
        fp = self.fingerprint(path)
        if fp is None:
            return None
        afp = self.afp.get(fp)
        if afp:
            return afp
        row = db().execute("SELECT afp FROM audio_fps WHERE fp = ?", (fp,)).fetchone()
        if row:
            return row[0]
        self.ensure_audio_fp(path)
        return self.afp.get(fp)

    def known_fingerprint(self, path: Path) -> str | None:
        """Fingerprint resolved ONLY from the in-memory mirror — never reads the file.

        Returns None for files not fingerprinted yet (so coverage counts stay cheap:
        no disk I/O when summarising which tracks are indexed for which model).
        """
        return self.fp.get(self._key(path))

    def recorded_fingerprint(self, path) -> str | None:
        """The fingerprint last recorded for this path — never touches the disk,
        not even a stat.

        For lookups that run over whole decks or the whole library on every
        edit, where one stat per track adds up (and a sleeping USB disk makes
        each one a wait). The price: a file edited since it was last
        fingerprinted still answers with its old fingerprint until the next
        `fingerprint()` call sees the new mtime. None = never fingerprinted.
        """
        k = self.path_key.get(path_case_key(path))
        return self.fp.get(k) if k else None

    def audio_fp_keys(self) -> set:
        """The content fingerprints that already have an audio fingerprint on record.

        One query, so a backfill pass can skip in advance every file it would have
        nothing to do for (`ensure_audio_fp` would still have to read each one).
        This session's hashes count too: their rows may still wait in the
        cache writer's queue.
        """
        return ({r[0] for r in db().execute("SELECT fp FROM audio_fps").fetchall()}
                | set(self.afp))

    def coverage_counts(self, paths, audio_fps: set | None = None) -> dict[str, int]:
        """How many of `paths` have an audio fingerprint / loudness / silence /
        PD-highlight result.

        Resolved from the in-memory mirrors through `recorded_fingerprint`, so a
        coverage summary costs no disk I/O even over the whole repository —
        files never fingerprinted simply count as not analyzed, which is what
        they are (`known_fingerprint` stats each file: 10 s over 54k on the GUI
        thread). The one exception is the audio-fingerprint set, which has no
        mirror: pass `audio_fps` from `audio_fp_keys()` when several calls share
        one summary, and one query fetches it otherwise.
        """
        if audio_fps is None:
            audio_fps = self.audio_fp_keys()
        out = {"audiofp": 0, "loudness": 0, "silences": 0, "pd": 0}
        for p in paths:
            fp = self.recorded_fingerprint(p)
            if not fp:
                continue
            if fp in audio_fps:
                out["audiofp"] += 1
            if fp in self.lufs:
                out["loudness"] += 1
            if fp in self.silences:
                out["silences"] += 1
            if fp in self.pd_hl:
                out["pd"] += 1
        return out

    # ── EBU R128 loudness (content-addressed, measured externally via ffmpeg) ──

    def get_lufs(self, path: Path, touch_disk: bool = True) -> float | None:
        """Integrated loudness (LUFS) of a track, or None when not measured yet.
        `touch_disk=False` goes by `recorded_fingerprint` only — no stat, no hash."""
        return self._get_mirrored(self.lufs, path, touch_disk)

    def get_tp(self, path: Path, touch_disk: bool = True) -> float | None:
        """True peak (dBTP) of a track, or None when not measured with it yet."""
        return self._get_mirrored(self.tp, path, touch_disk)

    def put_lufs(self, path: Path, lufs: float, tp: float | None = None) -> None:
        """Store a measurement; one without a true peak drops the old peak."""
        fp = self.fingerprint(path)
        if fp is None:
            return
        self.lufs[fp] = float(lufs)
        if tp is None:
            self.tp.pop(fp, None)
        else:
            self.tp[fp] = float(tp)
        self._write("INSERT OR REPLACE INTO loudness (fp, lufs, tp) VALUES (?,?,?)",
                    (fp, float(lufs), None if tp is None else float(tp)))
        self.dirty = True

    def lufs_count(self) -> int:
        """How many tracks have a measured loudness (gates the equalize option)."""
        return len(self.lufs)

    # ── Paso Doble highlights (content-addressed, detected via librosa) ──

    def get_pd_highlights(self, path: Path) -> list | None:
        """Stored highlight times [h1,h2,h3] of a Paso Doble (h1/h2 may be
        None), or None when the track was never analyzed."""
        fp = self.fingerprint(path)
        if fp is None:
            return None
        return self.pd_hl.get(fp)

    def put_pd_highlights(self, path: Path, times: list, manual: bool = False) -> None:
        """Store highlight times. `manual=True` flags a user-learned highlight;
        auto-detection (`manual=False`) NEVER overwrites a manual one."""
        fp = self.fingerprint(path)
        if fp is None:
            return
        if not manual and fp in self.pd_hl_manual:
            return   # protect a manually learned highlight from auto-detection
        self.pd_hl[fp] = list(times)
        if manual:
            self.pd_hl_manual.add(fp)
        if threading.current_thread() is not threading.main_thread():
            # A clear the GUI queued a moment ago would land after this inline
            # write and delete it on disk. The detection writes in autocommit,
            # so it holds no lock the writer could wait for.
            cache_writer.CACHE_WRITER.flush()
        self._write(
            "INSERT OR REPLACE INTO pd_highlights (fp, times, manual) VALUES (?,?,?)",
            (fp, json.dumps(list(times)), 1 if manual else 0), keep=manual)
        self.dirty = True

    def clear_pd_highlights(self, path: Path) -> None:
        """Forget a track's highlights (manual or auto) so it can be re-learned
        or re-detected."""
        fp = self.fingerprint(path)
        if fp is None:
            return
        self.pd_hl.pop(fp, None)
        self.pd_hl_manual.discard(fp)
        self._write("DELETE FROM pd_highlights WHERE fp = ?", (fp,), keep=True)
        self.dirty = True

    def is_pd_manual(self, path: Path) -> bool:
        """True when this track's highlights were learned manually."""
        fp = self.fingerprint(path)
        return fp is not None and fp in self.pd_hl_manual

    def export_manual_pd(self) -> list[dict]:
        """The Paso Doble highlights set by hand — the one correction no
        detection gets back — for carrying to another PC (`import_manual_pd`).
        One dict per track: content fingerprint, tag-free audio fingerprint (so a
        re-tagged copy still finds its marks), a file name to read, the times."""
        cache_writer.CACHE_WRITER.flush()   # a mark just set may still be queued
        rows = db().execute(
            "SELECT h.fp, h.times, a.afp, "
            "  (SELECT f.path FROM fingerprints p JOIN files f ON f.id = p.file_id "
            "   WHERE p.fp = h.fp LIMIT 1) "
            "FROM pd_highlights h LEFT JOIN audio_fps a ON a.fp = h.fp "
            "WHERE h.manual = 1 ORDER BY h.fp").fetchall()
        out = []
        for fp, times, afp, path in rows:
            try:
                times = json.loads(times)
            except (TypeError, ValueError):
                continue
            out.append({"fp": fp, "afp": afp, "file": Path(path).name if path else "",
                        "times": times})
        return out

    def import_manual_pd(self, marks: list[dict]) -> tuple[int, int]:
        """Store exported manual highlights as manual here, replacing what this
        PC had for those tracks. A mark also lands on every local copy with the
        same audio (a re-tagged file) that has no mark of its own in the list. Returns (marks imported, of them the ones
        whose track this PC already knows)."""
        # Its reads must see the fingerprints still queued, and its inline
        # writes must not be overtaken by an older queued mark.
        cache_writer.CACHE_WRITER.flush()
        conn = db()
        known = {fp for (fp,) in conn.execute("SELECT DISTINCT fp FROM fingerprints")}
        n = hits = 0
        if not isinstance(marks, list):
            return 0, 0
        own = {m.get("fp") for m in marks if isinstance(m, dict)
               and isinstance(m.get("fp"), str)}
        for m in marks:
            # The file comes from another PC: check every entry before it is stored.
            if not isinstance(m, dict):
                continue
            fp, times, afp = m.get("fp"), m.get("times"), m.get("afp")
            if (not valid_pd_mark(fp, times, afp) or not isinstance(fp, str)
                    or not isinstance(times, list)):
                continue
            targets = {fp}
            if afp:
                conn.execute("INSERT OR IGNORE INTO audio_fps (fp, afp) VALUES (?,?)",
                             (fp, afp))
                targets.update(r[0] for r in conn.execute(
                    "SELECT fp FROM audio_fps WHERE afp = ?", (afp,)) if r[0] not in own)
            for t in targets:
                self.pd_hl[t] = list(times)
                self.pd_hl_manual.add(t)
                conn.execute(
                    "INSERT OR REPLACE INTO pd_highlights (fp, times, manual) "
                    "VALUES (?,?,1)", (t, json.dumps(list(times))))
            n += 1
            hits += bool(targets & known)
        self.dirty = True
        return n, hits

    # ── Silence spans (content-addressed, detected via ffmpeg silencedetect) ──

    def _fingerprint_for(self, path: Path, touch_disk: bool) -> str | None:
        """`touch_disk=False` goes by `recorded_fingerprint` only — no stat, no hash."""
        return self.fingerprint(path) if touch_disk else self.recorded_fingerprint(path)

    def _get_mirrored(self, mirror: dict, path: Path, touch_disk: bool):
        """A per-track measurement from its in-memory mirror, or None when the
        track was never measured."""
        fp = self._fingerprint_for(path, touch_disk)
        return None if fp is None else mirror.get(fp)

    def _put_mirrored(self, measure: Measure, path: Path, value) -> None:
        """Store a per-track measurement in its mirror and its table."""
        fp = self.fingerprint(path)
        if fp is None:
            return
        getattr(self, measure.mirror)[fp] = value
        stored = value if measure.to_db is None else measure.to_db(value)
        self._write(f"INSERT OR REPLACE INTO {measure.table} (fp, {measure.column}) "
                    "VALUES (?,?)", (fp, stored))
        self.dirty = True

    def get_silences(self, path: Path, touch_disk: bool = True) -> list | None:
        """Stored silence spans [[start, end], …] of a track (may be empty —
        no silence found), or None when the track was never probed.
        `touch_disk=False` goes by `recorded_fingerprint` only — no stat, no hash."""
        return self._get_mirrored(self.silences, path, touch_disk)

    def put_silences(self, path: Path, spans: list) -> None:
        self._put_mirrored(SILENCES, path, [list(s) for s in spans])

    # ── Waveform outline (content-addressed, decoded by the player card) ──

    def get_waveform(self, path: Path) -> Outline | None:
        """The stored 〰 outline of a track, or None when never decoded (or
        stored before the average level was kept too). Read from the DB on
        demand — one title at a time, so no in-memory mirror."""
        fp = self.fingerprint(path)
        if fp is None:
            return None
        row = db().execute("SELECT average, peaks FROM waveforms WHERE fp = ?",
                           (fp,)).fetchone()
        if not row or not all(row):
            return None
        return Outline(*(_levels_from(blob) for blob in row))

    def put_waveform(self, path: Path, outline: Outline) -> None:
        fp = self.fingerprint(path)
        if fp is None:
            return
        db().execute("INSERT OR REPLACE INTO waveforms (fp, average, peaks) VALUES (?,?,?)",
                      (fp, *(array('f', levels).tobytes() for levels in outline)))
        self.dirty = True

    # ── Vocal-stem share (content-addressed, measured via optional Demucs) ──

    def get_vocal_share(self, path: Path, touch_disk: bool = True) -> float | None:
        """Measured vocal-stem energy share (0..1) of a track, or None when
        Demucs never analyzed it.
        `touch_disk=False` goes by `recorded_fingerprint` only — no stat, no hash."""
        return self._get_mirrored(self.vocal_share, path, touch_disk)

    def put_vocal_share(self, path: Path, share: float) -> None:
        self._put_mirrored(VOCAL_SHARE, path, float(share))

    def vocal_share_count(self) -> int:
        """How many tracks have a Demucs-measured vocal share."""
        return len(self.vocal_share)

    # ── Noise floor (content-addressed, measured via ffmpeg astats) ──────────

    # ── Chromaprint (content-addressed, ~4 KB each, so no in-memory mirror) ───

    def get_chroma(self, path: Path, touch_disk: bool = True) -> Chroma | None:
        """The stored Chromaprint of a track, or None when never fingerprinted.
        `touch_disk=False` goes by `recorded_fingerprint` only — no stat, no hash."""
        fp = self._fingerprint_for(path, touch_disk)
        if fp is None:
            return None
        row = db().execute(
            "SELECT words, duration FROM chroma_fps WHERE fp = ?", (fp,)).fetchone()
        if row is None or not row[0] or len(row[0]) % 4:   # empty or cut off
            return None
        return Chroma(float(row[1] or 0.0), chroma_match.unpack(row[0]))

    def put_chroma(self, path: Path, words, duration: float) -> None:
        fp = self.fingerprint(path)
        if fp is None:
            return
        # The drop check puts these from the GUI thread and flushes the writer
        # before it compares (gui.table.table_dupes._fingerprint_all).
        self._write(
            "INSERT OR REPLACE INTO chroma_fps (fp, words, duration) VALUES (?,?,?)",
            (fp, chroma_match.pack(words), float(duration)))
        self.dirty = True

    def chroma_keys(self) -> set:
        """The content fingerprints that already have a usable Chromaprint on
        record: an empty or cut-off blob, which get_chroma refuses, is none."""
        cache_writer.CACHE_WRITER.flush()   # no mirror: a put may still be queued
        return {r[0] for r in db().execute(
            f"SELECT fp FROM chroma_fps WHERE {USABLE_CHROMA}").fetchall()}

    def chroma_count(self) -> int:
        """How many Chromaprints are on record: `len(chroma_keys())` without
        reading every key, for callers that only ask whether the index grew."""
        cache_writer.CACHE_WRITER.flush()
        return int(db().execute(
            f"SELECT COUNT(*) FROM chroma_fps WHERE {USABLE_CHROMA}").fetchone()[0])

    def all_chromas(self) -> dict:
        """{content fp: words} of every stored Chromaprint."""
        cache_writer.CACHE_WRITER.flush()
        return {fp: chroma_match.unpack(blob) for fp, blob in
                db().execute("SELECT fp, words FROM chroma_fps").fetchall()
                if blob and not len(blob) % 4}

    def get_noise_floor(self, path: Path, touch_disk: bool = True) -> float | None:
        """Stored noise floor of a track in dBFS (−inf when it reaches true
        digital silence), or None when it was never probed.
        `touch_disk=False` goes by `recorded_fingerprint` only — no stat, no hash."""
        return self._get_mirrored(self.noise, path, touch_disk)

    def put_noise_floor(self, path: Path, floor_db: float) -> None:
        self._put_mirrored(NOISE_FLOOR, path, float(floor_db))

    def _features(self, fp: str) -> dict | None:
        """The feature dict of `fp`, unpacked from the DB the first time it is asked for."""
        d = self.data.get(fp)
        if d is None and fp in self.feat_fps:
            row = db().execute(
                "SELECT bpm, centroid, rms, mfcc, mfcc_mean, mfcc_cov FROM features "
                "WHERE fp = ?", (fp,)).fetchone()
            if row and (d := self._feat_dict(row)) is not None:
                self.data[fp] = d
        return d

    def load_all_features(self) -> None:
        """Unpack every features row not in memory yet, in one pass over the table.

        For the whole repository, which asks for nearly every row: one SELECT
        per title was 1.2 s of its 54 000-title load, the one pass ~0.5 s."""
        for fp, *row in db().execute(
                "SELECT fp, bpm, centroid, rms, mfcc, mfcc_mean, mfcc_cov FROM features"):
            if fp not in self.data and (d := self._feat_dict(row)) is not None:
                self.data[fp] = d

    def get(self, path: Path, hash_if_missing: bool = True,
            mtime: int | None = None) -> AudioFeatures | None:
        """Return cached features for a file via its content fingerprint.

        hash_if_missing=False resolves only from already-known fingerprints (no file
        read) — used when attaching features to the huge global repo, so a warm load
        stays instant instead of re-hashing 25k files. `mtime`, when the caller
        already has it from a folder listing, saves the stat behind the key.
        """
        fp = (self.fingerprint(path) if hash_if_missing
              else self.fp.get(self._key(path, mtime)))
        if fp is None:
            return None
        d = self._features(fp)
        if not d:
            return None
        # Length guard: a shorter vector predates the current feature schema (e.g. the
        # old 60-dim MFCC-only one). Treat it as missing so analyze_missing recomputes
        # the richer 84-dim vector and put() overwrites the stale row in place.
        if len(d.get('mfcc', ())) != AUDIO_FEAT_DIM:
            return None
        # Schema v9: rows lacking the Gaussian model (mfcc_mean/cov) predate the
        # middle-of-track + Mandel-Ellis change → recompute so both methods have data.
        # (`is None`, not truthiness — ndarray truthiness raises for size > 1.)
        if d.get('mfcc_mean') is None or d.get('mfcc_cov') is None:
            return None
        return AudioFeatures(**d)

    def put(self, path: Path, feat: AudioFeatures) -> None:
        fp = self.fingerprint(path)
        if fp is None:
            return
        self.feat_fps.add(fp)
        self.data[fp] = {
            'bpm': feat.bpm, 'mfcc': feat.mfcc,
            'centroid': feat.centroid, 'rms': feat.rms,
            'mfcc_mean': feat.mfcc_mean, 'mfcc_cov': feat.mfcc_cov,
        }
        mean_blob = self._pack_mfcc(feat.mfcc_mean) if feat.mfcc_mean is not None else None
        cov_blob = self._pack_mfcc(feat.mfcc_cov) if feat.mfcc_cov is not None else None
        db().execute(
            "INSERT OR REPLACE INTO features "
            "(fp, bpm, centroid, rms, mfcc, mfcc_mean, mfcc_cov) VALUES (?,?,?,?,?,?,?)",
            (fp, feat.bpm, feat.centroid, feat.rms,
             self._pack_mfcc(feat.mfcc), mean_blob, cov_blob))
        self.dirty = True
