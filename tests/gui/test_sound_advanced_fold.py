"""⚙ ▸ Advanced on the 🔊 Sound & player tab: the duck and the fade times
fold away.

Run:  py -m unittest tests.gui.test_sound_advanced_fold -v

Most evenings run on the defaults (Marcel, feedback on items 1-31), so the
duck level, the duck ramps, the fade-in, the hand fade, the pause-music fade
and the pre-roll sit in a section that starts folded. Folded or not, every
value is still read back and saved.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_soundadv_"))

from PySide6.QtWidgets import QApplication

from tests.qt_test_support import reap_widget, windows_fonts


class AdvancedFoldTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _dlg(self, settings, **kw):
        from gui.dialogs.settings_dialog import SettingsDialog
        dlg = SettingsDialog(settings, **kw)
        self.addCleanup(reap_widget, dlg)
        return dlg

    def test_the_rows_live_in_the_folded_box(self):
        dlg = self._dlg({})
        for spin in (dlg.duck_spin, dlg.duck_down_spin, dlg.duck_up_spin,
                     dlg.fade_in_spin, dlg.resume_fade_spin,
                     dlg.hand_fade_spin, dlg.pre_roll_spin):
            self.assertTrue(dlg.advanced_box.isAncestorOf(spin))
        self.assertFalse(dlg.advanced_btn.isChecked())
        self.assertTrue(dlg.advanced_box.isHidden())
        self.assertTrue(dlg.advanced_btn.text().startswith("▸"))

    def test_it_looks_like_a_button_without_hovering(self):
        """Marcel: it read as a plain label until the mouse was over it.
        The frame it shows on hover is there all the time."""
        self.assertFalse(self._dlg({}).advanced_btn.autoRaise())

    def test_a_click_unfolds_it(self):
        dlg = self._dlg({})
        dlg.advanced_btn.click()
        self.assertFalse(dlg.advanced_box.isHidden())
        self.assertTrue(dlg.advanced_btn.text().startswith("▾"))

    def test_folded_values_are_still_saved(self):
        dlg = self._dlg({"duck_pct": 25, "hand_fade_secs": 4.0})
        vals = dlg.values()
        self.assertEqual(vals["duck_pct"], 25)
        self.assertEqual(vals["hand_fade_secs"], 4.0)

    @windows_fonts
    def test_it_sits_right_above_the_player_position(self):
        """Marcel: the fold belongs above ▶ Player position, under the
        card rows, not at the foot of the tab below 📚 Library."""
        from PySide6.QtCore import QPoint
        dlg = self._dlg({}, open_tab="player")
        dlg.show()
        self.app.processEvents()

        def y(w):
            return w.mapTo(dlg, QPoint(0, 0)).y()

        self.assertLess(y(dlg.waveform_chk), y(dlg.advanced_btn))
        self.assertLess(y(dlg.advanced_btn), y(dlg.player_layout_combo))
        self.assertLess(y(dlg.player_layout_combo), y(dlg.dblclick_combo))

    def test_everyday_rows_stay_outside(self):
        dlg = self._dlg({})
        for w in (dlg.vol_buttons_chk, dlg.voice_combo, dlg.preview_chk):
            self.assertFalse(dlg.advanced_box.isAncestorOf(w))


class AdvancedGroupsTest(AdvancedFoldTest):
    """Marcel, 2026-12-12: "make the advanced: duck and fade times setting
    nicer visually and to include the celebration levels there because it
    is also fading", "mayber style it more like on cartwall page": titled
    boxes, one per thing the rows act on, as 🎛 Cartwall has."""

    @staticmethod
    def box_of(widget):
        from PySide6.QtWidgets import QGroupBox
        w = widget.parentWidget()
        while w is not None and not isinstance(w, QGroupBox):
            w = w.parentWidget()
        return w.title() if w is not None else None

    def test_the_celebration_folds_in_with_them(self):
        dlg = self._dlg({})
        for spin in (dlg.celebrate_pct, dlg.celebrate_dip, dlg.celebrate_down,
                     dlg.celebrate_hold, dlg.celebrate_up):
            self.assertTrue(dlg.advanced_box.isAncestorOf(spin))
        self.assertIn("celebration", dlg.advanced_btn.text())

    def test_each_row_sits_in_the_box_of_what_it_acts_on(self):
        dlg = self._dlg({})
        boxes = {
            "🔉  Duck and mute": (dlg.duck_spin, dlg.duck_down_spin,
                                 dlg.duck_up_spin, dlg.desk_fade_spin),
            "🌅  Fading titles in and out": (dlg.fade_in_spin, dlg.resume_fade_spin,
                                            dlg.pre_roll_spin, dlg.hard_end_fade_spin,
                                            dlg.hand_fade_spin),
            "🥇  Celebration — the music plays on": (dlg.celebrate_pct,
                                                    dlg.celebrate_up),
        }
        for title, spins in boxes.items():
            for spin in spins:
                self.assertEqual(self.box_of(spin), title)

    def test_the_celebration_takes_two_rows(self):
        from PySide6.QtCore import QPoint
        dlg = self._dlg({"sound_advanced_open": True}, open_tab="player")
        dlg.show()
        self.app.processEvents()

        def y(w):
            return w.mapTo(dlg, QPoint(0, 0)).y()
        self.assertEqual(y(dlg.celebrate_pct), y(dlg.celebrate_dip))
        self.assertLess(y(dlg.celebrate_pct), y(dlg.celebrate_down))
        self.assertEqual(y(dlg.celebrate_down), y(dlg.celebrate_up))


if __name__ == "__main__":
    unittest.main()
