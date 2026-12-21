"""🔈 Asked before a title starts with the music fader under 25 %.

The rule is player.audio.quiet_guard. It works like the 🎧 headset check
(player.window.main_audio): the gate holds the play back, the question comes
a moment later, and its answer starts the music.

A desk mixin (item 31): player.window.desk.Desk inherits QuietVolumeMixin. The
output mix and the wishlist on air it reads on `self.win`, which also parents
its question.
"""
import os
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QMessageBox

from planner import i18n
from player.audio.quiet_guard import LOUDER, QuietGuard

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost
else:
    DeskHost = object


class QuietVolumeMixin(DeskHost):
    """The 🔈 question in front of play()."""

    def _quiet_play_gate(self) -> bool:
        """True holds the play back while the operator is asked. Not for a
        resume from ⏸ or a 🔀 crossfade: music at that level is heard already.
        Not for a ⭐ wishlist either: requests and background music are often
        meant to be quiet."""
        if os.environ.get("DANCEPLAYLIST_NO_QUIET_GUARD"):
            return False
        if vars(self).get("_quiet_dialog"):
            vars(self)["_quiet_held_token"] = self._playback.token   # the answer starts it
            return True
        player = self.player
        if player is not None and player.playbackState() == QMediaPlayer.PlaybackState.PausedState:
            return False
        if self._between.xfade.fading or self.win._wishlist_on_air():
            return False
        guard = vars(self).setdefault("_quiet_guard", QuietGuard())
        if not guard.asks(self.win._mix.base):
            return False
        if not vars(self).get("_quiet_asking"):
            vars(self)["_quiet_asking"] = True
            QTimer.singleShot(0, self.win, self._ask_quiet_volume)
        return True

    def _ask_quiet_volume(self) -> None:
        """Keep the low level or raise it to 50, 75 or 100 %, then play. A stop
        that came in while the box was open wins (the token moved on)."""
        vars(self)["_quiet_asking"] = False
        if self.player is None:
            return
        before = self.win._mix.base
        guard = vars(self).setdefault("_quiet_guard", QuietGuard())
        vars(self)["_quiet_dialog"] = True
        vars(self)["_quiet_held_token"] = token = self._playback.token
        try:
            box = QMessageBox(self.win)
            box.setWindowTitle(i18n.t("🔈 Music volume"))
            box.setIcon(QMessageBox.Icon.NoIcon)   # no Windows alert sound on the hall's output
            box.setTextFormat(Qt.TextFormat.RichText)
            box.setText(i18n.t("<b>🔈 The music is set to %d %%.</b><br><br>"
                               "Is that intended?") % round(before * 100))
            box.setInformativeText(i18n.t("Playback waits for your choice. If you keep "
                                          "it, you are asked again only after the fader "
                                          "has been at 100 %."))
            louder = [(box.addButton(f"{round(level * 100)} %",
                                     QMessageBox.ButtonRole.AcceptRole), level)
                      for level in LOUDER]
            keep = box.addButton(i18n.t("Keep %d %%") % round(before * 100),
                                 QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(keep)   # Marcel 2026-12-07: keep is the default
            box.setEscapeButton(keep)
            box.exec()
        finally:
            vars(self)["_quiet_dialog"] = False
        answer = box.clickedButton()
        chosen = next((level for button, level in louder if button is answer), None)
        if chosen is None:
            guard.remember(before)
        else:
            self._set_base_volume(chosen)
        if vars(self).pop("_quiet_held_token", token) != self._playback.token:
            return
        if self.player is not None:
            self.player.play()
