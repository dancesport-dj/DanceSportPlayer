"""🔊 ▶️ ↩ Equalize volume, Double-click starts the title and Remember where
a title stopped, set in ⚙ Settings → 🔊 Sound & player.

Run:  py -m unittest tests.gui.test_play_switches_setting -v

All three were switches on the ▶ Playing panel, and the first two a value
of every play set and every list. Marcel, 2026-12-11: they "are normally not
changed regularly", so they are one setting each for the whole app now.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Offscreen BEFORE any QApplication exists, and state files into a temp dir.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_playswitches_"))

from PySide6.QtWidgets import QApplication

from planner.playing.play_sets import PlayValues
from tests.qt_test_support import reap_widget, stub_window_startup


class SoundTabTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _dlg(self, settings):
        from gui.dialogs.settings_dialog import SettingsDialog
        dlg = SettingsDialog(settings)
        self.addCleanup(reap_widget, dlg)
        return dlg

    # ===== Acceptance criteria =====

    def test_the_three_switches_are_saved_from_the_sound_tab(self):
        dlg = self._dlg({})
        dlg.loudness_chk.setChecked(False)
        dlg.dblclick_plays_chk.setChecked(True)
        dlg.remember_chk.setChecked(True)
        vals = dlg.values()
        self.assertIs(vals["loudness_eq"], False)
        self.assertIs(vals["dblclick_plays"], True)
        self.assertIs(vals["remember_pos"], True)

    def test_a_stored_choice_is_shown(self):
        dlg = self._dlg({"loudness_eq": False, "dblclick_plays": True,
                         "remember_pos": True})
        self.assertFalse(dlg.loudness_chk.isChecked())
        self.assertTrue(dlg.dblclick_plays_chk.isChecked())
        self.assertTrue(dlg.remember_chk.isChecked())

    def test_the_target_is_hidden_while_equalize_is_off(self):
        """Marcel, 2026-12-12: "only show volume level if equlaize volume is
        ticked". Greying it out was the first try."""
        dlg = self._dlg({"loudness_eq": False})
        self.assertTrue(dlg.loudness_target_combo.isHidden())
        self.assertTrue(dlg.loudness_target_lbl.isHidden())

    def test_the_target_follows_the_switch(self):
        dlg = self._dlg({"loudness_eq": True})
        self.assertFalse(dlg.loudness_target_combo.isHidden())
        dlg.loudness_chk.setChecked(False)
        self.assertTrue(dlg.loudness_target_combo.isHidden())
        dlg.loudness_chk.setChecked(True)
        self.assertFalse(dlg.loudness_target_combo.isHidden())
        self.assertFalse(dlg.loudness_target_lbl.isHidden())

    # ===== Core behavior =====

    def test_a_hidden_target_is_still_saved(self):
        dlg = self._dlg({"loudness_eq": False, "loudness_target": -16})
        self.assertEqual(dlg.values()["loudness_target"], -16)

    def test_a_fresh_install_equalizes_cues_and_forgets(self):
        """Equalized levels, a double-click that only cues (a heat starts on
        ⏯), and no picking up in the middle of a title until asked."""
        vals = self._dlg({}).values()
        self.assertIs(vals["loudness_eq"], True)
        self.assertIs(vals["dblclick_plays"], False)
        self.assertIs(vals["remember_pos"], False)

    def test_the_equalize_label_leaves_the_norm_to_its_tooltip(self):
        dlg = self._dlg({})
        self.assertNotIn("R128", dlg.loudness_chk.text())
        self.assertIn("R128", dlg.loudness_chk.toolTip())

    def test_the_double_click_tooltip_no_longer_speaks_of_play_sets(self):
        self.assertNotIn("play set", self._dlg({}).dblclick_plays_chk.toolTip())


class OldListTest(unittest.TestCase):

    # ===== Core behavior =====

    def test_a_list_saved_with_the_old_values_drops_them(self):
        """A deck saved before 2026-12-11 still carries both: kept, they would
        make the panel's `PlaySet(**vals)` fail on the unknown key."""
        vals = PlayValues({"secs": 90, "advance": False, "pause_off": True,
                           "loudness": False, "dblclick": True})
        self.assertNotIn("loudness", vals.as_dict())
        self.assertNotIn("dblclick", vals.as_dict())
        self.assertEqual(vals["secs"], 90)


class WindowTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_playswitches_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(
            cls, {"app_mode": "both", "remember_pos": True})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)

    # ===== Acceptance criteria =====

    def test_the_panel_has_none_of_the_three_switches(self):
        panel = self.win.desks[0].play_panel
        for name in ("loudness_check", "dblclick_check", "remember_check"):
            self.assertFalse(hasattr(panel, name), name)
        self.assertNotIn("loudness", panel.play_set())
        self.assertNotIn("dblclick", panel.play_set())

    # ===== Core behavior =====

    def test_switching_remember_off_in_settings_drops_the_marks(self):
        self.win.resume.note(Path("a.mp3"), 60_000, 180_000)
        self.assertIsNotNone(self.win.resume.get(Path("a.mp3")))
        self._save_settings({"remember_pos": False})
        self.assertIsNone(self.win.resume.get(Path("a.mp3")))

    def test_the_equalize_setting_is_what_playback_asks(self):
        self._save_settings({"loudness_eq": False})
        self.assertFalse(self.win._loudness_eq())
        self._save_settings({"loudness_eq": True})
        self.assertTrue(self.win._loudness_eq())

    def test_a_panel_save_does_not_overwrite_them(self):
        self.win._settings.update(loudness_eq=False, dblclick_plays=True)
        self.win.desks[0]._save_play_settings()
        self.assertIs(self.win._settings["loudness_eq"], False)
        self.assertIs(self.win._settings["dblclick_plays"], True)

    def _save_settings(self, change):
        """⚙ Settings opened, `change` made, Save pressed."""
        from PySide6.QtWidgets import QDialog
        given = dict(self.win._settings)

        class Dlg:
            def __init__(self, *_a, **_k):
                pass

            def exec(self):
                return QDialog.DialogCode.Accepted

            def values(self):
                return {**given, **change}

            def running_look_touched(self):
                return False

            def deleteLater(self):
                pass

        with mock.patch("gui.window.main_global.SettingsDialog", Dlg), \
                mock.patch("gui.window.main_global.save_settings_now"):
            self.win._open_settings()


if __name__ == "__main__":
    unittest.main()
