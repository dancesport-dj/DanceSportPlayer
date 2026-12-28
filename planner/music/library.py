"""The music library: scanning, caching, the entries and their queries.

MusicLibrary owns the scan + cache pipeline, the entries and the similarity
and past-competition queries. What the past playlists say about a track (the
playlist index and the popularity learned from it) comes from
planner.music.playlist_index, as PlaylistIndexMixin.
"""
import copy
import logging
import os
import re
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from planner.config import (  # auto-resolved
    MUSIC_DIR,
    folders_below,
    playlist_dir,
)
from planner.models import (  # auto-resolved
    DANCE_NAMES,
    GENRE_TO_DANCE,
    OTHER_GENRE_LABELS,
    MusicEntry,
    ScanCancelled,
    fold_text,
    is_hidden_path,
    note_class_tag_use,
)
from planner.music import custom_field, tag_edits
from planner.music.audio_cache import AudioCache
from planner.music.db import (  # auto-resolved
    META_COLS,
    ChunkedWrites,
    first_seen_by_path,
)
from planner.music.library_history import RoundHistoryMixin
from planner.music.library_scan import (  # noqa: F401 (moved; kept importable here)
    Listing,
    ReadAhead,
    ScanClock,
    ScanPulse,
    ScanRun,
    ScanTally,
    Took,
    _note_times,
    custom_classes,
    heal_cached,
    hold,
    left_out,
    listed_times,
    read_new_file,
    set_file_value,
    take_unlocked,
    walk_library,
)
from planner.music.library_similar import SimilarTracksMixin
from planner.music.others_dance import others_dance_from_path
from planner.music.parsing import (
    UNREAD,
    FailedRead,
    bpm_of_text,
    dance_from_path,
    detect_bpm_tagged,
    detect_dance,
    is_christmas,
    parse_class_tag,
    parse_comment_markers,
    pick_comment,
    read_tags_once,
    stars_of,
    title_marks_instrumental,
    um_dance_of,
    year_of,
)
from planner.music.paths import foreign_name, is_foreign_network
from planner.music.playlist_index import (
    PlaylistIndexMixin,
)
from planner.music.raw_tags import RawTags, read_raw
from planner.music.scan_caches import (
    GlobalScanCache,
    ScanCache,
    entry_meta,
)
from planner.music.song_titles import title_for
from planner.music.title_twins import title_twins as build_title_twins
from planner.system_info import (  # noqa: F401 (lower_thread_priority: read by library_scan, patched here)
    UsageMeter,
    lower_thread_priority,
)

log = logging.getLogger("dancesport.library")

# What some taggers put around the dance in the genre tag: a number that sorts
# the list ('08-Rumba', '01.- Tango') and a category word ('Latin Cha Cha')
# before it, its code in brackets ('08-Rumba [RB]') behind it.
GENRE_DECORATION_RE = re.compile(
    r'^(?:\d{1,2}[ .-]+)?(?:(?:ballroom|standard|latin|latein)\s+)?|\s*\[[a-z]{2,3}\]$',
    re.IGNORECASE)
GENRE_VALUE_SEP_RE = re.compile(r'[;,]')


# Sentinel for regenerate()/anchor_similarity(): distinguishes "caller didn't pass an
# anchor → use the round's stored one" from "caller explicitly passed None → no timbre".
ANCHOR_DEFAULT: Any = object()

# ⏱ A cached duration of 0 means "never probed" (rows from before the column),
# so a header that gives no length is cached as this instead, or it would be
# probed again on every start. MusicEntry turns it back into 0.
NO_LENGTH = -1

# Folders the favorites scan leaves out, unless a library category keeps them.
SKIP_DIR = re.compile(r'christmas|weihnacht|endrunden|special', re.IGNORECASE)


# 📖 A file the scan has not seen is read twice (fingerprints, then the tag), and
# one file after the other the disk waits for Python and Python for the disk. A
# pool reads this many files at once, at most READ_AHEAD ahead of the scan.
READ_WORKERS = 8
READ_AHEAD = 32
# A file whose read takes longer than this (an iCloud placeholder being fetched,
# a stalled network share) is set aside and picked up after the rest, so one
# slow file does not hold the scan - and the seven other readers - still.
STALL_SECS = 10.0
STALLED = object()
# How long the scan waits for a read with its write chunk still open. A read
# that is merely behind (the pool racing the scan thread) finishes within it,
# so the writes stay batched; a slower one is waited for with no lock held.
LOCKED_WAIT_SECS = 0.5

# ⏱ A long first scan logged nothing between its first and its last line, so a
# tester's session.log could not tell how far it got or which file it sat on.
PROGRESS_LOG_SECS = 15.0
SLOW_FILE_SECS = 2.0

# ⏸ How often a paused scan looks whether it may go on (or must end).
PAUSE_POLL_SECS = 0.2
# A scan over slow files (iCloud-evicted, a network volume) reports by the clock
# as well as by the count (ScanClock already names the slow files).
PROGRESS_SECS = 1.0
LOG_EVERY = 500


def _genre_reading(raw_genre: str) -> tuple[str | None, str | None]:
    """(competition dance, social label) the genre text names, either may be None.

    The ID3 genre tag is authoritative: when it names a dance it WINS over the
    filename guess, because the filename can false-positive — e.g. the title word
    'Ta' in 'Je Ne Serai Jamais Ta Parisienne' looks like the Tango code 'TA',
    though its genre tag correctly says 'LW' (Slow Waltz)."""
    if not raw_genre:
        return None, None
    # A multi-value TCON frame arrives NUL-joined: ';' alone would
    # never separate its values.
    values = GENRE_VALUE_SEP_RE.split(raw_genre.replace('\0', ';'))
    # Whole values first: 'Fanfare/Tusch' and 'WW/Weihn.' are names of their own.
    parts = [raw_genre, *values, *(p for v in values if '/' in v for p in v.split('/'))]
    parts += [GENRE_DECORATION_RE.sub('', p.strip()) for p in parts]
    for part in parts:
        result = GENRE_TO_DANCE.get(fold_text(part.strip()))
        if result:
            return result, None
    for part in parts:
        label = OTHER_GENRE_LABELS.get(fold_text(part.strip()))
        if label:
            return None, label
    return None, None


def _dance_reading(path: Path, name: str, raw: RawTags):
    """(dance, social label, dance came off the path, label came off the path)."""
    genre_dance, genre_other = _genre_reading(raw.genre)
    if genre_other:
        # A SOCIAL genre tag is just as authoritative as a dance one: the
        # track is no competition dance at all, so neither the filename nor
        # the folder gets a vote. 'Cha Chicki Salsa 2' reads as a Cha-Cha
        # by its letters, but its tag says SL, and a Salsa it is.
        return None, genre_other, False, False
    # UltraMixer's own dance style comes after the genre, before the name.
    dance = genre_dance or um_dance_of(raw.um_style) or detect_dance(name)
    if dance is not None:
        return dance, None, False, False
    # Fallback layer: libraries organised by FOLDER (my music/standard/LW)
    # instead of tags or coded filenames; then a bare "Waltz".
    dance = dance_from_path(path, raw.genre)
    if dance is not None:
        return dance, None, True, False
    # Social dance without a genre tag → classify by path (folder /
    # filename keywords), so e.g. Forró shows up in the library.
    code = others_dance_from_path(path)
    return None, (DANCE_NAMES[code] if code else None), False, bool(code)


def derive_meta(path: Path, raw: RawTags, custom: str, duration: int) -> tuple[dict, dict]:
    """What the library shows for the file, and the scan row it is cached as,
    worked out from its raw tag values and its name alone."""
    # The name is cut by hand: on macOS a Windows path is ONE filename to
    # `Path`, so `path.stem` would title the row with the whole backslash line.
    name = Path(foreign_name(path)).stem
    dance, other, from_folder, other_from_path = _dance_reading(path, name, raw)
    comment = pick_comment(list(raw.comments), raw.v1_comment or None)
    classes_ok, is_instr = parse_class_tag(comment) if comment else (None, False)
    tag_title = raw.title or None
    tag_bpm = bpm_of_text(raw.tbpm)
    if not is_instr:
        # No COMM 'instr' tag — a filename/title marker like '(Instr.)' or
        # '(inst)' flags the track as instrumental too.
        is_instr = title_marks_instrumental(f"{name} {tag_title or ''}")
    data = {
        'title': title_for(name, tag_title),
        'dance': dance,
        'bpm': detect_bpm_tagged(name, tag_title, tag_bpm, dance),
        'year': year_of(name, raw.years),
        'other_genre': other,
        'classes_ok': classes_ok,
        'comment_tags': parse_comment_markers(comment) if comment else [],
        'rating': stars_of(list(raw.ratings)),
        'custom': custom,
        'is_instrumental': is_instr,
        'is_xmas': is_christmas(name, raw.genre),
        'tag_title': tag_title,
        'tag_artist': raw.artist or None,
        'tag_album': raw.album or None,
        'tag_comment': comment or '',
        'tag_bpm': tag_bpm,
        'duration': duration,
        # The plain genre text, kept for the Dance column's last fallback:
        # a multi-value TCON frame arrives NUL-joined, so it is shown as
        # "Pop; Rock" rather than with invisible separators.
        'tag_genre': raw.genre.replace('\0', '; ').strip() or None,
    }
    # The folder's dance and the path's social label stay out of the row:
    # `heal_cached` reads them off the path the file has at the time.
    # The row's album is '' when the file has none: None there is "not read
    # yet" to `heal_cached`, which would open the file again for it.
    row = {**data, 'dance': None if from_folder else dance,
           'other_genre': None if other_from_path else other,
           'duration': duration or NO_LENGTH, 'tag_album': raw.album}
    return data, row


def _rederived(path, cached, scan_cache) -> dict | None:
    """The row of an older dance detection worked out again from the tag
    values stored with it, or None when they are unusable: then the file is
    read again, never shown with a field the stored values lack."""
    raw = scan_cache.stored_raw(path)
    if raw is None:
        return None
    _, row = derive_meta(path, raw, cached.get('custom'), cached.get('duration'))
    scan_cache.put(path, row, raw)
    return row


# ── Music Library ──────────────────────────────────────────────────────────────
def _list_library(music_dir: Path, cache: AudioCache, skip_special: bool) -> Listing:
    """Walk the music folder: every MP3 with its times, and why a file is left out."""
    # The walk already has every file's mtime: lent to the cache, it
    # spares the fingerprint lookups a stat per file (two, in fact).
    walk = walk_library(music_dir)
    cache.listed_mtimes = mtimes = walk.mtimes
    files = [p for p, _ in walk.files]
    root = str(music_dir)
    hidden = {p for p in files if is_hidden_path(p)}
    if hidden:
        log.info("  🙈 Excluded folders leave out %d files", len(hidden))
    # Every path comes from the walk of music_dir, so it is below it.
    why_out = ['' if p in hidden
               else left_out(folders_below(str(p), root) or [], skip_special)
               for p in files]
    return Listing(files, why_out, hidden, walk.unlisted,
                   added_ts={str(p): ts for p, ts in walk.files},
                   modified_ts={str(p): mtimes[str(p)] for p, _ in walk.files
                                if str(p) in mtimes})


@dataclass(frozen=True)
class ScanHooks:
    """What a scan reports to and asks of its caller while it walks; every
    one optional (see MusicLibrary.scan)."""
    progress_cb: Callable[[int, int, Path, bool], None] | None = None
    should_cancel: Callable[[], bool] | None = None
    should_pause: Callable[[], bool] | None = None
    should_stop: Callable[[], bool] | None = None


@dataclass(frozen=True)
class ScanOptions:
    """How a scan treats the folder, see MusicLibrary.scan."""
    skip_special: bool = True
    learn: bool = True
    analyze: bool = True
    global_cache: GlobalScanCache | None = None
    interactive: bool = True


class MusicLibrary(RoundHistoryMixin, SimilarTracksMixin, PlaylistIndexMixin):
    # Set by the window once the audio cache is open (read with getattr).
    audio_cache: Any

    def __init__(self):
        self.entries_version = 0
        self.entries = []
        # normalised path → set of playlist ids it appears in (for co-occurrence)
        self.track_playlists: dict[str, set[str]] = defaultdict(set)
        # playlist id → start class parsed from its file/folder name (None = unknown)
        self.playlist_cls: dict[str, str | None] = {}
        # playlist id → the year in its path, memoised (None = it carries no date)
        self.playlist_year: dict[str, int | None] = {}
        # …the same, but only the tracks that were danced in that playlist's FINAL
        # round. A title can sit in 40 lists and never once be in one of these.
        self.track_finals: dict[str, set[str]] = defaultdict(set)
        # …and in its SEMIFINAL. Those are the two rounds that are chosen rather
        # than filled, so they are the two worth counting apart.
        self.track_semis: dict[str, set[str]] = defaultdict(set)
        # stem key → that file's CALCULATED dance (genre tag wins over filename), so a
        # playlist line can be dance-qualified the same way its library entry is.
        self.stem_dance: dict[str, str | None] = {}
        # playlist line → its co-occurrence keys, see `_line_keys`.
        self.line_key_memo: dict[str, set[str]] = {}
        # path → entry, built lazily by `_path_index` and rebuilt whenever
        # `entries` is replaced or changes length (a scan, a cache load, an append).
        self.by_path: dict[str, MusicEntry] = {}
        self.by_path_ci: dict[str, MusicEntry] = {}
        self.path_idx_key: tuple[int, int] | None = None
        # The files filed under another name for one song (`title_twins`), kept for
        # as long as `entries` stays as it is — a suggester is made per action.
        self.title_twin_map: dict[str, frozenset[str]] = {}
        self.title_twin_key: tuple[int, int] | None = None
        # dance → its entries, for `by_dance`; same staleness key as the two above.
        self.by_dance_map: dict[str, list[MusicEntry]] = {}
        self.by_dance_key: tuple[int, int] | None = None
        # Reused across make_external_entry() calls so restoring a playlist full
        # of external tracks doesn't reload the whole scan_meta table per track.
        self.scan_cache: ScanCache | None = None

    def scan(
        self,
        cache: AudioCache,
        music_dir: Path | None = None,
        *,
        skip_special: bool = True,
        learn: bool = True,
        analyze: bool = True,
        global_cache: GlobalScanCache | None = None,
        interactive: bool = True,
        hooks: ScanHooks | None = None,
    ) -> None:
        """Scan a music directory into `self.entries` (read-only — never writes MP3s).

        music_dir    – directory to scan (default: the competition library MUSIC_DIR)
        skip_special – drop christmas / endrunden / special sub-folders (competition only)
        learn        – learn playlist popularity + co-occurrence from PLAYLIST_DIR
        analyze      – run librosa on missing files; if False, only apply already-cached
                       features (fast, no analysis) — used for the large global repo.
        global_cache – optional GlobalScanCache for the big repo: reuses entries for
                       unchanged files (mtime match), only re-reads changed ones.
        interactive  – False (GUI): never block on stdin prompts; missing-feature
                       analysis is deferred to the caller (see analyze_missing).
        hooks        – the caller's side of the walk, all optional (ScanHooks):
          progress_cb   – callback(done, total, current_path, reused) invoked while
                          walking files, so a GUI can show "which file / how many left".
          should_cancel – predicate polled during the walk; when it returns True the
                          scan stops early and raises ScanCancelled (partial cache is saved).
          should_pause  – predicate polled before every file; while it returns
                          True the walk waits there, its writes committed.
          should_stop   – predicate polled before every file; when it returns
                          True the walk ends there and the files read so far are the
                          library, finished as after a whole walk.
        """
        started = time.perf_counter()
        usage = UsageMeter()   # its CPU share is the whole scan's average
        options = ScanOptions(skip_special, learn, analyze, global_cache, interactive)
        try:
            self._scan(cache, music_dir, options, hooks or ScanHooks())
            log.info("  ⏱ Library scan finished\n"
                     "files: %d\n"
                     "time: %.1f s\n"
                     "%s", len(self.entries), time.perf_counter() - started,
                     usage.lines())
        finally:
            # The listing's times are only as fresh as the scan: a file re-tagged
            # later in the session must be stat'ed again.
            cache.listed_mtimes = {}
            cache.read_ahead = {}

    def _scan(self, cache: AudioCache, music_dir: Path | None, options: ScanOptions,
              hooks: ScanHooks) -> None:
        scan_cache = self._get_scan_cache(cache)
        music_dir = music_dir or MUSIC_DIR
        log.info("  📂 Scanning music library …  %s", music_dir)
        if not music_dir.exists():
            log.warning("  ⚠️ Music directory not found: %s", music_dir)
            self._finish_scan(cache, options, {}, {})
            return
        # Materialise the file list first so total (and "how many left") is known.
        listing_started = time.perf_counter()
        if hooks.progress_cb is not None:
            hooks.progress_cb(0, 0, music_dir, False)   # signal "listing files…" phase
        listing = _list_library(music_dir, cache, options.skip_special)
        run = ScanRun(cache, scan_cache, listing, options.global_cache, hooks)
        unread = run.unread()   # read ahead on a pool
        log.info("  📂 Music library listed\n"
                 "files: %d\n"
                 "new to read: %d\n"
                 "time: %.1f s", len(listing.files), len(unread),
                 time.perf_counter() - listing_started)
        with (ChunkedWrites() as writes,
              ReadAhead(unread, read_new_file, cache, scan_cache) as ahead):
            self._walk_listed(run, ahead, writes)
        self._close_scan(run)
        self._finish_scan(cache, options, listing.added_ts, listing.modified_ts)

    def _walk_listed(self, run: ScanRun, ahead: ReadAhead, writes: ChunkedWrites):
        """Every listed file into the library, the stuck ones after the rest.
        Pauses, stops and cancels as the caller's hooks ask."""
        files, tally, hooks = run.listing.files, run.tally, run.hooks
        total = len(files)
        clock, pulse = ScanClock(total), ScanPulse(total)
        for idx, mp3 in enumerate(files, 1):
            pulse.before(idx, mp3)
            hold(hooks.should_pause, run.should_quit, writes, clock)
            if hooks.should_stop is not None and hooks.should_stop():
                tally.stopped = True
                log.info("  ⏹ Library scan stopped\n"
                         "files: %d / %d", idx - 1, total)
                break
            clock.step(idx - 1, mp3)
            writes.step()
            self._cancel_if_asked(run, idx)
            why = run.listing.why_out[idx - 1]
            took = (run.leave_out(mp3, why) if why is not None
                    else self._take_file(run, mp3, ahead, writes))
            if took is Took.STALLED:
                tally.deferred.append((idx, mp3))
            elif took is not Took.UNREADABLE:
                pulse.report(hooks.progress_cb, idx, mp3, took is not Took.READ)
        if self._read_deferred(run, ahead, writes):
            tally.stopped = True
        clock.step(total, None)

    def _cancel_if_asked(self, run: ScanRun, idx: int):
        """Raise ScanCancelled when the caller asks, keeping what was scanned so far."""
        should_cancel = run.hooks.should_cancel
        if should_cancel is None or not should_cancel():
            return
        if run.global_cache is not None:
            run.global_cache.save()
        run.scan_cache.save()
        raise ScanCancelled(f"Scan cancelled after {idx}/{len(run.listing.files)} files")

    def _take_file(self, run: ScanRun, mp3: Path, ahead: ReadAhead,
                   writes: ChunkedWrites) -> Took:
        """Add one file the scan loads: from the whole-repo cache, or read."""
        if run.global_cache is not None:
            run.tally.seen.add(str(mp3))
            took = self._take_from_whole_repo(mp3, run.global_cache, run.scan_cache)
        else:
            took = self._take_read_ahead(mp3, ahead, writes, run.scan_cache)
        if took is Took.REUSED:
            run.tally.reused += 1
        return took

    def _close_scan(self, run: ScanRun):
        """After the walk: log it, save the caches, apply the tag edits."""
        if run.tally.skipped_dirs:
            log.info("  Skipped dirs: %s", ', '.join(sorted(run.tally.skipped_dirs)))
        log.info("  🎶 %s MP3 files found", len(self.entries))
        run.scan_cache.save()
        if run.global_cache is not None:
            self._close_whole_repo(run.global_cache, run.tally, run.listing.unlisted)
        self._apply_tag_edits(run.cache)

    def _take_from_whole_repo(self, mp3: Path, global_cache: GlobalScanCache,
                              scan_cache: ScanCache) -> Took:
        """Add one file of the whole-repo scan: its cached row when there is
        one, else read and cached for the next scan."""
        cached_entry = global_cache.get(mp3)
        if cached_entry is not None:
            # 🩹 The same lazy heals as a folder scan's cache hit.
            cached_entry = heal_cached(mp3, cached_entry, global_cache,
                                       mtime=global_cache.recorded_mtime(mp3))
            self.entries.append(MusicEntry(path=mp3, **cached_entry))
            return Took.REUSED
        mtime = global_cache.mtime_now(mp3)
        entry = self._make_entry_or_none(mp3, scan_cache)
        if entry is None:
            return Took.UNREADABLE
        if scan_cache.get(mp3) is not None:     # None: the read failed, try again next time
            global_cache.put(mp3, {**entry_meta(entry),
                                   'duration': entry.duration or NO_LENGTH}, mtime=mtime)
        self.entries.append(entry)
        return Took.READ

    def _take_read_ahead(self, mp3: Path, ahead: ReadAhead, writes: ChunkedWrites,
                         scan_cache: ScanCache) -> Took:
        """Add one file of the folder scan, with what the read-ahead pool
        already read of it."""
        fps, pool_read = take_unlocked(ahead, writes, mp3)
        if fps is STALLED:
            log.warning("  🧊 Reading is stuck, set aside for later\n"
                        "file: %s", mp3)
            return Took.STALLED
        if fps is not None:
            scan_cache.cache.read_ahead[str(mp3)] = cast("tuple[str, str]", fps)
        entry = self._make_entry_or_none(mp3, scan_cache, *(pool_read or ()))
        if entry is None:
            return Took.UNREADABLE
        self.entries.append(entry)
        return Took.READ

    def _close_whole_repo(self, global_cache: GlobalScanCache, tally: ScanTally,
                          unlisted: list[str]) -> None:
        """Prune the rows of files gone (only when every folder was listed and
        every file reached), then save."""
        if unlisted:        # a folder not listed is not a folder gone
            log.warning("⚠️ Folders could not be listed, the cache is not pruned\n"
                        "folders: %d\n"
                        "first: %s", len(unlisted), unlisted[0])
        elif not tally.stopped:     # a file not reached is not a file gone
            global_cache.prune(tally.seen)
        global_cache.save()
        log.info("  ♻️  %s reused from global cache, %s (re)scanned",
                 tally.reused, len(self.entries) - tally.reused)

    def _read_deferred(self, run: ScanRun, ahead: ReadAhead, writes: ChunkedWrites) -> bool:
        """The files whose read was set aside as stuck, taken after the rest.
        A cancel raises like the main loop; True when the scan was stopped."""
        cache, scan_cache, total = run.cache, run.scan_cache, len(run.listing.files)
        progress_cb, should_cancel = run.hooks.progress_cb, run.hooks.should_cancel
        for idx, mp3 in run.tally.deferred:
            # The wait for a stuck file holds no write lock: the other writers
            # (the play log, tag edits) would wait it out and fail (review 5.A).
            writes.release()
            fps, pool_read = ahead.late(mp3, run.should_quit)
            if should_cancel is not None and should_cancel():
                scan_cache.save()
                raise ScanCancelled(f"Scan cancelled after {idx}/{total} files")
            if run.should_quit():
                return True
            writes.step()
            if fps is not None:
                cache.read_ahead[str(mp3)] = fps
            entry = self._make_entry_or_none(mp3, scan_cache, *(pool_read or ()))
            if entry is not None:
                self.entries.append(entry)
            if progress_cb is not None:
                progress_cb(idx, total, mp3, False)
        return False

    def _finish_scan(self, cache, options: ScanOptions, added_ts, modified_ts=None):
        """After the walk: learn the playlists, popularity and source, features."""
        learn = options.learn
        if learn:
            log.info("  📜 Analyzing existing playlists … %s", playlist_dir())
            n = self.learn_playlists()
            log.info("  📜 %s playlists analyzed (M3U files + tournament folders)", n)

        # Apply popularity + source info (popularity only meaningful when we learned playlists)
        first_seen = first_seen_by_path()
        for e in self.entries:
            if learn:
                self.apply_popularity(e)
            e.cluster = e.path.parent.name
            e.created = added_ts.get(str(e.path))
            e.added = first_seen.get(str(e.path)) or e.created
            e.modified = (modified_ts or {}).get(str(e.path))

        # Audio feature extraction (with cache)
        if options.analyze:
            log.info("  🎵 Loading audio features …")
            cache.analyze_missing(self.entries, interactive=options.interactive)
        else:
            # Global / lightweight mode: attach already-cached features WITHOUT hashing
            # every file (keeps warm loads instant). Fingerprints get populated when the
            # global audio index is built (AudioAnalyzer), enabling deduped resolution.
            for e in self.entries:
                e.features = cache.get(e.path, hash_if_missing=False)

    def load_from_global_cache(
        self, cache: AudioCache, global_cache: GlobalScanCache,
        folder: str | None = None,
    ) -> int:
        """Rebuild the whole-repo entry list straight from the persisted global cache.

        NO filesystem walk and NO librosa indexing — just reconstruct the cached
        entries and attach already-cached features. Used so a dropped file matches
        the repo instantly without the "indexing whole repository" window when the
        cache is already warm. New/changed files on disk are NOT picked up here (do a
        full ⚙ Settings rebuild for that). Returns the number of entries loaded.
        `folder`: only what lies under it (the index may be of an earlier one).
        """
        self.entries = []
        rows = global_cache.all_entries()
        if folder:
            root = os.path.join(os.path.normcase(os.path.normpath(folder)), "")
            rows = [r for r in rows
                    if os.path.normcase(os.path.normpath(r[0])).startswith(root)]
        mtimes, created = listed_times({os.path.dirname(path_str) for path_str, _ in rows})
        first_seen = first_seen_by_path()
        cache.load_all_features()
        for path_str, meta in rows:
            if is_hidden_path(path_str):
                continue
            p = Path(path_str)
            entry = MusicEntry(path=p, **meta)
            # 🩹 Self-heal bpm from the name + title tag so global-cache
            # entries built before the detection fix get tempo-filtered too.
            bpm = detect_bpm_tagged(p.stem, entry.tag_title, entry.tag_bpm, entry.dance)
            if bpm != entry.bpm:
                entry.bpm = bpm
                # The row's own time: stamping the file's time now would pass
                # tags changed since the row was read off as unchanged.
                global_cache.put(p, {**meta, 'bpm': bpm},
                                 mtime=global_cache.recorded_mtime(p))
            entry.cluster = p.parent.name
            entry.modified = mtimes.get(str(p))
            entry.created = created.get(str(p))
            entry.added = first_seen.get(str(p)) or entry.created
            entry.features = cache.get(p, hash_if_missing=False,
                                       mtime=mtimes.get(str(p)))
            self.entries.append(entry)
        self._apply_tag_edits(cache)
        return len(self.entries)

    def _apply_tag_edits(self, cache: AudioCache) -> None:
        """Lay the in-app tag edits (planner.music.tag_edits) over every entry.

        Runs AFTER the scan/global caches were written, so those keep the file's
        own values and an edit taken back restores them. Resolved through the
        recorded fingerprints only — no file is read; a track never fingerprinted
        cannot have been edited."""
        edits = tag_edits.load_all()
        for e in self.entries:
            custom_classes(e)
            fp = cache.recorded_fingerprint(e.path)
            tag_edits.apply(e, edits.get(fp) if fp else None)

    def edit_tags(self, entries: list[MusicEntry], cache: AudioCache,
                  changes: dict) -> list[Path]:
        """Store an in-app tag edit for each of `entries` and show it.

        A value equal to what the file itself says drops that override instead
        of storing it, so going back to the file's value leaves no trace. The
        edit is keyed by content, so every copy of the same file follows: the
        entries handed in, and the library's own ones (a deck row may hold an
        outside copy of a library track). Returns the paths whose entries
        changed, for the caller to repaint. ValueError when a file cannot be
        hashed (it is gone) — an edit with no key would be lost."""
        return self._edit_tags(entries, cache, lambda e: {
            field: (None if tag_edits.same_value(field, value,
                                                 tag_edits.file_value(e, field))
                    else value)
            for field, value in changes.items()})

    def reset_tag_edits(self, entries: list[MusicEntry], cache: AudioCache) -> list[Path]:
        """Drop every in-app edit of `entries`: back to what the files say."""
        return self._edit_tags(entries, cache,
                               lambda e: dict.fromkeys(tag_edits.EDIT_FIELDS))

    def _edit_tags(self, entries, cache, changes_for) -> list[Path]:
        fps = []
        for e in entries:
            fp = cache.fingerprint(Path(e.path))
            if fp is None:
                raise ValueError(f"cannot read {Path(e.path).name}")
            fps.append(fp)
        # The library's copies of each edited file, looked up in one pass: a
        # pass per edited track was library × selection fingerprint lookups.
        wanted = set(fps)
        copies: dict[str, list[MusicEntry]] = defaultdict(list)
        for x in self.entries:
            fp = cache.recorded_fingerprint(x.path)
            if fp in wanted:
                copies[fp].append(x)
        touched: dict[str, Path] = {}
        regrouped = False
        for e, fp in zip(entries, fps, strict=True):
            edit = tag_edits.save(fp, changes_for(e))
            same = [x for x in copies.get(fp, ()) if x is not e]
            for target in (e, *same):
                grouping = (target.dance, target.title)
                tag_edits.apply(target, edit)
                regrouped |= grouping != (target.dance, target.title)
                touched[str(target.path)] = Path(target.path)
        if regrouped:
            # The by-dance and title-twin memos are keyed on the entries'
            # version and size; a re-tagged entry keeps both, so a stale memo
            # would file it under its old dance until a rescan. A rating or
            # class edit changes neither, so it leaves the memos alone (the
            # twin map takes seconds to rebuild on a big library).
            self.entries_version += 1
        note_class_tag_use(self.entries)   # only the main library is edited
        return list(touched.values())

    def _make_entry_or_none(self, path: Path, scan_cache: ScanCache,
                            tags_read: tuple | None = None,
                            v1=UNREAD) -> MusicEntry | None:
        """`_make_entry`, but one file that breaks the tag reader is skipped and
        logged: it must not end the scan (the caches would never be saved)."""
        try:
            return self._make_entry(path, scan_cache, tags_read, v1)
        except Exception:
            log.warning("⚠️ File skipped, its tags could not be read\n"
                        "file: %s", path, exc_info=True)
            return None

    def _make_entry(self, path: Path, scan_cache: ScanCache,
                    tags_read: tuple | None = None, v1=UNREAD) -> MusicEntry:
        # tags_read: what `_read_tags_once` gave the scan's read-ahead pool,
        # v1: the ID3v1 comment it read off the file's tail.
        # Fast path: metadata already cached for this file size
        cached = scan_cache.get(path)
        if cached and scan_cache.is_outdated(path):
            cached = _rederived(path, cached, scan_cache)
        if cached:
            cached = heal_cached(path, cached, scan_cache)
            return MusicEntry(path=path, **cached)

        # Slow path: read ID3 tags (happens once per file, then cached).
        read = tags_read or read_tags_once(path)
        tags, duration = read
        raw = read_raw(path, tags, v1)
        data, row = derive_meta(path, raw, custom_field.value_of(tags, path, v1), duration)
        if isinstance(read, FailedRead):
            return MusicEntry(path=path, **data)    # not cached: the next scan reads it again
        scan_cache.put(path, row, raw)
        return MusicEntry(path=path, **data)

    def _get_scan_cache(self, cache: AudioCache) -> ScanCache:
        """The ScanCache for `cache`, built once and reused — its `_load()` reads
        the whole scan_meta table, so rebuilding it per call (e.g. once per
        external entry while restoring a playlist) is a full table reload each
        time for no reason."""
        if self.scan_cache is None or self.scan_cache.cache is not cache:
            self.scan_cache = ScanCache(cache)
        return self.scan_cache

    def rescan_tags(self, entry: MusicEntry, cache: AudioCache,
                    file: Path | None = None, read: tuple | None = None) -> dict[str, tuple]:
        """Re-read ONE file's ID3 tags and push the result onto `entry` in place.

        For the track whose tags were edited (mp3tag & co.) while the app was
        running: the scan cache would only notice on the next startup. Deck rows
        and the library hold the very SAME MusicEntry objects, so the fields are
        written onto the entry — and onto the library's own entry for that path
        when that is a different object — rather than returned as a replacement.
        `file` is where the audio really is when the row keeps a path from
        another machine (`resolve_file`); the entry's own path stays as it was.
        `read` is what `read_tags_once` gave a caller who has read it already.
        Returns {field: (old, new)} for everything the re-read changed."""
        path = Path(file or entry.path)
        scan_cache = self._get_scan_cache(cache)
        read = read or read_tags_once(path)
        if isinstance(read, FailedRead):
            return {}       # the file is locked right now: keep what the row shows
        scan_cache.forget(path)
        fresh = self._make_entry(path, scan_cache, read)
        scan_cache.save()
        custom_classes(fresh)
        fp = cache.recorded_fingerprint(path) if cache is not None else None
        tag_edits.apply(fresh, tag_edits.load(fp) if fp else None)

        targets = [entry]
        twin = self.entry_for(path)
        if twin is not None and twin is not entry:
            targets.append(twin)
        changed: dict[str, tuple] = {}
        for col in META_COLS:
            new = getattr(fresh, col)
            old = getattr(entry, col)
            if old != new:
                changed[col] = (old, new)
            for target in targets:
                setattr(target, col, new)
        for target in targets:
            target.tag_edits = fresh.tag_edits
        if "dance" in changed or "title" in changed:
            self.entries_version += 1   # the memos regroup, as in _edit_tags
        return changed

    def read_custom(self, entries: list[MusicEntry], cache: AudioCache,
                    values: dict[str, str] | None = None) -> list[Path]:
        """Read the Custom field's mapped frame again for `entries` — after the
        mapping changed — and keep it in the scan cache; every other cached
        row forgets the old mapping's value. A value typed in the app still
        wins: the file's goes underneath it. Returns the paths whose shown
        value changed.

        That is one ID3 read per file, seconds for a whole library: the window
        reads them off the GUI thread (custom_field.read_file) and hands them
        in as `values`, {path: value}, so the scan cache is only written here,
        on the thread its connection belongs to."""
        scan_cache = self._get_scan_cache(cache)
        scan_cache.forget_custom()
        by_path: dict[str, list[MusicEntry]] = {}
        for e in entries:
            by_path.setdefault(str(e.path), []).append(e)
        changed = []
        for path_str, same in by_path.items():
            path = Path(path_str)
            value = (values[path_str] if values is not None and path_str in values
                     else custom_field.read_file(path))
            cached = scan_cache.get(path)
            if cached is not None and cached.get('custom') != value:
                scan_cache.put(path, {**cached, 'custom': value})
            shown = False
            for e in same:
                before = e.classes_ok
                # The comment's own classes: the scan cache keeps them; without
                # a row, classes equal to the old frame's came from that frame.
                if cached is not None:
                    own = cached.get('classes_ok')
                else:
                    own = tag_edits.file_value(e, 'classes_ok')
                    old, _ = parse_class_tag(tag_edits.file_value(e, 'custom') or '')
                    if old and own == old:
                        own = None
                set_file_value(e, 'classes_ok', own)
                if e.tag_edits and 'custom' in e.tag_edits:
                    e.tag_edits['custom'] = value
                elif e.custom != value:
                    e.custom = value
                    shown = True
                custom_classes(e)
                shown = shown or e.classes_ok != before
            if shown:
                changed.append(path)
        scan_cache.save()
        note_class_tag_use(self.entries)
        return changed

    def make_external_entry(self, path: Path, cache: AudioCache) -> MusicEntry:
        """Build a MusicEntry for a file dragged in from OUTSIDE the library
        (VLC, Windows Explorer, …) so it can replace a song in a playlist slot.

        Reads the same tag/dance/bpm metadata as a normal scan and attaches
        already-cached audio features if present (no librosa analysis here, so a
        drop is instant; the ≈ similarity stays blank until analysis is run). The
        entry is NOT added to self.entries — it just lives in the playlist slot."""
        entry = self._make_entry(path, self._get_scan_cache(cache))
        custom_classes(entry)
        fp = cache.recorded_fingerprint(path)
        tag_edits.apply(entry, tag_edits.load(fp) if fp else None)
        # The playlist index is keyed by filename and title, not by path, so an
        # outside copy of a planned track (a list naming an old library copy)
        # counts its past playlists too instead of reading ✦new.
        if self.track_playlists:
            self.apply_popularity(entry)
        entry.cluster = path.parent.name
        try:
            entry.features = cache.get(path, hash_if_missing=True)
        except Exception as exc:
            # The drop goes on without ≈ similarity; the log says why it is blank.
            log.warning("⚠️ Cached analysis of a dropped file not read\n"
                        "file: %s\n"
                        "error: %s", path, exc, exc_info=True)
            entry.features = None
        return entry

    def adopt(self, entry: MusicEntry) -> None:
        """Give an entry built before this library was scanned what the scan
        knows: its playlist popularity and when the file came in.

        The window restores the last session while the scan still runs, each
        track rebuilt from its file through an empty stand-in library (see
        LibraryService.resolver), which knows neither."""
        if self.track_playlists:
            self.apply_popularity(entry)
        known = self.entry_for(entry.path)
        if known is not None:
            entry.added = known.added
            entry.created = known.created
            entry.modified = known.modified

    @property
    def entries(self) -> list[MusicEntry]:
        return self._entries

    @entries.setter
    def entries(self, entries: list[MusicEntry]) -> None:
        # A new list may hold as many entries as the old one: the version, not
        # the length, tells `_path_index` it is stale.
        self._entries = entries
        self.entries_version += 1

    def _path_index(self) -> tuple[dict[str, MusicEntry], dict[str, MusicEntry]]:
        """(exact, case-folded) path → entry, rebuilt when `entries` is replaced
        or changes size.

        Two maps rather than one so an exact hit always beats a case-folded one,
        which is what the linear scans this replaced did: they walked the whole
        list looking for an exact match before ever lowercasing anything."""
        key = (self.entries_version, len(self.entries))
        if self.path_idx_key != key:
            exact: dict[str, MusicEntry] = {}
            ci: dict[str, MusicEntry] = {}
            for e in self.entries:
                s = str(e.path)
                exact.setdefault(s, e)
                ci.setdefault(s.lower(), e)
            self.by_path, self.by_path_ci = exact, ci
            self.path_idx_key = key
        return self.by_path, self.by_path_ci

    def title_twins(self) -> dict[str, frozenset[str]]:
        """{path: other paths that are the same song under another name}, rebuilt
        when `entries` is replaced or changes size (see `_path_index`). The first
        build takes seconds on a big library, so it is the library's, not a
        suggester's: those are made per Generate, Restore and Theme."""
        key = (self.entries_version, len(self.entries))
        if self.title_twin_key != key:
            try:
                self.title_twin_map = build_title_twins(self.entries)
            except Exception as exc:
                log.warning("🎵 Title twins unavailable: %s", exc)
                self.title_twin_map = {}
            self.title_twin_key = key
        return self.title_twin_map

    def entry_for(self, path: Path | str, cache: AudioCache | None = None, *,
                  require_file: bool = False) -> MusicEntry | None:
        """The library entry for `path`, or None.

        Exact match wins over a case-folded one (Windows paths reach us in
        whatever case the drag source spelled them). With a `cache`, a path the
        library doesn't know is rebuilt as an external entry — a track dragged in
        from Explorer or named by a foreign .m3u.

        `require_file` gates that rebuild on the file existing. It is NOT
        cosmetic: `make_external_entry` derives title, dance and bpm from the
        FILENAME and succeeds happily on a path that is gone. Restoring a session
        wants the gate (a deleted track should drop out, not come back as a
        phantom row); a drop or an .m3u import deliberately does not (the name is
        all we have, and it is enough to fill the slot)."""
        target = str(path)
        exact, ci = self._path_index()
        hit = exact.get(target) or ci.get(target.lower())
        if hit is not None:
            return hit
        if cache is None:
            return None
        if is_foreign_network(target):
            return None     # someone else's UNC/URL line: no SMB session for it
        p = Path(path)
        if require_file and not p.is_file():
            return None
        try:
            return self.make_external_entry(p, cache)
        except Exception as exc:
            log.debug("🎵 Could not build an external entry for %s: %s", path, exc)
            return None

    def by_dance(self, dance: str) -> list[MusicEntry]:
        """The entries of one dance, in library order. The suggester asks once per
        pick, so the split by dance is made once per `entries` (see `_path_index`)
        and the caller gets its own list."""
        key = (self.entries_version, len(self.entries))
        if self.by_dance_key != key:
            groups: dict[str, list[MusicEntry]] = {}
            for e in self.entries:
                if e.dance is not None:
                    groups.setdefault(e.dance, []).append(e)
            self.by_dance_map, self.by_dance_key = groups, key
        return list(self.by_dance_map.get(dance, ()))

    def restricted_to(self, entries: list[MusicEntry]) -> MusicLibrary:
        """A view of this library holding only `entries` — everything a pick is
        scored on (playlist popularity, finals/semi history, the class index)
        stays shared, only the candidate set shrinks.

        Lets a generator draw from a hand-picked pool (the open wishlists, an
        .m3u file) through the ordinary PlaylistSuggester: a dance the pool has
        no track for simply yields nothing, rather than quietly reaching back
        into the whole library.
        """
        view = copy.copy(self)
        view.entries = list(entries)
        return view

    def summary(self) -> dict[str, int]:
        counts: dict[str, int] = defaultdict(int)
        for e in self.entries:
            counts[e.dance or '?'] += 1
        return dict(counts)

    def other_genre_summary(self) -> dict[str, int]:
        """Count of undetected files grouped by their non-competition genre label."""
        counts: dict[str, int] = defaultdict(int)
        for e in self.entries:
            if e.dance is None and e.other_genre:
                counts[e.other_genre] += 1
        return dict(counts)