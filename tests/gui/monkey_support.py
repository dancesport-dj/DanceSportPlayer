#!/usr/bin/env python3
"""What the GUI monkeys and the click-through scenarios share.

The random monkeys (tests/gui/test_monkey.py) and the operator's scripted
paths through the manual (tests/gui/test_click_*.py) both drive a real
MainWindow built on a small library of silent MP3s, inside a sandbox that
answers every way out of the process (see LoadedWindow._sandbox). Not a test
module itself: nothing here is collected.
"""

import datetime
import functools
import ipaddress
import json
import os
import random
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unittest
import urllib.error
import urllib.request
from collections import deque
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

# Offscreen BEFORE any QApplication exists, and state files into a temp dir (the
# gui modules resolve those at import time — see test_gui_smoke.py).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_monkey_"))

import numpy as np
import shiboken6
from PySide6.QtCore import QAbstractListModel, QEvent, QEventLoop, QPoint, QPointF, QProcess, Qt, QTimer
from PySide6.QtGui import QColor, QContextMenuEvent, QDesktopServices, QDrag, QDropEvent, QKeyEvent, QShortcut
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QAbstractScrollArea,
    QAbstractSlider,
    QAbstractSpinBox,
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QMenu,
    QMessageBox,
    QRadioButton,
    QScrollBar,
    QSpinBox,
    QStyle,
    QStyleOptionButton,
    QTabBar,
    QWidget,
)

from planner.music.analysis import AudioFeatures
from player.audio import pair_route
from shared.columns import COL_PLAY, COL_TITLE
from tests.gui.monkey_novelty import VISITS_ENV, Novelty, target_key
from tests.qt_test_support import reap_widget

STEPS = int(os.environ.get("DANCEPLAYLIST_MONKEY_STEPS", "150"))
# A new walk every day, the same one all day: a run that fails on a seed
# fails again on the retry, and the next day's runs go somewhere new. The
# failure message names the seed to replay.
SEED = int(os.environ.get("DANCEPLAYLIST_MONKEY_SEED")
           or datetime.date.today().strftime("%Y%m%d"))
# The click-throughs close the dialogs and menus they did not script with a
# random pick too, and a scenario must not change from one day to the next.
OPERATOR_SEED = 20261011
TRACE = bool(os.environ.get("DANCEPLAYLIST_MONKEY_TRACE"))

# Clicks a dialog gets before the monkey closes it. Each is a step the main
# walk does not count (the step that opened the dialog waits in its exec()),
# and a click can open the next dialog, which gets as many again: few keep a
# walk's length and run time bounded, many reach the later tabs and the
# Apply/OK paths of the bigger dialogs.
CLICKS_PER_DIALOG = int(os.environ.get("DANCEPLAYLIST_MONKEY_DIALOG_CLICKS", "4"))

# What gets typed into a text field: the empty string, a real word, umlauts,
# an emoji, quoting, a number, and something far too long.
TEXTS = ("", "Tango", "Ägäis Öl ß", "🎵 Samba", "it's \"quoted\"", "-1",
          "x" * 300)

# Standard dance, BPM — enough for every generator to find a round.
DANCES = (("LW", 29), ("TG", 31), ("WW", 58), ("SF", 28), ("QS", 50),
           ("SB", 50), ("CC", 30), ("RB", 24), ("PD", 60), ("JV", 42))

MP3_FRAME = b"\xff\xfb\x90\x64" + b"\x00" * 413   # 128 kbit/s, 44.1 kHz, silent


def _silent_mp3(path: Path, seconds: int) -> None:
    """A real, parseable, silent MP3 — so playback goes through the real
    player without making a sound on the machine running the suite."""
    path.write_bytes(MP3_FRAME * (seconds * 44100 // 1152))


def _keep_title(box, title: str):
    """QMessageBox.setWindowTitle for the tests: on a Mac Qt's own drops the
    title, and the scripted answers know a box by it."""
    QWidget.setWindowTitle(box, title)


def _titled_init(original):
    """QMessageBox.__init__ that keeps a title given to it, as _keep_title."""
    def init(self, *args, **kw):
        original(self, *args, **kw)
        if len(args) > 1 and isinstance(args[1], str):   # (icon, title, text, …)
            QWidget.setWindowTitle(self, args[1])
    return init


def _output_dir_modules():
    """Every module holding its own copy of planner.config.OUTPUT_DIR."""
    import gui.window.main_export
    import gui.window.main_import
    import gui.window.main_print
    import planner.playlist.m3u
    return [planner.playlist.m3u, gui.window.main_export, gui.window.main_import, gui.window.main_print]


def settle(ms: int) -> None:
    """QTest.qWait, minus a hang: a qWait that is waiting when the player
    reaches EndOfMedia never returns (Qt 6.11, ffmpeg backend, Windows: its
    processEvents(WaitForMoreEvents) never wakes again). Ctrl+-> clamped to
    the duration does exactly that. A QEventLoop rides it out, as the app's
    own loop does."""
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def needs_audio_device(test):
    """Skips a test that needs the music's clock to run when the machine has no
    sound output: Qt then plays into nothing ("No audio device detected"), as on
    the Ubuntu CI runner. Asked when the test runs, once a QApplication exists."""
    @functools.wraps(test)
    def run(self, *args, **kwargs):
        from PySide6.QtMultimedia import QMediaDevices
        if QMediaDevices.defaultAudioOutput().isNull():
            self.skipTest("no audio output device on this machine")
        return test(self, *args, **kwargs)
    return run


def printable(text: str) -> str:
    """Widget text for the report. Labels are full of emoji and the console
    the suite reports to is cp1252."""
    return str(text).encode("ascii", "backslashreplace").decode("ascii")


def describe(w) -> str:
    text = ""
    for getter in ("text", "windowTitle", "accessibleName", "toolTip"):
        fn = getattr(w, getter, None)
        if callable(fn):
            try:
                text = fn()
            except TypeError:
                continue
            if text:
                break
    name = w.objectName() if hasattr(w, "objectName") else ""
    return printable(f"{type(w).__name__}"
                  f"{'#' + name if name else ''} '{str(text)[:40]}'")


class Monkey:
    """Picks and works random controls; answers and closes the dialogs those
    open. Every choice comes from one seeded generator."""

    def __init__(self, seed: int, roots, dialog_clicks: int = CLICKS_PER_DIALOG):
        self.rng = random.Random(seed)
        self.roots = roots          # callable → the windows the monkey may touch
        self.dialog_clicks = dialog_clicks
        self.novelty = Novelty.from_env()   # the controls least worked go first
        self.log: deque[str] = deque(maxlen=25)
        self.step = 0
        self.timer = QTimer()
        self.timer.setInterval(15)
        self.timer.timeout.connect(self._tick)

    def note(self, what: str) -> None:
        line = f"[{self.step}] {what}"
        self.log.append(line)
        if TRACE:
            print(line, file=sys.stderr, flush=True)

    # ── the modal / popup watchdog ──────────────────────────────────────────
    # A modal dialog or a popup menu runs its own event loop, so the step that
    # opened it does not return until it is closed. This timer keeps firing
    # inside that loop. It never does the work itself — a click can open the
    # next dialog and block, and Qt does not re-fire a timer whose handler is
    # still running — it only schedules the work, one at a time per widget.

    def start(self):
        self.timer.start()

    def stop(self):
        self.timer.stop()

    def _tick(self):
        top = QApplication.activePopupWidget() or QApplication.activeModalWidget()
        if top is None or top.property("monkey_busy"):
            return
        top.setProperty("monkey_busy", True)
        QTimer.singleShot(0, lambda w=top: self._handle(w))

    def _handle(self, w):
        try:
            if not shiboken6.isValid(w) or not w.isVisible():
                return
            if isinstance(w, QMenu):
                self._pick_from_menu(w)
                return
            n = w.property("monkey_clicks") or 0
            w.setProperty("monkey_clicks", n + 1)
            # Never click around in a file dialog: its "Save" writes for real.
            if (n < self.dialog_clicks and not isinstance(w, QFileDialog)
                    and self.rng.random() < 0.8):
                self.act_on(self.rng_target([w]), inside=describe(w))
                return
            self.note(f"close {describe(w)}")
            if isinstance(w, QDialog):
                w.reject()
            else:
                w.close()
            if shiboken6.isValid(w) and w.isVisible() and n > self.dialog_clicks + 3:
                w.hide()        # refused to close: ends its exec() loop anyway
        finally:
            if shiboken6.isValid(w):
                w.setProperty("monkey_busy", False)

    def _pick_from_menu(self, menu: QMenu):
        acts = [a for a in menu.actions()
                if a.isEnabled() and a.isVisible() and not a.isSeparator()
                and a.menu() is None]
        if not acts or self.rng.random() < 0.15:
            self.note(f"dismiss menu {describe(menu)}")
            menu.close()
            return
        act = self.rng.choice(acts)
        self.note(f"menu item '{printable(act.text())}'")
        # Return on the active action, not act.trigger(): a menu shown with
        # exec() hands back the chosen action, and that is what the caller
        # checks.
        menu.setActiveAction(act)
        QTest.keyClick(menu, Qt.Key.Key_Return)

    # ── choosing ────────────────────────────────────────────────────────────

    def targets(self, roots):
        out = []
        drops = self._drop_targets()
        for root in roots:
            for w in [root, *root.findChildren(QWidget)]:
                if not (w.isVisible() and w.isEnabled()):
                    continue
                if isinstance(w, QAbstractButton):
                    out.append(("click", w))
                elif isinstance(w, QComboBox) and w.count() > 1:
                    out.append(("combo", w))
                elif isinstance(w, QTabBar) and w.count() > 1:
                    out.append(("tab", w))
                elif isinstance(w, QAbstractSlider) and not isinstance(w, QScrollBar):
                    out.append(("slide", w))
                elif isinstance(w, (QSpinBox, QDoubleSpinBox)):
                    out.append(("spin", w))
                elif (isinstance(w, QLineEdit) and not w.isReadOnly()
                      and not isinstance(w.parent(), (QComboBox, QAbstractSpinBox))):
                    out.append(("type", w))
                elif (isinstance(w, QAbstractItemView) and w.model() is not None
                      and w.model().rowCount() > 0):
                    out.append(("cell", w))
                    if w.dragEnabled() and drops:
                        out.append(("drag", w))
            for sc in root.findChildren(QShortcut):
                parent = sc.parent()
                if sc.isEnabled() and isinstance(parent, QWidget) and parent.isVisible():
                    out.append(("shortcut", sc))
        return out

    def _drop_targets(self):
        """The playlists a drag can land on, in every window: a title goes
        from the library or a dialog's list into a deck, and between decks."""
        from gui.table.table_dnd import TableDragDropMixin
        return [w for root in self.roots() for w in root.findChildren(TableDragDropMixin)
                if w.isVisible() and w.acceptDrops()]

    def rng_target(self, roots):
        """A random target, weighted to the ones this walk (and, with a visits
        file, the earlier walks) worked least — see tests/gui/monkey_novelty.py."""
        found = self.targets(roots)
        if not found:
            return None
        keys = [target_key(kind, w) for kind, w in found]
        i = self.rng.choices(range(len(found)), weights=self.novelty.weights(keys))[0]
        self.novelty.mark(keys[i])
        return found[i]

    # ── acting ──────────────────────────────────────────────────────────────

    def act_on(self, target, inside: str = "") -> None:
        if target is None:
            return
        kind, w = target
        where = f" in {inside}" if inside else ""
        rng = self.rng
        if kind == "click":
            if rng.random() < 0.08:
                self._context_menu(w, w.rect().center(), where)
                return
            self.note(f"click {describe(w)}{where}")
            QTest.mouseClick(w, Qt.MouseButton.LeftButton)
        elif kind == "combo":
            i = rng.randrange(w.count())
            self.note(f"combo {describe(w)} -> {i} '{printable(w.itemText(i))}'{where}")
            w.setCurrentIndex(i)
        elif kind == "tab":
            i = rng.randrange(w.count())
            self.note(f"tab {printable(w.tabText(i))!r}{where}")
            w.setCurrentIndex(i)
        elif kind == "slide":
            v = rng.randint(w.minimum(), w.maximum())
            self.note(f"slide {describe(w)} -> {v}{where}")
            w.setSliderDown(True)
            w.setValue(v)
            w.setSliderDown(False)
        elif kind == "spin":
            lo, hi = w.minimum(), w.maximum()
            v = rng.choice((lo, hi, rng.uniform(lo, hi)))
            v = int(v) if isinstance(w, QSpinBox) else v
            self.note(f"spin {describe(w)} -> {v}{where}")
            w.setValue(v)
        elif kind == "type":
            text = rng.choice(TEXTS)
            self.note(f"type {text[:20]!r} into {describe(w)}{where}")
            w.selectAll()
            QTest.keyClick(w, Qt.Key.Key_Delete)
            # Not QTest.keyClicks: it asserts (and aborts the process) on any
            # character outside ASCII. A key event carrying the text is also
            # how an umlaut arrives from a real keyboard.
            for ch in text:
                QApplication.sendEvent(w, QKeyEvent(
                    QEvent.Type.KeyPress, Qt.Key.Key_unknown,
                    Qt.KeyboardModifier.NoModifier, ch))
            QTest.keyClick(w, Qt.Key.Key_Return)
        elif kind == "cell":
            self._click_cell(w, where)
        elif kind == "drag":
            self._drag(w, where)
        elif kind == "shortcut":
            self.note(f"shortcut {printable(w.key().toString())}")
            w.activated.emit()

    def _click_cell(self, view, where):
        model = view.model()
        root = view.rootIndex()
        rows = model.rowCount(root)
        # A list model keeps columnCount private in PySide: one column.
        cols = (1 if isinstance(model, QAbstractListModel)
                else max(1, model.columnCount(root)))
        idx = model.index(self.rng.randrange(rows), self.rng.randrange(cols), root)
        rect = view.visualRect(idx)
        if not rect.isValid() or not view.viewport().rect().intersects(rect):
            view.scrollTo(idx, QAbstractItemView.ScrollHint.EnsureVisible)
            rect = view.visualRect(idx)
        pos = rect.center()
        roll = self.rng.random()
        if roll < 0.15:
            self._context_menu(view, pos, where, cell=(idx.row(), idx.column()))
        elif roll < 0.35:
            self.note(f"double-click {describe(view)} cell "
                      f"({idx.row()},{idx.column()}){where}")
            QTest.mouseDClick(view.viewport(), Qt.MouseButton.LeftButton,
                              Qt.KeyboardModifier.NoModifier, pos)
        else:
            self.note(f"click {describe(view)} cell "
                      f"({idx.row()},{idx.column()}){where}")
            QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                             Qt.KeyboardModifier.NoModifier, pos)

    def _drag(self, src, where):
        """Drag a random row onto a random playlist: onto one of its rows, or
        below the last, now and then with Ctrl held (a copy, not a move)."""
        rng = self.rng
        dst = rng.choice(self._drop_targets())
        row = rng.randrange(src.model().rowCount(src.rootIndex()))
        dst_row = (rng.randrange(dst.rowCount())
                   if dst.rowCount() and rng.random() < 0.8 else None)
        mods = rng.choice((Qt.KeyboardModifier.NoModifier,
                           Qt.KeyboardModifier.ControlModifier))
        ctrl = " with Ctrl" if mods != Qt.KeyboardModifier.NoModifier else ""
        self.note(f"drag row {row} of {describe(src)} onto row {dst_row} of "
                  f"{describe(dst)}{ctrl}{where}")
        src.setCurrentIndex(src.model().index(row, 0, src.rootIndex()))
        drag_rows(src, dst, dst_row, mods)

    def _context_menu(self, w, pos: QPoint, where, cell=None):
        """Right-click. QTest sends no QContextMenuEvent, and a scroll area
        only takes one on its viewport (Testing Practices: header menus)."""
        target = w.viewport() if isinstance(w, QAbstractScrollArea) else w
        at = f" cell {cell}" if cell else ""
        self.note(f"right-click {describe(w)}{at}{where}")
        ev = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, pos,
                               target.mapToGlobal(pos))
        QApplication.sendEvent(target, ev)


class ExceptionTrap:
    """Collects exceptions that escape into Qt's event loop — from slots,
    event handlers and worker threads — instead of letting them print and
    vanish."""

    def __init__(self, monkey: Monkey):
        self.monkey = monkey
        self.caught: list[str] = []

    def __enter__(self):
        self.hook, self.thook = sys.excepthook, threading.excepthook
        sys.excepthook = self._on_exc
        threading.excepthook = lambda a: self._on_exc(
            a.exc_type, a.exc_value, a.exc_traceback)
        return self

    def __exit__(self, *_exc):
        sys.excepthook, threading.excepthook = self.hook, self.thook

    def _on_exc(self, etype, value, tb):
        self.record(printable("".join(traceback.format_exception(etype, value, tb))))

    def critical(self, _parent, title, text, *_a, **_kw):
        """Stands in for QMessageBox.critical. A handler that catches its own
        exception shows it in a critical box: as much a failure as a
        traceback."""
        self.record(printable(f"critical box '{title}': {text}"))
        return QMessageBox.StandardButton.Ok

    def record(self, what: str):
        """A failure of the walk, with the actions that led up to it."""
        trail = "\n".join(self.monkey.log)
        self.caught.append(f"step {self.monkey.step}, last actions:\n{trail}\n{what}")
        if TRACE:
            print(self.caught[-1], file=sys.stderr, flush=True)


# Only ends a load that hangs: a start on the silent library takes a second or
# two, and about ten on a core shared with a busy process.
LOAD_GUARD_S = 120


class LoadedWindow(unittest.TestCase):
    """A real MainWindow on the silent library, inside the sandbox."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.tmp = Path(tempfile.mkdtemp(prefix="dp_monkey_files_"))
        music = cls.tmp / "music"
        for i, (dance, bpm) in enumerate(DANCES * 3):
            # The planner draws a style only from its own folder (STYLE_FOLDERS).
            folder = music / ("StandardCD" if dance in "LW TG WW SF QS" else "LateinCD")
            folder.mkdir(parents=True, exist_ok=True)
            # A length of its own: two silent files of one length are the same
            # audio, and an import keeps only the last copy (♊ duplicate titles).
            _silent_mp3(folder / f"Song {i:02d} ({dance} {bpm}).mp3", 20 + i)
        out = cls.tmp / "out"
        out.mkdir()
        cls.settings = {
            "library_dir": str(music), "global_dir": str(music),
            "save_dir": str(out), "playlist_dir": str(out),
            "import_dir": str(out), "open_dir": str(out),
            "language": "en", "mute_system_sounds": False,
        }
        cls._sandbox()

    @classmethod
    def _sandbox(cls):
        """Everything a click can reach outside this process, answered from
        here. Started once for the class, stopped after it."""
        import dancesport_gui
        import gui.dialogs
        import gui.window.main_global
        import gui.workers
        import planner.music.library
        import shared.error_reports
        import shared.remote.guest_server
        import shared.remote.remote_server
        from planner.generate import ai, llm_backend

        def refuse(*_a, **_kw):
            raise FileNotFoundError("monkey test: no child processes")

        def network_down(*_a, **_kw):
            raise urllib.error.URLError("monkey test: network is down")

        def no_sockets(_server):
            raise OSError("monkey test: no sockets")

        def this_machine(address) -> bool:
            if not isinstance(address, tuple):
                return True             # AF_UNIX: a path on this machine
            host = address[0]
            if host == "localhost":
                return True
            try:
                return ipaddress.ip_address(host).is_loopback
            except ValueError:
                return False            # a name the resolver would look up

        def loopback_only(real):
            """A socket call that refuses any address past this machine. It
            catches every client at once: urllib's own openers (the AI's),
            httpx (the model downloads), the tunnel's DNS probe. The address
            is the last argument of connect, connect_ex, bind and sendto."""
            def guarded(sock, *args):
                if not this_machine(args[-1]):
                    raise OSError(f"monkey test: no network ({args[-1][0]})")
                return real(sock, *args)
            return guarded

        def boxes(default):
            """A QMessageBox static: picks one of the buttons it offers."""
            def answer(*a, **kw):
                offered = kw.get("buttons", a[3] if len(a) > 3 else default)
                options = [b for b in QMessageBox.StandardButton
                           if b.value and (offered & b) == b]
                return cls.answers.choice(options or [default])
            return staticmethod(answer)

        sb = QMessageBox.StandardButton
        patches = [
            (dancesport_gui, "load_settings",
             staticmethod(lambda *_a, **_kw: dict(cls.settings))),
            (gui.window.main_global, "apply_taskbar_icon", lambda _win: None),
            (QMessageBox, "question", boxes(sb.Yes | sb.No)),
            (QMessageBox, "warning", boxes(sb.Ok)),
            (QMessageBox, "information", boxes(sb.Ok)),
            (QMessageBox, "critical", boxes(sb.Ok)),
            (QMessageBox, "about", staticmethod(lambda *_a, **_kw: None)),
            (QMessageBox, "__init__", _titled_init(QMessageBox.__init__)),
            (QMessageBox, "setWindowTitle", _keep_title),
            (QFileDialog, "getOpenFileName", staticmethod(lambda *_a, **_kw: ("", ""))),
            (QFileDialog, "getOpenFileNames", staticmethod(lambda *_a, **_kw: ([], ""))),
            (QFileDialog, "getSaveFileName", staticmethod(lambda *_a, **_kw: ("", ""))),
            (QFileDialog, "getExistingDirectory", staticmethod(lambda *_a, **_kw: "")),
            (QInputDialog, "getText", staticmethod(lambda *_a, **_kw: ("", False))),
            (QColorDialog, "getColor", staticmethod(lambda *_a, **_kw: QColor())),
            (QDesktopServices, "openUrl", staticmethod(lambda *_a, **_kw: False)),
            (QProcess, "startDetached", staticmethod(lambda *_a, **_kw: False)),
            (QApplication, "quit", staticmethod(lambda *_a, **_kw: None)),
            (subprocess, "Popen", refuse),
            (subprocess, "run", refuse),
            (urllib.request, "urlopen", network_down),
            (shared.remote.remote_server.RemoteServer, "start", no_sockets),
            # ⚙ Settings → 📨 Guest requests… binds on every interface.
            (shared.remote.guest_server.GuestServer, "start", no_sockets),
            *((socket.socket, name, loopback_only(getattr(socket.socket, name)))
              for name in ("connect", "connect_ex", "bind", "sendto")),
            # Ticking 🐞 Send error reports in ⚙ Settings must not start Sentry.
            (shared.error_reports, "available", lambda: False),
            # Thirty seconds into the walk this would load librosa, and the
            # seconds it takes come out of the steps timed for the music.
            (dancesport_gui.MainWindow, "_analyze_new_titles", lambda _self: None),
            # The scan runs below everything else in the app. At that priority
            # a full machine hardly lets it run, and every test here waits for it.
            (gui.workers, "lower_thread_priority", lambda: None),
            (planner.music.library, "lower_thread_priority", lambda: None),
            # A CLI and a key on every machine, so both AI backends get as far
            # as the refusals above (CI has neither; this machine has both).
            (llm_backend, "resolve_claude_bin", lambda: "claude"),
            (ai, "load_openrouter_config", lambda: {
                "api_key": "monkey", "model": ai.FREE_MODELS_FALLBACK[0],
                "base_url": ai.DEFAULT_API_BASE}),
        ]
        if hasattr(os, "startfile"):
            patches.append((os, "startfile", refuse))
        # 💾 Save all, 🖨 Print and the wishlist export write into the output
        # folder without a dialog — the repo's playlists/ unless redirected.
        patches += [(module, "OUTPUT_DIR", cls.tmp / "out")
                    for module in _output_dir_modules()]
        cls.answers = random.Random(SEED)
        for owner, name, value in patches:
            p = mock.patch.object(owner, name, value)
            p.start()
            cls.addClassCleanup(p.stop)
        cls.gui = dancesport_gui

    def setUp(self):
        # Its own state dir (autosave, deck modes): a window restores the list
        # the last one left, so a walk would start on another walk's desk.
        state = tempfile.mkdtemp(prefix="dp_monkey_state_")
        p = mock.patch.dict(os.environ, {"DANCEPLAYLIST_STATE_DIR": state})
        p.start()
        self.addCleanup(p.stop)
        self.before = set(QApplication.topLevelWidgets())
        self.win = self.gui.MainWindow()
        self.addCleanup(self._reap_all)
        self._wait_until_loaded()
        self.win.resize(1500, 900)

    def _wait_until_loaded(self):
        """The real LibraryLoader scans the silent library in its thread; the
        window shows once it has, and enables Generate a few deferred steps
        later."""
        deadline = time.monotonic() + LOAD_GUARD_S
        while time.monotonic() < deadline:
            QTest.qWait(10)
            if (self.win.isVisible() and not self.win.loading_dlg.isVisible()
                    and self.win.cfg.generate_btn.isEnabled()):
                return
        self.fail(f"the window did not finish loading the test library in {LOAD_GUARD_S} s: "
                  f"scan running {self.win.library.loader.isRunning()}, "
                  f"splash up {self.win.loading_dlg.isVisible()}, "
                  f"Generate on {self.win.cfg.generate_btn.isEnabled()}")

    @contextmanager
    def walking(self, monkey: Monkey, unit: str = "steps"):
        """A random walk: the watchdog runs, and an exception that escapes or
        a critical box that opens fails the test with the seed and the
        actions that led up to it. Not a box that reports what the sandbox
        refused (no claude -p, no network): the app saying so is right."""
        with ExceptionTrap(monkey) as trap:
            def critical(parent, title, text, *a, **kw):
                if "monkey test:" in str(text):
                    monkey.note(printable(f"critical box '{title}' on a sandbox refusal"))
                    return QMessageBox.StandardButton.Ok
                return trap.critical(parent, title, text, *a, **kw)
            monkey.start()
            try:
                with mock.patch.object(QMessageBox, "critical", critical):
                    yield trap
                    if not trap.caught:
                        self._check_end(trap)
            finally:
                monkey.stop()
        if trap.caught:
            # A red walk saves no counts. The nightly keeps the file as the run
            # found it (it saves only when every walk passed), so the seed and
            # that file replay the run.
            visits = os.environ.get(VISITS_ENV)
            replay = f" and {VISITS_ENV}={visits}" if visits else ""
            self.fail(f"seed {SEED}: the walk failed after {monkey.step + 1} "
                      f"{unit} (replay with DANCEPLAYLIST_MONKEY_SEED={SEED}{replay})\n\n"
                      + "\n\n".join(trap.caught))
        monkey.novelty.save()

    def check_step(self, trap: ExceptionTrap):
        """What must hold after every step: each list keeps one row record for
        every row it shows. The edit paths walk the shorter of the two
        (table_actions.py), so a desync does not raise; it drops rows."""
        from gui.table.playlist_table import PlaylistTable
        for table in self.win.findChildren(PlaylistTable):
            rows, records = table.rowCount(), len(table.row_meta)
            if rows != records:
                trap.record(f"{describe(table)} shows {rows} rows but holds "
                            f"{records} row records")

    def _check_end(self, trap: ExceptionTrap):
        """What must hold once the walk is over: every dialog and menu it
        opened could be closed (the watchdog is still at it), and the state
        files the app wrote still read."""
        def on_top():
            return QApplication.activeModalWidget() or QApplication.activePopupWidget()
        for _ in range(500):
            if on_top() is None:
                break
            settle(10)
        else:
            trap.record(f"{describe(on_top())} would not close")
        from planner.store import state_dir
        from player.audio.on_air_note import NOTE
        from player.window.main_resume import EVENING
        # The 🆘 crash notes go to disk on a thread of their own: a remove
        # still under way deleted on_air.json between the listing and the
        # read below, which said "no longer reads" of a file that was gone.
        for writer in (NOTE, EVENING):
            writer.flush(10.0)
        for path in sorted(state_dir().glob("*.json")):
            try:
                json.loads(path.read_bytes())
            except (OSError, ValueError) as exc:
                trap.record(printable(f"{path.name} no longer reads: {exc}"))

    def _reap_all(self):
        """The window first, then whatever the walk left open on screen. Not
        the hidden parentless widgets: the window keeps those (and uses them
        in its closeEvent), and some are module-level singletons later tests
        still need."""
        left_open = [w for w in self._roots() if w is not self.win]
        # A ▶ leaves a 2 s playback watchdog behind (a bare singleShot that
        # outlives the window). A new token makes it no-op, as it does when the
        # operator moves on; else it fires in the next test on a dead player.
        self.win.desks[0]._playback.token += 1
        reap_widget(self.win)
        for w in left_open:
            reap_widget(w)
        # A walk on the tapped route started its audio thread, which only the
        # app's aboutToQuit stops; left running, the interpreter destroys it at
        # exit (0xC0000409 after "OK"). Last, so no closing window restarts it.
        pair_route.stop_audio_thread()

    def _roots(self):
        """The main window and every window it opened. Not windows other
        test modules left behind in this process."""
        return [w for w in QApplication.topLevelWidgets()
                if w.isVisible() and w not in self.before
                and not isinstance(w, QMenu)
                and w.windowType() != Qt.WindowType.ToolTip]


class DropFrom(QDropEvent):
    """The drop of a drag that started in `source`. A real QDrag delivers it
    from inside its own loop, which QTest cannot drive."""

    def __init__(self, pos: QPointF, mime, source,
                 mods=Qt.KeyboardModifier.NoModifier):
        super().__init__(pos, Qt.DropAction.CopyAction, mime,
                         Qt.MouseButton.LeftButton, mods)
        self._source = source

    def source(self):
        return self._source


def drag_rows(src, dst, dst_row: int | None, mods=Qt.KeyboardModifier.NoModifier):
    """Drag the selected rows of `src` onto `dst_row` of `dst` (below its last
    row when None), `mods` held at the drop. The view's own startDrag builds
    the drag; only the drop is handed over, at the spot a real QDrag would
    release it."""
    if dst_row is not None:
        dst.scrollTo(dst.model().index(dst_row, COL_TITLE))

    def release(drag, *_a, **_kw):
        y = (dst.rowViewportPosition(dst_row) + dst.rowHeight(dst_row) // 2
             if dst_row is not None else dst.viewport().height() - 2)
        dst.dropEvent(DropFrom(QPointF(20, y), drag.mimeData(), drag.source(), mods))
        return Qt.DropAction.CopyAction
    with mock.patch.object(QDrag, "exec", release):
        src.startDrag(Qt.DropAction.CopyAction)


class _FirstOffered:
    """Answers every message box with the first button it offers: Yes
    before No, so a confirm goes through."""

    def choice(self, options):
        return options[0]


def _action(menu: QMenu, prefix: str):
    return next((a for a in menu.actions()
                 if a.isEnabled() and a.text().startswith(prefix)), None)


class Operator(Monkey):
    """Works the dialogs and menus a scenario scripted, and closes every other
    one the moment it opens (a monkey with no clicks to spare).

    `pick(prefix)` chooses the item of the next popup menu that offers it;
    `answer(match, act)` hands the next modal window `match` accepts to `act`.
    Each script line answers one window, in any order."""

    def __init__(self, roots):
        super().__init__(OPERATOR_SEED, roots, dialog_clicks=0)
        self.script: list = []
        self.opened: list[str] = []

    def answer(self, match, act):
        self.script.append((match, act))

    def pick(self, prefix: str):
        def act(menu):
            self.note(f"menu item '{printable(prefix)}'")
            menu.setActiveAction(_action(menu, prefix))
            QTest.keyClick(menu, Qt.Key.Key_Return)
        self.answer(lambda w: isinstance(w, QMenu) and _action(w, prefix) is not None,
                    act)

    def _handle(self, w):
        if not (shiboken6.isValid(w) and w.isVisible()):
            return super()._handle(w)
        if not w.property("operator_seen"):
            w.setProperty("operator_seen", True)
            self.opened.append(describe(w))
        for i, (match, act) in enumerate(self.script):
            if match(w):
                del self.script[i]
                try:
                    act(w)
                finally:
                    if shiboken6.isValid(w):
                        w.setProperty("monkey_busy", False)
                return
        from gui.common import BusyDialog
        if isinstance(w, BusyDialog):
            # A progress window asks nothing: the operator waits for it. Its
            # reject() is Cancel — closing it aborted a check that only ran
            # past the 250 ms show delay on a loaded machine.
            return
        super()._handle(w)


class ClickThrough(LoadedWindow):
    """The operator's paths through the manual (docs/manual-planner), clicked
    in order: what the random walk only hits by luck. Each one checks what the
    manual promises, not only that nothing raised. The scenarios live one
    chapter to a module, tests/gui/test_click_<chapter>_*.py."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.answers = _FirstOffered()

    def setUp(self):
        # A scenario starts from a clean desk: besides the state dir of every
        # window here, its own output folder. A playlist an earlier scenario
        # saved there counts towards popularity and steers the next draw.
        self.out = Path(tempfile.mkdtemp(prefix="dp_click_out_"))
        dirs = {k: str(self.out) for k in
                ("save_dir", "playlist_dir", "import_dir", "open_dir")}
        for p in (mock.patch.dict(self.settings, dirs),
                  *(mock.patch.object(m, "OUTPUT_DIR", self.out)
                    for m in _output_dir_modules())):
            p.start()
            self.addCleanup(p.stop)
        super().setUp()

    # ── driving ─────────────────────────────────────────────────────────────

    @contextmanager
    def clicking(self):
        op = Operator(self._roots)
        outer, self.operator = getattr(self, "operator", None), op
        with ExceptionTrap(op) as trap:
            op.start()
            try:
                with mock.patch.object(QMessageBox, "critical", trap.critical):
                    yield op
            finally:
                op.stop()
                self.operator = outer
        if trap.caught:
            self.fail("an exception escaped:\n\n" + "\n\n".join(trap.caught))
        self.assertEqual(op.script, [], "a scripted dialog or menu never opened")

    def click(self, button):
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        QTest.qWait(5)

    def tick(self, box: QCheckBox | QRadioButton):
        """On the box itself: a check box or radio button stretched across its
        row takes no click in the empty space right of its label, and where
        that space starts depends on the system's font."""
        opt = QStyleOptionButton()
        box.initStyleOption(opt)
        indicator = (QStyle.SubElement.SE_RadioButtonIndicator
                     if isinstance(box, QRadioButton)
                     else QStyle.SubElement.SE_CheckBoxIndicator)
        rect = box.style().subElementRect(indicator, opt, box)
        QTest.mouseClick(box, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, rect.center())
        QTest.qWait(5)

    def key(self, key, mods=Qt.KeyboardModifier.NoModifier, widget=None):
        QTest.keyClick(widget or self.win._deckset.table, key, mods)
        QTest.qWait(5)

    def type_into(self, edit: QLineEdit, text: str):
        edit.setFocus()
        edit.selectAll()
        QTest.keyClicks(edit, text)      # ASCII only, see Monkey.act_on
        QTest.keyClick(edit, Qt.Key.Key_Return)
        QTest.qWait(5)

    def at_the_keyboard(self):
        """The main window in front, so that its lists take the focus and its
        shortcuts hear a key: closing a dialog gives the focus back on a real
        screen, not on this one."""
        self.win.activateWindow()
        self.assertTrue(self.wait_until(self.win.isActiveWindow),
                        "the main window does not come to the front")

    def wait_until(self, cond, ms: int = 3000) -> bool:
        for _ in range(ms // 10):
            if cond():
                return True
            QTest.qWait(10)
        return cond()

    def cell_pos(self, table, row: int, col: int) -> QPoint:
        idx = table.model().index(row, col)
        table.scrollTo(idx)
        return table.visualRect(idx).center()

    def click_cell(self, table, row: int, col: int, double=False):
        click = QTest.mouseDClick if double else QTest.mouseClick
        click(table.viewport(), Qt.MouseButton.LeftButton,
              Qt.KeyboardModifier.NoModifier, self.cell_pos(table, row, col))
        QTest.qWait(5)

    def drag(self, src, row: int, dst, dst_row: int | None = None,
             mods=Qt.KeyboardModifier.NoModifier):
        """Drag `row` of `src` onto `dst_row` of `dst` (see drag_rows)."""
        src.selectRow(row)
        drag_rows(src, dst, dst_row, mods)
        QTest.qWait(5)

    def restart(self, at_start=None):
        """Quit and start again: the window closes as the operator closes
        it, and a new one restores the session it left behind. `at_start`
        runs in between, where main() does its work before the first window
        (it puts a staged venue pack in place there)."""
        old = self.win
        for desk in old.desks:
            desk._playback.token += 1
        old.close()
        reap_widget(old)
        if at_start is not None:
            at_start()
        self.win = self.gui.MainWindow()
        self._wait_until_loaded()
        self.win.resize(1500, 900)

    def right_click(self, op: Operator, table, row: int, col: int = COL_TITLE):
        op._context_menu(table, self.cell_pos(table, row, col), "")
        QTest.qWait(5)

    def button(self, tooltip_start: str, root=None):
        found = [b for b in (root or self.win).findChildren(QAbstractButton)
                 if b.isVisible() and b.toolTip().startswith(tooltip_start)]
        self.assertTrue(found, f"no visible button '{printable(tooltip_start)}'")
        return found[0]

    toolbar_button = button

    # ── reading the deck ────────────────────────────────────────────────────

    def song_rows(self, table=None) -> list[int]:
        table = table or self.win._deckset.table
        return [r for r, m in enumerate(table.row_meta) if m and m.entry]

    def entry_at(self, row: int, table=None):
        return (table or self.win._deckset.table).row_meta[row].entry

    def titles(self, table=None) -> list[str]:
        table = table or self.win._deckset.table
        return [m.entry.title for m in table.row_meta if m and m.entry]

    def generate(self, rounds: str | None = None):
        if rounds is not None:
            self.type_into(self.win.cfg.rounds_edit, rounds)
        self.click(self.win.cfg.generate_btn)
        self.assertGreater(self.win._deckset.table.rowCount(), 0, "Generate filled no deck")

    def analysed(self):
        """Every title gets the same audio features: the silent library cannot
        be analysed here (no child processes), and Find similar and the
        replacement picker list only analysed titles."""
        feats = AudioFeatures(bpm=120.0, mfcc=np.zeros(84, dtype=np.float32),
                              centroid=1500.0, rms=0.1)
        for e in self.win.library.lib.entries:
            e.features = feats

    def play_row(self, row: int, table=None):
        table = table or self.win._deckset.table
        self.click_cell(table, row, COL_PLAY)
        self.assertTrue(self.wait_until(lambda: table.current_play_row == row),
                        f"row {row} did not start")

    # ── used by several chapters ────────────────────────────────────────────

    def saved_files(self, pattern="*.m3u*"):
        return sorted(self.out.rglob(pattern), key=lambda p: p.stat().st_mtime)

    def titled(self, start: str):
        """Matches the window whose title starts with `start`."""
        return lambda w: (isinstance(w, QWidget) and not isinstance(w, QMenu)
                          and w.windowTitle().startswith(start))

    def edit_settings(self, op, edit, ok=True):
        """⚙ on the Plan panel, `edit(dlg)`, then OK (unless `ok` is off:
        the edit closed the dialog itself)."""
        def act(dlg):
            edit(dlg)
            if ok:
                self.click(dlg.findChild(QDialogButtonBox).button(
                    QDialogButtonBox.StandardButton.Ok))
        op.answer(self.titled("⚙  Settings"), act)
        self.click(self.win.cfg.settings_btn)
        self.assertTrue(self.wait_until(lambda: not op.script), op.script)

    def clear_all(self):
        """🧹 Clear with its default ticks (every list with titles), confirmed."""
        op = getattr(self, "operator", None)
        if op is None:
            with self.clicking() as op:
                return self.clear_all()
        op.answer(self.titled("Clear"), lambda dlg: self.click(
            dlg.box.button(QDialogButtonBox.StandardButton.Ok)))
        self.click(self.button("Ask which lists to empty"))
        self.assertTrue(self.wait_until(lambda: not op.script), op.script)

    def give_transcript(self, path) -> None:
        """📝 Show lyrics opens only on a transcript, so `path` gets a clean
        one: by the analysis it is fine for kids. Gone again after the test."""
        from planner.lyrics import store
        cache = self.win.library.cache
        assert cache is not None
        fp = cache.fingerprint(Path(path))
        assert fp is not None, "the title has no fingerprint"
        if store.get(fp) is None:
            store.put(fp, store.Lyrics(text="la la la", derived={"lang": "en"}))
            self.addCleanup(self.forget_transcript, fp)

    def forget_transcript(self, fp: str):
        """The window is shared by the class: the next test finds the title
        unanalysed and unflagged again, its Kids cell too."""
        from planner.lyrics import store
        conn = store.db()
        conn.execute("DELETE FROM lyrics_override WHERE fp = ?", (fp,))
        conn.execute("DELETE FROM lyrics_fts WHERE rowid IN "
                     "(SELECT id FROM lyrics WHERE fp = ?)", (fp,))
        conn.execute("DELETE FROM lyrics WHERE fp = ?", (fp,))
        self.win._kid_verdicts_changed()

    def import_list(self, path: Path):
        with mock.patch.object(QFileDialog, "getOpenFileNames",
                               lambda *_a, **_kw: ([str(path)], "")):
            self.click(self.win.cfg.import_btn)
