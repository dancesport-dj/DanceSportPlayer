#!/usr/bin/env python3
"""✕ with music on: it fades out before the app goes.

Run:  py -m unittest tests.player.window.test_quit_fade -v

Marcel: "if i close the window and a music from cartwall or main player is
still playing fade it out with the configured intervall before closing the
app". The title fades over its list's fade time and HOLDS at silence — a fade
that ended like a timed cut would start the next title on the way out — and
every sounding pad over its own fade or the wall's. The window closes itself
when the longest is done; a second ✕ meanwhile goes at once.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_quit_fade_"))

from PySide6.QtMultimedia import QMediaPlayer

from player.audio.fade_now import FadeNow
from player.audio.mix import OutputMix
from player.window.closing import Closing

PLAYING = QMediaPlayer.PlaybackState.PlayingState
PAUSED = QMediaPlayer.PlaybackState.PausedState


class _Player:
    def __init__(self, state):
        self.state = state

    def playbackState(self):
        return self.state


class _Voices:
    def __init__(self, fade_ms):
        self.fade_ms = fade_ms
        self.stopped = 0

    def stop_all(self):
        self.stopped += 1
        return self.fade_ms


class _Cue:
    """The 🎧 pre-listen player."""

    def __init__(self, sounding=True):
        self.on = sounding
        self.faded = []

    def sounding(self):
        return self.on

    def fade_out_to_quit(self, secs):
        self.faded.append(secs)
        return round(secs * 1000)


class _Timer:
    def __init__(self):
        self.started = 0

    def start(self):
        self.started += 1


def _desk(state=PLAYING, fade=3.0, pad_ms=None):
    from player.audio.between_dances import BetweenDances
    from tests.player.desk_support import windowAsDesk
    d = windowAsDesk()()
    d.player = _Player(state)
    d._playback = SimpleNamespace(path=Path(r"C:\music\waltz.mp3"))
    d._fade_now = FadeNow()
    d.closing = Closing()   # the window's
    d._mix = OutputMix()
    d._settings = {}
    d._fade_timer = _Timer()
    d.cart_voices = _Voices(pad_ms) if pad_ms is not None else None
    d.cartwall = SimpleNamespace(end_queue_run=lambda: None)  # built with the voices
    d._hush_pads = lambda: None   # CartwallMixin's
    d._between = BetweenDances()
    d._pv = {"fade": fade}.__getitem__
    d.play_panel = SimpleNamespace(fade_secs=lambda: fade)
    d._set_fade_indicator = lambda on: None
    d.close = lambda: None              # the window's own close()
    d._show_quit_fade = mock.Mock()     # the "closing" window, a real widget
    return d


def _in_the_pause(d):
    """`d` inside a pause, its tick wired up far enough to reach the fade."""
    d._between.pending = ("deck", 3, Path(r"C:\music\next.mp3"))
    d._is_playing_mode = lambda: True
    d._deck_advance = lambda deck: True
    d._set_countdown = lambda text: None
    d._fire_pending_advance = mock.Mock()
    d._follow_the_list = lambda: True   # the next title is still in its list
    return d


class FadeOutToQuitTest(unittest.TestCase):

    def test_the_title_fades_over_its_lists_fade_time(self):
        d = _desk(fade=3.0)
        self.assertEqual(d._fade_out_to_quit(), 3000)
        self.assertTrue(d._fade_now.running)
        self.assertEqual(d._fade_timer.started, 1)

    def test_the_fade_holds_instead_of_starting_the_next_title(self):
        d = _desk()
        d._fade_out_to_quit()
        self.assertTrue(d._fade_now.hold)

    def test_a_fade_already_running_is_kept_and_made_to_hold(self):
        d = _desk(fade=3.0)
        d._fade_now.start(8.0)            # 🔉↓ pressed before the ✕
        d._fade_out_to_quit()
        self.assertTrue(d._fade_now.hold)
        self.assertEqual(d._fade_now.total, 8.0)

    def test_sounding_pads_fade_and_the_longest_is_waited_for(self):
        d = _desk(state=PAUSED, pad_ms=4000)
        self.assertEqual(d._fade_out_to_quit(), 4000)
        self.assertEqual(d.cart_voices.stopped, 1)

    def test_title_and_pads_wait_for_the_longer(self):
        d = _desk(fade=3.0, pad_ms=1500)
        self.assertEqual(d._fade_out_to_quit(), 3000)

    def test_nothing_sounding_waits_for_nothing(self):
        d = _desk(state=PAUSED, pad_ms=0)
        self.assertEqual(d._fade_out_to_quit(), 0)
        self.assertFalse(d._fade_now.running)

    def test_a_pre_listen_alone_fades_too(self):
        # Marcel: "when only the mini player f.e. from library is playing and
        # i quit the app it does not the fadeout like when in main player".
        # The library's ▶ always plays on the 🎧 pre-listen player.
        d = _desk(state=PAUSED, fade=3.0)
        d.audio_device = SimpleNamespace(cue=_Cue())
        self.assertEqual(d._fade_out_to_quit(), 3000)
        self.assertEqual(d.audio_device.cue.faded, [3.0])

    def test_a_silent_pre_listen_asks_for_no_fade_length(self):
        # A list saved by an older version has no "fade": `_pv` raised a
        # KeyError inside closeEvent, and the app could not quit (full
        # suite 2026-12-18, test_celebrate_switch).
        d = _desk(state=PAUSED)
        d._pv = {}.__getitem__
        d.play_panel = None
        d.audio_device = SimpleNamespace(cue=_Cue(sounding=False))
        self.assertEqual(d._fade_out_to_quit(), 0)

    def test_a_list_without_a_fade_still_fades_the_pre_listen(self):
        d = _desk(state=PAUSED, fade=2.0)
        d._pv = {}.__getitem__
        d.audio_device = SimpleNamespace(cue=_Cue())
        self.assertEqual(d._fade_out_to_quit(), 2000)



class PauseQuitFadeTest(unittest.TestCase):
    """A pause that runs out under the quit fade must stay silent until the
    window goes — no next title on the way out."""

    def test_a_pause_run_out_while_quitting_starts_no_next_title(self):
        d = _in_the_pause(_desk(state=PAUSED, pad_ms=2000))
        d._fade_out_to_quit()
        d.closing.quitting = True
        d._between.advance_at = time.monotonic() - 0.1   # the pause is over
        d._between_tick(d.player, d._between.pending)
        d._fire_pending_advance.assert_not_called()

    def test_without_quitting_the_same_pause_starts_it(self):
        d = _in_the_pause(_desk(state=PAUSED))
        d._between.advance_at = time.monotonic() - 0.1
        d._hold_for_announcement = lambda: False
        d._between_tick(d.player, d._between.pending)
        d._fire_pending_advance.assert_called_once()


class QuitAfterFadeTest(unittest.TestCase):

    def test_the_close_waits_for_the_fade_then_comes_back(self):
        d = _desk(fade=2.0)
        with mock.patch("player.window.main_desktop.QTimer.singleShot") as shot:
            self.assertTrue(d._quit_after_fade())
        ms, _ctx, again = shot.call_args.args
        self.assertGreaterEqual(ms, 2000)
        self.assertIs(again, d.close)

    def test_the_second_close_goes_at_once(self):
        d = _desk(fade=2.0)
        with mock.patch("player.window.main_desktop.QTimer.singleShot"):
            d._quit_after_fade()
        self.assertFalse(d._quit_after_fade())

    def test_with_nothing_sounding_the_close_goes_at_once(self):
        d = _desk(state=PAUSED)
        self.assertFalse(d._quit_after_fade())
        d._show_quit_fade.assert_not_called()

    def test_the_fade_says_the_app_is_closing(self):
        # Marcel: "so the user not think that it stucks".
        d = _desk(fade=2.0)
        with mock.patch("player.window.main_desktop.QTimer.singleShot"):
            d._quit_after_fade()
        (ms,), _ = d._show_quit_fade.call_args
        self.assertAlmostEqual(ms, 2000, delta=20)


if __name__ == "__main__":
    unittest.main()
