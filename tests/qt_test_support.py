"""Shared setup and teardown for tests that build real Qt windows.

Not named test_*.py on purpose — unittest discovery would import it as a
test module.
"""
import sys
import unittest
from unittest import mock

import shiboken6
from PySide6.QtCore import QEventLoop, QObject, QThread, Signal
from PySide6.QtMultimedia import QAudioBufferOutput, QMediaPlayer
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from planner.models import note_class_tag_use

# For a test that measures text in pixels against limits set with Windows'
# fonts: Linux and macOS draw the same text a few pixels wider, and their CI
# legs failed on it (2026-12-22, the owner chose Windows only).
windows_fonts = unittest.skipUnless(
    sys.platform == "win32", "pixel limits measured with Windows' fonts")


def forget_saved_layout():
    """Drop the window layout a test window saved into the (redirected)
    settings file, so the next window opens on the defaults."""
    from gui.window.layout_store import LAYOUT_KEY
    from shared.stores import read_settings, save_settings_now
    settings = read_settings() or {}
    if not isinstance(settings, dict):
        return
    settings[LAYOUT_KEY] = {}
    save_settings_now(settings)


# Qt drops a message box's title on a Mac, where such a box shows none.
BOXES_HAVE_TITLES = sys.platform != "darwin"


def qapp():
    """The running QApplication, created on first use."""
    return QApplication.instance() or QApplication([])


def char_widths(widget, count: float) -> int:
    """`count` average characters of `widget`'s font, in px: a width limit that
    holds in any font. Offscreen on Windows every glyph is a 12 px box; Linux
    and the real app draw a proportional font about half as wide."""
    return round(count * widget.fontMetrics().averageCharWidth())


def own_tooltip(widget) -> str:
    """A settings widget's tooltip without the line ⚙ Settings adds that
    names its default (gui/dialogs/default_marks.py)."""
    return widget.toolTip().split("\n\nDefault: ")[0]


def settle_wall_checks(wall, timeout=3.0):
    """Let the cartwall's background file check finish and deliver its answer
    (#127: a pad's file is looked for off the GUI thread)."""
    import time
    end = time.monotonic() + timeout
    app = qapp()
    while time.monotonic() < end:
        app.processEvents()
        if not wall.checking:
            app.processEvents()
            return
        time.sleep(0.005)
    raise AssertionError("the cartwall file check never finished")


def settle_path_looks(owner, timeout=5.0):
    """Let the path lookups of `owner` (gui.dialogs.path_look) run and answer."""
    import time

    from gui.dialogs.path_look import PathLook
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        qapp().processEvents()
        if not any(look.busy() for look in owner.findChildren(PathLook)):
            return
        time.sleep(0.005)
    raise AssertionError("a path lookup never finished")


def reap_widget(w):
    """Destroy `w` now, rather than whenever an event loop next runs.

    `deleteLater()` only posts a DeferredDelete event, and a unittest run never
    spins an event loop to deliver it. So a plain `addCleanup(win.deleteLater)`
    frees nothing: every window a test builds stays alive for the whole process
    — timers, event filters and media players included — and each later test
    pays to walk the pile. Measured on test_app_mode, that took the same ten
    tests from 0.7s to 7.5s apiece and left 494 top-level widgets standing.

    Let the queue run dry first, while `w` is still whole. The grid defers a
    lot of its own work to `QTimer.singleShot(0, …)`, and a callback that fires
    after its widget is gone raises out of whatever event dispatch happens to be
    running — in the next test's module, which is a memorable way to spend an
    afternoon. Note the ordering: it is safe to drain *before* destroying
    anything and never after.

    Cancel and join the worker threads next: a test that plays a track arms a
    background SilenceWorker, and Qt aborts the whole process if a QThread is
    destroyed while its parent goes with it. MainWindow does the same on quit
    (`_stop_workers`), but a bare widget has no such teardown, so do it here
    for anything we are handed.

    Then close, so MainWindow.closeEvent stops the announcer engine and the
    cartwall voices, and destroy `w` outright. Its players are stopped first:
    a window still playing music asks before it closes, and nobody is there
    to answer.

    shiboken6.delete rather than deleteLater + a drained DeferredDelete queue:
    that queue is process-wide, so draining it also destroys every dialog other
    tests had merely queued, and their pending singleShot timers then fire on
    dead buttons. This touches nothing but `w`.
    """
    if not shiboken6.isValid(w):
        return          # a parent reaped earlier already took this one with it
    app = QApplication.instance()
    if app is not None:
        app.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
    for worker in w.findChildren(QThread):
        if not worker.isRunning():
            continue
        cancel = getattr(worker, "cancel", None)
        if callable(cancel):
            cancel()
        worker.wait(10_000)
    # What a worker said last is queued by now: heard while `w` is still whole.
    if app is not None:
        app.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
    for player in w.findChildren(QMediaPlayer):
        player.stop()
        # A tap's destructor calls back into its player. Left to Qt, the taps
        # (the player's children, see PairRoute._attach) go after the player
        # is half destroyed, and on macOS that segfaults. The app itself never
        # destroys its window (exit_app), so only a test gets here.
        player.setAudioBufferOutput(None)
        for tap in player.findChildren(QAudioBufferOutput):
            shiboken6.delete(tap)
    # The pads' players have no parent to be found by. One still sounding makes
    # the close wait for its fade: it was ignored, the window went all the same,
    # and the pad ran on into a later test, where it ended on a dead wall.
    # Not a test's stand-in for them: that one plays nothing.
    from player.audio.cart_voices import CartVoices
    voices = getattr(w, "cart_voices", None)
    if isinstance(voices, CartVoices):
        voices.cut_all()
    # A window whose autosave did not land asks before it closes (a test that
    # stubs _build_env to None gets there): nobody is here to click Yes.
    with mock.patch.object(QMessageBox, "question",
                           return_value=QMessageBox.StandardButton.Yes):
        w.close()
    shiboken6.delete(w)
    # MainWindow's ⏳ splash has no parent, so it does not go with `w`, and on
    # the StubLoader nothing ever accepts it. Left open, it stays the
    # application's modal widget and swallows the next tests' keys and clicks.
    splash = getattr(w, "loading_dlg", None)
    if isinstance(splash, QDialog) and shiboken6.isValid(splash):
        splash.accept()
        shiboken6.delete(splash)
    # A window's library load records whether the library uses class tags
    # (planner.models.note_class_tag_use). That flag is process-wide: left on,
    # it would file every untagged title of a later test as 'no_class'.
    note_class_tag_use(())


def running_threads() -> list:
    """Every QThread of this process that is running now."""
    import gc
    # type(), not isinstance(): isinstance looks through a weakref.proxy, and
    # one whose object is gone raises ReferenceError (full suite, 2026-12-06).
    # QThread's own isRunning(): a test's stand-in may answer True for ever.
    return [o for o in gc.get_objects()
            if issubclass(type(o), QThread) and shiboken6.isValid(o)
            and QThread.isRunning(o)]


def stop_stray_threads(before=(), timeout_ms: int = 30_000) -> list[str]:
    """Cancel and join every QThread still running that was not already
    running in `before` (running_threads() taken at the start), and name them.
    Under pytest-xdist a module shares its process with others, whose
    long-lived threads are not its to stop.

    reap_widget only joins the workers of the window it is handed, ten
    seconds each. One parented elsewhere, or a decode that outlasts that on a
    slow runner, still runs when the interpreter exits, and Qt aborts:
    0xC0000409, which Git Bash reports as exit code 127 after "OK" (the
    nightly monkey, 2026-12-06). Call it last in a module that walks a whole
    window."""
    known = {id(t) for t in before}
    stray = [t for t in running_threads() if id(t) not in known]
    for worker in stray:
        cancel = getattr(worker, "cancel", None)
        if callable(cancel):
            cancel()
        else:
            worker.requestInterruption()
            worker.quit()
    for worker in stray:
        worker.wait(timeout_ms)
    return [type(worker).__name__ for worker in stray]


class StubLoader:
    """Stands in for LibraryLoader: connectable signals, start() only notes
    that it was asked to."""

    class _Sig:
        def connect(self, *_a, **_kw):
            pass

    def __init__(self, *_a, **_kw):
        self.status = self._Sig()
        self.cache_ready = self._Sig()
        self.progress = self._Sig()
        self.finished_ok = self._Sig()
        self.error = self._Sig()
        self.started = False

    def start(self):
        self.started = True

    def go(self):
        pass

    def pause(self, _on):
        pass

    def stop(self):
        pass

    def isRunning(self):
        return False

    def wait(self, *_a):
        return True


class FakeRepositoryLoader(QObject):
    """Stands in for GlobalCacheLoader / GlobalLibraryLoader: the signals the
    thread sends, sent by the test (`finish`, `fail`) on the GUI thread."""
    done = Signal(object)
    error = Signal(str)
    cancelled = Signal()
    progress = Signal(int, int, str, bool)

    def __init__(self, *_a, **_kw):
        super().__init__()
        self.running = False
        self.cancel_asked = False

    def start(self):
        self.running = True

    def isRunning(self):
        return self.running

    def cancel(self):
        self.cancel_asked = True

    def finish(self, lib):
        self.running = False
        self.done.emit(lib)

    def fail(self, msg):
        self.running = False
        self.error.emit(msg)


def stub_window_startup(cls, settings=None):
    """For a test class that builds MainWindow: no library scan in the
    background, and `settings` in place of the settings file. Both are put back
    after the class, also when a test swapped `load_settings` again on its own.

    Returns the dancesport_gui module, imported only here so that Qt stays out
    of the test module's import."""
    import dancesport_gui
    for name, value in (("LibraryLoader", StubLoader),
                        ("load_settings",
                         lambda *_a, **_kw: dict(settings or {}))):
        patcher = mock.patch.object(dancesport_gui, name, value)
        patcher.start()
        cls.addClassCleanup(patcher.stop)
    return dancesport_gui


def route_boxes(test, box):
    """Send every box shared.ask opens to `box` for the rest of `test`.

    For a test that stands a whole QMessageBox in for a module's own name:
    the boxes reach Qt through shared.ask now, past that name, so ask is
    handed the same stand-in. ask reads the buttons off it too, so a
    `box.StandardButton.Yes` answer still reads as Yes."""
    from shared import ask
    patcher = mock.patch.object(ask, "QMessageBox", box)
    patcher.start()
    test.addCleanup(patcher.stop)
