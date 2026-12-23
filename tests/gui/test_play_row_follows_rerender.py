#!/usr/bin/env python3
"""Tests that the ■ marker follows the playing TITLE through a re-render.

Run:  py -m unittest tests.gui.test_play_row_follows_rerender -v

`current_play_row` is a row number. Toggling the grouping, rebuilding a
dynamic deck or reordering a dance re-renders the table through `load()`, and
the row numbers move under the title that is playing. The marker then sat on
whatever slid into that row, and auto-advance continued from the wrong place.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_playrow_"))

from PySide6.QtWidgets import QApplication

from gui.table.playlist_table import PlaylistTable
from gui.table.table_load import HeatGrid
from planner.models import MusicEntry, RoundConfig
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)


def _e(dance: str, n: int) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\music\{dance}{n}.mp3"),
                      title=f"{dance} {n}", dance=dance, bpm=None)


class PlayRowFollowsRerenderTest(unittest.TestCase):

    def setUp(self):
        self.t = PlaylistTable()
        self.addCleanup(reap_widget, self.t)
        self.playing = _e("LW", 3)

    def _load(self, dances=("LW", "TG"), dynamic=False, playlist=None):
        playlist = playlist or {
            "Vorrunde": [[_e("LW", 1), _e("TG", 2)]],
            "Finale": [[self.playing, _e("TG", 4)]],
        }
        rounds = [RoundConfig(name=n, heats=1, tier="final") for n in playlist]
        kw = {"grid": HeatGrid(dynamic=True, capacity=[1, 1])} if dynamic else {}
        self.t.load(playlist, list(dances), rounds, "S",
                    play_cb=lambda *a: None, suggester=None, use_timbre=False,
                    **kw)

    def _row_of(self, title: str) -> int:
        return next(r for r, m in self.t.row_meta.numbered()
                    if m.entry.title == title)

    def _start(self):
        self.t.current_play_row = self._row_of(self.playing.title)

    def _marked_title(self):
        m = self.t.row_meta.at(self.t.current_play_row)
        return m.entry.title if m is not None and m.entry else None

    def test_dropping_the_headers_keeps_the_marker_on_the_title(self):
        self._load()
        self._start()
        self.t.set_grouping(2)
        self.assertEqual(self._marked_title(), self.playing.title)

    def test_restoring_the_headers_keeps_the_marker_on_the_title(self):
        self._load()
        self.t.set_grouping(2)
        self._start()
        self.t.set_grouping(0)
        self.assertEqual(self._marked_title(), self.playing.title)

    def test_reordering_the_dances_keeps_the_marker_on_the_title(self):
        self._load()
        self._start()
        self.t._reorder_dance("LW", "TG")
        self.assertEqual(self._marked_title(), self.playing.title)

    def test_a_dynamic_rebuild_keeps_the_marker_on_the_title(self):
        self._load(dynamic=True)
        self.t.set_grouping(2)
        self._start()
        self.t.set_grouping(0)          # → _rebuild_dynamic
        self.assertEqual(self._marked_title(), self.playing.title)

    def test_a_load_without_the_title_clears_the_marker(self):
        self._load()
        self._start()
        self._load(playlist={"Finale": [[_e("LW", 7), _e("TG", 8)]]})
        self.assertEqual(self.t.current_play_row, -1)

    def _move_block(self, title: str, onto: str):
        self.t._move_rows_block([self._row_of(title)], self._row_of(onto))
        app.processEvents()             # the rows are redrawn in a 0 ms timer

    def test_a_block_move_elsewhere_keeps_the_marker(self):
        """Moving rows the playing title is not part of must leave it alone."""
        self._load()
        self._start()                    # LW 3 plays
        self._move_block("TG 2", onto="TG 4")
        self.assertEqual(self._marked_title(), self.playing.title)

    def test_a_block_move_of_the_playing_title_takes_the_marker_along(self):
        self._load()
        self._start()
        self._move_block(self.playing.title, onto="LW 1")
        self.assertEqual(self._marked_title(), self.playing.title)


class RemovingThePlayingTitleStopsItTest(unittest.TestCase):
    """✖ heat / ✖ round clicked on ANOTHER row of the block the playing title
    sits in: the title leaves the deck, so the music has to stop — the desk
    decides that on `loaded`, as it does for every re-render."""

    _load = PlayRowFollowsRerenderTest._load
    _row_of = PlayRowFollowsRerenderTest._row_of
    start = PlayRowFollowsRerenderTest._start
    _marked_title = PlayRowFollowsRerenderTest._marked_title

    def setUp(self):
        PlayRowFollowsRerenderTest.setUp(self)
        from tests.player.test_double_click_play import _Desk
        self._load(dynamic=True)
        self.start()
        self.t.confirm_delete = lambda *_a: True
        self.desk = _Desk(playing=self.playing.path)
        self.desk._between.pending = None
        self.t.loaded.connect(self.desk._stop_if_playing_from)  # as MainWindow wires it

    def test_removing_its_heat_stops_the_music(self):
        self.t._remove_dynamic_heat(self._row_of("TG 4"))
        self.assertIn((None, True), self.desk.calls)
        self.assertEqual(self.t.current_play_row, -1)

    def test_removing_its_round_stops_the_music(self):
        self.t._remove_dynamic_round(self._row_of("TG 4"))
        self.assertIn((None, True), self.desk.calls)
        self.assertEqual(self.t.current_play_row, -1)

    def test_removing_its_heat_on_its_own_row_stops_the_music(self):
        self.t._remove_dynamic_heat(self._row_of(self.playing.title))
        self.assertIn((None, True), self.desk.calls)
        self.assertEqual(self.t.current_play_row, -1)

    def test_a_playing_title_that_moves_up_plays_on(self):
        """Review 2026-12-22 TB9: the music stopped before the titles moved."""
        self._load(dynamic=True, playlist={
            "Vorrunde": [[None, _e("TG", 2)], [self.playing, _e("TG", 4)]]})
        self.start()
        self.desk.calls.clear()
        sent = []
        self.t.play_cb = sent.append
        self.t._remove_dynamic_heat(self._row_of(self.playing.title))
        self.assertEqual((sent, self.desk.calls), ([], []))
        self.assertEqual(self._marked_title(), self.playing.title)

    def test_a_title_planned_twice_plays_on_with_its_marker(self):
        """One of its two heats goes, whichever: the deck still holds the
        file, so the desk plays on and needs a row to go on from."""
        for removed in (0, 1):
            with self.subTest(removed_heat=removed):
                self._load(dynamic=True, playlist={
                    "Vorrunde": [[self.playing, _e("TG", 2)], [_e("LW", 3), _e("TG", 4)]]})
                rows = [r for r, m in self.t.row_meta.numbered()
                        if m.entry.title == self.playing.title]
                self.t.current_play_row = rows[1]
                self.desk.calls.clear()
                self.t._remove_dynamic_heat(rows[removed])
                self.assertEqual(self._marked_title(), self.playing.title)
                self.assertEqual(self.desk.calls, [])

    def test_removing_another_heat_keeps_playing(self):
        self.t._remove_dynamic_heat(self._row_of("TG 2"))
        self.assertEqual(self.desk.calls, [])
        self.assertEqual(self._marked_title(), self.playing.title)


class ARerolledPlayingRowPlaysOnTest(unittest.TestCase):
    """The playing row got another title (↺): the old one plays to its end,
    also when a later edit re-renders the deck, which no longer holds its file.
    Only the slot leaving the deck stops the music."""

    _load = PlayRowFollowsRerenderTest._load
    _row_of = PlayRowFollowsRerenderTest._row_of
    start = PlayRowFollowsRerenderTest._start
    _marked_title = PlayRowFollowsRerenderTest._marked_title

    def setUp(self):
        RemovingThePlayingTitleStopsItTest.setUp(self)
        row = self.t.current_play_row
        self.t._store_pick(self.t.row_meta[row], _e("LW", 9))
        self.t._follow_reroll(row)

    def test_a_re_render_plays_on(self):
        self.t._rebuild_dynamic()
        self.assertEqual(self.desk.calls, [])
        self.assertEqual(self._marked_title(), "LW 9")

    def test_removing_another_heat_plays_on(self):
        self.t._remove_dynamic_heat(self._row_of("TG 2"))
        self.assertEqual(self.desk.calls, [])
        self.assertEqual(self._marked_title(), "LW 9")

    def test_removing_its_heat_stops_the_music(self):
        self.t._remove_dynamic_heat(self._row_of("LW 9"))
        self.assertIn((None, True), self.desk.calls)

    def test_removing_its_round_stops_the_music(self):
        self.t._remove_dynamic_round(self._row_of("TG 4"))
        self.assertIn((None, True), self.desk.calls)

    def test_a_new_list_stops_the_music(self):
        self._load(playlist={"Finale": [[_e("LW", 7), _e("TG", 8)]]})
        self.assertIn((None, True), self.desk.calls)


class LoadingAnotherFlatListStopsItTest(unittest.TestCase):
    """BUG_REVIEW B5.3: only `load()` told the desk its playing title was
    gone. A theme, warm-up, running order or wishlist loaded over the playing
    one — or a warm-up edit that took the title out — left it running with no
    ■ anywhere, and ⏭ / auto-advance with nowhere to go on from."""

    _row_of = PlayRowFollowsRerenderTest._row_of
    start = PlayRowFollowsRerenderTest._start

    def setUp(self):
        PlayRowFollowsRerenderTest.setUp(self)
        from tests.player.test_double_click_play import _Desk
        self.first = [_e("LW", 1), _e("TG", 2), self.playing, _e("TG", 4)]
        self.other = [_e("SW", 5), _e("VW", 6)]
        self.desk = _Desk(playing=self.playing.path)
        self.desk._between.pending = None

    def _play_in(self, load):
        load(self.first)
        self.start()
        self.t.loaded.connect(self.desk._stop_if_playing_from)  # as MainWindow wires it

    def _theme(self, entries):
        self.t.load_theme(entries, "Theme", play_cb=lambda *a: None, suggester=None)

    def _warmup(self, entries):
        self.t.load_warmup(entries, "Warm-up", style="S", dance_class="S",
                           relax=True, play_cb=lambda *a: None, suggester=None)

    def _player_list(self, entries):
        self.t.load_player_list(entries, "Order", play_cb=lambda *a: None)

    def _wishlist(self, entries):
        self.t.load_wishlist(entries, play_cb=lambda *a: None, suggester=None)

    def test_each_loader_stops_a_title_it_no_longer_holds(self):
        for load in (self._theme, self._warmup, self._player_list, self._wishlist):
            with self.subTest(load.__name__):
                self.desk.calls.clear()
                self.desk._playback.path = self.playing.path
                self._play_in(load)
                load(self.other)
                self.t.loaded.disconnect(self.desk._stop_if_playing_from)
                self.assertIn((None, True), self.desk.calls)
                self.assertEqual(self.t.current_play_row, -1)

    def test_each_loader_keeps_a_title_it_still_holds(self):
        for load in (self._theme, self._warmup, self._player_list, self._wishlist):
            with self.subTest(load.__name__):
                self.desk.calls.clear()
                self._play_in(load)
                load(self.other + [self.playing])
                self.t.loaded.disconnect(self.desk._stop_if_playing_from)
                self.assertEqual(self.desk.calls, [])

    def test_a_warmup_edit_that_drops_the_title_stops_it(self):
        self._play_in(self._warmup)
        with mock.patch.object(self.t, "load_warmup",
                               side_effect=AssertionError("not edited in place")):
            self.t.reload_warmup([e for e in self.first if e is not self.playing])
        self.assertIn((None, True), self.desk.calls)
        self.assertEqual(self.t.current_play_row, -1)

    def test_a_warmup_edit_elsewhere_keeps_playing(self):
        self._play_in(self._warmup)
        with mock.patch.object(self.t, "load_warmup",
                               side_effect=AssertionError("not edited in place")):
            self.t.reload_warmup(self.first[:3])
        self.assertEqual(self.desk.calls, [])
        self.assertEqual(self.t.row_meta.at(self.t.current_play_row).entry, self.playing)


class ReplaceAnswerKeepsThePlayingTitleTest(unittest.TestCase):
    """Review TA1: "Replace" in the duplicate question threw the playing title
    out of its list, and the desk stopped the music in the middle of it."""

    _row_of = PlayRowFollowsRerenderTest._row_of
    start = PlayRowFollowsRerenderTest._start
    _marked_title = PlayRowFollowsRerenderTest._marked_title
    _warmup = LoadingAnotherFlatListStopsItTest._warmup
    _player_list = LoadingAnotherFlatListStopsItTest._player_list
    _wishlist = LoadingAnotherFlatListStopsItTest._wishlist

    def setUp(self):
        LoadingAnotherFlatListStopsItTest.setUp(self)
        self.cut = MusicEntry(path=Path(r"C:\cuts\LW3 (cut).mp3"), title="LW 3 cut", dance="LW")
        self.new = _e("TG", 9)
        self.toast = mock.patch("gui.table.table_play_start.show_toast").start()
        self.addCleanup(mock.patch.stopall)

    def _answer(self, *answers):
        """The drop's titles are twins of LW 3 and TG 4, answered in order."""
        held = [self.playing, self.first[3]][:len(answers)]
        dropped = [self.cut, self.new][:len(answers)]
        pairs = [(d, h, False) for d, h in zip(dropped, held, strict=True)]
        mock.patch.object(self.t, "_drop_dup_pairs", return_value=pairs).start()
        mock.patch.object(self.t, "_ask_drop_duplicates", return_value=list(answers)).start()
        mock.patch.object(self.t, "_resolve_drop_entries", return_value=dropped).start()
        mock.patch.object(self.t, "_collect_drop_entries", return_value=dropped).start()

    def _titles(self):
        return [e.title for e in self.t.row_meta.entries()]

    def _play_in(self, load):
        LoadingAnotherFlatListStopsItTest._play_in(self, load)

    def _insert(self, load):
        return (self.t.insert_drop_files if load == self._wishlist
                else self.t._insert_warmup_files)([Path("x.mp3")], 0)

    def test_a_flat_list_keeps_it_and_takes_the_other_titles(self):
        for load in (self._warmup, self._player_list, self._wishlist):
            with self.subTest(load.__name__):
                self._play_in(load)
                self._answer("replace", "replace")
                self.assertEqual(self._insert(load), 1)
                self.t.loaded.disconnect(self.desk._stop_if_playing_from)
                self.assertEqual(self.desk.calls, [])
                self.assertEqual(self._marked_title(), self.playing.title)
                self.assertCountEqual(self._titles(), ["LW 1", "TG 2", "LW 3", "TG 9"])
                self.assertIn("LW 3", self.toast.call_args.args[1])

    def test_a_dynamic_deck_keeps_it_and_takes_the_other_titles(self):
        self._load(dynamic=True)
        self.first[3] = self.t.row_meta[self._row_of("TG 4")].entry
        self.start()
        self.t.loaded.connect(self.desk._stop_if_playing_from)
        self._answer("replace", "replace")
        with mock.patch.object(self.t, "_check_recordings_later"), \
                mock.patch.object(self.t, "_confirm_cross_style", return_value=True), \
                mock.patch.object(self.t, "_probe_then_mark"), \
                mock.patch.object(self.t, "_find_duplicate",
                                  side_effect=lambda e: ("soft", self.playing if e is self.cut
                                                         else self.first[3])):
            self.t._dynamic_drop(mock.Mock(), -1)
        self.assertEqual(self.desk.calls, [])
        self.assertEqual(self._marked_title(), self.playing.title)
        self.assertCountEqual(self._titles(), ["LW 1", "TG 2", "LW 3", "TG 9"])

    _load = PlayRowFollowsRerenderTest._load

    def test_a_ctrl_drop_onto_it_in_a_dynamic_deck_keeps_it(self):
        self._load(dynamic=True)
        self.start()
        self.assertFalse(self.t._dynamic_replace_slot(self._row_of("LW 3"), self.cut))
        self.assertIn("LW 3", self._titles())
        self.toast.assert_called_once()

    def test_a_title_only_cued_is_replaced(self):
        """Loading a list marks its first title; nobody hears it yet."""
        self._play_in(self._player_list)
        self._answer("replace")
        with mock.patch.object(type(self.t.host), "title_cued", return_value=True):
            self.assertEqual(self._insert(self._player_list), 1)
        self.assertNotIn("LW 3", self._titles())

    def test_the_title_the_pause_leads_into_is_kept(self):
        """No row runs in the pause between two titles, and the desk ends the
        evening there when the title it waits for is gone."""
        self._play_in(self._player_list)
        row, self.t.current_play_row = self.t.current_play_row, -1
        self._answer("replace")
        with mock.patch.object(type(self.t.host), "waiting_titles",
                               return_value=[(row, self.playing.path)]):
            self.assertEqual(self._insert(self._player_list), 0)
        self.assertIn("LW 3", self._titles())

    def test_the_host_reads_what_the_desks_wait_for(self):
        self._play_in(self._player_list)
        self.desk._between.pending = (self.t, 2, self.playing.path)
        self.desk._between.round_start = (mock.sentinel.other, 0, Path("x"))
        self.t.desks = [self.desk]          # a table without a window is its own
        self.assertEqual(self.t.host.waiting_titles(), [(2, self.playing.path)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
