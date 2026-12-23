#!/usr/bin/env python3
"""📝 Every line of session.log says the day, not only the time.

Run:  py -m unittest tests.app.test_session_log -v

A log looked at weeks later, or a session that ran past midnight, could not be
placed: the same time of day came twice and nothing told them apart.
"""

import logging
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_session_log_"))

from loguru import logger
from PySide6.QtCore import QSysInfo

import planner.config
from gui import app_start
from shared import app_logging, ask


class SessionLogTest(unittest.TestCase):

    def open_log(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(self.reset_sinks)
        app_logging.setupLogging()
        self.path = Path(tmp.name) / "session.log"
        with mock.patch.object(planner.config, "APP_DIR", Path(tmp.name)):
            return app_start.open_session_log()

    @staticmethod
    def reset_sinks():
        logger.remove()   # closes session.log, so the folder can go
        logging.getLogger().handlers.clear()

    def test_the_previous_log_is_kept_whole_and_only_its_tail_is_read(self):
        """REVIEW 2026-12-07: each start read a whole evening's log into
        memory and wrote it out again, for a crash note that shows 80 lines."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(self.reset_sinks)
        app_logging.setupLogging()
        folder = Path(tmp.name)
        lines = [f"2026-12-07 21:{i // 60 % 60:02d}:{i % 60:02d} I line {i}"
                 for i in range(60_000)]
        old = "\n".join(lines) + "\n"
        (folder / "session.log").write_text(old, encoding="utf-8")

        with mock.patch.object(planner.config, "APP_DIR", folder):
            tail = app_start.open_session_log()

        self.assertEqual((folder / "session.prev.log").read_text(encoding="utf-8"), old)
        self.assertEqual(tail.splitlines()[-80:], lines[-80:])
        self.assertLess(len(tail), len(old) // 10)

    def test_a_previous_log_that_cannot_be_moved_still_gives_its_tail(self):
        """session.prev.log open in an editor: the rename fails on Windows,
        and the crash note still needs the last lines."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(self.reset_sinks)
        app_logging.setupLogging()
        folder = Path(tmp.name)
        (folder / "session.log").write_text("first\nlast line\n", encoding="utf-8")

        with (mock.patch.object(planner.config, "APP_DIR", folder),
              mock.patch.object(app_start.os, "replace", side_effect=PermissionError)):
            tail = app_start.open_session_log()

        self.assertEqual(tail.splitlines()[-1], "last line")

    def test_a_line_starts_with_day_and_time(self):
        self.open_log()
        logging.getLogger("dancesport.test").warning("the line")
        line = self.path.read_text(encoding="utf-8").splitlines()[-1]
        self.assertRegex(line, r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d W the line$")
        self.assertTrue(re.match(r"20\d\d-", line), line)


class NativeChildWarningTest(unittest.TestCase):
    """🧩 Qt's "must be a top level window" names a window by its address
    only; the log adds the widget behind it, so the next run says which one.
    Marcel saw it while generating playlists, 2026-12-01."""

    def test_the_warning_names_the_native_child_and_its_parents(self):
        import shiboken6
        from PySide6.QtWidgets import QApplication, QWidget
        QApplication.instance() or QApplication([])
        top = QWidget()
        top.setObjectName("topWindow")
        self.addCleanup(top.deleteLater)
        holder = QWidget(top)
        holder.setObjectName("holder")
        holder.winId()
        address = hex(shiboken6.getCppPointer(holder.windowHandle())[0])
        msg = f'QWidgetWindow({address}, name="QWidgetClassWindow") must be a top level window.'
        self.assertEqual(app_start.native_child_named_in(msg),
                         "QWidget#holder < QWidget#topWindow")

    def test_other_messages_name_nothing(self):
        self.assertIsNone(app_start.native_child_named_in("QFont: point size <= 0"))


class SecondInstanceTest(unittest.TestCase):
    """#25: a second launch must not overwrite the first one's diagnostics,
    and a worker thread's uncaught exception must reach the log."""

    def test_a_second_instance_leaves_the_first_ones_logs_alone(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            self.addCleanup(SessionLogTest.reset_sinks)
            (Path(tmp) / "session.log").write_text("first run\n", encoding="utf-8")
            with mock.patch.object(planner.config, "APP_DIR", Path(tmp)):
                app_start.open_session_log(suffix=".second")
            self.assertEqual((Path(tmp) / "session.log").read_text(encoding="utf-8"),
                             "first run\n")
            self.assertTrue((Path(tmp) / "session.second.log").exists())

    def test_the_lock_is_held_by_one_instance_at_a_time(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            with mock.patch.object(planner.config, "APP_DIR", Path(tmp)):
                first = app_start.take_instance_lock()
                self.addCleanup(first.unlock)
                second = app_start.take_instance_lock()
                self.assertTrue(first.isLocked())
                self.assertFalse(second.isLocked())

    def test_a_second_instance_says_so_and_does_not_start(self):
        """Both instances restored and rewrote one autosave_playlist.json, so the
        last to close won and the other's playlist was gone."""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            with mock.patch.object(planner.config, "APP_DIR", Path(tmp)):
                first = app_start.take_instance_lock()
                self.addCleanup(first.unlock)
                second = app_start.take_instance_lock()
                with mock.patch.object(ask, "inform") as told, \
                        mock.patch.object(app_start.i18n, "apply_settings"):
                    self.assertFalse(app_start.already_running(first))
                    told.assert_not_called()
                    self.assertTrue(app_start.already_running(second))
                    told.assert_called_once()

    def test_a_lock_that_could_not_be_written_is_not_another_instance(self):
        """An unwritable app folder or a sync tool holding app.lock said
        'already running' and quit, with no other copy anywhere."""
        from PySide6.QtCore import QLockFile
        lock = mock.Mock(isLocked=lambda: False,
                         error=lambda: QLockFile.LockError.PermissionError)
        with mock.patch.object(ask, "inform") as told, \
                mock.patch.object(app_start.i18n, "apply_settings"), \
                self.assertLogs("dancesport.gui", "WARNING"):
            self.assertFalse(app_start.already_running(lock))
        told.assert_not_called()

    def _start_with_a_lock_held_open(self, content: str) -> bool:
        """Whether the app takes `content`, held open in app.lock by a sync
        tool or a virus scanner, for another running instance."""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, \
                mock.patch.object(planner.config, "APP_DIR", Path(tmp)), \
                mock.patch.object(ask, "inform"), \
                mock.patch.object(app_start.i18n, "apply_settings"), \
                self.assertLogs("dancesport.gui", "WARNING"):
            path = Path(tmp) / "app.lock"
            path.write_text(content, encoding="utf-8")
            with open(path, "rb"):
                return app_start.already_running(app_start.take_instance_lock())

    @unittest.skipUnless(sys.platform == "win32", "only Windows refuses to delete an open file")
    def test_a_leftover_lock_held_open_lets_the_app_start(self):
        """Review 2026-12-22 GA1: every quit leaves app.lock behind, and with
        the file held open Qt answers as if another instance had it."""
        ended = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"],
                               capture_output=True, text=True, check=True).stdout.strip()
        host = QSysInfo.machineHostName()
        for name, content in {
                "its process ended": f"{ended}\npython\n{host}\n",
                "its number went to another program": f"{os.getpid()}\nDanceSport\n{host}\n",
                "names nobody": "junk"}.items():
            with self.subTest(name):
                self.assertFalse(self._start_with_a_lock_held_open(content))

    def test_an_instance_on_another_pc_still_blocks(self):
        """The app folder on a share: whether that PC runs it can't be seen here."""
        self.assertTrue(self._start_with_a_lock_held_open("1\npython\nother-pc\n"))

    def test_the_previous_crash_is_kept_as_crash_prev_log(self):
        """The start reads the last session's crash.log, shows it once and
        empties the file for this session: kept nowhere, a Mac crash was
        gone by the time the logs were exported (2026-12-21)."""
        import faulthandler
        import sys
        import threading
        saved = sys.excepthook, threading.excepthook
        self.addCleanup(lambda: (setattr(sys, "excepthook", saved[0]),
                                 setattr(threading, "excepthook", saved[1])))
        self.addCleanup(faulthandler.disable)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, \
                mock.patch.object(planner.config, "APP_DIR", Path(tmp)):
            (Path(tmp) / "crash.t.log").write_text("Fatal Python error: 💥", encoding="utf-8")
            told = app_start.install_crash_log(suffix=".t")
            faulthandler.disable()      # release the file before the folder goes
            kept = (Path(tmp) / "crash.prev.t.log").read_text(encoding="utf-8")
            fresh = (Path(tmp) / "crash.t.log").read_text(encoding="utf-8")
        self.assertIn("Fatal Python error: 💥", told)
        self.assertEqual(kept, "Fatal Python error: 💥")
        self.assertEqual(fresh, "")

    def test_an_exception_in_a_thread_is_logged(self):
        import faulthandler
        import sys
        import threading
        saved = sys.excepthook, threading.excepthook
        self.addCleanup(lambda: (setattr(sys, "excepthook", saved[0]),
                                 setattr(threading, "excepthook", saved[1])))
        self.addCleanup(faulthandler.disable)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, \
                mock.patch.object(planner.config, "APP_DIR", Path(tmp)):
            app_start.install_crash_log(suffix=".t")
            faulthandler.disable()      # release the file before the folder goes

            def boom():
                raise RuntimeError("worker died")
            with self.assertLogs("dancesport", level="ERROR") as cm:
                t = threading.Thread(target=boom)
                t.start()
                t.join()
        self.assertIn("worker died", "\n".join(cm.output))


if __name__ == "__main__":
    unittest.main(verbosity=2)
