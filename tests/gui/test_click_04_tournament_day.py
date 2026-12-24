#!/usr/bin/env python3
"""Click-through, chapter 04: Tournament day.

Run:  py -m unittest tests.gui.test_click_04_tournament_day -v

The operator's paths through the manual, clicked in order on a real
MainWindow (see tests/gui/monkey_support.py):

    docs/manual-planner/04-tournament-day.md
"""

import unittest
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QDialogButtonBox,
    QFileDialog,
    QInputDialog,
    QMessageBox,
    QPushButton,
    QTabBar,
)

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.monkey_support import ClickThrough, Operator


class TournamentDayClickTest(ClickThrough):
    """04 Tournament day."""

    def plan_day(self, op: Operator, patterns: list[str]) -> list[list[str]]:
        """📅 Day plan with one competition per round pattern (Latin S, as the
        panel stands); returns the titles of each day deck it filled."""
        def fill(dlg):
            add = next(b for b in dlg.findChildren(QPushButton)
                       if b.text().startswith("➕"))
            for _ in patterns[1:]:
                self.click(add)
            for row, pattern in zip(dlg.rows, patterns, strict=True):
                row[4].setText(pattern)
            self.click(dlg.findChild(QDialogButtonBox).button(
                QDialogButtonBox.StandardButton.Ok))
        op.answer(self.titled("📅 Plan tournament day"), fill)
        self.click(self.button("Plan a whole tournament day"))
        days = self.win._deckset.day_decks
        self.assertTrue(self.wait_until(
            lambda: sum(1 for t in days if self.titles(t)) == len(patterns)),
            "the day decks did not fill")
        return [self.titles(t) for t in days if self.titles(t)]

    def test_a_planned_day_repeats_no_title_but_the_paso(self):
        with self.clicking() as op:
            # Three heats of one title per dance, and the library holds three
            # of each: only a shared pool fills them all without a repeat.
            self.plan_day(op, ["1", "1", "1"])
            self.assertEqual(self.win.grid.deck_tabs.currentIndex(), 2,
                             "the 📅 tab is not in front")
            played = [m.entry.title for t in self.win._deckset.day_decks
                      for m in t.row_meta
                      if m and m.entry and m.entry.dance != "PD"]
            self.assertEqual(len(played), 12)
            self.assertEqual(len(set(played)), 12, "a title is played twice that day")

    def test_the_saved_day_comes_back_title_for_title(self):
        with self.clicking() as op:
            day = self.plan_day(op, ["1", "2-1"])
            op.pick("💾  Save all competition M3Us")
            tabs = self.win.grid.deck_tabs.tabBar()
            with mock.patch.object(QFileDialog, "getExistingDirectory",
                                   lambda *_a, **_kw: str(self.out)):
                op._context_menu(tabs, tabs.tabRect(2).center(), "")
                self.assertTrue(self.wait_until(lambda: not op.script), op.script)
            [folder] = self.out.glob("Tournament_day_*")
            saved = sorted(folder.glob("*.m3u*"))
            self.assertEqual(len(saved), 2, [p.name for p in saved])
            back = []
            for path in saved:
                self.clear_all()
                self.win.grid.deck_tabs.setCurrentIndex(0)
                self.import_list(path)
                self.assertTrue(self.wait_until(lambda: self.titles()), path.name)
                back.append(self.titles())
            self.assertEqual(sorted(back), sorted(day))

    def test_practice_builds_a_list_into_the_practice_panel(self):
        with self.clicking() as op:
            op.answer(self.titled("🤸"), lambda dlg: dlg.accept())
            self.click(self.button("Build a practice playlist"))
            panel = self.win._deckset.warmup_table
            self.assertTrue(self.wait_until(lambda: self.song_rows(panel), 10000),
                            "the practice list stayed empty")


class ClearDayAndGroupTabClickTest(ClickThrough):
    """🧹 and ✕ on the 📅 tab, 🧹 on a Group tab: one click empties several
    lists at once, so each asks first, defaulting to No."""

    # The scenario's helper, not its tests: a subclass would run those twice.
    plan_day = TournamentDayClickTest.plan_day

    def answering(self, button):
        """Every Yes/No question answered with `button`; the mock records them."""
        asked = mock.Mock(return_value=button)
        p = mock.patch.object(QMessageBox, "question", asked)
        p.start()
        self.addCleanup(p.stop)
        return asked

    def day_titles(self) -> list[list[str]]:
        return [self.titles(t) for t in self.win._deckset.day_decks]

    def day_tab_shown(self) -> bool:
        return self.win.grid.deck_tabs.isTabVisible(self.win.grid.day_page())

    def day_tab_text(self) -> str:
        return self.win.grid.deck_tabs.tabText(self.win.grid.day_page())

    def close_button(self):
        return self.win.grid.deck_tabs.tabBar().tabButton(
            self.win.grid.day_page(), QTabBar.ButtonPosition.RightSide)

    def clear_button(self):
        return self.win.grid.day_tabs.cornerWidget(Qt.Corner.TopRightCorner)

    def open_tab(self, page: int):
        bar = self.win.grid.deck_tabs.tabBar()
        QTest.mouseClick(bar, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, bar.tabRect(page).center())
        QTest.qWait(5)

    def two_groups_filled(self, op: Operator) -> tuple[list[str], list[str]]:
        """⧉ eight decks, then a draw on deck A (Group A–D) and on deck E
        (Group E–H, focused by a click on its header); their titles."""
        win = self.win
        op.pick("8 playlist")
        self.click(self.button("Click picks 1"))
        self.assertEqual(win._deckset.deck_count, 8)
        self.generate(rounds="1")
        first = self.titles(win._deckset.tableA)
        self.open_tab(win.grid.group_page(True))
        QTest.mouseClick(win.deck(win._deckset.tableE).header, Qt.MouseButton.LeftButton)
        self.assertIs(win._deckset.table, win._deckset.tableE)
        self.generate(rounds="1")
        second = self.titles(win._deckset.tableE)
        self.assertTrue(first and second)
        return first, second

    def group_menu_clear(self, op: Operator, page: int):
        bar = self.win.grid.deck_tabs.tabBar()
        op.pick("🧹  Clear all playlists")
        op._context_menu(bar, bar.tabRect(page).center(), "")
        self.assertTrue(self.wait_until(lambda: not op.script), op.script)

    # ===== Acceptance criteria =====

    def test_clear_on_the_day_tab_empties_every_day_list_and_keeps_the_tab(self):
        with self.clicking() as op:
            self.generate(rounds="1")
            deck = self.titles(self.win._deckset.tableA)
            self.plan_day(op, ["1", "1"])
            self.win._set_day_tab_title("DanceComp 2026")
            asked = self.answering(QMessageBox.StandardButton.Yes)
            self.click(self.clear_button())
            self.assertEqual(asked.call_count, 1)
            self.assertEqual(asked.call_args.args[2], "Clear all 2 day playlists?")
            self.assertEqual(self.day_titles(), [[]] * 8)
            self.assertTrue(self.day_tab_shown(), "🧹 closed the 📅 tab")
            self.assertEqual(self.day_tab_text(), "📅 DanceComp 2026")
            self.assertEqual(self.titles(self.win._deckset.tableA), deck)

    def test_close_on_the_day_tab_empties_the_day_and_retires_the_tab(self):
        with self.clicking() as op:
            self.generate(rounds="1")
            deck = self.titles(self.win._deckset.tableA)
            self.plan_day(op, ["1", "1"])
            self.win._set_day_tab_title("DanceComp 2026")
            asked = self.answering(QMessageBox.StandardButton.Yes)
            self.click(self.close_button())
            self.assertEqual(asked.call_count, 1)
            self.assertEqual(asked.call_args.args[2],
                             "Close the tournament-day view? This clears 2 day playlists.")
            self.assertEqual(self.day_titles(), [[]] * 8)
            self.assertFalse(self.day_tab_shown(), "✕ left the 📅 tab open")
            self.assertEqual(self.day_tab_text(), "📅 Tournament day")
            self.assertEqual(self.titles(self.win._deckset.tableA), deck)

    def test_clear_on_a_group_tab_empties_only_that_page(self):
        with self.clicking() as op:
            self.two_groups_filled(op)
            wish = self.win._deckset.wishlists[0]
            self.drag(self.win._deckset.tableE, self.song_rows(self.win._deckset.tableE)[0], wish)
            parked = self.titles(wish)
            second = self.titles(self.win._deckset.tableE)
            day = self.plan_day(op, ["1"])
            asked = self.answering(QMessageBox.StandardButton.Yes)
            self.group_menu_clear(op, self.win.grid.group_page())
            self.assertEqual(asked.call_count, 1)
            self.assertEqual(asked.call_args.args[2], "Clear the 1 playlist on “Group A–D”?")
            self.assertEqual(self.titles(self.win._deckset.tableA), [])
            self.assertEqual(self.titles(self.win._deckset.tableE), second)
            self.assertEqual([t for t in self.day_titles() if t], day)
            self.assertEqual(self.titles(wish), parked)

    def test_no_to_the_day_clear_removes_nothing(self):
        with self.clicking() as op:
            day = self.plan_day(op, ["1", "1"])
            asked = self.answering(QMessageBox.StandardButton.No)
            self.click(self.clear_button())
            self.assertEqual(asked.call_count, 1)
            self.assertEqual([t for t in self.day_titles() if t], day)
            self.assertTrue(self.day_tab_shown())

    def test_no_to_the_day_close_removes_nothing(self):
        with self.clicking() as op:
            day = self.plan_day(op, ["1", "1"])
            asked = self.answering(QMessageBox.StandardButton.No)
            self.click(self.close_button())
            self.assertEqual(asked.call_count, 1)
            self.assertEqual([t for t in self.day_titles() if t], day)
            self.assertTrue(self.day_tab_shown())

    def test_no_to_the_group_clear_removes_nothing(self):
        with self.clicking() as op:
            first, second = self.two_groups_filled(op)
            asked = self.answering(QMessageBox.StandardButton.No)
            self.group_menu_clear(op, self.win.grid.group_page())
            self.assertEqual(asked.call_count, 1)
            self.assertEqual(self.titles(self.win._deckset.tableA), first)
            self.assertEqual(self.titles(self.win._deckset.tableE), second)

    # ===== Core behavior =====

    def test_every_clear_question_defaults_to_no(self):
        """Enter on the question must not wipe a day."""
        with self.clicking() as op:
            self.plan_day(op, ["1"])
            asked = self.answering(QMessageBox.StandardButton.No)
            self.click(self.clear_button())
            self.click(self.close_button())
            self.assertEqual([c.args[4] for c in asked.call_args_list],
                             [QMessageBox.StandardButton.No] * 2)

    def test_undo_brings_a_cleared_day_back(self):
        with self.clicking() as op:
            day = self.plan_day(op, ["1", "1"])
            self.answering(QMessageBox.StandardButton.Yes)
            self.click(self.clear_button())
            self.assertEqual(self.day_titles(), [[]] * 8)
            self.click(self.win.undo_btn)
            self.assertEqual([t for t in self.day_titles() if t], day)

    def test_a_closed_day_stays_closed_after_a_restart(self):
        with self.clicking() as op:
            self.plan_day(op, ["1"])
            self.answering(QMessageBox.StandardButton.Yes)
            self.click(self.close_button())
        self.restart()
        self.assertEqual(self.day_titles(), [[]] * 8)
        self.assertFalse(self.day_tab_shown())

    def test_a_cleared_day_comes_back_empty_with_its_tab_after_a_restart(self):
        with self.clicking() as op:
            self.plan_day(op, ["1"])
            self.answering(QMessageBox.StandardButton.Yes)
            self.click(self.clear_button())
        self.restart()
        self.assertEqual(self.day_titles(), [[]] * 8)
        self.assertTrue(self.day_tab_shown(), "the kept 📅 tab is gone after a restart")

    # ===== Coverage and null checks =====

    def test_clear_on_an_empty_day_asks_nothing(self):
        with self.clicking():
            with mock.patch.object(QInputDialog, "getText",
                                   lambda *_a, **_kw: ("DanceComp 2026", True)):
                self.win._new_day_tab()
            asked = self.answering(QMessageBox.StandardButton.Yes)
            self.click(self.clear_button())
            asked.assert_not_called()
            self.assertTrue(self.day_tab_shown())

    def test_close_on_an_empty_day_closes_without_asking(self):
        with self.clicking():
            with mock.patch.object(QInputDialog, "getText",
                                   lambda *_a, **_kw: ("DanceComp 2026", True)):
                self.win._new_day_tab()
            asked = self.answering(QMessageBox.StandardButton.Yes)
            self.click(self.close_button())
            asked.assert_not_called()
            self.assertFalse(self.day_tab_shown())

    def test_a_group_clear_names_the_count_of_several_lists(self):
        with self.clicking() as op:
            self.two_groups_filled(op)
            self.open_tab(self.win.grid.group_page())
            self.at_the_keyboard()
            QTest.mouseClick(self.win.deck(self.win._deckset.tableB).header,
                             Qt.MouseButton.LeftButton)
            self.generate(rounds="1")
            asked = self.answering(QMessageBox.StandardButton.No)
            self.group_menu_clear(op, self.win.grid.group_page())
            self.assertEqual(asked.call_args.args[2], "Clear all 2 playlists on “Group A–D”?")


if __name__ == "__main__":
    unittest.main()
