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

from player.audio.between_dances import BetweenDances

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
