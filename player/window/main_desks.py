"""🎚 Which desk a window command goes to.

The window holds one Desk per player desk (player.window.desk). Everything on
the window that drives a desk asks here which one, instead of naming desk 1:
with one desk the answer is always desks[0], and item 31's second step
changes it in this file only. `tests/app/test_desk_choice.py` keeps a literal
desks[0] out of the rest of the window.

Split off player.window.main_player as a MainWindow mixin;
PlayerControlMixin inherits it, so MainWindow keeps importing that one name.
"""
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
    from player.window.desk import Desk
else:
    MainWindowHost = object


class DesksMixin(MainWindowHost):
    """The window's way to the desk a command is meant for."""

    def _acting_desk(self) -> Desk:
        """The desk the user's command goes to: the one they work with."""
        return self.desks[0]

    def _presenter_desk(self) -> Desk:
        """🖥 The desk the presenter screen shows and its transport drives."""
        return self.desks[0]

    def _play_on_desk(self, path: Path | None, start: bool = True):
        """A list's ▶ (or ⏹ with None): plays on the acting desk.

        The tables call their play_cb as (path, start) and hand it on to one
        another, so it names no desk. Sending each table to its own desk means
        changing that calling convention first."""
        self._acting_desk()._play_or_stop(path, start)

    def _seek_on_desk(self, delta_ms: int):
        """A list's Ctrl+←/→: seeks the acting desk's player."""
        self._acting_desk()._seek(delta_ms)

    def _apply_every_volume(self):
        """🔊 Every desk's outputs to where the mix says, right now."""
        for desk in self.desks:
            desk._apply_volume()

    def _guard_every_headset_volume(self):
        """🎧 Every desk's music checked for a headset that is too loud."""
        for desk in self.desks:
            desk._guard_headset_volume()
