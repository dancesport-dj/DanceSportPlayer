"""A song key built from a path written on Windows is the same on macOS and
Linux. `Path` there kept the whole `D:\\…\\T (TG 32)` as the stem, so a title
from a Windows playlist never matched the library's own title."""
import unittest
from pathlib import PurePosixPath
from unittest import mock

from planner.music import song_titles

LINE = r"D:\music\Tango\Tango Song (TG 32).mp3"


def _on_posix():
    return mock.patch.object(song_titles, "Path", PurePosixPath, create=True)


class SongTitlesWindowsLinesTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_keys_of_a_windows_line_match_its_bare_name_on_posix(self):
        name = "Tango Song (TG 32).mp3"
        for key in (song_titles.stem_key, song_titles.title_key,
                    song_titles.song_title_key, song_titles.song_use_keys,
                    song_titles.song_title_keys, song_titles.version_base_keys):
            with self.subTest(key=key.__name__), _on_posix():
                self.assertEqual(key(LINE), key(name))
