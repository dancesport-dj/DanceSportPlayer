"""Which dropped titles still need a Chromaprint.

Run:  py -m unittest tests.gui.table.test_unprimed_lookup -v

Review (low perf): `_unprimed` kept the to-do list as a list, so a title held
twice was looked up in it per entry; it now keeps a set beside it. The
follow-up review (W3) found that reading the record's keys once counted an
empty or cut-off Chromaprint blob as present, so a broken title was never
fingerprinted again. The check runs against a real store.
"""
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

from gui.table.table_dupes import TableDupesMixin
from planner.music import audio_cache
from planner.music.db import db
from tests.db_support import use_scratch_db


class _Bar:
    def tick(self, _done, _total):
        return True


class UnprimedLookupTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_unprimed_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        self.cache = audio_cache.AudioCache()
        self.host = SimpleNamespace(cache=self.cache)

    def song(self, name):
        path = self.dir / f"{name}.mp3"
        path.write_bytes(name.encode() * 5000)
        return path

    def put_blob(self, path, blob):
        db().execute("INSERT OR REPLACE INTO chroma_fps (fp, words, duration) "
                     "VALUES (?,?,?)", (self.cache.fingerprint(path), blob, 200.0))

    def unprimed(self, *paths):
        entries = [SimpleNamespace(path=p) for p in paths]
        return TableDupesMixin._unprimed(self.host, entries, _Bar())

    # ===== Acceptance criteria =====

    def test_a_title_with_a_cut_off_chromaprint_is_fingerprinted_again(self):
        broken = self.song("broken")
        self.put_blob(broken, b"\x01\x02\x03\x04\x05")
        self.assertEqual(self.unprimed(broken), [broken])

    def test_a_title_with_an_empty_chromaprint_is_fingerprinted_again(self):
        empty = self.song("empty")
        self.put_blob(empty, b"")
        self.assertEqual(self.unprimed(empty), [empty])

    # ===== Core behavior =====

    def test_only_titles_without_a_good_chromaprint_are_left_and_each_once(self):
        good, new = self.song("good"), self.song("new")
        self.cache.put_chroma(good, np.array([1, 2, 3], dtype=np.uint32), 200.0)
        self.assertEqual(self.unprimed(good, new, new), [new])

    def test_the_record_is_read_once_not_per_title(self):
        """W3 follow-up: the broken-blob filter sits in chroma_keys, so the
        check reads the keys once again instead of a get_chroma per title."""
        songs = [self.song(f"s{i}") for i in range(3)]
        with mock.patch.object(self.cache, "get_chroma", side_effect=AssertionError), \
                mock.patch.object(self.cache, "chroma_keys",
                                  wraps=self.cache.chroma_keys) as keys:
            self.assertEqual(self.unprimed(*songs), songs)
        keys.assert_called_once_with()

    # ===== Coverage and null checks =====

    def test_an_entry_without_a_path_is_skipped(self):
        self.assertEqual(TableDupesMixin._unprimed(
            self.host, [SimpleNamespace(path=None)], _Bar()), [])


if __name__ == "__main__":
    unittest.main()
