#!/usr/bin/env python3
"""Tests for ↺ on the ETDS party list: a swap within the list, not a re-roll.

Run:  py -m unittest tests.gui.table.test_party_swap -v

On the party list ↺ swaps the row with a title of the same dance from the end of
the list (planner.generate.warmup.warmup_swap_partner picks which). A per-class Eintanzen
list keeps the library re-roll.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Offscreen BEFORE any QApplication exists, and state files into a temp dir (the
# gui modules resolve those at import time — see test_gui_smoke.py).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pswap_"))

from PySide6.QtCore import QEvent, QItemSelectionModel, QPoint, Qt
from PySide6.QtGui import QContextMenuEvent, QKeyEvent
from PySide6.QtWidgets import QApplication, QDialog, QMenu, QWidget

from gui.table import table_menu
from gui.table.playlist_table import PlaylistTable
from planner.models import MusicEntry
from shared import ask
from shared.columns import COL_REGEN
from tests.qt_test_support import reap_widget

DIR = Path(tempfile.mkdtemp(prefix="dp_pswap_m_"))


def _e(dance, n):
    # A real file: a missing one gets the ❗ tooltip instead of the ↺ one.
    path = DIR / f"{dance}{n}.mp3"
    path.write_bytes(b"x")
    return MusicEntry(path=path, title=f"{dance} {n}", dance=dance, duration=150)


class _Win(QWidget):
    def __init__(self):
        super().__init__()
        self._settings = {"app_mode": "both"}


class _PartyBase(unittest.TestCase):
    """S L S L S | S: LW 4 at the very end is the leftover."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def table(self, style=""):
        win = _Win()
        t = PlaylistTable()
        t.setParent(win)
        t.resize(700, 400)
        self.addCleanup(reap_widget, win)
        entries = [_e("LW", 1), _e("TG", 1), _e("QS", 1),
                   _e("CC", 1), _e("RB", 1), _e("JI", 1),
                   _e("LW", 2), _e("SF", 1), _e("QS", 2),
                   _e("SA", 1), _e("CC", 2), _e("RB", 2),
                   _e("LW", 3), _e("TG", 2), _e("SF", 2),
                   _e("LW", 4), _e("QS", 3)]
        t.load_warmup(entries, "ETDS Party", style, "S", True, lambda _p: None, None)
        return t

    def titles(self, t):
        return [m.entry.title for _r, m in t.row_meta.numbered()]

    def row_of(self, t, title):
        return next(r for r, m in t.row_meta.numbered() if m.entry.title == title)


class PartySwapTest(_PartyBase):
    """↺ on the party list."""

    def test_regen_swaps_with_the_leftover(self):
        t = self.table()
        before = self.titles(t)
        t._regen(self.row_of(t, "LW 1"))
        self.app.processEvents()
        after = self.titles(t)
        self.assertEqual(after[0], "LW 4")
        self.assertEqual(after[15], "LW 1")
        self.assertEqual(after[1:15] + after[16:], before[1:15] + before[16:])
        # The rows are drawn with what they now hold.
        self.assertEqual(t.item(self.row_of(t, "LW 4"), 4).text(), "LW 4")

    def test_regen_again_on_the_row_brings_in_the_bottom_30_percent(self):
        """The leftover did not suit: the second ↺ does not swap the first
        title straight back, the bottom 30% (LW 3 at 12) comes into the pick."""
        t = self.table()
        top = self.row_of(t, "LW 1")
        with mock.patch("planner.generate.warmup.random.choice",
                        side_effect=lambda seq: seq[0]):
            t._regen(top)
            self.app.processEvents()
            self.assertEqual(self.titles(t)[0], "LW 4")
            t._regen(top)
            self.app.processEvents()
        self.assertEqual(self.titles(t)[0], "LW 3")

    def test_the_trail_starts_afresh_when_the_row_changed_otherwise(self):
        t = self.table()
        top = self.row_of(t, "LW 1")
        with mock.patch("planner.generate.warmup.random.choice",
                        side_effect=lambda seq: seq[0]):
            t._regen(top)
            self.app.processEvents()
            t._swap_song_rows(top, self.row_of(t, "LW 2"))   # LW 2 now on top
            self.app.processEvents()
            t._regen(top)
            self.app.processEvents()
        # A fresh trail: the leftover (LW 1 now) comes first again.
        self.assertEqual(self.titles(t)[0], "LW 1")

    def test_playing_row_follows_its_song_at_the_desk(self):
        """At the desk the music on the floor runs on, so the ■ goes with it.
        (A planning preview plays the title swapped in: test_playing_replace.)"""
        t = self.table()
        first = self.row_of(t, "LW 1")
        t.current_play_row = first
        with mock.patch.object(PlaylistTable, "pauses_on_stop", return_value=True), \
                mock.patch.object(PlaylistTable, "sync_play_glyph"):
            t._regen(first)
            self.app.processEvents()
        self.app.processEvents()
        self.assertEqual(t.current_play_row, self.row_of(t, "LW 1"))

    def test_regen_button_says_it_swaps(self):
        t = self.table()
        tip = t.item(self.row_of(t, "LW 1"), COL_REGEN).toolTip()
        self.assertIn("Swap", tip)

    def test_class_warmup_keeps_the_library_reroll(self):
        t = self.table(style="Latin")
        self.assertNotIn("Swap", t.item(self.row_of(t, "LW 1"), COL_REGEN).toolTip())
        with mock.patch.object(t, "_regen_warmup") as reroll:
            t._regen(self.row_of(t, "LW 1"))
        reroll.assert_called_once()


class PartyMenuSwapTest(_PartyBase):
    """The context menu carries what the ↺ button does."""

    def menu(self, t, title, pick=None):
        row = self.row_of(t, title)
        seen = []

        class _Menu(QMenu):
            def exec(self, *_a):
                seen.extend(a.text() for a in self.actions())
                return next((a for a in self.actions() if a.text() == pick), None)

        pos = QPoint(5, t.rowViewportPosition(row) + 2)
        with mock.patch.object(table_menu, "QMenu", _Menu):
            t.contextMenuEvent(QContextMenuEvent(
                QContextMenuEvent.Reason.Mouse, pos, t.mapToGlobal(pos)))
        return seen

    def test_the_party_list_offers_the_swap_with_the_dance_named(self):
        t = self.table()
        texts = self.menu(t, "LW 1")
        self.assertIn("↺  Swap with a Langsamer Walzer from the end of the list", texts)

    def test_choosing_it_swaps_with_the_leftover(self):
        t = self.table()
        before = self.titles(t)
        self.menu(t, "LW 1", pick="↺  Swap with a Langsamer Walzer from the end of the list")
        self.app.processEvents()
        after = self.titles(t)
        self.assertEqual((after[0], after[15]), ("LW 4", "LW 1"))
        self.assertEqual(after[1:15] + after[16:], before[1:15] + before[16:])

    SWAP_LW = "↺  Swap with a Langsamer Walzer from the end of the list"

    def test_a_practice_list_offers_the_swap_with_the_end_too(self):
        """Marcel: the swap with an item at the end of the list, in the
        practice list (a per-class one) as well. Its ↺ button re-rolls from
        the library; the menu carries the swap beside it."""
        t = self.table(style="Latin")
        texts = self.menu(t, "LW 1")
        self.assertIn(self.SWAP_LW, texts)
        self.assertNotIn("↺  Re-roll a replacement", texts)

    def test_choosing_it_on_a_practice_list_swaps_with_the_end(self):
        t = self.table(style="Latin")
        before = self.titles(t)
        self.menu(t, "LW 1", pick=self.SWAP_LW)
        self.app.processEvents()
        after = self.titles(t)
        self.assertEqual((after[0], after[15]), ("LW 4", "LW 1"))
        self.assertEqual(after[1:15] + after[16:], before[1:15] + before[16:])

    def test_its_button_still_re_rolls_from_the_library(self):
        t = self.table(style="Latin")
        with mock.patch.object(t, "_regen_warmup") as reroll:
            t._regen(self.row_of(t, "LW 1"))
        reroll.assert_called_once()


class PromoteSwapTest(_PartyBase):
    """↺ further up in the context menu: swap with a title of the dance further up, picked
    in a window that lists them (Marcel: "if we want to promote a song to a
    higher place up in the list")."""

    UP_LW = "↺  Swap with a Langsamer Walzer further up…"

    menu = PartyMenuSwapTest.menu

    def pick_in_dialog(self, choice):
        """The window opens and `choice` (a candidate's place in it, or None
        for Cancel) is taken; returns what it was shown."""
        shown = []

        class _Dialog:
            def __init__(self, entry, candidates, *_a, **_kw):
                shown.append((entry.title, [(n, e.title) for n, e in candidates]))
                self.chosen = choice

            def exec(self):
                return QDialog.DialogCode.Accepted if choice is not None else 0

            def deleteLater(self):
                pass

        patcher = mock.patch("gui.table.table_regen.PromoteSwapDialog", _Dialog)
        patcher.start()
        self.addCleanup(patcher.stop)
        return shown

    # ===== Acceptance criteria =====

    def test_the_menu_offers_the_swap_further_up(self):
        t = self.table()
        self.assertIn(self.UP_LW, self.menu(t, "LW 3"))

    def test_the_window_lists_the_dances_titles_above_top_first(self):
        t = self.table()
        shown = self.pick_in_dialog(None)
        self.menu(t, "LW 3", pick=self.UP_LW)
        self.assertEqual(shown, [("LW 3", [(1, "LW 1"), (7, "LW 2")])])

    def test_the_title_picked_swaps_places_with_the_row(self):
        t = self.table()
        before = self.titles(t)
        self.pick_in_dialog(0)
        self.menu(t, "LW 3", pick=self.UP_LW)
        self.app.processEvents()
        after = self.titles(t)
        self.assertEqual((after[0], after[12]), ("LW 3", "LW 1"))
        self.assertEqual(after[1:12] + after[13:], before[1:12] + before[13:])

    # ===== Core behavior =====

    def test_cancel_leaves_the_list_as_it_was(self):
        t = self.table()
        before = self.titles(t)
        self.pick_in_dialog(None)
        self.menu(t, "LW 3", pick=self.UP_LW)
        self.app.processEvents()
        self.assertEqual(self.titles(t), before)

    def test_the_dances_first_title_has_nothing_above(self):
        t = self.table()
        self.assertNotIn(self.UP_LW, self.menu(t, "LW 1"))


class SwapSelectedTest(_PartyBase):
    """⇅ in the context menu: two selected titles of one dance change places."""

    def select(self, t, *titles):
        t.clearSelection()
        flags = (QItemSelectionModel.SelectionFlag.Select
                 | QItemSelectionModel.SelectionFlag.Rows)
        for title in titles:
            t.selectionModel().select(t.model().index(self.row_of(t, title), 0), flags)

    def test_two_of_the_same_dance_are_a_pair(self):
        t = self.table()
        self.select(t, "LW 1", "LW 3")
        self.assertEqual(t._swappable_pair(),
                         (self.row_of(t, "LW 1"), self.row_of(t, "LW 3")))

    def test_swapping_the_pair_changes_their_places(self):
        t = self.table()
        before = self.titles(t)
        self.select(t, "LW 1", "LW 3")
        t._swap_song_rows(*t._swappable_pair())
        after = self.titles(t)
        self.assertEqual((after[0], after[12]), ("LW 3", "LW 1"))
        self.assertEqual(after[1:12] + after[13:], before[1:12] + before[13:])

    def test_different_dances_are_no_pair(self):
        t = self.table()
        self.select(t, "LW 1", "TG 1")
        self.assertIsNone(t._swappable_pair())
        self.assertTrue(t._two_songs_selected())

    def test_alt_s_swaps_the_selected_pair(self):
        t = self.table()
        self.select(t, "LW 1", "LW 3")
        t.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_S,
                                  Qt.KeyboardModifier.AltModifier))
        after = self.titles(t)
        self.assertEqual((after[0], after[12]), ("LW 3", "LW 1"))

    def test_different_dances_get_a_warning_and_stay_put(self):
        t = self.table()
        before = self.titles(t)
        self.select(t, "LW 1", "TG 1")
        with mock.patch.object(ask, "warn") as warn:
            t._swap_selected()
        warn.assert_called_once()
        self.assertIn("Tango", warn.call_args.args[2])
        self.assertEqual(self.titles(t), before)

    def test_not_two_titles_get_a_hint_and_stay_put(self):
        t = self.table()
        before = self.titles(t)
        self.select(t, "LW 1")
        with mock.patch.object(ask, "inform") as info:
            t._swap_selected()
        info.assert_called_once()
        self.assertEqual(self.titles(t), before)

    def test_one_or_three_titles_are_no_pair(self):
        t = self.table()
        self.select(t, "LW 1")
        self.assertIsNone(t._swappable_pair())
        self.select(t, "LW 1", "LW 2", "LW 3")
        self.assertIsNone(t._swappable_pair())
        self.assertFalse(t._two_songs_selected())

    def test_class_warmup_swaps_too(self):
        t = self.table(style="Latin")
        self.select(t, "LW 1", "LW 3")
        self.assertIsNotNone(t._swappable_pair())


class SwapFromAboveTest(_PartyBase):
    """Followup F24: the list can change while the window is open (a guest's
    wish is placed, a timer edits it), and the rows were taken before."""

    def swap_after(self, t, row, change):
        """↺ further up on `row`: `change` runs while the window is open, then
        the first title offered is taken."""
        def exec_(dlg):
            change()
            dlg.chosen = 0
            return QDialog.DialogCode.Accepted
        with mock.patch("gui.table.table_regen.PromoteSwapDialog.exec", exec_):
            t._swap_from_above(row)

    def test_the_titles_asked_about_swap_after_a_row_above_went(self):
        t = self.table()
        self.swap_after(t, self.row_of(t, "LW 3"),
                        lambda: t.remove_rows([self.row_of(t, "TG 1")]))
        titles = self.titles(t)
        self.assertLess(titles.index("LW 3"), titles.index("QS 1"))
        self.assertGreater(titles.index("LW 1"), titles.index("RB 2"))

    def test_nothing_swaps_when_one_of_the_two_is_gone(self):
        t = self.table()
        self.swap_after(t, self.row_of(t, "LW 3"),
                        lambda: t.remove_rows([self.row_of(t, "LW 1")]))
        self.assertEqual(self.titles(t),
                         [x for x in self.titles(self.table()) if x != "LW 1"])


if __name__ == "__main__":
    unittest.main()
