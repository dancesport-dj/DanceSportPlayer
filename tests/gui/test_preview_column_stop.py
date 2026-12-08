"""⏹ A stop resets the ■ marker of the preview column without a row walk.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.test_preview_column_stop -v

Every preview stop reset the marker by asking for item(row, 0) of every
library row (REVIEW 2026-12-07): 0.14 s over 54 000 rows on the GUI thread.
"""
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QTableWidget, QTableWidgetItem

from gui.library_parts import PreviewColumnMixin

app = QApplication.instance() or QApplication([])

ROWS = 500


class _PreviewHost(PreviewColumnMixin):
    def __init__(self):
        self.table = QTableWidget(ROWS, 2)
        for r in range(ROWS):
            self.table.setItem(r, 0, QTableWidgetItem("▶"))


class PlaybackStoppedTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_playing_marker_is_reset_without_a_walk_over_every_row(self):
        host = _PreviewHost()
        host.table.item(321, 0).setText("■")

        with mock.patch.object(host.table, "item", wraps=host.table.item) as item:
            host.on_playback_stopped()

        self.assertEqual(host.table.item(321, 0).text(), "▶")
        self.assertLess(item.call_count, 10)

    # ===== Core behavior =====

    def test_every_marked_row_is_reset(self):
        host = _PreviewHost()
        for r in (0, 7, ROWS - 1):
            host.table.item(r, 0).setText("■")

        host.on_playback_stopped()

        self.assertEqual([r for r in range(ROWS) if host.table.item(r, 0).text() != "▶"], [])

    # ===== Coverage and null checks =====

    def test_an_empty_table_is_left_alone(self):
        host = _PreviewHost()
        host.table.setRowCount(0)

        host.on_playback_stopped()

        self.assertEqual(host.table.rowCount(), 0)


if __name__ == "__main__":
    unittest.main()
