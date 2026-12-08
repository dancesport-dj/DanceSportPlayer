#!/usr/bin/env python3
"""🧒 The kid verdict: the operator's flag, the word lists and Jev's answer
decide together whether a title is for kids.

Run:  py -m unittest tests.planner.lyrics.test_verdict -v

Marcel 2026-12-01: "if our short list says yes it is profan but not jev than
it is probably an error" — such a title is a maybe, not a no; and Jev alone
saying no makes a maybe too.
"""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_verdict_"))

from planner.lyrics import ai_check, store, verdict
from planner.lyrics.verdict import FINE, MAYBE, UNSUITABLE, kid_verdict
from tests.db_support import use_scratch_db

WORD_HIT = {"kid_unsuitable": True, "profanity": 1, "masked": 0}
NAME_HIT = {"kid_unsuitable": True, "profanity": 0, "masked": 0}
CLEAN = {"kid_unsuitable": None, "profanity": 0, "masked": 0}
JEV_CLEARS = {"profanity": 0.1, "sexual": 0.05, "drugs": None, "violence": 0.0}
JEV_FLAGS = {"profanity": 0.2, "sexual": 0.9, "drugs": 0.0, "violence": 0.0}


class KidVerdictTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_word_hit_jev_clears_is_a_maybe(self):
        self.assertEqual(kid_verdict(WORD_HIT, "ok", None, JEV_CLEARS), MAYBE)

    def test_jev_alone_saying_no_is_a_maybe(self):
        self.assertEqual(kid_verdict(CLEAN, "ok", None, JEV_FLAGS), MAYBE)

    def test_the_operators_flag_beats_jev_both_ways(self):
        self.assertEqual(kid_verdict(CLEAN, "ok", True, JEV_CLEARS), UNSUITABLE)
        self.assertEqual(kid_verdict(WORD_HIT, "ok", False, JEV_FLAGS), FINE)

    # ===== Core behavior =====
    def test_a_word_hit_jev_also_flags_stays_unsuitable(self):
        self.assertEqual(kid_verdict(WORD_HIT, "ok", None, JEV_FLAGS), UNSUITABLE)

    def test_a_word_hit_jev_never_read_stays_unsuitable(self):
        self.assertEqual(kid_verdict(WORD_HIT, "ok", None, None), UNSUITABLE)

    def test_an_explicit_file_name_is_not_cleared_by_jev(self):
        """"(Explicit)" in the name is the label's word, not a misheard one."""
        self.assertEqual(kid_verdict(NAME_HIT, "ok", None, JEV_CLEARS), UNSUITABLE)

    def test_a_maybe_word_in_the_title_is_a_maybe_whatever_the_transcriber_did(self):
        """The title is known even when the transcript is a loop or was
        skipped by its name."""
        titled = {**CLEAN, "instrumental": True, "kid_maybe": True, "title_maybe": 1}
        for status in (store.STATUS_OK, store.STATUS_LOOP, store.STATUS_SKIPPED):
            with self.subTest(status=status):
                self.assertEqual(kid_verdict(titled, status, None, None), MAYBE)

    def test_a_swear_word_in_the_title_is_not_cleared_by_jev(self):
        """Even with a misheard lyric word Jev clears beside it."""
        both = {**WORD_HIT, "title_swear": 1}
        self.assertEqual(kid_verdict(both, "ok", None, JEV_CLEARS), UNSUITABLE)

    def test_a_title_maybe_says_so_as_its_reason(self):
        titled = {**CLEAN, "maybe": 0, "kid_maybe": True, "title_maybe": 1}
        self.assertEqual(verdict.maybe_reason(titled), verdict.MAYBE_TITLE)
        sung = {**titled, "maybe": 1}
        self.assertEqual(verdict.maybe_reason(sung), verdict.MAYBE_WORDS)

    def test_jev_refusing_every_question_says_nothing(self):
        refused = dict.fromkeys(JEV_CLEARS)
        self.assertEqual(kid_verdict(WORD_HIT, "ok", None, refused), UNSUITABLE)
        self.assertEqual(kid_verdict(CLEAN, "ok", None, refused), FINE)

    def test_a_clean_song_jev_clears_is_fine(self):
        self.assertEqual(kid_verdict(CLEAN, "ok", None, JEV_CLEARS), FINE)

    # ===== Coverage and null checks =====
    def test_nothing_known_is_no_verdict(self):
        self.assertIsNone(kid_verdict(None, None, None, None))
        self.assertIsNone(kid_verdict(CLEAN, store.STATUS_FAILED, None, None))


class StoredVerdictTest(unittest.TestCase):

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_verdict_db_")) / "s.db")

    # ===== Core behavior =====
    def test_only_the_pinned_jev_model_counts(self):
        store.put("fp1", store.Lyrics(text="la", derived=WORD_HIT))
        store.put_ai("fp1", "typesafe/jev-0.9", JEV_CLEARS)
        self.assertEqual(verdict.verdict_of("fp1"), UNSUITABLE)
        store.put_ai("fp1", ai_check.MODEL, JEV_CLEARS)
        self.assertEqual(verdict.verdict_of("fp1"), MAYBE)

    def test_the_whole_library_read_agrees_with_one_title(self):
        store.put("fp1", store.Lyrics(text="la", derived=WORD_HIT))
        store.put("fp2", store.Lyrics(text="la", derived=CLEAN))
        store.put_ai("fp1", ai_check.MODEL, JEV_CLEARS)
        store.put_ai("fp2", ai_check.MODEL, JEV_FLAGS)
        self.assertEqual(verdict.verdicts(), {"fp1": MAYBE, "fp2": MAYBE})
        self.assertEqual([verdict.verdict_of(fp) for fp in ("fp1", "fp2")], [MAYBE, MAYBE])


if __name__ == "__main__":
    unittest.main()
