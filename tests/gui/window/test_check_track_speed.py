#!/usr/bin/env python3
"""🎵 Check music speed measures an unanalyzed title off the GUI thread.

Run:  py -m unittest tests.gui.window.test_check_track_speed -v

A title without cached features is measured on the spot with a full librosa
analysis: several seconds the first time (measured 7.8 s cold), and the
window stood frozen behind a wait cursor all that while.
"""

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication, QMainWindow

import gui.window.main_music as mm
import planner.music.analysis
import planner.music.audio_cache
import planner.music.db
from gui.window.main_allcache import AllCacheMixin
from gui.window.main_music import MusicCheckMixin
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])


class _Host(QMainWindow, MusicCheckMixin):
    _run_behind_busy = AllCacheMixin._run_behind_busy
    BEATS_PER_BAR = {"SW": 3}
    TEMPO_RATIOS = (1.0,)

    def __init__(self):
        super().__init__()
        self.library = SimpleNamespace(cache=None)


class CheckTrackSpeedTest(unittest.TestCase):

    def setUp(self):
        self.win = _Host()
        self.addCleanup(reap_widget, self.win)
        self.dialog = self.patch(mm, "MusicSpeedDialog")
        self.patch(mm, "get_tag_bpm", return_value=None)
        self.patch(planner.music.analysis, "HAS_LIBROSA", True)
        self.on_gui_thread = []

        def analyze(path, prior):
            self.on_gui_thread.append(QThread.currentThread() is app.thread())
            return SimpleNamespace(bpm=87.0)
        self.patch(planner.music.audio_cache.AudioCache, "_analyze_file", side_effect=analyze)

    def patch(self, target, name, *args, **kw):
        patcher = mock.patch.object(target, name, *args, **kw)
        found = patcher.start()
        self.addCleanup(patcher.stop)
        return found

    def entry(self):
        return SimpleNamespace(path=Path("C:/m/Waltz LW 29.mp3"), dance="SW",
                               bpm=29, title="Waltz", features=None)

    # ===== Acceptance criteria =====

    def test_the_analysis_runs_off_the_gui_thread(self):
        self.win._check_track_speed(self.entry())
        self.assertEqual(self.on_gui_thread, [False])

    # ===== Core behavior =====

    def test_the_measured_tempo_reaches_the_dialog_and_the_entry(self):
        entry = self.entry()
        self.win._check_track_speed(entry)
        self.assertEqual(self.dialog.call_args.args[5], 87.0)
        self.assertEqual(entry.features.bpm, 87.0)

    def test_a_failed_analysis_still_opens_the_dialog_without_a_tempo(self):
        planner.music.audio_cache.AudioCache._analyze_file.side_effect = OSError("gone")
        self.win._check_track_speed(self.entry())
        self.assertEqual(self.dialog.call_args.args[5], 0.0)


if __name__ == "__main__":
    unittest.main()
