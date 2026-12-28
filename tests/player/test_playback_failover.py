#!/usr/bin/env python3
"""A title that will not play hands over to the next one when the evening runs
by itself.

Run:  py -m unittest tests.player.test_playback_failover -v

A playback error used to reset and stop. In Playing mode with ⏭ auto-advance on,
that meant a corrupt or missing file stopped the music on the floor. Now the
failure is logged, the title is remembered as failed (its rows turn red through
the live issue marks until it plays again), a toast names it, and the next title
of the same round starts. The end of a round stays a stop, as it is for a title
that ends normally, and so does 🔁: it would only hand the broken title to itself.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_failover_"))

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication

from gui.window.main_music import MusicCheckMixin
from player.audio.playback_state import PlaybackState
from player.window.main_player_desk import PlayerDeskMixin
from tests.player.audio.test_repeat_list import _Desk, _Fixture, _MediaStub, _song


class _FailDesk(_Desk):

    def __init__(self, table, playing=True, **settings):
        super().__init__(table, **settings)
        self.playing = playing
        self._playback = PlaybackState()
        self.cued = False
        self.pending_load = None
        self.failover_load = None
        self.lufs_pending = None
        self.lufs_token = -1
        self.resets = []

    def _is_playing_mode(self) -> bool:
        return self.playing

    def _reset_playback_ui(self, message: str):
        self.resets.append(message)
        for t in self._deckset.all_tables:
            t.on_playback_stopped()


class FailoverTest(_Fixture):

    def failing_desk(self, row_index: int, playing=True, **settings):
        base = {"auto_advance": True}
        base.update(settings)
        self.deck()                                   # builds self.table
        desk = _FailDesk(self.table, playing=playing, **base)
        rows = self.song_rows()
        row = rows[row_index]
        self.table.current_play_row = row
        path = self.table.row_meta.at(row).entry.path
        desk.player.setSource(QUrl.fromLocalFile(str(path)))
        self.started = []
        self.table.on_play_click = lambda r, p: self.started.append((r, p))
        return desk, rows, path

    def break_play(self, desk):
        with mock.patch("player.window.main_load.show_toast") as toast:
            desk._on_player_error(None, "Could not decode the file")
            QApplication.processEvents()
        return toast

    def test_the_next_title_of_the_round_starts(self):
        desk, rows, broken = self.failing_desk(0)
        toast = self.break_play(desk)
        nxt = self.table.row_meta.at(rows[1]).entry.path
        self.assertEqual(self.started, [(rows[1], nxt)])
        self.assertEqual(len(desk.resets), 1)
        self.assertIn(broken.stem, toast.call_args.args[1])

    def test_the_failed_title_is_remembered(self):
        desk, _rows, broken = self.failing_desk(0)
        self.break_play(desk)
        self.assertIn(str(broken), desk._playback.failed)
        self.assertIn("Could not decode", desk._playback.failed[str(broken)])

    def test_the_end_of_a_round_stays_a_stop(self):
        desk, _rows, broken = self.failing_desk(1)    # TG 1, Finale follows
        self.break_play(desk)
        self.assertEqual(self.started, [])
        self.assertIn(str(broken), desk._playback.failed)

    def test_a_broken_last_title_starts_the_list_again(self):
        """🔁 Start again at the end: a last title that plays goes on with the
        first one, and so does one that will not."""
        desk, rows, _broken = self.failing_desk(3, repeat_list=True)
        self.break_play(desk)
        first = self.table.row_meta.at(rows[0]).entry.path
        self.assertEqual(self.started, [(rows[0], first)])

    def test_a_list_of_broken_titles_stops_at_its_end(self):
        desk, rows, _broken = self.failing_desk(3, repeat_list=True)
        for row in rows[:3]:
            desk._playback.failed[str(self.table.row_meta.at(row).entry.path)] = "broken"
        self.break_play(desk)
        self.assertEqual(self.started, [], "the list goes round in silence")

    def test_without_auto_advance_nothing_starts(self):
        desk, _rows, _p = self.failing_desk(0, auto_advance=False)
        self.break_play(desk)
        self.assertEqual(self.started, [])

    def test_outside_playing_mode_nothing_starts(self):
        desk, _rows, _p = self.failing_desk(0, playing=False)
        self.break_play(desk)
        self.assertEqual(self.started, [])

    def test_a_title_waiting_for_play_starts_nothing_when_it_fails(self):
        desk, _rows, broken = self.failing_desk(0)
        desk.cued = True              # loaded with start=False: ⏯ was not pressed
        self.break_play(desk)
        self.assertEqual(self.started, [], "music started on a deck waiting for ⏯")
        self.assertIn(str(broken), desk._playback.failed)

    def test_a_cued_title_that_fails_after_play_was_pressed_hands_over(self):
        desk, rows, broken = self.failing_desk(0)
        desk.cued = True
        desk.player.stop = lambda: None
        # The real load, up to the wait for the title's level.
        with mock.patch.multiple(desk, _stop_background_analysis=mock.Mock(),
                                 _remember_stop_point=mock.Mock(),
                                 _stop_play_timer=mock.Mock(),
                                 _crossfade_takes=mock.Mock(),
                                 _await_loudness=mock.Mock(return_value=True),
                                 create=True):
            desk._load_track(broken, True)       # what ⏯ on a cued title runs
        self.break_play(desk)
        self.assertEqual([r for r, _p in self.started], [rows[1]])

    def test_a_title_already_chosen_is_not_skipped(self):
        """Review 2026-12-25 B11: ⏭ twice, the first of the two is broken. Its
        error comes while the second waits in the load limit."""
        desk, rows, broken = self.failing_desk(0)
        self.table.current_play_row = rows[1]
        chosen = self.table.row_meta.at(rows[1]).entry.path
        desk.pending_load = (chosen, True)
        self.break_play(desk)
        self.assertEqual(self.started, [], "the chosen title was skipped")
        self.assertEqual(desk.resets, [], "the reset drops the waiting load")
        self.assertEqual(desk.pending_load, (chosen, True))
        self.assertIn(str(broken), desk._playback.failed)

    def test_a_chosen_title_waiting_for_its_loudness_is_not_skipped(self):
        """The broken file came from a slow disk: its error is later than the
        load limit."""
        desk, rows, _broken = self.failing_desk(0)
        self.table.current_play_row = rows[1]
        desk.lufs_pending = self.table.row_meta.at(rows[1]).entry.path
        desk.lufs_token = desk._playback.token
        self.break_play(desk)
        self.assertEqual(self.started, [], "the chosen title was skipped")
        self.assertEqual(desk.resets, [], "the reset ends the wait")

    def test_the_broken_file_is_let_go_while_another_title_waits(self):
        """⏭ ⏮ (error) ⏭: chosen again, the broken title has to be opened
        anew. Still the player's source, it would report no second error, and
        the hall would wait for the watchdog."""
        desk, rows, broken = self.failing_desk(0)
        waiting = self.table.row_meta.at(rows[1]).entry.path
        desk.pending_load = (waiting, True)
        self.break_play(desk)
        self.assertNotEqual(desk.player.source(), QUrl.fromLocalFile(str(broken)))
        self.assertEqual(desk.pending_load, (waiting, True))

    def test_a_broken_title_chosen_again_hands_over_at_once(self):
        """⏭ ⏮ ⏭: the title that waits is the broken one itself."""
        desk, rows, broken = self.failing_desk(0)
        desk.pending_load = (broken, True)
        self.break_play(desk)
        self.assertEqual([r for r, _p in self.started], [rows[1]])

    def test_next_pressed_for_the_broken_title_does_not_skip_its_follower(self):
        """The other order: the second ⏭ comes just after the failover chose
        the follower, which still waits in the load limit. One more ⏭ is a
        skip as ever."""
        desk, rows, _broken = self.failing_desk(0)
        follower = self.table.row_meta.at(rows[1]).entry.path
        self.table.on_play_click = lambda _row, path: setattr(
            desk, "pending_load", (path, True))
        self.break_play(desk)
        self.assertEqual(desk.pending_load, (follower, True))
        with mock.patch.object(desk, "_preview_skip", create=True) as skip:
            desk._on_player_next()
            skip.assert_not_called()
            desk._on_player_next()
            skip.assert_called_once_with(1)

    def test_that_press_from_the_taskbar_keeps_the_time_mark_of_the_title_after(self):
        desk, _rows, _broken = self.failing_desk(0)
        desk.pending_load = desk.failover_load = (Path("follower.mp3"), True)
        with mock.patch("player.window.main_player_desk.skip_step_target",
                        return_value=(self.table, 2, Path("after.mp3"))), \
                mock.patch.object(desk, "_clear_resume", create=True) as clear:
            PlayerDeskMixin._forget_skip_marker(desk, +1)
            clear.assert_not_called()
            desk.pending_load = None
            PlayerDeskMixin._forget_skip_marker(desk, +1)
            clear.assert_called_once()

    def test_a_title_that_loads_again_loses_its_mark(self):
        desk, _rows, broken = self.failing_desk(0)
        self.break_play(desk)
        desk._playback.path = broken
        desk._playback.ready_logged = True
        desk.resume_seek_ms = None
        desk._on_media_status(QMediaPlayer.MediaStatus.LoadedMedia)
        self.assertNotIn(str(broken), desk._playback.failed)


class _PauseDesk(_FailDesk):
    """The real reset: it stops the play timer, and that is what clears the
    pending advance."""

    def __init__(self, table, **settings):
        from PySide6.QtWidgets import QLabel

        from player.audio.mix import OutputMix
        super().__init__(table, **settings)
        self._mix = OutputMix()
        self.player.stop = lambda: None
        self.now_playing = QLabel()
        self.preview = None

    def _reset_playback_ui(self, message: str):
        from player.window.main_load import TrackLoadMixin
        self.resets.append(message)
        TrackLoadMixin._reset_playback_ui(self, message)

    def _reset_aux_play_markers(self):
        pass


class PreloadFailureTest(_Fixture):
    """The pause before the next dance opens its file ahead. A broken next
    file fails right there — while the hall is in the pause and no row plays
    any more — and the evening must still walk on to a title that plays."""

    def three_dance_desk(self, round_break=False):
        """LW, TG, WW in one round — or with `round_break` LW, TG and a
        Finale of two more."""
        from gui.table.playlist_table import PlaylistTable
        from planner.models import RoundConfig
        from tests.player.audio.test_repeat_list import _song
        from tests.qt_test_support import reap_widget
        self.table = PlaylistTable()
        self.addCleanup(reap_widget, self.table)
        if round_break:
            self.table.load(
                {"Vorrunde": [[_song("LW", 1), _song("TG", 1)]],
                 "Finale": [[_song("LW", 2), _song("TG", 2)]]}, ["LW", "TG"],
                [RoundConfig(name="Vorrunde", heats=1, tier="early"),
                 RoundConfig(name="Finale", heats=1, tier="final")],
                "S", play_cb=None, suggester=None, use_timbre=False)
        else:
            self.table.load(
                {"Vorrunde": [[_song("LW", 1), _song("TG", 1), _song("WW", 1)]]},
                ["LW", "TG", "WW"],
                [RoundConfig(name="Vorrunde", heats=1, tier="early")],
                "S", play_cb=None, suggester=None, use_timbre=False)
        desk = _PauseDesk(self.table, auto_advance=True, pause_enabled=True,
                          pause_secs=20)
        self.addCleanup(reap_widget, desk)
        rows = self.song_rows()
        self.table.current_play_row = rows[0]
        path = self.table.row_meta.at(rows[0]).entry.path
        desk._playback.path = path
        desk.player.setSource(QUrl.fromLocalFile(str(path)))
        self.started = []
        self.table.on_play_click = lambda r, p: self.started.append((r, p))
        return desk, rows

    def into_the_pause(self, desk, row):
        """The title at `row` has ended: the pause is armed and the file
        after it preloaded."""
        self.table.current_play_row = row
        desk._queue_auto_advance()
        self.table.on_playback_stopped()           # as the title's end does

    def break_preload(self, desk):
        QApplication.processEvents()   # the old title's queued errors are gone
        with mock.patch("player.window.main_load.show_toast"):
            desk._on_player_error(None, "Could not decode the file")
            QApplication.processEvents()

    # ===== Acceptance criteria =====

    def test_a_broken_next_file_skips_on_to_the_one_after(self):
        desk, rows = self.three_dance_desk()
        broken = self.table.row_meta.at(rows[1]).entry.path
        self.into_the_pause(desk, rows[0])
        self.assertEqual(desk._between.pending[1], rows[1])
        self.assertEqual(Path(desk.player.source().toLocalFile()), broken)
        self.break_preload(desk)
        self.assertIn(str(broken), desk._playback.failed)
        waltz = self.table.row_meta.at(rows[2]).entry.path
        self.assertIsNotNone(desk._between.pending, "the pause ended in silence")
        self.assertEqual(desk._between.pending[1:], (rows[2], waltz))
        self.assertEqual(Path(desk.player.source().toLocalFile()), waltz)
        self.assertEqual(desk.resets, [])

    # ===== Core behavior =====

    def test_an_error_still_queued_for_the_ended_title_skips_nothing(self):
        desk, rows = self.three_dance_desk()
        self.into_the_pause(desk, rows[0])
        with mock.patch("player.window.main_load.show_toast"):
            desk._on_player_error(None, "late error of the old title")
        self.assertEqual(desk._between.pending[1], rows[1])
        self.assertEqual(desk._playback.failed, {})

    def test_a_second_error_of_the_broken_file_does_not_skip_the_next_one(self):
        desk, rows = self.three_dance_desk()
        waltz = self.table.row_meta.at(rows[2]).entry.path
        self.into_the_pause(desk, rows[0])
        QApplication.processEvents()
        with mock.patch("player.window.main_load.show_toast"):
            desk._on_player_error(None, "Could not decode the file")
            desk._on_player_error(None, "Could not decode the file")   # still queued
        self.assertEqual(desk._between.pending[1:], (rows[2], waltz))
        self.assertNotIn(str(waltz), desk._playback.failed)

    def test_a_broken_title_before_a_round_break_ends_the_pause(self):
        desk, rows = self.three_dance_desk(round_break=True)
        self.into_the_pause(desk, rows[0])          # TG 1 is next, Finale after it
        self.assertEqual(desk._between.pending[1], rows[1])
        self.break_preload(desk)
        self.assertIsNone(desk._between.pending)
        self.assertEqual(self.started, [])

    def test_a_broken_last_title_of_the_round_ends_the_pause(self):
        desk, rows = self.three_dance_desk()
        broken = self.table.row_meta.at(rows[2]).entry.path
        self.into_the_pause(desk, rows[1])
        self.break_preload(desk)
        self.assertIsNone(desk._between.pending)
        self.assertIn(str(broken), desk._playback.failed)
        self.assertEqual(self.started, [])

    def test_a_broken_last_title_lets_the_pause_run_on_to_the_first(self):
        """The same with 🔁 Start again at the end: the list begins anew."""
        desk, rows = self.three_dance_desk()
        desk._settings["repeat_list"] = True
        self.into_the_pause(desk, rows[1])
        self.break_preload(desk)
        first = self.table.row_meta.at(rows[0]).entry.path
        self.assertIsNotNone(desk._between.pending, "the pause ended in silence")
        self.assertEqual(desk._between.pending[1:], (rows[0], first))
        self.assertEqual(Path(desk.player.source().toLocalFile()), first)

    def test_a_pause_with_only_broken_titles_left_ends(self):
        desk, rows = self.three_dance_desk()
        desk._settings["repeat_list"] = True
        self.into_the_pause(desk, rows[1])
        for row in rows[:2]:
            desk._playback.failed[str(self.table.row_meta.at(row).entry.path)] = "broken"
        self.break_preload(desk)
        self.assertIsNone(desk._between.pending)


class _LengthStub(_MediaStub):
    """A backend that took the file for something else: it reports `duration`
    and sits at its end."""

    def __init__(self, duration):
        super().__init__()
        self._duration = duration

    def duration(self):
        return self._duration

    def position(self):
        return self._duration


class EndedBeforeItBeganTest(_Fixture):
    """Marcel: a title that plays in Explorer was skipped without a word. The
    backend (ffmpeg) took the file for an MPEG program stream, gave it a length
    of 77 677 s and reported "end of file" at once and without an error — which
    the player met as a title that ended by itself."""

    failing_desk = FailoverTest.failing_desk

    def stand(self, backend_ms, since_play=0.5, row=0):
        """A title `since_play` s into its load that the backend measures at
        `backend_ms` (the library says 180 s)."""
        desk, rows, path = self.failing_desk(row)
        desk.player = _LengthStub(backend_ms)
        entry = self.table.row_meta.at(rows[row]).entry
        desk.library = SimpleNamespace(
            cache=None, lib=SimpleNamespace(entry_for=lambda p: entry))
        desk._playback.path = path
        desk.resume_seek_ms = None
        desk._playback.play_t0 = time.perf_counter() - since_play
        return desk, rows, path

    def end_at_once(self, backend_ms, row=0):
        desk, rows, path = self.stand(backend_ms, row=row)
        with mock.patch("player.window.main_load.show_toast"),                 mock.patch("player.window.main_title_end.show_toast") as toast:
            desk._on_media_status(QMediaPlayer.MediaStatus.EndOfMedia)
            self.settle(desk)
        return desk, rows, path, toast

    @staticmethod
    def settle(desk):
        """Wait for the repair worker and deliver its answer."""
        from player.window.main_audio import pendingWork
        for w in list(pendingWork(desk).repairs.values()):
            w.wait(5000)
        QApplication.processEvents()      # the answer
        QApplication.processEvents()      # what it scheduled (the next title)

    def test_a_length_far_off_the_librarys_at_once_is_a_failure(self):
        desk, rows, path, _toast = self.end_at_once(77_677_747)
        self.assertIn(str(path), desk._playback.failed)
        self.assertEqual(len(desk.resets), 1)

    def test_the_next_title_of_the_round_starts_after_it(self):
        _desk, rows, _path, _toast = self.end_at_once(77_677_747)
        nxt = self.table.row_meta.at(rows[1]).entry.path
        self.assertEqual(self.started, [(rows[1], nxt)])

    def test_the_toast_names_the_title_and_the_way_out(self):
        # the end of a round: no failover, so the toast is this one's
        with mock.patch.dict(os.environ, {"QT_MEDIA_BACKEND": "ffmpeg"}):
            _desk, _rows, path, toast = self.end_at_once(77_677_747, row=1)
        self.assertIn(path.stem, toast.call_args.args[1])
        self.assertIn("Audio backend", toast.call_args.args[1])

    def test_the_end_of_the_round_names_a_title_it_handed_over_from(self):
        """Manual 05: the next title starts, and at the end of the round a
        message names the misread title and the backend that reads it."""
        with mock.patch.dict(os.environ, {"QT_MEDIA_BACKEND": "ffmpeg"}):
            desk, rows, path, toast = self.end_at_once(77_677_747)   # hands over
            self.assertEqual(toast.call_args_list, [], "named before the round ended")
            self.table.current_play_row = rows[1]          # the next title runs out
            desk._playback.path = self.table.row_meta.at(rows[1]).entry.path
            with mock.patch("player.window.main_title_end.show_toast") as toast:
                desk._queue_auto_advance()
        self.assertEqual(len(toast.call_args_list), 1, "no message at the round's end")
        self.assertIn(path.stem, toast.call_args.args[1])
        self.assertIn("Audio backend", toast.call_args.args[1])

    def test_two_misread_titles_of_a_round_share_one_message(self):
        desk, rows, first, _toast = self.end_at_once(77_677_747)   # hands over
        self.table.current_play_row = rows[1]   # the last title of the round, misread too
        second = self.table.row_meta.at(rows[1]).entry.path
        desk._playback.path = second
        with mock.patch("player.window.main_title_end.show_toast") as toast, \
                mock.patch("player.window.main_load.show_toast"):
            desk._title_unreadable(second, 77_677_747)
        self.assertEqual(len(toast.call_args_list), 1)
        self.assertIn(f"{first.stem}, {second.stem}", toast.call_args.args[1])

    def misread_last(self, broken_before=()):
        """The list's last title is misread, the list starts again at its end."""
        desk, rows, path = self.stand(77_677_747, row=3)
        desk._settings["repeat_list"] = True
        for row in broken_before:
            desk._playback.failed[str(self.table.row_meta.at(rows[row]).entry.path)] = "broken"
        with mock.patch("player.window.main_title_end.show_toast") as toast, \
                mock.patch("player.window.main_load.show_toast"):
            desk._title_unreadable(path, 77_677_747)
            QApplication.processEvents()
        return rows, path, toast

    def test_a_misread_last_title_is_named_as_the_list_starts_again(self):
        rows, path, toast = self.misread_last()
        self.assertEqual([r for r, _p in self.started], [rows[0]])
        self.assertEqual(len(toast.call_args_list), 1, "not named at the list's end")
        self.assertIn(path.stem, toast.call_args.args[1])

    def test_a_list_of_misread_titles_stops_with_the_message(self):
        _rows, path, toast = self.misread_last(broken_before=(0, 1, 2))
        self.assertEqual(self.started, [])
        self.assertEqual(len(toast.call_args_list), 1, "it fell silent without a word")
        self.assertIn(path.stem, toast.call_args.args[1])

    def test_the_end_of_a_list_that_starts_again_names_the_misread(self):
        desk, rows, path, _toast = self.end_at_once(77_677_747)   # hands over
        desk._settings["repeat_list"] = True
        self.table.current_play_row = rows[3]
        with mock.patch("player.window.main_title_end.show_toast") as toast:
            desk._queue_auto_advance()
        self.assertEqual(len(toast.call_args_list), 1)
        self.assertIn(path.stem, toast.call_args.args[1])

    def test_the_first_time_it_is_replayed_from_a_repaired_copy(self):
        desk, _rows, path = self.stand(77_677_747)
        copy = path.with_name("repaired.mp3")
        desk._play_or_stop = mock.Mock()
        with mock.patch("player.window.main_title_end.repaired_copy",
                        return_value=copy), \
                mock.patch("player.window.main_title_end.show_toast"):
            desk._on_media_status(QMediaPlayer.MediaStatus.EndOfMedia)
            self.settle(desk)
        self.assertEqual(desk._playback.repaired[str(path)], copy)
        desk._play_or_stop.assert_called_once_with(path)
        self.assertNotIn(str(path), desk._playback.failed)
        self.assertEqual(desk.resets, [])

    def test_a_title_whose_copy_ends_at_once_too_is_a_failure(self):
        desk, _rows, path = self.stand(77_677_747)
        desk._playback.repaired[str(path)] = path.with_name("repaired.mp3")
        desk._play_or_stop = mock.Mock()
        with mock.patch("player.window.main_title_end.repaired_copy") as repair, \
                mock.patch("player.window.main_title_end.show_toast"), \
                mock.patch("player.window.main_load.show_toast"):
            desk._on_media_status(QMediaPlayer.MediaStatus.EndOfMedia)
            QApplication.processEvents()
        repair.assert_not_called()
        desk._play_or_stop.assert_not_called()
        self.assertIn(str(path), desk._playback.failed)

    def test_a_file_that_cannot_be_repaired_is_a_failure(self):
        desk, _rows, path = self.stand(77_677_747)
        desk._play_or_stop = mock.Mock()
        with mock.patch("player.window.main_title_end.repaired_copy",
                        return_value=None), \
                mock.patch("player.window.main_title_end.show_toast"), \
                mock.patch("player.window.main_load.show_toast"):
            desk._on_media_status(QMediaPlayer.MediaStatus.EndOfMedia)
            self.settle(desk)
        desk._play_or_stop.assert_not_called()
        self.assertIn(str(path), desk._playback.failed)

    def test_the_copy_is_made_off_the_gui_thread(self):
        """Review F3: the repair read and wrote the whole file on the GUI
        thread, a freeze for a large title on a slow drive."""
        import threading
        desk, _rows, path = self.stand(77_677_747)
        desk._play_or_stop = mock.Mock()
        threads = []

        def repair(_src):
            threads.append(threading.current_thread())
            return path.with_name("repaired.mp3")
        with mock.patch("player.window.main_title_end.repaired_copy", repair), \
                mock.patch("player.window.main_title_end.show_toast"):
            desk._on_media_status(QMediaPlayer.MediaStatus.EndOfMedia)
            self.settle(desk)
        self.assertEqual(len(threads), 1)
        self.assertIsNot(threads[0], threading.main_thread())
        desk._play_or_stop.assert_called_once_with(path)

    def test_a_copy_that_lands_after_another_title_started_is_kept_quiet(self):
        desk, _rows, path = self.stand(77_677_747)
        desk._play_or_stop = mock.Mock()
        with mock.patch("player.window.main_title_end.repaired_copy",
                        return_value=path.with_name("repaired.mp3")), \
                mock.patch("player.window.main_title_end.show_toast"), \
                mock.patch("player.window.main_load.show_toast"):
            desk._on_media_status(QMediaPlayer.MediaStatus.EndOfMedia)
            desk._playback.token += 1                 # ⏭ while it was copying
            self.settle(desk)
        desk._play_or_stop.assert_not_called()
        self.assertNotIn(str(path), desk._playback.failed)
        self.assertEqual(desk.resets, [])

    def test_the_backend_opens_the_copy_not_the_original(self):
        from player.window.main_load import TrackLoadMixin
        desk, _rows, path = self.stand(180_000)
        copy = path.with_name("repaired.mp3")
        desk._playback.repaired[str(path)] = copy
        desk._settings = {}
        url = TrackLoadMixin._source_url(desk, path)
        self.assertEqual(Path(url.toLocalFile()), copy)

    def test_a_copy_made_in_an_earlier_session_is_opened_at_once(self):
        """Marcel: loading one of the two problem titles still skipped. The copy
        was on disk, but only this session's map knew it, so after a restart the
        first load went to the original, ended at once, and was repaired then."""
        from player.audio import mp3_repair
        from player.window.main_load import TrackLoadMixin
        from tests.player.audio.test_mp3_repair import audio
        desk, _rows, _path = self.stand(180_000)
        src = Path(tempfile.mkdtemp(prefix="dp_prior_")) / "misread.mp3"
        src.write_bytes(audio())
        copy = mp3_repair.repaired_copy(src)   # what the earlier session left
        desk._settings = {}
        self.assertEqual(desk._playback.repaired, {})
        url = TrackLoadMixin._source_url(desk, src)
        self.assertEqual(Path(url.toLocalFile()), copy)
        self.assertEqual(desk._playback.repaired[str(src)], copy)

    def test_a_title_without_a_copy_opens_as_itself(self):
        from player.window.main_load import TrackLoadMixin
        from tests.player.audio.test_mp3_repair import audio
        desk, _rows, _path = self.stand(180_000)
        src = Path(tempfile.mkdtemp(prefix="dp_plain_")) / "fine.mp3"
        src.write_bytes(audio())
        desk._settings = {}
        url = TrackLoadMixin._source_url(desk, src)
        self.assertEqual(Path(url.toLocalFile()), src)
        self.assertEqual(desk._playback.repaired, {})

    def test_a_title_that_ends_where_the_library_says_is_no_failure(self):
        desk, _rows, _path = self.stand(180_000)
        self.assertFalse(desk._ended_before_it_began())

    def test_a_title_that_ran_a_while_is_no_failure_whatever_the_length(self):
        desk, _rows, _path = self.stand(77_677_747, since_play=60)
        self.assertFalse(desk._ended_before_it_began())

    def test_a_title_the_library_does_not_know_is_no_failure(self):
        desk, _rows, _path = self.stand(77_677_747)
        desk.library = SimpleNamespace(
            cache=None, lib=SimpleNamespace(entry_for=lambda p: None))
        self.assertFalse(desk._ended_before_it_began())


class FailedTitleIssueTest(unittest.TestCase):
    """The red row: a failed title is one more live Check-Music issue."""

    def check(self, failed):
        class Win(MusicCheckMixin):
            BEATS_PER_BAR = {"LW": 3, "TG": 2}
            TEMPO_RATIOS = (1.0, 2.0, 0.5)
            MIN_PLAY_SECS = 105
            MAX_PLAY_SECS = 240
            _NOISE_FLOOR_DB = -50.0
            library = SimpleNamespace(cache=None)
            _settings = {}
            desks = property(lambda self: [self])   # the window and its desk in one

        win = Win()
        win._playback = PlaybackState(failed=failed)
        return win.track_issues(_song("LW", 1), probe_silence=False)

    def test_a_failed_title_carries_the_reason(self):
        path = str(_song("LW", 1).path)
        issues = self.check({path: "Could not decode the file"})
        self.assertTrue(any("Could not decode the file" in i for i in issues), issues)

    def test_other_titles_are_untouched(self):
        self.assertEqual(self.check({}), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
