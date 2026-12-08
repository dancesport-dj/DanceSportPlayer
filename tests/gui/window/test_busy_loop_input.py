#!/usr/bin/env python3
"""A deck switch clicked while an import or a generate runs cannot redirect it.

Run:  py -m unittest tests.gui.window.test_busy_loop_input -v

The import and the generate run on the GUI thread and repaint with
processEvents(). Their "please wait" dialog only blocks the window once it
shows, 250 ms in; until then a queued click reached the window, and a click
on another deck made THAT deck the target halfway through: the list landed
in the deck the user had just clicked, not the one the work was started for.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_busy_input_"))

from PySide6.QtCore import QEventLoop
from PySide6.QtWidgets import QApplication

from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from tests.qt_test_support import reap_widget, stub_window_startup


class _QueuedClick:
    """processEvents as Qt runs it: a click waiting in the queue is delivered
    unless the call excludes user input."""

    def __init__(self, click):
        self._click = click
        self.delivered = 0

    def __call__(self, flags=QEventLoop.ProcessEventsFlag.AllEvents, *_a):
        if flags & QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents:
            return
        if self.delivered == 0:
            self.delivered += 1
            self._click()


class BusyLoopInputTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_busy_input_lib_"))
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        lib = self.win.library.lib = MusicLibrary()
        self.lib = lib
        for name, dance in (("Havana (CC 31).mp3", "CC"),
                            ("Senorita (SB 50).mp3", "SA")):
            f = self.dir / name
            f.write_bytes(b"\0" * 16)
            lib.entries.append(
                MusicEntry(path=f, title=f.stem, dance=dance, bpm=50, duration=180))
        self.win._show_import_remap_report = lambda reports: None
        self.deck_a = self.win._deckset.tableA
        self.deck_b = self.win._deckset.tableB
        self.win.set_active_table(self.deck_a)

    def _switch_to_b(self):
        self.win.set_active_table(self.deck_b)

    def _rows(self, table):
        return len(table.row_meta.entries())

    # ===== Acceptance criteria =====

    def test_an_import_lands_in_the_deck_it_was_started_for(self):
        from gui.window import main_import
        m3u = self.dir / "list.m3u"
        m3u.write_text("#EXTM3U\n" + "\n".join(
            str(e.path) for e in self.lib.entries) + "\n",
            encoding="utf-8")
        pump = _QueuedClick(self._switch_to_b)
        with mock.patch.object(main_import.QApplication, "processEvents", pump):
            self.win._import_playlist_path(str(m3u))
        self.assertEqual(pump.delivered, 0, "a click switched the deck mid-import")
        self.assertGreater(self._rows(self.deck_a), 0)
        self.assertEqual(self._rows(self.deck_b), 0)

    def test_a_theme_generate_lands_in_the_deck_it_was_started_for(self):
        from gui.window import main_generate
        entries = list(self.lib.entries)
        pump = _QueuedClick(self._switch_to_b)
        with mock.patch.object(self.win.cfg, "get_theme_config",
                               return_value=("80s", "80s", 2)), \
                mock.patch.object(main_generate.PlaylistSuggester, "suggest_theme",
                                  return_value=entries), \
                mock.patch.object(main_generate.QApplication, "processEvents", pump):
            self.win._generate_theme()
        self.assertEqual(pump.delivered, 0, "a click switched the deck mid-generate")
        self.assertGreater(self._rows(self.deck_a), 0)
        self.assertEqual(self._rows(self.deck_b), 0)

    # ===== Core behavior =====

    def test_the_music_check_keeps_its_cancel_once_its_dialog_shows(self):
        """The check has a Cancel button, so input may only be held back until
        its (application-modal) dialog is up and blocks the window itself."""
        from gui.window import main_music
        calls = []

        def pump(flags=QEventLoop.ProcessEventsFlag.AllEvents, *_a):
            calls.append(bool(flags & QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents))

        shown = {"visible": False}

        def compute(progress_cb):
            progress_cb(1, 3, "a")
            shown["visible"] = True
            progress_cb(2, 3, "b")
            return [], 0, 0, None, False

        with mock.patch.object(self.win, "_compute_music_suspects", compute), \
                mock.patch.object(main_music.BusyDialog, "isVisible",
                                  lambda _self: shown["visible"]), \
                mock.patch.object(main_music.QApplication, "processEvents", pump):
            self.win._music_suspects_with_progress()
        self.assertEqual(calls, [True, False])


if __name__ == "__main__":
    unittest.main(verbosity=2)
