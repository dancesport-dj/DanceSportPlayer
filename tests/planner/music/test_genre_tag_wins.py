#!/usr/bin/env python3
"""The ID3 genre tag beats the filename — for SOCIAL genres too.

Run:  py -m unittest tests.planner.music.test_genre_tag_wins -v

A filename is a guess: 'Cha Chicki Salsa 2' carries the letters 'cha' and reads
as a Cha-Cha, 'Je Ne Serai Jamais Ta Parisienne' carries 'ta' and reads as a
Tango. The genre tag is what the file itself says, so it wins — that already
held for competition dances, and it has to hold just as much when the tag names
a social genre (SL, DF, BC …). A Salsa tagged SL is not a Cha-Cha with an
opinion; it is not a competition dance at all, so neither the filename nor the
folder it sits in gets a vote.
"""

import unittest
from pathlib import Path
from unittest import mock

from mutagen.id3 import ID3, TXXX

from planner.music.library import MusicLibrary


class _NoCache:
    """A scan cache that never has the row — forces the slow ID3 path."""

    def __init__(self):
        self.data = None

    def get(self, path):
        return None

    def put(self, path, data, raw=None):
        self.data = dict(data)


def _entry(name: str, genre: str | None, folder: str = "others"):
    path = Path(rf"C:\music\tanzcds\{folder}\{name}.mp3")
    with mock.patch("planner.music.raw_tags.get_raw_genre_tag", return_value=genre), \
         mock.patch("planner.music.raw_tags.comment_frames", return_value=[]), \
         mock.patch("planner.music.raw_tags.get_title_artist_tags",
                    return_value=(None, None, None)), \
         mock.patch("planner.music.library_scan.read_duration", return_value=180):
        return MusicLibrary()._make_entry(path, _NoCache())


class SocialGenreTagTest(unittest.TestCase):

    def test_a_salsa_tagged_sl_is_no_cha_cha(self):
        """The reported case: 'Cha Chicki Salsa 2', genre tag SL."""
        e = _entry("Cha Chicki Salsa 2", "SL")
        self.assertIsNone(e.dance)
        self.assertEqual(e.other_genre, "Salsa")

    def test_the_folder_does_not_override_it_either(self):
        """A social track filed under lateincd is still what its tag says."""
        e = _entry("Cha Chicki Salsa 2", "SL", folder="lateincd")
        self.assertIsNone(e.dance)
        self.assertEqual(e.other_genre, "Salsa")

    def test_a_boogie_woogie_or_line_dance_folder_names_the_dance(self):
        """No tag, no coded name: a dedicated folder classifies the track, as
        a Forró folder does. The label lands in other_genre."""
        for folder in ("Boogie Woogie", "Line Dance"):
            with self.subTest(folder=folder):
                e = _entry("Some Title", None, folder=folder)
                self.assertIsNone(e.dance)
                self.assertEqual(e.other_genre, folder)

    def test_a_competition_tag_still_wins_over_the_filename(self):
        """Unchanged: the tag beat the filename for dances all along."""
        e = _entry("Je Ne Serai Jamais Ta Parisienne", "LW")
        self.assertEqual(e.dance, "LW")
        self.assertIsNone(e.other_genre)

    def test_a_compound_tag_still_finds_the_dance_behind_the_social_part(self):
        """'SL;CC' names a dance in one of its parts — that part decides."""
        e = _entry("Some Title", "SL;CC")
        self.assertEqual(e.dance, "CC")

    def test_an_unreadable_tag_leaves_the_filename_in_charge(self):
        e = _entry("Cha Chicki Salsa 2", None)
        self.assertEqual(e.dance, "CC")

    def test_a_tag_naming_nothing_leaves_the_filename_in_charge(self):
        e = _entry("Cha Chicki Salsa 2", "Pop")
        self.assertEqual(e.dance, "CC")


class SocialGenreLabelTest(unittest.TestCase):
    """BW and LD are social genres; the tag's plain text is kept as a fallback."""

    def test_bw_is_boogie_woogie(self):
        e = _entry("Some Title", "BW")
        self.assertIsNone(e.dance)
        self.assertEqual(e.other_genre, "Boogie Woogie")

    def test_ld_is_line_dance(self):
        e = _entry("Some Title", "LD")
        self.assertIsNone(e.dance)
        self.assertEqual(e.other_genre, "Line Dance")

    def test_a_tag_naming_nothing_still_keeps_its_text(self):
        e = _entry("Cha Chicki Salsa 2", "Pop")
        self.assertEqual(e.tag_genre, "Pop")

    def test_a_multi_value_tag_reads_without_nul_characters(self):
        e = _entry("Some Title", "Pop\0Rock")
        self.assertEqual(e.tag_genre, "Pop; Rock")

    def test_every_value_of_a_multi_value_tag_is_read_for_the_dance(self):
        """mutagen joins a multi-value TCON with NUL, not with ';'."""
        self.assertEqual(_entry("Some Title", "Cha Cha\0Salsa").dance, "CC")
        self.assertEqual(_entry("Some Title", "Pop\0Cha Cha").dance, "CC")

    def test_a_social_value_after_another_value_is_still_found(self):
        e = _entry("Some Title", "Pop\0SL")
        self.assertIsNone(e.dance)
        self.assertEqual(e.other_genre, "Salsa")

    def test_values_separated_by_a_slash_are_read(self):
        # Review 2026-12-22 MB10: spec 010 says so.
        self.assertEqual(_entry("Some Title", "Tango/Show").dance, "TG")
        self.assertEqual(_entry("Some Title", "Slow Waltz/Pop").dance, "LW")
        self.assertEqual(_entry("Some Title", "Pop;Ballroom SW/Show").dance, "LW")
        self.assertEqual(_entry("Some Title", "Pop/SL").other_genre, "Salsa")

    def test_a_label_with_a_slash_in_it_stays_whole(self):
        self.assertEqual(_entry("Some Title", "Fanfare/Tusch").other_genre, "Fanfare/Tusch")
        self.assertEqual(_entry("Some Title", "Pop;Fanfare/Tusch").other_genre, "Fanfare/Tusch")
        self.assertEqual(_entry("Some Title", "WW/Weihn.").dance, "WW")

    def test_the_common_dance_genres_are_known(self):
        # Review 2026-12-22 MB9.
        for genre, code in (("Slow Foxtrot", "SF"), ("Foxtrott", "SF"), ("Quick Step", "QS"),
                            ("Cha-Cha-Cha", "CC"), ("ChaChaCha", "CC")):
            with self.subTest(genre=genre):
                self.assertEqual(_entry("Some Title", genre).dance, code)

    def test_a_shortened_waltz_name_is_known(self):
        for genre, code in (("Langs.Walzer", "LW"), ("Langs. Walzer", "LW"), ("W-Walzer", "WW")):
            with self.subTest(genre=genre):
                # The name says something else: only the tag can give the dance.
                self.assertEqual(_entry("Samba T50", genre).dance, code)

    def test_a_social_dance_is_known_by_its_name(self):
        for genre, label in (("Disco Fox", "Discofox"), ("Discofox", "Discofox"),
                             ("Mambo/Salsa", "Salsa"), ("Salsa", "Salsa"),
                             ("Bachata", "Bachata"), ("Boogie Woogie", "Boogie Woogie"),
                             ("Line Dance", "Line Dance"), ("Tango Argentino", "Tango Argentino"),
                             ("Arg.Tango", "Tango Argentino")):
            with self.subTest(genre=genre):
                e = _entry("Samba T50", genre)
                self.assertIsNone(e.dance)
                self.assertEqual(e.other_genre, label)

    def test_a_number_before_the_dance_is_skipped(self):
        for genre in ("08-Rumba", "08 - Rumba", "8. Rumba", "01.- Rumba", "08-Rumba [RB]"):
            with self.subTest(genre=genre):
                self.assertEqual(_entry("Some Title", genre).dance, "RB")

    def test_values_separated_by_a_comma_are_read(self):
        self.assertEqual(_entry("Some Title", "Rumba, Pop").dance, "RB")
        self.assertEqual(_entry("Some Title", "Pop, 08-Rumba").dance, "RB")
        self.assertEqual(_entry("Some Title", "Pop, Disco Fox").other_genre, "Discofox")

    def test_a_number_without_a_dance_names_nothing(self):
        for genre in ("80s", "17", "08-", "1980 Pop"):
            with self.subTest(genre=genre):
                self.assertIsNone(_entry("Some Title", genre).dance)

    def test_no_tag_keeps_no_text(self):
        e = _entry("Some Title", None)
        self.assertIsNone(e.tag_genre)


def _um_entry(name: str, genre: str | None, dancestyle: str | None):
    """An entry whose tag carries UltraMixer's TXXX dance style."""
    tags = ID3()
    if dancestyle is not None:
        tags.add(TXXX(encoding=3, desc="ultramixer_dancestyle", text=[dancestyle]))
    with mock.patch("planner.music.library.read_tags_once", return_value=(tags, 180)):
        return _entry(name, genre)


class WaltzAloneTest(unittest.TestCase):
    """"Waltz" or "Walzer" without a kind is the Slow Waltz, once nothing
    clearer says which waltz it is (owner's decision, 2026-12-22)."""

    def test_the_word_alone_is_a_slow_waltz(self):
        for name, genre, folder in (
                ("The Last Waltz", None, "others"), ("Walzer_Mix", None, "others"),
                ("English Waltz 30", None, "others"), ("Moon River", "Waltz", "others"),
                ("Moon River", "Ballroom Walzer", "others"), ("Moon River", None, "Walzer gut")):
            with self.subTest(name=name, genre=genre, folder=folder):
                self.assertEqual(_entry(name, genre, folder).dance, "LW")

    def test_a_clearer_sign_wins(self):
        for name, genre, folder, code in (
                ("The Last Waltz", None, "Wiener Walzer", "WW"),
                ("The Last Waltz (WW 58)", "Waltz", "others", "WW"),
                ("The Last Waltz", "Viennese Waltz", "others", "WW"),
                ("Moon River", "Waltz", "Wiener Walzer", "WW"),
                ("Tango Waltz", None, "others", "TG")):
            with self.subTest(name=name, genre=genre, folder=folder):
                self.assertEqual(_entry(name, genre, folder).dance, code)

    def test_another_spelling_of_the_viennese_waltz_is_no_slow_waltz(self):
        for name in ("Vienna Waltz", "V. Waltz", "V-Waltz", "W. Walzer", "Waltz from Vienna",
                     "Walzer aus Wien"):
            with self.subTest(name=name):
                self.assertIsNone(_entry(name, None).dance)

    def test_a_word_that_only_contains_it_is_none(self):
        for name in ("Schneewalzer", "Walzertraum"):
            with self.subTest(name=name):
                self.assertIsNone(_entry(name, None).dance)

    def test_a_social_dance_stays_one(self):
        self.assertEqual(_entry("Last Waltz", None, "Salsa").other_genre, "Salsa")
        self.assertEqual(_entry("Last Waltz", "SL").other_genre, "Salsa")


class UltraMixerDanceTest(unittest.TestCase):
    """The sample 'SW29_Children_DJ Maksy': genre 'Ballroom SW', UltraMixer
    dance style 'SW' — and no dance at all came out of it."""

    def test_a_ballroom_genre_names_its_dance(self):
        e = _entry("Some Title", "Ballroom SW")
        self.assertEqual(e.dance, "LW")

    def test_a_latin_genre_names_its_dance(self):
        e = _entry("Some Title", "Latin Cha Cha")
        self.assertEqual(e.dance, "CC")

    def test_the_ultramixer_dance_style_names_the_dance(self):
        e = _um_entry("Some Title", None, "SW")
        self.assertEqual(e.dance, "LW")

    def test_the_genre_tag_wins_over_the_ultramixer_dance_style(self):
        e = _um_entry("Some Title", "TG", "SW")
        self.assertEqual(e.dance, "TG")

    def test_the_ultramixer_dance_style_wins_over_the_filename(self):
        e = _um_entry("Cha Chicki Salsa 2", None, "SW")
        self.assertEqual(e.dance, "LW")

    def test_an_unknown_dance_style_leaves_the_filename_in_charge(self):
        e = _um_entry("Cha Chicki Salsa 2", None, "Disco")
        self.assertEqual(e.dance, "CC")


class TagGenreCacheTest(unittest.TestCase):
    """The plain genre text has to survive the scan cache's row packing."""

    def test_it_round_trips_through_the_meta_columns(self):
        from planner.music import db as pdb
        row = pdb.meta_to_row({"title": "T", "tag_genre": "Pop"})
        self.assertEqual(pdb.row_to_meta(row)["tag_genre"], "Pop")


if __name__ == "__main__":
    unittest.main(verbosity=2)
