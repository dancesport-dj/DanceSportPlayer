"""⛶ Fullscreen (F11) for the planner and the player, with a clock.

On the dance floor the desk is often the only screen in sight, so while the
window fills it the status bar shows the date and time at its right end —
or only the time, or nothing, as ⚙ Settings → 🎨 Look says.
A MainWindow mixin.
"""
from typing import TYPE_CHECKING

from PySide6.QtCore import QDateTime, QLocale, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QLabel

from planner import i18n
from planner.settings_defaults import clock_mode

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


def clock_text(when: QDateTime, time_only: bool = False) -> str:
    """"Sat, 10.10.2026 20:45:12" — the short weekday in the desk's language —
    or just "20:45:12"."""
    if time_only:
        return when.time().toString("HH:mm:ss")
    loc = QLocale(i18n.active_language())
    day = loc.dayName(when.date().dayOfWeek(), QLocale.FormatType.ShortFormat)
    day = day.rstrip(".")
    return (f"{day[:1].upper()}{day[1:]}, {when.date().toString('dd.MM.yyyy')} "
            f"{when.time().toString('HH:mm:ss')}")


class FullscreenMixin(MainWindowHost):

    def _setup_fullscreen(self):
        self.fullscreen_sc = QShortcut(QKeySequence("F11"), self)
        self.fullscreen_sc.setAutoRepeat(False)
        self.fullscreen_sc.activated.connect(
            lambda: self.set_fullscreen(not self.isFullScreen()))
        # Always the last permanent widget, so it is the rightmost one.
        self.clock = QLabel()
        self.clock.setStyleSheet("padding:0 8px;")
        self.clock.hide()
        self.statusBar().addPermanentWidget(self.clock)
        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(1000)
        self.clock_timer.timeout.connect(self._tick_clock)

    def set_fullscreen(self, on: bool):
        # Toggling only the fullscreen bit brings a maximized window back
        # maximized, not shrunk to its normal size.
        state = self.windowState() & ~Qt.WindowState.WindowFullScreen
        if on:
            state |= Qt.WindowState.WindowFullScreen
        self.setWindowState(state)
        if on:
            self._tick_clock()
            self.clock_timer.start()
        else:
            self.clock.hide()
            self.clock_timer.stop()

    def _tick_clock(self):
        # Read every tick: a change in ⚙ Settings shows within a second.
        mode = clock_mode(self._settings)
        self.clock.setVisible(mode != "off")
        if mode != "off":
            self.clock.setText(clock_text(QDateTime.currentDateTime(),
                                          time_only=mode == "time"))
