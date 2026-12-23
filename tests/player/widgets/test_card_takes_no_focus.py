#!/usr/bin/env python3
"""⏯ The player card never takes the keyboard from the decks.

Run:  py -m unittest tests.player.widgets.test_card_takes_no_focus -v

"ein Titel ist in der Playliste markiert und durch "Enter" startet der Titel.
Nach Ablauf der eingestellten Zeit stoppt der Titel und die markierung wird
automatisch auf den nächsten Titel gelegt. Wenn ich jetzt wieder "Enter"
drücke, passiert NICHTS. Erst durch drücken der Leertaste startet der
markierte Titel." … "i think the main player had the focus" (Marcel,
2026-12-03).

Enter is the deck's own key (PlaylistTable.keyPressEvent); Space is caught
app-wide, so it worked wherever the focus was. A card control that takes
focus swallows Enter. Every control on the card says NoFocus, as the card
itself does; a field that is typed into is the one exception.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_cardfocus_"))

from PySide6.QtCore import Qt
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication, QWidget

from gui.window.main_keys import TYPED_INTO
from player.widgets.play_mode_panel import PlayModePanel
from player.widgets.player import BigPlayerWidget
from tests.qt_test_support import reap_widget


def _focus_takers(card) -> list[str]:
    return [f"{type(w).__name__} {w.objectName() or w.toolTip()[:40]!r}"
            for w in card.findChildren(QWidget)
            if w.focusPolicy() != Qt.FocusPolicy.NoFocus
            and not isinstance(w, TYPED_INTO)]


class CardFocusTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    # ===== Acceptance criteria =====

    def test_no_control_on_the_card_takes_the_keyboard(self):
        card = BigPlayerWidget(QMediaPlayer())
        self.addCleanup(reap_widget, card)
        self.assertEqual(_focus_takers(card), [])

    def test_the_playing_panel_in_the_wide_strip_can_still_be_typed_into(self):
        """The panel is the card's guest there: its number boxes keep the
        focus they need for typing, in the strip and after going back."""
        card = BigPlayerWidget(QMediaPlayer())
        self.addCleanup(reap_widget, card)
        panel = PlayModePanel({})
        self.addCleanup(reap_widget, panel)
        card.set_extra_widget(panel)
        card.set_wide(True)
        self.assertTrue(card.isAncestorOf(panel))
        self.assertEqual(panel.fade_spin.focusPolicy(), Qt.FocusPolicy.StrongFocus)
        self.assertEqual(card.vol.focusPolicy(), Qt.FocusPolicy.NoFocus)
        card.set_wide(False)
        card.set_extra_widget(None)
        self.assertEqual(panel.fade_spin.focusPolicy(), Qt.FocusPolicy.StrongFocus)

    # ===== Coverage and null checks =====

    def test_the_card_itself_takes_no_focus(self):
        card = BigPlayerWidget(QMediaPlayer())
        self.addCleanup(reap_widget, card)
        self.assertEqual(card.focusPolicy(), Qt.FocusPolicy.NoFocus)


if __name__ == "__main__":
    unittest.main()
