"""#127: the cartwall looks for a pad's file off the GUI thread.

A pad on a dead network share used to stall the whole window on every page
turn, because the check ran where the buttons are painted. Now an answer that
is not known yet reads as "there" and the real one arrives a moment later.
"""
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_cartchk_"))

from PySide6.QtWidgets import QApplication

from planner.playing import cartwall as pc
from player.widgets import cart_pad as cp
from player.widgets import cartwall as gc
from tests.qt_test_support import reap_widget, settle_wall_checks

app = QApplication.instance() or QApplication(sys.argv)


def _wall(exists):
    w = gc.CartwallWidget()
    w.resize(600, 400)
    w.set_file_check(exists)
    w.set_wall(pc.DEFAULT_GRID,
               [pc.Page(pads={(0, 0): pc.CartPad(path="gone.mp3")})])
    return w


class OffThreadFileCheckTest(unittest.TestCase):

    def test_the_check_never_runs_on_the_gui_thread(self):
        threads = []
        w = _wall(lambda p: threads.append(threading.current_thread()) or True)
        self.addCleanup(reap_widget, w)
        settle_wall_checks(w)
        self.assertTrue(threads)
        self.assertNotIn(threading.main_thread(), threads)

    def test_a_slow_share_does_not_hold_the_wall(self):
        release = threading.Event()
        w = _wall(lambda p: release.wait(5) and False)
        self.addCleanup(reap_widget, w)
        self.addCleanup(release.set)
        start = time.monotonic()
        w._rebuild()
        self.assertLess(time.monotonic() - start, 1.0)
        self.assertFalse(w.buttons[(0, 0, 0)]._missing)   # not known yet

    def test_the_answer_marks_the_pad_when_it_arrives(self):
        w = _wall(lambda p: False)
        self.addCleanup(reap_widget, w)
        settle_wall_checks(w)
        button = w.buttons[(0, 0, 0)]
        self.assertTrue(button._missing)
        self.assertTrue(button._title.text().startswith("⚠"))
        self.assertIsNotNone(w.pad_at((0, 0, 0)))

    def test_an_answer_from_the_old_check_is_not_kept(self):
        """A pad the resolver finds stayed red: the wall's first check, still
        asking the plain file system, answered after the resolver came in
        (the flaky test_a_pad_found_elsewhere_is_not_red, 2026-12-18)."""
        asking = threading.Event()
        release = threading.Event()
        self.addCleanup(release.set)

        def old_check(_path):
            asking.set()
            release.wait(5)
            return False

        w = _wall(old_check)
        self.addCleanup(reap_widget, w)
        self.assertTrue(asking.wait(5))
        w.set_file_check(lambda _path: True)
        release.set()
        settle_wall_checks(w)
        w.refresh_missing()
        settle_wall_checks(w)
        self.assertFalse(w.buttons[(0, 0, 0)]._missing)

    def test_a_signal_that_cannot_be_sent_does_not_stop_the_checks(self):
        """A wall going away under the worker made the emit raise a TypeError
        (not the RuntimeError that was expected); it escaped the thread and left
        `_checking` set, so no pad was ever checked again."""
        class Broken:
            def emit(self):
                raise TypeError("Unknown return type used in call of meta function")

        w = _wall(lambda p: True)
        self.addCleanup(reap_widget, w)
        settle_wall_checks(w)
        escaped = []
        hook = threading.excepthook
        threading.excepthook = lambda args: escaped.append(args.exc_value)
        self.addCleanup(setattr, threading, "excepthook", hook)
        w.filesChecked = Broken()
        w.unasked.add("again.mp3")
        w._startCheck()
        end = time.monotonic() + 3.0
        while time.monotonic() < end and not (escaped or not w.checking):
            time.sleep(0.005)
        self.assertEqual(escaped, [])
        self.assertFalse(w.checking)

    def test_an_answer_landing_mid_refresh_does_not_break_it(self):
        """The worker wrote its answer into `_seen` without the lock while
        refresh_missing(fresh=True) iterated it on the GUI thread: ⚙ Settings >
        Apply could raise "dictionary changed size during iteration"."""
        asked = threading.Event()

        class Seen(dict):
            """Pauses the GUI side's walk after the first answer until the
            worker's answer is in, or a moment has passed."""
            def items(self):  # pyright: ignore[reportIncompatibleMethodOverride]
                for n, item in enumerate(dict.items(self)):
                    yield item
                    if n == 0:
                        asked.set()
                        end = time.monotonic() + 0.5
                        while "new.mp3" not in self and time.monotonic() < end:
                            time.sleep(0.005)

        w = _wall(lambda p: p != "new.mp3" or asked.wait(5) or True)
        self.addCleanup(reap_widget, w)
        self.addCleanup(asked.set)
        settle_wall_checks(w)
        w.seen = Seen({"a.mp3": (0.0, True), "b.mp3": (0.0, True)})
        w._there("new.mp3")         # the worker now waits on `asked`
        w.refresh_missing(fresh=True)
        settle_wall_checks(w)
        self.assertIn("new.mp3", w.seen)

    def test_a_pass_longer_than_the_trust_window_does_not_ask_again(self):
        """When one pass took longer than an answer is trusted, its first
        answers were already stale when it ended. Comparing them queued them
        again, and the wall kept asking the disk for as long as it was open."""
        asked = []
        # The wall's clock moves only while the disk answers: a loaded test
        # machine running the GUI side late must not age the answers.
        clock = [100.0]
        # The disk answers once all three pads are queued, so they share one
        # pass. A worker done with pad0 before the GUI side queued the others
        # ran a second pass, and pad0 aged in it on the moving clock.
        queued = threading.Event()
        self.addCleanup(queued.set)

        def slow_exists(path):
            queued.wait(5)
            asked.append(path)
            clock[0] += 0.04
            return True

        with mock.patch.object(gc.CartwallWidget, "SEEN_FOR", 0.05), \
                mock.patch.object(gc, "time", mock.Mock(monotonic=lambda: clock[0])):
            w = gc.CartwallWidget()
            self.addCleanup(reap_widget, w)
            w.set_file_check(slow_exists)
            w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
                (0, n): pc.CartPad(path=f"pad{n}.mp3") for n in range(3)})])
            queued.set()
            settle_wall_checks(w)
            w.refresh_missing()
            settle_wall_checks(w)
        self.assertEqual(sorted(asked), ["pad0.mp3", "pad1.mp3", "pad2.mp3"])


class OffThreadLengthTest(unittest.TestCase):
    """A pad's length was read from its file (mutagen) where the pads paint:
    every pad not seen before, and every unreadable one each 30 s, cost a
    header read on the GUI thread — a sleeping NAS froze the page turn."""

    PATH = "Z:/nas/jingles/horn.mp3"

    def setUp(self):
        for cache in (cp.DURATIONS, cp.UNKNOWN_UNTIL):
            cache.pop(self.PATH, None)
            self.addCleanup(cache.pop, self.PATH, None)

    def _wall(self):
        w = gc.CartwallWidget()
        w.set_file_check(lambda p: True)
        w.set_wall(pc.DEFAULT_GRID,
                   [pc.Page(pads={(0, 0): pc.CartPad(path=self.PATH)})])
        self.addCleanup(reap_widget, w)
        return w

    def test_the_length_is_never_read_on_the_gui_thread(self):
        threads = []

        def read(path):
            threads.append(threading.current_thread())
            return 7

        with mock.patch.object(cp, "read_duration", side_effect=read):
            w = self._wall()
            settle_wall_checks(w)
        self.assertTrue(threads)
        self.assertNotIn(threading.main_thread(), threads)

    def test_the_length_shows_once_it_is_read(self):
        with mock.patch.object(cp, "read_duration", return_value=7):
            w = self._wall()
            settle_wall_checks(w)
        self.assertEqual(w.buttons[(0, 0, 0)].time.text(), "00:07")

    def test_a_slow_share_does_not_hold_the_page(self):
        release = threading.Event()
        self.addCleanup(release.set)
        with mock.patch.object(cp, "read_duration",
                               side_effect=lambda p: release.wait(5) and 0):
            start = time.monotonic()
            w = self._wall()
            self.assertLess(time.monotonic() - start, 1.0)
            self.assertEqual(w.buttons[(0, 0, 0)].time.text(), "--:--")
            release.set()
            settle_wall_checks(w)


if __name__ == "__main__":
    unittest.main()
