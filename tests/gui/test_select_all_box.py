#!/usr/bin/env python3
"""Tests for the ☑ "Select all" tick above a list of ticks.

Run:  py -m unittest tests.gui.test_select_all_box -v
"""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QListWidget, QListWidgetItem

from gui.select_all_box import select_all_box
from tests.qt_test_support import reap_widget

ON, OFF, SOME = Qt.CheckState.Checked, Qt.CheckState.Unchecked, Qt.CheckState.PartiallyChecked


class SelectAllBoxTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def box(self, *ticks):
        lst = QListWidget()
        self.addCleanup(reap_widget, lst)
        for on in ticks:
            item = QListWidgetItem("row")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(ON if on else OFF)
            lst.addItem(item)
        return lst, select_all_box(lst)

    def ticks(self, lst):
        return [lst.item(i).checkState() == ON for i in range(lst.count())]

    # ===== Acceptance criteria =====

    def test_from_some_ticked_clear_all_then_select_all_ticks_every_row(self):
        """Marcel: half selected, then all deselected, then selected again."""
        lst, box = self.box(True, False)
        box.click()                         # some → all
        box.click()                         # all → none
        box.click()                         # none → all
        self.assertEqual(self.ticks(lst), [True, True])
        self.assertEqual(box.checkState(), ON)

    def test_a_click_on_some_ticked_ticks_every_row(self):
        lst, box = self.box(True, False)
        box.click()
        self.assertEqual(self.ticks(lst), [True, True])

    def test_a_click_on_all_ticked_clears_every_row(self):
        lst, box = self.box(True, True)
        box.click()
        self.assertEqual(self.ticks(lst), [False, False])

    # ===== Core behavior =====

    def test_none_ticked_by_hand_then_select_all_ticks_every_row(self):
        lst, box = self.box(True, False)
        lst.item(0).setCheckState(OFF)     # the user clears the last tick
        box.click()
        self.assertEqual(self.ticks(lst), [True, True])

    def test_the_box_follows_the_rows(self):
        lst, box = self.box(False, False)
        self.assertEqual(box.checkState(), OFF)
        lst.item(0).setCheckState(ON)
        self.assertEqual(box.checkState(), SOME)
        lst.item(1).setCheckState(ON)
        self.assertEqual(box.checkState(), ON)


if __name__ == "__main__":
    unittest.main()
