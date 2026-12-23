"""Asking the disk about a path the user is typing, off the window's thread.

A folder on a network drive that is gone keeps the asking thread waiting for
seconds. ⚙ Settings asked while it was built and again for every character
typed, and the window stood still (review 2026-12-22 DB2).
"""
import itertools
import logging
import threading
from collections.abc import Callable

from PySide6.QtCore import QObject, QTimer, Signal

log = logging.getLogger("dancesport.path_look")

LOOK_DELAY_MS = 300   # typing has to pause this long before the disk is asked


class LookNews(QObject):
    """The answers of every look. One for the whole program and never deleted,
    so a look still waiting when its dialog closes has something to report to."""
    answered = Signal(int, object, object)   # ticket, question, answer


LOOK_NEWS = LookNews()
TICKETS = itertools.count(1)


class PathLook(QObject):
    """`ask(question)` runs `look(question)` on a thread and hands the answer to
    `show`, unless another question came meanwhile. One look at a time: a drive
    that hangs must not collect a thread for every pause in the typing."""

    def __init__(self, parent: QObject, look: Callable, show: Callable):
        super().__init__(parent)
        self.look = look
        self.show = show
        self.wanted = None        # the question on the field now; None: nothing to ask
        self.ticket = 0           # of the look that runs; 0: none
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(LOOK_DELAY_MS)
        self.timer.timeout.connect(self._start)
        LOOK_NEWS.answered.connect(self._on_answered)

    def ask(self, question, *, now: bool = False):
        self.wanted = question
        self.timer.stop()
        if now:
            self._start()
        else:
            self.timer.start()

    def forget(self):
        """Nothing to look for any more; a running look's answer is dropped."""
        self.wanted = None
        self.timer.stop()

    def busy(self) -> bool:
        return bool(self.ticket) or self.timer.isActive()

    def _start(self):
        if self.ticket or self.wanted is None:
            return   # `_on_answered` asks again once the running look is back
        self.ticket = ticket = next(TICKETS)
        look, question = self.look, self.wanted

        def run():
            answer = None
            try:
                answer = look(question)
            except Exception as exc:
                log.debug("📁 A path could not be looked up: %s", exc)
            LOOK_NEWS.answered.emit(ticket, question, answer)

        threading.Thread(target=run, name="path-look", daemon=True).start()

    def _on_answered(self, ticket: int, question, answer):
        if ticket != self.ticket:
            return   # another field's look
        self.ticket = 0
        if question == self.wanted:
            self.show(answer)
        elif not self.timer.isActive():
            self._start()
