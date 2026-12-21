#!/usr/bin/env python3
"""A finished 🔇 silence probe or 📊 loudness measurement leaves nothing behind.

Run:  py -m unittest tests.player.window.test_probe_workers_reaped -v

Each probed title started a QThread parented to the window and never deleted
it, so an evening of new titles piled one dead thread object per title onto
the window (audio review 2026-12-01). The hard-end probe already deleted its
own. A real MainWindow is built offscreen with no library scan; the real
workers run, with ffmpeg's answers stood in for.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_probe_reaped_"))

from tests.qt_test_support import reap_widget, stub_window_startup


class _Cache:
    def get_lufs(self, _path):
        return None

    def get_tp(self, _path, touch_disk=True):
        return None

    def get_silences(self, _path):
        return None

    def put_silences(self, *_a):
        pass

    def put_lufs(self, *_a):
        pass

    def save(self):
        pass

    def lufs_count(self):
        return 0


class ProbeWorkersReapedTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        cls.settings_dir = tempfile.mkdtemp(prefix="dp_probe_reaped_qs_")
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,
                          QSettings.Scope.UserScope, cls.settings_dir)
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)
        self.win.library.cache = _Cache()
        self.win._pv = lambda key: True if key == "loudness" else 0
        patches = [
            mock.patch("player.window.main_audio.find_ffmpeg", return_value="ffmpeg"),
            mock.patch("shared.audio.audio_probes.detect_silences",
                       return_value=[[0.0, 2.5]]),
            mock.patch("shared.audio.audio_probes.measure_loudness",
                       return_value=(-14.0, -1.0)),
            mock.patch("shared.audio.audio_probes.detect_hard_end",
                       return_value=False),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.title = Path(r"C:\music\LW\Moon River (LW 28).mp3")

    def settle(self, worker):
        """Let the worker finish, its signals arrive and Qt's deletes run."""
        from PySide6.QtCore import QCoreApplication, QEvent
        worker.wait(5000)
        for _ in range(3):
            QCoreApplication.processEvents()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def workers_left(self, kind) -> list:
        return self.win.findChildren(kind)

    # ===== Acceptance criteria =====
    def test_a_finished_silence_probe_is_deleted(self):
        from shared.audio.audio_probes import SilenceWorker
        self.win.desks[0]._ensure_silences(self.title)
        self.settle(self.win.desks[0].silence_worker)
        self.assertEqual(self.win.silences[str(self.title)], [[0.0, 2.5]])
        self.assertEqual(self.workers_left(SilenceWorker), [])

    def test_a_finished_loudness_measurement_is_deleted(self):
        from shared.audio.audio_probes import LoudnessWorker
        self.win.desks[0]._await_loudness(self.title, False)
        self.settle(self.win.desks[0].lufs_worker)
        self.assertEqual(self.workers_left(LoudnessWorker), [])

    # ===== Core behavior =====
    def test_the_next_title_is_probed_after_the_last_one_was_deleted(self):
        from shared.audio.audio_probes import SilenceWorker
        self.win.desks[0]._ensure_silences(self.title)
        self.settle(self.win.desks[0].silence_worker)
        nxt = Path(r"C:\music\LW\Next (LW 29).mp3")
        self.win.desks[0]._ensure_silences(nxt)   # must not touch the deleted worker
        self.settle(self.win.desks[0].silence_worker)
        self.assertIn(str(nxt), self.win.silences)
        self.assertEqual(self.workers_left(SilenceWorker), [])

    def test_a_true_peak_after_a_deleted_measurement_still_starts(self):
        from shared.audio.audio_probes import LoudnessWorker
        self.win.desks[0]._await_loudness(self.title, False)
        self.settle(self.win.desks[0].lufs_worker)
        self.win.desks[0]._measure_peak(Path(r"C:\music\LW\Other (LW 29).mp3"))
        self.settle(self.win.desks[0].lufs_worker)
        self.assertEqual(self.workers_left(LoudnessWorker), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
