#!/usr/bin/env python3
"""User stories: how one title of the evening is played.

Run:  py -m unittest tests.gui.test_story_title -v

On a real MainWindow (see tests/gui/story_support.py), each from what the
person sets or presses to what the hall hears:

- ⏩ every title starts a few seconds in and 🌅 comes up from silence;
- ↩ a title left half way asks where to go on;
- ↩ the same title twice in the list: the second copy starts at its beginning;
- ❓ a stray double-click does not stop the music;
- 🐂 a Paso Doble waits for the couples after the call;
- 💃 a dance with its own length is cut there, the others at the list's;
- 🥇 the last title of the final comes back up for the celebration;
- 🛋 a party holds a fast Jive to its top tempo;
- 🔊 a loud and a quiet title come out alike;
- the tempo fader, the 10 s skips and a click on the 〰 waveform;
- ♪ tapping along finds the tempo and sets the fader;
- 🔁 the Plays column counts, and its reset starts over.
"""

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMessageBox

from planner.dances import Dance
from planner.playing import play_counts
from player.widgets import takt_meter
from shared.columns import COL_PLAY, COL_PLAYS, COL_TITLE
from tests.gui.monkey_support import needs_audio_device

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.story_support import StoryDesk


class TitleStoryTest(StoryDesk):
    """One title, from the ▶ to its end."""

    def row_text(self, row: int, col: int = COL_TITLE) -> str:
        return self.win._deckset.table.item(row, col).text()

    def header_menu(self, table):
        """A right-click on the list's header."""
        header = table.horizontalHeader()
        header.customContextMenuRequested.emit(QPoint(header.width() // 2, 5))

    # ===== Acceptance criteria =====

    @needs_audio_device
    def test_every_title_starts_a_few_seconds_in_and_comes_up_from_silence(self):
        """As a DJ I skip the first 5 s of every title and fade it in over
        2 s: it begins there, silent, comes up, and still plays its length."""
        def edit(dlg):
            dlg.pre_roll_spin.setValue(5)
            dlg.fade_in_spin.setValue(2.0)
        with self.clicking() as op:
            self.edit_settings(op, edit)
            first = self.open_evening()[0]
            self.type_length("0:12")
            self.play_row(first)
            levels = []
            self.desk.audio_out.volumeChanged.connect(levels.append)
            self.heard(first)
            self.until(lambda: self.desk.player.position() >= 5000,
                       lambda: f"it began at {self.desk.player.position()} ms, not 5 s in")
            self.assertLess(self.level(), 0.9, "the title came in at full level")
            full = self.win._mix.base
            self.until(lambda: abs(self.level() - full) < 0.01, "it never came up")
            self.assertEqual(levels, sorted(levels), "the fade-in went down again")
            half_way = [v for v in levels if 0.2 * full < v < 0.8 * full]
            self.assertGreater(len(half_way), 5, "it jumped up instead of fading in")
            # The skipped seconds are not danced: 12 s from the fifth second on.
            self.play_to(5 + 10)
            self.assertEqual(self.win._deckset.table.current_play_row, first)
            self.until(lambda: self.win._mix.fade < 1, "no fade before its length")
            self.assertGreaterEqual(self.desk.player.position(), 14_500)

    @needs_audio_device
    def test_a_title_left_half_way_asks_where_to_go_on(self):
        """As a DJ I leave a title for another one and come back: the row shows
        where it stopped, and ▶ asks whether to go on there or start over."""
        asked = []
        with self.clicking() as op:
            self.edit_settings(op, lambda dlg: self.tick(dlg.remember_chk))
            rows = self.open_evening()
            table = self.win._deckset.table
            left = next(r for r in rows[:-1]
                        if self.entry_at(r).path.stem.split()[1] >= "04")
            other = next(r for r in rows if r != left)
            self.start(left)
            self.play_to(12)
            self.start(other)
            self.assertIn("↩ 0:12", self.row_text(left))

            # Cancel: the title on air plays on, the mark stays.
            self.answering(op, "Reset the time marker?", "Cancel", asked)
            self.click_cell(table, left, COL_PLAY)
            self.assertIn("0:12", asked[0])
            self.assertEqual(self.on_air(), self.entry_at(other).path)
            self.assertIn("↩", self.row_text(left))

            # At the marker: it goes on there, coming up from low.
            self.answering(op, "Reset the time marker?", "At the marker")
            self.click_cell(table, left, COL_PLAY)
            self.heard(left)
            self.until(lambda: self.desk.player.position() >= 12_000, "not at the marker")
            self.assertLess(self.desk.player.position(), 14_000)
            self.assertNotIn("↩", self.row_text(left), "the mark was not spent")

            # Left again; from the beginning this time.
            self.play_to(12.5)
            self.start(other)
            self.answering(op, "Reset the time marker?", "From the beginning")
            self.click_cell(table, left, COL_PLAY)
            self.heard(left)
            self.assertLess(self.desk.player.position(), 5000, "not from the beginning")
            self.assertNotIn("↩", self.row_text(left))

    @needs_audio_device
    def test_the_second_copy_of_a_title_starts_at_its_beginning(self):
        """As a DJ I have one title twice in the list. Started straight from
        the first copy, by ▶, ⏭ or a crossfade, the second one begins at 0:00
        and asks nothing."""
        def pause():
            self.click(self.card.pause_btn)
            self.until(lambda: self.on_air() is None, "the first copy still plays")

        def by_play_btn(second):
            self.play_row(second)

        def by_skip(_second):
            self.desk._on_player_next()

        def by_phone(second):
            path = self.entry_at(second).path
            self.assertTrue(self.desk._crossfade_jump(table, second, path))

        ways = (("▶, the first paused", pause, by_play_btn, False),
                ("▶, the first playing", None, by_play_btn, False),
                ("⏭", None, by_skip, False),
                ("⏭ with 🔀 on", None, by_skip, True),
                ("the phone's jump", None, by_phone, True))
        with self.clicking() as op:
            self.edit_settings(op, lambda dlg: self.tick(dlg.remember_chk))
            rows = self.open_evening()
            table = self.win._deckset.table
            # Long enough to leave a mark at 0:12: its last 10 s leave none.
            first, second = next(pair for pair in zip(rows, rows[1:], strict=False)
                                 if self.entry_at(pair[0]).path.stem.split()[1] >= "04")
            table.row_meta[second].entry = self.entry_at(first)
            table._refill_row(second, table.row_meta[second])
            op.opened.clear()   # the ⚙ Settings above
            for name, before, go, xfade in ways:
                with self.subTest(name):
                    self.switch(self.panel.xfade_check, xfade)
                    self.start(first)
                    self.play_to(12)
                    if before is not None:
                        before()
                    token = self.desk._playback.token
                    go(second)
                    # Loaded anew, not the first copy still being heard.
                    self.until(lambda t=token: self.desk._playback.token > t
                               and self.desk.pending_load is None, "nothing was loaded")
                    self.heard(second)
                    self.assertEqual(table.current_play_row, second)
                    # Far enough in that a pick-up seek has happened by now.
                    self.until(lambda: self.desk.player.position() >= 1000, "it stands still")
                    self.assertLess(self.desk.player.position(), 5000, "not from the beginning")
                    self.assertNotIn("↩", self.row_text(second))
                    self.desk._on_stop_btn()
                    self.until(lambda: self.on_air() is None, "⏹ did not stop it")
                    self.win._clear_resume(self.entry_at(first).path)
            self.assertEqual(op.opened, [])

    @needs_audio_device
    def test_a_stray_double_click_does_not_stop_the_music(self):
        """As a DJ I double-click another title by mistake: the app asks, No
        keeps the music, Yes puts the other one on the player for ⏯."""
        with self.clicking() as op:
            first, second = self.open_evening()[:2]
            table = self.win._deckset.table
            self.start(first)
            asked = []
            answers = iter((QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes))

            def question(_parent, _title, text, *_buttons):
                asked.append(text)
                return next(answers)
            with mock.patch.object(QMessageBox, "question", question):
                self.click_cell(table, second, COL_TITLE, double=True)
                self.assertIn(self.entry_at(second).title, asked[0])
                self.assertEqual(self.on_air(), self.entry_at(first).path)
                self.click_cell(table, second, COL_TITLE, double=True)
            self.until(lambda: self.on_air() is None, "the title before still plays")
            self.assertEqual(table.current_play_row, second)
            self.click(self.card.pause_btn)
            self.heard(second)
            self.assertEqual(op.opened, [])

    @needs_audio_device
    def test_a_paso_doble_waits_for_the_couples(self):
        """As a DJ I give the couples 2 s after the call of a Paso Doble: the
        card counts them down in silence, then the music starts by itself; ⏯
        during the wait starts it at once."""
        with self.clicking():
            self.open_evening()
            paso = self.row_of(Dance.PD)
            self.panel.pd_delay_spin.setValue(2)
            self.play_row(paso)
            self.until(lambda: "Paso Doble in" in self.panel.countdown_text,
                       "the panel counts nothing down")
            self.assertTrue(self.card.countdown_lbl.text(), "the card shows no wait")
            self.assertIsNone(self.on_air(), "the Paso Doble did not wait")
            self.assertIsNotNone(self.desk.pd_hold)
            self.heard(paso)
            self.assertIsNone(self.desk.pd_hold)
            self.assertFalse(self.card.countdown_lbl.text())

            self.desk._on_stop_btn()
            self.panel.pd_delay_spin.setValue(60)
            self.play_row(paso)
            self.until(lambda: self.desk.pd_hold is not None, "the second start did not wait")
            self.click(self.card.pause_btn)
            self.heard(paso)

    @needs_audio_device
    def test_a_dance_with_its_own_length_is_cut_there(self):
        """As a DJ at a competition I give the Rumba 0:20 in ⚙ Settings: the
        panel names it while it plays and it ends there; the Cha Cha keeps
        its own."""
        with self.clicking() as op:
            self.edit_settings(op, lambda dlg: dlg.dance_len_combos[Dance.RB][0]
                               .setEditText("0:20"))
            self.open_evening()
            self.auto(False)
            rumba, cha = self.row_of(Dance.RB), self.row_of(Dance.CC)
            self.start(rumba)
            self.until(lambda: self.panel.len_lbl.text() == "0:20",
                       lambda: f"the panel shows {self.panel.len_lbl.text()}")
            self.assertIn("Rumba", self.panel.len_dance_lbl.text())
            self.play_to(16)
            self.until(lambda: self.win._mix.fade < 1, "no fade before the 0:20")
            self.until(lambda: self.on_air() is None, "it played on past its 0:20")
            self.start(cha)
            self.until(lambda: self.panel.len_lbl.text() == "1:37",
                       lambda: f"the Cha Cha shows {self.panel.len_lbl.text()}")

    @needs_audio_device
    def test_the_last_title_comes_back_up_for_the_celebration(self):
        """As a DJ I press 🥇: after its length the title goes down, comes
        back up at half level while the couples celebrate, and nothing else
        starts; 🔉↓ then ends it."""
        def quick(dlg):
            dlg.celebrate_dip.setValue(10)
            dlg.celebrate_hold.setValue(0)
            dlg.celebrate_up.setValue(0.5)
        with self.clicking() as op:
            self.edit_settings(op, quick)
            first = self.open_evening()[0]
            self.auto(False)
            self.type_length("0:06")
            self.switch(self.panel.celebrate_btn, True)
            self.start(first)
            full = self.level()
            levels = []
            self.desk.audio_out.volumeChanged.connect(levels.append)
            self.play_to(4)
            self.until(lambda: "🥇" in self.panel.countdown_text, "it did not play on")
            self.assertAlmostEqual(min(levels), full * 0.1, delta=full * 0.05,
                                   msg="it was not faded to its dip first")
            self.until(lambda: abs(self.level() - full * 0.5) < 0.02,
                       lambda: f"it stands at {self.level() / full:.2f}, not half way up")
            self.assertEqual(self.on_air(), self.entry_at(first).path)
            self.assertIn("🥇", self.panel.countdown_text)
            self.click(self.card.fade_btn)
            self.until(lambda: self.on_air() is None, "🔉↓ did not end the celebration")

    @needs_audio_device
    def test_a_party_holds_a_fast_jive_to_its_top_tempo(self):
        """As a DJ at a party I press 🛋: a Jive recorded at T42 plays at T41,
        the slower dances stay as they were recorded."""
        with self.clicking() as op:
            table = self.build_party(op)
            self.click(self.win.mode_play_btn)
            jive = next(r for r in self.song_rows(table)
                        if self.entry_at(r, table).dance == Dance.JI)
            slow = next(r for r in self.song_rows(table)
                        if self.entry_at(r, table).dance == Dance.RB)
            self.play_row(jive, table)
            self.until(lambda: self.on_air() == self.entry_at(jive, table).path, "no Jive")
            self.assertEqual(self.desk.player.playbackRate(), 1.0)
            self.assertFalse(self.card.tso_btn.isVisible(), "TSO stands on a party")
            self.click(self.card.gem_btn)
            self.until(lambda: abs(self.desk.player.playbackRate() - 41 / 42) < 0.001,
                       lambda: f"the Jive runs at {self.desk.player.playbackRate()}")
            self.assertIn("T41", self.card.tempo_lbl.text())
            self.play_row(slow, table)
            self.until(lambda: self.on_air() == self.entry_at(slow, table).path, "no Rumba")
            self.assertEqual(self.desk.player.playbackRate(), 1.0)

    @needs_audio_device
    def test_a_loud_and_a_quiet_title_come_out_alike(self):
        """As a DJ I leave the fader alone between a loud master and an old
        recording: 🔊 Equalize volume turns the loud one down, the card says
        by how much; switched off, both play as they were made."""
        with self.clicking() as op:
            loud, quiet = self.open_evening()[:2]
            cache = self.win.library.cache
            cache.put_lufs(Path(self.entry_at(loud).path), -8.0, -1.0)
            cache.put_lufs(Path(self.entry_at(quiet).path), -14.0, -1.0)
            # At the target the gain is 1, as for a title never measured.
            self.addCleanup(cache.put_lufs, Path(self.entry_at(loud).path), -14.0, -1.0)
            self.start(loud)
            turned_down = self.level()
            self.assertIn("-6.0 dB", self.card.gain_lbl.text().replace("−", "-"))
            self.start(quiet)
            self.until(lambda: abs(turned_down / self.level() - 10 ** (-6 / 20)) < 0.01,
                       lambda: f"loud {turned_down}, quiet {self.level()}")
            self.assertFalse(self.card.gain_lbl.text())
            full = self.level()

            self.click(self.win.mode_plan_btn)
            self.edit_settings(op, lambda dlg: self.tick(dlg.loudness_chk))
            self.click(self.win.mode_play_btn)
            self.start(loud)
            self.assertAlmostEqual(self.level(), full, places=2)

    @needs_audio_device
    def test_the_tempo_fader_the_skips_and_the_waveform_move_the_title(self):
        """As a DJ I nudge the tempo with +, put it back with a double-click,
        skip 10 s on and back, and click into the waveform."""
        with self.clicking():
            first = self.open_evening()[0]
            self.start(first)
            card, player = self.card, self.desk.player
            for _ in range(5):
                self.click(card.tempo_up_btn)
            self.assertIn("+0.5%", card.tempo_lbl.text())
            self.until(lambda: abs(player.playbackRate() - 1.005) < 1e-6,
                       lambda: f"the title runs at {player.playbackRate()}")
            QTest.mouseDClick(card.tempo, Qt.MouseButton.LeftButton)
            self.until(lambda: player.playbackRate() == 1.0, "the double-click reset nothing")
            self.assertIn("±0.0%", card.tempo_lbl.text())

            before = player.position()
            self.click(self.button("Forward 10 s"))
            self.until(lambda: player.position() >= before + 10_000, "no 10 s forward")
            self.click(self.button("Back 10 s"))
            self.until(lambda: player.position() < before + 5000, "no 10 s back")

            wave = card.wave
            self.assertTrue(wave.isVisible())
            spot = QPoint(wave.width() // 2, wave.height() // 2)
            QTest.mouseClick(wave, Qt.MouseButton.LeftButton, pos=spot)
            half = wave.span / 2
            self.until(lambda: abs(player.position() - half) < 1500,
                       lambda: f"at {player.position()} ms, not half way ({half})")
            self.click(self.button("Jump back to the start"))
            self.until(lambda: player.position() < 2000, "⏮ 0:00 did not go back")
            self.assertEqual(self.on_air(), self.entry_at(first).path)

    def test_tapping_along_sets_the_tempo(self):
        """As a DJ I tap along to a title: the card counts 30 takte, and Apply
        brings the fader to the dance's middle tempo."""
        with self.clicking() as op:
            self.open_evening()
            self.start(self.row_of(Dance.CC))
            op.pick("Tempo check")
            self.click(self.card.tools_btn)
            self.until(lambda: self.card.takt_overlay is not None, "the tempo check did not open")
            meter = self.card.takt_overlay
            self.assertTrue(meter.isVisible())
            clock = iter(range(0, 100, 2))       # a tap every 2 s: 30 a minute
            with mock.patch.object(
                    takt_meter, "time", SimpleNamespace(monotonic=lambda: float(next(clock)))):
                for _ in range(5):
                    self.click(meter.tap_btn)
            self.assertEqual(meter.taktzahl_lbl.text(), "30.0 Takte / Minute")
            target = meter.sollwert_spin.value()
            self.assertGreater(target, 0, "no target for a Cha Cha")
            meter.sollwert_spin.setValue(31.5)
            self.assertEqual(meter.korrektur_lbl.text(), "+5.0%")
            self.click(meter.apply_btn)
            self.until(lambda: abs(self.desk.player.playbackRate() - 1.05) < 1e-6,
                       lambda: f"the title runs at {self.desk.player.playbackRate()}")
            self.assertIn("+5.0%", self.card.tempo_lbl.text())
            self.assertEqual(meter.taktzahl_lbl.text(), "—", "the old taps stayed")

    @needs_audio_device
    def test_the_plays_column_counts_the_evening_and_starts_over(self):
        """As a DJ I tick 🔁 Plays on: a title heard twice says 2, one only
        begun says nothing, and the header's reset empties the column."""
        with self.clicking() as op:
            first, second = self.open_evening()[:2]
            table = self.win._deckset.table
            path = str(self.entry_at(first).path)
            before = play_counts.count(path)
            op.pick("Plays")
            self.header_menu(table)
            self.assertFalse(table.isColumnHidden(COL_PLAYS))
            for n in (1, 2):
                self.start(first)
                self.play_to(12)
                self.until(lambda n=n: self.row_text(first, COL_PLAYS) == str(before + n),
                           lambda: f"Plays says {self.row_text(first, COL_PLAYS)!r}")
                self.start(second)
            self.assertEqual(self.row_text(second, COL_PLAYS),
                             str(play_counts.count(str(self.entry_at(second).path)) or ""))
            op.pick("Reset the play counters")
            self.header_menu(table)
            self.until(lambda: self.row_text(first, COL_PLAYS) == "", "the reset left a count")
            op.pick("Plays")
            self.header_menu(table)
            self.assertTrue(table.isColumnHidden(COL_PLAYS))


if __name__ == "__main__":
    unittest.main()
