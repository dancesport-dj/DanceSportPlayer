#!/usr/bin/env python3
"""A title that stops moving while the player says it plays is rescued.

Run:  .venv\\Scripts\\python.exe -m unittest tests.player.test_stall_watchdog -v

A decoder hang or an output device that went away left the player in
PlayingState with the position standing still: the card said ▶, the floor
heard nothing, and nothing ever ended the title. The tick now watches the
position. Five seconds without a move reload the title where it stood and
tell the operator; a second stall of the same title gives up on it like any
title that would not play, which skips to the next one in a running round.
"""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_stall_"))

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication

from player.window import main_play_tick
from tests.player.audio.test_fade_indicator import _Desk
from tests.qt_test_support import reap_widget

PLAYING = QMediaPlayer.PlaybackState.PlayingState


class _Media:
    def __init__(self):
        self.pos = 0
        self.calls = []
        self.status = QMediaPlayer.MediaStatus.BufferedMedia

    def playbackState(self):
        return PLAYING

    def mediaStatus(self):
        return self.status

    def position(self):
        return self.pos

    def stop(self):
        self.calls.append("stop")

    def setSource(self, url):
        self.calls.append(url)

    def play(self):
        self.calls.append("play")


class _StallDesk(_Desk):
    def __init__(self):
        super().__init__()
        self.player = _Media()
        self._settings = {}
        self.resume_seek_ms = None
        self.failed = []

    def _is_playing_mode(self):
        return False      # the tick ends after the watchdog and the fades

    def _playback_failed(self, path, reason, message):
        self.failed.append((path, reason))


class StallWatchdogTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.desk = _StallDesk()
        self.addCleanup(reap_widget, self.desk)
        self.now = 100.0
        clock = mock.patch.object(main_play_tick.time, "monotonic",
                                  side_effect=lambda: self.now)
        toast = mock.patch.object(main_play_tick, "show_toast")
        clock.start()
        self.toast = toast.start()
        self.addCleanup(clock.stop)
        self.addCleanup(toast.stop)
        self.desk.player.pos = 83_000

    def tick_after(self, secs):
        self.now += secs
        self.desk._on_play_tick()

    def test_the_sleep_of_the_pc_is_not_a_stall(self):
        """User story 2026-12-23: on waking the position stood where it was
        and the clock had moved on. The title was reloaded, and given up after
        a second sleep."""
        self.tick_after(0.2)
        for _ in range(2):
            self.tick_after(3600)
            self.assertEqual(self.desk.player.calls, [])
        for _ in range(26):   # it stands still from then on: a stall after all
            self.tick_after(0.2)
        self.assertIn("play", self.desk.player.calls)

    def test_a_title_still_opening_is_not_a_stall(self):
        """B14: a sleeping NAS/USB disk spins up for seconds while the backend
        is still loading the file. That read as a frozen decoder: reload at
        5 s, give up at 10 s, and the round skipped the title."""
        self.desk.player.status = QMediaPlayer.MediaStatus.LoadingMedia
        self.desk.player.pos = 0
        for _ in range(60):
            self.tick_after(0.2)
        self.assertEqual(self.desk.player.calls, [])
        self.assertEqual(self.desk.failed, [])

    def test_a_load_that_hangs_past_the_grace_is_reloaded_after_all(self):
        """R3: a hung SMB or USB load stays in LoadingMedia for good. Past
        the opening grace the stall watch reloads it like any stall (40 s here)."""
        self.desk.player.status = QMediaPlayer.MediaStatus.LoadingMedia
        self.desk.player.pos = 0
        for _ in range(5 * 40):
            self.tick_after(0.2)
        self.assertIn("play", self.desk.player.calls)

    def test_the_reload_of_a_stall_gets_a_grace_of_its_own(self):
        """Review 2026-12-04: the grace was counted from the title's first
        opening. A title that took 25 s to open, played and then stalled had
        5 s of grace left for its reload; a NAS spinning up again gave up."""
        player = self.desk.player
        player.status, player.pos = QMediaPlayer.MediaStatus.LoadingMedia, 0
        self.tick_after(0.2)
        self.tick_after(25.0)
        player.status = QMediaPlayer.MediaStatus.BufferedMedia
        for _ in range(10):
            player.pos += 1000
            self.tick_after(1.0)
        self.tick_after(5.2)          # stalls: reloaded where it stood
        self.assertIn("play", player.calls)
        player.status = QMediaPlayer.MediaStatus.LoadingMedia
        for _ in range(5 * 20):       # the reload opens for 20 s
            self.tick_after(0.2)
        self.assertEqual(self.desk.failed, [])

    def test_the_stall_clock_starts_when_the_file_is_open(self):
        self.desk.player.status = QMediaPlayer.MediaStatus.LoadingMedia
        self.desk.player.pos = 0
        self.tick_after(0.2)
        self.tick_after(8.0)
        self.desk.player.status = QMediaPlayer.MediaStatus.BufferedMedia
        self.tick_after(0.2)
        self.assertEqual(self.desk.player.calls, [], "not 8 s of stall yet")
        self.tick_after(5.0)
        self.assertIn("play", self.desk.player.calls)

    def test_a_moving_title_is_left_alone(self):
        for _ in range(40):
            self.desk.player.pos += 200
            self.tick_after(0.2)
        self.assertEqual(self.desk.player.calls, [])
        self.toast.assert_not_called()

    def test_a_short_halt_is_not_a_stall(self):
        self.tick_after(0.2)
        self.tick_after(4.0)
        self.assertEqual(self.desk.player.calls, [])

    def test_a_stalled_title_is_reloaded_where_it_stood(self):
        self.tick_after(0.2)
        self.tick_after(5.0)
        path = self.desk._playback.path
        self.assertEqual(self.desk.player.calls,
                         ["stop", QUrl(), QUrl.fromLocalFile(str(path)), "play"])
        self.assertEqual(self.desk.resume_seek_ms, 83_000)
        self.toast.assert_called_once()
        self.assertEqual(self.desk.failed, [])

    def test_errors_of_the_stalled_source_are_not_booked_to_the_reload(self):
        """Review 2026-11-29: an error the stalled decoder queued on its way
        out would fail the reload it was replaced by, like _load_track's."""
        self.tick_after(0.2)
        self.tick_after(5.0)
        pb = self.desk._playback
        self.assertEqual(pb.stale_error_token, pb.token)
        self.app.processEvents()      # the queued errors have been seen
        self.assertIsNone(pb.stale_error_token)

    def test_the_reload_keeps_the_heard_time(self):
        # _on_media_status books the resume seek as skipped ground; the stalled
        # part was heard, so the ⏳ play length must not start over.
        self.desk._playback.offset_ms = 2_000
        self.tick_after(0.2)
        self.tick_after(5.0)
        self.assertEqual(self.desk._playback.offset_ms
                         + self.desk.resume_seek_ms, 2_000)

    def test_a_second_stall_gives_the_title_up(self):
        self.tick_after(0.2)
        self.tick_after(5.0)
        self.desk.player.pos = 0      # the reload never got going
        self.tick_after(0.2)
        self.tick_after(5.0)
        self.assertEqual(self.desk.failed,
                         [(self.desk._playback.path, "stalled")])

    def test_a_new_title_gets_its_own_reload(self):
        self.tick_after(0.2)
        self.tick_after(5.0)
        self.desk._playback.token += 1   # the next title loaded
        self.desk.player.calls.clear()
        self.tick_after(0.2)
        self.tick_after(5.0)
        self.assertIn("play", self.desk.player.calls)
        self.assertEqual(self.desk.failed, [])

    def test_a_pause_is_not_a_stall(self):
        # BUG_REVIEW B1.1: the clock of the last move ran on through ⏯ pause,
        # so the first tick after a pause of 5 s or more took it for a stall.
        self.tick_after(0.2)
        self.now += 6.0                 # ⏯ paused: the tick does not run
        self.desk.level_owed = False
        with mock.patch.object(self.desk, "_xfade_follow", create=True), \
                mock.patch.object(self.desk, "_deckset", create=True), \
                mock.patch.object(self.desk, "_refresh_wake_lock", create=True), \
                mock.patch.object(self.desk, "_stop_background_analysis", create=True), \
                mock.patch.object(self.desk, "_refresh_loudness_gain", create=True):
            self.desk._on_playback_state(PLAYING)
        self.tick_after(0.2)            # the position has not moved yet
        self.assertEqual(self.desk.player.calls, [])
        self.toast.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
