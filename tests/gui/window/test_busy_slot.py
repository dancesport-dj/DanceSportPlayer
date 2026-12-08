#!/usr/bin/env python3
"""Two jobs never share the window's one busy dialog slot.

Run:  py -m unittest tests.gui.window.test_busy_slot -v

The analysis passes, the 🌐 loads and the warm-up build all park their
please-wait dialog in `self._busy`, and every one of them finishes "the" busy
dialog when it ends. The dialog only shows (and only blocks the window) after
a few hundred ms, so a second job started in that gap took the slot: the first
job's end then closed the second job's dialog, and its own, never finished,
showed up a moment later as an application-modal box that nothing would ever
close again.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_busy_slot_"))

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication, QMessageBox

from planner.music.library import MusicLibrary
from tests.qt_test_support import reap_widget, stub_window_startup


class _Pass(QObject):
    """A library pass that runs only when the test says so."""
    progress = Signal(int, int, int, str, float)
    done = Signal(int, int)
    cancelled = Signal(int)
    error = Signal(str)

    def __init__(self):
        super().__init__()
        self.started = False

    def cancel(self):
        pass

    def start(self):
        self.started = True


class _Similar(QObject):
    done = Signal(object, list)
    error = Signal(str)
    started_any = []

    def __init__(self, *_a, **_k):
        super().__init__()

    def start(self):
        _Similar.started_any.append(self)


class BusySlotTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        _Similar.started_any = []

    # ===== Acceptance criteria =====

    def test_a_job_started_meanwhile_cannot_strand_the_first_jobs_dialog(self):
        from gui.window import main_global
        first = _Pass()
        self.win._run_library_pass(first, "Analyzing…", "🔬", "Analysis", "tracks")
        busy_first = self.win._busy
        assert busy_first is not None
        with mock.patch.object(main_global, "SimilarFromFileWorker", _Similar):
            self.win._start_similar_worker(str(Path("x.mp3")), MusicLibrary())
        first.done.emit(3, 0)
        self.assertTrue(busy_first.cancelled,
                        "the first job's dialog was left to show for ever")
        busy_now = self.win._busy
        if _Similar.started_any:
            # Had the second one run, its dialog must still be up for it.
            assert busy_now is not None
            self.assertFalse(busy_now.cancelled)

    # ===== Core behavior =====

    def test_a_job_starts_normally_once_the_last_one_ended(self):
        from gui.window import main_global
        first = _Pass()
        self.win._run_library_pass(first, "Analyzing…", "🔬", "Analysis", "tracks")
        first.done.emit(3, 0)
        with mock.patch.object(main_global, "SimilarFromFileWorker", _Similar):
            self.win._start_similar_worker(str(Path("x.mp3")), MusicLibrary())
        self.assertEqual(len(_Similar.started_any), 1)

    def test_a_second_pass_waits_for_the_first(self):
        first, second = _Pass(), _Pass()
        self.win._run_library_pass(first, "Analyzing…", "🔬", "Analysis", "tracks")
        self.win._run_library_pass(second, "Loudness…", "📊", "Loudness", "tracks")
        self.assertFalse(second.started)

    def test_a_pass_that_cannot_start_says_so_and_leaves_no_worker_behind(self):
        """Review 2026-12-07: the refused worker stayed a child of the window
        for good, and the caller was told the pass had started."""
        first, second = _Pass(), _Pass()
        second.setParent(self.win)
        self.win._run_library_pass(first, "Analyzing…", "🔬", "Analysis", "tracks")
        self.assertFalse(self.win._run_library_pass(
            second, "Loudness…", "📊", "Loudness", "tracks"))
        self.assertNotIn(second, self.win.findChildren(_Pass))


class _Worker(_Pass):
    """An index worker that records whether it was started."""
    report = Signal(dict)
    started_any = []

    def __init__(self, *_a, **_k):
        super().__init__()

    def start(self):
        _Worker.started_any.append(self)


class IndexJobsWaitTest(unittest.TestCase):
    """The audio index, the 🧠 embedding index and "Build ALL caches" park
    their dialog in the same slot as everything else."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        _Worker.started_any = []
        self.entries = [mock.Mock(features=None, dance="SW", path=Path("x.mp3"))]
        for patch in (
                mock.patch.object(self.win.library, "cache", object()),
                mock.patch.object(QMessageBox, "question",
                                  return_value=QMessageBox.StandardButton.Yes),
                mock.patch.object(type(self.win), "_run_behind_busy",
                                  lambda *_a: ""),
                mock.patch.object(type(self.win), "_stop_background_analysis",
                                  lambda *_a: None)):
            patch.start()
            self.addCleanup(patch.stop)

    def _first_job_running(self):
        first = _Pass()
        self.win._run_library_pass(first, "Analyzing…", "🔬", "Analysis", "tracks")
        busy = self.win._busy
        assert busy is not None
        return busy

    # ===== Acceptance criteria =====

    def test_the_audio_index_waits_for_a_running_job(self):
        from gui.window import main_embed
        busy = self._first_job_running()
        with mock.patch.object(main_embed, "AudioAnalyzer", _Worker):
            self.win._run_librosa_analysis(self.entries, "Favorites")
        self.assertEqual(_Worker.started_any, [])
        self.assertIs(self.win._busy, busy)

    def test_the_embedding_index_waits_for_a_running_job(self):
        from gui.window import main_embed
        from planner.music import embeddings as ae
        busy = self._first_job_running()
        with mock.patch.object(main_embed, "EmbeddingIndexWorker", _Worker), \
                mock.patch.object(ae, "EmbeddingStore", mock.Mock()), \
                mock.patch.object(type(self.win), "_embedding_pool",
                                  lambda *_a: (self.entries, "Favorites")):
            self.win._do_build_embedding_index({}, ae.MODEL_CHROMA, "fav")
        self.assertEqual(_Worker.started_any, [])
        self.assertIs(self.win._busy, busy)

    def test_build_all_caches_waits_for_a_running_job(self):
        from gui.window import main_allcache
        busy = self._first_job_running()
        with mock.patch.object(main_allcache, "AudioAnalyzer", _Worker), \
                mock.patch.object(type(self.win), "_scoped_pool",
                                  lambda *_a: (self.entries, "Favorites")), \
                mock.patch.object(type(self.win), "_plan_allcache",
                                  lambda *_a: ("", ["librosa"], [])), \
                mock.patch.object(type(self.win), "_ask_lyrics_too", lambda *_a: False):
            self.win._do_build_all_caches("fav")
        self.assertEqual(_Worker.started_any, [])
        self.assertIs(self.win._busy, busy)
        self.assertIsNone(getattr(self.win, "allcache", None))

    # ===== Core behavior =====

    def test_the_audio_index_starts_once_the_last_job_ended(self):
        from gui.window import main_embed
        self._first_job_running().finish()
        with mock.patch.object(main_embed, "AudioAnalyzer", _Worker):
            self.win._run_librosa_analysis(self.entries, "Favorites")
        self.assertEqual(len(_Worker.started_any), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
