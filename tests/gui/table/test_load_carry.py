#!/usr/bin/env python3
"""What `PlaylistTable.load()` keeps of a deck: only what it is handed.

Run:  py -m unittest tests.gui.table.test_load_carry -v

A load resets every piece of per-deck state it is not handed back: pins,
🔁 marks, hidden dances, the day-plan context, the history pools, the .m3u,
and the grid's capacity and stacked backups. An in-place re-render hands it
all back (the table's `carry_over`); a fresh load hands nothing. A static
deck keeps a grid too (static ⇄ dynamic keep the grid as it is).
test_view_toggle_keeps_state covers the re-renders by the window's paths.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_loadcarry_"))

from gui.table.table_load import DeckCarry, HeatGrid
from planner.models import MusicEntry, RoundConfig
from tests.qt_test_support import reap_widget, stub_window_startup

ROUND = "Final"


def _entry(name: str, dance: str) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\music\{dance}\{name}.mp3"), title=name,
                      dance=dance, bpm=None, popularity=1)


class LoadCarryTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_loadcarry_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.table = self.win._deckset.tableB
        self.cha = _entry("Cha", "CC")
        self.rum = _entry("Rum", "RB")
        self.spare = _entry("Spare", "CC")
        self.rounds = [RoundConfig(name=ROUND, heats=1, tier="final")]

    def _load(self, **kw):
        self.table.load({ROUND: [[self.cha, self.rum]]}, ["CC", "RB"], self.rounds, "S",
                        play_cb=None, suggester=None, use_timbre=False, style="Latin",
                        **kw)

    def _load_with_everything(self, dynamic=False):
        self._load(
            grid=HeatGrid(dynamic, [1], {(ROUND, 0, 0): [self.spare]}),
            carry=DeckCarry(round_pools=[[self.cha]], round_skip_dances={ROUND: {"RB"}},
                            round_ctx={ROUND: {"x": 1}}, marked={str(self.cha.path)},
                            pinned={str(self.rum.path)},
                            m3u_path=Path(r"C:\lists\sat.m3u")))

    def _carried(self) -> dict:
        t = self.table
        return {"dynamic": t.dynamic, "capacity": t.dynamic_capacity,
                "backups": t.dynamic_backups, "pools": t.round_pools_by_name,
                "skips": t.round_skip_dances, "ctx": t.round_ctx,
                "marked": t.marked_paths, "pinned": t.pinned_paths, "m3u": t.m3u_path}

    # ===== Acceptance criteria =====

    def test_a_fresh_load_resets_everything_it_is_not_handed(self):
        self._load_with_everything(dynamic=True)
        self._load()
        self.assertEqual(self._carried(), {
            "dynamic": False, "capacity": [], "backups": {}, "pools": {},
            "skips": {}, "ctx": {}, "marked": set(), "pinned": set(), "m3u": None})

    def test_a_theme_is_not_the_file_the_deck_held_before(self):
        self._load_with_everything()
        self.table.load_theme([self.cha], "Movies", None, None)
        self.assertIsNone(self.table.m3u_path)

    def test_the_tables_own_carry_over_keeps_the_deck_as_it_was(self):
        self._load_with_everything()
        before = self._carried()
        self._reload_in_place()
        self.assertEqual(self._carried(), before)

    def _reload_in_place(self):
        t = self.table
        self._load(grid=HeatGrid(t.dynamic, list(t.dynamic_capacity), dict(t.dynamic_backups)),
                   carry=t.carry_over(self.rounds))

    # ===== Core behavior =====

    def test_a_static_deck_keeps_the_grid_it_is_handed(self):
        self._load_with_everything(dynamic=False)
        self.assertEqual((self.table.dynamic, self.table.dynamic_capacity),
                         (False, [1]))
        self.assertEqual(self.table.dynamic_backups, {(ROUND, 0, 0): [self.spare]})
        # Round header, the CC header, Cha and its spare under it (RB is hidden).
        self.assertEqual(self.table.rowCount(), 4)

    def test_a_static_regrouping_keeps_the_stacked_backups(self):
        self._load(grid=HeatGrid(False, [1], {(ROUND, 0, 0): [self.spare]}))
        self.table.set_grouping(1)
        self.assertEqual(self.table.dynamic_backups, {(ROUND, 0, 0): [self.spare]})
        self.assertEqual(self.table.dynamic_capacity, [1])

    def test_a_static_dance_reorder_moves_the_stacked_backups_along(self):
        self._load(grid=HeatGrid(False, [1], {(ROUND, 0, 0): [self.spare]}))
        self.table._reorder_dance("CC", "RB")
        self.assertEqual(self.table.loaded_dances, ["RB", "CC"])
        self.assertEqual(self.table.dynamic_backups, {(ROUND, 0, 1): [self.spare]})

    def test_a_theme_loaded_over_a_grid_deck_drops_the_grid(self):
        self._load_with_everything(dynamic=True)
        self.table.load_theme([self.cha, self.rum], "Party", play_cb=None,
                              suggester=None)
        t = self.table
        self.assertEqual((t.dynamic, t.dynamic_dances, t.dynamic_capacity,
                          t.dynamic_backups), (False, [], [], {}))

    def test_a_dynamic_load_without_capacity_keeps_the_last_one(self):
        self._load(grid=HeatGrid(dynamic=True, capacity=[6, 3]))
        self._load(grid=HeatGrid(dynamic=True))
        self.assertEqual(self.table.dynamic_capacity, [6, 3])

    def test_the_table_holds_copies_of_what_it_is_handed(self):
        marked = {str(self.cha.path)}
        skips = {ROUND: {"RB"}}
        self._load(carry=DeckCarry(marked=marked, round_skip_dances=skips))
        marked.add("other")
        skips[ROUND].add("CC")
        self.assertEqual(self.table.marked_paths, {str(self.cha.path)})
        self.assertEqual(self.table.round_skip_dances, {ROUND: {"RB"}})


if __name__ == "__main__":
    unittest.main(verbosity=2)
