#!/usr/bin/env python3
"""The library scan's side paths, pinned before `_scan` is split up.

Run:  py -m unittest tests.planner.music.test_scan_branches -v

`MusicLibrary._scan` is 145 lines at nesting 6 and is to be cut into
functions along its comment blocks. These are the paths of it no test took:
a cancelled whole-repo scan keeps the rows read so far, a reused row's bpm is
healed, a file that breaks the tag reader is skipped, and a stop while a
stuck file is still pending ends the scan with what it has.
"""

import os
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_scan_branches_state_"))

import planner.music.db as pdb
import planner.music.library as library
from planner.music import audio_cache
from planner.music.library import MusicLibrary, ScanCancelled, ScanHooks
from planner.music.scan_caches import GlobalScanCache
from tests.db_support import use_scratch_db
from tests.library_support import only_stuck

FILES = 6


class ScanBranchesTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_scan_branches_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        self.root = self.dir / "music" / "standardcd"
        self.root.mkdir(parents=True)
        self.songs = []
        for i in range(FILES):
            song = self.root / f"Waltz {i:02d} LW 29.mp3"
            song.write_bytes(bytes([i]) * 64)
            self.songs.append(song)

    def scan(self, whole_repo=False, **kw):
        lib = MusicLibrary()
        lib.scan(audio_cache.AudioCache(), music_dir=self.root.parent, learn=False,
                 analyze=False, interactive=False,
                 global_cache=GlobalScanCache() if whole_repo else None, hooks=ScanHooks(**kw))
        return lib

    # ===== Acceptance criteria =====

    def test_a_cancelled_whole_repo_scan_keeps_the_rows_it_read(self):
        asked = []

        def cancel():
            asked.append(1)
            return len(asked) > 3          # before the 4th file

        with self.assertRaises(ScanCancelled):
            self.scan(whole_repo=True, should_cancel=cancel)

        self.assertEqual(self._committed_songs(), self.songs[:3])

    def _committed_songs(self) -> list[Path]:
        """The songs with a whole-repo row another connection can see: the
        scan's own thread would also see what it never committed."""
        found = []

        def look():
            kept = GlobalScanCache()
            found.extend(s for s in self.songs if kept.get(s) is not None)
            pdb.db().close()

        reader = threading.Thread(target=look)
        reader.start()
        reader.join()
        return found

    def test_a_reused_row_with_a_stale_bpm_is_healed(self):
        self.scan(whole_repo=True)
        song = self.songs[0]
        cache = GlobalScanCache()
        cache.put(song, {**cache.get(song), "bpm": 99})   # detected before a fix
        cache.save()

        lib = self.scan(whole_repo=True)

        entry = next(e for e in lib.entries if e.path == song)
        self.assertEqual(entry.bpm, 29)
        self.assertEqual(GlobalScanCache().get(song)["bpm"], 29)

    # ===== Core behavior =====

    def test_a_file_that_breaks_the_tag_reader_is_skipped_in_a_whole_repo_scan(self):
        broken = self.songs[2]
        real = MusicLibrary._make_entry

        def make_entry(lib, path, *args):
            if path == broken:
                raise ValueError("corrupt ID3 frame")
            return real(lib, path, *args)

        with mock.patch.object(MusicLibrary, "_make_entry", make_entry):
            lib = self.scan(whole_repo=True)

        self.assertEqual({e.path for e in lib.entries}, set(self.songs) - {broken})
        self.assertIsNone(GlobalScanCache().get(broken))

    def test_a_stop_while_a_stuck_file_waits_ends_the_scan_without_it(self):
        release = threading.Event()
        self.addCleanup(release.set)
        stuck = self.songs[3]
        real = library.read_new_file

        def read(path, *args):
            if path == stuck:
                release.wait(10)
            return real(path, *args)

        stop = {"on": False}
        real_late = library.ReadAhead.late

        def late(ahead, *args):             # the wait for the set-aside file
            stop["on"] = True
            return real_late(ahead, *args)

        with only_stuck(stuck.name), \
                mock.patch.object(library, "read_new_file", read), \
                mock.patch.object(library.ReadAhead, "late", late):
            lib = self.scan(should_stop=lambda: stop["on"])

        self.assertEqual({e.path for e in lib.entries}, set(self.songs) - {stuck})

    # ===== Coverage and null checks =====

    def _reports(self, broken: Path, **kw) -> list[tuple[str, bool]]:
        """(file name, reused) of every progress report, with a report due on
        every file and `broken` failing the tag reader."""
        seen: list[tuple[str, bool]] = []
        real = MusicLibrary._make_entry

        def make_entry(lib, path, *args):
            if path == broken:
                raise ValueError("corrupt ID3 frame")
            return real(lib, path, *args)

        with mock.patch.object(library, "PROGRESS_SECS", -1), \
                mock.patch.object(MusicLibrary, "_make_entry", make_entry):
            self.scan(progress_cb=lambda idx, _total, path, reused:
                      seen.append((path.name, reused)) if idx else None, **kw)
        return sorted(seen)

    def test_progress_skips_an_unreadable_file_and_counts_a_left_out_one(self):
        left_out = self.root.parent / "unbearbeitet" / "Draft LW 29.mp3"
        left_out.parent.mkdir()
        left_out.write_bytes(b"draft")
        broken = self.songs[2]
        read = [(s.name, False) for s in self.songs if s != broken]
        self.assertEqual(self._reports(broken), sorted([*read, (left_out.name, True)]))

    def test_whole_repo_progress_says_reused_and_skips_an_unreadable_file(self):
        self.scan(whole_repo=True)
        broken = self.root / "Late LW 29.mp3"
        broken.write_bytes(b"late")
        reused = [(s.name, True) for s in self.songs]
        self.assertEqual(self._reports(broken, whole_repo=True), sorted(reused))


if __name__ == "__main__":
    unittest.main(verbosity=2)
