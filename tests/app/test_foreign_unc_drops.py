#!/usr/bin/env python3
"""A UNC line in someone else's dropped .m3u is never opened.

Run:  .venv/Scripts/python.exe -m unittest tests.app.test_foreign_unc_drops -v

`playlist_entries` skips a foreign network line ("no SMB session for it"),
but three other drop paths did not: 🧭 Fix paths stat-ed every line, and the
print and the music-speed check built an external entry, whose tag reader
opened the file. Each of those starts an SMB session with the user's login.
Full review 2026-11-11 #1.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_unc_drops_"))

from PySide6.QtWidgets import QApplication

from gui import analysis_workers, common
from gui.window import main_restore
from gui.window.main_paths import PathFixMixin
from planner.music import paths
from planner.music.library import MusicLibrary
from shared import ask

app = QApplication.instance() or QApplication(sys.argv)

FOREIGN = r"\\evil-host\share\x.mp3"


class EntryForTest(unittest.TestCase):

    def setUp(self):
        paths.set_own_shares({})
        self.addCleanup(paths.set_own_shares, {})
        self.lib = MusicLibrary()

    def test_a_foreign_share_builds_no_external_entry(self):
        with mock.patch.object(MusicLibrary, "make_external_entry") as built:
            self.assertIsNone(self.lib.entry_for(FOREIGN, cache=object()))
        built.assert_not_called()

    def test_the_users_own_share_still_does(self):
        paths.set_own_shares({"library_dir": r"\\nas\music"})
        with mock.patch.object(MusicLibrary, "make_external_entry",
                               return_value="entry") as built:
            self.assertEqual(self.lib.entry_for(r"\\nas\music\x.mp3", cache=object()),
                             "entry")
        built.assert_called_once()


class _Host(PathFixMixin):
    def __init__(self, tracks):
        self._tracks = tracks

    def _remap_index(self):
        return None, None, paths.PathRemapper([])

    def _m3u_track_paths(self, m3u):
        return self._tracks


class CheckDroppedPathsTest(unittest.TestCase):

    def setUp(self):
        paths.set_own_shares({})
        self.addCleanup(paths.set_own_shares, {})

    def test_a_foreign_line_is_unresolved_without_being_touched(self):
        host = _Host([Path(FOREIGN)])
        real_exists = Path.exists

        def exists(p, *a, **kw):
            if str(p).startswith("\\\\"):
                raise AssertionError(f"stat on a foreign share: {p}")
            return real_exists(p, *a, **kw)

        with mock.patch.object(Path, "exists", exists):
            _, summary = host._check_dropped_paths([Path("list.m3u")])
        self.assertEqual(summary["unresolved"], 1)
        self.assertEqual(summary["valid"], 0)


def _no_network_stat(case):
    """Any look at a network path from here on fails the test."""
    real_stat = os.stat

    def stat(p, *a, **kw):
        if str(p).startswith(("\\\\", "//")):
            raise AssertionError(f"stat on a network share: {p}")
        return real_stat(p, *a, **kw)

    def looked(p, *_a, **_kw):
        return stat(p) is not None

    for name in ("exists", "is_file"):
        patcher = mock.patch.object(Path, name, looked)
        patcher.start()
        case.addCleanup(patcher.stop)


@unittest.skipUnless(sys.platform == "win32", "Explorer and UNC paths are Windows-only")
class OpenAndRevealTest(unittest.TestCase):
    """Review 2026-12-22 F1: a double-click or 📂 on a missing title of
    someone else's playlist asked its host for the file."""

    def setUp(self):
        paths.set_own_shares({"library_dir": r"\\nas\music"})
        self.addCleanup(paths.set_own_shares, {})
        self.warned = []
        self.shown = []
        for owner, name, spy in (
                (ask, "warn", lambda _parent, _title, text: self.warned.append(text)),
                (os, "startfile", self.shown.append),
                (common, "_select_in_explorer_shell",
                 lambda path: self.shown.append(str(path)) or True)):
            patcher = mock.patch.object(owner, name, spy)
            patcher.start()
            self.addCleanup(patcher.stop)

    # ===== Acceptance criteria =====
    def test_a_title_on_a_foreign_share_is_neither_opened_nor_looked_up(self):
        _no_network_stat(self)
        common.open_in_default_player(Path(FOREIGN))
        common.reveal_in_explorer(FOREIGN)
        self.assertEqual(self.shown, [])
        self.assertEqual(len(self.warned), 2)

    def test_a_title_on_the_users_own_share_is_opened_and_shown(self):
        own = Path(r"\\nas\music\x.mp3")
        with mock.patch.object(Path, "exists", return_value=True), \
                mock.patch.object(Path, "is_file", return_value=True):
            common.open_in_default_player(own)
            common.reveal_in_explorer(own)
        self.assertEqual(self.shown, [str(own), str(own)])
        self.assertEqual(self.warned, [])

    # ===== Core behavior =====
    def test_a_file_the_user_named_is_shown_wherever_it_lies(self):
        """The playlist file of a deck and a printed PDF: the user picked
        that folder, a share outside ⚙ Settings ▸ Paths included."""
        saved = Path(r"\\office\lists\Finale.m3u")
        with mock.patch.object(Path, "exists", return_value=True):
            common.reveal_own_file(saved)
            common.open_with_default_app(saved)
        self.assertEqual(self.shown, [str(saved), str(saved)])


class LostTracksHintTest(unittest.TestCase):

    def setUp(self):
        paths.set_own_shares({"library_dir": r"\\nas\music"})
        self.addCleanup(paths.set_own_shares, {})

    def test_a_foreign_share_is_not_asked_whether_it_is_there(self):
        _no_network_stat(self)
        message = main_restore._lost_tracks_message({FOREIGN: 1})
        self.assertNotIn("plugged in", message)

    @unittest.skipUnless(sys.platform == "win32", "only Windows opens a share by such a path")
    def test_the_users_own_share_that_is_off_is_named(self):
        with mock.patch.object(Path, "exists", return_value=False):
            message = main_restore._lost_tracks_message({r"\\nas\music\x.mp3": 1})
        self.assertIn("plugged in", message)


class MeasuringTest(unittest.TestCase):

    def setUp(self):
        paths.set_own_shares({})
        self.addCleanup(paths.set_own_shares, {})
        _no_network_stat(self)

    def test_a_pass_counts_a_foreign_title_as_not_there(self):
        worker = analysis_workers.LibraryPass(mock.Mock(), [])
        self.assertEqual(worker._failure(Path(FOREIGN)),
                         (False, "not on disk any more"))

    def test_the_audio_analysis_counts_it_as_not_there(self):
        class Cache:
            def analyze_entries(self, _entries, on_error, **_kw):
                on_error(Path(FOREIGN), OSError("gone"))
                return 0, 1, False

        reports = []
        worker = analysis_workers.AudioAnalyzer(Cache(), [mock.Mock()])
        worker.report.connect(reports.append)
        worker._run_analysis()
        self.assertEqual((reports[0]["errors"], reports[0]["skipped"]), (0, 1))


if __name__ == "__main__":
    unittest.main()
