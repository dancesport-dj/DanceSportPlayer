"""📝 Notepad wiring: the dock, its status-bar toggle, Ctrl+Shift+N and notepad.json.

The sheet itself (keys, bold/italic) is gui.notepad. Here: where it sits, how
it is shown and hidden, and how what is typed reaches the disk: a moment after
the typing stops (DEBOUNCE_MS), at the latest MAX_WAIT_SECS after the first
unsaved letter, off the GUI thread, and whatever still waits at the quit.
"""
import logging
import time
from typing import TYPE_CHECKING, cast

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QDockWidget, QHBoxLayout, QPushButton, QWidget

from gui.notepad import NotepadPane
from planner.settings_defaults import setting
from shared.stores import NOTEPAD, NOTEPAD_WRITER, save_settings
from shared.widgets import name_by_tip

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.notepad")

NOTEPAD_DOCK = "notepad_dock"  # objectName — QMainWindow.restoreState needs one
# notepad.json's layout: {"version", "sheet"}. 2: the sheet is Markdown. The
# first build's Qt rich text (1) is not converted (Marcel, 2026-12-04).
SHEET_VERSION = 2
DEBOUNCE_MS = 1500              # quiet after the last key before a write
MAX_WAIT_SECS = 10.0            # non-stop typing is written at least this often


def stored_sheet(doc) -> str:
    """The sheet in a notepad.json document; empty for anything unreadable."""
    if isinstance(doc, dict) and isinstance(doc.get("sheet"), str):
        return doc["sheet"]
    return ""


class NotepadDock(QDockWidget):
    """The dock with the sheet, its 📝 status-bar toggle and the write to
    notepad.json. One object, so the main window holds one name for all of it
    (tests/app/test_mainwindow_budget.py)."""

    def __init__(self, parent: QWidget):
        super().__init__("📝  Notes", parent)
        self.setObjectName(NOTEPAD_DOCK)
        self.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        self.pane = NotepadPane()
        self.pane.set_sheet(stored_sheet(NOTEPAD.read()))
        self.pane.changed.connect(self._on_typed)
        self.setWidget(self.pane)
        # Dragged out or put back, by the title bar or by 📌: both arrive here.
        self.topLevelChanged.connect(self.pane.set_floating)
        self.pane.dockRequested.connect(self._dock_back)
        self.first_unsaved = None   # time.monotonic() of the oldest unsaved key
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.save)

        # In the toolbar, left of ❔ and shaped like it (Marcel, 2026-12-04).
        self.button = QPushButton("📝")
        self.button.setFixedSize(24, 24)
        self.button.setToolTip("Show / hide your notes (Ctrl+Shift+N)")
        name_by_tip(self.button)
        self.button.setCheckable(True)
        self.button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def _dock_back(self):
        """📌: the floating sheet back into the main window, at the edge it last
        sat at. The window is raised with it: the sheet may have floated on a
        second screen, with the main window behind everything else there."""
        if not self.isFloating():
            return
        self.setFloating(False)
        self.window().raise_()       # docked again, its window is the main window
        log.info("📌 Notes snapped back")

    def _on_typed(self):
        now = time.monotonic()
        if self.first_unsaved is None:
            self.first_unsaved = now
        left_ms = (MAX_WAIT_SECS - (now - self.first_unsaved)) * 1000
        self.timer.start(max(0, min(DEBOUNCE_MS, int(left_ms))))

    def save(self):
        self.timer.stop()
        self.first_unsaved = None
        # No settings-save box: that one names gui_settings.json.
        NOTEPAD_WRITER.post({"version": SHEET_VERSION, "sheet": self.pane.sheet()},
                            report=False)

    def shutdown(self):
        """At the quit: write what is still waiting and wait for the disk."""
        if self.first_unsaved is not None:
            self.save()
        NOTEPAD_WRITER.flush()


class NotepadMixin(MainWindowHost):
    """The 📝 notepad: one sheet of the operator's own notes beside the decks."""

    def _build_notepad(self):
        """Create the dock under the cartwall and its toggle; the dock loads the sheet."""
        dock = self.notepad_dock = NotepadDock(self)
        dock.pane.leaveRequested.connect(self._leave_notepad)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        self.splitDockWidget(self.cart_dock, dock, Qt.Orientation.Vertical)

        dock.button.setChecked(self.notepad_shown())
        dock.button.toggled.connect(self._on_notepad_toggled)
        row = cast(QHBoxLayout, self.toolbar_widget.layout())
        row.insertWidget(row.indexOf(self.help_btn), dock.button)
        dock.visibilityChanged.connect(self._on_notepad_dock_visibility)
        dock.setVisible(self.notepad_shown())

        QShortcut(QKeySequence("Ctrl+Shift+N"), self).activated.connect(
            self._on_notepad_key)

    def notepad_shown(self) -> bool:
        return bool(setting(self._settings, "notepad_pane"))

    # ── showing and hiding ────────────────────────────────────────────────────
    def _on_notepad_key(self):
        """Ctrl+Shift+N: open the sheet with the keyboard in it; from inside the
        sheet, close it; from elsewhere with the sheet open, go into it."""
        dock = self.notepad_dock
        if not dock.isVisible():
            dock.button.setChecked(True)
        elif QApplication.focusWidget() is dock.pane.edit:
            dock.button.setChecked(False)
        else:
            self._enter_notepad()

    def _on_notepad_toggled(self, on: bool):
        self._settings["notepad_pane"] = bool(on)
        save_settings(self._settings)
        had_keyboard = self.notepad_dock.pane.edit.hasFocus()
        self.notepad_dock.setVisible(on)
        if on:
            self._enter_notepad()
        elif had_keyboard:
            self._leave_notepad()
        self.statusBar().showMessage("📝 Notes shown" if on else "📝 Notes hidden")

    def _on_notepad_dock_visibility(self, visible: bool):
        """The dock's own ✕ leaves the 📝 telling the truth. Ignored while the
        window is not up yet or is minimised: Qt calls every dock invisible then."""
        button = self.notepad_dock.button
        if (not self.isVisible() or self.isMinimized()
                or visible == button.isChecked()):
            return
        button.setChecked(visible)    # runs _on_notepad_toggled

    def _enter_notepad(self):
        self.notepad_dock.raise_()      # in front, should it share a tab with another dock
        self.notepad_dock.pane.edit.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _leave_notepad(self):
        """Esc in the sheet: the keyboard back to the list, the sheet stays open."""
        self.focused_table.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _notepad_shutdown(self):
        self.notepad_dock.shutdown()
