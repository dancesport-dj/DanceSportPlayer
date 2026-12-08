"""The competition generator's pool for one dance: in tempo and in the class.

Run:  .venv/Scripts/python.exe -m unittest tests.planner.test_pool_tempo_class -v

`_get_pool` (through `_dance_songs`) leaves out a title outside the class's
tempo window (BELOW_TEMPO_EXT lets Tango T30 in) and a title tagged for other
classes. When every in-tempo title of the dance is class-excluded, the pool
falls back to those titles rather than leave the slot blank (decided
behaviour, docs/manual-planner/02-planning.md); the Eintanzen pool does not.
"""
import os
import tempfile
import unittest
from pathlib import Path

# Before the first planner import: no test here may touch the real audio_features.db.
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pool_state_"))

from planner.generate.suggester import PlaylistSuggester, PoolQuery
from planner.models import MusicEntry, Strategy
from planner.music.library import MusicLibrary


def _tango(bpm, classes_ok=None):
    return MusicEntry(path=Path(f"C:/m/standardcd/Tango T{bpm}.mp3"),
                      title=f"Tango T{bpm}", dance="TG", bpm=bpm,
                      classes_ok=classes_ok)


def _pool_titles(*songs):
    lib = MusicLibrary()
    lib.entries = list(songs)
    pool = PlaylistSuggester(lib, seed=1)._get_pool(
        PoolQuery("TG", "S", "", Strategy.ALL, style="Standard"), set())
    return [e.title for e in pool]


class PoolTempoClassTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_a_title_outside_the_tempo_window_is_left_out(self):
        self.assertEqual(_pool_titles(_tango(29), _tango(32), _tango(34)),
                         ["Tango T32"])

    def test_a_class_excluded_title_is_left_out(self):
        self.assertEqual(_pool_titles(_tango(32, ["D", "C"]), _tango(33, ["A", "S"])),
                         ["Tango T33"])

    def test_with_every_in_tempo_title_class_excluded_the_pool_falls_back_to_them(self):
        """Only the in-tempo ones: the out-of-window S title stays out."""
        self.assertEqual(_pool_titles(_tango(32, ["D"]), _tango(35, ["S"])),
                         ["Tango T32"])

    # ===== Core behavior =====

    def test_tango_t30_is_let_in_but_t29_is_not(self):
        self.assertEqual(_pool_titles(_tango(29), _tango(30)), ["Tango T30"])

    def test_with_no_title_in_tempo_the_pool_is_empty(self):
        self.assertEqual(_pool_titles(_tango(28), _tango(35)), [])

    # ===== Coverage and null checks =====

    def test_a_title_without_a_tempo_is_kept(self):
        self.assertEqual(_pool_titles(_tango(None)), ["Tango TNone"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
