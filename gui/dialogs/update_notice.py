"""🔔 The notice a newer release gets, once — see shared/update_check.py.

The check runs on a plain thread; the find crosses to the GUI thread by the
signal here, and waits until the main window is on screen (the library may
still be loading) so the notice is not the first thing a start shows.
"""
import logging

from PySide6.QtCore import QObject, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox

from gui.dialogs import load_settings, update_download
from planner import i18n
from planner.version import app_version
from shared import update_check, update_install
from shared.stores import save_settings

log = logging.getLogger("dancesport.update")

WAIT_FOR_WINDOW_MS = 1000


class UpdateNotice(QObject):
    found = Signal(str, str)     # version, release page

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.found.connect(self._show_notice)

    def start(self, settings: dict) -> None:
        update_check.check_in_background(settings, self.found.emit)

    def _show_notice(self, version: str, url: str) -> None:
        if not self.window.isVisible():
            # self as the context object: the retry dies with the window.
            QTimer.singleShot(WAIT_FOR_WINDOW_MS, self,
                              lambda: self._show_notice(version, url))
            return
        mark_seen(self.window, version)
        log.info("🔔 New version announced\n"
                 "version: %s", version)
        show_new_version(self.window, version, url)


def show_new_version(parent, version: str, url: str) -> None:
    """The notice itself: which version is out, and the way to its page."""
    box = QMessageBox(parent)
    box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    box.setWindowTitle("New version")
    box.setIcon(QMessageBox.Icon.Information)
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(i18n.t("Version %s is out.") % version)
    box.setInformativeText(
        i18n.t("You are running %s. The download page lists what "
               "changed.") % app_version())
    install_btn = None
    if update_install.can_install():
        install_btn = box.addButton("Download and install",
                                    QMessageBox.ButtonRole.AcceptRole)
    open_btn = box.addButton("Open download page",
                             QMessageBox.ButtonRole.ActionRole
                             if install_btn else QMessageBox.ButtonRole.AcceptRole)
    box.addButton("Later", QMessageBox.ButtonRole.RejectRole)

    def clicked(btn):
        if btn is open_btn:
            QDesktopServices.openUrl(QUrl(url))
        elif btn is install_btn:
            update_download.download_and_install(parent, version, url)
    box.buttonClicked.connect(clicked)
    box.open()      # not exec(): the desk keeps running behind it


def mark_seen(window, version: str) -> None:
    """Announced once: kept in the window's own settings too, which it
    saves whole and would otherwise write back without it."""
    settings = getattr(window, "_settings", None)
    if settings is None:
        settings = load_settings()
    settings[update_check.SEEN_SETTING] = version
    save_settings(settings)
