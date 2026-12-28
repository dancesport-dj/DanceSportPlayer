#!/usr/bin/env python3
"""User stories: the evening is broken off, and goes on.

Run:  py -m unittest tests.gui.test_story_interrupted -v

On a real MainWindow (see tests/gui/story_support.py):

- 🆘 the app dies in the middle of a round: the next start offers the title,
  the titles already danced and the ⏹ stop time;
- 💤 the laptop sleeps in a title and in a pause: the evening goes on where it
  stood;
- 🛑 is pressed so late that the title runs out under the fade: the hall stays
  silent, and the next title waits for ⏯;
- 🗑 with played titles leaving the list and a guest's wish in it, a restart
  brings back exactly what was still to come.
"""

import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from PySide6.QtWidgets import QMessageBox

from player.window import main_play_tick
from tests.gui.monkey_support import needs_audio_device, settle

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.story_support import StoryDesk


class InterruptedStoryTest(StoryDesk):
    """What was set and danced before the break still holds after it."""

    @contextmanager
    def a_clock_that_can_jump(self):
        """The PC's clock, and a call that lets the PC sleep for some seconds:
        the clock has moved on, and nothing else has."""
        real, slept = time.monotonic, [0.0]

        def sleep(secs: float):
            stood = self.desk.player.position()
            with mock.patch.object(self.desk.player, "position", lambda: stood):
                self.desk._on_play_tick()
                slept[0] += secs
                self.desk._on_play_tick()
        with mock.patch.object(time, "monotonic", lambda: real() + slept[0]):
            yield sleep

    # ===== Acceptance criteria =====

    @needs_audio_device
    def test_the_title_goes_on_after_the_laptop_slept(self):
        """As a DJ I close the lid by mistake, twice in the same title: each
        time the title goes on where it stood, with no word of a fault."""
        with self.clicking(), self.a_clock_that_can_jump() as sleep, \
                mock.patch.object(main_play_tick, "show_toast") as toast:
            row = self.open_evening()[0]
            self.auto(True)
            self.start(row)
            self.play_to(20)
            for _ in range(2):
                sleep(3600)
                self.heard(row)
                self.assertGreaterEqual(self.desk.player.position(), 19_000)
            toast.assert_not_called()

    def held_over_the_end(self, row: int):
        """🛑 two seconds before the title's end, and the title runs out."""
        self.start(row)
        self.play_out(2.0)
        self.card.panicRequested.emit()
        self.until(lambda: self.on_air() is None, "the title goes on")

    def assert_waits(self, row: int):
        """Nothing plays, for longer than a pause of one second would take;
        ⏯ then starts the title in that row."""
        settle(2500)
        self.assertIsNone(self.on_air(), "a title started under the hold")
        self.assertIn("🛑", self.panel.countdown_text)
        self.card.toggle_play()
        self.heard(row)

    @needs_audio_device
    def test_a_hold_in_the_last_seconds_starts_no_other_title(self):
        """As a DJ I press 🛑 for an accident on the floor, two seconds before
        the title ends: the hall stays silent, and ⏯ plays the next title."""
        with self.clicking():
            first, second = self.open_evening()[:2]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.held_over_the_end(first)
            self.assert_waits(second)

    @needs_audio_device
    def test_a_hold_in_the_last_seconds_starts_no_pause(self):
        """The same with a pause between the titles: it would run out into the
        next title while the hall is dealing with the accident."""
        with self.clicking():
            first, second = self.open_evening()[:2]
            self.auto(True)
            self.switch(self.panel.pause_check, True)
            self.panel.pause_spin.setValue(1)
            self.held_over_the_end(first)
            self.assert_waits(second)

    @needs_audio_device
    def test_a_hold_over_the_planned_stop_uses_it_up(self):
        """As a DJ I hold the title the music was to stop after: the stop is
        spent, its closing song does not start under the hold, and ⏯ plays
        the next title."""
        closing = sorted(Path(self.settings["library_dir"]).rglob("*.mp3"))[-1]
        with self.clicking(), \
                mock.patch.object(self.desk, "_closing_song_path", lambda: closing):
            first, second = self.open_evening()[:2]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.stop_rule("this")
            self.held_over_the_end(first)
            self.assertIsNone(self.panel.party_stop.kind)
            self.assert_waits(second)

    @needs_audio_device
    def test_a_title_that_ends_before_the_hold_takes_effect_starts_no_other(self):
        """The fade is down, but the player pauses a moment later: the title
        that runs out in between starts nothing either."""
        with self.clicking():
            first, second = self.open_evening()[:2]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.start(first)
            self.play_out(4.0)
            with mock.patch.object(self.desk.player, "pause", lambda: None):
                self.card.panicRequested.emit()
                self.until(lambda: self.desk._playback.panic_held, "the fade never ended")
                self.until(lambda: self.on_air() != Path(self.entry_at(first).path),
                           "the title goes on")
            self.assert_waits(second)

    @needs_audio_device
    def test_a_title_resumed_after_the_hold_ends_as_ever(self):
        """⏯ ends the hold, also on a desk without a cartwall: the title plays
        to its end, and the next one follows."""
        with self.clicking(), mock.patch.object(self.win, "cart_voices", None):
            first, second = self.open_evening()[:2]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.start(first)
            self.play_to(20)
            self.card.panicRequested.emit()
            self.until(lambda: self.on_air() is None, "🛑 did not hold")
            self.card.toggle_play()
            self.heard(first)
            self.play_out(1.0)
            self.heard(second)

    @needs_audio_device
    def test_the_cup_still_leads_from_a_hold_into_the_pause(self):
        """As a DJ I press 🛑, then ⏯ while it fades, then ☕: the pause
        before the next title begins."""
        with self.clicking():
            first = self.open_evening()[0]
            self.auto(True)
            self.switch(self.panel.pause_check, True)
            self.panel.pause_spin.setValue(30)
            self.start(first)
            self.play_to(20)
            self.click(self.card.panic_btn)
            settle(500)
            self.click(self.card.pause_btn)
            self.until(lambda: self.on_air() is None, "⏯ did not pause")
            self.click(self.card.topause_btn)
            self.until(lambda: self.pause_left() > 0, "☕ led to no pause")

    @needs_audio_device
    def test_a_hold_over_the_end_of_a_round_finishes_the_round(self):
        """The last title of a round runs out under the fade: the panel says
        the round is over, and ⏯ starts the next one."""
        with self.clicking():
            rows = self.open_evening()
            table = self.win._deckset.table
            for row in rows[2:]:
                table.row_meta.at(row).round_name = "Final B"
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.held_over_the_end(rows[1])
            settle(1500)
            self.assertIsNone(self.on_air())
            self.assertIn("🏁", self.panel.countdown_text)
            self.card.toggle_play()
            self.heard(rows[2])

    @needs_audio_device
    def test_a_hold_over_the_end_of_the_list_leaves_no_note(self):
        """Nothing follows the last title, so nothing is held for ⏯."""
        self.win._settings["repeat_list"] = False
        with self.clicking():
            last = self.open_evening()[-1]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.held_over_the_end(last)
            settle(1000)
            self.assertIsNone(self.on_air())
            self.assertNotIn("🛑", self.panel.countdown_text)

    @needs_audio_device
    def test_a_hold_in_the_pause_stops_the_countdown(self):
        """As a helper on the floor I press 🛑 on the phone in the pause: the
        next title does not start by itself, it waits for ⏯."""
        with self.clicking():
            first, second = self.open_evening()[:2]
            self.pause_after(first, 2)
            with mock.patch.object(self.desk.announcer, "stop") as silenced:
                self.win._on_remote_command("hold", None)
            silenced.assert_called()   # a call of the next dance goes quiet
            self.assertEqual(self.pause_left(), -1, "the pause counts on")
            self.assert_waits(second)

    @needs_audio_device
    def test_the_pause_goes_on_after_the_laptop_slept(self):
        """As a DJ I close the lid in the pause before the next dance: opened
        again, the pause has the seconds left that it had, and no title starts
        in an empty hall."""
        with self.clicking(), self.a_clock_that_can_jump() as sleep:
            first, second = self.open_evening()[:2]
            self.pause_after(first)
            sleep(3600)
            self.assertIsNone(self.on_air(), "the title started on waking")
            self.assertGreater(self.pause_left(), 20)
            self.run_the_pause_out()
            self.heard(second)

    @needs_audio_device
    def test_removed_titles_stay_away_and_a_wish_stays_after_a_restart(self):
        """As a DJ at a party I let played titles leave the list, a guest's
        wish goes into it, and I restart the PC: the list has what was still
        to come, the wish among it, and nothing of what was danced."""
        with self.clicking() as op, self.servers_on_loopback():
            self.edit_settings(op, lambda dlg: self.tick(dlg.remove_played_chk))
            panel = self.build_party(op)
            self.click(self.win.mode_play_btn)
            danced = [str(self.entry_at(r, panel).path) for r in self.song_rows(panel)[:2]]
            self.play_row(self.song_rows(panel)[0], panel)
            for path in danced:
                self.until(lambda p=path: self.on_air() == Path(p)
                           and self.desk.player.duration() > 0, "silence", 15_000)
                self.play_to(12)
                self.until(lambda p=path: p in panel.played_paths, "never counted as danced")
                self.play_out()
            self.until(lambda: not set(danced) & self.paths(panel), "a danced title stayed")
            self.click(self.card.pause_btn)

            wish = self.a_wish_into(panel)
            to_come = self.titles(panel)
            asked: list[str] = []
            self.answering(op, "▶ Pick up the evening?", "▶  Pick up", asked)
            self.restart()
            self.until(lambda: asked, "nothing was offered")
            panel = self.win._deckset.warmup_table
            self.assertEqual(self.titles(panel), to_come)
            self.assertFalse(set(danced) & self.paths(panel), "a danced title is back")
            row = next(r for r in self.song_rows(panel)
                       if self.entry_at(r, panel).title == wish)
            self.play_row(row, panel)
            self.until(lambda: self.on_air() == Path(self.entry_at(row, panel).path),
                       "the wish is not playing", 15_000)

    def paths(self, table) -> set[str]:
        return {str(self.entry_at(r, table).path) for r in self.song_rows(table)}

    def a_wish_into(self, panel) -> str:
        """📨 with 🎉 on: the first title a guest asks for that finds a place."""
        desk = self.win.guest_desk()
        desk.set_running(True)
        dlg = self.win.open_guest_window()
        self.tick(dlg.auto)
        guest = self.guest_phone("phone-frida")
        there = self.titles(panel)
        for song in guest.json("/api/catalog")[1]["songs"]:
            if song[1] in there:
                continue
            self.assertEqual(guest.call("POST", "/api/request", {"song": song[0]})[0], 204)
            if self.wait_until(lambda s=song: s[1] in self.titles(panel), 2000):
                dlg.close()
                return song[1]
        self.fail("no wish found a place in the party list")

    @needs_audio_device
    def test_the_round_goes_on_after_a_crash(self):
        """As a DJ I lose the app in the second dance, with the stop set to
        ten: one Yes and one ⏯ later the same dance runs, the round goes on by
        itself, and the music still stops at ten."""
        asked: list[str] = []
        with self.clicking() as op:
            first, second, third, fourth = self.open_evening()[:4]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.at_the_clock(21, 30)
            self.stop_rule("time")
            combo = self.panel.stop_time_combo
            combo.beginTyping()
            self.type_into(combo.lineEdit(), "22:00")
            self.start(first)
            self.play_to(12)
            danced = str(self.entry_at(first).path)
            self.until(lambda: danced in self.win._deckset.table.played_paths,
                       "the title never counted as danced")
            self.click(self.button("Next title"))
            self.heard(second)
            self.play_to(5)
            # Not ON_AIR.exists(): the first title's note may still be there.
            path = str(self.entry_at(second).path)
            self.until(lambda: path in (self.desk._playback.on_air or ()),
                       "the title on air is not noted")

            def yes(box):
                asked.append(box.text())
                self.click(box.button(QMessageBox.StandardButton.Yes))
            op.answer(self.titled("Pick up after a crash?"), yes)
            self.at_the_clock(21, 40)
            self.crash()
            self.until(lambda: asked, "nothing was offered")
            self.assertIn(Path(self.entry_at(second).path).stem, asked[0])
            self.assertIn("The 1 titles", asked[0])
            self.assertIn("22:00", asked[0])
            table = self.win._deckset.table
            self.assertIn(danced, table.played_paths, "not grey again")
            self.assertEqual(table.current_play_row, second)
            self.assertIsNone(self.on_air(), "it started by itself")

            self.click(self.card.pause_btn)
            self.heard(second)
            self.assertIn("22:00", self.card.full_next)
            self.play_out()
            self.heard(third)
            self.at_the_clock(22, 0)
            self.play_out()
            self.until(lambda: table.current_play_row == fourth,
                       "the next title is not waiting after the stop")
            self.assertIsNone(self.on_air(), "the music went on after ten")


if __name__ == "__main__":
    unittest.main(verbosity=2)
