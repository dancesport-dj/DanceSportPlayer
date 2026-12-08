"""A question field as in the usual AI chats: several lines, Enter sends.

Enter and Ctrl+Enter send, Shift+Enter starts a new line. The field starts
three lines high, grows with its text up to eight lines and scrolls beyond.
"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QPlainTextEdit

MIN_LINES = 3


MAX_LINES = 8


class ChatInput(QPlainTextEdit):
    """Multi-line text field whose Enter emits `submitted` instead of a new line."""

    submitted = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTabChangesFocus(True)
        self.document().contentsChanged.connect(self._fit_height)
        self._fit_height()

    def keyPressEvent(self, event):
        if event.key() not in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            super().keyPressEvent(event)
        elif event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.insertPlainText("\n")
        else:
            # Never handed on: the dialog's default button would take it too.
            event.accept()
            self.submitted.emit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_height()   # a new width wraps the text into more or fewer lines

    def _fit_height(self):
        lines = max(MIN_LINES, min(MAX_LINES, self._visual_lines()))
        margins = self.contentsMargins()
        height = (lines * self.fontMetrics().lineSpacing()
                  + 2 * self.document().documentMargin() + margins.top() + margins.bottom())
        self.setFixedHeight(round(height))
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded
                                        if self._visual_lines() > MAX_LINES
                                        else Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def _visual_lines(self) -> int:
        """Lines on screen, wrapped ones counted; the plain-text layout measures in lines."""
        return max(1, round(self.document().size().height()))
