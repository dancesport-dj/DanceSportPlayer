#!/usr/bin/env python3
"""Quitting tells every worker to stop before it waits for any of them.

Run:  py -m unittest tests.app.test_quit_cancel_all -v

`_stop_workers` cancelled one worker and waited up to 5 s for it before it
even told the next one, so several busy workers made the quit wait their
stops one after the other instead of side by side.
"""

import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication, QWidget

import dancesport_gui as dg


class _Busy(QThread):
    """A worker that reports running and logs what quit asks of it."""

    def __init__(self, parent, name, calls):
        super().__init__(parent)
        self.name, self.calls = name, calls

    def isRunning(self):
        return True

    def cancel(self):
        self.calls.append(("cancel", self.name))

    def wait(self, ms=0):
        self.calls.append(("wait", self.name))
        return True


class QuitCancelAllTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_every_worker_is_cancelled_before_the_first_wait(self):
        win = QWidget()
        self.addCleanup(win.deleteLater)
        calls = []
        _Busy(win, "a", calls)
        _Busy(win, "b", calls)

        dg.MainWindow._stop_workers(win)

        self.assertEqual([kind for kind, _ in calls],
                         ["cancel", "cancel", "wait", "wait"])

    def test_stuck_workers_share_one_five_second_wait(self):
        """Each stuck worker got 5 s of its own, so three of them held the
        quit for 15 s although they had all been told to stop at once."""
        clock = [100.0]
        waited = []

        class _Stuck(_Busy):
            def wait(self, ms=0):
                waited.append(ms)
                clock[0] += ms / 1000      # it never finishes: the whole wait passes
                return False

        win = QWidget()
        self.addCleanup(win.deleteLater)
        stuck = [_Stuck(win, n, []) for n in "abc"]
        with mock.patch.object(dg.time, "monotonic", lambda: clock[0]), \
                mock.patch.object(dg, "adopt_running") as adopt:
            dg.MainWindow._stop_workers(win)

        self.assertLessEqual(sum(waited), 5000)
        self.assertEqual(len(waited), 3)            # each is still asked
        self.assertEqual(adopt.call_count, len(stuck))


if __name__ == "__main__":
    unittest.main(verbosity=2)
