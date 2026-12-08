"""🔢 The "Nb." caption ends in the line every column caption has on its right.

Run:  py -m unittest tests.gui.table.test_number_gutter_caption -v

Marcel, 2026-12-02: "make sure playlist and lib also have the sepeator icon
between it and next column". The caption is a label laid over the corner
button, which draws no separator, so "Nb." ran straight into the first
column's caption. Both the playlist and the library build their Nb. column
from NumberGutter, so the library's table here stands for both.
"""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from gui.library_parts import LibTable
from gui.table.number_gutter import NumberGutter
from tests.qt_test_support import reap_widget


class NumberCaptionTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def gutter(self):
        table = LibTable(5, 3)
        self.addCleanup(reap_widget, table)
        gutter = NumberGutter(table, lambda row: str(row + 1), lambda: 5, lambda: None)
        table.gutter = gutter
        table.resize(400, 200)
        table.show()
        gutter.set_shown(True)
        self.app.processEvents()
        return gutter

    # ===== Acceptance criteria =====

    def test_the_caption_ends_in_the_same_separator_as_a_column_caption(self):
        gutter = self.gutter()
        header = gutter.table.horizontalHeader()
        middle = header.height() // 2
        columns = header.grab().toImage()
        column_edge = columns.pixelColor(header.sectionSize(0) - 1, middle)
        caption = gutter.label.grab().toImage()
        caption_edge = caption.pixelColor(caption.width() - 1, middle)
        caption_inside = caption.pixelColor(caption.width() // 2, 2)
        self.assertNotEqual(column_edge.name(), caption_inside.name(),
                            "the style draws no separator to compare with")
        self.assertEqual(caption_edge.name(), column_edge.name())

    # ===== Core behavior =====

    def test_the_line_sits_on_the_gutters_edge(self):
        gutter = self.gutter()
        self.assertEqual(gutter.label.width(), gutter.table.verticalHeader().width())


if __name__ == "__main__":
    unittest.main()
