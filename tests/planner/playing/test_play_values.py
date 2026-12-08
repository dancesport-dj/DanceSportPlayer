"""PlayValues: one list's play values, clean whichever way they came in.

A list's values used to be a plain dict that five modules wrote. Only the
values read from ⚙ Settings went through `play_set_of`'s cleanup, so a damaged
autosave put `"secs": None` straight in front of `int()` and stopped the start
(tests/gui/test_state_files_fuzz.py). These tests pin the rule at its one
place: every write is cleaned.
"""
import unittest

from planner.playing.play_sets import (
    LEN_TYPED_MAX,
    PARTY_SET,
    ROUND_PD_OWN_KEY,
    TOURNAMENT_SET,
    XFADE_CURVES,
    PlayValues,
)


class PlayValuesTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_a_damaged_value_keeps_the_lists_own(self):
        vals = PlayValues(TOURNAMENT_SET)
        vals.update({"secs": None, "fade": "x", "xfade_curve": "wobble"})
        self.assertEqual(vals["secs"], TOURNAMENT_SET["secs"])
        self.assertEqual(vals["fade"], TOURNAMENT_SET["fade"])
        self.assertEqual(vals["xfade_curve"], TOURNAMENT_SET["xfade_curve"])

    def test_a_damaged_seed_falls_back_to_the_default(self):
        vals = PlayValues({"secs": None, "fade": [], "advance": 1})
        self.assertEqual(vals["secs"], PARTY_SET["secs"])
        self.assertEqual(vals["fade"], PARTY_SET["fade"])
        self.assertIs(vals["advance"], True)

    def test_no_write_goes_around_the_cleanup(self):
        vals = PlayValues(PARTY_SET)
        with self.assertRaises(TypeError):
            vals["secs"] = None   # type: ignore[index]
        self.assertFalse(hasattr(vals, "setdefault"))

    # ===== Core behavior =====

    def test_panel_values_are_clamped_like_play_set_of(self):
        vals = PlayValues(PARTY_SET)
        vals.update({"secs": "999999", "fade": 99, "xfade": 0})
        self.assertEqual(vals["secs"], LEN_TYPED_MAX)
        self.assertEqual(vals["fade"], 10.0)
        self.assertGreater(vals["xfade"], 0)

    def test_the_off_panel_switches_are_bools(self):
        vals = PlayValues({"tso": 1, "gemuetlich": 0, "dblclick_ask": ""})
        self.assertIs(vals["tso"], True)
        self.assertIs(vals["gemuetlich"], False)
        self.assertIs(vals["dblclick_ask"], False)

    def test_celebrate_keeps_its_untouched_none(self):
        vals = PlayValues(PARTY_SET)
        self.assertIsNone(vals["celebrate"])
        vals.set("celebrate", True)
        self.assertIs(vals["celebrate"], True)
        vals.set("celebrate", "x")
        self.assertIs(vals["celebrate"], True)
        vals.set("celebrate", None)
        self.assertIsNone(vals["celebrate"])

    def test_the_round_picks_keep_only_whole_numbers(self):
        vals = PlayValues({ROUND_PD_OWN_KEY: {"final": 2, "semi": "x", "first": None}})
        self.assertEqual(vals[ROUND_PD_OWN_KEY], {"final": 2})
        vals.set(ROUND_PD_OWN_KEY, "broken")
        self.assertEqual(vals[ROUND_PD_OWN_KEY], {"final": 2})

    def test_a_key_this_build_does_not_know_passes_unchanged(self):
        vals = PlayValues({"from_a_newer_build": {"any": [1, 2]}})
        self.assertEqual(vals["from_a_newer_build"], {"any": [1, 2]})
        self.assertEqual(vals.as_dict()["from_a_newer_build"], {"any": [1, 2]})

    def test_it_reads_and_compares_like_the_dict_it_replaces(self):
        vals = PlayValues(PARTY_SET)
        plain = {**PARTY_SET, "celebrate": None, "gemuetlich": False}
        self.assertEqual(vals, plain)
        self.assertEqual(dict(vals), plain)
        self.assertEqual(vals.get("missing", 7), 7)
        self.assertIn("secs", vals)

    def test_its_keys_values_and_items_are_the_mappings_views(self):
        """A dict's reader may ask for `.values()` / `.items()` too; the store
        behind them must not shadow the Mapping methods."""
        vals = PlayValues(PARTY_SET)
        self.assertEqual(sorted(vals.keys()), sorted(vals))
        self.assertEqual(list(vals.values()), [vals[k] for k in vals])
        self.assertEqual(dict(vals.items()), dict(vals))

    def test_as_dict_is_a_copy_the_saver_can_keep(self):
        vals = PlayValues({ROUND_PD_OWN_KEY: {"final": 2}})
        saved = vals.as_dict()
        saved[ROUND_PD_OWN_KEY]["final"] = 3
        saved["secs"] = None
        self.assertEqual(vals[ROUND_PD_OWN_KEY], {"final": 2})
        self.assertNotIn("secs", vals)

    # ===== Coverage and null checks =====

    def test_pop_removes_and_answers_like_dict_pop(self):
        vals = PlayValues({ROUND_PD_OWN_KEY: {"final": 2}})
        self.assertEqual(vals.pop(ROUND_PD_OWN_KEY), {"final": 2})
        self.assertIsNone(vals.pop(ROUND_PD_OWN_KEY))

    def test_an_empty_seed_still_has_its_off_panel_defaults(self):
        self.assertEqual(dict(PlayValues()), {"celebrate": None, "gemuetlich": False})

    def test_every_curve_name_is_accepted(self):
        vals = PlayValues(PARTY_SET)
        for curve in XFADE_CURVES:
            vals.set("xfade_curve", curve)
            self.assertEqual(vals["xfade_curve"], curve)


if __name__ == "__main__":
    unittest.main(verbosity=2)
