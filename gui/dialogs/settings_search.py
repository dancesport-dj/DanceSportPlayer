"""🔎 Find a setting: a field above the ⚙ Settings tabs that jumps to the row
whose text matches, on any tab, a folded ▸ Advanced included.

It matches what the dialog shows, the translated text of labels, checkboxes,
buttons and group box titles, so a German dialog is searched in German.
Every match is marked on every tab while the field holds the text, the one
jumped to stronger than the rest; a fold that hides one opens at once.
"""
import html
import re
from collections.abc import Iterator
from contextlib import contextmanager

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractButton,
    QGroupBox,
    QLabel,
    QLineEdit,
    QScrollArea,
    QWidget,
)

from gui.dialogs.settings_tree import SettingsTree, can_be_shown, open_to, page_of, unfold_to

MIN_CHARS = 2
# Dark text on amber: readable on the light and the dark themes alike.
MATCH_CSS = "background-color:#ffecb3; color:#1a1a1a;"
CURRENT_CSS = "background-color:#ffc107; color:#1a1a1a;"
TAG = re.compile(r"<[^>]+>")


def caption_of(widget: QWidget) -> str:
    """The text a widget shows, without its markup."""
    if isinstance(widget, QGroupBox):
        text = widget.title()
    elif isinstance(widget, (QLabel, QAbstractButton)):
        text = widget.text()
    else:
        return ""
    return html.unescape(TAG.sub("", text))


class SettingsSearch(QObject):
    """The 🔎 field, its hit count, and the jump to each hit."""

    def __init__(self, tree: SettingsTree, parent: QObject):
        """The tree shows where the hits are; its tabs are searched."""
        super().__init__(parent)
        self.tree = tree
        self.tabs = tree.tabs
        self.folds = tree.folds
        self.hits: list[QWidget] = []
        self.at = -1
        self.marked: dict[QWidget, tuple[str, str]] = {}   # widget → (sheet before, sheet set)
        self.field = QLineEdit()
        self.field.setPlaceholderText("🔎 Find a setting…")
        self.field.setToolTip("Enter: the next match. Esc: empty the field.")
        self.field.setClearButtonEnabled(True)
        self.field.textChanged.connect(self._find)
        self.field.installEventFilter(self)
        self.count = QLabel()
        self.count.setStyleSheet("color:#666; font-size:11px;")
        self.count.hide()   # no gap above the tree while nothing is searched

    def eventFilter(self, watched, event):
        """Enter is the next hit, not ✔ OK; Esc empties the field before it
        closes the dialog."""
        if watched is self.field and event.type() == QEvent.Type.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._next_hit()
                return True
            if event.key() == Qt.Key.Key_Escape and self.field.text():
                self.field.clear()
                return True
        return super().eventFilter(watched, event)

    def _next_hit(self) -> None:
        if not self.hits:
            return
        if self.at >= 0:
            self._mark(self.hits[self.at], MATCH_CSS)
        self.at = (self.at + 1) % len(self.hits)
        self._reveal(self.hits[self.at])
        self._show_count()

    @contextmanager
    def tab_rebuilt(self) -> Iterator[None]:
        """Around building a tab anew: the marks come off the old widgets
        first, and the new ones are searched without a jump."""
        at = self.at
        self._unmark()
        self.hits = []
        try:
            yield
        finally:
            self._collect(self.field.text())
            if self.hits:
                self.at = min(at, len(self.hits) - 1)
                self._mark(self.hits[self.at], CURRENT_CSS)
            self._show_count()

    def _find(self, text: str) -> None:
        self._collect(text)
        self._next_hit()
        self._show_count()

    def _collect(self, text: str) -> None:
        """Every match for the text, marked, with none of them jumped to yet."""
        needle = text.strip().casefold()
        self.hits = [] if len(needle) < MIN_CHARS else [
            w for w in self._candidates() if needle in caption_of(w).casefold()]
        self.at = -1
        self._unmark()
        for hit in self.hits:
            unfold_to(hit, self.folds)
            self._mark(hit, MATCH_CSS)
        if len(needle) < MIN_CHARS:
            self.tree.clear_filter()
        else:
            self.tree.filter_to(self.hits)

    def _show_count(self) -> None:
        if len(self.field.text().strip()) < MIN_CHARS:
            self.count.setText("")
        elif not self.hits:
            self.count.setText("No match")
        else:
            self.count.setText(f"{self.at + 1} / {len(self.hits)}")
        self.count.setVisible(bool(self.count.text()))

    def _candidates(self):
        """Every captioned widget of every tab the app mode shows, in tab order."""
        for i in range(self.tabs.count()):
            if not self.tabs.isTabVisible(i):
                continue
            page = page_of(self.tabs, i)
            for w in page.findChildren(QWidget):
                if caption_of(w).strip() and can_be_shown(w, page, self.folds):
                    yield w

    def _reveal(self, widget: QWidget) -> None:
        """Open what hides the widget, scroll it into view and mark it as the
        current match."""
        open_to(widget, self.folds)
        area = self.tabs.currentWidget()
        if isinstance(area, QScrollArea):
            # After the switch and the unfold have been laid out.
            QTimer.singleShot(0, self, lambda: area.ensureWidgetVisible(widget))
        self._mark(widget, CURRENT_CSS)

    def _mark(self, widget: QWidget, css: str) -> None:
        """Colour the widget's text background, on top of its own sheet."""
        before = self.marked[widget][0] if widget in self.marked else widget.styleSheet()
        if isinstance(widget, QGroupBox):
            sheet = f"{before} QGroupBox::title{{{css}}}"
        elif "{" in before:
            sheet = f"{before} {type(widget).__name__}{{{css}}}"
        else:
            sheet = f"{before};{css}" if before else css
        widget.setStyleSheet(sheet)
        self.marked[widget] = (before, sheet)

    def _unmark(self) -> None:
        """Every marked widget back to its own sheet, unless the dialog has
        set a new one since."""
        for widget, (before, sheet) in self.marked.items():
            if widget.styleSheet() == sheet:
                widget.setStyleSheet(before)
        self.marked.clear()
