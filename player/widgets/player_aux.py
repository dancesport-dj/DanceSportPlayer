"""⏸ The card's pause row: which of its buttons show, and pressing them
from a desk key or a controller.

Mixin of BigPlayerWidget, split off player/widgets/player.py when the desk
keys for ⏸♪ and ⏱➕ pushed it past the module size limit. The buttons
themselves are built in player_setup.
"""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gui.window.hosts import BigPlayerHost
else:
    BigPlayerHost = object


class PauseRowMixin(BigPlayerHost):
    """⏸ The row under the transport: fade, to pause, extend, skip the pause."""

    def jump_to_pause(self):
        """⏸♪ from a desk key or a controller: a click on the button, but only
        while it is on show. Hidden, there is no pause to go to, and the
        window would just stop the title."""
        if not self.topause_btn.isHidden():
            self.topause_btn.click()

    def extend_pause(self):
        """⏱➕ from a desk key or a controller, while a pause runs."""
        if not self.extend_btn.isHidden():
            self.extend_btn.click()

    def _refresh_aux_buttons(self):
        playing = self.has_song and not self.is_paused
        self.extend_btn.setVisible(self.is_paused)
        self.skip_pause_btn.setVisible(self.is_paused)
        self.topause_btn.setVisible(playing and self.pause_avail)
        self.fade_btn.setVisible(playing)
        # 🛑 is for a playing title; in the volume row it always shows, and
        # ends the pause as well.
        self.panic_btn.setVisible(playing or not self.panic_up)
        # …and the row with them — its space stays (see _build_aux_row).
        self.aux_box.setVisible(playing or self.is_paused)
