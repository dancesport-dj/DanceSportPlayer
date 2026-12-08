#!/usr/bin/env python3
"""A file renamed only in its case stays one row of the whole-repo cache.

Run:  py -m unittest tests.planner.music.test_global_cache_case -v

Review 12-07 F52: GlobalScanCache keyed its rows by the path as spelled, so
"Atemlos.mp3" renamed to "atemlos.mp3" was read again into a second `files`
row, and its first_seen started over. The audio cache already keeps the
spelling of the row it met first (path_case_key); this cache does the same.
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_gcase_state_"))

import planner.music.db as pdb
from planner.music.scan_caches import GlobalScanCache
from tests.db_support import use_scratch_db


@unittest.skipUnless(sys.platform == "win32", "case-insensitive file names")
class CaseOnlyRenameTest(unittest.TestCase):

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_gcase_"))
        use_scratch_db(self, self.root / "scratch.db")
        self.song = self.root / "Atemlos (DF 30).mp3"
        self.song.write_bytes(b"x")
        GlobalScanCache().put(self.song, {"title": "Atemlos"})
        self.renamed = self.root / "atemlos (df 30).mp3"

    def count(self, table):
        return pdb.db().execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]  # nosec B608

    # ===== Acceptance criteria =====
    def test_the_new_spelling_reuses_the_row(self):
        cache = GlobalScanCache()
        cache.put(self.renamed, {"title": "Atemlos"})
        self.assertEqual((self.count("files"), self.count("global_meta")), (1, 1))

    # ===== Core behavior =====
    def test_the_new_spelling_is_served_unchanged(self):
        self.assertEqual(GlobalScanCache().get(self.renamed)["title"], "Atemlos")

    def test_a_walk_that_sees_the_new_spelling_keeps_the_row(self):
        cache = GlobalScanCache()
        cache.prune({str(self.renamed)})
        self.assertEqual(self.count("global_meta"), 1)
        self.assertEqual(len(cache.all_entries()), 1)


if __name__ == "__main__":
    unittest.main()
