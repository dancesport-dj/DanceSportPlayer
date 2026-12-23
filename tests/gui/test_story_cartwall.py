#!/usr/bin/env python3
"""User stories: the pads of the 🎛 cartwall.

Run:  py -m unittest tests.gui.test_story_cartwall -v

On a real MainWindow (see tests/gui/story_support.py), every pad set the way
it is set by hand (✏, right-click, ⚙ Settings…):

- 🅂 a fanfare at its own level and fade that stops the other pads;
- 🔁 a loop that goes round without a gap, or with a hard cut;
- 🔇 a jingle that starts and ends with its music, not with its file;
- 🎶 a background pad that gives way to a title;
- ⌨ a key of its own that works from every page.

The 🎶 queue in the pause is in test_story_between, a jingle that ducks the
music and the other pads in test_story_sound.
"""

import time
import unittest

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialogButtonBox

from tests.gui.monkey_support import needs_audio_device

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.story_support import StoryDesk


class CartwallStoryTest(StoryDesk):
    """Samples on pads, set up and played."""

    @property
    def voices(self):
        return self.win.cart_voices

    def pad_to(self, key, left_ms: int):
        """The pad `left_ms` before the end of its file, as if it had played there."""
        player = self.voices._voice_for(key).player
        self.until(lambda: player.duration() > 0, "the sample never opened")
        player.setPosition(player.duration() - left_ms)

    def sounding(self, key):
        self.until(lambda: self.pad_level(key) > 0, "the pad is silent")

    def rounds_sounding(self) -> int:
        """How many players of the wall are heard right now."""
        return sum(self.running(v.player) and v.out.volume() > 0 for v in self.voices.pool)

    # ===== Acceptance criteria =====

    @needs_audio_device
    def test_the_fanfare_has_the_room_to_itself(self):
        """As a DJ I give the fanfare a name, a level and a long fade, and let
        it stop the other pads; that is how it is after a restart too."""
        def settings(dlg):
            dlg.label.setText("")
            QTest.keyClicks(dlg.label, "Fanfare")
            dlg.vol.setValue(40)
            self.tick(dlg.fade_own)
            dlg.fade.setValue(3000)
            self.tick(dlg.stops_others)

        with self.clicking() as op:
            self.click(self.win.mode_play_btn)
            music, fanfare = self.load_pads(2)
            self.edit_pad(op, fanfare, settings)
            self.assertIn("Fanfare", self.win.cartwall.buttons[fanfare]._title.text())
            self.tap(music)
            self.sounding(music)
            full = self.pad_level(music)
            self.tap(fanfare)
            self.sounding(fanfare)
            self.assertAlmostEqual(self.pad_level(fanfare), 0.4 * full, places=2)
            self.until(lambda: self.pad_level(music) == 0, "the other pad plays on")

            tapped = time.monotonic()
            self.tap(fanfare)
            self.until(lambda: self.pad_level(fanfare) == 0, "the fanfare did not stop")
            self.assertGreater(time.monotonic() - tapped, 2.0,
                               "it went down over the wall's fade, not its own")

        self.restart()
        with self.clicking():
            if not self.win.cart_btn.isChecked():
                self.click(self.win.cart_btn)
            self.assertIn("Fanfare", self.win.cartwall.buttons[fanfare]._title.text())
            self.tap(fanfare)
            self.sounding(fanfare)
            self.assertAlmostEqual(self.pad_level(fanfare), 0.4 * full, places=2)

    @needs_audio_device
    def test_the_atmosphere_gives_way_to_the_title(self):
        """As a DJ I have an atmosphere on a 🎶 pad: it goes silent when a
        title starts and comes back when the music stops. Set to pause, it
        goes on from where it was."""
        def pausing(dlg):
            combo = dlg.cart_bg_combo
            combo.setCurrentIndex(combo.findData("pause"))

        with self.clicking() as op:
            first, second = self.open_evening()[:2]
            self.auto(False)
            pad = self.load_pads(1)[0]
            self.edit_pad(op, pad, lambda dlg: self.tick(dlg.background))
            self.tap(pad)
            self.sounding(pad)
            player = self.voices._voice_for(pad).player
            self.start(first)
            self.until(lambda: self.pad_level(pad) == 0, "the atmosphere plays under the title")
            self.assertTrue(self.running(player), "it runs on, silently")
            self.desk._on_stop_btn()
            self.until(lambda: self.pad_level(pad) > 0.3, "the atmosphere did not come back")

            self.click(self.win.mode_plan_btn)
            self.edit_settings(op, pausing)
            self.click(self.win.mode_play_btn)
            player.setPosition(8000)
            self.start(second)
            self.until(lambda: not self.running(player), "the atmosphere was not paused")
            held = player.position()
            self.assertGreaterEqual(held, 7900)
            self.desk._on_stop_btn()
            self.until(lambda: self.pad_level(pad) > 0.3, "the atmosphere did not come back")
            self.assertGreaterEqual(player.position(), held, "it began again")

    # ===== Core behavior =====

    @needs_audio_device
    def test_the_bed_under_the_ceremony_never_ends(self):
        """As a DJ I loop a short bed: the next round comes up while the last
        one goes down, until I tap it off. On "hard" it starts over at once."""
        def looping(dlg):
            self.tick(dlg.loop)
            self.tick(dlg.cross_own)
            dlg.cross.setValue(1000)

        def hard(dlg):
            combo = dlg.cart_loop_mode_combo
            combo.setCurrentIndex(combo.findData("hard"))

        with self.clicking() as op:
            self.click(self.win.mode_play_btn)
            bed = self.load_pads(1)[0]
            self.edit_pad(op, bed, looping)
            self.tap(bed)
            self.sounding(bed)
            full = self.pad_level(bed)
            self.pad_to(bed, 1600)
            self.until(lambda: self.rounds_sounding() == 2, "no crossover into the next round")
            self.until(lambda: self.rounds_sounding() == 1, "the last round never went down")
            self.until(lambda: self.pad_level(bed) >= full, "the next round stayed lower")
            self.assertLess(self.voices._voice_for(bed).player.position(), 8000)

            self.click(self.win.mode_plan_btn)
            self.edit_settings(op, hard)
            self.click(self.win.mode_play_btn)
            self.pad_to(bed, 600)
            self.until(lambda: self.voices._voice_for(bed).player.position() < 5000,
                       "no next round")
            self.sounding(bed)
            self.assertEqual(self.rounds_sounding(), 1)
            self.tap(bed)
            self.until(lambda: self.rounds_sounding() == 0, "a tap did not end the loop")

    @needs_audio_device
    def test_a_jingle_sounds_on_the_tap(self):
        """As a DJ I have a jingle with dead air around it: with 🔇 it starts
        where its music starts and is over when the music is."""
        with self.clicking() as op:
            self.click(self.win.mode_play_btn)
            pad = self.load_pads(1)[0]
            self.edit_pad(op, pad, lambda dlg: self.tick(dlg.skip_silence))
            path = self.win.cartwall.pad_at(pad).path
            # What the look at the file answers (it needs a child process).
            self.voices.set_edges(path, [[0.0, 3.0], [10.0, 20.0]])
            self.tap(pad)
            self.sounding(pad)
            player = self.voices._voice_for(pad).player
            self.until(lambda: player.position() > 0, "the jingle does not run")
            self.assertGreaterEqual(player.position(), 2900, "dead air first")
            player.setPosition(9500)
            self.until(lambda: self.pad_level(pad) == 0,
                       "the jingle holds on to its dead air", 4000)

    @needs_audio_device
    def test_the_applause_has_a_key_that_works_from_every_page(self):
        """As a DJ I teach the applause pad a key of my keypad; the window
        tells me when another pad has it, and the key works whichever page of
        the wall is on show."""
        def teach(dlg):
            (_k1, applause, _w), (_k2, other, warning) = dlg.wall.pad_pickers
            for picker in (applause, other):
                self.click(picker.learn)
                self.key(Qt.Key.Key_F13, widget=picker.edit)
            self.assertIn("already used by", warning.text())
            self.assertIn("1 key claimed twice", dlg.wall.clash.text())
            other.set_sequence("")
            other.changed.emit()
            self.assertEqual(warning.text(), "")
            self.click(dlg.findChild(QDialogButtonBox).button(
                QDialogButtonBox.StandardButton.Ok))

        with self.clicking() as op:
            self.click(self.win.mode_play_btn)
            wall = self.win.cartwall
            applause, _other = self.load_pads(2)
            op.answer(self.titled("⌨  Keys"), teach)
            op.pick("⌨  Shortcuts…")
            self.right_click_pad(applause)
            self.until(lambda: not op.script, "the keys never opened")

            self.click(wall.next_btn)
            self.assertEqual(wall.current_page(), 1)
            self.at_the_keyboard()
            self.key(Qt.Key.Key_1, Qt.KeyboardModifier.ControlModifier, widget=self.win)
            self.assertEqual(self.rounds_sounding(), 0, "Ctrl+1 is the page's first slot")
            self.key(Qt.Key.Key_F13, widget=self.win)
            self.sounding(applause)


if __name__ == "__main__":
    unittest.main()
