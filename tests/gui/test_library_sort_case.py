"""The library's text columns sort without regard to case (review section 4).

`sorted()` on plain strings puts every capital before every small letter, so
"abba" landed behind "Zorba" in the Artist, Title, Album, Custom and File
columns (only Comment lowercased).
"""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_sortcase_"))

from PySide6.QtWidgets import QApplication

from gui.library_browser import LibraryBrowser
from gui.library_columns import LIB_COL_ALBUM, LIB_COL_CUSTOM, LIB_COL_FILE
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])


def _entry(text: str) -> MusicEntry:
    e = MusicEntry(path=Path(rf"C:\music\{text}.mp3"), title=text, dance="LW")
    e.tag_artist = text
    e.tag_title = text
    e.tag_album = text
    e.custom = text
    return e


class SortCaseTest(unittest.TestCase):

    def setUp(self):
        self.pane = LibraryBrowser()
        self.addCleanup(reap_widget, self.pane)
        self.small = _entry("abba")
        self.capital = _entry("Zorba")

    def keys(self, col):
        """The sort keys of the lower-case and the capitalised entry."""
        key = self.pane._sort_key(col)
        return key(self.small), key(self.capital)

    def test_artist(self):
        self.assertLess(*self.keys(2))

    def test_title(self):
        self.assertLess(*self.keys(3))

    def test_album(self):
        self.assertLess(*self.keys(LIB_COL_ALBUM))

    def test_custom(self):
        self.assertLess(*self.keys(LIB_COL_CUSTOM))

    def test_file(self):
        self.assertLess(*self.keys(LIB_COL_FILE))


if __name__ == "__main__":
    unittest.main()
