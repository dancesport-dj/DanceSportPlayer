#!/usr/bin/env python3
"""Tests for the 🔉 duck button (`player.widgets.player` cards + `_set_desk_duck`).

Run:  py -m unittest tests.player.widgets.test_desk_duck -v

Ducking is what the operator reaches for to talk over the music, so it has to
come down far enough to talk over — 10 %, not the half-volume it used to be —
and the button has to *look* held down while it is on: the emoji alone is far
too small a difference to read across a hall from the desk.

Both player UIs carry the same button, so both are pinned here.
"""

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

# Offscreen BEFORE any QApplication exists, and state files into a temp dir (the
# gui modules resolve those at import time — see test_gui_smoke.py).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_duck_"))

from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QApplication, QTableView

import dancesport_gui
from gui.dialogs.settings_dialog import SettingsDialog
from player.audio.mix import DESK_DUCK_PCT, OutputMix, desk_duck_level
from player.presenter.presenter import PresenterWindow
from player.widgets.player import BigPlayerWidget, PreviewOverlay
from player.widgets.player_parts import VOL_STEP
from player.window.main_audio import AudioLevelMixin, AudioLevelWindowMixin
from player.window.main_player import DESK_DUCK
from tests.qt_test_support import reap_widget


class DuckFactorTest(unittest.TestCase):

    def test_the_duck_goes_down_to_a_tenth(self):
        """Loud enough to keep the floor moving, quiet enough to talk over."""
        self.assertAlmostEqual(DESK_DUCK, 0.1)


class DuckLevelSettingTest(unittest.TestCase):
    """Marcel: "for the duck in main player make a new setting under
    setting to configure duck %"."""

    def test_without_the_setting_it_is_a_tenth(self):
        self.assertAlmostEqual(desk_duck_level({}), 0.1)

    def test_the_setting_sets_it(self):
        self.assertAlmostEqual(desk_duck_level({"duck_pct": 35}), 0.35)

    def test_it_stays_below_full(self):
        """A duck to 100 % would be no duck — and the controller's toggle
        reads "full" as "not ducked"."""
        self.assertLess(desk_duck_level({"duck_pct": 100}), 1.0)
        self.assertEqual(desk_duck_level({"duck_pct": -5}), 0.0)

    def test_a_broken_value_falls_back(self):
        self.assertAlmostEqual(desk_duck_level({"duck_pct": "loud"}), 0.1)

    def test_the_mix_ducks_to_the_level_given(self):
        mix = OutputMix()
        self.assertAlmostEqual(mix.set_desk_duck(True, 0.35), 0.35)
        self.assertEqual(mix.set_desk_duck(False, 0.35), 1.0)


class _Desk:
    """`_set_desk_duck` with its window around it stubbed."""

    win = property(lambda self: self)
    _set_desk_duck = AudioLevelMixin._set_desk_duck
    _set_desk_mute = AudioLevelMixin._set_desk_mute
    _cycle_desk_duck = AudioLevelMixin._cycle_desk_duck
    _show_desk_duck = AudioLevelMixin._show_desk_duck
    apply_duck_level = AudioLevelMixin.apply_duck_level
    _start_mix_ramp = AudioLevelWindowMixin._start_mix_ramp

    def __init__(self, pct):
        self._settings = {"duck_pct": pct, "desk_fade_ms": 0}
        self._mix = OutputMix()
        self._big_player = self.preview = self.presenter = None
        self.applied = 0

    def _apply_volume(self):
        self.applied += 1


class DuckLevelWindowTest(unittest.TestCase):

    def test_the_button_ducks_to_the_set_level(self):
        desk = _Desk(35)
        desk._set_desk_duck(True)
        self.assertAlmostEqual(desk._mix.desk, 0.35)

    def test_a_new_level_reaches_a_running_duck(self):
        desk = _Desk(35)
        desk._set_desk_duck(True)
        desk._settings["duck_pct"] = 50
        desk.apply_duck_level()
        self.assertAlmostEqual(desk._mix.desk, 0.5)

    def test_a_new_level_does_not_duck_by_itself(self):
        desk = _Desk(35)
        desk.apply_duck_level()
        self.assertEqual(desk._mix.desk, 1.0)

    def test_the_buttons_name_the_level(self):
        seen = []
        card = SimpleNamespace(set_duck_level=seen.append)
        desk = _Desk(35)
        desk._big_player = desk.preview = desk.presenter = card
        desk.apply_duck_level()
        self.assertEqual(seen, [35, 35, 35])


class DeskCycleTest(unittest.TestCase):
    """Marcel: "Three-state mute button: 100% → duck → muted → 100%, with the
    correct icon for each state." """

    def setUp(self):
        self.desk = _Desk(35)
        self.shown = []
        card = SimpleNamespace(
            set_ducked=lambda on, muted=False: self.shown.append((on, muted)),
            set_duck_level=lambda pct: None)
        self.desk._big_player = self.desk.preview = self.desk.presenter = card

    def test_full_then_duck_then_mute_then_full(self):
        mix = self.desk._mix
        self.desk._cycle_desk_duck()
        self.assertAlmostEqual(mix.desk, 0.35)
        self.assertFalse(mix.desk_muted)
        self.desk._cycle_desk_duck()
        self.assertEqual(mix.desk, 0.0)
        self.assertTrue(mix.desk_muted)
        self.desk._cycle_desk_duck()
        self.assertEqual(mix.desk, 1.0)
        self.assertFalse(mix.desk_muted)

    def test_every_button_is_told_the_state(self):
        self.desk._cycle_desk_duck()
        self.desk._cycle_desk_duck()
        self.desk._cycle_desk_duck()
        self.assertEqual(self.shown, [(True, False)] * 3 + [(True, True)] * 3
                         + [(False, False)] * 3)

    def test_a_new_duck_level_leaves_a_mute_alone(self):
        self.desk._cycle_desk_duck()
        self.desk._cycle_desk_duck()
        self.desk._settings["duck_pct"] = 50
        self.desk.apply_duck_level()
        self.assertEqual(self.desk._mix.desk, 0.0)
        self.assertTrue(self.desk._mix.desk_muted)

    def test_a_silent_duck_level_is_still_a_duck(self):
        """0 % ducks to silence, but the next press still mutes, not lifts."""
        self.desk._settings["duck_pct"] = 0
        self.desk._cycle_desk_duck()
        self.assertFalse(self.desk._mix.desk_muted)
        self.desk._cycle_desk_duck()
        self.assertTrue(self.desk._mix.desk_muted)

    def test_the_controller_toggle_lifts_a_mute(self):
        """The 🎛 controller's duck is still a two-way toggle: from mute it
        goes back to full, like from a duck."""
        self.desk._set_desk_mute(True)
        self.desk._set_desk_duck(self.desk._mix.desk == 1.0)
        self.assertEqual(self.desk._mix.desk, 1.0)
        self.assertFalse(self.desk._mix.desk_muted)

    def test_the_mix_mutes_and_unmutes(self):
        mix = OutputMix()
        mix.set_desk_mute(True)
        self.assertEqual(mix.deck(), 0.0)
        self.assertEqual(mix.cartwall(), 0.0)
        mix.set_desk_mute(False)
        self.assertEqual(mix.desk, 1.0)
        mix.set_desk_mute(True)
        mix.set_desk_duck(True, 0.2)
        self.assertFalse(mix.desk_muted)


class DuckLevelDialogTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, settings):
        dlg = SettingsDialog(settings)
        self.addCleanup(reap_widget, dlg)
        return dlg

    def test_it_shows_the_saved_level(self):
        self.assertEqual(self.dialog({"duck_pct": 35}).duck_spin.value(), 35)

    def test_it_starts_at_a_tenth(self):
        self.assertEqual(self.dialog({}).duck_spin.value(), 10)

    def test_it_is_saved(self):
        dlg = self.dialog({})
        dlg.duck_spin.setValue(40)
        self.assertEqual(dlg.values()["duck_pct"], 40)


class _DuckButtonMixin:
    """The same two rules for whichever card `_make()` builds."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = self._make()
        self.addCleanup(reap_widget, self.w)

    def test_the_button_stays_pressed_while_ducked(self):
        got = []
        self.w.duckPressed.connect(lambda: got.append(1))
        self.w.duck_btn.click()
        self.assertEqual(got, [1])
        self.w.set_ducked(True)                   # MainWindow reports back
        self.assertTrue(self.w.duck_btn.isChecked())

    def test_it_comes_back_up_when_the_duck_ends(self):
        self.w.set_ducked(True)
        self.w.set_ducked(False)
        self.assertFalse(self.w.duck_btn.isChecked())

    def test_its_tooltip_names_the_level(self):
        self.w.set_duck_level(35)
        self.assertIn("35 %", self.w.duck_btn.toolTip())

    def test_the_click_alone_does_not_leave_it_pressed(self):
        """A checkable button toggles itself on click — but the duck is only
        really on once MainWindow has applied it, so the click must hand the
        state straight back to `_ducked`."""
        self.w.duck_btn.click()                  # nobody listening
        self.assertFalse(self.w.duck_btn.isChecked())

    def test_it_stays_pressed_while_muted(self):
        self.w.set_ducked(True, muted=True)
        self.assertTrue(self.w.duck_btn.isChecked())

    def test_each_state_has_its_own_icon(self):
        def look():
            return self.w.duck_btn.icon().pixmap(16, 16).toImage()
        full = look()
        self.w.set_ducked(True)
        duck = look()
        self.w.set_ducked(True, muted=True)
        mute = look()
        self.assertNotEqual(full, duck)
        self.assertNotEqual(duck, mute)
        self.assertNotEqual(full, mute)
        self.w.set_ducked(False)
        self.assertEqual(look(), full)

    def test_its_tooltip_names_the_mute_step(self):
        self.w.set_duck_level(35)
        self.assertIn("mute", self.w.duck_btn.toolTip())

    def test_it_names_the_default_level_before_any_setting(self):
        """No left-over "20 %" from before the level became a setting."""
        self.assertIn(f"{DESK_DUCK_PCT} %", self.w.duck_btn.toolTip())


class BigPlayerDuckTest(_DuckButtonMixin, unittest.TestCase):

    def _make(self):
        return BigPlayerWidget(QMediaPlayer())

    def test_the_readout_says_duck_or_mute(self):
        self.w.set_ducked(True)
        self.assertEqual(self.w.vol_lbl.text(), "duck")
        self.w.set_ducked(True, muted=True)
        self.assertEqual(self.w.vol_lbl.text(), "mute")
        self.w.set_ducked(False)
        self.assertTrue(self.w.vol_lbl.text().endswith("%"))

    def _fill(self):
        """The colour of the pressed button's face, above its icon."""
        btn = self.w.duck_btn
        btn.resize(40, 28)
        return btn.grab().toImage().pixelColor(20, 3).name()

    def test_the_button_is_orange_ducked_and_red_muted(self):
        # Marcel: the readout said "mute" in red, the button stayed orange.
        self.w.set_ducked(True)
        self.assertEqual(self._fill(), "#d98f3a")
        self.w.set_ducked(True, muted=True)
        self.assertEqual(self._fill(), "#d9534f")
        self.w.set_ducked(True)
        self.assertEqual(self._fill(), "#d98f3a")


class PreviewOverlayDuckTest(_DuckButtonMixin, unittest.TestCase):

    def _make(self):
        return PreviewOverlay(QMediaPlayer(), QAudioOutput())


class _WiredDesk:
    """The real `_set_base_volume` and duck path, with a real card and overlay
    wired the way `MainWindow` wires them."""

    win = property(lambda self: self)
    _set_desk_duck = AudioLevelMixin._set_desk_duck
    _set_desk_mute = AudioLevelMixin._set_desk_mute
    _cycle_desk_duck = AudioLevelMixin._cycle_desk_duck
    _lift_desk_duck = AudioLevelMixin._lift_desk_duck
    _show_desk_duck = AudioLevelMixin._show_desk_duck
    _set_base_volume = AudioLevelMixin._set_base_volume
    apply_duck_level = AudioLevelMixin.apply_duck_level
    _start_mix_ramp = AudioLevelWindowMixin._start_mix_ramp
    _show_pull = AudioLevelMixin._show_pull

    def __init__(self, pct=10, base=0.8):
        self._settings = {"duck_pct": pct, "desk_fade_ms": 0}
        self._mix = OutputMix()
        self._mix.set_base(base)
        self.presenter = None
        self.cart_voices = None
        self.vol_save_timer = SimpleNamespace(start=lambda: None)
        self._big_player = BigPlayerWidget(
            QMediaPlayer(), get_vol=lambda: self._mix.base,
            set_vol=self._set_base_volume)
        self.preview = PreviewOverlay(
            QMediaPlayer(), QAudioOutput(), get_vol=lambda: self._mix.base,
            set_vol=self._set_base_volume)
        for w in (self._big_player, self.preview):
            w.duckPressed.connect(self._cycle_desk_duck)
            w.duckLifted.connect(self._lift_desk_duck)
            w.set_duck_level(pct)
        self._big_player.set_volume_value(base)
        self.preview.vol.setValue(round(base * 100))

    def _cue_player(self):
        return None

    def _apply_volume(self):
        """Nothing audible to push to here."""

    def heard(self):
        return self._mix.base * self._mix.desk

    def heard_with_pull(self):
        return self._mix.base * self._mix.desk * self._mix.duck


class DuckMovesTheSliderTest(unittest.TestCase):
    """Marcel's list, 5.3: "The duck button sets music to 10%, but the volume
    slider does not move. Make the slider move too." The sliders show what is
    heard, and a hand on a slider says what is heard from then on."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.desk = _WiredDesk()
        self.addCleanup(reap_widget, self.desk._big_player)
        self.addCleanup(reap_widget, self.desk.preview)
        self.card = self.desk._big_player
        self.overlay = self.desk.preview

    def sliders(self):
        return self.card.vol.value(), self.overlay.vol.value()

    def test_the_duck_brings_both_sliders_down(self):
        self.card.duck_btn.click()
        self.assertEqual(self.sliders(), (8, 8))

    def test_at_full_volume_it_is_the_duck_level_itself(self):
        self.desk._set_base_volume(1.0)
        self.card.duck_btn.click()
        self.assertEqual(self.card.vol.value(), 10)

    def test_the_mute_step_goes_to_zero(self):
        self.card.duck_btn.click()
        self.card.duck_btn.click()
        self.assertEqual(self.sliders(), (0, 0))

    def test_the_third_press_brings_them_back(self):
        for _ in range(3):
            self.card.duck_btn.click()
        self.assertEqual(self.sliders(), (80, 80))
        self.assertEqual(self.card.vol_lbl.text(), "80%")

    def test_a_new_master_moves_the_mini_player_slider_at_once(self):
        """The big player's slider (or the controller) moves the master while
        the mini player is up: its slider follows, not only on the next show."""
        self.desk._set_base_volume(0.3)
        self.assertEqual(self.sliders(), (30, 30))

    def test_the_library_mini_player_slider_is_the_master_too(self):
        """🎧 The pre-listen's own mini player: its slider moves with the
        master, and a hand on it sets the master."""
        view = PreviewOverlay(QMediaPlayer(), QAudioOutput(), duck=False,
                              get_vol=lambda: self.desk._mix.base,
                              set_vol=self.desk._set_base_volume)
        self.addCleanup(reap_widget, view)
        self.desk._cue_player = lambda: SimpleNamespace(view=view)
        self.desk._set_base_volume(0.3)
        self.assertEqual(view.vol.value(), 30)
        view.vol.setValue(55)
        self.assertAlmostEqual(self.desk._mix.base, 0.55)
        self.assertEqual(self.card.vol.value(), 55)

    def test_the_duck_leaves_the_master_alone(self):
        self.card.duck_btn.click()
        self.assertAlmostEqual(self.desk._mix.base, 0.8)
        self.card.duck_btn.click()
        self.assertAlmostEqual(self.desk._mix.base, 0.8)

    def test_the_readout_still_says_duck_and_mute(self):
        self.card.duck_btn.click()
        self.assertEqual(self.card.vol_lbl.text(), "duck")
        self.card.duck_btn.click()
        self.assertEqual(self.card.vol_lbl.text(), "mute")

    def test_a_duck_level_from_the_settings_counts(self):
        self.desk._settings["duck_pct"] = 50
        self.desk.apply_duck_level()
        self.card.duck_btn.click()
        self.assertEqual(self.sliders(), (40, 40))

    def test_a_new_level_moves_a_running_duck(self):
        self.card.duck_btn.click()
        self.desk._settings["duck_pct"] = 50
        self.desk.apply_duck_level()
        self.assertEqual(self.sliders(), (40, 40))

    def test_the_overlay_opens_on_what_is_heard(self):
        """It takes its value afresh on every show."""
        table = QTableView()
        self.addCleanup(reap_widget, table)
        self.card.duck_btn.click()
        self.card.duck_btn.click()
        self.overlay.show_for(table, 0, "Titel")
        self.assertEqual(self.overlay.vol.value(), 0)
        self.assertTrue(self.overlay._muted, "showing it is no change of state")

    def test_a_master_set_elsewhere_stays_ducked_on_the_slider(self):
        """🎛 A controller fader moves the master during a duck."""
        self.card.duck_btn.click()
        self.desk._set_base_volume(0.5)
        self.assertEqual(self.card.vol.value(), 5)
        self.assertEqual(self.card.vol_lbl.text(), "duck")

    def test_the_hand_on_a_ducked_slider_ends_the_duck(self):
        self.card.duck_btn.click()
        self.card.vol.setValue(30)
        self.assertEqual(self.sliders()[0], 30)
        self.assertAlmostEqual(self.desk.heard(), 0.3)
        self.assertEqual(self.desk._mix.desk, 1.0)
        self.assertFalse(self.card.duck_btn.isChecked())
        self.assertEqual(self.card.vol_lbl.text(), "30%")

    def test_the_hand_on_a_muted_slider_ends_the_mute(self):
        self.card.duck_btn.click()
        self.card.duck_btn.click()
        self.card.vol.setValue(30)
        self.assertAlmostEqual(self.desk.heard(), 0.3)
        self.assertFalse(self.desk._mix.desk_muted)
        self.assertEqual(self.card.vol_lbl.text(), "30%")

    def test_the_hand_on_the_overlay_does_the_same(self):
        self.overlay.duck_btn.click()
        self.overlay.vol.setValue(30)
        self.assertAlmostEqual(self.desk.heard(), 0.3)
        self.assertEqual(self.sliders(), (30, 30))
        self.assertFalse(self.overlay.duck_btn.isChecked())

    def test_the_plus_button_counts_as_a_hand(self):
        self.card.duck_btn.click()
        self.card.vol_up_btn.click()
        self.assertEqual(self.card.vol.value(), 8 + VOL_STEP)
        self.assertEqual(self.desk._mix.desk, 1.0)

    def test_a_hand_without_a_duck_lifts_nothing(self):
        lifted = []
        self.card.duckLifted.connect(lambda: lifted.append(1))
        self.card.vol.setValue(30)
        self.assertEqual(lifted, [])
        self.assertAlmostEqual(self.desk._mix.base, 0.3)


class DuckLiftedWiringTest(unittest.TestCase):
    """The desk itself has to listen, not only the host above: the window
    wires the preview, the desk its own big player."""

    def test_both_players_are_connected(self):
        window = Path(dancesport_gui.__file__).read_text(encoding="utf-8")
        desk = (Path(dancesport_gui.__file__).parent / "player/window/desk.py").read_text(encoding="utf-8")
        self.assertIn("self.preview.duckLifted.connect(desk._lift_desk_duck)", window)
        self.assertIn("card.duckLifted.connect(self._lift_desk_duck)", desk)


class PresenterDuckTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_its_tooltip_names_the_level(self):
        w = PresenterWindow(lambda: ("LW", "Titel", ("00:10", "− 02:00", False, 0.1),
                                     [("TG", "Zweiter")], ("", "")))
        self.addCleanup(reap_widget, w)
        w.set_duck_level(35)
        self.assertIn("35 %", w.duck_btn.toolTip())
        self.assertIn("mute", w.duck_btn.toolTip())

    def test_it_asks_and_follows_the_three_states(self):
        w = PresenterWindow(lambda: ("LW", "Titel", ("00:10", "− 02:00", False, 0.1),
                                     [("TG", "Zweiter")], ("", "")))
        self.addCleanup(reap_widget, w)
        got = []
        w.duckPressed.connect(lambda: got.append(1))
        w.duck_btn.click()
        self.assertEqual(got, [1])
        self.assertFalse(w.duck_btn.isChecked())
        w.set_ducked(True, muted=True)
        self.assertTrue(w.duck_btn.isChecked())
        w.set_ducked(False)
        self.assertFalse(w.duck_btn.isChecked())


if __name__ == "__main__":
    unittest.main(verbosity=2)


class _PullDesk(_WiredDesk):
    """The wired desk with the real ramp step, so a pad's pull reaches the
    sliders the way it does in the window."""

    _step_volume_ramp = AudioLevelMixin._step_volume_ramp
    _set_duck_reason = AudioLevelWindowMixin._set_duck_reason
    _show_pull = AudioLevelMixin._show_pull

    def _step_fade_out(self):
        return False   # no title fading out

    def _fade_in_level(self):
        return False   # nor fading in

    def _ramp_elapsed_ms(self):
        return OutputMix.step_ms   # one tick per step: the ramp is stepped here, not timed

    def __init__(self, base=0.8):
        super().__init__(base=base)
        self.ramp_timer = SimpleNamespace(
            isActive=lambda: False, start=lambda: None, stop=lambda: None)
        self.player = None
        self.audio_out = None

    def settle(self):
        while not self._mix.settled:
            self._step_volume_ramp()
        self._step_volume_ramp()


class PadPullMovesTheSliderTest(unittest.TestCase):
    """Marcel: "when a pad ducks the main music i want the slider of main music
    also to move". The slider shows what is heard, the pad's pull included."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.desk = _PullDesk()
        self.addCleanup(reap_widget, self.desk._big_player)
        self.addCleanup(reap_widget, self.desk.preview)
        self.card = self.desk._big_player
        self.overlay = self.desk.preview

    def sliders(self):
        return self.card.vol.value(), self.overlay.vol.value()

    def test_a_pad_brings_both_sliders_down_and_lifts_them_again(self):
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.assertEqual(self.sliders(), (8, 8))
        self.desk._set_duck_reason("cartwall", False)
        self.desk.settle()
        self.assertEqual(self.sliders(), (80, 80))

    def test_the_slider_walks_with_the_ramp(self):
        self.desk._set_duck_reason("cartwall", True)
        self.desk._step_volume_ramp()
        first = self.card.vol.value()
        self.assertLess(first, 80)
        self.assertGreater(first, 8)

    def test_an_announcement_ducks_the_music_but_not_the_slider(self):
        # Marcel: "it now also moves by normal 3 second fades, that was not
        # intended, only for ducking" - the announcer pulls the music at
        # every title start; the slider is for a pad's pull alone.
        self.desk._set_duck_reason("announce", True)
        self.desk._step_volume_ramp()
        self.assertLess(self.desk._mix.duck, 1.0, "the music is pulled")
        self.assertEqual(self.sliders(), (80, 80))
        self.desk.settle()
        self.assertEqual(self.sliders(), (80, 80))
        self.desk._set_duck_reason("announce", False)
        self.desk.settle()
        self.assertEqual(self.sliders(), (80, 80))

    def test_a_pad_still_moves_the_slider_during_an_announcement(self):
        self.desk._set_duck_reason("announce", True)
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.assertLess(self.card.vol.value(), 80)
        self.desk._set_duck_reason("cartwall", False)
        self.desk._set_duck_reason("announce", False)
        self.desk.settle()
        self.assertEqual(self.sliders(), (80, 80))

    def test_the_pull_leaves_the_master_alone(self):
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.assertAlmostEqual(self.desk._mix.base, 0.8)

    def test_a_hand_on_the_slider_overrides_the_pull(self):
        """Marcel: "when the slider is adjusted allow the user to overwrite the
        behaviour by adjust the slider manually". Dragged to 50 is heard at 50,
        not 50 under the pad's pull."""
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.card.vol.setValue(50)
        self.assertAlmostEqual(self.desk._mix.base, 0.5)
        self.assertEqual(self.desk._mix.duck, 1.0)
        self.assertAlmostEqual(self.desk.heard_with_pull(), 0.5)
        self.assertEqual(self.sliders(), (50, 50))

    def test_the_override_holds_while_the_pad_plays(self):
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.card.vol.setValue(50)
        self.desk.settle()
        self.assertEqual(self.desk._mix.duck, 1.0)
        self.assertEqual(self.sliders(), (50, 50))

    def test_the_overlay_slider_overrides_it_too(self):
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.overlay.vol.setValue(40)
        self.assertEqual(self.desk._mix.duck, 1.0)
        self.assertAlmostEqual(self.desk._mix.base, 0.4)

    def test_the_next_pad_pulls_again_after_an_override(self):
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.card.vol.setValue(50)
        self.desk._set_duck_reason("cartwall", False)
        self.desk.settle()
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.assertEqual(self.sliders(), (5, 5))

    def test_a_hand_without_a_pull_leaves_the_mix_alone(self):
        self.card.vol.setValue(30)
        self.assertFalse(self.desk._mix.duck_overridden)
        self.assertEqual(self.desk._mix.duck, 1.0)

    def test_the_readout_is_the_heard_percent_not_duck(self):
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.assertEqual(self.card.vol_lbl.text(), "8%")

    def test_the_overlay_opens_on_what_is_heard(self):
        table = QTableView()
        self.addCleanup(reap_widget, table)
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.overlay.show_for(table, 0, "Titel")
        self.assertEqual(self.overlay.vol.value(), 8)

    def test_a_master_set_elsewhere_stays_pulled_on_the_slider(self):
        self.desk._set_duck_reason("cartwall", True)
        self.desk.settle()
        self.desk._set_base_volume(0.5)
        self.assertEqual(self.card.vol.value(), 5)
