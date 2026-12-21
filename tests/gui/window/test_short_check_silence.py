#!/usr/bin/env python3
"""⏱ The "Short" check counts only the silence the player skips.

Run:  py -m unittest tests.gui.window.test_short_check_silence -v

Review 2026-12-03 B7, Marcel's decision: head and tail silence are not play
time, a break inside the title is (planner.playlist.checks.audible_track_secs).
The window used to hand the checks the sum of every silent stretch, so a title
with a pause in the middle was flagged short though it plays its full length.
"""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_shortsil_"))

from gui.window.drop_probes import DropProbes
from gui.window.main_music import MusicCheckMixin


class _Cache:
    def __init__(self, spans):
        self.spans = spans

    def get_silences(self, path, touch_disk=True):
        return self.spans


def _window(spans):
    class Win(MusicCheckMixin):
        BEATS_PER_BAR = {}
        TEMPO_RATIOS = (1.0,)
        _settings = {"check_min_play_secs": 90, "check_max_play_secs": 300}
        library = SimpleNamespace(cache=_Cache(spans), drop_probes=DropProbes())
        _check_noise = False
        desks = ()   # nothing played, so nothing failed
    return Win()


def _title(duration):
    return SimpleNamespace(path=Path("/music/Waltz (SW 29).mp3"), title="Waltz",
                           dance="SW", features=None, bpm=0, duration=duration)


def _short(issues):
    return [i for i in issues if i.startswith("⏱")]


class ShortCheckSilenceTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_a_break_inside_the_title_is_play_time(self):
        win = _window([[0.0, 1.0], [40.0, 55.0], [98.0, 100.0]])
        self.assertEqual(_short(win.track_issues(_title(100), probe_silence=False)), [])

    # ===== Core behavior =====

    def test_head_and_tail_silence_still_make_a_title_short(self):
        win = _window([[0.0, 6.0], [92.0, 100.0]])
        issues = _short(win.track_issues(_title(100), probe_silence=False))
        self.assertEqual(len(issues), 1)
        self.assertIn("1:26", issues[0])     # 100 s minus 6 s head, 8 s tail

    # ===== Coverage and null checks =====

    def test_no_known_silence_judges_the_file_length(self):
        win = _window(None)
        self.assertEqual(_short(win.track_issues(_title(100), probe_silence=False)), [])
        self.assertEqual(len(_short(win.track_issues(_title(80), probe_silence=False))), 1)


if __name__ == "__main__":
    unittest.main()
