"""🏷 Ctrl+T edits the tags of the library's selected titles, as in the decks.

Run:  py -m unittest tests.gui.test_library_tags_key -v

Marcel, 2026-12-02: "edit tags has non shurtcur?". The decks' menu says
"🏷 Edit tags… Ctrl+T" and the key works there; the library's menu named no
key and the library table did not know one.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_lib_tags_key_"))

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMenu

from gui import library_rows
from gui.library_browser import LibraryBrowser
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget


def _entries():
    return [MusicEntry(path=Path(rf"C:\music\Song{i}.mp3"), title=f"Song {i}", dance="LW", bpm=29)
            for i in range(5)]


class LibraryTagsKeyTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.b = LibraryBrowser()
        self.addCleanup(reap_widget, self.b)
        # QTest.keyClick with Ctrl leaves QApplication.keyboardModifiers() at
        # Ctrl; a later test's selection then acts as a Ctrl-click.
        self.addCleanup(QTest.keyRelease, self.b.table, Qt.Key.Key_Control)
        self.b.resize(900, 300)
        self.b.show()
        self.b.set_entries(_entries())
        self.app.processEvents()
        self.edited = []
        self.b._edit_tags = lambda paths, focus=None: self.edited.append(sorted(paths))

    def path(self, row):
        return str(self.b.row_path(row))

    def menu_texts(self, row):
        texts = []

        class _Menu(QMenu):
            def exec(self, *_args):
                texts.extend(a.text() for a in self.actions())

        b = self.b

        class _Event:
            def pos(self):
                return QPoint(5, b.table.rowViewportPosition(row) + 2)

            def globalPos(self):
                return QPoint(0, 0)

        with mock.patch.object(library_rows, "QMenu", _Menu):
            b._on_context_menu(_Event())
        return texts

    # ===== Acceptance criteria =====

    def test_ctrl_t_edits_the_selected_titles(self):
        t = self.b.table
        t.selectRow(1)
        t.selectionModel().select(
            t.model().index(3, 0), t.selectionModel().SelectionFlag.Select
            | t.selectionModel().SelectionFlag.Rows)
        QTest.keyClick(t, Qt.Key.Key_T, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.edited, [sorted([self.path(1), self.path(3)])])

    def test_the_menu_names_the_key(self):
        self.b.table.selectRow(2)
        texts = self.menu_texts(2)
        self.assertIn("🏷  Edit tags…\tCtrl+T", texts)

    # ===== Coverage and null checks =====

    def test_ctrl_t_with_nothing_selected_does_nothing(self):
        self.b.table.clearSelection()
        QTest.keyClick(self.b.table, Qt.Key.Key_T, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.edited, [])


if __name__ == "__main__":
    unittest.main()
