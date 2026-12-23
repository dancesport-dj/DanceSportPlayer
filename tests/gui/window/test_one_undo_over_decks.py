#!/usr/bin/env python3
"""↶ One Ctrl+Z takes back a change that ran over several decks.

Run:  py -m unittest tests.gui.window.test_one_undo_over_decks -v

Check Music's 🗑 and ↺ and 🧭 Fix paths change every deck that holds the
title. Each deck reported its change on its own, so there was one undo step
per deck and "Ctrl+Z undoes" brought back only the last one.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_oneundo_"))

from planner.models import MusicEntry, RoundConfig
from planner.music.audio_cache import AudioCache
from planner.music.library import MusicLibrary
from tests.qt_test_support import qapp, reap_widget, stub_window_startup

TMP = Path(tempfile.mkdtemp(prefix="dp_oneundo_files_"))
REFERENCE = TMP / "reference"
OTHER = TMP / "other"


def _file(root: Path, name: str) -> Path:
    path = root / "music" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    return path


def _entry(path: Path) -> MusicEntry:
    return MusicEntry(path=path, title=path.stem, dance="CC", duration=100)


class OneUndoOverDecksTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.win._settings["reference_path"] = str(REFERENCE)
        self.title = _entry(_file(OTHER, "title.mp3"))
        self.win.library.lib = MusicLibrary()
        self.win.library.lib.entries = [self.title]

    def _fill(self, entry: MusicEntry):
        """The same title in two decks and in a wishlist."""
        for table in self.win._deckset.decks[:2]:
            table.load({"Final": [[entry]]}, ["CC"],
                       [RoundConfig(name="Final", heats=1, tier="final")], "S",
                       play_cb=None, suggester=None, use_timbre=False, style="Latin")
        self.win._deckset.wishlists[0].load_wishlist([entry], None, None)
        self.win._autosave_playlist()

    def _assert_one_step(self, change):
        before = self.win.undo_timeline.current
        change()
        self.assertFalse(self.win.undo_timeline.current is before, "nothing changed")
        self.assertTrue(self.win.undo_timeline.next_undo() is before, "more than one step")

    # ===== Acceptance criteria =====

    def test_removing_a_title_from_every_deck(self):
        self._fill(self.title)
        self._assert_one_step(
            lambda: self.assertEqual(self.win._remove_track_everywhere(self.title.path), 2))

    def test_replacing_a_title_in_every_deck(self):
        self._fill(self.title)
        other = _entry(_file(OTHER, "other.mp3"))
        self._assert_one_step(
            lambda: self.assertEqual(
                self.win._replace_track_everywhere(self.title.path, other), 2))

    def test_repairing_broken_paths(self):
        self._fill(_entry(TMP / "gone" / "title.mp3"))
        self._assert_one_step(self.win._run_deck_path_fix)

    def test_moving_titles_onto_the_reference_path(self):
        _file(REFERENCE, "title.mp3")
        self._fill(self.title)
        self._assert_one_step(
            lambda: self.assertGreater(self.win._swap_decks_to_reference(), 1))

    def test_an_undo_with_the_drive_off_brings_every_title_back(self):
        """Followup F9: a title outside the library, its stick pulled, was
        dropped from every deck by the first Ctrl+Z."""
        stays = _entry(TMP / "stick" / "stays (CC 30).mp3")
        removed = _entry(TMP / "stick" / "removed (CC 30).mp3")
        self.win.library.cache = AudioCache()
        deck = self.win._deckset.decks[0]
        deck.load({"Final": [[stays], [removed]]}, ["CC"],
                  [RoundConfig(name="Final", heats=2, tier="final")], "S",
                  play_cb=None, suggester=None, use_timbre=False, style="Latin")
        self.win._autosave_playlist()
        self.win._remove_track_everywhere(removed.path)
        self.win._undo()
        self.assertEqual([e.path for e in deck.row_meta.entries()],
                         [stays.path, removed.path])

    # ===== Core behavior =====

    def test_a_title_in_no_deck_makes_no_step(self):
        self._fill(self.title)
        before = self.win.undo_timeline.current
        self.assertEqual(self.win._remove_track_everywhere("nowhere.mp3"), 0)
        self.assertTrue(self.win.undo_timeline.current is before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
