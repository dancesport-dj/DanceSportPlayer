"""🖼 〰 Cover art and waveform on the player card, set in ⚙ Settings.

Run:  py -m unittest tests.gui.test_card_display_setting -v

Both were switches on the ▶ Playing panel, but they are set once and left
alone, not switched on the night — so they moved to ⚙ Settings →
🔊 Sound & player, beside the other player rows.
"""
import os
import tempfile
import unittest
from unittest import mock

# Offscreen BEFORE any QApplication exists, and state files into a temp dir.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_carddisplay_"))

from PySide6.QtWidgets import QApplication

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

    def test_both_start_on(self):
        vals = self._dlg({}).values()
        self.assertIs(vals["show_artwork"], True)
        self.assertIs(vals["show_waveform"], True)

    def test_a_stored_choice_is_shown_and_saved(self):
        dlg = self._dlg({"show_artwork": False, "show_waveform": True})
        self.assertFalse(dlg.artwork_chk.isChecked())
        dlg.waveform_chk.setChecked(False)
        self.assertIs(dlg.values()["show_waveform"], False)

    def test_the_waveform_draws_the_average_level_unless_told_otherwise(self):
        self.assertEqual(self._dlg({}).values()["waveform_kind"], "average")
        dlg = self._dlg({"waveform_kind": "peaks"})
        self.assertEqual(dlg.waveform_kind_combo.currentData(), "peaks")
        dlg.waveform_kind_combo.setCurrentIndex(
            dlg.waveform_kind_combo.findData("average"))
        self.assertEqual(dlg.values()["waveform_kind"], "average")

    def test_without_the_waveform_there_is_nothing_to_choose(self):
        dlg = self._dlg({"show_waveform": False})
        self.assertFalse(dlg.waveform_kind_combo.isEnabled())
        dlg.waveform_chk.setChecked(True)
        self.assertTrue(dlg.waveform_kind_combo.isEnabled())


class WindowTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_carddisplay_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(
            cls, {"app_mode": "both", "show_artwork": False,
                  "waveform_kind": "peaks"})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)

    def test_the_panel_has_neither_switch_any_more(self):
        panel = self.win.desks[0].play_panel
        self.assertFalse(hasattr(panel, "artwork_check"))
        self.assertFalse(hasattr(panel, "waveform_check"))

    def test_the_card_starts_as_the_setting_says(self):
        card = self.win.desks[0]._big_player
        self.assertFalse(card.art_on)
        self.assertTrue(card.wave_on)
        self.assertEqual(card.wave.kind, "peaks")

    def test_a_saved_change_reaches_the_card_at_once(self):
        self._save_settings({"show_artwork": True, "show_waveform": False})
        self.assertTrue(self.win.desks[0]._big_player.art_on)
        self.assertFalse(self.win.desks[0]._big_player.wave_on)

    def test_a_saved_waveform_kind_reaches_the_card_at_once(self):
        self._save_settings({"waveform_kind": "average"})
        self.assertEqual(self.win.desks[0]._big_player.wave.kind, "average")

    def test_a_panel_save_does_not_overwrite_it(self):
        self.win._settings["show_waveform"] = False
        self.win.desks[0]._save_play_settings()
        self.assertIs(self.win._settings["show_waveform"], False)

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
