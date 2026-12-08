#!/usr/bin/env python3
"""≈ in the Class column: a title that sounds at least 70 % like its round's
first title.

Run:  py -m unittest tests.gui.table.test_class_cell_similar -v

docs/manual-planner/02-planning.md, "Reading a deck": "A leading ≈ marks a
title that sounds at least 70 % like the round's first title."

The similarity is the one the deck's suggester recorded for the title in its
round (what Generate measures against the round's anchor); here it is
recorded by hand, so the cell is tested, not the timbre measurement.
"""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_class_cell_"))

from PySide6.QtWidgets import QApplication

from gui.common import C_DEFAULT, C_SIM_FG
from gui.table.playlist_table import PlaylistTable
from planner.generate.suggester import PlaylistSuggester
from planner.models import MusicEntry, RoundConfig
from shared.columns import COL_CLASS
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])
DIR = Path(tempfile.mkdtemp(prefix="dp_class_cell_m_"))
ROUND = "Finale"


def entry(title: str, classes=None) -> MusicEntry:
    path = DIR / f"{title}.mp3"
    path.write_bytes(title.encode())
    return MusicEntry(path=path, title=title, dance="LW", duration=150,
                      classes_ok=classes)


class ClassCellTest(unittest.TestCase):

    def class_cell(self, similarity, classes=None):
        """The Class cell of the round's one title, with `similarity`
        recorded for it in that round."""
        song = entry(f"Song {similarity} {classes}", classes)
        suggester = PlaylistSuggester(None)
        suggester.set_similarity(song, ROUND, similarity)
        table = PlaylistTable()
        self.addCleanup(reap_widget, table)
        table.load({ROUND: [[song]]}, ["LW"], [RoundConfig(name=ROUND, heats=1, tier="final")],
                   "S", play_cb=None, suggester=suggester, use_timbre=False,
                   style="Standard")
        [row] = [r for r, m in enumerate(table.row_meta) if m and m.entry]
        return table.item(row, COL_CLASS)

    # ===== Acceptance criteria =====

    def test_a_title_at_seventy_percent_gets_the_marker(self):
        self.assertEqual(self.class_cell(0.7).text(), "≈")

    def test_a_title_below_seventy_percent_gets_none(self):
        self.assertEqual(self.class_cell(0.69).text(), "")

    # ===== Core behavior =====

    def test_the_marker_leads_the_class_tags_in_green(self):
        cell = self.class_cell(0.95, ["B", "A", "S"])
        self.assertEqual(cell.text(), "≈ [B,A,S]")
        self.assertEqual(cell.foreground().color(), C_SIM_FG)

    def test_class_tags_alone_keep_the_default_colour(self):
        cell = self.class_cell(0.5, ["B", "A", "S"])
        self.assertEqual(cell.text(), "[B,A,S]")
        self.assertEqual(cell.foreground().color(), C_DEFAULT)

    # ===== Coverage and null checks =====

    def test_an_unmeasured_title_gets_no_marker(self):
        self.assertEqual(self.class_cell(None).text(), "")


if __name__ == "__main__":
    unittest.main()
