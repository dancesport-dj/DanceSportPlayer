"""The restart a startup-only setting or an update needs: offer it, close, start again.

Split off gui/window/main_global.py as a MainWindow mixin.
"""
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QApplication

from gui.dialogs import restart_app, start_detached
from shared import ask

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


class RestartMixin(MainWindowHost):
    """Close the window and start the app again, or a downloaded setup."""

    def _offer_settings_restart(self, backend_changed, look_changed, hidden_changed=False):
        """🔊/🎨/🙈 Offer the restart a startup-only setting needs, last of all."""
        if backend_changed:
            # Last, so everything else is applied and saved before the app may
            # go down: the backend is picked at startup and nowhere else.
            self._offer_restart(
                "🔊 Audio backend",
                "The audio backend is chosen when the app starts, so the new "
                "one takes over after a restart.\n\n"
                "Restart now?")
        elif look_changed:
            # Same reason: the stylesheet hook and the shared row colours are
            # put in place before the first widget is built, so the windows
            # already standing keep the look they were made with.
            self._offer_restart(
                "🎨 Look",
                "The theme, the accent colour and the language are applied "
                "while the app starts, so they take over after a restart.\n\n"
                "Restart now?")
        elif hidden_changed:
            # The favorites are scanned once, at startup: the next load is
            # what leaves the excluded folders out (or brings them back).
            self._offer_restart(
                "🙈 Excluded folders",
                "The library is loaded when the app starts, so the excluded "
                "folders change with the next start.\n\n"
                "Restart now?")

    def _offer_restart(self, title: str, question: str):
        """Ask whether to restart for a setting that only takes effect at
        startup, and do it. The window is closed FIRST — if the operator backs
        out of that (an unsaved playlist, say), nothing is restarted and they
        keep the app they were in."""
        ans = ask.confirm(self, title, question)
        if not ans:
            self.statusBar().showMessage(
                "Saved — it takes effect the next time you start the app.")
            return
        self._close_to_restart(title)

    def install_update(self, command: tuple) -> None:
        """🔔 Close the app, then start the downloaded setup: (program,
        arguments) from shared.update_install. The setup starts the new
        version itself once it is in place."""
        self._close_to_restart("New version", command)

    def _close_to_restart(self, title: str, command: tuple | None = None):
        """Close the window, and once it is closed start `command`, or this
        app again when there is none."""
        # closeEvent restarts once the window is really closed: with music
        # sounding that close is ignored while the music fades out, and the
        # window closes itself after the fade (see _quit_after_fade).
        self.closing.restart = title
        self.closing.restart_command = command
        if not self.close() and not (self.closing.quitting or self.closing.after_job):
            self.closing.restart = None   # the operator backed out
            self.closing.restart_command = None

    def _restart_if_asked(self):
        """The restart _offer_restart was answered Yes to, now that the window
        has closed."""
        title = self.closing.restart
        if title is None:
            return
        command = self.closing.restart_command
        self.closing.restart = None
        self.closing.restart_command = None
        started = start_detached(*command) if command else restart_app()
        if started:
            QApplication.quit()
        elif command:
            ask.warn(None, title, "Could not start the setup — please start "
                                  "the app again yourself.")
        else:
            ask.warn(
                None, title,
                "Could not start a new instance — please start the app again "
                "yourself.")
