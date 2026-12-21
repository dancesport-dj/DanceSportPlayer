"""🌐 The whole repository's match keys come from the database on the next start.

Marcel: the startup was briefly frozen. Matching 54k titles against the playlist
index spent 4.9 s of every start deriving each title's match keys by regex,
holding the GIL while the window drew. The keys depend only on the file (its
stem, dance and tags), so they are kept in `match_keys`; the popularity itself
is still worked out from the live playlist index every time. Marcel: "make
sure pop matching is updated if files added to lib".
"""
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path
from unittest import mock

from planner.models import MusicEntry
from planner.music.db import db
from planner.music.library import MusicLibrary
from planner.music.playlist_index import dq
from planner.music.scan_caches import PlaylistIndexCache
from planner.music.song_titles import norm_title
from tests.db_support import use_scratch_db


def _entry(name: str, dance: str = "LW", tag_title: str | None = None) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\repo\{name}.mp3"), title=name, dance=dance,
                      tag_title=tag_title)


def _favorites(index: dict[str, set[str]]) -> MusicLibrary:
    fav = MusicLibrary()
    fav.track_playlists = defaultdict(set, index)
    return fav


def _repository(*entries: MusicEntry) -> MusicLibrary:
    lib = MusicLibrary()
    lib.entries = list(entries)
    return lib


def _stored_rows() -> int:
    return db().execute("SELECT COUNT(*) FROM match_keys").fetchone()[0]


class MatchKeyCacheTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        use_scratch_db(self, Path(tmp.name) / "scratch.db")

    def load(self, index: dict[str, set[str]], *entries: MusicEntry) -> MusicLibrary:
        """One start: the repository adopts the favorites' playlist index."""
        repo = _repository(*entries)
        repo.share_playlist_index_from(_favorites(index))
        return repo

    # ===== Acceptance criteria =====
    def test_a_file_added_after_the_keys_were_stored_gets_its_popularity(self):
        index = {"moon river": {"pl1"}, "blue danube": {"pl1", "pl2"}}
        self.load(index, _entry("Moon River"))
        added = _entry("Blue Danube")
        self.load(index, _entry("Moon River"), added)
        self.assertEqual(added.popularity, 2)

    def test_a_new_playlist_counts_for_a_title_with_stored_keys(self):
        self.load({"moon river": {"pl1"}}, _entry("Moon River"))
        title = _entry("Moon River")
        self.load({"moon river": {"pl1", "pl2"}}, title)
        self.assertEqual(title.popularity, 2)

    def test_a_retagged_title_is_not_served_its_old_keys(self):
        self.load({"x": {"pl0"}}, _entry("01 Track", tag_title="Old Name"))
        retagged = _entry("01 Track", tag_title="Moon River")
        self.load({dq("LW", norm_title("Moon River")): {"pl1"}}, retagged)
        self.assertEqual(retagged.popularity, 1)

    # ===== Core behavior =====
    def test_the_next_start_derives_no_keys(self):
        index = {"moon river": {"pl1"}}
        self.load(index, _entry("Moon River"), _entry("Blue Danube"))
        with mock.patch.object(MusicLibrary, "_match_keys",
                               autospec=True, side_effect=MusicLibrary._match_keys) as derive:
            title = _entry("Moon River")
            self.load(index, title, _entry("Blue Danube"))
        self.assertEqual(derive.call_count, 0)
        self.assertEqual(title.popularity, 1)

    def test_a_title_with_another_dance_is_not_served_its_old_keys(self):
        self.load({"x": {"pl0"}}, _entry("Moon River", dance="LW"))
        redanced = _entry("Moon River", dance="SF", tag_title="Moon River")
        self.load({dq("SF", norm_title("Moon River")): {"pl1"}}, redanced)
        self.assertEqual(redanced.popularity, 1)

    def test_keys_of_another_key_version_are_derived_again(self):
        index = {"moon river": {"pl1"}}
        self.load(index, _entry("Moon River"))
        with mock.patch.object(PlaylistIndexCache, "VERSION", PlaylistIndexCache.VERSION + 1), \
                mock.patch.object(MusicLibrary, "_match_keys", autospec=True,
                                  side_effect=MusicLibrary._match_keys) as derive:
            self.load(index, _entry("Moon River"))
        self.assertEqual(derive.call_count, 1)

    def test_keys_no_title_asked_for_are_forgotten(self):
        index = {"moon river": {"pl1"}}   # an empty index is not shared at all
        self.load(index, _entry("Moon River"), _entry("Blue Danube"))
        self.load(index, _entry("Moon River"))
        self.assertEqual(_stored_rows(), 1)


if __name__ == "__main__":
    unittest.main()
