#!/usr/bin/env python3
"""No shipped module grows past LIMIT lines; the ones already past it may
only shrink.

Run:  py -m unittest tests.app.test_module_size -v

A module over about a thousand lines holds more than one reason to change
(the clean-code rule's "large class"), and every split so far showed it: the
grid, the window mixins and the dialogs each came apart along seams that had
been there all along. BASELINE is what was over the line on 2026-11-27, each
with its count then.

- A module not in BASELINE grows past LIMIT: split it before it lands.
- A BASELINE module grows: the change goes into a module of its own, or the
  file is split first. Its number never goes up.
- A BASELINE module shrank: lower its number to the new count, or drop the
  entry once it is under LIMIT, so the room cannot quietly fill up again.

The translation catalogues (planner/i18n/lang_*.py) are data, one entry per
line, and are not counted.
"""

import unittest

from tests.app.test_layering import REPO, shippedFiles

LIMIT = 1000

BASELINE = {
    "shared/appearance/iconset.py": 1044,
}


def isCatalogue(rel: str) -> bool:
    return rel.startswith("planner/i18n/lang_")


def lineCounts() -> dict[str, int]:
    """Lines of every shipped module, by its repo path with forward slashes."""
    out = {}
    for f in shippedFiles():
        rel = f.relative_to(REPO).as_posix()
        if not isCatalogue(rel):
            out[rel] = len(f.read_text(encoding="utf-8").splitlines())
    return out


def overgrown(counts: dict[str, int]) -> list[str]:
    """Modules longer than they are allowed to be."""
    return [f"{rel}: {n} lines, allowed {BASELINE.get(rel, LIMIT)}"
            for rel, n in sorted(counts.items()) if n > BASELINE.get(rel, LIMIT)]


def stale(counts: dict[str, int]) -> list[str]:
    """BASELINE entries the code has moved past: shrunk, split under LIMIT, or gone."""
    out = []
    for rel, allowed in sorted(BASELINE.items()):
        n = counts.get(rel)
        if n is None:
            out.append(f"{rel}: gone, drop its entry")
        elif n <= LIMIT:
            out.append(f"{rel}: {n} lines, under {LIMIT} now, drop its entry")
        elif n < allowed:
            out.append(f"{rel}: BASELINE says {allowed}, the file has {n}, lower it")
    return out


class ModuleSizeTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_no_module_grows_past_what_it_is_allowed(self):
        self.assertEqual(overgrown(lineCounts()), [])

    def test_a_module_that_shrank_lowers_its_number(self):
        self.assertEqual(stale(lineCounts()), [])

    # ===== Core behavior =====

    def test_a_new_module_over_the_limit_is_reported(self):
        self.assertEqual(overgrown({"gui/new.py": LIMIT + 1}),
                         [f"gui/new.py: {LIMIT + 1} lines, allowed {LIMIT}"])

    def test_a_baseline_module_may_keep_its_size_but_not_grow(self):
        rel, allowed = next(iter(BASELINE.items()))
        self.assertEqual(overgrown({rel: allowed}), [])
        self.assertEqual(len(overgrown({rel: allowed + 1})), 1)

    def test_a_split_module_must_leave_the_baseline(self):
        rel = next(iter(BASELINE))
        counts = dict(BASELINE)
        counts[rel] = LIMIT
        self.assertEqual(stale(counts), [f"{rel}: {LIMIT} lines, under {LIMIT} now, drop its entry"])

    # ===== Coverage and null checks =====

    def test_the_catalogues_are_not_counted(self):
        self.assertTrue(isCatalogue("planner/i18n/lang_de.py"))
        self.assertNotIn("planner/i18n/lang_de.py", lineCounts())

    def test_every_baseline_entry_names_a_shipped_module(self):
        shipped = {f.relative_to(REPO).as_posix() for f in shippedFiles()}
        self.assertEqual(sorted(set(BASELINE) - shipped), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
