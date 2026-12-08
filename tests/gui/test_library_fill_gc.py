#!/usr/bin/env python3
"""📚 The library fill holds the cyclic GC off inside a step and gives back
the state it found, not "on".

Run:  py -m unittest tests.gui.test_library_fill_gc -v
"""
import gc
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_fill_gc_"))

from PySide6.QtWidgets import QApplication

from gui.library_browser import LibraryBrowser
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget


def _entries(n=5):
    return [MusicEntry(path=Path(rf"C:\music\Song{i:02d}.mp3"), title=f"Song {i:02d}",
                       dance="LW", bpm=29) for i in range(n)]


class LibraryFillGcTest(unittest.TestCase):
    """Review 2026-12-03 (library_fill.py `gc.enable()` re-enables a GC that
    someone else had switched off)."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    # ===== Core behavior =====

    def test_a_gc_switched_off_before_the_fill_stays_off(self):
        b = LibraryBrowser()
        self.addCleanup(reap_widget, b)
        gc.disable()
        self.addCleanup(gc.enable)
        b.set_entries(_entries())
        self.app.processEvents()
        self.assertEqual(b.table.rowCount(), 5)
        self.assertFalse(gc.isenabled())

    def test_a_gc_that_was_on_is_on_again_after_the_fill(self):
        b = LibraryBrowser()
        self.addCleanup(reap_widget, b)
        self.assertTrue(gc.isenabled())
        b.set_entries(_entries())
        self.app.processEvents()
        self.assertTrue(gc.isenabled())


if __name__ == "__main__":
    unittest.main(verbosity=2)
