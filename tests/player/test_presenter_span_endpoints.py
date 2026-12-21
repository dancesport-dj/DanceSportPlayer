"""📺 The presenter's bar ends where playback ends: not at a cut a final's
celebration skips, and at dead air (#88). Which end wins is title_end's,
pinned in tests/planner/playing/test_title_end.py."""
import unittest
from pathlib import Path
from types import SimpleNamespace

from planner.playing.title_end import EndRules, TitleClock, title_end
from player.window.main_presenter import PresenterMixin


def _desk(pos_ms=60_000, dur_ms=240_000, limit=120, silence_ms=None, celebrating=False):
    desk = SimpleNamespace(
        player=SimpleNamespace(playbackRate=lambda: 1.0, position=lambda: pos_ms,
                                duration=lambda: dur_ms),
        _playback=SimpleNamespace(path=Path("a.mp3"), offset_ms=0, tempo_shift_secs=0.0),
        _title_end=lambda: title_end(
            EndRules(celebrating=celebrating, play_end_secs=float(limit),
                     silence_stop_ms=silence_ms), TitleClock()))
    desk._presenter_desk = lambda: desk   # the window and its one desk in one
    return desk


class SpanTest(unittest.TestCase):

    def left(self, **kw):
        return PresenterMixin._presenter_span(_desk(**kw))[2]

    def test_the_play_length_cut_is_the_end(self):
        self.assertAlmostEqual(self.left(), 60.0)

    def test_a_celebrating_title_runs_to_its_file_end(self):
        self.assertAlmostEqual(self.left(celebrating=True), 180.0)

    def test_with_no_play_length_dead_air_is_the_end(self):
        # The big player shows 🔇 there; the presenter ran on to the file's end.
        self.assertAlmostEqual(self.left(limit=0, silence_ms=90_000), 30.0)


if __name__ == "__main__":
    unittest.main()
