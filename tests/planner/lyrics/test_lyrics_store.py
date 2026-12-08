#!/usr/bin/env python3
"""📝 The lyrics store: transcripts kept per fingerprint in audio_features.db,
compressed, searchable by word, with the derived data and the model that
made it, and a manual kid flag that outlives every re-analysis.

Run:  py -m unittest tests.planner.lyrics.test_lyrics_store -v
"""
import os
import tempfile
import unittest
import zlib
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_lyrics_store_"))

import planner.music.db as pdb
from planner.lyrics import store, verdict
from planner.music import audio_cache
from tests.db_support import use_scratch_db

ROBARTE = "Quiero robarte un beso\nque me lleve a tu corazón"
NACHT = "Stille Nacht, heilige Nacht\nAlles schläft, einsam wacht"


class LyricsStoreTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_lyrics_store_db_"))
        use_scratch_db(self, self.dir / "scratch.db")

    def _put(self, fp, text, **derived):
        store.put(fp, store.Lyrics(text=text, derived=derived, model="fw-small-int8-b1",
                                   status=store.STATUS_OK))

    # ===== Acceptance criteria =====
    def test_a_transcript_comes_back_with_its_derived_data_and_model(self):
        self._put("fp1", ROBARTE, lang="es", kid_unsuitable=None)
        got = store.get("fp1")
        self.assertEqual(got.text, ROBARTE)
        self.assertEqual(got.derived["lang"], "es")
        self.assertEqual(got.model, "fw-small-int8-b1")
        self.assertEqual(got.status, store.STATUS_OK)

    def test_the_text_is_stored_compressed(self):
        self._put("fp1", ROBARTE * 20)
        blob = pdb.db().execute("SELECT text FROM lyrics WHERE fp = 'fp1'").fetchone()[0]
        self.assertLess(len(blob), len((ROBARTE * 20).encode()))
        self.assertEqual(zlib.decompress(blob).decode(), ROBARTE * 20)

    def test_a_word_search_finds_the_tracks_that_sing_it(self):
        self._put("fp1", ROBARTE)
        self._put("fp2", NACHT)
        self.assertEqual(store.search("beso"), {"fp1"})
        self.assertEqual(store.search("robarte un beso"), {"fp1"})
        self.assertEqual(store.search("heilige nacht"), {"fp2"})

    def test_the_search_ignores_case_and_accents(self):
        self._put("fp1", ROBARTE)
        self.assertEqual(store.search("CORAZON"), {"fp1"})

    def test_cyrillic_is_searchable(self):
        self._put("fp1", "Я тебя не прошу никогда")
        self.assertEqual(store.search("тебя"), {"fp1"})

    def test_the_manual_kid_flag_survives_a_new_analysis(self):
        self._put("fp1", ROBARTE, kid_unsuitable=None)
        store.set_kid_override("fp1", True)
        self._put("fp1", ROBARTE + "\nmás", kid_unsuitable=None)
        self.assertIs(store.kid_override("fp1"), True)
        self.assertEqual(verdict.verdict_of("fp1"), verdict.UNSUITABLE)

    def test_the_manual_flag_wins_over_the_analysis_both_ways(self):
        self._put("fp1", ROBARTE, kid_unsuitable=True)
        store.set_kid_override("fp1", False)
        self.assertEqual(verdict.verdict_of("fp1"), verdict.FINE)
        store.set_kid_override("fp1", None)
        self.assertEqual(verdict.verdict_of("fp1"), verdict.UNSUITABLE)

    # ===== Core behavior =====
    def test_a_new_analysis_replaces_the_old_text_in_the_search(self):
        self._put("fp1", ROBARTE)
        self._put("fp1", NACHT)
        self.assertEqual(store.search("beso"), set())
        self.assertEqual(store.search("nacht"), {"fp1"})
        self.assertEqual(pdb.db().execute("SELECT COUNT(*) FROM lyrics").fetchone()[0], 1)

    def test_search_text_with_quotes_and_operators_is_read_as_words(self):
        """The query comes from the model: FTS syntax in it must not raise."""
        self._put("fp1", 'he said "come on" and NEAR the end')
        self.assertEqual(store.search('"come on'), {"fp1"})
        self.assertEqual(store.search("NEAR the end"), {"fp1"})
        self.assertEqual(store.search("end*)"), {"fp1"})
        self.assertEqual(store.search("   "), set())

    def test_the_model_of_each_analysed_track_is_listed(self):
        self._put("fp1", ROBARTE)
        store.put("fp2", store.Lyrics(text="", derived={}, model="fw-small-int8-b1",
                                      status=store.STATUS_LOOP))
        self.assertEqual(store.analysed(), {"fp1": ("fw-small-int8-b1", store.STATUS_OK),
                                             "fp2": ("fw-small-int8-b1", store.STATUS_LOOP)})

    def test_a_retagged_file_keeps_its_lyrics_and_its_search(self):
        """A tag editor rewrites the file and with it the fingerprint; the
        audio fingerprint finds the rows under the old key (_reattach_retagged)."""
        song = self.dir / "song.mp3"
        song.write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x10" + bytes(16) + bytes(range(256)) * 80)
        cache = audio_cache.AudioCache()
        old = cache.fingerprint(song)
        self._put(old, ROBARTE, lang="es")
        store.set_kid_override(old, True)
        song.write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x20" + bytes(32) + bytes(range(256)) * 80)
        st = song.stat()
        os.utime(song, (st.st_atime, st.st_mtime + 60))   # what mp3tag leaves: a new mtime
        new = audio_cache.AudioCache().fingerprint(song)
        self.assertNotEqual(old, new)
        self.assertEqual(store.get(new).text, ROBARTE)
        self.assertIs(store.kid_override(new), True)
        self.assertIn(new, store.search("beso"))

    def test_the_english_translation_is_kept(self):
        """Marcel 2026-12-01: "we shouls save a translation in our db so we can
        use it cached and switch between"."""
        self._put("fp1", ROBARTE, lang="es")
        store.put_translation("fp1", ROBARTE, "I want to steal a kiss")
        self.assertEqual(store.translation("fp1", ROBARTE), "I want to steal a kiss")

    def test_a_new_transcript_does_not_get_the_old_translation(self):
        """A better model hears other words: their translation is not this one."""
        self._put("fp1", ROBARTE, lang="es")
        store.put_translation("fp1", ROBARTE, "I want to steal a kiss")
        self._put("fp1", ROBARTE + "\nno más", lang="es")
        self.assertIsNone(store.translation("fp1", ROBARTE + "\nno más"))

    def test_a_retagged_file_keeps_its_translation(self):
        self.assertIn("lyrics_translation", pdb.FP_TABLES)

    # ===== Coverage and null checks =====
    def test_an_unknown_track_has_nothing(self):
        self.assertIsNone(store.get("nope"))
        self.assertIsNone(store.kid_override("nope"))
        self.assertIsNone(verdict.verdict_of("nope"))


if __name__ == "__main__":
    unittest.main()
