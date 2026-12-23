"""📝 The notepad: one sheet of the operator's own notes, bold and italic.

A sheet written into while the desk runs: every key typed there belongs to the
sheet (NotepadEdit takes it before the window's shortcuts), Esc hands the
keyboard back. gui.window.main_notepad docks it and stores it.

The sheet travels as Markdown, one line a paragraph: **bold**, *italic*,
***both***, and \\* or \\\\ for a literal star or backslash (Marcel, 2026-12-04:
readable in any editor). Written and read here, not by Qt: Qt's Markdown
writer drops bold and italic wherever the font database has no bold face (it
reads them back through QFontInfo), and loses them without a word. These two
read the formats themselves. A marker toggles, so the runs side by side
("**a***b*") read back as written, as long as no two runs side by side carry
the same format, which the writer merges first.

A pipe table (a "| a | b |" line, then "|---|---|", then its rows) is shown
as a table, stored or pasted (Marcel, 2026-12-04: "can we make the note show
markdown tables?"); its cells take bold and italic, and \\| is a bar inside
one. Qt keeps a paragraph before and after every table, so a table at the
very start or end of the sheet has an empty one there that the writer leaves
out.

📥 imports a Markdown or text file, also dropped onto the sheet; 📤 exports
the sheet as a .md file (Marcel, 2026-12-04). An import is written in at the
cursor like a paste, so nothing on the sheet is lost and Ctrl+Z takes it back.
"""
from pathlib import Path

from PySide6.QtCore import QEvent, QMimeData, QSize, Qt, Signal
from PySide6.QtGui import (
    QFont,
    QTextBlock,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFrameFormat,
    QTextTable,
    QTextTableCell,
    QTextTableFormat,
)
from PySide6.QtWidgets import QHBoxLayout, QTextEdit, QToolButton, QVBoxLayout, QWidget

from planner import i18n
from planner.playlist.playlist_text import PlaylistEncodingError, read_playlist_text
from shared import ask
from shared.appearance import icons
from shared.widgets import name_by_tip

NOTE_SUFFIXES = frozenset({".md", ".markdown", ".txt"})
NOTE_FILTER = "Notes (*.md *.markdown *.txt);;All files (*)"

MARKERS = {(False, False): "", (True, False): "**", (False, True): "*", (True, True): "***"}
SOFT_BREAK = " "   # Shift+Enter in a QTextEdit: a line break inside a paragraph


TABLE_SEPARATOR_CHARS = frozenset("|-: ")


def to_markdown(doc: QTextDocument) -> str:
    """The sheet as Markdown, one paragraph a line, a table one line a row."""
    lines = []
    block = doc.begin()
    while block.isValid():
        table = QTextCursor(block).currentTable()
        if table is not None:
            lines.extend(_table_lines(table))
            block = doc.findBlock(table.lastPosition() + 1)
            continue
        if not _empty_beside_a_table_at_the_edge(block):
            lines.append(_paragraph(block))
        block = block.next()
    return "\n".join(lines).replace(SOFT_BREAK, "\n")


def _paragraph(block: QTextBlock) -> str:
    return "".join(MARKERS[style] + _markdown_escaped(text) + MARKERS[style]
                   for text, style in _runs(block))


def _empty_beside_a_table_at_the_edge(block: QTextBlock) -> bool:
    """The empty paragraph Qt keeps in front of a table that opens the sheet,
    or behind one that closes it: nothing the operator wrote."""
    if block.text():
        return False
    first, last = not block.previous().isValid(), not block.next().isValid()
    return (first and _in_table(block.next())) or (last and _in_table(block.previous()))


def _in_table(block: QTextBlock) -> bool:
    return block.isValid() and QTextCursor(block).currentTable() is not None


def _table_lines(table: QTextTable) -> list[str]:
    rows = ["| " + " | ".join(_cell_markdown(table.cellAt(r, c))
                              for c in range(table.columns())) + " |"
            for r in range(table.rows())]
    return rows[:1] + ["|" + "---|" * table.columns()] + rows[1:]


def _cell_markdown(cell: QTextTableCell) -> str:
    """A cell on one line: its paragraphs and line breaks become spaces, a
    bar in it is escaped."""
    block = cell.firstCursorPosition().block()
    end = cell.lastCursorPosition().position()
    parts = []
    while block.isValid() and block.position() <= end:
        parts.append(_paragraph(block).replace("|", "\\|"))
        block = block.next()
    return " ".join(parts).replace(SOFT_BREAK, " ")


def _runs(block) -> list[tuple[str, tuple[bool, bool]]]:
    """(text, (bold, italic)) of a paragraph, neighbours of one style merged."""
    runs: list[tuple[str, tuple[bool, bool]]] = []
    it = block.begin()
    while not it.atEnd():
        fragment = it.fragment()
        fmt = fragment.charFormat()
        style = (fmt.fontWeight() >= QFont.Weight.Bold, fmt.fontItalic())
        if runs and runs[-1][1] == style:
            runs[-1] = (runs[-1][0] + fragment.text(), style)
        else:
            runs.append((fragment.text(), style))
        it += 1
    return runs


def _markdown_escaped(text: str) -> str:
    return text.replace("\\", "\\\\").replace("*", "\\*")


def fill_from_markdown(doc: QTextDocument, text: str) -> None:
    """`doc` holding the Markdown `text`; anything else in it is gone."""
    doc.clear()
    insert_markdown(QTextCursor(doc), text)


def has_table(text: str) -> bool:
    lines = text.replace("\r\n", "\n").split("\n")
    return any(_table_length(lines, i) for i in range(len(lines)))


def insert_markdown(cursor: QTextCursor, text: str) -> None:
    """The Markdown `text` written in at `cursor`, its tables as tables;
    `cursor` ends up behind it."""
    lines = text.replace("\r\n", "\n").split("\n")
    plain: list[str] = []
    i = 0
    while i < len(lines):
        rows = _table_length(lines, i)
        if not rows:
            plain.append(lines[i])
            i += 1
            continue
        _insert_inline(cursor, "\n".join(plain))
        plain.clear()
        _insert_table(cursor, [lines[i]] + lines[i + 2:i + rows])
        i += rows
        if i < len(lines):      # into the paragraph Qt keeps behind the table
            plain.append(lines[i])
            i += 1
    _insert_inline(cursor, "\n".join(plain))


def _table_length(lines: list[str], i: int) -> int:
    """How many lines the table starting at line `i` takes; 0: none starts there."""
    if not (lines[i].lstrip().startswith("|") and i + 1 < len(lines)
            and _is_separator(lines[i + 1])):
        return 0
    end = i + 2
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        end += 1
    if not any(_row_cells(line) for line in [lines[i]] + lines[i + 2:end]):
        return 0      # bare bars: no column to make a table of
    return end - i


def _is_separator(line: str) -> bool:
    stripped = line.strip()
    return (stripped.startswith("|") and "-" in stripped
            and set(stripped) <= TABLE_SEPARATOR_CHARS)


def _insert_table(cursor: QTextCursor, lines: list[str]) -> None:
    """A table of the "| a | b |" rows `lines` at `cursor`; the cursor ends
    up in the paragraph behind it."""
    rows = [_row_cells(line) for line in lines]
    table = cursor.insertTable(len(rows), max(len(row) for row in rows), _table_format())
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            cursor.setPosition(table.cellAt(r, c).firstCursorPosition().position())
            _insert_inline(cursor, text)
    cursor.setPosition(table.lastPosition() + 1)


def _row_cells(line: str) -> list[str]:
    """The cells of a "| a | b |" row; an escaped \\| stays for _insert_inline."""
    cells, piece = [], ""
    text = line.strip()[1:]
    i = 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text):
            piece += text[i:i + 2]
            i += 2
            continue
        if text[i] == "|":
            cells.append(piece.strip())
            piece = ""
        else:
            piece += text[i]
        i += 1
    if piece.strip():
        cells.append(piece.strip())
    return cells


def _table_format() -> QTextTableFormat:
    fmt = QTextTableFormat()
    fmt.setBorder(1)
    fmt.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_Solid)
    fmt.setBorderCollapse(True)
    fmt.setCellSpacing(0)
    fmt.setCellPadding(3)
    return fmt


def _insert_inline(cursor: QTextCursor, text: str) -> None:
    """`text` written in at `cursor`: its stars as bold and italic, each line
    a paragraph."""
    bold = italic = False
    piece = []

    def flush():
        if piece:
            cursor.insertText("".join(piece), _char_format(bold, italic))
            piece.clear()
    i = 0
    while i < len(text):
        char = text[i]
        if char == "\\" and i + 1 < len(text):
            piece.append(text[i + 1])
            i += 2
        elif char == "*":
            stars = len(text[i:]) - len(text[i:].lstrip("*"))
            flush()
            bold, italic = _toggled(bold, italic, stars)
            i += stars
        elif char == "\n":
            flush()
            cursor.insertBlock()
            i += 1
        else:
            piece.append(char)
            i += 1
    flush()


def dropped_note_files(source: QMimeData) -> list[Path]:
    """The local Markdown and text files in a drop; anything else is no note."""
    if not source.hasUrls():
        return []
    paths = [Path(url.toLocalFile()) for url in source.urls() if url.isLocalFile()]
    return [p for p in paths if p.suffix.lower() in NOTE_SUFFIXES]


def read_note_file(path: Path) -> str:
    """The text of a note file: UTF-8, else Windows' own encoding (cp1252) as
    Notepad used to save it, else UTF-8 with its bad bytes replaced."""
    try:
        text, _encoding = read_playlist_text(path)
    except PlaylistEncodingError:
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _toggled(bold: bool, italic: bool, stars: int) -> tuple[bool, bool]:
    """The style after a run of `stars` markers: *** both, ** bold, * italic."""
    threes, rest = divmod(stars, 3)
    bold ^= (threes + (rest == 2)) % 2 == 1
    italic ^= (threes + (rest == 1)) % 2 == 1
    return bold, italic


def _char_format(bold: bool, italic: bool) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setFontWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
    fmt.setFontItalic(italic)
    return fmt

# The Ctrl keys the sheet uses itself: undo/redo, the clipboard, select all,
# bold/italic and moving or deleting by word. Any other Ctrl or Alt key (a
# desk key, Ctrl+S, the notepad's own toggle) still reaches the window.
EDITOR_CTRL_KEYS = frozenset({
    Qt.Key.Key_Z, Qt.Key.Key_Y, Qt.Key.Key_A, Qt.Key.Key_C, Qt.Key.Key_X,
    Qt.Key.Key_V, Qt.Key.Key_B, Qt.Key.Key_I, Qt.Key.Key_S, Qt.Key.Key_Left, Qt.Key.Key_Right,
    Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Home, Qt.Key.Key_End,
    Qt.Key.Key_Delete, Qt.Key.Key_Backspace})
COMMAND_MODS = (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
                | Qt.KeyboardModifier.MetaModifier)


def is_function_key(key) -> bool:
    return Qt.Key.Key_F1.value <= key <= Qt.Key.Key_F35.value


def _readable_notes(files: list[Path]) -> list[str]:
    """The text of each dropped file that can be read; a drop has no one to
    tell about the others."""
    texts = []
    for path in files:
        try:
            texts.append(read_note_file(path))
        except OSError:
            continue
    return texts


class NotepadEdit(QTextEdit):
    """The sheet itself. Typing keys are its own; a paste comes in as plain
    text, so a copied web page does not bring its fonts and colours along,
    and pasted Markdown with a table in it is read as Markdown."""

    leaveRequested = Signal()       # Esc
    boldRequested = Signal()        # Ctrl+B
    italicRequested = Signal()      # Ctrl+I
    exportRequested = Signal()      # Ctrl+S: the notes, not the window's M3U save

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptRichText(False)

    def canInsertFromMimeData(self, source):
        return bool(dropped_note_files(source)) or super().canInsertFromMimeData(source)

    def insertFromMimeData(self, source):
        files = dropped_note_files(source)
        if files:
            self.insert_markdown_here("\n".join(_readable_notes(files)))
            return
        text = source.text() if source.hasText() else ""
        if not has_table(text):
            super().insertFromMimeData(source)
            return
        self.insert_markdown_here(text)

    def insert_markdown_here(self, text: str) -> None:
        """Markdown written in at the cursor, over a selection, as one Ctrl+Z step."""
        cursor = self.textCursor()
        cursor.beginEditBlock()
        cursor.removeSelectedText()
        insert_markdown(cursor, text)
        cursor.endEditBlock()
        self.setTextCursor(cursor)

    def event(self, e):
        if e.type() == QEvent.Type.ShortcutOverride and self.owns_key(e):
            e.accept()
            return True
        return super().event(e)

    @staticmethod
    def owns_key(e) -> bool:
        """Is this key the sheet's, ahead of any shortcut of the window?"""
        key = e.key()
        mods = e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if key == Qt.Key.Key_Escape:
            return True
        if not mods & COMMAND_MODS:
            return not is_function_key(key)
        return (bool(mods & Qt.KeyboardModifier.ControlModifier)
                and not mods & Qt.KeyboardModifier.AltModifier
                and key in EDITOR_CTRL_KEYS)

    def keyPressEvent(self, e):
        mods = e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if e.key() == Qt.Key.Key_Escape:
            self.leaveRequested.emit()
        elif mods == Qt.KeyboardModifier.ControlModifier and e.key() == Qt.Key.Key_B:
            self.boldRequested.emit()
        elif mods == Qt.KeyboardModifier.ControlModifier and e.key() == Qt.Key.Key_I:
            self.italicRequested.emit()
        elif mods == Qt.KeyboardModifier.ControlModifier and e.key() == Qt.Key.Key_S:
            self.exportRequested.emit()
        else:
            super().keyPressEvent(e)
            return
        e.accept()


class NotepadPane(QWidget):
    """The sheet with its 𝐁 and 𝐼 buttons."""

    changed = Signal()              # typed into (not a sheet loaded)
    leaveRequested = Signal()       # Esc in the sheet
    dockRequested = Signal()        # 📌 put me back into the main window

    def __init__(self, parent=None):
        super().__init__(parent)
        self.loading = False
        self.edit = NotepadEdit()
        self.edit.setPlaceholderText(
            "Your own notes — Ctrl+B bold, Ctrl+I italic, Esc back to the list.")
        self.bold_btn = self._style_button("B", "Bold (Ctrl+B)")
        bold_font = self.bold_btn.font()
        bold_font.setBold(True)
        self.bold_btn.setFont(bold_font)
        self.italic_btn = self._style_button("I", "Italic (Ctrl+I)")
        italic_font = self.italic_btn.font()
        italic_font.setItalic(True)
        self.italic_btn.setFont(italic_font)
        # Only up while the sheet floats, like the cartwall's 📌: Qt's own way
        # back (a drag, a double-click on the title bar) is not findable.
        self.dock_btn = QToolButton()
        self.dock_btn.setIcon(icons.icon("pin"))
        self.dock_btn.setAutoRaise(True)
        self.dock_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.dock_btn.setToolTip(
            "Put the notes back into the main window.\n"
            "They return to the edge they were last docked at.")
        name_by_tip(self.dock_btn)
        self.dock_btn.setVisible(False)
        self.folder = ""            # where the last import or export went
        self.import_btn = self._file_button(
            "import", "Import notes from a Markdown or text file, at the cursor.\n"
                      "Dropping the file onto the sheet does the same.")
        self.export_btn = self._file_button("export", "Export the notes as a Markdown file (Ctrl+S).")
        self.clear_btn = self._file_button("trash", "Empty the whole sheet, no selection needed.\nCtrl+Z brings the notes back.")

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.bold_btn)
        row.addWidget(self.italic_btn)
        row.addSpacing(8)
        row.addWidget(self.import_btn)
        row.addWidget(self.export_btn)
        row.addWidget(self.clear_btn)
        row.addStretch(1)
        row.addWidget(self.dock_btn)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.addLayout(row)
        lay.addWidget(self.edit, 1)

        self.bold_btn.clicked.connect(self.toggle_bold)
        self.italic_btn.clicked.connect(self.toggle_italic)
        self.edit.boldRequested.connect(self.toggle_bold)
        self.edit.italicRequested.connect(self.toggle_italic)
        self.edit.exportRequested.connect(self.export_notes)
        self.edit.leaveRequested.connect(self.leaveRequested.emit)
        self.dock_btn.clicked.connect(self.dockRequested.emit)
        self.import_btn.clicked.connect(self.import_notes)
        self.export_btn.clicked.connect(self.export_notes)
        self.clear_btn.clicked.connect(self.clear_sheet)
        self.edit.currentCharFormatChanged.connect(self._show_format)
        self.edit.textChanged.connect(self._on_text_changed)

    @staticmethod
    def _style_button(text: str, tip: str) -> QToolButton:
        b = QToolButton()
        b.setText(text)
        b.setToolTip(tip)
        b.setCheckable(True)
        b.setAutoRaise(True)
        # The keyboard stays in the sheet while the button is clicked.
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        return b

    @staticmethod
    def _file_button(icon_name: str, tip: str) -> QToolButton:
        b = QToolButton()
        b.setIcon(icons.icon(icon_name))
        # As tall as the B and I beside it: the style's tool button size
        # made the icons twice their height.
        side = b.fontMetrics().ascent()
        b.setIconSize(QSize(side, side))
        b.setToolTip(tip)
        name_by_tip(b)
        b.setAutoRaise(True)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        return b

    def import_notes(self):
        path = ask.open_file(self, "Import notes", self.folder, NOTE_FILTER)
        if not path:
            return
        try:
            text = read_note_file(Path(path))
        except OSError as exc:
            ask.warn(self, "Import notes", i18n.t("Could not read file:\n%s") % exc)
            return
        self.folder = str(Path(path).parent)
        self.edit.insert_markdown_here(text)

    def export_notes(self):
        start = str(Path(self.folder) / "notes.md") if self.folder else "notes.md"
        path = ask.save_file(self, "Export notes", start, NOTE_FILTER)
        if not path:
            return
        try:
            Path(path).write_text(self.sheet(), encoding="utf-8")
        except OSError as exc:
            ask.warn(self, "Export notes", i18n.t("Could not write file:\n%s") % exc)
            return
        self.folder = str(Path(path).parent)

    def clear_sheet(self):
        """🗑 Empty the whole sheet, with or without a selection. One step on
        the undo stack, so Ctrl+Z brings it back instead of a question first;
        what is typed next starts plain, not in the first word's bold."""
        cursor = self.edit.textCursor()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.removeSelectedText()
        cursor.setCharFormat(QTextCharFormat())
        self.edit.setTextCursor(cursor)
        self.edit.setCurrentCharFormat(QTextCharFormat())
        self.edit.setFocus()

    def sheet(self) -> str:
        """The sheet as stored: Markdown, bold and italic included."""
        return to_markdown(self.edit.document())

    def set_sheet(self, markdown: str) -> None:
        """Show a stored sheet; loading it is no change to store again, and
        no step Ctrl+Z could take back."""
        doc = self.edit.document()
        self.loading = True
        try:
            doc.setUndoRedoEnabled(False)
            fill_from_markdown(doc, markdown)
        finally:
            doc.setUndoRedoEnabled(True)
            self.loading = False

    def set_floating(self, on: bool) -> None:
        """The dock was dragged out of the window, or put back into it."""
        self.dock_btn.setVisible(bool(on))

    def toggle_bold(self):
        fmt = QTextCharFormat()
        bold = self.edit.fontWeight() >= QFont.Weight.Bold
        fmt.setFontWeight(QFont.Weight.Normal if bold else QFont.Weight.Bold)
        self.edit.mergeCurrentCharFormat(fmt)
        self._show_format(self.edit.currentCharFormat())

    def toggle_italic(self):
        fmt = QTextCharFormat()
        fmt.setFontItalic(not self.edit.fontItalic())
        self.edit.mergeCurrentCharFormat(fmt)
        self._show_format(self.edit.currentCharFormat())

    def _show_format(self, fmt: QTextCharFormat):
        self.bold_btn.setChecked(fmt.fontWeight() >= QFont.Weight.Bold)
        self.italic_btn.setChecked(fmt.fontItalic())

    def _on_text_changed(self):
        if not self.loading:
            self.changed.emit()
