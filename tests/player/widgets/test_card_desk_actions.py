"""🎛 The player card's buttons as the desk keys and the controller reach them.

Run:  .venv\\Scripts\\python.exe -m unittest tests.player.widgets.test_card_desk_actions -v

Marcel: "add to controller settings menu the missing actions from the main
player like jump back to start". Each action does what a click on its card
button does, and nothing where that button would not be on show.
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_card_desk_"))

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QMediaPlayer

from player.widgets.player import BigPlayerWidget
from tests.qt_test_support import qapp, reap_widget


class CardDeskActionTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        qapp()

    def card(self, title=True) -> BigPlayerWidget:
        player = QMediaPlayer()
        if title:
            player.setSource(QUrl.fromLocalFile("C:/music/LW 1.mp3"))
        c = BigPlayerWidget(player)
        self.addCleanup(reap_widget, c)
        c.seeks = []
        c._seek_by_hand = c.seeks.append
        return c

    # ===== Acceptance criteria =====

    def test_back_to_the_start_seeks_to_0_like_the_cue_button(self):
        c = self.card()
        to_start = mock.Mock()
        c.toStartRequested.connect(to_start)
        c.seek_to_start()
        self.assertEqual(c.seeks, [0])
        to_start.assert_called_once_with()

    def test_a_skip_moves_the_playhead_by_its_step(self):
        c = self.card()
        c.skip(10_000)
        c.skip(-10_000)
        self.assertEqual(c.seeks, [10_000, 0], "back never goes before 0:00")

    def test_to_the_pause_music_asks_as_its_button_does(self):
        c = self.card()
        c.set_now("LW 1", "LW")
        asked = mock.Mock()
        c.toPauseRequested.connect(asked)
        c.jump_to_pause()
        asked.assert_called_once_with()

    def test_extend_the_pause_asks_while_a_pause_runs(self):
        c = self.card()
        c.set_now("LW 1", "LW")
        c.set_pause_active(True)
        asked = mock.Mock()
        c.extendPauseRequested.connect(asked)
        c.extend_pause()
        asked.assert_called_once_with()

    def test_the_loop_flips_as_a_click_does(self):
        """Through the button: the window's own handling (the play length
        question) hangs on its toggled signal."""
        c = self.card()
        flipped = []
        c.loopModeChanged.connect(flipped.append)
        c.toggle_loop()
        self.assertTrue(c.loop_mode())
        c.toggle_loop()
        self.assertFalse(c.loop_mode())
        self.assertEqual(flipped, [True, False])

    def test_tso_flips_as_a_click_does(self):
        c = self.card()
        flipped = []
        c.tsoModeChanged.connect(flipped.append)
        c.toggle_tso()
        self.assertTrue(c.tso_mode())
        c.toggle_tso()
        self.assertEqual(flipped, [True, False])

    def test_the_tempo_pin_flips_as_a_click_does(self):
        c = self.card()
        c.set_tempo_reset_on_track(True)
        resets = []
        c.tempoResetModeChanged.connect(resets.append)
        c.toggle_tempo_pin()
        self.assertTrue(c.tempo_pin.isChecked())
        self.assertEqual(resets, [False], "pinned: the next title keeps the tempo")

    # ===== Core behavior =====

    def test_no_tso_on_a_party_list(self):
        """🛋 stands in its place there; its own action flips that."""
        c = self.card()
        c.show_gemuetlich(True)
        c.toggle_tso()
        self.assertFalse(c.tso_mode())

    def test_no_pin_while_tso_pitches(self):
        """TSO owns the tempo then, and the pin is greyed out."""
        c = self.card()
        c.set_tso_mode(True)
        c.toggle_tempo_pin()
        self.assertFalse(c.tempo_pin.isChecked())

    def test_no_jump_to_the_pause_while_the_pause_is_off(self):
        """Its button is gone then: the window would only stop the title."""
        c = self.card()
        c.set_now("LW 1", "LW")
        c.set_pause_available(False)
        asked = mock.Mock()
        c.toPauseRequested.connect(asked)
        c.jump_to_pause()
        asked.assert_not_called()

    def test_no_jump_to_the_pause_while_one_runs_already(self):
        c = self.card()
        c.set_now("LW 1", "LW")
        c.set_pause_active(True)
        asked = mock.Mock()
        c.toPauseRequested.connect(asked)
        c.jump_to_pause()
        asked.assert_not_called()

    def test_no_extension_without_a_pause(self):
        c = self.card()
        c.set_now("LW 1", "LW")
        asked = mock.Mock()
        c.extendPauseRequested.connect(asked)
        c.extend_pause()
        asked.assert_not_called()

    # ===== Coverage and null checks =====

    def test_without_a_title_nothing_moves(self):
        c = self.card(title=False)
        c.seek_to_start()
        c.skip(10_000)
        self.assertEqual(c.seeks, [])

    def test_without_a_title_there_is_no_jump_to_the_pause(self):
        c = self.card(title=False)
        asked = mock.Mock()
        c.toPauseRequested.connect(asked)
        c.jump_to_pause()
        asked.assert_not_called()


if __name__ == "__main__":
    unittest.main()
