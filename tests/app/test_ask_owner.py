#!/usr/bin/env python3
"""shared/ask.py is the only caller of Qt's static boxes and file pickers.

Run:  py -m unittest tests.app.test_ask_owner -v

Survey candidate #4 moved every QMessageBox.question / information / warning /
critical and every QFileDialog.get… call behind shared.ask, so a caller gets a
bool or a path and a test patches one module instead of each caller's import.
A new direct call would bring back what that removed: a box the tests can only
catch by patching that module's own name, and one that opens for real (and
blocks the xdist worker) when they don't.

planner/i18n and shared/plain_text patch these statics by name at start, with
setattr, not by calling them, so they pass this check as they are. Tests are
not shipped code and are not scanned.
"""

import ast
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OWNER = REPO / "shared" / "ask.py"
SKIPPED_DIRS = {"tests", ".venv", "build", "dist", "__pycache__", ".git"}
BOX_STATICS = {"question", "information", "warning", "critical"}


def staticCalls(path: Path) -> list[str]:
    """`file:line QMessageBox.x` for every static box or picker call in `path`."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)):
            continue
        owner, name = node.func.value.id, node.func.attr
        if (owner == "QMessageBox" and name in BOX_STATICS) or (
                owner == "QFileDialog" and name.startswith("get")):
            found.append("%s:%d %s.%s" % (path.relative_to(REPO).as_posix(),
                                          node.lineno, owner, name))
    return found


def shippedModules():
    for path in REPO.rglob("*.py"):
        if SKIPPED_DIRS.isdisjoint(path.relative_to(REPO).parts) and path != OWNER:
            yield path


class AskOwnerTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_no_shipped_module_calls_a_box_or_picker_past_ask(self):
        offenders = [hit for path in shippedModules() for hit in staticCalls(path)]
        self.assertEqual(offenders, [], "call shared.ask instead")

    # ===== Core behavior =====

    def test_the_check_catches_a_box_and_a_picker(self):
        with tempfile.TemporaryDirectory(dir=REPO / "tests") as tmp:
            planted = Path(tmp) / "planted.py"
            planted.write_text(
                "QMessageBox.question(None, 't', 'x')\n"
                "QFileDialog.getOpenFileName(None, 't')\n"
                "box = QMessageBox(None)\n", encoding="utf-8")
            hits = staticCalls(planted)
        self.assertEqual([h.split(" ")[1] for h in hits],
                         ["QMessageBox.question", "QFileDialog.getOpenFileName"])

    def test_the_owner_itself_does_call_them(self):
        self.assertTrue(staticCalls(OWNER), "the scan must see ask's own calls")


if __name__ == "__main__":
    unittest.main(verbosity=2)
