#!/usr/bin/env python3
"""A test makes a QApplication, never a bare QCoreApplication.

Run:  .venv/Scripts/python.exe -m pytest tests/app/test_one_app_kind.py -n0

The suite runs many modules in one process. A module that made a
QCoreApplication left it as the instance, the next module's
`QApplication.instance() or QApplication([])` got it back, and its first
widget aborted the process ("Must construct a QApplication before a
QWidget"): exit 127 in Git Bash, no output, a batch red with no failure in
it (test_m3u_track_paths before test_mac_key_names, full run 2026-11-30).
"""
import ast
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]


def makes_core_app(source: str) -> bool:
    """A QCoreApplication(...) call in the module's code. A script string a
    test hands to a subprocess of its own is not the suite's process."""
    return any(isinstance(n, ast.Call)
               and getattr(n.func, "id", getattr(n.func, "attr", "")) == "QCoreApplication"
               for n in ast.walk(ast.parse(source)))


class OneAppKindTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_no_test_module_makes_a_core_application(self):
        found = [str(p.relative_to(TESTS)) for p in sorted(TESTS.rglob("*.py"))
                 if makes_core_app(p.read_text(encoding="utf-8"))]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
