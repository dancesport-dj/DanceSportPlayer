"""🔈 The music's card is unplugged: playing music stops with a message.

Run:  .venv/Scripts/python.exe -m unittest tests.player.test_card_pulled -v

Owner's decision, 2026-12-23. A real window; only the player is a stand-in,
and the card is one the machine does not have.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_card_pulled_"))

from PySide6.QtCore import QSettings, QUrl
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication

from player.window import main_sound_out
from tests.qt_test_support import reap_widget, stub_window_startup

PLAYING = QMediaPlayer.PlaybackState.PlayingState
PAUSED = QMediaPlayer.PlaybackState.PausedState
STOPPED = QMediaPlayer.PlaybackState.StoppedState
TITLE = Path("C:/music/tango.mp3")
USB = {"id": "75736231", "name": "USB interface"}


class CardPulledTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_card_pulled_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)
        self.desk = self.win.desks[0]
        self.toast = self.patch(main_sound_out, "show_toast", mock.Mock())
        self.player = self.patch(self.desk, "player", mock.MagicMock())
        self.player.source.return_value = QUrl()
        self.player.playbackState.return_value = STOPPED
        self.stop = self.patch(self.desk, "_on_stop_btn", mock.Mock())

    def patch(self, target, name: str, stand_in):
        patched = mock.patch.object(target, name, stand_in)
        self.addCleanup(patched.stop)
        return patched.start()

    def pull(self) -> list[str]:
        """The music's card is gone; the messages that came up."""
        self.win._settings["audio_outputs"] = {"music": USB}
        self.win.audio_device.on_outputs_changed()
        return [call.args[1] for call in self.toast.call_args_list]

    # ===== Acceptance criteria =====

    def test_playing_music_stops_with_a_message(self):
        self.player.playbackState.return_value = PLAYING
        told = self.pull()
        self.stop.assert_called_once_with()
        self.assertEqual(len(told), 1)
        self.assertIn("USB interface was unplugged — the music has stopped", told[0])
        self.assertEqual(self.win.statusBar().currentMessage(), told[0])

    def test_silent_music_goes_to_the_system_default(self):
        told = self.pull()
        self.stop.assert_not_called()
        self.assertEqual(len(told), 1)
        self.assertIn("system default", told[0])
        self.assertNotIn("has stopped", told[0])

    # ===== Edge cases =====

    def test_the_pause_before_the_next_title_counts_as_playing(self):
        self.desk._between.pending = (self.win._deckset.table, 3, TITLE)
        self.addCleanup(self.desk._between.cancel)
        self.pull()
        self.stop.assert_called_once_with()

    def test_a_title_about_to_start_counts_as_playing(self):
        self.desk.pending_load = (TITLE, True)
        self.addCleanup(setattr, self.desk, "pending_load", None)
        self.pull()
        self.stop.assert_called_once_with()

    def test_a_title_on_hold_is_not_stopped(self):
        self.desk._playback.path = TITLE
        self.player.source.return_value = QUrl.fromLocalFile(str(TITLE))
        self.player.playbackState.return_value = PAUSED
        self.pull()
        self.stop.assert_not_called()


if __name__ == "__main__":
    unittest.main()
