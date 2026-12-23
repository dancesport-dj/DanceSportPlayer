#!/usr/bin/env python3
"""Tests for the two desk conveniences on a deck:

  * a double-click PLAYS the row in playing mode and opens the file in the
    default player while planning (`PlaylistTable._on_row_double_clicked`), and
  * a playlist landing in a deck cues its first title so the player card is not
    blank (`PlayerDeskMixin._cue_first_track`).

Run:  py -m unittest tests.player.test_double_click_play -v

Handing a track to the OS music player mid-tournament is the failure this
guards: the operator double-clicks the next title expecting sound in the hall
and gets a second player fighting the desk for the audio device.
"""

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

# Offscreen BEFORE any QApplication exists, and state files into a temp dir (the
# gui modules resolve those at import time — see test_gui_smoke.py).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_dblclick_"))

from PySide6.QtWidgets import QApplication

from gui import common
from gui.decks.deck_set import DeckSet
from gui.decks.running_order import Row, RunningOrder
from gui.table import table_play_start as gpt
from gui.table.playlist_table import PlaylistTable
from planner.models import MusicEntry
from player.audio.between_dances import BetweenDances
from player.audio.playback_state import PlaybackState
from player.audio.resume_marks import ResumeMarks
from tests.player.desk_support import windowAsDesk
from tests.qt_test_support import reap_widget


def _entry(name: str) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\music\{name}.mp3"), title=name,
                      dance="WW", bpm=29)


class _Silent:
    def stop(self):
        pass


class _Desk(windowAsDesk()):
    """The player desk stripped to the cue decision; `_play_or_stop` records."""

    def __init__(self, playing: Path = None, tables=()):
        self.player = object()          # only tested for truthiness
        self._playback = PlaybackState()
        self._playback.path = playing
        # An armed pause into some other deck: the reload stop takes it too.
        self._between = BetweenDances()
        self.resume = ResumeMarks()   # ↩ the advance clears a title's marker
        self._between.pending = (None, 0, playing) if playing else None
        self._between.round_start = None
        self.announcer = _Silent()
        self._deckset = DeckSet()
        self._deckset.all_tables = tuple(tables)
        self.calls = []

    def _play_or_stop(self, path, start=True):
        self.calls.append((path, start))
        if path is None:
            self._playback.path = None

    # The rest of the stop: each one only has to be called, not to work here.
    def _on_stop_btn(self):
        self.calls.append(("markers reset", None))

    def statusBar(self):
        return self

    def showMessage(self, *_a):
        pass


class _Table(unittest.TestCase):
    """A deck with two song rows and a recorder in place of the player."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.t = PlaylistTable()
        # The table is its own window() here, so the settings the desk keeps on
        # MainWindow hang off it. Started on "a double-click plays" — the party
        # value; the cue-only half has its own case below.
        self.t._settings = {"dblclick_plays": True}
        self.t._acting_desk = lambda: self.t   # …and its one desk
        self.t.setRowCount(2)
        self.t.row_meta = RunningOrder([Row(entry=_entry("first")),
                                         Row(entry=_entry("second"))])
        self.played = []
        self.t.play_cb = self.played.append
        # The C:\music files do not exist; a missing file is refused before it
        # plays (test_row_buttons) — here every file counts as present.
        self.t._start_refused = lambda row, path: False
        self.opened = []
        real_open = gpt.open_in_default_player
        gpt.open_in_default_player = lambda p, parent=None: self.opened.append(p)
        self.addCleanup(setattr, gpt, "open_in_default_player", real_open)
        # 📂 Handing the file to the OS player is a ⚙ setting, off by default;
        # these cases are about what happens when it is on.
        self.addCleanup(common.set_dblclick_action,
                        common.dblclick_action())
        common.set_dblclick_action("external")
        self.addCleanup(reap_widget, self.t)


class DoubleClickTest(_Table):

    def test_planning_mode_opens_the_file(self):
        """Auditioning a candidate while building a list — unchanged behaviour."""
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.opened, [Path(r"C:\music\second.mp3")])
        self.assertEqual(self.played, [])

    def test_planning_mode_plays_in_the_app_by_default(self):
        """⚙ 📂 off — the default: a Mac tester's double-click kept starting
        Apple's Music app with nothing in the settings to stop it. The title
        plays here instead, the way its ▶ would (mini player and all)."""
        common.set_dblclick_action("nothing")
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.opened, [])
        self.assertEqual(self.played, [Path(r"C:\music\second.mp3")])
        self.assertEqual(self.t.current_play_row, 1)

    def test_planning_mode_does_not_stop_the_playing_title(self):
        """Like ▶ it plays — unlike ▶ it never toggles the title off again."""
        common.set_dblclick_action("nothing")
        self.t._on_row_double_clicked(1, 0)
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.played, [Path(r"C:\music\second.mp3")])
        self.assertEqual(self.t.current_play_row, 1)

    def test_playing_mode_plays_the_row(self):
        self.t.set_play_highlight_enabled(True)
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.played, [Path(r"C:\music\second.mp3")])
        self.assertEqual(self.opened, [])            # nothing handed to the OS
        self.assertEqual(self.t.current_play_row, 1)

    def test_the_running_row_is_not_stopped_by_a_double_click(self):
        """No stray double-click may silence the hall mid-heat."""
        self.t.set_play_highlight_enabled(True)
        self.t._on_row_double_clicked(0, 0)
        self.t._on_row_double_clicked(0, 0)
        self.assertEqual(self.played, [Path(r"C:\music\first.mp3")])
        self.assertEqual(self.t.current_play_row, 0)

    def test_nothing_configured_yet_cues(self):
        """The desk is a tournament until a party list says otherwise, and there
        the music starts on ⏯."""
        del self.t._settings
        self.assertFalse(self.t.dblclick_plays())

    def test_a_header_row_does_nothing_in_either_mode(self):
        self.t.row_meta[0] = None
        self.t._on_row_double_clicked(0, 0)
        self.t.set_play_highlight_enabled(True)
        self.t._on_row_double_clicked(0, 0)
        self.assertEqual((self.opened, self.played), ([], []))


class DoubleClickCuesTest(_Table):
    """⚙ Settings → 'Double-click starts the title' switched OFF: the click only
    CUES the title on the player, and ⏯ starts it. For a desk that wants the
    next title loaded and the level seen before anything reaches the hall.

    The table is its own window() here, so the settings dict and the cue route
    hang off it — in the app they belong to MainWindow."""

    def setUp(self):
        super().setUp()
        self.t.set_play_highlight_enabled(True)
        self.t._settings["dblclick_plays"] = False
        self.cued = []
        self.t._on_player_drop = self.cued.append

    def test_the_row_is_cued_and_nothing_starts(self):
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.cued, [r"C:\music\second.mp3"])
        self.assertEqual(self.played, [])
        self.assertEqual(self.opened, [])

    def test_switching_it_back_on_plays_again(self):
        self.t._settings["dblclick_plays"] = True
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.played, [Path(r"C:\music\second.mp3")])
        self.assertEqual(self.cued, [])

    def test_the_running_title_is_not_cued_over_itself(self):
        """Re-loading it would stop the music — the very thing a double-click
        may not do mid-heat."""
        self.t.current_play_row = 1
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.cued, [])

    def test_planning_mode_still_opens_the_file(self):
        """The option is about the player; without one there is nothing to
        cue."""
        self.t.set_play_highlight_enabled(False)
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.opened, [Path(r"C:\music\second.mp3")])
        self.assertEqual(self.cued, [])


class DoubleClickAskTest(_Table):
    """❓ A double-click on another title while one is on the speakers stops
    that one — so it asks first, unless the list's play values say not to.

    The table is its own window() here: `_is_player_running` and the cue
    route hang off it, the question is answered by `answers`."""

    def setUp(self):
        super().setUp()
        self.t.set_play_highlight_enabled(True)
        self.t._is_player_running = lambda: True
        self.cued = []
        self.t._on_player_drop = self.cued.append
        self.asked = []
        self.answers = []

        def ask(title):
            self.asked.append(title)
            return self.answers.pop(0)
        self.t._ask_stop_playing = ask

    def test_no_keeps_the_playing_title(self):
        self.answers = [False]
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.asked, ["second"])
        self.assertEqual(self.played, [])

    def test_yes_plays_the_clicked_title(self):
        self.answers = [True]
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.played, [Path(r"C:\music\second.mp3")])

    def test_a_cue_asks_too(self):
        """Loading the next title stops the running one just the same."""
        self.t._settings["dblclick_plays"] = False
        self.answers = [False]
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.asked, ["second"])
        self.assertEqual(self.cued, [])

    def test_switched_off_it_plays_without_asking(self):
        self.t._settings["tournament_set"] = {"dblclick_ask": False}
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.asked, [])
        self.assertEqual(self.played, [Path(r"C:\music\second.mp3")])

    def test_the_list_values_decide(self):
        """It is a play value: the list's own answer beats the desk's."""
        self.t._settings["tournament_set"] = {"dblclick_ask": True}
        self.t._list_vals = lambda _t: {"dblclick": True, "dblclick_ask": False}
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.asked, [])
        self.assertEqual(self.played, [Path(r"C:\music\second.mp3")])

    def test_a_list_saved_before_it_existed_asks(self):
        self.t._list_vals = lambda _t: {"dblclick": True}
        self.answers = [False]
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.asked, ["second"])

    def test_nothing_playing_asks_nothing(self):
        self.t._is_player_running = lambda: False
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.asked, [])
        self.assertEqual(self.played, [Path(r"C:\music\second.mp3")])


class ResumeMarkQuestionTest(_Table):
    """↩ A title is playing and the double-clicked one has a time marker: one
    question instead of the stop question, because it decides both things."""

    PATH = Path(r"C:\music\second.mp3")

    def setUp(self):
        super().setUp()
        self.t.set_play_highlight_enabled(True)
        self.t._is_player_running = lambda: True
        self.t.resume_marks = {str(self.PATH): 65_000}
        self.cued = []
        self.t._on_player_drop = self.cued.append
        self.cleared = []
        self.t._clear_resume = self.cleared.append
        self.stop_asked = []

        def ask_stop(title):
            self.stop_asked.append(title)
            return True
        self.t._ask_stop_playing = ask_stop
        self.mark_asked = []
        self.answer = None

        def ask_mark(title, ms):
            self.mark_asked.append((title, ms))
            return self.answer
        self.t.ask_resume_mark = ask_mark

    def test_it_starts_at_the_marker(self):
        self.answer = "mark"
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.mark_asked, [("second", 65_000)])
        self.assertEqual(self.stop_asked, [], "one question, not two")
        self.assertEqual(self.cleared, [])
        self.assertEqual(self.played, [self.PATH])

    def test_from_the_top_resets_the_marker_before_the_title_loads(self):
        self.answer = "top"
        order = []
        self.t._clear_resume = lambda p: order.append(("clear", p))
        self.t.play_cb = lambda p: order.append(("play", p))
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(order, [("clear", self.PATH), ("play", self.PATH)])

    def test_cancel_keeps_the_music_and_the_marker(self):
        self.answer = None
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.mark_asked, [("second", 65_000)])
        self.assertEqual(self.cleared, [])
        self.assertEqual(self.played, [])

    def test_a_title_without_a_marker_gets_the_stop_question(self):
        self.t.resume_marks = {}
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.mark_asked, [])
        self.assertEqual(self.stop_asked, ["second"])

    def test_only_cueing_it_gets_the_stop_question(self):
        """The todo asks for this where a double-click starts the title."""
        self.t._settings["dblclick_plays"] = False
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.mark_asked, [])
        self.assertEqual(self.stop_asked, ["second"])

    def test_it_asks_even_with_the_stop_question_switched_off(self):
        """❓ only waives the stop question; where the title starts stays open."""
        self.t._settings["tournament_set"] = {"dblclick_ask": False}
        self.answer = "mark"
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.mark_asked, [("second", 65_000)])
        self.assertEqual(self.played, [self.PATH])

    def test_nothing_playing_asks_nothing(self):
        self.t._is_player_running = lambda: False
        self.t._on_row_double_clicked(1, 0)
        self.assertEqual(self.mark_asked, [])
        self.assertEqual(self.played, [self.PATH])


class ResumeMarkDialogTest(_Table):
    """The real dialog, a button pressed on it the way a hand would."""

    def _press(self, role, text=None):
        from PySide6.QtCore import QTimer
        seen = {}

        def go():
            box = QApplication.activeModalWidget()
            seen["default"] = box.defaultButton().text()
            esc = box.escapeButton()
            seen["escape"] = esc.text() if esc is not None else None
            seen["text"] = box.text()
            buttons = box.buttons()
            seen["count"] = len(buttons)
            seen["order"] = [b.text() for b in buttons]
            next(b for b in buttons if box.buttonRole(b) == role
                 and (text is None or b.text() == text)).click()
        QTimer.singleShot(0, go)
        return self.t.ask_resume_mark("second", 65_000), seen

    def test_the_default_is_the_marker_and_escape_cancels(self):
        # Marcel: Enter should mean "at the marker", not Cancel.
        from PySide6.QtWidgets import QMessageBox
        answer, seen = self._press(QMessageBox.ButtonRole.RejectRole)
        self.assertIsNone(answer)
        self.assertEqual(seen["default"], "At the marker")
        self.assertEqual(seen["escape"], "Cancel")
        self.assertEqual(seen["count"], 3)

    def test_it_names_the_title_and_the_time(self):
        from PySide6.QtWidgets import QMessageBox
        _answer, seen = self._press(QMessageBox.ButtonRole.RejectRole)
        self.assertIn("second", seen["text"])
        self.assertIn("1:05", seen["text"])

    def test_the_marker_button(self):
        from PySide6.QtWidgets import QMessageBox
        self.assertEqual(
            self._press(QMessageBox.ButtonRole.AcceptRole, "At the marker")[0], "mark")

    def test_the_from_the_top_button(self):
        from PySide6.QtWidgets import QMessageBox
        self.assertEqual(
            self._press(QMessageBox.ButtonRole.AcceptRole, "From the beginning")[0], "top")

    def test_from_the_beginning_comes_first(self):
        from PySide6.QtWidgets import QMessageBox
        _answer, seen = self._press(QMessageBox.ButtonRole.RejectRole)
        self.assertEqual(seen["order"][:2], ["From the beginning", "At the marker"])


class DoubleClickEventTest(_Table):
    """The click has to ARRIVE, too.

    Qt's cellDoubleClicked is emitted only when the second press lands on the
    same index the first press stored; a grid that scrolled, a deck header that
    re-laid out on focus or an internal drag in between swallow the whole
    double-click. The desk therefore reads the row out of the event itself."""

    def _dbl(self, row: int):
        """A bare double-click on `row` — no press stored for that index, which
        is exactly what Qt refuses to turn into cellDoubleClicked."""
        from PySide6.QtCore import QEvent, QPointF, Qt
        from PySide6.QtGui import QMouseEvent

        self.t.resize(600, 200)
        pos = QPointF(20, self.t.rowViewportPosition(row) + self.t.rowHeight(row) / 2)
        ev = QMouseEvent(QEvent.Type.MouseButtonDblClick, pos,
                         self.t.viewport().mapToGlobal(pos.toPoint()),
                         Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(self.t.viewport(), ev)

    def test_the_row_under_the_cursor_plays(self):
        self.t.set_play_highlight_enabled(True)
        self._dbl(1)
        self.assertEqual(self.played, [Path(r"C:\music\second.mp3")])

    def test_it_happens_exactly_once(self):
        """Guards against a second route firing as well — in planning mode a
        double route would hand the file to the OS player twice."""
        self._dbl(0)
        self.assertEqual(self.opened, [Path(r"C:\music\first.mp3")])

    def test_the_area_below_the_last_row_is_ignored(self):
        from PySide6.QtCore import QEvent, QPointF, Qt
        from PySide6.QtGui import QMouseEvent

        self.t.resize(600, 400)
        pos = QPointF(20, 380)                       # empty space under the grid
        QApplication.sendEvent(self.t.viewport(), QMouseEvent(
            QEvent.Type.MouseButtonDblClick, pos,
            self.t.viewport().mapToGlobal(pos.toPoint()),
            Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier))
        self.assertEqual((self.opened, self.played), ([], []))

    def test_a_right_double_click_plays_nothing(self):
        """The context menu opens on right-click — it must not start music."""
        from PySide6.QtCore import QEvent, QPointF, Qt
        from PySide6.QtGui import QMouseEvent

        self.t.set_play_highlight_enabled(True)
        self.t.resize(600, 200)
        pos = QPointF(20, self.t.rowViewportPosition(1) + self.t.rowHeight(1) / 2)
        QApplication.sendEvent(self.t.viewport(), QMouseEvent(
            QEvent.Type.MouseButtonDblClick, pos,
            self.t.viewport().mapToGlobal(pos.toPoint()),
            Qt.MouseButton.RightButton, Qt.MouseButton.RightButton,
            Qt.KeyboardModifier.NoModifier))
        self.assertEqual(self.played, [])


class FirstTrackTest(_Table):

    def test_it_finds_the_first_song(self):
        self.assertEqual(self.t.first_track_path(), Path(r"C:\music\first.mp3"))

    def test_it_skips_round_and_dance_headers(self):
        self.t.row_meta = RunningOrder([None, Row(), Row(entry=_entry("second"))])
        self.assertEqual(self.t.first_track_path(), Path(r"C:\music\second.mp3"))

    def test_an_empty_deck_has_none(self):
        self.t.row_meta = RunningOrder()
        self.assertIsNone(self.t.first_track_path())

    def test_loading_a_playlist_announces_it(self):
        seen = []
        self.t.loaded.connect(seen.append)
        self.t.load_wishlist([_entry("wish")], play_cb=None, suggester=None)
        self.assertEqual(seen, [self.t])


class CueFirstTrackTest(_Table):

    def test_an_idle_player_gets_the_first_title_cued(self):
        desk = _Desk()
        desk._cue_first_track(self.t)
        self.assertEqual(desk.calls, [(Path(r"C:\music\first.mp3"), False)])

    def test_it_cues_and_never_starts(self):
        """start=False: loading a deck must not put music in the hall."""
        desk = _Desk()
        desk._cue_first_track(self.t)
        self.assertFalse(desk.calls[0][1])

    def test_a_running_tournament_is_left_alone(self):
        """Generating the next round mid-heat must not touch the player."""
        desk = _Desk(playing=Path(r"C:\music\running.mp3"))
        desk._cue_first_track(self.t)
        self.assertEqual(desk.calls, [])

    def test_an_empty_deck_cues_nothing(self):
        self.t.row_meta = RunningOrder()
        desk = _Desk()
        desk._cue_first_track(self.t)
        self.assertEqual(desk.calls, [])

    def test_no_multimedia_is_harmless(self):
        desk = _Desk()
        desk.player = None
        desk._cue_first_track(self.t)
        self.assertEqual(desk.calls, [])

    def test_the_cued_row_is_marked_on_the_deck(self):
        """The title is on the player, so the deck has to say which one it is —
        the same marker a drop onto the card leaves, and what ⏭ walks on from."""
        desk = _Desk(tables=(self.t,))
        desk._cue_first_track(self.t)
        self.assertEqual(self.t.current_play_row, 0)

    def test_the_cued_row_is_selected(self):
        """At startup the cued title is the row the operator sees picked."""
        desk = _Desk(tables=(self.t,))
        desk._cue_first_track(self.t)
        self.assertEqual(self.t.currentRow(), 0)
        self.assertTrue(self.t.selectionModel().isRowSelected(0))

    def test_an_existing_selection_is_not_taken_away(self):
        """The cue also follows an edit — whatever the operator picked stays."""
        self.t.selectRow(1)
        desk = _Desk(tables=(self.t,))
        desk._cue_first_track(self.t)
        self.assertEqual(self.t.currentRow(), 1)
        self.assertFalse(self.t.selectionModel().isRowSelected(0))

    def test_a_deck_that_cues_nothing_marks_nothing(self):
        self.t.row_meta = RunningOrder()
        desk = _Desk(tables=(self.t,))
        desk._cue_first_track(self.t)
        self.assertEqual(self.t.current_play_row, -1)


class StopOnReloadTest(_Table):
    """A new playlist in the deck the music is playing from stops the music —
    a re-render of the same tracks never does."""

    def desk_for(self, playing: str, play_row: int = 0):
        self.t.current_play_row = play_row
        return _Desk(playing=Path(rf"C:\music\{playing}.mp3"))

    def test_a_new_list_in_the_playing_deck_stops_the_music(self):
        desk = self.desk_for("gone", play_row=-1)   # not among the deck's two rows
        self.t.play_dropped = True                  # as load() says while it emits
        desk._stop_if_playing_from(self.t)
        self.assertIn((None, True), desk.calls)
        self.assertIsNone(desk._between.pending)

    def test_the_stop_clears_the_card_so_the_new_first_track_can_be_cued(self):
        desk = self.desk_for("gone", play_row=-1)
        self.t.play_dropped = True
        desk._stop_if_playing_from(self.t)
        desk._cue_first_track(self.t)
        self.assertEqual(desk.calls[-1], (Path(r"C:\music\first.mp3"), False))

    def test_a_re_render_of_the_same_tracks_keeps_playing(self):
        # A drop, a sort or a grid turning into a running order reloads the
        # deck with the track that is running still in it.
        desk = self.desk_for("second")
        desk._stop_if_playing_from(self.t)
        self.assertEqual(desk.calls, [])

    def test_loading_another_deck_is_left_alone(self):
        desk = self.desk_for("gone", play_row=-1)
        desk._stop_if_playing_from(self.t)
        self.assertEqual(desk.calls, [])

    def test_an_idle_player_has_nothing_to_stop(self):
        self.t.current_play_row = 0
        desk = _Desk()
        desk._stop_if_playing_from(self.t)
        self.assertEqual(desk.calls, [])

    def test_no_multimedia_is_harmless(self):
        desk = self.desk_for("gone")
        desk.player = None
        desk._stop_if_playing_from(self.t)
        self.assertEqual(desk.calls, [])

    # -- through a real load(), which re-finds the running row by path, and
    #    the `loaded` signal the desk listens on --------------------------------

    def _reload(self, *names):
        from planner.models import RoundConfig
        self.t.load({"Runde": [[_entry(n)] for n in names]}, ["WW"],
                    [RoundConfig(name="Runde", heats=len(names), tier="final")],
                    "S", play_cb=self.played.append, suggester=None,
                    use_timbre=False)

    def _song_row(self, name):
        return next(r for r, m in self.t.row_meta.numbered()
                    if m.entry.title == name)

    def test_a_real_load_of_a_new_list_into_the_playing_deck_stops_the_music(self):
        """load() drops the ■ marker when the title is gone; the deck must
        still count as the one the music came from."""
        self._reload("first", "second")
        self.t.current_play_row = self._song_row("first")
        desk = _Desk(playing=_entry("first").path)
        self.t.loaded.connect(desk._stop_if_playing_from)   # as MainWindow wires it
        self._reload("new one", "new two")
        self.assertIn((None, True), desk.calls)

    def test_a_real_re_render_keeps_playing(self):
        self._reload("first", "second")
        self.t.current_play_row = self._song_row("first")
        desk = _Desk(playing=_entry("first").path)
        self.t.loaded.connect(desk._stop_if_playing_from)
        self._reload("second", "first")
        self.assertEqual(desk.calls, [])

    def _pausing_into(self, name):
        """The title ended; the pause before `name` in this deck is running."""
        self._reload("first", "second")
        desk = _Desk(playing=_entry("first").path)
        desk._between.pending = (self.t, self._song_row(name), _entry(name).path)
        return desk

    def test_a_new_list_during_the_pause_cancels_the_advance(self):
        """No running row during the pause — the armed advance names the deck."""
        desk = self._pausing_into("second")
        self.t.loaded.connect(desk._stop_if_playing_from)   # as MainWindow wires it
        self._reload("new one", "new two")
        self.assertIsNone(desk._between.pending)
        self.assertIn(("markers reset", None), desk.calls)

    def test_a_re_render_during_the_pause_keeps_the_advance(self):
        desk = self._pausing_into("second")
        armed = desk._between.pending
        self.t.loaded.connect(desk._stop_if_playing_from)
        self._reload("second", "first")
        self.assertIs(desk._between.pending, armed)
        self.assertEqual(desk.calls, [])

    def test_a_new_list_drops_the_next_round_start_into_it(self):
        self._reload("first", "second")
        desk = _Desk()
        desk._between.round_start = (self.t, self._song_row("second"),
                                  _entry("second").path)
        self.t.loaded.connect(desk._stop_if_playing_from)   # as MainWindow wires it
        self._reload("new one", "new two")
        self.assertIsNone(desk._between.round_start)


class _NoHeat:
    def announce_heat(self):
        return False

    def announce_heat_only(self):
        return False


class AdvanceTargetFollowsTheTitleTest(_Table):
    """The armed advance is a row NUMBER; a re-render during the pause moves
    the title it was armed for. Whatever fires it must find the title again
    instead of starting whatever now sits on the old row."""

    _reload = StopOnReloadTest._reload
    _song_row = StopOnReloadTest._song_row

    def _armed(self, name):
        self._reload("first", "second", "third")
        desk = _Desk(playing=_entry("first").path)
        desk._big_player = None
        desk.play_panel = _NoHeat()
        target = (self.t, self._song_row(name), _entry(name).path)
        return desk, target

    def test_the_pause_starts_the_title_it_was_armed_for(self):
        desk, desk._between.pending = self._armed("second")
        self._reload("third", "first", "second")
        desk._fire_pending_advance()
        self.assertEqual(self.t.current_play_row, self._song_row("second"))

    def test_a_title_gone_from_the_deck_starts_nothing(self):
        desk, desk._between.pending = self._armed("second")
        self._reload("new one", "new two", "new three")
        desk._reset_playback_ui = lambda _message: desk._between.cancel()
        desk._fire_pending_advance()
        self.assertEqual(self.t.current_play_row, -1)
        self.assertIsNone(desk._between.pending)

    def test_the_next_round_starts_on_its_own_title(self):
        desk, desk._between.round_start = self._armed("third")
        self._reload("third", "first", "second")
        self.assertTrue(desk._start_next_round())
        self.assertEqual(self.t.current_play_row, self._song_row("third"))

    def test_the_announcement_names_the_moved_title(self):
        desk, target = self._armed("second")
        self._reload("third", "first", "second")
        self.t.row_meta[self._song_row("second")].dance = "QS"
        code, _heat = desk._announce_dance_of(target)
        self.assertEqual(code, "QS")

    def test_an_unmoved_title_keeps_its_row(self):
        from player.window.main_pause import live_target
        desk, target = self._armed("second")
        self.assertIs(live_target(target), target)
        self._reload("first", "second", "third")
        self.assertEqual(live_target(target)[1], self._song_row("second"))


class MarkedTitleOnSkipAndNextRoundTest(_Table):
    """Marcel: "the play tap that starts the next round and skip still honour
    a marker ... but we get the ask dialog?" - a title the OPERATOR starts asks
    where it starts, whichever button starts it: the skip arrows and the next
    round's tap too, not only the row's own play button."""

    PATH = Path(r"C:\music\second.mp3")

    def setUp(self):
        super().setUp()
        self.t.set_play_highlight_enabled(True)
        self.t._is_player_running = lambda: True
        self.t.resume_marks = {str(self.PATH): 65_000}
        self.t.current_play_row = 0
        self.cleared = []
        self.t._clear_resume = self.cleared.append
        self.asked = []
        self.answer = "mark"

        def ask_mark(title, ms, running=True):
            self.asked.append((title, ms))
            return self.answer
        self.t.ask_resume_mark = ask_mark
        self.announcer_stops = []
        self.desk = _Desk(playing=_entry("first").path, tables=[self.t])
        self.desk.announcer = SimpleNamespace(
            stop=lambda: self.announcer_stops.append(1))

    def test_a_skip_to_a_marked_title_asks_and_starts_at_the_marker(self):
        self.desk._preview_skip(+1)
        self.assertEqual(self.asked, [("second", 65_000)])
        self.assertEqual(self.played, [self.PATH])
        self.assertEqual(self.cleared, [])

    def test_from_the_beginning_drops_the_marker_first(self):
        self.answer = "top"
        self.desk._preview_skip(+1)
        self.assertEqual(self.cleared, [self.PATH])
        self.assertEqual(self.played, [self.PATH])

    def test_cancelling_a_skip_leaves_title_and_announcer_alone(self):
        self.answer = None
        self.desk._preview_skip(+1)
        self.assertEqual(self.played, [])
        self.assertEqual(self.announcer_stops, [])
        self.assertEqual(self.cleared, [])

    def test_a_skip_to_a_title_without_a_marker_asks_nothing(self):
        self.t.resume_marks = {}
        self.desk._preview_skip(+1)
        self.assertEqual(self.asked, [])
        self.assertEqual(self.played, [self.PATH])
        self.assertEqual(self.announcer_stops, [1])

    def test_the_next_round_asks_and_starts_at_the_marker(self):
        self.t.current_play_row = -1
        self.desk._between.round_start = (self.t, 1, self.PATH)
        self.assertTrue(self.desk._start_next_round())
        self.assertEqual(self.asked, [("second", 65_000)])
        self.assertEqual(self.played, [self.PATH])
        self.assertIsNone(self.desk._between.round_start)

    def test_cancelling_the_next_round_keeps_it_armed(self):
        self.t.current_play_row = -1
        self.answer = None
        target = (self.t, 1, self.PATH)
        self.desk._between.round_start = target
        self.assertTrue(self.desk._start_next_round(), "the tap was handled")
        self.assertEqual(self.played, [])
        self.assertEqual(self.desk._between.round_start, target)


if __name__ == "__main__":
    unittest.main()
