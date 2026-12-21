"""🔀 The title a crossfade will bring in is measured while it is preloaded.

Run:  py -m unittest tests.player.window.test_xfade_preload -v

The pause before a dance gives the next title's loudness probe its room
(`_queue_auto_advance`). A crossfade has no pause: the incoming title starts
under the running one, so its measurement has to start when the spare player
opens the file, or a title nobody measured comes in at its own level.
"""
import unittest
from pathlib import Path
from unittest import mock

from player.audio.between_dances import BetweenDances
from player.audio.playback_state import PlaybackState
from player.window.main_xfade import CrossfadeMixin

NEXT = r"C:\music\WW\Mondschein.mp3"


class _Spare:
    def __init__(self):
        self.url = None

    def source(self):
        return self.url

    def setSource(self, url):
        self.url = url


class _Desk(CrossfadeMixin):
    win = property(lambda self: self)   # desk and window in one fake

    def __init__(self):
        self.spare = _Spare()
        self._between = BetweenDances()
        self._playback = PlaybackState()
        self._await_loudness = mock.Mock(return_value=False)

    def _crossfade_target(self):
        return ("deck", 3, NEXT)

    def _spare_deck(self):
        return self.spare

    def _source_url(self, path):
        return "file:///" + path


class XfadePreloadTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_incoming_title_is_measured_when_it_is_preloaded(self):
        """Review 2026-11-29: the preload opened the file but never asked
        for its loudness, so an unmeasured title faded in unlevelled."""
        desk = _Desk()
        desk._preload_incoming()
        desk._await_loudness.assert_called_once_with(Path(NEXT), False)

    # ===== Core behavior =====

    def test_the_ticks_after_the_preload_ask_nothing_more(self):
        desk = _Desk()
        for _ in range(3):
            desk._preload_incoming()
        self.assertEqual(desk._await_loudness.call_count, 1)


if __name__ == "__main__":
    unittest.main()
