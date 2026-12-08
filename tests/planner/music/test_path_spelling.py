#!/usr/bin/env python3
"""🔤 One file, one row in `files`, however its path is spelled
(review 2026-12-04).

Run:  .venv/Scripts/python.exe -m unittest tests.planner.music.test_path_spelling -v

The in-memory maps know a path by its case key (path_case_key), but the
INSERT of a freshly hashed file wrote the spelling it came with. A file that
changed and was then met as d:\\music\\a.mp3 instead of D:\\Music\\a.mp3 got a
second row, whose stale fingerprint kept the old content's analysis alive.
"""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from planner.music.audio_cache import AudioCache
from tests.db_support import use_scratch_db


@unittest.skipUnless(os.name == "nt", "a path's case names one file only on Windows")
class PathSpellingTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_Path_Spelling_"))
        self.db_file = use_scratch_db(self, self.dir / "audio.db")
        self.track = self.dir / "Song.mp3"
        self.track.write_bytes(b"song" * 4096)

    def _files_rows(self) -> list:
        conn = sqlite3.connect(str(self.db_file))
        try:
            return [p for (p,) in conn.execute("SELECT path FROM files")]
        finally:
            conn.close()

    def _changed(self) -> None:
        st = self.track.stat()
        os.utime(self.track, (st.st_atime, st.st_mtime + 60))

    # ===== Acceptance criteria =====

    def test_a_changed_file_met_in_another_spelling_keeps_its_row(self):
        AudioCache().fingerprint(self.track)
        self._changed()
        AudioCache().fingerprint(Path(str(self.track).lower()))
        self.assertEqual(self._files_rows(), [str(self.track)])

    def test_the_new_fingerprint_lands_on_that_row(self):
        AudioCache().fingerprint(self.track)
        self._changed()
        mtime = int(self.track.stat().st_mtime)
        AudioCache().fingerprint(Path(str(self.track).upper()))
        conn = sqlite3.connect(str(self.db_file))
        try:
            mtimes = [m for (m,) in conn.execute("SELECT mtime FROM fingerprints")]
        finally:
            conn.close()
        self.assertIn(mtime, mtimes)

    # ===== Coverage and null checks =====

    def test_a_new_file_is_stored_as_spelled(self):
        AudioCache().fingerprint(self.track)
        self.assertEqual(self._files_rows(), [str(self.track)])


if __name__ == "__main__":
    unittest.main()
