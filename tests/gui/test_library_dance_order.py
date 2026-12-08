"""💃 The library's dance combo lists the dances in tournament order.

Run:  py -m unittest tests.gui.test_library_dance_order -v

Marcel, 2026-12-02: "the library combox for select dance should have samba
chacha rumba in this order". It listed Cha-Cha before Samba, the order of
DANCE_NAMES, not the order a Latin round is danced in.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_lib_dance_order_"))

from PySide6.QtWidgets import QApplication

from gui.library_browser import LibraryBrowser
from planner.models import DANCE_NAMES
from tests.qt_test_support import reap_widget


class LibraryDanceOrderTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def codes(self):
        b = LibraryBrowser()
        self.addCleanup(reap_widget, b)
        combo = b.dance_combo
        return [combo.itemData(i) for i in range(combo.count())
                if combo.itemData(i) and not combo.itemData(i).startswith("grp:")]

    # ===== Acceptance criteria =====

    def test_latin_comes_as_samba_cha_cha_rumba(self):
        codes = self.codes()
        latin = [c for c in codes if c in ("SA", "CC", "RB", "PD", "JI")]
        self.assertEqual(latin, ["SA", "CC", "RB", "PD", "JI"])

    # ===== Core behavior =====

    def test_standard_then_latin_then_the_social_dances(self):
        codes = self.codes()
        self.assertEqual(codes[:10], ["LW", "TG", "WW", "SF", "QS",
                                      "SA", "CC", "RB", "PD", "JI"])

    def test_every_dance_is_offered_once(self):
        codes = self.codes()
        self.assertEqual(sorted(codes), sorted(DANCE_NAMES))


if __name__ == "__main__":
    unittest.main()
