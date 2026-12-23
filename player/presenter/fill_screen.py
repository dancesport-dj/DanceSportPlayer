"""🖥 How the presenter screen fills its monitor.

Windows and Linux: Qt's full screen. A Mac: no native full screen. That one
opens a Space of its own, and with the menu bar set to stay visible in full
screen (System Settings › Control Center) macOS shows the menu bar and the
window's title bar over the hall's picture. The Mac's presenter is a window
without a frame, as large as its monitor, lifted above the menu bar and the
Dock. The main window keeps the native full screen: the desk wants its menu.
"""
import ctypes
import ctypes.util
import logging
import sys

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget

log = logging.getLogger(__name__)

MAC = sys.platform == "darwin"
FILLING = "_fills_screen"   # the Mac window's own "full screen" mark
OVER_MENU_BAR = 25          # NSMainMenuWindowLevel (24) + 1
NORMAL_LEVEL = 0            # NSNormalWindowLevel


def place(win: QWidget, geometry: QRect) -> None:
    """Put `win` on the monitor at `geometry`. A full-screen window ignores
    setGeometry, so it drops out of it first and a monitor change really
    moves it; shown there, since a window made early (untied) reaches
    another monitor only when shown."""
    if win.isFullScreen():
        win.showNormal()
    win.setGeometry(geometry)
    win.show()


def is_full(win: QWidget) -> bool:
    if MAC:
        return bool(win.property(FILLING))
    return win.isFullScreen()


def enter(win: QWidget, area: QRect | None = None) -> None:
    """Fill the monitor at `area`, by default the one `win` stands on."""
    if not MAC:
        win.showFullScreen()
        return
    area = area or win.screen().geometry()
    if not is_full(win):
        _set_frame(win, False)
        win.setProperty(FILLING, True)
    win.setGeometry(area)
    win.show()
    _set_level(win, OVER_MENU_BAR)


def leave(win: QWidget) -> None:
    """Back to a normal window, framed on a Mac, so it can be dragged to
    another monitor by hand."""
    if not MAC:
        win.showNormal()
        return
    area = win.screen().availableGeometry()
    _set_level(win, NORMAL_LEVEL)
    _set_frame(win, True)
    win.setProperty(FILLING, False)
    win.setGeometry(area.adjusted(area.width() // 6, area.height() // 6,
                                  -area.width() // 6, -area.height() // 6))
    win.show()


def toggle(win: QWidget) -> None:
    (leave if is_full(win) else enter)(win)


def _set_frame(win: QWidget, framed: bool) -> None:
    """A changed window flag makes the native window anew, tied to its
    parent as a transient again: untie it, as the desk did when it made the
    screen, or a window-modal ⚙ Settings would block it. create(), not
    winId(): that one gives every part of the parent a native window too."""
    win.setWindowFlag(Qt.WindowType.FramelessWindowHint, not framed)
    win.create()
    handle = win.windowHandle()
    if handle is not None:
        handle.setTransientParent(None)  # pyright: ignore[reportArgumentType]  # the stub wants a QWindow, PySide6 takes None


def _set_level(win: QWidget, level: int) -> None:
    """[[view window] setLevel:level] on the window's NSView, through the
    Objective-C runtime: Qt names no level above the menu bar. Only the cocoa
    plugin has an NSView; another plugin's winId() would crash the runtime."""
    if QGuiApplication.platformName() != "cocoa":
        return
    try:
        objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc") or "libobjc.dylib")
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]
        # objc_msgSend is called with each call's own prototype (arm64).
        get = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
            ("objc_msgSend", objc))
        put = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long)(
            ("objc_msgSend", objc))
        window = get(int(win.winId()), objc.sel_registerName(b"window"))
        if window:
            put(window, objc.sel_registerName(b"setLevel:"), level)
    except (OSError, AttributeError, TypeError) as exc:
        log.warning("🖥 Presenter window level not set\n"
                    "level: %d\n"
                    "error: %s", level, exc)
