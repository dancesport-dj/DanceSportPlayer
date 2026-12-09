"""A path written on Windows reads the same on macOS and Linux: the file name
and the folder names, whichever separator the line uses."""
import unittest
from pathlib import Path

from planner.music.path_text import file_name, file_stem, folder_names


class PathTextTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_windows_line_gives_its_stem(self):
        self.assertEqual(file_stem(r"D:\music\Tango\T (TG 32).mp3"), "T (TG 32)")

    def test_a_windows_line_gives_its_name(self):
        self.assertEqual(file_name(r"D:\Events\31.10.2030 Ball"), "31.10.2030 Ball")

    def test_a_windows_line_gives_its_folders(self):
        self.assertEqual(folder_names(r"D:\music\Tango\T (TG 32).mp3"),
                         ("D:\\", "music", "Tango"))

    # ===== Core behavior =====
    def test_a_posix_line_reads_as_before(self):
        self.assertEqual(file_stem("/Users/x/Tango/T.mp3"), "T")
        self.assertEqual(folder_names("/Users/x/Tango/T.mp3")[-2:], ("x", "Tango"))

    def test_a_bare_name_has_no_folders(self):
        self.assertEqual(file_stem("T (TG 32).mp3"), "T (TG 32)")
        self.assertEqual(folder_names("T (TG 32).mp3"), ())

    def test_a_path_object_reads_like_its_text(self):
        self.assertEqual(file_stem(str(Path("a") / "b.mp3")), "b")
