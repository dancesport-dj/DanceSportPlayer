#!/usr/bin/env python3
"""Tests that ⏹ abandons everything the player was still about to do.

Run:  py -m unittest tests.player.window.test_stop_abandons_pending -v

A title that is about to be PLAYED waits up to a second for its loudness
measurement (`_await_loudness`). The wait re-enters `_load_track` from a timer
or from the measurement landing. A ⏹ pressed inside that second used to leave
the wait armed, so the title started after the operator had stopped the music.

A real MainWindow is built offscreen with no library scan; only the ffmpeg
lookup and the loudness worker are stood in for, so no decode runs.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_stop_pending_"))

from tests.qt_test_support import reap_widget, stub_window_startup


class _StubLoudnessWorker:
    """A measurement that never lands on its own — the test decides when."""

    class _Sig:
        def connect(self, *_a, **_kw):
            pass

    def __init__(self, *_a, **_kw):
        self.done = self._Sig()
        self.error = self._Sig()
        self.finished = self._Sig()
        self.deleteLater = lambda: None

    def start(self):
        pass

    def isRunning(self):
        return True


class _NoLufsCache:
    def get_lufs(self, _path):
        return None

    def put_lufs(self, *_a):
        pass

    def lufs_count(self):
        return 0

    def save(self):
        pass


class StopAbandonsLoudnessWaitTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        cls.settings_dir = tempfile.mkdtemp(prefix="dp_stop_pending_qs_")
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,
                          QSettings.Scope.UserScope, cls.settings_dir)
        cls.app = QApplication.instance() or QApplication([])

        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)
        self.win.library.cache = _NoLufsCache()
        self.win.desks[0]._pv = lambda key: True if key == "loudness" else 0
        patches = [
            mock.patch("player.window.main_audio.find_ffmpeg", return_value="ffmpeg"),
            mock.patch("player.window.main_audio.LoudnessWorker", _StubLoudnessWorker),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.path = Path(r"C:\music\tanzcds\standardcd\LW\Unmeasured (LW 29).mp3")

    def _arm_wait(self):
        """Ask for the title to PLAY — it has no level yet, so it waits."""
        self.assertTrue(self.win.desks[0]._await_loudness(self.path, True))
        self.assertEqual(self.win.desks[0].lufs_pending, self.path)

    def test_stop_during_the_wait_keeps_the_title_silent(self):
        self._arm_wait()
        self.win.desks[0]._on_stop_btn()
        with mock.patch.object(self.win.desks[0], "_load_track") as load:
            self.win.desks[0]._resume_after_loudness(self.path)   # the wait's timer fires
        load.assert_not_called()

    def test_a_measurement_landing_after_stop_does_not_start_it(self):
        self._arm_wait()
        self.win.desks[0]._on_stop_btn()
        with mock.patch.object(self.win.desks[0], "_load_track") as load:
            self.win.desks[0]._on_track_lufs(str(self.path), -10.0)
        load.assert_not_called()

    def test_loading_nothing_also_cancels_the_wait(self):
        """`_play_or_stop(None)` is the other way the player is told to stop."""
        self._arm_wait()
        self.win.desks[0]._load_track(None)
        with mock.patch.object(self.win.desks[0], "_load_track") as load:
            self.win.desks[0]._resume_after_loudness(self.path)
        load.assert_not_called()

    def test_without_a_stop_the_waiting_title_still_starts(self):
        """The fix must not break the wait itself."""
        self._arm_wait()
        with mock.patch.object(self.win.desks[0], "_load_track") as load:
            self.win.desks[0]._resume_after_loudness(self.path)
        load.assert_called_once_with(self.path, True)

    def test_stop_drops_a_load_held_back_by_the_rate_limit(self):
        """⏭⏭⏭ then ⏹: the burst's last title must not start 250 ms later."""
        self.win.desks[0].pending_load = (self.path, True)
        self.win.load_timer.start(250)
        self.win.desks[0]._on_stop_btn()
        self.assertIsNone(self.win.desks[0].pending_load)
        self.assertFalse(self.win.load_timer.isActive())
        with mock.patch.object(self.win.desks[0], "_load_track") as load:
            self.win.desks[0]._flush_pending_load()
        load.assert_not_called()

    def test_a_newer_title_held_by_the_rate_limit_supersedes_the_wait(self):
        """▶ on one title, ▶ on another within 250 ms: the second is parked by
        the rate limit while the first still waits for its level. When that
        level lands, the first title must not start — the operator has moved
        on, and its load used to hide the mini player the second ▶ opened."""
        self._arm_wait()
        self.win.desks[0].last_load_at = time.monotonic()
        other = self.path.with_name("Next one (LW 29).mp3")
        self.win.desks[0]._play_or_stop(other, True)
        self.assertEqual(self.win.desks[0].pending_load, (other, True))
        with mock.patch.object(self.win.desks[0], "_load_track") as load:
            self.win.desks[0]._on_track_lufs(str(self.path), -10.0)
            self.win.desks[0]._resume_after_loudness(self.path)   # the wait's timer
        load.assert_not_called()
        self.win.desks[0].pending_load = None
        self.win.load_timer.stop()

    def test_stop_silences_a_running_announcement(self):
        with mock.patch.object(self.win.desks[0].announcer, "stop") as stop:
            self.win.desks[0]._on_stop_btn()
        stop.assert_called()

    def test_the_closing_song_stopped_by_hand_is_a_plain_title_afterwards(self):
        """🌙 Played next from a list, the same file kept the closing song's
        rules: no dance, no call, no length, and the list stood at its end."""
        desk = self.win.desks[0]
        desk._playback.closing = desk._playback.path = self.path
        desk._on_stop_btn()
        desk._adopt_track(self.path)   # ▶ on its row
        self.assertIsNone(desk._playback.closing)

    def test_a_waiting_title_already_counts_as_on_the_deck(self):
        """The Similar-Tracks window asks `deck_path()` whether the player is
        still on its preview before it stops it; a title held back by the
        loudness wait or the load rate limit is the one on the deck."""
        self.assertIsNone(self.win.deck_path())
        self._arm_wait()
        self.assertEqual(self.win.deck_path(), self.path)
        other = self.path.with_name("Rate limited (LW 29).mp3")
        self.win.desks[0].pending_load = (other, True)
        self.assertEqual(self.win.deck_path(), other)
        # Drop the wait, or its timer fires into a torn-down window later.
        self.win.desks[0].pending_load = None
        self.win.desks[0].lufs_pending = None

    def test_an_ended_title_is_on_the_deck_but_no_longer_sounding(self):
        """REVIEW 2026-12-22 (DB7): the preview windows ask which title still
        plays; the card keeps the path of the one that ended."""
        from PySide6.QtMultimedia import QMediaPlayer
        desk = self.win.desks[0]
        desk._playback.path = self.path
        self.addCleanup(setattr, desk._playback, "path", None)
        for status, sounding in (("BufferedMedia", self.path), ("LoadingMedia", self.path),
                                 ("EndOfMedia", None), ("NoMedia", None)):
            with self.subTest(status=status), mock.patch.object(
                    desk.player, "mediaStatus",
                    return_value=getattr(QMediaPlayer.MediaStatus, status)):
                self.assertEqual(self.win.deck_path(), self.path)
                self.assertEqual(self.win.prehear_sounding(), sounding)

    def test_the_wait_timeout_dies_with_the_window(self):
        """PL9: without the window as its context, the timeout ran against
        one that was already being destroyed."""
        with mock.patch("player.window.main_audio.QTimer") as timer:
            self._arm_wait()
        args = timer.singleShot.call_args.args
        self.assertIs(args[1], self.win)
        self.win.desks[0].lufs_pending = None


if __name__ == "__main__":
    unittest.main(verbosity=2)
