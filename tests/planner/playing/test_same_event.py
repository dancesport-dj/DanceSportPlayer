#!/usr/bin/env python3
"""Tests for which past evenings count as heard by the guests of a party list.

Run:  py -m unittest tests.planner.playing.test_same_event -v

The ♻ refresh only treats a title as known when it played at the same event:
the event folder ("31.10.2030 Autumn Ball Lakeside") decides where the log has
one, the list name ("🤸  Party", "PartyRiverside") where it was logged before
folders were.
"""

import unittest
from pathlib import PurePosixPath
from unittest import mock

from planner.playing import play_log
from planner.playing.play_log import same_event

LAKESIDE_2030 = r"D:\Events\31.10.2030 Autumn Ball Lakeside"
LAKESIDE_2029 = r"D:\Events\22.11.2029 Christmas Party Lakeside"
RIVERSIDE = r"D:\Events\07.11.2030 Dance Night Riverside"


class SameEventTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_same_place_on_another_date_counts(self):
        self.assertTrue(same_event({"🤸  Party"}, {LAKESIDE_2029}, "🤸  ExportParty", LAKESIDE_2030))

    def test_another_place_does_not_count_even_with_a_party_name(self):
        self.assertFalse(same_event({"🤸  Party"}, {RIVERSIDE}, "🤸  Party", LAKESIDE_2030))

    def test_without_folders_a_party_list_counts(self):
        self.assertTrue(same_event({"⭐  Wishlist", "🤸  PartyRiverside"}, set(), "🤸  Abend", ""))

    def test_without_folders_a_list_of_the_same_name_counts(self):
        self.assertTrue(same_event({"Weihnachten"}, set(), "🤸  Weihnachten", ""))

    # ===== Core behavior =====

    def test_windows_folders_keep_their_places_apart_on_posix(self):
        # On macOS and Linux Path took the whole line for the folder's name,
        # so "Events" from the parent made every evening the same place.
        with mock.patch.object(play_log, "Path", PurePosixPath, create=True):
            self.assertFalse(same_event({"🤸  Party"}, {RIVERSIDE}, "🤸  Party", LAKESIDE_2030))

    def test_a_similar_name_counts(self):
        self.assertTrue(same_event({"Halloween 2026"}, set(), "🤸  halloween", ""))

    def test_an_unrelated_list_does_not_count(self):
        self.assertFalse(same_event({"JUN_D_LAT", "Cartwall"}, set(), "🤸  Party", ""))

    def test_dates_alone_do_not_make_the_same_place(self):
        self.assertFalse(same_event({"x"}, {r"D:\Events\31.10.2030 Club"},
                                    "🤸  y", r"D:\Events\31.10.2030 Lakeside"))

    def test_a_list_without_a_folder_falls_back_to_the_name(self):
        self.assertTrue(same_event({"🤸  Party"}, {RIVERSIDE}, "🤸  Party", ""))

    # ===== Coverage and null checks =====

    def test_an_empty_evening_does_not_count(self):
        self.assertFalse(same_event(set(), set(), "🤸  Party", LAKESIDE_2030))

    def test_a_logo_only_label_matches_nothing_by_name(self):
        self.assertFalse(same_event({"Deck A"}, set(), "🤸", ""))


if __name__ == "__main__":
    unittest.main()
