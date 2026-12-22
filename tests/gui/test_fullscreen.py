"""⛶ F11: the planner and the player fill the screen, with a clock at the
bottom right of the status bar while they do.

Run:  py -m unittest tests.gui.test_fullscreen -v

Marcel: "add a full screen mode for the planner and player. in fullscreen
mode we want the current time and date in the bar at the bottm also right
aligned."
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_fullscreen_"))

from PySide6.QtCore import QDate, QDateTime, QTime
from PySide6.QtWidgets import QApplication

from gui.window.main_fullscreen import clock_text
from planner import i18n
from planner.settings_defaults import clock_mode
from tests.qt_test_support import reap_widget, stub_window_startup


class FullscreenTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        # Out of fullscreen before the close saves the layout, else the next
        # test's window comes back fullscreen (cleanups run last-in first).
        self.addCleanup(self.win.set_fullscreen, False)
        self.win.show()

    def test_f11_switches_it_on_and_off(self):
        sc = self.win.fullscreen_sc
        self.assertEqual(sc.key().toString(), "F11")
        sc.activated.emit()
        self.assertTrue(self.win.isFullScreen())
        sc.activated.emit()
        self.assertFalse(self.win.isFullScreen())

    def test_the_clock_shows_only_in_fullscreen_at_the_right(self):
        win = self.win
        self.assertTrue(win.clock.isHidden())
        win.set_fullscreen(True)
        clock = win.clock
        self.assertFalse(clock.isHidden())
        self.assertTrue(win.statusBar().isAncestorOf(clock))
        # Marcel: "make time not bold".
        self.assertFalse(clock.font().bold())
        self.assertNotIn("bold", clock.styleSheet())
        self.assertTrue(win.clock_timer.isActive())
        self.assertIn(QTime.currentTime().toString("HH:mm"), clock.text())
        win.set_fullscreen(False)
        self.assertTrue(clock.isHidden())
        self.assertFalse(win.clock_timer.isActive())

    def test_the_clock_stays_right_of_the_live_badge(self):
        win = self.win
        win.set_fullscreen(True)
        win.remote = mock.Mock()
        win._sync_remote_badge()
        self.app.processEvents()
        self.assertLess(win.remote_badge.geometry().x(), win.clock.geometry().x())

    def test_a_relaunch_in_fullscreen_brings_the_clock_back(self):
        """L22: the last session ended in fullscreen, so restoreGeometry brings
        the window back fullscreen, past set_fullscreen and without the clock."""
        self.win.set_fullscreen(True)
        self.win._save_layout()
        # The layout is part of the settings: the relaunch reads what was saved.
        saved = dict(self.win._settings)
        with mock.patch.object(self.gui, "load_settings", lambda *a, **kw: saved):
            win = self.gui.MainWindow()
        win.loading_dlg.accept()
        self.addCleanup(reap_widget, win)
        win.show()
        self.app.processEvents()
        self.assertTrue(win.isFullScreen())
        self.assertFalse(win.clock.isHidden())
        self.assertTrue(win.clock_timer.isActive())

    def test_the_time_only_setting_drops_the_date(self):
        # Marcel: "and a option in settings to only show 20:45:12 time".
        win = self.win
        win._settings["clock_time_only"] = True
        self.addCleanup(win._settings.pop, "clock_time_only", None)
        win.set_fullscreen(True)
        self.assertRegex(win.clock.text(), r"^\d\d:\d\d:\d\d$")

    def test_the_clock_can_be_switched_off(self):
        # Marcel: "add a new setting to disable the clock in fullscreen
        # completly".
        win = self.win
        win._settings["fullscreen_clock"] = "off"
        self.addCleanup(win._settings.pop, "fullscreen_clock", None)
        win.set_fullscreen(True)
        self.assertTrue(win.isFullScreen())
        self.assertTrue(win.clock.isHidden())

    def test_switched_off_in_settings_it_goes_within_a_tick(self):
        win = self.win
        win.set_fullscreen(True)
        win._settings["fullscreen_clock"] = "off"
        self.addCleanup(win._settings.pop, "fullscreen_clock", None)
        win._tick_clock()
        self.assertTrue(win.clock.isHidden())
        win._settings["fullscreen_clock"] = "time"
        win._tick_clock()
        self.assertFalse(win.clock.isHidden())
        self.assertRegex(win.clock.text(), r"^\d\d:\d\d:\d\d$")

    def test_the_help_menu_offers_it(self):
        texts = [a.text() for a in self.win._help_menu().actions()]
        self.assertIn("⛶  Fullscreen  (F11)", texts)

    def test_the_menu_entry_says_what_it_does_instead_of_a_tick(self):
        # Marcel: "fullscreen option should not have a checkbox but a label change".
        def entry():
            return next(a for a in self.win._help_menu().actions()
                        if "Fullscreen" in a.text())
        self.assertFalse(entry().isCheckable())
        self.win.set_fullscreen(True)
        self.assertEqual(entry().text(), "⛶  Exit Fullscreen  (F11)")
        self.assertFalse(entry().isCheckable())
        entry().trigger()
        self.assertFalse(self.win.isFullScreen())


class ClockTextTest(unittest.TestCase):

    def tearDown(self):
        i18n.set_active(i18n.DEFAULT_LANGUAGE)

    def test_short_date_and_time_with_seconds(self):
        # Marcel: "make the time in fullscreen short like Sat, 10.10.2026 20:45:12".
        when = QDateTime(QDate(2026, 10, 10), QTime(20, 45, 12))
        self.assertEqual(clock_text(when), "Sat, 10.10.2026 20:45:12")
        i18n.set_active("de")        # Qt's "Sa." loses its dot before the comma
        self.assertEqual(clock_text(when), "Sa, 10.10.2026 20:45:12")

    def test_time_only(self):
        when = QDateTime(QDate(2026, 10, 10), QTime(20, 45, 12))
        self.assertEqual(clock_text(when, time_only=True), "20:45:12")


class ClockSettingTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, settings):
        from gui.dialogs.settings_dialog import SettingsDialog
        dlg = SettingsDialog(settings, None)
        self.addCleanup(dlg.deleteLater)
        return dlg

    # ===== Acceptance criteria =====
    def test_three_choices_on_look_date_by_default(self):
        from PySide6.QtWidgets import QTabWidget
        dlg = self.dialog({})
        combo = dlg.fullscreen_clock_combo
        tabs = dlg.findChild(QTabWidget)
        page = next(tabs.widget(i) for i in range(tabs.count())
                    if tabs.tabText(i) == "🎨 Look")
        self.assertTrue(page.isAncestorOf(combo))
        self.assertEqual([combo.itemData(i) for i in range(combo.count())],
                         ["date", "time", "off"])
        self.assertEqual(dlg.values()["fullscreen_clock"], "date")
        combo.setCurrentIndex(combo.findData("off"))
        self.assertEqual(dlg.values()["fullscreen_clock"], "off")

    def test_it_opens_on_the_stored_choice(self):
        dlg = self.dialog({"fullscreen_clock": "off"})
        self.assertEqual(dlg.fullscreen_clock_combo.currentData(), "off")

    # ===== Core behavior =====
    def test_the_old_time_only_tick_opens_on_only_the_time(self):
        dlg = self.dialog({"clock_time_only": True})
        self.assertEqual(dlg.fullscreen_clock_combo.currentData(), "time")


class ClockModeTest(unittest.TestCase):
    """Reading the stored choice, the old time-only tick included."""

    def test_nothing_stored_is_date_and_time(self):
        self.assertEqual(clock_mode({}), "date")

    def test_the_old_tick_reads_as_only_the_time(self):
        self.assertEqual(clock_mode({"clock_time_only": True}), "time")

    def test_the_new_choice_wins_over_the_old_tick(self):
        self.assertEqual(
            clock_mode({"clock_time_only": True, "fullscreen_clock": "off"}), "off")

    def test_an_unknown_value_falls_back(self):
        self.assertEqual(clock_mode({"fullscreen_clock": "huge"}), "date")

if __name__ == "__main__":
    unittest.main()
