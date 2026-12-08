#!/usr/bin/env python3
"""Re-reading ONE file's ID3 tags without a restart (MusicLibrary.rescan_tags).

Run:  py -m unittest tests.planner.test_rescan_tags -v

The scan cache is content-addressed, so a track edited in mp3tag is re-read on
the next startup all by itself. Editing it while the app runs is the gap this
closes: the 🏷 context-menu action drops the cached row, reads the tags again
and writes the result onto the entry the deck rows already hold — replacing the
object would leave every row pointing at the stale one.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_rescan_"))

import planner.music.db as pdb
import planner.music.scan_caches as scan_caches
from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from tests.db_support import use_scratch_db

PATH = Path(r"C:\music\Latein\Rumba RB 25.mp3")


class _FakeCache:
    """Stands in for AudioCache: only its identity is used (see _get_scan_cache)."""

    def recorded_fingerprint(self, path):
        return None   # never fingerprinted → no in-app tag edit to lay over it


class _StubScan:
    """The ScanCache seam, as a dict — no DB, no fingerprints.

    `get` answers whatever is stored for the path, so a `forget` that fails to
    clear it makes the re-read return the STALE metadata, which is exactly what
    the tests below have to be able to see.
    """

    def __init__(self, cache, cached=None):
        self.cache = cache
        self.store = {str(PATH): dict(cached)} if cached else {}
        self.forgotten: list[Path] = []
        self.saves = 0

    def get(self, path):
        return self.store.get(str(path))

    def is_outdated(self, path):
        return False

    def put(self, path, data, raw=None):
        self.store[str(path)] = dict(data)

    def forget(self, path):
        self.forgotten.append(path)
        return self.store.pop(str(path), None) is not None

    def save(self):
        self.saves += 1


class RescanTagsTest(unittest.TestCase):

    def setUp(self):
        self.cache = _FakeCache()
        # PATH does not exist: a real read would be a FailedRead and keep the
        # stale row, so the tag read answers "no tags" like an untagged file.
        patch = mock.patch("planner.music.library.read_tags_once", return_value=(None, 0))
        patch.start()
        self.addCleanup(patch.stop)
        self.lib = MusicLibrary()
        # Stale metadata, as a cache written before the tags were edited: the
        # dance and bpm say Slowfox, the filename says Rumba.
        self.entry = MusicEntry(path=PATH, title="Old title", dance="SF", bpm=29)
        self.lib.entries = [self.entry]
        self._scan(cached={"title": "Old title", "dance": "SF", "bpm": 29})

    def _scan(self, cached=None):
        self.scan = _StubScan(self.cache, cached)
        self.lib.scan_cache = self.scan
        return self.scan

    def test_the_cached_row_is_dropped_before_the_re_read(self):
        self.lib.rescan_tags(self.entry, self.cache)
        self.assertEqual(self.scan.forgotten, [PATH])

    def test_the_entry_itself_is_updated_not_replaced(self):
        """Deck rows hold this very object — a fresh MusicEntry would not show."""
        self.lib.rescan_tags(self.entry, self.cache)
        self.assertEqual((self.entry.dance, self.entry.bpm), ("RB", 25))
        self.assertIs(self.lib.entries[0], self.entry)

    def test_the_changed_fields_are_reported(self):
        changed = self.lib.rescan_tags(self.entry, self.cache)
        self.assertEqual(changed["dance"], ("SF", "RB"))
        self.assertEqual(changed["bpm"], (29, 25))

    def test_unchanged_tags_report_nothing(self):
        self.lib.rescan_tags(self.entry, self.cache)     # entry now matches disk
        self._scan()
        self.assertEqual(self.lib.rescan_tags(self.entry, self.cache), {})

    def test_the_librarys_own_entry_is_updated_too(self):
        """A deck row can hold an EXTERNAL entry for a path the library also
        knows — both objects have to end up saying the same thing."""
        external = MusicEntry(path=PATH, title="Old title", dance="SF", bpm=29)
        self.lib.rescan_tags(external, self.cache)
        self.assertEqual((external.dance, self.entry.dance), ("RB", "RB"))

    def test_a_new_dance_moves_the_title_to_its_dance(self):
        """Full review 2026-11-11 #7: the by-dance memo is keyed on the
        library's version and size, which a re-read changed neither of, so
        the suggester kept offering the Rumba as a Slowfox until a rescan."""
        self.assertEqual(self.lib.by_dance("SF"), [self.entry])   # memo built
        self.lib.rescan_tags(self.entry, self.cache)
        self.assertEqual(self.lib.by_dance("SF"), [])
        self.assertEqual(self.lib.by_dance("RB"), [self.entry])

    def test_a_re_read_that_regroups_nothing_keeps_the_memos(self):
        self.lib.rescan_tags(self.entry, self.cache)
        self._scan()
        version = self.lib.entries_version
        self.lib.rescan_tags(self.entry, self.cache)
        self.assertEqual(self.lib.entries_version, version)

    def test_the_re_read_is_persisted(self):
        self.lib.rescan_tags(self.entry, self.cache)
        self.assertEqual(self.scan.get(PATH)["dance"], "RB")
        self.assertGreaterEqual(self.scan.saves, 1)


class ScanCacheForgetTest(unittest.TestCase):
    """The drop itself, against a real scan_meta table."""

    class _FpCache:
        """AudioCache reduced to the one thing ScanCache asks it for."""

        def fingerprint(self, path):
            return "FP-" + Path(path).name

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_rescan_db_"))
        use_scratch_db(self, self.dir / "scratch.db")
        self.scan = scan_caches.ScanCache(self._FpCache())

    def _rows(self) -> int:
        return pdb.db().execute("SELECT COUNT(*) FROM scan_meta").fetchone()[0]

    def test_forgetting_clears_the_row_and_the_next_read_misses(self):
        self.scan.put(PATH, {"title": "Rumba", "dance": "RB", "bpm": 25})
        self.assertEqual(self._rows(), 1)
        self.assertTrue(self.scan.forget(PATH))
        self.assertIsNone(self.scan.get(PATH))
        self.assertEqual(self._rows(), 0)

    def test_only_the_one_file_is_forgotten(self):
        other = Path(r"C:\music\Standard\Slowfox SF 29.mp3")
        self.scan.put(PATH, {"title": "Rumba"})
        self.scan.put(other, {"title": "Slowfox"})
        self.scan.forget(PATH)
        self.assertEqual(self.scan.get(other)["title"], "Slowfox")
        self.assertEqual(self._rows(), 1)

    def test_forgetting_an_unknown_file_is_a_no_op(self):
        self.assertFalse(self.scan.forget(PATH))

    def test_a_file_that_cannot_be_hashed_is_a_no_op(self):
        self.scan.cache = type("_Gone", (), {"fingerprint": lambda s, p: None})()
        self.assertFalse(self.scan.forget(PATH))


if __name__ == "__main__":
    unittest.main(verbosity=2)
