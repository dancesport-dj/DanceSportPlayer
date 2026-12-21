"""🎚 The music's EQ from a controller: bass, low mid, presence and treble
each on a knob.

A request from the desk: "Höhen, Mitteltöne und Bässe einstellbar" — from
the controller as well. A knob turns a gain of the music's EQ while that is
on; it never switches it on, since that may ask about the tempo, and a
question under a knob mid-heat is the wrong place for one.
"""
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QWidget

from planner.playing import equalizer as eqs
from player.widgets import eq_card
from player.widgets.eq_card import EqCardController
from player.window import main_controller
from player.window.main_controller import ControllerMixin
from tests.qt_test_support import reap_widget

_app = QApplication.instance() or QApplication([])


class _Device:
    def __init__(self):
        self.synced = 0

    def sync_eq(self):
        self.synced += 1

    def cue_device(self):
        return None


class _Desk(QWidget, ControllerMixin):
    def __init__(self, settings):
        super().__init__()
        self._settings = settings
        self._on_remote_command = mock.Mock()
        self.device = _Device()
        self.eq = EqCardController(self, self.device, lambda: self._settings)

    def _acting_desk(self):
        return self   # the window and its one desk in one fake


def _on(**cfg) -> dict:
    return eqs.with_eq({}, "music", {**eqs.default_eq("music"), "on": True, **cfg})


class EqKnobTest(unittest.TestCase):

    def setUp(self):
        for target, value in (("eq_available", lambda: True),
                              ("show_toast", mock.Mock())):
            patcher = mock.patch.object(main_controller, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        saver = mock.patch.object(eq_card, "save_settings")
        self.saved = saver.start()
        self.addCleanup(saver.stop)

    def _desk(self, settings):
        desk = _Desk(settings)
        self.addCleanup(reap_widget, desk)
        return desk

    def _gains(self, desk):
        return [b["gain"] for b in eqs.eq_of(desk._settings, "music")["bands"]]

    # ===== Acceptance criteria =====

    def test_each_knob_turns_its_gain_and_it_is_heard_at_once(self):
        desk = self._desk(_on())
        desk._run_controller_action("eq_bass", 0.0)
        desk._run_controller_action("eq_low_mid", 1.0)
        desk._run_controller_action("eq_presence", 0.75)
        desk._run_controller_action("eq_treble", 64 / 127)
        self.assertEqual(self._gains(desk), [0.0, -12.0, 12.0, 6.0, 0.0])
        self.assertEqual(desk.device.synced, 3)     # the treble stayed at 0 dB
        desk._on_remote_command.assert_not_called()

    def test_an_eq_that_is_off_stays_off_and_says_so(self):
        desk = self._desk(eqs.with_eq({}, "music", eqs.default_eq("music")))
        desk._run_controller_action("eq_bass", 1.0)
        self.assertEqual(self._gains(desk), [0.0] * 5)
        self.assertFalse(eqs.eq_of(desk._settings, "music")["on"])
        self.assertEqual(desk.device.synced, 0)
        main_controller.show_toast.assert_called_once()

    # ===== Core behavior =====

    def test_it_is_saved_once_the_knob_rests(self):
        desk = self._desk(_on())
        for value in (0.6, 0.7, 0.8):
            desk._run_controller_action("eq_bass", value)
        self.saved.assert_not_called()
        desk.eq.save_timer.timeout.emit()
        self.saved.assert_called_once_with(desk._settings)

    def test_a_turned_gain_is_no_preset_any_more(self):
        desk = self._desk(eqs.with_eq({}, "music", eqs.apply_preset(
            {**eqs.default_eq("music"), "on": True}, "boomy_hall", {})))
        desk._run_controller_action("eq_treble", 1.0)
        self.assertEqual(eqs.eq_of(desk._settings, "music")["preset"], "")

    def test_the_open_card_follows_the_knob(self):
        desk = self._desk(_on())
        anchor = QWidget(desk)
        desk.show()
        desk.eq.toggle(anchor)
        desk._run_controller_action("eq_presence", 1.0)
        self.assertEqual(desk.eq.card.panels["music"].cfg()["bands"][3]["gain"], 12.0)

    def test_the_other_sources_and_settings_are_kept(self):
        settings = {**_on(), "master_volume": 0.8}
        settings["equalizer"]["cue"] = {**eqs.default_eq("cue"), "on": True}
        desk = self._desk(settings)
        desk._run_controller_action("eq_bass", 1.0)
        self.assertEqual(desk._settings["master_volume"], 0.8)
        self.assertTrue(eqs.eq_of(desk._settings, "cue")["on"])

    # ===== Coverage and null checks =====

    def test_without_the_ffmpeg_engine_nothing_changes(self):
        desk = self._desk(_on())
        with mock.patch.object(main_controller, "eq_available", lambda: False):
            desk._run_controller_action("eq_bass", 1.0)
        self.assertEqual(self._gains(desk), [0.0] * 5)

    def test_a_desk_without_a_player_ignores_the_knob(self):
        desk = self._desk(_on())
        desk.eq.setParent(None)
        self.addCleanup(desk.eq.deleteLater)
        desk._run_controller_action("eq_bass", 1.0)
        self.assertEqual(self._gains(desk), [0.0] * 5)


if __name__ == "__main__":
    unittest.main()
