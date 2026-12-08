#!/usr/bin/env python3
"""Only BetweenDances changes the pause's lifecycle fields.

Run:  py -m unittest tests.app.test_between_dances_owner -v

Survey candidate #8: pending, advance_at, held_left, shown and leads_in are
changed through BetweenDances' steps (arm, retarget, extend, hold, count_on,
release, lead_in, take_lead_in, cancel). A direct assignment anywhere else
would bring back a pause rule kept wherever a field is touched. announced and
quiet_until are the announcer's own marks and stay plain fields. Tests may
still set the fields to arrange a state; they are not scanned.
"""

import ast
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OWNER = REPO / "player" / "audio" / "between_dances.py"
SKIPPED_DIRS = {"tests", ".venv", "build", "dist", "__pycache__", ".git"}
LIFECYCLE = {"pending", "advance_at", "held_left", "shown", "leads_in"}


def lifecycleWrites(path: Path) -> list[str]:
    """`file:line field` for every assignment to a lifecycle field of `_between`."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    written = [(node.lineno, t) for node in ast.walk(tree)
               if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign))
               for target in (node.targets if isinstance(node, ast.Assign) else [node.target])
               for t in ast.walk(target)]
    return ["%s:%d %s" % (path.name, line, t.attr) for line, t in written
            if isinstance(t, ast.Attribute) and t.attr in LIFECYCLE
            and ast.unparse(t.value).endswith("_between")]


class BetweenDancesOwnerTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_no_shipped_module_writes_the_pause_fields_directly(self):
        found = [hit for path in REPO.rglob("*.py")
                 if SKIPPED_DIRS.isdisjoint(path.relative_to(REPO).parts) and path != OWNER
                 for hit in lifecycleWrites(path)]
        self.assertEqual(found, [], "use BetweenDances' steps")

    # ===== Core behavior =====

    def test_the_check_catches_plain_augmented_and_tuple_writes(self):
        with tempfile.TemporaryDirectory(dir=REPO / "tests") as tmp:
            planted = Path(tmp) / "planted.py"
            planted.write_text(
                "self._between.pending = None\n"
                "self._between.advance_at += 4\n"
                "x, self._between.shown = 1, True\n"
                "self._between.announced = True\n", encoding="utf-8")
            hits = lifecycleWrites(planted)
        self.assertEqual([h.split(" ")[1] for h in hits], ["pending", "advance_at", "shown"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
