"""📚 The music libraries the window works on, and the threads that load them.

Split off MainWindow (H1), where they were six loose attributes read and
written by fourteen mixins. Held here, the window has one name for "the
library side" instead of six, and the generation, analysis and duplicate code
can later ask this object instead of reaching into the window.

It also runs the 🌐 whole-repository library's lifecycle: the quiet preload
after startup, the load from the warm cache, the full walk when the cache is
cold, and everyone who waits for one of them (`ensure`). What a load shows —
the busy dialog, the status texts, the error box — goes through the window's
side of the seam (`WholeLibraryUi`); the service holds no widget. The scan of
the favorites library still runs in the window (gui.window.main_global). The
generation's own PlaylistSuggester is not library state: it belongs to the deck
that was generated (see gui.decks.deck_snapshot) and stays on the window.
"""
import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from enum import Enum
from typing import TYPE_CHECKING, Protocol

from PySide6.QtCore import QObject

import planner.music.scan_caches
from gui.window.drop_probes import DropProbes

if TYPE_CHECKING:
    from gui.background_bar import BackgroundAnalysisBar
    from gui.library_load_bar import LibraryLoadBar
    from gui.workers import GlobalCacheLoader, GlobalLibraryLoader, LibraryLoader
    from planner.models import MusicEntry
    from planner.music.audio_cache import AudioCache
    from planner.music.library import MusicLibrary

log = logging.getLogger("dancesport.gui.global")


class Wait(Enum):
    """How `LibraryService.ensure` takes a request."""
    PRELOAD = "preload"   # joined the quiet startup load: no dialog of its own
    LOAD = "load"         # a load with the busy dialog runs (just started or joined)
    NO_FOLDER = "no folder"   # no repository folder: ended at once
    REFUSED = "refused"   # the busy slot is taken, or 🔄 walks already: ended at once


class WholeLibraryUi(Protocol):
    """The window's side of the 🌐 lifecycle: what a load shows, and the
    loader threads, parented to the window so its shutdown joins them."""

    def repository_folder(self) -> str | None: ...
    def make_cache_loader(self) -> GlobalCacheLoader: ...
    def make_repository_scanner(self, folder: str) -> GlobalLibraryLoader: ...
    def open_load_dialog(self) -> bool: ...
    def open_scan_dialog(self, cancel: Callable[[], None]) -> bool: ...
    def close_load_dialog(self) -> None: ...
    def show_scan_progress(self, done: int, total: int, name: str, reused: bool) -> None: ...
    def show_cached_repository(self, lib: MusicLibrary) -> None: ...
    def show_scanned_repository(self, lib: MusicLibrary) -> None: ...
    def show_repository_failed(self, msg: str) -> None: ...
    def show_repository_cancelled(self) -> None: ...
    def show_repository_changed(self) -> None: ...


class Waiter:
    """One request for the whole library: `ready(lib)` or `ended()`, once."""

    def __init__(self, ready: Callable[[MusicLibrary], None],
                 ended: Callable[[], None]) -> None:
        self.ready = ready
        self.ended = ended


class LibraryService(QObject):
    """What is loaded, and what is loading it.

    - `lib`: the library scanned from `library_dir`, the one playlists are
      generated from. None until the first scan is done.
    - `cache`: the audio cache (features, fingerprints, measurements) that came
      with it; also what the player side reads loudness and PD marks from.
    - `global_lib`: the whole-repository library behind the ≈ global search,
      built on first use and never a source for a generated list.
    - `loader`, `global_loader`, `cache_loader`: the threads filling them.
      Parented to the window, so its shutdown still finds and joins them.
    - `restore_memo`: path → entry while one saved env is being put back
      (see RestoreMixin._restore_env), None the rest of the time.
    - `load_bar`: the scan's progress in the status bar (gui.library_load_bar);
      `load_bar.running` is True while `lib` is still being scanned.
    - `repo_bar`: the same for 🔄 the walk of the whole repository.
    - `background_bar`: the 🔬 background analysis of new titles (gui.background_bar).
    - `preloader`: the `cache_loader` started after startup to have
      `global_lib` ready before anyone asks; `whole_scan` the walk `ensure`
      started when the cache was cold.
    - `global_gen`: counts every change of `global_lib`; `preload_gen` and
      `load_gen` are the count the preload and the load with the dialog
      started at, so one that finishes after a 🔄 rescan or a ⚙ Settings
      reset knows it loaded something older.
    - `drops`: counts how often `global_lib` was thrown away (another folder
      in ⚙ Settings); a walk that began before the last time is of the old
      folder (`note_walk`, `walk_is_current`).
    - `drop_probes`: the files a drop's probes already decoded, and those
      still decoding (gui.window.drop_probes).
    - `waiters`: who waits for the 🌐 load running now; each one is called
      exactly once, ready or ended.

    A QObject, so the loaders' signals, sent from their threads, reach it on
    the GUI thread.
    """

    def __init__(self, ui: WholeLibraryUi | None = None) -> None:
        super().__init__()
        self._ui = ui
        self.waiters: list[Waiter] = []
        self.lib: MusicLibrary | None = None
        self.cache: AudioCache | None = None
        self._global_lib: MusicLibrary | None = None
        self.global_gen = 0
        self.preload_gen = 0
        self.load_gen = 0
        self.drops = 0
        self.walk_drops = 0
        self.loader: LibraryLoader | None = None
        self.global_loader: GlobalLibraryLoader | None = None
        self.cache_loader: GlobalCacheLoader | None = None
        self.restore_memo: dict[str, MusicEntry | None] | None = None
        self.load_bar: LibraryLoadBar | None = None
        self.repo_bar: LibraryLoadBar | None = None
        self.background_bar: BackgroundAnalysisBar | None = None
        self.preloader: GlobalCacheLoader | None = None
        self.whole_scan: GlobalLibraryLoader | None = None
        self.stand_in: MusicLibrary | None = None
        self.drop_probes = DropProbes()
        # The Chromaprints a drop left to the background (read_chroma_later).
        self.drop_chroma = DropProbes()
        # The one thread that reads the Chromaprints a loaded list lacks
        # (_prefill_chroma); made at the first load that needs it.
        self.chroma_prefill: ThreadPoolExecutor | None = None
        self.prefill_stopped = False   # the quit stopped it: no batch after

    def stop_prefill(self) -> None:
        """Quit: drop the Chromaprints a loaded list still has queued instead
        of waiting for a whole list's fpcalc. The one running finishes, and
        its end starts no next batch."""
        self.prefill_stopped = True
        if self.chroma_prefill is not None:
            self.chroma_prefill.shutdown(wait=False, cancel_futures=True)

    @property
    def ui(self) -> WholeLibraryUi:
        """The window's side of the 🌐 load. Only a test builds the service
        without one, and it never starts that load."""
        assert self._ui is not None
        return self._ui

    @property
    def global_lib(self) -> MusicLibrary | None:
        return self._global_lib

    @global_lib.setter
    def global_lib(self, lib: MusicLibrary | None) -> None:
        self._global_lib = lib
        self.global_gen += 1
        if lib is None:
            self.drops += 1

    def note_walk(self) -> None:
        """A walk of the repository begins (one at a time: `global_loader`)."""
        self.walk_drops = self.drops

    def walk_is_current(self) -> bool:
        """The walk that just ended read the folder the settings still name."""
        return self.walk_drops == self.drops

    def resolver(self) -> MusicLibrary | None:
        """The library that turns a saved path into an entry.

        `lib` once it is scanned. Before that — the window opens and the last
        session comes back while the scan still runs — an empty stand-in, so
        every path is rebuilt from its file like a track dropped in from
        outside (MusicLibrary.adopt later adds what the scan knows). None
        while there is not even an audio cache to read features from."""
        if self.lib is not None:
            return self.lib
        if self.cache is None:
            return None
        if self.stand_in is None:
            from planner.music.library import MusicLibrary
            self.stand_in = MusicLibrary()
        return self.stand_in

    # ── 🌐 The whole repository's library ────────────────────────────────────
    def install(self, lib: MusicLibrary) -> None:
        """Make `lib` the whole library, with the favorites' playlist counts:
        what a load found, a 🔄 rescan or the librosa index build."""
        if self.lib is not None:
            lib.share_playlist_index_from(self.lib)
        self.global_lib = lib

    def preload_running(self) -> bool:
        """True while the quiet startup load is still at it."""
        pre = self.preloader
        return pre is not None and pre is self.cache_loader and pre.isRunning()

    def preload(self) -> None:
        """After startup: load the whole library from the cache in the
        background, so the first 🌐 / global search finds it ready instead of
        waiting 12-15 s behind a dialog (46k titles). A repository never
        walked is left alone: that walk is minutes, and stays a click."""
        if self.global_lib is not None or self.cache is None or self.lib is None:
            return
        if any(t is not None and t.isRunning() for t in (self.cache_loader, self.global_loader)):
            return
        if self.ui.repository_folder() is None:
            return
        if planner.music.scan_caches.global_index_count() == 0:
            return
        loader = self.ui.make_cache_loader()
        self.cache_loader = self.preloader = loader
        self.preload_gen = self.global_gen
        loader.done.connect(self._on_preloaded)
        loader.error.connect(self._on_preload_error)
        loader.start()

    def ensure(self, ready: Callable[[MusicLibrary], None],
               ended: Callable[[], None]) -> Wait:
        """Load the whole library for one request: `ready(lib)` once it is
        there, or `ended()` when it never comes. Exactly one of them, once.

        A built index loads from the warm cache (no walk of the folder); a
        load already running is joined, not started twice; a cold cache walks
        the repository. The caller checks `global_lib` first: this always loads."""
        waiter = Waiter(ready, ended)
        folder = self.ui.repository_folder()
        if folder is None:
            ended()
            return Wait.NO_FOLDER
        if self.cache is None or planner.music.scan_caches.global_index_count() == 0:
            self.waiters.append(waiter)
            return Wait.LOAD if self._scan(folder) else Wait.REFUSED
        loader = self.cache_loader
        if loader is not None and loader.isRunning():
            self.waiters.append(waiter)
            return Wait.PRELOAD if loader is self.preloader else Wait.LOAD
        if not self.ui.open_load_dialog():
            ended()
            return Wait.REFUSED
        self.waiters.append(waiter)
        loader = self.ui.make_cache_loader()
        self.cache_loader = loader
        self.load_gen = self.global_gen
        loader.done.connect(self._on_cache_loaded)
        loader.error.connect(self._on_load_error)
        loader.start()
        return Wait.LOAD

    def forget(self, ready: Callable[[MusicLibrary], None]) -> None:
        """Take back the request made with `ready`, unanswered: the load goes
        on and keeps the library, but no longer reports to that caller, and
        without anyone waiting it starts no walk and shows no failure."""
        self.waiters = [w for w in self.waiters if w.ready != ready]

    def _scan(self, folder: str) -> bool:
        """Walk the repository for whoever waits. False, with them ended, when
        the busy slot is taken or another walk (🔄, the index build) runs."""
        running = self.global_loader
        if running is not None and running.isRunning():
            if running is self.whole_scan:
                return True
            self._end_waiters()
            return False
        if not self.ui.open_scan_dialog(self._cancel_scan):
            self._end_waiters()
            return False
        loader = self.ui.make_repository_scanner(folder)
        self.global_loader = self.whole_scan = loader
        loader.progress.connect(self.ui.show_scan_progress)
        loader.done.connect(self._on_scanned)
        loader.error.connect(self._on_load_error)
        loader.cancelled.connect(self._on_cancelled)
        self.note_walk()
        loader.start()
        return True

    def _cancel_scan(self) -> None:
        if self.whole_scan is not None:
            self.whole_scan.cancel()

    def _on_preloaded(self, lib: MusicLibrary) -> None:
        if self.global_gen != self.preload_gen:
            self._serve_current()   # a 🔄 or ⚙ Settings changed it meanwhile
        elif lib.entries or self.waiters:   # an empty index: no walk unasked
            self._take_cached(lib)

    def _serve_current(self) -> None:
        """What a load from the cache found is older than the index now: whoever
        waited gets the current one, or is told to ask again."""
        if self.global_lib is not None:
            self._serve(self.global_lib)
        elif self.waiters:
            self._end_waiters()
            self.ui.show_repository_changed()

    def _on_preload_error(self, msg: str) -> None:
        log.warning("🌐 Loading the whole library in the background failed:\n%s", msg)
        if self.waiters:   # nobody waited: the next 🌐 loads it again
            self._end_waiters()
            self.ui.show_repository_failed(msg)

    def _on_cache_loaded(self, lib: MusicLibrary) -> None:
        self.ui.close_load_dialog()
        if self.global_gen != self.load_gen:
            self._serve_current()
        else:
            self._take_cached(lib)

    def _take_cached(self, lib: MusicLibrary) -> None:
        if not lib.entries:   # a cold or empty cache: walk instead
            folder = self.ui.repository_folder()
            if folder is None:
                self._end_waiters()
            else:
                self._scan(folder)
            return
        self.install(lib)
        self.ui.show_cached_repository(lib)
        self._serve(lib)

    def _on_scanned(self, lib: MusicLibrary) -> None:
        self.ui.close_load_dialog()
        if not self.walk_is_current():
            self._end_waiters()
            self.ui.show_repository_changed()
            return
        self.install(lib)
        self.ui.show_scanned_repository(lib)
        self._serve(lib)

    def _on_load_error(self, msg: str) -> None:
        self.ui.close_load_dialog()
        self._end_waiters()
        self.ui.show_repository_failed(msg)

    def _on_cancelled(self) -> None:
        self.ui.close_load_dialog()
        self._end_waiters()
        self.ui.show_repository_cancelled()

    def _serve(self, lib: MusicLibrary) -> None:
        waiters, self.waiters = self.waiters, []
        for waiter in waiters:
            waiter.ready(lib)

    def _end_waiters(self) -> None:
        waiters, self.waiters = self.waiters, []
        for waiter in waiters:
            waiter.ended()
