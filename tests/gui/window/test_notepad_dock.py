#!/usr/bin/env python3
"""📝 The notepad dock on the main window: shown, typed into, stored.

Run:  py -m unittest tests.gui.window.test_notepad_dock -v

"implement A with one sheet, allow formatting like bold italiac" (Marcel,
2026-12-03): a dock beside the decks, Ctrl+Shift+N or the 📝 in the toolbar,
left of ❔. Typing there must never run a desk action — Space is no ⏯, Ctrl+Z no
deck undo, Ctrl+Shift+Del no emptied list — and Esc gives the keyboard back
to the list. The sheet has a file of its own (notepad.json), written off the
GUI thread a moment after the typing stops, and at the latest after
MAX_WAIT_SECS of non-stop typing; the quit writes what is still waiting.
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_notepaddock_"))

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from gui.window import main_notepad
from shared import stores
from tests.qt_test_support import reap_widget, stub_window_startup

CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier
NONE = Qt.KeyboardModifier.NoModifier


def _settle():
    for _ in range(20):
        QApplication.processEvents()


class NotepadDockTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "player"})

    def setUp(self):
        self.writer = mock.Mock()
        patcher = mock.patch.object(main_notepad, "NOTEPAD_WRITER", self.writer)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.win = self._window()

    def _window(self):
        win = self.gui.MainWindow()
        win.loading_dlg.accept()
        self.addCleanup(reap_widget, win)
        win.show()
        win.activateWindow()
        _settle()
        return win

    def _open(self):
        QTest.keyClick(self.win, Qt.Key.Key_N, CTRL | SHIFT)
        _settle()
        self.assertTrue(self.win.notepad_dock.isVisible())
        self.assertIs(QApplication.focusWidget(), self.win.notepad_dock.pane.edit)

    def _key(self, key, mods=NONE):
        QTest.keyClick(self.win.notepad_dock.pane.edit, key, mods)
        _settle()

    # ===== Acceptance criteria =====

    def test_ctrl_shift_n_opens_the_sheet_with_the_keyboard_in_it(self):
        self.assertFalse(self.win.notepad_dock.isVisible())
        self._open()
        self.assertTrue(self.win.notepad_dock.button.isChecked())

    def test_space_in_the_sheet_is_a_space_not_play_pause(self):
        self.assertTrue(self.win._is_playing_mode())
        self._open()
        with mock.patch.object(self.win.desks[0]._big_player, "toggle_play") as toggle:
            QTest.keyClicks(self.win.notepad_dock.pane.edit, "a b")
            _settle()
        toggle.assert_not_called()
        self.assertEqual(self.win.notepad_dock.pane.edit.toPlainText(), "a b")

    def test_desk_keys_typed_into_the_sheet_run_no_desk_action(self):
        fired = []
        for sc in (self.win.undo_sc, self.win.redo_sc, self.win.clear_sc):
            sc.activated.connect(lambda sc=sc: fired.append(sc.key().toString()))
        self._open()
        QTest.keyClicks(self.win.notepad_dock.pane.edit, "abc")
        self._key(Qt.Key.Key_Delete)
        self._key(Qt.Key.Key_Backspace)
        self._key(Qt.Key.Key_Z, CTRL)
        self._key(Qt.Key.Key_Y, CTRL)
        self._key(Qt.Key.Key_Delete, CTRL | SHIFT)
        self.assertEqual(fired, [])

    def test_esc_gives_the_keyboard_back_to_the_list(self):
        self._open()
        self._key(Qt.Key.Key_Escape)
        self.assertIs(QApplication.focusWidget(), self.win.focused_table)
        self.assertTrue(self.win.notepad_dock.isVisible())

    def test_ctrl_shift_n_in_the_sheet_closes_it(self):
        self._open()
        self._key(Qt.Key.Key_N, CTRL | SHIFT)
        self.assertFalse(self.win.notepad_dock.isVisible())
        self.assertFalse(self.win.notepad_dock.button.isChecked())
        self.assertIs(QApplication.focusWidget(), self.win.focused_table)

    def test_the_pin_puts_a_floating_sheet_back(self):
        """"extracted notes windows need like the cartwall a button to put it
        back inline" (Marcel, 2026-12-04)."""
        self._open()
        dock = self.win.notepad_dock
        dock.setFloating(True)
        _settle()
        self.assertTrue(dock.pane.dock_btn.isVisible())
        dock.pane.dock_btn.click()
        _settle()
        self.assertFalse(dock.isFloating())
        self.assertFalse(dock.pane.dock_btn.isVisible())

    def test_the_notes_button_sits_left_of_the_help_button(self):
        """"can you put the notes icon left to the question mark?" (Marcel,
        2026-12-04): in the toolbar, right before ❔."""
        row = self.win.toolbar_widget.layout()
        notes = row.indexOf(self.win.notepad_dock.button)
        self.assertNotEqual(notes, -1, "📝 is not in the toolbar")
        self.assertEqual(notes + 1, row.indexOf(self.win.help_btn))

    # ===== Core behavior =====

    def test_a_docked_sheet_shows_no_pin(self):
        self._open()
        self.assertFalse(self.win.notepad_dock.pane.dock_btn.isVisible())


    def test_typing_is_written_a_moment_after_it_stops(self):
        self._open()
        QTest.keyClicks(self.win.notepad_dock.pane.edit, "Paso")
        self.assertTrue(self.win.notepad_dock.timer.isActive())
        self.writer.post.assert_not_called()
        self.win.notepad_dock.timer.timeout.emit()
        self.writer.post.assert_called_once()
        doc = self.writer.post.call_args.args[0]
        self.assertEqual(doc["version"], main_notepad.SHEET_VERSION)
        self.assertIn("Paso", doc["sheet"])
        self.assertEqual(self.writer.post.call_args.kwargs, {"report": False})

    def test_non_stop_typing_is_written_after_the_longest_wait(self):
        self._open()
        clock = [100.0]
        with mock.patch.object(main_notepad.time, "monotonic", lambda: clock[0]):
            QTest.keyClicks(self.win.notepad_dock.pane.edit, "a")
            self.assertEqual(self.win.notepad_dock.timer.interval(), main_notepad.DEBOUNCE_MS)
            clock[0] += main_notepad.MAX_WAIT_SECS - 0.25
            QTest.keyClicks(self.win.notepad_dock.pane.edit, "b")
            self.assertLessEqual(self.win.notepad_dock.timer.interval(), 250)
            clock[0] += 1.0
            QTest.keyClicks(self.win.notepad_dock.pane.edit, "c")
            self.assertEqual(self.win.notepad_dock.timer.interval(), 0)

    def test_the_quit_writes_what_is_still_waiting(self):
        self._open()
        QTest.keyClicks(self.win.notepad_dock.pane.edit, "last words")
        self.win._notepad_shutdown()
        self.assertEqual([c[0] for c in self.writer.mock_calls], ["post", "flush"])
        self.assertIn("last words", self.writer.post.call_args.args[0]["sheet"])
        self.assertFalse(self.win.notepad_dock.timer.isActive())

    def test_the_quit_with_nothing_typed_writes_nothing(self):
        self.win._notepad_shutdown()
        self.writer.post.assert_not_called()

    def test_the_sheet_comes_back_at_the_next_start(self):
        with mock.patch.object(stores.NOTEPAD, "read",
                               lambda *a, **k: {"version": 2, "sheet": "**hello**"}):
            win = self._window()
        self.assertEqual(win.notepad_dock.pane.edit.toPlainText(), "hello")
        self.assertFalse(win.notepad_dock.timer.isActive())   # loading is no edit
        self.writer.post.assert_not_called()

    def test_showing_the_sheet_is_remembered(self):
        self._open()
        self.assertIs(self.win._settings["notepad_pane"], True)
        self.win.notepad_dock.button.click()
        _settle()
        self.assertIs(self.win._settings["notepad_pane"], False)
        self.assertFalse(self.win.notepad_dock.isVisible())

    # ===== Coverage and null checks =====

    def test_the_dock_has_a_name_for_the_layout_restore(self):
        self.assertEqual(self.win.notepad_dock.objectName(), main_notepad.NOTEPAD_DOCK)

    def test_the_notes_button_takes_no_focus(self):
        self.assertEqual(self.win.notepad_dock.button.focusPolicy(), Qt.FocusPolicy.NoFocus)

    def test_a_sheet_from_a_newer_build_is_still_shown(self):
        with mock.patch.object(stores.NOTEPAD, "read",
                               lambda *a, **k: {"version": 99, "sheet": "*future*"}):
            win = self._window()
        self.assertEqual(win.notepad_dock.pane.edit.toPlainText(), "future")

    def test_an_unreadable_file_leaves_an_empty_sheet(self):
        with mock.patch.object(stores.NOTEPAD, "read", lambda *a, **k: ["no", "dict"]):
            win = self._window()
        self.assertEqual(win.notepad_dock.pane.edit.toPlainText(), "")


if __name__ == "__main__":
    unittest.main()
