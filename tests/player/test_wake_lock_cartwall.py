"""☀ A cartwall pad on the speakers keeps the screen awake too.

Marcel 2026-12-06: "Keep screen awake does not work on Mac. It dimmed it."
The hold asked only the main player whether music was playing. A 🎶 bed
in a break, with the deck stopped, held nothing: ten minutes after the
last title the hold was let go, and the screen dimmed under the bed
music. Whether this is what dimmed Marcel's Mac is not confirmed (no log
from it); it is the gap the code had.
"""
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from player.window.main_cartwall import CartwallMixin
from player.window.main_desktop import DesktopMixin

app = QApplication.instance() or QApplication(sys.argv)


def _host(keep_awake=True, deck=False, pads=(), presenter=None):
    host = mock.Mock()
    host.desks = [host]
    host._keep_awake_on.return_value = keep_awake
    host.play_panel.keep_awake.return_value = keep_awake
    host._is_player_running.return_value = deck
    host.presenter = presenter
    host.cart_voices.playing_keys.return_value = list(pads)
    return host


def _wanted(host):
    return DesktopMixin._wake_lock_wanted(host)


class WakeLockCartwallTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_a_pad_playing_with_the_deck_stopped_holds_the_screen(self):
        self.assertTrue(_wanted(_host(pads=[(0, 0, 0)])))

    def test_a_pad_starting_or_ending_asks_the_hold_again(self):
        host = _host()
        host.cartwall = mock.Mock()
        CartwallMixin._on_cart_active(host, 1)
        host._refresh_wake_lock.assert_called_once()

    # ===== Core behavior =====

    def test_nothing_on_the_speakers_holds_nothing(self):
        self.assertFalse(_wanted(_host()))

    def test_switched_off_a_pad_holds_nothing(self):
        self.assertFalse(_wanted(_host(keep_awake=False, pads=[(0, 0, 0)])))

    def test_the_deck_and_the_presenter_still_hold_it(self):
        self.assertTrue(_wanted(_host(deck=True)))
        self.assertTrue(_wanted(_host(presenter=object())))

    # ===== Coverage and null checks =====

    def test_a_window_without_a_cartwall_asks_the_deck_only(self):
        host = _host()
        host.cart_voices = None
        self.assertFalse(_wanted(host))


if __name__ == "__main__":
    unittest.main(verbosity=2)
