"""What a round's name says it is (planner.models.round_name_kind).

Run:  py -m unittest tests.planner.test_round_name_kind -v

The m3u import's tier, the per-round dance lengths and the final-only checks
all read a round name through this one classifier. It reads words, not
substrings: a '1/2' in 'Runde 1/2' is no semifinal and 'Favoriten' holds no
'vor'.
"""
import unittest

from planner.models import RoundName, round_name_kind
from planner.playing.play_sets import round_kind
from planner.playlist.checks import is_final_round


class RoundNameKindTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_fraction_is_a_round_only_next_to_final(self):
        for name in ("Runde 1/2", "Standard 1/2", "Vorrunde 1/2", "Runde 1/4", "Latein 1/8"):
            self.assertNotIn(round_name_kind(name),
                             (RoundName.SEMI, RoundName.QUARTER), name)
        self.assertEqual(round_name_kind("1/2 Finale"), RoundName.SEMI)
        self.assertEqual(round_name_kind("1/4-Finale"), RoundName.QUARTER)

    def test_a_halb_finale_written_apart_is_the_semifinal(self):
        for name in ("Halb-Finale", "Halb Finale"):
            self.assertEqual(round_name_kind(name), RoundName.SEMI, name)
            self.assertFalse(is_final_round(name), name)

    def test_semi_pro_is_no_semifinal(self):
        self.assertEqual(round_name_kind("WDSF Semi-Pro Finale"), RoundName.FINAL)
        self.assertEqual(round_name_kind("Semi Pro Finale"), RoundName.FINAL)

    def test_vor_counts_only_at_the_start_of_a_word(self):
        self.assertEqual(round_name_kind("Favoriten Finale"), RoundName.FINAL)
        self.assertIsNone(round_name_kind("Vorfinale"))
        self.assertIsNone(round_name_kind("Vor-Finale"))

    def test_final_is_a_word_of_its_own(self):
        self.assertIsNone(round_name_kind("Finalist Cup"))
        self.assertEqual(round_kind("Finalist Cup"), None)
        for name in ("Grand Final", "Final Standard", "Wiederholung Finale",
                     "2. Endrunde", "FINAL", "Finals"):
            self.assertEqual(round_name_kind(name), RoundName.FINAL, name)
            self.assertEqual(round_kind(name), "final", name)

    def test_a_sixteenth_final_is_no_final(self):
        self.assertEqual(round_name_kind("1/16 Finale"), RoundName.QUARTER)
        self.assertFalse(is_final_round("1/16 Finale"))
        self.assertEqual(round_kind("1/16 Finale"), "inter")

    # ===== Core behavior =====
    def test_the_named_rounds(self):
        cases = {"Vorrunde": RoundName.FIRST, "Vorrunde 1": RoundName.FIRST,
                 "1. Vorrunde": RoundName.FIRST, "1. Zwischenrunde": RoundName.INTER,
                 "Viertelfinale": RoundName.QUARTER, "Quarter-Final": RoundName.QUARTER,
                 "Eighth final": RoundName.QUARTER, "Achtelfinale": RoundName.QUARTER,
                 "Halbfinale": RoundName.SEMI, "Semifinal": RoundName.SEMI,
                 "Semi-final": RoundName.SEMI, "Semi": RoundName.SEMI,
                 "Finale": RoundName.FINAL}
        for name, kind in cases.items():
            self.assertEqual(round_name_kind(name), kind, name)

    def test_only_the_round_of_a_stacked_name_counts(self):
        self.assertIsNone(round_name_kind("Semi-Pro Cup — Standardrunde 1"))
        self.assertEqual(round_name_kind("Finalist Cup — Halbfinale"), RoundName.SEMI)

    # ===== Coverage and null checks =====
    def test_no_name_says_nothing(self):
        for name in ("", None, "Runde 2", "Standardrunde 1"):
            self.assertIsNone(round_name_kind(name), name)


if __name__ == "__main__":
    unittest.main()
