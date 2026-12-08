#!/usr/bin/env python3
"""🏆 The tournament tree says so when something it was asked to do failed.

Run:  py -m unittest tests.gui.test_tournament_edit_failures -v
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_tree_failures_"))

from PySide6.QtWidgets import QApplication

from gui import tournament_tree as gt
from planner.store import JsonStore
from shared import ask
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)


class TournamentEditFailureTest(unittest.TestCase):
    """Review 2026-12-03 (gui/tournament_edit.py `_save`, `_read_folders`)."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_tree_failures_"))
        self.store = JsonStore.at(self.dir / "t.json")
        self.pane = gt.TournamentTree(self.store)
        self.addCleanup(reap_widget, self.pane)
        self.pane.nodes.append({"name": "Saison 2026", "children": []})
        self.pane._rebuild()
        self.pane.tree.setCurrentItem(self.pane.tree.topLevelItem(0))
        self.m3u = self.dir / "T1.m3u"
        self.m3u.write_text("#EXTM3U\n", encoding="utf-8")

    # ===== Core behavior =====

    def test_a_tree_that_could_not_be_saved_says_so(self):
        with mock.patch.object(self.store, "write", return_value=False), \
                mock.patch.object(gt, "show_toast") as toast:
            self.pane._add_m3u_files(self.pane._target_children(), [self.m3u])
        self.assertEqual(toast.call_count, 1)
        self.assertIn(str(self.store.path), toast.call_args.args[1])
        self.assertTrue(toast.call_args.kwargs.get("error"))

    def test_a_folder_walk_that_failed_says_why_instead_of_no_playlists(self):
        folder = self.dir / "DanceComp"
        folder.mkdir()
        with mock.patch.object(self.pane, "_folder_node",
                               side_effect=RuntimeError("drive went away")), \
                mock.patch.object(ask, "error") as error, \
                mock.patch.object(ask, "inform") as inform:
            self.pane._add_m3u_files(self.pane._target_children(), [folder])
        self.assertEqual(inform.call_count, 0, "not 'No .m3u playlists found'")
        self.assertEqual(error.call_count, 1)
        self.assertIn("drive went away", error.call_args.args[2])
        self.assertEqual(self.pane.nodes[0]["children"], [])

    def test_a_linked_folder_that_failed_to_read_again_says_why_and_stays(self):
        folder = self.dir / "DanceComp"
        folder.mkdir()
        kept = [{"name": "T1", "m3u": str(self.m3u)}]
        linked = {"name": "DanceComp", "source": str(folder), "children": list(kept)}
        with mock.patch.object(self.pane, "_folder_node",
                               side_effect=RuntimeError("drive went away")), \
                mock.patch.object(ask, "error") as error, \
                mock.patch.object(ask, "inform") as inform:
            self.pane._refresh_linked(linked)
        self.assertEqual(inform.call_count, 0)
        self.assertIn("drive went away", error.call_args.args[2])
        self.assertEqual(linked["children"], kept)

    def test_a_target_folder_removed_during_the_walk_does_not_swallow_the_playlists(self):
        folder = self.dir / "DanceComp"
        folder.mkdir()
        branch = {"name": "DanceComp", "children": [{"name": "T1", "m3u": str(self.m3u)}]}

        def removed_meanwhile(*_args):
            self.pane.nodes.clear()   # the operator removed "Saison 2026"
            return branch

        with mock.patch.object(self.pane, "_folder_node", side_effect=removed_meanwhile), \
                mock.patch.object(ask, "inform"):
            self.pane._add_m3u_files(self.pane._target_children(), [folder])
        self.assertEqual([n["name"] for n in self.pane.nodes], ["DanceComp"])
        self.assertEqual(self.pane.store.read()["tournaments"][0]["name"], "DanceComp")

    def test_a_target_folder_whose_list_was_replaced_during_the_walk_still_gets_them(self):
        """Review 2026-12-03 R4: a 🔗 refresh during the walk gives the
        folder a new children list; the folder is still there, so the
        playlists belong in it, not at the root."""
        folder = self.dir / "DanceComp"
        folder.mkdir()
        branch = {"name": "DanceComp", "children": [{"name": "T1", "m3u": str(self.m3u)}]}
        target = self.pane.nodes[0]

        def refreshed_meanwhile(*_args):
            target["children"] = list(target["children"])   # what _refresh_linked does
            return branch

        with mock.patch.object(self.pane, "_folder_node", side_effect=refreshed_meanwhile), \
                mock.patch.object(ask, "inform"):
            self.pane._add_m3u_files(self.pane._target_children(), [folder])
        self.assertEqual([n["name"] for n in self.pane.nodes], ["Saison 2026"])
        self.assertEqual([n["name"] for n in target["children"]], ["DanceComp"])

    def test_a_saved_tree_says_nothing(self):
        with mock.patch.object(gt, "show_toast") as toast:
            self.pane._add_m3u_files(self.pane._target_children(), [self.m3u])
        self.assertEqual(toast.call_count, 0)
        self.assertTrue(self.store.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
