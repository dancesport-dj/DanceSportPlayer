#!/usr/bin/env python3
"""Closing the window says so when the session could not be written.

Run:  py -m unittest tests.app.test_quit_unsaved -v

save_on_quit dropped the answer of the autosave: a full disk or a scanner
holding the file left the quit looking clean, and everything since the last
good write was gone on the next start without a word.
"""

import os
import tempfile
import unittest
from unittest import mock

from shared import ask

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_quitunsaved_"))

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox

import dancesport_gui as dg
from gui.window.main_persist import PendingAutosave, PersistenceMixin
from player.audio.fade_now import FadeNow
from player.window.closing import Closing
from player.window.desk import Desk


class SaveOnQuitTest(unittest.TestCase):

    def _bare(self, landed):
        win = PersistenceMixin.__new__(PersistenceMixin)
        win._autosave_playlist = mock.Mock(return_value=landed)
        win._save_layout = mock.Mock()
        win.vol_save_timer = mock.Mock(isActive=mock.Mock(return_value=False))
        win.autosave = PendingAutosave(None, lambda: None)   # nothing waiting
        return win

    def test_it_hands_back_whether_the_session_landed(self):
        self.assertIs(self._bare(True)._save_on_quit(), True)
        self.assertIs(self._bare(False)._save_on_quit(), False)

    def test_the_layout_is_still_written_when_the_session_did_not_land(self):
        win = self._bare(False)
        win._save_on_quit()
        win._save_layout.assert_called_once()


class CloseWhenUnsavedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _window(self, landed):
        win = dg.MainWindow.__new__(dg.MainWindow)
        win.closing = Closing()   # set by __init__
        QMainWindow.__init__(win)
        win.desks = [Desk(win)]
        self.addCleanup(win.deleteLater)
        win._save_on_quit = mock.Mock(return_value=landed)
        win.desks[0].announcer = mock.Mock()
        win._cartwall_shutdown = mock.Mock()
        win._taskbar_shutdown = mock.Mock()
        win._stop_remote = mock.Mock()
        win._controller_shutdown = mock.Mock()
        win.audio_device = mock.Mock()
        win._stop_workers = mock.Mock()
        win._fade_now = FadeNow()
        win._quit_after_fade = mock.Mock(return_value=False)
        return win

    def _close(self, win, answer):
        event = QCloseEvent()
        with mock.patch.object(dg, "backup_safely"), \
                mock.patch.object(ask.QMessageBox, "question",
                                  return_value=answer) as asked:
            win.closeEvent(event)
        return event, asked

    def test_a_session_that_landed_closes_without_asking(self):
        win = self._window(True)
        event, asked = self._close(win, QMessageBox.StandardButton.No)
        asked.assert_not_called()
        win._stop_workers.assert_called_once()

    def test_the_presenter_screen_closes_with_the_window(self):
        """Owner's report, 2026-12-20: after closing the player the presenter
        screen was still up. It is no transient of the window, so nothing
        took it down, and while it stood the app did not end."""
        from PySide6.QtWidgets import QWidget
        win = self._window(True)
        win.presenter = QWidget()
        self.addCleanup(win.presenter.deleteLater)
        win.presenter.show()
        self._close(win, QMessageBox.StandardButton.No)
        self.assertFalse(win.presenter.isVisible())

    def test_an_eq_edit_still_waiting_is_written_at_the_quit(self):
        """F72: the 🎚 card saves 800 ms after the last edit, and a quit inside
        that window ended the process before its timer ran."""
        from player.widgets.eq_card import EqCardController
        win = self._window(True)
        settings: dict = {}
        ctl = EqCardController(win, mock.Mock(), lambda: settings)
        with mock.patch("player.widgets.eq_card.save_settings") as saved:
            ctl.apply({"equalizer": {"music": {}}})
            self._close(win, QMessageBox.StandardButton.No)
        saved.assert_called_once()

    def test_a_session_that_did_not_land_asks_and_stays_open_on_no(self):
        win = self._window(False)
        event, asked = self._close(win, QMessageBox.StandardButton.No)
        asked.assert_called_once()
        self.assertFalse(event.isAccepted())
        win._stop_workers.assert_not_called()

    def test_staying_open_after_the_quit_fade_is_no_quit_any_more(self):
        """Full review 2026-11-11 #6: the fade had set `quitting`, and it
        stayed set. The pause between two songs then started no next title,
        and the next ✕ skipped "Music is playing" and the fade."""
        win = self._window(False)
        win.closing.quitting = True       # ✕ with music: the fade ran
        win.closing.restart = "Language"  # ⚙ a restart was asked for
        event, _ask = self._close(win, QMessageBox.StandardButton.No)
        self.assertFalse(event.isAccepted())
        self.assertFalse(win.closing.quitting)
        self.assertIsNone(win.closing.restart)

    # ===== Windows signs out: saved without a close (GA6) =====

    def test_a_sign_out_saves_what_waits_and_leaves_the_app_running(self):
        """Qt closes no window then, and the sign-out can still be cancelled."""
        from player.widgets.eq_card import EqCardController
        win = self._window(True)
        win._notepad_shutdown = mock.Mock()
        win.play_log_writer = mock.Mock()
        ctl = EqCardController(win, mock.Mock(), dict)
        with mock.patch("player.widgets.eq_card.save_settings") as saved, \
                mock.patch.object(dg.NOTE, "remove") as note_gone, \
                mock.patch.object(dg, "SETTINGS_WRITER") as settings, \
                mock.patch.object(dg, "CACHE_WRITER") as cache, \
                mock.patch.object(ask.QMessageBox, "question") as asked:
            ctl.apply({"equalizer": {"music": {}}})
            win.save_at_session_end()
        for written in (win._save_on_quit, win._notepad_shutdown, saved, settings.flush,
                        win.play_log_writer.drain, cache.flush):
            written.assert_called_once()
        for untouched in (asked, note_gone, win._stop_workers, win._cartwall_shutdown,
                          win._quit_after_fade):
            untouched.assert_not_called()
        self.assertFalse(win.closing.quitting)

    def test_a_sign_out_asks_nothing_when_the_session_does_not_land(self):
        win = self._window(False)
        win._notepad_shutdown = mock.Mock()
        with mock.patch.object(ask.QMessageBox, "question") as asked:
            win.save_at_session_end()
        asked.assert_not_called()
        win._notepad_shutdown.assert_called_once()

    def test_staying_open_takes_the_closing_window_down(self):
        """Review 2026-12-22 GA3: "The app closes in a moment" stayed up."""
        from player.widgets.quit_fade import QuitFadeDialog
        win = self._window(False)
        win._show_quit_fade(1000)         # ✕ with music: the fade ran
        self._close(win, QMessageBox.StandardButton.No)
        self.assertFalse([d for d in win.findChildren(QuitFadeDialog)
                          if not d.isHidden() or d.timer.isActive()])
        self.assertIsNone(win.closing.fade_window)

    def test_a_session_that_did_not_land_still_closes_on_yes(self):
        win = self._window(False)
        event, asked = self._close(win, QMessageBox.StandardButton.Yes)
        asked.assert_called_once()
        win._stop_workers.assert_called_once()

    def test_a_save_that_raised_asks_like_one_that_did_not_land(self):
        """Review 2026-11-29: `_quitStep` turns a raising save into None, and
        only False asked, so the window closed without a word and the edits
        since the last autosave were gone."""
        win = self._window(None)
        win._save_on_quit = mock.Mock(side_effect=OSError("disk full"))
        event, asked = self._close(win, QMessageBox.StandardButton.No)
        asked.assert_called_once()
        self.assertFalse(event.isAccepted())
        win._stop_workers.assert_not_called()

    def test_a_save_that_raised_does_not_trap_the_window(self):
        win = self._window(None)
        win._save_on_quit = mock.Mock(side_effect=OSError("disk full"))
        event, asked = self._close(win, QMessageBox.StandardButton.Yes)
        asked.assert_called_once()
        win._stop_workers.assert_called_once()


if __name__ == "__main__":
    unittest.main()
