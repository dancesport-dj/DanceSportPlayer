#!/usr/bin/env python3
"""📝 The notepad: one sheet of the operator's own notes, bold and italic.

Run:  py -m unittest tests.gui.test_notepad -v

"with note i meant notizzettel for myself where i can write notes" … "implement
A with one sheet, allow formatting like bold italiac" (Marcel, 2026-12-03).

The sheet is written into while the desk runs, so a key typed there belongs
to the sheet: Space is a space (not ⏯), Delete deletes a letter (not a deck
row), Ctrl+Z undoes typing (not a deck edit). Esc hands the keyboard back.
Stored as Markdown (Marcel, 2026-12-04: readable in any editor), written and
read by the notepad itself, so bold and italic survive whatever the font.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_notepad_"))

from PySide6.QtCore import QMimeData, Qt, QUrl
from PySide6.QtGui import QFont, QKeySequence, QShortcut, QTextCharFormat, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from gui.notepad import NotepadPane
from shared import ask
from tests.qt_test_support import reap_widget


def _settle():
    for _ in range(10):
        QApplication.processEvents()


LINE_END = ("\n", False, False)


def _styled(bold=False, italic=False) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setFontWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
    fmt.setFontItalic(italic)
    return fmt


def _runs(pane) -> list[tuple[str, bool, bool]]:
    """(text, bold, italic) of every run of the sheet, line ends as LINE_END."""
    out = []
    block = pane.edit.document().begin()
    while block.isValid():
        if block != pane.edit.document().begin():
            out.append(LINE_END)
        it = block.begin()
        while not it.atEnd():
            frag = it.fragment()
            fmt = frag.charFormat()
            out.append((frag.text(), fmt.fontWeight() >= QFont.Weight.Bold, fmt.fontItalic()))
            it += 1
        block = block.next()
    return out


TABLE = ("Before\n"
         "| Dance | Kids | **Total** |\n"
         "|---|---|---|\n"
         "| LW | 1 | **19** |\n"
         "| TG | 2 | *5* |\n"
         "After")


def _tables(pane) -> list:
    """Every QTextTable of the sheet, top to bottom."""
    found = []
    block = pane.edit.document().begin()
    while block.isValid():
        table = QTextCursor(block).currentTable()
        if table is not None and table not in found:
            found.append(table)
        block = block.next()
    return found


def _cells(table) -> list[list[str]]:
    rows = []
    for r in range(table.rows()):
        row = []
        for c in range(table.columns()):
            cell = table.cellAt(r, c)
            cursor = cell.firstCursorPosition()
            cursor.setPosition(cell.lastCursorPosition().position(),
                               QTextCursor.MoveMode.KeepAnchor)
            row.append(cursor.selectedText())
        rows.append(row)
    return rows


def _format_at(pane, pos: int) -> tuple[bool, bool]:
    """(bold, italic) of the letter before `pos`."""
    cursor = QTextCursor(pane.edit.document())
    cursor.setPosition(pos)
    fmt = cursor.charFormat()
    return fmt.fontWeight() >= QFont.Weight.Bold, fmt.fontItalic()


class _Host(QWidget):
    """A window with the desk's shortcuts on it, counting what fired."""

    KEYS = ("Space", "Del", "Ctrl+Z", "Ctrl+Shift+Del", "Ctrl+B", "Ctrl+I", "Esc",
            "Ctrl+S")

    def __init__(self):
        super().__init__()
        self.fired = []
        self.pane = NotepadPane()
        QVBoxLayout(self).addWidget(self.pane)
        for key in self.KEYS:
            QShortcut(QKeySequence(key), self).activated.connect(
                lambda k=key: self.fired.append(k))


class NotepadPaneTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.host = _Host()
        self.addCleanup(reap_widget, self.host)
        self.host.show()
        self.host.activateWindow()
        self.pane = self.host.pane
        self.edit = self.pane.edit
        self.edit.setFocus()
        _settle()

    def _type(self, keys):
        for key, mods in keys:
            QTest.keyClick(self.edit, key, mods)
        _settle()

    # ===== Acceptance criteria =====

    def test_the_clear_button_empties_the_sheet_with_nothing_selected(self):
        """Marcel 2026-12-06: "the note module needs a clear button which
        frees the note up even if no text selected"."""
        self.pane.set_sheet("**Tango** first\n\nthen Waltz")
        self.edit.moveCursor(QTextCursor.MoveOperation.End)
        changed = []
        self.pane.changed.connect(lambda: changed.append(1))
        self.pane.clear_btn.click()
        self.assertEqual(self.pane.sheet(), "")
        self.assertTrue(changed)
        self.assertLess(self.edit.fontWeight(), QFont.Weight.Bold)

    def test_a_cleared_sheet_comes_back_with_ctrl_z(self):
        self.pane.set_sheet("Tango first")
        self.pane.clear_btn.click()
        self.edit.undo()
        self.assertEqual(self.pane.sheet(), "Tango first")

    def test_keys_typed_into_the_sheet_never_reach_the_desk(self):
        self.edit.setPlainText("abc")
        self.edit.moveCursor(QTextCursor.MoveOperation.End)
        none, ctrl = Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.ControlModifier
        self._type([(Qt.Key.Key_Space, none), (Qt.Key.Key_Delete, none),
                    (Qt.Key.Key_Z, ctrl),
                    (Qt.Key.Key_Delete, ctrl | Qt.KeyboardModifier.ShiftModifier),
                    (Qt.Key.Key_B, ctrl), (Qt.Key.Key_I, ctrl)])
        self.assertEqual(self.host.fired, [])

    def test_bold_and_italic_survive_the_round_trip(self):
        self.edit.setPlainText("")
        self._type([(Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)])
        QTest.keyClicks(self.edit, "Tango")
        self._type([(Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier),
                    (Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier),
                    (Qt.Key.Key_I, Qt.KeyboardModifier.ControlModifier)])
        QTest.keyClicks(self.edit, "slow")
        again = NotepadPane()
        self.addCleanup(reap_widget, again)
        again.set_sheet(self.pane.sheet())
        self.assertEqual(again.edit.toPlainText(), "Tango slow")
        self.assertEqual(_format_at(again, 2), (True, False))     # Ta|ngo
        self.assertEqual(_format_at(again, 8), (False, True))     # sl|ow

    def test_ctrl_s_in_the_sheet_exports_the_notes_not_a_playlist(self):
        # Marcel, 2026-12-04: "if i have focus in note pad and pres strg +s it
        # still wants to save a m3u file not the note".
        self.pane.set_sheet("**Finale** at 22:00")
        target = Path(tempfile.mkdtemp(prefix="dp_notes_ctrl_s_")) / "notes.md"
        with mock.patch.object(ask, "save_file", return_value=str(target)):
            self._type([(Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier)])
        self.assertEqual(self.host.fired, [])
        self.assertEqual(target.read_text(encoding="utf-8"), "**Finale** at 22:00")

    def test_the_sheet_is_stored_as_markdown(self):
        # Marcel, 2026-12-04: Markdown, readable in any editor.
        cursor = QTextCursor(self.edit.document())
        cursor.insertText("Tango", _styled(bold=True))
        cursor.insertText(" at ", _styled())
        cursor.insertText("20:30", _styled(italic=True))
        cursor.insertBlock()
        cursor.insertText("2 * 3 \\ done", _styled())
        self.assertEqual(self.pane.sheet(), "**Tango** at *20:30*\n2 \\* 3 \\\\ done")

    def test_a_markdown_table_is_shown_as_a_table(self):
        # Marcel, 2026-12-04: "can we make the note show markdown tables?"
        self.pane.set_sheet(TABLE)
        [table] = _tables(self.pane)
        self.assertEqual(_cells(table), [["Dance", "Kids", "Total"],
                                         ["LW", "1", "19"],
                                         ["TG", "2", "5"]])
        self.assertEqual(self.edit.document().begin().text(), "Before")
        self.assertEqual(self.edit.document().lastBlock().text(), "After")

    def test_a_table_is_stored_as_the_markdown_it_came_from(self):
        self.pane.set_sheet(TABLE)
        self.assertEqual(self.pane.sheet(), TABLE)

    def test_a_pasted_markdown_table_becomes_a_table(self):
        mime = QMimeData()
        mime.setText("| Dance | Kids |\r\n|---|---|\r\n| **LW** | 1 |\r\n")
        self.edit.setPlainText("Counts")
        self.edit.moveCursor(QTextCursor.MoveOperation.End)
        self.edit.insertFromMimeData(mime)
        [table] = _tables(self.pane)
        self.assertEqual(_cells(table), [["Dance", "Kids"], ["LW", "1"]])
        self.assertEqual(self.pane.sheet(), "Counts\n| Dance | Kids |\n|---|---|\n| **LW** | 1 |")

    # ===== Core behavior =====

    def test_bold_and_italic_in_a_cell_are_shown(self):
        self.pane.set_sheet(TABLE)
        [table] = _tables(self.pane)
        total = table.cellAt(1, 2).firstCursorPosition().position()
        five = table.cellAt(2, 2).firstCursorPosition().position()
        self.assertEqual(_format_at(self.pane, total + 1), (True, False))
        self.assertEqual(_format_at(self.pane, five + 1), (False, True))

    def test_a_table_at_the_very_start_or_end_adds_no_empty_lines(self):
        sheet = "| a | b |\n|---|---|\n| 1 | 2 |"
        self.pane.set_sheet(sheet)
        self.assertEqual(self.pane.sheet(), sheet)

    def test_two_tables_keep_the_empty_line_between_them(self):
        sheet = "| a |\n|---|\n| 1 |\n\n| b |\n|---|\n| 2 |"
        self.pane.set_sheet(sheet)
        self.assertEqual(len(_tables(self.pane)), 2)
        self.assertEqual(self.pane.sheet(), sheet)

    def test_a_bar_in_a_cell_is_written_escaped(self):
        self.pane.set_sheet("| a \\| b | c |\n|---|---|")
        [table] = _tables(self.pane)
        self.assertEqual(_cells(table), [["a | b", "c"]])
        self.assertEqual(self.pane.sheet(), "| a \\| b | c |\n|---|---|")

    def test_short_rows_are_filled_up_to_the_widest(self):
        self.pane.set_sheet("| a | b | c |\n|---|---|---|\n| 1 |")
        [table] = _tables(self.pane)
        self.assertEqual(_cells(table), [["a", "b", "c"], ["1", "", ""]])



    def test_every_mix_of_bold_and_italic_survives_the_round_trip(self):
        runs = [("plain ", False, False), ("bold", True, False), ("both", True, True),
                ("italic", False, True), ("bold", True, False), ("it", False, True),
                ("both", True, True), (" *star* \\ back", False, False)]
        cursor = QTextCursor(self.edit.document())
        for text, bold, italic in runs:
            cursor.insertText(text, _styled(bold, italic))
        cursor.insertBlock()
        cursor.insertBlock()
        cursor.insertText("after an empty line", _styled(italic=True))
        again = NotepadPane()
        self.addCleanup(reap_widget, again)
        again.set_sheet(self.pane.sheet())
        self.assertEqual(_runs(again), runs + [LINE_END, LINE_END,
                                               ("after an empty line", False, True)])

    def test_markdown_written_by_hand_is_read(self):
        self.pane.set_sheet("**bold** and *italic* and ***both***\nline two")
        self.assertEqual(_runs(self.pane), [
            ("bold", True, False), (" and ", False, False), ("italic", False, True),
            (" and ", False, False), ("both", True, True), LINE_END,
            ("line two", False, False)])

    def test_esc_hands_the_keyboard_back(self):
        left = []
        self.pane.leaveRequested.connect(lambda: left.append(1))
        self._type([(Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier)])
        self.assertEqual(left, [1])
        self.assertEqual(self.host.fired, [])

    def test_the_b_and_i_buttons_follow_the_cursor(self):
        self.pane.set_sheet("**bold** plain")
        cursor = self.edit.textCursor()
        cursor.setPosition(2)
        self.edit.setTextCursor(cursor)
        _settle()
        self.assertTrue(self.pane.bold_btn.isChecked())
        cursor.setPosition(len("bold pla"))
        self.edit.setTextCursor(cursor)
        _settle()
        self.assertFalse(self.pane.bold_btn.isChecked())

    def test_a_paste_comes_in_as_plain_text(self):
        mime = QMimeData()
        mime.setHtml("<span style='font-size:40pt;color:red'><b>big</b></span>")
        mime.setText("big")
        self.edit.setPlainText("")
        self.edit.insertFromMimeData(mime)
        self.assertEqual(self.edit.toPlainText(), "big")
        self.assertEqual(_format_at(self.pane, 2), (False, False))

    def test_a_change_is_announced(self):
        changed = []
        self.pane.changed.connect(lambda: changed.append(1))
        QTest.keyClicks(self.edit, "x")
        self.assertTrue(changed)

    # ===== Coverage and null checks =====

    def test_loading_a_sheet_is_no_change(self):
        changed = []
        self.pane.changed.connect(lambda: changed.append(1))
        self.pane.set_sheet("*loaded*")
        self.assertEqual(changed, [])

    def test_a_bar_line_without_a_separator_stays_text(self):
        self.pane.set_sheet("| not a table |\nnext")
        self.assertEqual(_tables(self.pane), [])
        self.assertEqual(self.pane.sheet(), "| not a table |\nnext")

    def test_a_table_without_a_single_cell_stays_text(self):
        """Review 2026-12-22 GB1: "|" over "|---|" has no column to build a
        table with. Typed and stored, it stopped the window at every start."""
        for text in ("Todo\n|\n|-", "|\n|---|", "|\n|---|\n|\nafter"):
            with self.subTest(text=text):
                self.pane.set_sheet(text)
                self.assertEqual(self.pane.sheet(), text)
                self.pane.edit.clear()
                self.pane.edit.insert_markdown_here(text)
                self.assertEqual(self.pane.sheet(), text)

    def test_a_plain_paste_with_a_bar_is_no_table(self):
        mime = QMimeData()
        mime.setText("a | b")
        self.edit.insertFromMimeData(mime)
        self.assertEqual(_tables(self.pane), [])

    def test_its_buttons_take_no_focus(self):
        for b in (self.pane.bold_btn, self.pane.italic_btn):
            self.assertEqual(b.focusPolicy(), Qt.FocusPolicy.NoFocus)


class NotepadImportExportTest(unittest.TestCase):
    """"also an import and export button would be nice to import notes (also
    via drag and drop)" (Marcel, 2026-12-04). An import is written in at the
    cursor, so nothing already on the sheet is lost, and Ctrl+Z takes it back."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.pane = NotepadPane()
        self.addCleanup(reap_widget, self.pane)
        self.edit = self.pane.edit
        self.dir = Path(tempfile.mkdtemp(prefix="dp_notes_io_"))
        self.file = self.dir / "evening.md"
        self.file.write_text("**Finale** at 22:00\n| a | b |\n|---|---|\n| 1 | 2 |",
                             encoding="utf-8")
        self.warned = []
        patcher = mock.patch.object(ask, "warn",
                                    lambda *a: self.warned.append(a))
        patcher.start()
        self.addCleanup(patcher.stop)

    def _import(self, path):
        with mock.patch.object(ask, "open_file", return_value=str(path)):
            self.pane.import_btn.click()

    def _drop_mime(self, *paths) -> QMimeData:
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(p)) for p in paths])
        return mime

    # ===== Acceptance criteria =====

    def test_the_import_button_reads_a_markdown_file_into_the_sheet(self):
        self._import(self.file)
        self.assertEqual(self.pane.sheet(), self.file.read_text(encoding="utf-8"))
        self.assertEqual(len(_tables(self.pane)), 1)
        self.assertEqual(_format_at(self.pane, 2), (True, False))

    def test_the_export_button_writes_the_sheet_as_markdown(self):
        self.pane.set_sheet("**Tango** first\n| a |\n|---|\n| 1 |")
        target = self.dir / "out.md"
        with mock.patch.object(ask, "save_file", return_value=str(target)):
            self.pane.export_btn.click()
        self.assertEqual(target.read_text(encoding="utf-8"), self.pane.sheet())

    def test_a_file_dropped_onto_the_sheet_is_imported(self):
        mime = self._drop_mime(self.file)
        self.assertTrue(self.edit.canInsertFromMimeData(mime))
        self.edit.insertFromMimeData(mime)
        self.assertEqual(self.pane.sheet(), self.file.read_text(encoding="utf-8"))

    # ===== Core behavior =====

    def test_a_note_saved_by_an_old_windows_editor_keeps_its_umlauts(self):
        for encoding in ("cp1252", "utf-16", "utf-8-sig"):
            with self.subTest(encoding):
                self.pane.set_sheet("")
                self.file.write_bytes("Größe\r\nfür Käthe".encode(encoding))
                self._import(self.file)
                self.assertEqual(self.pane.sheet(), "Größe\nfür Käthe")

    def test_a_note_in_no_known_encoding_is_still_imported(self):
        self.file.write_bytes(b"Walzer \x81\r\nTango")
        self._import(self.file)
        self.assertEqual(self.pane.sheet(), "Walzer \ufffd\nTango")

    def test_an_import_keeps_what_is_on_the_sheet(self):
        self.pane.set_sheet("mine")
        self.edit.moveCursor(QTextCursor.MoveOperation.End)
        self._import(self.file)
        self.assertTrue(self.pane.sheet().startswith("mine**Finale**"))

    def test_ctrl_z_takes_an_import_back_in_one_step(self):
        self.pane.set_sheet("mine")
        self.edit.moveCursor(QTextCursor.MoveOperation.End)
        self._import(self.file)
        self.edit.undo()
        self.assertEqual(self.pane.sheet(), "mine")

    def test_the_export_starts_where_the_last_import_came_from(self):
        self._import(self.file)
        with mock.patch.object(ask, "save_file", return_value="") as picker:
            self.pane.export_btn.click()
        self.assertEqual(Path(picker.call_args.args[2]).parent, self.dir)

    def test_an_unreadable_file_is_reported_not_imported(self):
        self._import(self.dir / "missing.md")
        self.assertEqual(len(self.warned), 1)
        self.assertEqual(self.pane.sheet(), "")

    # ===== Coverage and null checks =====

    def test_a_cancelled_picker_changes_nothing(self):
        self.pane.set_sheet("mine")
        self._import("")
        with mock.patch.object(ask, "save_file", return_value=""):
            self.pane.export_btn.click()
        self.assertEqual(self.pane.sheet(), "mine")
        self.assertEqual(self.warned, [])

    def test_its_icons_are_no_taller_than_the_letters_beside_them(self):
        # Marcel, 2026-12-04: "they are too big", next to B and I.
        letters = self.pane.bold_btn.fontMetrics().ascent()
        for b in (self.pane.import_btn, self.pane.export_btn):
            self.assertLessEqual(b.iconSize().height(), letters)

    def test_its_buttons_take_no_focus(self):
        for b in (self.pane.import_btn, self.pane.export_btn):
            self.assertEqual(b.focusPolicy(), Qt.FocusPolicy.NoFocus)


if __name__ == "__main__":
    unittest.main()
