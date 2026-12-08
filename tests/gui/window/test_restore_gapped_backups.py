#!/usr/bin/env python3
"""A restored old gapped grid takes its backups along to their dance (B0).

Run:  py -m unittest tests.gui.window.test_restore_gapped_backups -v

Before the B0 fix a static deck whose dance was hidden in every round saved
`dances` compacted but its grid, and the final's stacked backups under it
("heat/column"), under the raw column numbers. playlist_from_grid moves such
a grid's columns up; _restore_favorites must move the backups the same way,
or the Quickstep's backups land past the last column and are gone.
"""
import unittest
from types import SimpleNamespace
from unittest import mock

from gui.decks.deck_snapshot import playlist_from_grid
from gui.window import main_restore
from gui.window.main_restore import RestoreMixin


class _Host(RestoreMixin):
    def __init__(self):
        self.library = SimpleNamespace(lib=None)
        self._deckset = SimpleNamespace(table=mock.Mock())
        self.cfg = SimpleNamespace(save_btn=mock.Mock())
        self.status = mock.Mock()
        self.age = "Hgr"

    def statusBar(self):
        return self.status

    def _resolve_entry(self, path):
        return path

    def _playlist_from_grid(self, rounds_data, n_dances, progress_cb=None):
        return playlist_from_grid(rounds_data, n_dances, self._resolve_entry)

    def _play_or_stop(self, *_args):
        pass


class RestoreGappedBackupsTest(unittest.TestCase):

    def restore(self, data):
        host = _Host()
        with mock.patch.object(main_restore, "PlaylistSuggester"):
            host._restore_favorites(data)
        return host._deckset.table.load.call_args

    # ===== Acceptance criteria =====

    def test_the_backups_of_a_gapped_grid_move_up_with_their_column(self):
        # VW (raw column 2) hidden everywhere: SF and QS saved under 3 and 4.
        data = {"dances": ["SW", "TG", "SF", "QS"], "rounds": [{
            "name": "Final", "heats": 1, "tier": "final",
            "grid": {"0": {"0": "sw", "1": "tg", "3": "sf", "4": "qs"}},
            "backups": {"0/3": ["sf-backup"], "0/4": ["qs-backup"]}}]}
        call = self.restore(data)
        playlist = call.args[0]
        self.assertEqual(playlist["Final"], [["sw", "tg", "sf", "qs"]])
        self.assertEqual(call.kwargs["grid"].backups,
                         {("Final", 0, 2): ["sf-backup"], ("Final", 0, 3): ["qs-backup"]})

    # ===== Core behavior =====

    def test_the_backups_of_a_grid_without_gaps_stay_where_they_are(self):
        data = {"dances": ["SW", "TG"], "rounds": [{
            "name": "Final", "heats": 1, "tier": "final",
            "grid": {"0": {"0": "sw", "1": "tg"}},
            "backups": {"0/1": ["tg-backup"]}}]}
        call = self.restore(data)
        self.assertEqual(call.kwargs["grid"].backups, {("Final", 0, 1): ["tg-backup"]})


if __name__ == "__main__":
    unittest.main()
