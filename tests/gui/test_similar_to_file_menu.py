#!/usr/bin/env python3
"""🔎 Similar to a file…: the library's right-click menu takes over from the
drop box that sat at the bottom of the Planning panel.

Run:  py -m unittest tests.gui.test_similar_to_file_menu -v

Marcel, 2026-12-12: "we can remove the drop a music file here"; the search
for a file from outside the library moves into a menu entry with a file
picker.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_similar_file_"))

from gui.drop_widgets import DropZone
from gui.window import main_global
from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from tests.qt_test_support import reap_widget, stub_window_startup

MUSIC = Path(tempfile.mkdtemp(prefix="dp_similar_file_music_"))
ENTRY = "🔎  Similar to a file…"


def _entry(name: str) -> MusicEntry:
    path = MUSIC / f"{name}.mp3"
    path.touch()
    return MusicEntry(path=path, title=name, dance="RB", bpm=25)


class SimilarToFileMenuTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.rum = _entry("Rum One (RB 25)")
        lib = MusicLibrary()
        lib.entries.append(self.rum)
        self.win.library.lib = lib
        self.win.lib_browser.set_entries(lib.entries)
        self.searched = []
        self.win._find_similar_for_file = self.searched.append

    def menu_texts(self) -> list[str]:
        """Right-click the library's first row; the menu's entries."""
        from PySide6.QtCore import QPoint
        from PySide6.QtWidgets import QMenu

        from gui import library_rows
        browser = self.win.lib_browser
        seen = []

        class _Menu(QMenu):
            def exec(self, *_args):
                seen.extend(a.text() for a in self.actions())
                return next((a for a in self.actions() if a.text() == ENTRY), None)

        class _Event:
            def pos(self):
                return QPoint(5, browser.table.rowViewportPosition(0) + 2)

            def globalPos(self):
                return QPoint(0, 0)

        with mock.patch.object(library_rows, "QMenu", _Menu):
            browser._on_context_menu(_Event())
        return seen

    # ===== Acceptance criteria =====

    def test_the_planning_panel_has_no_drop_box(self):
        self.assertEqual(self.win.cfg.findChildren(DropZone), [])

    def test_the_menu_entry_searches_the_picked_file(self):
        with mock.patch.object(main_global, "pick_audio_file", return_value="C:/a.mp3"):
            self.assertIn(ENTRY, self.menu_texts())
        self.assertEqual(self.searched, ["C:/a.mp3"])

    # ===== Core behavior =====

    def test_a_cancelled_picker_searches_nothing(self):
        with mock.patch.object(main_global, "pick_audio_file", return_value=""):
            self.menu_texts()
        self.assertEqual(self.searched, [])

    def test_a_player_only_install_has_no_entry(self):
        self.win._settings["app_mode"] = "player"
        self.assertNotIn(ENTRY, self.menu_texts())


if __name__ == "__main__":
    unittest.main()
