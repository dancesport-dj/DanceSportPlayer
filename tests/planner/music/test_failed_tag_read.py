"""A tag read that failed on the file system (AV lock, cloud placeholder) is not
cached as "no tags" (review item 93)."""
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mutagen.id3 import ID3, TIT2

import planner.music.library as plib
from planner.music import parsing
from planner.music.audio_cache import AudioCache
from planner.music.library import MusicLibrary
from planner.music.scan_caches import GlobalScanCache
from tests.db_support import use_scratch_db


class FailedReadTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_failed_read_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        self.song = self.dir / "Atemlos (DF 30).mp3"
        self.song.write_bytes(b"x" * 400)

    def test_a_locked_file_marks_the_read_as_failed(self):
        # The lock hits mutagen's own open(), which re-raises it as a
        # MutagenError (not an OSError) with the PermissionError as its cause.
        with mock.patch("mutagen._util.open", create=True,
                        side_effect=PermissionError(13, "locked")):
            read = parsing.read_tags_once(self.song)
        self.assertIsInstance(read, parsing.FailedRead)
        self.assertEqual(tuple(read), (None, 0))

    def test_a_vanished_file_marks_the_read_as_failed(self):
        self.song.unlink()
        self.assertIsInstance(parsing.read_tags_once(self.song), parsing.FailedRead)

    def test_an_unreadable_audio_file_is_not_a_failed_read(self):
        # 400 bytes of "x": mutagen fails on the content, not on the file system.
        self.assertNotIsInstance(parsing.read_tags_once(self.song), parsing.FailedRead)

    def test_a_plain_os_error_marks_the_read_as_failed(self):
        with mock.patch.object(parsing, "HAS_MUTAGEN", True), \
                mock.patch.object(parsing, "MutagenFile", side_effect=PermissionError("locked")):
            read = parsing.read_tags_once(self.song)
        self.assertIsInstance(read, parsing.FailedRead)

    def test_a_file_without_tags_is_not_a_failed_read(self):
        with mock.patch.object(parsing, "HAS_MUTAGEN", True), \
                mock.patch.object(parsing, "MutagenFile", return_value=None), \
                mock.patch.object(parsing, "_id3_of", return_value=None):
            read = parsing.read_tags_once(self.song)
        self.assertNotIsInstance(read, parsing.FailedRead)

    def test_a_failed_read_is_not_cached(self):
        lib = MusicLibrary()
        cache = AudioCache()
        scan_cache = lib._get_scan_cache(cache)
        with mock.patch.object(plib, "read_tags_once",
                               return_value=parsing.FailedRead((None, 0))):
            lib._make_entry(self.song, scan_cache)
        self.assertIsNone(scan_cache.get(self.song))

    def test_the_whole_repo_scan_reads_a_locked_file_again_next_time(self):
        """MB1: the untagged row went into the global cache under the file's
        real date, and every later scan took it from there."""
        id3 = ID3()
        id3.add(TIT2(encoding=3, text="Real"))
        id3.save(self.song)

        def title():
            lib = MusicLibrary()
            lib.scan(AudioCache(), music_dir=self.dir, learn=False, analyze=False,
                     interactive=False, global_cache=GlobalScanCache())
            return lib.entries[0].tag_title
        with mock.patch.object(plib, "read_tags_once",
                               return_value=parsing.FailedRead((None, 0))):
            self.assertIsNone(title())
        self.assertEqual(title(), "Real")
        with mock.patch.object(plib, "read_tags_once",
                               side_effect=AssertionError("cached now")):
            self.assertEqual(title(), "Real")

    def test_a_failed_rescan_leaves_the_entry_alone(self):
        lib = MusicLibrary()
        cache = AudioCache()
        entry = plib.MusicEntry(path=self.song, title="Kept", dance="DF")
        with mock.patch.object(plib, "read_tags_once",
                               return_value=parsing.FailedRead((None, 0))):
            changed = lib.rescan_tags(entry, cache)
        self.assertEqual(changed, {})
        self.assertEqual(entry.title, "Kept")


if __name__ == "__main__":
    unittest.main()
