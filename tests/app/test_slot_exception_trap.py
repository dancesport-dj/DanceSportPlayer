#!/usr/bin/env python3
"""🧪 An exception in a Qt slot fails the test it happened in.

Run:  py -m pytest tests/app/test_slot_exception_trap.py

PySide6 hands an exception out of a slot to `sys.excepthook` and carries on,
so a button whose handler crashed left its test green. The root conftest.py
collects those; each case here is a small test file run in a pytest of its own.
"""
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

HEAD = """
import sys, unittest
from unittest import mock
from PySide6.QtCore import QObject, Signal

class Source(QObject):
    fired = Signal()

def crash():
    raise RuntimeError("slot went wrong")

class SlotTest(unittest.TestCase):
"""


class SlotExceptionTest(unittest.TestCase):

    def run_test(self, body: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory(prefix="dp_slot_trap_") as tmp:
            file = Path(tmp, "test_case.py")
            file.write_text(HEAD + textwrap.indent(textwrap.dedent(body), "    "), encoding="utf-8")
            env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONIOENCODING="utf-8")
            return subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-p", "conftest", "-p", "no:cacheprovider",
                 "--rootdir", tmp, str(file)],
                cwd=tmp, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)

    def test_a_crash_in_a_slot_fails_its_test(self):
        done = self.run_test("""
            def test_it(self):
                source = Source()
                source.fired.connect(crash)
                source.fired.emit()
            """)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("slot went wrong", done.stdout)
        self.assertIn("1 failed", done.stdout)

    def test_a_crash_does_not_hide_the_tests_own_failure(self):
        done = self.run_test("""
            def test_it(self):
                source = Source()
                source.fired.connect(crash)
                source.fired.emit()
                self.assertEqual(1, 2, "its own check")
            """)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("its own check", done.stdout)

    def test_the_next_test_is_not_blamed(self):
        done = self.run_test("""
            def test_a(self):
                source = Source()
                source.fired.connect(crash)
                source.fired.emit()

            def test_b(self):
                pass
            """)
        self.assertIn("1 failed, 1 passed", done.stdout)

    def test_a_test_that_expects_the_crash_takes_the_hook_itself(self):
        done = self.run_test("""
            def test_it(self):
                source = Source()
                source.fired.connect(crash)
                with mock.patch.object(sys, "excepthook") as hook:
                    source.fired.emit()
                hook.assert_called_once()
            """)
        self.assertEqual(done.returncode, 0, done.stdout)


if __name__ == "__main__":
    unittest.main()
