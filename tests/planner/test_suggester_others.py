#!/usr/bin/env python3
"""The social ('Others') picks classify each title once, not once per pick.

Run:  py -m unittest tests.planner.test_suggester_others -v

Review P6: every pick of a social round ran `others_dance_of` (an accent fold
of the stem and every folder name) over the whole library, before the cheap
folder check that throws the Standard/Latin titles out anyway.
"""

import unittest
from pathlib import Path, PurePosixPath
from unittest import mock

from planner.generate.suggester import PlaylistSuggester
from planner.models import MusicEntry
from planner.music import others_dance
from planner.music.library import MusicLibrary
from planner.music.path_text import path_parts


def _library() -> MusicLibrary:
    lib = MusicLibrary()
    lib.entries.extend(
        MusicEntry(path=Path(rf"C:\music\Social\Salsa\Song {i}.mp3"), title=f"Song {i}")
        for i in range(5))
    lib.entries.extend(
        MusicEntry(path=Path(rf"C:\music\StandardCD\LW\Waltz {i}.mp3"), title=f"Waltz {i}",
                   dance="LW")
        for i in range(20))
    return lib


class OthersPickTest(unittest.TestCase):

    def setUp(self):
        others_dance.others_dance_from_path.cache_clear()
        self.addCleanup(others_dance.others_dance_from_path.cache_clear)
        self.sugg = PlaylistSuggester(_library(), seed=1)

    # ===== Core behavior =====
    def test_a_title_is_classified_once_however_often_it_is_picked_from(self):
        folds = mock.patch.object(others_dance, "fold_text", wraps=others_dance.fold_text)
        with folds as fold:
            first, _ = self.sugg._dance_songs("SALSA", "Others", None, 0, 0)
            after_first = fold.call_count
            again, _ = self.sugg._dance_songs("SALSA", "Others", None, 0, 0)
        self.assertEqual(len(first), 5)
        self.assertEqual(again, first)
        self.assertEqual(fold.call_count, after_first)

    def test_a_standard_or_latin_title_is_never_classified(self):
        with mock.patch.object(others_dance, "others_dance_from_path",
                               wraps=others_dance.others_dance_from_path) as classify:
            self.sugg._dance_songs("SALSA", "Others", None, 0, 0)
        folders = {path_parts(call.args[0])[2] for call in classify.call_args_list}
        self.assertEqual(folders, {"Social"})

    def test_a_windows_line_on_posix_is_classified_by_its_folder(self):
        # A library restored from Windows on macOS: the whole line is one name.
        # 'df' is too short to search the name for: only a folder called so counts.
        line = PurePosixPath(r"C:\music\Social\DF\Song 1.mp3")
        self.assertEqual(others_dance.others_dance_from_path(line), "DISCOFOX")  # pyright: ignore[reportArgumentType]


if __name__ == "__main__":
    unittest.main(verbosity=2)
