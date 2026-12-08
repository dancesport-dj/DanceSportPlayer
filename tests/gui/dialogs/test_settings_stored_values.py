"""Settings dialog: unreadable and out-of-range stored values (#37, #78)."""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_settings_stored_"))

from PySide6.QtCore import QTime
from PySide6.QtWidgets import QApplication

from gui.dialogs.settings_dialog import SettingsDialog
from tests.qt_test_support import reap_widget


class StoredValuesTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dlg(self, settings):
        d = SettingsDialog(settings)
        self.addCleanup(reap_widget, d)
        return d

    def test_unreadable_check_values_do_not_stop_the_dialog_opening(self):
        """#37: int("abc") raised out of the constructor."""
        d = self.dlg({"check_min_play_secs": "abc", "check_max_play_secs": None,
                      "check_tempo_dev_pct": "x", "check_noise_floor_db": [1]})
        vals = d.values()
        self.assertEqual(vals["check_tempo_dev_pct"], 10)
        self.assertEqual(vals["check_noise_floor_db"], -50)

    def test_an_untouched_out_of_range_value_is_not_written_back_clamped(self):
        """#78: OK rewrote what was stored with the clamped spin value."""
        d = self.dlg({"duck_pct": 500, "duck_up_ms": 99999, "pre_roll_secs": 9999})
        vals = d.values()
        self.assertEqual((vals["duck_pct"], vals["duck_up_ms"], vals["pre_roll_secs"]),
                         (500, 99999, 9999))

    def test_an_unreadable_sound_value_is_repaired_not_kept(self):
        """Review 12-07 F41a: the #78 rule kept whatever was stored, so a broken
        value went back to disk on every OK, as the 🎵 Checks values no longer do."""
        d = self.dlg({"duck_pct": "loud", "pre_roll_secs": None})
        vals = d.values()
        self.assertEqual((vals["duck_pct"], vals["pre_roll_secs"]),
                         (d.duck_spin.value(), d.pre_roll_spin.value()))

    def test_an_untouched_out_of_range_check_value_is_not_written_back(self):
        """Review 2026-11-29: the #78 rule covered only the sound numbers; the
        🎵 Checks values were saved clamped, and the music check reads them
        as stored."""
        d = self.dlg({"check_min_play_secs": 20, "check_max_play_secs": 1200,
                      "check_tempo_dev_pct": 80, "check_noise_floor_db": -100})
        vals = d.values()
        self.assertEqual((vals["check_min_play_secs"], vals["check_max_play_secs"],
                          vals["check_tempo_dev_pct"], vals["check_noise_floor_db"]),
                         (20, 1200, 80, -100))

    def test_too_long_always_stays_above_too_short(self):
        """A "too short" at or above "too long" flagged every title in the
        music check as one or the other."""
        d = self.dlg({"check_min_play_secs": 105, "check_max_play_secs": 240})
        d.min_time.setTime(QTime(0, 5, 0))          # raised past 4:00
        vals = d.values()
        self.assertEqual(vals["check_min_play_secs"], 300)
        self.assertGreater(vals["check_max_play_secs"], 300)
        d.max_time.setTime(QTime(0, 1, 0))          # lowered below 5:00
        vals = d.values()
        self.assertGreater(vals["check_max_play_secs"], vals["check_min_play_secs"])

    def test_a_stored_pair_the_wrong_way_round_opens_valid(self):
        d = self.dlg({"check_min_play_secs": 300, "check_max_play_secs": 120})
        vals = d.values()
        self.assertGreater(vals["check_max_play_secs"], vals["check_min_play_secs"])

    def test_an_edited_value_is_saved(self):
        d = self.dlg({"duck_pct": 500})
        d.duck_spin.setValue(30)
        self.assertEqual(d.values()["duck_pct"], 30)


if __name__ == "__main__":
    unittest.main()
