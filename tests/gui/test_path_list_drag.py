#!/usr/bin/env python3
"""Dragging a title out of a PathListWidget must not offer the real file for a Move,
and must only drop the list item when the drop landed inside the app.

Run:  py -m unittest tests.gui.test_path_list_drag -v
"""

import unittest
from unittest import mock

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication, QListWidgetItem

from gui import drop_widgets
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])

COPY = Qt.DropAction.CopyAction
IGNORE = Qt.DropAction.IgnoreAction


class _FakeDrag:
    """Stands in for QDrag: records the offered actions, answers exec()."""
    result = COPY
    target_obj = object()
    last = None

    def __init__(self, source):
        _FakeDrag.last = self
        self.offered = None

    def setMimeData(self, md):
        self.mime = md

    def exec(self, supported, default=Qt.DropAction.MoveAction):
        self.offered = supported
        return _FakeDrag.result

    def target(self):
        return _FakeDrag.target_obj


class PathListDragTest(unittest.TestCase):

    def setUp(self):
        self.lst = drop_widgets.PathListWidget()
        self.addCleanup(reap_widget, self.lst)
        it = QListWidgetItem("a.mp3")
        it.setToolTip(r"C:\music\a.mp3")
        self.lst.addItem(it)
        it.setSelected(True)
        self.out = []
        self.lst.draggedOut.connect(self.out.append)
        p = mock.patch.object(drop_widgets, "QDrag", _FakeDrag)
        p.start()
        self.addCleanup(p.stop)
        _FakeDrag.result = COPY
        _FakeDrag.target_obj = object()

    def test_the_real_file_is_never_offered_for_a_move(self):
        self.lst.startDrag(Qt.DropAction.MoveAction)
        self.assertFalse(_FakeDrag.last.offered & Qt.DropAction.MoveAction)

    def test_a_cancelled_drag_keeps_the_item(self):
        _FakeDrag.result = IGNORE
        self.lst.startDrag(Qt.DropAction.MoveAction)
        self.assertEqual(self.out, [])

    def test_a_drop_outside_the_app_keeps_the_item(self):
        _FakeDrag.target_obj = None
        self.lst.startDrag(Qt.DropAction.MoveAction)
        self.assertEqual(self.out, [])

    def test_a_drop_inside_the_app_removes_the_item(self):
        self.lst.startDrag(Qt.DropAction.MoveAction)
        self.assertEqual(self.out, [[r"C:\music\a.mp3"]])


class DropOnItsOwnListTest(unittest.TestCase):
    """Review 2026-12-22 GA2: a slipped click on a listed file, dropped on the
    same list or the drop zone beside it, took the file off the list."""

    def setUp(self):
        self.files = drop_widgets.DroppedFilesList()
        self.addCleanup(reap_widget, self.files)
        self.zone = drop_widgets.MultiFileDropZone()
        self.addCleanup(reap_widget, self.zone)
        self.zone.filesDropped.connect(self.files.add_paths)
        self.files.add_paths(["C:/m/a.mp3", "C:/m/b.mp3"])

    def drag_first_onto(self, target):
        """The real startDrag; the drop reaches `target` while exec() runs."""
        self.files.list.item(0).setSelected(True)

        class Drag(_FakeDrag):
            def exec(self, supported, default=Qt.DropAction.MoveAction):
                target.dropEvent(QDropEvent(
                    QPointF(1, 1), supported, self.mime, Qt.MouseButton.LeftButton,
                    Qt.KeyboardModifier.NoModifier))
                return COPY

            def target(self):
                return target

        with mock.patch.object(drop_widgets, "QDrag", Drag):
            self.files.list.startDrag(COPY)
        return self.files.paths()

    def test_the_file_stays_when_dropped_on_its_own_list(self):
        self.assertEqual(self.drag_first_onto(self.files), ["C:/m/a.mp3", "C:/m/b.mp3"])

    def test_the_file_stays_when_dropped_on_the_zone_that_fills_the_list(self):
        self.assertEqual(self.drag_first_onto(self.zone), ["C:/m/a.mp3", "C:/m/b.mp3"])

    def test_another_zone_still_takes_the_file_off_the_list(self):
        self.drag_first_onto(self.files)
        other = drop_widgets.MultiFileDropZone()
        self.addCleanup(reap_widget, other)
        self.files.list.clearSelection()
        self.assertEqual(self.drag_first_onto(other), ["C:/m/b.mp3"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
