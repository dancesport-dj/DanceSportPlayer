"""🎚 The window names desk 1 in one place only.

With one desk, every window command goes to desks[0]. Item 31's second step
puts up more desks, and then each such command has to pick its desk. That is
one change if the window asks player.window.main_desks which desk, and a hunt
through the window if `desks[0]` is written wherever a command needs a desk.

So a literal `desks[0]` stands only where the answer is given (DesksMixin)
where a desk is built and wired (BUILD_METHODS, which item 31 turns into a
loop over the desks) and where its card and panel are placed in the window
(PLACEMENT_METHODS, which item 31 gives one place per desk).
"""

import ast
import unittest

from tests.app.test_mainwindow_budget import REPO

# The window's methods that build desk 1 and wire it to its card.
BUILD_METHODS = {"_setup_media_player", "_setup_timed_play", "_setup_left_panel",
                 "_setup_big_player"}

# The window's methods that place desk 1's card and panel in its layouts.
PLACEMENT_METHODS = {"_build_left_column", "_apply_player_layout", "_dock_mode_row",
                     "_set_play_mode"}

# Where the window is told which desk a command goes to.
CHOICE_METHODS = {"_acting_desk", "_presenter_desk"}


def desk1Sites() -> set[tuple[str, str]]:
    """(file, function) of every `desks[0]` in the production code."""
    sites = set()
    for path in REPO.rglob("*.py"):
        parts = path.relative_to(REPO).parts
        if parts[0] in {".venv", "tests", "build", "dist"} or "site-packages" in parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for n in ast.walk(fn):
                if (isinstance(n, ast.Subscript)
                        and isinstance(n.slice, ast.Constant) and n.slice.value == 0
                        and ((isinstance(n.value, ast.Attribute) and n.value.attr == "desks")
                             or (isinstance(n.value, ast.Name) and n.value.id == "desks"))):
                    sites.add((path.relative_to(REPO).as_posix(), fn.name))
    return sites


class DeskChoiceTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_desk_1_is_named_only_where_a_desk_is_chosen_or_built(self):
        allowed = BUILD_METHODS | PLACEMENT_METHODS | CHOICE_METHODS
        stray = {site for site in desk1Sites() if site[1] not in allowed}
        self.assertEqual(stray, set(),
                         "Ask DesksMixin which desk (_acting_desk) instead of "
                         "writing desks[0].")

    # ===== Core behavior =====

    def test_the_choice_is_made_in_main_desks(self):
        chosen = {site for site in desk1Sites() if site[1] in CHOICE_METHODS}
        self.assertEqual({file for file, _ in chosen}, {"player/window/main_desks.py"})


if __name__ == "__main__":
    unittest.main()
