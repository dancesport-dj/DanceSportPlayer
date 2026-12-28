"""The list may change while a question about it is open.

Run:  py -m pytest tests/gui/table/test_list_changed_while_asked.py -q

A guest's title placed by the 🎉 auto mode, or a phone's edit, re-orders the
party list while the DJ reads "Remove this song?" or the right-click menu. The
row numbers asked about then stand for other titles (review 2026-12-24, DP1).
"""
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMenu, QMessageBox

from gui.table import table_menu
from gui.table.playlist_table import PlaylistTable
from tests.gui.table.test_remove_with_slot import ONE, _Base, _e

KEEP = "🗑  Remove this title (keep slot)\tDel"
END = "⬇  Move to the end of the list"


class ListChangedWhileAskedTest(_Base):

    def setUp(self):
        super().setUp()
        self.t = self.party("A", "B", "C", "D")
        p = mock.patch("gui.table.table_remove.show_toast")
        self.toast = p.start()
        self.addCleanup(p.stop)

    def guest_title(self, *_a, **_k):
        """What the auto mode does: one more title near the top, by a reload."""
        entries = self.t.row_meta.entries()
        self.t.reload_warmup([entries[0], _e("wish"), *entries[1:]])

    def titles(self):
        return [e.title for e in self.t.row_meta.entries()]

    def assert_nothing_done(self):
        self.assertEqual(self.titles(), ["A", "wish", "B", "C", "D"])
        self.toast.assert_called_once()
        self.assertIn("nothing done", self.toast.call_args.args[1])

    def yes_after_a_guest_title(self, *_a, **_k):
        self.guest_title()
        return QMessageBox.StandardButton.Yes

    # ===== Acceptance criteria =====

    def test_del_does_not_take_another_title(self):
        for choice in ("slots", "keep"):
            with self.subTest(choice=choice):
                self.t = self.party("A", "B", "C", "D")
                self.toast.reset_mock()
                self.t.selectRow(self.row_of(self.t, "C"))

                def answer(*_a, choice=choice):
                    self.guest_title()
                    return choice
                with mock.patch.object(PlaylistTable, "_ask_remove_party", side_effect=answer):
                    QTest.keyClick(self.t, Qt.Key.Key_Delete)
                self.assert_nothing_done()

    def test_the_menus_question_does_not_take_another_title(self):
        for pick in (ONE, KEEP):
            with self.subTest(pick=pick):
                self.t = self.party("A", "B", "C", "D")
                self.toast.reset_mock()
                self.ask.side_effect = self.yes_after_a_guest_title
                self.menu(self.t, self.row_of(self.t, "C"), pick=pick)
                self.assert_nothing_done()

    def test_a_change_under_the_open_menu_does_nothing(self):
        guest_title = self.guest_title

        class _Menu(QMenu):
            def exec(self, *_a):
                guest_title()
                return next(a for a in self.actions() if a.text() == END)

        row = self.row_of(self.t, "C")
        with mock.patch.object(self, "menu_class", _Menu):
            self.open_menu(row)
        self.assert_nothing_done()

    def test_the_duplicates_question_does_not_take_another_title(self):
        with mock.patch.object(PlaylistTable, "_duplicate_rows",
                               return_value=[(self.row_of(self.t, "C"),
                                              self.row_of(self.t, "A"), True)]):
            self.ask.side_effect = self.yes_after_a_guest_title
            self.assertEqual(self.t.remove_duplicate_titles(), 0)
        self.assert_nothing_done()

    def test_the_duplicates_window_does_not_take_another_title(self):
        def choose(*_a):
            self.guest_title()
            return {self.row_of(self.t, "D")}
        with (mock.patch.object(PlaylistTable, "_duplicate_rows",
                                return_value=[(self.row_of(self.t, "C"),
                                               self.row_of(self.t, "A"), False)]),
              mock.patch.object(PlaylistTable, "_ask_which_duplicates", side_effect=choose)):
            self.assertEqual(self.t.remove_duplicate_titles(), 0)
        self.assert_nothing_done()

    # ===== Edge cases =====

    def test_the_next_title_starting_is_no_change(self):
        """The music going on moves the ■ marker, not the rows."""
        def answer(*_a, **_k):
            self.t.current_play_row = self.row_of(self.t, "A")
            self.t.reload_warmup(rebuild=True)
            return QMessageBox.StandardButton.Yes
        self.ask.side_effect = answer
        self.menu(self.t, self.row_of(self.t, "C"), pick=ONE)
        self.assertEqual(self.titles(), ["A", "B", "D"])
        self.toast.assert_not_called()

    def test_a_cancelled_question_says_nothing(self):
        def answer(*_a, **_k):
            self.guest_title()
            return QMessageBox.StandardButton.No
        self.ask.side_effect = answer
        self.menu(self.t, self.row_of(self.t, "C"), pick=ONE)
        self.toast.assert_not_called()

    # ===== Helpers =====

    menu_class = QMenu

    def open_menu(self, row):
        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QContextMenuEvent
        pos = QPoint(5, self.t.rowViewportPosition(row) + 2)
        with mock.patch.object(table_menu, "QMenu", self.menu_class):
            self.t.contextMenuEvent(QContextMenuEvent(
                QContextMenuEvent.Reason.Mouse, pos, self.t.mapToGlobal(pos)))
