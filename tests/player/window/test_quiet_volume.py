#!/usr/bin/env python3
"""🔈 A title about to start with the music fader under 25 % is asked about.

Marcel: "Warn in a Dialog if we want to play a title from playlist an volume
is below 25%. Ask if intended and give option to set volume to 50 75 100".

Run:  .venv\\Scripts\\python.exe -m unittest tests.player.window.test_quiet_volume -v
"""
import os
import unittest
from unittest import mock

from PySide6.QtMultimedia import QMediaPlayer

from player.audio.quiet_guard import QuietGuard
from player.window import main_quiet_volume
from player.window.main_audio import AudioLevelMixin
from player.window.main_quiet_volume import QuietVolumeMixin

GUARD_ON = {"DANCEPLAYLIST_NO_QUIET_GUARD": ""}


def _host(base=0.2, paused=False, fading=False, wishlist=False):
    host = mock.Mock()
    host.win = host
    host._mix.base = base
    host._playback.token = 1
    host.player.playbackState.return_value = (
        QMediaPlayer.PlaybackState.PausedState if paused
        else QMediaPlayer.PlaybackState.StoppedState)
    host._between.xfade.fading = fading
    host._wishlist_on_air.return_value = wishlist

    def set_base(v):
        host._mix.base = v
    host._set_base_volume.side_effect = set_base
    host._ask_quiet_volume.side_effect = lambda: QuietVolumeMixin._ask_quiet_volume(host)
    return host


def _box(pressed: int):
    """A QMessageBox whose user pressed button `pressed`: 0-2 = 50/75/100 %, 3 = Keep."""
    box = mock.Mock()
    buttons = [mock.Mock(name=n) for n in ("50", "75", "100", "keep")]
    box.addButton.side_effect = buttons
    box.addButton.side_effect_buttons = buttons
    box.clickedButton.return_value = buttons[pressed]
    return box


def _held(host) -> bool:
    with mock.patch.dict(os.environ, GUARD_ON), \
            mock.patch.object(main_quiet_volume, "QTimer"):
        return QuietVolumeMixin._quiet_play_gate(host)


def _ask(host, box):
    with mock.patch.dict(os.environ, GUARD_ON), \
            mock.patch.object(main_quiet_volume, "QMessageBox") as cls:
        cls.return_value = box
        cls.ButtonRole = mock.Mock()
        QuietVolumeMixin._ask_quiet_volume(host)


class QuietVolumeTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_a_playlist_title_under_25_percent_is_held_for_the_question(self):
        self.assertTrue(_held(_host(base=0.2)))

    def test_raising_to_50_75_or_100_sets_the_volume_and_plays(self):
        for pressed, level in ((0, 0.5), (1, 0.75), (2, 1.0)):
            host = _host(base=0.2)
            _ask(host, _box(pressed))
            self.assertEqual(host._mix.base, level)
            host.player.play.assert_called_once()

    def test_keeping_it_plays_at_the_low_level(self):
        host = _host(base=0.2)
        _ask(host, _box(3))
        self.assertEqual(host._mix.base, 0.2)
        host.player.play.assert_called_once()

    def test_keep_is_what_enter_gives(self):
        """Marcel 2026-12-07: "default choice of dialog should be the keep
        option"."""
        box = _box(3)
        _ask(_host(base=0.2), box)
        keep = box.addButton.side_effect_buttons[3]
        box.setDefaultButton.assert_called_once_with(keep)

    def test_the_box_has_a_title_of_its_own(self):
        """Marcel 2026-12-07: "its title is only python"."""
        box = _box(3)
        _ask(_host(base=0.2), box)
        (title,), _kw = box.setWindowTitle.call_args
        self.assertIn("🔈", title)

    # ===== Core behavior =====

    def test_25_percent_and_more_plays_straight_away(self):
        self.assertFalse(_held(_host(base=0.25)))

    def test_a_wishlist_title_is_not_asked_about(self):
        self.assertFalse(_held(_host(base=0.1, wishlist=True)))

    def test_a_resume_from_pause_is_not_asked_about(self):
        self.assertFalse(_held(_host(base=0.1, paused=True)))

    def test_a_crossfade_is_not_asked_about(self):
        self.assertFalse(_held(_host(base=0.1, fading=True)))

    def test_a_kept_level_is_not_asked_about_again(self):
        host = _host(base=0.2)
        _ask(host, _box(3))
        self.assertFalse(_held(host))

    def test_the_fader_pushed_to_100_percent_asks_again_after_keep(self):
        """Marcel 2026-12-11: Keep holds until the fader went to 100 %."""
        host = _host(base=0.2)
        _ask(host, _box(3))
        host._mix.set_base.side_effect = lambda v: setattr(host._mix, "base", v)
        AudioLevelMixin._set_base_volume(host, 1.0)
        AudioLevelMixin._set_base_volume(host, 0.2)
        self.assertTrue(_held(host))

    def test_a_stop_while_the_box_is_open_wins(self):
        host = _host(base=0.2)
        box = _box(0)
        box.exec.side_effect = lambda: setattr(host._playback, "token", 2)
        _ask(host, box)
        host.player.play.assert_not_called()

    def test_a_play_while_the_box_is_open_waits_with_it(self):
        host = _host(base=0.2)
        vars(host)["_quiet_dialog"] = True
        self.assertTrue(_held(host))

    # ===== Coverage and null checks =====

    def test_switched_off_for_the_suite_it_never_holds(self):
        with mock.patch.dict(os.environ, {"DANCEPLAYLIST_NO_QUIET_GUARD": "1"}):
            self.assertFalse(QuietVolumeMixin._quiet_play_gate(_host(base=0.1)))


class QuietGuardTest(unittest.TestCase):
    """Marcel 2026-12-11: "if a user choose keep we dont warn him again
    unless he sets volume to 100% and after that lower"."""

    def test_after_keep_not_even_a_quieter_level_asks(self):
        guard = QuietGuard()
        guard.remember(0.2)
        self.assertFalse(guard.asks(0.2))
        self.assertFalse(guard.asks(0.05))

    def test_the_fader_at_100_percent_asks_again_once_it_is_low(self):
        guard = QuietGuard()
        guard.remember(0.2)
        guard.moved(1.0)
        self.assertTrue(guard.asks(0.2))

    def test_the_fader_short_of_100_percent_keeps_it_quiet(self):
        guard = QuietGuard()
        guard.remember(0.2)
        guard.moved(0.95)
        self.assertFalse(guard.asks(0.1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
