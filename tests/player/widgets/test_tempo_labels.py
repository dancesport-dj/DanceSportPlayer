"""🎚 The tempo fader on the player card says what it is.

Run:  py -m unittest tests.player.widgets.test_tempo_labels -v

Critique 2026-12-11: under the volume fader a second fader marked only by a
sliders glyph read as a second volume. The reset button stays a bare "0":
Marcel (2026-12-12) did not want the ↺ the critique suggested beside it.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_tempolabels_"))

from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication

from player.widgets.player import BigPlayerWidget
from tests.qt_test_support import reap_widget


class TempoLabelsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.card = BigPlayerWidget(QMediaPlayer())
        self.addCleanup(reap_widget, self.card)

    # ===== Acceptance criteria =====

    def test_the_fader_carries_the_word_tempo(self):
        self.assertEqual(self.card.tempo_caption.text(), "Tempo")

    def test_the_reset_button_is_a_bare_zero(self):
        self.assertEqual(self.card.tempo_reset.text(), "0")

    # ===== Core behavior =====

    def test_the_reset_button_still_puts_the_tempo_back(self):
        self.card.tempo.setValue(40)
        self.card.tempo_reset.click()
        self.assertEqual(self.card.tempo.value(), 0)


if __name__ == "__main__":
    unittest.main()
