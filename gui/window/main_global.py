"""Global library, audio/index analysis, similar search, settings.

Extracted from dancesport_gui.py (controller split) as a MainWindow mixin.
"""
import importlib.util
import logging

import planner.config
import planner.music.db_upkeep
import planner.music.scan_caches
import planner.playlist.m3u
from shared import ask

HAS_MULTIMEDIA = importlib.util.find_spec("PySide6.QtMultimedia") is not None

from collections.abc import Callable
from functools import partial
from pathlib import Path

import shiboken6
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
)

from gui import screen_mode
from gui.analysis_workers import SimilarFromFileWorker
from gui.common import (
    BusyDialog,
    apply_relaunch_identity,
    apply_taskbar_icon,
    busy_slot_taken,
    set_dblclick_action,
)
from gui.dialogs import (  # auto-resolved
    SimilarTracksDialog,
    app_mode_of,
    forget_offline,
    keep_autosave_copy,
    media_backend_of,
    restart_app,
    start_detached,
)
from gui.dialogs.settings_cartwall import CART_WALL_KEYS
from gui.dialogs.settings_dialog import SettingsCallbacks, SettingsDialog
from gui.drop_widgets import pick_audio_file
from gui.first_paint import after_first_paint
from gui.index_summary import index_summary
from gui.window.library_service import Wait
from gui.window.main_allcache import (
    AllCacheMixin,
    plan_allcache_steps,  # noqa: F401 — re-exported for existing callers
)
from gui.window.main_analyze import AnalysisMixin
from gui.window.main_embed import EmbeddingIndexMixin
from gui.window.main_upkeep import LibraryUpkeepMixin
from gui.workers import (
    GlobalCacheLoader,
    GlobalLibraryLoader,
)
from planner import i18n
from planner.models import (
    ceremony_words_of,
    note_class_tag_use,
    set_ceremony_match,
    set_hidden_folders,
    set_no_class_exclusion,
)
from planner.music.analysis import HAS_LIBROSA
from planner.music.audio_cache import AudioCache
from planner.music.library import MusicLibrary
from planner.music.paths import set_own_shares
from planner.music.vocals import (
    apply_vocal_shares,
    learn_instrumental_probs,
)
from planner.playing.announce_style import AnnounceStyle
from planner.settings_defaults import setting
from shared import error_reports
from shared.appearance import theme
from shared.stores import (
    save_settings_now,
)
from shared.widgets import show_toast

log = logging.getLogger("dancesport.gui.global")

# The scan's Python work takes the GIL away from the window's first paint: the
# shown window froze ~1.4 s with the scan started at once, ~0.7 s with it after
# that paint (startup probe, 2026-12-12). This long at the latest, should the
# window never paint (started minimized).
SCAN_START_LATEST_MS = 3000


def look_changed_between(old: dict, new: dict) -> bool:
    """🎨 Whether the settings pick another look: theme, accent, font size,
    screen mode, language or the dance terms — all shown after a restart."""
    return (theme.theme_of(new) != theme.theme_of(old)
            or theme.accent_of(new) != theme.accent_of(old)
            or theme.font_scale_of(new) != theme.font_scale_of(old)
            or screen_mode.screen_mode_of(new) != screen_mode.screen_mode_of(old)
            or i18n.language_of(new) != i18n.language_of(old)
            or bool(new.get("german_dance_terms")) != bool(old.get("german_dance_terms")))


class GlobalIndexMixin(AnalysisMixin, EmbeddingIndexMixin, AllCacheMixin, LibraryUpkeepMixin):
    """The libraries themselves: the local one, the global one, the ≈ search, and
    ⚙ the Settings dialog that points them all at their folders.

    What is RUN over them lives next door: 🔬 the analyses (gui.window.main_analyze),
    🧠 the indexes (gui.window.main_embed) and 🧱 build-all (gui.window.main_allcache).
    MainWindow keeps importing this one name.
    """

    def _on_cache_ready(self, cache: AudioCache):
        """The audio cache is open, the library scan not yet started: bring the
        last session back and open the window, then let the scan run.

        A first start on a big ~/Music used to sit behind the splash for the
        whole scan. Only what the window is unusable without happens in front
        of it now: the playlist the last session was left on, each title read
        from its own file (LibraryService.resolver). The scan follows behind
        the open window, its progress in the status bar."""
        self.library.cache = cache
        for t in self._deckset.all_tables:
            t.cache = cache   # enable chained drops in the similar-tracks dialog
        self.loading_dlg.set_status("♻️  Restoring your last session…")
        QApplication.processEvents()   # keep the modal splash's bar pulsing
        self._restore_playlist()
        if screen_mode.compact():
            self._fold_empty_wishlists()
        # Anchor the undo timeline at the restored state so the first edit is undoable.
        self._seed_undo_baseline()

        # Reveal the window and drop the splash.
        self.loading_dlg.accept()   # accept() bypasses closeEvent (which ignores close())
        self.show()
        # HWND exists only now → push the app icon to the taskbar button so it
        # doesn't fall back to the generic Python icon after the splash closes.
        apply_taskbar_icon(self)
        apply_relaunch_identity(self)
        self._offer_crash_resume()   # 🆘 over the restored decks, not the splash
        if self.library.load_bar is not None:
            self.library.load_bar.start(self)
        # Only now: the restore above writes fingerprints, and the scan's
        # write transactions would have kept it waiting. And only once the
        # shown window has painted (SCAN_START_LATEST_MS).
        if self.library.loader is not None:
            after_first_paint(self, self.library.loader.go, SCAN_START_LATEST_MS)

    def _on_library_loaded(self, lib: MusicLibrary, cache: AudioCache):
        self.library.lib = lib
        self.library.cache = cache
        lib.audio_cache = cache   # the picker rules out chroma twins with it
        note_class_tag_use(lib.entries)   # 🏷 'No class' only where classes are used
        n = len(lib.entries)
        comp = sum(1 for e in lib.entries if e.dance is not None)
        cached = sum(1 for e in lib.entries if e.features is not None)
        self._hand_over_library(lib)
        self._load_play_counts()     # 🔁 the Plays column, now the database is there
        if self.library.load_bar is not None:
            self.library.load_bar.finish()
        # The browser list, the vocal learning, the counting of what is
        # analyzed: none of it needed to look at the playlist, so it runs
        # step by step in the open window and says where it is.
        # An f-string is never a catalog key, so the hook on showMessage had
        # nothing to match and a German screen ended its startup in English.
        self._finish_library_load(
            lib, i18n.t("Library loaded — %s MP3 files, %s favorites songs, "
                        "%s audio cached.") % (n, comp, cached))

    def _hand_over_library(self, lib: MusicLibrary):
        """The decks were restored before the scan was done: their tracks get
        what the library knows about them, and their suggesters, built on no
        library at all, get this one."""
        for t in self._deckset.all_tables:
            entries = t.row_meta.entries()
            for e in entries:
                lib.adopt(e)
            t.refresh_paths([e.path for e in entries])
            if t.suggester is not None and t.suggester.lib is None:
                t.suggester.lib = lib
        # A wishlist shown, or a warm-up armed, during the scan got no
        # suggester at all (both wire one only with a library), and a file
        # dropped on it was "Couldn't read … as an audio track".
        for t in self._deckset.all_tables:
            if t.suggester is not None:
                continue
            if t in self._deckset.wishlists:
                self._wire_wishlist(t)
            else:
                self._ensure_deck_ready(t)
        if self.suggester is not None and self.suggester.lib is None:
            self.suggester.lib = lib

    def _library_still_loading(self) -> bool:
        """True, and a toast saying so, while the library scan still runs —
        for an action that works on the library."""
        bar = self.library.load_bar
        if bar is None or not bar.running:
            return False
        show_toast(self, i18n.t("📚 The library is still loading — "
                                 "this works once it is done."), 2500, error=True)
        return True

    def _finish_library_load(self, lib: MusicLibrary, ready_msg: str):
        """The tail of the load, run in the open window instead of before it.

        One step per turn of the event loop rather than one long block: the
        window stays answerable between them, and the status bar has a chance
        to actually repaint — a message posted and then overwritten inside the
        same call is a message nobody ever sees.

        Nothing here is needed to look at the playlist, which is what the
        window is opened for; each step just turns something on."""
        steps = [
            # The library browser's Vocal/Instr. filter also catches untagged
            # tracks — learned from the cached features, then overruled by
            # whatever 🎙️ Analyze vocals has really measured.
            ("🎙️  Learning vocal / instrumental…",
             lambda: (learn_instrumental_probs(lib.entries),
                      apply_vocal_shares(lib.entries, self.library.cache))),
            # 📚 the browser pane (it filters lazily from this list) and the
            # 🏆 tree, which names a playlist's tracks from the same one.
            ("📚  Filling the library browser…",
             lambda: (self.lib_browser.set_entries(lib.entries),
                      self.tourney_tree.set_entries(lib.entries))),
            # Counting what is indexed reads the DB.
            ("🔬  Counting what is analyzed…",
             lambda: self._refresh_library_status(enable_generate=True)),
        ]

        def run(i: int = 0):
            if i >= len(steps):
                self.statusBar().showMessage(ready_msg)
                self.library.preload()
                self._schedule_background_analysis()
                self._schedule_lyrics_rederive()
                return
            msg, fn = steps[i]
            self.statusBar().showMessage(msg)
            QTimer.singleShot(0, lambda: step(msg, fn, i))

        def step(msg: str, fn, i: int):
            if not shiboken6.isValid(self):
                return   # closed meanwhile: the steps left die with the window
            guarded(msg, fn)
            run(i + 1)

        def guarded(msg: str, fn):
            # One step that fails must not cost the ones after it — the
            # chain would end in this turn of the event loop.
            try:
                fn()
            except Exception:
                log.exception("💥 Startup step failed, carrying on\n"
                              "step: %s", msg.strip())

        run()

    def _mode_line(self) -> str:
        """Human-readable description of which library similarity searches hit."""
        if self._settings.get("global_search"):
            return i18n.t("🌐  Search mode: Global — whole repository")
        return i18n.t("🎯  Search mode: Favorites library only")

    def _refresh_library_status(self, enable_generate: bool = False):
        """Recompose the ConfigPanel status label (mode + counts + per-model index)."""
        if not self.library.lib:
            return
        n = len(self.library.lib.entries)
        comp = sum(1 for e in self.library.lib.entries if e.dance is not None)
        cached = sum(1 for e in self.library.lib.entries if e.features is not None)
        unanalyzed = n - cached
        # Every line takes its numbers through a placeholder: the assembled
        # block is unique on each refresh and would match no catalog key.
        library_line = i18n.t("Library: %d files") % n
        status = "\n".join((self._mode_line(), library_line,
                            i18n.t("Favorites: %d") % comp))
        # Always show the global-index state, regardless of the active search mode.
        status += "\n" + self._global_index_line()
        # Which library is indexed right now for which model.
        summ = self._index_summary()
        status += "\n" + "\n".join((
            i18n.t("— Indexes (analyzed / total) —"),
            i18n.t("🔗 Fingerprints: %s") % summ["audiofp"],
            i18n.t("🎚️ librosa: %s") % summ["librosa"],
            i18n.t("🎼 Chroma: %s") % summ["chroma"],
            i18n.t("🧠 MERT: %s") % summ["mert"],
            i18n.t("📊 Loudness: %s") % summ["loudness"],
            i18n.t("🔇 Silences: %s") % summ["silences"],
            i18n.t("🐂 PD highlights: %s") % summ["pd"],
            i18n.t("📝 Lyrics: %s") % summ["lyrics"]))
        if self.library.cache is not None and self.library.cache.vocal_share_count():
            status += "\n" + i18n.t("🎙️ Demucs vocals: %s measured") % (
                f"{self.library.cache.vocal_share_count():,}")
        needs_build = bool(summ.get("favorites_gap"))
        state = (i18n.t("analysis incomplete") if needs_build or unanalyzed
                 else i18n.t("all analysed ✓"))
        scope = "🌐" if self._settings.get("global_search") else "🎯"
        self.cfg.set_library_status(f"{scope}  {library_line} · {state}",
                                     enable_generate=enable_generate,
                                     n_unanalyzed=unanalyzed,
                                     needs_build=needs_build, details=status)

    def _index_summary(self) -> dict:
        return index_summary(self.library.cache, self._embedding_store(),
                             self.library.lib, self.library.global_lib)

    def _global_index_line(self) -> str:
        """One-line global-repo index state — shown in every mode."""
        if self.library.global_lib is not None:
            gn = len(self.library.global_lib.entries)
            gc = sum(1 for e in self.library.global_lib.entries if e.features is not None)
            return i18n.t("🌐 Global index: %s files, %s analyzed") % (
                f"{gn:,}", f"{gc:,}")
        built = planner.music.scan_caches.global_index_count()
        if built:
            return i18n.t("🌐 Global index: %s files built "
                          "(loads on first global search)") % f"{built:,}"
        return i18n.t("🌐 Global index: not built (⚙ Settings to build)")

    def _on_library_error(self, msg: str):
        if self.library.load_bar is not None and self.library.load_bar.running:
            self.library.load_bar.finish()   # the window is open already
        else:
            # Failed before cache_ready: the last session was never restored,
            # and the first edit would write the empty desk over it.
            kept = keep_autosave_copy()
            log.warning("🗂️ Library failed before the restore\n"
                        "session kept as: %s", kept)
            self.loading_dlg.accept()   # accept() bypasses closeEvent
            self.show()
            apply_taskbar_icon(self)
            apply_relaunch_identity(self)
        self.cfg.set_library_status(f"Error loading library:\n{msg}")
        self.statusBar().showMessage(i18n.t("Library error: %s") % msg)
        ask.error(self, "Library Load Error", msg)

    def similar_to_file_offered(self) -> bool:
        """🔎 Similar to a file… is planning work: a player-only install
        has no use for it, as for the decks' Find similar."""
        return app_mode_of(self._settings) != "player"

    def find_similar_to_picked_file(self):
        """🔎 The library menu's Similar to a file…: a music file from
        anywhere, which need not be in the library (it took the place of
        the drop box under the Planning panel, Marcel 2026-12-12)."""
        path = pick_audio_file(self)
        if path:
            self._find_similar_for_file(path)

    def _find_similar_for_file(self, path: str):
        if self._library_still_loading():
            return
        if not self.library.lib or not self.library.cache:
            return
        if not HAS_LIBROSA:
            ask.warn(
                self, "Audio analysis unavailable",
                "Finding similar tracks for a file needs librosa + ffmpeg.\n"
                "Install them, then retry."
            )
            return
        if self.sim_worker and self.sim_worker.isRunning():
            return
        # Global search → match against the whole repo (build the index lazily once);
        # otherwise match against the favorites library only.
        if self._settings.get("global_search"):
            if self.library.global_lib is not None:
                self._start_similar_worker(path, self.library.global_lib)
            else:
                self._ensure_global_lib(then_drop=path)
        else:
            self._start_similar_worker(path, self.library.lib)

    def _start_similar_worker(self, path: str, lib: MusicLibrary):
        if busy_slot_taken(self):
            return
        self.sim_lib = lib
        self.statusBar().showMessage(i18n.t("Analyzing %s …") % Path(path).name)
        self._busy = BusyDialog(self, i18n.t("Analyzing %s …") % Path(path).name)
        self._busy.show_after(500)
        self.sim_worker = SimilarFromFileWorker(
            lib, self.library.cache, path, n=100, min_display=0.5, parent=self)
        self.sim_worker.done.connect(self._on_similar_ready)
        self.sim_worker.error.connect(self._on_similar_error)
        self.sim_worker.start()

    def _on_similar_ready(self, source, results):
        if self._busy:
            self._busy.finish()
        search_lib = getattr(self, "sim_lib", None) or self.library.lib
        scope = (i18n.t("the whole repository") if search_lib is self.library.global_lib
                 else i18n.t("the favorites library"))
        if not results:
            self.statusBar().showMessage("No similar tracks found.")
            entries = getattr(search_lib, "entries", []) or []
            analyzed = sum(1 for e in entries if e.features is not None)
            total = len(entries)
            if analyzed == 0:
                hint = "\n\n" + i18n.t(
                    "Global search is on but the repository isn't analyzed yet — "
                    "open ⚙ Settings → “Build / refresh global audio index”."
                    if search_lib is self.library.global_lib else
                    "No tracks are analyzed yet — run 'Analyze Audio' first.")
            elif analyzed < total:
                running = (getattr(self, "analyzer", None) and self.analyzer.isRunning())
                hint = "\n\n" + (
                    i18n.t("Only %s of %s tracks are analyzed so far (analysis is "
                           "still running). Let analysis finish and try again.")
                    if running else
                    i18n.t("Only %s of %s tracks are analyzed so far. Let analysis "
                           "finish and try again.")) % (f"{analyzed:,}", f"{total:,}")
            else:
                hint = "\n\n" + i18n.t(
                    "All tracks are analyzed — this file just has no close match.")
            ask.inform(
                self, "Similar Tracks",
                i18n.t("No similar tracks found in %s.") % scope + hint
            )
            return
        self.statusBar().showMessage(
            i18n.t("Found %d similar to %s (%s)") % (len(results), source.title[:40], scope))
        SimilarTracksDialog(source, results, self, play_cb=self.prehear,
                            lib=search_lib, cache=self.library.cache,
                            seek_cb=self.prehear_seek,
                            is_global=(search_lib is self.library.global_lib),
                            wishlist_paths=self.current_wishlist_paths()).exec()

    def _on_similar_error(self, msg: str):
        if self._busy:
            self._busy.finish()
        self.statusBar().showMessage("Similar-track analysis failed.")
        ask.error(self, "Analysis Error", msg)

    def _ensure_global_lib(self, then_drop: str | None = None,
                           then_build: Callable[[], None] | None = None):
        """Load the whole repository's library (LibraryService.ensure), then
        resume the drop and/or the build that asked for it."""
        def ready(lib: MusicLibrary):
            self._close_preload_wait()
            if then_drop:
                self._start_similar_worker(then_drop, lib)
            if then_build:
                then_build()

        wait = self.library.ensure(ready, self._close_preload_wait)
        if wait is Wait.NO_FOLDER:
            ask.warn(
                self, "Global search",
                "Set a valid music repository folder in ⚙ Settings first."
            )
        elif wait is Wait.PRELOAD and self.preload_busy is None:
            # The startup preload is at it: wait for that one, not a second.
            self.preload_busy = BusyDialog(self, "Loading repository from cache…")
            self.preload_busy.show_after(200)

    def _close_preload_wait(self):
        busy, self.preload_busy = self.preload_busy, None
        if busy is not None:
            busy.finish()

    def _show_whole_library(self):
        """🌐 in the library browser: list the global index, loading it first."""
        lib = self.library.global_lib
        if lib is not None:
            # Even when empty: loading again would just rescan the repository.
            self.lib_browser.set_whole_entries(lib.entries)
            return
        if not self.library.preload_running():
            self._ensure_global_lib(then_build=self._show_whole_library)
            return
        # The startup preload is at it: wait for that one without a dialog,
        # the window stays usable.
        self.lib_browser.show_whole_loading(True)
        self.statusBar().showMessage(
            "🌐 The whole library is still loading — it is listed when it is there.")
        if not self.whole_waiting:
            self.whole_waiting = True
            self.library.ensure(self._list_waited_whole, self._end_whole_wait)

    def _list_waited_whole(self, lib: MusicLibrary):
        waited = self.whole_waiting
        self._end_whole_wait()
        if waited:
            self.lib_browser.set_whole_entries(lib.entries)

    def _end_whole_wait(self):
        if self.whole_waiting:
            self.whole_waiting = False
            self.lib_browser.show_whole_loading(False)

    def _stop_whole_wait(self):
        """⭐ clicked while 🌐 waits for the preload: the favorites stay. The
        preload goes on and keeps the index for the next 🌐."""
        self.whole_waiting = False
        self.library.forget(self._list_waited_whole)
        self.statusBar().clearMessage()

    def _rescan_repository(self):
        """🔄 Walk the whole repository again, tags only, behind the open window.

        The cached index (`_ensure_global_lib`'s fast path) never walks the
        folder, so what came to the repository since the last walk was missing
        from 🌐 — 3.8k of 54k files. This is that walk without the librosa
        pass, and like the startup scan its progress, pause and stop sit in the
        status bar instead of a modal dialog: unchanged files are reused, but a
        first walk reads tens of thousands of tags."""
        if self._library_still_loading():
            return
        loader = self.library.global_loader
        if loader is not None and loader.isRunning():
            show_toast(self, i18n.t("🌐 The repository is being scanned already."), 2500, error=True)
            return
        gdir = self.repository_folder()
        if gdir is None:
            ask.warn(
                self, "Scan repository",
                "Set a valid music repository folder in ⚙ Settings first.")
            return
        loader = self.make_repository_scanner(gdir)
        self.library.global_loader = loader
        loader.progress.connect(self._on_repository_scan_progress)
        loader.done.connect(self._on_repository_rescanned)
        loader.error.connect(self._on_repository_rescan_error)
        bar = self.library.repo_bar
        if bar is not None:
            loader.cancelled.connect(bar.finish)
            bar.start()
        loader.start()

    def _on_repository_scan_progress(self, done: int, total: int, _name: str, _reused: bool):
        if self.library.repo_bar is not None:
            self.library.repo_bar.set_progress(done, total)

    def _on_repository_rescanned(self, lib: MusicLibrary):
        if self.library.repo_bar is not None:
            self.library.repo_bar.finish()
        self.library.install(lib)
        # The favorites on screen stay there; 🌐 shows the new index next time.
        if self.lib_browser.whole_shown:
            self.lib_browser.set_whole_entries(lib.entries)
        self._refresh_library_status()
        self._show_index_counts(lib)

    def _on_repository_rescan_error(self, msg: str):
        if self.library.repo_bar is not None:
            self.library.repo_bar.finish()
        self.statusBar().showMessage("Global index failed.")
        ask.error(self, "Global Index Error", msg)

    def _show_index_counts(self, lib: MusicLibrary):
        n = len(lib.entries)
        cached = sum(1 for e in lib.entries if e.features is not None)
        self.statusBar().showMessage(
            i18n.t("Global index: %s files, %s analyzed.") % (f"{n:,}", f"{cached:,}"))

    # ── 🌐 The window's side of LibraryService's whole-library load ──────────
    def repository_folder(self) -> str | None:
        gdir = self._settings.get("global_dir")
        return gdir if gdir and Path(gdir).exists() else None

    def make_cache_loader(self) -> GlobalCacheLoader:
        return GlobalCacheLoader(self.library.cache, self, share_from=self.library.lib)

    def make_repository_scanner(self, folder: str) -> GlobalLibraryLoader:
        return GlobalLibraryLoader(self.library.cache, folder, self,
                                   share_from=self.library.lib)

    def open_load_dialog(self) -> bool:
        if busy_slot_taken(self):
            return False
        self._busy = BusyDialog(self, "Loading repository from cache…")
        self._busy.show_after(200)
        return True

    def open_scan_dialog(self, cancel: Callable[[], None]) -> bool:
        if busy_slot_taken(self):
            return False
        # A drop that waited on the startup preload: the walk's own dialog
        # takes over, the wait does not stay open behind it.
        self._close_preload_wait()
        self._busy = BusyDialog(self, "Indexing whole repository…", cancelable=True)
        self._busy.cancel_requested.connect(cancel)
        self._busy.show_after(300)
        return True

    def close_load_dialog(self):
        if self._busy:
            self._busy.finish()

    def show_cached_repository(self, lib: MusicLibrary):
        self._refresh_library_status()
        self.statusBar().showMessage(
            i18n.t("Global library ready from cache — %s files.") % f"{len(lib.entries):,}")

    def show_scanned_repository(self, lib: MusicLibrary):
        self._refresh_library_status()   # add the global-index line to the label
        self._show_index_counts(lib)

    def show_repository_failed(self, msg: str):
        self.statusBar().showMessage("Global index failed.")
        ask.error(self, "Global Index Error", msg)

    def show_repository_cancelled(self):
        self.statusBar().showMessage("Repository scan cancelled.")

    def show_repository_changed(self):
        self.statusBar().showMessage(
            "🌐 The repository changed while it loaded — please try again.")

    def _on_global_error(self, msg: str):
        self.close_load_dialog()
        self.show_repository_failed(msg)

    def _on_global_cancelled(self):
        self.close_load_dialog()
        self.show_repository_cancelled()

    def _build_global_index(self):
        """Settings → 'Build / refresh librosa index': analyze missing audio.

        Asks whether to cover the whole repository, the favorites library, or
        both. 'local' analyzes the already-scanned favorites library directly;
        'global'/'both' scan the repo first, then analyze (scope honoured in
        `_on_global_index_scanned`). Read-only — only the feature cache is written.
        """
        scope = self._ask_index_scope("Build / refresh librosa audio index")
        if scope is None:
            return
        self.librosa_scope = scope
        if scope == "local":
            entries, label = self._scoped_pool("local", "Build librosa index")
            if entries is None:
                return
            self._run_librosa_analysis(entries, label)
            return
        gdir = self._settings.get("global_dir")
        if not gdir or not Path(gdir).exists():
            ask.warn(
                self, "Build librosa index",
                "Set a valid music repository folder first."
            )
            return
        if self.library.global_loader and self.library.global_loader.isRunning():
            return
        if busy_slot_taken(self):
            return
        self._busy = BusyDialog(self, "Scanning repository…", cancelable=True)
        self.library.global_loader = self.make_repository_scanner(gdir)
        self._busy.cancel_requested.connect(self.library.global_loader.cancel)
        self._busy.show_after(300)
        self.library.global_loader.progress.connect(self.show_scan_progress)
        self.library.global_loader.done.connect(self._on_global_index_scanned)
        self.library.global_loader.error.connect(self._on_global_error)
        self.library.global_loader.cancelled.connect(self._on_global_cancelled)
        self.library.global_loader.start()

    def show_scan_progress(self, done: int, total: int, name: str, reused: bool):
        if not self._busy:
            return
        tag = "♻️ " if reused else "🔍 "
        self._busy.set_progress(done, total, tag + name)
        if total > 0:
            self.statusBar().showMessage(
                i18n.t("Scanning repository… %s/%s  (%s left)")
                % (f"{done:,}", f"{total:,}", f"{total - done:,}"))

    def _on_global_index_scanned(self, lib: MusicLibrary):
        if self._busy:
            self._busy.finish()
        self.library.install(lib)
        self._refresh_library_status()
        # 'both' analyzes the repo + favorites library together (deduped by path).
        scope = getattr(self, "librosa_scope", "global")
        if scope == "both" and self.library.lib is not None and self.library.lib.entries:
            seen = set()
            entries = []
            for e in list(lib.entries) + list(self.library.lib.entries):
                k = str(e.path)
                if k in seen:
                    continue
                seen.add(k)
                entries.append(e)
            label = i18n.t("the whole repository + favorites library")
        else:
            entries = lib.entries
            label = i18n.t("the whole repository")
        self._run_librosa_analysis(entries, label)

    # ── ⚙ Settings, the restart offer and the maintenance jobs ──────────────────
    def _keep_audio_profiles(self, values: dict):
        """💾 A profile edited, saved or deleted in ⚙ Settings counts now, not
        on OK: a device defined for a profile must survive a Cancel, a crash
        or a Settings left open. Only the outputs and the profiles come here;
        every other setting still waits for OK."""
        self._settings = {**self._settings, **values}
        saved = save_settings_now(self._settings, report=False)   # its own box below
        log.info("💾 Audio profiles kept without OK\n"
                 "active: %s\n"
                 "saved: %s", values.get("audio_profile"), saved)
        if saved is False:
            ask.warn(
                getattr(self, "settings_dlg", None) or self, i18n.t("⚙  Settings"),
                i18n.t("The settings could not be saved.\n\n"
                       "They apply until the app is closed. Is the settings "
                       "folder writable and the disk not full?"))
        self.audio_device.sync()          # 🔊 the new output, at once
        self._guard_every_headset_volume()   # 🎧 …and if it is a headset, not too loud
        self.audio_device.on_activity()   # 🔇🔕 as after a settings change
        self._sync_sound_badge()

    def _hear_eq(self, part: dict):
        """🎚 An EQ edit in ⚙ Settings, on what plays at once (None: a key
        the settings did not have). Laid over the settings, not into them:
        a save while the dialog is open must not write it. OK saves it."""
        self.audio_device.eq_preview = dict(part)
        self.audio_device.sync_eq()

    def _end_eq_preview(self):
        """The Settings dialog closed without OK: the saved EQ is heard again."""
        self.audio_device.eq_preview = None
        self.audio_device.sync_eq()

    def _open_settings(self, open_tab: str = ""):
        given = dict(self._settings)
        # What a button closes the dialog for (🔄 Rescan, Build ALL, Relearn,
        # 📦 Export venue pack…) runs once the dialog's edits are applied
        # below. The dialog calls it from inside exec(): run there, it saw the
        # old settings, and the build buttons swapped in the dialog's whole
        # dict, so OK found nothing changed (BUG_REVIEW B3.1, B4.6).
        after: list[Callable[[], None]] = []
        n_unanalyzed = (sum(1 for e in self.library.lib.entries if e.features is None)
                        if self.library.lib else 0)
        dlg = SettingsDialog({**self._settings, **self.cart_wall_settings()}, self,
                             callbacks=self._settings_callbacks(after),
                             index_summary=self._index_summary(),
                             n_unanalyzed=n_unanalyzed, open_tab=open_tab)
        # 📊 Library gaps runs from inside this dialog and may want it out of the
        # way (see _show_library_gaps) — leave it a handle while it is open.
        self.settings_dlg = dlg
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        self.settings_dlg = None
        if not accepted:
            self._end_eq_preview()
            dlg.deleteLater()
            return
        # 🎚 OK: the edits heard are in values() and land in the settings
        # below; the sync() there brings them on without a step back between.
        self.audio_device.eq_preview = None
        # Only what the operator changed in the dialog: it hands back the whole
        # dict as it was when it opened, and the evening went on behind it —
        # the 🔕 guard's record of the devices it muted, the master fader.
        values = dlg.values()
        # 🎛 The wall's fade-out and colour are the wall's, kept in its own file.
        wall = {k: values.pop(k) for k in CART_WALL_KEYS if k in values}
        edited = {k: v for k, v in values.items()
                  if k not in given or given[k] != v}
        old = self._settings
        new = forget_offline({**old, **edited}, edited)   # 📁 a pick wins
        # The same pick, but the running look itself edited or deleted:
        # saved already, shown after a restart.
        look_changed = look_changed_between(old, new) or dlg.running_look_touched()
        # Read out: it goes now. It hangs off this window, so otherwise every
        # opening left one more dialog alive, still following the remote hub.
        # Not on its own `finished`: Qt runs that delete as exec() returns,
        # before values() above.
        dlg.deleteLater()
        self._store_settings(new)
        self._acting_desk()._follow_play_sets(old, new)   # 🎛 lists on a set edited move with it
        self._autosave_playlist()
        self._apply_library_settings(old, new)
        self._apply_player_settings(new, edited, wall)
        error_reports.apply_settings(new)   # 🐞 on or off at once, no restart
        planner.music.db_upkeep.apply_settings(new)   # 💾 the next backup goes there
        self._apply_moved_folders(old, new, after)
        self._apply_view_settings(new)
        self._refresh_library_status()   # reflect any search-mode change in the label
        self.statusBar().showMessage("Settings saved.")
        for run in after:   # before a restart could take the window down
            run()
        self._offer_settings_restart(
            media_backend_of(new) != media_backend_of(old), look_changed,
            (new.get("hidden_folders") or []) != (old.get("hidden_folders") or []))

    def _store_settings(self, new: dict):
        """⚙ The dialog's settings become the window's and go to disk."""
        self._settings = new
        set_own_shares(new)
        if save_settings_now(new, report=False) is False:   # its own box below
            ask.warn(
                self, i18n.t("⚙  Settings"),
                i18n.t("The settings could not be saved.\n\n"
                       "They apply until the app is closed. Is the settings "
                       "folder writable and the disk not full?"))

    def _apply_library_settings(self, old: dict, new: dict):
        """📚 What the library reads, files and filters by, at once."""
        planner.playlist.m3u.set_m3u_format(new.get("m3u_format"))
        set_no_class_exclusion(new.get("exclude_no_class"))
        set_dblclick_action(new.get("dblclick_action"))
        set_hidden_folders(new.get("hidden_folders"))
        set_ceremony_match(ceremony_words_of(new), new.get("ceremony_folders"))
        if (ceremony_words_of(new) != ceremony_words_of(old)
                or new.get("ceremony_folders") != old.get("ceremony_folders")):
            self.lib_browser.refilter()   # 🏅 the category filter at once

    def _apply_player_settings(self, new: dict, edited: dict, wall: dict):
        """🔊 What the player sounds and shows like, at once."""
        self.audio_device.sync()   # 🔊 a changed output choice, at once
        self._guard_every_headset_volume()   # 🎧 …and if it is a headset, not too loud
        self.audio_device.on_activity()   # 🔇🔕 a switch flipped there
        self._sync_sound_badge()
        for desk in self.desks:
            desk._sync_dance_len()      # 🏆 per-dance lengths edited: the panel shows them
            desk._sync_big_player_limit()
        self._set_artwork_shown(bool(new.get("show_artwork", True)))
        # ↩ Switched off in ⚙ Settings: the marks it left go with it.
        self._set_remember_pos(bool(setting(new, "remember_pos")))
        self._set_waveform_shown(bool(new.get("show_waveform", True)))
        self._set_time_format(new.get("time_format"))
        self._set_vol_buttons_shown(new.get("vol_buttons", True) is not False)
        for desk in self.desks:
            desk.play_panel.set_single_set_button(
                new.get("single_set_button", True) is not False)
            desk.apply_duck_level()     # 🔉 the buttons name it; a held duck moves to it
        self.apply_cart_settings()  # 🎶 background pads: stop or mute under a title
        self.apply_cart_wall(wall)  # ⏱ 🖌 the wall's fade-out and colour
        # 🖥 An open presenter repaints at once: on another pick, a new picture
        # alone, and its own theme re-coloured under the same pick, which no
        # setting shows. set_theme leaves an unchanged theme alone.
        self._theme_presenter(setting(new, "presenter_theme"),
                              setting(new, "presenter_picture"),
                              setting(new, "presenter_picture_style"))

    def _apply_moved_folders(self, old: dict, new: dict, after: list):
        """📁 The app mode and the folders the settings point at, where they changed."""
        if new.get("app_mode") != old.get("app_mode"):
            # Only visibility — no restart needed, both sides stay wired up.
            self._apply_app_mode()
        if (new.get("global_dir") != old.get("global_dir")
                or (new.get("hidden_folders") or []) != (old.get("hidden_folders") or [])):
            self.library.global_lib = None   # force a rebuild of the global index on next use
        if new.get("playlist_dir") != old.get("playlist_dir") and new.get("playlist_dir"):
            # Apply right away: repoint the learning dir, then rebuild the
            # popularity / co-occurrence index from it (no library rescan).
            planner.config.set_playlist_dir(new["playlist_dir"])
            self._relearn_playlists()
            after[:] = [run for run in after if run != self._relearn_playlists]   # done
        if new.get("library_dir") != old.get("library_dir"):
            ask.inform(
                self, "Settings saved",
                "The favorites library path changed.\n"
                "Restart the app to load the new library."
            )

    def _apply_view_settings(self, new: dict):
        """▶ The preview player, the player's dock and the announcement voice."""
        # Apply the preview-player toggle immediately — don't wait for the next ▶.
        if self.preview:
            if not new.get("preview_player", True):
                self.preview.hide()
            else:
                self._acting_desk()._sync_preview_to_playback()
        # ▶ …the player's dock, if it moved.
        self._apply_player_layout()
        # 🎙 …and the announcement voice: the next call is made in it, and the
        # panel names it under 🔈, with where the call sits against the music.
        voice = str(new.get("announce_voice", "random"))
        for desk in self.desks:
            desk.announcer.set_voice(voice)
            desk.play_panel.set_announce_style(AnnounceStyle.from_settings(new))

    def _settings_callbacks(self, after: list) -> SettingsCallbacks:
        """What the ⚙ Settings dialog's buttons call on `win`. A button that
        closes the dialog is put on `after`, to run once its edits are applied."""
        def later(fn):
            return lambda *args: after.append(partial(fn, *args) if args else fn)

        return SettingsCallbacks(
            build_cb=later(lambda _vals: self._build_global_index()),
            embed_cb=later(self._build_embedding_index),
            all_cb=later(lambda _vals: self._build_all_caches()),
            maintenance_cb=self._run_db_maintenance,
            relearn_cb=later(self._relearn_playlists),
            rescan_cb=later(lambda _vals: self._rescan_repository()),
            analyze_cb=self._analyze_audio,
            loudness_cb=self._analyze_loudness,
            silence_cb=self._analyze_silences,
            pd_cb=self._analyze_pd_highlights,
            lyrics_cb=lambda: self._analyze_lyrics(self._library_paths()),
            vocals_cb=self._analyze_vocals,
            gaps_cb=self._show_library_gaps,
            pd_export_cb=self._export_manual_pd,
            pd_import_cb=self._import_manual_pd,
            backup_restore_cb=self._restore_user_data,
            merge_db_cb=self._merge_database,
            export_db_cb=self._export_database,
            venue_export_cb=later(self._export_venue_pack),
            venue_import_cb=self._import_venue_pack,
            remote_cb=self.start_remote_server,
            remote_running=lambda: self.remote is not None,
            remote_stop_cb=lambda: self.set_remote_running(False),
            remote_changed=self.remote_hub().changed,
            guests_cb=self.open_guest_window,
            controller_cb=self.open_controller_window,
            desk_keys_cb=self.open_desk_keys_window,
            announce_test_cb=lambda style: self._acting_desk()._announce_test(style),
            profiles_cb=self._keep_audio_profiles,
            eq_live_cb=self._hear_eq,
            presenter_live_cb=self._theme_presenter,
            presenter_preview_cb=self._presenter_preview,
            layout_reset_cb=self._reset_layout,
            reset_cb=self._reset_database)

    def _offer_settings_restart(self, backend_changed, look_changed, hidden_changed=False):
        """🔊/🎨/🙈 Offer the restart a startup-only setting needs, last of all."""
        if backend_changed:
            # Last, so everything else is applied and saved before the app may
            # go down: the backend is picked at startup and nowhere else.
            self._offer_restart(
                "🔊 Audio backend",
                "The audio backend is chosen when the app starts, so the new "
                "one takes over after a restart.\n\n"
                "Restart now?")
        elif look_changed:
            # Same reason: the stylesheet hook and the shared row colours are
            # put in place before the first widget is built, so the windows
            # already standing keep the look they were made with.
            self._offer_restart(
                "🎨 Look",
                "The theme, the accent colour and the language are applied "
                "while the app starts, so they take over after a restart.\n\n"
                "Restart now?")
        elif hidden_changed:
            # The favorites are scanned once, at startup: the next load is
            # what leaves the excluded folders out (or brings them back).
            self._offer_restart(
                "🙈 Excluded folders",
                "The library is loaded when the app starts, so the excluded "
                "folders change with the next start.\n\n"
                "Restart now?")

    def _offer_restart(self, title: str, question: str):
        """Ask whether to restart for a setting that only takes effect at
        startup, and do it. The window is closed FIRST — if the operator backs
        out of that (an unsaved playlist, say), nothing is restarted and they
        keep the app they were in."""
        ans = ask.confirm(self, title, question)
        if not ans:
            self.statusBar().showMessage(
                "Saved — it takes effect the next time you start the app.")
            return
        self._close_to_restart(title)

    def install_update(self, command: tuple) -> None:
        """🔔 Close the app, then start the downloaded setup: (program,
        arguments) from shared.update_install. The setup starts the new
        version itself once it is in place."""
        self._close_to_restart("New version", command)

    def _close_to_restart(self, title: str, command: tuple | None = None):
        """Close the window, and once it is closed start `command`, or this
        app again when there is none."""
        # closeEvent restarts once the window is really closed: with music
        # sounding that close is ignored while the music fades out, and the
        # window closes itself after the fade (see _quit_after_fade).
        self.closing.restart = title
        self.closing.restart_command = command
        if not self.close() and not self.closing.quitting:
            self.closing.restart = None   # the operator backed out
            self.closing.restart_command = None

    def _restart_if_asked(self):
        """The restart _offer_restart was answered Yes to, now that the window
        has closed."""
        title = self.closing.restart
        if title is None:
            return
        command = self.closing.restart_command
        self.closing.restart = None
        self.closing.restart_command = None
        started = start_detached(*command) if command else restart_app()
        if started:
            QApplication.quit()
        elif command:
            ask.warn(None, title, "Could not start the setup — please start "
                                  "the app again yourself.")
        else:
            ask.warn(
                None, title,
                "Could not start a new instance — please start the app again "
                "yourself.")
