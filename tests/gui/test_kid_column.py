"""🧒 A Kids column in the library and in the decks: whether a title is fine
for kids, by the lyrics analysis or by the operator's own flag.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.test_kid_column -v

Marcel 2026-12-01: "i still miss in the library a column where the flag if
kids safe is visible, same option for playlist", hidden by default. The deck
gets it at 15 in front of ↺ (which moves to 16), the library last at 19.
"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_kidcol_"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from gui.common import DEFAULT_HIDDEN_COLUMNS
from gui.dialogs import migrate_column_settings
from gui.library_browser import LibraryBrowser
from gui.library_columns import LIB_COL_KIDS, LIB_COL_YEAR
from gui.table.playlist_table import PlaylistTable
from planner.lyrics import store
from planner.lyrics.kids import KID_COLUMN
from planner.models import MusicEntry, RoundConfig
from shared.columns import COL_KIDS, COL_PLAYS, COL_REGEN, N_COLS
from tests.db_support import use_scratch_db
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])

RUDE = Path(r"C:\music\Rude.mp3")
FINE = Path(r"C:\music\Fine.mp3")
UNHEARD = Path(r"C:\music\Unheard.mp3")


def _entry(path: Path) -> MusicEntry:
    return MusicEntry(path=path, title=path.stem, dance="LW", bpm=29)


class _Marks(unittest.TestCase):
    """Rude flagged by the analysis, Fine heard and clean, Unheard never analysed."""

    def setUp(self):
        folder = Path(tempfile.mkdtemp(prefix="dp_kidcol_db_"))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        use_scratch_db(self, folder / "scratch.db")
        store.put("fpRude", store.Lyrics(text="x", derived={"kid_unsuitable": True}))
        store.put("fpFine", store.Lyrics(text="la", derived={"kid_unsuitable": None}))
        KID_COLUMN.install({RUDE: "fpRude", FINE: "fpFine", UNHEARD: "fpUnheard"}.get)
        self.addCleanup(KID_COLUMN.install, None)


class LibraryKidColumnTest(_Marks):

    def setUp(self):
        super().setUp()
        self.browser = LibraryBrowser()
        self.addCleanup(reap_widget, self.browser)
        self.browser.set_entries([_entry(RUDE), _entry(FINE), _entry(UNHEARD)])
        app.processEvents()

    def marks(self) -> dict[str, str]:
        t = self.browser.table
        return {t.item(r, 3).text(): t.item(r, LIB_COL_KIDS).text()
                for r in range(t.rowCount())}

    # ===== Acceptance criteria =====
    def test_the_column_shows_the_flag(self):
        self.assertEqual(self.marks(), {"Rude": "🚫", "Fine": "✅", "Unheard": ""})

    def test_it_starts_hidden(self):
        self.assertIn(LIB_COL_KIDS, self.browser.hidden_columns())

    def test_a_flag_set_by_hand_shows_once_the_marks_are_refreshed(self):
        store.set_kid_override("fpUnheard", True)
        self.browser.refresh_kid_marks(KID_COLUMN.reload())
        self.assertEqual(self.marks()["Unheard"], "🚫 ✋")

    # ===== Core behavior =====
    def test_it_comes_last_after_year(self):
        self.assertEqual((LIB_COL_YEAR, LIB_COL_KIDS), (18, 19))   # saved layouts index by number
        self.assertEqual(self.browser.table.columnCount(), 20)
        self.assertEqual(self.browser.table.horizontalHeaderItem(LIB_COL_KIDS).text(), "Kids")

    def test_it_sorts_by_the_mark(self):
        self.browser.table.sortByColumn(LIB_COL_KIDS, Qt.SortOrder.AscendingOrder)
        app.processEvents()
        t = self.browser.table
        self.assertEqual([t.item(r, LIB_COL_KIDS).text() for r in range(3)], ["", "✅", "🚫"])


class DeckKidColumnTest(_Marks):

    def setUp(self):
        super().setUp()
        self.table = PlaylistTable()
        self.addCleanup(reap_widget, self.table)
        self.entries = [_entry(RUDE), _entry(FINE)]
        self.entries[1].dance = "TG"
        self.table.load({"Final": [self.entries]}, ["LW", "TG"],
                        [RoundConfig(name="Final", heats=1, tier="final")], "S",
                        play_cb=lambda *_: None, suggester=None,
                        use_timbre=False, style="Standard")

    def mark(self, entry) -> str:
        row = next(r for r, m in enumerate(self.table.row_meta) if m and m.entry is entry)
        return self.table.item(row, COL_KIDS).text()

    # ===== Acceptance criteria =====
    def test_the_column_shows_the_flag(self):
        self.assertEqual([self.mark(e) for e in self.entries], ["🚫", "✅"])

    def test_it_starts_hidden_in_every_kind_of_list(self):
        for kind, hidden in DEFAULT_HIDDEN_COLUMNS.items():
            self.assertIn(COL_KIDS, hidden, kind)

    def test_a_flag_set_by_hand_shows_once_the_marks_are_refreshed(self):
        store.set_kid_override("fpRude", False)
        KID_COLUMN.reload()
        self.table.refresh_kid_marks()
        self.assertEqual(self.mark(self.entries[0]), "✅ ✋")

    # ===== Core behavior =====
    def test_it_sits_between_plays_and_regen(self):
        self.assertEqual((COL_PLAYS, COL_KIDS, COL_REGEN, N_COLS), (14, 15, 16, 17))
        self.assertEqual(self.table.horizontalHeaderItem(COL_KIDS).text(), "Kids")
        self.assertEqual(self.table.horizontalHeaderItem(COL_REGEN).text(), "↺")


class KidColumnMigrationTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_saved_layout_gets_the_column_hidden_and_regen_moves_up(self):
        s = {"columns_version": 11,
             "hidden_columns": {"playlist": [1, 15]},
             "column_widths": {"playlist": {"15": 30, "14": 50}},
             "column_order": {"playlist": list(range(16))},
             "library_hidden_columns": [8],
             "library_columns": list(range(19))}
        migrate_column_settings(s)
        self.assertEqual(s["hidden_columns"]["playlist"], [1, 15, 16])
        self.assertEqual(s["column_widths"]["playlist"], {"16": 30, "14": 50})
        self.assertEqual(s["column_order"]["playlist"], list(range(17)))
        self.assertEqual(s["library_hidden_columns"], [8, 19])
        self.assertEqual(s["library_columns"], list(range(20)))


class KidColumnWindowLifetimeTest(unittest.TestCase):
    """The window hands KID_COLUMN its fingerprint lookup; the lookup reads
    the window's cache at each call. A window that is gone must take it back:
    a test that had swapped in a stub cache left every later deck in the
    process asking that stub (AttributeError: no recorded_fingerprint), and
    whether a test failed depended on what ran before it."""

    @classmethod
    def setUpClass(cls):
        from tests.qt_test_support import stub_window_startup
        cls.gui = stub_window_startup(cls)

    def test_a_destroyed_window_leaves_no_lookup_behind(self):
        win = self.gui.MainWindow()
        self.assertIsNotNone(KID_COLUMN.fp_of, "the window installed no lookup")
        reap_widget(win)
        self.assertIsNone(KID_COLUMN.fp_of)
        self.assertEqual(KID_COLUMN.mark(RUDE), "")

    def test_a_window_built_later_keeps_its_own_lookup(self):
        first = self.gui.MainWindow()
        second = self.gui.MainWindow()
        self.addCleanup(reap_widget, second)
        theirs = KID_COLUMN.fp_of
        reap_widget(first)
        self.assertIs(KID_COLUMN.fp_of, theirs,
                      "the old window took the newer one's lookup with it")


if __name__ == "__main__":
    unittest.main()
