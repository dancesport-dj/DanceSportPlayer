#!/usr/bin/env python3
"""★ and 🏷 on a library row find their title by path, not by walking the
whole library: two passes over 54 000 titles and every row per star click.

Run:  py -m unittest tests.gui.test_library_row_lookup -v
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_lib_rows_"))

from PySide6.QtWidgets import QApplication

from gui.library_browser import LibraryBrowser
from gui.library_columns import LIB_COL_RATING
from gui.table.star_rating import RATING_ROLE
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget


class _NoWalk(list):
    """A library list that fails the test when it is walked."""

    def __iter__(self):
        raise AssertionError("walked the whole library")


def _entries(n=8):
    return [MusicEntry(path=Path(rf"C:\music\Song{i:02d}.mp3"), title=f"Song {i:02d}",
                       dance="LW", bpm=29) for i in range(n)]


class LibraryRowLookupTest(unittest.TestCase):
    """Review 2026-12-03, performance (library_rows.py:118-139)."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.b = LibraryBrowser()
        self.addCleanup(reap_widget, self.b)
        self.entries = _entries()
        self.b.set_entries(self.entries)
        self.app.processEvents()

    def _row_of(self, title):
        return next(r for r in range(self.b.table.rowCount())
                    if self.b.table.item(r, 3).text() == title)

    # ===== Core behavior =====

    def test_a_star_click_rates_its_title_without_walking_the_library(self):
        rated = []
        self.b.window = lambda: mock.Mock(_set_entry_rating=lambda e, s: rated.append((e, s)))
        row = self._row_of("Song 03")
        self.b.entries = _NoWalk(self.entries)
        self.b._on_star_clicked(self.b.table.model().index(row, LIB_COL_RATING), 4)
        self.assertEqual([(e.title, s) for e, s in rated], [("Song 03", 4)])

    def test_repainting_the_stars_reads_no_row_but_its_own(self):
        self.entries[5].rating = 3
        self.b.entries = _NoWalk(self.entries)
        with mock.patch.object(self.b, "row_path", wraps=self.b.row_path) as read:
            self.b.show_tag_cells([self.entries[5].path])
        self.assertLessEqual(read.call_count, 1)
        row = self._row_of("Song 05")
        self.assertEqual(self.b.table.model().index(row, LIB_COL_RATING).data(RATING_ROLE), 3)

    def test_a_rescan_finds_its_title_without_walking_the_library(self):
        rescanned = []
        self.b.window = lambda: mock.Mock(_rescan_entry_tags=rescanned.append)
        self.b.entries = _NoWalk(self.entries)
        self.b._rescan_tags(self.entries[2].path)
        self.assertEqual([e.title for e in rescanned], ["Song 02"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
