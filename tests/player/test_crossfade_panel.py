"""The crossfade panel and its picture (moved out of test_crossfade.py)."""
import os
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_xfade_panel_"))

import unittest

from PySide6.QtWidgets import QApplication

from planner.playing.play_sets import (
    XFADE_CURVES,
    PlaySet,
)
from player.widgets.play_mode_panel import PlayModePanel
from shared.xfade_view import CrossfadeCurveButton, CrossfadeView, lead_secs
from tests.qt_test_support import reap_widget


class PanelTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.panel = PlayModePanel({"auto_advance": True, "pause_enabled": False})
        self.addCleanup(reap_widget, self.panel)

    def test_the_set_carries_the_crossfade(self):
        self.panel.xfade_check.setChecked(True)
        self.panel.xfade_spin.setValue(2.5)
        self.assertEqual(self.panel.play_set()["xfade"], 2.5)
        self.assertIs(self.panel.play_set()["xfade_on"], True)

    def test_off_by_default_over_a_length_worth_hearing(self):
        self.assertFalse(self.panel.xfade_on())
        self.assertEqual(self.panel.xfade_secs(), 0.0)
        self.assertFalse(self.panel.xfade_spin.isEnabled())
        self.panel.xfade_check.setChecked(True)
        self.assertEqual(self.panel.xfade_secs(), 4.0)
        self.assertTrue(self.panel.xfade_spin.isEnabled())

    def test_switching_off_keeps_the_seconds(self):
        self.panel.xfade_check.setChecked(True)
        self.panel.xfade_spin.setValue(7.0)
        self.panel.xfade_check.setChecked(False)
        self.assertEqual(self.panel.xfade_secs(), 0.0)
        self.assertEqual(self.panel.xfade_setting_secs(), 7.0)
        self.panel.xfade_check.setChecked(True)
        self.assertEqual(self.panel.xfade_secs(), 7.0)

    def test_the_stored_settings_come_back(self):
        for stored, want in (({"xfade_secs": 6.0, "xfade_on": True}, (True, 6.0)),
                             ({"xfade_secs": 6.0, "xfade_on": False}, (False, 6.0)),
                             ({"xfade_secs": 0.0}, (False, 4.0)),
                             ({"xfade_secs": 3.0}, (True, 3.0))):
            panel = PlayModePanel(stored)
            self.addCleanup(reap_widget, panel)
            self.assertEqual((panel.xfade_on(), panel.xfade_setting_secs()),
                             want, stored)

    def test_applying_a_set_moves_it_and_says_so(self):
        changed = self.panel.apply_play_set(PlaySet(secs=0, advance=True, pause_off=True,
                                            xfade=4.0, xfade_on=True))
        self.assertEqual(self.panel.xfade_secs(), 4.0)
        self.assertIn("crossfade → 4 s", changed)
        changed = self.panel.apply_play_set(PlaySet(secs=0, advance=True, pause_off=True,
                                            xfade=4.0, xfade_on=False))
        self.assertIn("crossfade → off", changed)

    def test_seconds_that_stay_off_are_not_reported(self):
        changed = self.panel.apply_play_set(PlaySet(secs=self.panel.play_secs(),
                                            advance=True, pause_off=True,
                                            xfade=8.0, xfade_on=False))
        self.assertEqual(changed, [])
        self.assertEqual(self.panel.xfade_setting_secs(), 8.0)

    def test_a_list_without_the_value_leaves_it_alone(self):
        self.panel.xfade_check.setChecked(True)
        self.panel.xfade_spin.setValue(3.0)
        self.panel.apply_play_set(PlaySet(secs=0, advance=True, pause_off=True))
        self.assertEqual(self.panel.xfade_secs(), 3.0)

    def test_the_picture_follows_the_value(self):
        self.panel.xfade_check.setChecked(True)
        self.panel.xfade_spin.setValue(6.0)
        self.assertEqual(self.panel.xfade_view.secs(), 6.0)
        self.panel.xfade_check.setChecked(False)
        self.assertEqual(self.panel.xfade_view.secs(), 0.0)

    def test_the_curve_rides_in_the_set_and_greys_out_with_the_switch(self):
        self.assertEqual(self.panel.play_set()["xfade_curve"], "equal")
        self.assertFalse(self.panel.xfade_curves.isEnabled())
        self.panel.xfade_check.setChecked(True)
        self.assertTrue(self.panel.xfade_curves.isEnabled())
        self.panel.xfade_curves._actions["linear"].trigger()
        self.assertEqual(self.panel.play_set()["xfade_curve"], "linear")
        self.assertEqual(self.panel.xfade_view._curve, "linear")

    def test_a_new_curve_is_said_only_while_it_is_heard(self):
        changed = self.panel.apply_play_set(PlaySet(secs=self.panel.play_secs(),
                                            advance=True, pause_off=True,
                                            xfade_curve="scurve"))
        self.assertEqual(changed, [])
        self.panel.xfade_check.setChecked(True)
        changed = self.panel.apply_play_set(PlaySet(secs=self.panel.play_secs(),
                                            advance=True, pause_off=True,
                                            xfade_curve="linear"))
        self.assertEqual(changed, ["crossfade curve → linear"])

    def test_the_stored_curve_comes_back(self):
        panel = PlayModePanel({"xfade_curve": "scurve"})
        self.addCleanup(reap_widget, panel)
        self.assertEqual(panel.xfade_curve(), "scurve")

    def test_gone_under_a_pause_and_without_advance(self):
        # A pause leaves no gap-less hand-over to crossfade: the row goes, so
        # what the pause switch shows sits straight under it.
        self.panel.pause_check.setChecked(True)
        self.assertTrue(self.panel.xfade_row_box.isHidden())
        self.assertFalse(self.panel.pause_sub_box.isHidden())
        self.panel.pause_check.setChecked(False)
        self.assertFalse(self.panel.xfade_row_box.isHidden())
        self.assertTrue(self.panel.pause_sub_box.isHidden())
        self.panel.advance_check.setChecked(False)
        self.assertTrue(self.panel.xfade_row_box.isHidden())

class PictureTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_it_draws_the_red_and_the_green_curve(self):
        view = CrossfadeView()
        self.addCleanup(reap_widget, view)
        view.set_secs(4.0)
        img = view.grab().toImage()
        colours = {img.pixelColor(x, y).name()
                   for x in range(img.width()) for y in range(img.height())}
        self.assertIn("#e53935", colours)
        self.assertIn("#43a047", colours)

    def test_the_curve_button_offers_each_curve_drawn_and_shows_its_own(self):
        button = CrossfadeCurveButton()
        self.addCleanup(reap_widget, button)
        self.assertEqual(button.curve(), "equal")
        icons = {c: a.icon().pixmap(30, 20).toImage()
                 for c, a in button._actions.items()}
        self.assertEqual(set(icons), set(XFADE_CURVES))
        self.assertNotEqual(icons["equal"], icons["linear"])
        self.assertNotEqual(icons["equal"], icons["scurve"])
        seen = []
        button.curveChanged.connect(seen.append)
        button._actions["scurve"].trigger()
        self.assertEqual((button.curve(), seen), ("scurve", ["scurve"]))
        self.assertFalse(button._actions["equal"].isChecked())
        self.assertEqual(button.icon().pixmap(30, 20).toImage(), icons["scurve"])
        self.assertIn("S-curve", button.toolTip())
        button.set_curve("nonsense")
        self.assertEqual(button.curve(), "equal")

    def test_a_running_fade_shows_a_marker(self):
        view = CrossfadeView()
        self.addCleanup(reap_widget, view)
        view.set_secs(4.0)
        bare = view.grab().toImage()
        # The box reaches 3 s either side of a 4 s ramp: 0.75 of it.
        view.set_progress(3)
        self.assertEqual(view.progress(), 1.75)
        view.set_progress(-1)
        self.assertEqual(view.progress(), -0.75)
        view.set_progress(0.5)
        img = view.grab().toImage()
        self.assertNotEqual(img, bare)
        yellow = [(x, y) for x in range(img.width()) for y in range(img.height())
                  if img.pixelColor(x, y).name() == "#ffd54f"]
        self.assertTrue(yellow)
        # Off there is nothing to run, so no marker either.
        view.set_secs(0)
        off = view.grab().toImage()
        view.set_progress(None)
        self.assertIsNone(view.progress())
        self.assertEqual(view.grab().toImage(), off)

    def test_the_box_is_the_ramp_and_its_lead_either_side(self):
        self.assertEqual(lead_secs(4), 3.0)
        self.assertEqual(lead_secs(10), 0.0)
        self.assertEqual(lead_secs(12), 0.0)

    def test_the_marker_reaches_the_edges_of_the_box(self):
        view = CrossfadeView()
        self.addCleanup(reap_widget, view)
        view.set_secs(4.0)

        def line_x():
            img = view.grab().toImage()
            y = img.height() // 3
            xs = [x for x in range(img.width())
                  if img.pixelColor(x, y).name() == "#ffd54f"]
            return min(xs), max(xs), img.width()

        view.set_progress(-0.75)
        lo, _hi, _w = line_x()
        self.assertLessEqual(lo, 8)
        view.set_progress(1.75)
        _lo, hi, w = line_x()
        self.assertGreaterEqual(hi, w - 9)

    def test_off_is_a_hard_cut(self):
        view = CrossfadeView()
        self.addCleanup(reap_widget, view)
        view.set_secs(0)
        self.assertIn("No crossfade", view.toolTip())
        view.grab()   # paints without a curve to draw

    def test_off_shows_the_red_drop_beside_the_green_rise(self):
        """Marcel: "i want the red line beside the green ... currently only
        green down is seen". The red drop sat under the green rise."""
        view = CrossfadeView()
        self.addCleanup(reap_widget, view)
        view.set_secs(0)
        img = view.grab().toImage()
        y = (5 + img.height() - 5 - 13) // 2      # half-way down the curves

        def xs(main, other):
            return [x for x in range(img.width())
                    if getattr(img.pixelColor(x, y), main)()
                    > getattr(img.pixelColor(x, y), other)() + 40]

        reds, greens = xs("red", "green"), xs("green", "red")
        self.assertTrue(reds, "the red drop is seen")
        self.assertTrue(greens, "the green rise is seen")
        self.assertLess(max(reds), min(greens))


if __name__ == '__main__':
    unittest.main(verbosity=2)
