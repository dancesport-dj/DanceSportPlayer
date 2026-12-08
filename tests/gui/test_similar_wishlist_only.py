#!/usr/bin/env python3
"""⭐ Find similar (in my wishlist only) opens its window.

Run:  .venv\\Scripts\\python.exe -m unittest tests.gui.test_similar_wishlist_only -v

The menu entry opens the Similar window with the ⭐ box already ticked. The
tick fired the box's handler while the window was still being built, and the
handler re-drew the list through filters whose widgets did not exist yet:
AttributeError '_instr_chk' in Marcel's session.log from the 💥 handler.
"""

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from gui.dialogs.similar_dialog import SimilarTracksDialog
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget


def _rumba(name: str) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\music\lateincd\{name} (RB 25).mp3"),
                      title=name, dance="RB", bpm=25)


SOURCE = _rumba("Source Song")
WISHED = _rumba("Wished Song")
OTHER = _rumba("Other Song")


class WishlistOnlyTest(unittest.TestCase):
    """Qt hands an exception raised in a slot to sys.excepthook (the app's
    💥 handler) and carries on, so the hook is where the test looks."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.raised = []
        orig = sys.excepthook
        sys.excepthook = lambda *exc: self.raised.append(exc[1])
        self.addCleanup(setattr, sys, "excepthook", orig)

    def tearDown(self):
        self.assertEqual(self.raised, [])

    def test_it_opens_ticked_and_shows_only_the_wishlist(self):
        dlg = SimilarTracksDialog(SOURCE, [(0.9, OTHER), (0.8, WISHED)],
                                  wishlist_paths=[str(WISHED.path)],
                                  wishlist_only=True)
        self.addCleanup(reap_widget, dlg)
        self.assertTrue(dlg.wishlist_chk.isChecked())
        self.assertEqual(dlg.row_entries, [WISHED])

    def test_unticking_shows_everything_again(self):
        dlg = SimilarTracksDialog(SOURCE, [(0.9, OTHER), (0.8, WISHED)],
                                  wishlist_paths=[str(WISHED.path)],
                                  wishlist_only=True)
        self.addCleanup(reap_widget, dlg)
        dlg.wishlist_chk.setChecked(False)
        self.assertEqual(dlg.row_entries, [OTHER, WISHED])


if __name__ == "__main__":
    unittest.main(verbosity=2)
