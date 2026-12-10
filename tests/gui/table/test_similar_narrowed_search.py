#!/usr/bin/env python3
"""⭐ wishlist only and 🌱 freshness in the Similar window search the whole dance.

Run:  .venv\\Scripts\\python.exe -m unittest tests.gui.table.test_similar_narrowed_search -v

Both keep a few titles out of the whole dance, like 📜 the round filter. Taken
from the usual top 100 above 50 %, the wishlist title or the never-played
title that sounds a little less alike was never offered (manual 09).
"""

import os
import tempfile
import unittest
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_simnarrow_"))

from PySide6.QtWidgets import QApplication

from gui.dialogs.similar_dialog import SimilarTracksDialog
from tests.gui.table.test_similar_round_history import POOL, SOURCE
from tests.qt_test_support import reap_widget

# Everything is played but one title, which sounds less alike than the top 100.
PLAYED = [replace(e, popularity=5) for e in POOL]
LATE = PLAYED[140] = replace(POOL[140], popularity=0)


class _Lib:
    """similar_tracks as the library does it: the top n above min_display."""

    def similar_tracks(self, entry, n=10, same_dance=True, min_display=0.0,
                       method=None):
        scored = [(1.0 - i / 200, e) for i, e in enumerate(PLAYED)]
        return [(s, e) for s, e in scored if s >= min_display][:n]


class NarrowedSearchTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _dialog(self, **kw):
        lib = _Lib()
        dlg = SimilarTracksDialog(SOURCE, lib.similar_tracks(SOURCE, 100, min_display=0.5),
                                  lib=lib, wishlist_paths=[LATE.path], **kw)
        self.addCleanup(reap_widget, dlg)
        return dlg

    # ===== Acceptance criteria =====
    def test_opened_for_the_wishlist_it_finds_a_title_past_the_top_100(self):
        dlg = self._dialog(wishlist_only=True)
        self.assertEqual(dlg.row_entries, [LATE])

    def test_opened_for_never_played_it_finds_a_title_past_the_top_100(self):
        dlg = self._dialog(fresh_only=True)
        self.assertEqual(dlg.row_entries, [LATE])

    # ===== Core behavior =====
    def test_ticking_the_wishlist_box_searches_again(self):
        dlg = self._dialog()
        dlg.wishlist_chk.setChecked(True)
        self.assertEqual(dlg.row_entries, [LATE])

    def test_picking_a_freshness_searches_again(self):
        dlg = self._dialog()
        dlg.fresh_combo.setCurrentIndex(dlg.fresh_combo.findData("never"))
        self.assertEqual(dlg.row_entries, [LATE])

    def test_off_again_it_is_the_top_100(self):
        dlg = self._dialog(wishlist_only=True)
        dlg.wishlist_chk.setChecked(False)
        self.assertEqual(len(dlg.row_entries), 100)


if __name__ == "__main__":
    unittest.main()
