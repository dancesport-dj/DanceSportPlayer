"""Loading a wishlist walks its rows once, not once per title it adds.

Run:  py -m unittest tests.gui.table.test_wishlist_load_scan -v

Review (low perf): every title a wishlist load or re-sort added looked
through all rows added before it for a duplicate, so n titles cost n²/2 path
compares. The duplicates are still left out; the check is a set now.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_wish_scan_"))

from PySide6.QtWidgets import QApplication

from gui.decks.running_order import RunningOrder
from gui.table.playlist_table import PlaylistTable
from planner.models import MusicEntry
from shared.columns import COL_TITLE
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])


def _entry(n) -> MusicEntry:
    return MusicEntry(path=Path(f"C:/t/{n}.mp3"), title=f"T{n:02d}", dance="SW", duration=150)


class WishlistLoadScanTest(unittest.TestCase):

    def setUp(self):
        self.table = PlaylistTable()
        self.addCleanup(reap_widget, self.table)

    def walks(self, run) -> int:
        """How often the rows were walked from the top inside `run`."""
        real = RunningOrder.__iter__
        count = []

        def counting(order):
            count.append(1)
            return real(order)
        with mock.patch.object(RunningOrder, "__iter__", counting):
            run()
        return len(count)

    # ===== Acceptance criteria =====

    def test_a_load_does_not_walk_the_rows_per_title(self):
        entries = [_entry(n) for n in range(40)]
        n = self.walks(lambda: self.table.load_wishlist(
            entries, play_cb=lambda *a: None, suggester=None))
        self.assertLess(n, 10)

    def test_a_resort_does_not_walk_the_rows_per_title(self):
        entries = [_entry(n) for n in range(40)]
        self.table.load_wishlist(entries, play_cb=lambda *a: None, suggester=None)
        n = self.walks(lambda: self.table._sort_flat_by_column(COL_TITLE))
        self.assertLess(n, 10)

    # ===== Core behavior =====

    def test_a_duplicate_is_still_left_out(self):
        a, b = _entry(1), _entry(2)
        self.table.load_wishlist([a, b, _entry(1)], play_cb=lambda *a: None, suggester=None)
        self.assertEqual([e.title for e in self.table.row_meta.entries()], ["T01", "T02"])
        self.table.append_entry(_entry(2))
        self.assertEqual(len(self.table.row_meta), 2)

    @unittest.skipUnless(os.name == "nt", "a case variant names the same file on Windows only")
    def test_a_case_variant_of_a_parked_path_is_a_duplicate(self):
        # Marcel, 2026-12-04: "C:\Music\a.mp3" and "c:\music\A.mp3" are one file.
        upper = MusicEntry(path=Path("C:/Music/A.mp3"), title="A", dance="SW", duration=150)
        lower = MusicEntry(path=Path("c:/music/a.mp3"), title="a", dance="SW", duration=150)
        self.table.load_wishlist([upper, lower], play_cb=lambda *a: None, suggester=None)
        self.assertEqual(len(self.table.row_meta), 1)
        self.table.append_entry(lower)
        self.assertEqual(len(self.table.row_meta), 1)


if __name__ == "__main__":
    unittest.main()
