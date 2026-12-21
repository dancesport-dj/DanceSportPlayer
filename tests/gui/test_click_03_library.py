#!/usr/bin/env python3
"""Click-through, chapter 03: Library and Tournaments.

Run:  py -m unittest tests.gui.test_click_03_library -v

The operator's paths through the manual, clicked in order on a real
MainWindow (see tests/gui/monkey_support.py):

    docs/manual-planner/03-library-and-tournaments.md
"""

import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QInputDialog, QPushButton

from tests.db_support import use_scratch_db

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.monkey_support import ClickThrough, printable
from tests.qt_test_support import reap_widget


class LibraryClickTest(ClickThrough):
    """03 Library and Tournaments."""

    def lib_paths(self) -> set[str]:
        lib = self.win.lib_browser.table
        return {str(lib.item(r, 0).data(Qt.ItemDataRole.UserRole))
                for r in range(lib.rowCount())}

    def test_the_library_filters_narrow_the_table(self):
        browser = self.win.lib_browser
        lib = browser.table
        combo = browser.dance_combo

        def shows(n: int) -> bool:
            return self.wait_until(lambda: lib.rowCount() == n)
        with self.clicking():
            self.assertEqual(lib.rowCount(), 30, "the library is not all there")
            # 🔍 a title substring: Song 00 … Song 09.
            self.type_into(browser.filter_edit, "Song 0")
            self.assertTrue(shows(10), f"'Song 0' left {lib.rowCount()} rows")
            # …and on top of it all Latin dances: Song 05 … Song 09.
            combo.setCurrentIndex(combo.findData("grp:Latin"))
            self.assertTrue(shows(5), f"Latin left {lib.rowCount()} rows")
            browser.filter_edit.selectAll()
            self.key(Qt.Key.Key_Backspace, widget=browser.filter_edit)
            self.assertTrue(shows(15), f"all Latin is {lib.rowCount()} rows")
            # One dance: the three Cha Chas.
            combo.setCurrentIndex(combo.findData("CC"))
            self.assertTrue(shows(3), f"Cha Cha left {lib.rowCount()} rows")
            self.assertTrue(all("(CC " in Path(p).name for p in self.lib_paths()),
                            sorted(self.lib_paths()))
            combo.setCurrentIndex(0)
            self.assertTrue(shows(30))
            # 🆕 Unplanned hides every title an open deck holds.
            self.generate(rounds="1")
            planned = {str(m.entry.path) for t in self.win._deckset.decks
                       for m in t.row_meta if m and m.entry}
            self.assertTrue(planned)
            self.tick(browser.unplanned_chk)
            self.assertTrue(shows(30 - len(planned)),
                            f"{lib.rowCount()} rows beside {len(planned)} planned")
            self.assertFalse(self.lib_paths() & planned)
            self.tick(browser.unplanned_chk)
            self.assertTrue(shows(30), "unticked, the planned titles stay hidden")

    def test_clear_filters_brings_the_whole_library_back(self):
        """🧹 Clear filters resets the search, the combos, the ticks and the
        ⋯ filters at once (Marcel 2026-12-02: "i also want a clear button for
        the filters in the library"), and the cleared view is what gets saved."""
        from shared.stores import SETTINGS
        browser = self.win.lib_browser
        lib = browser.table
        with self.clicking():
            self.type_into(browser.filter_edit, "Song 0")
            browser.dance_combo.setCurrentIndex(browser.dance_combo.findData("grp:Latin"))
            browser.vocal_combo.setCurrentIndex(browser.vocal_combo.findData("instr"))
            self.tick(browser.class_only_chk)
            self.assertTrue(self.wait_until(lambda: lib.rowCount() < 30),
                            f"the filters left {lib.rowCount()} rows")
            QTest.mouseClick(browser.clear_btn, Qt.MouseButton.LeftButton)
            self.assertTrue(self.wait_until(lambda: lib.rowCount() == 30),
                            f"cleared, the library shows {lib.rowCount()} rows")
            self.assertEqual(browser.filter_edit.text(), "")
            self.assertEqual(browser.dance_combo.currentIndex(), 0)
            self.assertEqual(browser.vocal_combo.currentIndex(), 0)
            self.assertFalse(browser.class_only_chk.isChecked())
            self.assertTrue(self.wait_until(
                lambda: ((SETTINGS.read() or {}).get("library_view") or {})
                .get("text") == "" and SETTINGS.read()["library_view"]["dance"] == ""),
                "the cleared view was never saved")

    def test_the_search_finds_a_title_by_its_album(self):
        """🔍 reads the album tag too: "very ballroom" finds the titles of
        *WRD - Very Ballroom 4*, though no file or folder carries the name
        (Marcel 2026-12-02: "when i search in libary for album … i find
        nothing"). The silent test files have no tags, so two get the album
        a scan would have read."""
        browser = self.win.lib_browser
        lib = browser.table
        tagged = self.win.library.lib.entries[:2]
        for e in tagged:
            self.addCleanup(setattr, e, "tag_album", e.tag_album)
            e.tag_album = "WRD - Very Ballroom 4"
        with self.clicking():
            self.type_into(browser.filter_edit, "very ballroom")
            self.assertTrue(self.wait_until(
                lambda: self.lib_paths() == {str(e.path) for e in tagged}),
                f"'very ballroom' shows {lib.rowCount()} rows")
            browser.filter_edit.selectAll()
            self.key(Qt.Key.Key_Backspace, widget=browser.filter_edit)
            self.assertTrue(self.wait_until(lambda: lib.rowCount() == 30))

    def test_the_library_comes_back_as_it_was_left(self):
        """🔁 The 🔍 text, the dance and the selected title outlive a restart
        (Marcel 2026-12-02: "save in state library filter state and selected
        element"). The next start reads what this one wrote to its settings."""
        from gui.library_columns import LIB_COL_TITLE
        from shared.stores import SETTINGS

        def latin_song_0(browser) -> bool:
            return self.wait_until(lambda: browser.table.rowCount() == 5)
        with self.clicking():
            browser = self.win.lib_browser
            self.type_into(browser.filter_edit, "Song 0")
            browser.dance_combo.setCurrentIndex(browser.dance_combo.findData("grp:Latin"))
            self.assertTrue(latin_song_0(browser), f"{browser.table.rowCount()} rows")
            self.click_cell(browser.table, 2, LIB_COL_TITLE)
            picked = str(browser.row_path(2))
            self.assertTrue(self.wait_until(
                lambda: ((SETTINGS.read() or {}).get("library_view") or {})
                .get("selected") == [picked]), "the view was never saved")
            saved = SETTINGS.read()["library_view"]
        with mock.patch.dict(self.settings, {"library_view": saved}):
            self.restart()
        with self.clicking():
            browser = self.win.lib_browser
            self.assertTrue(latin_song_0(browser), f"{browser.table.rowCount()} rows")
            self.assertEqual(browser.filter_edit.text(), "Song 0")
            self.assertEqual(browser.dance_combo.currentData(), "grp:Latin")
            self.assertTrue(self.wait_until(lambda: [
                str(browser.row_path(i.row()))
                for i in browser.table.selectionModel().selectedRows()] == [picked]),
                "the selected title did not come back")

    def test_ctrl_t_edits_the_tags_of_the_selected_titles(self):
        """Select two library titles, Ctrl+T: the tag editor opens for both,
        as 🏷 Edit tags… in the right-click menu does."""
        from gui.library_columns import LIB_COL_TITLE
        lib = self.win.lib_browser.table
        opened = []
        with self.clicking() as op:
            self.click_cell(lib, 0, LIB_COL_TITLE)
            QTest.mouseClick(lib.viewport(), Qt.MouseButton.LeftButton,
                             Qt.KeyboardModifier.ControlModifier,
                             self.cell_pos(lib, 1, LIB_COL_TITLE))
            op.answer(self.titled("🏷  Tags"), lambda dlg: (opened.append(dlg.windowTitle()),
                                                         dlg.reject()))
            self.key(Qt.Key.Key_T, Qt.KeyboardModifier.ControlModifier, widget=lib)
            self.assertTrue(self.wait_until(lambda: not op.script), op.script)
        self.assertEqual(opened, ["🏷  Tags of 2 tracks"])

    def tree_item(self, tree, text: str):
        """The 🏆 tree row whose text starts with `text`, clicked."""
        view = tree.tree
        items = view.findItems(text, Qt.MatchFlag.MatchStartsWith
                               | Qt.MatchFlag.MatchRecursive)
        self.assertTrue(items, f"no tree row '{printable(text)}'")
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier,
                         view.visualItemRect(items[0]).center())
        QTest.qWait(5)
        return items[0]

    def season_folder(self, tree):
        """📁 a folder "Season" in the 🏆 tree, picked."""
        with mock.patch.object(QInputDialog, "getText",
                               lambda *_a, **_kw: ("Season", True)):
            self.click(self.button("New folder", tree))
        self.tree_item(tree, "📁  Season")

    def saved_deck(self) -> tuple[Path, list[str]]:
        """A one-round deck saved as .m3u, then the decks emptied again."""
        self.generate(rounds="1")
        titles = self.titles()
        known = set(self.saved_files())
        self.click(self.win.cfg.save_btn)
        [saved] = [p for p in self.saved_files() if p not in known]
        self.clear_all()
        self.assertEqual(self.titles(), [])
        return saved, titles

    def test_a_tournament_playlist_is_filed_laid_out_and_loaded(self):
        win, tree = self.win, self.win.tourney_tree
        win.show()
        with self.clicking():
            saved, titles = self.saved_deck()
            win.lib_tabs.setCurrentWidget(tree)
            self.assertEqual(tree.board.tiles, {}, "the tree is not empty")
            # 📁 a folder, then ＋ the playlist into it: one slot.
            self.season_folder(tree)
            with mock.patch.object(QFileDialog, "getOpenFileNames",
                                   lambda *_a, **_kw: ([str(saved)], "")):
                self.click(self.button("Add playlist files", tree))
            self.tree_item(tree, "📁  Season  (1)")
            [tile] = tree.board.tiles.values()
            self.assertTrue(tile.toolTip().startswith(str(saved)), tile.toolTip())
            self.assertTrue(tile.sub_lbl.text().startswith(f"{len(titles)} ♪"),
                            printable(tile.sub_lbl.text()))
            self.assertIn("1 playlist", tree.total_lbl.text())
            self.assertIn(f"{len(titles)} songs", tree.total_lbl.text())
            # A double-click on the slot loads it onto the focused deck.
            QTest.mouseDClick(tile, Qt.MouseButton.LeftButton)
            self.assertTrue(self.wait_until(lambda: self.titles() == titles),
                            f"saved {printable(titles)}\nloaded {printable(self.titles())}")
            # ▤ the tracks view: the playlist is a 🎵 row, its titles the list.
            self.click(tree.view_btn)
            self.assertIs(tree.right.currentWidget(), tree.table)
            self.assertEqual(tree.view_btn.text(), "▦")
            self.tree_item(tree, "🎵  " + saved.stem)
            table = tree.table
            self.assertEqual([table.horizontalHeaderItem(c).text() for c in range(5)],
                             ["▶", "Round", "Dance", "Artist", "Title"])
            self.assertEqual([table.item(r, 4).text() for r in range(table.rowCount())],
                             titles)
            self.assertTrue(all(table.item(r, 2).text()
                                for r in range(table.rowCount())), "a dance is blank")
            self.assertTrue(tree.total_lbl.text().startswith(f"Σ  {len(titles)} songs"),
                            printable(tree.total_lbl.text()))
            # ▦ back to the slots.
            self.click(tree.view_btn)
            self.assertIs(tree.right.currentWidget(), tree.board)
            self.assertEqual(tree.view_btn.text(), "▤")
            # The archive outlives a restart.
            self.restart()
            tree = self.win.tourney_tree
            self.assertEqual(
                [(n["name"], [c.get("m3u") for c in n["children"]]) for n in tree.nodes],
                [("Season", [str(saved)])])

    def test_closed_during_the_first_scan_it_opens_whole_next_time(self):
        # A first start on a big library: the operator closes the window while
        # the scan still reads. The quit must not sit on the scan, nor save
        # the evening's deck away; the next start reads the rest and keeps
        # what was read before the close.
        from gui.workers import LibraryLoader
        from planner.music.library import MusicLibrary
        make = MusicLibrary._make_entry
        cancel = LibraryLoader.cancel
        cold, scanned = [], []
        closing = threading.Event()

        # `scanned` is the loader's reads alone: the deck's restore reads its
        # titles on the GUI thread before the scan starts, and counted as the
        # scan they let the close race a scan that had not begun. The scan
        # holds after its fifth file until the close cancels it.
        def slow(lib, path, scan_cache, *a, **kw):
            if scan_cache.get(path) is None:
                cold.append(path)
                if threading.current_thread() is not threading.main_thread():
                    scanned.append(path)
                    if len(scanned) == 5:
                        closing.wait(10)
            return make(lib, path, scan_cache, *a, **kw)

        def cancel_and_go(loader):
            cancel(loader)
            closing.set()

        files = len(list(Path(self.settings["library_dir"]).rglob("*.mp3")))
        with self.clicking():
            self.generate(rounds="1")
            titles = self.titles()
            self.win.desks[0]._playback.token += 1
            self.win.close()
            reap_widget(self.win)
            # A cache of its own: the class's is full from the earlier starts.
            use_scratch_db(self, self.out / "audio.db")
            with (mock.patch.object(MusicLibrary, "_make_entry", slow),
                  mock.patch.object(LibraryLoader, "cancel", cancel_and_go)):
                win = self.gui.MainWindow()
                self.assertTrue(self.wait_until(lambda: len(scanned) >= 5, 10000),
                                "the scan never started")
                loader = win.library.loader
                t0 = time.monotonic()
                win.close()
                self.assertLess(time.monotonic() - t0, 4, "the quit waited out the scan")
                self.assertFalse(loader.isRunning(), "the scan outlived its window")
                reap_widget(win)
                read_before = len(cold)
                self.assertLess(read_before, files, "the scan finished before the close")
                cold.clear()
                self.win = self.gui.MainWindow()
                self._wait_until_loaded()
            self.assertEqual(len(self.win.library.lib.entries), files)
            self.assertEqual(len(cold), files - read_before,
                             "what was read before the close was read again")
            self.assertEqual(self.titles(), titles, "the deck did not survive the close")

    def test_save_and_add_to_tournaments_files_the_deck_into_the_picked_folder(self):
        win, tree = self.win, self.win.tourney_tree
        win.show()
        target = self.out / "Sonntag Finale.m3u8"
        with self.clicking() as op:
            win.lib_tabs.setCurrentWidget(tree)
            self.season_folder(tree)
            self.generate(rounds="1")
            win.lib_tabs.setCurrentIndex(0)   # 📚 is up; the save brings 🏆 back
            op.pick("🏆  Save and add to Tournaments")
            with mock.patch.object(QFileDialog, "getSaveFileName",
                                   lambda *_a, **_kw: (str(target), "")):
                self.right_click(op, win._deckset.table, self.song_rows()[0])
                self.assertTrue(self.wait_until(lambda: not op.script), op.script)
            self.assertTrue(target.exists(), "nothing was saved")
            self.assertIs(win.lib_tabs.currentWidget(), tree, "🏆 did not come up")
            self.assertEqual([n.get("m3u") for n in tree.nodes[0]["children"]],
                             [str(target)], "not filed in the picked folder")
            [tile] = tree.board.tiles.values()
            self.assertTrue(tile.sub_lbl.text().startswith(f"{len(self.titles())} ♪"),
                            printable(tile.sub_lbl.text()))

    def kid_flag(self, op, row: int, item: str):
        """Right-click library `row`, 📝 Show lyrics…, press `item` in the
        dialog (see give_transcript)."""
        lib = self.win.lib_browser.table
        cell = lib.item(row, 0)
        assert cell is not None
        self.give_transcript(cell.data(Qt.ItemDataRole.UserRole))

        def press(dlg):
            self.click(next(b for b in dlg.findChildren(QPushButton) if b.text() == item))
            dlg.accept()
        op.pick("📝  Show lyrics")
        op.answer(self.titled("📝  Lyrics"), press)
        self.right_click(op, lib, row)
        self.assertTrue(self.wait_until(lambda: not op.script), op.script)

    def test_the_kid_filter_shows_only_what_is_known(self):
        """📝 Show lyrics → 🚫 on one title, ✅ on another; ⋯ Filters → ✅ Fine
        for kids shows the ✅ one alone, 🚫 Not for kids the 🚫 one alone. The
        rest nobody analysed, so neither filter shows it (Marcel 2026-12-01:
        "fine for kids should only show where fine is real measured")."""
        browser = self.win.lib_browser
        lib = browser.table
        combo = browser.kid_combo
        with self.clicking() as op:
            everything = lib.rowCount()
            flagged = str(lib.item(0, 0).data(Qt.ItemDataRole.UserRole))
            cleared = str(lib.item(1, 0).data(Qt.ItemDataRole.UserRole))
            self.kid_flag(op, 0, "🚫  Not for kids")
            self.kid_flag(op, 1, "✅  Fine for kids")
            self.click(browser.more_btn)
            self.assertTrue(combo.isVisible(), "⋯ Filters did not show the kid filter")
            combo.setCurrentIndex(combo.findData("fine"))
            self.assertTrue(self.wait_until(lambda: self.lib_paths() == {cleared}),
                            f"✅ Fine for kids shows {lib.rowCount()} rows")
            self.assertIn("(1)", browser.more_btn.text())
            combo.setCurrentIndex(combo.findData("unsuitable"))
            self.assertTrue(self.wait_until(lambda: self.lib_paths() == {flagged}),
                            f"🚫 Not for kids shows {lib.rowCount()} rows")
            # ↺ hands the title back to the lyrics analysis: its clean
            # transcript is fine for kids.
            self.kid_flag(op, 0, "↺  As the lyrics analysis says")
            self.assertTrue(self.wait_until(lambda: lib.rowCount() == 0),
                            "the cleared title still shows as not for kids")
            combo.set_ticked(())    # the list's first line, 🧒 Kids: all
            self.assertTrue(self.wait_until(lambda: lib.rowCount() == everything))

    def test_the_kids_column_shows_a_flag_set_by_hand(self):
        """Header right-click ▸ tick Kids: the hidden 🧒 column comes up, blank
        where nobody analysed the lyrics; 📝 Show lyrics → 🚫 marks the
        title "🚫 ✋" at once, ↺ gives it the analysis' ✅ again."""
        from gui.library_columns import LIB_COL_KIDS
        lib = self.win.lib_browser.table

        def mark() -> str:
            return lib.item(0, LIB_COL_KIDS).text()
        with self.clicking() as op:
            self.assertTrue(lib.isColumnHidden(LIB_COL_KIDS), "Kids is not hidden at first")
            op.pick("Kids")
            op._context_menu(lib.horizontalHeader(), QPoint(30, 5), "")
            self.assertTrue(self.wait_until(lambda: not op.script), op.script)
            self.assertFalse(lib.isColumnHidden(LIB_COL_KIDS), "the tick did not show Kids")
            self.assertEqual(mark(), "", "an unanalysed title has a mark")
            self.kid_flag(op, 0, "🚫  Not for kids")
            self.assertTrue(self.wait_until(lambda: mark() == "🚫 ✋"), printable(mark()))
            self.kid_flag(op, 0, "↺  As the lyrics analysis says")
            self.assertTrue(self.wait_until(lambda: mark() == "✅"), printable(mark()))

    def header_pick(self, op, caption: str):
        """Header right-click ▸ `caption`, and wait until the menu was worked."""
        op.pick(caption)
        op._context_menu(self.win.lib_browser.table.horizontalHeader(), QPoint(30, 5), "")
        self.assertTrue(self.wait_until(lambda: not op.script), op.script)

    def test_numbers_show_each_title_place_and_outlive_a_restart(self):
        """Header right-click ▸ 🔢 Numbers: the Nb. column comes up in front of
        the rows, and the next start shows it again."""
        from shared.stores import SETTINGS
        with self.clicking() as op:
            self.assertFalse(self.win.lib_browser.numbered(), "numbered at first")
            self.header_pick(op, "🔢")
            self.assertTrue(self.win.lib_browser.numbered(), "the tick showed no numbers")
            self.assertTrue(self.wait_until(
                lambda: (SETTINGS.read() or {}).get("library_numbers") is True),
                "the choice was never saved")
        with mock.patch.dict(self.settings, {"library_numbers": True}):
            self.restart()
        with self.clicking() as op:
            self.assertTrue(self.win.lib_browser.numbered(), "the numbers did not come back")
            self.header_pick(op, "🔢")
            self.assertFalse(self.win.lib_browser.numbered(), "a second tick kept them")

    def test_date_only_drops_the_hour_from_the_dates(self):
        """Header right-click ▸ Date only: Created reads 2026-12-04, not
        2026-12-04 16:05; ticked again, the hour is back."""
        from gui.library_columns import LIB_COL_CREATED
        lib = self.win.lib_browser.table

        def created() -> str:
            return lib.item(0, LIB_COL_CREATED).text()
        with self.clicking() as op:
            self.assertEqual(len(created()), len("2026-12-04 16:05"), created())
            self.header_pick(op, "Date only")
            self.assertEqual(len(created()), len("2026-12-04"), created())
            self.header_pick(op, "Date only")
            self.assertEqual(len(created()), len("2026-12-04 16:05"), created())

    def test_added_last_24_months_hides_older_titles(self):
        """⋯ Filters ▸ 🆕 Last 24 months: a title that came in 25 months ago
        drops out, the fresh ones stay; Added: all brings it back."""
        browser = self.win.lib_browser
        entry = self.win.library.lib.entries[0]
        old = time.time() - 760 * 86400
        with self.clicking(), mock.patch.object(entry, "added", old):
            everything = self.lib_paths()
            self.assertIn(str(entry.path), everything)
            browser.added_combo.setCurrentIndex(browser.added_combo.findData("730"))
            self.assertTrue(self.wait_until(
                lambda: self.lib_paths() == everything - {str(entry.path)}),
                f"{len(self.lib_paths())} of {len(everything)} rows")
            browser.added_combo.setCurrentIndex(browser.added_combo.findData(""))
            self.assertTrue(self.wait_until(lambda: self.lib_paths() == everything),
                            "Added: all did not bring the title back")


if __name__ == "__main__":
    unittest.main()
