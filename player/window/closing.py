"""✕ The window on its way out: a close waiting for the music to fade, and
the restart that close is for.

The window's state, not a desk's: one window closes, however many desks fade
out on the way. It rode on desk 1's FadeNow until item 31 gave the window
more than one desk.
"""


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
