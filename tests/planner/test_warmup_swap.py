#!/usr/bin/env python3
"""Tests for the ↺ swap partner on the ETDS party list.

Run:  py -m unittest tests.planner.test_warmup_swap -v

↺ on a party list does not fetch a new title from the library: it swaps the row
with a title of the same dance from the bottom of the list. The leftovers come
first, the rounds at the very end that no longer fit the Standard / Latin order
because the other section ran dry. Without leftovers it's any title of that
dance from the bottom 30%.
"""

import random
import unittest
from pathlib import Path

from planner.generate.warmup import (
    warmup_leftover_start,
    warmup_promote_candidates,
    warmup_swap_partner,
)
from planner.models import MusicEntry


def _e(code: str, n: int) -> MusicEntry:
    social = {"DISCOFOX": "Discofox", "SALSA": "Salsa"}
    return MusicEntry(path=Path(rf"C:\music\{code}{n}.mp3"), title=f"{code} {n}",
                      dance=None if code in social else code,
                      other_genre=social.get(code), duration=180)


def _list(*rounds) -> list:
    """Rounds of dance codes, flattened into entries numbered per dance."""
    seen: dict[str, int] = {}
    out = []
    for codes in rounds:
        for c in codes:
            seen[c] = seen.get(c, 0) + 1
            out.append(_e(c, seen[c]))
    return out


class LeftoverStartTest(unittest.TestCase):

    def test_standard_rounds_back_to_back_after_latin_ran_dry(self):
        # S L S L S | S — the Standard round right after the last Latin one is
        # still in order; the one after it is a leftover.
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"], ["SA", "CC", "RB"],
                        ["LW", "TG", "SF"], ["LW", "QS"])
        self.assertEqual(warmup_leftover_start(entries), 15)

    def test_alternating_to_the_end_has_no_leftovers(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"], ["SA", "CC", "RB"])
        self.assertEqual(warmup_leftover_start(entries), len(entries))

    def test_a_list_cut_after_a_standard_round_has_no_leftovers(self):
        # max_tracks cut the list in the middle of a pass.
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"])
        self.assertEqual(warmup_leftover_start(entries), len(entries))

    def test_social_rounds_between_do_not_hide_the_leftovers(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"], ["DISCOFOX"],
                        ["LW", "SF", "QS"], ["SALSA"], ["LW", "TG", "SF"])
        # S L D | S Sal S  → leftovers start at the second Standard round.
        self.assertEqual(warmup_leftover_start(entries), 11)

    def test_a_single_section_list_has_no_leftovers(self):
        entries = _list(["LW", "TG", "QS"], ["LW", "SF", "QS"], ["LW", "TG"])
        self.assertEqual(warmup_leftover_start(entries), len(entries))


class SwapPartnerTest(unittest.TestCase):

    def test_prefers_a_leftover_of_the_same_dance(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"], ["SA", "CC", "RB"],
                        ["LW", "TG", "SF"], ["LW", "QS"])
        # The LW at 12 is in the bottom 30% too, but 15 is the leftover.
        for seed in range(20):
            self.assertEqual(warmup_swap_partner(entries, 0, random.Random(seed)), 15)

    def test_falls_back_to_the_bottom_30_percent(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"], ["SA", "CC", "RB"],
                        ["LW", "TG", "SF"], ["CC", "RB", "JI"])
        # 18 titles → the bottom 30% starts at 12; LW sits at 0, 6, 12.
        for seed in range(20):
            self.assertEqual(warmup_swap_partner(entries, 0, random.Random(seed)), 12)

    def test_picks_at_random_among_the_bottom_30_percent(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"], ["SA", "CC", "RB"],
                        ["TG", "SF", "QS"], ["CC", "RB", "JI"])
        # CC at 3, 10, 15: only 15 is in the bottom 30% (from 12 on).
        picks = {warmup_swap_partner(entries, 3, random.Random(s)) for s in range(20)}
        self.assertEqual(picks, {15})
        picks = {warmup_swap_partner(entries, 1, random.Random(s)) for s in range(40)}
        self.assertEqual(picks, {12})    # TG at 1 and 12
        entries.append(_e("TG", 9))        # a second TG at the end
        picks = {warmup_swap_partner(entries, 1, random.Random(s)) for s in range(40)}
        # 19 titles: the bottom 30% starts at 13, so the TG at 12 is out now.
        self.assertEqual(picks, {18})

    def test_never_the_row_itself(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"], ["LW", "SF", "QS"])
        self.assertIsNone(warmup_swap_partner(entries, 6))

    def test_none_when_the_dance_is_not_near_the_end(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["TG", "SF", "QS"], ["SA", "CC", "RB"])
        self.assertIsNone(warmup_swap_partner(entries, 0))

    def test_none_for_a_dance_that_is_alone_in_the_list(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["TG", "SF", "QS"], ["SA", "CC", "TG"])
        self.assertIsNone(warmup_swap_partner(entries, 4))   # the only RB

    def test_the_last_one_of_the_dance_when_none_is_near_the_end(self):
        """Marcel: "no other rumba near the end" — a rumba that sits earlier is
        still a rumba to swap with; the last one there is."""
        entries = _list(["LW", "RB", "QS"], ["CC", "TG", "JI"],
                        ["RB", "SF", "QS"], ["SA", "CC", "TG"])
        # 12 titles → the bottom 30% starts at 8; the RBs sit at 1 and 6.
        for seed in range(20):
            self.assertEqual(warmup_swap_partner(entries, 1, random.Random(seed)), 6)

    def test_the_last_of_several_when_none_is_near_the_end(self):
        entries = _list(["RB", "LW", "QS"], ["RB", "TG", "JI"],
                        ["RB", "SF", "QS"], ["SA", "CC", "TG"])
        for seed in range(20):
            self.assertEqual(warmup_swap_partner(entries, 0, random.Random(seed)), 6)
            self.assertEqual(warmup_swap_partner(entries, 3, random.Random(seed)), 6)

    def test_only_the_last_one_itself_has_no_partner(self):
        entries = _list(["RB", "LW", "QS"], ["RB", "TG", "JI"],
                        ["RB", "SF", "QS"], ["SA", "CC", "TG"])
        self.assertIsNone(warmup_swap_partner(entries, 6))

    def test_a_title_near_the_end_still_wins_over_the_last_one_overall(self):
        """The fallback only fills the gap: the leftover rule is unchanged."""
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"], ["SA", "CC", "RB"],
                        ["LW", "TG", "SF"], ["LW", "QS"])
        for seed in range(20):
            self.assertEqual(warmup_swap_partner(entries, 0, random.Random(seed)), 15)


class PromoteCandidatesTest(unittest.TestCase):
    """↺ Swap with a title further up: every title of the dance above the row."""

    def test_the_same_dance_above_the_row_top_first(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"], ["SA", "CC", "RB"], ["LW", "TG"])
        self.assertEqual(warmup_promote_candidates(entries, 12), [0, 6])

    def test_none_for_the_dances_first_title(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"], ["LW", "SF"])
        self.assertEqual(warmup_promote_candidates(entries, 0), [])

    def test_a_social_title_finds_its_genre_above(self):
        entries = _list(["DISCOFOX"], ["LW", "TG"], ["DISCOFOX"])
        self.assertEqual(warmup_promote_candidates(entries, 3), [0])


class SwapAgainTest(unittest.TestCase):
    """↺ again on the same row: the leftovers did not suit, the bottom 30%
    comes into the pick. Marcel: "we have 2 leftovers but i click a third or
    fourth time, it means they are not suitable"."""

    def entries(self):
        # S L S L S | S S: LW at 0, 6, 12 and the two leftovers at 15 and 18.
        return _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                     ["LW", "SF", "QS"], ["SA", "CC", "RB"],
                     ["LW", "TG", "SF"], ["LW", "QS", "TG"], ["LW", "SF"])

    def test_a_leftover_the_row_had_is_not_offered_again_first(self):
        entries = self.entries()
        self.assertEqual(warmup_leftover_start(entries), 15)
        for seed in range(20):
            pick = warmup_swap_partner(entries, 0, random.Random(seed),
                                       had=[entries[0], entries[15]])
            self.assertEqual(pick, 18)

    def test_once_every_leftover_was_there_the_bottom_30_percent_joins(self):
        entries = self.entries()
        had = [entries[0], entries[15], entries[18]]
        picks = {warmup_swap_partner(entries, 0, random.Random(s), had=had)
                 for s in range(80)}
        # 20 titles → the bottom 30% starts at 14: the LW at 12 stays out.
        self.assertEqual(picks, {15, 18})

    def test_a_title_of_the_bottom_30_percent_that_is_no_leftover_joins_too(self):
        # S L S L S L S | S: LW at 0, 6, 18 and the leftover at 21; 23 titles →
        # the bottom 30% starts at 16, so the LW at 18 is in it.
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"], ["SA", "CC", "RB"],
                        ["TG", "SF", "QS"], ["CC", "RB", "JI"],
                        ["LW", "TG", "SF"], ["LW", "QS"])
        self.assertEqual(warmup_leftover_start(entries), 21)
        for seed in range(20):   # first the leftover alone
            self.assertEqual(warmup_swap_partner(entries, 0, random.Random(seed)), 21)
        picks = {warmup_swap_partner(entries, 0, random.Random(s),
                                     had=[entries[0], entries[21]])
                 for s in range(80)}
        self.assertEqual(picks, {18, 21})

    def test_without_leftovers_every_click_picks_from_the_bottom_30_percent(self):
        entries = _list(["LW", "TG", "QS"], ["CC", "RB", "JI"],
                        ["LW", "SF", "QS"], ["SA", "CC", "RB"],
                        ["LW", "TG", "SF"], ["CC", "RB", "JI"])
        for seed in range(20):
            self.assertEqual(warmup_swap_partner(entries, 0, random.Random(seed),
                                                 had=[entries[0], entries[12]]), 12)


if __name__ == "__main__":
    unittest.main()
