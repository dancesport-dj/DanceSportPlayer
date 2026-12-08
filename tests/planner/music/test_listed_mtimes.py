#!/usr/bin/env python3
"""`listed_times`: one listing per folder gives every music file's mtime
and creation time.

Run:  py -m unittest tests.planner.music.test_listed_mtimes -v

The clean-code audit (item 4) is to make it return the creation times
instead of filling the caller's `created` dict. Pinned first: what a file
that vanishes between the listing and its stat, or a folder that cannot be
listed, does to the result.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import planner.music.library as library
from planner.music.library import listed_times


def _folder(*names: str) -> Path:
    folder = Path(tempfile.mkdtemp(prefix="dp_listed_mtimes_"))
    for name in names:
        (folder / name).write_bytes(b"\x00")
    return folder


class _Vanished:
    """A directory entry whose file is gone by the time it is stat'ed."""

    def __init__(self, entry):
        self.name, self.path = entry.name, entry.path

    def stat(self):
        raise FileNotFoundError(self.path)


class ListedMtimesTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_every_music_file_gets_its_mtime_and_creation_time(self):
        folder = _folder("a.mp3", "b.flac", "cover.jpg")
        mtimes, created = listed_times([folder])

        want = {str(folder / "a.mp3"), str(folder / "b.flac")}
        self.assertEqual(set(mtimes), want)
        self.assertEqual(set(created), want)
        for path in want:
            self.assertEqual(mtimes[path], int(os.stat(path).st_mtime))

    # ===== Core behavior =====

    def test_a_file_gone_before_its_stat_is_left_out_and_the_rest_kept(self):
        folder = _folder("gone.mp3", "kept.mp3")
        real_scandir = os.scandir

        class _Listing:
            def __enter__(self):
                self.it = real_scandir(folder)
                return [_Vanished(e) if e.name == "gone.mp3" else e for e in self.it]

            def __exit__(self, *exc):
                self.it.close()

        with mock.patch.object(library.os, "scandir", lambda _path: _Listing()):
            mtimes, created = listed_times([folder])

        self.assertEqual(list(mtimes), [str(folder / "kept.mp3")])
        self.assertEqual(list(created), [str(folder / "kept.mp3")])

    def test_a_folder_that_cannot_be_listed_is_left_out(self):
        folder = _folder("kept.mp3")
        missing = folder / "unplugged"

        mtimes, _created = listed_times([missing, folder])

        self.assertEqual(list(mtimes), [str(folder / "kept.mp3")])

    # ===== Coverage and null checks =====

    def test_a_folder_with_one_file_gives_one_entry_in_each_map(self):
        folder = _folder("a.mp3")
        mtimes, created = listed_times([folder])
        self.assertEqual(list(mtimes), [str(folder / "a.mp3")])
        self.assertEqual(list(created), [str(folder / "a.mp3")])

    def test_no_folders_give_no_files(self):
        self.assertEqual(listed_times([]), ({}, {}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
