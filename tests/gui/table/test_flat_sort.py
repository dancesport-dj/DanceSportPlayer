"""A header click sorts a wishlist; a sort that fails changes nothing.

Run:  py -m unittest tests.gui.table.test_flat_sort -v

Review B24: the direction flipped before the sort ran, so a sort that raised
left the table unsorted but its state flipped, and the next click on the
column sorted the wrong way round. The error was swallowed without a word.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_flat_sort_"))

from PySide6.QtWidgets import QApplication

from gui.table.playlist_table import PlaylistTable
from planner.models import MusicEntry
from shared.columns import COL_TITLE
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])


def _entry(title) -> MusicEntry:
    return MusicEntry(path=Path(f"C:/t/{title}.mp3"), title=title, dance="SW", duration=150)


class FlatSortTest(unittest.TestCase):

    def setUp(self):
        self.table = PlaylistTable()
        self.addCleanup(reap_widget, self.table)
        self.table.load_wishlist([_entry("b"), _entry("a"), _entry("c")],
                                 play_cb=lambda *a: None, suggester=None)

    def titles(self):
        return [e.title for e in self.table.row_meta.entries()]

    # ===== Acceptance criteria =====

    def test_a_failed_sort_leaves_the_direction_as_it_was(self):
        t = self.table
        t._sort_flat_by_column(COL_TITLE)
        self.assertEqual(self.titles(), ["a", "b", "c"])

        def broken(_e):
            raise TypeError("no order")
        with mock.patch.dict(t.FLAT_SORT_KEYS, {COL_TITLE: broken}), \
                self.assertLogs("dancesport.gui.table_actions", "WARNING"):
            t._sort_flat_by_column(COL_TITLE)
        self.assertEqual(self.titles(), ["a", "b", "c"])
        self.assertFalse(t.flat_sort_desc)
        # The next click flips it, as if the failed one had never been.
        t._sort_flat_by_column(COL_TITLE)
        self.assertEqual(self.titles(), ["c", "b", "a"])


if __name__ == "__main__":
    unittest.main()
