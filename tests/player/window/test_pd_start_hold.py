#!/usr/bin/env python3
"""🐂 The wait between the call and the first bar of a Paso Doble.

The couples walk on and take position when the dance is called — a PD whose
music starts on the word is danced from the wrong bar. 'Start after: x s' holds
the start back that long. Whether the app makes the call itself is 🔈 Announce
next dance, the same switch as everywhere else; without it the hall's announcer
does and the wait runs silently — counted down on the left Playing panel. ⏯
during the count cuts it short: the couples are in position early.

Run:  py -m unittest tests.player.window.test_pd_start_hold -v
"""

import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pd_hold_"))

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from player.audio.playback_state import PlaybackState
from player.window.main_pd import PdStopMixin, PdStopWindowMixin


class _Panel:
    def __init__(self, delay=5, announce=False):
        self.delay = delay
        self._announce = announce

    def pd_start_delay(self):
        return self.delay

    def announce_next(self):
        return self._announce

    def announce_heat_only(self):
        return False


class _Announcer:
    def __init__(self):
        self.said = []

    def speak(self, dance, now=False, heat=None, heat_only=False):
        self.said.append((dance, now))


class _Label:
    def __init__(self):
        self.text = ""

    def setText(self, t):
        self.text = t


class _Player:
    def __init__(self):
        self.started = 0

    def play(self):
        self.started += 1


class _Card:
    """The player card: what the wait put in place of the title's stats."""

    def __init__(self):
        self.wait = ("", "")
        self.takt = "T60"
        self.fading = []

    def set_wait(self, label, count):
        self.wait = (label, count)

    def set_fading(self, on):
        self.fading.append(on)

    def played_takt(self):
        return self.takt


class _Fades:
    def __init__(self):
        self.started = 0

    def start(self):
        self.started += 1


class _Desk(QObject, PdStopMixin, PdStopWindowMixin):
    """Just enough MainWindow for the wait. A QObject like the real one: the
    playback watchdog is tied to it."""

    win = property(lambda self: self)   # desk and window in one fake

    PATH = Path(r"C:\music\espana.mp3")

    def __init__(self, playing=True, dance="PD", **panel):
        QObject.__init__(self)
        self.playing = playing
        self._playback = PlaybackState()
        self._playback.dance = dance
        self.play_panel = _Panel(**panel)
        self.announcer = _Announcer()
        self.now_playing = _Label()
        self.player = _Player()
        self._fade_timer = _Fades()
        self._playback.token = 7
        self.running = False
        self.paused = False
        self.countdown = ""
        self.announced_start = 0
        self.pd_hold = None
        self.pd_hold_timer = None
        self._big_player = _Card()

    def _is_playing_mode(self):
        return self.playing

    def _is_player_stopped(self):
        return not (self.running or self.paused)

    def _set_countdown(self, text):
        self.countdown = text

    def _playing_row(self):
        return (None, -1)

    def _playing_advance(self):
        # The list in play is on ⏭ Auto. That a ✋ Manual one makes no call is
        # tested against the real mixin in tests/gui/decks/test_deck_advance.py.
        return True

    def _pv(self, key):
        # The playing list's own values; here the panel's stand in for them.
        return {"announce": self.play_panel.announce_next()}[key]

    def _heat_of(self, _table, _row):
        return None

    def _maybe_announce_start(self, _ent):
        self.announced_start += 1

    def _check_playback(self, _token, _path):
        pass

    def _cart_follow_deck(self, state):
        pass          # the wall's side: tests/player/test_cartwall_pd_wait.py


class _HoldTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def hold(self, d, secs=5.0):
        """Start the wait and make sure its ticker is dropped afterwards — no
        event loop runs here, so it only ever ticks when a test says so."""
        d._hold_pd_start(secs, d.PATH)
        self.addCleanup(d._end_pd_hold)
        return d


class PdStartHoldTest(_HoldTest):
    """Who waits, and for how long."""

    def test_a_paso_doble_in_playing_mode_waits(self):
        self.assertEqual(_Desk(delay=5)._pd_start_hold(), 5.0)

    def test_zero_seconds_means_start_at_once(self):
        self.assertEqual(_Desk(delay=0)._pd_start_hold(), 0.0)

    def test_no_other_dance_waits(self):
        self.assertEqual(_Desk(dance="SA", delay=5)._pd_start_hold(), 0.0)

    def test_a_preview_while_planning_starts_at_once(self):
        """Five silent seconds in an audition read as a broken player."""
        self.assertEqual(_Desk(playing=False, delay=5)._pd_start_hold(), 0.0)

    def test_a_title_picked_up_at_its_mark_starts_at_once(self):
        """Marcel: "if the title stoped before in the middle and is loaded
        again than it should not wait. the start after is only when a title is
        played from beginning" — the couples are on the floor mid-dance."""
        d = _Desk(delay=5)
        d.resume_seek_ms = 63_000
        self.assertEqual(d._pd_start_hold(), 0.0)

    def test_a_title_from_its_top_still_waits(self):
        d = _Desk(delay=5)
        d.resume_seek_ms = None
        self.assertEqual(d._pd_start_hold(), 5.0)


class PdCallVoiceTest(_HoldTest):
    """Who makes the call the seconds are counted from — 🔈 Announce next
    dance, no switch of its own."""

    def test_the_announcement_off_means_the_hall_calls_it(self):
        self.assertFalse(_Desk(announce=False)._pd_call_wanted())

    def test_the_announcement_on_means_the_app_calls_it(self):
        self.assertTrue(_Desk(announce=True)._pd_call_wanted())

    def test_the_app_speaks_at_the_head_of_the_wait(self):
        """The bare "Paso Doble", not "Nächster Tanz: …" (`now=True`): the
        couples are already walking on, and this call is the moment the
        seconds are counted from."""
        d = self.hold(_Desk(announce=True))
        self.assertEqual(d.announcer.said, [("PD", True)])

    def test_the_hall_call_leaves_the_app_silent(self):
        d = self.hold(_Desk(announce=False))
        self.assertEqual(d.announcer.said, [])


class PdTickerTest(_HoldTest):

    def test_the_ticker_is_the_windows_and_goes_with_the_wait(self):
        """PL9: an unparented ticker outlives a window that is going away."""
        from PySide6.QtCore import QEvent, QTimer
        d = self.hold(_Desk())
        self.assertIs(d.pd_hold_timer.parent(), d)
        d._end_pd_hold()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertEqual(d.findChildren(QTimer), [], "one ticker left per hold")

    def test_a_second_hold_stops_the_first_ones_ticker(self):
        """An orphaned ticker kept ticking into the next wait and could
        release it a tick early (BUG_REVIEW B1.2)."""
        d = self.hold(_Desk())
        first = d.pd_hold_timer
        d._hold_pd_start(5.0, d.PATH)
        self.assertIsNot(d.pd_hold_timer, first)
        self.assertFalse(first.isActive())

    def test_a_pause_that_already_announced_it_is_not_repeated(self):
        """`_maybe_announce_next` speaks into the last seconds of the pause —
        the wait then simply follows that call."""
        d = _Desk(announce=True)
        d._playback.called_in_pause = True
        self.assertFalse(d._pd_call_wanted())

    def test_no_pause_came_before_it_so_the_announcement_never_ran(self):
        self.assertTrue(_Desk(announce=True)._pd_call_wanted())


class PdHoldDisplayTest(_HoldTest):
    """What the left Playing panel shows while nothing is on the speakers —
    with the call left to the hall there is no sound at all to go by."""

    def test_the_panel_says_what_is_coming_and_when(self):
        d = self.hold(_Desk(), 5.0)
        self.assertIn("Paso Doble", d.countdown)
        self.assertIn("5 s", d.countdown)

    def test_the_card_counts_down_too(self):
        d = self.hold(_Desk(), 5.0)
        self.assertIn("5 s", d.now_playing.text)

    def test_the_card_shows_it_in_place_of_the_stats(self):
        d = self.hold(_Desk(), 5.0)
        label, count = d._big_player.wait
        # Marcel: "write PD so we se the full PD in 5s, otherwise it is cut",
        # then "show PD T60 and than in and the seconds".
        self.assertEqual(label, "🐂  PD T60 in")
        self.assertEqual(count, "5 s")

    def test_without_a_takt_the_card_says_pd_in(self):
        desk = _Desk()
        desk._big_player = _Card()
        desk._big_player.takt = ""
        d = self.hold(desk, 5.0)
        self.assertEqual(d._big_player.wait[0], "🐂  PD in")

    def test_the_card_gets_its_stats_back_when_the_wait_ends(self):
        d = self.hold(_Desk(), 0.0)
        d._pd_hold_tick()
        self.assertEqual(d._big_player.wait, ("", ""))

    def test_the_card_blinks_orange_while_it_counts(self):
        d = self.hold(_Desk(), 5.0)
        self.assertEqual(d._big_player.fading, [True])
        d._pd_hold_tick()   # kept up: a halt may have stopped it meanwhile
        self.assertEqual(d._big_player.fading, [True, True])

    def test_the_blink_ends_with_the_wait(self):
        d = self.hold(_Desk(), 5.0)
        token, path, _until = d.pd_hold
        d.pd_hold = (token, path, time.monotonic() - 0.1)
        d._pd_hold_tick()
        self.assertEqual(d._big_player.fading[-1], False)
        self.assertEqual(d.player.started, 1)

    def test_a_stop_during_the_wait_ends_the_blink(self):
        d = self.hold(_Desk(), 5.0)
        d._playback.token += 1
        d._pd_hold_tick()
        self.assertEqual(d._big_player.fading[-1], False)

    def test_no_wait_leaves_a_fade_blink_alone(self):
        d = _Desk()
        d._end_pd_hold()   # no wait running: a 🔉↓ fade keeps its blink
        self.assertEqual(d._big_player.fading, [])

    def test_the_seconds_run_down(self):
        d = self.hold(_Desk(), 5.0)
        token, path, _until = d.pd_hold
        d.pd_hold = (token, path, time.monotonic() + 2.0)
        d._pd_hold_tick()
        self.assertIn("2 s", d.countdown)
        self.assertEqual(d._big_player.wait[1], "2 s")

    def test_no_music_starts_before_the_wait_is_over(self):
        d = self.hold(_Desk(), 5.0)
        self.assertEqual(d.player.started, 0)
        self.assertEqual(d._fade_timer.started, 0)

    def test_the_wait_running_out_starts_the_music(self):
        d = self.hold(_Desk(), 0.0)
        d._pd_hold_tick()
        self.assertEqual(d.player.started, 1)
        self.assertIsNone(d.pd_hold)

    def test_a_sleep_of_the_pc_does_not_use_up_the_wait(self):
        """Review 2026-12-24 DP5: the music started the moment the laptop woke."""
        d = _Desk()
        clock = 100.0
        with mock.patch("player.window.main_pd.time.monotonic", side_effect=lambda: clock):
            self.hold(d, 5.0)
            clock = 101.0
            d._pd_hold_tick()
            clock = 3701.0
            d._pd_hold_tick()
            self.assertEqual(d.player.started, 0)
            self.assertIn("4 s", d.countdown)
            clock = 3705.0
            d._pd_hold_tick()
        self.assertEqual(d.player.started, 1)

    def test_a_stop_during_the_wait_drops_it(self):
        d = self.hold(_Desk(), 5.0)
        d._playback.token += 1          # ■, the next title, another deck
        d._pd_hold_tick()
        self.assertIsNone(d.pd_hold)
        self.assertEqual(d.player.started, 0)


class PdReleaseTest(_HoldTest):
    """The wait is over."""

    def _release(self, d, token=None):
        d._release_held_start(d._playback.token if token is None else token, d.PATH)

    def test_the_music_starts_and_the_card_turns_over(self):
        d = _Desk()
        self._release(d)
        self.assertEqual(d.player.started, 1)
        self.assertEqual(d._fade_timer.started, 1)
        self.assertTrue(d.now_playing.text.startswith("▶\ufe0f"))  # the play tile
        self.assertEqual(d.countdown, "")

    def test_the_dance_is_not_called_a_second_time_over_the_first_bars(self):
        """It was called at the head of the wait — the seconds were counted
        from it. Saying it again once the music runs puts the call after the
        start it announced."""
        d = _Desk(announce=True)
        self.hold(d, 0.0)
        d._pd_hold_tick()
        self.assertEqual(d.announcer.said, [("PD", True)])
        self.assertEqual(d.announced_start, 0)

    def test_a_start_pressed_during_the_wait_is_not_restarted(self):
        d = _Desk()
        d.running = True
        self._release(d)
        self.assertEqual(d.player.started, 0)

    def test_a_title_paused_during_the_wait_stays_paused(self):
        """Review 2026-12-25 B10: ⏯ twice while the dance was called, on and
        paused again; the end of the call started the music over the pause."""
        d = _Desk()
        d.paused = True
        self._release(d)
        self.assertEqual(d.player.started, 0)

    def test_another_title_taking_the_player_cancels_it(self):
        """A stop, the next title or another deck moved the token on — the old
        wait must not start music over what is running now."""
        d = _Desk()
        self._release(d, token=6)
        self.assertEqual(d.player.started, 0)
        self.assertEqual(d.announced_start, 0)

    def test_a_player_that_is_gone_is_not_touched(self):
        d = _Desk()
        d.player = None
        self._release(d)
        self.assertEqual(d._fade_timer.started, 0)


class PdSkipTest(_HoldTest):
    """⏯ while the count runs. The seconds are an estimate of how long the
    couples need; the desk watching them knows better, so the tap ends the
    wait and starts the music there and then."""

    def test_a_tap_starts_the_music_at_once(self):
        d = self.hold(_Desk(), 5.0)
        self.assertTrue(d._skip_pd_hold())
        self.assertEqual(d.player.started, 1)
        self.assertEqual(d._fade_timer.started, 1)

    def test_the_countdown_gives_way_to_the_title(self):
        d = self.hold(_Desk(), 5.0)
        d._skip_pd_hold()
        self.assertEqual(d.countdown, "")
        self.assertTrue(d.now_playing.text.startswith("▶\ufe0f"))  # the play tile

    def test_the_wait_is_gone_and_cannot_start_it_twice(self):
        d = self.hold(_Desk(), 5.0)
        d._skip_pd_hold()
        self.assertIsNone(d.pd_hold)
        d._pd_hold_tick()          # a tick already queued when the tap landed
        self.assertEqual(d.player.started, 1)

    def test_the_dance_is_not_called_again(self):
        """It was called at the head of the wait — cutting the wait short does
        not call it a second time over the music."""
        d = _Desk(announce=True)
        self.hold(d, 5.0)
        d._skip_pd_hold()
        self.assertEqual(d.announcer.said, [("PD", True)])

    def test_a_wait_that_lost_the_player_does_not_swallow_the_tap(self):
        """⏹ or the next title took the player; the wait is only dropped on
        its next tick. A ⏯ inside those 200 ms belongs to whatever is waiting
        now — a 🏁 round-end stop — not to the dead wait."""
        d = self.hold(_Desk(), 5.0)
        d._playback.token += 1
        self.assertFalse(d._skip_pd_hold())
        self.assertIsNone(d.pd_hold)
        self.assertEqual(d.player.started, 0)

    def test_with_no_wait_running_the_tap_is_not_ours(self):
        d = _Desk()
        self.assertFalse(d._skip_pd_hold())
        self.assertEqual(d.player.started, 0)


class PdHoldOnTheCardTest(unittest.TestCase):
    """Marcel: "indicate in the main player the start after time for the pd
    … like when pause is active" — the card mirrors the wait's countdown the
    way it mirrors the between-songs pause, and only those two."""

    class _Shown:
        def __init__(self):
            self.text = None

        def set_countdown(self, text):
            self.text = text

    def desk(self, held, pause=False):
        from types import SimpleNamespace

        from player.window.main_player_desk import PlayerDeskMixin
        d = PlayerDeskMixin.__new__(PlayerDeskMixin)
        d.win = d
        d.play_panel = self._Shown()
        d._big_player = self._Shown()
        d._between = SimpleNamespace(pending=object() if pause else None)
        d.pd_hold = (7, _Desk.PATH, time.monotonic() + 5) if held else None
        return d

    def test_the_wait_is_not_doubled_beside_the_stats(self):
        # Marcel: the long line beside the stats "cant be seen" — the card
        # shows the wait in their place instead (`set_wait`).
        d = self.desk(held=True)
        d._set_countdown("🐂  Paso Doble in 5 s")
        self.assertEqual(d._big_player.text, "")

    def test_the_pause_still_shows_on_the_card(self):
        d = self.desk(held=False, pause=True)
        d._set_countdown("⏸ 12 s")
        self.assertEqual(d._big_player.text, "⏸ 12 s")

    def test_normal_play_keeps_it_off_the_card(self):
        d = self.desk(held=False)
        d._set_countdown("⏳ 1:20")
        self.assertEqual(d.play_panel.text, "⏳ 1:20")
        self.assertEqual(d._big_player.text, "")


class ResumeTapTest(unittest.TestCase):
    """What a ⏯ on a standing player means — card, Space, presenter and
    taskbar all arrive here through the big player's `resume_cb`."""

    def desk(self, held, round_pending, cued=False, pause=False):
        from player.window.main_player_desk import PlayerDeskMixin
        d = PlayerDeskMixin.__new__(PlayerDeskMixin)
        d.win = d
        d.asked = []

        def answer(name, result):
            def f():
                d.asked.append(name)
                return result
            return f

        d._skip_pd_hold = answer("pd", held)
        d._start_next_round = answer("round", round_pending)
        d._skip_pause = answer("pause", pause)
        d._start_cued = answer("cued", cued)
        return d

    def test_a_held_paso_doble_takes_the_tap(self):
        d = self.desk(held=True, round_pending=True)
        self.assertTrue(d._resume_tap())
        self.assertEqual(d.asked, ["pd"])

    def test_otherwise_the_next_round_gets_it(self):
        d = self.desk(held=False, round_pending=True)
        self.assertTrue(d._resume_tap())
        self.assertEqual(d.asked, ["pd", "round"])

    def test_then_the_pause_between_two_titles_gets_it(self):
        d = self.desk(held=False, round_pending=False, pause=True)
        self.assertTrue(d._resume_tap())
        self.assertEqual(d.asked, ["pd", "round", "pause"])

    def test_then_a_cued_title_gets_it(self):
        d = self.desk(held=False, round_pending=False, cued=True)
        self.assertTrue(d._resume_tap())
        self.assertEqual(d.asked, ["pd", "round", "pause", "cued"])

    def test_with_neither_waiting_the_player_keeps_the_tap(self):
        """False → the big player restarts whatever is still loaded."""
        d = self.desk(held=False, round_pending=False)
        self.assertFalse(d._resume_tap())


if __name__ == "__main__":
    unittest.main(verbosity=2)
