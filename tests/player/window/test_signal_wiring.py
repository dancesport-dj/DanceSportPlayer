"""Signals the built window has to have connected, each checked by its effect.

The slots have tests of their own. That the window or the desk connects them
was once checked by searching the source text (review 2026-12-22 QB5): a line
in a branch that no longer ran stayed green, a reworded one went red.

Run:  .venv\\Scripts\\python.exe -m unittest tests.player.window.test_signal_wiring -v
"""
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_wiring_"))

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from player.audio.gated_player import GatedMediaPlayer
from tests.qt_test_support import StubLoader, reap_widget, stub_window_startup


class _Scan(QObject):
    finished_ok = Signal(object, object)


class _ScanLoader(StubLoader):
    """The stub loader with a `finished_ok` that can really be sent."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.scan = _Scan()
        self.finished_ok = self.scan.finished_ok


class SignalWiringTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both", "preview_player": True})
        # Taking over a library is not under test, and the stub has none.
        with mock.patch.object(cls.gui, "LibraryLoader", _ScanLoader), \
                mock.patch.object(cls.gui.MainWindow, "_on_library_loaded", lambda *_a: None):
            cls.win = cls.gui.MainWindow()
        cls.addClassCleanup(reap_widget, cls.win)
        cls.win.loading_dlg.accept()
        cls.desk = cls.win.desks[0]
        if cls.desk.player is None:
            raise unittest.SkipTest("no QtMultimedia")

    # ===== Acceptance criteria =====
    def test_the_deck_player_has_the_gate(self):
        """🎧 Nothing starts on a loud headset unasked."""
        self.assertIsInstance(self.desk.player, GatedMediaPlayer)
        self.assertEqual(self.desk.player.gate, self.desk._play_gate)

    def test_a_settled_fader_runs_the_headset_check(self):
        guard = mock.Mock()
        guard.assess.return_value = None
        with mock.patch.dict(os.environ, {"DANCEPLAYLIST_NO_HEADSET_GUARD": ""}), \
                mock.patch.dict(vars(self.desk), {"_headset_guard": guard}):
            self.win.vol_save_timer.timeout.emit()
        guard.assess.assert_called_once()

    # ===== Core behavior =====
    def test_a_hand_on_either_volume_slider_lifts_the_duck(self):
        """🔉 The window wires the preview, the desk its own big player."""
        for name, card in (("preview", self.win.preview), ("card", self.desk._big_player)):
            with self.subTest(name):
                self.desk._set_desk_duck(True)
                self.assertLess(self.win._mix.desk, 1.0)
                card.duckLifted.emit()
                self.assertEqual(self.win._mix.desk, 1.0)

    def test_a_finished_scan_reaches_the_guest_desk(self):
        guests = mock.Mock()
        with mock.patch.object(self.win, "guests", guests, create=True):
            self.win.library.loader.finished_ok.emit(None, None)
        guests.refresh_catalog.assert_called_once_with()

    def test_the_walls_plus_at_full_takes_a_beds_cut_back(self):
        """🎶 The wall's + hands it to the pool."""
        voices = self.win.cart_voices
        bed = SimpleNamespace(pad=SimpleNamespace(path="bed.mp3", background=True), fade_step=0)
        with mock.patch.object(voices, "pool", [bed]), \
                mock.patch.object(voices, "_bed_gain", return_value=0.5), \
                mock.patch.object(voices, "_apply"):
            self.win.cartwall.louderAtTop.emit()
        self.assertIn("bed.mp3", voices.cut_back)


if __name__ == "__main__":
    unittest.main(verbosity=2)
