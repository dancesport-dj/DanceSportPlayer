"""Duplicate titles on a PlaylistTable: the same file, the same audio, the
same title or a near twin, found across the decks and asked about on a drop."""

import logging
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import wait as futures_wait
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import shiboken6
from PySide6.QtCore import (
    Qt,
    QTimer,
)
from PySide6.QtWidgets import (
    QApplication,
    QMessageBox,
    QProgressDialog,
)

from gui.common import BusyDialog
from gui.dialogs.drop_duplicates_dialog import (
    REMOVE_HELD,
    REMOVE_NEW,
    DropDuplicatesDialog,
    LateTwinsDialog,
)
from planner import i18n
from planner.models import (
    ALLOW_REPEAT,
    MusicEntry,
)
from planner.music import cache_writer, chroma_match
from planner.music.audio_cache import path_case_key
from planner.music.song_titles import song_title_key, song_title_keys
from planner.playlist.checks import title_cluster_map
from shared.audio.chromaprint import find_fpcalc, fingerprint_file
from shared.widgets import show_toast

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object


log = logging.getLogger("dancesport.gui.playlist_table")


@dataclass
class DupScope:
    """What one drop's duplicate check shares between its titles: the clusters of
    every title name in play, built once, the deck's planned entries, what each
    title was found to be (`memo`, by kind and path) and the word index over
    their Chromaprints, built on first use."""
    clusters: dict
    planned: list | None = None
    entries: list = field(default_factory=list)
    memo: dict = field(default_factory=dict)
    words: _WordIndex | None = None


class LazyDupIndex:
    """One re-roll's library index for `_exclude_with_dupes`, built by the
    first call that needs it: a re-roll that keeps nothing and may repeat
    its picks (PD) never walks the library (review W8)."""

    def __init__(self, build):
        self.build = build
        self.built = False
        self.index: tuple[dict, dict] | None = None

    def get(self) -> tuple[dict, dict] | None:
        if not self.built:
            self.index = self.build()
            self.built = True
        return self.index


class _WordIndex:
    """How many distinct Chromaprint words each pair of tracks shares. Two
    recordings with fewer than `chroma_match.MIN_SHARED` in common are not
    compared in full: the shortlist Check duplicates (`find_pairs`) uses.

    It pays the same price there: `is_same` scores bit errors and needs no
    identical word, so a copy that keeps none (one bit off in every word) is
    the same recording but is not found by a drop, while a single title with
    no index compares it in full. Real re-encodes keep most words identical."""

    def __init__(self, chromas: dict):
        self.slot = {k: i for i, k in enumerate(chromas)}
        self.uniq = [np.unique(np.asarray(c.words, dtype=np.uint32)) for c in chromas.values()]
        vals = np.concatenate(self.uniq) if self.uniq else np.empty(0, dtype=np.uint32)
        track = np.repeat(np.arange(len(self.uniq)), [len(u) for u in self.uniq])
        order = np.argsort(vals, kind="stable")
        self.vals, self.track = vals[order], track[order]
        self.counts: dict = {}

    def shared(self, key) -> np.ndarray | None:
        """The shared-word count of `key`'s track with each slot, or None when
        `key` is not indexed."""
        i = self.slot.get(key)
        if i is None:
            return None
        if i not in self.counts:
            u = self.uniq[i]
            lo = np.searchsorted(self.vals, u, "left")
            n = np.searchsorted(self.vals, u, "right") - lo
            at = np.repeat(lo - (np.cumsum(n) - n), n) + np.arange(n.sum())
            self.counts[i] = np.bincount(self.track[at], minlength=len(self.uniq))
        return self.counts[i]


class _CheckProgress:
    """The bar of a duplicate check that runs long: up after `after` seconds, with
    a Cancel button, repainted at most every 80 ms. `step` is False once cancelled."""

    def __init__(self, parent, total: int, after: float):
        self.parent, self.total, self.after = parent, total, after
        self.dlg = None
        self.cancelled = False
        self.t0 = self.last = time.monotonic()

    def step(self, done: int, detail: str) -> bool:
        now = time.monotonic()
        if self.dlg is None:
            # Nothing to report to on the last title: it would open and close at once.
            if done >= self.total or now - self.t0 < self.after:
                return True
            self.dlg = BusyDialog(
                self.parent,
                i18n.t("🔎  Checking %s tracks for duplicates…") % f"{self.total:,}",
                cancelable=True)
            self.dlg.cancel_requested.connect(self._cancel)
            self.dlg.show_after(0)
            self.last = 0.0
        if now - self.last >= 0.08:
            self.last = now
            self.dlg.set_progress(done, self.total, detail,
                                   (now - self.t0) / done * (self.total - done))
            QApplication.processEvents()
        return not self.cancelled

    def _cancel(self):
        self.cancelled = True

    def finish(self):
        if self.dlg is not None:
            self.dlg.finish()


class _ComparingProgress:
    """The 🎼 Comparing recordings bar of a drop: up once the reading has run
    `after` seconds, with a Cancel button, repainted at most every 80 ms. `tick`
    is False once cancelled."""

    def __init__(self, parent, after: float):
        self.parent, self.after = parent, after
        self.dlg = None
        self.cancelled = False
        self.t0 = time.monotonic()
        self.last = 0.0

    def tick(self, done: int, total: int) -> bool:
        now = time.monotonic()
        if self.dlg is None:
            if now - self.t0 < self.after:
                return True
            self.dlg = QProgressDialog(i18n.t("🎼  Comparing recordings…"),
                                       i18n.t("Cancel"), 0, total, self.parent)
            self.dlg.setWindowTitle(i18n.t("Comparing recordings"))
            self.dlg.setWindowModality(Qt.WindowModality.WindowModal)
            self.dlg.setMinimumDuration(0)
            self.dlg.show()
        if now - self.last >= 0.08:
            self.last = now
            self.dlg.setMaximum(total)
            self.dlg.setValue(done)
            QApplication.processEvents()
        self.cancelled = self.dlg.wasCanceled()
        return not self.cancelled

    def finish(self):
        if self.dlg is not None:
            self.dlg.close()


class TableDupesMixin(PlaylistTableHost):
    """Duplicates on a PlaylistTable, found and asked about."""

    def _entry_fingerprint(self, entry: MusicEntry | None) -> str | None:
        """Content fingerprint of a track — identical audio shares one fingerprint even
        after a rename / re-encode. In-memory cache only, never reads the file (see
        `_audio_keys` for the on-demand identity). None when unknown."""
        if entry is None or not getattr(entry, "path", None) or self.cache is None:
            return None
        try:
            return self.cache.known_fingerprint(Path(entry.path))
        except Exception:
            return None

    @staticmethod
    def _same_path(a: str | None, b: str | None) -> bool:
        """True if two file paths point at the same file, ignoring case and separator
        style (Windows paths from an imported .m3u often differ from the library's)."""
        if not a or not b:
            return False
        return str(Path(a)).lower() == str(Path(b)).lower()

    def _dup_keys(self, entry: MusicEntry | None):
        """(filename_lower, content_fingerprint) identifying a song for dedup — the
        same notion of 'same song' as _find_duplicate. Either part may be None."""
        p = getattr(entry, "path", None) if entry else None
        if not p:
            return (None, None)
        return (Path(str(p)).name.lower(), self._entry_fingerprint(entry))

    def _exclude_with_dupes(self, entries, index=None) -> set:
        """Re-roll exclusion set: every given track's path PLUS any LIBRARY track that
        is the same song (same filename or content fingerprint). Without this a re-roll
        could return a COPY of a song already planned here — a duplicate that lives under
        a different path, which the picker's path-only filter would not catch.
        `index` is a re-roll's `LazyDupIndex`, shared by all its picks and
        built on the first call that needs it; without one the library is
        indexed for this call."""
        entries = [e for e in entries if e is not None and getattr(e, "path", None)]
        excl = {str(e.path) for e in entries}
        if not entries:
            return excl
        built = index.get() if index is not None else self._library_dup_index()
        if built is None:
            return excl
        by_name, by_fp = built
        for e in entries:
            n, fp = self._dup_keys(e)
            if n:
                excl |= by_name.get(n, set())
            if fp:
                excl |= by_fp.get(fp, set())
        return excl

    def _library_dup_index(self) -> tuple[dict, dict] | None:
        """The library's paths by file name and by content fingerprint, for
        `_exclude_with_dupes`; None without a library."""
        lib = self.suggester.lib if self.suggester else None
        if lib is None:
            return None
        by_name: dict[str, set[str]] = {}
        by_fp: dict[str, set[str]] = {}
        for e in lib.entries:
            ep = getattr(e, "path", None)
            if not ep:
                continue
            n, fp = self._dup_keys(e)
            if n:
                by_name.setdefault(n, set()).add(str(ep))
            if fp:
                by_fp.setdefault(fp, set()).add(str(ep))
        return by_name, by_fp

    def _audio_keys(self, entry: MusicEntry | None) -> set | frozenset:
        """Everything that names this track's AUDIO: the path (case and separators
        folded), the content fingerprint and the tag-free audio fingerprint. Two
        tracks sharing any of them are the same recording — the copy on another
        drive shares the content fingerprint, a copy whose tags were edited still
        shares the audio one. Hashed on demand when the DB doesn't know the file
        yet. Path only while there is no cache. Once per path in a drop."""
        p = getattr(entry, "path", None) if entry is not None else None
        if not p:
            return set()
        return self._scoped("audio", entry, lambda: frozenset(self._read_audio_keys(p)))

    def _scoped(self, kind, entry, make):
        """`make()` for `entry`, worked out once per path while a drop's check
        runs (`_dup_check`) and afresh outside one."""
        scope = self.dup_scope
        p = getattr(entry, "path", None) if entry is not None else None
        if scope is None or not p:
            return make()
        key = (kind, str(p))
        if key not in scope.memo:
            scope.memo[key] = make()
        return scope.memo[key]

    def _read_audio_keys(self, p) -> set:
        keys = {("p", str(Path(p)).lower())}
        if self.cache is None:
            return keys
        try:
            fp = self.cache.fingerprint(Path(p))
            if fp:
                keys.add(("f", fp))
                afp = self.cache.audio_fingerprint(Path(p))
                if afp:
                    keys.add(("a", afp))
        except Exception as exc:
            log.debug("🔑 No fingerprint for %s: %s", p, exc)
        return keys

    def _prime_chroma(self, entries) -> list[Path]:
        """Read the Chromaprint of every track in `entries` that has none yet, so
        a drop can tell a cut or re-encoded copy from a different song. Silent:
        no question, only a progress bar once it has run `DROP_PROGRESS_AFTER`
        seconds, however few files (one fpcalc takes 0.2-0.6 s, a sleeping disk
        more). Its Cancel skips the comparison, not the drop. Nothing happens
        without fpcalc or a cache; a file fpcalc cannot read is left out.

        In the main window the drop does not wait for fpcalc: the paths still
        to read are returned, for `_check_recordings_later`, and the check
        before the drop uses the Chromaprints on record. [] otherwise."""
        fpcalc = find_fpcalc()
        if fpcalc is None or self.cache is None:
            return []
        bar = _ComparingProgress(self, self.DROP_PROGRESS_AFTER)
        try:
            todo = self._unprimed(entries, bar)
            if not todo or bar.cancelled:
                return []
            if self.host.can_read_chroma_later():
                return todo
            self._fingerprint_all(fpcalc, todo, bar)
            return []
        finally:
            bar.finish()

    def _unprimed(self, entries, bar: _ComparingProgress) -> list[Path]:
        """The paths of `entries` with no usable Chromaprint on record (a stat
        each), each path once. The record is read once for all of them; its
        keys leave out an empty or cut-off blob, which still needs fpcalc."""
        todo: list[Path] = []
        cache = self.cache
        if cache is None:   # the caller already returned without a cache
            return todo
        seen: set[Path] = set()
        try:
            primed = cache.chroma_keys()
        except Exception as exc:
            log.debug("🎼 No Chromaprint record to look in: %s", exc)
            primed = set()
        for e in entries:
            p = getattr(e, "path", None)
            if not p or Path(p) in seen:
                continue
            seen.add(Path(p))
            try:
                if cache.fingerprint(Path(p)) not in primed:
                    todo.append(Path(p))
            except Exception as exc:
                log.debug("🎼 No Chromaprint lookup for %s: %s", p, exc)
            if not bar.tick(0, 0):
                break
        return todo

    def _fingerprint_all(self, fpcalc: str, todo: list[Path],
                         bar: _ComparingProgress) -> None:
        """fpcalc over `todo`, four at a time, the results put on record. Waits
        in short slices so the bar can come up and Cancel be pressed while a
        file is still read; a cancelled run leaves the running ones behind."""
        cache = self.cache
        if cache is None:   # the caller already returned without a cache
            return
        pool = ThreadPoolExecutor(max_workers=4)
        try:
            futures = [pool.submit(fingerprint_file, fpcalc, p) for p in todo]
            for i, (p, fut) in enumerate(zip(todo, futures, strict=True)):
                while not fut.done():
                    if not bar.tick(i, len(todo)):
                        return
                    futures_wait([fut], timeout=0.05)
                got = fut.result()
                if got is not None:
                    cache.put_chroma(p, got.words, got.duration)
            # The puts wait in the cache writer's queue; the comparison reads
            # them from the database. Waited for in slices, like fpcalc.
            while not cache_writer.CACHE_WRITER.flush(0.05):
                if not bar.tick(len(todo), len(todo)):
                    return
        finally:
            pool.shutdown(wait=not bar.cancelled, cancel_futures=True)

    def _chroma_twin(self, entry: MusicEntry | None, entries) -> MusicEntry | None:
        """The first of `entries` that is the same recording as `entry` by
        Chromaprint (a cut, a re-encode), or None. Stored fingerprints only, no
        disk access: `_prime_chroma` fills them. A different known dance is
        never a twin."""
        mine = self._chroma_of(entry)
        if mine is None:
            return None
        dance = getattr(entry, "dance", None) or ""
        shared, slot = self._shared_words(entry)
        for e in entries:
            other_dance = getattr(e, "dance", None) or ""
            if e is entry or (dance and other_dance and dance != other_dance):
                continue
            j = slot.get(str(getattr(e, "path", "")))
            if j is not None and shared[j] < chroma_match.MIN_SHARED:
                continue                    # off the shortlist (see _WordIndex)
            other = self._chroma_of(e)
            if other is not None and chroma_match.is_same(
                    chroma_match.compare(mine.words, other.words)):
                return e
        return None

    def _shared_words(self, entry) -> tuple:
        """(shared-word counts of `entry` with each indexed track, {path: slot})
        inside a drop's check; (None, {}) outside one or for a track the drop's
        index does not hold, so every candidate is compared in full."""
        scope = self.dup_scope
        if scope is None:
            return None, {}
        if scope.words is None:
            chromas = {}
            for e in scope.entries:
                c = self._chroma_of(e)
                if c is not None and len(c.words):
                    chromas.setdefault(str(e.path), c)
            scope.words = _WordIndex(chromas)
        shared = scope.words.shared(str(getattr(entry, "path", "")))
        return (None, {}) if shared is None else (shared, scope.words.slot)

    def _chroma_of(self, entry: MusicEntry | None):
        p = getattr(entry, "path", None) if entry is not None else None
        if not p or self.cache is None:
            return None
        return self._scoped("chroma", entry, lambda: self._read_chroma(p))

    def _read_chroma(self, p):
        if self.cache is None:
            return None
        try:
            return self.cache.get_chroma(Path(p), touch_disk=False)
        except Exception as exc:
            log.debug("🎼 No Chromaprint for %s: %s", p, exc)
            return None

    @staticmethod
    def _title_key(entry: MusicEntry | None) -> tuple | None:
        """(dance, cleaned title) — the song a file holds, going by its name (track
        number, tempo tag, a '_cut' marker stripped: `_song_title_key`). A tournament
        cut or a re-encode shares no byte with the original, only this. Compare two
        with `_same_title`. None when the name leaves no title."""
        p = getattr(entry, "path", None) if entry is not None else None
        if not p:
            return None
        key = song_title_key(str(p))
        if not key:
            return None
        return ((getattr(entry, "dance", None) or "").upper(), key)

    @staticmethod
    def _same_title(a: tuple | None, b: tuple | None) -> bool:
        """Two `_title_key`s name one song: the same title in the same dance — the
        dance keeps 'Candela' the Cha Cha apart from 'Candela' the Rumba. A file with
        no known dance (no code in its name, not in the library) matches any."""
        if a is None or b is None or a[1] != b[1]:
            return False
        return not a[0] or not b[0] or a[0] == b[0]

    def _holds_same_audio(self, entry: MusicEntry | None, entries) -> MusicEntry | None:
        """The first of `entries` that is the same recording as `entry`, or None."""
        keys = self._audio_keys(entry)
        if not keys:
            return None
        for e in entries:
            if e is not None and keys & self._audio_keys(e):
                return e
        return None

    def _duplicate_rows(self) -> list[tuple[int, int, bool]]:
        """(row, row of the first occurrence, same_audio) for every track that
        repeats one above it. `same_audio` True: the first row carrying that very
        audio. `same_audio` False: the first file of the same title (`_title_key`),
        a cut or a re-encode. ALLOW_REPEAT dances (PD) may come round again,
        except in a wishlist."""
        first_row: dict = {}
        titles: dict = {}               # cleaned title -> [(title key, first row)]
        out = []
        for r, m in self.row_meta.numbered():
            e = m.entry
            if not self.flat_mode and (getattr(e, "dance", None) or "") in ALLOW_REPEAT:
                continue
            audio = self._audio_keys(e)
            title = self._title_key(e)
            first = next((first_row[k] for k in audio if k in first_row), None)
            same_audio = first is not None
            if first is None and title is not None:
                first = next((row for held, row in titles.get(title[1], ())
                              if self._same_title(title, held)), None)
            if first is not None:
                out.append((r, first, same_audio))
            origin = r if first is None else first
            for k in audio:              # a copy of this very file points here, not at the title
                first_row.setdefault(k, first if same_audio else r)
            if title is not None:
                titles.setdefault(title[1], []).append((title, origin))
        return out

    def _find_duplicate(self, entry: MusicEntry):
        """Detect whether `entry` duplicates something already in the deck:
          • 'hard' — the SAME audio (path, content or audio fingerprint, see
            `_audio_keys`) → a sure duplicate, incl. a copy on another drive and a
            renamed / re-tagged one; skip automatically.
          • 'soft' — only the FILENAME or the title (`_title_key`, e.g. a '_cut'
            edit) matches, the audio differs → maybe a duplicate, so the caller
            asks the user.
        Returns ('hard'|'soft', existing_entry) or None. PD/ALLOW_REPEAT may repeat → None."""
        if getattr(entry, "dance", None) in ALLOW_REPEAT:
            return None
        p = str(entry.path) if getattr(entry, "path", None) else None
        if not p:
            return None
        scope = self.dup_scope
        planned = (scope.planned if scope is not None and scope.planned is not None
                   else [e for e in self.iter_planned_entries() if getattr(e, "path", None)])
        same = self._holds_same_audio(entry, planned)
        if same is not None:
            return ("hard", same)
        twin = self._soft_twin(entry, planned)
        return ("soft", twin) if twin is not None else None

    def _soft_twin(self, entry: MusicEntry, entries) -> MusicEntry | None:
        """The first of `entries` that carries `entry`'s file name or title, or
        that Chromaprint says is the same recording (a cut, a re-encode). Not the
        same audio file: that is `_holds_same_audio`."""
        hit = self._named_twin(entry, entries)
        return hit if hit is not None else self._chroma_twin(entry, entries)

    def _named_twin(self, entry: MusicEntry, entries) -> MusicEntry | None:
        """The first of `entries` that carries `entry`'s file name or title, or
        a title the Check duplicates rule clusters with it."""
        def name_of(e):
            return self._scoped("name", e, lambda: Path(str(e.path)).name.lower())

        def title_of(e):                    # the key holds the dance: a drop may set it
            return self._scoped(("title", getattr(e, "dance", None)), e,
                                lambda: self._title_key(e))
        fname = name_of(entry)
        title = title_of(entry)
        hit = next((e for e in entries
                    if name_of(e) == fname or self._same_title(title, title_of(e))), None)
        return hit if hit is not None else self._similar_title_twin(entry, entries)

    def _similar_title_twin(self, entry: MusicEntry, entries) -> MusicEntry | None:
        """The first of `entries` whose title names the same song as `entry`'s by
        the Check duplicates rule (similar titles cluster: 'Friends and Lovers'
        and 'Friends and Lovers Cut Version'), in a dance that does not conflict."""
        mine = self._title_keys(entry)
        if not mine:
            return None
        dance = getattr(entry, "dance", None) or ""
        cands = [(e, self._title_keys(e)) for e in entries
                 if e is not entry and getattr(e, "path", None)
                 and not (dance and getattr(e, "dance", None)
                          and dance != e.dance)]
        scope = self.dup_scope
        if scope is not None and all(k in scope.clusters for k in mine):
            # The drop's clusters hold every title in play, so a title that shares
            # none with `entry` cannot be its twin: only the few that do are
            # clustered afresh below (the answer is the same, the work is not).
            near = {scope.clusters[k] for k in mine}
            cands = [(e, ks) for e, ks in cands
                     if any(k not in scope.clusters or scope.clusters[k] in near for k in ks)]
            if not cands:
                return None
        cmap = title_cluster_map(list(mine) + [k for _e, ks in cands for k in ks])
        wanted = {cmap[k] for k in mine}
        return next((e for e, ks in cands if wanted & {cmap[k] for k in ks}), None)

    def _title_keys(self, entry: MusicEntry):
        return self._scoped("title keys", entry, lambda: song_title_keys(str(entry.path)))

    @contextmanager
    def _dup_check(self, entries, held, planned: list | None = None):
        """One drop's duplicate check shares its title clusters, built once over
        the dropped and the held titles, and what it found out about each title
        (`DupScope`): looked at once per drop, not once per pair."""
        scope = DupScope({}, planned, [e for e in (*entries, *held, *(planned or ()))
                                        if e is not None and getattr(e, "path", None)])
        self.dup_scope = scope
        try:
            scope.clusters = title_cluster_map(
                [k for e in (*entries, *held) if getattr(e, "path", None)
                 for k in self._title_keys(e)])
            yield
        finally:
            self.dup_scope = None

    def _drop_dup_pairs(self, new_entries, held) -> list[tuple] | None:
        """(dropped entry, entry the list holds, same_audio) for every dropped
        title `held` has already: the same audio, or the same name / title /
        recording (`_soft_twin`, Chromaprints read silently first). A bar with
        a Cancel button reports a long check; None when cancelled."""
        held = [e for e in held if e is not None and getattr(e, "path", None)]
        if not held:
            return []   # an empty list holds nothing to be a twin of
        later = self._prime_chroma(list(new_entries) + held)
        todo = [e for e in new_entries if getattr(e, "path", None)]
        progress = _CheckProgress(self.host.dialog_parent(), len(todo),
                                  self.DROP_PROGRESS_AFTER)
        out = []
        try:
            with self._dup_check(todo, held):
                for i, ent in enumerate(todo, 1):
                    if not progress.step(i, Path(str(ent.path)).name):
                        return None
                    same = self._holds_same_audio(ent, held)
                    if same is not None:
                        out.append((ent, same, True))
                        continue
                    twin = self._soft_twin(ent, held)
                    if twin is not None:
                        out.append((ent, twin, False))
        finally:
            progress.finish()
        if later:
            self._check_recordings_later(todo, later)
        return out

    # How long the late check waits for a drop to land: a background read can
    # end while the drop's own bars and questions are still up.
    LATE_CHECK_TRIES = 10
    LATE_CHECK_WAIT_MS = 300

    def _check_recordings_later(self, dropped, later: list[Path]) -> None:
        """The drop went in without the Chromaprints of `later`: read them in
        the background, then report each dropped title that is a recording
        the list held already (a cut, a re-encode under another name)."""
        dropped_paths = [str(e.path) for e in dropped if getattr(e, "path", None)]
        fresh = {path_case_key(p) for p in later}

        def done():
            if shiboken6.isValid(self):
                self._report_late_twins(dropped_paths, fresh, self.LATE_CHECK_TRIES)
        self.host.read_chroma_later(later, done)

    def _report_late_twins(self, dropped_paths: list[str], fresh: set, tries: int) -> None:
        """Compare once the drop has landed and no question is open; the list
        is read as it is now, so rows moved or removed meanwhile do not count."""
        landed = {path_case_key(p) for p in dropped_paths}
        entries = [e for e in self._iter_deck_entries() if getattr(e, "path", None)]
        here = [e for e in entries if path_case_key(e.path) in landed]
        waiting = QApplication.activeModalWidget() is not None
        if waiting or (not here and tries > 0):
            QTimer.singleShot(self.LATE_CHECK_WAIT_MS, self, lambda: self._report_late_twins(
                dropped_paths, fresh, tries if waiting else tries - 1))
            return
        held = [e for e in entries if path_case_key(e.path) not in landed]
        pairs = self._late_twins(here, held, fresh)
        if pairs:
            self._offer_late_twins(pairs)

    def _late_twins(self, dropped: list, held: list, fresh: set) -> list[tuple]:
        """(dropped, held, False) for each dropped title that only its
        Chromaprint shows the list holds. A name or title twin was asked about
        at the drop already, an exact copy too; neither is asked again."""
        out = []
        with self._dup_check(dropped, held):
            for ent in dropped:
                new_read = path_case_key(ent.path) in fresh
                cands = [h for h in held if new_read or path_case_key(h.path) in fresh]
                twin = self._chroma_twin(ent, cands)
                if (twin is None or self._named_twin(ent, [twin]) is not None
                        or self._holds_same_audio(ent, [twin]) is not None):
                    continue
                out.append((ent, twin, False))
        return out

    def _offer_late_twins(self, pairs: list) -> None:
        """Ask without taking the keyboard: the music may be playing, and the
        deck keeps Enter and Space."""
        log.info("🎼 Same recording found after a drop\n"
                 "pairs: %d\n"
                 "first: %s", len(pairs), Path(str(pairs[0][0].path)).name)
        dlg = LateTwinsDialog(self.host.dialog_parent() or self, pairs)
        dlg.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dlg.accepted.connect(lambda: self._apply_late_twins(pairs, dlg.choices()))
        dlg.show()

    def _apply_late_twins(self, pairs: list, choices: list[str]) -> None:
        """Take out the title each answer names, found by its file now. The one
        on the air stays: the music went on while the window was open."""
        gone = {path_case_key((ent if c == REMOVE_NEW else held).path)
                for (ent, held, _same), c in zip(pairs, choices, strict=True)
                if c in (REMOVE_NEW, REMOVE_HELD)}
        rows = []
        for r, m in self.row_meta.numbered():
            key = path_case_key(m.entry.path) if m.entry is not None else None
            if key in gone:
                gone.discard(key)
                if not self.keep_on_air(m.entry):
                    rows.append(r)
        if not rows or not self.drop_title_rows(rows):
            return
        log.info("🗑 Same recording removed\n"
                 "titles: %d", len(rows))
        show_toast(self, (i18n.t("🗑  Removed %d title of the same recording") if len(rows) == 1
                          else i18n.t("🗑  Removed %d titles of the same recording")) % len(rows))

    def _ask_drop_duplicates(self, pairs: list) -> list[str] | None:
        """Ask, before anything is added: Replace / Keep both / Skip for each pair.
        The answers in order, or None when cancelled (the drop is dropped). One
        title alone gets the Replace / Keep both / Keep existing box, several the dialog."""
        if not pairs:
            return []
        if len(pairs) == 1:
            return [self._ask_soft_duplicate(pairs[0][0], pairs[0][1], offer_both=True)]
        dlg = DropDuplicatesDialog(self.host.dialog_parent() or self, pairs)
        accepted = dlg.exec() == DropDuplicatesDialog.DialogCode.Accepted
        dlg.deleteLater()
        if not accepted:
            return None
        return dlg.choices()

    def _ask_soft_duplicate(self, entry: MusicEntry, existing: MusicEntry,
                            offer_both: bool = False) -> str:
        """A track whose FILENAME or title matches one already in the deck but is a
        DIFFERENT file (path + fingerprint differ) — ask the user to replace the existing
        track or keep it. Returns 'replace' or 'skip' ('add' with `offer_both`)."""
        fname = Path(str(entry.path)).name if getattr(entry, "path", None) else (entry.title or "this track")
        held = Path(str(existing.path)).name if getattr(existing, "path", None) else ""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle("Possible duplicate")
        if not held or held.lower() == fname.lower():
            box.setText(i18n.t("A track named “%s” is already in this playlist,\n"
                               "but it’s a different file.") % fname)
        else:
            box.setText(i18n.t("“%s” is already in this playlist —\n"
                               "“%s” looks like the same title in another file.") % (held, fname))
        box.setInformativeText("Replace the existing track with this one?")
        repl_btn = box.addButton("Replace", QMessageBox.ButtonRole.AcceptRole)
        both_btn = (box.addButton(i18n.t("Keep both"), QMessageBox.ButtonRole.AcceptRole)
                    if offer_both else None)
        skip_btn = box.addButton("Keep existing", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(skip_btn)
        box.exec()
        clicked = box.clickedButton()
        if clicked is repl_btn:
            return "replace"
        return "add" if both_btn is not None and clicked is both_btn else "skip"

    def _iter_deck_entries(self):
        """Every track this deck is holding, however it holds them.

        `iter_planned_entries` reads the GRID, and a deck in free order (or a
        theme list, or the warm-up panel) has none — its tracks live in the rows
        themselves. Anything asking "is this title in that deck?" has to look
        where the deck actually keeps it, or a drag out of a free deck finds
        nothing and never becomes a move."""
        if self.playlist is None:
            for m in self.row_meta:
                if m and m.entry is not None:
                    yield m.entry
            return
        yield from self.iter_planned_entries()

    def _rows_held_here(self, src, rows) -> list[int]:
        """The rows of `src` whose audio this list holds: what a drag from
        `src` really put here. Only those may leave the source; a title the
        drop skipped stays where it was. The keys are read once per drag, not
        once per row: 400 rows took 33 s."""
        held: set = set()
        for d in self._iter_deck_entries():
            held |= self._audio_keys(d)
        out = []
        for r in rows:
            m = src.row_meta[r] if 0 <= r < len(src.row_meta) else None
            if m and m.entry is not None and self._audio_keys(m.entry) & held:
                out.append(r)
        return out

    def _contains_path_or_fp(self, entry: MusicEntry | None) -> bool:
        """True if this deck already holds `entry` — the same audio by path or
        fingerprint (so a renamed copy still counts). Unlike `_find_duplicate` this
        ignores ALLOW_REPEAT, so it can drive a wishlist→deck MOVE even for PD."""
        return self._holds_same_audio(entry, self._iter_deck_entries()) is not None

    def _entry_keys(self, entry: MusicEntry | None) -> set:
        """Identity keys (path and/or content fingerprint) for one track, for set
        membership tests against `_planned_keys`."""
        keys = set()
        if entry is not None and getattr(entry, "path", None):
            keys.add(("p", str(entry.path)))
            fp = self._entry_fingerprint(entry)
            if fp is not None:
                keys.add(("f", fp))
        return keys

    def _planned_keys(self) -> set:
        """Identity keys of every track currently planned in this deck — snapshotted
        before a drop so the move-out can tell a track this drop newly added from one
        that was already there."""
        keys = set()
        for e in self._iter_deck_entries():
            keys |= self._entry_keys(e)
        return keys

    def _ask_deck_duplicates(self, entries: list, skip_first: bool):
        """{id(dropped): (answer, entry the deck holds)} for the dropped titles the
        deck plans already, asked once; None when cancelled. One exact copy is not
        asked: it is skipped quietly. `skip_first`: the first title replaces a slot
        (Ctrl + drop) and has its own guard."""
        pairs = []
        planned = [e for e in self.iter_planned_entries() if getattr(e, "path", None)]
        progress = _CheckProgress(self.host.dialog_parent(), len(entries),
                                  self.DROP_PROGRESS_AFTER)
        try:
            with self._dup_check(entries, planned, planned):
                for i, ent in enumerate(entries):
                    if not progress.step(i + 1, Path(str(getattr(ent, "path", "") or "")).name):
                        return None
                    dance = self._drop_dance(ent)
                    if (i == 0 and skip_first) or not dance:
                        continue
                    dup = self._find_duplicate(ent)
                    if dup is not None:
                        pairs.append((ent, dup[1], dup[0] == "hard"))
        finally:
            progress.finish()
        if len(entries) == 1 and pairs and pairs[0][2]:
            pairs = []
        answers = self._ask_drop_duplicates(pairs)
        if answers is None:
            return None
        return {id(p[0]): (a, p[1]) for p, a in zip(pairs, answers, strict=True)}
