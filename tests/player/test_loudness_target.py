#!/usr/bin/env python3
"""Tests for 🔊 where loudness equalization lands the evening.

Run:  py -m unittest tests.player.test_loudness_target -v

Equalizing tracks against each other works at any target — the whole set moves
together, and the hall level is set at the amplifier afterwards. What the target
DOES decide is how far below full scale the music leaves the sound card, and a
card's noise floor does not come down with it: every dB of attenuation here is a
dB of hiss the amplifier makes up for on the way to the PA.

So the target is a trade, not a taste. Too low and a hissy onboard output puts
that hiss on the PA; too high and the boost side clips. The true peak measured
beside the loudness caps the gain at −1 dBTP — where it is on record.
"""
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from player.window.main_audio import AudioLevelMixin, AudioLevelWindowMixin
from shared.audio.playback import TARGET_LUFS, TRUE_PEAK_CEILING


def db(gain: float) -> float:
    """A linear factor back in dB, which is how the trade is reasoned about."""
    import math
    return 20 * math.log10(gain)


class _Desk(AudioLevelMixin, AudioLevelWindowMixin):
    """The audio half of the window, reduced to what the gain is worked out from."""
    win = property(lambda self: self)

    def __init__(self, lufs, active: bool = True, tp=None, settings=None):
        # 🔊 Equalize volume is ⚙ Settings → 🔊 Sound & player's one switch.
        self._settings = {"loudness_eq": active, **(settings or {})}
        self.library = SimpleNamespace(
            cache=SimpleNamespace(get_lufs=lambda _p, touch_disk=True: lufs,
                                  get_tp=lambda _p, touch_disk=True: tp))


def _gain(lufs, **kw) -> float:
    return _Desk(lufs, **kw)._loudness_gain("x.mp3")


class LoudnessTargetTest(unittest.TestCase):

    def test_the_target_sits_near_the_music_not_far_under_it(self):
        """−18 threw away 8 dB of the card's range for headroom nothing used;
        −12 would boost a quarter of this library with no peak to clamp to."""
        self.assertGreaterEqual(TARGET_LUFS, -16.0)
        self.assertLessEqual(TARGET_LUFS, -12.0)

    def test_a_typical_dance_track_keeps_most_of_its_level(self):
        """The library's median is −9.9 LUFS: 4748 measured tracks, p75 −8.8.
        Cutting the middle of that by more than 6 dB is 6 dB of hiss."""
        self.assertGreater(db(_gain(-9.9)), -6.0)

    def test_a_quiet_track_is_still_brought_up(self):
        self.assertGreater(_gain(-20.0), 1.0)

    def test_the_boost_cannot_run_away(self):
        """A broken measurement must never blast the hall."""
        self.assertAlmostEqual(db(_gain(-40.0)), 9.0, places=6)

    def test_the_cut_cannot_mute_a_song(self):
        self.assertAlmostEqual(db(_gain(0.0)), -12.0, places=6)

    def test_an_unmeasured_track_plays_as_it_is(self):
        self.assertEqual(_gain(None), 1.0)

    def test_switched_off_nothing_is_touched(self):
        self.assertEqual(_gain(-9.9, active=False), 1.0)


class EqualizeToTest(unittest.TestCase):
    """⚙ Settings → 📊 Equalize to: Marcel found the evening too quiet at
    −14. A louder target cuts the loud majority less; the true-peak cap and
    the +9 dB clamp stay as they are."""

    def test_out_of_the_box_the_target_is_the_shipped_one(self):
        self.assertAlmostEqual(db(_gain(-9.9)), TARGET_LUFS + 9.9, places=6)

    def test_a_louder_target_cuts_less(self):
        louder = _gain(-9.9, settings={"loudness_target": -10.0})
        self.assertAlmostEqual(db(louder), -0.1, places=6)
        self.assertGreater(louder, _gain(-9.9))

    def test_the_peak_cap_holds_at_a_louder_target(self):
        gain = _gain(-20.0, tp=-3.0, settings={"loudness_target": -9.0})
        self.assertAlmostEqual(db(gain), 2.0, places=6)

    # ===== Coverage and null checks =====

    def test_a_broken_target_plays_at_the_shipped_one(self):
        """A hand-edited settings file must not stop a title from loading."""
        for broken in ("loud", None, [], "nan"):
            with self.subTest(broken=broken):
                gain = _gain(-9.9, settings={"loudness_target": broken})
                self.assertAlmostEqual(db(gain), TARGET_LUFS + 9.9, places=6)


class TruePeakCapTest(unittest.TestCase):
    """🔝 No boost past −1 dBTP, and a master already over it comes down."""

    def test_the_ceiling_is_one_db_under_full_scale(self):
        self.assertEqual(TRUE_PEAK_CEILING, -1.0)

    def test_a_boost_stops_at_the_ceiling(self):
        """−20 LUFS wants +6 dB; a peak at −3 dBTP leaves room for 2."""
        self.assertAlmostEqual(db(_gain(-20.0, tp=-3.0)), 2.0, places=6)

    def test_room_enough_leaves_the_boost_alone(self):
        self.assertAlmostEqual(db(_gain(-20.0, tp=-12.0)), 6.0, places=6)

    def test_a_master_over_the_ceiling_is_pulled_down(self):
        """On target already (0 dB), but peaking at +0.5 dBTP: −1.5 dB."""
        self.assertAlmostEqual(db(_gain(TARGET_LUFS, tp=0.5)), -1.5, places=6)

    def test_a_deeper_cut_is_not_lifted(self):
        self.assertAlmostEqual(db(_gain(-9.0, tp=-0.2)), -5.0, places=6)

    def test_a_bogus_peak_cannot_mute_a_song(self):
        """A true peak of +20 dBTP is a broken measurement; the −12 dB floor
        holds for it as it does for a broken loudness."""
        self.assertAlmostEqual(db(_gain(-9.0, tp=20.0)), -12.0, places=6)

    def test_no_peak_on_record_caps_nothing(self):
        self.assertAlmostEqual(db(_gain(-20.0, tp=None)), 6.0, places=6)


class _CountingCache:
    """A cache that counts the lookups that go to the disk (a stat, maybe a
    hash) for the file's fingerprint."""

    def __init__(self, lufs=-9.0, tp=-0.5):
        self.lufs, self.tp = lufs, tp
        self.disk = 0

    def get_lufs(self, _path, touch_disk=True):
        self.disk += touch_disk
        return self.lufs

    def get_tp(self, _path, touch_disk=True):
        self.disk += touch_disk
        return self.tp


class DiskTouchTest(unittest.TestCase):
    """Review item 6: the gain runs on the GUI thread as a title loads. Its
    second lookup asked the disk again for the fingerprint the first one had
    just checked."""

    def test_the_gain_asks_the_disk_once(self):
        desk = _Desk(-9.0, tp=-0.5)
        cache = desk.library.cache = _CountingCache()
        self.assertAlmostEqual(db(desk._loudness_gain("x.mp3")),
                               min(TARGET_LUFS + 9.0, TRUE_PEAK_CEILING + 0.5),
                               places=6)
        self.assertEqual(cache.disk, 1)

    def test_the_loudness_wait_asks_the_disk_once(self):
        desk = _Desk(-9.0)
        cache = desk.library.cache = _CountingCache()
        desk.lufs_failed = set()
        with mock.patch("player.window.main_audio.pendingWork",
                        return_value=SimpleNamespace(lufs_expired=None)):
            self.assertFalse(desk._await_loudness(Path("x.mp3"), True))
        self.assertEqual(cache.disk, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
