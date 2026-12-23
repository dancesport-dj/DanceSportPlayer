"""tools.dev.mutation: which tests a module gets, and how a session is counted."""
import contextlib
import io
import os
import shlex
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from cosmic_ray import work_item
from cosmic_ray.work_db import WorkDB, use_db
from cosmic_ray.work_item import MutationSpec, WorkerOutcome, WorkItem, WorkResult

from tools.dev import mutation as mu


class TestsForTest(unittest.TestCase):
    def test_a_module_gets_its_area_folder(self):
        self.assertEqual(mu.tests_for("planner/music/parsing.py"), "tests/planner")
        self.assertEqual(mu.tests_for("gui/table/view.py"), "tests/gui")
        self.assertEqual(mu.tests_for("tools/dev/mutation.py"), "tests/app")

    def test_shared_code_gets_the_whole_suite(self):
        self.assertEqual(mu.tests_for("shared/remote/server.py"), "tests")


class TestCommandTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "a Windows interpreter path")
    def test_a_windows_path_with_a_space_survives_cosmic_rays_split(self):
        command = mu.test_command(r"C:\My Apps\venv\python.exe", [r"tests\planner\music"])
        args = shlex.split(command)
        self.assertEqual(args[0], "C:/My Apps/venv/python.exe")
        self.assertEqual(args[-1], "tests/planner/music")

    def test_each_mutant_runs_serial_and_stops_at_the_first_failure(self):
        args = shlex.split(mu.test_command("python", ["tests"]))
        self.assertIn("-x", args)
        self.assertIn("-n0", args)


class SessionPathTest(unittest.TestCase):
    def test_one_session_per_module(self):
        self.assertEqual(mu.session_path("planner/music/parsing.py").name, "planner.music.parsing.sqlite")


class SessionBasisTest(unittest.TestCase):
    """Review 2026-12-22 RT10: a session went on after the module changed, and
    its old results were printed as current."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "m.py").write_text("a = 1\n", encoding="utf-8")
        self.sessions = self.root / ".mutation"
        self.made = []

    def _run(self, *argv: str) -> None:
        """One run of the tool with cosmic-ray and the tests stubbed out."""
        def cosmic_ray(*args, cwd):
            if args[1] == "init":
                self.made.append(args)
                with use_db(args[3], WorkDB.Mode.create):
                    pass

        with (mock.patch.multiple(mu, ROOT=self.root, SESSIONS=self.sessions, cosmic_ray=cosmic_ray,
                                  baseline=lambda copy, command: 1.0,
                                  tracked_files=lambda root: ["m.py"]),
              contextlib.redirect_stdout(io.StringIO())):
            mu.main(["m.py", "--tests", "tests", *argv])

    def test_an_unchanged_module_goes_on_with_its_session(self):
        self._run()
        self._run()
        self.assertEqual(len(self.made), 1)

    def test_a_changed_module_is_refused_until_fresh(self):
        self._run()
        (self.root / "m.py").write_text("a = 2\n", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "--fresh"):
            self._run()
        self._run("--fresh")
        self._run()
        self.assertEqual(len(self.made), 2)

    def test_another_diff_is_refused(self):
        self._run()
        with self.assertRaisesRegex(SystemExit, "--fresh"):
            self._run("--diff", "main")

    def test_a_session_without_a_record_is_refused(self):
        self.sessions.mkdir()
        (self.sessions / "m.sqlite").touch()
        with self.assertRaisesRegex(SystemExit, "--fresh"):
            self._run()


def item(job_id: str, line: int) -> WorkItem:
    return WorkItem.single(job_id, MutationSpec(Path("m.py"), "core/ReplaceBinaryOperator_Add_Sub", 0,
                                                (line, 0), (line, 5)))


class SummaryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "s.sqlite")

    def counted(self, results: dict[str, WorkResult]):
        with use_db(self.path, WorkDB.Mode.create) as db:
            for n, (job_id, result) in enumerate(results.items(), start=1):
                db.add_work_item(item(job_id, n * 10))
                db.set_result(job_id, result)
            return mu.summarize(db), mu.survivors(db)

    def test_the_rate_counts_only_mutants_the_tests_ran_against(self):
        normal = WorkerOutcome.NORMAL
        counts, left = self.counted({
            "a": WorkResult(normal, test_outcome=work_item.TestOutcome.KILLED),
            "b": WorkResult(normal, test_outcome=work_item.TestOutcome.KILLED),
            "c": WorkResult(normal, test_outcome=work_item.TestOutcome.KILLED),
            "d": WorkResult(normal, test_outcome=work_item.TestOutcome.SURVIVED, diff="-a + b\n+a - b"),
            "e": WorkResult(normal, test_outcome=work_item.TestOutcome.INCOMPETENT),
            "f": WorkResult(WorkerOutcome.SKIPPED),
            "g": WorkResult(WorkerOutcome.NO_TEST),
        })
        self.assertEqual(counts, {"killed": 3, "survived": 1, "incompetent": 1, "skipped": 1, "other": 1})
        self.assertEqual(mu.kill_rate(counts), 0.75)
        self.assertEqual(left, [(40, "ReplaceBinaryOperator_Add_Sub", "-a + b\n+a - b")])

    def test_nothing_tested_has_no_rate(self):
        counts, _ = self.counted({"a": WorkResult(WorkerOutcome.SKIPPED)})
        self.assertIsNone(mu.kill_rate(counts))


class AnnotationTest(unittest.TestCase):
    SOURCE = ("def f(a: int | None, b=1) -> str | None:\n"   # line 1
              "    x: list[int] | None = None\n"             # line 2
              "    return a | b\n")                          # line 3

    def test_the_spans_cover_arguments_returns_and_annotated_names(self):
        spans = mu.annotation_spans(self.SOURCE)
        self.assertEqual(sorted(spans), [((1, 9), (1, 19)), ((1, 29), (1, 39)), ((2, 7), (2, 23))])

    def test_a_mutant_in_an_annotation_is_skipped_and_one_in_code_is_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "m.py").write_text(self.SOURCE, encoding="utf-8")
            with use_db(os.path.join(tmp, "s.sqlite"), WorkDB.Mode.create) as db:
                for job_id, pos in {"arg": (1, 13), "ret": (1, 34), "var": (2, 17), "code": (3, 13)}.items():
                    db.add_work_item(WorkItem.single(job_id, MutationSpec(
                        Path("m.py"), "core/ReplaceBinaryOperator_BitOr_Add", 0, pos, (pos[0], pos[1] + 1))))
                db.set_result("ret", WorkResult(WorkerOutcome.NORMAL, test_outcome=work_item.TestOutcome.SURVIVED))
                self.assertEqual(mu.skip_annotations(db, Path(tmp)), 3)
                results = {item.job_id: result.worker_outcome for item, result in db.completed_work_items}
                pending = [item.job_id for item in db.pending_work_items]
        self.assertEqual(results, {"arg": WorkerOutcome.SKIPPED, "ret": WorkerOutcome.SKIPPED,
                                   "var": WorkerOutcome.SKIPPED})
        self.assertEqual(pending, ["code"])


class _DeadWorker:
    """A worker process that died at start: its stdout is at its end."""

    def __init__(self, *args, **kwargs):
        self.stdin = io.StringIO()
        self.stdout = io.StringIO("")

    def wait(self):
        return 1


class DeadWorkerTest(unittest.TestCase):
    """Review 12-07 F74: a worker that died sent "", json.loads raised in the
    feeder thread, and the main loop waited for its result forever."""

    def test_a_dead_worker_ends_the_run_with_its_job_marked_abnormal(self):
        with tempfile.TemporaryDirectory() as tmp:
            with use_db(os.path.join(tmp, "s.sqlite"), WorkDB.Mode.create) as db:
                db.add_work_item(WorkItem.single("one", MutationSpec(
                    Path("m.py"), "core/NumberReplacer", 0, (1, 0), (1, 1))))
                with mock.patch.object(mu.subprocess, "Popen", _DeadWorker):
                    run = threading.Thread(target=mu.run_mutants,
                                           args=(db, [Path(tmp)], "pytest", 10.0), daemon=True)
                    run.start()
                    run.join(10)
                self.assertFalse(run.is_alive())
                results = {item.job_id: result.worker_outcome
                           for item, result in db.completed_work_items}
        self.assertEqual(results, {"one": WorkerOutcome.ABNORMAL})


if __name__ == "__main__":
    unittest.main()
