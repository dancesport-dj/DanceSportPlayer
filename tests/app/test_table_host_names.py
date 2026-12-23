"""🎚 Every name the table host looks up by string exists where it looks.

gui/table/table_host.py reaches the window as `self._call("name", ...)` and
`getattr(self._win(), "name", None)`. A name that is not on the window gives
None or the default, so the deck menu entry or the key quietly does nothing.
While the player mixins move onto the desk (item 31), a method that leaves the
window without a forwarder would break one of these lookups, and neither the
type checker nor the forwarding guard reads strings. The player's names it
looks up on the desk the window acts on (`self._desk_call("name", ...)` and
`getattr(self._desk(), "name", None)`), and those must be on the Desk.
"""

import ast
import unittest

from tests.app.test_mainwindow_budget import REPO

TABLE_HOST = REPO / "gui" / "table" / "table_host.py"

# Set on the instance in MainWindow.__init__, so the class does not have them.
INSTANCE_ATTRIBUTES = {"_deckset", "_settings", "desks", "drive_hub", "library", "tourney_tree"}

# Set on the instance: in Desk.__init__ (cued), or while the window builds the
# desk (Desk.setup_card).
DESK_INSTANCE_ATTRIBUTES = {"_big_player", "cued"}


def namesLookedUp(call: str, owner: str) -> set[str]:
    """The string names of the host's `call`(...) and getattr(self.`owner`(), ...)."""
    names = set()
    for node in ast.walk(ast.parse(TABLE_HOST.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.Call):
            continue
        func, args = node.func, node.args
        if isinstance(func, ast.Attribute) and func.attr == call and args:
            name = args[0]
        elif (isinstance(func, ast.Name) and func.id == "getattr" and len(args) >= 2
              and isinstance(args[0], ast.Call) and isinstance(args[0].func, ast.Attribute)
              and args[0].func.attr == owner):
            name = args[1]
        else:
            continue
        if isinstance(name, ast.Constant) and isinstance(name.value, str):
            names.add(name.value)
    return names


def namesLookedUpOnTheWindow() -> set[str]:
    return namesLookedUp("_call", "_win")


def namesLookedUpOnTheDesk() -> set[str]:
    return namesLookedUp("_desk_call", "_desk")


class TableHostNamesTest(unittest.TestCase):
    # ===== Acceptance criteria =====

    def test_every_name_the_table_host_looks_up_is_on_the_window(self):
        from dancesport_gui import MainWindow
        missing = {name for name in namesLookedUpOnTheWindow() - INSTANCE_ATTRIBUTES
                   if not hasattr(MainWindow, name)}
        self.assertEqual(missing, set(), "Not on MainWindow: the table host's lookup "
                         "answers None. Forward it from the desk, or call it there.")

    def test_every_name_the_table_host_looks_up_on_the_desk_is_on_the_desk(self):
        from player.window.desk import Desk
        missing = {name for name in namesLookedUpOnTheDesk() - DESK_INSTANCE_ATTRIBUTES
                   if not hasattr(Desk, name)}
        self.assertEqual(missing, set(), "Not on the Desk: the table host's lookup "
                         "answers None.")

    # ===== Coverage and null checks =====

    def test_the_scan_finds_the_lookups(self):
        # A change to how table_host calls the window must not empty the check.
        self.assertGreater(len(namesLookedUpOnTheWindow()), 30)

    def test_every_instance_attribute_is_still_looked_up(self):
        self.assertLessEqual(INSTANCE_ATTRIBUTES, namesLookedUpOnTheWindow())

    def test_every_desk_instance_attribute_is_still_looked_up(self):
        self.assertLessEqual(DESK_INSTANCE_ATTRIBUTES, namesLookedUpOnTheDesk())


if __name__ == "__main__":
    unittest.main()
