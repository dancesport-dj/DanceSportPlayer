#!/usr/bin/env python3
"""The 🧹 Clear button lists every list with titles, all ticked.

Run:  py -m unittest tests.gui.dialogs.test_clear_dialog -v

Marcel, 2026-12-02: "modify clear all button, rename to clear, than choose in
dialog all lists where are items, default all selected for clearing similar
to our export checklists".
"""

import contextlib
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_clear_"))

from PySide6.QtWidgets import QApplication, QCheckBox, QDialogButtonBox

from gui.dialogs.clear_dialog import ClearDialog
from gui.window.main_persist import PersistenceMixin
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)

NAMES = {"decks": ["Saturday", "Sunday"], "day": [], "wishes": ["Kids"],
         "party": ["party"]}


class ClearDialogTest(unittest.TestCase):

    def dialog(self, names=None, party_titles=5):
        dlg = ClearDialog(None, NAMES if names is None else names, party_titles)
        self.addCleanup(reap_widget, dlg)
        return dlg

    def texts(self, dlg):
        return [t.text() for t in dlg.findChildren(QCheckBox)]

    # ===== Acceptance criteria =====

    def test_the_button_is_called_clear(self):
        from gui.window import main_deck_setup
        source = Path(main_deck_setup.__file__).read_text(encoding="utf-8")
        self.assertIn('QPushButton("🧹  Clear")', source)
        self.assertNotIn('QPushButton("🧹  Clear all")', source)

    def test_only_lists_with_titles_are_offered(self):
        texts = self.texts(self.dialog())
        self.assertEqual(texts, ["🎚  Playlists (2)", "Saturday", "Sunday",
                                 "⭐  Wishlists (1)",
                                 "🤸  Party / competition list (5 titles)"])

    def test_everything_is_ticked_at_the_start(self):
        dlg = self.dialog()
        self.assertTrue(all(t.isChecked() for t in dlg.findChildren(QCheckBox)))
        self.assertEqual(dlg.choice(), {"decks": [0, 1], "wishes": [0], "party": [0]})

    # ===== Core behavior =====

    def test_one_list_of_a_kind_can_be_kept(self):
        dlg = self.dialog()
        dlg.list_ticks["decks"][0].setChecked(False)
        self.assertEqual(dlg.choice()["decks"], [1])

    def test_unticking_a_kind_keeps_all_its_lists(self):
        dlg = self.dialog()
        dlg.kind_ticks["decks"].setChecked(False)
        self.assertEqual(dlg.choice()["decks"], [])
        self.assertFalse(dlg.list_ticks["decks"][0].isEnabled())

    def test_ok_needs_at_least_one_tick(self):
        dlg = self.dialog()
        ok = dlg.box.button(QDialogButtonBox.StandardButton.Ok)
        for tick in dlg.kind_ticks.values():
            tick.setChecked(False)
        self.assertFalse(ok.isEnabled())
        dlg.kind_ticks["party"].setChecked(True)
        self.assertTrue(ok.isEnabled())

    def test_the_tournament_day_gets_its_own_kind(self):
        dlg = self.dialog({"day": ["Round 1", "Final"]}, 0)
        self.assertEqual(self.texts(dlg), ["📅  Tournament day (2)", "Round 1", "Final"])


class _Table:
    row_meta: object = None

    def __init__(self, rows, name=""):
        self.rows = rows
        self.name = name
        self.current_play_row = -1
        self.host = SimpleNamespace(reset_wishlist_name=mock.Mock())
        self.render_flat_entries = mock.Mock(side_effect=self.empty)

    def rowCount(self):
        return self.rows

    def empty(self, _entries):
        self.rows = 0


class ClearActionTest(unittest.TestCase):
    """_clear_all_playlists on a stand-in window: which lists go for a choice."""

    def window(self):
        party = _Table(4)
        party.row_meta = SimpleNamespace(entries=lambda: [1] * 4, clear=mock.Mock())
        win = SimpleNamespace(
            _deckset=SimpleNamespace(decks=[_Table(2, "Sat"), _Table(0), _Table(3, "Sun")],
                                     day_decks=[], wishlists=[_Table(3, "Kids")],
                                     warmup_table=party),
            deck=lambda t: t,
            _warmup_has_content=lambda: True,
            _blank_deck=mock.Mock(), _apply_deck_view=mock.Mock(),
            _autosave_playlist=mock.Mock(), _clear_party_list=mock.Mock(),
            _used_view=PersistenceMixin._used_view,
            wish_state=4, wish_grid=False, _autosave_held=contextlib.nullcontext,
            statusBar=lambda: SimpleNamespace(showMessage=mock.Mock()))
        win._clear_chosen = types.MethodType(PersistenceMixin._clear_chosen, win)
        win._set_wish_state = mock.Mock(
            side_effect=lambda state, grid=False: setattr(win, "wish_state", state))
        return win

    def run_with(self, win, picks):
        asked = []

        def ask(_parent, names, party_titles):
            asked.append((names, party_titles))
            return picks
        with mock.patch("gui.window.main_persist.ask_clear", ask):
            PersistenceMixin._clear_all_playlists(win)
        return asked

    # ===== Acceptance criteria =====

    def test_the_dialog_is_offered_only_the_lists_with_titles(self):
        win = self.window()
        [(names, party_titles)] = self.run_with(win, None)
        self.assertEqual(names, {"decks": ["Sat", "Sun"], "day": [], "wishes": ["Kids"],
                                 "party": ["party"]})
        self.assertEqual(party_titles, 4)

    def test_everything_ticked_empties_every_list(self):
        win = self.window()
        self.run_with(win, {"decks": [0, 1], "wishes": [0], "party": [0]})
        self.assertEqual([c.args[0].name for c in win._blank_deck.call_args_list],
                         ["Sat", "Sun"])
        win._deckset.wishlists[0].render_flat_entries.assert_called_once_with([])
        win._clear_party_list.assert_called_once()

    # ===== Core behavior =====

    def test_only_the_ticked_playlist_is_emptied(self):
        win = self.window()
        self.run_with(win, {"decks": [1], "wishes": [], "party": []})
        self.assertEqual([c.args[0].name for c in win._blank_deck.call_args_list], ["Sun"])
        win._deckset.wishlists[0].render_flat_entries.assert_not_called()
        win._clear_party_list.assert_not_called()

    def test_emptied_lists_collapse_but_one_of_each_stays_open(self):
        win = self.window()
        win._deckset.decks = [_Table(2, "Sat")]
        win._deckset.deck_count = 8
        win._blank_deck.side_effect = lambda t: t.empty([])
        self.run_with(win, {"decks": [0], "wishes": [0], "party": []})
        self.assertEqual(win._deckset.deck_count, 1)
        self.assertEqual(win.wish_state, 1)

    def test_lists_that_keep_their_songs_stay_shown(self):
        win = self.window()
        win._deckset.decks = [_Table(0), _Table(0), _Table(0), _Table(2)]
        win._deckset.deck_count = 8
        win._deckset.wishlists = [_Table(0), _Table(4)]
        self.run_with(win, {"decks": [], "wishes": [], "party": [0]})
        self.assertEqual(win._deckset.deck_count, 8)
        self.assertEqual(win.wish_state, 4)

    def test_cancel_changes_nothing(self):
        win = self.window()
        self.run_with(win, None)
        win._blank_deck.assert_not_called()
        win._autosave_playlist.assert_not_called()

    # ===== Coverage and null checks =====

    def test_all_lists_empty_asks_nothing(self):
        win = self.window()
        win._deckset.decks = [_Table(0)]
        win._deckset.wishlists = []
        win._warmup_has_content = lambda: False
        self.assertEqual(self.run_with(win, None), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
