#!/usr/bin/env python3
"""Tests for tools/dev/parallel_suite.py — the suite across several processes.

Run:  py -m unittest tests.app.test_parallel_suite -v

The retry is only honest if it is limited to a native crash: a red batch has to
stay red. That is what is pinned down here, with the processes faked.
"""

import contextlib
import io
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import psutil

from tools.dev import parallel_suite as ps

GREEN = (0, "...  [100%]\n3 passed in 0.10s\n")
RED = (1, "FAILED test_x.py::test_it\n1 failed, 1 passed, 1 skipped, 2 warnings in 0.10s\n")
CRASH = (0xC0000005, "🎛 No free cartwall voice\n")
WORK = [["tests.gui.test_a"], ["tests.player.test_b"], ["tests.app.test_c"]]


def run_with(outcomes: dict[str, list]) -> tuple[int, str, dict[str, int]]:
    """run_all(WORK) with each batch's processes ending as listed, in order."""
    calls = {batch[0]: 0 for batch in WORK}

    def fake(batch):
        calls[batch[0]] += 1
        return outcomes.get(batch[0], [GREEN])[calls[batch[0]] - 1]

    out = io.StringIO()
    with mock.patch.object(ps, "run_batch", side_effect=fake), \
            contextlib.redirect_stdout(out):
        code = ps.run_all(WORK)
    return code, out.getvalue(), calls


class RunAllTest(unittest.TestCase):

    def test_all_green_passes_with_one_run_each(self):
        code, out, calls = run_with({})
        self.assertEqual(code, 0)
        self.assertEqual(set(calls.values()), {1})
        self.assertIn("Ran 9 tests", out)
        self.assertNotIn("retried", out)

    def test_each_finished_batch_says_so_while_the_rest_still_run(self):
        """A full run takes about 10 minutes; silent until the end, a stall
        guard watching the output took a normal run for a hung one."""
        _, out, _ = run_with({})
        self.assertEqual([line for line in out.splitlines() if "batches done" in line],
                         ["· 1/3 batches done", "· 2/3 batches done", "· 3/3 batches done"])

    def test_a_red_batch_fails_and_is_not_retried(self):
        code, out, calls = run_with({"tests.gui.test_a": [RED]})
        self.assertEqual(code, 1)
        self.assertEqual(calls["tests.gui.test_a"], 1)
        self.assertIn("red: tests.gui.test_a", out)

    def test_a_crash_is_retried_once_and_passes(self):
        code, out, calls = run_with({"tests.player.test_b": [CRASH, GREEN]})
        self.assertEqual(code, 0)
        self.assertEqual(calls["tests.player.test_b"], 2)
        self.assertIn("native crash, retried: tests.player.test_b", out)
        self.assertIn("Ran 9 tests", out)

    def test_a_crash_twice_fails(self):
        code, out, calls = run_with({"tests.player.test_b": [CRASH, CRASH]})
        self.assertEqual(code, 1)
        self.assertEqual(calls["tests.player.test_b"], 2)
        self.assertIn("red: tests.player.test_b", out)

    def test_a_crash_then_a_real_failure_fails(self):
        code, _, _ = run_with({"tests.app.test_c": [CRASH, RED]})
        self.assertEqual(code, 1)

    def test_every_crash_spelling_counts(self):
        for crash in (139, -11, 3221225477, -1073741819):
            code, _, calls = run_with({"tests.app.test_c": [(crash, ""), GREEN]})
            self.assertEqual((code, calls["tests.app.test_c"]), (0, 2), crash)


class BatchTest(unittest.TestCase):

    def test_the_batches_cover_every_test_module_once(self):
        names = [name for batch in ps.batches() for name in batch]
        on_disk = {".".join(p.relative_to(ps.ROOT).with_suffix("").parts)
                   for p in Path(ps.ROOT).glob("tests/**/test_*.py")}
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(names), on_disk)
        self.assertIn("tests.app.test_parallel_suite", names)

    def test_a_test_module_in_a_subpackage_is_found(self):
        # tests/<side>/<subpackage>/ mirrors the app's own subpackages.
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for rel in ("tests/gui/test_top.py", "tests/gui/decks/test_deep.py"):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("")
        with mock.patch.object(ps, "ROOT", root):
            names = [name for batch in ps.batches() for name in batch]
        self.assertEqual(names, ["tests.gui.decks.test_deep", "tests.gui.test_top"])

    def test_each_child_makes_its_own_data_folder(self):
        with mock.patch.dict(os.environ, {"DANCEPLAYLIST_DATA_DIR": "shared"}):
            self.assertNotIn("DANCEPLAYLIST_DATA_DIR", ps.child_env())

    def test_qt_runs_offscreen_unless_told_otherwise(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("QT_QPA_PLATFORM", None)
            self.assertEqual(ps.child_env()["QT_QPA_PLATFORM"], "offscreen")
            os.environ["QT_QPA_PLATFORM"] = "windows"
            self.assertEqual(ps.child_env()["QT_QPA_PLATFORM"], "windows")

    def test_each_child_knows_it_runs_beside_others(self):
        with mock.patch.dict(os.environ):
            os.environ.pop(ps.PARALLEL_MARK, None)
            self.assertTrue(ps.in_a_parallel_run(ps.child_env()))

    def test_a_pytest_xdist_worker_counts_as_a_parallel_run(self):
        self.assertTrue(ps.in_a_parallel_run({"PYTEST_XDIST_WORKER": "gw3"}))

    def test_a_run_on_its_own_is_not_parallel(self):
        self.assertFalse(ps.in_a_parallel_run({}))

    def test_tests_ran_reads_the_last_line_of_pytest(self):
        self.assertEqual(ps.tests_ran(RED[1]), 3)
        self.assertEqual(ps.tests_ran(CRASH[1]), 0)


class ModuleLevelTestTest(unittest.TestCase):

    def test_a_red_test_outside_a_class_makes_its_batch_red(self):
        """unittest collects no module-level `def test_`: a file that holds only
        those (test_guest_queue.py) was reported green without one test run."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "test_plain.py").write_text("def test_it():\n    assert 1 == 2\n")
        with mock.patch.object(ps, "ROOT", root):
            code, output = ps.run_batch(["test_plain"])
        self.assertEqual((code, ps.tests_ran(output)), (1, 1), output)


class HangTest(unittest.TestCase):
    """A wedged child must not stall the suite forever (#79)."""

    def test_a_hung_batch_is_cut_off_with_the_processes_it_started(self):
        """Killing the child alone leaves a grandchild holding the output pipe,
        and reading the pipe then waits for the grandchild after all."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        pid_file = root / "grandchild.pid"
        (root / "test_wedged.py").write_text(
            "import subprocess, sys, time, unittest\n"
            "class Wedged(unittest.TestCase):\n"
            "    def test_it(self):\n"
            "        child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'],\n"
            "                                 stdout=sys.stdout)\n"
            f"        open({str(pid_file)!r}, 'w').write(str(child.pid))\n"
            "        time.sleep(60)\n", encoding="utf-8")
        started: list[psutil.Process] = []

        class HungOnce(subprocess.Popen):
            """The batch's clock starts once the grandchild runs: how long
            pytest takes to start is not what is tested here."""

            def communicate(self, input=None, timeout=None):
                if timeout is not None and not started:
                    while not (pid_file.exists() and pid_file.read_text()):
                        if self.poll() is not None:
                            raise AssertionError("the batch ended before it hung")
                        time.sleep(0.05)
                    started.append(psutil.Process(int(pid_file.read_text())))
                return super().communicate(input, timeout)

        with mock.patch.object(ps, "ROOT", root), mock.patch.object(ps, "BATCH_TIMEOUT", 1), \
                mock.patch.object(ps.subprocess, "Popen", HungOnce):
            code, output = ps.run_batch(["test_wedged"])
        self.assertEqual(code, ps.HUNG)
        self.assertIn("timed out after 1 s: test_wedged", output)
        # Not the 60 s the grandchild holds the pipe when only the child is killed.
        self.assertLess(time.time() - started[0].create_time(), 30)
        # Killed means told to end; Windows takes a moment. Left alone it sleeps
        # for 60 s, and wait() raises TimeoutExpired.
        started[0].wait(timeout=20)

    def test_a_hang_is_retried_once_and_passes(self):
        code, out, calls = run_with({"tests.player.test_b": [(ps.HUNG, "timed out"), GREEN]})
        self.assertEqual(code, 0)
        self.assertEqual(calls["tests.player.test_b"], 2)
        self.assertIn("timed out, retried: tests.player.test_b", out)

    def test_a_hang_twice_fails(self):
        hung = (ps.HUNG, "timed out")
        code, out, _ = run_with({"tests.player.test_b": [hung, hung]})
        self.assertEqual(code, 1)
        self.assertIn("red: tests.player.test_b", out)


if __name__ == "__main__":
    unittest.main()
