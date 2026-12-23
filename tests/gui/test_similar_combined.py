#!/usr/bin/env python3
"""The "Similar to" dialog ranks by all three methods at once.

Run:  py -m unittest tests.gui.test_similar_combined -v

Marcel: add a method all or combined which lists the combined Mittelwert
values, so I do not have to click through the three method lists. It is the
event plan's `SoundAlike`: timbre (Gaussian/KL), groove (librosa) and melody
(chroma) each rank a title within the dance, the mean decides, and the
tooltip names all three.
"""

import os
import unittest
from unittest import mock

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from gui.dialogs.similar_dialog import SimilarTracksDialog
from planner.music import embeddings as ae
from tests.planner import test_sound_alike


class _Store:
    def __init__(self, chroma, mert=None):
        self.chroma = chroma
        self.mert = mert or {}

    def recorded(self, path, model):
        if model == ae.MODEL_MERT:
            return self.mert.get(path)
        return self.chroma.get(path) if model == ae.MODEL_CHROMA else None


class SimilarCombinedTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        fixture = test_sound_alike.SoundAlikeTest(
            "test_the_title_alike_in_all_three_views_comes_first")
        fixture.setUp()
        self.f = fixture
        rng = np.random.default_rng(3)
        self.mert = {e.path: rng.normal(size=768) for e in fixture.lib.entries}
        # The dialog ranks by "combined" while it is built, so its chroma store
        # has to be there before.
        with mock.patch.object(ae, "EmbeddingStore",
                               lambda _cache: _Store(fixture.chroma, self.mert)):
            self.dlg = SimilarTracksDialog(fixture.anchor, [], lib=fixture.lib,
                                           cache=mock.Mock())
        self.addCleanup(self.dlg.deleteLater)

    def choose(self, key):
        combo = self.dlg.method_combo
        combo.setCurrentIndex(combo.findData(key))

    def test_combined_is_a_method(self):
        self.assertGreaterEqual(self.dlg.method_combo.findData("combined"), 0)

    def test_it_lists_the_mean_of_the_three_views(self):
        self.choose("combined")
        first = self.dlg.row_entries[0]
        self.assertIs(first, self.f.alike)
        mean = self.f.sound.agreement(self.f.anchor, self.f.alike)
        self.assertEqual(self.dlg.table.item(0, 1).text(), f"{mean * 100:.2f}%")
        tip = self.dlg.table.item(0, 3).toolTip()
        for view in ("timbre top", "groove top", "melody top"):
            self.assertIn(view, tip)

    def test_combined_is_the_default(self):
        self.assertEqual(self.dlg.method_combo.currentData(), "combined")
        self.assertIs(self.dlg.row_entries[0], self.f.alike)

    def test_a_dropped_file_ranks_combined_too(self):
        others = [e for e in self.f.lib.entries
                  if e is not self.f.anchor and e is not self.f.alike]
        self.dlg._on_worker_done(self.f.anchor, [(0.99, others[0])])
        self.assertIs(self.dlg.row_entries[0], self.f.alike)

    def test_a_dropped_file_ranks_by_librosa_when_that_is_the_method(self):
        """The drop worker ranks by Gaussian/KL; its list showed under any
        other method's name (DC6)."""
        self.choose("librosa")
        own = [e.path for e in self.dlg.row_entries]
        self.dlg._on_worker_done(self.f.anchor, [(0.99, self.others()[0])])
        self.assertEqual([e.path for e in self.dlg.row_entries], own)
        self.assertEqual(self.dlg.method_combo.currentData(), "librosa")
        self.assertTrue(self.dlg.status.text().startswith("Refreshed"))

    def test_a_dropped_file_goes_to_the_embedding_rank(self):
        self.choose("gaussian_kl")
        self.dlg._set_method("mert")
        dropped = self.f.alike
        def rank_runs():
            self.dlg.emb_busy = mock.Mock()
        with mock.patch.object(self.dlg, "_run_embedding_rank", side_effect=rank_runs) as rank, \
                mock.patch.object(ae, "mert_available", lambda: True), \
                mock.patch.object(self.dlg, "_get_store") as store:
            store().fps.return_value = {"fp"}
            self.dlg.cache.recorded_fingerprint.return_value = "fp"
            self.dlg._on_worker_done(dropped, [(0.99, self.others()[0])])
        rank.assert_called_once()
        self.assertFalse(self.dlg.status.text().startswith("Refreshed"))
        self.assertIs(self.dlg._source, dropped)
        self.dlg._on_embedding_ranked(dropped, [])       # no vector for the dropped file
        self.assertEqual(self.dlg.row_entries, [])
        self.assertIn("No MERT matches yet", self.dlg.status.text())

    def test_a_dropped_file_without_a_match_leaves_no_list_of_the_title_before(self):
        self.choose("gaussian_kl")
        self.assertTrue(self.dlg.row_entries)
        dropped = self.f.alike
        self.dlg._on_worker_done(dropped, [])
        self.assertEqual(self.dlg.row_entries, [])
        self.assertIs(self.dlg._source, dropped)
        self.assertEqual(self.dlg.status.text(), "No similar tracks found for that file.")

    def test_a_drop_in_history_mode_frees_the_method_again(self):
        """📋 went off, but Method stayed grey and "(not used in playlist
        mode)" until 📋 was ticked and unticked by hand (DC7)."""
        self.dlg.behavior_chk.setChecked(True)
        self.assertFalse(self.dlg.method_combo.isEnabled())
        self.dlg._on_worker_done(self.f.anchor, [(0.99, self.others()[0])])
        self.assertFalse(self.dlg.behavior_chk.isChecked())
        self.assertTrue(self.dlg.method_combo.isEnabled())
        self.assertTrue(self.dlg.method_lbl.isEnabled())
        self.assertEqual(self.dlg.method_lbl.text(), "Method:")

    def others(self):
        return [e for e in self.f.lib.entries
                if e is not self.f.anchor and e is not self.f.alike]

    def test_the_other_methods_still_rank_alone(self):
        self.choose("combined")
        self.choose("gaussian_kl")
        self.assertNotIn("groove top", self.dlg.table.item(0, 3).toolTip())

    def test_combined_mert_is_a_method(self):
        self.assertGreaterEqual(self.dlg.method_combo.findData("combined_mert"), 0)

    def test_combined_mert_adds_mert_to_the_mean(self):
        self.choose("combined_mert")
        tip = self.dlg.table.item(0, 3).toolTip()
        for view in ("timbre top", "groove top", "melody top", "MERT top"):
            self.assertIn(view, tip)

    def test_plain_combined_leaves_mert_out(self):
        self.choose("combined_mert")
        self.choose("combined")
        self.assertNotIn("MERT top", self.dlg.table.item(0, 3).toolTip())


if __name__ == "__main__":
    unittest.main(verbosity=2)
