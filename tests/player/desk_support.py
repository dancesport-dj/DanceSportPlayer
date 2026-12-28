"""🎚 A test window that is its own desk 1.

Many player tests fake the window by inheriting PlayerControlMixin, which
used to hold every desk method. While item 31 moves those methods onto
player.window.desk.Desk one file at a time, such a fake also needs the files
that moved. windowAsDesk() gives it both: the window's player mixins and the
desk's, with `win` pointing back at the fake itself, so a moved method that
reads `self.win.silences` finds the fake's own `silences`.
"""
import functools


@functools.cache
def windowAsDesk() -> type:
    """PlayerControlMixin plus every mixin the desk has taken over so far.

    Imported lazily: player.window.main_player pulls in gui.dialogs, which
    resolves the state files at import time, and some tests point those at a
    temp folder first."""
    from player.window.closing import Closing
    from player.window.desk import Desk
    from player.window.main_player import PlayerControlMixin

    moved = tuple(cls for cls in Desk.__mro__[1:]
                  if cls is not object)

    class WindowAsDesk(PlayerControlMixin, *moved):
        """The window and desk 1 in one object."""

        win = property(lambda self: self)
        desks = property(lambda self: [self])
        cued = False   # no title waits for ⏯
        pending_load = lufs_pending = None   # …nor for its load

        def _acting_desk(self):
            return self

        # The window's `_panel_list` asks the acting desk for its own, and
        # the acting desk is this fake: answer as the desk.
        _panel_list = Desk._panel_list
        # The window's ✕ state: one per fake, as one per window.
        closing = functools.cached_property(lambda self: Closing())

    return WindowAsDesk
