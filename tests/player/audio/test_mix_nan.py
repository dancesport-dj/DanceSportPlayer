"""🔊 A broken factor (NaN) is silence, never full volume.

Run:  py -m unittest tests.player.audio.test_mix_nan -v

Review 2026-11-29: the clamp was max(0.0, min(1.0, v)), and min(1.0, nan)
is 1.0. A NaN from a broken measurement went out as full scale, the blast
the clamp is there to stop.
"""
import unittest

from player.audio.mix import OutputMix

NAN = float("nan")


class NanLevelTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_a_nan_factor_silences_the_deck(self):
        mix = OutputMix()
        mix.fade = NAN
        self.assertEqual(mix.deck(), 0.0)

    def test_a_nan_fader_is_stored_as_silence(self):
        self.assertEqual(OutputMix(base=NAN, cart=NAN).base, 0.0)
        self.assertEqual(OutputMix(base=NAN, cart=NAN).cart, 0.0)


if __name__ == "__main__":
    unittest.main()
