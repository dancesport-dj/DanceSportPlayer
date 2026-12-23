#!/usr/bin/env python3
"""🌐 The whole library loads from the cache in the background after startup.

Run:  py -m unittest tests.gui.test_whole_library_preload -v

Marcel: "loading repository from cache takes a while" — the first 🌐 of a
session waited 12-15 s behind "Loading repository from cache…" (46 204
titles: rebuilding the entries, then their playlist popularity). Asked to
choose, he picked "load the index in the background after startup": once the
favorites are loaded, the same cache load runs in a thread with nothing on
screen, so the first 🌐, ≈ global search or repository index finds it ready.

Clicked while it still runs, nothing loads twice: 🌐 waits for that load
without a dialog (the window stays usable, the 🌐 button says it is loading,
the list comes when the load is done); a ≈ drop or an index build still waits
behind the usual one. A repository never walked is left alone — the walk is
minutes, and stays a click. A preload that fails says nothing, unless
someone was waiting for it.

The load itself and who waits for it live in LibraryService
(tests/gui/window/test_library_service.py); here is what the window does
around it, with fake loader threads behind the real service.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_preload_"))

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QMainWindow

import gui.workers
from gui.window import main_global as mg
from gui.window.library_service import LibraryService
from planner.models import MusicEntry
from shared import ask
from tests.qt_test_support import FakeRepositoryLoader, reap_widget

app = QApplication.instance() or QApplication([])


def _lib(n=2):
    return mock.Mock(entries=[MusicEntry(path=Path(rf"C:\repo\{i}.mp3"), title=f"T{i}")
                              for i in range(n)])


class _Host(QMainWindow, mg.GlobalIndexMixin):
    def __init__(self, gdir):
        super().__init__()
        self.library = LibraryService(self)
        self.library.lib = _lib(1)
        self.library.cache = mock.Mock()
        self._settings = {"global_dir": gdir}
        self._busy = None
        self.preload_busy = None
        self.whole_waiting = False
        self.lib_browser = mock.Mock()
        self.refreshed = 0

    def _refresh_library_status(self, enable_generate=False):
        self.refreshed += 1


class _Base(unittest.TestCase):

    def setUp(self):
        self.caches = []
        self.walks = []
        self.loader_cls = self.patch(mg, "GlobalCacheLoader",
                                     side_effect=self.loader(self.caches))
        self.patch(mg, "GlobalLibraryLoader", side_effect=self.loader(self.walks))
        self.busy_cls = self.patch(mg, "BusyDialog")
        self.busy_cls.return_value.is_finished.return_value = True
        self.count = self.patch(mg.planner.music.scan_caches, "global_index_count",
                                return_value=46204)
        self.critical = self.patch(ask, "error")
        self.win = _Host(tempfile.mkdtemp(prefix="dp_preload_dir_"))
        self.addCleanup(reap_widget, self.win)

    @staticmethod
    def loader(made):
        def make(*_a, **_kw):
            made.append(FakeRepositoryLoader())
            return made[-1]
        return make

    def patch(self, target, name, **kw):
        patcher = mock.patch.object(target, name, **kw)
        found = patcher.start()
        self.addCleanup(patcher.stop)
        return found

    def preload(self):
        self.win.library.preload()
        return self.caches[-1]


class StartTest(_Base):

    def test_it_loads_the_cache_quietly_with_the_favorites_popularity(self):
        loader = self.preload()
        self.loader_cls.assert_called_once_with(self.win.library.cache, self.win,
                                                share_from=self.win.library.lib,
                                                folder=self.win._settings["global_dir"])
        self.assertTrue(loader.isRunning())
        self.busy_cls.assert_not_called()

    def test_the_end_of_the_startup_load_starts_it(self):
        self.win.lib_browser = mock.Mock()
        self.win.tourney_tree = mock.Mock()
        self.win._sync_loudness_available = mock.Mock()
        self.patch(mg, "learn_instrumental_probs")
        self.patch(mg, "apply_vocal_shares")
        self.win._schedule_background_analysis = mock.Mock()
        with mock.patch.object(self.win.library, "preload") as preload:
            self.win._finish_library_load(self.win.library.lib, "ready")
            for _ in range(20):
                app.processEvents()
        preload.assert_called_once()
        self.win._schedule_background_analysis.assert_called_once_with()
        self.assertEqual(self.win.statusBar().currentMessage(), "ready")

    def test_the_startup_steps_end_with_their_window(self):
        """Closed during startup: the steps left must not run against widgets
        that are gone (they only failed quietly behind the step guard)."""
        win = _Host(tempfile.mkdtemp(prefix="dp_preload_dir_"))
        win.lib_browser = mock.Mock()
        win.tourney_tree = mock.Mock()
        win._sync_loudness_available = mock.Mock()
        win._schedule_background_analysis = mock.Mock()
        learn = self.patch(mg, "learn_instrumental_probs")
        self.patch(mg, "apply_vocal_shares")
        win._finish_library_load(win.library.lib, "ready")
        win.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)   # gone before any step
        for _ in range(20):
            app.processEvents()
        learn.assert_not_called()


class WaitTest(_Base):

    def test_a_click_meanwhile_waits_without_a_dialog(self):
        """Marcel: the window must stay usable while the whole library loads."""
        loader = self.preload()
        browser = self.win.lib_browser
        self.win._show_whole_library()
        self.win._show_whole_library()   # clicked twice
        self.assertEqual(len(self.caches), 1, "no second load")
        self.busy_cls.assert_not_called()
        browser.show_whole_loading.assert_called_with(True)
        self.assertIn("loading", self.win.statusBar().currentMessage())
        browser.set_whole_entries.assert_not_called()
        repo = _lib(3)
        loader.finish(repo)
        browser.show_whole_loading.assert_called_with(False)
        browser.set_whole_entries.assert_called_once_with(repo.entries)
        self.assertIs(self.win.library.global_lib, repo)
        self.assertFalse(self.win.whole_waiting)

    def test_going_back_meanwhile_keeps_the_favorites_on_screen(self):
        loader = self.preload()
        self.win._show_whole_library()
        self.win._stop_whole_wait()        # ⭐ clicked again while it loads
        self.assertFalse(self.win.whole_waiting)
        repo = _lib(3)
        loader.finish(repo)
        self.win.lib_browser.set_whole_entries.assert_not_called()
        self.assertIs(self.win.library.global_lib, repo, "kept for the next click")

    def test_going_back_meanwhile_leaves_a_failed_preload_unannounced(self):
        """Nobody waits any more after ⭐: no error box for a load not asked for."""
        loader = self.preload()
        self.win._show_whole_library()
        self.win._stop_whole_wait()
        with self.assertLogs("dancesport.gui.global", "WARNING"):
            loader.fail("disk gone")
        self.critical.assert_not_called()

    def test_going_back_meanwhile_walks_no_empty_repository(self):
        """⭐ after 🌐, then the preload finds an empty index: the minutes-long
        walk is a click, not something that starts by itself."""
        loader = self.preload()
        self.win._show_whole_library()
        self.win._stop_whole_wait()
        loader.finish(_lib(0))
        self.assertEqual(self.walks, [])

    def test_a_click_meanwhile_takes_a_newer_rescan(self):
        loader = self.preload()
        self.win._show_whole_library()
        self.win.lib_browser.whole_shown = False
        newer = _lib(5)
        self.win._on_repository_rescanned(newer)   # a 🔄 rescan finished first
        loader.finish(_lib(3))
        self.assertIs(self.win.library.global_lib, newer)
        self.win.lib_browser.set_whole_entries.assert_called_once_with(newer.entries)

    def test_a_drop_meanwhile_is_searched_once_it_is_there(self):
        loader = self.preload()
        start = self.patch(self.win, "_start_similar_worker")
        self.win._ensure_global_lib(then_drop="C:/a.mp3")
        self.busy_cls.return_value.show_after.assert_called_once()
        repo = _lib(3)
        loader.finish(repo)
        self.busy_cls.return_value.finish.assert_called_once()
        self.assertIsNone(self.win.preload_busy)
        start.assert_called_once_with("C:/a.mp3", repo)

    def test_a_drop_on_an_empty_preload_shows_one_dialog_at_a_time(self):
        """The walk brings its own dialog: the preload's wait gives way to it
        instead of staying open behind it until the walk ends."""
        dialogs = []
        self.busy_cls.side_effect = lambda *_a, **_kw: dialogs.append(mock.Mock()) or dialogs[-1]
        loader = self.preload()
        self.win._ensure_global_lib(then_drop="C:/a.mp3")
        loader.finish(_lib(0))
        self.assertEqual(len(self.walks), 1)
        wait, walk = dialogs
        wait.finish.assert_called_once()
        walk.finish.assert_not_called()
        self.assertIsNone(self.win.preload_busy)

    def test_a_drop_meanwhile_takes_a_newer_rescan(self):
        loader = self.preload()
        start = self.patch(self.win, "_start_similar_worker")
        self.win._ensure_global_lib(then_drop="C:/a.mp3")
        newer = _lib(5)
        self.win._on_repository_rescanned(newer)   # a 🔄 rescan finished first
        loader.finish(_lib(3))
        self.assertIs(self.win.library.global_lib, newer)
        start.assert_called_once_with("C:/a.mp3", newer)

    def test_a_drop_and_a_click_meanwhile_both_get_it(self):
        loader = self.preload()
        start = self.patch(self.win, "_start_similar_worker")
        self.win._show_whole_library()
        self.win._ensure_global_lib(then_drop="C:/a.mp3")
        repo = _lib(3)
        loader.finish(repo)
        self.busy_cls.return_value.finish.assert_called_once()
        start.assert_called_once_with("C:/a.mp3", repo)
        self.win.lib_browser.set_whole_entries.assert_called_once_with(repo.entries)

    def test_two_builds_meanwhile_both_run(self):
        """One waiter list: a second request no longer replaces the first
        (`pending_after_global` was a single slot)."""
        loader = self.preload()
        first, second = mock.Mock(), mock.Mock()
        self.win._ensure_global_lib(then_build=first)
        self.win._ensure_global_lib(then_build=second)
        self.busy_cls.assert_called_once()   # one dialog for both
        loader.finish(_lib(3))
        first.assert_called_once_with()
        second.assert_called_once_with()

    def test_a_click_on_an_empty_preload_walks_the_repository(self):
        loader = self.preload()
        self.win._show_whole_library()
        loader.finish(_lib(0))
        self.assertEqual(len(self.walks), 1)
        walked = _lib(4)
        self.walks[0].finish(walked)
        self.win.lib_browser.set_whole_entries.assert_called_once_with(walked.entries)

    def test_a_failure_someone_waited_for_is_shown(self):
        loader = self.preload()
        self.win._show_whole_library()
        with self.assertLogs("dancesport.gui.global", "WARNING"):
            loader.fail("disk gone")
        self.busy_cls.assert_not_called()
        self.win.lib_browser.show_whole_loading.assert_called_with(False)
        self.critical.assert_called_once()
        self.assertFalse(self.win.whole_waiting)


class WaitingButtonTest(unittest.TestCase):

    def test_the_button_says_it_is_loading_until_the_list_is_there(self):
        from gui.library_browser import LibraryBrowser
        pane = LibraryBrowser()
        self.addCleanup(reap_widget, pane)
        btn = pane.source_btn
        pane.show_whole_loading(True)
        self.assertEqual(btn.text(), "⏳ Whole library…")
        self.assertTrue(btn.isChecked())
        pane.set_whole_entries(_lib(2).entries)
        self.assertEqual(btn.text(), "🌐 Whole library")

    def test_a_failed_load_puts_the_favorites_back_on_the_button(self):
        from gui.library_browser import LibraryBrowser
        pane = LibraryBrowser()
        self.addCleanup(reap_widget, pane)
        pane.show_whole_loading(True)
        pane.show_whole_loading(False)
        self.assertEqual(pane.source_btn.text(), "⭐ Favorites")
        self.assertFalse(pane.source_btn.isChecked())


class LoaderPriorityTest(unittest.TestCase):

    def test_the_cache_load_keeps_its_priority_so_it_cannot_starve_the_gui(self):
        """Its pure-Python work holds the lock the GUI needs: at the lowest
        priority a busy PC can leave it unscheduled with the lock held."""
        loader = gui.workers.GlobalCacheLoader(mock.Mock())
        self.addCleanup(loader.deleteLater)
        with (mock.patch.object(gui.workers.MusicLibrary, "load_from_global_cache"),
              mock.patch.object(gui.workers, "GlobalScanCache"),
              mock.patch.object(gui.workers, "lower_thread_priority") as lower):
            loader.run()
        lower.assert_not_called()


if __name__ == "__main__":
    unittest.main()
