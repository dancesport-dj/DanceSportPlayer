#!/usr/bin/env python3
"""🎲 A strategy change that re-rolls a round leaves the rest of the deck alone.

Run:  py -m unittest tests.gui.window.test_strategy_reroll -v

The re-roll rendered the deck with the window's copy of the dance order, which
a dragged dance header does not change: titles stood under the wrong dance.
And it handed no heat grid on, so a dynamic deck turned static and the spare
titles of the final were gone. The tests run a real window and a real table;
only the draw is a stand-in.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_reroll_"))

from gui.table.table_load import HeatGrid
from planner.generate.suggester import PlaylistSuggester
from planner.models import MusicEntry, RoundConfig
from planner.music.library import MusicLibrary
from tests.qt_test_support import qapp, reap_widget, stub_window_startup

HEAT_ROUND, FINAL = "Vorrunde", "Final"


def _entry(name: str, dance: str) -> MusicEntry:
    return MusicEntry(path=Path(f"C:/music/{dance}/{name}.mp3"), title=name, dance=dance)


class _Draw(PlaylistSuggester):
    """Deals "new <dance>" for each dance, in the order it is asked for."""

    def regenerate_round(self, rc, dances, _cls, used, _pd_used, **_kw):
        self.used = used
        return [[_entry(f"new {d} {h}", d) for d in dances] for h in range(rc.heats)]


class StrategyRerollTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.win.library.lib = MusicLibrary()
        self.win.cfg.auto_reroll_check.setChecked(True)
        self.table = self.win._deckset.table
        self.win._resolve_entry = lambda p, **_kw: _entry(Path(p).stem, Path(p).parent.name)

    def _fill(self, grid: HeatGrid | None = None, heats: int = 2):
        rounds = [RoundConfig(name=HEAT_ROUND, heats=heats, tier="early"),
                  RoundConfig(name=FINAL, heats=1, tier="final")]
        dances = ["LW", "TG"]
        playlist = {rc.name: [[_entry(f"{rc.name} {d} {h}", d) for d in dances]
                              for h in range(2 if rc.name == HEAT_ROUND else 1)]
                    for rc in rounds}
        win = self.win
        win.playlist, win.dances, win.suggester = playlist, list(dances), _Draw(MusicLibrary())
        win.mode = win.ui_mode = "Favorites"
        win._style, win.dance_class = "Standard", "S"
        win.cfg.round_cfgs = win.replay_rounds = rounds
        self.table.load(playlist, dances, rounds, "S", play_cb=None,
                        suggester=win.suggester, style="Standard", grid=grid)

    def _titles_by_dance(self) -> set:
        """Every (dance heading, dance of the title under it) on the deck."""
        return {(m.dance, m.entry.dance) for _r, m in self.table.row_meta.numbered()}

    def _spares(self) -> list:
        return [m.entry.title for m in self.table.row_meta if m and m.backup and m.entry]

    def _dynamic(self) -> HeatGrid:
        return HeatGrid(True, [2, 1], {(FINAL, 0, 1): [_entry("spare", "TG")]})

    # ===== Acceptance criteria =====

    def test_after_a_dance_was_moved_titles_stay_under_their_dance(self):
        for grid in (None, self._dynamic()):
            with self.subTest(dynamic=grid is not None):
                self._fill(grid)
                self.table._reorder_dance("TG", "LW")
                self.win._on_strategy_changed(HEAT_ROUND, "proven")
                self.assertEqual(self._titles_by_dance(), {("LW", "LW"), ("TG", "TG")})
                self.assertEqual(self.table.current_dances(), ["TG", "LW"])

    def test_a_past_competition_comes_back_with_its_moved_dances(self):
        self._fill()
        self.table._reorder_dance("TG", "LW")
        self.win._stash_replay_work(0)
        self.win._restore_replay_work(0)
        self.assertEqual(self._titles_by_dance(), {("LW", "LW"), ("TG", "TG")})

    def test_a_dynamic_deck_stays_dynamic_and_keeps_its_spares(self):
        for replay in (False, True):
            with self.subTest(replay=replay):
                self._fill(self._dynamic())
                self.win.replay_active = replay
                self.win._on_strategy_changed(HEAT_ROUND, "proven")
                self.assertTrue(self.table.dynamic)
                self.assertEqual(self._spares(), ["spare"])

    def test_a_past_competition_comes_back_dynamic_and_with_its_spares(self):
        self._fill(self._dynamic())
        self.win._stash_replay_work(0)
        self.win._restore_replay_work(0)
        self.assertTrue(self.table.dynamic)
        self.assertEqual(self._spares(), ["spare"])

    # ===== Core behavior =====

    def test_a_spare_is_not_drawn_as_well(self):
        self._fill(self._dynamic())
        self.win._on_strategy_changed(HEAT_ROUND, "proven")
        self.assertIn(str(_entry("spare", "TG").path), self.win.suggester.used)

    def test_the_capacity_follows_the_heats_drawn(self):
        self._fill(self._dynamic(), heats=3)
        self.win._on_strategy_changed(HEAT_ROUND, "proven")
        self.assertEqual(self.table.dynamic_capacity, [3, 1])

    def test_a_spare_of_a_heat_that_is_gone_goes_with_it(self):
        self._fill(HeatGrid(True, [2, 1], {(HEAT_ROUND, 1, 0): [_entry("gone", "LW")],
                                           (HEAT_ROUND, 0, 0): [_entry("kept", "LW")]}),
                   heats=1)
        self.win._on_strategy_changed(HEAT_ROUND, "proven")
        self.assertEqual(self._spares(), ["kept"])
        self.assertEqual(list(self.table.dynamic_backups), [(HEAT_ROUND, 0, 0)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
