#!/usr/bin/env python3
"""📐 The window layout lives in gui_settings.json, under `window_layout`.

Run:  py -m unittest tests.gui.test_layout_store -v

Until 2026-12-21 the layout (window size, every divider, the 🎛 dock) was a
QSettings store: the registry on Windows, a plist on a Mac, out of sight of
the settings file. Now it is a key of the settings file, every divider kept
as its pane sizes in pixels. A layout found only in the old store is taken
over once, so the first start after the move opens as the last one closed.
"""

import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_layout_store_"))

from PySide6.QtCore import QByteArray, QDataStream
from PySide6.QtWidgets import QApplication, QSplitter, QWidget

import dancesport_gui as gui
from gui.window import layout_store
from gui.window.layout_store import (
    LAYOUT_KEY,
    adopt_legacy_layout,
    legacy_layout_settings,
)
from planner.event.venue_pack import PACK_KEYS
from shared.stores import read_settings
from tests.qt_test_support import forget_saved_layout, reap_widget

app = QApplication.instance() or QApplication(sys.argv)


def splitter_state(sizes):
    split = QSplitter()
    for _ in sizes:
        split.addWidget(QWidget())
    split.setSizes(list(sizes))
    return split.saveState()


class LayoutStoreTest(unittest.TestCase):

    def setUp(self):
        legacy = legacy_layout_settings()
        legacy.clear()
        legacy.sync()
        self.addCleanup(legacy.clear)
        forget_saved_layout()

    def open_window(self, settings):
        with mock.patch.object(gui, "load_settings", lambda *a, **kw: settings):
            win = gui.MainWindow()
        win.loading_dlg.accept()
        self.addCleanup(reap_widget, win)
        win.resize(1500, 900)
        win.show()
        app.processEvents()
        return win

    # ===== Acceptance criteria =====

    def test_the_layout_is_saved_into_the_settings_file(self):
        win = self.open_window({"app_mode": "both"})
        win.main_splitter.setSizes([400, 1100])
        win._save_layout()
        layout = read_settings()[LAYOUT_KEY]
        self.assertEqual(layout["splitters"]["main"], win.main_splitter.sizes())
        self.assertIn("geometry", layout)
        self.assertIn("dock_state", layout)

    def test_the_dividers_are_plain_pixel_sizes(self):
        win = self.open_window({"app_mode": "both"})
        win._save_layout()
        for sizes in read_settings()[LAYOUT_KEY]["splitters"].values():
            self.assertTrue(all(isinstance(x, int) for x in sizes))

    def test_a_saved_divider_comes_back(self):
        win = self.open_window({"app_mode": "both",
                                LAYOUT_KEY: {"splitters": {"main": [420, 1080]}}})
        self.assertEqual(win.main_splitter.sizes()[0], 420)

    def test_the_old_store_is_taken_over_on_the_first_start(self):
        legacy = legacy_layout_settings()
        legacy.setValue("split/main", splitter_state((380, 1120)))
        legacy.setValue("layout/deck_count", 2)
        legacy.sync()
        layout = adopt_legacy_layout({})
        self.assertEqual(layout["splitters"]["main"], [380, 1120])
        self.assertEqual(int(layout["deck_count"]), 2)

    def test_the_old_sizes_are_read_from_a_copy_of_their_own(self):
        """The stream read from bytes Python had already freed. On Linux the
        number of panes came out as garbage and the process ran out of memory
        (CI, 2026-12-24)."""
        reused = []

        class Stream(QDataStream):
            def readInt32(self):
                reused.extend(QByteArray(b"\x7f" * 24) for _ in range(50))
                return super().readInt32()

        with mock.patch.object(layout_store, "QDataStream", Stream):
            read = [layout_store.saved_splitter_sizes(splitter_state((380, 1120)))
                    for _ in range(50)]
        self.assertEqual(read, [[380, 1120]] * 50)

    # ===== Core behavior =====

    def test_the_old_store_is_read_only_while_the_file_has_no_layout(self):
        legacy = legacy_layout_settings()
        legacy.setValue("split/main", splitter_state((380, 1120)))
        legacy.sync()
        settings = {LAYOUT_KEY: {}}
        self.assertEqual(adopt_legacy_layout(settings), {})

    def test_an_empty_old_store_is_marked_as_taken_over(self):
        settings = {}
        adopt_legacy_layout(settings)
        self.assertEqual(settings[LAYOUT_KEY], {})

    def test_the_layout_never_travels_in_a_venue_pack(self):
        self.assertNotIn(LAYOUT_KEY, PACK_KEYS)


if __name__ == "__main__":
    unittest.main()
