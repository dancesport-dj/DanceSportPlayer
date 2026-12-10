"""🔁 The library comes back as it was left: filters, sort, folder, selection.

Run:  py -m unittest tests.gui.test_library_view_state -v

Marcel, 2026-12-02: "can you also save in state library filter state and
selected element?". Asked whether the 🌐 whole library comes back too: no,
"Filters only" — the app starts on the normal library as before.

The settings are applied before the library has loaded its titles, so the
selected title and the 📁 folder wait for them, and a state saved in between
still names them.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_lib_view_state_"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QToolButton

from gui.library_browser import LibraryBrowser
from gui.library_folders import path_key
from tests.qt_test_support import reap_widget

BPM = 4


def _entries():
    out = []
    for i in range(30):
        dance = "LW" if i % 2 else "TG"
        folder = "Waltz" if dance == "LW" else "Tango"
        out.append(_entry(f"/music/{folder}/Song{i:02d}.mp3", f"Song {i:02d}", dance, 20 + i))
    return out


def _entry(path, title, dance, bpm):
    from planner.models import MusicEntry
    return MusicEntry(path=Path(path), title=title, dance=dance, bpm=bpm)


class LibraryViewStateTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def browser(self, entries=None):
        b = LibraryBrowser()
        self.addCleanup(reap_widget, b)
        b.resize(1000, 400)
        b.show()
        if entries is not None:
            b.set_entries(entries)
        self.app.processEvents()
        return b

    def select(self, b, title):
        row = next(r for r in range(b.table.rowCount())
                   if not b.table.isRowHidden(r) and b.table.item(r, 3).text() == title)
        b.table.selectRow(row)
        return str(b.row_path(row))

    def selected_paths(self, b):
        return sorted(str(b.row_path(i.row())) for i in b.table.selectionModel().selectedRows())

    def shown_titles(self, b):
        t = b.table
        return [t.item(r, 3).text() for r in range(t.rowCount()) if not t.isRowHidden(r)]

    def left_filtered(self):
        """A browser left with a filter on every kind of control, a sort and a selection."""
        entries = _entries()
        b = self.browser(entries)
        b.filter_edit.setText("song 1")
        b.filter_timer.stop()
        b.dance_combo.setCurrentIndex(b.dance_combo.findData("LW"))
        b.lyrics_btn.setChecked(True)
        b.table.horizontalHeader().setSortIndicator(BPM, Qt.SortOrder.DescendingOrder)
        self.app.processEvents()
        path = self.select(b, "Song 13")
        return entries, b, path

    # ===== Acceptance criteria =====

    def test_a_new_start_shows_the_same_filters_order_and_selection(self):
        entries, before, path = self.left_filtered()
        state = before.view_state()
        after = self.browser()
        after.apply_view_state(state)
        after.set_entries(entries)
        self.app.processEvents()
        self.assertEqual(after.filter_edit.text(), "song 1")
        self.assertEqual(after.dance_combo.currentData(), "LW")
        self.assertTrue(after.lyrics_btn.isChecked())
        hh = after.table.horizontalHeader()
        self.assertEqual((hh.sortIndicatorSection(), hh.sortIndicatorOrder()),
                         (BPM, Qt.SortOrder.DescendingOrder))
        self.assertEqual(self.shown_titles(after), self.shown_titles(before))
        self.assertEqual(self.selected_paths(after), [path])

    def test_the_whole_state_comes_back_unchanged(self):
        _entries_, before, _path = self.left_filtered()
        state = before.view_state()
        after = self.browser(_entries())
        after.apply_view_state(state)
        self.app.processEvents()
        self.assertEqual(after.view_state(), state)

    # ===== Core behavior =====

    def test_a_restored_search_text_shows_the_clear_button(self):
        """Marcel, 2026-12-09: after a restart with a saved search text the
        little ✖ in the search field was missing. Qt shows it from the field's
        own textChanged, so a restore with blocked signals left it hidden."""
        b = self.browser(_entries())
        b.apply_view_state({"text": "song 1"})
        self.app.processEvents()
        clear = b.filter_edit.findChild(QToolButton)
        assert clear is not None
        self.assertTrue(clear.isVisible())

    def test_the_selected_title_waits_for_the_library_and_is_scrolled_to(self):
        entries = _entries()
        path = str(entries[29].path)
        b = self.browser()
        b.resize(1000, 150)   # a few rows: the last title is out of view
        b.apply_view_state({"selected": [path]})
        b.set_entries(entries)
        self.app.processEvents()
        self.assertEqual(self.selected_paths(b), [path])
        row = b.table.selectionModel().selectedRows()[0].row()
        self.assertTrue(b.table.viewport().rect().intersects(
            b.table.visualRect(b.table.model().index(row, 3))), "selected but out of view")

    def test_a_state_saved_before_the_library_loaded_still_names_the_title(self):
        path = str(_entries()[3].path)
        b = self.browser()
        b.apply_view_state({"selected": [path]})
        self.assertEqual(b.view_state()["selected"], [path])

    def test_the_folder_waits_for_the_folder_tree(self):
        entries = _entries()
        waltz = path_key(entries[1].path.parent)
        b = self.browser()
        b.set_folder_view(True)
        b.apply_view_state({"folder": waltz})
        self.assertEqual(b.view_state()["folder"], waltz)
        b.set_entries(entries)
        self.app.processEvents()
        self.assertEqual(b.folders.folder(), waltz)
        shown = self.shown_titles(b)
        self.assertEqual(len(shown), 15)   # the odd ones are the waltzes
        self.assertTrue(all(int(t.split()[1]) % 2 for t in shown))

    def test_a_restored_unplanned_filter_asks_for_the_planned_titles(self):
        b = self.browser()
        asked = []
        b.unplannedToggled.connect(asked.append)
        b.apply_view_state({"unplanned": True})
        self.assertTrue(b.unplanned_chk.isChecked())
        self.assertEqual(asked, [True])

    def test_a_change_is_reported_once_after_a_pause(self):
        b = self.browser(_entries())
        seen = []
        b.viewStateChanged.connect(seen.append)
        b.dance_combo.setCurrentIndex(b.dance_combo.findData("TG"))
        b.class_only_chk.setChecked(True)
        self.assertEqual(seen, [])
        b.state_timer.timeout.emit()   # the debounce, without waiting for it
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0]["dance"], "TG")
        self.assertTrue(seen[0]["class_only"])

    def test_selecting_a_title_is_reported(self):
        b = self.browser(_entries())
        seen = []
        b.viewStateChanged.connect(seen.append)
        path = self.select(b, "Song 05")
        b.state_timer.timeout.emit()
        self.assertEqual(seen[-1]["selected"], [path])

    def test_an_unchanged_view_is_not_reported_again(self):
        """P10: every refilter and selection change restarts the debounce, and
        each report rewrote the settings file with the same state."""
        b = self.browser(_entries())
        seen = []
        b.viewStateChanged.connect(seen.append)
        self.select(b, "Song 05")
        b.state_timer.timeout.emit()
        b.state_timer.timeout.emit()
        self.assertEqual(len(seen), 1)

    def test_a_huge_selection_is_not_saved_title_by_title(self):
        """P10: Ctrl+A over the whole library sorted and saved 54 000 paths
        on every change; above the limit the selection is left out."""
        from gui import library_view_state
        b = self.browser(_entries())
        with mock.patch.object(library_view_state, "SELECTED_MAX", 5):
            b.table.selectAll()
            self.assertEqual(b.view_state()["selected"], [])
            self.select(b, "Song 05")
            self.assertEqual(len(b.view_state()["selected"]), 1)

    # ===== Coverage and null checks =====

    def test_a_garbled_state_changes_nothing(self):
        b = self.browser(_entries())
        empty = b.view_state()
        for junk in (None, "x", 3, [], {"dance": 5, "classes": "D", "kids": 7, "sort": "y",
                                         "selected": 3, "text": ["a"], "folder": {},
                                         "unplanned": "yes"},
                     {"sort": [99, "desc"]}, {"sort": ["a", "b"]}, {"dance": "nope"}):
            b.apply_view_state(junk)
        self.assertEqual(b.view_state(), empty)


if __name__ == "__main__":
    unittest.main()
