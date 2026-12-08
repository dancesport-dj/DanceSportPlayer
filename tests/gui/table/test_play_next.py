"""Put a title right after the one playing, from the context menu.

Run:  py -m unittest tests.gui.table.test_play_next -v

Marcel, 2026-11-29: "add a new context menu item in the party list with the
option to put the selected title below the last played one / currently
playing one, so i can easily adjust to music whishes".
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_play_next_"))

from PySide6.QtCore import QPoint
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtWidgets import QApplication, QMenu

from gui.table import table_menu
from gui.table.playlist_table import PlaylistTable
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])

ONE = "⤴  Move up: play next"
TWO = "⤴  Move 2 selected titles up: play next"
DOWN = "⤵  Move down: play next"
TWO_DOWN = "⤵  Move 2 selected titles down: play next"


def _e(title, dance="LW"):
    return MusicEntry(path=Path(rf"C:\music\{title}.mp3"), title=title, dance=dance,
                      duration=150)


class _Base(unittest.TestCase):

    def party(self, *titles):
        t = PlaylistTable()
        t.resize(700, 900)
        self.addCleanup(reap_widget, t)
        t.load_warmup([_e(x) for x in titles], "Party", "Standard", "S", False,
                      mock.Mock(), None)
        return t

    @staticmethod
    def titles(t):
        return [e.title for e in t.row_meta.entries()]

    @staticmethod
    def row_of(t, title):
        return next(r for r, m in t.row_meta.numbered() if m.entry.title == title)

    def play(self, t, title):
        t.current_play_row = self.row_of(t, title)

    def played(self, t, *titles):
        t.played_paths |= {str(m.entry.path) for _r, m in t.row_meta.numbered()
                           if m.entry.title in titles}

    def menu(self, t, row, pick=None):
        """The menu's texts on `row`; `pick` is chosen from it."""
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


class PlayNextTest(_Base):

    # ===== Acceptance criteria =====

    def test_a_wish_goes_right_below_the_playing_title(self):
        t = self.party("A", "B", "C", "D", "E")
        self.play(t, "B")
        self.menu(t, self.row_of(t, "E"), pick=ONE)
        self.assertEqual(self.titles(t), ["A", "B", "E", "C", "D"])

    def test_with_nothing_playing_it_goes_below_the_last_played_title(self):
        t = self.party("A", "B", "C", "D", "E")
        self.played(t, "A", "C")
        self.menu(t, self.row_of(t, "E"), pick=ONE)
        self.assertEqual(self.titles(t), ["A", "B", "C", "E", "D"])

    def test_with_nothing_played_yet_it_goes_to_the_top(self):
        t = self.party("A", "B", "C")
        self.menu(t, self.row_of(t, "C"), pick=ONE)
        self.assertEqual(self.titles(t), ["C", "A", "B"])

    def test_a_selection_comes_next_in_the_order_it_stood(self):
        t = self.party("A", "B", "C", "D", "E")
        self.play(t, "A")
        t.selectRow(self.row_of(t, "C"))
        t.setSelectionMode(t.SelectionMode.MultiSelection)
        t.selectRow(self.row_of(t, "E"))
        self.menu(t, self.row_of(t, "E"), pick=TWO)
        self.assertEqual(self.titles(t), ["A", "C", "E", "B", "D"])

    def test_a_title_above_the_playing_one_says_move_down(self):
        """Marcel: a title above the playing one gets "move down", not "move up"."""
        t = self.party("A", "B", "C", "D")
        self.play(t, "C")
        texts = self.menu(t, self.row_of(t, "A"), pick=DOWN)
        self.assertNotIn(ONE, texts)
        self.assertEqual(self.titles(t), ["B", "C", "A", "D"])

    def test_two_titles_above_the_playing_one_say_move_down(self):
        t = self.party("A", "B", "C", "D")
        self.play(t, "C")
        t.setSelectionMode(t.SelectionMode.MultiSelection)
        t.selectRow(self.row_of(t, "A"))
        t.selectRow(self.row_of(t, "B"))
        self.menu(t, self.row_of(t, "B"), pick=TWO_DOWN)
        self.assertEqual(self.titles(t), ["C", "A", "B", "D"])

    # ===== Core behavior =====

    def test_the_playing_title_keeps_its_marker(self):
        t = self.party("A", "B", "C", "D")
        self.play(t, "B")
        self.menu(t, self.row_of(t, "D"), pick=ONE)
        self.assertEqual(t.row_meta[t.current_play_row].entry.title, "B")

    def test_the_playing_title_in_the_selection_is_not_counted(self):
        """It never moves, so the menu does not count it."""
        t = self.party("A", "B", "C", "D", "E")
        self.play(t, "B")
        t.setSelectionMode(t.SelectionMode.MultiSelection)
        t.selectRow(self.row_of(t, "B"))
        t.selectRow(self.row_of(t, "E"))
        self.menu(t, self.row_of(t, "E"), pick=ONE)
        self.assertEqual(self.titles(t), ["A", "B", "E", "C", "D"])

    def test_titles_from_above_and_below_say_move_up(self):
        t = self.party("A", "B", "C", "D", "E")
        self.play(t, "C")
        t.setSelectionMode(t.SelectionMode.MultiSelection)
        t.selectRow(self.row_of(t, "A"))
        t.selectRow(self.row_of(t, "E"))
        self.menu(t, self.row_of(t, "E"), pick=TWO)
        self.assertEqual(self.titles(t), ["B", "C", "A", "E", "D"])

    def test_the_title_that_comes_next_already_offers_no_move(self):
        t = self.party("A", "B", "C")
        self.play(t, "A")
        self.assertNotIn(ONE, self.menu(t, self.row_of(t, "B")))

    # ===== Coverage and null checks =====

    def test_the_playing_title_itself_offers_no_move(self):
        t = self.party("A", "B", "C")
        self.play(t, "B")
        self.assertNotIn(ONE, self.menu(t, self.row_of(t, "B")))


if __name__ == "__main__":
    unittest.main()
