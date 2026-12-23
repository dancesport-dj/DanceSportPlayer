#!/usr/bin/env python3
"""The deck an 🤖 / 📝 AI run leaves behind is a free running order.

Run:  py -m unittest tests.gui.test_ai_free_order -v

A wish list is not a draw. It is the order the evening is played in, and the
person who wrote it wants to push the rows around and drop more titles in. As a
theme grid a row could only move within its own dance and a drop replaced what
it landed on, so the list came out of the run all but uneditable — ✋ free order
is what it is meant to be, and that is how the run has to hand it over.

A real MainWindow offscreen with a hand-made library; the done-handler is called
straight with the picks a model would have sent back.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_aifree_"))

from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent

from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from shared import ask
from tests.qt_test_support import reap_widget, stub_window_startup


def _entry(name: str, dance: str) -> MusicEntry:
    return MusicEntry(
        path=Path(rf"C:\music\tanzcds\lateincd\{dance}\{name}.mp3"),
        title=name, dance=dance, bpm=None, popularity=3)


class AiFreeOrderTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        cls.settings_dir = tempfile.mkdtemp(prefix="dp_aifree_qs_")
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,
                          QSettings.Scope.UserScope, cls.settings_dir)
        cls.app = QApplication.instance() or QApplication([])

        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)

        self.tracks = [_entry("Cha One (CC 30)", "CC"),
                       _entry("Rum One (RB 25)", "RB"),
                       _entry("Sam One (SA 50)", "SA")]
        lib = MusicLibrary()
        lib.entries.extend(self.tracks)
        self.win.library.lib = lib

    def _finish_a_wish_run(self):
        """The done-handler with the picks a wish run would have produced."""
        self.win.ai_ctx = dict(mode="flat", label="📝 Wish list",
                                candidates=list(self.tracks))
        self.win._pin_ai_deck(self.win.ai_ctx)
        self.win._on_ai_playlist_done(
            [{"n": i + 1, "why": "wished for"} for i in range(len(self.tracks))],
            "", "claude")

    def test_the_deck_comes_out_in_free_order(self):
        self._finish_a_wish_run()
        self.assertTrue(self.win._deckset.table.plays_flat())
        self.assertEqual(self.win._deck_mode(self.win._deckset.table), "free")

    def test_every_wish_is_still_there_in_the_order_it_was_picked(self):
        """Free order re-renders the list — it must not lose or re-sort it."""
        self._finish_a_wish_run()
        self.assertEqual([e.title for e in self.win._deckset.table.row_meta.entries()],
                         [t.title for t in self.tracks])

    def test_a_dropped_title_is_added_not_swapped_in(self):
        """The whole point of free order: a new wish joins the list."""
        self._finish_a_wish_run()
        table = self.win._deckset.table
        handle, name = tempfile.mkstemp(suffix=".mp3")
        os.close(handle)
        self.addCleanup(os.unlink, name)
        wish = MusicEntry(path=Path(name), title="Jive One (JI 44)", dance="JI", bpm=None)
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(wish.path))])
        spot = table.visualItemRect(table.item(table.row_meta.song_rows()[1], 1)).center()
        with mock.patch.object(table, "_entry_for", return_value=wish):
            table.dropEvent(QDropEvent(QPointF(spot), Qt.DropAction.CopyAction, mime,
                                       Qt.MouseButton.LeftButton,
                                       Qt.KeyboardModifier.NoModifier))
        titles = [e.title for e in table.row_meta.entries()]
        self.assertEqual(len(titles), len(self.tracks) + 1)
        self.assertLessEqual({t.title for t in [*self.tracks, wish]}, set(titles))

    def test_the_deck_is_named_after_the_list(self):
        self._finish_a_wish_run()
        self.assertEqual(self.win.deck(self.win._deckset.table).name, "📝 Wish list")

    def test_the_answer_goes_to_the_deck_that_asked_for_it(self):
        """A run takes minutes and the active deck follows the focus. Clicking
        another deck meanwhile must not get that deck's playlist overwritten."""
        asked, other = self.win._deckset.decks[0], self.win._deckset.decks[1]
        self.win.set_active_table(asked)
        self.win.ai_ctx = dict(mode="flat", label="📝 Wish list",
                                candidates=list(self.tracks), table=asked)
        self.win.set_active_table(other)      # the operator clicks deck 2
        self.win._on_ai_playlist_done(
            [{"n": i + 1} for i in range(len(self.tracks))], "", "claude")
        self.assertEqual([e.title for e in asked.row_meta.entries()],
                         [t.title for t in self.tracks])
        self.assertEqual(list(other.row_meta.entries()), [])

    def test_the_deck_clicked_meanwhile_keeps_its_suggester(self):
        asked, other = self.win._deckset.decks[0], self.win._deckset.decks[1]
        self.win.set_active_table(asked)
        self.win.ai_ctx = dict(mode="flat", label="📝 Wish list",
                                candidates=list(self.tracks), table=asked)
        self.win.set_active_table(other)
        own = object()
        self.win.suggester = own
        self.win._on_ai_playlist_done(
            [{"n": i + 1} for i in range(len(self.tracks))], "", "claude")
        self.assertIs(self.win.deck(other).ctx.suggester, own)
        self.assertIsNotNone(self.win.deck(asked).ctx.suggester)
        self.assertIsNot(self.win.deck(asked).ctx.suggester, own)

    def test_an_answer_with_nothing_usable_leaves_the_suggester_alone(self):
        own = object()
        self.win.suggester = own
        self.win.ai_ctx = dict(mode="flat", label="📝 Wish list",
                                candidates=list(self.tracks))
        with mock.patch.object(ask, "inform"):
            self.win._on_ai_playlist_done([{"n": 99}], "", "claude")
        self.assertIs(self.win.suggester, own)

    def _asked_with(self, titles) -> tuple:
        """Deck 1 holding `titles` when the run was started, and deck 2."""
        asked, other = self.win._deckset.decks[:2]
        self.win.set_active_table(asked)
        asked.load_theme(titles, "Mine", play_cb=None, suggester=None)
        self.win.mode = self.win.ui_mode = "Theme"
        self.win._pin_ai_deck(ctx := dict(mode="flat", label="📝 Wish list",
                                          candidates=list(self.tracks)))
        self.win.ai_ctx = ctx
        return asked, other

    def _plays(self, table):
        """`table`'s first title was started, not only cued."""
        table.current_play_row = 1
        desk = self.win.desks[0]
        self.addCleanup(setattr, desk, "cued", desk.cued)
        desk.cued = False

    def _answer(self):
        self.win._on_ai_playlist_done([{"n": 2}, {"n": 3}], "", "claude")

    def _titles(self, table) -> list:
        return [e.title for e in table.row_meta.entries()]

    def test_a_deck_that_plays_keeps_its_list(self):
        """Review 2026-12-22 WA2: the late answer replaced it and stopped the
        music in mid-song."""
        asked, other = self._asked_with(self.tracks[:1])
        self._plays(asked)
        with mock.patch.object(self.win, "_play_on_desk") as play:
            self._answer()
        play.assert_not_called()
        self.assertEqual(self._titles(asked), [self.tracks[0].title])
        self.assertEqual(self._titles(other), [t.title for t in self.tracks[1:]])

    def test_the_pause_before_its_next_title_counts_as_playing(self):
        asked, other = self._asked_with(self.tracks[:1])
        between = self.win.desks[0]._between
        between.pending = (asked, 1, self.tracks[0].path)
        self.addCleanup(setattr, between, "pending", None)
        self._answer()
        self.assertEqual(self._titles(asked), [self.tracks[0].title])
        self.assertEqual(self._titles(other), [t.title for t in self.tracks[1:]])

    def test_a_round_end_stop_counts_as_playing(self):
        asked, other = self._asked_with(self.tracks[:1])
        between = self.win.desks[0]._between
        between.round_start = (asked, 1, self.tracks[0].path)
        self.addCleanup(setattr, between, "round_start", None)
        self._answer()
        self.assertEqual(self._titles(asked), [self.tracks[0].title])
        self.assertEqual(self._titles(other), [t.title for t in self.tracks[1:]])

    def test_a_title_that_is_only_cued_does_not_keep_the_deck(self):
        asked, _other = self._asked_with(self.tracks[:1])
        self._plays(asked)
        self.win.desks[0].cued = True
        self._answer()
        self.assertEqual(self._titles(asked), [t.title for t in self.tracks[1:]])

    def test_a_deck_changed_since_build_keeps_its_list(self):
        asked, other = self._asked_with(self.tracks[:1])
        asked.load_theme(self.tracks[:2], "Mine", play_cb=None, suggester=None)
        self._answer()
        self.assertEqual(self._titles(asked), [t.title for t in self.tracks[:2]])
        self.assertEqual(self._titles(other), [t.title for t in self.tracks[1:]])

    def test_a_deck_left_as_it_was_is_replaced(self):
        asked, _other = self._asked_with(self.tracks[:1])
        self._answer()
        self.assertEqual(self._titles(asked), [t.title for t in self.tracks[1:]])

    def test_without_a_free_deck_the_answer_asks_first(self):
        asked, _other = self._asked_with(self.tracks[:1])
        for deck in self.win._deckset.decks[1:]:
            deck.load({"Final": [[self.tracks[0]]]}, ["CC"], [], "S", play_cb=None,
                      suggester=None, use_timbre=False)
        self._plays(asked)
        with mock.patch.object(ask, "confirm", return_value=False) as confirm:
            self._answer()
            confirm.assert_called_once()
            self.assertEqual(self._titles(asked), [self.tracks[0].title])
            confirm.return_value = True
            self._answer()
        self.assertEqual(self._titles(asked), [t.title for t in self.tracks[1:]])

    def test_a_competition_run_still_builds_a_grid(self):
        """Only the flat list changes: a draw is still a draw."""
        from planner.models import RoundConfig
        self.win.ai_ctx = dict(
            mode="competition", style="Latin", age="Hgr", dance_class="D",
            dances=["CC", "RB"],
            rounds=[RoundConfig(name="Runde 1", heats=1, tier="final")],
            use_timbre=False, candidates=list(self.tracks))
        self.win._on_ai_playlist_done(
            [{"n": 1, "dance": "CC", "round": "Runde 1", "heat": 1},
             {"n": 2, "dance": "RB", "round": "Runde 1", "heat": 1}], "", "claude")
        self.assertFalse(self.win._deckset.table.plays_flat())

    def test_a_worked_competition_grid_is_put_aside_first(self):
        """Review 2026-12-22 WA3: the flat list replaced a Past Competitions
        grid without keeping it, as every other generator does."""
        from planner.models import RoundConfig
        win = self.win
        win.playlist = {"Final": [[self.tracks[0]]]}
        win.mode, win.ui_mode = "Favorites", "Past Competitions"
        win.replay_active, win.active_replay_idx, win.replay_label = True, 0, "Latin S"
        win._deckset.table.load(win.playlist, ["CC"],
                                [RoundConfig(name="Final", heats=1, tier="final")], "S",
                                play_cb=None, suggester=None, use_timbre=False)
        self._finish_a_wish_run()
        self.assertEqual(win.replay_work[0]["grid"]["rounds"][0]["grid"]["0"]["0"],
                         str(self.tracks[0].path))
        self.assertIsNone(win.active_replay_idx)
        self.assertFalse(win.replay_active)
        self.assertIsNone(win.replay_label)


if __name__ == "__main__":
    unittest.main()
