#!/usr/bin/env python3
"""🩹 A row the whole-repo scan reuses heals like a row of the folder scan.

Run:  py -m unittest tests.planner.music.test_global_cache_heal -v

The folder scan brings every cached row up to date on a hit (`heal_cached`):
title, comment markers, album, Christmas flag and more. A file the whole-repo
scan reused straight from `GlobalScanCache` only had its bpm and length healed,
so its stale title and unread markers stayed for good.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_gheal_state_"))

import planner.music.library as plib
import planner.music.library_scan as library_scan
from planner.music.audio_cache import AudioCache
from planner.music.library import MusicLibrary
from planner.music.scan_caches import GlobalScanCache
from tests.db_support import use_scratch_db


class GlobalCacheHealTest(unittest.TestCase):

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_gheal_"))
        # The scan writes cache rows: keep them out of the real DB.
        use_scratch_db(self, self.root / "scratch.db")
        self.song = self.root / "Rumba" / "Besame Mucho.mp3"
        self.song.parent.mkdir(parents=True)
        self.song.write_bytes(b"not really an mp3")

    def _scan(self, comment="DJ: floor filler"):
        lib = MusicLibrary()
        with mock.patch.object(library_scan, "read_duration", return_value=185), \
                mock.patch.object(plib, "read_tags_once", return_value=(None, 185)), \
                mock.patch.object(library_scan, "get_comment_tag", return_value=comment):
            lib.scan(AudioCache(), music_dir=self.root, skip_special=False, learn=False,
                     analyze=False, interactive=False, global_cache=GlobalScanCache())
        return lib.entries[0]

    def _row(self, cache: GlobalScanCache) -> dict:
        row = cache.get(self.song)
        assert row is not None
        return row

    def _age_row(self, **old):
        cache = GlobalScanCache()
        cache.put(self.song, {**self._row(cache), **old})
        cache.save()

    # ===== Acceptance criteria =====

    def test_a_reused_row_gets_its_title_healed(self):
        self._scan()
        self._age_row(title="Besame Mucho [stale]")
        entry = self._scan()
        self.assertEqual(entry.title, plib.title_for(self.song.stem, None))
        self.assertEqual(self._row(GlobalScanCache())["title"], entry.title)

    def test_a_reused_row_without_markers_reads_them_once(self):
        self._scan()
        self._age_row(comment_tags=None)
        entry = self._scan()
        self.assertIsNotNone(entry.comment_tags)
        self.assertIsNotNone(self._row(GlobalScanCache())["comment_tags"])

    # ===== Core behavior =====

    def test_a_healed_row_is_neither_read_nor_written_again(self):
        self._scan()
        self._scan()
        calls = mock.Mock()
        lib = MusicLibrary()
        with mock.patch.object(library_scan, "read_duration", calls.duration),                 mock.patch.object(plib, "read_tags_once", calls.tags_once),                 mock.patch.object(library_scan, "get_comment_tag", calls.comment),                 mock.patch.object(library_scan, "get_title_artist_tags", calls.album),                 mock.patch.object(GlobalScanCache, "put", calls.put):
            lib.scan(AudioCache(), music_dir=self.root, skip_special=False, learn=False,
                     analyze=False, interactive=False, global_cache=GlobalScanCache())
        self.assertEqual(len(lib.entries), 1)
        self.assertEqual(calls.mock_calls, [])

    def test_a_row_stale_in_many_fields_is_read_once_and_written_once(self):
        """Review appendix A: each healed field wrote the row again, and the
        markers and the comment text each opened the COMM frame."""
        self._scan()
        self._age_row(title="Besame Mucho [stale]", comment_tags=None,
                      tag_comment=None, tag_album=None)
        calls = mock.Mock()
        calls.comment.return_value = "DJ: floor filler"
        calls.album.return_value = (None, None, "Album")
        real_put = GlobalScanCache.put
        lib = MusicLibrary()
        with mock.patch.object(library_scan, "read_duration", return_value=185), \
                mock.patch.object(plib, "read_tags_once", return_value=(None, 185)), \
                mock.patch.object(library_scan, "get_comment_tag", calls.comment), \
                mock.patch.object(library_scan, "get_title_artist_tags", calls.album), \
                mock.patch.object(GlobalScanCache, "put", autospec=True,
                                  side_effect=real_put) as put:
            lib.scan(AudioCache(), music_dir=self.root, skip_special=False, learn=False,
                     analyze=False, interactive=False, global_cache=GlobalScanCache())
        self.assertEqual(calls.comment.call_count, 1)
        self.assertEqual(put.call_count, 1)
        row = self._row(GlobalScanCache())
        self.assertEqual(row["tag_comment"], "DJ: floor filler")
        self.assertEqual(row["tag_album"], "Album")
        self.assertEqual(row["title"], plib.title_for(self.song.stem, None))

    def test_a_file_retagged_during_the_heal_is_read_again_next_time(self):
        """Review R5: the healed row took the mtime after the heal's tag reads,
        so a re-tag in between left a row that looked fresh."""
        self._scan()
        self._age_row(comment_tags=None)
        before = self.song.stat().st_mtime

        def retag_while_reading(_path):
            os.utime(self.song, (before + 100, before + 100))
            return "DJ: floor filler"

        with mock.patch.object(library_scan, "get_comment_tag", side_effect=retag_while_reading):
            lib = MusicLibrary()
            with mock.patch.object(library_scan, "read_duration", return_value=185), \
                    mock.patch.object(plib, "read_tags_once", return_value=(None, 185)):
                lib.scan(AudioCache(), music_dir=self.root, skip_special=False, learn=False,
                         analyze=False, interactive=False, global_cache=GlobalScanCache())
        self.assertIsNone(GlobalScanCache().get(self.song))

    def test_the_folder_dance_still_reaches_a_reused_row(self):
        self._scan()
        self.assertEqual(self._scan().dance, "RB")


if __name__ == "__main__":
    unittest.main(verbosity=2)
