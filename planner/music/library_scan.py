"""Library-scan helpers used by planner.music.library.MusicLibrary: the file walk, the read-ahead pool, scan pacing and the cached-row heal."""
import os
import time
from collections import deque
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from concurrent.futures import wait as futures_wait
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any, NamedTuple

from planner.models import (  # auto-resolved
    DANCE_NAMES,
    EXCLUDED_FOLDERS,
    MusicEntry,
    folder_category_of_parts,
)
from planner.music import custom_field, tag_edits
from planner.music.db import fingerprints
from planner.music.others_dance import others_dance_from_path
from planner.music.parsing import (  # auto-resolved
    LIBRARY_EXTS,
    dance_from_path,
    get_comment_tag,
    get_title_artist_tags,
    is_christmas,
    is_marker_noise,
    parse_class_tag,
    parse_comment_markers,
    read_duration,
    read_id3v1_comment,
)
from planner.music.paths import foreign_name, unwalked
from planner.system_info import UsageMeter


class LibraryWalk(NamedTuple):
    """What a walk of the music folder found."""
    files: list[tuple[Path, float]]   # every music file with its creation time
    mtimes: dict[str, int]            # str(path) → mtime, for the scan's cache keys
    unlisted: list[str]               # folders and files it could not read


def walk_library(root: Path) -> LibraryWalk:
    """Every music file (LIBRARY_EXTS) under `root` with the time it was
    created (breadth-first).

    Same trick as `_playlist_tree`: a Windows directory entry already carries the
    timestamps, so `DirEntry.stat()` needs no extra syscall — the whole library
    (3.8k files) walks in ~0.02 s, faster than the plain `rglob` this replaced,
    and the creation time comes along for free. That time is what the 🆕 "Added"
    column shows: a copied file gets a fresh creation time at its destination,
    while its mtime still carries whenever the tags were last written; `mtimes`
    keeps that one per path. `unlisted` holds every folder or file the walk
    could not read: what is missing from `files` is then not known to be gone.
    """
    walk = LibraryWalk([], {}, [])
    queue = deque([str(root)])
    # A junction is a directory to `is_dir(follow_symlinks=False)`, so one that
    # points back at a parent would be walked until the path gets too long.
    # Where junctions lead is remembered; a plain folder never needs the lookup.
    walked = {os.path.normcase(os.path.realpath(root))}
    while queue:   # level by level; pathlib's own rglob order is no more meaningful
        folder = queue.popleft()
        subs = (_walk_entry(de, walk, walked)
                for de in _folder_entries(folder, walk.unlisted))
        queue.extend(s for s in subs if s is not None)
    return walk


def _folder_entries(folder: str, unlisted: list[str]) -> list[os.DirEntry]:
    """The entries of one folder; none, and the folder noted, when it cannot be read.
    By name regardless of case, the order NTFS lists in: ext4 and APFS list in
    no meaningful order, and the scan should run the same way everywhere."""
    try:
        with os.scandir(folder) as it:
            return sorted(it, key=lambda de: de.name.casefold())
    except OSError:
        unlisted.append(folder)
        return []


def _walk_entry(de: os.DirEntry, walk: LibraryWalk, walked: set[str]) -> str | None:
    """Note one directory entry: a music file goes into `walk`, a folder still
    to walk is returned. An entry that cannot be read is noted as unlisted."""
    try:
        if de.is_dir(follow_symlinks=False):
            return unwalked(de, walked)
        if de.name.lower().endswith(LIBRARY_EXTS):
            st = de.stat()
            # st_birthtime is the real creation time (Windows/macOS);
            # elsewhere st_ctime is the closest thing on offer.
            walk.files.append((Path(de.path),
                               getattr(st, "st_birthtime", None) or st.st_ctime))
            walk.mtimes[de.path] = int(st.st_mtime)
    except OSError:
        walk.unlisted.append(de.path)
    return None


def listed_times(folders) -> tuple[dict[str, int], dict[str, float]]:
    """(mtimes, created): str(path) → mtime and → creation time of every music
    file directly in `folders`, one listing each.

    The key to a recorded fingerprint holds the file's mtime; for the whole
    repository (54k titles) one stat per file was 4.6 s of a 14.5 s cache load,
    the listing gives the same mtime for free (see `walk_library`). A folder
    that cannot be listed is left out, so its files fall back to the stat.
    """
    mtimes: dict[str, int] = {}
    created: dict[str, float] = {}
    for folder in folders:
        try:
            with os.scandir(folder) as it:
                _note_times(it, mtimes, created)
        except OSError:
            continue
    return mtimes, created

def _note_times(listing, mtimes: dict[str, int], created: dict[str, float]) -> None:
    """Fill both maps from one folder listing; a file gone before its stat is skipped."""
    for de in listing:
        if not de.name.lower().endswith(LIBRARY_EXTS):
            continue
        try:
            st = de.stat()
        except OSError:
            continue
        mtimes[de.path] = int(st.st_mtime)
        created[de.path] = getattr(st, "st_birthtime", None) or st.st_ctime

def left_out(rel_parts: list[str], skip_special: bool) -> str | None:
    """Why a file in these folders stays out of the library: '' for a hard-excluded
    folder (sox, unbearbeitet: in every scan mode), the special folder's name, or
    None when it loads."""
    if {p.lower() for p in rel_parts} & EXCLUDED_FOLDERS:
        return ''
    if skip_special:
        skip_hit = next((p for p in rel_parts if library.SKIP_DIR.search(p)), None)
        # A soft library category (anthems / background / seasonal /
        # wrong_tempo / duplicates) overrides the special/christmas
        # skip: the file loads (browsable) but is soft-excluded from
        # generation. endrunden / plain special/ stay skipped.
        if skip_hit and not folder_category_of_parts(rel_parts):
            return skip_hit
    return None

class ScanClock:
    """⏱ The walk's progress line every PROGRESS_LOG_SECS, and every file that
    took SLOW_FILE_SECS or more (a stalling disk, a cloud placeholder)."""

    def __init__(self, total: int):
        self.total = total
        self.started = time.perf_counter()
        self.last_log = self.started
        self.tick = self.started
        self.current: Path | None = None
        self.usage = UsageMeter()

    def step(self, done: int, path: Path | None):
        """Call before each file (`path`), and once with None after the last."""
        now = time.perf_counter()
        if self.current is not None and now - self.tick >= library.SLOW_FILE_SECS:
            library.log.warning("  🐢 Slow file in the library scan\n"
                        "file: %s\n"
                        "time: %.1f s", self.current, now - self.tick)
        if path is not None and now - self.last_log >= library.PROGRESS_LOG_SECS:
            self.last_log = now
            elapsed = now - self.started
            library.log.info("  ⏳ Scan progress\n"
                     "files: %d / %d\n"
                     "elapsed: %.0f s\n"
                     "rate: %.0f files/s\n"
                     "current: %s\n"
                     "%s", done, self.total, elapsed,
                     done / elapsed if elapsed else 0, path, self.usage.lines())
        self.tick, self.current = now, path

    def paused(self, seconds: float):
        """A pause is neither the file's time nor the scan's."""
        self.started += seconds
        self.tick += seconds

class ScanPulse:
    """What a scan over slow files owes whoever watches it: progress by the
    clock as well as by the count, and a log line now and then (the log
    otherwise just stops)."""

    def __init__(self, total: int) -> None:
        self.total = total
        self.last_report = time.perf_counter()

    def before(self, idx: int, path) -> None:
        if idx % library.LOG_EVERY == 0:
            library.log.info("  📂 Scanning\n"
                     "files: %d / %d\n"
                     "now: %s", idx, self.total, path)

    def report(self, progress_cb, idx: int, path, reused: bool) -> None:
        """Call `progress_cb` (when there is one) if a report is due."""
        if progress_cb is not None and self.due(idx):
            progress_cb(idx, self.total, path, reused)

    def due(self, idx: int) -> bool:
        """Report progress: every 25 files, at the end, or when the last report is old."""
        now = time.perf_counter()
        if idx % 25 and idx != self.total and now - self.last_report < library.PROGRESS_SECS:
            return False
        self.last_report = now
        return True

def hold(should_pause, should_quit, writes, clock) -> bool:
    """⏸ Wait here while the scan is paused, until it may go on or must end
    (`should_quit`). What it wrote so far is committed first: a paused scan
    must not keep the other writers off the database. True if it paused."""
    if should_pause is None or not should_pause():
        return False
    writes.release()
    library.log.info("  ⏸ Library scan paused")
    began = time.perf_counter()
    while should_pause() and not should_quit():
        time.sleep(library.PAUSE_POLL_SECS)
    waited = time.perf_counter() - began
    clock.paused(waited)
    library.log.info("  ▶ Library scan goes on\n"
             "paused: %.0f s", waited)
    return True

def take_unlocked(ahead, writes, path):
    """`ahead.take(path)`, and a read still running is waited for with no
    write lock held: the other writers (the play log, tag edits) would wait
    it out and fail with "database is locked". A read done within
    LOCKED_WAIT_SECS keeps the chunk open, so the writes stay batched."""
    if ahead.ready(path, library.LOCKED_WAIT_SECS):
        return ahead.take(path)
    writes.release()
    try:
        return ahead.take(path)
    finally:
        writes.step()

def read_new_file(path, cache, scan_cache):
    """The file reads `_make_entry` needs for `path`, made on a pool thread:
    (fingerprints, or None when on record; ((tags, duration), ID3v1 comment),
    or None when a scan row exists). Touches no database: connections are per
    thread, and the scan thread's holds the open write transaction."""
    fps = None
    fp = cache.known_fingerprint(path)
    if fp is None:
        fps = fingerprints(path)
        fp = fps[0]
    if scan_cache.has_row(fp, path):
        return fps, None
    return fps, (library.read_tags_once(path), read_id3v1_comment(path))

class ReadAhead:
    """Runs `read(path, *args)` for `paths` on a thread pool, in order, a window ahead.

    `take(path)` hands back the result once the scan reaches that file. Any other
    file gets (None, None) and is read on the scan thread, as is a file whose read
    failed: the scan's own read then reports it the way it always did."""

    def __init__(self, paths, read: Callable[..., Any], *args):
        self.todo = iter(paths)
        self.read = read
        self.args = args
        self.window: deque[tuple[Any, Future]] = deque()
        self._late: dict = {}
        self.pool = (ThreadPoolExecutor(library.READ_WORKERS, initializer=library.lower_thread_priority)
                      if paths else None)
        for _ in range(library.READ_AHEAD):
            self._submit_next()

    def _submit_next(self) -> None:
        path = next(self.todo, None)
        if path is not None and self.pool is not None:
            self.window.append(
                (path, self.pool.submit(self.read, path, *self.args)))

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        if self.pool is not None:
            # Wait only when no read is stuck: a read hanging on an evicted file
            # must not hold up the end of the scan (it touches no database, so
            # it can run out alone). Reads running just now get a moment.
            running = [f for _path, f in self.window if not f.cancel()]
            stuck = (any(not f.done() for f in self._late.values())
                     or bool(futures_wait(running, library.LOCKED_WAIT_SECS).not_done))
            self.pool.shutdown(wait=not stuck, cancel_futures=True)

    def ready(self, path, timeout: float = 0.0) -> bool:
        """Whether `take(path)` answers without waiting, after waiting up to
        `timeout` seconds for the read to finish."""
        if not self.window or self.window[0][0] != path:
            return True
        future = self.window[0][1]
        futures_wait([future], timeout=timeout)
        return future.done()

    def take(self, path):
        """The file's read, or (STALLED, None) when it is not done after
        STALL_SECS: `late` collects it then."""
        if not self.window or self.window[0][0] != path:
            return None, None
        _, future = self.window.popleft()
        self._submit_next()
        try:
            return future.result(timeout=library.STALL_SECS)
        except FutureTimeout:
            if future.done():       # the read's own TimeoutError: it failed
                return None, None
            self._late[path] = future
            return library.STALLED, None
        except Exception:       # not only OSError: the scan thread reads it again
            return None, None

    def late(self, path, should_quit: Callable[[], bool]):
        """A set-aside file's read, once it finishes; (None, None) if the scan
        is asked to quit first or the read failed."""
        future = self._late.pop(path)
        while True:
            try:
                return future.result(timeout=0.5)
            except FutureTimeout:
                if future.done():   # the read's own TimeoutError, not the wait's
                    return None, None
                if should_quit():
                    self._late[path] = future   # still stuck: __exit__ must not wait
                    return None, None
            except Exception:
                return None, None

def set_file_value(entry: MusicEntry, field: str, value) -> None:
    """Set what the file says for `field`; an in-app edit of it stays on top."""
    if entry.tag_edits and field in entry.tag_edits:
        entry.tag_edits[field] = value
    else:
        setattr(entry, field, value)

def custom_classes(entry: MusicEntry) -> None:
    """🏷 A file whose comment names no classes takes them from the Custom
    field's mapped frame ('BAS', 'vocal AS' — DJ Maksy). Laid on after the scan
    caches were written, so those keep the comment's own and a new mapping
    starts over from them. A value typed in the app sets no classes."""
    if tag_edits.file_value(entry, 'classes_ok') is not None:
        return
    classes, _ = parse_class_tag(tag_edits.file_value(entry, 'custom') or '')
    if classes:
        set_file_value(entry, 'classes_ok', classes)

def heal_cached(path, cached, scan_cache, *, mtime: int | None = None):
    """🩹 A cached row with every lazily healed field brought up to date.
    Every heal makes a new dict, so a row that changed is written once at
    the end. `mtime` (the whole-repo cache): the file's mtime from before
    the heal reads its tags, stored with the healed row so a re-tag during
    the heal leaves the row stale, not fresh."""
    stored = cached
    # 📁 The folder's dance is read off THIS path on every hit and never
    # stored: the row is keyed by content and name, so a stored folder dance
    # followed a file moved to another dance folder (BUG_REVIEW B6.2).
    folder_dance = (dance_from_path(path, cached.get('tag_genre') or '') if cached.get('dance') is None
                    and not cached.get('other_genre') else None)
    # 📁 The social label read off the path (a Forró folder) likewise.
    path_other = None
    if (cached.get('dance') is None and not cached.get('other_genre')
            and not folder_dance):
        code = others_dance_from_path(path)
        path_other = DANCE_NAMES[code] if code else None
    # 🩹 Re-derive bpm from the filename on every cache hit: it's a pure
    # function of the name (+ title tag), so an old cache built before
    # the detection was fixed (e.g. slow 'Nicht TSO Turniertempo'
    # versions at 19 bars/min, or a name truncated past its '(RB 25)'
    # tact that survives in the tag) self-heals without a re-scan.
    bpm = library.detect_bpm_tagged(path.stem, cached.get('tag_title'),
                             cached.get('tag_bpm'),
                             cached.get('dance') or folder_dance)
    if bpm != cached.get('bpm'):
        cached = {**cached, 'bpm': bpm}
    # 🩹 Title heals lazily too: it's a pure function of the name (+ title
    # tag), so titles cached before the disc-track / copy-index cleanup
    # self-heal without a full re-scan.
    title = library.title_for(path.stem, cached.get('tag_title'))
    if title != cached.get('title'):
        cached = {**cached, 'title': title}
    # 🩹 Duration heals lazily too: rows cached before the duration column
    # existed carry 0 — probe the header once and persist, no full re-scan.
    if not cached.get('duration'):
        secs = read_duration(path)
        cached = {**cached, 'duration': secs or library.NO_LENGTH}
    # 🩹 Comment markers heal lazily: rows cached before the column
    # existed carry None, which is NOT the same as [] ("read it, there
    # were none"). Re-reading the COMM frame costs one ID3 open, so a
    # library scanned before this pays it once and never again. The comment
    # text below comes from the same frame: one read serves both.
    comment = (get_comment_tag(path)
               if cached.get('comment_tags') is None or cached.get('tag_comment') is None
               else None)
    if cached.get('comment_tags') is None:
        cached = {**cached,
                  'comment_tags': parse_comment_markers(comment)
                  if comment else []}
    # 🩹 And junk markers heal lazily too: caches written before the
    # noise filter knew about release dates and the iTunes gapless blob
    # still carry them, and filtering a cached list costs no ID3 read.
    tags = cached.get('comment_tags')
    if tags and any(is_marker_noise(t) for t in tags):
        cached = {**cached,
                  'comment_tags': [t for t in tags
                                   if not is_marker_noise(t)]}
    # 🩹 Album heals lazily: rows cached before the tag_album column existed
    # carry None — read the TALB tag once and persist ('' = checked, no album)
    # so later cache hits skip the ID3 read.
    if cached.get('tag_album') is None:
        _, _, album = get_title_artist_tags(path)
        cached = {**cached, 'tag_album': album or ''}
    # 🩹 The comment text heals the same way: None = cached before the
    # Comment column existed, '' = read, the file has none.
    if cached.get('tag_comment') is None:
        cached = {**cached, 'tag_comment': comment or ''}
    # 🩹 The Custom field heals lazily: None is "not read under the
    # current mapping" (a new mapping clears the column), '' is read.
    # Unmapped, both show a blank cell, so the row is left as it is.
    if cached.get('custom') is None and custom_field.source() is not None:
        cached = {**cached, 'custom': custom_field.read_file(path)}
    # 🩹 Christmas is a pure function of the name and the genre text, so rows
    # flagged by the old substring match (Santana) are corrected on a hit.
    xmas = is_christmas(Path(foreign_name(path)).stem, cached.get('tag_genre') or '')
    if 'is_xmas' in cached and bool(cached['is_xmas']) != xmas:
        cached = {**cached, 'is_xmas': xmas}
    if cached is not stored and mtime is not None:
        scan_cache.put(path, cached, mtime=mtime)
    elif cached is not stored:
        scan_cache.put(path, cached)
    if folder_dance:
        return {**cached, 'dance': folder_dance}
    return {**cached, 'other_genre': path_other} if path_other else cached


class Listing(NamedTuple):
    """The walk of the music folder, before a single tag is read."""
    files: list[Path]
    why_out: list[str | None]     # per file: None loads, '' or a folder name leaves it out
    hidden: set[Path]             # below a folder excluded in ⚙ Settings
    unlisted: list[str]           # folders the walk could not list
    added_ts: dict[str, float]    # file path → creation time
    modified_ts: dict[str, int]   # file path → modification time


class Took(Enum):
    """What the scan did with one listed file."""
    LEFT_OUT = auto()     # its folder or ⚙ Settings leave it out: reported, not loaded
    REUSED = auto()       # a whole-repo row, taken as it was (healed)
    READ = auto()         # read, and in the library now
    UNREADABLE = auto()   # its tags broke the reader: skipped, not reported
    STALLED = auto()      # its read is stuck: set aside for after the rest


@dataclass
class ScanTally:
    """What one scan has counted and set aside so far."""
    seen: set[str] = field(default_factory=set)            # whole-repo rows to keep
    skipped_dirs: set[str] = field(default_factory=set)
    deferred: list[tuple[int, Path]] = field(default_factory=list)
    reused: int = 0
    stopped: bool = False


@dataclass
class ScanRun:
    """One scan's walk: the caches it reads and fills, the listing it walks,
    its caller's hooks and what it has counted so far."""
    cache: Any                     # the AudioCache
    scan_cache: Any                # the ScanCache of this folder
    listing: Listing
    global_cache: Any              # the GlobalScanCache of a whole-repo scan, else None
    hooks: Any                     # library.ScanHooks
    tally: ScanTally = field(default_factory=ScanTally)

    def unread(self) -> list[Path]:
        """The files to load that have no scan row yet, for the read-ahead
        pool. None in the whole-repo scan: telling its known files apart
        (global_cache) costs a stat each."""
        if self.global_cache is not None:
            return []
        return [p for p, why in zip(self.listing.files, self.listing.why_out, strict=True)
                if why is None
                and ((fp := self.cache.known_fingerprint(p)) is None
                     or not self.scan_cache.has_row(fp, p))]

    def should_quit(self) -> bool:
        return any(f is not None and f()
                   for f in (self.hooks.should_cancel, self.hooks.should_stop))

    def leave_out(self, mp3: Path, why: str) -> Took:
        """Count a file its folder (`why`) or ⚙ Settings ('') leave out."""
        if why:
            self.tally.skipped_dirs.add(why)
        if mp3 in self.listing.hidden and self.global_cache is not None:
            self.tally.seen.add(str(mp3))   # hidden, not gone: its row stays
        return Took.LEFT_OUT


# Imported last: planner.music.library imports these helpers back, and they
# read its constants and readers (which the tests patch there) only when they
# run, so either module can be imported first.
from planner.music import library  # noqa: E402
