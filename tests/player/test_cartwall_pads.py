"""The cartwall's pads on their own: the pad widget, its dialogs and editors.

The key picker, the shortcuts dialog, the pad widget and its edit lock, the
colour swatch, the pad length, the pad dialog, the typed values and the
multi-select. The wall as a whole (grid, running pads, shape, colours, keys,
file, fade, pages) is in tests.player.test_cartwall_ui.

Text is asserted, never rendering: the offscreen QPA has no fonts.
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_cartpads_"))

from PySide6.QtCore import QEvent, QMimeData, QPoint, Qt, QUrl
from PySide6.QtGui import QDropEvent, QKeyEvent, QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel

from planner.playing import cartwall as pc
from player.dialogs import cart_pad_dialog as cpd
from player.widgets import cart_edit, cart_keys
from player.widgets import cart_pad as cp
from player.widgets import cartwall as gc
from shared import ask
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)

# A file that really exists — a pad whose sample is missing is painted grey, so
# the colour tests would otherwise all be testing the "⚠ gone" style.
SAMPLE = os.path.join(tempfile.mkdtemp(prefix="dp_cartfx_"), "tusch.mp3")
open(SAMPLE, "wb").close()


def _hex(rgb):
    """An (r, g, b[, a]) band colour as the "#rrggbb" the stylesheets carry."""
    r, g, b = rgb[:3]
    return f"#{r:02x}{g:02x}{b:02x}"


def _drop(widget, mime):
    event = QDropEvent(QPoint(4, 4), Qt.DropAction.CopyAction, mime,
                       Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    widget.dropEvent(event)
    return event


def _local(*parts: str) -> str:
    """A file path as this system writes it: C:\\s\\a.mp3 on Windows,
    /s/a.mp3 elsewhere. A Windows path in a file URL reads as /C:\\s\\a.mp3
    on macOS and Linux."""
    return os.path.join("C:\\" if sys.platform == "win32" else "/", *parts)


def _url_mime(*paths):
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(p) for p in paths])
    return mime



class KeyPickerTest(unittest.TestCase):
    """Press it, learn it, or ✕ it."""

    def setUp(self):
        self.p = cart_keys.KeyPicker("Ctrl+1")

    def tearDown(self):
        self.p.deleteLater()

    def test_it_opens_on_the_key_it_was_given(self):
        self.assertEqual(self.p.sequence(), "Ctrl+1")

    def test_the_cross_clears_the_key(self):
        seen = []
        self.p.changed.connect(lambda: seen.append(True))
        self.p._on_clear()
        self.assertEqual(self.p.sequence(), "")
        self.assertEqual(len(seen), 1)

    def test_a_key_still_being_learned_keeps_the_old_one_for_the_dialog(self):
        """#80: OK while Learn was armed read the emptied field and wiped
        the stored key."""
        self.p.learn.click()
        self.assertEqual(self.p.sequence(), "Ctrl+1")

    def test_a_learned_key_is_kept_and_reported(self):
        seen = []
        self.p.changed.connect(lambda: seen.append(True))
        self.p.learn.click()
        QTest.keyClick(self.p.edit, Qt.Key.Key_F9)
        self.assertEqual(self.p.sequence(), "F9")
        self.assertEqual(self.p.learn.text(), "Learn")
        self.assertTrue(seen)


class ShortcutsDialogTest(unittest.TestCase):
    """The wall's tab of the ⌨ Keys window: two layers, and the clashes
    marked before they bite."""

    def _dialog(self, pages, slot_keys=pc.SLOT_KEYS, grid=(4, 4)):
        dlg = cart_keys.CartKeysPanel(grid, pages, slot_keys)
        self.addCleanup(dlg.deleteLater)
        return dlg

    def test_it_lists_a_row_per_slot_and_a_row_per_pad_on_every_page(self):
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")}),
                 pc.Page(pads={(1, 1): pc.CartPad(path="b.mp3"),
                               (2, 2): pc.CartPad(path="c.mp3")})]
        dlg = self._dialog(pages)
        self.assertEqual(len(dlg.slot_pickers), 16)     # 4 × 4
        self.assertEqual(len(dlg.pad_pickers), 3)

    def test_it_opens_on_the_keys_the_wall_is_using(self):
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3",
                                                  shortcut="Ctrl+Shift+T")})]
        dlg = self._dialog(pages, slot_keys=("F5", "F6"))
        self.assertEqual(dlg.slot_keys(), ("F5", "F6"))
        self.assertEqual(dlg.pad_keys(), {(0, 0, 0): "Ctrl+Shift+T"})

    def test_a_wall_with_no_pads_still_opens(self):
        dlg = self._dialog([pc.blank_page()])
        self.assertEqual(dlg.pad_keys(), {})

    def test_a_slot_key_a_pad_already_took_is_marked_not_the_pad(self):
        """The order mirrors the wall: pads first, so the SLOT is the loser."""
        pages = [pc.Page(pads={(0, 3): pc.CartPad(path="a.mp3",
                                                  shortcut="Ctrl+1")})]
        dlg = self._dialog(pages)
        self.assertEqual(dlg.slot_warnings[0].text(), "⚠ already used by a (p1)")
        self.assertEqual(dlg.pad_pickers[0][2].text(), "")
        self.assertIn("1 key claimed twice", dlg.clash.text())

    def test_a_learned_key_is_checked_for_clashes_at_once(self):
        dlg = self._dialog([pc.blank_page()])
        picker = dlg.slot_pickers[4]
        picker.learn.click()
        QTest.keyClick(picker.edit, Qt.Key.Key_1,
                       Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(dlg.slot_warnings[4].text(), "⚠ already used by Slot 1")

    def test_two_slots_on_one_key_mark_the_second(self):
        dlg = self._dialog([pc.blank_page()])
        dlg.slot_pickers[4].set_sequence("Ctrl+1")
        dlg._refresh_conflicts()
        self.assertEqual(dlg.slot_warnings[0].text(), "")
        self.assertEqual(dlg.slot_warnings[4].text(), "⚠ already used by Slot 1")

    def test_a_pad_that_has_the_key_is_named_by_its_label(self):
        pages = [pc.Page(), pc.Page(pads={(0, 0): pc.CartPad(
            path="a.mp3", label="Tusch", shortcut="F13")})]
        dlg = self._dialog(pages)
        dlg.slot_pickers[2].set_sequence("F13")
        dlg._refresh_conflicts()
        self.assertEqual(dlg.slot_warnings[2].text(),
                         "⚠ already used by Tusch (p2)")

    def test_a_key_outside_the_wall_is_marked_with_what_it_does(self):
        """A desk key or a key of the app's own on a pad too is ambiguous to
        Qt: neither fires. The row says which action has it."""
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3", shortcut="F13")})]
        dlg = cart_keys.CartKeysPanel((4, 4), pages, pc.SLOT_KEYS,
                               taken={"F13": "⏭  Next title",
                                      "Ctrl+S": "Save the focused playlist"})
        self.addCleanup(dlg.deleteLater)
        self.assertEqual(dlg.pad_pickers[0][2].text(),
                         "⚠ The app uses this key: ⏭  Next title")
        dlg.slot_pickers[1].set_sequence("Ctrl+S")
        dlg._refresh_conflicts()
        self.assertEqual(dlg.slot_warnings[1].text(),
                         "⚠ The app uses this key: Save the focused playlist")
        self.assertIn("2 keys claimed twice", dlg.clash.text())

    def test_the_rows_fit_the_window_warning_and_all(self):
        """No row wider than the window: Learn, ✕ and the warning in view."""
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3", shortcut="F13")})]
        dlg = cart_keys.CartKeysPanel((2, 8), pages, pc.SLOT_KEYS,
                               taken={"F13": "🔉↓  Fade out now"})
        self.addCleanup(dlg.deleteLater)
        dlg.show()
        QApplication.processEvents()
        scroll = dlg.findChild(cart_keys.QScrollArea)
        self.assertLessEqual(scroll.widget().width(), scroll.viewport().width())
        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)

    def test_a_clean_wall_says_nothing(self):
        dlg = self._dialog([pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3",
                                                             shortcut="F9")})])
        self.assertEqual(dlg.clash.text(), "")
        self.assertEqual(dlg.slot_warnings[0].text(), "")

    def test_blank_keys_never_clash_with_each_other(self):
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3"),
                               (1, 1): pc.CartPad(path="b.mp3")})]
        dlg = self._dialog(pages, slot_keys=())
        self.assertEqual(dlg.clash.text(), "")

    def test_restore_defaults_leaves_the_pad_keys_alone(self):
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3",
                                                  shortcut="Ctrl+Shift+T")})]
        dlg = self._dialog(pages, slot_keys=("F5", "F6"))
        dlg._restore_defaults()
        self.assertEqual(dlg.slot_keys(), pc.SLOT_KEYS)
        self.assertEqual(dlg.pad_keys(), {(0, 0, 0): "Ctrl+Shift+T"})

    def test_it_names_the_keys_as_set_now_for_the_desk_tab(self):
        """Who has which key — the edits not saved yet included, and in the
        wall's own order: a pad's key first, a slot never takes it twice."""
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3", label="Tusch",
                                                  shortcut="Ctrl+1")})]
        dlg = self._dialog(pages)
        dlg.slot_pickers[1].set_sequence("F9")
        self.assertEqual(dlg.owners()["Ctrl+1"], "Tusch (p1)")
        self.assertEqual(dlg.owners()["F9"], "Slot 2")
        self.assertNotIn("Ctrl+2", dlg.owners())

    def test_an_edit_is_reported_a_new_taken_list_is_not(self):
        dlg = self._dialog([pc.blank_page()])
        seen = []
        dlg.changed.connect(lambda: seen.append(True))
        dlg.set_taken({"Ctrl+1": "⏭  Next title"})
        self.assertEqual(seen, [])
        self.assertEqual(dlg.slot_warnings[0].text(),
                         "⚠ The app uses this key: ⏭  Next title")
        dlg.slot_pickers[0]._on_clear()
        self.assertEqual(seen, [True])
        self.assertEqual(dlg.slot_warnings[0].text(), "")

    def test_a_key_cleared_in_the_dialog_comes_back_as_no_key(self):
        pages = [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3",
                                                  shortcut="Ctrl+Shift+T")})]
        dlg = self._dialog(pages)
        dlg.pad_pickers[0][1]._on_clear()
        self.assertEqual(dlg.pad_keys(), {(0, 0, 0): ""})


class CartPadWidgetTest(unittest.TestCase):
    def setUp(self):
        self.w = gc.CartwallWidget()
        self.w._set_edit(True)      # this class is about BUILDING the wall

    def tearDown(self):
        self.w.deleteLater()

    def test_dropping_audio_on_an_empty_pad_assigns_it(self):
        seen = []
        self.w.changed.connect(lambda: seen.append(True))
        _drop(self.w.buttons[(0, 0, 0)], _url_mime(_local("samples", "tusch.mp3")))
        self.assertEqual(self.w.pad_at((0, 0, 0)).path, _local("samples", "tusch.mp3"))
        self.assertEqual(seen, [True])

    def test_a_non_audio_drop_is_refused(self):
        _drop(self.w.buttons[(0, 0, 0)], _url_mime(_local("notes.txt")))
        self.assertIsNone(self.w.pad_at((0, 0, 0)))

    def test_a_deck_drop_is_forced_to_copy(self):
        """TableDragDropMixin.startDrag offers Copy | Move | Link — a Move would
        make the row vanish out of the deck we borrowed it from."""
        event = _drop(self.w.buttons[(0, 0, 0)], _url_mime(_local("s", "a.mp3")))
        self.assertEqual(event.dropAction(), Qt.DropAction.CopyAction)

    def test_dragging_a_pad_onto_another_swaps_them(self):
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3"),
            (1, 1): pc.CartPad(path="b.mp3")})])
        mime = QMimeData()
        mime.setData(cp.PAD_MIME, b"0,0,0")
        _drop(self.w.buttons[(0, 1, 1)], mime)
        self.assertEqual(self.w.pad_at((0, 1, 1)).path, "a.mp3")
        self.assertEqual(self.w.pad_at((0, 0, 0)).path, "b.mp3")

    def test_a_page_turn_during_the_drag_still_moves_the_pad_that_was_picked_up(self):
        self.w.set_wall(pc.DEFAULT_GRID, [
            pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")}),
            pc.Page(pads={(0, 0): pc.CartPad(path="b.mp3")})])
        self.w.show_page(1)         # the wall turned while the pad was held
        mime = QMimeData()
        mime.setData(cp.PAD_MIME, b"0,0,0")
        _drop(self.w.buttons[(1, 1, 1)], mime)
        self.assertEqual(self.w.pad_at((1, 1, 1)).path, "a.mp3")
        self.assertEqual(self.w.pad_at((1, 0, 0)).path, "b.mp3")

    def test_a_sounding_pad_dragged_onto_a_cell_stays_lit_there(self):
        """#25: the voice map followed turns and page moves but not a drag, so
        the old cell kept the voice and a tap on the new one fired a second."""
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3"),
            (1, 1): pc.CartPad(path="b.mp3")})])
        self.w.set_playing((0, 0, 0), True)
        moved = []
        self.w.padsMoved.connect(moved.append)
        mime = QMimeData()
        mime.setData(cp.PAD_MIME, b"0,0,0")
        _drop(self.w.buttons[(0, 1, 1)], mime)
        self.assertEqual(self.w.live, {(0, 1, 1)})
        self.assertEqual(moved, [{(0, 0, 0): (0, 1, 1), (0, 1, 1): (0, 0, 0)}])

    def test_removing_a_page_stops_the_voices_of_its_own_pads(self):
        """#126: a sounding pad on the removed page left its voice behind, and
        the cell it had held lit up for the pad that moved into it."""
        self.w.set_wall(pc.DEFAULT_GRID, [
            pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")}),
            pc.Page(pads={(0, 0): pc.CartPad(path="b.mp3")})])
        self.w.set_playing((0, 0, 0), True)
        cleared = []
        self.w.padCleared.connect(cleared.append)
        with mock.patch.object(ask.QMessageBox, "question",
                               return_value=ask.QMessageBox.StandardButton.Yes):
            self.w._remove_page()
        self.assertEqual(cleared, [(0, 0, 0)])
        self.assertEqual(self.w.live, set())
        self.assertFalse(self.w.buttons[(0, 0, 0)].playing)

    def test_the_lamp_moves_with_a_dragged_pad(self):
        """#129: the old cell went dark but the cell it landed on never lit."""
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3"),
            (1, 1): pc.CartPad(path="b.mp3")})])
        self.w.set_playing((0, 0, 0), True)
        mime = QMimeData()
        mime.setData(cp.PAD_MIME, b"0,0,0")
        _drop(self.w.buttons[(0, 1, 1)], mime)
        self.assertTrue(self.w.buttons[(0, 1, 1)].playing)
        self.assertFalse(self.w.buttons[(0, 0, 0)].playing)

    def test_a_drag_takes_the_source_out_of_the_selection(self):
        """#31: the swapped-in neighbour sat in the old cell, still selected,
        and the next Clear wiped it too."""
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3"),
            (1, 1): pc.CartPad(path="b.mp3")})])
        self.w.selected = {(0, 0, 0), (0, 0, 1)}
        mime = QMimeData()
        mime.setData(cp.PAD_MIME, b"0,0,0")
        _drop(self.w.buttons[(0, 1, 1)], mime)
        self.assertNotIn((0, 0, 0), self.w.selected)

    def test_clearing_a_sounding_pad_stops_its_voice_and_lamp(self):
        """#25: a pad assigned to that cell later came up already lit."""
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3")})])
        self.w.set_playing((0, 0, 0), True)
        self.w.set_held((0, 0, 0), True)
        cleared = []
        self.w.padCleared.connect(cleared.append)
        self.w._on_clear((0, 0, 0))
        self.assertNotIn((0, 0, 0), self.w.live)
        self.assertNotIn((0, 0, 0), self.w.held)
        self.assertEqual(cleared, [(0, 0, 0)])

    def test_assigning_a_file_to_a_sounding_pad_stops_the_old_sample(self):
        """The old sample played on under the new one, and the next tap
        stopped it instead of firing the file that was just dropped."""
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3")})])
        self.w.set_playing((0, 0, 0), True)
        self.w.set_held((0, 0, 0), True)
        cleared = []
        self.w.padCleared.connect(cleared.append)
        self.w._on_assigned((0, 0, 0), ["b.mp3"])
        self.assertEqual(cleared, [(0, 0, 0)])
        self.assertNotIn((0, 0, 0), self.w.live)
        self.assertNotIn((0, 0, 0), self.w.held)
        self.assertFalse(self.w.buttons[(0, 0, 0)].playing)
        self.assertEqual(self.w.pad_at((0, 0, 0)).path, "b.mp3")

    def test_clearing_a_pad_empties_only_that_cell(self):
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3"),
            (0, 1): pc.CartPad(path="b.mp3")})])
        self.w._on_clear((0, 0, 0))
        self.assertIsNone(self.w.pad_at((0, 0, 0)))
        self.assertIsNotNone(self.w.pad_at((0, 0, 1)))

    def test_the_pad_x_clears_it(self):
        """✕ in the pad's bottom-right corner — clearing a pad without hunting
        through the right-click menu."""
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3"),
            (0, 1): pc.CartPad(path="b.mp3")})])
        self.w.buttons[(0, 0, 0)].del_btn.click()
        self.assertIsNone(self.w.pad_at((0, 0, 0)))
        self.assertIsNotNone(self.w.pad_at((0, 0, 1)))

    def test_the_pad_x_is_edit_mode_only_and_needs_a_pad(self):
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path="a.mp3")})])
        filled = self.w.buttons[(0, 0, 0)].del_btn
        empty = self.w.buttons[(0, 0, 1)].del_btn
        self.w._set_edit(True)
        self.assertTrue(filled.isVisibleTo(self.w))
        self.assertFalse(empty.isVisibleTo(self.w))
        self.w._set_edit(False)
        self.assertFalse(filled.isVisibleTo(self.w))

    def test_a_multi_select_drop_fills_the_free_pads_after_the_one_aimed_at(self):
        # An explicit grid, not the default: this is about the FILL ORDER, which
        # must not change meaning when the default wall shape does.
        self.w.set_wall((4, 4), [pc.blank_page()])
        _drop(self.w.buttons[(0, 0, 1)],
              _url_mime(_local("s", "a.mp3"), _local("s", "b.mp3"), _local("s", "c.mp3")))
        self.assertEqual(self.w.pad_at((0, 0, 1)).path, _local("s", "a.mp3"))
        self.assertEqual(self.w.pad_at((0, 0, 2)).path, _local("s", "b.mp3"))
        self.assertEqual(self.w.pad_at((0, 0, 3)).path, _local("s", "c.mp3"))
        self.assertIsNone(self.w.pad_at((0, 0, 0)))

    def test_a_drop_bigger_than_the_wall_says_how_many_landed(self):
        """The wall stops at its page cap; the tracks past it did not land,
        and a log line nobody reads is not how the operator finds that out."""
        self.w.set_wall((2, 2), [pc.blank_page()])
        paths = [_local("s", f"{n}.mp3") for n in range(pc.FILE_PAGE_CAP * 4 + 3)]
        told = []
        patcher = mock.patch.object(ask, "inform", lambda *a: told.append(a[2]))
        patcher.start()
        self.addCleanup(patcher.stop)
        _drop(self.w.buttons[(0, 0, 0)], _url_mime(*paths))
        self.assertEqual(len(told), 1)
        self.assertIn(f"{pc.FILE_PAGE_CAP * 4} of {len(paths)}", told[0])

    def test_a_multi_select_drop_skips_pads_that_are_already_set_up(self):
        self.w.set_wall((4, 4),
                        [pc.Page(pads={(0, 1): pc.CartPad(path="keep.mp3")})])
        _drop(self.w.buttons[(0, 0, 0)], _url_mime(_local("s", "a.mp3"), _local("s", "b.mp3")))
        self.assertEqual(self.w.pad_at((0, 0, 1)).path, "keep.mp3")
        self.assertEqual(self.w.pad_at((0, 0, 2)).path, _local("s", "b.mp3"))

    def _tools_row(self):
        """The flow layout holding the grid combo, ✏ and the transport."""
        return self.w.layout().itemAt(1)

    def _one_row_width(self) -> int:
        tools = self._tools_row()
        return sum(tools.itemAt(i).sizeHint().width()
                   for i in range(tools.count()))

    def test_the_wall_can_be_dragged_narrower_than_its_tool_row(self):
        """The dock lives beside the decks, so the floor has to be the PADS —
        a tool bar that pins the wall at its natural width means the user can
        only ever make the dock bigger."""
        self.assertLess(self.w.minimumSizeHint().width(), self._one_row_width())

    def test_a_narrow_wall_wraps_its_tools_onto_a_second_row(self):
        """'if i have not enough space to show all buttons they should be get in
        2 rows' — clipping ⏹ off the edge is not an option."""
        tools = self._tools_row()
        wide = self._one_row_width()
        self.assertGreater(tools.heightForWidth(wide // 2),
                           tools.heightForWidth(wide + 40))

    def test_the_page_nav_keeps_its_own_row(self):
        """It is the one control the operator hunts for mid-heat, so it never
        wraps in among the tools."""
        nav = self.w.layout().itemAt(0)
        self.assertIs(nav.indexOf(self.w.page_lbl) >= 0, True)
        self.assertLess(self._tools_row().indexOf(self.w.page_lbl), 0)

    def test_a_pad_shows_its_loop_and_trim_at_a_glance(self):
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="bed.mp3", loop=True, volume=0.25)})])
        text = self.w.buttons[(0, 0, 0)]._title.text()
        self.assertIn("🔁", text)
        self.assertIn("25%", text)

    def test_a_background_pad_carries_its_own_mark(self):
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="bed.mp3", background=True),
            (0, 1): pc.CartPad(path="tusch.mp3")})])
        self.assertIn("♫", self.w.buttons[(0, 0, 0)]._title.text())
        self.assertNotIn("♫", self.w.buttons[(0, 0, 1)]._title.text())

    def test_the_background_mark_takes_the_pads_text_colour(self):
        """The colour emoji 🎶 is purple and drowned on a purple or green
        pad; the plain ♫ is drawn in the pad's own text colour."""
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="bed.mp3", background=True)})])
        self.assertNotIn("🎶", self.w.buttons[(0, 0, 0)]._title.text())


    def test_a_pad_that_ducks_the_music_shows_it(self):
        # Marcel: "the pull the music down icon should be shown on the
        # cards" - "i want to see direct how it behave".
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="tusch.mp3"),
            (0, 1): pc.CartPad(path="quiet.mp3", duck=False),
            (1, 0): pc.CartPad(path="bed.mp3", duck=True, background=True)})])
        self.assertIn("↓", self.w.buttons[(0, 0, 0)]._title.text())
        self.assertNotIn("↓", self.w.buttons[(0, 0, 1)]._title.text())
        # A background pad never ducks, whatever its old flag says. The mark is
        # an arrow, not the pale 🔈 emoji (Marcel's pick).
        self.assertNotIn("↓", self.w.buttons[(0, 1, 0)]._title.text())

    def _pull_text(self, **flags):
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="tusch.mp3", **flags)})])
        return self.w.buttons[(0, 0, 0)]._title.text()

    def test_pulling_only_the_other_pads_down_shows_the_arrow_too(self):
        # Marcel: "if one pull activated give the arrow, if both give a bolder
        # arrow" (the line under it was not distinguishable).
        text = self._pull_text(duck=False, duck_pads=True)
        self.assertIn("↓", text)
        self.assertNotIn("<b", text)

    def test_pulling_only_the_music_down_shows_the_plain_arrow(self):
        text = self._pull_text(duck=True, duck_pads=False)
        self.assertIn("↓", text)
        self.assertNotIn("<b", text)

    def test_pulling_both_down_shows_a_double_arrow(self):
        # Marcel: "i only want bold not bigger, if not possible maybe we have a
        # double arrow?" Bold does nothing to the plain arrow in Segoe UI, and
        # two arrows side by side read as two marks: "use ⇓ (U+21D3)", the
        # one double-lined arrow, for both pulls.
        text = self._pull_text(duck=True, duck_pads=True)
        self.assertIn("⇓", text)
        self.assertNotIn("↓", text)
        self.assertNotIn("<b", text)
        self.assertNotIn("font-size:15px", text)
        self.assertNotIn("⤓", text)

    def test_one_pull_is_a_single_arrow_not_a_double_one(self):
        for flags in ({"duck": True, "duck_pads": False},
                      {"duck": False, "duck_pads": True}):
            text = self._pull_text(**flags)
            self.assertNotIn("⇓", text)
            self.assertNotIn("↓↓", text)

    def test_pulling_nothing_down_shows_no_arrow(self):
        text = self._pull_text(duck=False, duck_pads=False)
        self.assertNotIn("↓", text)
        self.assertNotIn("⤓", text)

    def test_a_background_pad_shows_no_arrow_whatever_its_flags_say(self):
        text = self._pull_text(duck=True, duck_pads=True, background=True)
        self.assertNotIn("↓", text)
        self.assertNotIn("⤓", text)

    def test_a_pad_that_stops_the_others_carries_its_own_mark(self):
        # Marcel: "also add a logo for this to the pad".
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="anthem.mp3", stops_others=True),
            (0, 1): pc.CartPad(path="tusch.mp3")})])
        # Marcel: "instead of Stop Icon print a S", then "draw a rectangle
        # around it so it is not misinterpreted as title": the squared 🅂.
        self.assertIn("\U0001F142", self.w.buttons[(0, 0, 0)]._title.text())
        self.assertNotIn("\U0001F142", self.w.buttons[(0, 0, 1)]._title.text())
        self.assertNotIn("■", self.w.buttons[(0, 0, 0)]._title.text())
        # First "make the S glyph smaller so it matches size of the other
        # ones" (16 -> 13 px), then "make s glypth 14px in size".
        self.assertIn("font-size:14px", self.w.buttons[(0, 0, 0)]._title.text())

    def test_a_pad_title_is_shown_as_written_not_as_markup(self):
        # The title is rich text for the bigger 🅂, so a file name with a <
        # or an & in it must be escaped, not read as a tag.
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="<b>Rock & Roll.mp3")})])
        label = self.w.buttons[(0, 0, 0)]._title
        self.assertEqual(label.textFormat(), Qt.TextFormat.RichText)
        self.assertIn("&lt;b&gt;Rock &amp; Roll", label.text())

class EditLockTest(unittest.TestCase):
    """✏ off is the tournament state: pads fire, and nothing else."""

    def setUp(self):
        self.w = gc.CartwallWidget()

    def tearDown(self):
        self.w.deleteLater()

    def test_a_fresh_wall_is_locked(self):
        self.assertFalse(self.w.edit)
        self.assertFalse(self.w.edit_btn.isChecked())
        self.assertFalse(self.w.buttons[(0, 0, 0)].acceptDrops())

    def test_a_locked_wall_refuses_a_drop(self):
        _drop(self.w.buttons[(0, 0, 0)], _url_mime(_local("s", "a.mp3")))
        self.assertIsNone(self.w.pad_at((0, 0, 0)))
        self.w._set_edit(True)
        _drop(self.w.buttons[(0, 0, 0)], _url_mime(_local("s", "a.mp3")))
        self.assertEqual(self.w.pad_at((0, 0, 0)).path, _local("s", "a.mp3"))

    def test_a_locked_wall_still_fires(self):
        seen = []
        self.w.padClicked.connect(seen.append)
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        self.w.buttons[(0, 0, 0)].tapped.emit((0, 0, 0))
        self.assertEqual(seen, [(0, 0, 0)])

    def test_the_phone_remote_fires_through_the_same_edit_gate(self):
        seen = []
        self.w.padClicked.connect(seen.append)
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        self.w.play_pad((0, 0, 0))
        self.assertEqual(seen, [(0, 0, 0)])
        self.w._set_edit(True)
        self.w.play_pad((0, 0, 0))
        self.assertEqual(seen, [(0, 0, 0)])
        self.w._set_edit(False)

    def test_an_editable_wall_does_not_fire(self):
        """Building a wall must not set off every pad you touch."""
        seen = []
        self.w.padClicked.connect(seen.append)
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        self.w._set_edit(True)
        self.w.buttons[(0, 0, 0)].tapped.emit((0, 0, 0))
        self.assertEqual(seen, [])
        self.w._set_edit(False)
        self.w.buttons[(0, 0, 0)].tapped.emit((0, 0, 0))
        self.assertEqual(seen, [(0, 0, 0)])

    def test_a_slot_key_is_silent_while_the_wall_is_being_edited(self):
        """The keys are application-wide, so they have to obey the lock too."""
        seen = []
        self.w.padClicked.connect(seen.append)
        self.w.set_wall((4, 4),
                        [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        self.w._set_edit(True)
        for shortcut in self.w.shortcuts:
            if shortcut.key().toString() == "Ctrl+1":
                shortcut.activated.emit()
        self.assertEqual(seen, [])

    def test_the_grid_control_ignores_the_lock(self):
        """Reshaping the wall to the dock you just dragged is a VIEW decision and
        it never loses a pad, so it must not need ✏ unlocked first."""
        self.assertTrue(self.w.size_box.isEnabled())
        self.w._set_edit(True)
        self.assertTrue(self.w.size_box.isEnabled())

    def test_the_pen_button_is_an_icon_not_a_caption(self):
        """'edit button should be a pen' — and a pen with no text beside it, so
        it survives a dock dragged down to two pads wide."""
        self.assertFalse(self.w.edit_btn.icon().isNull())
        self.assertEqual(self.w.edit_btn.text(), "")


class ColourSwatchTest(unittest.TestCase):

    def test_every_offered_colour_paints_a_swatch(self):
        for value in cpd.PAD_COLOURS.values():
            self.assertFalse(cp._colour_icon(value or "#ffffff").isNull())

    def test_no_pad_style_ends_in_a_stray_brace(self):
        """A plain string among the f-strings left '}}' in the sheet and Qt
        logged 'Could not parse stylesheet' on every restyle."""
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID,
                   [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        pad = w.buttons[(0, 0, 0)]
        for state in (lambda: None, lambda: pad.set_playing(True),
                      lambda: pad.set_pad(None)):
            state()
            sheet = pad.styleSheet()
            self.assertEqual(sheet.count("{"), sheet.count("}"), sheet)
            self.assertNotIn("}}", sheet)

    def test_white_is_the_standard_pad_colour(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID,
                   [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        self.assertEqual(w.default_colour(), "#ffffff")
        self.assertIn("#ffffff", w.buttons[(0, 0, 0)].styleSheet())

    def test_the_palette_offers_no_blue(self):
        """Blue is how the wall says 'running' and 'this much has played' — a pad
        painted in either would lie about its state."""
        blues = {cp.PLAY_BG.lower(), cp.PLAY_BORDER.lower(),
                 _hex(cp.PLAYED_BAND)}
        self.assertFalse(blues & {v.lower() for v in cpd.PAD_COLOURS.values()})

    def test_a_running_pad_is_light_blue_with_a_deep_blue_band(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID,
                   [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        w.set_playing((0, 0, 0), True)
        self.assertIn(cp.PLAY_BG, w.buttons[(0, 0, 0)].styleSheet())
        # The band has to be the darker of the two, or "how far in am I" reads
        # backwards.
        self.assertLess(cp._luma(_hex(cp.PLAYED_BAND)),
                        cp._luma(cp.PLAY_BG))


class UnreadableLengthTest(unittest.TestCase):
    """A sample on a share that is down answered "unknown" at the price of a
    network timeout, and every restyle of every pad asked again."""

    PATH = "Z:/nas/music/gone.mp3"

    def setUp(self):
        cp.DURATIONS.pop(self.PATH, None)
        cp.UNKNOWN_UNTIL.pop(self.PATH, None)
        self.addCleanup(cp.DURATIONS.pop, self.PATH, None)
        self.addCleanup(cp.UNKNOWN_UNTIL.pop, self.PATH, None)

    def test_an_unreadable_file_is_not_asked_again_at_once(self):
        with mock.patch.object(cp, "read_duration", return_value=0) as read:
            for _ in range(5):
                self.assertFalse(cp.learn_duration(self.PATH))
        self.assertEqual(cp._duration_text(self.PATH), "--:--")
        self.assertEqual(read.call_count, 1)

    def test_it_is_asked_again_after_a_while(self):
        clock = [0.0]
        with mock.patch.object(cp, "read_duration", return_value=0) as read, \
                mock.patch.object(gc.time, "monotonic", side_effect=lambda: clock[0]):
            cp.learn_duration(self.PATH)
            cp.learn_duration(self.PATH)
            clock[0] = 1000.0
            cp.learn_duration(self.PATH)
        self.assertEqual(read.call_count, 2)

    def test_a_stick_that_comes_back_shows_its_length(self):
        with mock.patch.object(cp, "read_duration", return_value=0), \
                mock.patch.object(gc.time, "monotonic", return_value=0.0):
            cp.learn_duration(self.PATH)
        with mock.patch.object(cp, "read_duration", return_value=192), \
                mock.patch.object(gc.time, "monotonic", return_value=1000.0):
            self.assertTrue(cp.learn_duration(self.PATH))
        self.assertEqual(cp._duration_text(self.PATH), "03:12")


class ForeignPadLengthTest(unittest.TestCase):
    """A wall from a venue pack named a pad on someone else's share: painting
    the pad face opened the file there, which offers the Windows login to that
    host and froze the window 21 s on a dead one (review 6.D)."""

    def test_a_foreign_network_path_is_never_opened(self):
        for path in (r"\\10.255.255.1\share\jingle.mp3", "//host/share/x.mp3"):
            with self.subTest(path=path), mock.patch.object(
                    cp, "read_duration", side_effect=AssertionError("opened")):
                self.assertFalse(cp.learn_duration(path))
                self.assertEqual(cp._duration_text(path), "--:--")

    def test_a_pad_on_the_users_own_share_is_still_read(self):
        from planner.music import paths
        self.addCleanup(paths.set_own_shares, {})
        paths.set_own_shares({"library_dir": r"\\nas\music"})
        path = r"\\nas\music\jingles\horn.mp3"
        self.addCleanup(cp.DURATIONS.pop, path, None)
        with mock.patch.object(cp, "read_duration", return_value=7):
            self.assertTrue(cp.learn_duration(path))
        self.assertEqual(cp._duration_text(path), "00:07")


class PadLengthTest(unittest.TestCase):
    """'as in playin cartwall show length in cart' — an idle pad says how long
    its sample is, and only a running one counts down."""

    def setUp(self):
        # Seeded rather than shipping a real three-minute MP3 in the repo.
        cp.DURATIONS[SAMPLE] = 192
        self.w = gc.CartwallWidget()

    def tearDown(self):
        cp.DURATIONS.pop(SAMPLE, None)
        self.w.deleteLater()

    def test_an_idle_pad_shows_the_sample_length(self):
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        self.assertEqual(self.w.buttons[(0, 0, 0)].time.text(), "03:12")

    def test_a_pad_gets_its_length_back_when_it_stops(self):
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        button = self.w.buttons[(0, 0, 0)]
        self.w.set_playing((0, 0, 0), True)
        self.w.set_remaining((0, 0, 0), 61_000, 0.7)
        self.assertEqual(button.time.text(), "01:01")
        self.w.set_playing((0, 0, 0), False)
        self.assertEqual(button.time.text(), "03:12")

    def test_the_length_really_gets_room_on_the_pad(self):
        """It was there and 0 px wide: the labels have an Ignored size policy,
        so a stretch item between them took the whole footer row."""
        self.w.set_wall((2, 8),
                        [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        self.w.resize(400, 900)
        self.w.show()
        self.addCleanup(self.w.hide)
        QApplication.processEvents()
        button = self.w.buttons[(0, 0, 0)]
        self.assertGreater(button.time.width(), 30)
        self.assertGreater(button.key_lbl.width(), 30)

    def test_the_slot_key_is_greyer_than_the_title(self):
        """'show the short cut in light grey' — it is a hint, not something the
        operator reads mid-heat."""
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path=SAMPLE)})])
        sheet = self.w.buttons[(0, 0, 0)].styleSheet()
        self.assertIn("QLabel#cartKey", sheet)
        key_fg = sheet.split("QLabel#cartKey { color: ")[1].split(";")[0]
        self.assertGreater(cp._luma(key_fg), cp._luma("#2b3038"))

    def test_a_length_that_cannot_be_read_stays_dashes(self):
        self.w.set_wall(pc.DEFAULT_GRID,
                        [pc.Page(pads={(0, 0): pc.CartPad(path="X:\\gone.mp3")})])
        self.assertEqual(self.w.buttons[(0, 0, 0)].time.text(), "--:--")


class CartPadDialogTest(unittest.TestCase):
    def test_an_untouched_dialog_round_trips_the_pad(self):
        pad = pc.CartPad(path="a.mp3", label="Tusch", colour="#2f8f4e",
                         volume=0.25, loop=True, duck=False)
        self.assertEqual(cpd.CartPadDialog(pad).pad(), pad)

    def test_the_pad_key_is_one_key_like_the_slot_keys(self):
        """F71: a pad fires on one key press; a chord 'A, B' never fires."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3"))
        QTest.keyClick(dlg.key, Qt.Key.Key_A)
        QTest.keyClick(dlg.key, Qt.Key.Key_B)
        self.assertNotIn(",", dlg.pad().shortcut)

    def test_a_colour_from_outside_the_palette_survives_an_ok(self):
        """Review 2026-11-29: a colour the combo does not list (an older
        palette, a venue pack, a hand edit) came back as the wall default."""
        pad = pc.CartPad(path="a.mp3", colour="#123456")
        dlg = cpd.CartPadDialog(pad)
        self.assertEqual(dlg.pad().colour, "#123456")
        dlg.colour.setCurrentIndex(dlg.colour.findData("#2f8f4e"))
        self.assertEqual(dlg.pad().colour, "#2f8f4e")

    def test_the_dialog_reads_back_what_was_edited(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3"))
        dlg.label.setText("Fanfare")
        dlg.vol.setValue(25)
        out = dlg.pad()
        self.assertEqual(out.label, "Fanfare")
        self.assertAlmostEqual(out.volume, 0.25)

    def test_a_pad_can_be_given_a_key_of_its_own(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3"), slot_key="Ctrl+1")
        self.assertEqual(dlg.pad().shortcut, "")
        dlg.key.setKeySequence(QKeySequence("Ctrl+Shift+T"))
        self.assertEqual(dlg.pad().shortcut, "Ctrl+Shift+T")

    def test_endless_repeat_switches_the_duck_off_with_it(self):
        """A bed holding the deck music down for a whole ceremony is never what
        anyone means by 'background music'."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3"))
        self.assertTrue(dlg.duck.isChecked())
        dlg.loop.setChecked(True)
        self.assertFalse(dlg.duck.isChecked())
        self.assertTrue(dlg.pad().loop)

    def test_a_background_pad_round_trips(self):
        pad = pc.CartPad(path="bed.mp3", loop=True, duck=False, background=True)
        self.assertEqual(cpd.CartPadDialog(pad).pad(), pad)

    def test_background_switches_the_duck_off_and_locks_it(self):
        """A pad that dips under the music cannot also pull the music down —
        the two would hold each other at the bottom."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3"))
        self.assertTrue(dlg.duck.isEnabled())
        dlg.background.setChecked(True)
        self.assertFalse(dlg.duck.isChecked())
        self.assertFalse(dlg.duck.isEnabled())
        self.assertTrue(dlg.pad().background)
        dlg.background.setChecked(False)
        self.assertTrue(dlg.duck.isEnabled())

    def test_a_background_pad_opens_with_the_duck_locked(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3", duck=False,
                                           background=True))
        self.assertFalse(dlg.duck.isEnabled())

    def test_there_is_no_dip_slider(self):
        """A background pad goes all the way down under a title; there is no
        depth left to set."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3", background=True))
        self.assertFalse(hasattr(dlg, "_dip"))
        self.assertNotIn("Dip to", [lbl.text() for lbl in dlg.findChildren(QLabel)])

    def test_the_background_box_says_dip_while_titles_only_mute_it(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3"))
        self.assertIn("dip under the music", dlg.background.text())
        self.assertIn("comes back up", dlg.background.toolTip())

    def test_the_background_box_says_pause_when_titles_pause_it(self):
        """⚙ Background pads when a title starts: Pause. The pad carries on
        from where it was, so the box says that, not "dip"."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3"), background_pauses=True)
        self.assertIn("pause while a title plays", dlg.background.text())
        self.assertNotIn("dip", dlg.background.text())
        self.assertIn("from where it was", dlg.background.toolTip())

    def test_the_wall_hands_its_background_mode_to_the_dialog(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={(0, 0): pc.CartPad(path="bed.mp3")})])
        w.set_background_pauses(True)
        with mock.patch.object(cart_edit, "CartPadDialog") as dialog:
            dialog.return_value.exec.return_value = 0   # Cancel
            w._on_edit((0, 0, 0))
        self.assertTrue(dialog.call_args.kwargs["background_pauses"])

    def test_the_window_tells_the_wall(self):
        from types import SimpleNamespace
        from typing import Any, cast

        from player.audio.mix import OutputMix
        from player.window.main_cartwall import CartwallMixin
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        host = cast(Any, SimpleNamespace(_settings={"cart_bg_mode": "pause"},
                                         _mix=OutputMix(), cartwall=w))
        CartwallMixin.apply_cart_settings(host)
        self.assertTrue(w.bg_pauses)
        host._settings = {}
        CartwallMixin.apply_cart_settings(host)
        self.assertFalse(w.bg_pauses)

    # ── 🎶 a bed gets the bed volume when it is made one ──────────────────────
    # Marcel: "tick backgroud setts volume to 50% in the pad … make ist
    # configurable what is the standard value there in the settings".
    def test_ticking_background_sets_the_bed_volume(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3"))
        self.assertEqual(dlg.vol.value(), 100)
        dlg.background.setChecked(True)
        self.assertEqual(dlg.vol.value(), pc.DEFAULT_BG_VOLUME_PCT)
        self.assertEqual(pc.DEFAULT_BG_VOLUME_PCT, 50)
        self.assertEqual(dlg.pad().volume, 0.5)

    def test_the_bed_volume_comes_from_the_setting(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3"), background_volume=0.3)
        dlg.background.setChecked(True)
        self.assertEqual(dlg.vol.value(), 30)

    def test_opening_a_bed_keeps_its_own_volume(self):
        """Only the tick sets it: a bed trimmed by hand opens as it was."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3", background=True,
                                           volume=0.8))
        self.assertEqual(dlg.vol.value(), 80)
        self.assertEqual(dlg.pad().volume, 0.8)

    def test_unticking_background_leaves_the_volume(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="bed.mp3", background=True,
                                           volume=0.5))
        dlg.background.setChecked(False)
        self.assertEqual(dlg.vol.value(), 50)

    def test_the_window_hands_the_bed_volume_to_the_dialog(self):
        from types import SimpleNamespace
        from typing import Any, cast

        from player.audio.mix import OutputMix
        from player.window.main_cartwall import CartwallMixin
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={(0, 0): pc.CartPad(path="bed.mp3")})])
        host = cast(Any, SimpleNamespace(_settings={"cart_bg_volume_pct": 35},
                                         _mix=OutputMix(), cartwall=w))
        CartwallMixin.apply_cart_settings(host)
        with mock.patch.object(cart_edit, "CartPadDialog") as dialog:
            dialog.return_value.exec.return_value = 0   # Cancel
            w._on_edit((0, 0, 0))
        self.assertEqual(dialog.call_args.kwargs["background_volume"], 0.35)

    def test_stopping_the_others_round_trips(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="anthem.mp3"))
        self.assertFalse(dlg.stops_others.isChecked())
        dlg.stops_others.setChecked(True)
        self.assertTrue(dlg.pad().stops_others)
        pad = pc.CartPad(path="anthem.mp3", stops_others=True)
        self.assertEqual(cpd.CartPadDialog(pad).pad(), pad)

    def test_the_fade_time_round_trips(self):
        pad = pc.CartPad(path="a.mp3", fade_ms=2500)
        self.assertEqual(cpd.CartPadDialog(pad).pad().fade_ms, 2500)

    def test_a_dragged_fade_keeps_to_the_tenths_the_label_shows(self):
        """Marcel 2026-12-06: the tooltip said "fade-out 1.007 s". A drag
        lands on any millisecond while the label reads "1.0 s"; the slider
        keeps to its 100 ms step, so what is shown is what is stored."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", fade_ms=400))
        dlg.fade.setValue(1007)
        self.assertEqual(dlg.fade_lbl.text(), "1.0 s")
        self.assertEqual(dlg.pad().fade_ms, 1000)
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", loop=True, cross_ms=400))
        dlg.cross.setValue(2961)
        self.assertEqual(dlg.pad().cross_ms, 3000)

    def test_a_zero_fade_reads_0_s(self):
        """0 is legal and it clicks. Marcel: "why did you write cut instead
        if 0 sec?" — the label says 0.0 s, like every other fade."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", fade_ms=400))
        dlg.fade.setValue(0)
        self.assertEqual(dlg.fade_lbl.text(), "0.0 s")
        self.assertEqual(dlg.pad().fade_ms, 0)

    def test_a_pad_follows_the_wall_until_it_is_given_its_own_fade(self):
        """'a global option for fadeout time, which i can overwrite at each
        card' — untouched, the pad stores nothing and follows the wall."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3"), wall_fade_ms=2000)
        self.assertFalse(dlg.fade_own.isChecked())
        self.assertFalse(dlg.fade.isEnabled())
        self.assertEqual(dlg.fade.value(), 2000)      # shown, not stored
        self.assertIn("(wall)", dlg.fade_lbl.text())
        self.assertIsNone(dlg.pad().fade_ms)
        dlg.fade_own.setChecked(True)
        dlg.fade.setValue(1200)
        self.assertEqual(dlg.pad().fade_ms, 1200)
        self.assertNotIn("(wall)", dlg.fade_lbl.text())

    def test_dropping_the_override_goes_back_to_the_wall(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", fade_ms=100),
                               wall_fade_ms=2000)
        self.assertTrue(dlg.fade_own.isChecked())
        dlg.fade_own.setChecked(False)
        self.assertIsNone(dlg.pad().fade_ms)
        self.assertEqual(dlg.fade.value(), 2000)

    def test_the_volume_slider_is_heard_while_it_moves(self):
        """'when i am in settings and adjust volume auto apply it' — the level
        goes out on every step, not on Ok."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3"))
        seen = []
        dlg.previewVolume.connect(seen.append)
        dlg.vol.setValue(30)
        dlg.vol.setValue(45)
        self.assertEqual(seen, [0.30, 0.45])

    def test_the_preview_stops_when_the_dialog_closes(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3"))
        seen = []
        dlg.previewFire.connect(seen.append)
        dlg.play_btn.setChecked(True)
        self.assertEqual(dlg.play_btn.text(), "⏹")
        dlg.reject()
        self.assertEqual(seen, [True, False])

    def test_a_multi_pad_edit_says_so(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3"),
                                others=[pc.CartPad(path="a.mp3")] * 3)
        captions = [w.text() for w in dlg.findChildren(gc.QLabel)]
        self.assertTrue(any("4 pads selected" in c for c in captions), captions)


class TypedValueTest(unittest.TestCase):
    """'for the cardwall settings of volume and fade out allow double click to
    tip a value' — the readout beside each slider is a field as well."""

    def _type(self, label, text):
        """Double-click, type, Enter."""
        label.double_clicked.emit()
        label.edit.setText(text)
        label.edit.editingFinished.emit()

    def test_a_double_click_offers_the_bare_number(self):
        """The caption reads '25 %' and '1.5 s (wall)'; the field must open on
        what a typist would start from."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", volume=0.25,
                                          fade_ms=1500))
        dlg.vol_lbl.double_clicked.emit()
        self.assertEqual(dlg.vol_lbl.edit.text(), "25")
        dlg.fade_lbl.double_clicked.emit()
        self.assertEqual(dlg.fade_lbl.edit.text(), "1.5")

    def test_a_typed_per_cent_moves_the_volume(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3"))
        seen = []
        dlg.previewVolume.connect(seen.append)
        self._type(dlg.vol_lbl, "42")
        self.assertEqual(dlg.vol.value(), 42)
        self.assertEqual(dlg.pad().volume, 0.42)
        self.assertEqual(seen, [0.42])          # heard at once, as when dragged
        self.assertTrue(dlg.vol_lbl.edit.isHidden())

    def test_a_typed_fade_is_read_as_seconds(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", fade_ms=100))
        self._type(dlg.fade_lbl, "2.5")
        self.assertEqual(dlg.pad().fade_ms, 2500)

    def test_the_unit_may_be_typed_along_with_it(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", fade_ms=100))
        self._type(dlg.fade_lbl, "3 s")
        self.assertEqual(dlg.pad().fade_ms, 3000)
        self._type(dlg.vol_lbl, "60 %")
        self.assertEqual(dlg.vol.value(), 60)

    def test_a_german_comma_is_a_decimal_point(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", fade_ms=100))
        self._type(dlg.fade_lbl, "1,5")
        self.assertEqual(dlg.pad().fade_ms, 1500)

    def test_a_value_past_the_end_of_the_slider_is_clamped(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", fade_ms=100))
        self._type(dlg.fade_lbl, "999")
        self.assertEqual(dlg.pad().fade_ms, pc.MAX_FADE_MS)

    def test_nonsense_leaves_the_slider_where_it_was(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", fade_ms=800))
        self._type(dlg.fade_lbl, "later")
        self.assertEqual(dlg.pad().fade_ms, 800)

    def test_escape_abandons_what_was_typed(self):
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", fade_ms=800))
        dlg.fade_lbl.double_clicked.emit()
        dlg.fade_lbl.edit.setText("4")
        app.sendEvent(dlg.fade_lbl.edit,
                       QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape,
                                 Qt.KeyboardModifier.NoModifier))
        self.assertTrue(dlg.fade_lbl.edit.isHidden())
        self.assertEqual(dlg.pad().fade_ms, 800)
        # The focus-out that follows the hide must not commit it after all.
        dlg.fade_lbl.edit.editingFinished.emit()
        self.assertEqual(dlg.pad().fade_ms, 800)

    def test_a_pad_that_follows_the_wall_has_nothing_to_type(self):
        """The slider is greyed out there, and so is the number beside it."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3"), wall_fade_ms=2000)
        self.assertFalse(dlg.fade.isEnabled())
        dlg.fade_lbl.double_clicked.emit()
        self.assertIsNone(dlg.fade_lbl.edit)
        self.assertIsNone(dlg.pad().fade_ms)

    def test_enter_does_not_close_the_settings_window(self):
        """'enter on key close whole window' — a QLineEdit commits Return and
        then hands the key on, and the next thing in line is Ok."""
        dlg = cpd.CartPadDialog(pc.CartPad(path="a.mp3", volume=0.25))
        self.addCleanup(reap_widget, dlg)
        dlg.show()          # Ok only becomes the default button once shown
        app.processEvents()
        dlg.vol_lbl.double_clicked.emit()
        dlg.vol_lbl.edit.setText("42")
        app.sendEvent(dlg.vol_lbl.edit,
                       QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return,
                                 Qt.KeyboardModifier.NoModifier))
        self.assertEqual(dlg.vol.value(), 42)      # typed value kept
        self.assertTrue(dlg.vol_lbl.edit.isHidden())
        self.assertEqual(dlg.result(), 0)
        self.assertFalse(dlg.isHidden())

class MultiSelectTest(unittest.TestCase):
    """'allow multiselect of a card in edit mode to color it or activate another
    setting' — one right-click recolours six pads instead of six right-clicks."""

    def setUp(self):
        self.w = gc.CartwallWidget()
        self.w.set_wall((2, 8), [pc.Page(pads={
            (0, 0): pc.CartPad(path=SAMPLE),
            (0, 1): pc.CartPad(path=SAMPLE),
            (1, 0): pc.CartPad(path=SAMPLE)})])
        self.w._set_edit(True)

    def tearDown(self):
        self.w.deleteLater()

    def test_a_plain_click_selects_one_pad(self):
        self.w._on_select((0, 0, 0), False)
        self.w._on_select((0, 0, 1), False)
        self.assertEqual(self.w.selection(), {(0, 0, 1)})

    def test_ctrl_click_adds_and_takes_away(self):
        self.w._on_select((0, 0, 0), False)
        self.w._on_select((0, 0, 1), True)
        self.assertEqual(self.w.selection(), {(0, 0, 0), (0, 0, 1)})
        self.w._on_select((0, 0, 1), True)
        self.assertEqual(self.w.selection(), {(0, 0, 0)})

    def test_a_selected_pad_is_outlined_not_filled(self):
        """The fill colours already mean 'running' and 'this much has played' —
        a selection that filled a pad would lie about its state. The outline
        is ✏'s amber: 'the selector (tiny black line) is hard to see'."""
        self.w._on_select((0, 0, 0), False)
        sheet = self.w.buttons[(0, 0, 0)].styleSheet()
        self.assertIn(f"3px solid {cp.EDIT_ACCENT}", sheet)
        self.assertNotIn(cp.EDIT_ACCENT, sheet.split("background:")[1])

    def test_an_amber_pad_keeps_a_dark_outline(self):
        """Amber is also a pad colour: an amber outline on it would not show."""
        self.w._on_colour((0, 0, 0), cp.EDIT_ACCENT)
        self.w._on_select((0, 0, 0), False)
        sheet = self.w.buttons[(0, 0, 0)].styleSheet()
        self.assertIn(f"3px solid {cp.SEL_BORDER}", sheet)

    def test_selecting_with_the_mouse_never_fires_a_pad(self):
        """'Pads must not play while multi-selecting' — a click, a Ctrl-click
        and a Shift-click in ✏ only build the selection."""
        seen = []
        self.w.padClicked.connect(seen.append)
        for key, mods in (((0, 0, 0), Qt.KeyboardModifier.NoModifier),
                          ((0, 0, 1), Qt.KeyboardModifier.ControlModifier),
                          ((0, 1, 0), Qt.KeyboardModifier.ShiftModifier)):
            QTest.mouseClick(self.w.buttons[key], Qt.MouseButton.LeftButton, mods)
        self.assertEqual(self.w.selection(), {(0, 0, 0), (0, 0, 1), (0, 1, 0)})
        self.assertEqual(seen, [])

    def test_colouring_hits_the_whole_selection(self):
        self.w._on_select((0, 0, 0), False)
        self.w._on_select((0, 1, 0), True)
        self.w._on_colour((0, 0, 0), "#2f8f4e")
        self.assertEqual(self.w.pad_at((0, 0, 0)).colour, "#2f8f4e")
        self.assertEqual(self.w.pad_at((0, 1, 0)).colour, "#2f8f4e")
        self.assertEqual(self.w.pad_at((0, 0, 1)).colour, "")

    def test_an_edit_outside_the_selection_hits_only_that_pad(self):
        """Right-clicking a pad that is not in the selection works on THAT pad,
        the way every file manager behaves."""
        self.w._on_select((0, 0, 0), False)
        self.w._on_select((0, 0, 1), True)
        self.w._on_colour((0, 1, 0), "#b23b3b")
        self.assertEqual(self.w.pad_at((0, 1, 0)).colour, "#b23b3b")
        self.assertEqual(self.w.pad_at((0, 0, 0)).colour, "")

    def test_clearing_empties_every_selected_pad(self):
        self.w._on_select((0, 0, 0), False)
        self.w._on_select((0, 0, 1), True)
        self.w._on_clear((0, 0, 0))
        self.assertEqual(pc.pad_count(self.w.pages()), 1)
        self.assertEqual(self.w.selection(), set())

    def test_locking_the_wall_drops_the_selection(self):
        self.w._on_select((0, 0, 0), False)
        self.w._set_edit(False)
        self.assertEqual(self.w.selection(), set())
        self.assertFalse(self.w.buttons[(0, 0, 0)].selected)

    def test_a_page_turn_drops_the_selection(self):
        """A selection is a set of CELLS, and after a page turn those cells hold
        something else entirely."""
        self.w._add_page()          # the wall under test has one page
        self.w.step_page(-1)
        self.w._on_select((0, 0, 0), False)
        self.w.step_page(1)
        self.assertEqual(self.w.selection(), set())

    def _edit(self, change):
        """Right-click ⚙ on (0, 0) with (0, 0) and (0, 1) selected, in the
        real dialog; `change(dlg)` is what the user does in it before Ok."""
        self.w._on_select((0, 0, 0), False)
        self.w._on_select((0, 0, 1), True)

        def run(dlg):
            change(dlg)
            return cpd.QDialog.DialogCode.Accepted
        with mock.patch.object(cpd.CartPadDialog, "exec", run):
            self.w._on_edit((0, 0, 0))
        return self.w.pad_at((0, 0, 1))

    def _edit_two(self, other_pad: pc.CartPad, change) -> pc.CartPad:
        # Pad (0, 0) as set up: duck=False is not CartPad's default, so ticking
        # 🔁 or 🎶 on it is a change whatever the subtest before left.
        pc.set_pad(self.w.pages(), 0, (0, 0), pc.CartPad(path=SAMPLE, duck=False))
        pc.set_pad(self.w.pages(), 0, (0, 1), other_pad)
        return self._edit(change)

    def test_pulling_the_other_pads_down_is_shared(self):
        """Review 4.A: the dialog says 🔈 applies to every selected pad, and
        'Pull the other pads down' did not reach them."""
        other = self._edit_two(pc.CartPad(path=SAMPLE),
                               lambda dlg: dlg.duck_pads.setChecked(True))
        self.assertTrue(other.duck_pads)

    def test_a_bed_or_loop_made_by_the_edit_drops_the_other_pads_duck(self):
        """The dialog unticks both 🔈 when 🎶 or 🔁 is ticked; on the other pads
        a 🔈 they had stayed on, stored, and came back if 🎶 went off later."""
        for turned_on in ("background", "loop"):
            with self.subTest(turned_on=turned_on):
                other = self._edit_two(
                    pc.CartPad(path=SAMPLE, duck=True, duck_pads=True),
                    lambda dlg, box=turned_on:
                        getattr(dlg, box).setCheckState(Qt.CheckState.Checked))
                self.assertTrue(getattr(other, turned_on))
                self.assertFalse(other.duck)
                self.assertFalse(other.duck_pads)

    def test_a_bed_never_takes_a_duck_from_the_edit(self):
        # The dialog greys 🔈 out on a bed: ticking it for a selection that
        # holds one leaves the bed as it is.
        def tick_both(dlg):
            dlg.duck.setCheckState(Qt.CheckState.Checked)
            dlg.duck_pads.setCheckState(Qt.CheckState.Checked)
        other = self._edit_two(pc.CartPad(path=SAMPLE, background=True), tick_both)
        self.assertTrue(other.background)
        self.assertFalse(other.duck)
        self.assertFalse(other.duck_pads)

    def test_a_settings_edit_shares_only_what_a_pad_can_share(self):
        def change(dlg):
            dlg.label.setText("Tusch")
            dlg.colour.setCurrentIndex(dlg.colour.findData("#7a3fbf"))
            dlg.loop.setChecked(True)
            dlg.background.setChecked(True)     # sets the bed level, so first
            dlg.vol.setValue(25)
            dlg.fade_own.setChecked(True)
            dlg.fade.setValue(1500)
            dlg.key.setKeySequence(QKeySequence("Ctrl+Shift+T"))
        other = self._edit(change)
        self.assertTrue(other.background)
        self.assertEqual(other.colour, "#7a3fbf")
        self.assertAlmostEqual(other.volume, 0.25)
        self.assertTrue(other.loop)
        self.assertEqual(other.fade_ms, 1500)
        self.assertEqual(other.label, "")        # its own, not the anchor's
        self.assertEqual(other.shortcut, "")     # six pads cannot share one key
        self.assertEqual(self.w.pad_at((0, 0, 0)).label, "Tusch")

    def test_a_settings_edit_hands_on_only_what_was_changed(self):
        # Marcel: "allow multi select setting change f.e. to configure every
        # selected pad as duck or solo". Ticking two boxes must not also copy
        # the anchor's colour and volume over pads that have their own.
        own = self.w.pad_at((0, 0, 1))
        own.colour, own.volume, own.loop = "#f4d35e", 0.5, True

        def change(dlg):
            dlg.duck.setChecked(False)
            dlg.stops_others.setChecked(True)
        other = self._edit(change)
        self.assertFalse(other.duck)
        self.assertTrue(other.stops_others)
        self.assertEqual(other.colour, "#f4d35e")
        self.assertAlmostEqual(other.volume, 0.5)
        self.assertTrue(other.loop)

    def test_a_settings_edit_hands_on_a_changed_crossover_length(self):
        def change(dlg):
            dlg.loop.setChecked(True)
            dlg.cross_own.setChecked(True)
            dlg.cross.setValue(2500)
        self.assertEqual(self._edit(change).cross_ms, 2500)

if __name__ == "__main__":
    unittest.main()
