#!/usr/bin/env python3
"""Background QThread workers of the Dancesport Playlist Planner GUI.

Extracted from dancesport_gui.py (light split): the long-running jobs the GUI
runs off the UI thread — library scans (favorites + whole repo + warm-cache
reload), the database jobs and the warm-up builder. The model calls (AI
playlist, event plan, Ask AI, OpenRouter) live in gui.ai_workers. The jobs that read the audio
itself (librosa analysis, the library passes, the deep-embedding jobs) live
in gui.analysis_workers. Pure logic + signals only, no widgets.
"""

import logging
import sqlite3
import threading
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

log = logging.getLogger("dancesport.workers")

from planner import i18n
from planner.config import audio_db_file
from planner.generate.training import (
    CompetitionTraining,
    build_class_warmup,
    build_competition_training,
)
from planner.generate.warmup import WarmupOptions, build_warmup_playlist, seeded_rng
from planner.lyrics import ai_check, rederive, translate
from planner.lyrics import store as store_lyrics
from planner.models import ALLOW_REPEAT, ScanCancelled
from planner.music import analysis as planner_analysis
from planner.music import custom_field
from planner.music.audio_cache import AudioCache
from planner.music.chroma_twins import twin_paths
from planner.music.db_merge import merge_database, plan_merge
from planner.music.db_upkeep import db_maintenance, export_database, reset_database
from planner.music.library import MusicLibrary, ScanHooks
from planner.music.parsing import detect_dance
from planner.music.scan_caches import GlobalScanCache
from planner.playlist.planned import path_key
from planner.playlist.playlist_text import (
    PLAYLIST_SUFFIXES,
    playlist_line_path,
    read_playlist_text,
    split_playlist_lines,
)
from planner.system_info import lower_thread_priority
from shared.audio.audio_probes import (
    decode_pcm_mono,
)

# librosa 1.0 reads through libsndfile only: .m4a and .wma go through ffmpeg.
planner_analysis.fallback_decoder = decode_pcm_mono


# ─────────────────────────────────────────────────────────────────────────────
# Orphaned workers
# ─────────────────────────────────────────────────────────────────────────────
# Qt aborts the process (0xC0000409, no traceback) when a QThread is destroyed
# while it still runs. A window that goes away mid-job hands its workers here:
# they run out unparented and silent, held until they are done.
ORPHANS: list = []


def adopt_running(worker) -> bool:
    """Keep `worker` alive past its window if it is still running.

    Cancels it where it can be, unparents it and blocks its signals — the
    slots it would reach belong to a window that is gone. Finished orphans are
    let go on the next adoption, not from their own `finished`: that slot would
    run in the worker's thread and free the QThread from inside itself."""
    ORPHANS[:] = [w for w in ORPHANS if w.isRunning()]
    if not worker.isRunning():
        return False
    cancel = getattr(worker, "cancel", None)
    if callable(cancel):
        cancel()
    worker.blockSignals(True)
    worker.setParent(None)
    ORPHANS.append(worker)
    return True


def adopt_running_children(owner) -> None:
    """Hand every worker `owner` parents that still runs to ORPHANS. For a
    dialog's close path: a modal dialog is deleted after `exec()`, and its
    running request would go down with it."""
    for worker in owner.findChildren(QThread):
        adopt_running(worker)

# ─────────────────────────────────────────────────────────────────────────────
# Library Loader (background QThread)
# ─────────────────────────────────────────────────────────────────────────────
class LibraryLoader(QThread):
    """Loads the favorites MusicLibrary in a background thread.
    Runs the scan non-interactively (no stdin prompt; analysis is deferred to
    the explicit AudioAnalyzer worker).

    Two halves: the audio cache first, handed over as `cache_ready`, then the
    scan — which waits for `go()`. The window restores the last session and
    opens in between, and that restore writes fingerprints: started at once,
    the scan's back-to-back write transactions would starve it.
    """
    status = Signal(str)
    cache_ready = Signal(object)           # AudioCache, before the scan
    progress = Signal(int, int)            # (files done, total); total 0 = listing
    finished_ok = Signal(object, object)   # (MusicLibrary, AudioCache)
    error = Signal(str)

    def __init__(self, music_dir=None, parent=None):
        super().__init__(parent)
        self.music_dir = Path(music_dir) if music_dir else None
        self._cancel = False
        self.paused = False
        self._stop = False
        self._go = threading.Event()

    def go(self):
        """Start the scan: the window is open and the session is back."""
        self._go.set()

    def pause(self, on: bool):
        """Hold the scan (the status bar's pause button). It lets go of the
        database's write lock while it waits."""
        self.paused = bool(on)

    def stop(self):
        """End the scan early (the status bar's stop button). The titles read
        so far become the library; the next start scans the rest."""
        self._stop = True

    def cancel(self):
        """Give up the scan — the window is closing before it finished.

        A cold start walks a few thousand files, and Qt aborts the process
        outright (0xC0000409, no traceback) if this thread is still running
        when it is destroyed. Polled by the scan itself, like every other
        worker here, so quitting on the splash costs a file rather than the
        five-second wait _stop_workers would otherwise sit through."""
        self._cancel = True
        self._go.set()   # a loader still waiting for go() is let out to quit
        # Back to normal so it gets to the cancel: at lowest, with every core
        # busy, Windows left it unscheduled until its starvation boost ~4 s on,
        # and the quit sat out its whole worker wait.
        if self.isRunning():
            self.setPriority(QThread.Priority.NormalPriority)

    def run(self):
        # The window is open while it scans: the GUI and the player go first.
        lower_thread_priority()
        try:
            self.status.emit("Loading audio cache…")
            cache = AudioCache()
            self.cache_ready.emit(cache)
            self._go.wait()
            if self._cancel:
                return
            self.status.emit("Scanning music files…")
            lib = MusicLibrary()
            lib.scan(cache, music_dir=self.music_dir, interactive=False,
                     hooks=ScanHooks(progress_cb=self._report,
                                     should_cancel=lambda: self._cancel,
                                     should_pause=lambda: self.paused,
                                     should_stop=lambda: self._stop))
            self.finished_ok.emit(lib, cache)
        except ScanCancelled:
            pass          # the window is going; there is nobody to tell
        except Exception as exc:
            log.exception("📚 Loading the library failed")
            self.error.emit(str(exc))

    def _report(self, done: int, total: int, path: Path, _reused: bool):
        """Splash text for the scan. A cold start reads a few thousand files and
        used to sit on one unchanging line the whole time, which is
        indistinguishable from a hang. The library already throttles this to
        every 25th file."""
        self.progress.emit(done, total)
        if not total:            # the "listing the folder" phase, before the count
            self.status.emit("Scanning music files…\nlisting the library folder")
            return
        name = path.name
        if len(name) > 46:       # the splash is a fixed 420 px wide
            name = name[:45] + "…"
        self.status.emit(f"Scanning music files… {done:,} / {total:,}\n{name}")


def _adopt_playlist_index(lib: MusicLibrary, favorites: MusicLibrary | None) -> None:
    """Give the repository the favorites' playlist popularity, here in the loader
    thread: every title is matched against the playlist index by regex, ~8 s for
    46k titles, and on the GUI thread that froze the window with nothing on
    screen. The window's own `share_playlist_index_from` then finds it adopted."""
    if favorites is not None:
        lib.share_playlist_index_from(favorites)


class GlobalLibraryLoader(QThread):
    """Scans the whole music repository (metadata + already-cached features only).

    No playlist learning, no librosa analysis and no special-folder skipping —
    just the widest read-only index, so a dropped file can be matched against
    everything. Files without cached features are simply skipped at ranking time.
    """
    done = Signal(object)        # MusicLibrary
    error = Signal(str)
    cancelled = Signal()
    progress = Signal(int, int, str, bool)   # done, total, current filename, reused

    def __init__(self, cache, music_dir, parent=None, share_from=None):
        super().__init__(parent)
        self.cache = cache
        self.dir = Path(music_dir)
        self.share_from = share_from
        self._cancel = False
        self.paused = False
        self._stop = False

    def cancel(self):
        self._cancel = True

    def pause(self, on: bool):
        """Hold the walk (🔄's status-bar pause button), like LibraryLoader.pause."""
        self.paused = bool(on)

    def stop(self):
        """End the walk early: the titles read so far become the index, and
        the next walk reuses them."""
        self._stop = True

    def run(self):
        # 🔄 walks behind the open window: the GUI and the player go first.
        lower_thread_priority()
        try:
            lib = MusicLibrary()
            lib.scan(self.cache, music_dir=self.dir,
                     skip_special=False, learn=False, analyze=False,
                     global_cache=GlobalScanCache(), interactive=False,
                     hooks=ScanHooks(
                         progress_cb=lambda done, total, path, reused:
                             self.progress.emit(done, total, path.name, reused),
                         should_cancel=lambda: self._cancel,
                         should_pause=lambda: self.paused,
                         should_stop=lambda: self._stop))
            _adopt_playlist_index(lib, self.share_from)
            self.done.emit(lib)
        except ScanCancelled:
            self.cancelled.emit()
        except Exception as exc:
            log.exception("🌐 Indexing the whole repository failed")
            self.error.emit(str(exc))


class GlobalCacheLoader(QThread):
    """Rebuilds the whole-repo library from the warm global cache, OFF the UI thread.

    No filesystem walk and no analysis — just reconstructs cached entries (53k+ of
    them, which still takes a moment) so the UI stays responsive behind a small
    'Loading from cache…' window. Emits an empty library when the cache is cold so
    the caller can fall back to a full scan.
    """
    done = Signal(object)   # MusicLibrary
    error = Signal(str)

    def __init__(self, cache, parent=None, share_from=None, folder=None):
        super().__init__(parent)
        self.cache = cache
        self.share_from = share_from
        self.folder = folder   # the repository; None: all the index holds

    def run(self):
        # Normal priority, unlike the other loaders: its seconds of pure-Python work
        # hold the lock the GUI needs, and at the lowest priority a busy PC can
        # leave it unscheduled with the lock held while the window waits. It runs
        # after startup or behind a load dialog, rarely under music.
        try:
            lib = MusicLibrary()
            lib.load_from_global_cache(self.cache, GlobalScanCache(), self.folder)
            _adopt_playlist_index(lib, self.share_from)
            self.done.emit(lib)
        except Exception as exc:
            log.exception("🌐 Loading the whole repository from its cache failed")
            self.error.emit(str(exc))


def _db_error_text(exc: Exception) -> str:
    """What a maintenance worker reports: a write lock held by a running scan
    or analysis is told apart from a real failure, since a later try works."""
    msg = str(exc)
    if isinstance(exc, sqlite3.OperationalError) and "locked" in msg:
        msg += "\n\n" + i18n.t("Another task (a library scan or an analysis) is "
                               "writing to the database. Let it finish, then try again.")
    return msg


class DbMaintenanceWorker(QThread):
    """Runs planner.db_maintenance() (orphan cleanup + VACUUM) off the UI thread.

    VACUUM rewrites the whole DB file (hundreds of MB), so this can take a while.
    """
    done = Signal(object)   # result dict {"removed": …, "size_before": …, "size_after": …}
    error = Signal(str)

    def run(self):
        try:
            self.done.emit(db_maintenance())
        except Exception as exc:
            log.exception("🗄️ Database maintenance failed")
            self.error.emit(_db_error_text(exc))


class LyricsRederiveWorker(QThread):
    """📝 Derives the stored transcripts again after a word-list change
    (planner.lyrics.rederive), in a process of its own at low priority: ~30 s
    for a whole library. This thread only waits for it. A failure (a scan
    holding the write lock) is logged, and the next start tries again; the
    stale rows are still stale then."""
    done = Signal(int)   # how many transcripts were derived again

    def __init__(self, parent=None):
        super().__init__(parent)
        self.stop_wanted = False

    def cancel(self):
        self.stop_wanted = True

    def run(self):
        lower_thread_priority()
        try:
            self.done.emit(rederive.in_process(audio_db_file(), lambda: self.stop_wanted))
        except rederive.RederiveError as exc:
            log.warning("📝 Lyrics: deriving the transcripts again failed\nerror: %s", exc)
        except Exception:
            log.exception("📝 Lyrics: deriving the transcripts again failed unexpectedly")
            self.done.emit(0)


class KidVerdictNews(QObject):
    """🧒 Tells the window that a kid verdict was stored. A worker of a closed
    dialog has its own signals blocked (adopt_running), this one is not."""
    stored = Signal()


KID_VERDICTS = KidVerdictNews()


class JevAskWorker(QThread):
    """📝🤖 Asks Jev about one transcript (planner.lyrics.ai_check) and
    stores the answer here, off the UI thread, so it is kept even when the
    dialog that asked is closed — but not when 🎙 Transcribe again replaced
    the text meanwhile. ai_check.ask times out on its own."""
    done = Signal()
    failed = Signal(str)

    def __init__(self, api_key: str, fp: str, text: str, title: str, parent=None):
        super().__init__(parent)
        self.api_key = api_key
        self.fp = fp
        self.text = text
        self.title = title

    def run(self):
        try:
            answers = ai_check.ask(self.api_key, self.text, self.title)
            stored = store_lyrics.get(self.fp)
            if stored is None or stored.text == self.text:
                store_lyrics.put_ai(self.fp, ai_check.MODEL, answers)
            else:
                log.info("📝🤖 Jev's answer dropped: the title was transcribed again meanwhile")
        except (ai_check.AiCheckError, sqlite3.Error) as exc:
            log.warning("📝🤖 Asking Jev failed\nerror: %s", exc)
            self.failed.emit(str(exc))
            return
        except Exception as exc:
            # The dialog's button waits for a signal: without one it stays at
            # "Asking Jev…".
            log.exception("📝🤖 Asking Jev failed unexpectedly")
            self.failed.emit(str(exc))
            return
        KID_VERDICTS.stored.emit()
        self.done.emit()


class TranslateWorker(QThread):
    """📝🌐 One transcript in English (planner.lyrics.translate), off the UI
    thread: Google answers in a second or two, and not at all without a
    network. `lang` is the sung language, for MyMemory when Google refuses.
    Stores the translation for `fp` itself, like JevAskWorker: a dialog closed
    meanwhile blocks its signals (adopt_running)."""
    done = Signal(str)
    failed = Signal(str)

    def __init__(self, fp: str, text: str, lang: str | None, parent=None):
        super().__init__(parent)
        self.fp = fp
        self.text = text
        self.lang = lang

    def run(self):
        try:
            english = translate.to_english(self.text, self.lang)
        except translate.TranslateError as exc:
            log.warning("📝🌐 Online translation failed\nerror: %s", exc.detail or exc)
            self.failed.emit(str(exc))
            return
        except Exception:
            # Still one of translate's own messages: the dialog shows it
            # translated, and the exception's text is the service's, not ours.
            log.exception("📝🌐 Online translation failed unexpectedly")
            self.failed.emit(translate.NOTHING_BACK)
            return
        try:
            store_lyrics.put_translation(self.fp, self.text, english)
        except sqlite3.Error as exc:     # shown all the same, only not kept
            log.warning("📝🌐 The translation could not be kept\nerror: %s", exc)
        self.done.emit(english)


class DbResetWorker(QThread):
    """Runs planner reset_database(groups) (backup, DELETEs, VACUUM) off the UI thread."""
    done = Signal(object)   # {table: rows removed}
    error = Signal(str)

    def __init__(self, groups, parent=None):
        super().__init__(parent)
        self.groups = set(groups)

    def run(self):
        try:
            self.done.emit(reset_database(self.groups))
        except Exception as exc:
            log.exception("🗄️ Database reset failed")
            self.error.emit(_db_error_text(exc))


class DbMergePlanWorker(QThread):
    """Runs planner plan_merge(src, parts) off the UI thread: reading a big
    database's analysis takes a while."""
    done = Signal(object)   # the MergePlan
    error = Signal(str)

    def __init__(self, src: Path, parts: set[str], parent=None):
        super().__init__(parent)
        self.src = src
        self.parts = parts

    def run(self):
        try:
            self.done.emit(plan_merge(self.src, self.parts))
        except Exception as exc:
            log.exception("🗄️ Planning the database merge failed")
            self.error.emit(_db_error_text(exc))


class DbMergeWorker(QThread):
    """Runs planner merge_database(plan, replace) off the UI thread: a big
    database takes a while to write."""
    done = Signal(object)   # {table or part: rows written}
    error = Signal(str)

    def __init__(self, plan, replace: set, parent=None):
        super().__init__(parent)
        self.plan = plan
        self.replace = replace

    def run(self):
        try:
            self.done.emit(merge_database(self.plan, self.replace))
        except Exception as exc:
            log.exception("🗄️ Database merge failed")
            self.error.emit(_db_error_text(exc))


class DbExportWorker(QThread):
    """Writes planner export_database(dest) off the UI thread: a whole
    database takes a while to copy."""
    done = Signal(str)      # the file written
    error = Signal(str)

    def __init__(self, dest: Path, parent=None):
        super().__init__(parent)
        self.dest = dest

    def run(self):
        try:
            self.done.emit(str(export_database(self.dest)))
        except Exception as exc:
            log.exception("🗄️ Database export failed")
            self.error.emit(_db_error_text(exc))


class PlaylistRelearnWorker(QThread):
    """Re-learns playlist popularity from the M3U folder alone, off the UI thread.

    No file walk / no audio analysis — it re-reads the playlist text files and
    works out popularity per entry, all into a scratch index
    (MusicLibrary.learn_playlist_index). The library itself is untouched until
    the GUI thread swaps the result in with adopt_playlist_index.
    """
    done = Signal(object)   # LearnedPlaylistIndex
    error = Signal(str)

    def __init__(self, lib: MusicLibrary, parent=None):
        super().__init__(parent)
        self.lib = lib

    def run(self):
        try:
            self.done.emit(self.lib.learn_playlist_index())
        except Exception as exc:
            log.exception("📋 Learning the playlist index again failed")
            self.error.emit(str(exc))


class CustomFieldReader(QThread):
    """Reads the frame the Custom field is newly mapped to, for every listed
    file — one ID3 read each, some seconds for a whole library. Only reads:
    MusicLibrary.read_custom stores the values on the GUI thread."""
    done = Signal(object)    # {path: value}

    def __init__(self, paths: list[str], parent=None):
        super().__init__(parent)
        self.paths = paths

    def run(self):
        # One file that raises must not kill the thread: `done` would never
        # come and the window would refuse every later mapping.
        values = {}
        for p in self.paths:
            try:
                values[p] = custom_field.read_file(p)
            except Exception:
                log.debug("🏷 Custom field unreadable, left empty\n"
                          "file: %s", p, exc_info=True)
                values[p] = ""
        self.done.emit(values)


# ─────────────────────────────────────────────────────────────────────────────
# Warm-up / ETDS playlist builder (background QThread)
# ─────────────────────────────────────────────────────────────────────────────
class WarmupBuilder(QThread):
    """Builds a warm-up / ETDS party playlist off the UI thread so a large
    library doesn't freeze the window during generation.

    mode='class' → planner.build_class_warmup (one tournament class, round-robin,
    TSO-conform, popular+fresh mix); mode='etds' → planner.build_warmup_playlist
    (alternating 3-dance party rounds). Emits per-track progress for a BusyDialog.
    """
    progress = Signal(int, int)        # (done, total)
    done = Signal(object)              # list[MusicEntry]
    error = Signal(str)

    def __init__(self, entries, mode, params, parent=None, cache=None,
                 title_twins=None):
        super().__init__(parent)
        self.entries = list(entries)
        self.mode = mode
        self.params = dict(params)
        self.cache = cache   # for the Chroma twins of a competition training
        # The library's title twins (MusicLibrary.title_twins), called here:
        # its first build takes seconds on a big library.
        self.title_twins = title_twins

    def run(self):
        try:
            twins = (twin_paths(self.cache, [e.path for e in self.entries])
                     if self.mode in ("class", "competition", "etds") else None)
            titles = self.title_twins() if twins is not None and self.title_twins else {}
            if titles and twins is not None:
                # A song filed under two names counts once, as in the generator.
                merged = dict(titles)
                for path, others in twins.items():
                    merged[path] = merged.get(path, frozenset()) | others
                twins = merged
            rng = seeded_rng(self.mode)
            if self.mode == "class":
                params = dict(self.params)
                style = params.pop("style")
                dance_class = params.pop("dance_class")
                res = build_class_warmup(
                    self.entries, style, dance_class,
                    progress_cb=lambda d, t: self.progress.emit(d, t),
                    twins=twins, rng=rng, **params)
            elif self.mode == "competition":
                res = build_competition_training(
                    self.entries, CompetitionTraining(**self.params),
                    progress_cb=lambda d, t: self.progress.emit(d, t),
                    twins=twins, rng=rng)
            else:
                params = dict(self.params)
                max_tracks = params.pop("max_tracks", None)
                res = build_warmup_playlist(
                    self.entries, WarmupOptions(**params), max_tracks=max_tracks,
                    progress_cb=lambda d, t: self.progress.emit(d, t),
                    twins=twins, rng=rng)
            self.done.emit(res)
        except Exception as exc:
            log.exception("🤸 warm-up build failed")
            self.error.emit(str(exc))




# ─────────────────────────────────────────────────────────────────────────────
# Reference-base cleaner (Referenzbasis → export unused)
# ─────────────────────────────────────────────────────────────────────────────
def parse_m3u_blocks(m3u: Path) -> list:
    """Split an .m3u into one block per track: {'raw': [original lines incl. the
    #EXTINF header and the path line], 'path': absolute Path, 'title': str|None}.
    A leading '#EXTM3U' is dropped from the blocks (re-emitted once on write).
    Relative paths are resolved against the playlist's own folder. Raises
    PlaylistEncodingError for a file it can't decode and OSError for one it can't
    open: the run fails with it, an unreadable reference is not "nothing to remove"."""
    lines = split_playlist_lines(read_playlist_text(m3u)[0])
    base = Path(m3u).parent
    blocks: list = []
    buf: list = []
    for ln in lines:
        s = ln.strip()
        if s and not s.startswith("#"):
            p = playlist_line_path(s, base)
            title = None
            for b in buf:
                if b.strip().upper().startswith("#EXTINF") and "," in b:
                    title = b.split(",", 1)[1].strip()
            raw = [b for b in buf if b.strip().upper() != "#EXTM3U"] + [ln]
            blocks.append({"raw": raw, "path": p, "title": title})
            buf = []
        else:
            buf.append(ln)
    return blocks


class ReferenceCleanWorker(QThread):
    """Compare a reference playlist (Referenzbasis) against a set of tournament
    playlists and split the reference into tracks that are HARD duplicates of a
    tournament track — same audio content (content fingerprint) or same path,
    incl. renamed / re-encoded copies — and the rest ('unused').

    Paso Doble is excluded from the check (PD may legitimately repeat), so PD
    reference tracks are always kept. Runs off the UI thread because fingerprinting
    many files reads each one from disk.

    done(result) with keys: ref_path, kept_blocks, removed [(Path,title)],
    ref_total, pd_kept.
    """
    progress = Signal(int, int)        # done, total
    done = Signal(dict)                # result
    failed = Signal(str)

    def __init__(self, ref_path, tournament_paths, cache, parse_m3u, parent=None):
        super().__init__(parent)
        self.ref = Path(ref_path)
        self.tours = [Path(p) for p in tournament_paths]
        self.cache = cache
        self.parse_m3u = parse_m3u    # Callable[[Path], List[Path]]
        self._cancel = False

    def cancel(self):
        """Stop at the next track — the dialog that asked is closing."""
        self._cancel = True

    @staticmethod
    def _is_pd(path: Path) -> bool:
        # '_' is a word char, so the \bPD\b detector misses 'PD_58_Espana' — treat
        # underscores as separators (only widens word boundaries, never hides a token).
        return detect_dance(path.name.replace("_", " ")) in ALLOW_REPEAT

    def _hard_key(self, path: Path) -> str:
        """Content fingerprint (byte-identical / re-encoded copies collapse), else
        the lowercased path."""
        try:
            fp = self.cache.fingerprint(path)
        except Exception:
            log.debug("🔑 No fingerprint, keyed by path\n"
                      "file: %s", path, exc_info=True)
            fp = None
        return f"fp:{fp}" if fp else f"p:{path_key(path)}"

    def _tracks_of(self, p: Path) -> list:
        if p.suffix.lower() in PLAYLIST_SUFFIXES:
            return list(self.parse_m3u(p))
        return [p]

    def run(self):
        try:
            ref_blocks = parse_m3u_blocks(self.ref)
            tour_tracks: list = []
            for t in self.tours:
                tour_tracks.extend(self._tracks_of(t))
            total = len(tour_tracks) + len(ref_blocks)
            done = 0

            # Hard keys of every tournament track (PD skipped — never checked).
            tour_keys = set()
            for t in tour_tracks:
                if self._cancel:
                    return
                if not self._is_pd(t):
                    tour_keys.add(self._hard_key(t))
                done += 1
                if done % 10 == 0 or done == total:
                    self.progress.emit(done, total)

            kept_blocks: list = []
            removed: list = []
            pd_kept = 0
            seen_ref_keys = set()   # hard keys already kept from the reference itself
            for blk in ref_blocks:
                if self._cancel:
                    return
                p = blk["path"]
                if self._is_pd(p):
                    pd_kept += 1
                    kept_blocks.append(blk)
                else:
                    key = self._hard_key(p)
                    # Drop a reference track that is byte-identical to a tournament
                    # track, or to an earlier kept reference track (within-reference dup).
                    if key in tour_keys or key in seen_ref_keys:
                        removed.append((p, blk.get("title") or p.stem))
                    else:
                        seen_ref_keys.add(key)
                        kept_blocks.append(blk)
                done += 1
                if done % 10 == 0 or done == total:
                    self.progress.emit(done, total)

            self.done.emit({
                "ref_path": self.ref,
                "kept_blocks": kept_blocks,
                "removed": removed,
                "ref_total": len(ref_blocks),
                "pd_kept": pd_kept,
            })
        except Exception as exc:
            log.exception("🧹 Cleaning the reference base failed")
            self.failed.emit(str(exc))
