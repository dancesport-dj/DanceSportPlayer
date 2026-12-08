#!/usr/bin/env python3
"""🧒 The ready check's table of tonight's kids' titles.

Marcel 2026-12-06: "the kids round check should have a button open a dialog
which shows a table where we can see which title markes how and context menu
should have the option to show lyrics, also table should have play button".
▶ plays on the 🎧 pre-listen player, never in the hall.

Run:  .venv\\Scripts\\python.exe -m unittest tests.gui.dialogs.test_kid_titles_dialog -v
"""
import os
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from gui.dialogs.kid_titles_dialog import COL_PLAY, COL_TITLE, COL_VERDICT, KidTitle, KidTitlesDialog
from planner.lyrics import kids
from tests.qt_test_support import qapp, reap_widget

RUDE = KidTitle(Path("C:/m/Rude.mp3"), kids.NOT_FOR_KIDS, "🚫", "Kids STD")
MILD = KidTitle(Path("C:/m/Mild.mp3"), kids.MAYBE_NOT, "🟡 ✋", "Kids STD")
NEW = KidTitle(Path("C:/m/New.mp3"), kids.NO_TRANSCRIPT, "", "Kids LAT")
NICE = KidTitle(Path("C:/m/Nice.mp3"), kids.FINE, "✅", "Kids LAT")


class KidTitlesDialogTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def setUp(self):
        self.rows = [NICE, NEW, MILD, RUDE]
        self.playing = None
        self.heard = []
        self.lyrics = []
        self.changed = []

    def dialog(self):
        def prehear(path):
            self.heard.append(path)
            self.playing = path
        dlg = KidTitlesDialog("🧒  Kids' rounds", lambda: list(self.rows),
                              prehear=prehear, prehearing=lambda p: p == self.playing,
                              show_lyrics=self.lyrics.append,
                              changed=lambda: self.changed.append(1))
        self.addCleanup(reap_widget, dlg)
        return dlg

    def titles(self, dlg):
        return [dlg.table.item(r, COL_TITLE).text() for r in range(dlg.table.rowCount())]

    # ===== Acceptance criteria =====
    def test_every_title_shows_how_it_is_marked_worst_first(self):
        dlg = self.dialog()
        self.assertEqual(self.titles(dlg), ["Rude", "Mild", "New", "Nice"])
        self.assertEqual(dlg.table.item(0, COL_VERDICT).text(), "🚫 Not for kids")
        self.assertEqual(dlg.table.item(1, COL_VERDICT).text(), "🟡 ✋ Maybe not for kids")
        self.assertEqual(dlg.table.item(2, COL_VERDICT).text(), "— No transcript")
        self.assertEqual(dlg.table.item(3, COL_VERDICT).text(), "✅ Fine")

    def test_play_pre_listens_the_title_and_turns_into_stop(self):
        dlg = self.dialog()
        button = dlg.table.cellWidget(1, COL_PLAY)
        button.click()
        self.assertEqual(self.heard, [MILD.path])
        self.assertEqual(button.text(), "■")
        button.click()
        self.assertEqual(self.heard, [MILD.path, None])

    def test_the_row_menu_shows_the_lyrics(self):
        dlg = self.dialog()
        menu, actions = dlg.row_menu(0)
        self.addCleanup(menu.deleteLater)
        actions["lyrics"].trigger()
        self.assertEqual(self.lyrics, [RUDE.path])

    def test_the_lyrics_come_first_in_the_row_menu(self):
        """Marcel 2026-12-07: "in the kids table show lyrics should come before
        pre hearing"."""
        dlg = self.dialog()
        menu, actions = dlg.row_menu(0)
        self.addCleanup(menu.deleteLater)
        self.assertEqual(menu.actions(), [actions["lyrics"], actions["listen"]])

    # ===== Core behavior =====
    def test_after_the_lyrics_the_table_reads_the_marks_again(self):
        """A 🚫 or ✅ set in the lyrics dialog shows at once, and the ready
        check's line is graded again."""
        dlg = self.dialog()
        self.rows = [NICE._replace(kind=kids.NOT_FOR_KIDS, mark="🚫 ✋")]
        menu, actions = dlg.row_menu(3)
        self.addCleanup(menu.deleteLater)
        actions["lyrics"].trigger()
        self.assertEqual(dlg.table.rowCount(), 1)
        self.assertEqual(dlg.table.item(0, COL_VERDICT).text(), "🚫 ✋ Not for kids")
        self.assertEqual(self.changed, [1])

    def test_the_row_menu_pre_listens_too(self):
        dlg = self.dialog()
        menu, actions = dlg.row_menu(2)
        self.addCleanup(menu.deleteLater)
        self.assertEqual(actions["listen"].text(), "🎧  Pre-listen")
        actions["listen"].trigger()
        self.assertEqual(self.heard, [NEW.path])

    def test_closing_stops_its_own_pre_listen(self):
        dlg = self.dialog()
        dlg.table.cellWidget(0, COL_PLAY).click()
        dlg.done(0)
        self.assertEqual(self.heard, [RUDE.path, None])

    def test_closing_leaves_another_pre_listen_alone(self):
        self.playing = Path("C:/m/elsewhere.mp3")
        dlg = self.dialog()
        dlg.done(0)
        self.assertEqual(self.heard, [])

    # ===== Coverage and null checks =====
    def test_double_click_shows_the_lyrics(self):
        dlg = self.dialog()
        dlg.table.cellDoubleClicked.emit(0, COL_TITLE)
        self.assertEqual(self.lyrics, [RUDE.path])

    def test_a_row_menu_off_the_rows_offers_nothing(self):
        dlg = self.dialog()
        with mock.patch.object(dlg, "row_menu") as menu:
            dlg._on_menu_at(-1)
        menu.assert_not_called()


if __name__ == "__main__":
    unittest.main()
