"""The analysis run of AudioCache: working out the features of every file
that has none yet, in steps that commit and free memory as they go.

Split off planner.music.audio_cache as a mixin of AudioCache.
"""
import gc
import logging
import time
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from planner.config import audio_db_file, player_build
from planner.music.analysis import (
    HAS_LIBROSA,
    PROBE_NO_BACKEND,
    AnalysisCancelled,
    AudioFeatures,
    analyze_file,
    probe_decode_backend_any,
    release_free_heap,
    tempo_prior,
)
from planner.music.check_progress import reporting_check

if TYPE_CHECKING:
    from planner.models import MusicEntry

log = logging.getLogger("dancesport.db")


class AnalysisRunMixin:
    """Analyse the files without features, in committed steps."""

    # A first run over a big repo analyses tens of thousands of files. As one
    # uninterrupted loop that is where memory goes wrong: a 50k-file run on macOS
    # climbed to ~80 GB and filled the disk with swap. So the loop runs in steps —
    # after every BATCH_FILES files the results are committed and the memory those
    # files used is released (see `_finish_batch`), which caps the growth at one
    # step's worth instead of the whole library's.
    BATCH_FILES = 200
    BIG_LIBRARY = 5000   # from here the step plan is worth telling the user about

    if TYPE_CHECKING:
        def save(self) -> None: ...
        def fingerprint(self, path: Path) -> str | None: ...
        def get(self, path: Path, hash_if_missing: bool = True,
                mtime: int | None = None) -> AudioFeatures | None: ...
        def put(self, path: Path, feat: AudioFeatures) -> None: ...

    def analyze_missing(self, entries: list[MusicEntry],
                        interactive: bool = True) -> None:
        """Run librosa on files not yet in cache. Shows progress.

        interactive=False (GUI) applies cached features but never prompts and
        never analyzes here — the GUI runs analysis explicitly via its own
        AudioAnalyzer worker thread.
        """
        if not HAS_LIBROSA:
            if player_build():
                # The player ships without librosa on purpose: nothing to install.
                log.info("  ℹ️ Audio analysis is not part of the player build")
            else:
                log.warning("  ⚠️ librosa not installed – skipping audio analysis.\n"
                            "  Install: pip install librosa")
            for e in entries:
                e.features = None
            return

        # Apply already-cached features first
        for e in entries:
            e.features = self.get(e.path)

        # Collapse byte-identical duplicates: analyze each unique content once.
        to_do = [e for e in entries if e.features is None]
        unique: list[MusicEntry] = []
        seen_fp: set[str] = set()
        for e in to_do:
            fp = self.fingerprint(e.path)
            if fp is not None and fp in seen_fp:
                continue   # duplicate of a file we'll analyze; filled in the final pass
            if fp is not None:
                seen_fp.add(fp)
            unique.append(e)
        dups = len(to_do) - len(unique)
        if not unique:
            log.info("  🎵 Audio features: all %s files already cached.", len(entries))
            return

        eta_s = len(unique) * 0.8   # rough estimate
        eta_min = int(eta_s / 60)
        log.info("  🎵 Audio analysis needed for %s files %s(~%s min first run, "
                 "cached afterwards).",
                 len(unique),
                 f"({dups} duplicates share results) " if dups else "",
                 eta_min or '<1')
        if not interactive:
            log.info("  Analysis deferred (non-interactive load).")
            return
        proceed = input("  Run analysis now? [Y/n]: ").strip().lower()
        if proceed == 'n':
            log.info("  Skipping – similarity scoring disabled for this session.")
            return

        # Probe: try loading 2 seconds of the first file to detect missing backends early
        probe = next((e.path for e in unique), None)
        why = (probe_decode_backend_any([e.path for e in unique[:3]])
               if probe else None)
        if why == PROBE_NO_BACKEND:
            log.error("  ✗ MP3 decoding unavailable – ffmpeg is not installed or not on PATH.\n"
                      "    Install ffmpeg, then restart:\n"
                      "      Windows:  winget install Gyan.FFmpeg\n"
                      "      or download from  https://www.gyan.dev/ffmpeg/builds/\n"
                      "  Skipping audio analysis for this session.")
            return
        if why is not None:
            log.error("  ✗ Audio probe failed (%s) – see above. Skipping analysis.", why)
            return

        def cli_progress(i: int, total: int, errors: int, path: Path, eta: float) -> None:
            if i == 1 or i % 20 == 0 or i == total:
                rem_m, rem_s = divmod(int(max(eta, 0)), 60)
                log.info("  🎵 %s/%s done  (~%sm%02ds remaining)", i, total, rem_m, rem_s)

        ok, errors, _ = self.analyze_entries(entries, progress_cb=cli_progress)
        log.info("  💾 Cached %s audio analyses → %s%s",
                 ok, audio_db_file(),
                 f"  ({errors} files skipped)" if errors else "")

    def analyze_entries(
        self,
        entries: list[MusicEntry],
        progress_cb: Callable[[int, int, int, Path, float], None] | None = None,
        should_cancel: Callable[[], bool] | None = None,
        force: bool = False,
        on_error: Callable[[Path, Exception], None] | None = None,
        scan_cb: Callable[[int, int], None] | None = None,
    ) -> tuple[int, int, bool]:
        """Core analysis loop shared by the CLI (analyze_missing) and the GUI worker.

        Collapses byte-identical duplicates (one analysis per content fingerprint),
        analyzes each unique file, persists every 200 files, then fills duplicate
        entries from the now-cached vectors.

        force=True re-analyzes every file even if already cached and overwrites the
        stored row in place (put() is INSERT OR REPLACE) — used to roll a changed
        feature/tempo method across the whole library.

        progress_cb(done, total, errors, path, eta_seconds) is invoked after every
        file; should_cancel() is polled per file — when it fires, partial results
        are saved and the loop stops. on_error(path, exc) is handed every file that
        failed, so a caller can report WHY instead of only how many.
        scan_cb(checked, of) follows the duplicate check before the first file.
        Returns (ok, errors, cancelled).
        """
        to_do = list(entries) if force else [e for e in entries if e.features is None]
        unique: list[MusicEntry] = []
        seen_fp: set[str] = set()
        for e in reporting_check(to_do, scan_cb):
            if should_cancel is not None and should_cancel():
                self.save()
                return 0, 0, True
            fp = self.fingerprint(e.path)
            if fp is not None and fp in seen_fp:
                continue   # duplicate of a file we'll analyze; filled in the final pass
            if fp is not None:
                seen_fp.add(fp)
            unique.append(e)

        total = len(unique)
        errors = 0
        t0 = time.time()
        if total > self.BIG_LIBRARY:
            log.info("🎵 Large library — analysing in steps so memory stays flat\n"
                     "files: %s\n"
                     "step size: %s (saved and memory released after each)",
                     total, self.BATCH_FILES)
        for i, e in enumerate(unique, 1):
            if should_cancel is not None and should_cancel():
                self.save()
                return i - 1 - errors, errors, True
            try:
                feat = self._analyze_file(e.path, tempo_prior(e.dance, e.bpm),
                                          should_cancel=should_cancel)
                self.put(e.path, feat)
                e.features = feat
            except AnalysisCancelled:
                # Stopped inside this title: it is not counted, not an error.
                self.save()
                return i - 1 - errors, errors, True
            except Exception as exc:
                errors += 1
                log.error("  ✗ analysis failed: %s: %s", e.path.name, exc)
                if on_error is not None:
                    on_error(e.path, exc)
            if progress_cb is not None:
                elapsed = time.time() - t0
                rate = i / elapsed if elapsed > 0 else 0.0
                eta = (total - i) / rate if rate > 0 else -1.0
                progress_cb(i, total, errors, e.path, eta)
            if i % self.BATCH_FILES == 0:
                self._finish_batch()

        # Fill in the byte-identical duplicates from the now-cached vectors (and,
        # under force, refresh every entry's stale in-memory features too).
        for e in entries:
            if force or e.features is None:
                e.features = self.get(e.path)
        self._finish_batch()
        return total - errors, errors, False

    def _finish_batch(self) -> None:
        """Close one step of the analysis loop: persist it, then give its memory back.

        Committing here means a run that is interrupted — or an app that has to be
        restarted halfway through a huge library — keeps everything up to this
        point. The collect afterwards drops the reference cycles the audio stack
        leaves behind (each one still holding a decoded window), and
        `_release_free_heap` unmaps the pages those freed.
        """
        self.save()
        gc.collect()
        release_free_heap()

    # The analysis itself is planner.music.analysis; it stays reachable here
    # so callers and test fakes keep overriding one method.
    _analyze_file = staticmethod(analyze_file)
