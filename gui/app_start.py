"""The app's start-up guards: one instance per app folder, the crash and
session logs, Qt's own messages in the log, the taskbar identity, Ctrl+C in
the console, and the notice about last session's crash.

Extracted from dancesport_gui.py; `run_gui` there calls them in order.
"""
import logging
import os
import re
import signal
import sys
from pathlib import Path

import shiboken6
from PySide6.QtCore import QSysInfo, QThread, QTimer, QtMsgType, qInstallMessageHandler
from PySide6.QtWidgets import QApplication, QMessageBox

import planner.config
from gui.common import APP_USER_MODEL_ID
from gui.dialogs import load_settings
from planner import i18n
from planner.system_info import runs_as
from shared import app_logging, ask

log = logging.getLogger("dancesport.gui")

# Enough of the previous run's log for the crash note's last 80 lines.
SESSION_TAIL_BYTES = 64 << 10


def take_instance_lock():
    """🔒 A lock on the app folder: held, this is the first instance; not held,
    another one is running and must not overwrite its diagnostics. The lock
    lives as long as the returned object is referenced."""
    from PySide6.QtCore import QLockFile
    lock = QLockFile(str(planner.config.APP_DIR / "app.lock"))
    lock.tryLock(500)       # a scanner may hold a leftover file for a moment
    return lock


def _lock_owner_runs(lock) -> bool:
    """🔒 Whether the instance named in app.lock may still be running.

    Every quit leaves the file behind, and Windows can't delete it while a
    sync tool or virus scanner has it open: Qt then answers as if another
    instance held it. A live instance's file is always readable, so one that
    names nobody has no owner. Whether another PC runs the app can't be seen
    from here: it counts as running."""
    if sys.platform != "win32":
        return True
    pid, host, name = lock.getLockInfo()
    if not pid:
        return False
    return host != QSysInfo.machineHostName() or runs_as(pid, name)


def already_running(lock) -> bool:
    """🔒 True, after saying so, when `lock` is not held: another instance owns
    the app folder. Two of them restored and rewrote one autosave, so the one
    closed last won and the other's playlist was gone. Before anything else
    touches that folder (logs, a pending venue pack)."""
    if lock.isLocked():
        return False
    from PySide6.QtCore import QLockFile
    if lock.error() != QLockFile.LockError.LockFailedError or not _lock_owner_runs(lock):
        # Not another instance: the folder is unwritable, or a sync tool or
        # virus scanner holds app.lock. Quitting with "already running" would
        # leave the operator with no app at all.
        log.warning("🔒 Instance lock not taken, running without it\n"
                    "error: %s", lock.error())
        return False
    log.warning("🔒 Another instance is already running\n"
                "this one exits without touching the app folder")
    _app = QApplication.instance() or QApplication(sys.argv)   # kept alive for the box
    i18n.apply_settings(load_settings())      # the language, no more is set up yet
    ask.inform(
        None, i18n.t("Already running"),
        i18n.t("DanceSport Planner & Player is already running.\n"
               "Switch to its window; a second copy would overwrite its playlist."))
    return True


def install_crash_log(suffix=""):
    """💥 Hard crashes into crash.log; returns what the previous run left there.
    A second instance (`suffix`) writes crash.<suffix>.log instead."""
    # Capture hard crashes even with no console (pythonw / double-click launch):
    # a native fault (segfault / C++ abort) is dumped by faulthandler, and any
    # unhandled Python exception (which PySide6 can turn fatal) is logged too. Both
    # go to crash.log next to the app so we can see WHERE it died.
    import faulthandler
    import threading
    crash_path = planner.config.APP_DIR / f"crash{suffix}.log"
    # Read the PREVIOUS run's log before the "w" open below truncates it — a
    # non-empty file means the last session crashed (or hit an unhandled
    # exception) and nobody may have seen it.
    prev_crash = ""
    try:
        if crash_path.exists():
            prev_crash = crash_path.read_text(encoding="utf-8", errors="replace").strip()
            if prev_crash:
                # Kept beside this session's crash.log, which the open below
                # empties: Export log takes it along (a Mac crash was gone by
                # the time its logs were exported).
                (planner.config.APP_DIR / f"crash.prev{suffix}.log").write_text(
                    prev_crash, encoding="utf-8")
                # Windows writes its minidump a moment AFTER faulthandler's text.
                from shared.crash_dump import latest_dump_text
                dump = latest_dump_text(crash_path.stat().st_mtime - 5)
                if dump:
                    prev_crash += "\n\n=== Windows crash dump ===\n" + dump
                    log.warning("💥 Crash dump of the previous session\n%s", dump)
    except Exception as exc:
        log.debug("💥 Could not read the previous crash.log: %s", exc)
    try:
        # Deliberately not a `with`: faulthandler holds this handle for the whole
        # run, so it must outlive this function.
        _crash_log = open(crash_path, "w", encoding="utf-8")  # noqa: SIM115
        faulthandler.enable(file=_crash_log)
    except Exception:
        _crash_log = None

    def _log_uncaught(exc_type, exc, tb):
        import traceback as _tb
        text = "".join(_tb.format_exception(exc_type, exc, tb))
        log.error("💥 Uncaught exception:\n%s", text)
        if _crash_log is not None:
            _crash_log.write("\n=== Uncaught Python exception ===\n" + text)
            _crash_log.flush()
    sys.excepthook = _log_uncaught

    def _log_thread(args):
        _log_uncaught(args.exc_type, args.exc_value, args.exc_traceback)
    threading.excepthook = _log_thread
    return prev_crash


def open_session_log(suffix=""):
    """📝 The running log into session.log; returns the previous run's log.
    A second instance (`suffix`) writes session.<suffix>.log instead."""
    # Breadcrumbs. A native fault (access violation) dumps only the Python stack,
    # and that stack is always the main thread parked in app.exec() — it says the
    # app died inside Qt, not WHAT it was doing. So the running log goes to
    # session.log next to crash.log, flushed line by line: its last entries name
    # the track that started, the worker that ran, the dialog that opened right
    # before the fault. The previous run is kept as session.prev.log.
    session_path = planner.config.APP_DIR / f"session{suffix}.log"
    prev_path = planner.config.APP_DIR / f"session.prev{suffix}.log"
    prev_session = ""
    try:
        if session_path.exists():
            # Read first: the crash note needs it even when the rename fails.
            prev_session = _log_tail(session_path)
            # Renamed, not copied: an evening's log runs to megabytes.
            os.replace(session_path, prev_path)
    except Exception as exc:
        log.debug("📝 Could not keep the previous session log: %s", exc)
    try:
        app_logging.addFileSink(session_path)
    except Exception as exc:
        log.debug("📝 Could not open the session log: %s", exc)
    return prev_session


def _log_tail(path: Path) -> str:
    """The last SESSION_TAIL_BYTES of a log, from its first whole line on:
    the crash note shows the last 80 lines only."""
    with path.open("rb") as f:
        size = f.seek(0, os.SEEK_END)
        f.seek(max(0, size - SESSION_TAIL_BYTES))
        data = f.read()
    if size > SESSION_TAIL_BYTES:
        data = data.partition(b"\n")[2]
    return data.decode("utf-8", errors="replace")


NATIVE_CHILD_WARNING = re.compile(r"QWidgetWindow\((0x[0-9a-fA-F]+),.*must be a top level window")


def native_child_named_in(msg: str) -> str | None:
    """🧩 The widget behind Qt's "must be a top level window" and its parents,
    e.g. "QWidget#holder < MainWindow". Qt names the window by its address
    only: a menu opened on a plain widget that has turned into a native child
    window. None for any other message, off the GUI thread, or unfound."""
    found = NATIVE_CHILD_WARNING.search(msg)
    app = QApplication.instance()
    if found is None or app is None or QThread.currentThread() != app.thread():
        return None
    address = int(found.group(1), 16)
    for widget in QApplication.allWidgets():
        handle = widget.windowHandle()
        if handle is not None and shiboken6.getCppPointer(handle)[0] == address:
            return _widget_chain(widget)
    return None


def _widget_chain(widget) -> str:
    names = []
    while widget is not None:
        name = type(widget).__name__
        names.append(f"{name}#{widget.objectName()}" if widget.objectName() else name)
        widget = widget.parentWidget()
    return " < ".join(names)


def route_qt_messages():
    """🧩 Qt's qWarning and friends into the Python log."""
    # Qt's own diagnostics into the same file — the multimedia backend reports
    # its failures through qWarning, where nothing was listening until now.
    # No Qt debug category is switched on to feed it: the handler is Python, so
    # it runs on the sender's thread, and a message from the FFmpeg renderer's
    # thread while the GUI thread waits on that thread in QMediaPlayer.stop()
    # deadlocks on the GIL (tests/player/test_audio_dropouts.py).
    def _qt_message(mode, _ctx, msg):
        log.log({QtMsgType.QtDebugMsg: logging.DEBUG,
                 QtMsgType.QtInfoMsg: logging.INFO,
                 QtMsgType.QtWarningMsg: logging.WARNING,
                 QtMsgType.QtCriticalMsg: logging.ERROR,
                 QtMsgType.QtFatalMsg: logging.CRITICAL}.get(mode, logging.INFO),
                "🧩 Qt: %s", msg)
        widget = native_child_named_in(msg)
        if widget:
            log.warning("🧩 Qt: that window belongs to\n"
                        "widget: %s", widget)
    qInstallMessageHandler(_qt_message)


def set_taskbar_identity():
    """🪟 The taskbar button groups under the app's own icon."""
    # Windows groups taskbar buttons by an "AppUserModelID". Without an explicit
    # one a Python-hosted app inherits the interpreter's identity and shows the
    # generic python.exe icon — set our own BEFORE any window is created so the
    # taskbar picks up the app icon below.
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                APP_USER_MODEL_ID)
        except Exception as exc:
            log.debug("🪟 Could not set the taskbar AppUserModelID: %s", exc)


def quit_on_ctrl_c(window):
    """⌨ Ctrl+C in the console closes the window the way ✕ does."""
    # Python's own handler raises KeyboardInterrupt in the next Python code
    # that runs — under Qt a native event filter or a slot, where PySide only
    # prints it: the window stayed open and crash.log flagged a crash. The
    # close waits for the event loop, out of whatever the handler broke into.
    def ask_to_close(_signum, _frame):
        log.info("⌨ Ctrl+C in the console: closing")
        QTimer.singleShot(0, window.close)
    signal.signal(signal.SIGINT, ask_to_close)


def show_previous_crash(window, prev_crash, prev_session):
    """💥 Tell about last session's crash, with its log under the details."""
    log.warning("💥 Previous session left a non-empty crash.log (%s chars)",
                len(prev_crash))
    box = QMessageBox(window)
    box.setIcon(QMessageBox.Icon.Warning)
    # faulthandler's dump means the process was killed; an uncaught Python
    # exception alone is logged while the app may well have carried on.
    if "fatal exception" in prev_crash.lower() or "Fatal Python error" in prev_crash:
        box.setWindowTitle("Previous session crashed")
        box.setText(
            "💥  The app did not shut down cleanly last time.\n\n"
            "The crash log of that session is under 'Show Details…' "
            "(it is overwritten on every start).")
    else:
        box.setWindowTitle("Previous session logged an error")
        box.setText(
            "⚠  Last session hit an error it did not handle; the app may have "
            "kept running.\n\n"
            "The error is under 'Show Details…' (it is overwritten on every start).")
    # The stack alone never says what the app was doing — the tail of that
    # session's log does. Both go into the details, so one copy-paste is
    # enough to find the crash.
    tail = "\n".join(prev_session.splitlines()[-80:])
    box.setDetailedText(
        prev_crash[-20000:]
        + ("\n\n=== Last log lines of that session ===\n" + tail if tail else ""))
    box.exec()
