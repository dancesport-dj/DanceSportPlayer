#!/usr/bin/env python3
"""✨ Ask AI's two workers: the plan turn and the rate turn, off the UI thread.

Run:  py -m unittest tests.gui.test_ask_ai_workers -v

Each worker is run on the test's thread (direct signal delivery) with
`llm._ask` patched: no test reaches a model.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_askworker_"))

from planner.generate import ask_ai, ask_plan, llm, llm_backend
from planner.models import MusicEntry

SETUP = ask_ai.AskSetup(today="2026-11-29", summary="LW 1")


def collect(worker) -> dict:
    got = {"done": [], "error": [], "step": [], "cancelled": 0}
    worker.done.connect(lambda *a: got["done"].append(a))
    worker.error.connect(got["error"].append)
    worker.step.connect(lambda *a: got["step"].append(a))
    worker.cancelled.connect(lambda: got.__setitem__("cancelled", got["cancelled"] + 1))
    return got


def one_title_run() -> ask_plan.AskRun:
    item = ask_plan.AskItem(MusicEntry(path=Path("C:/m/a.mp3"), title="A", dance="LW"))
    return ask_plan.AskRun(items=[item], rate={"op": "rate", "criteria": "kids"})


class AskWorkerTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    # ===== Acceptance criteria =====
    def test_the_plan_worker_hands_back_the_plan_and_the_conversation(self):
        from gui.ai_workers import AskPlanWorker
        worker = AskPlanWorker("new LW", SETUP)
        got = collect(worker)
        reply = {"plan": [{"op": "filter", "dances": ["LW"]}], "notes": "ok"}
        with mock.patch.object(llm, "_ask", return_value=(json.dumps(reply), "fake")):
            worker.run()
        self.assertEqual(got["done"], [(reply,)])
        self.assertEqual([s[0] for s in got["step"]], ["sent", "received"])

    def test_the_rate_worker_scores_the_run(self):
        from gui.ai_workers import AskRateWorker
        run = one_title_run()
        worker = AskRateWorker(run, "kids music", SETUP)
        got = collect(worker)
        answer = {"ratings": [{"n": 1, "score": 4, "hint": "fine"}]}
        with mock.patch.object(llm, "_ask", return_value=(json.dumps(answer), "fake")):
            worker.run()
        self.assertEqual(got["done"], [(run, "")])
        self.assertEqual(run.items[0].rating, 4)

    # ===== Core behavior =====
    def test_a_stop_is_reported_as_cancelled_not_as_an_error(self):
        from gui.ai_workers import AskPlanWorker
        worker = AskPlanWorker("new LW", SETUP)
        got = collect(worker)
        with mock.patch.object(llm, "_ask", side_effect=llm_backend.Cancelled()) as asked:
            worker.cancel()
            worker.run()
        self.assertEqual((got["cancelled"], got["error"], got["done"]), (1, [], []))
        self.assertTrue(asked.call_args.kwargs["cancel"].is_set())

    def test_a_failed_rating_is_reported_as_an_error(self):
        from gui.ai_workers import AskRateWorker
        worker = AskRateWorker(one_title_run(), "kids music", SETUP)
        got = collect(worker)
        with mock.patch.object(llm, "_ask", side_effect=RuntimeError("Both backends failed.")):
            worker.run()
        self.assertEqual(got["error"], ["Both backends failed."])


if __name__ == "__main__":
    unittest.main(verbosity=2)
