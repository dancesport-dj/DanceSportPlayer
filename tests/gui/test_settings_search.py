"""⚙ Settings › 🔎 Find a setting: a field above the tree jumps to the row
whose text matches, on whichever tab, a folded ▸ Advanced included; the
list keeps only the tabs with a match, each with its count; every match is
marked on every tab.

Run:  py -m unittest tests.gui.test_settings_search -v
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_settings_search_"))

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QTabWidget, QWidget

from gui.dialogs.settings_dialog import SettingsDialog
from gui.dialogs.settings_search import CURRENT_CSS, MATCH_CSS
from planner import i18n
from tests.qt_test_support import reap_widget


class SettingsSearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, settings=None):
        dlg = SettingsDialog(settings or {"app_mode": "both"}, None)
        self.addCleanup(reap_widget, dlg)
        dlg.show()
        self.app.processEvents()
        return dlg

    def find(self, dlg, text):
        dlg.search.field.setText(text)
        self.app.processEvents()

    def current_page(self, dlg):
        tabs = dlg.findChild(QTabWidget)
        return tabs.currentWidget()

    def shown_items(self, dlg):
        """The list's visible rows as (tab, count)."""
        return [(item.text(0), item.text(1)) for item in dlg.tree.items()
                if not item.isHidden()]

    # ===== Acceptance criteria =====
    def test_a_match_on_another_tab_opens_that_tab(self):
        dlg = self.dialog()
        self.find(dlg, "release the sound card")
        self.assertTrue(self.current_page(dlg).isAncestorOf(dlg.release_audio_chk))
        self.assertEqual(dlg.search.count.text(), "1 / 1")

    def test_a_match_in_the_folded_advanced_part_unfolds_it(self):
        dlg = self.dialog({"app_mode": "both", "sound_advanced_open": False})
        self.assertFalse(dlg.advanced_btn.isChecked())
        self.find(dlg, "duck and mute")
        self.assertTrue(dlg.advanced_btn.isChecked())
        self.assertTrue(dlg.advanced_box.isVisible())

    def test_every_match_is_marked_on_every_tab(self):
        dlg = self.dialog()
        self.find(dlg, "fade")
        self.assertGreater(len({dlg.tree.tab_of(hit) for hit in dlg.search.hits}), 1)
        self.assertTrue(all(MATCH_CSS in hit.styleSheet() or CURRENT_CSS in hit.styleSheet()
                            for hit in dlg.search.hits))

    def test_the_search_goes_on_after_the_playsets_tab_was_reset(self):
        """↺ Reset builds that tab anew: the search still held the old tab's
        widgets, and raised on Enter and on every search after it (DC5)."""
        dlg = self.dialog()
        self.find(dlg, "crossfade")
        dlg.search._next_hit()
        self.app.processEvents()   # the scroll to the match comes a turn later
        page, count = self.current_page(dlg), dlg.search.count.text()
        dlg._confirm_reset = lambda: True
        dlg.play_sets_reset_btn.click()
        self.assertIs(self.current_page(dlg), page)
        self.assertEqual(dlg.search.count.text(), count)
        self.assertTrue(any(dlg.play_sets_page.isAncestorOf(hit) for hit in dlg.search.hits))
        self.assertEqual([CURRENT_CSS in hit.styleSheet() for hit in dlg.search.hits],
                         [i == dlg.search.at for i in range(len(dlg.search.hits))])
        dlg.search._next_hit()
        self.find(dlg, "")
        self.assertFalse(any(MATCH_CSS in w.styleSheet() or CURRENT_CSS in w.styleSheet()
                             for w in dlg.play_sets_page.findChildren(QWidget)))

    def test_a_fold_hiding_a_match_opens_before_the_match_is_jumped_to(self):
        """🔎 "fade" first jumps to 🔊 Sound; the ▸ Advanced on ▶ Player
        hides matches too, so its marks are there to see on a click."""
        dlg = self.dialog({"app_mode": "both", "sound_advanced_open": False})
        self.find(dlg, "fade")
        self.assertFalse(self.current_page(dlg).isAncestorOf(dlg.advanced_box))
        self.assertTrue(dlg.advanced_btn.isChecked())

    def test_the_list_keeps_only_the_tabs_with_a_match(self):
        dlg = self.dialog()
        self.find(dlg, "fading titles")
        self.assertEqual(self.shown_items(dlg),
                         [(dlg.tabs.tabText(i), "1") for i in range(dlg.tabs.count())
                          if "Player" in dlg.tabs.tabText(i)])

    def test_a_tab_with_matches_opens_on_its_first_one(self):
        dlg = self.dialog({"app_mode": "both", "sound_advanced_open": False})
        self.find(dlg, "duck and mute")
        dlg.tabs.setCurrentIndex(0)
        dlg.advanced_btn.setChecked(False)
        dlg.tree.setCurrentItem(next(item for item in dlg.tree.items()
                                     if not item.isHidden()))
        self.assertTrue(dlg.advanced_btn.isChecked())
        self.assertIn("Player", dlg.tabs.tabText(dlg.tabs.currentIndex()))

    def test_emptying_the_field_brings_every_tab_back(self):
        dlg = self.dialog()
        self.find(dlg, "fade")
        self.find(dlg, "")
        self.assertTrue(all(not item.isHidden() and item.text(1) == ""
                            for item in dlg.tree.items()))

    def test_enter_goes_to_the_next_match_and_does_not_press_ok(self):
        dlg = self.dialog()
        self.find(dlg, "database")
        total = len(dlg.search.hits)
        self.assertGreater(total, 1)
        QTest.keyClick(dlg.search.field, Qt.Key.Key_Return)
        self.assertEqual(dlg.search.count.text(), f"2 / {total}")
        self.assertTrue(dlg.isVisible())
        for _ in range(total - 1):
            QTest.keyClick(dlg.search.field, Qt.Key.Key_Return)
        self.assertEqual(dlg.search.count.text(), f"1 / {total}")

    def test_esc_empties_the_field_and_only_then_closes(self):
        dlg = self.dialog()
        self.find(dlg, "tempo")
        QTest.keyClick(dlg.search.field, Qt.Key.Key_Escape)
        self.assertEqual(dlg.search.field.text(), "")
        self.assertTrue(dlg.isVisible())
        QTest.keyClick(dlg.search.field, Qt.Key.Key_Escape)
        self.assertEqual(dlg.result(), QDialog.DialogCode.Rejected)
        self.assertFalse(dlg.isVisible())

    def test_a_german_dialog_is_searched_in_german(self):
        i18n.set_active("de")
        i18n.install_text_hook()
        self.addCleanup(i18n._restore_text_hook)
        self.addCleanup(i18n.set_active, i18n.DEFAULT_LANGUAGE)
        dlg = self.dialog()
        self.find(dlg, "Systemklänge")
        self.assertTrue(dlg.search.hits)
        self.assertTrue(self.current_page(dlg).isAncestorOf(dlg.mute_sys_chk))

    # ===== Core behavior =====
    def test_a_tab_the_app_mode_hides_is_not_searched(self):
        """A player-only install hides 🎵 Checks: its rows are no match."""
        dlg = self.dialog({"app_mode": "player"})
        self.find(dlg, "noise floor")
        self.assertEqual(dlg.search.hits, [])
        self.assertEqual(dlg.search.count.text(), "No match")

    def test_the_tab_counts_add_up_to_every_match(self):
        dlg = self.dialog()
        self.find(dlg, "fade")
        counts = [int(count) for _, count in self.shown_items(dlg)]
        self.assertEqual(sum(counts), len(dlg.search.hits))
        self.assertTrue(all(count > 0 for count in counts))

    def test_the_next_match_picks_its_tab_in_the_list(self):
        dlg = self.dialog()
        self.find(dlg, "duck and mute")
        self.assertIn("Player", dlg.tree.currentItem().text(0))

    def test_the_current_match_is_marked_stronger_than_the_rest(self):
        dlg = self.dialog()
        self.find(dlg, "database")
        first, second = dlg.search.hits[:2]
        self.assertIn(CURRENT_CSS, first.styleSheet())
        self.assertIn(MATCH_CSS, second.styleSheet())
        QTest.keyClick(dlg.search.field, Qt.Key.Key_Return)
        self.assertIn(MATCH_CSS, first.styleSheet())
        self.assertIn(CURRENT_CSS, second.styleSheet())

    def test_emptying_the_field_gives_every_match_its_own_style_back(self):
        dlg = self.dialog()
        before = dlg.release_audio_chk.styleSheet()
        self.find(dlg, "release the sound card")
        self.find(dlg, "")
        self.assertEqual(dlg.release_audio_chk.styleSheet(), before)

    def test_a_sheet_the_dialog_set_meanwhile_is_kept(self):
        dlg = self.dialog()
        self.find(dlg, "release the sound card")
        dlg.release_audio_chk.setStyleSheet("color:red;")
        self.find(dlg, "")
        self.assertEqual(dlg.release_audio_chk.styleSheet(), "color:red;")

    # ===== Coverage and null checks =====
    def test_one_letter_finds_nothing_yet(self):
        dlg = self.dialog()
        self.find(dlg, "t")
        self.assertEqual(dlg.search.hits, [])
        self.assertEqual(dlg.search.count.text(), "")


if __name__ == "__main__":
    unittest.main()
