"""🖌 Run something once a shown window has painted for the first time.

The window's first paint is where a start shows: Python work on another
thread takes the GIL away from it, and the open window freezes (the library
scan did, ~1.4 s). Work that can wait goes after that paint instead.
"""
from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, QTimer


class _FirstPaint(QObject):
    """Runs `then` once: right after `window`'s first paint, or after
    `latest_ms` should that never come."""

    def __init__(self, window: QObject, then: Callable[[], None], latest_ms: int):
        super().__init__(window)
        self.watched = window
        self.then: Callable[[], None] | None = then
        window.installEventFilter(self)
        QTimer.singleShot(latest_ms, self, self._run)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        # The window repaints itself and all its children in one UpdateRequest:
        # queued from here, `then` runs once that paint is done.
        if event.type() == QEvent.Type.UpdateRequest:
            QTimer.singleShot(0, self, self._run)
        return False

    def _run(self) -> None:
        then, self.then = self.then, None
        if then is None:
            return
        self.watched.removeEventFilter(self)
        then()


def after_first_paint(window: QObject, then: Callable[[], None], latest_ms: int) -> None:
    """Run `then` once the shown `window` has painted for the first time, at
    the latest after `latest_ms` (a window started minimized never paints)."""
    _FirstPaint(window, then, latest_ms)
