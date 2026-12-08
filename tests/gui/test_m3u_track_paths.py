#!/usr/bin/env python3
"""The window's .m3u reader names the files the list names.

Run:  py -m unittest tests.gui.test_m3u_track_paths -v

`m3u_track_paths` feeds the reference-base cleanup, the duplicate check, the
music check and the path fix. It split at every character `str.splitlines()`
treats as a line end (U+2028 in a title made a bogus track), kept the quotes
around a path and read a file:/// line as a relative name. A file:/// tournament
list then named only missing files, and the cleanup counted the reference
tracks it plays as unused.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from gui.window.main_dupes import m3u_track_paths
from gui.workers import ReferenceCleanWorker


class _PathCache:
    """No fingerprints: the cleanup keys every track by its path."""

    def fingerprint(self, path):
        return None


class M3uTrackPathsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.music = self.dir / "Mus ik"
        self.music.mkdir()
        self.a = self.music / "Wal tz (SW 29).mp3"
        self.b = self.music / "Tango (TG 32).mp3"
        url = self.music.as_uri()          # file:///C:/.../Mus%20ik
        self.tour = self.dir / "Turnier.m3u"
        self.tour.write_text(
            "#EXTM3U\n"
            "#EXTINF:120,Waltz\u2028Part two\n"
            f"{url}/Wal%20tz%20(SW%2029).mp3\n"
            "#EXTINF:120,Tango\n"
            f'"{self.b}"\n',
            encoding="utf-8")

    # ===== Acceptance criteria =====

    def test_a_file_url_list_names_its_files(self):
        self.assertEqual(m3u_track_paths(self.tour), [self.a, self.b])

    def test_the_cleanup_sees_the_tournament_tracks_as_used(self):
        ref = self.dir / "Referenz.m3u"
        ref.write_text(f"#EXTM3U\n{self.a}\n{self.b}\n", encoding="utf-8")
        worker = ReferenceCleanWorker(ref, [self.tour], _PathCache(), m3u_track_paths)
        done, failed = [], []
        worker.done.connect(done.append)
        worker.failed.connect(failed.append)
        worker.run()
        self.assertEqual(failed, [])
        self.assertEqual([p for p, _t in done[0]["removed"]], [self.a, self.b])
        self.assertEqual(done[0]["kept_blocks"], [])

    # ===== Core behavior =====

    def test_a_file_url_reference_is_matched_too(self):
        """The reference side has a reader of its own (it keeps each track's
        lines for the export): a file:/// reference named only missing files."""
        ref = self.dir / "Referenz.m3u"
        ref.write_text(self.tour.read_text(encoding="utf-8"), encoding="utf-8")
        tour = self.dir / "Plain.m3u"
        tour.write_text(f"{self.a}\n{self.b}\n", encoding="utf-8")
        worker = ReferenceCleanWorker(ref, [tour], _PathCache(), m3u_track_paths)
        done = []
        worker.done.connect(done.append)
        worker.run()
        self.assertEqual([p for p, _t in done[0]["removed"]], [self.a, self.b])
        self.assertEqual(done[0]["ref_total"], 2)

    def test_a_relative_line_is_taken_from_the_list_folder(self):
        m3u = self.dir / "bundle.m3u"
        m3u.write_text("#EXTM3U\n0_0_1 - Waltz.mp3\n", encoding="utf-8")
        self.assertEqual(m3u_track_paths(m3u), [self.dir / "0_0_1 - Waltz.mp3"])

    # ===== Coverage and null checks =====

    def test_a_missing_file_reads_as_empty(self):
        self.assertEqual(m3u_track_paths(self.dir / "gone.m3u"), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
