#!/usr/bin/env python3
"""📝 The library search finds what a title sings, once the 📝 toggle in the header is on.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.test_library_lyrics_search -v

Marcel 2026-11-30: "add the possibility to search for lyrics also in the
library search. but it must be checked so lyrics search is included. mabe
above in the line with the folder selection to not use to much space?"
"""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_lib_lyrics_"))

from PySide6.QtWidgets import QApplication

from gui.library_browser import LibraryBrowser
from planner.lyrics import store, transcriber
from planner.models import MusicEntry
from tests.db_support import use_scratch_db
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])

BESO = Path(r"C:\music\lateincd\Besame (RB 25).mp3")
OTHER = Path(r"C:\music\lateincd\Corazon (CC 30).mp3")
UNSURE = Path(r"C:\music\lateincd\Unsure (SA 50).mp3")
CLEAN = Path(r"C:\music\lateincd\Limpio (CC 31).mp3")
MAYBE = Path(r"C:\music\lateincd\Quizas (RB 24).mp3")


class LyricsSearchTest(unittest.TestCase):

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_lib_lyrics_db_")) / "s.db")
        store.put("fpBeso", store.Lyrics(text="quiero robarte un beso esta noche",
                                         model=transcriber.MODEL_TAG))
        self.browser = LibraryBrowser()
        self.addCleanup(reap_widget, self.browser)
        self.browser.fp_of = {BESO: "fpBeso", OTHER: "fpOther"}.get
        self.browser.set_entries([MusicEntry(path=BESO, title="Besame", dance="RB", bpm=25),
                                  MusicEntry(path=OTHER, title="Corazon", dance="CC", bpm=30)])

    def shown(self, text: str) -> list[str]:
        self.browser.filter_edit.setText(text)
        self.browser.refilter()
        return [e.title for e in self.browser.shown]

    # ===== Acceptance criteria =====
    def test_ticked_the_search_finds_a_line_of_the_lyrics(self):
        self.browser.lyrics_btn.setChecked(True)
        self.assertEqual(self.shown("robarte un beso"), ["Besame"])

    def test_ticked_the_search_finds_the_lyrics_while_a_word_is_typed(self):
        self.browser.lyrics_btn.setChecked(True)
        self.assertEqual(self.shown("robarte un be"), ["Besame"])
        self.assertEqual(self.shown("noc"), ["Besame"])

    def test_unticked_the_lyrics_are_not_searched(self):
        self.assertFalse(self.browser.lyrics_btn.isChecked())
        self.assertEqual(self.shown("robarte un beso"), [])

    def test_the_toggle_sits_in_the_header_beside_the_folders(self):
        self.assertIs(self.browser.lyrics_btn.parent(), self.browser.folder_btn.parent())

    def test_the_toggle_does_not_widen_the_header(self):
        """A wider header kept the window wider than a small screen, and Qt
        then drops fullscreen. The "Library" word gives way instead."""
        hdr, title = self.browser.hdr, self.browser.title_lbl
        with_toggle = hdr.minimumSizeHint().width()
        # The header as it was before 📝: no toggle, the whole title kept.
        self.browser.lyrics_btn.hide()
        title.setMinimumWidth(title.sizeHint().width())
        hdr.layout().invalidate()
        self.assertLessEqual(with_toggle, hdr.minimumSizeHint().width())

    def test_a_title_is_found_with_and_without_its_apostrophe(self):
        """The file says "Dont Stop", its tag may say "Don't Stop"."""
        self.browser.set_entries([
            MusicEntry(path=BESO, title="Dont Stop Believing", dance="JI", bpm=42),
            MusicEntry(path=OTHER, title="Don’t Stop Me Now", dance="JI", bpm=42)])
        for typed in ("dont stop", "don't stop", "Don’t stop"):
            self.assertEqual(self.shown(typed), ["Dont Stop Believing", "Don’t Stop Me Now"])

    # ===== Core behavior =====
    def test_ticked_a_title_still_matches_by_its_name(self):
        self.browser.lyrics_btn.setChecked(True)
        self.assertEqual(self.shown("corazon"), ["Corazon"])

    def test_switching_it_on_filters_again_at_once(self):
        self.assertEqual(self.shown("robarte"), [])
        self.browser.lyrics_btn.setChecked(True)
        self.assertEqual([e.title for e in self.browser.shown], ["Besame"])

    # ===== Coverage and null checks =====
    def test_without_fingerprints_it_finds_nothing_more(self):
        self.browser.fp_of = None
        self.browser.lyrics_btn.setChecked(True)
        self.assertEqual(self.shown("robarte"), [])


class LanguageFilterTest(unittest.TestCase):
    """🗣 The language the lyrics are sung in, behind ⋯ Filters."""

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_lib_lang_db_")) / "s.db")
        store.put("fpBeso", store.Lyrics(text="beso", derived={"lang": "es"}))
        store.put("fpOther", store.Lyrics(text="amore", derived={"lang": "it"}))
        store.put("fpUnsure", store.Lyrics(text="hm", derived={"lang": "es", "lang_uncertain": True}))
        self.browser = LibraryBrowser()
        self.addCleanup(reap_widget, self.browser)
        self.browser.fp_of = {BESO: "fpBeso", OTHER: "fpOther", UNSURE: "fpUnsure"}.get
        self.browser.set_entries([MusicEntry(path=BESO, title="Besame", dance="RB", bpm=25),
                                  MusicEntry(path=OTHER, title="Corazon", dance="CC", bpm=30),
                                  MusicEntry(path=UNSURE, title="Unsure", dance="SA", bpm=50)])

    def shown(self, lang: str) -> list[str]:
        combo = self.browser.lang_combo
        combo.setCurrentIndex(combo.findData(lang))
        return [e.title for e in self.browser.shown]

    # ===== Acceptance criteria =====
    def test_a_language_shows_the_titles_sung_in_it(self):
        self.assertEqual(self.shown("es"), ["Besame"])

    def test_other_shows_the_languages_without_their_own_entry(self):
        self.assertEqual(self.shown("other"), ["Corazon"])

    # ===== Core behavior =====
    def test_any_language_shows_every_title(self):
        self.shown("es")
        self.assertEqual(len(self.shown("")), 3)

    def test_it_counts_on_the_more_filters_button(self):
        self.shown("es")
        self.assertIn("(1)", self.browser.more_btn.text())


class KidFilterTest(unittest.TestCase):
    """🧒 Only the titles fine for kids, behind ⋯ Filters. Marcel 2026-12-01:
    "kid flag should be a filter be able to use in library, so i can filter
    only for kid suited songs". Marcel 2026-12-01: "fine for kids should only
    show where fine is real measured, all shows all, and not fine where not
    fine measured"."""

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_lib_kid_db_")) / "s.db")
        store.put("fpBeso", store.Lyrics(text="beso", derived={"kid_unsuitable": True}))
        store.put("fpOther", store.Lyrics(text="amore", derived={"kid_unsuitable": True}))
        store.set_kid_override("fpOther", False)
        store.put("fpClean", store.Lyrics(text="hola", derived={}))
        store.put("fpMaybe", store.Lyrics(text="sexy", derived={"kid_maybe": True}))
        self.browser = LibraryBrowser()
        self.addCleanup(reap_widget, self.browser)
        self.browser.fp_of = {BESO: "fpBeso", OTHER: "fpOther", UNSURE: "fpUnsure",
                              CLEAN: "fpClean", MAYBE: "fpMaybe"}.get
        self.browser.set_entries([MusicEntry(path=BESO, title="Besame", dance="RB", bpm=25),
                                  MusicEntry(path=OTHER, title="Corazon", dance="CC", bpm=30),
                                  MusicEntry(path=UNSURE, title="Unsure", dance="SA", bpm=50),
                                  MusicEntry(path=CLEAN, title="Limpio", dance="CC", bpm=31),
                                  MusicEntry(path=MAYBE, title="Quizas", dance="RB", bpm=24)])

    def shown(self, *kids: str) -> list[str]:
        """The titles left with these verdicts ticked; none ticked is all."""
        self.browser.kid_combo.set_ticked([k for k in kids if k])
        return [e.title for e in self.browser.shown]

    # ===== Acceptance criteria =====
    def test_fine_for_kids_shows_only_titles_known_to_be_fine(self):
        """Cleared by the operator, or analysed without a hit. A title nobody
        analysed is not known to be fine, so it is left out."""
        self.assertEqual(self.shown("fine"), ["Corazon", "Limpio"])

    def test_not_for_kids_shows_only_the_flagged_titles(self):
        self.assertEqual(self.shown("unsuitable"), ["Besame"])

    def test_maybe_has_its_own_entry_and_is_not_fine(self):
        """Marcel 2026-12-01: maybes get an entry of their own, out of fine."""
        self.assertEqual(self.shown("maybe"), ["Quizas"])
        self.assertNotIn("Quizas", self.shown("fine"))

    def test_fine_and_maybe_ticked_together_show_both(self):
        """Marcel 2026-12-01: "i need to select kids: all with checkbox like
        the dance classes so i can select maybe and fine"."""
        self.assertEqual(self.shown("fine", "maybe"), ["Corazon", "Limpio", "Quizas"])

    def test_the_box_names_what_is_ticked(self):
        self.shown("fine", "maybe")
        self.assertEqual(self.browser.kid_combo.summary(), "🧒 ✅ + 🟡")

    def test_every_verdict_ticked_still_leaves_out_what_nobody_analysed(self):
        """All three ticked is "analysed", not "Kids: all": a title nobody
        analysed has no verdict to tick."""
        self.assertNotIn("Unsure", self.shown("fine", "maybe", "unsuitable"))
        self.assertEqual(len(self.shown("fine", "maybe", "unsuitable")), 4)

    # ===== Core behavior =====
    def test_all_shows_every_title(self):
        self.shown("fine")
        self.assertEqual(len(self.shown("")), 5)

    def test_it_counts_on_the_more_filters_button(self):
        self.shown("fine")
        self.assertIn("(1)", self.browser.more_btn.text())

    def test_a_transcript_that_did_not_hear_the_whole_song_is_not_fine(self):
        """Failed, skipped by its name, or stopped by the loop guard: nothing
        or only a part was heard, so nothing is known."""
        for status in (store.STATUS_FAILED, store.STATUS_SKIPPED, store.STATUS_LOOP):
            store.put("fpClean", store.Lyrics(text="hola", derived={}, status=status))
            self.assertEqual(self.shown("fine"), ["Corazon"], status)

    def test_a_jump_from_outside_resets_it(self):
        self.shown("unsuitable")
        self.browser.focus_filter(dance="RB")
        self.assertEqual(self.browser.kid_combo.ticked(), [])


if __name__ == "__main__":
    unittest.main()
