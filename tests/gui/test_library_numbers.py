"""🔢 Numbers in the library: every title carries its place in the list.

Run:  py -m unittest tests.gui.test_library_numbers -v

Marcel, 2026-12-02: "show the number in library like a playlist can so i get a
better overview where i am". The playlist's 🔢 Numbers view puts a Nb. gutter
in front of the rows; the library gets the same gutter from its header menu.
A filter hides rows in place instead of writing the list again, so the number
is the title's place among the rows still shown, not its row in the table.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_lib_numbers_"))

from PySide6.QtWidgets import QApplication

import gui.library_fill as library_fill
from gui.library_browser import LibraryBrowser
from gui.table.number_gutter import NB_COL
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget


def _entries(n=12):
    return [MusicEntry(path=Path(rf"C:\music\Title{i:02d}.mp3"), title=f"Title {i:02d}",
                       dance="LW", bpm=29) for i in range(n)]


class LibraryNumbersTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        # Every table counts, however small: a filter takes the hide path.
        patch = mock.patch.object(library_fill, "HIDE_MIN_ROWS", 0, create=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.b = LibraryBrowser()
        self.addCleanup(reap_widget, self.b)
        self.b.resize(1000, 500)
        self.b.show()
        self.b.set_entries(_entries())
        self.app.processEvents()

    def type_filter(self, text):
        self.b.filter_edit.setText(text)
        self.b.filter_timer.stop()
        self.b._refilter()

    def shown_numbers(self):
        t = self.b.table
        return [self.b.row_number_label(r) for r in range(t.rowCount())
                if not t.isRowHidden(r)]

    def numbers_action(self):
        acts = [a for a in self.b.build_column_menu().actions()
                if a.text().startswith("🔢")]
        self.assertEqual(len(acts), 1)
        return acts[0]

    # ===== Acceptance criteria =====

    def test_the_header_menu_turns_the_numbers_on_and_tells_the_window(self):
        seen = []
        self.b.numbersChanged.connect(seen.append)
        self.assertFalse(self.b.table.verticalHeader().isVisibleTo(self.b.table))
        self.numbers_action().trigger()
        self.assertEqual(seen, [True])
        self.assertTrue(self.b.table.verticalHeader().isVisibleTo(self.b.table))
        self.assertTrue(self.numbers_action().isChecked())

    def test_the_numbers_come_as_an_nb_column_like_the_playlists(self):
        """Marcel, 2026-12-02: "can you show it also as a nb. column"."""
        self.b.set_numbered(True)
        t = self.b.table
        caption = self.b.gutter.label
        self.assertEqual(caption.text(), "Nb.")
        self.assertTrue(caption.isVisibleTo(t))
        self.assertTrue(self.b.gutter.grip.isVisibleTo(t))
        self.assertEqual(caption.width(), t.verticalHeader().width())

    def test_a_dragged_nb_width_is_saved_with_the_column_widths(self):
        self.b.set_numbered(True)
        seen = []
        self.b.columnWidthsChanged.connect(seen.append)
        self.b.gutter.set_width(60)
        self.b.gutter.width_set()
        self.b.width_timer.timeout.emit()   # the debounce, without waiting for it
        self.assertEqual(seen[-1][NB_COL], 60)

    def test_a_saved_nb_width_comes_back(self):
        self.b.apply_column_widths({str(NB_COL): 60})
        self.assertEqual(self.b.gutter.width(), 60)

    def test_every_title_carries_its_place_in_the_list(self):
        self.b.set_numbered(True)
        self.assertEqual(self.shown_numbers(), [str(i) for i in range(1, 13)])

    # ===== Core behavior =====

    def test_a_filter_counts_the_titles_still_shown_without_gaps(self):
        self.b.set_numbered(True)
        self.type_filter("Title 1")   # rows 10 and 11: Title 10, Title 11
        self.assertEqual(self.shown_numbers(), ["1", "2"])

    def test_clearing_the_filter_counts_every_title_again(self):
        self.b.set_numbered(True)
        self.type_filter("Title 1")
        self.type_filter("")
        self.assertEqual(self.shown_numbers(), [str(i) for i in range(1, 13)])

    def test_a_new_list_is_counted_from_one(self):
        self.b.set_numbered(True)
        self.type_filter("Title 1")   # places {row 10: 1, row 11: 2}
        self.b.set_entries(_entries()[10:12])   # now rows 0 and 1
        self.app.processEvents()
        self.assertEqual(self.shown_numbers(), ["1", "2"])

    def test_turning_them_off_hides_the_gutter(self):
        self.b.set_numbered(True)
        self.b.set_numbered(False)
        self.assertFalse(self.b.table.verticalHeader().isVisibleTo(self.b.table))


if __name__ == "__main__":
    unittest.main()
