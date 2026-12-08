#!/usr/bin/env python3
"""⇅ Swap these two titles on a playlist deck and a running order.

Run:  py -m unittest tests.gui.table.test_deck_swap -v

"in playlist i miss the context menu option to switch two selected items, for
example two jives" (Marcel, 2026-12-04). The party and Eintanzen lists had it
(tests.gui.table.test_party_swap); a tournament deck could only swap by a drag.
On a deck the two titles change slots, as the drag does: same dance only, a
↳ backup row is no slot. On a running order the two keep their rounds' strips:
a waltz from the first round swapped with one from the final takes the final's
name along, so no strip tears open.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_deck_swap_"))

from PySide6.QtCore import QEvent, QItemSelectionModel, Qt
from PySide6.QtGui import QKeyEvent

from shared import ask
from tests.gui.table.test_table_dnd import _Base, _e, app


class DeckSwapTest(_Base):

    def setUp(self):
        # A modal box would block the offscreen run: every one is a mock here.
        self.warn = self.patch(ask, "warn")
        self.inform = self.patch(ask, "inform")

    def select(self, t, *titles):
        t.clearSelection()
        flags = (QItemSelectionModel.SelectionFlag.Select
                 | QItemSelectionModel.SelectionFlag.Rows)
        for title in titles:
            t.selectionModel().select(t.model().index(self.row_of(t, title), 0), flags)

    def grid_titles(self, t):
        return {name: [[e.title if e else None for e in heat] for heat in heats]
                for name, heats in t.playlist.items()}

    def running_order(self):
        t = self.table()
        t.load_player_list([_e("LW", 1), _e("TG", 2), _e("LW", 3), _e("TG", 4)],
                           "🏁 Order", lambda *a: None, None,
                           sections={r"C:\music\LW1.mp3": "Vorrunde",
                                     r"C:\music\TG2.mp3": "Vorrunde",
                                     r"C:\music\LW3.mp3": "Finale",
                                     r"C:\music\TG4.mp3": "Finale"})
        return t

    def rounds(self, t):
        return [t.round_at(r) for r in t.row_meta.song_rows()]

    def titles(self, t):
        return [t.row_meta[r].entry.title for r in t.row_meta.song_rows()]

    # ===== Acceptance criteria =====

    def test_two_titles_of_one_dance_on_a_deck_change_slots(self):
        t = self.deck()
        self.select(t, "LW 1", "LW 3")
        t._swap_selected()
        app.processEvents()
        self.assertEqual(self.grid_titles(t), {"Vorrunde": [["LW 3", "TG 2"]],
                                               "Finale": [["LW 1", "TG 4"]]})

    def test_the_deck_menu_offers_the_swap(self):
        t = self.deck()
        self.select(t, "LW 1", "LW 3")
        self.assertTrue(t._two_songs_selected())

    def test_a_running_order_swaps_and_keeps_its_strips(self):
        t = self.running_order()
        before = self.rounds(t)
        self.select(t, "LW 1", "LW 3")
        t._swap_selected()
        app.processEvents()
        self.assertEqual(self.titles(t), ["LW 3", "TG 2", "LW 1", "TG 4"])
        self.assertEqual(self.rounds(t), before)

    # ===== Core behavior =====

    def test_alt_s_swaps_on_a_deck(self):
        t = self.deck()
        self.select(t, "LW 1", "LW 3")
        t.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_S,
                                  Qt.KeyboardModifier.AltModifier))
        app.processEvents()
        self.assertEqual(self.grid_titles(t)["Finale"], [["LW 1", "TG 4"]])

    def test_different_dances_on_a_deck_get_a_warning_and_stay_put(self):
        t = self.deck()
        before = self.grid_titles(t)
        self.select(t, "LW 1", "TG 4")
        t._swap_selected()
        app.processEvents()
        self.warn.assert_called_once()
        self.assertEqual(self.grid_titles(t), before)

    # ===== Coverage and null checks =====

    def test_a_wishlist_offers_no_swap(self):
        t = self.wishlist()
        self.select(t, "LW 1", "TG 2")
        self.assertFalse(t._two_songs_selected())


if __name__ == "__main__":
    unittest.main()
