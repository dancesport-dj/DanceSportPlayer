"""✕ The window on its way out: a close waiting for the music to fade, and
the restart that close is for.

The window's state, not a desk's: one window closes, however many desks fade
out on the way. It rode on desk 1's FadeNow until item 31 gave the window
more than one desk.
"""
from collections.abc import Callable

from player.widgets.quit_fade import QuitFadeDialog
from shared.audio.file_write import FileWrite


class Closing:
    """A close the window is waiting on, or none."""

    def __init__(self) -> None:
        # ✕ was pressed with music on: the window closes once the fade-out is
        # done, and that close (or a second ✕) does not fade again.
        self.quitting = False
        # …and the title of the ⚙ restart offer that close is for, if any:
        # the app starts again once the window has really closed.
        self.restart: str | None = None
        # …and what that restart starts, (program, arguments): None is this
        # app again, a downloaded setup is an update (see install_update).
        self.restart_command: tuple | None = None
        # Stops a job that writes the user's files, title by title, while it
        # runs. A close that comes meanwhile waits for the title it is at.
        self.stop_job: Callable[[], None] | None = None
        self.after_job = False
        # The "closes in a moment" window that stands while the music fades.
        self.fade_window: QuitFadeDialog | None = None

    def waits_for_job(self) -> bool:
        """Whether the close has to wait: tell the running job to stop, and
        its end to close the window (`end_job`)."""
        if self.stop_job is None:
            return False
        self.after_job = True
        self.stop_job()
        return True

    def end_job(self) -> bool:
        """The job is over; whether a close waited for it."""
        self.stop_job = None
        waited, self.after_job = self.after_job, False
        return waited

    def cut_job_short(self) -> None:
        """Windows is signing out: no further title, and the file being
        written is finished first."""
        if self.stop_job is not None:
            self.stop_job()
            if FileWrite.running is not None:
                FileWrite.running.wait(2000)

    def end_fade_window(self) -> None:
        """The app stays open after all: take that window down."""
        if self.fade_window is not None:
            self.fade_window.timer.stop()
            self.fade_window.close()
            self.fade_window.deleteLater()
            self.fade_window = None
