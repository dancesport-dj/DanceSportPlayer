#!/usr/bin/env python3
"""User stories: where the evening is heard, and how loud.

Run:  py -m unittest tests.gui.test_story_sound -v

On a real MainWindow (see tests/gui/story_support.py):

- 🔉 the duck button, and a 🎛 jingle that ducks the music and the other pads;
- ⏹ Stop all music from the status bar's profile menu;
- 🎧 the audio profiles, and the pre-listen on headphones of its own (both
  need a second audio output);
- 🎚 the equalizer from the player card, ⏩ the tempo engine, 🔊 the backend;
- ✂️ the fade of a file that stops in full sound, 🔇 the sound card handed
  back while nothing plays, 🔕 the system's own sounds off the speakers.
"""

import os
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtMultimedia import QMediaDevices
from PySide6.QtWidgets import QInputDialog, QMenu, QMessageBox, QPushButton

from gui.dialogs import apply_media_backend
from player.audio import stretch_engines
from player.audio.system_sounds import SystemSoundGuard
from player.widgets.eq_card import EqCardController
from shared.audio.playback import device_id
from tests.gui.monkey_support import needs_audio_device

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.story_support import StoryDesk


class SystemSounds:
    """The system's own dings: on, until someone mutes them."""

    muted = False

    def mute(self):
        self.muted = True
        return "the level before"

    def restore(self, _record):
        self.muted = False


class SoundStoryTest(StoryDesk):
    """The sound of the hall."""

    @property
    def badge(self):
        return self.win.statusBar().findChild(QPushButton, "profileBadge")

    def second_card(self):
        """An output next to the system's default, or the story is skipped."""
        default = device_id(QMediaDevices.defaultAudioOutput())
        card = next((d for d in QMediaDevices.audioOutputs() if device_id(d) != default), None)
        if card is None:
            self.skipTest("needs a second audio output next to the default")
        return card

    @staticmethod
    def choose(combo, data):
        """An entry picked by hand: the box says so, not only that it changed."""
        index = combo.findData(data)
        combo.setCurrentIndex(index)
        combo.activated.emit(index)

    def music_card(self) -> bytes:
        return device_id(self.desk.audio_out.device())

    def on_the_eq_path(self) -> bool:
        """The music goes through the app's own filter, not Qt's output."""
        player = self.desk.player
        return player.audioBufferOutput() is not None and player.audioOutput() is None

    def prelisten(self, op_row: int) -> Path:
        """▶ on a row of the 📚 library."""
        table = self.win.lib_browser.table
        self.click_cell(table, op_row, 0)
        cue = self.win._cue_player()
        self.until(lambda: self.running(cue.media_player), "the pre-listen is silent")
        return cue.path

    # ===== Acceptance criteria =====

    @needs_audio_device
    def test_the_duck_button_makes_room_for_a_word(self):
        """As a DJ I press 🔉 to speak over the music, again for silence, and
        a third time for the full level."""
        with self.clicking() as op:
            self.edit_settings(op, lambda dlg: dlg.duck_spin.setValue(20))
            self.start(self.open_evening()[0])
            full = self.level()
            self.assertGreater(full, 0)
            for level in (0.2 * full, 0, full):
                self.click(self.card.duck_btn)
                self.until(lambda level=level: abs(self.level() - level) < 0.01,
                           lambda level=level: f"{self.level()} is not {level}")
            self.assertTrue(self.running(self.desk.player))

    @needs_audio_device
    def test_a_jingle_is_heard_over_the_music_and_the_other_pads(self):
        """As a DJ I play a jingle over the title and an atmosphere pad: both
        go down as far as I set it, and come back when the jingle ends."""
        def depths(dlg):
            dlg.cart_duck_spin.setValue(20)
            dlg.cart_pad_duck_spin.setValue(30)

        def jingle(dlg):
            self.assertTrue(dlg.duck.isChecked(), "a pad ducks the music out of the box")
            self.tick(dlg.duck_pads)

        with self.clicking() as op:
            self.edit_settings(op, depths)
            rows = self.open_evening()
            atmosphere, call = self.load_pads(2)
            self.edit_pad(op, atmosphere, lambda dlg: self.tick(dlg.duck))
            self.edit_pad(op, call, jingle)
            self.start(rows[0])
            full = self.level()
            self.tap(atmosphere)
            self.until(lambda: self.pad_level(atmosphere) > 0, "the pad is silent")
            pad_full = self.pad_level(atmosphere)
            self.assertEqual(self.level(), full, "a pad that ducks nothing ducked the music")

            self.tap(call)
            self.until(lambda: abs(self.level() - 0.2 * full) < 0.01,
                       "the music did not go down for the jingle")
            self.until(lambda: abs(self.pad_level(atmosphere) - 0.3 * pad_full) < 0.01,
                       "the other pad did not go down for the jingle")
            self.tap(call)
            self.until(lambda: abs(self.level() - full) < 0.01, "the music stayed down")
            self.until(lambda: abs(self.pad_level(atmosphere) - pad_full) < 0.01,
                       "the other pad stayed down")

    @needs_audio_device
    def test_stop_all_music_silences_everything_at_once(self):
        """As a DJ I need silence now: 🎧 in the status bar, ⏹ Stop all music,
        and the title, the pads and my pre-listen are all quiet."""
        with self.clicking() as op:
            rows = self.open_evening()
            pad = self.load_pads(1)[0]
            self.start(rows[0])
            self.tap(pad)
            self.until(lambda: self.pad_level(pad) > 0, "the pad is silent")
            self.prelisten(0)
            self.assertIsNotNone(self.on_air(), "the pre-listen took the title's place")

            op.answer(lambda w: isinstance(w, QMenu) and bool(w.findChildren(QPushButton)),
                      lambda menu: self.click(next(b for b in menu.findChildren(QPushButton)
                                                   if b.text() == "⏹ Stop all music")))
            self.click(self.badge)
            self.assertFalse(op.script, "the badge opened no menu")
            self.assertIsNone(self.on_air())
            self.assertEqual(self.pad_level(pad), 0)
            self.assertFalse(self.running(self.win._cue_player().media_player))

    @needs_audio_device
    def test_the_music_moves_to_the_small_hall_in_mid_title(self):
        """As a DJ with a second room I save its output as a profile at home;
        on the evening I switch with the status bar while a title runs, and
        the rehearsal profile tells me that the hall hears nothing."""
        card = self.second_card()
        hall = device_id(QMediaDevices.defaultAudioOutput())

        def small_hall(dlg):
            with mock.patch.object(QInputDialog, "getText",
                                   lambda *_a, **_kw: ("Small hall", True)):
                self.click(dlg.profile_save_btn)
            self.choose(dlg.output_combos["music"], device_id(card).hex())
            self.choose(dlg.profile_combo, "Main")

        with self.clicking() as op, \
                mock.patch("player.window.main_player.show_toast") as toast:
            self.edit_settings(op, small_hall)
            self.assertEqual(self.badge.text(), "🔊 Main")
            self.start(self.open_evening()[0])
            title = self.on_air()
            self.play_to(5)
            self.assertEqual(self.music_card(), hall)

            for entry, output in (("🔊 Small hall", device_id(card)), ("🎧 Rehearsal", hall)):
                op.pick(entry)
                self.click(self.badge)
                self.until(lambda output=output: self.music_card() == output,
                           f"{entry} did not move the music")
                self.assertEqual(self.badge.text(), entry)
                self.assertEqual(self.on_air(), title)
                # Qt says 0 for a moment while it opens the other card. Two
                # seconds: a title begun again would not be back here by then.
                self.until(lambda: self.desk.player.position() >= 4900,
                           "the title started again", 2000)

            self.click(self.win.mode_plan_btn)
            self.click(self.win.mode_play_btn)
            self.assertIn("the hall hears nothing",
                          " ".join(str(c.args[1]) for c in toast.call_args_list))

    @needs_audio_device
    def test_the_next_title_is_checked_on_the_headphones(self):
        """As a DJ I listen to a title from the library on my headphones while
        the hall dances on; an output the hall hears is refused."""
        card = self.second_card()
        hall = device_id(QMediaDevices.defaultAudioOutput())

        def on(output):
            return lambda dlg: self.choose(dlg.output_combos["cue"], output.hex())

        with self.clicking() as op:
            self.edit_settings(op, on(device_id(card)))
            self.start(self.open_evening()[0])
            title, full = self.on_air(), self.level()
            cue = self.win._cue_player()
            heard = self.prelisten(3)
            self.assertNotEqual(heard, title)
            self.assertEqual(device_id(cue.audio_output.device()), device_id(card))
            self.assertEqual((self.on_air(), self.music_card(), self.level()),
                             (title, hall, full))

            self.click(self.win.mode_plan_btn)
            self.edit_settings(op, on(hall))
            with mock.patch("player.window.main_player.show_toast") as toast:
                self.click_cell(self.win.lib_browser.table, 4, 0)
            self.assertIn("Pre-listen refused", toast.call_args.args[1])
            self.assertFalse(self.running(cue.media_player), "the hall hears the pre-listen")
            self.assertEqual(self.on_air(), title)

    # ===== Core behavior =====

    @needs_audio_device
    def test_a_boomy_hall_gets_less_bass(self):
        """As a DJ in a hall that booms I open the equalizer from ♪ on the
        player, take the preset, compare with Bypass and turn it off again;
        the title plays on through all of it."""
        self.addCleanup(self.win._settings.pop, "equalizer", None)
        with self.clicking() as op:
            self.start(self.open_evening()[0])
            title = self.on_air()
            self.assertFalse(self.on_the_eq_path())
            op.pick("Equalizer")
            self.click(self.card.tools_btn)
            self.until(lambda: not op.script, "♪ offered no equalizer")
            panel = self.win.findChild(EqCardController).card.panels["music"]

            op.answer(self.titled("Music equalizer"), lambda box: self.click(box.on_btn))
            self.click(panel.on)
            self.until(self.on_the_eq_path, "the music does not go through the equalizer")
            self.assertTrue(self.card.tools_btn.property("lit"))
            route = self.win.audio_device.routes[id(self.desk.player)]
            flat = route.eq_bands
            panel.preset.setCurrentIndex(
                next(i for i in range(panel.preset.count())
                     if "boomy" in panel.preset.itemText(i).lower()))
            panel.preset.activated.emit(panel.preset.currentIndex())
            self.assertLess(sum(b.gain for b in route.eq_bands), sum(b.gain for b in flat))
            self.click(panel.bypass)
            self.assertEqual(route.eq_bands, ())
            self.click(panel.bypass)
            self.assertNotEqual(route.eq_bands, ())

            self.click(panel.on)
            self.until(lambda: not self.on_the_eq_path(), "the equalizer stayed on")
            self.assertFalse(self.card.tools_btn.property("lit"))
            self.until(lambda: self.on_air() == title, "the title stopped")

    @needs_audio_device
    def test_the_tempo_can_be_made_without_a_gap(self):
        """As a DJ who moves the tempo during titles I choose the app's own
        stretch: the music goes through it and follows the fader, and Qt's
        own takes over again when I choose that."""
        self.addCleanup(stretch_engines.set_engine, stretch_engines.chosen())
        with self.clicking() as op:
            rows = self.open_evening()
            for engine, tapped, row in (("signalsmith", True, rows[0]), ("qt", False, rows[1])):
                self.click(self.win.mode_plan_btn)
                self.edit_settings(op, lambda dlg, e=engine: self.choose(
                    dlg.tempo_engine_combo, e))
                self.click(self.win.mode_play_btn)
                self.start(row)
                self.assertIs(self.on_the_eq_path(), tapped, engine)
                before = self.desk.player.playbackRate()
                self.click(self.card.tempo_up_btn)
                self.until(lambda b=before: self.desk.player.playbackRate() > b,
                           f"{engine}: the title did not get faster")
            self.assertEqual(stretch_engines.chosen(), "qt")

    @needs_audio_device
    def test_a_file_cut_off_in_full_sound_ends_softly(self):
        """As a DJ I play a title whose file stops in full sound: it goes down
        over its last seconds instead of being cut off."""
        with self.clicking() as op:
            self.edit_settings(op, lambda dlg: dlg.hard_end_fade_spin.setValue(4.0))
            row = self.open_evening()[0]
            self.auto(False)
            self.start(row)
            full = self.level()
            self.play_out(5.5)
            self.assertAlmostEqual(self.level(), full, places=2)
            # What the look at the file's end answers (it needs a child process).
            self.desk._on_hard_end(str(self.on_air()), True)
            heard = []
            self.desk.audio_out.volumeChanged.connect(heard.append)
            self.until(lambda: self.on_air() is None, "the title never ended", 12_000)
            falling = [v for v in heard if 0 < v < full]
            self.assertGreater(len(falling), 5, "the title was cut off")
            self.assertLess(min(falling), full / 4)

    @needs_audio_device
    def test_the_sound_card_is_let_go_between_titles(self):
        """As a DJ on a laptop whose output hisses I let the app hand the sound
        card back while nothing plays; the next title takes it again."""
        with self.clicking() as op:
            self.edit_settings(op, lambda dlg: self.tick(dlg.release_audio_chk))
            first, second = self.open_evening()[:2]
            self.auto(False)
            self.start(first)
            self.assertFalse(self.win.audio_device.released)
            self.click(self.card.pause_btn)
            self.until(lambda: self.on_air() is None, "⏸ did not pause")
            self.assertFalse(self.win.audio_device.idle_timer.isActive(),
                             "a paused title is resumed: the card stays")
            self.click(self.card.pause_btn)
            self.desk._on_stop_btn()
            self.until(lambda: self.desk.player.audioOutput() is None,
                       "the card is still held", 10_000)
            self.start(second)
            self.assertIs(self.desk.player.audioOutput(), self.desk.audio_out)
            self.assertGreater(self.level(), 0)

    def test_no_mail_ding_over_the_speakers(self):
        """As a DJ I don't want the laptop's own sounds on the speakers: they
        are off all through ▶ Playing and back in 📝 Planning, unless I say
        that they may stay."""
        sounds = SystemSounds()
        self.win.audio_device.system_sounds = SystemSoundGuard(sounds)
        with self.clicking() as op:
            self.edit_settings(op, lambda dlg: self.tick(dlg.mute_sys_chk))
            self.assertFalse(sounds.muted)
            self.click(self.win.mode_play_btn)
            self.assertTrue(sounds.muted, "a ding would go over the speakers")
            self.click(self.win.mode_plan_btn)
            self.assertFalse(sounds.muted, "the laptop stays mute after the evening")
            self.edit_settings(op, lambda dlg: self.tick(dlg.mute_sys_chk))
            self.click(self.win.mode_play_btn)
            self.assertFalse(sounds.muted)

    def test_another_audio_backend_comes_with_the_next_start(self):
        """As a DJ whose titles stutter I choose the other engine: the app
        offers a restart, and the next start plays through it."""
        asked = []

        def later(_parent, title, *_a, **_kw):
            asked.append(title)
            return QMessageBox.StandardButton.No

        with self.clicking() as op, mock.patch.object(QMessageBox, "question", later):
            def other(dlg):
                combo = dlg.backend_combo
                self.choose(combo, combo.itemData(1 - combo.currentIndex()))
            self.edit_settings(op, other)
            self.until(lambda: asked == ["🔊 Audio backend"], lambda: f"asked: {asked}")
        with mock.patch.dict(os.environ):
            before = os.environ.pop("QT_MEDIA_BACKEND", None)
            self.assertNotEqual(apply_media_backend(self.win._settings), before)
            self.assertEqual(os.environ.get("QT_MEDIA_BACKEND"),
                             self.win._settings["media_backend"])


if __name__ == "__main__":
    unittest.main()
