#!/usr/bin/env python3
"""The bpm self-heal of the whole-repo load keeps the row's file time.

Run:  py -m unittest tests.planner.music.test_global_cache_bpm_heal -v

Review 12-07 F11: load_from_global_cache put a healed bpm without mtime=, so
put() stamped the row with the file's time now. A file re-tagged after the
row was cached then counted as unchanged, and its new tags were never read.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_gheal_state_"))

from planner.music.audio_cache import AudioCache
from planner.music.library import MusicLibrary
from planner.music.scan_caches import GlobalScanCache
from tests.db_support import use_scratch_db

CACHED_MTIME = 1_000_000


class BpmHealTest(unittest.TestCase):

    def setUp(self):
        root = Path(tempfile.mkdtemp(prefix="dp_gheal_"))
        use_scratch_db(self, root / "scratch.db")
        self.song = root / "Song.mp3"
        self.song.write_bytes(b"x")     # mtime now: re-tagged since the row
        GlobalScanCache().put(self.song, {"title": "Song", "bpm": 999.0},
                              mtime=CACHED_MTIME)

    # ===== Acceptance criteria =====
    def test_a_healed_row_keeps_the_time_it_was_read_at(self):
        global_cache = GlobalScanCache()
        MusicLibrary().load_from_global_cache(AudioCache(), global_cache)
        self.assertEqual(global_cache.recorded_mtime(self.song), CACHED_MTIME)
        self.assertIsNone(GlobalScanCache().get(self.song))


if __name__ == "__main__":
    unittest.main()
