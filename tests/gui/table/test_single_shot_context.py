"""⏱ A deferred call in the playlist table dies with the table.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.table.test_single_shot_context -v

`QTimer.singleShot(0, closure)` has no receiver: when the deck is closed in
the same event-loop tick, the closure still runs and touches a table whose
C++ side is gone (REVIEW 2026-12-07). With the table as the context object
(`singleShot(0, self, fn)`) Qt drops the call along with the table. A bound
method of the table carries its own receiver, so it may stay two-argument.
"""
import ast
import tempfile
import unittest
from pathlib import Path

TABLE = Path(__file__).resolve().parents[3] / "gui" / "table"


def _without_context(path: Path) -> list[str]:
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "singleShot" and len(node.args) == 2):
            continue
        target = node.args[1]
        bound = (isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
                 and target.value.id == "self")
        if not bound:
            found.append(f"{path.name}:{node.lineno}")
    return found


class SingleShotContextTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_every_deferred_call_names_the_table_as_its_context(self):
        found = [hit for path in sorted(TABLE.glob("*.py")) for hit in _without_context(path)]
        self.assertEqual(found, [])

    # ===== Coverage and null checks =====
    def test_the_check_sees_a_closure_and_lets_a_bound_method_pass(self):
        sample = Path(self.enterContext(tempfile.TemporaryDirectory())) / "_single_shot_sample.py"
        sample.write_text("QTimer.singleShot(0, fn)\n"
                          "QTimer.singleShot(0, self.redraw)\n"
                          "QTimer.singleShot(0, self, fn)\n", encoding="utf-8")
        self.assertEqual(_without_context(sample), ["_single_shot_sample.py:1"])


if __name__ == "__main__":
    unittest.main()
