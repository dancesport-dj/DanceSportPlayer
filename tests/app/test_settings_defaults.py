#!/usr/bin/env python3
"""A setting with one fixed default has it in planner.settings_defaults, once.

Run:  py -m unittest tests.app.test_settings_defaults -v

Survey candidate #5: the desk, the player and their dialogs read the same
settings keys, each with its own `.get("key", default)`, and seven keys had
two spellings of their default (`10` beside player.audio.mix's
CART_DUCK_PCT). The defaults now live in DEFAULTS and are read through
`setting(settings, key)`. This test keeps it that way: every key read
through `setting` is in the table, and no reader of a table key brings its
own default back.
"""

import ast
import unittest
from pathlib import Path

from planner.settings_defaults import DEFAULTS, setting

REPO = Path(__file__).resolve().parents[2]
SKIPPED_DIRS = {"tests", ".venv", "build", "dist", "__pycache__", ".git"}
HOLDERS = {"self._settings", "settings", "self.win._settings"}


def shippedTrees():
    for path in REPO.rglob("*.py"):
        if SKIPPED_DIRS.isdisjoint(path.relative_to(REPO).parts):
            yield path.relative_to(REPO).as_posix(), ast.parse(path.read_text(encoding="utf-8"))


def literalKey(node) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def settingKeys(tree) -> list[tuple[int, str]]:
    """(line, key) of every `setting(holder, "key")` call."""
    return [(n.lineno, literalKey(n.args[1])) for n in ast.walk(tree)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            and n.func.id == "setting" and len(n.args) == 2 and literalKey(n.args[1])]


def ownDefaults(tree) -> list[tuple[int, str]]:
    """(line, key) of every `<settings>.get("key", default)` of a table key."""
    return [(n.lineno, literalKey(n.args[0])) for n in ast.walk(tree)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and n.func.attr == "get" and len(n.args) == 2
            and ast.unparse(n.func.value) in HOLDERS
            and literalKey(n.args[0]) in DEFAULTS]


class SettingsDefaultsTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_no_reader_of_a_table_key_brings_its_own_default(self):
        found = ["%s:%d %s" % (rel, line, key) for rel, tree in shippedTrees()
                 for line, key in ownDefaults(tree)]
        self.assertEqual(found, [], "read it with setting(settings, key)")

    def test_every_key_read_through_setting_is_in_the_table(self):
        found = ["%s:%d %s" % (rel, line, key) for rel, tree in shippedTrees()
                 for line, key in settingKeys(tree) if key not in DEFAULTS]
        self.assertEqual(found, [], "add its default to DEFAULTS")

    # ===== Core behavior =====

    def test_a_stored_value_wins_over_the_default(self):
        self.assertEqual(setting({"duck_pct": 40}, "duck_pct"), 40)

    def test_a_missing_value_reads_as_the_default(self):
        self.assertEqual(setting({}, "duck_pct"), DEFAULTS["duck_pct"])

    def test_a_misspelt_key_fails_where_it_is_read(self):
        with self.assertRaises(KeyError):
            setting({"duk_pct": 40}, "duk_pct")

    def test_the_mixer_constants_are_the_table_values(self):
        from player.audio import mix
        self.assertEqual(
            (mix.CART_DUCK_PCT, mix.DESK_DUCK_PCT, mix.RESUME_FADE_SECS,
             mix.HARD_END_FADE_DEFAULT_SECS, mix.DESK_FADE_DEFAULT_MS),
            (DEFAULTS["cart_duck_pct"], DEFAULTS["duck_pct"], DEFAULTS["resume_fade_secs"],
             DEFAULTS["hard_end_fade_secs"], DEFAULTS["desk_fade_ms"]))

    # ===== Coverage and null checks =====

    def test_the_scan_sees_the_readers(self):
        self.assertGreater(sum(len(settingKeys(t)) for _, t in shippedTrees()), 90)


if __name__ == "__main__":
    unittest.main(verbosity=2)
