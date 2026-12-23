#!/usr/bin/env python3
"""🆕 "Added" is the day the library first saw a file, not its creation date.

Run:  py -m unittest tests.planner.music.test_added_first_seen -v

A file copied again gets a new creation date; `files.first_seen` keeps the day
it came. Nothing failed when that column was no longer written or read
(review 2026-12-22 QB4).
"""
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_first_seen_state_"))

import planner.music.db as pdb
from planner.music.audio_cache import AudioCache
from planner.music.library import MusicLibrary
from planner.music.scan_caches import GlobalScanCache
from tests.db_support import use_scratch_db

LONG_AGO = 1_000_000_000.0    # 2001


class AddedTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_first_seen_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        self.music = self.dir / "music"
        self.music.mkdir()
        for i in range(2):
            (self.music / f"Waltz {i} LW 29.mp3").write_bytes(bytes([i]) * 64)
        self.began = time.time()
        self.scan()

    def scan(self) -> dict[str, float | None]:
        lib, cache = MusicLibrary(), AudioCache()
        lib.scan(cache, music_dir=self.music, learn=False, analyze=False,
                 interactive=False, global_cache=GlobalScanCache())
        return {e.path.name: e.added for e in lib.entries}

    def load(self) -> dict[str, float | None]:
        lib = MusicLibrary()
        lib.load_from_global_cache(AudioCache(), GlobalScanCache())
        return {e.path.name: e.added for e in lib.entries}

    # ===== Acceptance criteria =====
    def test_a_scan_notes_when_it_first_saw_a_file(self):
        rows = pdb.db().execute("SELECT first_seen FROM files").fetchall()
        self.assertEqual(len(rows), 2)
        for (seen,) in rows:
            self.assertIsNotNone(seen)
            self.assertGreaterEqual(seen, self.began - 1)
            self.assertLessEqual(seen, time.time() + 1)

    def test_a_later_scan_and_the_global_cache_show_that_day(self):
        name = "Waltz 0 LW 29.mp3"
        pdb.db().execute("UPDATE files SET first_seen = ? WHERE path = ?",
                         (LONG_AGO, str(self.music / name)))
        self.assertEqual(self.scan()[name], LONG_AGO)
        self.assertEqual(self.load()[name], LONG_AGO)

    # ===== Core behavior =====
    def test_the_audio_cache_notes_a_file_it_meets_first(self):
        song = self.music / "Tango 9 TG 32.mp3"
        song.write_bytes(b"\x09" * 64)
        AudioCache().fingerprint(song)
        self.assertGreaterEqual(pdb.first_seen_by_path()[str(song)], self.began - 1)

    def test_a_path_registered_on_its_own_is_noted_too(self):
        pdb.file_id("C:/music/new.mp3")
        self.assertGreaterEqual(pdb.first_seen_by_path()["C:/music/new.mp3"], self.began - 1)


if __name__ == "__main__":
    unittest.main()
