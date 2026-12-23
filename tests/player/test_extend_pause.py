#!/usr/bin/env python3
"""⏱➕ moves the running pause's deadline by one more pause length.

Run:  py -m unittest tests.player.test_extend_pause -v
"""

import os
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_extend_pause_"))

from player.audio.between_dances import BetweenDances
from player.window.main_pause import PauseMusicMixin


class _Win:
    _extend_pause = PauseMusicMixin._extend_pause

    def __init__(self):
        self.win = self   # the desk's own window: the fake plays both
        self._between = BetweenDances()
        self._between.pending = (None, 0, None)
        self._engine_pause_secs = lambda: 20
        self._set_countdown = lambda _text: None
        self.statusBar = lambda: mock.Mock()


class ExtendPauseTest(unittest.TestCase):

    def test_a_running_pause_moves_its_deadline(self):
        w = _Win()
        w._between.advance_at = at = time.monotonic() + 10.0
        w._extend_pause()
        self.assertEqual(w._between.advance_at, at + 20)

    def test_a_pause_held_by_planning_keeps_the_extension(self):
        """Planning holds the pause at the seconds it had left, and each tick
        sets the deadline from those again — so ⏱➕ has to add to them too."""
        w = _Win()
        from player.window.main_play_tick import PlayTickMixin
        w = _Win()
        w._between_tick = PlayTickMixin._between_tick.__get__(w)
        w._deck_advance = lambda _deck: True
        w._looping = lambda: False
        w._follow_the_list = lambda: True
        w._is_playing_mode = lambda: False     # ✏️ planning is open
        w._set_fade_indicator = lambda _on: None
        w._between.advance_at = time.monotonic() + 10.0
        w._between_tick(None, w._between.pending)     # planning holds the pause
        w._extend_pause()
        w._between_tick(None, w._between.pending)     # …and the next tick
        left = w._between.advance_at - time.monotonic()
        self.assertGreater(left, 29.0)


if __name__ == "__main__":
    unittest.main()
