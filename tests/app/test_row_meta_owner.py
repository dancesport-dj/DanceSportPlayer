#!/usr/bin/env python3
"""The table owns its rows: only gui/table/ changes a list's running order.

Run:  py -m unittest tests.app.test_row_meta_owner -v

A table's widget rows and its `row_meta` (the RunningOrder behind them) must
change together: a cleared widget over an old order, or the other way round,
leaves rows the code still reads. The window emptied lists by hand in five
places, two calls each; it now asks the table (`clear_rows`). Reading the
order from anywhere is fine, RunningOrder is built for that. Writing it is
the table's job, and this test keeps it there.
"""
import ast
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SHIPPED = ("gui", "player", "planner", "shared")
OWNER = REPO / "gui" / "table"
WRITES = {"append", "insert", "clear", "adopt", "swap"}


def isRowMeta(node: ast.AST) -> bool:
    return isinstance(node, ast.Attribute) and node.attr == "row_meta"


def rowMetaWrites(path: Path) -> list[int]:
    """Line numbers in `path` that change a `row_meta`: a mutating call on it,
    assigning it, or assigning or deleting one of its rows."""
    lines = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in WRITES and isRowMeta(node.func.value)):
            lines.append(node.lineno)
        elif isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Delete)):
            targets = node.targets if isinstance(node, (ast.Assign, ast.Delete)) \
                else [node.target]
            if any(isRowMeta(t) or (isinstance(t, ast.Subscript) and isRowMeta(t.value))
                   for t in targets):
                lines.append(node.lineno)
    return sorted(lines)


def shippedFiles():
    yield REPO / "dancesport_gui.py"
    for root in SHIPPED:
        yield from (REPO / root).rglob("*.py")


class RowMetaOwnerTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_only_the_table_changes_a_running_order(self):
        found = [f"{p.relative_to(REPO).as_posix()}:{line}"
                 for p in shippedFiles() if not p.is_relative_to(OWNER)
                 for line in rowMetaWrites(p)]
        self.assertEqual(found, [], "ask the table (clear_rows, …) instead")

    # ===== Core behavior =====

    def test_the_check_sees_each_kind_of_write(self):
        src = ("t.row_meta.clear()\nt.row_meta = x\nt.row_meta[0] = y\n"
               "del t.row_meta[1]\nt.row_meta.adopt(p)\nn = t.row_meta.entries()\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "probe.py"
            path.write_text(src, encoding="utf-8")
            self.assertEqual(rowMetaWrites(path), [1, 2, 3, 4, 5])


if __name__ == "__main__":
    unittest.main(verbosity=2)
