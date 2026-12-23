#!/usr/bin/env python3
"""✨ Ask AI: the rate turn (planner.generate.ask_ai.rate_items) and its prompts.

Run:  py -m unittest tests.planner.generate.test_ask_rate -v

The model scores the result's titles 1-5 with a hint, in batches of 50 and at
most 200 per run. `llm._ask` is patched: no test reaches a model.
"""

import json
import os
import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_askrate_"))

from planner.generate import ask_ai, ask_plan, llm, llm_backend, llm_reply
from planner.models import MusicEntry

SETUP = ask_ai.AskSetup(today="2026-11-29", summary="", house_rules="Never Samba for kids.")


def entry(i: int) -> MusicEntry:
    return MusicEntry(path=Path(f"D:/SECRETFOLDER/kids/{i:03d}.mp3"), title=f"Song {i}",
                      dance="CC", bpm=31, year=2020, tag_artist="Band")


def run_of(count: int, use="mark") -> ask_plan.AskRun:
    return ask_plan.AskRun(items=[ask_plan.AskItem(entry(i)) for i in range(count)],
                           rate={"op": "rate", "criteria": "suits kids"}, reference_use=use)


def rows_in(user: str) -> int:
    """How many catalog rows the batch prompt holds (after its last header)."""
    tail = user.split("The titles to rate:")[-1]
    return len(re.findall(r"^\s+\d+ \| ", tail, flags=re.MULTILINE))


def answer_all(system, user, **_kw):
    """A fake model that rates every row 3."""
    n = rows_in(user)
    return json.dumps({"ratings": [{"n": i, "score": 3, "hint": "ok"}
                                   for i in range(1, n + 1)]}), "fake"


def assert_no_path(test, text):
    test.assertNotIn("SECRETFOLDER", text)
    test.assertNotIn(".mp3", text)
    test.assertNotIn(":/", text)
    test.assertNotIn("\\", text)


class AskRateTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_titles_are_rated_in_batches_of_fifty(self):
        run = run_of(120)
        with mock.patch.object(llm, "_ask", side_effect=answer_all) as asked:
            message = ask_ai.rate_items(run, "kids music", SETUP)
        self.assertEqual([rows_in(c.args[1]) for c in asked.call_args_list], [50, 50, 20])
        self.assertEqual(message, "")
        self.assertTrue(all(it.rating == 3 for it in run.items))

    def test_more_than_two_hundred_rates_two_hundred_and_says_so(self):
        run = run_of(230)
        with mock.patch.object(llm, "_ask", side_effect=answer_all) as asked:
            message = ask_ai.rate_items(run, "kids music", SETUP)
        self.assertEqual(sum(rows_in(c.args[1]) for c in asked.call_args_list), 200)
        self.assertIn("230", message)
        self.assertIn("200", message)
        self.assertIsNone(run.items[200].rating)

    def test_a_batch_that_answers_after_the_stop_writes_no_scores(self):
        """The dialog has put the ratings back by then (DA1)."""
        run = run_of(3)
        stop = threading.Event()

        def late(system, user, **_kw):
            stop.set()
            return answer_all(system, user)

        with mock.patch.object(llm, "_ask", side_effect=late), \
                self.assertRaises(llm_backend.Cancelled):
            ask_ai.rate_items(run, "kids music", SETUP, cancel=stop)
        self.assertEqual([it.rating for it in run.items], [None] * 3)

    def test_an_unknown_song_is_ranked_low_with_its_hint(self):
        run = run_of(3)
        reply = {"ratings": [{"n": 1, "score": "unknown", "hint": "do not know it"},
                             {"n": 2, "score": 2, "hint": "slow"},
                             {"n": 3, "score": 5, "hint": "great"}]}
        with mock.patch.object(llm, "_ask", return_value=(json.dumps(reply), "fake")):
            ask_ai.rate_items(run, "kids music", SETUP)
        ask_plan.finish_plan(run, ask_plan.AskSources(favorites=[]))
        self.assertEqual([it.entry.title for it in run.items], ["Song 2", "Song 1", "Song 0"])
        self.assertTrue(run.items[-1].unknown)
        self.assertEqual(run.items[-1].hint, "do not know it")

    def test_no_prompt_carries_a_file_path(self):
        run = run_of(3, use="examples")
        run.reference = [entry(900)]
        run.lines = ["Favorites · CC → 3 titles"]
        prompts = []

        def record(system, user, **kw):
            prompts.extend([system, user])
            return answer_all(system, user)

        with mock.patch.object(llm, "_ask", side_effect=record):
            ask_ai.rate_items(run, "kids music", SETUP)
        setup = ask_ai.AskSetup(today="2026-11-29", summary="CC 3",
                                previous=ask_ai.previous_text("kids music", run))
        prompts.extend(ask_ai.build_plan_prompt("only the best", setup))
        self.assertIn("Song 900", prompts[1])
        for text in prompts:
            assert_no_path(self, text)

    # ===== Core behavior =====
    def test_house_rules_go_with_every_question(self):
        run = run_of(60)
        with mock.patch.object(llm, "_ask", side_effect=answer_all) as asked:
            ask_ai.rate_items(run, "kids music", SETUP)
        plan_system, _ = ask_ai.build_plan_prompt("x", SETUP)
        systems = [c.args[0] for c in asked.call_args_list] + [plan_system]
        self.assertTrue(all("Never Samba for kids." in s for s in systems))

    def test_a_row_the_model_skipped_counts_as_unknown(self):
        run = run_of(2)
        reply = {"ratings": [{"n": 1, "score": 4, "hint": "fine"}]}
        with mock.patch.object(llm, "_ask", return_value=(json.dumps(reply), "fake")):
            ask_ai.rate_items(run, "kids music", SETUP)
        self.assertTrue(run.items[1].unknown)

    def test_the_follow_up_carries_the_previous_ratings(self):
        run = run_of(2)
        run.items[0].rating, run.items[0].hint = 5, "perfect"
        text = ask_ai.previous_text("kids music", run)
        self.assertIn("1: rated 5 — perfect", text)
        self.assertIn("Song 1", text)

    # ===== Coverage and null checks =====
    def test_parse_ratings_turns_nonsense_scores_into_unknown(self):
        got = llm_reply.parse_ratings('{"ratings": [{"n": 1, "score": 9}, {"n": "2", '
                                      '"score": "4", "hint": "x"}, {"n": 3, "score": true}]}')
        self.assertEqual(got, {1: (None, ""), 2: (4, "x"), 3: (None, "")})

    def test_an_answer_without_ratings_raises(self):
        with self.assertRaises(RuntimeError):
            llm_reply.parse_ratings("They are all lovely.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
