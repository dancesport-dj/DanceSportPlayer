"""🎛 A pad's tooltip names its ticked options and what they do on air.

Marcel 2026-12-06: "the cartpads tooltip should state the checked options
and what it means for playback". The face only shows marks (🔁 ↓ ♫ 🅂 50%);
the tooltip spells each one out, one line per option that is on.
"""
import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pad_tip_"))

from PySide6.QtWidgets import QApplication

from planner.playing.cartwall import CartPad
from player.widgets import cart_pad as cp
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)


class PadOptionsTooltipTest(unittest.TestCase):

    def tip(self, **options):
        button = cp.CartPadButton((0, 0, 0))
        self.addCleanup(reap_widget, button)
        button.set_pad(CartPad(path="C:/samples/tusch.mp3", **options))
        return button.toolTip()

    # ===== Acceptance criteria =====

    def test_every_ticked_option_is_spelled_out(self):
        tip = self.tip(loop=True, duck=True, duck_pads=True, stops_others=True,
                       skip_silence=True)
        for line in ("🔁 Endless repeat: plays over and over until tapped again or ⏹",
                     "↓ Pulls the main music down while it plays",
                     "↓ Pulls the other pads down while it plays",
                     "🅂 Stops the other pads when it starts",
                     "🔇 Starts where the music does and ends where it stops"):
            with self.subTest(line=line):
                self.assertIn(line, tip)

    def test_a_background_pad_says_it_steps_aside_for_a_title(self):
        tip = self.tip(background=True, duck=False)
        self.assertIn("🎶 Background: steps aside while a title plays, "
                      "back in the pauses", tip)

    def test_an_option_that_is_off_is_not_mentioned(self):
        tip = self.tip(duck=False)
        for word in ("Endless", "Pulls", "Background", "Stops the other",
                     "Starts where", "Plays at", "Own fade-out"):
            with self.subTest(word=word):
                self.assertNotIn(word, tip)

    # ===== Core behavior =====

    def test_a_trimmed_level_and_an_own_fade_are_named(self):
        tip = self.tip(volume=0.5, fade_ms=500, duck=False)
        self.assertIn("🔉 Plays at 50 % of its level", tip)
        self.assertIn("⏱ Own fade-out: 0.5 s", tip)

    def test_an_own_fade_of_zero_is_a_hard_cut(self):
        self.assertIn("⏱ Own fade-out: hard cut", self.tip(fade_ms=0, duck=False))

    def test_a_loop_names_its_own_crossover(self):
        self.assertIn("🔁 Own crossover: 2 s",
                      self.tip(loop=True, cross_ms=2000, duck=False))

    # ===== Coverage and null checks =====

    def test_a_background_pad_does_not_claim_to_pull_the_music_down(self):
        """`duck` stays stored on a 🎶 pad but does nothing: the face shows
        no ↓ for it either."""
        self.assertNotIn("Pulls the main music", self.tip(background=True, duck=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
