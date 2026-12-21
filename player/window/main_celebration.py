"""🥇 The celebration: a final's title that plays on after its play length,
set by the 🏆 set, ⚙ Settings or the switch on the ▶ panel.

A desk mixin (item 31): player.window.desk.Desk inherits CelebrationMixin.
The settings, the output mix, the list on the panel, the row playing and
the list's autosave it reads on `self.win`. CelebrationWindowMixin keeps
where a row stands in its round on the window, under PlayerControlMixin.
"""
import logging
import time
from typing import TYPE_CHECKING

from planner.playing.celebration import (
    celebrate_dip_pct,
    celebrate_hold_secs,
    celebrate_level,
    celebrate_mode,
    celebrate_pct,
    celebrate_up_secs,
    celebrates,
)

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost, MainWindowHost
else:
    DeskHost = MainWindowHost = object

log = logging.getLogger("dancesport.gui.player")


class CelebrationMixin(DeskHost):
    """A title that plays on after its play length."""

    def _on_celebrate_toggled(self, on: bool) -> None:
        """🥇 The switch on the ▶ panel: the hand's word for the list on the
        panel - every title plays on after the play length, or none does -
        over what the 🏆 set and ⚙ Settings give its finals."""
        t = self._panel_list()
        if t is None:
            return
        self._list_vals(t).set("celebrate", bool(on))
        self.win._autosave_playlist()
        self._sync_big_player_limit()

    def _sync_celebrate_btn(self) -> None:
        """🥇 Show on the switch what the list on the panel does."""
        panel = getattr(self, "play_panel", None)
        show = getattr(panel, "set_celebrate", None)
        t = self._panel_list()
        if show is None or t is None:
            return
        playing, row = self.win._playing_row()
        if playing is not t:
            row = t.currentRow()   # the row ▶ would start next
        show(self._celebration_of(t, row))

    def _celebration_of(self, t, row: int) -> bool:
        """🥇 Does the title at `row` of list `t` play on? The hand's switch
        for the list when it was touched; else, on the 🏆 set, what ⚙ Settings
        gives that round (like a dance's own length); else no."""
        if t is None:
            return False
        hand = self._list_vals(t).get("celebrate")
        if hand is not None:
            return bool(hand)
        if not self._on_tournament_length(t):
            return False
        place = self.win._round_place_at(t, row)
        return place is not None and celebrates(celebrate_mode(self.win._settings), *place)

    def _celebration_due(self) -> bool:
        """🥇 Does the title playing come back up after its play-length fade?
        Only under ✋ Manual: under ⏭ Auto the ⏸ pause and its music follow
        each title, so it ends as always."""
        return not (self._playback.path is None or not self._celebration_choice()
                    or self.player is None or self._looping()
                    or self._playing_advance())

    def _celebration_choice(self) -> bool:
        """🥇 What the title playing does: see `_celebration_of`."""
        t, row = self.win._playing_row()
        return self._celebration_of(t, row)

    def _cut_fade_floor(self) -> float:
        """🥇 How low the play-length fade takes the title playing (0…1): to
        its dip, where it comes back up afterwards, else all the way."""
        if not self._celebration_due():
            return 0.0
        return celebrate_dip_pct(self.win._settings) / 100.0

    def _begin_celebration(self) -> bool:
        """🥇 The play length has faded a title out: does it come back up?

        True = it plays on right here until 🔉↓ fades it, the next title
        starts or its file ends."""
        if not self._celebration_due():
            return False
        path = self._playback.path
        self._playback.celebrate = (self._playback.token, time.monotonic())
        self._playback.celebrate_at_ms = (
            self.player.position() if self.player is not None else None)
        log.info("🥇 The final's title plays on\n"
                 "file: %s", path.name if path else "?")
        self._sync_big_player_limit()   # the card runs on to the file's end
        return True

    def _celebrating(self) -> bool:
        """🥇 A title of the final is playing on after its fade."""
        c = self._playback.celebrate
        return c is not None and c[0] == self._playback.token

    def _celebration_tick(self) -> bool:
        """🥇 One tick of a final's title playing on: it comes back up to its
        level and stays there, the countdown runs to its file's end. True
        while one runs — it owns the level, no play length applies."""
        c, player = self._playback.celebrate, self.player
        if c is None or c[0] != self._playback.token or player is None:
            return False
        self.win._mix.fade = celebrate_level(
            time.monotonic() - c[1],
            celebrate_up_secs(self.win._settings), celebrate_pct(self.win._settings),
            celebrate_dip_pct(self.win._settings),
            celebrate_hold_secs(self.win._settings))
        self._apply_volume()
        left = max(0, player.duration() - player.position()) / 1000.0
        r = int(left / max(0.01, player.playbackRate()) + 0.999)
        self._set_countdown(f"🥇  {r // 60}:{r % 60:02d}")
        return True


class CelebrationWindowMixin(MainWindowHost):
    """The celebration's window half: where in its round a title of a list stands."""

    def _round_place(self):
        """(round name, is it the round's last dance) of the title playing,
        or None while no row is marked."""
        return self._round_place_at(*self._playing_row())

    def _round_place_at(self, t, row):
        """The same for row `row` of list `t`."""
        if t is None or t.row_meta.at(row) is None:
            return None
        # By `round_at`: an imported running order names its rounds in the
        # ─── strips, not on the rows.
        rnd = t.round_at(row)
        nrow, _npath = t.next_song_row(row, +1)
        last = nrow < 0 or t.row_meta.at(nrow) is None or t.round_at(nrow) != rnd
        return rnd, last
