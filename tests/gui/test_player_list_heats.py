#!/usr/bin/env python3
"""A player list says which heat a title is played in.

Run:  .venv\\Scripts\\python.exe -m unittest tests.gui.test_player_list_heats -v

A WDSF running order restored from the session (seven Waltzes, then seven
Tangos, … in the Vorrunde) came back as a flat player list, and the Heat
column stayed blank: only the grid filled it. The heat of a title is its
place among the same dance in its round, so the list derives it from its own
order, the way it derives the ─── strips.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_player_heats_"))

from PySide6.QtWidgets import QApplication

from gui.table.playlist_table import PlaylistTable
from planner.models import MusicEntry
from shared.columns import COL_HEAT
from tests.qt_test_support import reap_widget


def _e(name, dance):
    return MusicEntry(path=Path(rf"C:\music\{name}.mp3"), title=name, dance=dance)


def _round(name, dances, heats):
    """Dance-major, as the app writes an m3u: every LW heat, then every TG …"""
    return [(name, _e(f"{name}-{d}{h}", d)) for d in dances for h in range(1, heats + 1)]


class PlayerListHeatsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def table(self, rounds):
        entries = [e for _, e in rounds]
        t = PlaylistTable()
        self.addCleanup(reap_widget, t)
        t.load_player_list(entries, "WDSF", play_cb=lambda *a: None,
                           sections={str(e.path): name for name, e in rounds})
        return t

    def heats(self, t):
        """{title: Heat cell} of every song row."""
        return {meta.entry.title: t.item(row, COL_HEAT).text()
                for row, meta in t.row_meta.numbered()}

    def test_a_restored_running_order_shows_its_heats(self):
        t = self.table(_round("Vorrunde", ["LW", "TG"], 3)
                       + _round("Finale", ["LW", "TG"], 1))
        heats = self.heats(t)
        self.assertEqual(heats["Vorrunde-LW1"], "Heat 1")
        self.assertEqual(heats["Vorrunde-LW3"], "Heat 3")
        self.assertEqual(heats["Vorrunde-TG2"], "Heat 2")
        # One heat per dance: nothing to tell apart.
        self.assertEqual(heats["Finale-LW1"], "")

    def test_a_title_far_from_its_round_counts_on_its_own(self):
        """Owner's report, 2026-12-20: a party list's quickstep played as
        "Gruppe 1" — another quickstep of its round stood at the very end of
        the list (a title a guest request moved there), so the round seemed to
        hold two. Heats count within one run of rows under a strip."""
        t = self.table(_round("Vorrunde", ["LW", "TG", "QS"], 1)
                       + _round("Finale", ["LW", "TG"], 1)
                       + [("Vorrunde", _e("moved QS", "QS"))])
        heats = self.heats(t)
        self.assertEqual(heats["Vorrunde-QS1"], "")
        self.assertEqual(heats["moved QS"], "")

    def test_a_training_list_with_a_heat_plan_shows_its_heats(self):
        """A competition training list (m3u with '# == Round (3 Heats) ==' markers)
        heads its strips '(3 heats, 6 songs)' from the plan — and left the Heat
        column blank, because only a player list with known rounds painted it."""
        rounds = (_round("Vorrunde", ["LW", "TG"], 3)
                  + _round("Finale", ["LW", "TG"], 1))
        t = PlaylistTable()
        self.addCleanup(reap_widget, t)
        t.load_warmup([e for _, e in rounds], "Training", style="", dance_class="S",
                      relax=True, play_cb=lambda *a: None, suggester=None,
                      heat_plan=[("Vorrunde", 3, 6), ("Finale", 1, 2)])
        heats = self.heats(t)
        self.assertEqual(heats["Vorrunde-LW1"], "Heat 1")
        self.assertEqual(heats["Vorrunde-LW3"], "Heat 3")
        self.assertEqual(heats["Vorrunde-TG2"], "Heat 2")
        self.assertEqual(heats["Finale-LW1"], "")

    def test_a_list_without_rounds_names_no_heats(self):
        """Without known rounds the strips name dances, and a run of seven
        Paso Dobles is seven Paso Dobles, not seven heats."""
        entries = [_e(f"PD{i}", "PD") for i in range(1, 4)]
        t = PlaylistTable()
        self.addCleanup(reap_widget, t)
        t.load_player_list(entries, "Paso", play_cb=lambda *a: None)
        t.player_sections = {}
        t.reload_warmup()
        self.assertEqual(set(self.heats(t).values()), {""})

    def test_a_dropped_title_renumbers_its_round(self):
        rounds = _round("Vorrunde", ["LW", "TG"], 2)
        t = self.table(rounds)
        entries = t.row_meta.entries()
        extra = _e("Dropped-LW", "LW")
        t.reload_warmup(entries[:1] + [extra] + entries[1:])
        heats = self.heats(t)
        self.assertEqual(heats["Vorrunde-LW1"], "Heat 1")
        self.assertEqual(heats["Dropped-LW"], "Heat 2")
        self.assertEqual(heats["Vorrunde-LW2"], "Heat 3")

    def test_a_rerolled_first_title_of_a_round_stays_in_its_round(self):
        """The strips know a round by its titles' paths: the new pick was
        unknown and slid under the strip before, with the next reload."""
        t = self.table(_round("Vorrunde", ["LW", "TG"], 1) + _round("Finale", ["LW", "TG"], 1))
        t.suggester = mock.Mock()
        t.suggester.similarity.return_value = None
        t.suggester.regenerate_warmup.return_value = _e("LW 9", "LW")
        row = next(r for r, m in t.row_meta.numbered() if m.entry.title == "Finale-LW1")
        t._regen(row)
        self.app.processEvents()
        self.assertEqual(t.row_meta[row].entry.title, "LW 9")
        self.assertEqual(t.round_at(row), "Finale")
        t.reload_warmup(t.row_meta.entries())
        self.assertEqual([t.round_at(r) for r, _m in t.row_meta.numbered()],
                         ["Vorrunde", "Vorrunde", "Finale", "Finale"])

    def test_a_title_pointed_at_another_file_stays_in_its_round(self):
        """🧭 Fix paths, a duplicate's Replace and a new recording put another
        file on the row: its round goes along, as with a ↺."""
        from gui.window.main_dupes import DuplicateCheckMixin
        t = self.table(_round("Vorrunde", ["LW", "TG"], 1) + _round("Finale", ["LW", "TG"], 1))
        row = next(r for r, m in t.row_meta.numbered() if m.entry.title == "Finale-LW1")
        self.assertTrue(DuplicateCheckMixin._replace_occurrence(
            mock.Mock(), t, row, _e("found elsewhere", "LW")))
        t.reload_warmup(t.row_meta.entries())
        self.assertEqual([t.round_at(r) for r, _m in t.row_meta.numbered()],
                         ["Vorrunde", "Vorrunde", "Finale", "Finale"])

    def test_one_paso_in_every_round_stays_in_each_round(self):
        """A Paso Doble may be played again (ALLOW_REPEAT), and a draw often
        runs the same one in every round. The sections are keyed by path, so
        all its copies took the LAST round's name: the Vorrunde's two PD heats
        moved under the Finale strip, and the Vorrunde showed no Paso."""
        paso = _e("Espana Cani", "PD")
        rounds = ([("Vorrunde", _e(f"Vorrunde-SA{h}", "SA")) for h in (1, 2)]
                  + [("Vorrunde", paso), ("Vorrunde", paso)]
                  + [("Finale", _e("Finale-SA1", "SA")), ("Finale", paso)])
        t = self.table(rounds)
        rows = t.row_meta.numbered()
        self.assertEqual(t.player_section_labels([m.entry for _, m in rows]),
                         [name for name, _ in rounds])
        self.assertEqual([t.item(r, COL_HEAT).text() for r, _ in rows],
                         ["Heat 1", "Heat 2", "Heat 1", "Heat 2", "", ""])


if __name__ == "__main__":
    unittest.main(verbosity=2)
