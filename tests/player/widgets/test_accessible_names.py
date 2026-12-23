#!/usr/bin/env python3
"""A screen reader hears a name for every control that shows none.

Run:  py -m unittest tests.player.widgets.test_accessible_names -v

An icon button, a slider, a number box and a pick list have no text of their
own that says what they do; without a name Qt reports an empty one.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_names_"))

from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractSlider,
    QAbstractSpinBox,
    QApplication,
    QComboBox,
)

from player.widgets.play_mode_panel import PlayModePanel
from player.widgets.player import BigPlayerWidget
from player.widgets.waveform import WaveformStrip
from tests.qt_test_support import reap_widget

SILENT = (QAbstractSlider, QAbstractSpinBox, QComboBox, WaveformStrip)


def _nameless(host) -> list[str]:
    """The attributes of `host` holding a control with nothing to read out."""
    return [name for name, w in vars(host).items()
            if (isinstance(w, SILENT)
                or (isinstance(w, QAbstractButton) and not w.text()))
            and not w.accessibleName()]


class AccessibleNamesTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    # ===== Acceptance criteria =====

    def test_every_silent_control_on_the_player_card_has_a_name(self):
        card = BigPlayerWidget(QMediaPlayer())
        self.addCleanup(reap_widget, card)
        self.assertEqual(_nameless(card), [])

    def test_the_transport_buttons_say_what_they_do(self):
        card = BigPlayerWidget(QMediaPlayer())
        self.addCleanup(reap_widget, card)
        row = card.btn_box.findChildren(QAbstractButton)
        self.assertEqual([b.accessibleName() for b in row],
                         ["Jump back to the start (0:00) of this track",
                          "Previous title", "Back 10 s", "Play / pause",
                          "Forward 10 s", "Next title", "Endless repeat"])

    def test_every_silent_control_on_the_playing_panel_has_a_name(self):
        panel = PlayModePanel({})
        self.addCleanup(reap_widget, panel)
        self.assertEqual(_nameless(panel), [])


if __name__ == "__main__":
    unittest.main()
