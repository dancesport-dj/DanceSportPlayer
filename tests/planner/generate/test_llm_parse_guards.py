"""Model replies are untrusted: odd numbers, trailing sentences and string
flags must not abort a run (review items 3, 4, 32, 108, 115)."""
import unittest
from types import SimpleNamespace as NS
from unittest import mock

from planner.generate import ai, llm, llm_catalog, llm_reply


class NumberGuardTests(unittest.TestCase):
    def test_infinite_pick_number_is_skipped(self):
        out = llm_reply.parse_reply('{"playlist": [{"n": 1e999}, {"n": 4}]}')
        self.assertEqual([p["n"] for p in out["picks"]], [4])

    def test_infinite_swap_number_is_skipped(self):
        out = llm_reply.parse_swaps('{"swaps": [{"n": 1e999}, {"n": 2, "heat": 1}]}')
        self.assertEqual([s["n"] for s in out["swaps"]], [2])

    def test_infinite_query_limit_falls_back(self):
        cands = [NS(path=str(i)) for i in range(3)]
        with mock.patch.object(llm_catalog, "_matches", return_value=True):
            got = llm_catalog.run_queries([{"limit": float("inf"), "sort": "random"}], cands)
        self.assertTrue(got)

    def test_superscript_digit_heat_does_not_abort(self):
        out = llm_reply.parse_reply('{"playlist": [{"n": 3, "heat": "\u00b2"}]}')
        self.assertEqual(out["picks"][0]["n"], 3)
        self.assertEqual(out["picks"][0]["heat"], 0)

    def test_heat_digits_still_work(self):
        out = llm_reply.parse_reply('{"playlist": [{"n": 3, "heat": "2"}]}')
        self.assertEqual(out["picks"][0]["heat"], 2)


class ListShapeTests(unittest.TestCase):
    """Fuzzing 2026-11-17: a "playlist" or "swaps" that is not a list raised
    TypeError ("'bool' object is not iterable") instead of the parser's own
    RuntimeError, and a string was walked character by character."""

    def test_a_playlist_that_is_no_list_is_an_empty_answer(self):
        for value in ("true", "5", '"1,2,3"'):
            with self.subTest(value), self.assertRaisesRegex(
                    RuntimeError, "empty playlist"):
                llm_reply.parse_reply('{"playlist": %s}' % value)

    def test_swaps_that_are_no_list_are_no_swaps(self):
        for value in ("true", "5", '"12"', '{"n": 3}'):
            with self.subTest(value):
                self.assertEqual(llm_reply.parse_swaps('{"swaps": %s}' % value)["swaps"], [])


class CutOffSwapsTests(unittest.TestCase):
    """Review 2026-12-22 PG6: an event-check answer cut off inside its list
    counted as "no swaps", so nobody asked again."""

    def test_an_answer_cut_off_inside_the_list_raises(self):
        with self.assertRaisesRegex(RuntimeError, "cut off"):
            llm_reply.parse_swaps('{"swaps": [{"n": 3, "round": "Final"}, {"n": 4, "rou')

    def test_an_answer_with_notes_only_has_no_swaps(self):
        self.assertEqual(llm_reply.parse_swaps('{"notes": {"balanced": "All fine."}}'),
                         {"swaps": [], "notes": {"balanced": "All fine."}})

    def test_an_empty_list_is_an_answer(self):
        self.assertEqual(llm_reply.parse_swaps('{"swaps": []}')["swaps"], [])


class QueriesTests(unittest.TestCase):
    def test_trailing_sentence_with_braces(self):
        text = '{"queries": [{"dance": "TG"}]}\nHope {this} helps.'
        self.assertEqual(llm_reply.parse_queries(text), [{"dance": "TG"}])

    def test_second_object_wins(self):
        text = '{"queries": [{"a": 1}]} Wait: {"queries": [{"b": 2}]}'
        self.assertEqual(llm_reply.parse_queries(text), [{"b": 2}])

    def test_nothing_usable(self):
        self.assertEqual(llm_reply.parse_queries("no json"), [])


class FlagTests(unittest.TestCase):
    def test_string_false_is_false(self):
        for value, expected in (("false", False), ("False", False), ("no", False),
                                ("0", False), ("true", True), (True, True),
                                (False, False), (1, True), (0, False)):
            with self.subTest(value):
                self.assertEqual(llm_catalog._flag(value), expected)


class RetryEndTests(unittest.TestCase):
    def test_reset_three_times_then_silence_raises_the_error(self):
        call = mock.Mock(side_effect=[ConnectionResetError("x")] * 3
                         + [ai.NoOutput("silent")])
        with self.assertRaises(ai.NoOutput):
            llm._try_backend(call, "host", sleep=mock.Mock())


if __name__ == "__main__":
    unittest.main()
