"""🔔 The About dialog's own update check.

Run:  py -m unittest tests.gui.dialogs.test_about_update_check -v

Marcel: "versions check should also be reachable form about dialog".
"""
import os
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_about_update_"))

from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QWidget

from gui.dialogs import about, update_notice
from shared import update_check


class AboutUpdateCheckTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = QWidget()
        self.window._settings = {}
        self.addCleanup(self.window.deleteLater)
        for name, value in (("app_version", "2.1.0"), ("available", True)):
            patcher = mock.patch.object(update_check, name, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(mock.patch.stopall)
        self.saved = mock.patch.object(update_notice, "save_settings").start()
        self.shown = mock.patch.object(update_notice, "show_new_version").start()
        mock.patch.object(about, "app_version", return_value="2.1.0").start()

    def dialog(self):
        dlg = about.about_dialog(self.window, "DanceSport Player")
        self.addCleanup(dlg.deleteLater)
        return (dlg, dlg.findChild(QPushButton, "aboutUpdateBtn"),
                dlg.findChild(QLabel, "aboutUpdateStatus"))

    def click_and_wait(self, button, status):
        button.click()
        end = time.monotonic() + 3
        while not button.isEnabled() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        return status.text()

    # ===== Acceptance criteria =====

    def test_a_newer_release_is_announced_from_about(self):
        page = "https://github.com/dancesport-dj/DanceSportPlayer/releases/tag/v2.2.0"
        with mock.patch.object(update_check, "latest_release",
                               return_value=("2.2.0", page)):
            dlg, button, status = self.dialog()
            text = self.click_and_wait(button, status)
        self.assertIn("2.2.0", text)
        self.shown.assert_called_once_with(dlg, "2.2.0", page)
        self.assertEqual(self.window._settings[update_check.SEEN_SETTING], "2.2.0")

    def test_the_check_runs_even_when_the_start_check_is_off(self):
        # The click is the user's own question: the opt-in and an earlier
        # announcement of the same version do not hold it back.
        self.window._settings = {update_check.SETTING: False,
                                 update_check.SEEN_SETTING: "2.2.0"}
        with mock.patch.object(update_check, "latest_release",
                               return_value=("2.2.0", "https://x")):
            _, button, status = self.dialog()
            self.click_and_wait(button, status)
        self.shown.assert_called_once()

    # ===== Core behavior =====

    def test_the_same_version_says_up_to_date(self):
        with mock.patch.object(update_check, "latest_release",
                               return_value=("2.1.0", "https://x")):
            _, button, status = self.dialog()
            text = self.click_and_wait(button, status)
        self.assertIn("latest version", text)
        self.shown.assert_not_called()
        self.saved.assert_not_called()

    def test_github_out_of_reach_says_so(self):
        with mock.patch.object(update_check, "latest_release", return_value=None):
            _, button, status = self.dialog()
            text = self.click_and_wait(button, status)
        self.assertIn("GitHub", text)
        self.shown.assert_not_called()

    def test_a_build_that_cannot_check_greys_the_button(self):
        with mock.patch.object(update_check, "available", return_value=False):
            _, button, _ = self.dialog()
        self.assertFalse(button.isEnabled())
        self.assertTrue(button.toolTip())


if __name__ == "__main__":
    unittest.main()
