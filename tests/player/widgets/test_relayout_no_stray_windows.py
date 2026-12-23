#!/usr/bin/env python3
"""A card, panel or group that lays itself out anew shows no stray window.

Run:  py -m unittest tests.player.widgets.test_relayout_no_stray_windows -v

Each builds a fresh body and drops the old one. A body laid into a widget on
screen is shown by Qt in the next event round; dropped before that (two new
layouts in one resize), it came up as a window of its own, and the main
window lost the keyboard.
"""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QObject
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QWidget

from player.widgets.panel_parts import Rows
from player.widgets.play_mode_panel import PlayModePanel
from player.widgets.player import BigPlayerWidget
from tests.qt_test_support import reap_widget


class WindowShows(QObject):
    """The size of every top-level widget that is shown."""

    def __init__(self):
        super().__init__()
        self.shown = []

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Show and isinstance(obj, QWidget) and obj.isWindow():
            self.shown.append((type(obj).__name__, obj.size().toTuple()))
        return False


class RelayoutTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def windows_while(self, widget, act) -> list:
        """The windows that come up when `act` runs twice on `widget` shown."""
        self.addCleanup(reap_widget, widget)
        widget.show()
        QTest.qWait(10)
        spy = WindowShows()
        self.app.installEventFilter(spy)
        self.addCleanup(self.app.removeEventFilter, spy)
        act()
        act()
        QTest.qWait(10)
        return spy.shown

    def test_the_player_card(self):
        card = BigPlayerWidget(QMediaPlayer())
        self.assertEqual(self.windows_while(card, card._relayout), [])

    def test_the_play_panel(self):
        panel = PlayModePanel({})
        self.assertEqual(self.windows_while(panel, panel._relayout), [])

    def test_a_group_of_rows(self):
        group = Rows()
        self.assertEqual(
            self.windows_while(group, lambda: group.add(QLabel("a row"))), [])


if __name__ == "__main__":
    unittest.main()
