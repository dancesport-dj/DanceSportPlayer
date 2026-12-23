#!/usr/bin/env python3
"""Click-through, chapter 05: Playing.

Run:  py -m unittest tests.gui.test_click_05_playing -v

The operator's paths through the manual, clicked in order on a real
MainWindow (see tests/gui/monkey_support.py):

    docs/manual-planner/05-playing.md
"""

import csv
import os
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

import shiboken6
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QApplication, QDialogButtonBox, QFileDialog, QMessageBox

from shared.audio.playback import device_id
from shared.columns import COL_PLAY

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.monkey_support import ClickThrough, describe, needs_audio_device, printable


class _Plug:
    """QMediaDevices with a hand on the cable: the outputs the OS lists, less
    `card` while it is pulled."""

    def __init__(self, card):
        self.card = card
        self.pulled = False

    def defaultAudioOutput(self):
        from PySide6.QtMultimedia import QMediaDevices
        return QMediaDevices.defaultAudioOutput()

    def audioOutputs(self):
        from PySide6.QtMultimedia import QMediaDevices
        return [d for d in QMediaDevices.audioOutputs()
                if not (self.pulled and device_id(d) == device_id(self.card))]


class PlayingClickTest(ClickThrough):
    """05 Playing."""

    def test_play_a_song_then_back_to_planning(self):
        with self.clicking():
            self.generate()
            self.click(self.win.mode_play_btn)
            self.play_row(self.song_rows()[0])
            self.click(self.win.mode_plan_btn)
            self.assertTrue(self.win.mode_plan_btn.isChecked())

    def test_next_title_then_stop(self):
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            table = self.win._deckset.table
            first, second = self.song_rows()[:2]
            self.play_row(first)
            self.click(self.button("Next title"))
            self.assertTrue(self.wait_until(lambda: table.current_play_row == second),
                            f"playing row {table.current_play_row}, not {second}")
            self.win.desks[0]._on_stop_btn()
            self.assertTrue(self.wait_until(lambda: table.current_play_row < 0),
                            "the title kept playing")

    def test_the_play_length_cuts_the_title_after_a_fade(self):
        # − / + step the length, past the last rung lies "full"; a
        # double-click types an exact one. A title fades over the last
        # seconds, stops at the length, and ⏭ Auto walks on.
        from PySide6.QtMultimedia import QMediaPlayer
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            panel = self.win.desks[0].play_panel
            table = self.win._deckset.table
            for _ in range(12):
                if panel.len_plus.isEnabled():
                    self.click(panel.len_plus)
            self.assertEqual(panel.len_lbl.text(), "full")
            self.click(panel.len_minus)
            self.assertEqual(panel.len_lbl.text(), "2:30")
            QTest.mouseDClick(panel.len_lbl, Qt.MouseButton.LeftButton)
            self.type_into(panel.len_edit, "0:12")
            self.assertEqual(panel.len_lbl.text(), "0:12")
            first = self.song_rows()[0]
            self.play_row(first)
            self.assertTrue(self.wait_until(
                lambda: self.win.desks[0].player.playbackState()
                == QMediaPlayer.PlaybackState.PlayingState))
            self.win.desks[0].player.setPosition(int((12 - panel.fade_secs() / 2) * 1000))
            self.assertTrue(self.wait_until(lambda: 0 < self.win._mix.fade < 1),
                            "no fade before the cut")
            self.assertTrue(self.wait_until(lambda: table.current_play_row != first,
                                            ms=5000),
                            "the title played past its length")

    def test_ctrl_shift_arrows_step_through_the_titles(self):
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            table = self.win._deckset.table
            first, second = self.song_rows()[:2]
            self.play_row(first)
            mods = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier
            self.key(Qt.Key.Key_Right, mods)
            self.assertTrue(self.wait_until(lambda: table.current_play_row == second))
            self.key(Qt.Key.Key_Left, mods)
            self.assertTrue(self.wait_until(lambda: table.current_play_row == first))

    def test_every_button_once_in_each_mode(self):  # overconfidence:short-test-ok - asserts in the helper
        with self.clicking() as op:
            self.generate()
            for mode in (self.win.mode_plan_btn, self.win.mode_play_btn):
                self.click(mode)
                buttons = [b for b in self.win.findChildren(QAbstractButton)
                           if b.isVisible() and b.isEnabled()]
                for op.step, b in enumerate(buttons):
                    if not self.win.isVisible():
                        self.win.show()
                    if shiboken6.isValid(b) and b.isVisible() and b.isEnabled():
                        op.note(f"click {describe(b)}")
                        self.click(b)

    def test_the_play_set_button_goes_round_tournament_party_training(self):
        """Out of the box the panel shows one play-set button (the 🏆 / 🎉 / 🏃
        buttons stay hidden), named for the set that is on; a click goes over
        to the next set."""
        with self.clicking():
            self.click(self.win.mode_play_btn)
            panel = self.win.desks[0].play_panel
            toggle = panel.set_toggle_btn
            self.assertTrue(toggle.isVisible(), "no play-set button")
            for pair in (panel.tournament_btn, panel.party_btn, panel.training_btn):
                self.assertFalse(pair.isVisible(), f"{printable(pair.text())} shows")
            for _ in range(3):
                if panel.tournament_btn.isChecked():
                    break
                self.click(toggle)
            self.assertTrue(toggle.text().endswith("Tournament set"), toggle.text())
            self.assertEqual(panel.play_secs(), 105, "the tournament set plays 1:45")
            self.assertFalse(panel.auto_advance(), "🏆 advances by itself")
            self.click(toggle)
            self.assertTrue(toggle.text().endswith("Party set"), toggle.text())
            self.assertEqual(panel.play_secs(), 0, "a party plays every title in full")
            self.assertTrue(panel.auto_advance(), "🎉 does not advance")
            self.assertEqual(panel.pause_secs(), 0, "🎉 pauses between titles")
            self.click(toggle)
            self.assertTrue(toggle.text().endswith("Training set"), toggle.text())
            self.assertEqual(panel.pause_secs(), 25, "🏃 has no 25 s pause")
            self.click(toggle)
            self.assertTrue(toggle.text().endswith("Tournament set"), toggle.text())
            self.assertTrue(panel.tournament_btn.isChecked())

    def test_the_auto_switch_flips_what_follows_a_title(self):
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            table = self.win._deckset.table
            switch = table.advance_btn
            self.assertTrue(switch.isVisible(), "no ⏭ Auto / ✋ Manual switch")
            before = bool(table.advance_get())
            self.click(switch)
            self.assertEqual(bool(table.advance_get()), not before)
            self.assertNotEqual(switch.text(), "")
            self.click(switch)
            self.assertEqual(bool(table.advance_get()), before)

    @needs_audio_device
    def test_in_manual_the_next_title_waits_cued_after_a_title_ends(self):
        """✋ Manual: when a title ends, the next row is put on the player card
        at 0:00, silent, with its row marked. ⏯ starts it."""
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        win = self.win
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            table = win._deckset.table
            if table.advance_get():
                self.click(table.advance_btn)
            self.assertFalse(table.advance_get(), "the list is not on ✋ Manual")
            first, second = self.song_rows()[:2]
            following = self.entry_at(second).path
            self.play_row(first)
            self.assertTrue(self.wait_until(
                lambda: win.desks[0].player.playbackState() == playing and win.desks[0].player.duration() > 0))
            win.desks[0].player.setPosition(win.desks[0].player.duration() - 1000)
            self.assertTrue(self.wait_until(
                lambda: table.current_play_row == second
                and win.desks[0]._playback.path == following, 8000),
                f"row {table.current_play_row} is on the card, not {second}")
            self.assertNotEqual(win.desks[0].player.playbackState(), playing,
                                "the next title started by itself")
            self.assertLess(win.desks[0].player.position(), 500, "not cued at 0:00")
            self.click(win.desks[0]._big_player.pause_btn)
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing),
                            "⏯ did not start the cued title")
            self.assertEqual(table.current_play_row, second)
            win.desks[0]._on_stop_btn()

    def damage(self, row: int) -> Path:
        """The title's file stays where it is but no longer reads as audio
        (its bytes are given back after the scenario)."""
        path = Path(self.entry_at(row).path)
        good = path.read_bytes()
        path.write_bytes(b"this is no mp3 " * 400)
        self.addCleanup(path.write_bytes, good)
        return path

    def test_with_auto_advance_a_title_that_wont_play_hands_over_to_the_next(self):
        """A damaged title turns its row red with the reason in the tooltip,
        and the next title of the same round starts (05 A title that won't
        play)."""
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        win = self.win
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            table = win._deckset.table
            if not table.advance_get():
                self.click(table.advance_btn)
            self.assertTrue(table.advance_get(), "the list is not on ⏭ Auto")
            first, broken, after = self.song_rows()[:3]
            self.assertTrue(table.row_meta.same_round(broken, after))
            path = self.damage(broken)
            self.play_row(first)
            self.click(self.button("Next title"))
            self.assertTrue(self.wait_until(
                lambda: table.current_play_row == after
                and win.desks[0].player.playbackState() == playing, 8000),
                f"playing row {table.current_play_row}, not {after}")
            self.assertIn(str(path), win.desks[0]._playback.failed, "the failure was not kept")
            self.assertIn(str(path), table.issue_paths, "the row did not turn red")
            win.desks[0]._on_stop_btn()

    @needs_audio_device
    def test_with_the_crossfade_on_next_and_ctrl_shift_w_fade_into_the_next_title(self):
        """🔀 Crossfade: ⏭ fades into the next title instead of cutting, and
        🔀 Crossfade now (Ctrl+Shift+W) starts one at once. While it runs, the
        old title plays on under the new one."""
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        win, panel = self.win, self.win.desks[0].play_panel
        xf = win.desks[0]._between.xfade
        both = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            if panel.pause_check.isChecked():
                self.click(panel.pause_check)     # ⏭ in a pause starts, not fades
            if not panel.xfade_check.isChecked():
                self.click(panel.xfade_check)
            table = win._deckset.table
            first, second, third = self.song_rows()[:3]

            def fading_into(row: int, old_row: int) -> bool:
                return (xf.fading and table.current_play_row == row
                        and win.desks[0].player.playbackState() == playing
                        and xf.player.playbackState() == playing
                        and Path(xf.player.source().toLocalFile())
                        == Path(self.entry_at(old_row).path))

            self.play_row(first)
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing))
            self.click(self.button("Next title"))
            self.assertTrue(self.wait_until(lambda: fading_into(second, first)),
                            "⏭ cut the title instead of fading")
            self.assertTrue(self.wait_until(lambda: not xf.fading, 8000),
                            "the crossfade never ended")
            self.key(Qt.Key.Key_W, both, widget=win)
            self.assertTrue(self.wait_until(lambda: fading_into(third, second)),
                            "Ctrl+Shift+W started no crossfade")
            win.desks[0]._on_stop_btn()

    @needs_audio_device
    def test_stop_after_this_title_plays_it_out_and_leaves_the_next_waiting(self):
        """⏹ Stop: After this title: the title plays to its end, then the next
        one waits on the player for ⏯ (05 Advance and pause)."""
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        win, panel = self.win, self.win.desks[0].play_panel
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            table = win._deckset.table
            if not table.advance_get():
                self.click(table.advance_btn)
            self.assertTrue(panel.auto_advance(), "the stop needs ⏭ auto-advance")
            if panel.pause_check.isChecked():
                self.click(panel.pause_check)
            first, second = self.song_rows()[:2]
            self.play_row(first)
            self.assertTrue(self.wait_until(
                lambda: win.desks[0].player.playbackState() == playing and win.desks[0].player.duration() > 0))
            panel.stop_combo.setCurrentIndex(panel.stop_combo.findData("this"))
            win.desks[0].player.setPosition(win.desks[0].player.duration() - 1000)
            self.assertTrue(self.wait_until(
                lambda: table.current_play_row == second
                and win.desks[0]._playback.path == self.entry_at(second).path, 8000),
                f"row {table.current_play_row} is on the card, not {second}")
            QTest.qWait(300)
            self.assertNotEqual(win.desks[0].player.playbackState(), playing,
                                "the next title started past the planned stop")
            self.assertIsNone(panel.party_stop.kind, "the stop rule is still armed")
            self.click(win.desks[0]._big_player.pause_btn)
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing),
                            "⏯ did not start the waiting title")
            win.desks[0]._on_stop_btn()

    @needs_audio_device
    def test_the_planned_stop_stays_on_the_panel_until_play_goes_on(self):
        """⏹ Stopped as planned stays on the ▶ panel while the next title waits,
        and the status line still says 📊 Measuring loudness… for that title."""
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        win, panel = self.win, self.win.desks[0].play_panel
        said = []
        win.statusBar().messageChanged.connect(said.append)
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            table = win._deckset.table
            if not table.advance_get():
                self.click(table.advance_btn)
            if panel.pause_check.isChecked():
                self.click(panel.pause_check)
            first, second = self.song_rows()[:2]
            # The silent titles are the same audio in every run, so their
            # loudness is on record after the first one: the waiting title
            # counts as unmeasured here, as a new title would be.
            cache = win.library.cache
            unmeasured = self.entry_at(second).path
            stored = cache.get_lufs
            lufs = mock.patch.object(
                cache, "get_lufs",
                lambda path, touch_disk=True: None if path == unmeasured else stored(path, touch_disk))
            lufs.start()
            self.addCleanup(lufs.stop)
            self.play_row(first)
            self.assertTrue(self.wait_until(
                lambda: win.desks[0].player.playbackState() == playing and win.desks[0].player.duration() > 0))
            panel.stop_combo.setCurrentIndex(panel.stop_combo.findData("this"))
            win.desks[0].player.setPosition(win.desks[0].player.duration() - 1000)
            self.assertTrue(self.wait_until(
                lambda: win.desks[0]._playback.path == self.entry_at(second).path, 8000))
            QTest.qWait(1500)   # several play ticks
            self.assertIn("Stopped as planned", panel.countdown_text,
                          "the stop note left the panel before ⏯")
            self.assertIn("📊 Measuring loudness…", said, "the measuring note never showed")
            self.click(win.desks[0]._big_player.pause_btn)
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing))
            self.assertTrue(self.wait_until(
                lambda: "Stopped as planned" not in panel.countdown_text),
                "the stop note outlived ⏯")
            win.desks[0]._on_stop_btn()

    @needs_audio_device
    def test_a_start_with_the_fader_almost_down_waits_for_the_answer(self):
        """🔈 Music turned almost down: with the fader under 25 % a start holds
        the music and asks; the level picked there is what it plays at."""
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        win = self.win
        p = mock.patch.dict(os.environ)
        p.start()
        self.addCleanup(p.stop)
        os.environ.pop("DANCEPLAYLIST_NO_QUIET_GUARD", None)   # the suite turns it off
        while_asked = []

        def raise_to_75(box):
            while_asked.append(win.desks[0].player.playbackState())
            self.click(next(b for b in box.buttons() if b.text() == "75 %"))

        with self.clicking() as op:
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            win.desks[0]._big_player.vol.setValue(15)
            self.assertAlmostEqual(win._mix.base, 0.15, places=2)
            op.answer(self.titled("🔈 Music volume"), raise_to_75)
            self.click_cell(win._deckset.table, self.song_rows()[0], COL_PLAY)
            self.assertTrue(self.wait_until(lambda: while_asked), "no question at 15 %")
            self.assertNotEqual(while_asked[0], playing, "the music started before the answer")
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing),
                            "the answer did not start the title")
            self.assertAlmostEqual(win._mix.base, 0.75, places=2)
            win.desks[0]._on_stop_btn()

    def test_endless_repeat_holds_the_running_title(self):
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            self.play_row(self.song_rows()[0])
            player = self.win.desks[0]._big_player
            repeat = self.button("Endless repeat of THIS title")
            self.click(repeat)
            self.assertTrue(player.loop_mode())
            self.click(repeat)
            self.assertFalse(player.loop_mode())

    def test_the_presenter_opens_and_esc_closes_it(self):
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            self.click(self.win.desks[0].play_panel.presenter_btn)
            presenter = self.win.presenter
            self.assertIsNotNone(presenter)
            self.assertTrue(presenter.isVisible())
            QTest.keyClick(presenter, Qt.Key.Key_Escape)
            self.assertTrue(self.wait_until(lambda: self.win.presenter is None))
            self.assertFalse(self.win.desks[0].play_panel.presenter_btn.isChecked())

    def test_shift_esc_on_the_presenter_stops_all_music(self):
        """⏹ Stop all: Shift+Esc silences everything, in the main window, on
        the floating cartwall and on the presenter."""
        from PySide6.QtMultimedia import QMediaPlayer
        win = self.win
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            self.play_row(self.song_rows()[0])
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState()
                                            == QMediaPlayer.PlaybackState.PlayingState))
            self.click(win.desks[0].play_panel.presenter_btn)
            presenter = win.presenter
            self.assertIsNotNone(presenter)
            presenter.activateWindow()
            QTest.keyClick(presenter, Qt.Key.Key_Escape, Qt.KeyboardModifier.ShiftModifier)
            self.assertTrue(self.wait_until(
                lambda: win.desks[0].player.playbackState() != QMediaPlayer.PlaybackState.PlayingState),
                "Shift+Esc on the presenter left the music playing")

    def test_panic_holds_the_title_and_play_resumes_it(self):
        from PySide6.QtMultimedia import QMediaPlayer
        state = QMediaPlayer.PlaybackState
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            table = self.win._deckset.table
            row = self.song_rows()[0]
            self.play_row(row)
            player, card = self.win.desks[0].player, self.win.desks[0]._big_player
            self.assertTrue(self.wait_until(
                lambda: player.playbackState() == state.PlayingState))
            self.click(card.panic_btn)
            self.assertTrue(self.wait_until(
                lambda: player.playbackState() == state.PausedState, 8000),
                "⊗ did not bring the title to a hold")
            held = player.position()
            QTest.qWait(300)
            self.assertEqual(player.position(), held, "the hold drifts")
            self.assertEqual(table.current_play_row, row, "⊗ ended or advanced the title")
            self.click(card.pause_btn)
            self.assertTrue(self.wait_until(
                lambda: player.playbackState() == state.PlayingState),
                "⏯ did not resume")
            self.assertGreaterEqual(player.position(), held)
            self.assertEqual(table.current_play_row, row)

    def test_the_music_card_pulled_mid_title_stops_the_music(self):
        # The USB card chosen for the music comes loose while a title runs:
        # the music stops, the desk is told once, the 🔊 badge goes and
        # 🚦 Ready? names the card. ▶ plays on the system default. Plugged
        # back in, the music returns to the card, mid-title too. Real
        # outputs, so it needs two of them.
        from PySide6.QtMultimedia import QMediaDevices, QMediaPlayer
        default = device_id(QMediaDevices.defaultAudioOutput())
        cards = [d for d in QMediaDevices.audioOutputs() if device_id(d) != default]
        if not cards:
            self.skipTest("needs a second audio output next to the default")
        card = cards[0]
        win = self.win
        plug = _Plug(card)
        win.audio_device.devices = plug

        def on(dev_id):
            return device_id(win.desks[0].audio_out.device()) == dev_id

        def badge():
            return win.statusBar().findChild(QAbstractButton, "soundBadge")

        def choose(dlg):
            combo = dlg.output_combos["music"]
            combo.setCurrentIndex(combo.findData(device_id(card).hex()))

        def told():
            return [c for c in toast.call_args_list if card.description() in c.args[1]]

        playing = QMediaPlayer.PlaybackState.PlayingState
        with self.clicking() as op, mock.patch("player.window.main_sound_out.show_toast") as toast:
            self.generate(rounds="1")
            self.edit_settings(op, choose)
            self.assertTrue(self.wait_until(lambda: on(device_id(card)), 5000),
                            "the music never went onto the chosen card")
            self.assertTrue(self.wait_until(lambda: badge() is not None
                                            and badge().isVisible(), 5000))
            self.click(win.mode_play_btn)
            row = self.song_rows()[0]
            self.play_row(row)
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing))

            plug.pulled = True
            win.media_devices.audioOutputsChanged.emit()
            self.assertTrue(on(default), "the music stayed on the pulled card")
            self.assertFalse(badge().isVisible(), "the badge still shows the pulled card")
            self.assertEqual(win.audio_device.unplugged(), [("music", card.description())])
            self.assertEqual(len(told()), 1, toast.call_args_list)
            self.assertIn("has stopped", told()[0].args[1])
            self.assertNotEqual(win.desks[0].player.playbackState(), playing)
            self.assertEqual(win._deckset.table.current_play_row, -1)
            win.audio_device.watch_default()
            self.assertEqual(len(told()), 1, "the next tick told the desk again")
            self.play_row(row)
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing))
            self.assertTrue(on(default))

            plug.pulled = False
            win.media_devices.audioOutputsChanged.emit()
            self.assertTrue(on(device_id(card)), "the music did not come back to the card")
            self.assertTrue(badge().isVisible())
            self.assertEqual(win.audio_device.unplugged(), [])
            self.assertEqual(win.desks[0].player.playbackState(), playing)
            win.desks[0]._on_stop_btn()

    def test_after_a_crash_the_title_on_air_is_cued_again_from_its_start(self):
        # The app dies on the second title of the evening. The next start
        # brings the deck back from the autosave and asks once: yes cues that
        # title on its row from its start, and the first one greys again.
        from PySide6.QtMultimedia import QMediaPlayer

        from player.audio.on_air_note import NOTE
        from player.window.main_resume import EVENING
        from shared.stores import ON_AIR
        self.addCleanup(ON_AIR.remove)

        asked = []

        def yes(box):
            asked.append(box.text())
            self.click(box.button(QMessageBox.StandardButton.Yes))

        with self.clicking() as op:
            self.generate(rounds="1")
            titles = self.titles()
            self.click(self.win.mode_play_btn)
            first, second = self.song_rows()[:2]
            heard = str(self.entry_at(first).path)
            self.play_row(first)
            table = self.win._deckset.table
            self.assertTrue(self.wait_until(
                lambda: self.win.desks[0].player.playbackState()
                == QMediaPlayer.PlaybackState.PlayingState))
            self.win.desks[0].player.setPosition(12_000)
            self.assertTrue(self.wait_until(lambda: heard in table.played_paths, 5000),
                            "the first title never counted as heard")
            self.click(self.button("Next title"))
            self.assertTrue(self.wait_until(lambda: table.current_play_row == second))
            on_air = self.entry_at(second).path
            # The note of the FIRST title is on disk too until the second one's
            # replaces it: wait for the one that names the title on air.
            self.assertTrue(NOTE.flush(10) and self.wait_until(
                lambda: (ON_AIR.read() or {}).get("path") == str(on_air), 15000),
                "the note never named the title on air")
            self.assertTrue(EVENING.flush(10))

            op.answer(lambda w: isinstance(w, QMessageBox)
                      and w.windowTitle() == "Pick up after a crash?", yes)
            # The crash: the window is torn down, but neither saves on quit nor
            # takes the note away. What is on disk is what the evening wrote
            # as it went.
            with (mock.patch.object(self.gui.MainWindow, "_save_on_quit"),
                  mock.patch.object(NOTE, "remove")):
                self.restart()
            self.assertTrue(self.wait_until(lambda: asked, 5000), "nothing was offered")
            self.assertIn(on_air.stem, asked[0])
            table = self.win._deckset.table
            self.assertEqual(self.titles(), titles, "the autosave lost the deck")
            self.assertTrue(self.win._is_playing_mode())
            self.assertEqual(table.current_play_row, second)
            self.assertEqual(self.win.desks[0]._playback.path, on_air)
            self.assertIn(heard, table.played_paths, "the first title is not grey again")
            self.assertFalse(ON_AIR.exists(), "the note is still there for the next start")
            self.click(self.win.desks[0]._big_player.pause_btn)
            self.assertTrue(self.wait_until(
                lambda: self.win.desks[0].player.playbackState()
                == QMediaPlayer.PlaybackState.PlayingState), "⏯ did not start it")
            self.assertLess(self.win.desks[0].player.position(), 5_000, "not from its start")
            self.win.desks[0]._on_stop_btn()

    def test_a_cartwall_pad_plays_over_the_running_title(self):
        from planner.playing import cartwall as pc
        from player.audio.cart_voices import FIRE_GAP_MS
        from player.widgets.cart_pad import CartPadButton
        win = self.win
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            if not win.cart_btn.isChecked():
                self.click(win.cart_btn)
            wall, voices = win.cartwall, win.cart_voices
            self.assertTrue(wall.isVisible(), "🎛 shows no wall")
            key = (wall.current_page(), *next(pc.cells_in_order(wall.grid())))

            def pad() -> CartPadButton:
                # Assigning a sample builds the grid anew: never keep a button.
                return wall.buttons[key]

            # ✏ on, an empty pad browses for its sample, ✏ off again.
            sample = sorted(Path(self.settings["library_dir"]).rglob("*.mp3"))[0]
            self.click(wall.edit_btn)
            with mock.patch.object(QFileDialog, "getOpenFileNames",
                                   lambda *_a, **_kw: ([str(sample)], "")):
                self.click(pad())
            self.assertEqual(Path(wall.pad_at(key).path), sample)
            self.click(wall.edit_btn)

            row = self.song_rows()[0]
            self.play_row(row)
            self.click(pad())
            self.assertTrue(self.wait_until(lambda: voices.is_playing(key)), "the pad is silent")
            self.assertEqual(win._deckset.table.current_play_row, row, "the pad stopped the title")

            pad().setFocus()
            self.key(Qt.Key.Key_Escape, widget=pad())
            self.assertTrue(self.wait_until(lambda: not voices.is_playing(key)),
                            "Esc left the pad running")
            QTest.qWait(FIRE_GAP_MS + 50)    # two fires inside it are one tap
            self.key(Qt.Key.Key_1, Qt.KeyboardModifier.ControlModifier, widget=win)
            self.assertTrue(self.wait_until(lambda: voices.is_playing(key)),
                            "Ctrl+1 did not fire the first pad")
            self.click(pad())
            self.assertTrue(self.wait_until(lambda: not voices.is_playing(key)),
                            "a second tap left the pad running")
            self.assertEqual(win._deckset.table.current_play_row, row)

    def test_the_controller_cursor_walks_the_wall_and_its_push_plays(self):
        """🎛 One knob instead of a button per pad: the cursor steps over the
        empty cells to the next pad, the push plays it. The desk keys run the
        controller's actions, so Ctrl+Alt+PgDown / Return are the knob here."""
        from planner.playing import cartwall as pc
        from player.widgets.cartwall import PICK_GUARD_S
        win = self.win
        with self.clicking():
            self.click(win.mode_play_btn)
            if not win.cart_btn.isChecked():
                self.click(win.cart_btn)
            wall, voices = win.cartwall, win.cart_voices
            cells = list(pc.cells_in_order(wall.grid()))
            first, third = ((wall.current_page(), *cells[i]) for i in (0, 2))
            samples = sorted(Path(self.settings["library_dir"]).rglob("*.mp3"))[:2]
            # ✏ on, two pads with a hole between them, ✏ off again.
            self.click(wall.edit_btn)
            for key, sample in zip((first, third), samples, strict=True):
                with mock.patch.object(QFileDialog, "getOpenFileNames",
                                       lambda *_a, s=sample, **_kw: ([str(s)], "")):
                    self.click(wall.buttons[key])
            self.click(wall.edit_btn)

            ctrl_alt = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
            self.key(Qt.Key.Key_PageDown, ctrl_alt, widget=win)
            self.assertTrue(wall.buttons[first].picked, "the first turn shows no cursor")
            self.key(Qt.Key.Key_PageDown, ctrl_alt, widget=win)
            self.assertTrue(wall.buttons[third].picked, "the cursor stopped on the hole")
            # The push right after a turn is ignored; that guard is timed on a
            # clock held by hand in tests.player.test_cartwall_pick, since here
            # a busy machine can stretch two key presses past it.
            QTest.qWait(int(PICK_GUARD_S * 1000) + 50)
            self.key(Qt.Key.Key_Return, ctrl_alt, widget=win)
            self.assertTrue(self.wait_until(lambda: voices.is_playing(third)),
                            "the push left the pad under the cursor silent")
            self.assertFalse(voices.is_playing(first))
            self.click(wall.buttons[third])
            self.assertTrue(self.wait_until(lambda: not voices.is_playing(third)),
                            "a tap left the pad running")

    def test_a_background_pad_dips_under_the_first_title(self):
        """🎶 The first deck is wired at start-up, not by a crossfade swap —
        the bed has to hear that one too."""
        win = self.win
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            voices = win.cart_voices
            self.play_row(self.song_rows()[0])
            self.assertTrue(self.wait_until(lambda: voices.bg_target == 0.0),
                            "the running title left background pads up")
            win.desks[0]._on_stop_btn()
            self.assertTrue(self.wait_until(lambda: voices.bg_hold.isActive()
                                            or voices.bg_target == 1.0),
                            "⏹ never lets background pads back up")

    def test_a_paso_doble_stops_on_the_highlight_marked_by_hand(self):
        from PySide6.QtMultimedia import QMediaPlayer
        state = QMediaPlayer.PlaybackState
        win, panel = self.win, self.win.desks[0].play_panel
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            self.assertTrue(panel.pd_highlight_stop(), "🐂 is off out of the box")
            table, player, card = win._deckset.table, win.desks[0].player, win.desks[0]._big_player
            row = next(r for r in self.song_rows() if self.entry_at(r).dance == "PD")
            path = self.entry_at(row).path
            self.addCleanup(lambda: (win.library.cache.clear_pd_highlights(path),
                                     win.library.cache.save()))
            self.play_row(row)
            self.assertTrue(self.wait_until(
                lambda: player.playbackState() == state.PlayingState))

            # ✏️ holds the music and suspends the stop; scrub to the crash, 🎯.
            self.click(panel.pd_edit_btn)
            self.assertTrue(self.wait_until(
                lambda: player.playbackState() == state.PausedState),
                "✏️ Edit highlights left the music running")
            self.assertIsNone(win.desks[0].pd_stop_at, "the stop is armed while editing")
            player.setPosition(6000)
            self.assertTrue(self.wait_until(lambda: abs(player.position() - 6000) < 100))
            self.click(panel.pd_learn_btn)
            [mark] = win.pd_highlights[str(path)]
            self.assertAlmostEqual(mark, 6.0, delta=0.1)
            self.assertTrue(win.library.cache.is_pd_manual(path))

            # ✔ arms the stop, and the first time it comes the music waits on it.
            self.click(panel.pd_edit_btn)
            self.assertEqual(win.desks[0].pd_stop_at, mark)
            player.setPosition(4000)
            self.click(card.pause_btn)
            self.assertTrue(self.wait_until(
                lambda: player.playbackState() == state.PlayingState))
            self.assertTrue(self.wait_until(
                lambda: player.playbackState() == state.PausedState, 6000),
                "the stop did not hold the music to be checked")
            self.assertGreaterEqual(player.position(), 5800)
            self.assertEqual(table.current_play_row, row)

            # From here on the highlight ends the Paso Doble.
            self.click(card.pause_btn)
            self.assertTrue(self.wait_until(lambda: win.desks[0]._playback.path != path, 3000),
                            "the Paso Doble ran on past its highlight")

    def cha_cha_row(self) -> int:
        """The Cha Cha: its clip is named after its code, as not every
        dance's is (the Samba's "SA" speaks SB.mp3)."""
        return next(r for r in self.song_rows() if self.entry_at(r).dance == "CC")

    def voice(self, secs: float = 0.6) -> list[list[str]]:
        """🔈 The recorded announcements, played to nobody: each call notes
        the clips it would play, in order, and speaks for `secs`."""
        ann, said = self.win.desks[0].announcer, []

        def play_clips(clips):
            said.append([c.stem for c in clips])
            ann._set_speaking(True)
            QTimer.singleShot(int(secs * 1000), lambda: ann._set_speaking(False))
            return True
        p = mock.patch.object(ann, "_play_clips", play_clips)
        p.start()
        self.addCleanup(p.stop)
        return said

    def test_the_dance_is_named_over_its_first_bars(self):
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        win, panel = self.win, self.win.desks[0].play_panel
        said = self.voice()
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            self.assertFalse(panel.pause_check.isChecked())
            self.click(panel.announce_check)
            self.assertFalse(panel.announce_wait())
            self.play_row(self.cha_cha_row())
            self.assertTrue(self.wait_until(lambda: said), "the title started uncalled")
            # The bare dance, not "Nächster Tanz: …": it is starting now.
            self.assertEqual(said, [["CC"]])
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing))
            self.assertLess(win._mix.duck_target, 1.0, "the music is not ducked under the voice")
            self.assertTrue(self.wait_until(lambda: win._mix.duck_target == 1.0),
                            "the music stays down after the call")

    def test_before_the_music_starts_the_title_waits_for_the_call(self):
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        win, panel = self.win, self.win.desks[0].play_panel
        said = self.voice(secs=0.8)
        with self.clicking() as op:
            self.generate(rounds="1")

            # ⚙ Settings → ▶ Player: the dance is named before the music.
            def wait_first(dlg):
                tree = dlg.tree
                player = next(tree.topLevelItem(n) for n in range(tree.topLevelItemCount())
                              if "Player" in tree.topLevelItem(n).text(0))
                QTest.mouseClick(tree.viewport(), Qt.MouseButton.LeftButton,
                                 Qt.KeyboardModifier.NoModifier,
                                 tree.visualItemRect(player).center())
                self.click(dlg.lead_wait_radio)
                self.click(dlg.findChild(QDialogButtonBox).button(
                    QDialogButtonBox.StandardButton.Ok))
            op.answer(self.titled("⚙  Settings"), wait_first)
            self.click(win.cfg.settings_btn)
            self.assertTrue(self.wait_until(lambda: not op.script), op.script)

            self.click(win.mode_play_btn)
            self.click(panel.announce_check)
            self.assertTrue(panel.announce_wait())
            self.play_row(self.cha_cha_row())
            self.assertTrue(self.wait_until(lambda: said), "the title started uncalled")
            self.assertEqual(said, [["CC"]])
            while win.desks[0].announcer.speaking:
                self.assertNotEqual(win.desks[0].player.playbackState(), playing,
                                    "the music came in under the call")
                QTest.qWait(10)
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing),
                            "the music never followed the call")

    @needs_audio_device
    def test_the_pause_calls_the_next_dance_before_it_starts(self):
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        win, panel = self.win, self.win.desks[0].play_panel
        said = self.voice(secs=0.5)
        with self.clicking():
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            self.click(panel.announce_check)
            # The lead is opt-in (announce_lead, off by default); this test wants it said.
            panel.set_announce_style(replace(panel.announce_style, lead=True))
            self.click(panel.pause_check)
            panel.pause_spin.setValue(2)
            rows = self.song_rows()
            cha_cha = self.cha_cha_row()
            before = rows[rows.index(cha_cha) - 1]
            self.play_row(before)
            self.assertTrue(self.wait_until(lambda: win.desks[0].player.playbackState() == playing))
            # No pause led to this title, so it names its own dance.
            self.assertEqual(said, [["SB"]], "a start no pause led to was not called")
            said.clear()
            self.click(win.desks[0]._big_player.topause_btn)
            self.assertTrue(self.wait_until(lambda: said), "the pause called nothing")
            self.assertEqual(said, [["next_dance", "CC"]])
            self.assertTrue(self.wait_until(
                lambda: win._deckset.table.current_play_row == cha_cha, 8000),
                "the next title never came")
            self.assertFalse(win.desks[0].announcer.speaking, "the title came in over the call")

    def test_played_titles_lists_both_plays_in_order_and_saves_them(self):
        from PySide6.QtMultimedia import QMediaPlayer
        state = QMediaPlayer.PlaybackState
        win = self.win
        report = self.out / "played.csv"
        seen, left = [], []
        with self.clicking() as op:
            self.generate(rounds="1")
            self.click(win.mode_play_btn)
            first, second = self.song_rows()[:2]
            # Scrubbed past the 10 s a title has to run to count as heard; the
            # first one further, so the two starts lie seconds apart.
            for row, at_ms in ((first, 12000), (second, 10500)):
                path = Path(self.entry_at(row).path)
                self.play_row(row)
                self.assertTrue(self.wait_until(
                    lambda: win.desks[0]._playback.path == path
                    and win.desks[0].player.playbackState() == state.PlayingState))
                win.desks[0].player.setPosition(at_ms)
                self.assertTrue(self.wait_until(lambda: win.desks[0].played_marked),
                                f"row {row} was never logged")
            self.click_cell(win._deckset.table, second, COL_PLAY)     # ⏸ before its end
            self.assertTrue(self.wait_until(
                lambda: win.desks[0].player.playbackState() == state.PausedState))

            def look(dlg):
                table = dlg.plays_table
                seen.extend(table.item(r, 2).text() for r in range(table.rowCount()))
                with mock.patch.object(QFileDialog, "getSaveFileName",
                                       lambda *_a, **_kw: (str(report), "")):
                    self.click(dlg.save_btn)
                self.click(dlg.delete_btn)
                left.append(dlg.evening_list.count())
                dlg.reject()
            op.pick("📜  Played titles…")
            op.answer(self.titled("📜 Played titles"), look)
            self.click(win.help_btn)
            self.assertTrue(self.wait_until(lambda: not op.script), op.script)
        titles = [self.entry_at(r).title for r in (first, second)]
        # The evening holds what the earlier scenarios of this run played too.
        self.assertEqual(seen[-2:], titles)
        rows = list(csv.reader(report.read_text(encoding="utf-8-sig").splitlines(),
                               delimiter=";"))
        self.assertEqual(rows[0][3], "Title")
        self.assertEqual([r[3] for r in rows[1:]], seen)
        self.assertEqual(left, [0], "🗑 left the evening in the log")

    def test_the_preview_player_closes_with_ctrl_w_and_ctrl_x(self):
        from PySide6.QtMultimedia import QMediaPlayer
        state = QMediaPlayer.PlaybackState
        win = self.win
        # 📚 plays on the 🎧 pre-listen player and its own mini player, never
        # the main one (474ae96).
        cue = win._cue_player()
        preview, player = cue.view, cue.media_player
        lib = win.lib_browser.table
        win.show()
        win.activateWindow()
        self.assertTrue(self.wait_until(lambda: QApplication.activeWindow() is win),
                        "the window never became active")
        with self.clicking():
            self.assertTrue(win.lib_btn.isChecked(), "📚 is hidden out of the box")
            self.assertGreater(lib.rowCount(), 1)
            # ▶ in a row, then Space on the selected one: each opens the mini
            # player; Ctrl+W, then Ctrl+X close it and stop the music.
            for start, key in ((lambda: self.click_cell(lib, 0, 0), Qt.Key.Key_W),
                               (lambda: (lib.selectRow(1),
                                         self.key(Qt.Key.Key_Space, widget=lib)),
                                Qt.Key.Key_X)):
                start()
                self.assertTrue(self.wait_until(
                    lambda: preview.isVisible()
                    and player.playbackState() == state.PlayingState),
                    "the preview did not open playing")
                self.key(key, Qt.KeyboardModifier.ControlModifier, widget=lib)
                self.assertTrue(self.wait_until(lambda: not preview.isVisible()),
                                f"Ctrl+{key.name[-1]} left the mini player open")
                self.assertEqual(player.playbackState(), state.StoppedState)
            self.assertTrue(win.isVisible(), "Ctrl+W closed the app")

    def test_a_quick_second_preview_keeps_the_mini_player(self):
        """A second ▶ right after the first moves the pre-listen to the
        second title, and its mini player stays open for it."""
        from PySide6.QtMultimedia import QMediaPlayer
        win = self.win
        cue = win._cue_player()
        preview = cue.view
        lib = win.lib_browser.table
        second = lib.item(1, 0).data(Qt.ItemDataRole.UserRole)
        win.show()
        with self.clicking():
            self.click_cell(lib, 0, 0)
            self.click_cell(lib, 1, 0)
            self.assertTrue(self.wait_until(
                lambda: cue.path == Path(second)
                and cue.media_player.playbackState()
                == QMediaPlayer.PlaybackState.PlayingState),
                "the second title did not start")
            QTest.qWait(300)
            self.assertTrue(preview.isVisible(),
                            "the mini player vanished under the second title")
            self.assertEqual(preview.title(), Path(second).stem)
            self.assertIsNone(win.desks[0]._playback.path, "📚 reached the main player")
            cue.stop()

    def test_notes_typed_while_a_title_plays_leave_the_music_alone(self):
        """📝 Ctrl+Shift+N during a title: the line typed into the sheet,
        spaces and all, keeps the title playing; Esc hands the keyboard back
        to the deck with the sheet still open; 📝 hides it. The next start
        brings the text back."""
        ctrl_shift = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier
        line = "Couple 112 asks for a slower Rumba"
        self.win.show()
        self.win.activateWindow()
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            table = self.win._deckset.table
            row = self.song_rows()[0]
            self.play_row(row)
            dock = self.win.notepad_dock
            self.key(Qt.Key.Key_N, ctrl_shift)
            self.assertTrue(dock.isVisible(), "Ctrl+Shift+N opened no sheet")
            self.assertIs(QApplication.focusWidget(), dock.pane.edit)
            QTest.keyClicks(dock.pane.edit, line)
            QTest.qWait(50)
            self.assertEqual(table.current_play_row, row, "a space in the sheet stopped the title")
            self.assertEqual(dock.pane.edit.toPlainText(), line)
            self.key(Qt.Key.Key_Escape, widget=dock.pane.edit)
            self.assertIs(QApplication.focusWidget(), self.win.focused_table)
            self.assertTrue(dock.isVisible(), "Esc closed the sheet")
            self.click(dock.button)
            self.assertFalse(dock.isVisible(), "📝 left the sheet open")
            self.win.desks[0]._on_stop_btn()
        self.restart()
        with self.clicking():
            self.assertEqual(self.win.notepad_dock.pane.sheet().strip(), line)


if __name__ == "__main__":
    unittest.main()
