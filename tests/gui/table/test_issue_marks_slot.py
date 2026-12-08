#!/usr/bin/env python3
"""Live Check-Music marks belong to the row, not to the file.

Run:  py -m unittest tests.gui.table.test_issue_marks_slot -v

The same Paso Doble may be planned in the Vorrunde and in the Finale. The
"too short" rule is final-only, so only the final's row may turn red; keyed by
path, the Vorrunde row was painted red with the final's message (review B7b).
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_issue_slot_"))

from PySide6.QtWidgets import QApplication, QWidget

from gui.table.playlist_table import PlaylistTable
from gui.table.table_row_fill import C_ISSUE_BG
from planner.models import MusicEntry, RoundConfig
from shared.columns import COL_TITLE
from tests.qt_test_support import reap_widget

MUSIC = Path(tempfile.mkdtemp(prefix="dp_issue_slot_music_"))


def _e(name):
    path = MUSIC / f"{name}.mp3"
    path.write_bytes(b"x")
    return MusicEntry(path=path, title=name, dance="PD", duration=80)


class _Win(QWidget):
    """Stands in for MainWindow: a Paso Doble is too short in the final only."""

    def __init__(self):
        super().__init__()
        self._settings = {"app_mode": "both"}

    def track_issues(self, entry, probe_silence=False, in_final=False):
        return ["⏱ Short: 1:20"] if in_final else []

    def entry_takt(self, entry):
        return 0


class IssueMarkSlotTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def deck(self):
        win = _Win()
        t = PlaylistTable()
        t.setParent(win)
        self.addCleanup(reap_widget, win)
        pd = _e("PD 1")
        playlist = {"Vorrunde": [[pd]], "Finale": [[pd]]}
        rounds = [RoundConfig(name="Vorrunde", heats=1, tier="early"),
                  RoundConfig(name="Finale", heats=1, tier="final")]
        t.load(playlist, ["PD"], rounds, "S", play_cb=None, suggester=None,
               use_timbre=False, style="Latin")
        return t

    def red_rounds(self, t):
        return sorted(m.round_name for r, m in t.row_meta.numbered()
                      if t.item(r, COL_TITLE).background().color() == C_ISSUE_BG)

    # ===== Acceptance criteria =====
    def test_a_final_only_issue_paints_only_the_final_row(self):
        t = self.deck()
        t.refresh_issue_marks()
        self.assertEqual(self.red_rounds(t), ["Finale"])

    # ===== Core behavior =====
    def test_the_vorrunde_row_keeps_its_stripe_after_a_refill(self):
        t = self.deck()
        t.refresh_issue_marks()
        for r, m in t.row_meta.numbered():
            t._refill_row(r, m)
        self.assertEqual(self.red_rounds(t), ["Finale"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
