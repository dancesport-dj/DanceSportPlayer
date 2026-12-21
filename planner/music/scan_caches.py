#!/usr/bin/env python3
"""The library's side caches on the shared database, next to AudioCache:
ScanCache (per-file tag metadata, content-addressed), GlobalScanCache (the
whole repo's assembled entries for the opt-in global search),
PlaylistIndexCache (the learned playlist index) and the cheap coverage
counts of the global index."""

import contextlib
import hashlib
import json
import logging
import os
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from planner.config import GLOBAL_SCAN_CACHE_FILE, SCAN_CACHE_FILE, audio_db_file
from planner.music import cache_writer, raw_tags
from planner.music.audio_cache import path_case_key
from planner.music.db import (
    DANCE_DETECT_VERSION,
    META_COLS,
    db,
    file_id,
    meta_to_row,
    row_to_meta,
)
from planner.music.path_text import path_stem

if TYPE_CHECKING:
    from planner.models import MusicEntry
    from planner.music.audio_cache import AudioCache
    from planner.music.raw_tags import RawTags

log = logging.getLogger("dancesport.db")


# ── Scan Metadata Cache ────────────────────────────────────────────────────────
class ScanCache:
    """Caches per-file metadata (dance type, BPM, ID3 tags), CONTENT-addressed.

    Avoids re-reading ID3 tags for files already seen on every startup. The cache key
    is `ckey = "{content fingerprint}::{filename stem}"`: the detected dance/title/bpm/
    year are a pure function of the file's bytes plus its filename, so the same audio at
    a NEW path (relocated, or a renamed-back copy) reuses the cached metadata instead of
    re-reading tags — and each (content, name) is stored once, not once per path.

    The content fingerprint is resolved through the shared `AudioCache` (its `fingerprints`
    mirror already maps path::mtime → fp, so a warm file needs no disk read; only a
    genuinely new/relocated file is hashed, and that hash is shared with the audio
    analysis so the file is read at most once). Backed by the `scan_meta` table.
    """
    VERSION = 3  # added ID3 tag_title/tag_artist; v3 DB schema = content-addressed scan_meta

    def __init__(self, cache: AudioCache):
        self.cache = cache          # resolves content fingerprints (shared, deduped)
        self.data: dict[str, dict] = {}   # ckey → metadata dict
        # ckey → (the tag values as stored, the detection version the row
        # was worked out with); rows written before they were kept have none.
        self.raw: dict[str, tuple[str, int]] = {}
        self.dirty = False
        self._load()

    def _load(self) -> None:
        # A put still queued from the GUI thread belongs in the rows read here.
        cache_writer.CACHE_WRITER.flush()
        conn = db()
        cols = ",".join(META_COLS)
        for row in conn.execute(f"SELECT ckey, {cols} FROM scan_meta").fetchall():  # nosec B608: constant names
            self.data[row[0]] = row_to_meta(row[1:])
        for ckey, raw, detect in conn.execute("SELECT ckey, raw, detect FROM scan_raw"):
            self.raw[ckey] = (raw, detect)
        if not self.data and SCAN_CACHE_FILE.exists():
            self._migrate_json()

    def _migrate_json(self) -> None:
        """One-time import of the legacy scan_cache.json into content-addressed scan_meta.

        Only files still present on disk can be imported (a fingerprint is needed to key
        them); anything missing is simply re-derived from ID3 on the next scan.
        """
        try:
            payload = json.loads(SCAN_CACHE_FILE.read_text(encoding='utf-8'))
        except Exception as exc:
            log.warning("⚠️ Legacy scan cache %s unreadable – skipping migration: %s",
                        SCAN_CACHE_FILE.name, exc)
            return
        if not isinstance(payload, dict) or payload.get('version') != self.VERSION:
            return
        entries = payload.get('entries', {})
        if not isinstance(entries, dict):
            return
        conn = db()
        placeholders = ",".join("?" * (1 + len(META_COLS)))
        imported = 0
        for key, data in entries.items():
            # One damaged entry costs a rescan, not the start.
            if not isinstance(data, dict):
                continue
            # The legacy key is path::size. The data describes the bytes the file
            # had then; a file that changed since is read afresh by the next scan.
            path, _, size = key.rpartition('::')
            p = Path(path)
            try:
                if int(size) != p.stat().st_size:
                    continue
            except (ValueError, OSError):
                continue
            fp = self.cache.fingerprint(p)   # needs the file on disk
            if fp is None:
                continue
            ckey = f"{fp}::{p.stem}"
            self.data[ckey] = data
            conn.execute(
                f"INSERT OR REPLACE INTO scan_meta (ckey, {','.join(META_COLS)}) "
                f"VALUES ({placeholders})",
                (ckey, *meta_to_row(data)))
            imported += 1
        conn.commit()
        with contextlib.suppress(OSError):
            SCAN_CACHE_FILE.rename(SCAN_CACHE_FILE.with_suffix('.json.bak'))
        log.info("  ♻️  Scan cache migrated JSON → content-addressed scan_meta: "
                 "%s/%s files → %s", imported, len(entries), audio_db_file().name)

    def save(self) -> None:
        if self.dirty:
            db().commit()
            self.dirty = False

    def _ckey(self, path: Path) -> str | None:
        """Content-addressed cache key for a file, or None if it can't be hashed."""
        fp = self.cache.fingerprint(path)
        if fp is None:
            return None
        return f"{fp}::{path.stem}"

    def get(self, path: Path) -> dict | None:
        ckey = self._ckey(path)
        return self.data.get(ckey) if ckey else None

    def has_row(self, fp: str, path: Path) -> bool:
        """Whether a row exists for this content under this file name. Reads no
        file and no database (the scan's read-ahead pool asks it)."""
        return f"{fp}::{path.stem}" in self.data

    def put(self, path: Path, data: dict, raw: RawTags | None = None) -> None:
        """Store the row; with `raw`, the tag values it was worked out from
        under the current detection too. A heal passes none: its row keeps
        the values it had."""
        ckey = self._ckey(path)
        if ckey is None:
            return
        self.data[ckey] = data
        placeholders = ",".join("?" * (1 + len(META_COLS)))
        # The 🏷 re-read puts on the GUI thread: it must not wait out a scan's lock.
        cache_writer.write(
            f"INSERT OR REPLACE INTO scan_meta (ckey, {','.join(META_COLS)}) "
            f"VALUES ({placeholders})",
            (ckey, *meta_to_row(data)))
        if raw is not None:
            self.raw[ckey] = (raw_tags.to_json(raw), DANCE_DETECT_VERSION)
            cache_writer.write(
                "INSERT OR REPLACE INTO scan_raw (ckey, raw, detect) VALUES (?, ?, ?)",
                (ckey, *self.raw[ckey]))
        self.dirty = True

    def is_outdated(self, path: Path) -> bool:
        """Whether the row was worked out by an older dance detection."""
        ckey = self._ckey(path)
        stored = self.raw.get(ckey) if ckey else None
        return stored is not None and stored[1] != DANCE_DETECT_VERSION

    def stored_raw(self, path: Path) -> RawTags | None:
        """The tag values the row was worked out from, None when there are
        none or they lack a field RawTags has now."""
        ckey = self._ckey(path)
        stored = self.raw.get(ckey) if ckey else None
        return raw_tags.from_json(stored[0]) if stored else None

    def forget_custom(self) -> None:
        """The Custom field was mapped anew — custom_field.set_source cleared
        the column in the table: drop the values read for the old mapping from
        the rows held here too, so the next look reads the new frame."""
        # A copy: a library scan thread may put() rows while this walks.
        for meta in list(self.data.values()):
            meta['custom'] = None

    def forget(self, path: Path) -> bool:
        """Drop the cached metadata for `path` so the next read goes to the ID3
        tags again. True when there was a row to drop.

        The key is content-addressed, so a tag editor's rewrite normally misses
        the cache all by itself — this is for the file that was edited WHILE the
        app runs (the 🏷 context-menu re-read), and for the tool that rewrites
        tags without changing the bytes we fingerprint."""
        ckey = self._ckey(path)
        if ckey is None:
            return False
        had = self.data.pop(ckey, None) is not None
        self.raw.pop(ckey, None)
        cache_writer.write("DELETE FROM scan_meta WHERE ckey = ?", (ckey,))
        cache_writer.write("DELETE FROM scan_raw WHERE ckey = ?", (ckey,))
        self.dirty = True
        return had


# Metadata keys persisted per entry (everything _make_entry derives except path).
# cluster is recomputed from the parent dir in scan(); features come from AudioCache.
ENTRY_META_KEYS = (
    "title", "dance", "bpm", "year", "other_genre", "classes_ok",
    "is_instrumental", "is_xmas", "tag_title", "tag_artist", "duration",
    "tag_album", "comment_tags", "rating", "custom", "tag_bpm", "tag_comment",
    "tag_genre",
)


def entry_meta(entry: MusicEntry) -> dict:
    """Serializable metadata dict for an entry (used by GlobalScanCache)."""
    return {k: getattr(entry, k) for k in ENTRY_META_KEYS}


# ── Global Repo Scan Cache ─────────────────────────────────────────────────────
class GlobalScanCache:
    """Persists the assembled metadata for the whole music repo (~25k files).

    Unlike ScanCache (per-file ID3 metadata keyed by size), this caches the full
    entry list for the opt-in global search so a fresh session reloads instantly.
    Each file is invalidated individually by its last-modified time (mtime): if a
    file changed on disk its entry is re-read, otherwise the cached value is reused.
    Backed by the normalized `global_meta` table (file_id + mtime + one column per
    metadata field). Read-only w.r.t. the music files — only the DB is ever written.
    """
    VERSION = 1

    def __init__(self):
        self.data: dict[str, dict] = {}  # str(path) → {"mtime": int, "entry": {...}}
        # path_case_key → the spelling the row was stored under: a file renamed
        # only in its case is the same file on Windows and keeps its row.
        self.row_path: dict[str, str] = {}
        self.dirty = False
        self._load()

    def _load(self) -> None:
        conn = db()
        cols = ",".join(META_COLS)
        for row in conn.execute(
                f"SELECT f.path, m.mtime, {cols} FROM global_meta m "  # nosec B608: constant names
                f"JOIN files f ON f.id = m.file_id").fetchall():
            path, mtime = row[0], row[1]
            self.data[path] = {'mtime': mtime, 'entry': row_to_meta(row[2:])}
            self.row_path[path_case_key(path)] = path
        if not self.data and GLOBAL_SCAN_CACHE_FILE.exists():
            self._migrate_json()

    def _migrate_json(self) -> None:
        """One-time import of the legacy global_scan_cache.json into the normalized DB."""
        try:
            payload = json.loads(GLOBAL_SCAN_CACHE_FILE.read_text(encoding='utf-8'))
        except Exception as exc:
            log.warning("⚠️ Legacy global scan cache %s unreadable – skipping migration: %s",
                        GLOBAL_SCAN_CACHE_FILE.name, exc)
            return
        if not isinstance(payload, dict) or payload.get('version') != self.VERSION:
            return
        entries = payload.get('entries', {})
        if not isinstance(entries, dict):
            return
        conn = db()
        placeholders = ",".join("?" * (2 + len(META_COLS)))
        for p, rec in entries.items():
            if not isinstance(rec, dict) or not isinstance(rec.get('entry', {}), dict):
                continue   # a damaged record costs a rescan, not the start
            entry = rec.get('entry', {})
            self.data[p] = {'mtime': rec.get('mtime', 0), 'entry': entry}
            self.row_path[path_case_key(p)] = p
            conn.execute(
                f"INSERT OR REPLACE INTO global_meta (file_id, mtime, {','.join(META_COLS)}) "
                f"VALUES ({placeholders})",
                (file_id(p), rec.get('mtime', 0), *meta_to_row(entry)))
        conn.commit()
        with contextlib.suppress(OSError):
            GLOBAL_SCAN_CACHE_FILE.rename(GLOBAL_SCAN_CACHE_FILE.with_suffix('.json.bak'))
        log.info("  ♻️  Global scan cache migrated JSON → SQLite global_meta: "
                 "%s files → %s", len(entries), audio_db_file().name)

    def save(self) -> None:
        if self.dirty:
            db().commit()
            self.dirty = False

    @staticmethod
    def _mtime(path: Path) -> int:
        try:
            return int(path.stat().st_mtime)
        except OSError:
            return 0

    def mtime_now(self, path: Path) -> int:
        """The mtime to pass to put() for tags about to be read."""
        return self._mtime(path)

    def _key(self, path: Path) -> str:
        """The spelling the file's row is kept under, its own when it has none."""
        return self.row_path.get(path_case_key(path), str(path))

    def get(self, path: Path) -> dict | None:
        """Return the cached entry-meta dict only if the file is unchanged (mtime match)."""
        rec = self.data.get(self._key(path))
        mtime = self._mtime(path)   # 0: stat failed, so nothing proves it unchanged
        if rec is not None and mtime and rec.get('mtime') == mtime:
            return rec.get('entry')
        return None

    def recorded_mtime(self, path: Path) -> int | None:
        """The mtime stored with the row, no stat. Right after a `get` hit it
        is the file's mtime from before any heal reads its tags."""
        rec = self.data.get(self._key(path))
        return rec.get('mtime') if rec is not None else None

    def put(self, path: Path, entry_data: dict, mtime: int | None = None) -> None:
        """`mtime`: the file's mtime read before its tags were (mtime_now), so
        a save during the read leaves the row older than the file and the
        next scan reads it again. Left out, it is read now: right only for
        data that does not come from the file."""
        if mtime is None:
            mtime = self._mtime(path)
        key = self.row_path.setdefault(path_case_key(path), str(path))
        self.data[key] = {'mtime': mtime, 'entry': entry_data}
        placeholders = ",".join("?" * (2 + len(META_COLS)))
        db().execute(
            f"INSERT OR REPLACE INTO global_meta (file_id, mtime, {','.join(META_COLS)}) "
            f"VALUES ({placeholders})",
            (file_id(key), mtime, *meta_to_row(entry_data)))
        self.dirty = True

    def all_entries(self) -> list[tuple[str, dict]]:
        """(path, entry-meta) for every cached file, WITHOUT a freshness/mtime check.

        Lets the GUI rebuild the whole-repo library instantly from the warm cache —
        no filesystem re-walk, no indexing window — when nothing needs re-reading.
        """
        return [(p, rec.get('entry', {})) for p, rec in self.data.items()]

    def prune(self, seen_paths: set) -> None:
        """Drop cache records for files no longer present in the repo."""
        seen = {path_case_key(p) for p in seen_paths}
        stale = [k for k in self.data if path_case_key(k) not in seen]
        if not stale:
            return
        for k in stale:
            del self.data[k]
            self.row_path.pop(path_case_key(k), None)
        self.dirty = True
        # One commit for them all: the connection autocommits, so a repository
        # that lost a thousand files paid a thousand commits. And one lookup of
        # their file ids, not a SELECT per file.
        conn = db()
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute("DELETE FROM global_meta WHERE file_id IN "
                         "(SELECT id FROM files WHERE path IN (SELECT value FROM json_each(?)))",
                         (json.dumps(stale),))
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")


def _volume_present(root: str) -> bool:
    """False when `root` lies on a drive or mount that is not there right now
    (an unplugged USB stick), so its folder being missing says nothing about
    the playlists. True when the volume is up and only the folder is gone."""
    path = Path(root)
    if os.name == "nt":
        return Path(path.anchor).exists()
    parts = path.parts
    if len(parts) > 2 and parts[1] in ("Volumes", "media", "mnt"):
        return Path(*parts[:3]).exists()
    if len(parts) > 3 and parts[1:3] == ("run", "media"):
        return Path(*parts[:4]).exists()
    return True


class PlaylistIndexCache:
    """Persists what `MusicLibrary.learn_playlists` derives from PLAYLIST_DIR.

    Learning popularity means reading every .m3u under the playlist dir — ~2100
    files / 141k lines here — and turning each line into its match keys. Almost
    none of that changes between two starts: a tournament export is written once
    and then sits there for years. So each playlist is cached by its mtime+size
    and only re-read when it actually changed, exactly like `GlobalScanCache`
    does for music files.

    Cached per playlist: the start class parsed from its name, the set of
    match keys its lines derive, and the subsets of those keys that were danced
    in the playlist's FINAL (`fkeys`) and SEMIFINAL (`skeys`) round — both empty
    when the list does not say. Those keys depend on the library's calculated
    dances (`_line_keys` → `_stem_dance`), which is NOT part of any playlist's
    mtime — hence the dance digest: when a file a playlist names gets another
    dance (or turns up in the library), the whole root's rows are dropped and
    everything is derived again. The digest covers only the stems the cached
    rows hold, so a file no playlist names keeps the cache (review P12).

    Rows are namespaced by `root` (the playlist dir they came from), so pointing
    the setting at another folder — or a test at a temp dir — cannot make one
    tree's index answer for another's.
    """
    VERSION = 7       # v3: fkeys / skeys — the keys of its final and semifinal
    #                   v4: a 'S50 DJ Eiffel. <title>' line keeps its title key
    #                   v5: a quoted or file: URL line keys the file it names
    #                   v6: the dance digest covers only the stems the rows hold
    #                   v7: title keys strip SW, WA and WV like the other codes
    #                   A bump also retires every MatchKeyCache row: both
    #                   sides derive their keys with the same title code.

    def __init__(self, root: Path, stem_dance: Mapping[str, str | None]):
        self.root = str(root)
        self.stem_dance = stem_dance
        self.rows: dict[str, tuple[str, str | None, str, str, str]] = {}
        #                        pl_id → (sig, cls, mkeys, fkeys, skeys)
        self.writes: list[tuple] = []
        self.deletes: list[tuple] = []
        self.stored_digest: str | None = None
        self._load()

    @property
    def _digest_key(self) -> str:
        return f"playlist_index_dance:{self.root}"

    def _dance_digest(self) -> str:
        """The code version and the dance each key of the rows has in the
        library now ("" where none): a stem key names a file, and `_line_keys`
        qualified the line by that file's dance. A title key that happens to
        equal some file's stem only makes the digest stricter."""
        keys = {k for rec in self.rows.values() for k in rec[2].split("\n") if k}
        h = hashlib.blake2b(digest_size=16)
        for key in sorted(keys):
            h.update(f"{key}\x1f{self.stem_dance.get(key) or ''}\n".encode("utf-8", "ignore"))
        return f"{self.VERSION}:{h.hexdigest()}"

    def _load(self) -> None:
        conn = db()
        have = conn.execute("SELECT value FROM app_meta WHERE key = ?",
                            (self._digest_key,)).fetchone()
        for pl_id, sig, cls, mkeys, fkeys, skeys in conn.execute(
                "SELECT pl_id, sig, cls, mkeys, fkeys, skeys FROM playlist_index "
                "WHERE root = ?", (self.root,)).fetchall():
            self.rows[pl_id] = (sig, cls, mkeys, fkeys or "", skeys or "")
        if have is None or have[0] != self._dance_digest():
            # A file the playlists name got another dance (or this code
            # changed) — a cached key could be qualified by the wrong dance,
            # so none of them may be trusted.
            self.rows.clear()
            conn.execute("DELETE FROM playlist_index WHERE root = ?", (self.root,))
            log.info("  📜 Playlist index cache rebuilding — the library's dance map changed")
        else:
            self.stored_digest = have[0]
        self._drop_vanished_roots()

    def _drop_vanished_roots(self) -> None:
        """Forget trees that are no longer on disk — a renamed playlist folder, or
        the temp dirs the tests point PLAYLIST_DIR at. Only ever called with the
        current root present, so a merely unplugged drive keeps its index."""
        conn = db()
        for (root,) in conn.execute(
                "SELECT DISTINCT root FROM playlist_index WHERE root <> ?",
                (self.root,)).fetchall():
            if not Path(root).exists() and _volume_present(root):
                conn.execute("DELETE FROM playlist_index WHERE root = ?", (root,))
                conn.execute("DELETE FROM app_meta WHERE key = ?",
                             (f"playlist_index_dance:{root}",))

    def get(self, pl_id: str, sig: str
            ) -> tuple[str | None, list[str], list[str], list[str]] | None:
        """(class, match keys, final-round keys, semifinal keys) for an unchanged
        playlist, else None."""
        rec = self.rows.get(pl_id)
        if rec is None or rec[0] != sig:
            return None
        return (rec[1],
                rec[2].split("\n") if rec[2] else [],
                rec[3].split("\n") if rec[3] else [],
                rec[4].split("\n") if rec[4] else [])

    def put(self, pl_id: str, sig: str, cls: str | None, keys: list[str],
            final_keys: list[str], semi_keys: list[str]) -> None:
        mkeys = "\n".join(keys)
        fkeys = "\n".join(final_keys)
        skeys = "\n".join(semi_keys)
        self.rows[pl_id] = (sig, cls, mkeys, fkeys, skeys)
        self.writes.append((self.root, pl_id, sig, cls, mkeys, fkeys, skeys))

    def prune(self, seen: set[str]) -> None:
        """Drop playlists that are gone from the tree."""
        for p in [p for p in self.rows if p not in seen]:
            del self.rows[p]
            self.deletes.append((self.root, p))

    def save(self) -> None:
        """Flush in ONE transaction — the connection is in autocommit mode, and a
        first run writes 2000+ rows. The dance digest goes with them: it covers
        the rows as they are now."""
        digest = self._dance_digest()
        if not self.writes and not self.deletes and digest == self.stored_digest:
            return
        conn = db()
        conn.execute("BEGIN")
        try:
            conn.executemany(
                "INSERT OR REPLACE INTO playlist_index "
                "(root, pl_id, sig, cls, mkeys, fkeys, skeys) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)", self.writes)
            conn.executemany(
                "DELETE FROM playlist_index WHERE root = ? AND pl_id = ?", self.deletes)
            conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES (?, ?)",
                         (self._digest_key, digest))
            conn.execute("COMMIT")
            self.stored_digest = digest
        except Exception:
            conn.execute("ROLLBACK")
            raise
        self.writes.clear()
        self.deletes.clear()


class MatchKeyCache:
    """Persists the match keys the whole repository's titles derive.

    Matching ~54k titles against the playlist index spent ~5 s of every start
    deriving each title's keys by regex (`_match_keys`), all of it holding the
    GIL while the window drew. The keys depend only on the title itself, never
    on the playlists, so a row is looked up by everything they are derived
    from: the key version, the file stem, the dance, the tag title and artist.
    A title added, renamed, retagged or given another dance finds no row and
    is derived anew; the popularity is still counted from the live index.
    """

    def __init__(self):
        self.rows: dict[str, str] = dict(
            db().execute("SELECT inputs, mkeys FROM match_keys").fetchall())
        self.used: set[str] = set()
        self.writes: list[tuple[str, str]] = []
        self.deletes: list[str] = []

    @staticmethod
    def _inputs_of(entry: MusicEntry) -> str:
        """Everything `_match_keys` reads from an entry, and the key version."""
        return "\x1f".join((str(PlaylistIndexCache.VERSION), path_stem(entry.path),
                            entry.dance or "", entry.tag_title or "", entry.tag_artist or ""))

    def keys_for(self, entry: MusicEntry,
                 derive: Callable[[MusicEntry], set[str]]) -> set[str]:
        inputs = self._inputs_of(entry)
        self.used.add(inputs)
        stored = self.rows.get(inputs)
        if stored is not None:
            return set(stored.split("\n"))
        keys = derive(entry)
        joined = "\n".join(sorted(keys))
        self.rows[inputs] = joined
        self.writes.append((inputs, joined))
        return keys

    def prune_unused(self) -> None:
        """Forget the rows no title asked for: renamed, retagged or deleted
        files, and an older key version. Only after a pass over the whole
        repository, which asks for every title it has."""
        self.deletes = [inputs for inputs in self.rows if inputs not in self.used]
        for inputs in self.deletes:
            del self.rows[inputs]

    def save(self) -> None:
        """Flush in ONE transaction: a first start writes every title."""
        if not self.writes and not self.deletes:
            return
        conn = db()
        conn.execute("BEGIN")
        try:
            conn.executemany("INSERT OR REPLACE INTO match_keys (inputs, mkeys) VALUES (?, ?)",
                             self.writes)
            conn.executemany("DELETE FROM match_keys WHERE inputs = ?",
                             [(inputs,) for inputs in self.deletes])
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        self.writes.clear()
        self.deletes.clear()


def global_index_count() -> int:
    """Number of files in the persisted global index (0 if not built yet)."""
    try:
        return db().execute("SELECT COUNT(*) FROM global_meta").fetchone()[0]
    except Exception:
        log.debug("🗄️ Global index not countable", exc_info=True)
        return 0


def global_coverage(models: list[str] | None = None) -> dict:
    """Repo index coverage straight from the DB — no in-memory library needed.

    Returns {'total': N, 'librosa': M, 'embeddings': {model: K, ...}} via cheap
    COUNT/JOINs over global_meta ⨝ fingerprints ⨝ features/embeddings. Lets the UI
    show 'Repository a/N' even before the global library is loaded into memory.
    """
    out: dict[str, Any] = {'total': 0, 'librosa': 0, 'embeddings': {}}
    conn = db()
    try:
        out['total'] = conn.execute("SELECT COUNT(*) FROM global_meta").fetchone()[0]
        out['librosa'] = conn.execute(
            "SELECT COUNT(DISTINCT g.file_id) FROM global_meta g "
            "JOIN fingerprints f ON f.file_id = g.file_id "
            "JOIN features ft ON ft.fp = f.fp").fetchone()[0]
        for m in (models or []):
            out['embeddings'][m] = conn.execute(
                "SELECT COUNT(DISTINCT g.file_id) FROM global_meta g "
                "JOIN fingerprints f ON f.file_id = g.file_id "
                "JOIN embeddings e ON e.fp = f.fp AND e.model = ?", (m,)).fetchone()[0]
    except Exception:
        log.debug("🗄️ Global index coverage not countable", exc_info=True)
    return out
