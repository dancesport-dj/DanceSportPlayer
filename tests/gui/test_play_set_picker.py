"""⚙ Settings › 🎛 Playsets: the 🏆, 🎉 and 🏃 sets share one place, a tab
each, instead of three boxes repeating the same rows (Marcel, 2026-12-12:
"do P2"). A set with a value off its default shows its tab in blue.

Run:  py -m unittest tests.gui.test_play_set_picker -v
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_play_set_picker_"))

from PySide6.QtWidgets import QApplication

from gui.dialogs.default_marks import ChangedMarks
from gui.dialogs.settings_dialog import SettingsDialog
from shared.appearance import theme
from tests.qt_test_support import reap_widget


def tab_is_blue(dlg, index) -> bool:
    ink = theme.qcolor(ChangedMarks.CHANGED_INK, "ink")
    return dlg.set_tabs.tabBar().tabTextColor(index) == ink


class PlaySetPickerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, settings=None):
        dlg = SettingsDialog(settings or {"app_mode": "both"}, None)
        self.addCleanup(reap_widget, dlg)
        return dlg

    # ===== Acceptance criteria =====
    def test_each_set_is_a_tab_of_one_picker(self):
        dlg = self.dialog()
        self.assertEqual(dlg.set_tabs.count(), 3)
        for index, w in enumerate(dlg.set_widgets.values()):
            with self.subTest(index=index):
                self.assertTrue(dlg.set_tabs.widget(index).isAncestorOf(w["length"]))

    def test_a_set_off_its_default_shows_its_tab_blue(self):
        dlg = self.dialog()
        fade = dlg.set_widgets["party"]["fade"]
        self.assertFalse(any(tab_is_blue(dlg, i) for i in range(3)))
        fade.stepBy(1)
        self.assertTrue(tab_is_blue(dlg, 1))
        self.assertFalse(tab_is_blue(dlg, 0))
        fade.stepBy(-1)
        self.assertFalse(tab_is_blue(dlg, 1))

    def test_a_search_match_on_another_set_opens_that_set(self):
        dlg = self.dialog()
        dlg.show()
        dlg.search.field.setText("hold each dance to its top tempo")
        self.app.processEvents()
        self.assertEqual(dlg.set_tabs.currentIndex(), 1)

    # ===== Core behavior =====
    def test_a_stored_change_opens_with_its_tab_blue(self):
        dlg = self.dialog({"app_mode": "both", "training_set": {"pause_secs": 40}})
        self.assertTrue(tab_is_blue(dlg, 2))

    def test_reset_takes_the_blue_off_the_tabs(self):
        dlg = self.dialog({"app_mode": "both", "training_set": {"pause_secs": 40}})
        dlg._confirm_reset = lambda: True
        dlg._reset_play_sets()
        self.assertFalse(any(tab_is_blue(dlg, i) for i in range(3)))


if __name__ == "__main__":
    unittest.main()
