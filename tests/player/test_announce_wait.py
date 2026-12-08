#!/usr/bin/env python3
"""⏳ The call before the first bar, instead of over it.

Run:  py -m unittest tests.player.test_announce_wait -v

Without a pause there is no gap the announcement can run in, so the dance is
named over the first bars with the music ducked under it. In a hall that reads
as two things at once: "Langsamer Walzer" and the Langsamer Walzer, talking
over each other.

"Before the music starts" in ⚙ Settings → 🔊 Sound & player turns that
round — the dance is called into silence and the music follows when the voice
is done. Nothing counts down while it waits:
the hall hears the call, then the music, which is the whole point of asking
for it.

With a pause configured nothing here applies: the call goes into the pause and
`_hold_for_announcement` already keeps the music off its last word.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_annwait_"))

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from gui.decks.deck_set import DeckSet
from gui.decks.running_order import Row
from gui.table.playlist_table import PlaylistTable
from planner.models import MusicEntry
from player.audio.between_dances import BetweenDances
from player.audio.playback_state import PlaybackState
from player.audio.resume_marks import ResumeMarks
from player.widgets.play_mode_panel import PlayModePanel
from player.window.main_player import PlayerControlMixin
from tests.qt_test_support import reap_widget


class _Announcer:
    def __init__(self, works=True):
        self.spoken = []
        self.speaking = False
        self.works = works

    def speak(self, code, *, heat=None, now=False, heat_only=False):
        if not self.works:
            return False
        self.spoken.append((code, now))
        self.speaking = True
        return True


class _Player:
    def __init__(self):
        self.started = 0

    def play(self):
        self.started += 1


class _Fades:
    def __init__(self):
        self.started = 0

    def start(self):
        self.started += 1


class _Label:
    def __init__(self):
        self.text = ""

    def setText(self, t):
        self.text = t


class _Entry:
    bpm = 29


class _Desk(QObject, PlayerControlMixin):
    """A MainWindow as far as the start call reaches into one. A QObject like
    the real one: the playback watchdog is tied to it."""

    PATH = Path(r"C:\music\walzer.mp3")

    def _sync_celebrate_btn(self):
        pass

    def __init__(self, panel, table, announcer):
        QObject.__init__(self)
        self.play_panel = panel
        self._deckset = DeckSet()
        self._deckset.all_tables = (table,)
        self.announcer = announcer
        self._playback = PlaybackState()
        self._playback.dance = "LW"
        self._between = BetweenDances()
        self.resume = ResumeMarks()   # ↩ the advance clears a title's marker
        self._between.pending = None
        self._between.quiet_until = 0.0
        self._playback.token = 4
        self.player = _Player()
        self._fade_timer = _Fades()
        self.now_playing = _Label()
        self.countdown = ""
        self.running = False
        self.checked = []

    def _is_playing_mode(self):
        return True

    def _is_player_running(self):
        return self.running

    def _set_countdown(self, text):
        self.countdown = text

    def _check_playback(self, token, path):
        self.checked.append((token, path))

    def _cart_follow_deck(self, state):
        pass


class AnnounceWaitTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def desk(self, *, wait=True, announce=True, pause=False, works=True):
        panel = PlayModePanel({"auto_advance": True,
                               "announce_next": announce,
                               "announce_wait": wait,
                               "pause_enabled": pause,
                               "pause_secs": 15})
        self.addCleanup(reap_widget, panel)
        table = PlaylistTable()
        self.addCleanup(reap_widget, table)
        table.row_meta.append(Row())   # the play cursor names a placed track
        table.current_play_row = 0
        return _Desk(panel, table, _Announcer(works)), table

    # ── the switch itself ────────────────────────────────────────────────────

    def test_the_choice_is_named_under_the_announcement_switch(self):
        """Whether the call runs over the first bars or before them is a
        question about the CALL, so the line under 🔈 names it and hides
        with the switch."""
        panel = PlayModePanel({"announce_next": True, "auto_advance": True,
                               "announce_wait": True})
        self.addCleanup(reap_widget, panel)
        panel.show()
        self.assertTrue(panel.announce_style_lbl.text().endswith(" · before the music"))
        panel.announce_check.setChecked(False)
        self.assertFalse(panel.announce_style_lbl.isVisible())

    def test_the_panel_starts_on_the_old_behaviour(self):
        """A hall that never asked keeps hearing what it heard yesterday."""
        panel = PlayModePanel({})
        self.addCleanup(reap_widget, panel)
        self.assertFalse(panel.announce_wait())
        self.assertTrue(panel.announce_style_lbl.text().endswith(" · over the music"))

    # ── under a 🔀 crossfade ─────────────────────────────────────────────────

    def crossfading(self, **values):
        panel = PlayModePanel({"auto_advance": True, "announce_next": True,
                               "announce_wait": True, "xfade_on": True, **values})
        self.addCleanup(reap_widget, panel)
        panel.show()
        return panel

    def names_the_wait(self, panel) -> bool:
        return "before the music" in panel.announce_style_lbl.text()

    def test_a_crossfade_takes_the_choice_off_the_line(self):
        """The crossfade mixes the next title in under the last one, and the
        call comes when the crossover is through — after the music started,
        whatever ⚙ Settings says. A choice that changes nothing is not named."""
        panel = self.crossfading()
        self.assertFalse(self.names_the_wait(panel),
                         "the lead is named under a crossfade")
        panel.xfade_check.setChecked(False)
        self.assertTrue(self.names_the_wait(panel))
        panel.xfade_check.setChecked(True)
        self.assertFalse(self.names_the_wait(panel))

    def test_a_crossfade_under_a_pause_hides_nothing(self):
        """Under a pause there is no crossfade (its row leaves the panel), so
        its switch, still on underneath, takes nothing away either."""
        panel = self.crossfading(pause_enabled=True)
        self.assertTrue(self.names_the_wait(panel))
        panel.pause_check.setChecked(False)
        self.assertFalse(self.names_the_wait(panel))

    def test_off_the_line_the_music_never_waits_and_the_choice_is_kept(self):
        """Not named means not in effect: a title the crossfade does not reach
        (the first one, the one after a 🐂 highlight) is named over its first
        bars as well. What was picked comes back with the crossfade off."""
        panel = self.crossfading()
        self.assertFalse(panel.announce_wait())
        self.assertTrue(panel.announce_wait_setting_on())
        panel.xfade_check.setChecked(False)
        self.assertTrue(panel.announce_wait())

    def test_the_answer_comes_back_from_the_settings(self):
        desk, _t = self.desk(wait=True)
        self.assertTrue(desk.play_panel.announce_wait())

    # ── which of the two the start takes ─────────────────────────────────────

    def test_over_the_first_bars_holds_nothing_back(self):
        desk, _t = self.desk(wait=False)
        self.assertFalse(desk._announce_start_first(_Entry()))
        self.assertEqual(desk.announcer.spoken, [],
                         "the call was made before the music after all")
        desk._maybe_announce_start(_Entry())
        self.assertEqual(desk.announcer.spoken, [("LW", True)])

    def test_waiting_calls_the_dance_before_the_music(self):
        desk, _t = self.desk(wait=True)
        self.assertTrue(desk._announce_start_first(_Entry()))
        self.assertEqual(desk.announcer.spoken, [("LW", True)])
        desk._maybe_announce_start(_Entry())
        self.assertEqual(desk.announcer.spoken, [("LW", True)],
                         "the dance was named a second time over the music")

    def test_a_pause_announces_into_the_pause_as_before(self):
        """There the call has a gap of its own and the music is already held
        off its last word — nothing to turn round."""
        desk, table = self.desk(wait=True, pause=True)
        self.after_a_pause(desk, table)
        self.assertFalse(desk._announce_start_first(_Entry()))
        self.assertEqual(desk.announcer.spoken, [])

    def after_a_pause(self, desk, table, called=True):
        """The way a title really comes out of a pause, up to its load."""
        entry = MusicEntry(path=desk.PATH, title="W", dance="LW")
        table.row_meta[0].entry = entry
        table.on_play_click = lambda row, path: desk._adopt_track(path)
        table.scroll_row_into_play_view = lambda row: None
        desk._big_player = None
        desk._row_dance = lambda path: "LW"
        desk._resolve_entry = lambda path: entry
        desk._sync_dance_len = desk._refresh_resume_marks = lambda *a: None
        desk._sync_taskbar_title = lambda: None
        desk._resume_mark_for = desk._pre_roll_ms_for = lambda path: 0
        desk._between.pending = (table, 0, desk.PATH)
        desk._between.shown = called
        desk._fire_pending_advance()

    def test_the_first_title_with_a_pause_set_is_named_over_its_bars(self):
        """No pause came before it, so there was no call. Clicking the first
        title of a list with ⏸ on started it without one."""
        desk, _t = self.desk(wait=False, pause=True)
        desk._maybe_announce_start(_Entry())
        self.assertEqual(desk.announcer.spoken, [("LW", True)])

    def test_the_first_title_with_a_pause_set_can_wait_for_the_call(self):
        desk, _t = self.desk(wait=True, pause=True)
        self.assertTrue(desk._announce_start_first(_Entry()))
        self.assertEqual(desk.announcer.spoken, [("LW", True)])

    def test_the_title_out_of_a_pause_is_not_named_again(self):
        desk, table = self.desk(wait=False, pause=True)
        self.after_a_pause(desk, table)
        desk._maybe_announce_start(_Entry())
        self.assertEqual(desk.announcer.spoken, [])

    def test_the_same_title_started_again_by_hand_is_named(self):
        desk, table = self.desk(wait=False, pause=True)
        self.after_a_pause(desk, table)
        desk._adopt_track(desk.PATH)
        desk._maybe_announce_start(_Entry())
        self.assertEqual(desk.announcer.spoken, [("LW", True)])

    def test_a_gap_of_nothing_is_no_pause_to_call_in(self):
        """🔁 can reach the pause with no seconds to it: no call went there."""
        desk, table = self.desk(wait=False, pause=True)
        self.after_a_pause(desk, table, called=False)
        desk._maybe_announce_start(_Entry())
        self.assertEqual(desk.announcer.spoken, [("LW", True)])

    def test_a_crossfade_keeps_the_start_call_off_the_mix(self):
        """🔀 The incoming title of a crossfade starts under the last one: a
        call now would run over both. It comes when the crossover is through,
        and the music is not held for it — the ramp is already running."""
        for wait in (False, True):
            desk, _t = self.desk(wait=wait)
            desk._between.xfade.fading = True
            self.assertFalse(desk._announce_start_first(_Entry()), wait)
            desk._maybe_announce_start(_Entry())
            self.assertEqual(desk.announcer.spoken, [], wait)

    def test_the_first_title_under_a_crossfade_still_waits_for_the_call(self):
        """Tier 1 #5: no crossfade reaches the first title of a list, so the
        'before the music' choice holds for it although a crossfade is on."""
        desk, _t = self.desk(wait=True)
        desk.play_panel.xfade_check.setChecked(True)
        desk.play_panel.advance_check.setChecked(True)
        self.assertFalse(desk.play_panel.announce_wait())   # the line says 'over'
        self.assertTrue(desk._announce_start_first(_Entry()))
        self.assertEqual(desk.announcer.spoken, [("LW", True)])
        desk._maybe_announce_start(_Entry())
        self.assertEqual(desk.announcer.spoken, [("LW", True)],
                         "named a second time over the music")

    def test_nothing_waits_for_a_call_that_is_switched_off(self):
        desk, _t = self.desk(wait=True, announce=False)
        self.assertFalse(desk._announce_start_first(_Entry()))
        self.assertEqual(desk.announcer.spoken, [])

    def test_a_manual_list_neither_calls_nor_waits(self):
        desk, table = self.desk(wait=True)
        desk._list_vals(table).set("advance", False)
        self.assertFalse(desk._announce_start_first(_Entry()))
        self.assertEqual(desk.announcer.spoken, [])

    def test_a_call_that_could_not_be_made_does_not_hold_the_music(self):
        """No speech engine and no clips: the title must start, not sit in a
        wait for a voice that is never coming."""
        desk, _t = self.desk(wait=True, works=False)
        self.assertFalse(desk._announce_start_first(_Entry()))

    # ── the wait ─────────────────────────────────────────────────────────────

    def test_the_music_stays_off_while_the_voice_runs(self):
        desk, _t = self.desk(wait=True)
        desk._announce_start_first(_Entry())
        desk._wait_for_announcement(desk.PATH)
        self.assertEqual(desk.player.started, 0)
        self.assertEqual(desk._fade_timer.started, 0)
        self.assertEqual(desk.countdown, "", "the wait counted down at the hall")

    def test_the_music_starts_once_the_voice_is_done(self):
        desk, _t = self.desk(wait=True)
        desk._announce_start_first(_Entry())
        desk._wait_for_announcement(desk.PATH)
        desk.announcer.speaking = False
        desk._between.quiet_until = time.monotonic() - 0.01   # the tail is up
        desk._poll_announcement(desk._playback.token, desk.PATH)
        self.assertEqual(desk.player.started, 1)
        self.assertEqual(desk._fade_timer.started, 1)
        self.assertIn("walzer", desk.now_playing.text,
                      "the card was left standing in the wait")

    def test_the_last_word_is_not_stepped_on(self):
        """The tail: the hall should hear the call end, not have the title come
        in on it. Same wait the pause gives the voice."""
        desk, _t = self.desk(wait=True)
        desk._announce_start_first(_Entry())
        desk._wait_for_announcement(desk.PATH)
        desk.announcer.speaking = False          # …but the tail is still running
        desk._poll_announcement(desk._playback.token, desk.PATH)
        self.assertEqual(desk.player.started, 0)

    def test_the_silence_after_the_last_word_is_a_breath_not_a_hole(self):
        """The hall reported the gap as too long to sit through.

        The wait was borrowing the pause's tail, 1.2s, which is right where
        it belongs: in a pause there is filler music underneath and 1.2s of
        it is inaudible. Here there is nothing underneath — the room is
        silent from the last word until the first bar, and 1.2s of silence
        in a hall is a hole. The start path gets its own, shorter tail.

        0.5 was the bound the first nudge (1.2 → 0.35) had to clear. The hall
        heard that one as a wait too, so the tail is 0.20 and the bound comes
        down with it — a tail that creeps back up is the defect.
        """
        desk, _t = self.desk(wait=True)
        desk._announce_start_first(_Entry())
        t0 = time.monotonic()
        desk._wait_for_announcement(desk.PATH)
        self.assertLessEqual(desk._between.quiet_until - t0, 0.25)

    def test_the_pause_keeps_the_tail_it_always_had(self):
        """Nothing was wrong with the pause, and filler music covers it."""
        from player.window.main_pause import ANNOUNCE_TAIL
        self.assertEqual(ANNOUNCE_TAIL, 1.2)

    def test_a_stop_during_the_wait_leaves_the_music_alone(self):
        desk, _t = self.desk(wait=True)
        desk._announce_start_first(_Entry())
        desk._wait_for_announcement(desk.PATH)
        desk.announcer.speaking = False
        desk._between.quiet_until = time.monotonic() - 0.01
        desk._playback.token += 1                     # ■, or the next title
        desk._poll_announcement(4, desk.PATH)
        self.assertEqual(desk.player.started, 0)

    def test_the_next_look_dies_with_the_window(self):
        """The poll books its next look on the window: a window gone
        meanwhile takes the timer with it instead of being called on."""
        from unittest import mock

        from player.window import main_pause
        desk, _t = self.desk(wait=True)
        desk._announce_start_first(_Entry())
        with mock.patch.object(main_pause, "QTimer") as timer:
            desk._wait_for_announcement(desk.PATH)
        args = timer.singleShot.call_args.args
        self.assertIs(args[1], desk)


if __name__ == "__main__":
    unittest.main()
