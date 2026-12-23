#!/usr/bin/env python3
"""🌐 The whole library's lifecycle in LibraryService, across its seam.

Run:  py -m unittest tests.gui.window.test_library_service -v

The service loads the whole repository's library for whoever asks (`ensure`):
from the warm cache, by walking the folder when the cache is cold, or by
joining the quiet load that starts after startup (`preload`). Each request is
answered exactly once, ready or ended. What a load shows goes through the
window's side of the seam; here a recording fake stands in for it, and fake
loaders send the signals the real threads would.
"""
import os
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QObject

from gui.window import library_service as ls
from gui.window.library_service import LibraryService, Wait
from planner.models import MusicEntry
from tests.qt_test_support import FakeRepositoryLoader

FOLDER = "C:/repo"


def _lib(n=2):
    return mock.Mock(entries=[MusicEntry(path=Path(rf"C:\repo\{i}.mp3"), title=f"T{i}")
                              for i in range(n)])


class _Ui(QObject):
    """The window's side: records what a load shows."""

    def __init__(self):
        super().__init__()
        self.folder = FOLDER
        self.slot_free = True
        self.shown = []
        self.loaders = []
        self.scanners = []
        self.cancel = None

    def repository_folder(self):
        return self.folder

    def make_cache_loader(self):
        self.loaders.append(FakeRepositoryLoader())
        return self.loaders[-1]

    def make_repository_scanner(self, folder):
        self.scanners.append(FakeRepositoryLoader())
        return self.scanners[-1]

    def open_load_dialog(self):
        self.shown.append("load dialog")
        return self.slot_free

    def open_scan_dialog(self, cancel):
        self.shown.append("scan dialog")
        self.cancel = cancel
        return self.slot_free

    def close_load_dialog(self):
        self.shown.append("closed")

    def show_scan_progress(self, done, total, name, reused):
        self.shown.append(("progress", done, total))

    def show_cached_repository(self, lib):
        self.shown.append(("cached", lib))

    def show_scanned_repository(self, lib):
        self.shown.append(("scanned", lib))

    def show_repository_failed(self, msg):
        self.shown.append(("failed", msg))

    def show_repository_cancelled(self):
        self.shown.append("cancelled")

    def show_repository_changed(self):
        self.shown.append("changed")


class _Request:
    """One caller of `ensure`: what it was answered, in order."""

    def __init__(self):
        self.answers = []

    def ready(self, lib):
        self.answers.append(("ready", lib))

    def ended(self):
        self.answers.append("ended")


class _Base(unittest.TestCase):

    def setUp(self):
        patcher = mock.patch.object(ls.planner.music.scan_caches, "global_index_count",
                                    return_value=46204)
        self.count = patcher.start()
        self.addCleanup(patcher.stop)
        self.ui = _Ui()
        self.service = LibraryService(self.ui)
        self.service.lib = _lib(1)
        self.service.cache = mock.Mock()

    def ask(self):
        request = _Request()
        wait = self.service.ensure(request.ready, request.ended)
        return request, wait

    def preload(self):
        self.service.preload()
        return self.ui.loaders[-1]


# ===== Acceptance criteria =====

class AnsweredOnceTest(_Base):

    def test_everyone_waiting_gets_the_library_once(self):
        first, wait = self.ask()
        second, joined = self.ask()
        self.assertEqual((wait, joined), (Wait.LOAD, Wait.LOAD))
        self.assertEqual(len(self.ui.loaders), 1, "joined, not loaded twice")
        repo = _lib(3)
        self.ui.loaders[0].finish(repo)
        self.ui.loaders[0].fail("late")   # nothing left to answer
        self.assertEqual(first.answers, [("ready", repo)])
        self.assertEqual(second.answers, [("ready", repo)])

    def test_an_error_ends_everyone_waiting(self):
        first, _ = self.ask()
        second, _ = self.ask()
        self.ui.loaders[0].fail("disk gone")
        self.assertEqual((first.answers, second.answers), (["ended"], ["ended"]))
        self.assertEqual(self.ui.shown[-2:], ["closed", ("failed", "disk gone")])
        self.assertEqual(self.service.waiters, [])

    def test_a_request_that_cannot_load_is_ended_at_once(self):
        self.ui.folder = None
        request, wait = self.ask()
        self.assertEqual((wait, request.answers), (Wait.NO_FOLDER, ["ended"]))
        self.ui.folder = FOLDER
        self.ui.slot_free = False   # another job's busy dialog
        request, wait = self.ask()
        self.assertEqual((wait, request.answers), (Wait.REFUSED, ["ended"]))
        self.assertEqual(self.ui.loaders, [])


# ===== Core behavior =====

class EnsureTest(_Base):

    def test_a_built_index_loads_from_the_warm_cache(self):
        request, _ = self.ask()
        self.assertEqual(self.ui.shown, ["load dialog"])
        self.assertTrue(self.ui.loaders[0].isRunning())
        self.assertEqual(self.ui.scanners, [])
        repo = _lib(3)
        self.ui.loaders[0].finish(repo)
        repo.share_playlist_index_from.assert_called_once_with(self.service.lib)
        self.assertIs(self.service.global_lib, repo)
        self.assertEqual(self.ui.shown[1:], ["closed", ("cached", repo)])
        self.assertEqual(request.answers, [("ready", repo)])

    def test_a_rescan_finished_meanwhile_is_not_overwritten(self):
        """Review 2026-12-22 WA6: 🌐 clicked during a 🔄 rescan. The cache was
        read before the rescan ended, and its older index won."""
        request, _ = self.ask()
        newer = _lib(5)
        self.service.install(newer)
        self.ui.loaders[0].finish(_lib(3))
        self.assertIs(self.service.global_lib, newer)
        self.assertEqual(request.answers, [("ready", newer)])
        self.assertEqual(self.ui.shown, ["load dialog", "closed"])

    def test_a_cold_cache_walks_the_repository(self):
        self.count.return_value = 0
        request, wait = self.ask()
        self.assertEqual(wait, Wait.LOAD)
        scan = self.ui.scanners[0]
        self.assertIs(self.service.global_loader, scan)
        scan.progress.emit(3, 10, "a.mp3", False)
        self.ui.cancel()
        self.assertTrue(scan.cancel_asked)
        repo = _lib(4)
        scan.finish(repo)
        self.assertEqual(self.ui.shown, ["scan dialog", ("progress", 3, 10), "closed",
                                         ("scanned", repo)])
        self.assertEqual(request.answers, [("ready", repo)])

    def test_a_walk_of_a_folder_changed_meanwhile_is_thrown_away(self):
        """Review 2026-12-22 WB9: the old folder's index was installed."""
        self.count.return_value = 0
        request, _ = self.ask()
        self.service.global_lib = None     # ⚙ Settings: another folder
        self.ui.scanners[0].finish(_lib(4))
        self.assertIsNone(self.service.global_lib)
        self.assertEqual(request.answers, ["ended"])
        self.assertEqual(self.ui.shown, ["scan dialog", "closed", "changed"])

    def test_a_cache_load_does_not_outdate_a_walk(self):
        self.service.note_walk()
        self.service.install(_lib(3))
        self.assertTrue(self.service.walk_is_current())

    def test_a_second_request_joins_the_walk(self):
        self.count.return_value = 0
        self.ask()
        _, wait = self.ask()
        self.assertEqual(wait, Wait.LOAD)
        self.assertEqual(len(self.ui.scanners), 1)

    def test_an_empty_cache_falls_back_to_a_walk(self):
        request, _ = self.ask()
        self.ui.loaders[0].finish(_lib(0))
        self.assertIsNone(self.service.global_lib)
        self.assertEqual(request.answers, [], "still waiting, for the walk")
        walked = _lib(4)
        self.ui.scanners[0].finish(walked)
        self.assertEqual(request.answers, [("ready", walked)])

    def test_a_walk_running_for_something_else_ends_the_request(self):
        """🔄 or the librosa index build walks: their end answers nobody."""
        self.count.return_value = 0
        self.service.global_loader = mock.Mock(**{"isRunning.return_value": True})
        request, wait = self.ask()
        self.assertEqual((wait, request.answers), (Wait.REFUSED, ["ended"]))
        self.assertEqual(self.ui.scanners, [])

    def test_a_cancelled_walk_ends_the_request(self):
        self.count.return_value = 0
        request, _ = self.ask()
        self.ui.scanners[0].cancelled.emit()
        self.assertEqual(request.answers, ["ended"])
        self.assertEqual(self.ui.shown[-2:], ["closed", "cancelled"])

    def test_install_shares_the_favorites_counts(self):
        repo = _lib(3)
        gen = self.service.global_gen
        self.service.install(repo)
        repo.share_playlist_index_from.assert_called_once_with(self.service.lib)
        self.assertIs(self.service.global_lib, repo)
        self.assertEqual(self.service.global_gen, gen + 1)


class PreloadTest(_Base):

    def test_it_loads_the_cache_quietly(self):
        loader = self.preload()
        self.assertTrue(loader.isRunning())
        self.assertIs(self.service.preloader, loader)
        self.assertTrue(self.service.preload_running())
        self.assertEqual(self.ui.shown, [], "no dialog")

    def test_nobody_waiting_keeps_it_for_the_first_click(self):
        repo = _lib(3)
        self.preload().finish(repo)
        self.assertIs(self.service.global_lib, repo)
        self.assertEqual(self.ui.shown, [("cached", repo)])

    def test_a_request_meanwhile_joins_it_without_a_dialog(self):
        loader = self.preload()
        request, wait = self.ask()
        self.assertEqual(wait, Wait.PRELOAD)
        self.assertEqual(len(self.ui.loaders), 1)
        repo = _lib(3)
        loader.finish(repo)
        self.assertEqual(request.answers, [("ready", repo)])
        self.assertNotIn("load dialog", self.ui.shown)

    def test_an_empty_index_starts_no_walk_unasked(self):
        self.preload().finish(_lib(0))
        self.assertIsNone(self.service.global_lib)
        self.assertEqual(self.ui.scanners, [])

    def test_an_empty_index_someone_waits_for_is_walked(self):
        loader = self.preload()
        request, _ = self.ask()
        loader.finish(_lib(0))
        walked = _lib(4)
        self.ui.scanners[0].finish(walked)
        self.assertEqual(request.answers, [("ready", walked)])

    def test_a_newer_index_meanwhile_is_served_not_overwritten(self):
        loader = self.preload()
        request, _ = self.ask()
        newer = _lib(5)
        self.service.install(newer)   # a 🔄 rescan finished first
        loader.finish(_lib(3))
        self.assertIs(self.service.global_lib, newer)
        self.assertEqual(request.answers, [("ready", newer)])

    def test_an_index_dropped_meanwhile_is_not_brought_back(self):
        """⚙ Settings pointed the repository elsewhere while the preload ran."""
        loader = self.preload()
        request, _ = self.ask()
        self.service.global_lib = None
        loader.finish(_lib(3))
        self.assertIsNone(self.service.global_lib)
        self.assertEqual(request.answers, ["ended"])
        self.assertEqual(self.ui.shown, ["changed"])

    def test_a_failure_nobody_waited_for_says_nothing(self):
        loader = self.preload()
        with self.assertLogs("dancesport.gui.global", "WARNING"):
            loader.fail("disk gone")
        self.assertEqual(self.ui.shown, [])

    def test_a_failure_someone_waited_for_is_shown(self):
        loader = self.preload()
        request, _ = self.ask()
        with self.assertLogs("dancesport.gui.global", "WARNING"):
            loader.fail("disk gone")
        self.assertEqual(request.answers, ["ended"])
        self.assertEqual(self.ui.shown, [("failed", "disk gone")])


# ===== Coverage and null checks =====

class PreloadSkippedTest(_Base):

    def test_a_repository_never_walked_is_left_for_a_click(self):
        self.count.return_value = 0
        self.service.preload()
        self.assertEqual(self.ui.loaders, [])

    def test_without_a_repository_folder_nothing_loads(self):
        self.ui.folder = None
        self.service.preload()
        self.assertEqual(self.ui.loaders, [])

    def test_a_loaded_or_loading_repository_is_not_loaded_again(self):
        self.service.global_lib = _lib()
        self.service.preload()
        self.service.global_lib = None
        self.service.global_loader = mock.Mock(**{"isRunning.return_value": True})
        self.service.preload()
        self.assertEqual(self.ui.loaders, [])

    def test_without_a_favorites_library_nothing_is_shared(self):
        self.service.lib = None
        repo = _lib(3)
        self.service.install(repo)
        repo.share_playlist_index_from.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
