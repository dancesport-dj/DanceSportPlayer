#!/usr/bin/env python3
"""🧒 Titles not for kids kept out of a Kinder or Junioren list: the flag the
lyrics analysis set, or the one the operator set by hand, which wins.

Run:  py -m unittest tests.planner.lyrics.test_kids -v
"""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_kids_"))

from planner.lyrics import kids, store, verdict
from planner.models import MusicEntry
from tests.db_support import use_scratch_db


def _entry(name: str) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\music\{name}.mp3"), title=name, dance="CC", bpm=30)


def _put(fp: str, kid):
    store.put(fp, store.Lyrics(text="la la", model="fw-small-int8-b1",
                               derived={"kid_unsuitable": kid}))


class KidsTest(unittest.TestCase):

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_kids_db_")) / "s.db")
        self.rude, self.fine, self.unknown = _entry("rude"), _entry("fine"), _entry("unknown")
        self.fps = {self.rude.path: "fpRude", self.fine.path: "fpFine",
                    self.unknown.path: "fpUnknown"}

    def _kept(self, entries):
        return kids.without_unsuitable(entries, self.fps.get)

    # ===== Acceptance criteria =====
    def test_a_title_the_analysis_flags_is_left_out(self):
        _put("fpRude", True)
        _put("fpFine", None)
        kept, dropped = self._kept([self.rude, self.fine, self.unknown])
        self.assertEqual(kept, [self.fine, self.unknown])
        self.assertEqual(dropped, 1)

    def test_a_maybe_is_left_out_too(self):
        """Marcel 2026-12-01: the generators skip maybes as well."""
        store.put("fpRude", store.Lyrics(text="sexy", derived={"kid_maybe": True}))
        kept, dropped = self._kept([self.rude, self.unknown])
        self.assertEqual((kept, dropped), ([self.unknown], 1))

    def test_the_operators_fine_for_kids_lets_a_flagged_title_back_in(self):
        _put("fpRude", True)
        store.set_kid_override("fpRude", False)
        kept, dropped = self._kept([self.rude, self.fine])
        self.assertEqual((kept, dropped), ([self.rude, self.fine], 0))

    def test_the_operators_not_for_kids_leaves_an_unanalysed_title_out(self):
        store.set_kid_override("fpUnknown", True)
        kept, _dropped = self._kept([self.unknown, self.fine])
        self.assertEqual(kept, [self.fine])

    def test_kinder_and_junioren_are_kids_lists(self):
        self.assertTrue(kids.for_kids("Kinder"))
        self.assertTrue(kids.for_kids("Junioren"))
        self.assertFalse(kids.for_kids("Jugend"))
        self.assertFalse(kids.for_kids("Hauptgruppe"))
        self.assertFalse(kids.for_kids(None))

    def test_jugend_is_a_youth_list_of_its_own(self):
        """Jugend gets the check under its own label, not the kids' one:
        some titles flagged not for kids suit 16-18 year olds."""
        for label in ("Jugend", "Jug B LAT", "Jugend D STD"):
            with self.subTest(label=label):
                self.assertTrue(kids.for_youth(label))
                self.assertFalse(kids.for_kids(label))
        for label in ("Junioren", "Kinder", "Hauptgruppe", "U21 STD", None):
            with self.subTest(label=label):
                self.assertFalse(kids.for_youth(label))

    def test_a_label_naming_kids_and_jugend_takes_the_kids_rule(self):
        self.assertTrue(kids.for_kids("Kinder Jugend"))
        self.assertFalse(kids.for_youth("Kinder Jugend"))

    def test_a_kids_round_that_holds_a_flagged_or_unchecked_title_is_found(self):
        _put("fpRude", True)
        _put("fpFine", None)
        flagged, unchecked = kids.kid_check(
            [self.rude.path, self.fine.path, self.unknown.path], self.fps.get)
        self.assertEqual((flagged, unchecked), ([self.rude.path], [self.unknown.path]))

    def test_a_past_competition_label_names_its_kids_class(self):
        for label in ("Kin D LAT", "Jun I C STD", "Junioren II B Latein"):
            with self.subTest(label=label):
                self.assertTrue(kids.for_kids(label))
        self.assertFalse(kids.for_kids("U21 STD"))

    def test_the_maybes_among_the_titles_are_told_apart(self):
        """Marcel 2026-12-07: "maybe and not suited should be seperat"."""
        _put("fpRude", True)
        store.put("fpFine", store.Lyrics(text="la la", model="fw-small-int8-b1",
                                         derived={"kid_unsuitable": False, "kid_maybe": True}))
        self.assertEqual(kids.kid_maybe([self.rude.path, self.fine.path], self.fps.get),
                         [self.fine.path])

    def test_each_title_has_its_kind_for_the_ready_checks_table(self):
        _put("fpRude", True)
        store.put("fpFine", store.Lyrics(text="la la", model="fw-small-int8-b1",
                                         derived={"kid_unsuitable": False, "kid_maybe": True}))
        _put("fpUnknown", None)
        paths = [self.rude.path, self.fine.path, self.unknown.path, Path("C:/m/new.mp3")]
        fps = {**self.fps, Path("C:/m/new.mp3"): None}
        self.assertEqual(list(kids.kid_kinds(paths, fps.get).values()),
                         [kids.NOT_FOR_KIDS, kids.MAYBE_NOT, kids.FINE, kids.NO_TRANSCRIPT])

    # ===== Core behavior =====
    def test_the_flags_agree_with_the_one_title_answer(self):
        _put("fpRude", True)
        _put("fpFine", None)
        store.set_kid_override("fpFine", True)
        store.set_kid_override("fpUnknown", False)
        flagged = verdict.with_verdict(verdict.UNSUITABLE)
        for fp in ("fpRude", "fpFine", "fpUnknown", "fpNone"):
            with self.subTest(fp=fp):
                self.assertEqual(fp in flagged, verdict.verdict_of(fp) == verdict.UNSUITABLE)

    def test_a_title_the_operator_cleared_counts_as_checked(self):
        store.set_kid_override("fpUnknown", False)
        self.assertEqual(kids.kid_check([self.unknown.path], self.fps.get), ([], []))

    def test_a_track_left_out_of_the_lyrics_runs_counts_as_unchecked(self):
        store.put("fpFine", store.Lyrics(text="", status=store.STATUS_FAILED))
        store.exclude(["fpFine"])
        self.assertEqual(kids.kid_check([self.fine.path], self.fps.get),
                         ([], [self.fine.path]))

    def test_a_failed_transcript_counts_as_unchecked(self):
        store.put("fpFine", store.Lyrics(text="", status=store.STATUS_FAILED))
        self.assertEqual(kids.kid_check([self.fine.path], self.fps.get),
                         ([], [self.fine.path]))

    # ===== Coverage and null checks =====
    def test_a_title_without_a_fingerprint_stays(self):
        _put("fpRude", True)
        kept, dropped = kids.without_unsuitable([self.rude], lambda _p: None)
        self.assertEqual((kept, dropped), ([self.rude], 0))


class KidMarksTest(unittest.TestCase):
    """🧒 The Kids column's mark per fingerprint. Marcel 2026-12-01: "i still
    miss in the library a column where the flag if kids safe is visible"."""

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_kid_marks_db_")) / "s.db")

    # ===== Acceptance criteria =====
    def test_the_analysis_marks_a_title_not_for_kids_or_fine(self):
        _put("fpRude", True)
        _put("fpFine", None)
        self.assertEqual(kids.kid_marks(), {"fpRude": "🚫", "fpFine": "✅"})

    def test_a_maybe_has_a_mark_of_its_own(self):
        store.put("fpMaybe", store.Lyrics(text="sexy", derived={"kid_maybe": True}))
        self.assertEqual(kids.kid_marks(), {"fpMaybe": "🟡"})

    def test_a_flag_set_by_hand_wins_and_shows_the_hand(self):
        _put("fpRude", True)
        store.set_kid_override("fpRude", False)
        store.set_kid_override("fpUnknown", True)
        self.assertEqual(kids.kid_marks(), {"fpRude": "✅ ✋", "fpUnknown": "🚫 ✋"})

    def test_the_column_reads_the_marks_again_and_names_what_changed(self):
        column = kids.KidColumn()
        column.install({Path("a.mp3"): "fpRude", Path("b.mp3"): "fpFine"}.get)
        self.assertEqual(column.mark(Path("a.mp3")), "")
        _put("fpRude", True)
        store.set_kid_override("fpFine", False)
        self.assertEqual(column.reload(), {"fpRude", "fpFine"})
        self.assertEqual(column.mark(Path("a.mp3")), "🚫")
        self.assertEqual(column.mark(Path("b.mp3")), "✅ ✋")
        self.assertEqual(column.reload(), set())

    # ===== Core behavior =====
    def test_a_title_nobody_checked_has_no_mark(self):
        """Not ✅: the generators let it in, but nobody has heard it."""
        store.put("fpFailed", store.Lyrics(text="", status=store.STATUS_FAILED))
        self.assertEqual(kids.kid_marks(), {})


if __name__ == "__main__":
    unittest.main()
