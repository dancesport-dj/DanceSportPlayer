"""A replaced slot is repainted where it is when the repaint runs.

Run:  .venv/Scripts/python.exe -m pytest tests/gui/table/test_drop_repaint.py -n0

The repaint after a drop is deferred one event-loop turn and used to go to
the row index of the drop. A row removed above it in between (a multi-drop
that also clears a duplicate) shifted the slot, so the slot kept showing the
old title and the row now at that index was painted over.
"""
import unittest

from shared.columns import COL_TITLE
from tests.gui.table.test_held_drop import _Base, _e, app


def _shown(t):
    return {m.entry.title: t.item(r, COL_TITLE).text() for r, m in t.row_meta.numbered()}


class ReplaceThenShiftTest(_Base):

    # ===== Core behavior =====
    def test_the_new_title_shows_on_its_slot_after_a_row_above_goes(self):
        t = self.party("A", "B", "C", "D")
        new = _e("X")
        t.suggester.lib.known[str(new.path)] = new
        self.assertTrue(t._replace_row_with_path(self.row_of(t, "B"), new.path))
        t.remove_rows([self.row_of(t, "A")])
        app.processEvents()
        self.assertEqual(_shown(t), {"X": "X", "C": "C", "D": "D"})

    def test_several_slots_filled_by_one_drop_report_one_change(self):
        # Review P1: each placed title reported its own change, so a 40-file
        # drop autosaved and pushed an undo step 40 times.
        t = self.party("A", "B", "C")
        reports = []
        t.set_change_callback(lambda: reports.append(True))
        for old, title in (("A", "X"), ("B", "Y")):
            new = _e(title)
            t.suggester.lib.known[str(new.path)] = new
            self.assertTrue(t._replace_row_with_path(self.row_of(t, old), new.path))
        app.processEvents()
        self.assertEqual(len(reports), 1)
        self.assertEqual(_shown(t), {"X": "X", "Y": "Y", "C": "C"})


if __name__ == "__main__":
    unittest.main()
