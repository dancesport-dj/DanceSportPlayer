#!/usr/bin/env python3
"""+ at 100 % takes back the playing title's loudness cut, 1 dB a click.

Run:  py -m unittest tests.player.test_take_back_cut -v

Marcel found a title too quiet with the volume already at 100 %, and + did
nothing. 🔊 Equalize volume turns most dance tracks down to the target; that
cut is the one thing left to give back. Never past full scale: a title that
was not cut, or whose cut is all back, stays where it is. The next title
starts with its own cut again.

A click that did give some back lights the + in the yellow of the card's
dB readout, so the operator sees that click went to the cut, not the slider.
"""

import math
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_takeback_"))

from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication

from player.audio.mix import OutputMix
from player.audio.playback_state import PlaybackState
from player.widgets.player import BigPlayerWidget
from player.widgets.player_parts import CARD_GAIN, VOL_STEP
from player.window.main_audio import AudioLevelMixin, AudioLevelWindowMixin
from tests.qt_test_support import reap_widget


def db(gain: float) -> float:
    return 20 * math.log10(gain)


# ── the + button on the player card ──────────────────────────────────────────

class PlusAtTheTopTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def card(self, volume):
        w = BigPlayerWidget(QMediaPlayer(), get_vol=lambda: volume,
                            set_vol=lambda _v: None)
        self.addCleanup(reap_widget, w)
        self.asked = []
        w.louderAtTop.connect(lambda: self.asked.append(True))
        return w

    # ===== Acceptance criteria =====

    def test_plus_at_100_asks_for_more(self):
        w = self.card(1.0)
        w.vol_up_btn.click()
        self.assertEqual(self.asked, [True])
        self.assertEqual(w.vol.value(), 100)

    def test_plus_below_100_only_moves_the_slider(self):
        w = self.card(0.5)
        w.vol_up_btn.click()
        self.assertEqual(self.asked, [])
        self.assertEqual(w.vol.value(), 50 + VOL_STEP)

    def test_the_plus_tooltip_tells_what_it_does_at_100(self):
        tip = self.card(0.5).vol_up_btn.toolTip()
        self.assertIn("100 %", tip)
        self.assertIn("1 dB", tip)

    def test_a_flash_lights_the_plus_in_the_db_yellow(self):
        w = self.card(1.0)
        w.flash_cut_back()
        self.assertTrue(w.vol_up_btn.property("cut_back"))
        self.assertIn(CARD_GAIN, w.vol_up_btn.styleSheet())

    # ===== Core behavior =====

    def test_minus_at_100_goes_down(self):
        w = self.card(1.0)
        w.vol_down_btn.click()
        self.assertEqual(self.asked, [])
        self.assertEqual(w.vol.value(), 100 - VOL_STEP)

    def test_the_flash_goes_out_again(self):
        w = self.card(1.0)
        w.flash_cut_back()
        self.assertTrue(w.cut_back_timer.isActive())
        w.cut_back_timer.timeout.emit()
        self.assertFalse(w.vol_up_btn.property("cut_back"))

    def test_the_plus_is_not_lit_at_rest(self):
        self.assertFalse(self.card(1.0).vol_up_btn.property("cut_back"))


# ── the window gives the cut back ────────────────────────────────────────────

class _Card:
    def __init__(self):
        self.flashes = 0

    def flash_cut_back(self):
        self.flashes += 1


class _Timer:
    def __init__(self):
        self.started = 0

    def start(self):
        self.started += 1


class _Desk(AudioLevelMixin, AudioLevelWindowMixin):
    """The audio half of the window: a title measured at `lufs` is playing."""
    win = property(lambda self: self)

    def __init__(self, lufs):
        self._settings = {}
        self.library = SimpleNamespace(
            cache=SimpleNamespace(get_lufs=lambda _p: lufs, get_tp=lambda _p, touch_disk=True: None))
        self._mix = OutputMix()
        self._playback = PlaybackState()
        self._playback.path = Path("title.mp3")
        self._big_player = _Card()
        self.ramp_timer = _Timer()
        self._mix.load_gain(self._title_gain(self._playback.path))

    def _pv(self, key):
        return {"loudness": True}[key]

    def _apply_volume(self):
        pass


class TakeBackTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_one_click_gives_one_db_back(self):
        desk = _Desk(lufs=-9.0)                     # cut by 5 dB to −14
        desk._take_back_cut()
        self.assertAlmostEqual(db(desk._mix.gain_target), -4.0, places=6)
        self.assertEqual(desk.ramp_timer.started, 1)

    def test_a_click_that_gave_back_lights_the_plus(self):
        desk = _Desk(lufs=-9.0)
        desk._take_back_cut()
        self.assertEqual(desk._big_player.flashes, 1)

    def test_it_stops_at_full_scale(self):
        desk = _Desk(lufs=-12.5)                    # cut by 1.5 dB
        for _ in range(4):
            desk._take_back_cut()
        self.assertAlmostEqual(desk._mix.gain_target, 1.0, places=6)

    # ===== Core behavior =====

    def test_a_title_that_was_not_cut_stays(self):
        desk = _Desk(lufs=-20.0)                    # boosted, not cut
        before = desk._mix.gain_target
        desk._take_back_cut()
        self.assertEqual(desk._mix.gain_target, before)
        self.assertEqual(desk._playback.cut_back_db, 0.0)
        self.assertEqual(desk._big_player.flashes, 0)

    def test_a_click_past_full_scale_does_not_light_it(self):
        desk = _Desk(lufs=-13.5)                    # cut by 0.5 dB
        desk._take_back_cut()
        desk._take_back_cut()
        self.assertEqual(desk._big_player.flashes, 1)

    def test_a_resume_keeps_what_was_given_back(self):
        desk = _Desk(lufs=-9.0)
        desk._take_back_cut()
        self.assertAlmostEqual(db(desk._title_gain(desk._playback.path)), -4.0,
                               places=6)

    # ===== Coverage and null checks =====

    def test_the_next_title_starts_with_its_own_cut(self):
        self.assertEqual(PlaybackState().cut_back_db, 0.0)


if __name__ == "__main__":
    unittest.main()
