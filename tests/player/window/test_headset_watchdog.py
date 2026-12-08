#!/usr/bin/env python3
"""The load watchdog leaves a play that the headset question is holding alone.

Run:  .venv/Scripts/python.exe -m unittest tests.player.window.test_headset_watchdog -v
"""
import unittest
from unittest import mock

from PySide6.QtMultimedia import QMediaPlayer

from player.window import main_load
from player.window.main_load import TrackLoadMixin


def _host(asking):
    host = mock.Mock()
    host._playback.token = 1
    host.player.playbackState.return_value = QMediaPlayer.PlaybackState.StoppedState
    host.player.mediaStatus.return_value = QMediaPlayer.MediaStatus.LoadedMedia
    host._playback.stale_error_token = None
    host._set_deck_source = lambda url: TrackLoadMixin._set_deck_source(host, url)
    vars(host)["_headset_asking"] = asking
    return host


class WatchdogTest(unittest.TestCase):
    def check(self, host):
        with mock.patch.object(main_load.QTimer, "singleShot") as single:
            TrackLoadMixin._check_playback(host, 1, mock.Mock(name="path"))
        return single

    def test_a_play_held_for_the_question_is_not_reloaded(self):
        for flag in ("_headset_asking", "_headset_dialog"):
            host = _host(False)
            vars(host)[flag] = True
            single = self.check(host)
            host.player.stop.assert_not_called()
            host.player.setSource.assert_not_called()
            host.player.play.assert_not_called()
            single.assert_called_once()          # looks again later

    def test_a_play_held_for_the_quiet_volume_question_waits_too(self):
        """Marcel 2026-12-07: while the 🔈 box was open the watchdog gave the
        title up ("would not play, skipped to next title")."""
        for flag in ("_quiet_asking", "_quiet_dialog"):
            host = _host(False)
            vars(host)[flag] = True
            single = self.check(host)
            host._playback_failed.assert_not_called()
            host.player.setSource.assert_not_called()
            single.assert_called_once()

    def test_a_really_stuck_play_is_still_reloaded(self):
        host = _host(False)
        self.check(host)
        host.player.setSource.assert_called()
        host.player.play.assert_called_once()

    def test_a_reload_after_the_start_seek_seeks_again(self):
        """F63: the media took the ↩ pick-up (or ⏩ pre-roll) seek, then fell
        to Stopped. The reload started at 0:00 with that ground still booked
        as skipped, so the ⏳ cut came early."""
        host = _host(False)
        host.resume_seek_ms = None
        host._playback.offset_ms = 30_000
        self.check(host)
        self.assertEqual(host.resume_seek_ms, 30_000)
        self.assertEqual(host._playback.offset_ms, 0)

    def test_a_start_seek_still_waiting_is_left_as_it_is(self):
        host = _host(False)
        host.resume_seek_ms = 30_000
        host._playback.offset_ms = 0
        self.check(host)
        self.assertEqual(host.resume_seek_ms, 30_000)
        self.assertEqual(host._playback.offset_ms, 0)

    def test_errors_of_the_stuck_source_are_not_booked_to_the_retry(self):
        """B13: an error the first attempt queued failed the retry, which
        _load_track and the stall watch guard against with the same token."""
        host = _host(False)
        self.check(host)
        self.assertEqual(host._playback.stale_error_token, 1)
        TrackLoadMixin._on_player_error(host, None, "queued by the first try")
        host._pending_failover.assert_not_called()
        host._playback_failed.assert_not_called()


if __name__ == "__main__":
    unittest.main()
