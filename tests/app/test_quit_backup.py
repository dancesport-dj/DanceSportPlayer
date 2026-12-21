#!/usr/bin/env python3
"""Closing the app writes the day's user-data backup again.

Run:  py -m unittest tests.app.test_quit_backup -v

The backup at start holds the state from BEFORE the session, so an
evening's play log would wait for the next start to be backed up. Closing
the window refreshes today's backup — after the workers have stopped, so
nothing is still writing to the DB while it is copied.
"""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_quitbackup_"))

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QMainWindow

import dancesport_gui as dg
from player.audio.fade_now import FadeNow
from player.window.closing import Closing
from player.window.desk import Desk


class QuitBackupTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_closing_refreshes_the_backup_after_the_workers_stop(self):
        # A bare window: only what closeEvent touches, no library load.
        win = dg.MainWindow.__new__(dg.MainWindow)
        win.closing = Closing()   # set by __init__
        QMainWindow.__init__(win)
        win.desks = [Desk(win)]
        self.addCleanup(win.deleteLater)
        order = mock.Mock()
        win._save_on_quit = mock.Mock(return_value=True)
        win.desks[0].announcer = mock.Mock()
        win._cartwall_shutdown = mock.Mock()
        win._taskbar_shutdown = mock.Mock()
        win._stop_remote = mock.Mock()
        win._controller_shutdown = mock.Mock()
        win.audio_device = mock.Mock()
        win._stop_workers = order.stop_workers
        win._fade_now = FadeNow()
        win._quit_after_fade = mock.Mock(return_value=False)   # nothing to fade
        with mock.patch.object(dg, "backup_safely", order.backup_safely):
            win.closeEvent(QCloseEvent())
        self.assertEqual(order.mock_calls,
                         [mock.call.stop_workers(), mock.call.backup_safely(refresh=True)])

    def test_a_failing_shutdown_step_does_not_skip_the_rest(self):
        """One step raising must not leave a QThread running (that aborts the
        process with 0xC0000409) or skip the backup."""
        win = dg.MainWindow.__new__(dg.MainWindow)
        win.closing = Closing()   # set by __init__
        QMainWindow.__init__(win)
        win.desks = [Desk(win)]
        self.addCleanup(win.deleteLater)
        order = mock.Mock()
        win._save_on_quit = mock.Mock(side_effect=OSError("disk full"))
        win._quit_unsaved_ok = mock.Mock(return_value=True)   # "quit anyway"
        win.desks[0].announcer = mock.Mock()
        win._cartwall_shutdown = mock.Mock(side_effect=RuntimeError("boom"))
        win._taskbar_shutdown = mock.Mock()
        win._stop_remote = mock.Mock()
        win._controller_shutdown = mock.Mock()
        win.audio_device = mock.Mock()
        win._stop_workers = order.stop_workers
        win._fade_now = FadeNow()
        win._quit_after_fade = mock.Mock(return_value=False)
        with mock.patch.object(dg, "backup_safely", order.backup_safely):
            win.closeEvent(QCloseEvent())
        self.assertEqual(order.mock_calls,
                         [mock.call.stop_workers(), mock.call.backup_safely(refresh=True)])
        win._taskbar_shutdown.assert_called_once()

    def test_closing_waits_for_the_last_settings_save(self):
        # Settings go to disk on a thread of their own (shared.stores, P3): a
        # quit must not end the process with the last save still waiting.
        win = dg.MainWindow.__new__(dg.MainWindow)
        win.closing = Closing()   # set by __init__
        QMainWindow.__init__(win)
        win.desks = [Desk(win)]
        self.addCleanup(win.deleteLater)
        order = mock.Mock()
        win._save_on_quit = mock.Mock(return_value=True)
        win.desks[0].announcer = mock.Mock()
        win._cartwall_shutdown = mock.Mock()
        win._taskbar_shutdown = mock.Mock()
        win._stop_remote = mock.Mock()
        win._controller_shutdown = mock.Mock()
        win.audio_device = mock.Mock()
        win._stop_workers = order.stop_workers
        win._fade_now = FadeNow()
        win._quit_after_fade = mock.Mock(return_value=False)
        with mock.patch.object(dg, "backup_safely", order.backup_safely), \
                mock.patch.object(dg.SETTINGS_WRITER, "flush", order.flush):
            win.closeEvent(QCloseEvent())
        self.assertEqual(order.mock_calls, [mock.call.stop_workers(), mock.call.flush(),
                                            mock.call.backup_safely(refresh=True)])

    def test_closing_writes_the_last_plays_before_the_backup(self):
        # The play log goes to the DB on a thread of its own, and exit_app ends
        # with os._exit, which waits for no thread: a play still queued would
        # be lost, and missing from the backup taken at quit.
        win = dg.MainWindow.__new__(dg.MainWindow)
        win.closing = Closing()   # set by __init__
        QMainWindow.__init__(win)
        win.desks = [Desk(win)]
        self.addCleanup(win.deleteLater)
        order = mock.Mock()
        win._save_on_quit = mock.Mock(return_value=True)
        win.desks[0].announcer = mock.Mock()
        win._cartwall_shutdown = mock.Mock()
        win._taskbar_shutdown = mock.Mock()
        win._stop_remote = mock.Mock()
        win._controller_shutdown = mock.Mock()
        win.audio_device = mock.Mock()
        win._stop_workers = mock.Mock()
        win._fade_now = FadeNow()
        win._quit_after_fade = mock.Mock(return_value=False)
        win.play_log_writer = order.writer
        with mock.patch.object(dg, "backup_safely", order.backup_safely):
            win.closeEvent(QCloseEvent())
        self.assertEqual(order.mock_calls, [mock.call.writer.drain(2.0),
                                            mock.call.backup_safely(refresh=True)])

    def test_closing_writes_the_last_audio_cache_puts_before_the_backup(self):
        # The GUI thread's audio cache writes go to the DB on a thread of their
        # own (planner.music.cache_writer, P2), which os._exit does not wait for.
        win = dg.MainWindow.__new__(dg.MainWindow)
        win.closing = Closing()   # set by __init__
        QMainWindow.__init__(win)
        win.desks = [Desk(win)]
        self.addCleanup(win.deleteLater)
        order = mock.Mock()
        win._save_on_quit = mock.Mock(return_value=True)
        win.desks[0].announcer = mock.Mock()
        win._cartwall_shutdown = mock.Mock()
        win._taskbar_shutdown = mock.Mock()
        win._stop_remote = mock.Mock()
        win._controller_shutdown = mock.Mock()
        win.audio_device = mock.Mock()
        win._stop_workers = order.stop_workers
        win._fade_now = FadeNow()
        win._quit_after_fade = mock.Mock(return_value=False)
        with mock.patch.object(dg, "backup_safely", order.backup_safely), \
                mock.patch.object(dg.CACHE_WRITER, "flush", order.cache_flush):
            win.closeEvent(QCloseEvent())
        self.assertEqual(order.mock_calls, [mock.call.stop_workers(),
                                            mock.call.cache_flush(),
                                            mock.call.backup_safely(refresh=True)])



if __name__ == "__main__":
    unittest.main()
