#!/usr/bin/env python3
"""🗑 Remove played titles: a title that ran to its end leaves its list.

Run:  py -m unittest tests.player.audio.test_remove_played -v

Marcel, 2026-12-17: an option in ⚙ Settings → 🔊 Sound & player. A title counts
as played only when it ran to its end by itself (its file, its play length, the
list's own crossfade); one left with ⏭ or by starting another stays. Every deck,
tournament rounds included; each removal is one ↶ Undo step. While it is on,
🔁 Start again at the end is off: a list that empties itself has no top to go
back to.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_remove_played_"))

from PySide6.QtWidgets import QApplication

from tests.player.audio.test_repeat_list import _Desk, _Fixture, _song
from tests.qt_test_support import reap_widget


class _ListFixture(_Fixture):
    """The deck of `_Fixture` (a heat grid) or a flat running order."""

    def flat_deck(self, **settings):
        from gui.table.playlist_table import PlaylistTable
        self.table = PlaylistTable()
        self.addCleanup(reap_widget, self.table)
        self.table.load_player_list([_song("LW", i) for i in (1, 2, 3)],
                                    "🏁 Order", None, None)
        desk = _Desk(self.table, **settings)
        self.addCleanup(reap_widget, desk)
        return desk

    def changes(self) -> list:
        made = []
        self.table.set_change_callback(lambda: made.append(True))
        return made

    def paths(self) -> list[str]:
        return [Path(e.path).name for e in self.table.row_meta.entries()]

    def end(self, desk, reason: str):
        """The first part of `_end_title`: the advance, then the drop."""
        desk._queue_auto_advance()
        desk._drop_played_title(reason)


class RemovePlayedTest(_ListFixture):

    # ===== Acceptance criteria =====

    def test_a_title_that_ran_to_its_end_leaves_a_flat_list(self):
        desk = self.flat_deck(remove_played=True)
        self.table.current_play_row = self.song_rows()[0]
        self.end(desk, "end of file")
        self.assertEqual(self.paths(), ["LW2.mp3", "LW3.mp3"])

    def test_the_next_title_still_follows(self):
        """The removal moves the rows under the armed advance: it is found
        again by its file."""
        from player.window.main_pause import live_target
        desk = self.flat_deck(remove_played=True)
        self.table.current_play_row = self.song_rows()[0]
        self.end(desk, "play length reached")
        _t, row, path = live_target(desk._between.pending)
        self.assertEqual(Path(path).name, "LW2.mp3")
        self.assertEqual(Path(self.table.row_meta[row].entry.path).name, "LW2.mp3")

    def test_without_auto_advance_the_next_title_is_still_the_one_cued(self):
        """✋ The end puts the next title under the cursor; the removal moves
        it up a row, and the cue finds it again."""
        from player.window.main_pause import live_target
        desk = self.flat_deck(remove_played=True, auto_advance=False)
        self.table.current_play_row = self.song_rows()[0]
        self.end(desk, "end of file")
        _t, row, path = live_target(desk._between.cue_next, desk._between.cue_place)
        self.assertEqual(Path(path).name, "LW2.mp3")
        self.assertEqual(Path(self.table.row_meta[row].entry.path).name, "LW2.mp3")

    # Review 2026-12-24 DP2: the list holds the waiting title a second time.

    def waiting_title_deleted(self, desk, round_over=False):
        """The title after the first is taken out; a copy stands at the end."""
        rows = self.song_rows()
        self.table.row_meta[rows[2]].entry = self.table.row_meta[rows[1]].entry
        self.table.current_play_row = rows[0]
        self.end(desk, "end of file")
        if round_over:
            desk._finish_round("R", desk._between.cue_next)
        waiting = next(r for r in self.song_rows()
                       if self.table.row_meta[r].entry.path.name == "LW2.mp3")
        self.table.row_meta[waiting].entry = None

    def test_a_deleted_cued_title_is_not_replaced_by_a_copy_further_on(self):
        desk = self.flat_deck(auto_advance=False)
        self.waiting_title_deleted(desk)
        with mock.patch.object(desk, "_play_or_stop") as played:
            desk._cue_next_song()
        played.assert_not_called()

    def test_a_deleted_round_start_is_not_replaced_by_a_copy_further_on(self):
        desk = self.flat_deck(auto_advance=False)
        self.waiting_title_deleted(desk, round_over=True)
        with mock.patch.object(self.table, "on_play_click") as played:
            self.assertFalse(desk._start_next_round())
        played.assert_not_called()

    def test_a_tournament_round_empties_the_slot(self):
        """A heat grid keeps its slot, as Del on a title does."""
        desk = self.deck(remove_played=True)
        row = self.song_rows()[0]
        self.table.current_play_row = row
        self.end(desk, "end of file")
        self.assertIsNone(self.table.row_meta[row].entry)

    def test_each_removal_is_one_undo_step(self):
        desk = self.flat_deck(remove_played=True)
        made = self.changes()
        self.table.current_play_row = self.song_rows()[0]
        self.end(desk, "end of file")
        self.assertEqual(len(made), 1)

    def test_a_title_left_by_hand_stays(self):
        """🔉↓ by hand and the ⏸ break button end a title too; not by itself."""
        for reason in ("fade-out finished", "play length"):
            desk = self.flat_deck(remove_played=True)
            self.table.current_play_row = self.song_rows()[0]
            self.end(desk, reason)
            self.assertEqual(len(self.paths()), 3, reason)

    def test_the_list_does_not_start_again_while_it_is_on(self):
        desk = self.flat_deck(remove_played=True, repeat_list=True)
        self.table.current_play_row = self.song_rows()[-1]
        desk._queue_auto_advance()
        self.assertIsNone(desk._between.pending)

    # ===== Core behavior =====

    def test_off_keeps_every_title(self):
        desk = self.flat_deck()
        self.table.current_play_row = self.song_rows()[0]
        self.end(desk, "end of file")
        self.assertEqual(len(self.paths()), 3)

    def test_the_music_is_not_stopped_by_the_removal(self):
        stopped = []
        desk = self.flat_deck(remove_played=True)
        self.table.play_cb = stopped.append
        self.table.current_play_row = self.song_rows()[0]
        self.end(desk, "end of file")
        self.assertEqual(stopped, [])

    def test_a_looping_title_stays(self):
        desk = self.flat_deck(remove_played=True)
        desk._looping = lambda: True
        self.table.current_play_row = self.song_rows()[0]
        self.end(desk, "end of file")
        self.assertEqual(len(self.paths()), 3)

    # ===== Coverage and null checks =====

    def test_nothing_playing_removes_nothing(self):
        desk = self.flat_deck(remove_played=True)
        desk._drop_played_title("end of file")
        self.assertEqual(len(self.paths()), 3)


class SettingsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, settings):
        from gui.dialogs.settings_dialog import SettingsDialog
        dlg = SettingsDialog(settings)
        self.addCleanup(reap_widget, dlg)
        return dlg

    # ===== Acceptance criteria =====

    def test_it_is_saved_from_the_settings_and_off_by_default(self):
        dlg = self.dialog({})
        self.assertIs(dlg.values()["remove_played"], False)
        dlg.remove_played_chk.setChecked(True)
        self.assertIs(dlg.values()["remove_played"], True)

    def test_it_disables_start_again(self):
        dlg = self.dialog({})
        dlg.remove_played_chk.setChecked(True)
        self.assertFalse(dlg.repeat_chk.isEnabled())
        dlg.remove_played_chk.setChecked(False)
        self.assertTrue(dlg.repeat_chk.isEnabled())

    # ===== Core behavior =====

    def test_a_stored_choice_starts_with_start_again_disabled(self):
        dlg = self.dialog({"remove_played": True})
        self.assertTrue(dlg.remove_played_chk.isChecked())
        self.assertFalse(dlg.repeat_chk.isEnabled())


if __name__ == "__main__":
    unittest.main()
