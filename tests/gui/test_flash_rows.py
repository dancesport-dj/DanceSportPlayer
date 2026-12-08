#!/usr/bin/env python3
"""The undo/redo flash tints rows and puts their backgrounds back.

Run:  .venv\\Scripts\\python.exe -m unittest tests.gui.test_flash_rows -v

The restore runs on a timer. A deck closed before it fired left the timer
calling into the deleted table: "Internal C++ object (PlaylistTable) already
deleted", printed out of whatever happened to be running at the time.
"""

import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_flashrows_"))

import shiboken6
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QTableWidgetItem

from gui.table import playlist_table
from gui.table.playlist_table import PlaylistTable
from tests.qt_test_support import reap_widget

FLASH = QColor(255, 236, 160)


class FlashRowsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _table(self):
        t = PlaylistTable()
        self.addCleanup(reap_widget, t)
        t.setRowCount(1)
        item = QTableWidgetItem("Slot")
        item.setBackground(QColor("white"))
        t.setItem(0, 0, item)
        return t

    def test_the_row_is_tinted_and_then_restored(self):
        t = self._table()
        t.flash_rows([0], FLASH, msec=50)
        self.assertEqual(t.item(0, 0).background().color(), FLASH)
        QTest.qWait(150)
        self.assertEqual(t.item(0, 0).background().color(), QColor("white"))

    def test_a_table_deleted_before_the_restore_raises_nothing(self):
        t = self._table()
        t.flash_rows([0], FLASH, msec=50)
        shiboken6.delete(t)
        errors = []
        with mock.patch.object(sys, "excepthook",
                               lambda *exc: errors.append(exc[1])):
            QTest.qWait(150)
        self.assertEqual(errors, [])

    def flash_now(self, t, rows):
        """Flash, and hand back the restore the timer would run later."""
        later = []
        with mock.patch.object(playlist_table.QTimer, "singleShot",
                               lambda _ms, *ctx_fn: later.append(ctx_fn[-1])):
            t.flash_rows(rows, FLASH)
        return later[0]

    def test_a_row_refilled_meanwhile_keeps_its_new_colours(self):
        # Review B12: the restore put the old brushes back by (row, column),
        # over the cells a refill had painted since.
        t = self._table()
        restore = self.flash_now(t, [0])
        fresh = QTableWidgetItem("Slot")
        fresh.setBackground(QColor("red"))
        t.setItem(0, 0, fresh)
        restore()
        self.assertEqual(t.item(0, 0).background().color(), QColor("red"))

    def test_a_row_that_moved_up_is_not_painted_with_the_flashed_one(self):
        t = self._table()
        t.insertRow(0)
        top = QTableWidgetItem("Top")
        top.setBackground(QColor("blue"))
        t.setItem(0, 0, top)
        restore = self.flash_now(t, [0])
        t.removeRow(0)
        restore()
        self.assertEqual(t.item(0, 0).background().color(), QColor("white"))

    def test_a_flashed_row_that_moved_gets_its_colour_back(self):
        t = self._table()
        restore = self.flash_now(t, [0])
        t.insertRow(0)
        restore()
        self.assertEqual(t.item(1, 0).background().color(), QColor("white"))

    def test_an_earlier_flash_ending_leaves_a_later_flash_of_a_refilled_row_alone(self):
        # Two undos inside 2.4 s: the first flash's restore found the second
        # flash's fresh cells by the same (row, column) key and painted them
        # with the first flash's old brushes.
        t = self._table()
        restore_first = self.flash_now(t, [0])
        fresh = QTableWidgetItem("Slot")
        fresh.setBackground(QColor("red"))
        t.setItem(0, 0, fresh)
        restore_second = self.flash_now(t, [0])
        restore_first()
        self.assertEqual(t.item(0, 0).background().color(), FLASH)
        restore_second()
        self.assertEqual(t.item(0, 0).background().color(), QColor("red"))

    def test_a_cell_flashed_twice_gets_its_colour_from_before_both(self):
        t = self._table()
        restore_first = self.flash_now(t, [0])
        restore_second = self.flash_now(t, [0])
        restore_first()
        restore_second()
        self.assertEqual(t.item(0, 0).background().color(), QColor("white"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
