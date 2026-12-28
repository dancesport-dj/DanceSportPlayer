#!/usr/bin/env python3
"""An edit of a dynamic deck redraws only the rows it changed.

Run:  py -m unittest tests.gui.table.test_deck_edit_in_place -v

A deck of 200 titles took half a second per edit while every edit drew all rows
anew (review 2026-12-22, TB8). What an edit leaves on screen must still be what
drawing the whole deck would show: each edit here is followed by such a redraw,
and the two are compared cell by cell.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_edit_in_place_"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

import gui.table.table_dynamic as dyn
import gui.table.table_dynamic_rounds as dyn_rounds
from gui.table.playlist_table import PlaylistTable
from gui.table.row_buttons import BUTTON_ROLE, LOOK_ROLE, PATH_ROLE
from gui.table.star_rating import RATING_ROLE
from gui.table.table_load import HeatGrid
from planner.models import MusicEntry, RoundConfig
from shared.columns import COL_PLAY, COL_POP, COL_REGEN, COL_TITLE
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)

DANCES = ["LW", "TG", "WW"]
ROLES = (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole, RATING_ROLE,
         BUTTON_ROLE, LOOK_ROLE, PATH_ROLE)


def _cell(table, row, col):
    it = table.item(row, col)
    if it is None:
        return None
    return ([it.data(role) or None for role in ROLES], it.background().color().name(),
            it.foreground().color().name(), it.font().bold(), it.flags(),
            it.icon().isNull(), table.rowSpan(row, col), table.columnSpan(row, col))


def _shown(table):
    """Everything the table shows and knows about its rows, row by row."""
    rows = [(table.rowHeight(r), table.isRowHidden(r),
             table.cellWidget(r, COL_REGEN) is not None,
             [_cell(table, r, c) for c in range(table.columnCount())])
            for r in range(table.rowCount())]
    books = {name: getattr(table, name) for name in (
        "row_round_hdr", "row_dance_hdr", "round_hdr_rows", "dance_hdr_rows",
        "dance_hdr_dance", "row_round_name", "collapsed", "hdr_base_text",
        "hdr_plain_text", "hdr_text_col", "loaded_dances", "loaded_rounds",
        "round_pools_by_name", "current_play_row")}
    return (rows, books, list(table.row_meta),
            sorted({i.row() for i in table.selectedIndexes()}))


class DeckEditInPlaceTest(unittest.TestCase):

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="dp_edit_titles_"))
        for module in (dyn, dyn_rounds):
            patcher = mock.patch.object(module, "show_toast")
            patcher.start()
            self.addCleanup(patcher.stop)
        self.table = PlaylistTable()
        self.addCleanup(reap_widget, self.table)
        self.table.confirm_delete = lambda *_a: True
        self.entries = {}
        heats = [[self.title(d, h) for d in DANCES] for h in range(4)]
        heats[1][1] = None
        final = [[self.title(d, 10 + h) for d in DANCES] for h in range(1)]
        playlist = {"Vorrunde": heats, "Finale": final}
        self.table.load(
            playlist, DANCES, [RoundConfig(name=n, tier=1, heats=len(h)) for n, h in playlist.items()],
            "S", play_cb=mock.Mock(), suggester=None, use_timbre=False, style="Standard",
            grid=HeatGrid(dynamic=True, capacity=[4, 1],
                          backups={("Finale", 0, 0): [self.title("LW", 20), self.title("LW", 21)]}))

    def title(self, dance, n):
        path = self.folder / f"{dance}{n}.mp3"
        path.write_bytes(b"x")
        entry = MusicEntry(path=path, title=f"{dance} {n}", dance=dance, bpm=30, duration=100 + n)
        self.entries[entry.title] = entry
        return entry

    def row(self, title):
        return next(r for r, m in self.table.row_meta.numbered() if m.entry.title == title)

    def assert_like_a_full_load(self, step):
        """What the edit left is what drawing the whole deck shows."""
        edited = _shown(self.table)
        with mock.patch.object(self.table, "_edit_deck_in_place", return_value=False):
            self.table._rebuild_dynamic()
        drawn = _shown(self.table)
        for row, (got, want) in enumerate(zip(edited[0], drawn[0], strict=True)):
            self.assertEqual(got, want, f"{step}: row {row}")
        self.assertEqual(edited[1:], drawn[1:], step)

    def edits(self):
        t = self.table
        return [
            ("a heat added", lambda: t._add_dynamic_heat(self.row("LW 0"))),
            ("a heat removed", lambda: t._remove_dynamic_heat(self.row("LW 1"))),
            ("the first heat removed", lambda: t._remove_dynamic_heat(self.row("LW 0"))),
            ("a backup removed", lambda: t._remove_dynamic_backup(self.row("LW 20"))),
            ("a heat added to the final", lambda: t._add_dynamic_heat(self.row("LW 10"))),
            ("a round put in", lambda: t._insert_dynamic_round(0)),
            ("a dance taken out of a round",
             lambda: t._remove_dance_from_round("Vorrunde", "TG")),
            ("dances swapped", lambda: t._reorder_dance("WW", "LW")),
            ("a dance taken out everywhere", lambda: t._remove_dance_everywhere("TG")),
            ("compact view", lambda: t.set_grouping(1)),
            ("a heat added in compact view", lambda: t._add_dynamic_heat(self.row("LW 2"))),
            ("no headers", lambda: t.set_grouping(2)),
            ("a heat removed without headers",
             lambda: t._remove_dynamic_heat(self.row("LW 3"))),
            ("headers again", lambda: t.set_grouping(0)),
        ]

    def test_every_edit_leaves_what_a_full_load_shows(self):
        self.table.marked_paths = {str(self.entries["WW 2"].path)}
        self.table.pinned_paths = {str(self.entries["LW 3"].path)}
        self.table._rebuild_dynamic()
        for step, edit in self.edits():
            edit()
            self.assert_like_a_full_load(step)

    def test_played_and_playing_titles_keep_their_marks(self):
        t = self.table
        t.play_hl_enabled = True
        t.current_play_row = self.row("WW 2")
        t.mark_path_played(str(self.entries["LW 0"].path))
        t.mark_path_played(str(self.entries["WW 3"].path))
        for step, edit in self.edits():
            edit()
            self.assertEqual(t.current_play_row, self.row("WW 2"), step)
            self.assert_like_a_full_load(step)

    def test_the_find_tint_and_the_selection_go_with_an_edit(self):
        self.table._mark_find_rows([self.row("LW 2"), self.row("WW 3")])
        self.table.selectRow(self.row("WW 2"))
        self.table._add_dynamic_heat(self.row("LW 0"))
        self.assertEqual(self.table.currentRow(), -1)
        self.assert_like_a_full_load("a heat added")

    def test_a_dragged_column_keeps_the_headers_whole(self):
        header = self.table.horizontalHeader()
        header.moveSection(header.visualIndex(COL_TITLE), 0)
        self.table._add_dynamic_heat(self.row("LW 0"))
        self.assert_like_a_full_load("a heat added")

    def test_a_row_changed_without_being_drawn_is_drawn(self):
        """A title put into a slot by data only, as a drop does it."""
        self.table.playlist["Vorrunde"][2][0] = new = self.title("LW", 30)
        self.table.row_meta[self.row("LW 2")].entry = new
        self.table._rebuild_dynamic()
        self.assertIn("LW 30", self.table.item(self.row("LW 30"), COL_TITLE).text())
        self.assert_like_a_full_load("a title replaced")

    def test_what_became_known_since_shows_with_an_edit(self):
        """Play counts of a rescan and an analysed play length repaint no row."""
        self.entries["LW 2"].popularity = 7
        self.table.play_secs_cb = lambda entry: entry.duration - 20
        self.table.short_secs_cb = lambda _dance, _round: 90
        self.table._add_dynamic_heat(self.row("LW 0"))
        self.assertEqual(self.table.item(self.row("LW 2"), COL_POP).text(), "★7")
        self.assert_like_a_full_load("a heat added")

    def test_a_folded_round_opens_with_an_edit(self):
        self.table._on_header_click(0, 0)
        self.table._add_dynamic_heat(0)
        self.assertEqual(self.table.collapsed, set())
        self.assertFalse(self.table.isRowHidden(2))

    def test_the_reroll_button_of_a_moved_header_rerolls_its_dance(self):
        self.table._add_dynamic_heat(self.row("LW 0"))
        header = next(r for r, d in self.table.dance_hdr_dance.items()
                      if d == "WW" and self.table.row_round_name[r] == "Finale")
        with mock.patch.object(self.table, "_regen_dance") as regen:
            self.table.cellWidget(header, COL_REGEN).layout().itemAt(0).widget().click()
        regen.assert_called_once_with("Finale", 2, "WW")

    def test_only_the_new_rows_are_drawn(self):
        with mock.patch.object(self.table, "fill_song_row",
                               wraps=self.table.fill_song_row) as fill:
            self.table._add_dynamic_heat(self.row("LW 0"))
        self.assertEqual(fill.call_count, len(DANCES))

    def test_a_missing_file_keeps_its_mark(self):
        """Review 2026-12-24 DP7: the ❗ of a kept row turned into a ▶."""
        t = self.table
        row = self.row("WW 2")
        gone = t.row_meta[row].entry.path
        gone.unlink()
        t.refresh_paths([gone])
        self.assertEqual(t.item(row, COL_PLAY).data(BUTTON_ROLE), "❗")
        t._add_dynamic_heat(self.row("LW 0"))
        self.assertEqual(t.item(self.row("WW 2"), COL_PLAY).data(BUTTON_ROLE), "❗")

    def test_the_marker_leaves_a_title_that_stopped(self):
        t = self.table
        t.current_play_row = self.row("WW 2")
        t._set_play_glyph(t.current_play_row, True)
        t.current_play_row = -1
        t._add_dynamic_heat(self.row("LW 0"))
        self.assertEqual(t.item(self.row("WW 2"), COL_PLAY).data(BUTTON_ROLE), "▶")


if __name__ == "__main__":
    unittest.main()
