"""🔎 Typing in the filter keeps the selected row and the ■ marker (#75)."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_refilter_"))

from PySide6.QtCore import QItemSelectionModel, Qt
from PySide6.QtWidgets import QApplication

from gui import library_parts
from gui.library_browser import LibraryBrowser
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget


def _e(n):
    return MusicEntry(path=Path(rf"C:\music\Tango{n}.mp3"), title=f"track {n}",
                      dance="TG", bpm=None)


class LibraryListTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.lb = LibraryBrowser()
        self.addCleanup(reap_widget, self.lb)
        self.lb.resize(1000, 400)
        self.lb.show()
        self.lb.set_entries([_e(1), _e(2), _e(3)])
        self.app.processEvents()


class RefilterKeepsTest(LibraryListTest):

    def selected(self):
        return {str(self.lb.row_path(i.row()))
                for i in self.lb.table.selectionModel().selectedRows()}

    def test_the_selected_row_survives_a_narrower_filter(self):
        row = next(r for r in range(3) if "track 2" in self.lb.table.item(r, 3).text())
        self.lb.table.selectRow(row)
        self.lb.filter_edit.setText("track")      # still matches all three
        self.lb._refilter()
        self.app.processEvents()
        self.assertEqual(self.selected(), {str(_e(2).path)})

    def test_a_row_filtered_out_is_simply_gone(self):
        self.lb.table.selectRow(0)
        self.lb.filter_edit.setText("zzz")
        self.lb._refilter()
        self.app.processEvents()
        self.assertEqual(self.selected(), set())


class ShownSelectedRowsTest(LibraryListTest):
    """The rows a right-click and a drag take: 2 s for 50,000 selected titles
    when an index was made for each of their cells."""

    def test_they_come_without_an_index_per_cell(self):
        table = self.lb.table
        table.selectAll()
        with mock.patch.object(type(table), "selectedIndexes",
                               side_effect=AssertionError("an index per cell")), \
                mock.patch.object(library_parts, "QDrag") as drag, \
                mock.patch.object(self.lb, "_edit_tags") as edit:
            table.startDrag(Qt.DropAction.CopyAction)
            self.lb._edit_selected_tags()
        mime = drag.return_value.setMimeData.call_args.args[0]
        self.assertEqual(len(mime.urls()), 3)
        edit.assert_called_once_with({str(_e(n).path) for n in (1, 2, 3)})

    def test_a_row_the_filter_hid_is_left_out(self):
        table = self.lb.table
        table.selectAll()
        table.setRowHidden(1, True)
        self.assertEqual(table.shown_selected_rows(), [0, 2])

    def test_rows_picked_apart_come_top_to_bottom(self):
        model, table = self.lb.table.selectionModel(), self.lb.table
        for row in (2, 0):
            model.select(table.model().index(row, 3),
                         QItemSelectionModel.SelectionFlag.Select
                         | QItemSelectionModel.SelectionFlag.Rows)
        self.assertEqual(table.shown_selected_rows(), [0, 2])


if __name__ == "__main__":
    unittest.main()
