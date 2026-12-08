"""An in-app genre edit changes an entry's dance IN PLACE, so the library's
memos grouped by dance (by_dance, title twins) must be rebuilt, not served
until a rescan."""
import tempfile
import unittest
from pathlib import Path
from typing import Any

from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from tests.db_support import use_scratch_db


class _Cache:
    """The two AudioCache calls edit_tags makes (the temp files are empty)."""

    def __init__(self, fps: dict[str, str]):
        self.fps = fps

    def fingerprint(self, path):
        return self.fps.get(str(path))

    def recorded_fingerprint(self, path):
        return self.fps.get(str(path))


class TagEditMemoTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        use_scratch_db(self, root / "scratch.db")
        path = root / "Song.mp3"
        path.touch()
        self.entry = MusicEntry(path=path, title="Song", dance="CC", bpm=30)
        self.lib = MusicLibrary()
        self.lib.entries = [self.entry]
        self.cache = _Cache({str(path): "fp-song"})

    def test_by_dance_follows_a_genre_edit(self):
        self.assertEqual(self.lib.by_dance("CC"), [self.entry])   # memo built
        self.lib.edit_tags([self.entry], self.cache, {"genre": "Rumba"})
        self.assertEqual(self.entry.dance, "RB")
        self.assertEqual(self.lib.by_dance("CC"), [])
        self.assertEqual(self.lib.by_dance("RB"), [self.entry])

    def test_by_dance_follows_taking_the_edit_back(self):
        self.lib.edit_tags([self.entry], self.cache, {"genre": "Rumba"})
        self.assertEqual(self.lib.by_dance("RB"), [self.entry])   # memo built
        self.lib.reset_tag_edits([self.entry], self.cache)
        self.assertEqual(self.lib.by_dance("RB"), [])
        self.assertEqual(self.lib.by_dance("CC"), [self.entry])


class _CountingCache(_Cache):
    def __init__(self, fps):
        super().__init__(fps)
        self.recorded_asked = 0

    def recorded_fingerprint(self, path):
        self.recorded_asked += 1
        return super().recorded_fingerprint(path)


class ManyTracksEditTest(unittest.TestCase):
    """Rating 200 tracks of a 20k library looked up every library entry's
    fingerprint once per edited track: four million lookups."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        use_scratch_db(self, root / "scratch.db")
        self.lib = MusicLibrary()
        self.lib.entries = [MusicEntry(path=root / f"Song {i}.mp3", title=f"Song {i}",
                                       dance="CC", bpm=30) for i in range(40)]
        fps = {str(e.path): f"fp-{i}" for i, e in enumerate(self.lib.entries)}
        # an outside copy of the first track, the same content
        self.copy = MusicEntry(path=root / "copy" / "Song 0.mp3", title="Song 0",
                               dance="CC", bpm=30)
        fps[str(self.copy.path)] = "fp-0"
        self.lib.entries.append(self.copy)
        self.cache: Any = _CountingCache(fps)

    # ===== Acceptance criteria =====

    def test_the_library_is_looked_up_once_not_once_per_edited_track(self):
        edited = self.lib.entries[:10]
        self.lib.edit_tags(edited, self.cache, {"genre": "Rumba"})
        self.assertLessEqual(self.cache.recorded_asked, len(self.lib.entries))

    # ===== Core behavior =====

    def test_every_copy_of_an_edited_track_still_follows(self):
        touched = self.lib.edit_tags([self.lib.entries[0]], self.cache,
                                     {"genre": "Rumba"})
        self.assertEqual(self.copy.dance, "RB")
        self.assertEqual(sorted(touched),
                         sorted([self.lib.entries[0].path, self.copy.path]))
        self.assertEqual(self.lib.entries[1].dance, "CC")


if __name__ == "__main__":
    unittest.main()
