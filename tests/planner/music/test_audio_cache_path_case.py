"""AudioCache knows a file by its path whatever the letter case on Windows.

Run:  py -m unittest tests.planner.music.test_audio_cache_path_case -v

Windows paths are case-insensitive: a playlist line, a drive letter typed in
lower case or a folder renamed only in case names the same file. Review item
5, Marcel: such a variant must not hash the file again.
"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import planner.music.db as pdb
from planner.music import audio_cache
from tests.db_support import use_scratch_db


@unittest.skipUnless(os.name == "nt", "case-insensitive paths are a Windows matter")
class PathCaseTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_path_case_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        self.song = self.dir / "Moon River.mp3"
        self.song.write_bytes(b"x")
        self.variant = Path(str(self.song).upper())

    # ===== Acceptance criteria =====
    def test_a_case_variant_of_the_path_is_not_hashed_again(self):
        cache = audio_cache.AudioCache()
        with mock.patch.object(audio_cache, "fingerprints",
                               return_value=("fp1", "afp1")) as hashed:
            self.assertEqual(cache.fingerprint(self.song), "fp1")
            self.assertEqual(cache.fingerprint(self.variant), "fp1")
        self.assertEqual(hashed.call_count, 1)

    # ===== Core behavior =====
    def test_the_next_start_knows_the_variant_too(self):
        with mock.patch.object(audio_cache, "fingerprints", return_value=("fp1", "afp1")):
            audio_cache.AudioCache().fingerprint(self.song)
        pdb.db().commit()
        cache = audio_cache.AudioCache()
        self.assertEqual(cache.known_fingerprint(self.variant), "fp1")
        self.assertEqual(cache.recorded_fingerprint(self.variant), "fp1")

    def test_the_database_keeps_the_path_as_it_was_given(self):
        with mock.patch.object(audio_cache, "fingerprints", return_value=("fp1", "afp1")):
            audio_cache.AudioCache().fingerprint(self.song)
        paths = [r[0] for r in pdb.db().execute("SELECT path FROM files")]
        self.assertEqual(paths, [str(self.song)])


if __name__ == "__main__":
    unittest.main()
