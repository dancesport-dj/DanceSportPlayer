#!/usr/bin/env python3
"""Tests that a Check-duplicates preview and the decks agree on who plays.

Run:  py -m unittest tests.gui.test_duplicate_preview_decks -v

The dialog previews through the decks' shared player. Since it stays open
beside the decks on its drag-in tabs (1ee3fdd), both ways round matter:
a preview has to take the running deck row's ■ away, as the Similar-tracks
window does (d43e186), and the dialog must not stop a title the operator
started on a deck since — not with its ■, and not when it closes.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_dup_preview_"))

from PySide6.QtWidgets import QApplication, QWidget

from gui.decks.deck_set import DeckSet
from gui.dialogs.duplicate_dialog import DuplicateResolveDialog
from gui.table.playlist_table import PlaylistTable
from gui.window import main_dupes
from gui.window.main_decks import DeckLayoutMixin
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)

PREVIEW = r"C:\music\tanzcds\standardcd\alpha (LW 29).mp3"
DECK_TITLE = Path(r"C:\music\tanzcds\standardcd\deck (LW 29).mp3")


class _Main(QWidget):
    """The main window as far as the dialog's preview reaches: the shared
    player, the decks and the panes whose ▶/■ it has to take over."""

    release_play_markers = DeckLayoutMixin.release_play_markers
    _reset_aux_play_markers = DeckLayoutMixin._reset_aux_play_markers

    def __init__(self):
        super().__init__()
        self.events: list = []
        self.deck = mock.Mock()
        self.deck.on_playback_stopped.side_effect = (
            lambda: self.events.append("deck ▶"))
        self._deckset = DeckSet()
        self._deckset.all_tables = [self.deck]
        self.lib_browser = mock.Mock()
        self.now = None

    def _play_or_stop(self, path):
        self.events.append(path)
        self.now = path

    def deck_path(self):
        return self.now

    def _cue_wanted(self):
        return False   # no 🎧 pre-listen output chosen


class DuplicatePreviewDecksTest(unittest.TestCase):

    def setUp(self):
        self.main = _Main()
        self.addCleanup(reap_widget, self.main)
        self.dlg = DuplicateResolveDialog({"within": [], "cross": []}, self.main,
                                          pick_fn=lambda e: None,
                                          play_cb=self.main._play_or_stop)
        self.addCleanup(reap_widget, self.dlg)
        self.btn = self.dlg._make_play_btn(PREVIEW)

    def _preview(self):
        self.dlg._toggle_play(PREVIEW, self.btn)

    def _deck_starts_a_title(self):
        self.main.now = DECK_TITLE
        self.main.events.clear()

    def test_a_preview_gives_the_deck_its_play_button_back(self):
        self._preview()
        self.assertEqual(self.main.events, ["deck ▶", Path(PREVIEW)])
        self.main.lib_browser.on_playback_stopped.assert_called()

    def test_stopping_the_preview_leaves_the_decks_alone(self):
        self._preview()
        self.main.events.clear()
        self._preview()                       # ■ on its own button
        self.assertEqual(self.main.events, [None])
        self.assertEqual(self.btn.text(), "▶")

    def test_its_stop_button_leaves_a_deck_title_playing(self):
        self._preview()
        self._deck_starts_a_title()
        self._preview()
        self.assertEqual(self.main.events, [])
        self.assertEqual(self.btn.text(), "▶")

    def test_closing_it_stops_its_own_preview(self):
        self._preview()
        self.main.events.clear()
        self.dlg.reject()
        self.assertEqual(self.main.events, [None])

    def test_closing_it_leaves_a_deck_title_playing(self):
        self._preview()
        self._deck_starts_a_title()
        self.dlg.reject()
        self.assertEqual(self.main.events, [])


class PreListenTest(unittest.TestCase):
    """Owner's decision, 2026-12-23: both duplicate windows play where Similar
    titles does, on the pre-listen output when one is chosen."""

    def test_check_duplicates_plays_through_the_pre_listen(self):
        for table in (None, mock.Mock()):
            with self.subTest(one_list=table is not None), \
                    mock.patch.object(main_dupes, "DuplicateResolveDialog") as dialog:
                win = mock.Mock(dup_dlg=None)
                win._deck_dup_report.return_value = {"within": [1], "cross": []}
                main_dupes.DuplicateCheckMixin._open_dup_dialog(win, table=table)
                self.assertIs(dialog.call_args.kwargs["play_cb"], win.prehear)
                self.assertIs(dialog.call_args.kwargs["seek_cb"], win.prehear_seek)

    def test_duplicate_titles_plays_through_the_pre_listen(self):
        win = QWidget()
        self.addCleanup(reap_widget, win)
        win.prehear = mock.Mock()
        table = PlaylistTable(win)
        table.play_cb = mock.Mock()
        with mock.patch("gui.dialogs.duplicate_titles_dialog.DuplicateTitlesDialog") as dialog:
            table._ask_which_duplicates([], [])
        self.assertIs(dialog.call_args.kwargs["play_cb"], win.prehear)


if __name__ == "__main__":
    unittest.main(verbosity=2)
