#!/usr/bin/env python3
"""Tests for 🔀 Refresh on the ETDS party list.

Run:  py -m unittest tests.planner.test_warmup_refresh -v

A second evening with the same list: the first titles are proven, so they are
not mixed away, but part of them is swapped for titles of the same dance from
further down, so the evening does not sound like the same list again. The
titles of the list stay the same set: a fresh one comes up, the proven one it
replaces goes down into its place.
"""

import datetime as dt
import random
import unittest
from collections import Counter
from pathlib import Path

from planner.generate.warmup import (
    refresh_warmup_head,
    reshuffle_warmup_head,
    warmup_code,
)
from planner.models import MusicEntry


def _e(code: str, n: int) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\music\{code}{n}.mp3"), title=f"{code} {n}",
                      dance=code, duration=180)


def _party(per_dance=6, codes=("LW", "TG", "WW", "SF", "QS",
                               "SA", "CC", "RB", "PD", "JI")):
    """Round-robin through the dances, so the head and the tail both hold every one."""
    return [_e(c, n) for n in range(1, per_dance + 1) for c in codes]


def _codes(entries):
    return [warmup_code(e) for e in entries]


def ids(entries):
    return [id(e) for e in entries]


class RefreshHeadTest(unittest.TestCase):

    def setUp(self):
        self.rng = random.Random(5)

    # ===== Acceptance criteria =====

    def test_replaces_the_asked_share_of_the_head_with_titles_from_below(self):
        entries = _party()
        head_ids = set(ids(entries[:30]))
        out, replaced = refresh_warmup_head(entries, 30, 21, self.rng)
        fresh = [e for e in out[:30] if id(e) not in head_ids]
        self.assertEqual(replaced, 21)
        self.assertEqual(len(fresh), 21)

    def test_keeps_the_dance_order_of_the_head(self):
        entries = _party()
        out, _replaced = refresh_warmup_head(entries, 30, 21, self.rng)
        self.assertEqual(_codes(out[:30]), _codes(entries[:30]))

    def test_keeps_every_title_of_the_list(self):
        entries = _party()
        out, _replaced = refresh_warmup_head(entries, 30, 21, self.rng)
        self.assertEqual(sorted(ids(out)), sorted(ids(entries)))

    def test_mix_variant_keeps_the_tail_and_the_head_titles(self):
        entries = _party()
        refreshed, _replaced = refresh_warmup_head(entries, 30, 21, self.rng)
        out = reshuffle_warmup_head(refreshed, 30)
        self.assertEqual(ids(out[30:]), ids(refreshed[30:]))
        self.assertEqual(sorted(ids(out[:30])), sorted(ids(refreshed[:30])))

    def test_a_title_never_played_comes_up_first(self):
        proven, heard, never = _e("LW", 1), _e("LW", 2), _e("LW", 3)
        played = {heard.path: dt.datetime(2026, 11, 20)}
        for seed in range(10):
            out, _replaced = refresh_warmup_head(
                [proven, heard, never], 1, 1, random.Random(seed),
                last_heard=lambda e: played.get(e.path))
            self.assertIs(out[0], never)

    def test_of_titles_all_played_the_one_heard_longest_ago_comes_up(self):
        proven, lately, long_ago = _e("LW", 1), _e("LW", 2), _e("LW", 3)
        played = {lately.path: dt.datetime(2026, 11, 20),
                  long_ago.path: dt.datetime(2025, 3, 1)}
        for seed in range(10):
            out, _replaced = refresh_warmup_head(
                [proven, lately, long_ago], 1, 1, random.Random(seed),
                last_heard=lambda e: played.get(e.path))
            self.assertIs(out[0], long_ago)

    # ===== Core behavior =====

    def test_a_replaced_title_goes_down_into_the_place_of_its_replacement(self):
        entries = _party()
        out, _replaced = refresh_warmup_head(entries, 30, 21, self.rng)
        before = {id(e): i for i, e in enumerate(entries)}
        for i, e in enumerate(out[:30]):
            if before[id(e)] != i:
                self.assertIs(out[before[id(e)]], entries[i])

    def test_reports_the_shortfall_when_a_dance_runs_out_below(self):
        entries = [_e("LW", n) for n in range(1, 6)] + [_e("TG", 1)]
        out, replaced = refresh_warmup_head(entries, 4, 4, self.rng)
        self.assertEqual(replaced, 1)
        self.assertEqual(_codes(out[:4]), ["LW"] * 4)

    def test_kept_head_titles_stay_where_they_were(self):
        entries = _party()
        out, _replaced = refresh_warmup_head(entries, 30, 9, self.rng)
        kept = [i for i in range(30) if out[i] is entries[i]]
        self.assertEqual(len(kept), 21)

    def test_draws_a_different_refresh_each_time(self):
        entries = _party()
        orders = {tuple(ids(refresh_warmup_head(entries, 30, 15, self.rng)[0]))
                  for _ in range(5)}
        self.assertGreater(len(orders), 1)

    # ===== Coverage and null checks =====

    def test_a_head_longer_than_the_list_replaces_nothing(self):
        entries = _party(per_dance=2)
        out, replaced = refresh_warmup_head(entries, 50, 10, self.rng)
        self.assertEqual(replaced, 0)
        self.assertEqual(ids(out), ids(entries))

    def test_nothing_asked_changes_nothing(self):
        entries = _party()
        out, replaced = refresh_warmup_head(entries, 30, 0, self.rng)
        self.assertEqual(replaced, 0)
        self.assertEqual(ids(out), ids(entries))

    def test_a_title_without_a_warmup_dance_stays(self):
        odd = MusicEntry(path=Path(r"C:\music\odd.mp3"), title="odd", dance=None)
        entries = [odd] + _party()
        out, _replaced = refresh_warmup_head(entries, 1, 1, self.rng)
        self.assertIs(out[0], odd)

    def test_mix_variant_draws_every_dance_of_the_head_again(self):
        entries = _party()
        out = reshuffle_warmup_head(entries, 30)
        self.assertEqual(Counter(_codes(out[:30])), Counter(_codes(entries[:30])))


if __name__ == "__main__":
    unittest.main()
