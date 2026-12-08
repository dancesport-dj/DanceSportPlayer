#!/usr/bin/env python3
"""↶ Undo / ↷ Redo flash only the rows the step changed in an ordered list.

Run:  py -m pytest tests/gui/test_undo_flash.py -v

A wishlist (and the party list, and a theme deck) is compared with the state
before the step by its ORDER. Marcel, 2026-12-03: "when i delete a item from
wishlist 3 and then do restore i get not only the deleted item highlighted but
a lot below" — the restored title pushed every title below it one place down,
and a comparison index by index took each of them for moved.
"""

import unittest
from pathlib import Path
from types import SimpleNamespace

from gui.window.main_undo import UndoMixin


class _Table:
    """The two things `_flash_new_rows` reads and calls on a table."""

    def __init__(self, paths):
        self.row_meta = [SimpleNamespace(entry=SimpleNamespace(path=Path(p)))
                         for p in paths]
        self.flashed = None

    def flash_rows(self, rows):
        self.flashed = rows


def _flashed(before, after):
    table = _Table(after)
    UndoMixin._flash_new_rows(None, table, [str(Path(p)) for p in before],
                              positional=True)
    return table.flashed


class OrderedListFlashTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_an_undone_delete_flashes_only_the_title_it_brings_back(self):
        before = ["a.mp3", "b.mp3", "d.mp3", "e.mp3", "f.mp3"]
        after = ["a.mp3", "b.mp3", "c.mp3", "d.mp3", "e.mp3", "f.mp3"]
        self.assertEqual(_flashed(before, after), [2])

    # ===== Core behavior =====
    def test_a_title_moved_down_flashes_alone(self):
        before = ["a.mp3", "b.mp3", "c.mp3", "d.mp3"]
        after = ["b.mp3", "c.mp3", "d.mp3", "a.mp3"]
        self.assertEqual(_flashed(before, after), [3])

    def test_a_restored_copy_of_a_title_flashes_once(self):
        before = ["a.mp3", "b.mp3"]
        after = ["a.mp3", "a.mp3", "b.mp3"]
        self.assertEqual(len(_flashed(before, after)), 1)

    def test_a_redone_delete_flashes_nothing(self):
        before = ["a.mp3", "b.mp3", "c.mp3"]
        after = ["a.mp3", "c.mp3"]
        self.assertEqual(_flashed(before, after), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
