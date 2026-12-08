#!/usr/bin/env python3
"""🔈 The announcer's timers die with the window it belongs to.

Run:  py -m unittest tests.player.audio.test_announce_timers_die_with_window -v

The watchdog, the cut of a clip's silent tail and the gap before the next clip
ran from context-free timers: one still pending when the window went reached a
clip player that was already deleted (audio review 2026-12-01). DanceAnnouncer
is no QObject, so its window is the timers' context.
"""

import os
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import shiboken6
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from player.audio import announce
from player.audio.announce import DanceAnnouncer


class AnnounceTimersDieWithWindowTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = QObject()
        self.ann = DanceAnnouncer(parent=self.window)
        self.fired = []

    def window_goes(self):
        """The window is deleted, then the event loop runs past every timer."""
        shiboken6.delete(self.window)
        end = time.monotonic() + 0.15
        while time.monotonic() < end:
            self.app.processEvents()

    # ===== Acceptance criteria =====
    def test_a_pending_tail_cut_dies_with_the_window(self):
        self.ann._cut_tail = lambda *a: self.fired.append("cut")
        self.ann._arm_tail_cut(self.ann.token, 0)
        self.window_goes()
        self.assertEqual(self.fired, [])

    def test_a_pending_watchdog_dies_with_the_window(self):
        self.ann._give_up = lambda *a: self.fired.append("give up")
        with mock.patch.object(announce, "WATCHDOG_MS", 0):
            self.ann._start_clip(announce.CLIP_DIR / "none.mp3")   # no player yet
        self.window_goes()
        self.assertEqual(self.fired, [])

    def test_a_pending_next_clip_dies_with_the_window(self):
        self.ann._next_clip = lambda *a: self.fired.append("next")
        self.ann.clip_queue = [announce.CLIP_DIR / "none.mp3"]
        with mock.patch.object(announce, "CLIP_GAP_MS", 0):
            self.ann._clip_done(self.ann.token)
        self.window_goes()
        self.assertEqual(self.fired, [])

    # ===== Core behavior =====
    def test_while_the_window_is_there_the_timer_fires(self):
        self.ann._cut_tail = lambda *a: self.fired.append("cut")
        self.ann._arm_tail_cut(self.ann.token, 0)
        end = time.monotonic() + 0.15
        while time.monotonic() < end and not self.fired:
            self.app.processEvents()
        self.assertEqual(self.fired, ["cut"])
        shiboken6.delete(self.window)

    # ===== Coverage and null checks =====
    def test_without_a_window_the_timer_still_fires(self):
        """The audition tool builds one with no parent."""
        ann = DanceAnnouncer()
        ann._cut_tail = lambda *a: self.fired.append("cut")
        ann._arm_tail_cut(ann.token, 0)
        end = time.monotonic() + 0.15
        while time.monotonic() < end and not self.fired:
            self.app.processEvents()
        self.assertEqual(self.fired, ["cut"])
        shiboken6.delete(self.window)


if __name__ == "__main__":
    unittest.main(verbosity=2)
