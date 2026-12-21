"""🎚 The window and its desks keep to their own names.

Everything one desk plays with lives on player.window.desk.Desk; the window
keeps what the desks share and asks player.window.main_desks which desk a
command is for. Until 2026-12-12 the window forwarded the desk names it still
read to desk 1. Those forwarders are gone, so a window that reads a desk name
on itself now gets an AttributeError, or, through
`getattr(self, "player", None)`, a silent None forever. This guard finds
both before a user does.

- The window reads a desk name on `self`: ask for the desk
  (`self._acting_desk()`, a loop over `self.desks`, …) and read it there.
- A desk reads one of its own names through `self.win`: read it on `self`.
- A desk reads a name no real Desk has: a window name wants `self.win`.
"""

import ast
import inspect
import tempfile
import unittest
from pathlib import Path

from player.window.desk import Desk
from tests.app.test_mainwindow_budget import REPO, ownClasses


def classNodes(classes) -> list[ast.ClassDef]:
    """The source of each of the given (class, file) pairs."""
    nodes = []
    for cls, path in classes:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        nodes.append(next(n for n in ast.walk(tree)
                          if isinstance(n, ast.ClassDef) and n.name == cls.__name__))
    return nodes


def isSelf(node: ast.AST) -> bool:
    return isinstance(node, ast.Name) and node.id == "self"


def selfNames(classes) -> set[str]:
    """Every `self.<name>` the given (class, file) pairs read or write, and
    every name they look up on self by string: `getattr(self, "player", None)`
    gives None for a name that is not there, and nobody notices."""
    names = set()
    for node in classNodes(classes):
        for n in ast.walk(node):
            if isinstance(n, ast.Attribute) and isSelf(n.value):
                names.add(n.attr)
            elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                  and n.func.id in {"getattr", "hasattr", "setattr"} and len(n.args) >= 2
                  and isSelf(n.args[0]) and isinstance(n.args[1], ast.Constant)
                  and isinstance(n.args[1].value, str)):
                names.add(n.args[1].value)
    return names


def storedNames(classes) -> set[str]:
    """Every `self.<name> = ...` in the given (class, file) pairs."""
    return {n.attr for node in classNodes(classes) for n in ast.walk(node)
            if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store)
            and isSelf(n.value)}


def definedBy(classes) -> set[str]:
    """The names the given classes define themselves."""
    return {name for cls, _ in classes for name in vars(cls)}


def deskClasses() -> list:
    """The classes the desk is made of, each with its file."""
    return [(cls, Path(inspect.getfile(cls)).resolve()) for cls in Desk.__mro__
            if cls is not object and Path(inspect.getfile(cls)).resolve().is_relative_to(REPO)]


def deskNames() -> set[str]:
    """Everything that is the desk's: its methods and the state it stores."""
    return definedBy(deskClasses()) | storedNames(deskClasses())


def windowNames() -> set[str]:
    """Everything the window has itself: its methods and the state it stores.
    A name both have (`_panel_list`: the desk's own, and the window's for the
    acting desk) is the window's when the window reads it."""
    return definedBy(ownClasses()) | storedNames(ownClasses())


def namesTheDeskReachesOnItsWindow() -> set[str]:
    """Every `self.win.<name>` in the desk's classes."""
    return {n.attr for node in classNodes(deskClasses()) for n in ast.walk(node)
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Attribute)
            and n.value.attr == "win" and isSelf(n.value.value)}


class DeskNamesTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_window_reads_no_desk_name_on_itself(self):
        stray = selfNames(ownClasses()) & (deskNames() - windowNames())
        self.assertEqual(stray, set(),
                         "The window reads desk names on itself: ask which desk "
                         "(player.window.main_desks) and read them there.")

    def test_a_desk_reaches_nothing_of_its_own_through_its_window(self):
        through = namesTheDeskReachesOnItsWindow() & deskNames()
        self.assertEqual(through, set(),
                         "Desk names are read through `self.win`: read them on `self`.")

    def test_every_name_a_desk_method_uses_is_there_on_a_real_desk(self):
        missing = {name for name in selfNames(deskClasses()) - {"win"}
                   if not hasattr(Desk, name) and name not in storedNames(deskClasses())}
        self.assertEqual(missing, set(),
                         "A real Desk has none of these: a window name wants `self.win`.")

    # ===== Core behavior =====

    def test_a_name_looked_up_by_string_counts_as_read(self):
        source = ("class Probe:\n"
                  "    def f(self):\n"
                  "        return getattr(self, 'player', None), hasattr(self, 'cued')\n")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "probe.py"
            path.write_text(source, encoding="utf-8")
            probe = type("Probe", (), {})
            self.assertEqual(selfNames([(probe, path)]), {"player", "cued"})


if __name__ == "__main__":
    unittest.main()
