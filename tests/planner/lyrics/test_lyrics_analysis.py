#!/usr/bin/env python3
"""📝 One track through the transcriber: the skip by name, the language hint,
the loop guard on the segments as they come, and what is kept of a loop.

Run:  py -m unittest tests.planner.lyrics.test_lyrics_analysis -v

The transcriber is a fake: the real one needs faster-whisper and a 464 MB
model (test_lyrics_real_model runs it when both are there).
"""
import tempfile
import unittest
from pathlib import Path

from planner.lyrics import analysis, rederive, store, verdict
from planner.lyrics.store import STATUS_FAILED, STATUS_LOOP, STATUS_OK, STATUS_SKIPPED
from planner.music.db import db
from tests.db_support import use_scratch_db

SONG = ["We dance all night under the stars", "hold my hand and sing along",
        "the city lights are calling us", "we never stop until the sun"]


class FakeTranscriber:
    """Hands out the segments' texts and records what it was asked."""

    model_tag = "fake-model"

    def __init__(self, segments, lang="en", prob=0.93, fail=None):
        self.segments, self.lang, self.prob, self.fail = segments, lang, prob, fail
        self.calls, self.read = [], 0

    def transcribe(self, path, language):
        self.calls.append((Path(path).name, language))
        if self.fail:
            raise self.fail

        def segments():
            for seg in self.segments:
                self.read += 1
                yield seg
        return segments(), (language or self.lang), (None if language else self.prob)


def _segs(lines):
    return list(lines)


class AnalyseTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_lyrics_analysis_"))

    def _track(self, rel):
        path = self.dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"not really an mp3")
        return path

    # ===== Acceptance criteria =====
    def test_a_song_comes_back_with_its_text_and_flags(self):
        fake = FakeTranscriber(_segs(SONG + ["you are a bitch"]))
        got = analysis.analyse(self._track("song.mp3"), fake)
        self.assertEqual(got.status, STATUS_OK)
        self.assertEqual(got.model, "fake-model")
        self.assertIn("city lights", got.text)
        self.assertIs(got.derived["kid_unsuitable"], True)
        self.assertEqual(got.derived["lang"], "en")

    def test_an_instrumental_by_name_is_not_transcribed(self):
        fake = FakeTranscriber(_segs(SONG))
        got = analysis.analyse(self._track("Tango (Instrumental).mp3"), fake)
        self.assertEqual(fake.calls, [])
        self.assertEqual(got.status, STATUS_SKIPPED)
        self.assertIs(got.derived["instrumental"], True)

    def test_a_loop_stops_reading_and_keeps_what_came_before(self):
        """A swear word sung before the loop is still a hit."""
        lines = SONG + ["you are a bitch"] + ["Stille Nacht"] * 30 + ["never read"]
        fake = FakeTranscriber(_segs(lines))
        got = analysis.analyse(self._track("song.mp3"), fake)
        self.assertEqual(got.status, STATUS_LOOP)
        self.assertLess(fake.read, len(lines))
        self.assertNotIn("never read", got.text)
        self.assertIs(got.derived["kid_unsuitable"], True)

    def test_a_too_repetitive_segment_is_a_loop(self):
        fake = FakeTranscriber(_segs(SONG) + ["la la la la " * 40])
        self.assertEqual(analysis.analyse(self._track("song.mp3"), fake).status, STATUS_LOOP)

    def test_the_folder_gives_the_language_and_nothing_is_guessed(self):
        fake = FakeTranscriber(_segs(SONG))
        got = analysis.analyse(self._track("Russian Hits/song.mp3"), fake)
        self.assertEqual(fake.calls, [("song.mp3", "ru")])
        self.assertIsNone(got.derived["lang_prob"])

    def test_without_a_hint_the_language_is_detected(self):
        fake = FakeTranscriber(_segs(SONG), lang="es", prob=0.81)
        got = analysis.analyse(self._track("song.mp3"), fake)
        self.assertEqual(fake.calls, [("song.mp3", None)])
        self.assertEqual((got.derived["lang"], got.derived["lang_prob"]), ("es", 0.81))

    def test_the_file_name_is_read_as_the_title(self):
        fake = FakeTranscriber(_segs(["[Music]"] * 16))
        got = analysis.analyse(self._track("vlt/2-10 Naked (RB 24)_cut.mp3"), fake)
        self.assertEqual((got.derived["title"], got.derived["kid_maybe"]),
                         ("2-10 Naked (RB 24)_cut", True))

    def test_a_title_skipped_by_its_name_is_still_read(self):
        got = analysis.analyse(self._track("Naked (Instrumental).mp3"), FakeTranscriber([]))
        self.assertEqual((got.status, got.derived["kid_maybe"]), (STATUS_SKIPPED, True))

    # ===== Coverage and null checks =====
    def test_an_unreadable_file_is_marked_failed(self):
        fake = FakeTranscriber([], fail=RuntimeError("Invalid data found"))
        got = analysis.analyse(self._track("song.mp3"), fake)
        self.assertEqual(got.status, STATUS_FAILED)
        self.assertEqual(got.text, "")
        self.assertIn("Invalid data", got.derived["error"])

    def test_a_file_without_tags_has_no_tag_language(self):
        self.assertIsNone(analysis.language_hint(self._track("song.mp3")))


SUNG = "\n".join(SONG + ["oh shit"])


class RederiveStaleTest(unittest.TestCase):
    """The stored transcripts derived again after a list or rule change, from
    their text: no file is read, so a merged Mac row without a local path
    gets the new flags too."""

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_rederive_")) / "s.db")
        old = {"lang": "en", "lang_prob": 0.9, "profanity": 1, "masked": 0,
               "kid_unsuitable": True}
        store.put("fpOld", store.Lyrics(text=SUNG, derived=old))
        store.put("fpFailed", store.Lyrics(text="", derived={"error": "x"},
                                           status=STATUS_FAILED))

    # ===== Acceptance criteria =====
    def test_a_stale_row_gets_todays_verdict(self):
        self.assertEqual(rederive.rederive_stale(), 1)
        self.assertEqual(verdict.verdict_of("fpOld"), verdict.MAYBE)

    def test_an_old_instrumental_is_judged_by_its_file_name_here(self):
        """Naked (RB 24): "[Music]" × 16 from the Mac, fine for kids until
        its title was read. The title comes from the file this database
        knows for the fingerprint."""
        old = {"lang": "en", "lang_prob": 0.64, "instrumental": True,
               "kid_unsuitable": None}
        store.put("fpNaked", store.Lyrics(text="\n".join(["[Music]"] * 16), derived=old))
        conn = db()
        conn.execute("INSERT INTO files (id, path, first_seen) VALUES "
                     "(77, 'F:\\my music\\vlt\\2-10 Naked (RB 24)_cut.mp3', 0)")
        conn.execute("INSERT INTO fingerprints (file_id, mtime, fp) VALUES (77, 0, 'fpNaked')")
        conn.commit()
        self.assertEqual(verdict.verdict_of("fpNaked"), verdict.FINE)
        rederive.rederive_stale()
        self.assertEqual(verdict.verdict_of("fpNaked"), verdict.MAYBE)

    def test_a_title_skipped_by_its_name_is_judged_again_too(self):
        """Review 12-07 F48: only transcribed rows were read again, so a
        karaoke skipped by name kept the flags of the lists it was named under."""
        old = {"lang": None, "lang_prob": None, "instrumental": True, "rules": "old",
               "explicit_name": False, "title": "Naked (Karaoke)", "title_maybe": 0,
               "kid_unsuitable": None, "kid_maybe": None}
        store.put("fpKaraoke", store.Lyrics(text="", derived=old, status=STATUS_SKIPPED))
        rederive.rederive_stale()
        self.assertIs(store.get("fpKaraoke").derived["kid_maybe"], True)

    def test_a_corrupt_transcript_does_not_stop_the_others(self):
        """Review 12-07 F49: one blob zlib could not read stopped the run."""
        db().execute("INSERT INTO lyrics (fp, text, derived, model, status, analysed_at) "
                     "VALUES ('fpBroken', x'0badbeef', '{}', 'm', 'ok', 0)")
        db().commit()
        self.assertEqual(rederive.rederive_stale(), 1)
        self.assertEqual(verdict.verdict_of("fpOld"), verdict.MAYBE)

    def test_a_second_run_finds_nothing_left(self):
        rederive.rederive_stale()
        self.assertEqual(rederive.rederive_stale(), 0)

    # ===== Core behavior =====
    def test_the_text_and_its_word_index_stay(self):
        rederive.rederive_stale()
        self.assertEqual(store.get("fpOld").text, SUNG)
        self.assertEqual(store.search("oh shit"), {"fpOld"})

    def test_a_failed_row_is_not_touched(self):
        rederive.rederive_stale()
        self.assertEqual(store.get("fpFailed").derived, {"error": "x"})

    def test_a_cancel_keeps_what_was_done(self):
        store.put("fpOld2", store.Lyrics(text=SUNG, derived={"kid_unsuitable": True,
                                                            "profanity": 1}))
        asked = []
        self.assertEqual(rederive.rederive_stale(cancelled=lambda: asked.append(1) or
                                                 len(asked) > 1), 1)
        self.assertEqual(rederive.rederive_stale(), 1)


if __name__ == "__main__":
    unittest.main()
