"""A file dropped in from outside whose cached analysis cannot be read.

Run:  py -m unittest tests.planner.music.test_external_features_failure -v

make_external_entry attaches the cached audio features if there are any. A
failure there (a locked database, a file that cannot be read for its hash)
must not stop the drop: the title arrives without ≈ similarity. It also left
no trace, so a ≈ that stayed blank after the analysis had run could not be
explained from session.log (review 2026-12-01).
"""
import sqlite3
import unittest
from pathlib import Path
from unittest import mock

from planner.models import MusicEntry
from planner.music.library import MusicLibrary

OUTSIDE = Path(r"C:\old copy\tanzcds\standardcd\007 LW Stuck On You (LW 29).mp3")


class _LockedCache:
    """An AudioCache whose features read fails."""

    def recorded_fingerprint(self, path):
        return None

    def get(self, path, hash_if_missing=False):
        raise sqlite3.OperationalError("database is locked")


class ExternalFeaturesFailureTest(unittest.TestCase):

    def external(self) -> MusicEntry:
        lib = MusicLibrary()
        fresh = MusicEntry(path=OUTSIDE, title="Stuck On You", dance="LW", bpm=29)
        with mock.patch.object(lib, "_make_entry", return_value=fresh):
            return lib.make_external_entry(OUTSIDE, _LockedCache())

    # ===== Acceptance criteria =====
    def test_the_failure_is_logged_with_the_file_and_the_reason(self):
        with self.assertLogs("dancesport.library", "WARNING") as logs:
            self.external()
        self.assertIn(str(OUTSIDE), logs.output[0])
        self.assertIn("database is locked", logs.output[0])

    # ===== Core behavior =====
    def test_the_title_still_arrives_without_features(self):
        with self.assertLogs("dancesport.library", "WARNING"):
            entry = self.external()
        self.assertEqual(entry.title, "Stuck On You")
        self.assertIsNone(entry.features)


if __name__ == "__main__":
    unittest.main(verbosity=2)
