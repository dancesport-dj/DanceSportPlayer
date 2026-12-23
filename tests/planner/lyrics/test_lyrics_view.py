#!/usr/bin/env python3
"""📝 A transcript as the library shows it: the words that set the kid flag
marked, so the operator sees why before setting the flag by hand.

Run:  py -m unittest tests.planner.lyrics.test_lyrics_view -v
"""
import unittest

from planner.lyrics.view import MAYBE_STYLE, SEARCH_STYLE, SWEAR_STYLE, marked_html


class MarkedHtmlTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_swear_word_is_marked_in_its_sung_spelling(self):
        html = marked_html("Oh Scheiße, you Fucking fool", {"lang": "de"})
        self.assertIn(f'<span style="{SWEAR_STYLE}">Scheiße</span>', html)
        self.assertIn(f'<span style="{SWEAR_STYLE}">Fucking</span>', html)
        self.assertNotIn('">fool<', html)

    def test_a_masked_swear_word_is_marked(self):
        html = marked_html("what the f**k", {"lang": "en"})
        self.assertIn(f'<span style="{SWEAR_STYLE}">f**k</span>', html)

    def test_a_maybe_word_is_marked_apart(self):
        html = marked_html("so sexy tonight", {"lang": "en"})
        self.assertIn(f'<span style="{MAYBE_STYLE}">sexy</span>', html)

    def test_the_library_search_is_marked(self):
        """Marcel 2026-12-01: the term the 📝 lyrics search found, in yellow."""
        html = marked_html("We dance all night", {"lang": "en"}, search="DANCE all")
        self.assertIn(f'<span style="{SEARCH_STYLE}">dance all</span>', html)

    # ===== Core behavior =====
    def test_the_search_matches_as_the_library_search_does(self):
        """Its words in that order, case and accents aside (store.search, FTS5
        unicode61 remove_diacritics)."""
        html = marked_html("Un café, cafe noir", {"lang": "fr"}, search="Cafe!")
        self.assertEqual(html.count(f'<span style="{SEARCH_STYLE}">'), 2)
        self.assertNotIn("<span", marked_html("dance with me all night", {"lang": "en"},
                                              search="dance all"))

    def test_a_word_not_typed_to_its_end_is_marked_as_far_as_typed(self):
        """Marcel 2026-12-24: "midni" marked the whole "midnight"."""
        html = marked_html("Heavy midnight train", {"lang": "en"}, search="heavy midni")
        self.assertIn(f'<span style="{SEARCH_STYLE}">Heavy midni</span>ght', html)
        html = marked_html("ein süßer Traum", {"lang": "de"}, search="suss")
        self.assertIn(f'<span style="{SEARCH_STYLE}">süß</span>er', html)
        self.assertNotIn("<span", marked_html("Heavy midnight train", {"lang": "en"},
                                              search="hea midnight"))

    def test_a_word_is_marked_with_and_without_its_apostrophe(self):
        for search in ("dont stop", "don't stop"):
            html = marked_html("No, don’t stop now", {"lang": "en"}, search=search)
            self.assertIn(f'<span style="{SEARCH_STYLE}">don’t stop</span>', html)

    def test_the_search_mark_wins_over_a_word_list_mark(self):
        html = marked_html("so sexy tonight", {"lang": "en"}, search="sexy")
        self.assertIn(f'<span style="{SEARCH_STYLE}">sexy</span>', html)
        self.assertNotIn(MAYBE_STYLE, html)

    def test_every_mark_sets_its_own_text_colour(self):
        """Readable on a dark theme too, whose text is light."""
        for style in (SEARCH_STYLE, SWEAR_STYLE, MAYBE_STYLE):
            self.assertIn("; color:", style)

    def test_an_unsure_language_is_checked_with_the_english_lists_only(self):
        html = marked_html("Oh Scheiße", {"lang": "de", "lang_uncertain": True})
        self.assertNotIn("<span", html)

    def test_the_text_is_escaped_and_keeps_its_lines(self):
        html = marked_html("<b>one</b>\ntwo & three", {"lang": "en"})
        self.assertEqual(html, "&lt;b&gt;one&lt;/b&gt;<br>two &amp; three")

    # ===== Coverage and null checks =====
    def test_an_empty_transcript_is_empty(self):
        self.assertEqual(marked_html("", {}), "")

    def test_a_search_without_words_marks_nothing(self):
        self.assertNotIn("<span", marked_html("la la", {"lang": "en"}, search=" ?! "))


if __name__ == "__main__":
    unittest.main()
