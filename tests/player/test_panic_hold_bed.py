#!/usr/bin/env python3
"""🛑 A title held by the panic fade lets the 🎶 background pads come back.

Run:  .venv\\Scripts\\python.exe -m unittest tests.player.test_panic_hold_bed -v

A user stopped titles with 🛑 and the background stayed silent: the hold ends
in a pause, and a paused deck keeps the bed down. Marcel, 2026-12-09: "when
using the red button a background could be played while an announcement
happens. only the play pause button should not trigger it". So a 🛑 hold
counts as a stop for the wall; ⏯ Pause still keeps the bed down.
"""

import os
import tempfile
import time
import unittest
from types import SimpleNamespace
from typing import Any

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_panic_bed_"))

from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication

from player.audio.playback_state import PlaybackState
from player.window.main_cartwall import CartwallMixin
from tests.player.test_cartwall_pd_wait import _Voices
from tests.player.test_fade_blip import _LoggedDesk
from tests.qt_test_support import reap_widget

PLAYING = QMediaPlayer.PlaybackState.PlayingState
PAUSED = QMediaPlayer.PlaybackState.PausedState


def _wall(panic_held):
    d: Any = CartwallMixin.__new__(CartwallMixin)
    d.desks = [d]   # the window and its one desk in one
    d._acting_desk = lambda: d
    d.cart_voices = _Voices()
    d.player = SimpleNamespace(playbackState=lambda: PAUSED)
    d._settings = {}
    d.pd_hold = None
    d._playback = PlaybackState()
    d._playback.panic_held = panic_held
    return d


class PanicHoldBedTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    # ===== Acceptance criteria =====

    def test_a_title_held_by_the_red_button_lets_the_bed_up(self):
        d = _wall(panic_held=True)
        d._cart_follow_deck(PAUSED)
        self.assertEqual(d.cart_voices.told, [False])

    def test_a_title_paused_with_play_pause_keeps_the_bed_down(self):
        d = _wall(panic_held=False)
        d._cart_follow_deck(PAUSED)
        self.assertEqual(d.cart_voices.told, [True])

    # ===== Core behavior =====

    def test_the_hold_marks_the_title_before_it_pauses(self):
        """The pause fires playbackStateChanged, which asks the wall: the
        mark has to be there by then."""
        desk = _LoggedDesk()
        self.addCleanup(reap_widget, desk)
        marked = []
        desk.player.pause = lambda: marked.append(desk._playback.panic_held)
        desk._fade_and_hold()
        desk._fade_now.end = time.monotonic() - 0.1
        desk._on_play_tick()
        self.assertEqual(marked, [True])

    def test_playing_again_ends_the_hold(self):
        """⏯ after 🛑 runs the title again; a ⏯ Pause after that is a pause."""
        d = _wall(panic_held=True)
        d._cart_follow_deck(PLAYING)
        d._cart_follow_deck(PAUSED)
        self.assertEqual(d.cart_voices.told, [True, True])
        self.assertFalse(d._playback.panic_held)


if __name__ == "__main__":
    unittest.main()
