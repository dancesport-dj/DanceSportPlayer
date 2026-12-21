#!/usr/bin/env python3
"""🎶 With no pause between titles, the background pad stays down.

Run:  py -m unittest tests.player.test_cartwall_no_pause_bed -v

Marcel 2026-12-18: "when i play music now in auto mode without pause
sometime background comes unwanted up". The list walks on with 0 s between
titles, but a title that was never measured first waits about a second for
its loudness. The bed came back after its 300 ms hold in that second, and
the title then even waited for it to dip out again. With no pause there is
no break for a bed: the handover counts as music, and the ⏸ pause music
does not start into a pause of 0 s.
"""

import unittest
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtMultimedia import QMediaPlayer

from gui.decks.running_order import Row, RunningOrder
from player.audio.between_dances import BetweenDances
from player.window.main_cartwall import CartwallMixin
from tests.player.audio.test_repeat_list import _Desk as _AdvanceDesk
from tests.player.audio.test_repeat_list import _Fixture

STOPPED = QMediaPlayer.PlaybackState.StoppedState


class _Voices:
    def __init__(self):
        self.told = []
        self.reasons = []

    def set_music_playing(self, playing, paused=False, reason=""):
        self.told.append(playing)
        self.reasons.append(reason)


class _WallDesk(_AdvanceDesk):
    """The REAL advance engine telling the REAL wall verdict."""

    _cart_follow_deck = CartwallMixin._cart_follow_deck

    def __init__(self, table, **settings):
        super().__init__(table, **settings)
        self.cart_voices = _Voices()
        self.pd_hold = None
        self._mix = SimpleNamespace(fade=1.0)
        self.pause_pads = 0

    def _acting_desk(self):
        return self

    def _sync_pause_music(self):
        pass

    def _start_pause_pads(self):
        self.pause_pads += 1


class NoPauseHandoverTest(_Fixture):

    def desk(self, **settings):
        self.deck()
        desk = _WallDesk(self.table, **settings)
        self.addCleanup(desk.deleteLater)
        self.table.current_play_row = self.song_rows()[0]
        return desk

    # ===== Acceptance criteria =====

    def test_without_a_pause_the_bed_stays_down_for_the_next_title(self):
        desk = self.desk()
        desk._queue_auto_advance()
        self.assertEqual(desk.cart_voices.told[-1], True)
        self.assertEqual(desk.cart_voices.reasons[-1], "next title without a pause")

    def test_without_a_pause_no_pause_music_starts(self):
        desk = self.desk()
        desk._queue_auto_advance()
        self.assertEqual(desk.pause_pads, 0)

    # ===== Core behavior =====

    def test_a_real_pause_still_lets_the_bed_up(self):
        desk = self.desk(pause_enabled=True, pause_secs=15)
        desk._queue_auto_advance()
        self.assertEqual(desk.cart_voices.told[-1], False)
        self.assertEqual(desk.pause_pads, 1)

    def test_a_stop_in_the_handover_lets_the_bed_up(self):
        desk = self.desk()
        desk._queue_auto_advance()
        desk._stop_play_timer()
        self.assertEqual(desk.cart_voices.told[-1], False)


class VerdictTest(unittest.TestCase):
    """The wall's verdict alone, for a pause armed with and without seconds."""

    def verdict(self, gap):
        d = CartwallMixin.__new__(CartwallMixin)
        d.desks = [d]
        d._acting_desk = lambda: d
        d.cart_voices = _Voices()
        d.player = None
        d._settings = {}
        d.pd_hold = None
        d._sync_pause_music = lambda: None
        d._between = BetweenDances()
        path = Path("C:/music/next.mp3")
        rows = [None] * 4 + [Row(entry=SimpleNamespace(path=path), dance="JI")]
        table = SimpleNamespace(row_meta=RunningOrder(rows))
        d._between.arm((table, 4, path), gap, 0.0)
        d._cart_follow_deck(STOPPED)
        return d.cart_voices.told

    # ===== Core behavior =====

    def test_a_handover_of_zero_seconds_counts_as_music(self):
        self.assertEqual(self.verdict(0), [True])

    def test_a_pause_with_seconds_is_a_break(self):
        self.assertEqual(self.verdict(15), [False])


if __name__ == "__main__":
    unittest.main(verbosity=2)
