#!/usr/bin/env python3
"""↔ Resizing and hiding the columns of a deck / wishlist / party list.

Run:  py -m unittest tests.gui.test_playlist_columns -v

Two complaints, one header. Title could not be dragged at all — it was the one
column left on `Stretch`, and Qt does not let the user resize a stretched
section, so the handle beside Artist worked and the one beside Title did not.
And there was no way to put a column away: every list showed all ten, whether
its kind had any use for them (Heat and ↺ mean nothing in a wishlist).

So every column is Interactive, Title keeps soaking up the leftover width on a
resize (that is what Stretch was there for), and a right-click on the header
ticks columns on and off — remembered per KIND of list, so hiding Heat in one
wishlist hides it in all of them and leaves the decks alone.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_cols_"))

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QHeaderView

from gui.table.playlist_table import PlaylistTable
from shared.columns import (
    COL_ALBUM,
    COL_ARTIST,
    COL_BPM,
    COL_DANCE,
    COL_HEAT,
    COL_POP,
    COL_REGEN,
    COL_TITLE,
    N_COLS,
)
from tests.qt_test_support import reap_widget


class _TableTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def table(self, kind="playlist") -> PlaylistTable:
        t = PlaylistTable()
        t.list_kind = kind
        self.addCleanup(reap_widget, t)
        t.resize(900, 400)
        return t


class ResizableTest(_TableTest):

    def test_every_column_can_be_dragged(self):
        """Stretch is not draggable — that is why Title's handle did nothing."""
        hh = self.table().horizontalHeader()
        for c in range(N_COLS):
            self.assertEqual(hh.sectionResizeMode(c),
                             QHeaderView.ResizeMode.Interactive,
                             f"column {c} is not user-resizable")

    def test_the_title_column_still_takes_the_leftover_width(self):
        """What Stretch was for: no empty gap on the right of the table."""
        t = self.table()
        t.show()
        t.resize(1500, 400)   # every column shows in a bare table
        QApplication.processEvents()
        others = sum(t.columnWidth(c) for c in range(N_COLS)
                     if c != COL_TITLE and not t.isColumnHidden(c))
        self.assertAlmostEqual(t.columnWidth(COL_TITLE),
                               t.viewport().width() - others, delta=2)

    def test_a_narrower_table_shrinks_the_title_not_the_rest(self):
        t = self.table()
        t.show()
        t.resize(1500, 400)
        QApplication.processEvents()
        artist = t.columnWidth(COL_ARTIST)
        wide = t.columnWidth(COL_TITLE)
        t.resize(1300, 400)
        QApplication.processEvents()
        self.assertEqual(t.columnWidth(COL_ARTIST), artist)
        self.assertLess(t.columnWidth(COL_TITLE), wide)

    def test_a_dragged_width_survives_until_the_table_is_resized(self):
        t = self.table()
        t.show()
        t.resize(1000, 400)
        QApplication.processEvents()
        t.setColumnWidth(COL_ARTIST, 320)
        QApplication.processEvents()
        self.assertEqual(t.columnWidth(COL_ARTIST), 320)


class HideColumnsTest(_TableTest):

    def test_a_hidden_column_is_hidden(self):
        t = self.table()
        t.set_hidden_columns([COL_HEAT, COL_POP])
        self.assertTrue(t.isColumnHidden(COL_HEAT))
        self.assertTrue(t.isColumnHidden(COL_POP))
        self.assertFalse(t.isColumnHidden(COL_DANCE))

    def test_what_is_hidden_reads_back(self):
        t = self.table()
        t.set_hidden_columns([COL_POP, COL_HEAT])
        self.assertEqual(t.hidden_columns(), [COL_HEAT, COL_POP])

    def test_showing_them_again_restores_the_width_they_had(self):
        """A column that comes back 0 px wide reads as still missing."""
        t = self.table()
        t.show()
        t.resize(1000, 400)
        QApplication.processEvents()
        was = t.columnWidth(COL_POP)
        t.set_hidden_columns([COL_POP])
        t.set_hidden_columns([])
        QApplication.processEvents()
        self.assertFalse(t.isColumnHidden(COL_POP))
        self.assertEqual(t.columnWidth(COL_POP), was)

    def test_the_title_column_cannot_be_put_away(self):
        """Without it a row cannot be told apart from any other."""
        t = self.table()
        t.set_hidden_columns([COL_TITLE, COL_POP])
        self.assertFalse(t.isColumnHidden(COL_TITLE))
        self.assertEqual(t.hidden_columns(), [COL_POP])

    def test_the_leftover_width_is_re_shared_when_a_column_goes(self):
        t = self.table()
        t.show()
        t.resize(1700, 400)   # every column shows in a bare table
        QApplication.processEvents()
        before = t.columnWidth(COL_TITLE)
        t.set_hidden_columns([COL_DANCE, COL_HEAT, COL_POP])
        QApplication.processEvents()
        self.assertGreater(t.columnWidth(COL_TITLE), before)


class ColumnWidthTest(_TableTest):
    """A dragged width is worth keeping — the seeded defaults are a starting
    point, not the operator's choice."""

    def flush(self, t):
        """Fire the debounce the way Qt would — only if a save is pending."""
        if t.width_timer.isActive():
            t.width_timer.stop()
            t.width_timer.timeout.emit()

    def test_the_widths_read_back_for_every_column_but_title(self):
        t = self.table()
        w = t.column_widths()
        self.assertEqual(sorted(w), [c for c in range(N_COLS)
                                     if c != COL_TITLE])
        self.assertEqual(w[COL_ARTIST], t.columnWidth(COL_ARTIST))

    def test_title_is_never_saved(self):
        """It is the leftover width, recomputed on every resize — storing it
        would only fight _fill_title_column on the next start."""
        self.assertNotIn(COL_TITLE, self.table().column_widths())

    def test_a_saved_width_is_applied(self):
        t = self.table()
        t.set_column_widths({COL_ARTIST: 321, COL_BPM: 77})
        self.assertEqual(t.columnWidth(COL_ARTIST), 321)
        self.assertEqual(t.columnWidth(COL_BPM), 77)

    def test_json_string_keys_survive_the_round_trip(self):
        """gui_settings.json has no integer keys."""
        t = self.table()
        t.set_column_widths({"3": 210, "5": 64})
        self.assertEqual(t.columnWidth(COL_ARTIST), 210)
        self.assertEqual(t.columnWidth(COL_BPM), 64)

    def test_a_damaged_width_is_left_out_and_the_others_apply(self):
        """load_settings only checks that `column_widths` is a dict; a value of
        the wrong kind inside it stopped the window from being built."""
        t = self.table()
        before = t.columnWidth(COL_POP)
        t.set_column_widths({"x": 90, str(COL_POP): None, str(COL_BPM): [1], "3": 210})
        self.assertEqual(t.columnWidth(COL_ARTIST), 210)
        self.assertEqual(t.columnWidth(COL_POP), before)
        t.set_column_widths([210])
        self.assertEqual(t.columnWidth(COL_ARTIST), 210)

    def test_a_hidden_column_keeps_the_width_it_had(self):
        """Qt reports 0 for a hidden section; saving that would bring the column
        back as an invisible sliver."""
        t = self.table()
        t.set_column_widths({COL_POP: 90})
        t.set_hidden_columns([COL_POP])
        self.assertEqual(t.column_widths()[COL_POP], 90)

    def test_dragging_a_column_tells_the_window(self):
        t = self.table(kind="wishlist")
        seen = []
        t.set_widths_callback(lambda kind, w: seen.append((kind, w)))
        t.setColumnWidth(COL_ARTIST, 260)
        self.flush(t)
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][0], "wishlist")
        self.assertEqual(seen[0][1][COL_ARTIST], 260)
        self.assertEqual(t.column_widths()[COL_ARTIST], 260)

    def test_a_whole_drag_saves_once_not_once_per_pixel(self):
        t = self.table()
        seen = []
        t.set_widths_callback(lambda kind, w: seen.append(w))
        for px in range(200, 240):
            t.setColumnWidth(COL_ARTIST, px)
        self.flush(t)
        self.assertEqual(len(seen), 1, f"{len(seen)} saves for one drag")

    def test_the_title_soaking_up_width_is_not_a_save(self):
        """_fill_title_column resizes a section on every table resize — that is
        the app's own doing, not the user's."""
        t = self.table()
        t.show()
        seen = []
        t.set_widths_callback(lambda kind, w: seen.append(w))
        t.resize(1000, 400)
        QApplication.processEvents()
        t.resize(700, 400)
        QApplication.processEvents()
        self.flush(t)
        self.assertEqual(seen, [])

    def test_applying_saved_widths_is_not_a_save_either(self):
        t = self.table()
        seen = []
        t.set_widths_callback(lambda kind, w: seen.append(w))
        t.set_column_widths({COL_ARTIST: 300})
        self.flush(t)
        self.assertEqual(seen, [])


class ColumnMenuTest(_TableTest):

    def test_the_header_offers_a_tick_per_column(self):
        t = self.table()
        menu = t.build_column_menu()
        # A column tick carries its column in data(); the short-dance-names
        # option under them is checkable too, and carries none.
        ticks = {a.text(): a for a in menu.actions() if a.data() is not None}
        self.assertEqual(len(ticks), N_COLS - 1)   # Title is not offered
        self.assertTrue(all(a.isChecked() for a in ticks.values()))
        menu.deleteLater()

    def test_a_tick_hides_the_column_and_tells_the_window(self):
        t = self.table(kind="wishlist")
        seen = []
        t.set_columns_callback(lambda kind, hidden: seen.append((kind, hidden)))
        menu = t.build_column_menu()
        act = next(a for a in menu.actions()
                   if a.isCheckable() and a.data() == COL_REGEN)
        act.trigger()
        self.assertTrue(t.isColumnHidden(COL_REGEN))
        self.assertEqual(seen, [("wishlist", [COL_REGEN])])
        menu.deleteLater()

    def test_ticking_it_back_on_says_so_too(self):
        t = self.table(kind="party")
        seen = []
        t.set_hidden_columns([COL_REGEN])
        t.set_columns_callback(lambda kind, hidden: seen.append((kind, hidden)))
        menu = t.build_column_menu()
        act = next(a for a in menu.actions()
                   if a.isCheckable() and a.data() == COL_REGEN)
        self.assertFalse(act.isChecked())
        act.trigger()
        self.assertFalse(t.isColumnHidden(COL_REGEN))
        self.assertEqual(seen, [("party", [])])
        menu.deleteLater()

    def test_the_menu_names_the_columns_the_way_the_header_does(self):
        t = self.table()
        menu = t.build_column_menu()
        texts = [a.text() for a in menu.actions() if a.isCheckable()]
        self.assertIn("Artist", texts)
        self.assertNotIn("Title", texts)
        menu.deleteLater()


class ColumnOrderTest(_TableTest):
    """Columns are dragged into another order, like the library's — and Album
    starts beside Title, so a ticked-on Album reads Artist · Title · Album."""

    def visual(self, t) -> list[int]:
        hh = t.horizontalHeader()
        return [hh.logicalIndex(v) for v in range(hh.count())]

    def test_album_starts_right_after_title(self):
        order = self.visual(self.table())
        self.assertEqual(order[order.index(COL_ARTIST):order.index(COL_ARTIST) + 3],
                         [COL_ARTIST, COL_TITLE, COL_ALBUM])

    def test_the_header_sections_can_be_dragged(self):
        self.assertTrue(self.table().horizontalHeader().sectionsMovable())

    def test_the_order_reads_back(self):
        t = self.table()
        self.assertEqual(t.column_order(), self.visual(t))
        self.assertEqual(sorted(t.column_order()), list(range(N_COLS)))

    def test_dragging_a_column_tells_the_window(self):
        t = self.table(kind="wishlist")
        seen = []
        t.set_column_order_callback(lambda kind, order: seen.append((kind, order)))
        hh = t.horizontalHeader()
        hh.moveSection(hh.visualIndex(COL_BPM), hh.visualIndex(COL_ARTIST))
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][0], "wishlist")
        self.assertEqual(seen[0][1], t.column_order())
        self.assertLess(seen[0][1].index(COL_BPM), seen[0][1].index(COL_ARTIST))

    def test_a_saved_order_is_applied_and_is_not_a_save(self):
        t = self.table()
        seen = []
        t.set_column_order_callback(lambda kind, order: seen.append(order))
        want = list(t.column_order())
        want.remove(COL_POP)
        want.insert(1, COL_POP)
        t.set_column_order(want)
        self.assertEqual(self.visual(t), want)
        self.assertEqual(seen, [])

    def test_json_string_entries_count(self):
        t = self.table()
        want = list(t.column_order())
        want.remove(COL_POP)
        want.insert(1, COL_POP)
        t.set_column_order([str(c) for c in want])
        self.assertEqual(self.visual(t), want)

    def test_a_stale_order_is_ignored(self):
        """Saved before a column was added: it does not name every column."""
        t = self.table()
        before = t.column_order()
        t.set_column_order(list(range(N_COLS - 1)))
        self.assertEqual(self.visual(t), before)

    def test_every_column_can_be_dragged_including_dance_and_regen(self):
        """Nothing is pinned: Dance may leave the left edge and ↺ the right one,
        and a saved order is applied exactly as it is."""
        t = self.table()
        hh = t.horizontalHeader()
        target = self.visual(t).index(COL_BPM)
        hh.moveSection(hh.visualIndex(COL_DANCE), target)
        self.assertEqual(self.visual(t)[target], COL_DANCE)
        hh.moveSection(hh.visualIndex(COL_REGEN), 1)
        self.assertEqual(self.visual(t)[1], COL_REGEN)
        want = [c for c in range(N_COLS) if c != COL_DANCE] + [COL_DANCE]
        t.set_column_order(want)
        self.assertEqual(self.visual(t), want)

    def test_a_header_row_follows_the_leftmost_column(self):
        """The header is one filled band whose label sits in the leftmost
        column - after a drag that is another column, and the band stays."""
        t = self.table()
        bg = QColor("#223344")
        row = t._add_span_row("Waltz", bg, QColor("#ffffff"), True)
        self.assertEqual(t.item(row, COL_DANCE).text(), "Waltz")
        hh = t.horizontalHeader()
        hh.moveSection(hh.visualIndex(COL_DANCE), 3)
        left = hh.logicalIndex(0)
        self.assertNotEqual(left, COL_DANCE)
        self.assertEqual(t.item(row, left).text(), "Waltz")
        self.assertEqual(t.item(row, COL_DANCE).text(), "")
        for c in range(N_COLS):
            self.assertEqual(t.item(row, c).background().color(), bg,
                             f"column {c} is not part of the header band")

    def label_width(self, t, row) -> int:
        """How wide the header's label may run before it is cut with an "…"."""
        return t.visualRect(t.model().index(row, t.horizontalHeader().logicalIndex(0))).width()

    def band_width(self, t, row, stop=None) -> int:
        """The sections from the left edge up to `stop`, a logical column."""
        hh = t.horizontalHeader()
        end = hh.count() if stop is None else hh.visualIndex(stop)
        return sum(hh.sectionSize(hh.logicalIndex(v)) for v in range(end))

    def test_a_round_label_is_not_cut_at_the_first_column(self):
        """The label reads "Vorrunde (5 songs, ~12:41)": cut at the Dance column
        it was "Vorrun…", and the songs and the time were gone."""
        t = self.table()
        row = t._add_span_row("Vorrunde  (5 songs, ~12:41)", QColor("#223344"),
                              QColor("#ffffff"), True, collapsible=True)
        self.assertEqual(self.label_width(t, row), self.band_width(t, row))

    def test_a_label_with_a_regen_button_stops_at_the_button(self):
        t = self.table()
        row = t._add_span_row("Waltz", QColor("#223344"), QColor("#ffffff"), True,
                              regen_cb=lambda: None)
        self.assertEqual(self.label_width(t, row), self.band_width(t, row, COL_REGEN))
        self.assertIsNotNone(t.cellWidget(row, COL_REGEN))

    def test_the_label_keeps_its_room_after_a_column_drag(self):
        t = self.table()
        plain = t._add_span_row("Vorrunde", QColor("#223344"), QColor("#ffffff"), True,
                                collapsible=True)
        regen = t._add_span_row("Waltz", QColor("#223344"), QColor("#ffffff"), True,
                                regen_cb=lambda: None)
        hh = t.horizontalHeader()
        hh.moveSection(hh.visualIndex(COL_DANCE), 3)
        self.assertEqual(self.label_width(t, plain), self.band_width(t, plain))
        self.assertEqual(self.label_width(t, regen), self.band_width(t, regen, COL_REGEN))
        hh.moveSection(hh.visualIndex(COL_REGEN), 3)
        self.assertEqual(self.label_width(t, regen), self.band_width(t, regen, COL_REGEN))


if __name__ == "__main__":
    unittest.main(verbosity=2)
