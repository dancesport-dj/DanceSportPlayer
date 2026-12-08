#!/usr/bin/env python3
"""A file saved while the whole-repo scan reads its tags is read again next time.

Run:  .venv/Scripts/python.exe -m pytest tests/planner/music/test_global_cache_mtime_race.py -n0

GlobalScanCache.put stamped a row with the file's mtime at put time, after
the tags were read. A tag editor saving the file in between left the old
tags stored under the new mtime, so the next scan served them as unchanged.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_gmrace_state_"))

from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from planner.music.scan_caches import GlobalScanCache
from tests.db_support import use_scratch_db


class SavedDuringTheReadTest(unittest.TestCase):

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_gmrace_"))
        use_scratch_db(self, self.root / "scratch.db")
        self.cache = GlobalScanCache()
        self.song = self.root / "Atemlos (DF 30).mp3"
        self.song.write_bytes(b"x")
        os.utime(self.song, (1_000_000, 1_000_000))

    def _read_then_saved_by_a_tag_editor(self, path, *_args, **_kwargs):
        entry = MusicEntry(path=path, title="Old title")
        os.utime(path, (2_000_000, 2_000_000))
        return entry

    # ===== Core behavior =====
    def test_the_old_tags_are_not_served_as_unchanged(self):
        lib = MusicLibrary()
        with mock.patch.object(MusicLibrary, "_make_entry_or_none",
                               self._read_then_saved_by_a_tag_editor):
            lib._take_from_whole_repo(self.song, self.cache, scan_cache=mock.Mock())
        self.assertIsNone(self.cache.get(self.song))

    def test_a_file_left_alone_is_served_on_the_next_scan(self):
        lib = MusicLibrary()
        with mock.patch.object(MusicLibrary, "_make_entry_or_none",
                               lambda _self, path, *_a, **_k: MusicEntry(path=path, title="T")):
            lib._take_from_whole_repo(self.song, self.cache, scan_cache=mock.Mock())
        self.assertEqual(self.cache.get(self.song)["title"], "T")


if __name__ == "__main__":
    unittest.main()
