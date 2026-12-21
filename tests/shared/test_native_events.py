#!/usr/bin/env python3
"""🪟 Windows messages reach the drive watch and the taskbar through one
filter that lives as long as the app.

Run:  .venv/Scripts/python.exe -m unittest tests.shared.test_native_events -v

A QAbstractNativeEventFilter unregisters itself from the CURRENT thread's
event dispatcher when it is destroyed. A window freed by the garbage collector
on a worker thread took its filters along there, they stayed registered on
the GUI thread, and the next Windows message called a destroyed object (full
suite, 2026-12-17: "pure virtual method nativeEventFilter not implemented").
"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from shared import native_events

MSG = b"windows_generic_MSG"


class _Listener:
    def __init__(self, answer=(False, 0)):
        self.answer = answer
        self.heard = []

    def nativeEventFilter(self, event_type, message):
        self.heard.append(message)
        return self.answer


class _Gone:
    """A Qt object whose C++ side was already deleted."""

    def nativeEventFilter(self, event_type, message):
        raise RuntimeError("Internal C++ object already deleted.")


class NativeEventsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.relay = native_events.Relay()

    # ===== Acceptance criteria =====
    @unittest.skipUnless(sys.platform == "win32", "Windows messages only")
    def test_a_window_freed_on_another_thread_leaves_no_dead_filter(self):
        script = (
            "import gc, threading\n"
            "from PySide6.QtWidgets import QApplication, QWidget\n"
            "app = QApplication([])\n"
            "from player.widgets.taskbar import TaskbarPlayer\n"
            "from gui.window.main_drives import DriveWatchMixin\n"
            "w = QWidget()\n"
            "w.taskbar = TaskbarPlayer(w)\n"
            "assert w.taskbar.attach(w)\n"
            "w.cycle = w            # only the collector frees it, as a real window\n"
            "held = [w]\n"
            "del w\n"
            "gc.disable()\n"
            "def run():\n"
            "    held.clear(); gc.collect()\n"
            "t = threading.Thread(target=run); t.start(); t.join()\n"
            "from PySide6.QtCore import QEventLoop, QTimer\n"
            "loop = QEventLoop(); QTimer.singleShot(300, loop.quit); loop.exec()\n"
            "print('survived', flush=True)\n")
        root = Path(__file__).resolve().parents[2]
        env = dict(os.environ, PYTHONPATH=str(root), PYTHONIOENCODING="utf-8")
        env.pop("QT_QPA_PLATFORM", None)   # offscreen sends no Windows messages
        proc = subprocess.run([sys.executable, "-c", script], cwd=root, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
        self.assertIn("survived", proc.stdout, proc.stderr[-2000:])
        self.assertNotIn("nativeEventFilter", proc.stderr)

    # ===== Core behavior =====
    def test_every_listener_hears_a_message(self):
        a, b = _Listener(), _Listener()
        self.relay.listen(a)
        self.relay.listen(b)
        self.assertEqual(self.relay.nativeEventFilter(MSG, 7), (False, 0))
        self.assertEqual((a.heard, b.heard), ([7], [7]))

    def test_a_listener_that_handles_it_stops_the_message(self):
        a, b = _Listener((True, 0)), _Listener()
        self.relay.listen(a)
        self.relay.listen(b)
        self.assertEqual(self.relay.nativeEventFilter(MSG, 7), (True, 0))
        self.assertEqual(b.heard, [])

    def test_a_listener_let_go_hears_nothing_more(self):
        a = _Listener()
        self.relay.listen(a)
        self.relay.stop_listening(a)
        self.relay.nativeEventFilter(MSG, 7)
        self.assertEqual(a.heard, [])

    def test_a_listener_freed_is_dropped(self):
        a = _Listener()
        self.relay.listen(a)
        del a
        self.assertEqual(self.relay.nativeEventFilter(MSG, 7), (False, 0))
        self.assertEqual(self.relay.listeners, [])

    def test_a_listener_whose_qt_side_is_gone_is_skipped(self):
        gone, b = _Gone(), _Listener()
        self.relay.listen(gone)
        self.relay.listen(b)
        self.assertEqual(self.relay.nativeEventFilter(MSG, 7), (False, 0))
        self.assertEqual(b.heard, [7])

    def test_the_app_gets_one_relay_however_many_listen(self):
        first = native_events.listen(_Listener())
        second = native_events.listen(_Listener())
        self.assertIs(first, second)

    # ===== Coverage and null checks =====
    def test_letting_go_twice_is_harmless(self):
        a = _Listener()
        self.relay.listen(a)
        self.relay.stop_listening(a)
        self.relay.stop_listening(a)


if __name__ == "__main__":
    unittest.main()
