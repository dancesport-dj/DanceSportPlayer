#!/usr/bin/env python3
"""⏸ The pause between two dances owns its transitions.

Run:  py -m unittest tests.player.audio.test_between_dances -v

Survey candidate #8: pending, advance_at, held_left, shown and leads_in were
written from the player, the load path and the pause mixin, so the rules of
the pause lived wherever a field was touched. BetweenDances now changes them
in named steps (arm, retarget, extend, hold/count_on, release, lead_in,
take_lead_in, cancel); these tests pin each step without a window or a clock.
"""

import unittest
from pathlib import Path
from types import SimpleNamespace

from gui.decks.running_order import Row, RunningOrder
from player.audio.between_dances import BetweenDances, ListPlace

NEXT = ("deck", 3, Path("C:/music/next.mp3"))
OTHER = ("deck", 4, Path("C:/music/other.mp3"))


class BetweenDancesTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_arming_starts_a_fresh_pause_into_the_next_title(self):
        b = BetweenDances(round_start=OTHER, announced=True, quiet_until=99.0)
        b.arm(NEXT, 15, now=100.0)
        self.assertEqual((b.pending, b.advance_at, b.shown), (NEXT, 115.0, True))
        self.assertEqual((b.round_start, b.announced, b.quiet_until), (None, False, 0.0))

    def test_a_pause_of_no_seconds_is_not_shown(self):
        b = BetweenDances()
        b.arm(NEXT, 0, now=100.0)
        self.assertEqual((b.advance_at, b.shown), (100.0, False))

    def test_planning_holds_the_pause_at_what_it_had_left(self):
        b = BetweenDances()
        b.arm(NEXT, 15, now=100.0)
        b.hold(now=110.0)
        b.hold(now=130.0)                  # every tick in Planning keeps it there
        self.assertEqual((b.held_left, b.advance_at), (5.0, 135.0))
        b.count_on()
        self.assertIsNone(b.held_left)

    def test_after_a_sleep_of_the_pc_the_pause_has_the_seconds_it_had(self):
        b = BetweenDances()
        b.arm(NEXT, 30, now=100.0)
        b.wake(now=100.2)
        b.wake(now=3700.2)
        self.assertEqual(b.advance_at, 3730.0)

    def test_a_busy_moment_is_no_sleep(self):
        b = BetweenDances()
        b.arm(NEXT, 30, now=100.0)
        b.wake(now=108.0)
        self.assertEqual(b.advance_at, 130.0)

    def test_extending_a_held_pause_grows_the_held_seconds_too(self):
        b = BetweenDances()
        b.arm(NEXT, 0, now=100.0)
        b.hold(now=100.0)
        b.extend(10)
        self.assertEqual((b.advance_at, b.held_left, b.shown), (110.0, 10.0, True))

    def test_release_hands_over_the_title_once(self):
        b = BetweenDances()
        b.arm(NEXT, 15, now=100.0)
        self.assertEqual(b.release(), NEXT)
        self.assertIsNone(b.pending)
        self.assertIsNone(b.release())

    # ===== Core behavior =====

    def test_the_title_led_in_by_a_shown_pause_learns_it_once(self):
        b = BetweenDances()
        b.arm(NEXT, 15, now=100.0)
        b.release()
        b.lead_in()
        self.assertTrue(b.take_lead_in())
        self.assertFalse(b.take_lead_in())

    def test_retarget_names_the_new_title_and_calls_it_again(self):
        b = BetweenDances()
        b.arm(NEXT, 15, now=100.0)
        b.announced = True
        b.retarget(OTHER)
        self.assertEqual((b.pending, b.announced, b.advance_at), (OTHER, False, 115.0))

    def test_cancel_drops_the_pause_and_its_hold(self):
        b = BetweenDances()
        b.arm(NEXT, 15, now=100.0)
        b.hold(now=105.0)
        b.cancel()
        self.assertEqual((b.pending, b.held_left), (None, None))

    # ===== Coverage and null checks =====

    def test_a_hold_never_goes_below_zero(self):
        b = BetweenDances()
        b.arm(NEXT, 5, now=100.0)
        b.hold(now=200.0)
        self.assertEqual((b.held_left, b.advance_at), (0.0, 200.0))


class FollowSwapTest(unittest.TestCase):

    def test_whatever_waits_moves_to_the_other_list(self):
        one, two, third = object(), object(), object()
        for slot in ("pending", "cue_next", "round_start"):
            for table, now_in in ((one, two), (two, one), (third, third)):
                with self.subTest(slot):
                    b = BetweenDances(**{slot: (table, 3, "a.mp3")})
                    b.follow_swap(one, two)
                    self.assertEqual(getattr(b, slot), (now_in, 3, "a.mp3"))


class ListPlaceTest(unittest.TestCase):
    """Which title follows once the next one was taken out of its list."""

    def setUp(self):
        self.rows = [Row(entry=SimpleNamespace(path=f"{n}.mp3"), round_name="R")
                     for n in range(5)]
        self.order = RunningOrder(list(self.rows))
        self.place = ListPlace.of(self.order, 1)

    def test_an_emptied_slot_is_passed_by(self):
        self.rows[1].entry = None
        self.assertEqual(self.place.follower_row(self.order, 1), 2)

    def test_a_slot_filled_again_is_what_comes(self):
        self.rows[1].entry = SimpleNamespace(path="new.mp3")
        self.assertEqual(self.place.follower_row(self.order, 1), 1)

    def test_rows_taken_out_above_it_skip_nothing(self):
        order = RunningOrder(self.rows[2:])
        self.assertEqual(self.place.follower_row(order, 1), 0)

    def test_behind_the_last_title_comes_nothing(self):
        place = ListPlace.of(self.order, 4)
        self.assertEqual(place.follower_row(RunningOrder(self.rows[:4]), 4), -1)

    # Review 2026-12-24 DP2: the list holds the next title a second time.

    def twice(self):
        """Titles 0 X 2 3 X, the pause leading into the first X."""
        x = self.rows[1].entry
        self.rows[4].entry = x
        return ("deck table", 1, x.path)

    def target(self, nxt, order):
        from player.window.main_pause import live_target
        got = live_target((SimpleNamespace(row_meta=order), *nxt[1:]), self.place)
        return got and got[1]

    def test_a_removed_title_is_gone_although_a_copy_stands_further_on(self):
        nxt = self.twice()
        order = RunningOrder([self.rows[0], *self.rows[2:]])
        self.assertIsNone(self.target(nxt, order))
        self.assertEqual(self.place.follower_row(order, 1), 1)      # title 2, not the last

    def test_an_emptied_slot_is_gone_although_a_copy_stands_further_on(self):
        nxt = self.twice()
        self.rows[1].entry = None
        self.assertIsNone(self.target(nxt, self.order))

    def test_the_moved_one_of_two_copies_is_what_comes(self):
        nxt = self.twice()
        order = RunningOrder([self.rows[0], self.rows[2], self.rows[4], self.rows[3], self.rows[1]])
        self.assertEqual(self.target(nxt, order), 4)

    def test_another_list_holding_the_title_goes_by_its_file(self):
        nxt = self.twice()
        order = RunningOrder([Row(entry=self.rows[0].entry), Row(entry=self.rows[1].entry)])
        self.assertEqual(self.target(nxt, order), 1)

    def test_a_list_that_only_lost_titles_is_the_same_list(self):
        self.assertTrue(self.place.only_lost_titles(RunningOrder(self.rows[2:])))
        self.assertFalse(self.place.only_lost_titles(RunningOrder([Row(entry=self.rows[0].entry)])))
        self.assertFalse(self.place.only_lost_titles(RunningOrder([])))


if __name__ == "__main__":
    unittest.main(verbosity=2)
