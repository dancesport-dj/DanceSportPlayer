#!/usr/bin/env python3
"""〰 A title's waveform is decoded once and then kept in the database.

Run:  py -m unittest tests.planner.test_waveform_cache -v

Marcel: "cache it in databse, currently it feels liek a second till wave
comes". The outline is content-addressed like the 🔇 silence spans, so a
copy or a renamed file finds it too.
"""
import os
import sqlite3
import tempfile
import unittest
from array import array
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_wave_cache_"))

import planner.music.db as pdb
from planner.music import audio_cache
from planner.music.outline import Outline
from tests.db_support import use_scratch_db


class WaveformCacheTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_wave_cache_db_"))
        use_scratch_db(self, self.dir / "scratch.db")
        self.song = self.dir / "song.mp3"
        self.song.write_bytes(b"ID3" + bytes(range(256)) * 40)

    def test_never_decoded_is_none(self):
        self.assertIsNone(audio_cache.AudioCache().get_waveform(self.song))

    def test_both_outlines_survive_a_new_session(self):
        outline = Outline(average=[round(i / 1198, 4) for i in range(600)],
                          peaks=[round(i / 599, 4) for i in range(600)])
        audio_cache.AudioCache().put_waveform(self.song, outline)
        self.assertEqual(audio_cache.AudioCache().get_waveform(self.song), outline)

    def test_a_copy_of_the_file_finds_them_too(self):
        outline = Outline([0.25, 1.0], [0.5, 1.0])
        audio_cache.AudioCache().put_waveform(self.song, outline)
        copy = self.dir / "copy.mp3"
        copy.write_bytes(self.song.read_bytes())
        self.assertEqual(audio_cache.AudioCache().get_waveform(copy), outline)

    def test_it_is_small(self):
        audio_cache.AudioCache().put_waveform(
            self.song, Outline([0.25] * 600, [0.5] * 600))
        blobs = pdb.db().execute("SELECT average, peaks FROM waveforms").fetchone()
        self.assertEqual([len(b) for b in blobs], [600 * 4] * 2)   # float32

    def test_it_travels_with_a_retagged_file_and_is_pruned_with_it(self):
        self.assertEqual(pdb.FP_TABLES["waveforms"], "peaks, average")

    def test_a_title_stored_with_its_peaks_only_is_decoded_once_more(self):
        """A database from before the average level: it opens, the old row
        counts as not decoded, and the new outline replaces it."""
        old = self.dir / "old.db"
        raw = sqlite3.connect(old)
        raw.execute("CREATE TABLE waveforms (fp TEXT PRIMARY KEY, peaks BLOB)")
        raw.commit()
        raw.close()
        use_scratch_db(self, old)
        cache = audio_cache.AudioCache()
        pdb.db().execute("INSERT INTO waveforms (fp, peaks) VALUES (?, ?)",
                         (cache.fingerprint(self.song), array("f", [0.5, 1.0]).tobytes()))
        self.assertIsNone(cache.get_waveform(self.song))
        cache.put_waveform(self.song, Outline([0.25, 1.0], [0.5, 1.0]))
        self.assertEqual(cache.get_waveform(self.song), Outline([0.25, 1.0], [0.5, 1.0]))


if __name__ == "__main__":
    unittest.main()
