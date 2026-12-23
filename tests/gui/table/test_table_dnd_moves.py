"""Drag and drop that moves, swaps and replaces rows (moved out of test_table_dnd.py)."""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_table_dnd_moves_"))

from unittest import mock

from PySide6.QtWidgets import QMessageBox

from gui.table.table_load import HeatGrid
from shared import ask
from tests.gui.table.test_table_dnd import _Base, _e, app


class ReplaceRowTest(_Base):

    def setUp(self):
        self.info = self.patch(ask, "inform")
        self.question = self.patch(QMessageBox, "question", return_value=QMessageBox.StandardButton.No)
        self.critical = self.patch(ask, "error")

    def suggest(self, t, entry):
        sugg = mock.Mock()
        sugg.lib.entry_for.return_value = entry
        sugg.similarity.return_value = None
        t.suggester = sugg
        return sugg

    def test_a_header_row_is_not_replaced(self):
        t = self.deck()
        self.assertFalse(t._replace_row_with_path(self.hdr_row(t, "LW"), self.mp3))

    def test_an_unreadable_file_says_so(self):
        t = self.deck()
        self.assertFalse(t._replace_row_with_path(self.row_of(t, "LW 1"), self.mp3))
        self.assertIn("drop.mp3", self.info.call_args.args[2])

    def test_another_dance_is_asked_about(self):
        t = self.deck()
        self.suggest(t, _e("TG", 9))
        row = self.row_of(t, "LW 1")
        self.assertFalse(t._replace_row_with_path(row, self.mp3))
        self.assertIn("TG 9", self.question.call_args.args[2])
        self.question.return_value = QMessageBox.StandardButton.Yes
        self.assertTrue(t._replace_row_with_path(row, self.mp3))
        self.assertEqual(t.playlist["Vorrunde"][0][0].title, "TG 9")

    def test_replacing_the_playing_row_keeps_it_playing(self):
        t = self.deck()
        self.suggest(t, _e("LW", 9))
        played = []
        t.play_cb = played.append
        row = self.row_of(t, "LW 1")
        t.current_play_row = row
        self.assertTrue(t._replace_row_with_path(row, self.mp3))
        self.assertEqual(played, [])
        self.assertEqual(t.current_play_row, row)
        app.processEvents()
        self.assertEqual(t.row_meta[row].entry.title, "LW 9")

    def test_a_failure_is_reported(self):
        t = self.deck()
        self.patch(t, "_entry_for", side_effect=RuntimeError("tags broken"))
        self.assertFalse(t._replace_row_with_path(self.row_of(t, "LW 1"), self.mp3))
        self.assertEqual(self.critical.call_args.args[2], "tags broken")

class ReorderDanceTest(_Base):

    def test_an_unknown_dance_changes_nothing(self):
        t = self.deck()
        load = self.patch(t, "load")
        t._reorder_dance("SF", "LW")
        load.assert_not_called()

    def test_a_dynamic_deck_rebuilds_and_carries_its_backups_along(self):
        t = self.deck(grid=HeatGrid(dynamic=True, capacity=[1, 1]))
        rebuild = self.patch(t, "_rebuild_dynamic")
        t.dynamic_backups = {("Vorrunde", 0, 0): ["lw backup"]}
        t._reorder_dance("LW", "TG")
        self.assertEqual(t.dynamic_dances, ["TG", "LW"])
        self.assertEqual(t.dynamic_backups, {("Vorrunde", 0, 1): ["lw backup"]})
        self.assertEqual([e.title for e in t.playlist["Vorrunde"][0]], ["TG 2", "LW 1"])
        rebuild.assert_called_once()

class MoveOrSwapTest(_Base):

    def setUp(self):
        self.info = self.patch(ask, "inform")
        self.critical = self.patch(ask, "error")

    def test_two_slots_of_a_dance_swap_their_tracks(self):
        t = self.deck()
        src, dst = self.row_of(t, "LW 1"), self.row_of(t, "LW 3")
        t.use_timbre = True
        sugg = t.suggester = mock.Mock()
        t.current_play_row = src
        glyph = self.patch(t, "sync_play_glyph")
        t._move_or_swap_rows(src, dst)
        self.assertEqual(t.playlist["Vorrunde"][0][0].title, "LW 3")
        self.assertEqual(t.playlist["Finale"][0][0].title, "LW 1")
        self.assertEqual(sugg.set_similarity.call_count, 2)
        t.use_timbre, t.suggester = False, None   # the redraw reads real scores
        app.processEvents()
        self.assertEqual(t.currentRow(), dst)
        glyph.assert_called_once()

    def test_a_move_into_an_empty_slot_leaves_the_source_empty(self):
        t = self.deck(playlist={"Vorrunde": [[_e("LW", 1), _e("TG", 2)]],
                                "Finale": [[None, _e("TG", 4)]]})
        src = self.row_of(t, "LW 1")
        dst = next(r for r, m in enumerate(t.row_meta)
                   if m and m.entry is None and m.dance == "LW")
        t._move_or_swap_rows(src, dst)
        self.assertIsNone(t.playlist["Vorrunde"][0][0])
        self.assertEqual(t.playlist["Finale"][0][0].title, "LW 1")

    def test_nothing_to_move(self):
        t = self.deck(playlist={"Vorrunde": [[None, _e("TG", 2)]],
                                "Finale": [[_e("LW", 3), _e("TG", 4)]]})
        before = [list(h) for h in t.playlist["Finale"]]
        lw = self.row_of(t, "LW 3")
        empty = next(r for r, m in enumerate(t.row_meta) if m and m.entry is None)
        t._move_or_swap_rows(lw, lw)
        t._move_or_swap_rows(self.hdr_row(t, "LW"), lw)
        t._move_or_swap_rows(empty, lw)
        self.assertEqual(t.playlist["Finale"], before)

    def test_another_dance_is_explained_not_moved(self):
        t = self.deck()
        t._move_or_swap_rows(self.row_of(t, "LW 1"), self.row_of(t, "TG 4"))
        self.assertIn("can only move", self.info.call_args.args[2])
        self.assertEqual(t.playlist["Vorrunde"][0][0].title, "LW 1")

    def test_a_failure_is_reported(self):
        t = self.deck()
        self.patch(t.row_meta, "swap", side_effect=RuntimeError("grid broken"))
        t._move_or_swap_rows(self.row_of(t, "LW 1"), self.row_of(t, "LW 3"))
        self.assertEqual(self.critical.call_args.args[1:], ("Move Error", "grid broken"))

class MoveBlockTest(_Base):

    def setUp(self):
        self.critical = self.patch(ask, "error")
        self.t = self.deck(playlist={
            "Vorrunde": [[_e("LW", 1), _e("TG", 1)], [_e("LW", 2), _e("TG", 2)]],
            "Finale": [[_e("LW", 3), _e("TG", 3)], [_e("LW", 4), _e("TG", 4)]],
        }, heats=2)

    def titles(self, rn):
        return [[e.title for e in h] for h in self.t.playlist[rn]]

    def test_a_block_keeps_its_heat_offsets(self):
        t = self.t
        t.use_timbre = True
        sugg = t.suggester = mock.Mock()
        sugg.similarity.return_value = None
        t._move_rows_block([self.row_of(t, "LW 1"), self.row_of(t, "LW 2")],
                           self.row_of(t, "LW 3"))
        self.assertEqual(self.titles("Vorrunde"), [["LW 3", "TG 1"], ["LW 4", "TG 2"]])
        self.assertEqual(self.titles("Finale"), [["LW 1", "TG 3"], ["LW 2", "TG 4"]])
        self.assertEqual(sugg.set_similarity.call_count, 4)

    def test_a_block_that_would_run_off_the_round_moves_what_fits(self):
        t = self.t
        t._move_rows_block([self.row_of(t, "LW 1"), self.row_of(t, "LW 2")],
                           self.row_of(t, "LW 4"))
        self.assertEqual(self.titles("Finale")[1][0], "LW 1")
        self.assertEqual(self.titles("Vorrunde")[1][0], "LW 2")

    def test_two_rounds_aimed_at_one_slot_move_the_first_only(self):
        """LW 1 (Vorrunde) and LW 3 (Finale) share a heat offset: both point at
        the one drop slot, which only one of them can take."""
        t = self.t
        t._move_rows_block([self.row_of(t, "LW 1"), self.row_of(t, "LW 3")],
                           self.row_of(t, "LW 2"))
        self.critical.assert_not_called()
        self.assertEqual(self.titles("Vorrunde"), [["LW 2", "TG 1"], ["LW 1", "TG 2"]])
        self.assertEqual(self.titles("Finale")[0][0], "LW 3")

    def test_a_block_shifted_onto_itself_moves_every_title_along(self):
        """LW1+LW2 dropped one heat down: both shift, LW3 takes the freed heat."""
        t = self.deck(playlist={"Vorrunde": [[_e("LW", 1), _e("TG", 1)],
                                             [_e("LW", 2), _e("TG", 2)],
                                             [_e("LW", 3), _e("TG", 3)]]}, heats=3)
        playing = t.row_meta[self.row_of(t, "LW 2")].uid
        t._move_rows_block([self.row_of(t, "LW 1"), self.row_of(t, "LW 2")],
                           self.row_of(t, "LW 2"))
        self.assertEqual([h[0].title for h in t.playlist["Vorrunde"]], ["LW 3", "LW 1", "LW 2"])
        self.assertEqual([m.entry.title for _r, m in t.row_meta.numbered() if m.dance == "LW"],
                         ["LW 3", "LW 1", "LW 2"])
        self.assertEqual(t.row_meta.row_of(playing), self.row_of(t, "LW 2"))

    def test_no_heat_rows_or_no_target_move_nothing(self):
        t = self.t
        before = self.titles("Vorrunde")
        t._move_rows_block([self.hdr_row(t, "LW")], self.row_of(t, "LW 3"))
        lw1 = self.row_of(t, "LW 1")
        t._move_rows_block([lw1], lw1)
        self.assertEqual(self.titles("Vorrunde"), before)
        self.assertIsNone(t._slot_row("Nowhere", "LW", 0, 0))

    def test_an_anchor_of_another_dance_takes_the_single_row_path(self):
        single = self.patch(self.t, "_move_or_swap_rows")
        src, dst = self.row_of(self.t, "LW 1"), self.row_of(self.t, "TG 3")
        self.t._move_rows_block([src], dst)
        single.assert_called_once_with(src, dst)

    def test_a_failure_is_reported(self):
        t = self.t
        self.patch(t.row_meta, "swap", side_effect=RuntimeError("grid broken"))
        t._move_rows_block([self.row_of(t, "LW 1")], self.row_of(t, "LW 3"))
        self.assertEqual(self.critical.call_args.args[1:], ("Move Error", "grid broken"))


if __name__ == '__main__':
    unittest.main(verbosity=2)
