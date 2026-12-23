#!/usr/bin/env python3
"""Saving a deck keeps the titles whose file cannot be reached now.

Run:  py -m unittest tests.gui.window.test_save_unreachable_titles -v

Review 2026-12-22 WB3: every save turned the deck's paths back into titles the
way a session restore does, and that drops a path whose file is gone. With the
stick or the network drive off, a grid was written with "(no song found)" and a
flat list without the line, "Saved" was reported, and over the original .m3u
the path was lost for good.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_save_unreachable_"))

from gui.table.table_load import HeatGrid
from planner.models import MusicEntry, RoundConfig
from planner.music.audio_cache import AudioCache
from planner.music.library import MusicLibrary
from shared import ask
from tests.gui.save_all_support import EverythingToThePlaylistFolder
from tests.qt_test_support import qapp, reap_widget, stub_window_startup


class SaveUnreachableTitlesTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.win.library.lib = MusicLibrary()
        self.dir = Path(tempfile.mkdtemp(prefix="dp_save_unreachable_files_"))
        self.gone = self.dir / "stick" / "gone_sw.mp3"
        for target in ("planner.playlist.m3u.OUTPUT_DIR", "gui.window.main_export.OUTPUT_DIR"):
            patcher = mock.patch(target, self.dir / "out")
            patcher.start()
            self.addCleanup(patcher.stop)

    # ===== Helpers =====

    def _grid_deck(self):
        """A grid whose one title is on a stick that is not plugged in."""
        entry = MusicEntry(path=self.gone, title="Gone", dance="SW")
        self.win._deckset.table.load(
            {"Final": [[entry]]}, ["SW"], [RoundConfig(name="Final", heats=1, tier="final")],
            "D", play_cb=None, suggester=None, use_timbre=False, style="Standard",
            grid=HeatGrid(dynamic=True, capacity=[1]))

    def _flat_deck(self):
        entry = MusicEntry(path=self.gone, title="Gone", dance="SW")
        self.win._deckset.table.load_player_list([entry], "Evening", play_cb=None)

    def _theme_deck(self):
        win = self.win
        win.mode, win.theme_label = "Theme", "Movie night"
        win._deckset.table.load_theme([MusicEntry(path=self.gone, title="Gone", dance="SW")],
                                      win.theme_label, play_cb=None, suggester=None)

    def _save_as(self) -> str:
        out = self.dir / "chosen.m3u"
        with mock.patch.object(ask, "save_file", return_value=str(out)):
            self.win._on_table_save_requested(self.win._deckset.table)
        return out.read_text(encoding="utf-8")

    def _saved_to_folder(self) -> str:
        [out] = (self.dir / "out").glob("*.m3u")
        return out.read_text(encoding="utf-8")

    def _save_all(self) -> str:
        with mock.patch("gui.window.main_export.SaveAllDialog",
                        EverythingToThePlaylistFolder), \
                mock.patch.object(self.win, "_report_save_all"):
            self.win._save_all_playlists()
        return self._saved_to_folder()

    # ===== Acceptance criteria =====

    def test_save_as_keeps_the_path_in_a_grid(self):
        self._grid_deck()
        text = self._save_as()
        self.assertIn(str(self.gone), text)
        self.assertNotIn("no song found", text)

    def test_save_as_keeps_the_line_of_a_theme_list(self):
        self._theme_deck()
        self.assertIn(str(self.gone), self._save_as())

    def test_the_panel_save_keeps_the_path_in_a_grid(self):
        self._grid_deck()
        self.win._save_m3u()
        self.assertIn(str(self.gone), self._saved_to_folder())

    def test_the_panel_save_keeps_the_line_of_a_flat_list(self):
        self._flat_deck()
        self.win._save_m3u()
        self.assertIn(str(self.gone), self._saved_to_folder())

    def test_save_all_keeps_the_path_in_a_grid(self):
        self._grid_deck()
        self.assertIn(str(self.gone), self._save_all())

    def test_save_all_keeps_the_line_of_a_flat_list(self):
        self._flat_deck()
        self.assertIn(str(self.gone), self._save_all())

    # ===== Core behavior =====

    def test_the_usb_export_names_the_title_as_missing(self):
        """The bundle writer counts what it could not copy, so it needs the line."""
        for load in (self._grid_deck, self._flat_deck):
            with self.subTest(load.__name__):
                load()
                jobs, skipped = self.win._bundle_jobs_for_decks([self.win._deckset.table])
                self.assertEqual(skipped, [])
                [(_title, write)] = jobs
                out = write(self.dir / "bundle.m3u")
                self.assertIn(str(self.gone), out.read_text(encoding="utf-8"))

    def test_a_title_found_in_a_search_folder_is_saved_from_there(self):
        """A restore's search for a moved file still applies to a save."""
        found = self.dir / "library" / self.gone.name
        found.parent.mkdir()
        found.write_bytes(b"x")
        self._grid_deck()
        self.win.library.cache = AudioCache()
        with mock.patch("gui.window.main_restore.resolve_file", return_value=found):
            text = self._save_as()
        self.assertIn(str(found), text)
        self.assertNotIn(str(self.gone), text)


if __name__ == "__main__":
    unittest.main()
