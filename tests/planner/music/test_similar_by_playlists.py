#!/usr/bin/env python3
"""🔗 Similar tracks by playlist overlap, and similar tracks to a dropped file.

Run:  py -m unittest tests.planner.music.test_similar_by_playlists -v

`MusicLibrary.similar_by_playlists` (the Similar dialog's "played together"
mode) and `similar_to_file` (a file dropped on that dialog) are live, and no
test ran either. They are pinned here before `MusicLibrary` is split up.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import planner.music.library_similar as library_similar
from planner.models import MusicEntry
from planner.music.library import MusicLibrary

DIR = Path(tempfile.mkdtemp(prefix="dp_similar_pl_"))


def _entry(stem: str, dance: str = "LW", **kw) -> MusicEntry:
    return MusicEntry(path=DIR / f"{stem}.mp3", title=stem, dance=dance, **kw)


def _library(*played: tuple[MusicEntry, set[str]], extra=()) -> MusicLibrary:
    """A library whose playlist index knows each (entry, playlists) by its file stem."""
    lib = MusicLibrary()
    lib.entries = [*(e for e, _ in played), *extra]
    lib.track_playlists = {e.path.stem.lower(): set(pls) for e, pls in played}
    return lib


class SimilarByPlaylistsTest(unittest.TestCase):

    def setUp(self):
        self.base = _entry("Base Waltz")
        self.twin = _entry("Twin Waltz")
        self.half = _entry("Half Waltz")
        self.stranger = _entry("Stranger Waltz")

    # ===== Acceptance criteria =====

    def test_tracks_played_together_rank_by_playlist_overlap(self):
        lib = _library((self.base, {"p1", "p2"}), (self.twin, {"p1", "p2"}),
                       (self.half, {"p1", "p3"}), (self.stranger, {"p9"}))

        result = lib.similar_by_playlists(self.base)

        self.assertEqual([(round(s, 3), e) for s, e in result],
                         [(1.0, self.twin), (0.333, self.half)])

    # ===== Core behavior =====

    def test_only_the_same_dance_unless_asked_for_all(self):
        tango = _entry("Shared Tango", dance="TG")
        lib = _library((self.base, {"p1"}), (self.twin, {"p1"}), (tango, {"p1"}))

        same = [e for _, e in lib.similar_by_playlists(self.base)]
        every = [e for _, e in lib.similar_by_playlists(self.base, same_dance=False)]

        self.assertEqual(same, [self.twin])
        self.assertEqual(sorted(e.title for e in every), ["Shared Tango", "Twin Waltz"])

    def test_a_copy_of_the_track_itself_is_not_offered(self):
        copy = MusicEntry(path=DIR / "other" / "Base Waltz.mp3", title="Base Waltz",
                          dance="LW")
        lib = _library((self.base, {"p1"}), (self.twin, {"p1"}), extra=[copy])

        result = [e for _, e in lib.similar_by_playlists(self.base)]

        self.assertEqual(result, [self.twin])

    def test_christmas_titles_are_left_out(self):
        xmas = _entry("Xmas Waltz", is_xmas=True)
        lib = _library((self.base, {"p1"}), (xmas, {"p1"}), (self.twin, {"p1"}))

        result = [e for _, e in lib.similar_by_playlists(self.base)]

        self.assertEqual(result, [self.twin])

    def test_the_list_is_cut_at_n(self):
        others = [_entry(f"Other {i} Waltz") for i in range(5)]
        lib = _library((self.base, {"p1"}), *((e, {"p1"}) for e in others))

        self.assertEqual(len(lib.similar_by_playlists(self.base, n=3)), 3)

    def test_each_tracks_keys_are_derived_once(self):
        """Review appendix A: the regex-heavy keys of every pool track were
        derived twice, once for the same-track check and again for its lists."""
        lib = _library((self.base, {"p1"}), (self.twin, {"p1"}), (self.half, {"p1"}))
        derive = MusicLibrary._match_keys
        with mock.patch.object(MusicLibrary, "_match_keys", autospec=True,
                               side_effect=derive) as derived:
            lib.similar_by_playlists(self.base)
        per_entry = [c.args[1].title for c in derived.call_args_list]
        self.assertEqual(sorted(per_entry), sorted(set(per_entry)))

    # ===== Coverage and null checks =====

    def test_a_track_in_no_playlist_has_no_neighbours(self):
        lib = _library((self.twin, {"p1"}), extra=[self.base])
        self.assertEqual(lib.similar_by_playlists(self.base), [])


class SimilarToFileTest(unittest.TestCase):

    def setUp(self):
        self.path = DIR / "Moon River LW 29.mp3"
        self.lib = MusicLibrary()
        self.cache = mock.Mock()
        patches = [mock.patch.object(library_similar, "get_title_artist_tags",
                                     return_value=("Moon River", "Andy")),
                   mock.patch.object(library_similar, "get_tag_bpm", return_value=None),
                   mock.patch.object(MusicLibrary, "similar_tracks",
                                     return_value=[(0.9, "neighbour")])]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    # ===== Acceptance criteria =====

    def test_a_dropped_file_is_described_from_its_name_and_tags(self):
        feat = object()
        self.cache.get.return_value = feat

        entry, results = self.lib.similar_to_file(self.path, self.cache, n=5)

        self.assertEqual((entry.path, entry.title, entry.dance, entry.bpm),
                         (self.path, "Moon River", "LW", 29))
        self.assertIs(entry.features, feat)
        self.assertEqual(results, [(0.9, "neighbour")])
        MusicLibrary.similar_tracks.assert_called_once_with(
            entry, n=5, same_dance=True, min_display=0.0)

    # ===== Core behavior =====

    def test_a_file_never_analysed_is_analysed_once_and_cached(self):
        feat = object()
        self.cache.get.return_value = None
        self.cache._analyze_file.return_value = feat

        entry, _ = self.lib.similar_to_file(self.path, self.cache)

        self.assertIs(entry.features, feat)
        self.cache._analyze_file.assert_called_once()
        self.cache.put.assert_called_once_with(self.path, feat)
        self.cache.save.assert_called_once_with()

    def test_an_analysed_file_is_not_analysed_again(self):
        self.cache.get.return_value = object()
        self.lib.similar_to_file(self.path, self.cache)
        self.cache._analyze_file.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
