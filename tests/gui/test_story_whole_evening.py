#!/usr/bin/env python3
"""User story: one whole evening in one window.

Run:  py -m unittest tests.gui.test_story_whole_evening -v

The other stories take one feature each, on a desk set up for it. Here the desk
is set up once and the evening runs through: 🤸 warm-up, a tournament's two
rounds with pauses, 🥇 the celebration, 🎉 the party, 🌙 the closing song. What
one part leaves switched on must not reach the next.
"""

import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtWidgets import QFileDialog, QLabel, QPushButton, QSpinBox

from player.widgets import play_mode_panel
from player.window import main_advance, main_play_tick
from shared.columns import COL_TITLE
from tests.gui.monkey_support import needs_audio_device, printable

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.story_support import StoryDesk, clock_at


class WholeEveningTest(StoryDesk):
    """From the first warm-up title to the closing song."""

    # ===== Acceptance criteria =====

    @needs_audio_device
    def test_one_evening_from_the_warm_up_to_the_closing_song(self):
        """As a DJ I run a small event alone: the couples warm up, dance two
        rounds with a pause between the dances, the winners celebrate, the
        party follows and the closing song ends it at ten."""
        self.heard_tonight: list[str] = []
        with self.clicking() as op:
            self.edit_settings(op, self.a_short_celebration)
            self.the_warm_up(op)
            self.the_tournament()
            self.the_celebration()
            self.the_party(op)
            self.the_closing_song()
            self.assertEqual(self.the_log(op)[-len(self.heard_tonight):], self.heard_tonight)

    @staticmethod
    def a_short_celebration(dlg):
        dlg.celebrate_dip.setValue(10)
        dlg.celebrate_hold.setValue(0)
        dlg.celebrate_up.setValue(0.5)

    def the_warm_up(self, op):
        """🤸 four titles of the class's dances, one after the other."""
        def fill(dlg):
            self.assertTrue([w for w in dlg.findChildren(QLabel) if w.text().startswith("Dances (")])
            next(w for w in dlg.findChildren(QSpinBox) if w.isVisibleTo(dlg)).setValue(4)
            self.click(next(b for b in dlg.findChildren(QPushButton)
                            if b.text().startswith("Generate")))
        op.answer(self.titled("🤸  Practice / party playlist"), fill)
        self.click(self.win.warmup_gen_btn)
        table = self.win._deckset.warmup_table
        self.until(lambda: self.song_rows(table), "🤸 built no list")
        self.click(self.win.mode_play_btn)
        first, second = self.song_rows(table)[:2]
        self.play_row(first, table)
        self.plays(first, table)
        self.click(self.button("Next title"))
        self.plays(second, table)

    def the_tournament(self):
        """🏆 two rounds of one heat: a pause after each dance, ⏭ Auto, and
        the music stops at the end of the round."""
        self.click(self.win.mode_plan_btn)
        self.generate(rounds="1-1")
        self.click(self.win.mode_play_btn)
        table = self.win._deckset.table
        rows = self.song_rows()
        # The panel edits the list clicked last, and that is still the warm-up.
        self.at_the_keyboard()
        self.click_cell(table, rows[0], COL_TITLE)
        self.play_set("Tournament set")
        self.auto(True)
        self.switch(self.panel.pause_check, True)
        self.panel.pause_spin.setValue(2)
        self.final = [r for r in rows if table.round_at(r) == table.round_at(rows[-1])]
        before_last, last = [r for r in rows if r not in self.final][-2:]
        self.play_row(before_last)
        self.plays(before_last)
        self.play_out()
        self.until(lambda: "⏸" in self.panel.countdown_text, "no pause between the dances")
        self.assertIsNone(self.on_air())
        self.plays(last)
        self.play_out()
        self.until(lambda: "🏁" in self.panel.countdown_text, "the round never ended")
        self.assertIsNone(self.on_air())
        self.click(self.card.pause_btn)
        self.plays(self.final[0])

    def the_celebration(self):
        """🥇 on the final's last title, in ✋ Manual: under ⏭ Auto the pause
        follows each title and nothing plays on."""
        self.auto(False)
        self.play_row(self.final[-1])
        self.plays(self.final[-1])
        full = self.level()
        self.switch(self.panel.celebrate_btn, True)
        self.type_length("0:14")
        self.play_to(13)
        self.until(lambda: "🥇" in self.panel.countdown_text, "no celebration")
        self.until(lambda: abs(self.level() - full * 0.5) < 0.02, "it did not come back up")
        self.click(self.card.fade_btn)
        self.until(lambda: self.on_air() is None, "🔉↓ did not end the celebration")
        self.full = full

    def the_party(self, op):
        """🎉 the party list: titles in full, no pause, no round end, no 🥇."""
        self.click(self.win.mode_plan_btn)
        table = self.party = self.build_party(op)
        self.click(self.win.mode_play_btn)
        first, second = self.song_rows(table)[:2]
        self.at_the_keyboard()
        self.play_row(first, table)
        self.play_set("Party set")
        self.plays(first, table)
        self.assertAlmostEqual(self.level(), self.full, places=2, msg="the level of the 🥇 stayed")
        self.play_out()
        between: list[str] = []
        self.until(lambda: between.append(self.panel.countdown_text)
                   or self.on_air() == Path(self.entry_at(second, table).path),
                   "the party stopped after its first title")
        self.assertFalse([t for t in between if t[:1] in "⏸🏁🥇" and t],
                         "the tournament's rules reached the party")
        self.plays(second, table)

    def the_closing_song(self):
        """🌙 at ten: the running title goes down, the closing song ends it."""
        closing = sorted(Path(self.settings["library_dir"]).rglob("*.mp3"))[-1]
        self.at_the_clock(21, 50)
        self.stop_rule("time")
        combo = self.panel.stop_time_combo
        combo.beginTyping()
        self.type_into(combo.lineEdit(), "22:00")
        mode = self.panel.stop_at_mode_combo
        mode.setCurrentIndex(mode.findData("fade"))
        with mock.patch.object(QFileDialog, "getOpenFileName",
                               lambda *_a, **_kw: (str(closing), "")):
            self.click(self.button("A closing song that plays", self.panel))
        self.at_the_clock(22, 0)
        self.until(lambda: self.on_air() == closing, "no closing song at ten")
        self.assertAlmostEqual(self.level(), self.full, places=2)
        self.play_out()
        self.until(lambda: self.on_air() is None, "the music goes on after the closing song")

    # ── the desk ────────────────────────────────────────────────────────────

    def at_the_clock(self, hour: int, minute: int):
        for module in (play_mode_panel, main_play_tick, main_advance):
            p = mock.patch.object(module, "datetime", clock_at(hour, minute))
            p.start()
            self.addCleanup(p.stop)

    def play_set(self, name: str):
        """The play-set button, pressed until it names that set."""
        toggle = self.panel.set_toggle_btn
        for _ in range(3):
            if toggle.text().endswith(name):
                break
            self.click(toggle)
        self.assertTrue(toggle.text().endswith(name), printable(toggle.text()))

    def plays(self, row: int, table=None):
        """The row's title is heard, long enough for 📜 Played titles."""
        entry = self.entry_at(row, table)
        self.until(lambda: self.on_air() == Path(entry.path) and self.desk.player.duration() > 0,
                   f"{entry.title} is not playing")
        self.play_to(11)
        self.until(lambda: self.desk.played_marked, f"{entry.title} was never logged")
        self.heard_tonight.append(entry.title)

    def the_log(self, op) -> list[str]:
        """The titles in 📜 Played titles, top to bottom."""
        seen: list[str] = []

        def read(dlg):
            plays = dlg.plays_table
            seen.extend(plays.item(r, 2).text() for r in range(plays.rowCount()))
            dlg.reject()
        op.pick("📜  Played titles…")
        op.answer(self.titled("📜 Played titles"), read)
        self.click(self.win.help_btn)
        self.until(lambda: not op.script, "📜 never opened")
        return seen


if __name__ == "__main__":
    unittest.main()
