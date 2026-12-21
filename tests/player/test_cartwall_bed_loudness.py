"""🎶 Background pads are equalized like the titles around them.

Marcel 2026-12-06: "Is background music also normalized? It should be."
Before, a 🎶 pad played at its file's own level times its trim, so a loud
bed after a quiet title (or the other way round) jumped in the break. Now a
background pad gets the deck's loudness gain (📊 Equalize volume): from the
library cache when the file was measured, else from a measurement in the
background that is applied as soon as it lands. Jingles keep their own
level: a Tusch is meant to stand out.

Runs on the stub players of test_cartwall_voices.
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_bedlufs_"))

from PySide6.QtWidgets import QApplication

from player.audio import cart_voices
from player.window import main_cartwall
from player.window.main_cartwall import CartwallMixin
from tests.player.test_cartwall_voices import _factory, _pad

app = QApplication.instance() or QApplication(sys.argv)

KEY = (0, 0, 0)
BED = "C:\\samples\\bed.mp3"


class BedLoudnessVoicesTest(unittest.TestCase):

    def setUp(self):
        self.v = cart_voices.CartVoices(voices=4, factory=_factory)
        self.v.set_level(1.0)
        self.v.bg_fire_ms = 0   # no fade-in ramp: the level is there at once
        self.asked = []
        self.v.wantsLoudness.connect(self.asked.append)

    def tearDown(self):
        self.v.shutdown()

    def _volume(self):
        return self.v._voice_for(KEY).out.volume()

    # ===== Acceptance criteria =====

    def test_a_background_pad_plays_at_its_loudness_gain(self):
        pad = _pad(background=True, volume=0.8)
        self.v.set_gain(pad.path, 0.5)
        self.v.fire(KEY, pad)
        self.assertAlmostEqual(self._volume(), 0.4)

    def test_a_gain_that_lands_while_the_bed_plays_applies_at_once(self):
        pad = _pad(background=True, volume=0.8)
        self.v.fire(KEY, pad)
        self.assertAlmostEqual(self._volume(), 0.8)
        self.v.set_gain(pad.path, 0.5)
        self.assertAlmostEqual(self._volume(), 0.4)

    def test_plus_at_full_gives_back_a_db_of_a_playing_beds_cut(self):
        """Owner's request, 2026-12-20: + on the wall at 100 % works like the
        player card's, taking back 1 dB of the cut 📊 put on a bed."""
        pad = _pad(background=True)
        self.v.set_gain(pad.path, 0.5)
        self.v.fire(KEY, pad)
        self.assertTrue(self.v.take_back_cut())
        self.assertAlmostEqual(self._volume(), 0.5 * 10 ** (1 / 20))

    def test_the_cut_comes_back_no_further_than_the_file_level(self):
        pad = _pad(background=True)
        self.v.set_gain(pad.path, 0.95)
        self.v.fire(KEY, pad)
        self.assertTrue(self.v.take_back_cut())
        self.assertAlmostEqual(self._volume(), 1.0)
        self.assertFalse(self.v.take_back_cut())

    # ===== Core behavior =====

    def test_nothing_to_give_back_without_a_cut_bed(self):
        jingle = _pad(volume=0.8)
        self.v.set_gain(jingle.path, 0.5)
        self.v.fire(KEY, jingle)
        self.assertFalse(self.v.take_back_cut())
        self.assertAlmostEqual(self._volume(), 0.8)

    def test_a_bed_fired_anew_starts_from_its_whole_cut(self):
        pad = _pad(background=True)
        self.v.set_gain(pad.path, 0.5)
        self.v.fire(KEY, pad)
        self.v.take_back_cut()
        self.v.stop_all()
        self.v.fire((0, 0, 1), pad)
        self.assertAlmostEqual(self.v._voice_for((0, 0, 1)).out.volume(), 0.5)

    def test_a_jingle_keeps_its_own_level(self):
        pad = _pad(volume=0.8)
        self.v.set_gain(pad.path, 0.5)
        self.v.fire(KEY, pad)
        self.assertAlmostEqual(self._volume(), 0.8)

    def test_an_unmeasured_background_pad_asks_for_its_loudness(self):
        pad = _pad(background=True)
        self.v.fire(KEY, pad)
        self.assertEqual(self.asked, [pad.path])

    def test_every_fire_asks_again_so_a_changed_setting_applies(self):
        """📊 switched on or a new target after the wall loaded: the next
        bed is levelled by the setting of now, not the one at load."""
        pad = _pad(background=True)
        self.v.set_gain(pad.path, 1.0)
        self.v.fire(KEY, pad)
        self.v.stop_all()
        self.v.fire((0, 0, 1), pad)
        self.assertEqual(self.asked, [pad.path, pad.path])

    def test_the_wall_load_asks_for_a_file_once(self):
        self.v.ask_loudness("C:\\samples\\bed.mp3")
        self.v.ask_loudness("C:\\samples\\bed.mp3")
        self.assertEqual(self.asked, ["C:\\samples\\bed.mp3"])

    def test_a_jingle_asks_for_nothing(self):
        self.v.fire(KEY, _pad())
        self.assertEqual(self.asked, [])


class PlusAtFullTest(unittest.TestCase):
    """The wall's + beside its fader, as on the player card."""

    def setUp(self):
        from player.widgets import cartwall as gc
        from tests.qt_test_support import reap_widget
        self.w = gc.CartwallWidget()
        self.addCleanup(reap_widget, self.w)
        self.asked = []
        self.w.louderAtTop.connect(lambda: self.asked.append(True))

    def test_plus_at_full_asks_for_the_cut_back(self):
        self.w.level_up_btn.click()
        self.assertEqual((self.asked, self.w._level.value()), ([True], 100))

    def test_plus_below_full_only_moves_the_fader(self):
        self.w._level.setValue(50)
        self.w.level_up_btn.click()
        self.assertEqual(self.asked, [])
        self.assertGreater(self.w._level.value(), 50)

    def test_the_window_hands_it_to_the_pool(self):
        import inspect
        src = inspect.getsource(main_cartwall)
        self.assertIn("louderAtTop.connect(self.cart_voices.take_back_cut)", src)


def _window(loudness=True, lufs=None):
    host = mock.Mock()
    host.lufs_failed = set()
    host._acting_desk.return_value = host   # the window and its one desk in one
    host._loudness_eq.return_value = loudness
    host.library.cache.get_lufs.return_value = lufs
    host._loudness_gain.return_value = 0.5
    host._settings = {}
    return host


class BedLoudnessWindowTest(unittest.TestCase):

    def _arm(self, host, ffmpeg="ffmpeg", probes=None):
        with mock.patch.object(main_cartwall, "find_ffmpeg", return_value=ffmpeg), \
                mock.patch.object(main_cartwall, "LoudnessWorker") as worker, \
                mock.patch.object(main_cartwall, "pendingWork") as pending:
            pending.return_value.pad_probes = {} if probes is None else probes
            CartwallMixin._arm_pad_loudness(host, BED)
        return worker

    # ===== Core behavior =====

    def test_a_measured_file_gets_its_gain_from_the_cache(self):
        host = _window(lufs=-8.0)
        worker = self._arm(host)
        host.cart_voices.set_gain.assert_called_once_with(
            BED, 0.5)
        worker.assert_not_called()

    def test_an_unmeasured_file_is_measured_in_the_background(self):
        host = _window(lufs=None)
        worker = self._arm(host)
        worker.return_value.start.assert_called_once()
        host.cart_voices.set_gain.assert_not_called()

    def test_with_equalize_off_the_bed_keeps_its_level(self):
        host = _window(loudness=False, lufs=-8.0)
        worker = self._arm(host)
        host.cart_voices.set_gain.assert_called_once_with(
            BED, 1.0)
        worker.assert_not_called()

    def test_the_wall_load_asks_for_the_beds_only(self):
        host = mock.Mock()
        CartwallMixin._ask_pad_loudness(host, [_pad("bed.mp3", background=True),
                                               _pad("tusch.mp3")])
        host.cart_voices.ask_loudness.assert_called_once_with(BED)

    def test_a_measurement_already_running_is_not_started_twice(self):
        host = _window(lufs=None)
        worker = self._arm(host, probes={"lufs:" + BED: object()})
        worker.assert_not_called()

    def test_a_file_ffmpeg_could_not_measure_is_not_measured_again(self):
        host = _window(lufs=None)
        host.lufs_failed.add(BED)
        worker = self._arm(host)
        worker.assert_not_called()

    # ===== Coverage and null checks =====

    def test_without_ffmpeg_nothing_is_measured(self):
        host = _window(lufs=None)
        worker = self._arm(host, ffmpeg=None)
        worker.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
