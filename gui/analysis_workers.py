"""Background QThread workers that read the audio itself: librosa analysis
(AudioAnalyzer, BackgroundAnalyzer), the library passes (fingerprint,
silence, loudness, chroma, vocal share, Paso Doble highlight) and the deep
embedding index / rank / similar-to-file jobs.

Split off gui.workers, which keeps the scans, the database jobs and the
model calls. Pure logic + signals only, no widgets. The m4a/wma decode
fallback these jobs rely on is installed when gui.workers is imported.
"""
import itertools
import logging
import threading
import time
from collections import deque
from concurrent.futures import CancelledError, ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from planner import i18n
from planner.music.analysis import probe_decode_backend, probe_decode_backend_any
from planner.music.audio_cache import AudioCache
from planner.music.paths import is_foreign_network
from planner.system_info import lower_thread_priority, system_kept_awake
from shared.audio.audio_probes import detect_pd_highlights, detect_silences, measure_loudness
from shared.audio.chromaprint import fingerprint_file

log = logging.getLogger("dancesport.workers")


# A QThread runs on the platform's default stack unless told otherwise: 512 KiB
# on macOS. numba compiles librosa's kernels on whichever thread first touches
# them, and LLVM's arm64 code generator ran off the bottom of that stack (the
# Full .app's crash of 2026-11-04). Every thread that can reach librosa, numba
# or torch asks for what CPython gives its own threads on macOS. It is address
# space, not memory: only the pages the thread really uses get committed.
AUDIO_STACK_SIZE = 16 * 1024 * 1024


# ─────────────────────────────────────────────────────────────────────────────
# Audio Analyzer (background QThread)
# ─────────────────────────────────────────────────────────────────────────────
def _minutes_seconds(seconds: float) -> str:
    m, s = divmod(int(max(seconds, 0)), 60)
    return f"{m}m{s:02d}s"


class _RunLog:
    """What a long run over the library tells the log: that it started, a
    line every 5 % with the file and the time left, and how it ended. The
    busy dialog shows the same while it runs; the log keeps it afterwards."""

    def __init__(self, label: str):
        self.label = label
        self.step = -1
        self.t0 = time.monotonic()

    def start(self, files: int, of: int | None = None):
        if of is None:
            log.info("%s started\n"
                     "files: %d", self.label, files)
        else:
            log.info("%s started\n"
                     "files to do: %d\n"
                     "already done: %d", self.label, files, of - files)

    def progress(self, done: int, total: int, name: str, eta: float,
                 errors: int | None = None):
        step = done * 20 // total if total > 0 else 20
        if step <= self.step:
            return
        self.step = step
        extra = "" if errors is None else f"\nerrors: {errors}"
        if eta >= 0:
            extra += f"\nremaining: ~{_minutes_seconds(eta)}"
        log.info("%s %d%% (%d/%d)\n"
                 "file: %s%s", self.label, done * 100 // max(total, 1),
                 done, total, name, extra)

    def finish(self, ok: int, errors: int, skipped: int = 0,
               reasons: dict | None = None):
        extra = f"\nskipped: {skipped}" if skipped else ""
        extra += "".join(f"\n{why}: {n}" for why, n in (reasons or {}).items())
        log.info("%s finished\n"
                 "ok: %d\n"
                 "errors: %d\n"
                 "time: %s%s", self.label, ok, errors,
                 _minutes_seconds(time.monotonic() - self.t0), extra)

    def stopped(self, ok: int):
        log.info("⏹ %s stopped\n"
                 "ok so far: %d\n"
                 "time: %s", self.label, ok, _minutes_seconds(time.monotonic() - self.t0))


class AudioAnalyzer(QThread):
    """Runs librosa analysis on files missing from cache; emits per-file progress.

    Byte-identical duplicates are analyzed once (shared MFCC bucket), and the run
    can be cancelled cooperatively via cancel().
    """
    progress = Signal(int, int, int, str, float)  # (done, total, errors, name, eta_seconds)
    # NOT named `finished`: QThread already has a built-in `finished` signal and
    # shadowing it breaks native thread-lifecycle connections (e.g. deleteLater).
    done = Signal(int, int)             # (ok, errors)
    report = Signal(dict)               # {ok, errors, skipped, reasons}
    cancelled = Signal(int)             # (analyzed so far)
    error = Signal(str)                 # died outside the per-file try
    scanning = Signal(int, int)         # (checked, of) before the first file

    def __init__(self, cache: AudioCache, entries: list, parent=None, force: bool = False):
        super().__init__(parent)
        self.setStackSize(AUDIO_STACK_SIZE)
        self.cache = cache
        self.entries = entries
        self._cancel = False
        self.force = force

    def cancel(self):
        self._cancel = True

    def run(self):
        # A whole-library analysis runs for hours with nobody at the machine.
        with system_kept_awake("🎵 Audio features"):
            self._run_analysis()

    def _run_analysis(self):
        # Why files failed, and how many of those failures no retry could ever
        # fix: a track the library still lists but that is gone from disk is
        # reported as skipped, not as an error.
        reasons: dict[str, int] = {}
        skipped = 0

        def note(path: Path, exc: Exception):
            nonlocal skipped
            if is_foreign_network(path) or not path.exists():
                why = "not on disk any more"
                skipped += 1
            else:
                why = str(exc)[:120] or exc.__class__.__name__
            reasons[why] = reasons.get(why, 0) + 1

        runlog = _RunLog("🎵 Audio features")
        runlog.start(len(self.entries))

        def progress(done, total, errors, path, eta):
            self.progress.emit(done, total, errors, path.name, eta)
            runlog.progress(done, total, path.name, eta, errors)

        try:
            ok, errors, was_cancelled = self.cache.analyze_entries(
                self.entries,
                progress_cb=progress,
                should_cancel=lambda: self._cancel,
                force=self.force,
                on_error=note,
                scan_cb=self.scanning.emit)
        except Exception as exc:
            # The per-file try leaves the DB calls and the save outside: a
            # locked DB or a full disk ended the thread without `done`.
            log.exception("🎵 Audio features failed")
            self.error.emit(str(exc))
            return
        if was_cancelled:
            runlog.stopped(ok)
            self.cancelled.emit(ok)
        else:
            runlog.finish(ok, errors - skipped, skipped, reasons)
            self.report.emit({"ok": ok, "errors": errors - skipped,
                              "skipped": skipped, "reasons": reasons})
            self.done.emit(ok, errors - skipped)


class BackgroundAnalyzer(AudioAnalyzer):
    """🔬 The same analysis with nobody waiting for it: below the music in
    priority, and the decode probe the button does up front runs on this
    thread, because on the window's it would hold up whoever just came to
    start the music. A machine that cannot decode ends here, in the log."""

    def run(self):
        lower_thread_priority()
        probe = self.entries[0].path
        why = probe_decode_backend_any((e.path for e in self.entries[:3]),
                                       probe=probe_decode_backend)
        if why is not None:
            log.warning("🔬 Background analysis skipped\n"
                        "reason: %s\n"
                        "probe: %s", why, probe)
            return
        super().run()


def _kill_proc(proc):
    """Kill a probe subprocess if it is still up; one that just exited is fine."""
    try:
        if proc.poll() is None:
            proc.kill()
    except OSError:
        pass


class LibraryPass(QThread):
    """One measurement pass over a list of library tracks.

    A pass says two things about itself — `todo()`, the tracks that still need
    the measurement, and `measure(path)`, how one track is measured and stored.
    Everything around them lives here: the cooperative cancel, the save cadence,
    the live ETA, the error tally and the four signals the GUI wires up. That is
    what the four passes below had a copy of each, and a fix to one copy (the
    save-on-cancel, say) reached only the pass it was made in.

    Results are content-fingerprint-keyed by the cache, so byte-identical files
    share one measurement whichever pass wrote it.
    """
    progress = Signal(int, int, int, str, float)   # (done, total, errors, name, eta)
    done = Signal(int, int)                        # (measured, errors)
    # What the run ran into, for the closing report: counts plus {reason: files}.
    # Separate from `done` so the pipeline keeps one flow signal.
    report = Signal(dict)                          # {ok, errors, skipped, reasons}
    cancelled = Signal(int)                        # (measured so far)
    error = Signal(str)
    # How far `todo()` has looked: (checked, of). It stats every track before
    # the first one is measured, and on a big library that is minutes.
    scanning = Signal(int, int)

    save_every = 20
    scan_every = 50
    fail_hint = "the measurement failed, see the log"
    # How the pass is named in the log.
    label = "🔬 Library pass"
    # How many tracks may be measured side by side. 1 keeps the pass strictly
    # serial (`measure`); above that the pass must split itself into `compute`
    # (expensive, cache-free, runs in the pool) and `store` (writes, always on
    # this thread — SQLite keeps one writer and the save cadence is unchanged).
    # Measured 2026-09-18 over the 3859-track library, cold: one ffmpeg at a
    # time is 30 min with 15 of 16 cores idle, four is 7.5, eight is 5.0,
    # twelve is 4.2. Eight is where the curve flattens.
    workers = 1

    def __init__(self, cache: AudioCache, paths: list, parent=None):
        super().__init__(parent)
        self.setStackSize(AUDIO_STACK_SIZE)
        self.cache = cache
        self.paths = paths
        self._cancel = False
        self.pool = None
        # The probe subprocesses still decoding, so cancel() can kill them.
        self.procs = set()
        self.procs_lock = threading.Lock()

    def cancel(self):
        self._cancel = True
        pool = self.pool
        if pool is not None:
            # Drop what has not started.
            pool.shutdown(wait=False, cancel_futures=True)
        # And kill what is decoding: one ffmpeg pass over a long track takes
        # seconds, and `run` waits for every one of them before it returns.
        with self.procs_lock:
            procs = list(self.procs)
        for proc in procs:
            _kill_proc(proc)

    def adopt_proc(self, proc):
        """The `on_proc` hook of the probes: keep the Popen so cancel() can
        kill it mid-decode. Called from the pool threads."""
        with self.procs_lock:
            self.procs = {p for p in self.procs if p.poll() is None}
            self.procs.add(proc)
        if self._cancel:      # cancelled before the probe was even up
            _kill_proc(proc)

    def todo(self) -> list:
        """The subset of `paths` this pass still has work for. Walks
        `scanned()`, not `paths`, so the bar can say how far it got."""
        raise NotImplementedError

    def scanned(self):
        """`paths` one by one, with `scanning` every `scan_every` tracks.

        Mac 2026-12-06: "Build all caches" seemed frozen. Before the first
        track is measured, `todo()` looks every one of them up, a stat per
        file (10 s over 54k tracks on Windows, more on a USB stick), and the
        bar only pulsed. Stops at a cancel: the check is the slow part then."""
        total = len(self.paths)
        self.scanning.emit(0, total)
        for i, path in enumerate(self.paths, 1):
            if self._cancel:
                return
            yield path
            if i % self.scan_every == 0 and i < total:
                self.scanning.emit(i, total)
        if total:
            self.scanning.emit(total, total)

    def measure(self, path: Path) -> bool:
        """Measure one track and put it in the cache; False when it failed.

        The serial form, and still the whole of a pass that sets `workers = 1`.
        A parallel pass overrides `compute`/`store` instead and never gets here.
        """
        raise NotImplementedError

    def compute(self, path: Path):
        """The expensive half of the measurement, or None when it failed.

        Runs in a worker thread, possibly several at once, so it must touch
        nothing shared — above all not the cache, whose SQLite connection is
        thread-local. Only called when `workers` > 1."""
        raise NotImplementedError

    def store(self, path: Path, result) -> bool:
        """Put one computed result in the cache; False when it was no good.
        Always on the pass thread, one track at a time."""
        raise NotImplementedError

    def _measured(self, todo: list):
        """Yield (path, ok-flag-or-result) for each track, in the order of
        `todo`, measuring `workers` of them at a time.

        Order matters: progress, the ETA and the closing report all read as if
        the pass walked the list, and it does — only the decoding runs ahead.
        The window is bounded so a 4000-track pass does not submit 4000 jobs
        and lose the ability to stop."""
        if self.workers <= 1:
            for path in todo:
                # Before the measurement, not after: a cancelled serial pass has
                # always stopped without decoding one more track.
                if self._cancel:
                    return
                yield path, self.measure(path)
            return
        pool = ThreadPoolExecutor(max_workers=self.workers,
                                  thread_name_prefix="pass")
        self.pool = pool

        def submit(path) -> bool:
            # cancel() shuts the pool down from the GUI thread, and it may land
            # after `_cancel` was looked at: the refused submit is that cancel.
            try:
                pending.append((path, pool.submit(self.compute, path)))
            except RuntimeError:
                if not self._cancel:
                    raise
                return False
            return True

        try:
            pending = deque()
            nxt = iter(todo)
            # Keep one full window in flight ahead of what is being stored.
            for path in itertools.islice(nxt, self.workers * 2):
                if not submit(path):
                    return
            while pending:
                path, fut = pending.popleft()
                if self._cancel:
                    return
                try:
                    result = fut.result()
                except CancelledError:
                    return
                yield path, (self.store(path, result)
                             if result is not None else False)
                follow = next(nxt, None)
                if follow is not None and not self._cancel and not submit(follow):
                    return
        finally:
            self.pool = None
            # Wait for the decodes already running: a pass that has returned
            # must not leave ffmpeg or Demucs behind it (see `run`).
            pool.shutdown(wait=True, cancel_futures=True)

    def _failure(self, path: Path) -> tuple[bool, str]:
        """Why `measure` failed on `path`, and whether it counts as a failure.

        A file that is not on disk any more cannot be measured by any number of
        retries: it is reported as skipped, never as an error, so a library that
        still lists a deleted track does not colour a run that did everything it
        could do.
        """
        if is_foreign_network(path) or not path.exists():
            return False, "not on disk any more"
        return True, self.fail_hint

    def eta(self, done: int, total: int, elapsed: float) -> float:
        """Seconds left, -1 when unknown: every track takes as long as the
        average so far."""
        return (elapsed / done) * (total - done) if elapsed > 0 else -1.0

    def run(self):
        # A pass runs for hours with nobody touching the machine.
        with system_kept_awake(self.label):
            self._run_pass()

    def _run_pass(self):
        try:
            todo = self.todo()
            if self._cancel:      # during the check: measure nothing
                todo = []
            total = len(todo)
            runlog = _RunLog(self.label)
            runlog.start(total, of=len(self.paths))
            if total:
                # The check left the bar full ("3735 / 3735 (0 left)"), and the
                # first decode takes seconds: back to 0 of what is to measure.
                self.progress.emit(0, total, 0, todo[0].name, -1.0)
            ok = errors = skipped = 0
            reasons: dict[str, int] = {}
            t0 = time.monotonic()
            measured_all = self._measured(todo)
            # Closed before `cancelled` goes out, which waits for the decodes
            # still in flight: the signal frees the GUI to start the next pass,
            # and a pass that has returned is what quitting no longer waits for.
            with closing(measured_all):
                for i, (path, measured) in enumerate(measured_all, 1):
                    if self._cancel:
                        break
                    if measured:
                        ok += 1
                    else:
                        counts, why = self._failure(path)
                        reasons[why] = reasons.get(why, 0) + 1
                        if counts:
                            errors += 1
                        else:
                            skipped += 1
                    if i % self.save_every == 0:
                        self.cache.save()
                    eta = self.eta(i, total, time.monotonic() - t0)
                    self.progress.emit(i, total, errors, path.name, eta)
                    runlog.progress(i, total, path.name, eta, errors)
            if self._cancel:
                self.cache.save()
                runlog.stopped(ok)
                self.cancelled.emit(ok)
                return
            self.cache.save()
            runlog.finish(ok, errors, skipped, reasons)
            self.report.emit({"ok": ok, "errors": errors, "skipped": skipped,
                              "reasons": reasons})
            self.done.emit(ok, errors)
        except Exception as exc:
            log.exception("%s failed", self.label)
            self._save_after_error()
            self.error.emit(str(exc))

    def _save_after_error(self):
        """Keep what was measured before the error: up to `save_every` - 1
        tracks are not saved yet. The save may fail for the same reason."""
        try:
            self.cache.save()
        except Exception:
            log.exception("%s: saving after the error failed too", self.label)


class AudioFpAnalyzer(LibraryPass):
    """Records the tag-free audio fingerprint of every file that has none yet.

    Not a measurement but insurance: it is what lets a LATER mp3tag edit keep the
    track's analysis instead of orphaning it (AudioCache._reattach_retagged), and
    once the tag editor has written, the audio fingerprint of the file as it was
    can never be recovered. Two ~64 KB reads per track and no decoding, so this is
    by far the cheapest pass — and after one run it has nothing left to do.
    """
    save_every = 200
    label = "🔑 Audio fingerprints"
    fail_hint = "the file could not be read"
    # Stays serial, unlike the decoding passes: measured at 0.19 s per 120 cold
    # files, the whole library is ~6 s, and `ensure_audio_fp` interleaves its DB
    # reads with the file reads, so splitting it would mean restructuring
    # AudioCache to save four seconds.

    def todo(self) -> list:
        have = self.cache.audio_fp_keys()
        # An unhashed file has no known fingerprint yet → None, which is never in
        # `have`, so it is included and gets hashed here.
        return [p for p in self.scanned()
                if self.cache.known_fingerprint(p) not in have]

    def measure(self, path: Path) -> bool:
        """False only when the file itself cannot be read — one already on record
        is not a failure."""
        return self.cache.ensure_audio_fp(path) or self.cache.fingerprint(path) is not None


class SilenceAnalyzer(LibraryPass):
    """Probes the silent stretches of every file not yet in the silences table.

    Playback fills this table one track at a time (`SilenceWorker`); doing the
    whole library up front means no ffmpeg decode ever runs during a tournament,
    where it competes with the player for the same disk."""

    fail_hint = "ffmpeg could not read it"
    label = "🔇 Silence"

    def __init__(self, cache: AudioCache, paths: list, ffmpeg: str, parent=None):
        super().__init__(cache, paths, parent)
        self.ffmpeg = ffmpeg

    workers = 8

    def todo(self) -> list:
        return [p for p in self.scanned() if self.cache.get_silences(p) is None]

    def compute(self, path: Path):
        return detect_silences(self.ffmpeg, path, on_proc=self.adopt_proc)

    def store(self, path: Path, result) -> bool:
        self.cache.put_silences(path, result)
        return True


class LoudnessAnalyzer(LibraryPass):
    """Measures EBU R128 loudness for entries not yet in the loudness table."""

    fail_hint = "ffmpeg could not read it"
    label = "📊 Loudness"

    def __init__(self, cache: AudioCache, paths: list, ffmpeg: str, parent=None):
        super().__init__(cache, paths, parent)
        self.ffmpeg = ffmpeg

    workers = 8

    def todo(self) -> list:
        # A track measured before the true peak was read is measured again.
        return [p for p in self.scanned()
                if self.cache.get_lufs(p) is None or self.cache.get_tp(p) is None]

    def compute(self, path: Path):
        return measure_loudness(self.ffmpeg, path, on_proc=self.adopt_proc)

    def store(self, path: Path, result) -> bool:
        self.cache.put_lufs(path, *result)
        return True


class ChromaAnalyzer(LibraryPass):
    """Reads the Chromaprint (fpcalc) of every track that has none yet, so the
    duplicate check can find one recording under different files."""

    fail_hint = "fpcalc could not read it"
    label = "🎼 Chromaprint"
    workers = 4

    def __init__(self, cache: AudioCache, paths: list, fpcalc: str, parent=None):
        super().__init__(cache, paths, parent)
        self.fpcalc = fpcalc

    def todo(self) -> list:
        return [p for p in self.scanned() if self.cache.get_chroma(p) is None]

    def compute(self, path: Path):
        return fingerprint_file(self.fpcalc, path, on_proc=self.adopt_proc)

    def store(self, path: Path, result) -> bool:
        self.cache.put_chroma(path, result.words, result.duration)
        return True


class VocalShareAnalyzer(LibraryPass):
    """Measures the Demucs vocal-stem share for entries not yet in the vocals
    table (🎙️ Analyze vocals — needs the optional demucs install).

    Expensive (~7 s of CPU per track), so results are saved often and cancel
    loses nothing."""
    save_every = 5
    fail_hint = "the vocal separation failed, see the log"
    label = "🎙️ Vocal share"
    # Only two: torch already spreads one separation over the cores, so the
    # measured gain is 1.5× (7.6 s → 5.1 s per track), not 8×, and every
    # separation in flight holds its own tensors. The shared htdemucs model is
    # read-only during inference (see planner.music.vocals._get_demucs_model).
    workers = 2

    def todo(self) -> list:
        return [p for p in self.scanned() if self.cache.get_vocal_share(p) is None]

    def compute(self, path: Path):
        from planner.music.vocals import measure_vocal_share
        try:
            return measure_vocal_share(path)
        except Exception as exc:
            log.warning("🎙️ Vocal separation failed\n"
                        "file: %s\n"
                        "error: %s", path, exc)
            return None

    def store(self, path: Path, result) -> bool:
        self.cache.put_vocal_share(path, result)
        return True


class PdHighlightAnalyzer(LibraryPass):
    """Detects highlights for every Paso Doble not yet in the pd_highlights
    table, so playback can arm the highlight stop instantly from the DB.

    force=True also redoes the tracks that already have highlights — for when
    the detector itself changed. Hand-set 🎯 marks are never touched: they are
    the operator's ear, and no detector run should overrule it."""
    save_every = 10
    label = "🐂 Paso Doble highlights"

    def __init__(self, cache: AudioCache, paths: list, parent=None,
                 force: bool = False):
        super().__init__(cache, paths, parent)
        self.force = force

    @staticmethod
    def _select_todo(cache, paths, force: bool) -> list:
        """The tracks that actually need decoding: the ones never analyzed,
        plus — with force — the auto-detected ones. Hand-set 🎯 marks are left
        alone either way."""
        return [p for p in paths
                if cache.get_pd_highlights(p) is None
                or (force and not cache.is_pd_manual(p))]

    def todo(self) -> list:
        return self._select_todo(self.cache, self.scanned(), self.force)

    def measure(self, path: Path) -> bool:
        try:
            times = detect_pd_highlights(path, on_proc=self.adopt_proc)
            if times is None:
                raise OSError("no audio decoded")
            self.cache.put_pd_highlights(path, times)
        except Exception as exc:
            log.warning("🐂 Paso Doble highlight detection failed\n"
                        "file: %s\n"
                        "error: %s", path, exc)
            return False
        return True


class EmbeddingIndexWorker(QThread):
    """Builds a deep-embedding index (MERT or Chroma) over entries; cancelable.

    Each unique audio (by content fingerprint) is embedded once and cached in the
    shared SQLite `embeddings` table. The neural model is loaded lazily on first use.
    """
    progress = Signal(int, int, str, float)   # (done, total, current filename, eta_seconds)
    done = Signal(int, int, str)              # (computed, errors, first_error or "")
    cancelled = Signal(int)                   # (computed so far)
    error = Signal(str)
    scanning = Signal(int, int)               # (checked, of) before the first title

    def __init__(self, store, model: str, entries: list, parent=None):
        super().__init__(parent)
        self.setStackSize(AUDIO_STACK_SIZE)
        self.store, self.model, self.entries = store, model, entries
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def _emit_progress(self, done: int, total: int, name: str):
        # Measure the rate from the FIRST callback onwards so the (one-time, slow)
        # neural-model load isn't baked into the per-file estimate.
        now = time.monotonic()
        if self.t0 is None:
            self.t0, self.done0 = now, done
            self.progress.emit(done, total, name, -1.0)
            return
        elapsed = now - self.t0
        steps = done - self.done0
        eta = (elapsed / steps) * (total - done) if steps > 0 and elapsed > 0 else -1.0
        self.progress.emit(done, total, name, eta)
        self.runlog.progress(done, total, name, eta)

    def _emit_download(self, done: int, total: int):
        # The model's first download, in MB: told apart from the analysis,
        # and kept out of the ETA's start. Each MB once; no size yet, no bar.
        done_mb, total_mb = done // 1_000_000, total // 1_000_000
        if total_mb <= 0 or done_mb == self.download_mb:
            return
        if self.download_mb < 0:
            log.info("⬇ Downloading the MERT model\n"
                     "size: %d MB", total_mb)
        if done_mb >= total_mb:
            log.info("⬇ MERT model downloaded\n"
                     "time: %s", _minutes_seconds(time.monotonic() - self.runlog.t0))
        self.download_mb = done_mb
        self.progress.emit(done_mb, total_mb,
                           i18n.t("⬇ Downloading the MERT model (once) — MB"), -1.0)

    def run(self):
        try:
            from planner.music import embeddings as ae
            self.t0 = None
            self.done0 = 0
            self.download_mb = -1
            name = {ae.MODEL_CHROMA: "Chroma"}.get(self.model, "MERT")
            self.runlog = _RunLog(f"🧠 {name} index")
            self.runlog.start(len(self.entries))
            # A whole library takes hours with nobody at the machine.
            with system_kept_awake(self.runlog.label):
                computed, errors, first_error = ae.build_index(
                    self.entries, self.model, self.store,
                    progress_cb=self._emit_progress,
                    should_cancel=lambda: self._cancel,
                    download_cb=self._emit_download,
                    scan_cb=self.scanning.emit)
            if self._cancel:
                self.runlog.stopped(computed)
                self.cancelled.emit(computed)
            else:
                self.runlog.finish(computed, errors)
                self.done.emit(computed, errors, first_error or "")
        except Exception as exc:
            log.exception("🧠 Embedding index build failed")
            self.error.emit(str(exc))


class EmbeddingRankWorker(QThread):
    """Runs a deep-embedding ranking (similar-tracks) off the UI
    thread. `fn` is a no-arg callable returning (label, results). The first call also
    loads the model, which is why this must not block the UI."""
    done = Signal(object, object)   # (source-or-prompt, results)
    error = Signal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self.setStackSize(AUDIO_STACK_SIZE)
        self.fn = fn

    def run(self):
        try:
            label, results = self.fn()
            self.done.emit(label, results)
        except Exception as exc:
            log.exception("🧠 Embedding ranking failed")
            self.error.emit(str(exc))


class SimilarFromFileWorker(QThread):
    """Analyzes a dropped file (librosa) then finds similar library tracks."""
    done = Signal(object, object)    # (source MusicEntry, results list)
    error = Signal(str)

    def __init__(self, lib, cache, path: str, n: int = 12, min_display: float = 0.0, parent=None):
        super().__init__(parent)
        self.setStackSize(AUDIO_STACK_SIZE)
        self.lib, self.cache, self._path, self.n = lib, cache, Path(path), n
        self.min_display = min_display

    def run(self):
        try:
            entry, results = self.lib.similar_to_file(
                self._path, self.cache, n=self.n, min_display=self.min_display)
            self.done.emit(entry, results)
        except Exception as exc:
            log.exception("🔎 Similar tracks for a dropped file failed")
            self.error.emit(str(exc))
