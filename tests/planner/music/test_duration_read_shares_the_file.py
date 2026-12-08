#!/usr/bin/env python3
"""⏱ Reading a track's length never stops the file from being deleted.

Run:  py -m unittest tests.planner.music.test_duration_read_shares_the_file -v

The cartwall reads its samples' lengths on a background worker. A plain open
on Windows refuses a delete for as long as it is held, so a user deleting or
replacing a sample while its header was read got "file in use" (and the
cartwall tests flaked on it).
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import mutagen.mp3

import planner.music.parsing as parsing
from tests.fuzz_support import MP3_FRAME


class DurationReadSharesTheFileTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.mkdtemp(prefix="dp_dur_share_")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        self.path = Path(folder) / "jingle.mp3"
        self.path.write_bytes(MP3_FRAME * 60)     # untagged, about 1.6 s

    # ===== Acceptance criteria =====

    def test_the_file_can_be_deleted_while_its_header_is_read(self):
        outcome = []
        real_score = mutagen.mp3.MP3.score

        def score_and_delete(filename, fileobj, header):
            # mutagen holds its handle while it scores the formats
            try:
                os.remove(self.path)
                outcome.append("deleted")
            except OSError as exc:
                outcome.append(type(exc).__name__)
            return real_score(filename, fileobj, header)

        with mock.patch.object(mutagen.mp3.MP3, "score",
                               staticmethod(score_and_delete)):
            parsing.read_duration(self.path)
        self.assertEqual(outcome, ["deleted"])
        self.assertFalse(self.path.exists())

    # ===== Core behavior =====

    def test_an_untagged_mp3_still_gets_its_length(self):
        self.assertEqual(parsing.read_duration(self.path), 2)

    def test_the_format_is_still_told_the_file_name(self):
        names = []
        real_score = mutagen.mp3.MP3.score

        def spy(filename, fileobj, header):
            names.append(filename)
            return real_score(filename, fileobj, header)

        with mock.patch.object(mutagen.mp3.MP3, "score", staticmethod(spy)):
            parsing.read_duration(self.path)
        self.assertEqual(names, [str(self.path)])

    # ===== Coverage and null checks =====

    def test_a_missing_file_has_no_length(self):
        self.assertEqual(parsing.read_duration(self.path.with_name("gone.mp3")), 0)


if __name__ == "__main__":
    unittest.main()
