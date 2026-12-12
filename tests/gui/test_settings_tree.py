"""⚙ Settings › 🌳 the list on the left: one row per tab, no sections.

Run:  py -m unittest tests.gui.test_settings_tree -v
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_settings_tree_"))

from PySide6.QtWidgets import QApplication

from gui.dialogs.settings_dialog import SettingsDialog
from tests.qt_test_support import reap_widget


class SettingsTreeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, settings=None):
        dlg = SettingsDialog(settings or {"app_mode": "both"}, None)
        self.addCleanup(reap_widget, dlg)
        dlg.show()
        self.app.processEvents()
        return dlg

    def tab_item(self, dlg, label):
        tree = dlg.tree
        return next(tree.topLevelItem(n) for n in range(tree.topLevelItemCount())
                    if label in tree.topLevelItem(n).text(0))

    def tab_names(self, dlg):
        return [dlg.tree.topLevelItem(n).text(0)
                for n in range(dlg.tree.topLevelItemCount())]

    # ===== Acceptance criteria =====
    def test_the_tabs_are_a_tree_and_the_tab_bar_is_gone(self):
        dlg = self.dialog()
        self.assertFalse(dlg.tabs.tabBar().isVisibleTo(dlg))
        self.assertEqual(self.tab_names(dlg),
                         [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())])

    def test_picking_a_tab_opens_it(self):
        dlg = self.dialog()
        dlg.tree.setCurrentItem(self.tab_item(dlg, "Player"))
        self.assertIn("Player", dlg.tabs.tabText(dlg.tabs.currentIndex()))

    def test_a_tab_has_no_sections_below_it(self):
        dlg = self.dialog()
        self.assertTrue(all(item.childCount() == 0 for item in dlg.tree.items()))

    # ===== Core behavior =====
    def test_a_tab_the_app_mode_hides_leaves_the_tree(self):
        dlg = self.dialog({"app_mode": "player"})
        self.assertFalse(any("Checks" in name for name in self.tab_names(dlg)))
        dlg.app_mode_combo.setCurrentIndex(dlg.app_mode_combo.findData("both"))
        self.assertTrue(any("Checks" in name for name in self.tab_names(dlg)))

    def test_opening_a_tab_by_code_moves_the_tree_along(self):
        dlg = self.dialog()
        sound = next(i for i in range(dlg.tabs.count()) if "Sound" in dlg.tabs.tabText(i))
        dlg.tabs.setCurrentIndex(sound)
        self.assertIs(dlg.tree.currentItem(), self.tab_item(dlg, "Sound"))


if __name__ == "__main__":
    unittest.main()
