#!/usr/bin/env python3
"""Tests for tools/dev/commit_scope.py — which tests the pre-commit hook runs.

Run:  py -m unittest tests.app.test_commit_scope -v

A scope that is too narrow lets a commit through that breaks another area, and
nothing notices until the push. So the cases that must run the whole suite are
what is pinned down here.
"""

import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.dev import commit_scope as cs

ROOT = Path(__file__).resolve().parents[2]


class PlanTest(unittest.TestCase):

    def test_one_area_runs_that_package(self):
        runs, _ = cs.plan([("player/widgets/player.py", 20), ("tests/player/audio/test_pd_stop.py", 30)])
        self.assertEqual(runs, [("tests/player", cs.ALL_TESTS)])

    def test_the_root_modules_belong_to_their_package(self):
        self.assertEqual(cs.area_of("dancesport_gui.py"), "gui")
        self.assertEqual(cs.area_of("dancesport_planner.py"), "planner")
        self.assertEqual(cs.area_of("tools/audio/announce_eq.py"), "app")

    def test_two_areas_run_everything(self):
        runs, reason = cs.plan([("gui/decks/deck.py", 5), ("player/widgets/player.py", 5)])
        self.assertIsNone(runs)
        self.assertIn("gui, player", reason)

    def test_a_test_file_counts_for_its_area(self):
        runs, _ = cs.plan([("planner/generate/scoring.py", 5), ("tests/gui/decks/test_deck.py", 5)])
        self.assertIsNone(runs)

    def test_a_big_change_in_one_area_runs_everything(self):
        many = [(f"gui/m{i}.py", 1) for i in range(cs.BIG_FILES)]
        self.assertIsNone(cs.plan(many)[0])
        self.assertIsNone(cs.plan([("gui/decks/deck.py", cs.BIG_LINES)])[0])
        self.assertIsNotNone(cs.plan([("gui/decks/deck.py", cs.BIG_LINES - 1)])[0])

    def test_shared_plumbing_runs_everything(self):
        # conftest.py: the root one sets up every test (review 12-07 F17).
        for path in ("tests/qt_test_support.py", "requirements.txt", "requirements-full.txt",
                     "pyproject.toml", ".githooks/pre-commit", "conftest.py"):
            with self.subTest(path=path):
                self.assertIsNone(cs.plan([(path, 1)])[0])

    def test_every_helper_beside_the_test_packages_runs_everything(self):
        """85 test files import tests/db_support.py, yet staging it alone ran
        no tests at all (BUG_REVIEW B7.5). A new helper there is covered too."""
        for path in ("tests/db_support.py", "tests/_probe_drive_leak.py",
                     "tests/__init__.py", "tests/some_new_helper.py"):
            with self.subTest(path=path):
                self.assertIsNone(cs.plan([(path, 1)])[0])

    def test_shared_widgets_run_everything(self):
        # shared/ is what the desk and the evening both build on, so a change
        # there can break either side's tests.
        self.assertIsNone(cs.plan([("shared/appearance/theme.py", 1)])[0])

    def test_a_shared_test_alone_runs_the_shared_tests(self):
        runs, _ = cs.plan([("tests/shared/remote/test_tunnel.py", 5)])
        self.assertEqual(runs, [("tests/shared", cs.ALL_TESTS)])

    def test_the_catalog_adds_i18n_tests_without_an_area(self):
        runs, _ = cs.plan([("player/widgets/cartwall.py", 10), (cs.CATALOG, 10)])
        self.assertEqual(runs, [("tests/player", cs.ALL_TESTS), ("tests", cs.I18N_PATTERN)])

    def test_the_catalog_does_not_count_towards_size(self):
        runs, _ = cs.plan([("gui/decks/deck.py", 10), (cs.CATALOG, 5000)])
        self.assertIsNotNone(runs)

    def test_no_python_runs_nothing(self):
        runs, _ = cs.plan([("README.md", 40), ("speech/announcements/male/RB.mp3", 0), ("gui/icon.png", 0)])
        self.assertEqual(runs, [])

    def test_every_test_package_is_an_area(self):
        # A new tests/<pkg>/ that no area maps to would never run on a commit.
        packages = {p.name for p in (ROOT / "tests").iterdir()
                    if p.is_dir() and (p / "__init__.py").exists()}
        self.assertEqual(packages, set(cs.AREAS))


class RunTest(unittest.TestCase):

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(cs, "ROOT", self.root))
        self.enterContext(contextlib.chdir(self.root))

    def add(self, rel, body):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)

    def test_a_red_test_outside_a_class_refuses_the_commit(self):
        # unittest does not collect these: test_guest_queue.py never ran here.
        self.add("tests/gui/test_plain.py", "def test_it():\n    assert 1 == 2\n")
        self.add("tests/gui/test_case.py", "import unittest\nclass T(unittest.TestCase):\n"
                                           "    def test_it(self):\n        pass\n")
        self.assertNotEqual(cs.run([("tests/gui", cs.ALL_TESTS)]), 0)

    def test_the_i18n_run_takes_only_the_i18n_tests(self):
        self.add("tests/gui/test_menu_i18n.py", "def test_it():\n    pass\n")
        self.add("tests/gui/test_other.py", "def test_it():\n    assert 1 == 2\n")
        self.assertEqual(cs.run([("tests", cs.I18N_PATTERN)]), 0)


class StagedChangesTest(unittest.TestCase):

    def test_a_non_ascii_path_comes_back_as_it_is_not_quoted(self):
        """#55: without -z git printed "gui/\\303\\244.py" in quotes, and the
        area of the file was no longer recognised."""
        out = "3\t1\tgui/ä.py\x00-\t-\tspeech/a.mp3\x00"
        with mock.patch.object(cs.subprocess, "run",
                               return_value=mock.Mock(stdout=out)) as run:
            changes = cs.staged_changes()
        self.assertIn("-z", run.call_args.args[0])
        self.assertEqual(changes, [("gui/ä.py", 4), ("speech/a.mp3", 0)])


if __name__ == "__main__":
    unittest.main()
