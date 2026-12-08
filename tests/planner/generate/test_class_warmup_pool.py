"""The Eintanzen pool of one tournament class: in tempo, in the class, in the style.

Run:  .venv/Scripts/python.exe -m unittest tests.planner.generate.test_class_warmup_pool -v

`class_warmup_pool` keeps a dance's titles inside the class's TSO tempo
window, with the small pitch-up margin of BELOW_TEMPO_EXT (Tango T30 and
Jive T41 may play, one below the minimum). Its class filter is hard: unlike
the competition generator it does not fall back to class-excluded titles
when nothing else fits.
"""
import unittest
from pathlib import Path

from planner.generate.training import class_warmup_pool
from planner.models import MusicEntry

FOLDER = {"Standard": "standardcd", "Latin": "lateincd"}


def _song(dance, bpm, classes_ok=None, folder="standardcd"):
    return MusicEntry(path=Path(f"C:/m/{folder}/{dance} T{bpm}.mp3"),
                      title=f"{dance} T{bpm}", dance=dance, bpm=bpm,
                      classes_ok=classes_ok)


def _titles(entries):
    return [e.title for e in entries]


class ClassWarmupPoolTest(unittest.TestCase):

    def pool(self, style, dance, bpms, **kw):
        songs = [_song(dance, bpm, folder=FOLDER[style]) for bpm in bpms]
        return _titles(class_warmup_pool(songs, style, dance, "S", **kw))

    # ===== Acceptance criteria =====

    def test_a_tango_outside_the_tempo_window_is_dropped(self):
        self.assertEqual(self.pool("Standard", "TG", [29, 32, 34]), ["TG T32"])

    def test_a_class_excluded_title_is_dropped(self):
        songs = [_song("TG", 32, ["D", "C"]), _song("TG", 33, ["A", "S"])]
        self.assertEqual(_titles(class_warmup_pool(songs, "Standard", "TG", "S")),
                         ["TG T33"])

    def test_tango_t30_is_let_in_but_t29_is_not(self):
        self.assertEqual(self.pool("Standard", "TG", [29, 30, 33]),
                         ["TG T30", "TG T33"])

    def test_jive_t41_is_let_in_but_t40_is_not(self):
        self.assertEqual(self.pool("Latin", "JI", [40, 41, 44]),
                         ["JI T41", "JI T44"])

    # ===== Core behavior =====

    def test_the_class_filter_has_no_fallback(self):
        """Every Tango is tagged for other classes: the pool stays empty, where
        the competition generator would fall back to them."""
        songs = [_song("TG", 32, ["D"]), _song("TG", 33, ["C"])]
        self.assertEqual(class_warmup_pool(songs, "Standard", "TG", "S"), [])

    def test_without_relax_the_margin_is_gone(self):
        self.assertEqual(self.pool("Standard", "TG", [30, 31], relax=False),
                         ["TG T31"])

    def test_a_dance_without_a_margin_gets_none(self):
        self.assertEqual(self.pool("Standard", "LW", [27, 28, 30, 31]),
                         ["LW T28", "LW T30"])

    def test_a_title_of_the_other_style_stays_out(self):
        songs = [_song("TG", 32, folder="lateincd"), _song("TG", 33)]
        self.assertEqual(_titles(class_warmup_pool(songs, "Standard", "TG", "S")),
                         ["TG T33"])

    def test_another_dance_stays_out(self):
        songs = [_song("WW", 59), _song("TG", 32)]
        self.assertEqual(_titles(class_warmup_pool(songs, "Standard", "TG", "S")),
                         ["TG T32"])

    # ===== Coverage and null checks =====

    def test_a_title_without_a_class_tag_is_kept(self):
        songs = [_song("TG", 32, None), _song("TG", 33, [])]
        self.assertEqual(_titles(class_warmup_pool(songs, "Standard", "TG", "S")),
                         ["TG T32", "TG T33"])

    def test_a_title_without_a_tempo_is_kept(self):
        self.assertEqual(self.pool("Standard", "TG", [None]), ["TG TNone"])

    def test_a_christmas_title_stays_out(self):
        song = _song("TG", 32)
        song.is_xmas = True
        self.assertEqual(class_warmup_pool([song], "Standard", "TG", "S"), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
