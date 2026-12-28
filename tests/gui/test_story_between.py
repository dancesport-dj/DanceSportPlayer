#!/usr/bin/env python3
"""User stories: what happens between two titles of the evening.

Run:  py -m unittest tests.gui.test_story_between -v

On a real MainWindow (see tests/gui/story_support.py):

- ⏸ the pause with its 🎶 music from the cartwall's queue: ☕ starts it, ⏱➕
  makes it longer, 📝 Planning holds it, ⏭ ends it, and the music gives way;
- 🏁 the end of a round stops the list, ⏯ starts the next round;
- 🔁 a list starts again at its end;
- ⏹ the music stops after N titles, or fades out at a time and 🌙 the closing
  song plays.
"""

import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtWidgets import QFileDialog

from planner.dances import Dance
from tests.gui.monkey_support import needs_audio_device

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.story_support import StoryDesk


class BetweenStoryTest(StoryDesk):
    """From the end of one title to the start of the next."""

    # ===== Acceptance criteria =====

    @needs_audio_device
    def test_the_pause_has_its_music_and_goes_by_the_operator(self):
        """As a DJ I let the couples change to the pause music: ☕ ends the
        title early, the queue's 🎶 pad comes up, I add time, look something up
        in 📝 Planning, and ⏭ starts the next title, which the pad gives way to."""
        with self.clicking() as op:
            first, second = self.open_evening()[:2]
            bed = self.load_pads(1)[0]
            self.edit_pad(op, bed, lambda dlg: self.tick(dlg.background))
            self.queue_pad(bed)
            self.auto(True)
            self.switch(self.panel.pause_check, True)
            self.panel.pause_spin.setValue(30)
            self.start(first)
            self.assertEqual(self.pad_level(bed), 0)

            self.click(self.card.topause_btn)
            self.until(lambda: self.pause_left() > 0, "☕ led to no pause")
            self.assertIsNone(self.on_air(), "the title plays on in the pause")
            self.until(lambda: self.pad_level(bed) > 0.1, "the pause has no music")

            before = self.pause_left()
            self.assertLessEqual(before, 30)
            self.click(self.card.extend_btn)
            self.until(lambda: self.pause_left() > before + 25, "⏱➕ added no time")

            self.click(self.win.mode_plan_btn)
            held = self.desk._between.advance_at
            self.desk._between.advance_at = 0.0     # its time runs out in Planning
            self.desk._on_play_tick()
            self.assertIsNone(self.on_air(), "a title started while I was planning")
            self.desk._between.advance_at = held
            self.click(self.win.mode_play_btn)
            self.until(lambda: self.pause_left() > 25, "the pause did not go on")

            self.click(self.card.skip_pause_btn)
            self.heard(second)
            self.until(lambda: self.pad_level(bed) == 0, "the pause music plays under the title")

    @needs_audio_device
    def test_the_end_of_a_round_waits_for_the_next_one(self):
        """As a DJ at a tournament I let a round run through on ⏭ Auto: after
        its last dance the music stops and says so, ⏯ starts the next round."""
        with self.clicking():
            self.generate(rounds="2-1")
            self.click(self.win.mode_play_btn)
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            table = self.win._deckset.table
            rows = self.song_rows()
            last = next(r for r, after in zip(rows, rows[1:], strict=False)
                        if table.round_at(r) != table.round_at(after))
            opener = rows[rows.index(last) + 1]
            self.start(last)
            self.play_out()
            self.until(lambda: "🏁" in self.panel.countdown_text, "the round never ended")
            self.assertIn(table.round_at(last), self.panel.countdown_text)
            self.until(lambda: self.on_air() is None, "the music went on")
            self.click(self.card.pause_btn)
            self.heard(opener)

    @needs_audio_device
    def test_the_stop_after_two_titles_leaves_the_third_waiting(self):
        """As a DJ I say "two more": the panel counts down, the second title
        plays out, and the third waits for ⏯."""
        with self.clicking():
            first, second, third = self.open_evening()[:3]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.start(first)
            self.stop_rule("count")
            self.panel.stop_count_spin.setValue(2)
            self.assertEqual(self.panel.stop_count_lbl.text(), "2 left")
            self.play_out()
            self.heard(second)
            self.assertEqual(self.panel.stop_combo.currentData(), "this")
            self.play_out()
            self.until(lambda: "Stopped as planned" in self.panel.countdown_text,
                       "the second title did not end the music")
            self.until(lambda: self.win._deckset.table.current_play_row == third,
                       "the third title is not waiting")
            self.assertIsNone(self.on_air())
            self.assertEqual(self.panel.stop_combo.currentData(), "never")
            self.click(self.card.pause_btn)
            self.heard(third)

    @needs_audio_device
    def test_the_evening_ends_at_ten_with_the_closing_song(self):
        """As a DJ whose hall closes at 22:00 I set the stop to that time with
        a fade and pick a closing song: the title fades out at ten, the closing
        song plays at full level, and the next title waits after it."""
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
            self.assertEqual(self.panel.closing_lbl.toolTip(), str(closing))
            self.desk._on_play_tick()
            self.assertFalse(self.desk._fade_now.running, "it faded before ten")

            self.at_the_clock(22, 0)
            self.until(lambda: self.level() < full / 2, "no fade at ten")
            self.until(lambda: self.on_air() == closing, "the closing song did not follow")
            self.until(lambda: "🌙" in self.panel.countdown_text, "no 🌙 countdown")
            self.assertAlmostEqual(self.level(), full, places=2)
            self.play_out()
            self.until(lambda: self.win._deckset.table.current_play_row == second,
                       "the next title is not waiting after the closing song")
            self.assertIsNone(self.on_air())

    @needs_audio_device
    def test_a_closing_song_that_will_not_play_leaves_the_next_title_ready(self):
        """The closing song's file is broken: the hall stays silent, and ⏯
        plays the next title, as after a stop without a closing song."""
        with self.clicking():
            rows = self.open_evening()
            first, second = rows[:2]
            used = {self.entry_at(row).path for row in rows}
            closing = next(p for p in Path(self.settings["library_dir"]).rglob("*.mp3")
                           if p not in used)
            self.addCleanup(closing.write_bytes, closing.read_bytes())
            closing.write_bytes(b"not music" * 4000)
            self.panel._set_closing_song(str(closing))
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.stop_rule("this")
            self.start(first)
            self.play_out()
            self.until(lambda: str(closing) in self.desk._playback.failed,
                       "the closing song did not fail")
            self.until(lambda: self.win._deckset.table.current_play_row == second
                               and self.desk.pending_load is None,
                       "the next title is not waiting")
            self.assertIsNone(self.on_air())
            self.assertIn("⏹", self.panel.countdown_text)
            self.card.toggle_play()
            self.heard(second)

    @needs_audio_device
    def test_the_party_goes_past_midnight_and_stops_at_half_past(self):
        """As a DJ with the hall until 00:30 I type that time before midnight:
        the titles before and after midnight follow each other, and the one
        that ends after half past is the last."""
        with self.clicking():
            first, second, third, fourth = self.open_evening()[:4]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.at_the_clock(23, 50)
            self.start(first)
            self.stop_rule("time")
            combo = self.panel.stop_time_combo
            combo.beginTyping()
            self.type_into(combo.lineEdit(), "00:30")
            self.play_out()
            self.heard(second)
            self.assertIn("00:30", self.card.full_next)

            self.at_the_clock(0, 10)
            self.play_out()
            self.heard(third)
            self.at_the_clock(0, 31)
            self.play_out()
            self.until(lambda: self.win._deckset.table.current_play_row == fourth,
                       "the next title is not waiting after the stop")
            self.assertIsNone(self.on_air(), "the music went on after half past")
            self.assertIsNone(self.panel.party_stop.kind, "the stop is still set")

    # ===== Core behavior =====

    @needs_audio_device
    def test_a_party_list_starts_again_at_its_end(self):
        """As a DJ at a party I let the list run out: the first title follows
        the last one, unless ⚙ Settings says to stop there."""
        with self.clicking() as op:
            table = self.build_party(op)
            self.click(self.win.mode_play_btn)
            # A Paso Doble may start after a wait of its own.
            rows = [r for r in self.song_rows(table)
                    if self.entry_at(r, table).dance != Dance.PD]
            first, last = self.song_rows(table)[0], self.song_rows(table)[-1]
            self.assertIn(first, rows)
            self.play_row(last, table)
            self.until(lambda: self.on_air() == self.entry_at(last, table).path, "silence")
            self.play_out()
            self.until(lambda: self.on_air() == self.entry_at(first, table).path,
                       "the list did not start again", 12_000)

            self.click(self.win.mode_plan_btn)
            self.edit_settings(op, lambda dlg: self.tick(dlg.repeat_chk))
            self.click(self.win.mode_play_btn)
            self.play_row(last, table)
            self.until(lambda: self.on_air() == self.entry_at(last, table).path, "silence")
            self.play_out()
            self.until(lambda: self.on_air() is None, "the last title never ended")
            self.assertIsNone(self.desk._between.pending)


if __name__ == "__main__":
    unittest.main()
