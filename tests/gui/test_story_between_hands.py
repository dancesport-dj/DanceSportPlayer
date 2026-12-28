#!/usr/bin/env python3
"""User stories: the DJ has a hand in it while the evening runs by itself.

Run:  py -m unittest tests.gui.test_story_between_hands -v

On a real MainWindow (see tests/gui/story_support.py):

- ⏹ the stop at ten and 🌙 the closing song come although another list was
  clicked in the meantime;
- the next competition is built in the second list under the last title;
- ⏯ in the ⏸ pause starts the next title, once;
- 📱 the phone's 🔈 and ⏭ in the pause, with another list on the desk's panel;
- the next title is deleted, moved or re-rolled while the pause counts down.
"""

import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog

from planner.generate.warmup import warmup_swap_partner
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
    def test_an_undo_in_the_pause_puts_the_old_title_next(self):
        """As a DJ I had another title drawn for the next dance and take that
        back while the pause counts down: the pause goes on, into the title
        I have put back."""
        with self.clicking():
            first, second = self.open_evening()[:2]
            table = self.win._deckset.table
            old = Path(self.entry_at(second).path)
            table._regen(second)
            self.until(lambda: Path(self.entry_at(second).path) != old, "no other title drawn")
            self.pause_after(first)
            settle(300)
            self.win._undo()
            self.assertEqual(Path(self.entry_at(second).path), old, "nothing was undone")
            self.assertGreater(self.pause_left(), 0, "the undo ended the pause")
            self.run_the_pause_out()
            self.until(lambda: self.on_air() == old, "the title put back did not come")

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

    def next_and_its_partner(self, panel):
        """The party list in the pause before its second title: that row, and
        the row ↺ would trade it with."""
        self.click(self.win.mode_play_btn)
        rows = self.song_rows(panel)
        self.party_pause_after(panel, rows[0])
        at = warmup_swap_partner(panel.row_meta.entries(), 1)
        self.assertIsNotNone(at, "no other title of that dance")
        return rows[1], rows[at]

    @needs_audio_device
    def test_another_title_asked_for_in_the_pause_is_what_comes(self):
        """As a DJ I do not like the next title of the party list and press ↺ on
        it in the pause: the one that took its place comes, not the rejected
        one from further down the list."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row, partner = self.next_and_its_partner(panel)
            asked_for = Path(self.entry_at(partner, panel).path)
            panel._regen(row)
            self.until(lambda: Path(self.entry_at(row, panel).path) == asked_for,
                       "↺ traded nothing")
            self.assertGreater(self.pause_left(), 0, "↺ ended the pause")
            self.run_the_pause_out()
            self.until(lambda: self.on_air() == asked_for, "the rejected title came")
            self.assertEqual(panel.current_play_row, row)

    def the_second_title_waits(self, table):
        """Auto off, the first title of `table` ran out: the second is on the
        card, for ⏯. Its row."""
        row = self.song_rows(table)[1]
        self.title_waits(table, row)
        return row

    def title_waits(self, table, row: int):
        """The title above `row` ran out with ⏭ Auto off: `row` waits for ⏯."""
        self.click(self.win.mode_play_btn)
        if table.advance_get():
            self.click(table.advance_btn)
        above = self.row_above(row, table)
        self.play_row(above, table)
        self.until(lambda: self.on_air() == self.path_at(above, table)
                   and self.desk.player.duration() > 0, "silence")
        self.play_out()
        self.until(lambda: self.desk.cued, "no title waits for ⏯")
        self.assertEqual(self.desk._playback.path, self.path_at(row, table))

    def row_above(self, row: int, table) -> int:
        rows = self.song_rows(table)
        return rows[rows.index(row) - 1]

    def path_at(self, row: int, table) -> Path:
        return Path(self.entry_at(row, table).path)

    def assert_play_starts(self, row: int, table):
        """⏯ on the card starts the title that stands on `row`."""
        settle(400)
        self.assert_play_starts_now(row, table)

    def assert_play_starts_now(self, row: int, table):
        self.card.toggle_play()
        self.until(lambda: self.on_air() is not None, "⏯ started nothing")
        self.assertEqual(self.on_air(), self.path_at(row, table))
        self.assertEqual(table.current_play_row, row)

    @needs_audio_device
    def test_another_party_title_asked_for_before_play_is_what_starts(self):
        """As a DJ without ⏭ Auto I press ↺ on the title that waits for ⏯:
        ⏯ starts the one that took its place."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row = self.the_second_title_waits(panel)
            rejected = self.path_at(row, panel)
            panel._regen(row)
            self.until(lambda: self.path_at(row, panel) != rejected, "↺ traded nothing")
            self.assert_play_starts(row, panel)

    @needs_audio_device
    def test_another_title_asked_for_before_play_is_what_starts(self):
        """The same in a 🏆 list, where ↺ takes a title from the library."""
        with self.clicking():
            self.generate(rounds="1")
            table = self.win._deckset.table
            row = self.the_second_title_waits(table)
            rejected = self.path_at(row, table)
            table._regen(row)
            self.until(lambda: self.path_at(row, table) != rejected, "↺ changed nothing")
            self.assert_play_starts(row, table)

    def the_closing_song_plays(self, table, before: int | None = None):
        """⏹ after this title, with a 🌙 closing song: that one is on air, and
        the title on row `before` of `table`, else the second one, waits behind
        it. Its row."""
        closing = sorted(Path(self.settings["library_dir"]).rglob("*.mp3"))[-1]
        self.click(self.win.mode_play_btn)
        second = self.song_rows(table)[1] if before is None else before
        first = self.row_above(second, table)
        self.click_cell(table, first, COL_TITLE)
        if not table.advance_get():
            self.click(table.advance_btn)
        self.play_row(first, table)
        self.until(lambda: self.on_air() == self.path_at(first, table)
                   and self.desk.player.duration() > 0, "silence")
        self.panel._set_closing_song(str(closing))
        self.stop_rule("this")
        self.play_out()
        self.until(lambda: self.on_air() == closing, "the closing song did not follow")
        return second

    @needs_audio_device
    def test_another_party_title_asked_for_under_the_closing_song_waits(self):
        with self.clicking() as op:
            panel = self.build_party(op)
            row = self.the_closing_song_plays(panel)
            panel._regen(row)
            settle(400)
            self.play_out()
            self.until(lambda: self.desk.cued, "no title waits for ⏯")
            self.assert_play_starts(row, panel)

    @needs_audio_device
    def test_another_title_asked_for_under_the_closing_song_waits(self):
        with self.clicking():
            self.generate(rounds="1")
            table = self.win._deckset.table
            row = self.the_closing_song_plays(table)
            table._regen(row)
            settle(400)
            self.play_out()
            self.until(lambda: self.desk.cued, "no title waits for ⏯")
            self.assert_play_starts(row, table)

    @needs_audio_device
    def test_the_undo_of_another_title_under_the_closing_song(self):
        """↺ on the title behind the closing song, then Ctrl+Z: the first one
        waits again."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row = self.the_closing_song_plays(panel)
            first_choice = self.path_at(row, panel)
            panel._regen(row)
            settle(400)
            self.assertNotEqual(self.path_at(row, panel), first_choice)
            self.win._undo()
            settle(400)
            self.play_out()
            self.until(lambda: self.desk.cued, "no title waits for ⏯")
            self.assertEqual(self.desk._playback.path, first_choice)
            self.assert_play_starts(row, panel)

    def assert_the_steps_keep_the_slot(self, table):
        """↺ on the waiting title, Ctrl+Z, Ctrl+Y: the card holds what stands
        in the slot each time, and ⏯ starts it."""
        row = self.the_second_title_waits(table)
        for step, act in (("↺", lambda: table._regen(row)),
                          ("undo", self.win._undo), ("redo", self.win._redo)):
            before = self.path_at(row, table)
            act()
            settle(400)
            self.assertNotEqual(self.path_at(row, table), before, step)
            self.assertTrue(self.desk.cued, step)
            self.assertEqual(self.desk._playback.path, self.path_at(row, table), step)
            self.assertEqual(table.current_play_row, row, step)
        self.assert_play_starts(row, table)

    @needs_audio_device
    def test_the_undo_of_another_party_title_before_play(self):
        with self.clicking() as op:
            self.assert_the_steps_keep_the_slot(self.build_party(op))

    @needs_audio_device
    def test_the_undo_of_another_title_before_play(self):
        with self.clicking():
            self.generate(rounds="1")
            self.assert_the_steps_keep_the_slot(self.win._deckset.table)

    def two_heats(self, table) -> tuple[int, int]:
        """The rows of the first dance after the opening one that has two heats."""
        order = table.row_meta
        rows = self.song_rows(table)
        return next((a, b) for a, b in zip(rows[1:], rows[2:], strict=False)
                    if (order[a].round_name, order[a].d_idx)
                    == (order[b].round_name, order[b].d_idx))

    def trade_heats(self, table, a: int, b: int):
        """↺ on the dance of `a` and `b`, whose picks are each other's title."""
        picks = iter([self.entry_at(b, table), self.entry_at(a, table)])
        meta = table.row_meta[a]
        with mock.patch.object(table, "_pick_another", lambda *_a: next(picks)):
            table._regen_dance(meta.round_name, meta.d_idx, meta.dance)
        settle(400)

    @needs_audio_device
    def test_the_undo_of_a_dance_re_roll_that_traded_two_heats(self):
        """The rejected title still stands in the list, one heat further on:
        the undo cues the slot's title, not that one."""
        with self.clicking():
            self.generate(rounds="2-1")
            table = self.win._deckset.table
            heat, other = self.two_heats(table)
            self.title_waits(table, heat)
            for step, act in (("↺", lambda: self.trade_heats(table, heat, other)),
                              ("undo", self.win._undo), ("redo", self.win._redo)):
                act()
                settle(400)
                self.assertEqual(table.current_play_row, heat, step)
                self.assertEqual(self.desk._playback.path, self.path_at(heat, table), step)
            self.assert_play_starts(heat, table)

    @needs_audio_device
    def test_the_undo_of_traded_heats_under_the_closing_song(self):
        with self.clicking():
            self.generate(rounds="2-1")
            table = self.win._deckset.table
            heat, other = self.two_heats(table)
            self.the_closing_song_plays(table, before=heat)
            self.trade_heats(table, heat, other)
            self.win._undo()
            settle(400)
            self.play_out()
            self.until(lambda: self.desk.cued, "no title waits for ⏯")
            self.assert_play_starts(heat, table)

    @needs_audio_device
    def test_two_undos_under_the_closing_song(self):
        """The first moves the waiting title up a row, the second is over ↺."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row = self.song_rows(panel)[1]
            first_choice = self.path_at(row, panel)
            panel._regen(row)
            settle(400)
            titles = panel.row_meta.entries()
            ids = [m.uid for m in panel.row_meta.songs()]
            panel.reload_warmup([titles[-1], *titles[:-1]], ids=[ids[-1], *ids[:-1]])
            panel.notify_changed()
            settle(400)
            self.the_closing_song_plays(panel, before=self.song_rows(panel)[2])
            for _ in range(2):
                self.win._undo()
                settle(400)
            self.assertEqual(self.path_at(row, panel), first_choice)
            self.play_out()
            self.until(lambda: self.desk.cued, "no title waits for ⏯")
            self.assert_play_starts(row, panel)

    @needs_audio_device
    def test_the_card_names_no_wrong_follower_for_the_title_asked_for(self):
        """The ⏭ line stays empty, as for any title that is only cued."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row = self.the_second_title_waits(panel)
            settle(400)   # past the load limit: the ↺ loads at once
            for step, act in (("↺", lambda: panel._regen(row)), ("undo", self.win._undo)):
                act()
                settle(400)
                self.assertEqual(self.card.full_next, "", step)

    @needs_audio_device
    def test_the_undo_on_another_row_leaves_the_playhead(self):
        """The waiting title's playhead was put somewhere by hand."""
        with self.clicking() as op:
            panel = self.build_party(op)
            self.the_second_title_waits(panel)
            panel._regen(self.song_rows(panel)[4])
            settle(400)
            self.card.moved_by_hand, self.card.hand_ms = True, 1500
            self.desk.player.setPosition(1500)
            settle(300)
            self.assertEqual(self.card.hand_spot(), 1500)
            self.win._undo()
            settle(400)
            self.assertEqual(self.card.hand_spot(), 1500)

    @needs_audio_device
    def test_play_right_after_two_quick_presses_starts_the_last_one(self):
        """The second title still waits behind the load limit."""
        with self.clicking():
            self.generate(rounds="1")
            table = self.win._deckset.table
            row = self.the_second_title_waits(table)
            settle(500)
            for _ in range(2):
                table._regen(row)
                settle(20)
            self.assertIsNotNone(self.desk.pending_load)
            self.assert_play_starts_now(row, table)

    @needs_audio_device
    def test_another_title_asked_for_after_the_round_starts_the_next_one(self):
        """🏁 The round is over, ↺ on the first title of the next one."""
        with self.clicking():
            self.generate(rounds="2-1")
            table = self.win._deckset.table
            first = self.the_round_ends(table)
            self.fresh_title_on(table, first)
            self.assert_play_starts(first, table)

    def the_round_ends(self, table) -> int:
        """🏁 The first round ran out: the row of the next round's first title."""
        self.click(self.win.mode_play_btn)
        order, rows = table.row_meta, self.song_rows(table)
        last, first = next((a, b) for a, b in zip(rows, rows[1:], strict=False)
                           if order[a].round_name != order[b].round_name)
        self.auto(True)
        self.start(last)
        self.play_out()
        self.until(lambda: self.desk._between.round_start is not None, "no round end")
        settle(400)
        return first

    def fresh_title_on(self, table, row: int) -> Path:
        """↺ on `row` brings a title the list does not hold yet."""
        planned = table.row_meta.paths()
        fresh = next(e for e in self.win.library.lib.entries
                     if str(e.path) not in planned)
        with mock.patch.object(table.suggester, "regenerate", lambda *_a, **_k: fresh):
            table._regen(row)
            settle(400)
        self.assertEqual(self.path_at(row, table), fresh.path)
        return fresh.path

    @needs_audio_device
    def test_a_new_title_without_a_file_after_the_round_is_passed_by(self):
        with self.clicking():
            self.generate(rounds="2-1")
            table = self.win._deckset.table
            first = self.the_round_ends(table)
            missing = self.fresh_title_on(table, first)
            with mock.patch.object(type(table), "_foreign_unc",
                                   lambda _t, path: str(path) == str(missing)):
                rows = self.song_rows(table)
                self.assert_play_starts(rows[rows.index(first) + 1], table)

    def move_down_then_undo_a_re_roll_above(self, table, row: int) -> int:
        """The waiting title of `row` is moved by hand, then ↺ on the first
        title of the list is undone. The waiting title's new row."""
        rows = self.song_rows(table)
        moved_to = rows[rows.index(row) + 2]
        waiting = self.path_at(row, table)
        table._swap_song_rows(row, moved_to)
        settle(400)
        self.fresh_title_on(table, rows[0])
        self.win._undo()
        settle(400)
        self.assertEqual(self.path_at(moved_to, table), waiting)
        return moved_to

    @needs_audio_device
    def test_a_title_moved_by_hand_after_the_round_still_comes(self):
        with self.clicking():
            self.generate(rounds="2-1")
            table = self.win._deckset.table
            row = self.move_down_then_undo_a_re_roll_above(
                table, self.the_round_ends(table))
            self.assert_play_starts(row, table)

    @needs_audio_device
    def test_a_title_moved_by_hand_under_the_closing_song_still_comes(self):
        with self.clicking():
            self.generate(rounds="1")
            table = self.win._deckset.table
            row = self.move_down_then_undo_a_re_roll_above(
                table, self.the_closing_song_plays(table))
            self.play_out()
            self.until(lambda: self.desk.cued, "no title waits for ⏯")
            self.assert_play_starts(row, table)

    def delete_then_undo(self, table, row: int):
        """The waiting title of `row` is deleted; Ctrl+Z puts it back."""
        waiting = self.path_at(row, table)
        table.drop_title_rows([row])
        settle(400)
        self.assertNotIn(str(waiting), table.row_meta.paths())
        self.win._undo()
        settle(400)
        self.assertEqual(self.path_at(row, table), waiting)

    def delete_undo_redo_undo(self, table, row: int):
        self.delete_then_undo(table, row)
        self.win._redo()
        settle(400)
        self.undo()

    def re_roll_another(self, table):
        """↺ on the first title of the list that has another one to take."""
        titles = table.row_meta.entries()
        index = next(i for i in range(len(titles))
                     if not table.player_list or warmup_swap_partner(titles, i) is not None)
        row = self.song_rows(table)[index]
        rejected = self.path_at(row, table)
        table._regen(row)
        settle(400)
        self.assertNotEqual(self.path_at(row, table), rejected)

    def delete_re_roll_then_undo_both(self, table, row: int):
        """The waiting title of `row` is deleted, then ↺ on another one;
        Ctrl+Z twice."""
        waiting = self.path_at(row, table)
        table.drop_title_rows([row])
        settle(400)
        self.re_roll_another(table)
        self.win._undo()
        settle(400)
        self.assertNotIn(str(waiting), table.row_meta.paths())
        self.win._undo()
        settle(400)
        self.assertEqual(self.path_at(row, table), waiting)

    def delete_re_roll_twice_then_undo_all(self, table, row: int):
        """Emptied by the deletion, the card shows the list's first title:
        that one is re-rolled, and Ctrl+Z goes back over it."""
        table.drop_title_rows([row])
        settle(400)
        for _ in range(2):
            self.re_roll_another(table)
        for _ in range(3):
            self.win._undo()
            settle(400)

    @needs_audio_device
    def test_a_deleted_title_put_back_under_the_closing_song_comes(self):
        """In a list that keeps the emptied slot, and in one that closes it."""
        with self.clicking() as op:
            self.generate(rounds="1")
            for table in (self.win._deckset.table, self.build_party(op)):
                for steps in (self.delete_then_undo, self.delete_re_roll_then_undo_both):
                    with self.subTest(steps.__name__, party=table is not self.win._deckset.table):
                        row = self.the_closing_song_plays(table)
                        steps(table, row)
                        self.play_out()
                        self.until(lambda: self.desk.cued, "no title waits for ⏯")
                        self.assert_play_starts(row, table)

    @needs_audio_device
    def test_a_deleted_title_put_back_after_the_round_starts_the_next_one(self):
        with self.clicking():
            self.generate(rounds="2-1")
            table = self.win._deckset.table
            for steps in (self.delete_then_undo, self.delete_re_roll_then_undo_both):
                with self.subTest(steps.__name__):
                    first = self.the_round_ends(table)
                    steps(table, first)
                    self.assert_play_starts(first, table)

    @needs_audio_device
    def test_a_deleted_title_under_the_closing_song_stays_away(self):
        """Ctrl+Z only takes back the ↺ after it: nothing else waits instead."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row = self.the_closing_song_plays(panel)
            panel.drop_title_rows([row])
            settle(400)
            self.re_roll_another(panel)
            self.win._undo()
            settle(400)
            self.play_out()
            self.until(lambda: self.on_air() is None, "the closing song never ended")
            settle(400)
            self.assertFalse(self.desk.cued, "another title waits")

    def undo(self, steps: int = 1):
        for _ in range(steps):
            self.win._undo()
            settle(400)

    def delete(self, table, row: int):
        table.drop_title_rows([row])
        settle(400)

    def the_closing_song_ends(self):
        self.play_out()
        self.until(lambda: self.desk.cued or self.on_air() is None,
                   "the closing song never ended")
        settle(400)

    def party_with_a_title_twice(self, op) -> tuple:
        """A 🎉 list whose second title stands again on the last row: the list
        and both rows."""
        panel = self.build_party(op)
        titles, ids = panel.row_meta.entries(), panel.row_meta.song_ids()
        panel.reload_warmup([*titles[:-1], titles[1]], ids=[*ids[:-1], None])
        settle(400)
        rows = self.song_rows(panel)
        self.assertEqual(self.path_at(rows[1], panel), self.path_at(rows[-1], panel))
        return panel, rows[1], rows[-1]

    @needs_audio_device
    def test_a_copy_put_back_does_not_wait_for_the_deleted_title(self):
        """The waiting title and its copy are deleted: the first Ctrl+Z brings
        the copy, and nothing waits; the second one the title, and it waits."""
        with self.clicking() as op:
            for steps in (1, 2):
                with self.subTest(steps=steps):
                    panel, row, copy = self.party_with_a_title_twice(op)
                    self.the_closing_song_plays(panel)
                    self.delete(panel, row)
                    self.delete(panel, self.song_rows(panel)[-1])
                    self.undo(steps)
                    self.the_closing_song_ends()
                    if steps == 1:
                        self.assertFalse(self.desk.cued, "the copy waits")
                    else:
                        self.assert_play_starts(row, panel)

    @needs_audio_device
    def test_a_title_added_late_waits_again_after_its_deletion(self):
        with self.clicking() as op:
            panel = self.build_party(op)
            planned = panel.row_meta.paths()
            late = next(e for e in self.win.library.lib.entries
                        if e.dance and str(e.path) not in planned)
            titles, ids = panel.row_meta.entries(), panel.row_meta.song_ids()
            panel.reload_warmup([titles[0], late, *titles[1:]], ids=[ids[0], None, *ids[1:]])
            settle(400)
            row = next(r for r in self.song_rows(panel)
                       if self.path_at(r, panel) == late.path)
            self.the_closing_song_plays(panel, before=row)
            self.delete_then_undo(panel, row)
            self.the_closing_song_ends()
            self.assert_play_starts(row, panel)

    @needs_audio_device
    def test_a_deletion_undone_and_redone_and_undone_after_the_round(self):
        with self.clicking():
            self.generate(rounds="2-1")
            table = self.win._deckset.table
            first = self.the_round_ends(table)
            self.delete_undo_redo_undo(table, first)
            self.assert_play_starts(first, table)

    @needs_audio_device
    def test_the_emptied_slot_filled_again_and_both_undone(self):
        """↺ on the slot of the deleted title, then Ctrl+Z twice."""
        with self.clicking():
            self.generate(rounds="2-1")
            table = self.win._deckset.table
            for waits in (self.the_round_ends, self.the_closing_song_plays):
                with self.subTest(waits.__name__):
                    row = waits(table)
                    waiting = self.path_at(row, table)
                    self.delete(table, row)
                    self.fresh_title_on(table, row)
                    self.undo(2)
                    self.assertEqual(self.path_at(row, table), waiting)
                    if waits == self.the_closing_song_plays:
                        self.the_closing_song_ends()
                    self.assert_play_starts(row, table)

    @needs_audio_device
    def test_a_deleted_title_put_back_is_on_the_card_again(self):
        """⏭ Auto off: the title on the card is deleted, which empties it."""
        with self.clicking() as op:
            self.generate(rounds="1")
            for table in (self.win._deckset.table, self.build_party(op)):
                for steps in (self.delete_then_undo, self.delete_re_roll_then_undo_both,
                              self.delete_undo_redo_undo,
                              self.delete_re_roll_twice_then_undo_all):
                    with self.subTest(steps.__name__, party=table is not self.win._deckset.table):
                        row = self.song_rows(table)[2]
                        self.title_waits(table, row)
                        settle(400)
                        steps(table, row)
                        self.assertTrue(self.desk.cued, "nothing waits")
                        self.assert_play_starts(row, table)

    @needs_audio_device
    def test_wishlists_that_trade_places_under_the_closing_song(self):
        """The title behind the closing song waits in the list it moved to,
        and after Ctrl+Z in the first one again."""
        with self.clicking():
            one, two = self.win._deckset.wishlists[:2]
            songs = self.win.library.lib.entries
            for undone in (False, True):
                with self.subTest(undone=undone):
                    one.load_wishlist(songs[:3], one.play_cb, self.win.suggester)
                    two.load_wishlist(songs[3:6], two.play_cb, self.win.suggester)
                    self.win._autosave_playlist()
                    settle(400)
                    row = self.the_closing_song_plays(one)
                    waiting = self.path_at(row, one)
                    self.win._swap_wishlists(one, two)
                    settle(400)
                    if undone:
                        self.win._undo()
                        settle(400)
                    now_in = one if undone else two
                    self.assertEqual(self.path_at(row, now_in), waiting)
                    self.play_out()
                    self.until(lambda: self.desk.cued, "no title waits for ⏯")
                    self.assert_play_starts(row, now_in)

    @needs_audio_device
    def test_the_undo_of_another_title_brings_the_first_one_back(self):
        """As a DJ I press ↺ on the next title twice, then Ctrl+Z twice and
        Ctrl+Y once: each time the pause leads into what stands in the slot."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row, _partner = self.next_and_its_partner(panel)

            def assert_the_slot_comes(step: str):
                settle(400)
                self.assertGreater(self.pause_left(), 0, step + " ended the pause")
                self.assertEqual(self.desk._between.pending,
                                 (panel, row, self.entry_at(row, panel).path), step)
            for step, act in (("↺", lambda: panel._regen(row)),
                              ("the second ↺", lambda: panel._regen(row)),
                              ("undo", self.win._undo), ("the second undo", self.win._undo),
                              ("redo", self.win._redo)):
                act()
                assert_the_slot_comes(step)
            asked_for = Path(self.entry_at(row, panel).path)
            self.run_the_pause_out()
            self.until(lambda: self.on_air() == asked_for, "another title came")

    @needs_audio_device
    def test_the_undo_of_a_swap_by_hand_keeps_the_title(self):
        """↺, then the two are swapped by hand and Ctrl+Z: the pause follows
        the title there and back."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row, partner = self.next_and_its_partner(panel)
            panel._reroll_by_swap(row, partner)
            wanted = self.entry_at(row, panel).path
            panel._swap_song_rows(row, partner)
            settle(400)
            self.assertEqual(self.desk._between.pending, (panel, partner, wanted))
            self.win._undo()
            settle(400)
            self.assertEqual(self.desk._between.pending, (panel, row, wanted))

    @needs_audio_device
    def test_the_undo_of_titles_added_above_keeps_the_title(self):
        """As many titles go in above as the two lie apart: the undo leaves the
        rejected one on the row the pause led into."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row, partner = self.next_and_its_partner(panel)
            panel._reroll_by_swap(row, partner)
            wanted = self.entry_at(row, panel).path
            rows = self.song_rows(panel)
            entries = panel.row_meta.entries()
            ids = [m.uid for m in panel.row_meta.songs()]
            apart = rows.index(partner) - rows.index(row)
            panel.reload_warmup([entries[0], *entries[-apart:], *entries[1:]],
                                ids=[ids[0], *[None] * apart, *ids[1:]])
            panel.notify_changed()
            settle(400)
            self.assertEqual(self.desk._between.pending[2], wanted)
            self.win._undo()
            settle(400)
            self.assertEqual(self.desk._between.pending, (panel, row, wanted))

    @needs_audio_device
    def test_the_undo_brings_back_a_rejected_title_that_was_deleted(self):
        """↺, the rejected title is deleted, Ctrl+Z twice in one go."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row, partner = self.next_and_its_partner(panel)
            rejected = self.entry_at(row, panel).path
            panel._reroll_by_swap(row, partner)
            panel.drop_title_rows([partner])
            settle(400)
            self.win._undo()
            self.win._undo()
            settle(400)
            self.assertEqual(self.desk._between.pending, (panel, row, rejected))

    @needs_audio_device
    def test_the_undo_in_the_pause_of_a_title_asked_for_before_it(self):
        """↺ on the next title while the one before still plays, Ctrl+Z in
        the pause."""
        with self.clicking() as op:
            panel = self.build_party(op)
            self.click(self.win.mode_play_btn)
            rows = self.song_rows(panel)
            rejected = self.entry_at(rows[1], panel).path
            partner = rows[warmup_swap_partner(panel.row_meta.entries(), 1)]
            panel._reroll_by_swap(rows[1], partner)
            self.party_pause_after(panel, rows[0])
            self.win._undo()
            settle(400)
            self.assertEqual(self.desk._between.pending, (panel, rows[1], rejected))

    @needs_audio_device
    def test_another_title_of_the_dance_is_not_called_again(self):
        """↺ trades titles of one dance, so the call already given holds."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row, partner = self.next_and_its_partner(panel)
            asked_for = Path(self.entry_at(partner, panel).path)
            self.desk._between.announced = True
            panel._regen(row)
            self.until(lambda: self.desk._between.pending[2] == asked_for,
                       "the pause does not lead into the new title")
            self.assertTrue(self.desk._between.announced, "it is called a second time")

    @needs_audio_device
    def test_a_title_without_a_file_is_passed_by_after_a_trade(self):
        """↺ brings a network title from someone else's list, with no file
        behind it: the pause leads into the one after it, as ever."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row, partner = self.next_and_its_partner(panel)
            foreign = self.entry_at(partner, panel).path
            after = self.song_rows(panel)[2]
            with mock.patch.object(type(panel), "_foreign_unc",
                                   lambda _self, path: path == foreign):
                panel._regen(row)
                settle(400)
                self.assertEqual(self.desk._between.pending[1], after)

    @needs_audio_device
    def test_a_title_moved_by_hand_in_the_pause_still_comes(self):
        """As a DJ I move the next title down the list in the pause: that very
        title still comes, and the list goes on from there."""
        with self.clicking() as op:
            panel = self.build_party(op)
            row, partner = self.next_and_its_partner(panel)
            moved = Path(self.entry_at(row, panel).path)
            panel._swap_song_rows(row, partner)
            self.run_the_pause_out()
            self.until(lambda: self.on_air() == moved, "the moved title did not come")
            self.assertEqual(panel.current_play_row, partner)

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
