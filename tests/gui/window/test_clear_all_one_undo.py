#!/usr/bin/env python3
"""🧹 Clear all is one ↶ Undo step, and keeps the ⭐ area the way it was set.

Run:  py -m unittest tests.gui.window.test_clear_all_one_undo -v

Every emptied deck used to save the session on its own (its name goes back
to "Playlist N" and a rename saves), so clearing four decks left four undo
steps: one Ctrl+Z brought back one deck. The wishlists' view was written
past `_set_wish_state`, so the ⭐ button kept the old count and a hidden
area came back open.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_clearall_"))

from gui.window import main_persist
from planner.models import MusicEntry, RoundConfig
from tests.qt_test_support import reap_widget, stub_window_startup


def _entry(name: str, dance: str) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\music\{dance}\{name}.mp3"), title=name,
                      dance=dance, bpm=None, popularity=1)


class ClearAllTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_clearall_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)

    def _fill_deck(self, table, name: str):
        table.load({"Final": [[_entry(name, "CC")]]}, ["CC"],
                   [RoundConfig(name="Final", heats=1, tier="final")], "S",
                   play_cb=None, suggester=None, use_timbre=False, style="Latin")
        self.win.set_deck_name(table, name)

    def _fill_wishlist(self, table, name: str):
        table.load_wishlist([_entry(name, "CC")], None, None)

    def _clear(self, picks: dict):
        with mock.patch.object(main_persist, "ask_clear", return_value=picks):
            self.win._clear_all_playlists()

    # ===== Acceptance criteria =====

    def test_clearing_several_decks_is_one_undo_step(self):
        decks = self.win._deckset.decks
        self._fill_deck(decks[0], "Gala A")
        self._fill_deck(decks[1], "Gala B")
        before = self.win.undo_timeline.current
        self._clear({"decks": [0, 1]})
        self.assertEqual((decks[0].rowCount(), decks[1].rowCount()), (0, 0))
        self.assertIs(self.win.undo_timeline.next_undo(), before)

    # ===== Core behavior =====

    def test_a_hidden_wishlist_area_stays_hidden(self):
        self._fill_wishlist(self.win._deckset.wishlists[0], "Wish")
        self.win._set_wish_state(0)
        self._clear({"wishes": [0]})
        self.assertEqual(self.win.wish_state, 0)

    def test_the_star_button_shows_the_shrunk_count(self):
        wishes = self.win._deckset.wishlists
        self._fill_wishlist(wishes[0], "Wish 1")
        self._fill_wishlist(wishes[1], "Wish 2")
        self.win._set_wish_state(2)
        self._clear({"wishes": [1]})
        self.assertEqual(self.win.wish_state, 1)
        self.assertEqual(self.win.dual_wish_btn.property("countText"), "1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
