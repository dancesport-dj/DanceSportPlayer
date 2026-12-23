#!/usr/bin/env python3
"""Tests for 🧹 clearing a deck of what the other OPEN playlists already plan.

Run:  py -m unittest tests.gui.test_deck_dedupe -v

An evening is one thing to the people in the hall, so a title that ran in the
last competition should not come round again in the next. Which playlists that
is measured against is what is on screen: two decks in view means the other
one, eight means the other seven.

Only the deck the menu was opened on may lose tracks — reading the others and
writing to them are very different things when the operator is one right-click
away from an hour of work.
"""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PySide6.QtWidgets import QWidget

from gui.decks.deck import Deck
from gui.decks.running_order import Row, RunningOrder
from planner.models import MusicEntry
from tests.qt_test_support import qapp


def _dupes_module():
    """gui.window.main_dupes resolves the state files at import time — keep the import
    at TEST time (see test_heat_tempo.py)."""
    os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                          tempfile.mkdtemp(prefix="dp_dedup_"))
    import gui.window.main_dupes as md
    return md


def _e(name, dance="LW"):
    return MusicEntry(path=Path(rf"C:\music\{name}.mp3"), title=name, dance=dance)


class _Table:
    """A deck reduced to what the clean reads — and to what it writes, which is
    the point of the test: `cleared` stays None on a deck nobody may touch."""

    flat_mode = False
    warmup = False

    def __init__(self, entries, confirm=True):
        self.row_meta = RunningOrder(
            [Row(entry=e, dance=(e.dance or "")) for e in entries])
        self.confirm = confirm
        self.asked = None
        self.cleared = None

    def confirm_delete(self, title, text):
        self.asked = text
        return self.confirm

    def clear_slots_at(self, rows):
        self.cleared = sorted(rows)
        return bool(rows)


class _DeckClean(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        md = _dupes_module()
        cls.md = md

        class Win(md.DuplicateCheckMixin):
            def __init__(self, tables):
                self.library = SimpleNamespace(cache=None)
                self.tables = list(tables)

            def _visible_deck_tables(self):
                return self.tables

            def planned_source_tables(self):
                return self.tables

            def deck(self, table):
                return Deck(table, name=f"Playlist {self.tables.index(table) + 1}")

        cls.Win = Win

    def setUp(self):
        self.toasts = []
        real = self.md.show_toast
        self.md.show_toast = lambda _w, text, **kw: self.toasts.append(text)
        self.addCleanup(setattr, self.md, "show_toast", real)

    def _win(self, *tables):
        return self.Win(tables)


class DeckCleanTest(_DeckClean):

    def test_a_title_the_other_playlist_has_is_cleared_from_this_one(self):
        a = _Table([_e("Waltz A"), _e("Waltz B")])
        b = _Table([_e("Waltz B")])
        n = self._win(a, b)._clean_deck_against_others(a)
        self.assertEqual(n, 1)
        self.assertEqual(a.cleared, [1])

    def test_the_other_playlist_is_read_not_touched(self):
        a = _Table([_e("Waltz B")])
        b = _Table([_e("Waltz B")])
        self._win(a, b)._clean_deck_against_others(a)
        self.assertEqual(a.cleared, [0])
        self.assertIsNone(b.cleared, "the deck that was only compared lost rows")

    def test_a_list_of_its_own_titles_keeps_all_of_them(self):
        a = _Table([_e("Waltz A")])
        b = _Table([_e("Waltz C")])
        self.assertEqual(self._win(a, b)._clean_deck_against_others(a), 0)
        self.assertIsNone(a.cleared)
        self.assertIsNone(a.asked, "asked to confirm a removal of nothing")
        self.assertTrue(any("Nothing here" in t for t in self.toasts))

    def test_the_only_playlist_open_has_nothing_to_compare_against(self):
        a = _Table([_e("Waltz A")])
        self.assertEqual(self._win(a)._clean_deck_against_others(a), 0)
        self.assertIsNone(a.cleared)
        self.assertTrue(any("No other open playlist" in t for t in self.toasts))

    def test_an_empty_other_deck_does_not_count_as_a_playlist(self):
        a = _Table([_e("Waltz A")])
        self.assertEqual(self._win(a, _Table([]))._clean_deck_against_others(a), 0)
        self.assertTrue(any("No other open playlist" in t for t in self.toasts))

    def test_a_paso_may_come_round_again(self):
        """ALLOW_REPEAT: the Paso is danced twice in an evening by design."""
        a = _Table([_e("Paso A", "PD"), _e("Waltz B")])
        b = _Table([_e("Paso A", "PD"), _e("Waltz B")])
        self.assertEqual(self._win(a, b)._clean_deck_against_others(a), 1)
        self.assertEqual(a.cleared, [1])

    def test_saying_no_removes_nothing(self):
        a = _Table([_e("Waltz B")], confirm=False)
        b = _Table([_e("Waltz B")])
        self.assertEqual(self._win(a, b)._clean_deck_against_others(a), 0)
        self.assertIsNone(a.cleared)
        self.assertIsNotNone(a.asked, "removed without asking")

    def test_the_question_names_the_playlists_it_compared_against(self):
        a = _Table([_e("Waltz B")])
        b = _Table([_e("Waltz B")])
        c = _Table([_e("Waltz C")])
        self._win(a, b, c)._clean_deck_against_others(a)
        self.assertIn("Playlist 2", a.asked)
        self.assertIn("Playlist 3", a.asked)

    def test_one_title_is_asked_about_in_the_singular(self):
        a = _Table([_e("Waltz B")])
        self._win(a, _Table([_e("Waltz B")]))._clean_deck_against_others(a)
        self.assertIn("Remove 1 title from", a.asked)
        self.assertIn("It is already planned in", a.asked)

    def test_several_titles_are_asked_about_in_the_plural(self):
        a = _Table([_e("Waltz B"), _e("Waltz C")])
        b = _Table([_e("Waltz B"), _e("Waltz C")])
        self._win(a, b)._clean_deck_against_others(a)
        self.assertIn("Remove 2 titles from", a.asked)
        self.assertIn("They are already planned in", a.asked)

    def test_the_toast_counts_in_the_same_grammar(self):
        a = _Table([_e("Waltz B")])
        self._win(a, _Table([_e("Waltz B")]))._clean_deck_against_others(a)
        self.assertTrue(any("Removed 1 title already" in t for t in self.toasts),
                        self.toasts)

    def test_eight_decks_open_means_the_other_seven(self):
        decks = [_Table([_e(f"Waltz {i}")]) for i in range(8)]
        target = decks[0]
        target.row_meta.append(Row(entry=_e("Waltz 7"), dance="LW"))
        self.assertEqual(self._win(*decks)._clean_deck_against_others(target), 1)
        self.assertEqual(target.cleared, [1])

    @unittest.skipUnless(sys.platform == "win32", "case and separators fold on Windows only")
    def test_the_same_file_written_differently_is_the_same_track(self):
        """Windows paths: case and separators must not decide this."""
        a = _Table([_e("Waltz B")])
        b = _Table([MusicEntry(path=Path(r"c:/MUSIC/Waltz B.mp3"),
                               title="Waltz B", dance="LW")])
        self.assertEqual(self._win(a, b)._clean_deck_against_others(a), 1)

    def test_a_wishlist_is_not_cleaned_this_way(self):
        """It has its own action, and it is a list of candidates — being in a
        playlist is not the same reason to drop it."""
        a = _Table([_e("Waltz B")])
        a.flat_mode = True
        b = _Table([_e("Waltz B")])
        self.assertEqual(self._win(a, b)._clean_deck_against_others(a), 0)
        self.assertIsNone(a.cleared)


class _Cache:
    """What the clean asks of the audio cache; notes which thread hashed what."""

    def __init__(self, recorded, on_disk):
        self.recorded = dict(recorded)
        self.on_disk = on_disk
        self.hashed = []

    def recorded_fingerprint(self, path):
        return self.recorded.get(Path(path).stem)

    def fingerprint(self, path):
        name = Path(path).stem
        self.hashed.append((name, threading.current_thread() is threading.main_thread()))
        self.recorded[name] = self.on_disk.get(name)
        return self.recorded[name]


class CopiesNeverReadTest(_DeckClean):
    """A copy under another name is known by its fingerprint; reading the files
    that have none yet must not hold the window up."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.app = qapp()
        from gui.window.main_allcache import AllCacheMixin
        from gui.window.main_wish import WishlistMixin

        class Win(cls.Win, AllCacheMixin, WishlistMixin, QWidget):
            def __init__(self, tables):
                QWidget.__init__(self)
                self.library = SimpleNamespace(cache=None)
                self.tables = list(tables)

        cls.Win = Win

    def setUp(self):
        super().setUp()
        self.cache = _Cache({"Waltz A": "a", "Waltz B": "b"}, {"Copy of B": "b"})

    def test_a_recorded_title_is_not_read_again(self):
        a = _Table([_e("Waltz A"), _e("Waltz B")])
        win = self._win(a, _Table([_e("Waltz B")]))
        win.library.cache = self.cache
        self.assertEqual(win._clean_deck_against_others(a), 1)
        self.assertEqual(self.cache.hashed, [])

    def test_a_copy_never_read_is_hashed_off_the_gui_thread(self):
        a = _Table([_e("Waltz A"), _e("Copy of B")])
        win = self._win(a, _Table([_e("Waltz B")]))
        win.library.cache = self.cache
        self.assertEqual(win._clean_deck_against_others(a), 1)
        self.assertEqual(a.cleared, [1])
        self.assertEqual(self.cache.hashed, [("Copy of B", False)])

    def test_a_file_that_cannot_be_read_does_not_stop_the_clean(self):
        a = _Table([_e("Broken"), _e("Copy of B")])
        win = self._win(a, _Table([_e("Waltz B")]))
        win.library.cache = self.cache
        read = self.cache.fingerprint

        def fingerprint(path):
            if Path(path).stem == "Broken":
                raise ValueError("no such format")
            return read(path)
        self.cache.fingerprint = fingerprint
        self.assertEqual(win._clean_deck_against_others(a), 1)
        self.assertEqual(a.cleared, [1])

    def test_the_wishlist_clean_reads_the_same_way(self):
        wish = _Table([_e("Waltz A"), _e("Copy of B")])
        wish.flat_mode = True
        wish.remove_rows = mock.Mock()
        self.enterContext(mock.patch("gui.window.main_wish.show_toast"))
        win = self._win(_Table([_e("Waltz B")]))
        win.library.cache = self.cache
        self.assertEqual(win._clean_wishlist_against_playlists(wish), 1)
        wish.remove_rows.assert_called_once_with([1])
        self.assertEqual(self.cache.hashed, [("Copy of B", False)])


class MenuLabelTest(unittest.TestCase):
    """The action names how many playlists it will measure this deck against,
    and that number decides the grammar."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                             tempfile.mkdtemp(prefix="dp_dedup_"))
        from gui.table.table_menu import clean_deck_label
        cls.label = staticmethod(clean_deck_label)

    def test_a_single_other_playlist_is_not_counted(self):
        self.assertEqual(self.label(1),
                         "🧹  Remove titles the other playlist has")

    def test_more_than_one_is_counted_and_plural(self):
        self.assertEqual(self.label(3),
                         "🧹  Remove titles the other 3 playlists have")

    def test_seven_others_is_the_eight_deck_view(self):
        self.assertIn("other 7 playlists have", self.label(7))


if __name__ == "__main__":
    unittest.main(verbosity=2)
