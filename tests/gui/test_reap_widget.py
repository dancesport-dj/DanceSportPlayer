#!/usr/bin/env python3
"""reap_widget leaves nothing of a window behind for the next test.

Run:  py -m unittest tests.gui.test_reap_widget -v
"""

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_reap_widget_"))

import threading

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication

from tests.qt_test_support import reap_widget, running_threads, stop_stray_threads, stub_window_startup


class _Busy(QThread):
    """A worker with no parent window: reap_widget never sees it."""

    def __init__(self):
        super().__init__()
        self.stop = threading.Event()

    def cancel(self):
        self.stop.set()

    def run(self):
        self.stop.wait(30)


class ReapWidgetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.dg = stub_window_startup(cls)

    # ===== Acceptance criteria =====

    def test_a_window_still_loading_leaves_no_modal_splash(self):
        """On the stub loader the cache is never ready, so the ⏳ splash is
        never accepted. It has no parent, outlived the reaped window and, being
        application-modal, swallowed the keys of every later dialog in that
        process (test_similar_enter_key after test_startup_tapped_music)."""
        win = self.dg.MainWindow()
        self.assertTrue(win.loading_dlg.isVisible())
        reap_widget(win)
        QApplication.processEvents()
        self.assertIsNone(QApplication.activeModalWidget())

    def test_a_worker_no_window_owns_is_stopped_and_named(self):
        """The nightly monkey ended "OK" and then exit code 127 in Git Bash:
        0xC0000409, Qt aborting on a QThread destroyed while it still ran.
        A worker outside every reaped window is joined before exit, and named."""
        worker = _Busy()
        worker.start()
        self.assertEqual(stop_stray_threads(), ["_Busy"])
        self.assertFalse(worker.isRunning())

    def test_a_worker_already_running_before_is_left_alone(self):
        """Under pytest-xdist another module's thread shares the process."""
        theirs = _Busy()
        theirs.start()
        self.addCleanup(lambda: (theirs.cancel(), theirs.wait(5000)))
        before = running_threads()
        self.assertEqual(stop_stray_threads(before), [])
        self.assertTrue(theirs.isRunning())

    def test_a_dead_weak_proxy_in_the_process_is_stepped_over(self):
        """Full suite, 2026-12-06: test_monkey's setUpModule died with
        ReferenceError, because isinstance() on a weakref.proxy whose object is
        gone dereferences it, and another module had left one behind."""
        import weakref

        class _Gone:
            pass
        obj = _Gone()
        proxy = weakref.proxy(obj)
        del obj
        self.assertIsNotNone(proxy)    # kept alive, so gc still lists it
        self.assertEqual(running_threads(), [])


if __name__ == "__main__":
    unittest.main()
