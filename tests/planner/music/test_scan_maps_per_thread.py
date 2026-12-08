#!/usr/bin/env python3
"""A library scan's listed mtimes count only on the scan's own thread.

Run:  py -m unittest tests.planner.music.test_scan_maps_per_thread -v

Review 2026-11-29: MusicLibrary.scan lent the walk's mtimes to the AudioCache
the whole window shares. For the minutes a whole-library scan runs, the GUI
and analyzer threads keyed every fingerprint lookup by the walk-time mtime,
so a title re-tagged during the scan resolved to its old content. Two scans
at once (favourites and the whole library) also cleared each other's map.
"""

import os
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_scanmaps_state_"))

from planner.music.audio_cache import AudioCache, path_case_key
from tests.db_support import use_scratch_db


def _on_other_thread(work):
    out = []
    t = threading.Thread(target=lambda: out.append(work()))
    t.start()
    t.join()
    return out[0]


class ScanMapsPerThreadTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_scanmaps_"))
        use_scratch_db(self, self.dir / "scratch.db")
        self.song = self.dir / "Waltz.mp3"
        self.song.write_bytes(b"not really an mp3")
        self.cache = AudioCache()

    # ===== Acceptance criteria =====

    def test_another_thread_keys_by_the_file_as_it_is_now(self):
        self.cache.listed_mtimes[str(self.song)] = 5   # the scan's walk
        key = _on_other_thread(lambda: self.cache._key(self.song))
        self.assertEqual(key, f"{path_case_key(self.song)}::{int(self.song.stat().st_mtime)}")

    def test_a_second_scan_ending_leaves_the_first_ones_map(self):
        self.cache.listed_mtimes = {str(self.song): 5}

        def other_scan():
            self.cache.listed_mtimes = {"other.mp3": 1}
            self.cache.listed_mtimes = {}   # its finally
        _on_other_thread(other_scan)

        self.assertEqual(self.cache.listed_mtimes, {str(self.song): 5})

    # ===== Core behavior =====

    def test_the_scan_thread_still_uses_its_listing(self):
        self.cache.listed_mtimes[str(self.song)] = 5
        self.assertEqual(self.cache._key(self.song), f"{path_case_key(self.song)}::5")

    def test_read_ahead_hashes_stay_with_their_scan(self):
        self.cache.read_ahead[str(self.song)] = ("fp", "afp")
        seen = _on_other_thread(lambda: dict(self.cache.read_ahead))
        self.assertEqual(seen, {})


if __name__ == "__main__":
    unittest.main()
