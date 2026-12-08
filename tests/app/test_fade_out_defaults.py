"""Every fade-out of the music defaults to three seconds.

Marcel 2026-12-06: "check if all fadeouts have default of 3s". The playlist
fade-out was 3 s already, and a fade by hand follows it (0 = the playlist's
own). The ✂️ fade of a file ending in full sound was 2 s.

A cartwall pad tapped again or stopped by ⏹ stays at 1 s: "keep beds at
1s, thats fine".

Not a fade-out, and so not here: the 🎶 bed's dip as a title starts (it
must be quiet before the first note), a looping pad's restart dip, and the
0.3 s ramp of the desk's 🔊 steps.
"""
import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_fade_defaults_"))

from PySide6.QtWidgets import QApplication

from planner.playing import cartwall as pc
from planner.settings_defaults import DEFAULTS
from player.audio import mix

app = QApplication.instance() or QApplication(sys.argv)


class FadeOutDefaultsTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_playlist_fade_out_is_three_seconds(self):
        self.assertEqual(DEFAULTS["fade_secs"], 3)

    def test_a_fade_by_hand_follows_it(self):
        self.assertEqual(mix.hand_fade_secs({}, DEFAULTS["fade_secs"]), 3)

    def test_a_file_ending_in_full_sound_fades_over_three_seconds(self):
        self.assertEqual(mix.hard_end_fade_secs({}), 3.0)

    def test_a_cartwall_pad_still_lets_go_over_one_second(self):
        self.assertEqual(pc.DEFAULT_FADE_MS, 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
