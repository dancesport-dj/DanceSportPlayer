"""🪟 The app's one native event filter, alive as long as the process.

A QAbstractNativeEventFilter unregisters itself from the event dispatcher of
the thread its destructor runs on. A window freed by the garbage collector on
a worker thread took its filters along THERE: they stayed registered on the
GUI thread, and the next Windows message called a destroyed object ("pure
virtual method nativeEventFilter not implemented", full suite 2026-12-17).

So nothing that can die is a filter. This relay is installed once and never
freed; the drive watch and the taskbar buttons listen to it through weak
references, and a listener that goes, on whatever thread, is simply dropped.
"""
import contextlib
import weakref

from PySide6.QtCore import QAbstractNativeEventFilter
from PySide6.QtWidgets import QApplication

NOT_HANDLED = (False, 0)


class Relay(QAbstractNativeEventFilter):
    """Hands each native message to its listeners, in the order they came;
    the first that handles it ends the round."""

    def __init__(self):
        super().__init__()
        self.listeners: list[weakref.ref] = []

    def listen(self, listener) -> None:
        """`listener.nativeEventFilter(event_type, message)` hears every
        message from now on, until it is let go of or freed."""
        self.listeners.append(weakref.ref(listener))

    def stop_listening(self, listener) -> None:
        self.listeners = [ref for ref in self.listeners if ref() not in (None, listener)]

    def nativeEventFilter(self, event_type, message):
        for ref in list(self.listeners):
            listener = ref()
            if listener is None:
                self.listeners.remove(ref)
                continue
            with contextlib.suppress(RuntimeError):   # its Qt side is gone
                answer = listener.nativeEventFilter(event_type, message)
                if answer[0]:
                    return answer
        return NOT_HANDLED


# The relay and the app it is installed on. Never cleared: freeing the relay
# is exactly what must not happen off the GUI thread.
RELAY = Relay()
INSTALLED_ON: list[weakref.ref] = []


def listen(listener) -> Relay:
    """Let `listener` hear the app's native messages; installs the relay on
    the running app the first time. Returns the relay."""
    app = QApplication.instance()
    if app is not None and not any(seen() is app for seen in INSTALLED_ON):
        app.installNativeEventFilter(RELAY)
        INSTALLED_ON.append(weakref.ref(app))
    RELAY.listen(listener)
    return RELAY


def stop_listening(listener) -> None:
    RELAY.stop_listening(listener)
