#!/usr/bin/env python3
"""A seeded suggester picks the same songs, in the same order, every time.

Run:  py -m unittest tests.planner.test_pick_draws -v

`_pick` draws from `self.rng`: one `random()` per pool song for the score's
tie-break, then one `choices()`. The other tests count shares over many
draws, so a change in the order of those draws would pass them. These pin the
exact sequence of a seeded run over a mixed pool, for each strategy and both
paths (the composite score and ↺ closest sound), before `_pick` is split up.
"""

import time
import unittest
from pathlib import Path
from unittest import mock

from planner.generate.suggester import PlaylistSuggester, PoolQuery
from planner.models import MusicEntry, Strategy

DRAWS = 12
NEW = time.time() - 86400          # added yesterday: a new title


def _song(i: int, bpm, plays: int, classes: tuple, measured: bool) -> MusicEntry:
    e = MusicEntry(path=Path(rf"C:\music\Song {i:02d} (TG {bpm}).mp3"),
                   title=f"Song {i:02d}", dance="TG", bpm=bpm)
    e.popularity = plays
    e.class_plays = {"S": plays // 2, "D": plays - plays // 2} if plays else {}
    e.classes_ok = list(classes)
    e.features = object() if measured else None
    e.added = NEW if i % 3 == 0 else None
    return e


POOL = [_song(i, bpm, plays, classes, measured)
        for i, (bpm, plays, classes, measured) in enumerate([
            (32, 20, ("S",), True), (31, 0, (), True), (28, 5, ("D", "C", "S"), True),
            (33, 1, ("D",), True), (None, 3, (), True), (30, 0, ("S",), False),
            (34, 12, (), True), (29, 2, ("B", "A", "S"), True), (32, 0, (), True),
            (31, 7, ("S",), False), (35, 0, ("D", "C"), True), (32, 1, (), True),
            (30, 9, ("A", "S"), True), (33, 0, (), True)])]
SIMS = {str(e.path): round(0.3 + 0.05 * i, 2) for i, e in enumerate(POOL)}
SIMS[str(POOL[9].path)] = 0.5      # unmeasured: the metric's neutral value
SIMS[str(POOL[1].path)] = 0.9
SIMS[str(POOL[8].path)] = 0.9      # tied with song 1


def _draws(strategy: Strategy, anchored: bool, timbre_first: bool) -> list:
    sugg = PlaylistSuggester(None, seed=7)
    query = PoolQuery("TG", "S", "Final", strategy)
    # The pool was built around the proven line of 5; the line itself is not
    # what these pin, so they keep it.
    with mock.patch.object(PlaylistSuggester, "_get_pool", return_value=POOL), \
            mock.patch("planner.generate.suggester.PROVEN_MIN_POP", 5), \
            mock.patch("planner.generate.scoring.PROVEN_MIN_POP", 5), \
            mock.patch("planner.generate.suggester.timbre_similarity",
                       return_value=dict(SIMS)), \
            mock.patch("planner.generate.suggester.timbre_measured",
                       lambda e: e.features is not None):
        anchor = object() if anchored else None
        pick = sugg._pick_closest if timbre_first else sugg._pick
        picks = [pick(query, set(), anchor=anchor) for _ in range(DRAWS)]
    return [(e.title[-2:], sim) for e, sim in picks]


class PickDrawsTest(unittest.TestCase):

    # ===== Core behavior =====

    def test_the_score_path_draws_the_same_songs(self):
        for strategy, expected in SCORED.items():
            with self.subTest(strategy=strategy):
                self.assertEqual(_draws(strategy, anchored=True, timbre_first=False),
                                 expected)

    def test_the_closest_sound_path_draws_the_same_songs(self):
        for strategy, expected in CLOSEST.items():
            with self.subTest(strategy=strategy):
                self.assertEqual(_draws(strategy, anchored=True, timbre_first=True),
                                 expected)

    def test_without_an_anchor_both_paths_draw_by_score(self):
        self.assertEqual(_draws(Strategy.MIXED, anchored=False, timbre_first=True),
                         UNANCHORED)
        self.assertEqual(_draws(Strategy.MIXED, anchored=False, timbre_first=False),
                         UNANCHORED)


SCORED = {
    Strategy.PROVEN: [('00', 0.3), ('09', 0.5), ('00', 0.3), ('09', 0.5), ('02', 0.4), ('12', 0.9), ('09', 0.5), ('02', 0.4), ('00', 0.3), ('00', 0.3), ('00', 0.3), ('00', 0.3)],
    Strategy.TOP_PROVEN: [('00', 0.3), ('09', 0.5), ('00', 0.3), ('09', 0.5), ('02', 0.4), ('12', 0.9), ('09', 0.5), ('02', 0.4), ('00', 0.3), ('00', 0.3), ('00', 0.3), ('00', 0.3)],
    Strategy.FRESH: [('00', 0.3), ('09', 0.5), ('00', 0.3), ('09', 0.5), ('02', 0.4), ('12', 0.9), ('09', 0.5), ('02', 0.4), ('00', 0.3), ('00', 0.3), ('00', 0.3), ('00', 0.3)],
    Strategy.RARELY: [('00', 0.3), ('07', 0.65), ('00', 0.3), ('07', 0.65), ('06', 0.6), ('12', 0.9), ('07', 0.65), ('09', 0.5), ('00', 0.3), ('00', 0.3), ('00', 0.3), ('00', 0.3)],
    Strategy.MIXED: [('00', 0.3), ('09', 0.5), ('00', 0.3), ('09', 0.5), ('02', 0.4), ('12', 0.9), ('09', 0.5), ('02', 0.4), ('00', 0.3), ('00', 0.3), ('00', 0.3), ('00', 0.3)],
    Strategy.ALL: [('00', 0.3), ('11', 0.85), ('12', 0.9), ('08', 0.9), ('13', 0.95), ('07', 0.65), ('11', 0.85), ('13', 0.95), ('00', 0.3), ('12', 0.9), ('00', 0.3), ('00', 0.3)],
}
CLOSEST = {
    Strategy.PROVEN: [('12', 0.9), ('08', 0.9), ('10', 0.8), ('01', 0.9), ('12', 0.9), ('12', 0.9), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('01', 0.9)],
    Strategy.TOP_PROVEN: [('12', 0.9), ('08', 0.9), ('10', 0.8), ('01', 0.9), ('12', 0.9), ('12', 0.9), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('01', 0.9)],
    Strategy.FRESH: [('08', 0.9), ('01', 0.9), ('10', 0.8), ('13', 0.95), ('11', 0.85), ('08', 0.9), ('13', 0.95), ('11', 0.85), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('13', 0.95)],
    Strategy.RARELY: [('01', 0.9), ('13', 0.95), ('11', 0.85), ('13', 0.95), ('11', 0.85), ('08', 0.9), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('08', 0.9), ('13', 0.95), ('13', 0.95)],
    Strategy.MIXED: [('08', 0.9), ('01', 0.9), ('11', 0.85), ('13', 0.95), ('12', 0.9), ('12', 0.9), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('13', 0.95)],
    Strategy.ALL: [('08', 0.9), ('13', 0.95), ('11', 0.85), ('13', 0.95), ('12', 0.9), ('08', 0.9), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('12', 0.9), ('13', 0.95), ('13', 0.95)],
}
UNANCHORED = [('00', None), ('12', None), ('00', None), ('12', None), ('06', None), ('09', None), ('12', None), ('06', None), ('00', None), ('00', None), ('00', None), ('00', None)]


if __name__ == "__main__":
    unittest.main(verbosity=2)
