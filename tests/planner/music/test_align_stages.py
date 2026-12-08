"""Round-tagged past lists placed into the rounds of a new schedule.

Run:  .venv/Scripts/python.exe -m unittest tests.planner.music.test_align_stages -v

`_align_stages` takes the stage pools read from lists named VR / ZR / SEMI /
ER (stage values 0 / 10 / 50 / 60) and feeds them to the schedule from the
final upward: the highest stage present feeds the final, the next the round
before it. Each stage feeds one round only: when the schedule has more rounds
than history, the earliest rounds get none (the suggester then draws them from
the whole library); history deeper than the schedule joins the first round.
The same rule as `event_plan.event_round_history`.
"""
import unittest
from collections import defaultdict
from pathlib import Path

from planner.models import MusicEntry
from planner.music.library import MusicLibrary

STAGE_NAME = {0: "VR", 10: "ZR", 50: "SEMI", 60: "ER"}


def _list_of(stage):
    """One list of the stage holding one title named after it."""
    m3u = Path(f"C:/Playlists/Cup 2025/HGR_S_STD_{STAGE_NAME[stage]}.m3u")
    entry = MusicEntry(path=Path(f"C:/m/standardcd/{STAGE_NAME[stage]} LW.mp3"),
                       title=f"{STAGE_NAME[stage]} LW", dance="LW")
    return [(entry, m3u)]


def _align(n_rounds, stages):
    """The titles of each round after aligning `stages`, and the round files."""
    stage_pools = {st: _list_of(st) for st in stages}
    round_pools = [[] for _ in range(n_rounds)]
    round_files = [defaultdict(set) for _ in range(n_rounds)]
    MusicLibrary()._align_stages(stage_pools, round_pools, round_files)
    return [[e.title for e in pool] for pool in round_pools], round_files


class AlignStagesTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_stages_are_aligned_from_the_final_upward(self):
        rounds, _files = _align(3, [0, 10, 60])
        self.assertEqual(rounds, [["VR LW"], ["ZR LW"], ["ER LW"]])

    def test_an_edition_with_fewer_stages_leaves_the_early_rounds_without_history(self):
        # "do not count twice": the VR feeds the round before the final, once.
        rounds, _files = _align(3, [0, 60])
        self.assertEqual(rounds, [[], ["VR LW"], ["ER LW"]])

    # ===== Core behavior =====

    def test_history_deeper_than_the_schedule_joins_the_first_round(self):
        rounds, _files = _align(2, [0, 10, 50, 60])
        self.assertEqual(rounds, [["SEMI LW", "ZR LW", "VR LW"], ["ER LW"]])

    def test_the_final_alone_feeds_only_the_final(self):
        rounds, _files = _align(2, [60])
        self.assertEqual(rounds, [[], ["ER LW"]])

    def test_each_round_records_the_list_that_placed_the_title(self):
        _rounds, files = _align(2, [0, 60])
        self.assertEqual([sorted(p.stem for ps in f.values() for p in ps) for f in files],
                         [["HGR_S_STD_VR"], ["HGR_S_STD_ER"]])

    # ===== Coverage and null checks =====

    def test_no_tagged_history_leaves_the_rounds_alone(self):
        rounds, files = _align(2, [])
        self.assertEqual((rounds, [dict(f) for f in files]), ([[], []], [{}, {}]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
