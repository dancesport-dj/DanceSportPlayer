"""title_end: where the title on air ends, one rule for every reader.

The big player, the presenter and the crossfade each rebuilt this chain by
hand, and they drifted apart. These cases pin the chain once: its order, and
the arithmetic that turns a play length into file time.
"""
import unittest

from planner.playing.title_end import EndRules, TitleClock, TitleEnd, title_end
from shared.audio.playback import audible_played_secs


class TitleEndTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_chain_decides_in_the_floors_order(self):
        cases = [
            ("a celebrating title runs to its file's end",
             EndRules(celebrating=True, pd_runs_to_highlight=True, pd_stop_at=60.0,
                      play_end_secs=105, silence_stop_ms=1000),
             TitleEnd("trophy")),
            ("a PD on its stop ends there, whatever the length",
             EndRules(pd_runs_to_highlight=True, pd_stop_at=60.5, play_end_secs=105,
                      silence_stop_ms=1000),
             TitleEnd("highlight", 60500.0)),
            ("a PD with no highlight found plays to its end",
             EndRules(pd_runs_to_highlight=True, play_end_secs=105),
             TitleEnd("highlight")),
            ("dead air before the cut ends the title there (#88)",
             EndRules(play_end_secs=105, silence_stop_ms=90_000),
             TitleEnd("mute", 90_000, cut_ms=105_000.0)),
            ("dead air after the cut leaves the cut",
             EndRules(play_end_secs=105, silence_stop_ms=200_000),
             TitleEnd("cut", 105_000.0, cut_ms=105_000.0)),
            ("with no length, dead air ends it",
             EndRules(silence_stop_ms=200_000),
             TitleEnd("mute", 200_000)),
            ("with neither, the file ends it",
             EndRules(),
             TitleEnd("file")),
        ]
        for name, rules, want in cases:
            with self.subTest(name):
                self.assertEqual(title_end(rules, TitleClock()), want)

    def test_the_cut_is_where_the_floor_has_heard_the_play_length(self):
        clock = TitleClock(rate=1.16, offset_ms=8000, tempo_shift_secs=2.5)
        end = title_end(EndRules(play_end_secs=105), clock)
        played = audible_played_secs(int(end.end_ms), clock.offset_ms, clock.rate,
                                     clock.tempo_shift_secs)
        self.assertAlmostEqual(played, 105, places=2)

    # ===== Core behavior =====

    def test_a_cut_says_the_title_comes_back_up_after_it(self):
        end = title_end(EndRules(play_end_secs=105, celebration_due=True), TitleClock())
        self.assertEqual(end, TitleEnd("cut", 105_000.0, cut_ms=105_000.0, then_trophy=True))

    def test_dead_air_first_still_names_the_cut_for_its_fade(self):
        end = title_end(EndRules(play_end_secs=105, silence_stop_ms=1000),
                        TitleClock(rate=0.5))
        self.assertEqual(end.cut_ms, 52_500.0)

    # ===== Coverage and null checks =====

    def test_a_rate_of_zero_is_read_as_the_slowest_one(self):
        self.assertEqual(TitleClock(rate=0).file_ms(10), 100.0)

    def test_dead_air_at_the_cut_itself_leaves_the_cut(self):
        end = title_end(EndRules(play_end_secs=105, silence_stop_ms=105_000), TitleClock())
        self.assertEqual(end.reason, "cut")


if __name__ == "__main__":
    unittest.main(verbosity=2)
