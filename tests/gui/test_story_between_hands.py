#!/usr/bin/env python3
"""User stories: the DJ has a hand in it while the evening runs by itself.

Run:  py -m unittest tests.gui.test_story_between_hands -v

On a real MainWindow (see tests/gui/story_support.py):

- ⏹ the stop at ten and 🌙 the closing song come although another list was
  clicked in the meantime;
- the next competition is built in the second list under the last title;
- ⏯ in the ⏸ pause starts the next title, once;
- 📱 the phone's 🔈 and ⏭ in the pause, with another list on the desk's panel;
- the next title is deleted or moved while the pause counts down.
"""

import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog

from shared.columns import COL_TITLE
from shared.remote.remote_server import PIN_HEADER
from tests.gui.monkey_support import needs_audio_device, settle

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.story_support import Phone, StoryDesk


class HandsStoryTest(StoryDesk):
    """The list walks on while the DJ does something else."""

    def look_at_the_wishlist(self):
        """A click into the ⭐ wishlist: the play panel shows its values."""
        wishlist = self.win._deckset.wishlists[0]
        QTest.mouseClick(wishlist.viewport(), Qt.MouseButton.LeftButton)
        self.until(lambda: self.win._panel_list() is wishlist,
                   "the panel does not show the wishlist")
        self.assertFalse(self.panel.auto_advance())

    def party_pause_after(self, panel, row: int):
        """The same in the 🎉 party list."""
        self.click_cell(panel, row, COL_TITLE)
        if not panel.advance_get():
            self.click(panel.advance_btn)
        self.switch(self.panel.pause_check, True)
        self.panel.pause_spin.setValue(30)
        self.play_row(row, panel)
        self.until(lambda: self.on_air() == Path(self.entry_at(row, panel).path), "silence")
        self.click(self.card.topause_btn)
        self.until(lambda: self.pause_left() > 0, "☕ led to no pause")

    # ===== Acceptance criteria =====

    @needs_audio_device
    def test_the_stop_at_ten_comes_while_i_look_at_the_wishlist(self):
        """As a DJ I set the stop to 22:00 with a fade and a closing song, and
        at five to ten I click into the ⭐ wishlist: the title still fades out
        at ten, and the closing song follows."""
        closing = sorted(Path(self.settings["library_dir"]).rglob("*.mp3"))[-1]
        with self.clicking():
            first, second = self.open_evening()[:2]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.at_the_clock(21, 50)
            self.start(first)
            full = self.level()
            self.stop_rule("time")
            combo = self.panel.stop_time_combo
            combo.beginTyping()
            self.type_into(combo.lineEdit(), "22:00")
            mode = self.panel.stop_at_mode_combo
            mode.setCurrentIndex(mode.findData("fade"))
            with mock.patch.object(QFileDialog, "getOpenFileName",
                                   lambda *_a, **_kw: (str(closing), "")):
                self.click(self.button("A closing song that plays", self.panel))

            self.at_the_clock(21, 55)
            self.look_at_the_wishlist()
            self.desk._refresh_next_up()
            self.assertIn("22:00", self.card.full_next)

            self.at_the_clock(22, 0)
            self.until(lambda: self.level() < full / 2, "no fade at ten")
            self.until(lambda: self.on_air() == closing, "the closing song did not follow")
            self.play_out()
            self.until(lambda: self.win._deckset.table.current_play_row == second,
                       "the next title is not waiting after the closing song")
            self.assertIsNone(self.on_air())

    @needs_audio_device
    def test_the_next_competition_is_prepared_under_the_last_title(self):
        """As a DJ I build the next competition in the second list while the
        last title of this one plays: the title plays on, nothing of the new
        list starts by itself, and ▶ there starts it."""
        with self.clicking() as op:
            self.win._settings["repeat_list"] = False
            op.pick("2 playlist")
            self.click(self.button("Click picks"))
            last = self.open_evening()[-1]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.start(last)
            path, token = self.on_air(), self.desk._playback.token

            self.click(self.win.mode_plan_btn)
            other = self.win._deckset.tableB
            self.at_the_keyboard()
            QTest.mouseClick(self.win.deck(other).header, Qt.MouseButton.LeftButton)
            self.click(self.win.cfg.generate_btn)
            self.until(lambda: self.song_rows(other), "the second list stayed empty")
            self.click(self.win.mode_play_btn)
            self.assertEqual(self.on_air(), path)
            self.assertEqual(self.desk._playback.token, token, "the title started over")

            self.play_out()
            self.until(lambda: self.on_air() is None, "the last title never ended")
            settle(500)
            self.assertIsNone(self.on_air(), "the new list started by itself")
            self.assertIsNone(self.desk._between.pending)
            row = self.song_rows(other)[0]
            self.play_row(row, other)
            self.until(lambda: self.on_air() == Path(self.entry_at(row, other).path),
                       "▶ in the new list starts nothing", 15_000)

    @needs_audio_device
    def test_play_in_the_pause_starts_the_next_title_once(self):
        """As a DJ I see the couples ready early and press ⏯ in the pause: the
        next title starts, and it is not started again when the pause would
        have been over."""
        with self.clicking():
            first, second = self.open_evening()[:2]
            self.pause_after(first)
            self.click(self.card.pause_btn)
            self.heard(second)
            self.assertIsNone(self.desk._between.pending, "the pause runs on under the title")
            self.assertEqual(self.win._deckset.table.current_play_row, second)
            token = self.desk._playback.token
            self.run_the_pause_out()
            settle(200)
            self.assertEqual(self.desk._playback.token, token, "the title started again")

    @needs_audio_device
    def test_the_title_after_a_deleted_one_follows_the_pause(self):
        """As a DJ I delete the next title while the pause counts down: the
        one after it follows, the hall does not go silent."""
        with self.clicking():
            first, second, third = self.open_evening()[:3]
            gone = Path(self.entry_at(second).path)
            self.pause_after(first)
            table = self.win._deckset.table
            self.click_cell(table, second, COL_TITLE)
            self.key(Qt.Key.Key_Delete)
            self.assertIsNone(table.row_meta[second].entry, "Del emptied no slot")
            self.assertGreater(self.pause_left(), 0, "the pause ended with the deletion")
            self.run_the_pause_out()
            self.heard(third)
            self.assertNotEqual(self.on_air(), gone)

    @needs_audio_device
    def test_the_phone_in_the_pause_switches_the_list_that_plays(self):
        """As a DJ in the hall I tap 🔈 and then ⏭ on my phone in the pause,
        while the desk shows the ⭐ wishlist: the evening's own list falls
        silent and goes on, the wishlist keeps its values."""
        with self.clicking(), self.servers_on_loopback():
            first, second = self.open_evening()[:2]
            table, wishlist = self.win._deckset.table, self.win._deckset.wishlists[0]
            self.switch(self.panel.announce_check, True)
            self.pause_after(first)
            self.look_at_the_wishlist()
            of_wishlist = dict(self.desk._list_vals(wishlist))
            self.win.set_remote_running(True)
            phone = Phone(self.win.remote.port, {PIN_HEADER: self.win._settings["remote_pin"]})

            def shows(key):
                return phone.json("/api/state")[1][key]

            self.assertEqual((shows("announce"), shows("advance")), (True, True))
            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "announce"})[0], 204)
            self.until(lambda: not shows("announce"), "🔈 on the phone stays lit")
            self.assertFalse(self.desk._list_vals(table)["announce"])
            self.assertEqual(dict(self.desk._list_vals(wishlist)), of_wishlist)

            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "next"})[0], 204)
            self.heard(second)
            self.assertIs(self.win._panel_list(), wishlist, "the desk turned to another list")

    @needs_audio_device
    def test_a_title_taken_out_of_the_party_list_is_passed_by(self):
        """As a DJ I take the next title out of the party list together with
        its slot, which draws the list anew: the one after it follows."""
        with self.clicking() as op:
            panel = self.build_party(op)
            self.click(self.win.mode_play_btn)
            first, second, third = self.song_rows(panel)[:3]
            after = Path(self.entry_at(third, panel).path)
            self.party_pause_after(panel, first)
            rows = panel.rowCount()
            self.click_cell(panel, second, COL_TITLE)
            op.answer(self.titled("Remove"), lambda dlg: self.click(next(
                b for b in dlg.buttons() if "with slot" in b.text())))
            self.key(Qt.Key.Key_Delete, widget=panel)
            self.assertLess(panel.rowCount(), rows, "the row is still there")
            self.assertGreater(self.pause_left(), 0, "the pause ended with the deletion")
            self.run_the_pause_out()
            self.until(lambda: self.on_air() == after, "the title after it did not come")

    @needs_audio_device
    def test_the_last_title_of_a_round_is_deleted_in_the_pause(self):
        """As a DJ I delete the last title of the round in the pause before
        it: the round is over, and ⏯ starts the next one."""
        with self.clicking():
            self.generate(rounds="2-1")
            self.click(self.win.mode_play_btn)
            order = self.win._deckset.table.row_meta
            rows = self.song_rows()
            last = next(a for a, b in zip(rows, rows[1:], strict=False)
                        if order[a].round_name != order[b].round_name)
            at = rows.index(last)
            self.pause_after(rows[at - 1])
            self.click_cell(self.win._deckset.table, last, COL_TITLE)
            self.key(Qt.Key.Key_Delete)
            self.until(lambda: "finished" in self.panel.countdown_text, "the round goes on")
            self.assertIsNone(self.desk._between.pending)
            self.assertIsNone(self.on_air())
            self.click(self.card.pause_btn)
            self.heard(rows[at + 1])

    @needs_audio_device
    def test_the_last_title_of_the_list_is_deleted_in_the_pause(self):
        """As a DJ I delete the very last title in the pause before it:
        nothing starts, and the app says why."""
        with self.clicking():
            rows = self.open_evening()
            self.win._settings["repeat_list"] = False
            self.pause_after(rows[-2])
            self.click_cell(self.win._deckset.table, rows[-1], COL_TITLE)
            self.key(Qt.Key.Key_Delete)
            self.until(lambda: self.desk._between.pending is None, "the pause runs on")
            self.assertIn("removed during the pause", self.win.statusBar().currentMessage())
            settle(200)
            self.assertIsNone(self.on_air())
            self.assertFalse(self.card.flash.isActive(), "the card still blinks")

    @needs_audio_device
    def test_a_title_dragged_away_in_the_pause_still_comes_next(self):
        """As a DJ I drag the next title to another place while the pause
        counts down: it is the one the hall was told, so it still comes."""
        with self.clicking() as op:
            panel = self.build_party(op)
            self.click(self.win.mode_play_btn)
            rows = self.song_rows(panel)
            first, second = rows[:2]
            told = Path(self.entry_at(second, panel).path)
            self.party_pause_after(panel, first)
            self.drag(panel, second, panel, rows[5])
            self.assertNotEqual(Path(self.entry_at(second, panel).path), told, "nothing moved")
            self.run_the_pause_out()
            self.until(lambda: self.on_air() == told, "another title came")


if __name__ == "__main__":
    unittest.main()
