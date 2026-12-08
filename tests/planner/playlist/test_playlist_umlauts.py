#!/usr/bin/env python3
"""A playlist is read with its umlauts, or not at all.

Run:  py -m unittest tests.planner.playlist.test_playlist_umlauts -v

Every playlist was read as UTF-8 with the errors thrown away. About 500 of the
tournament lists are cp1252 (the old Java app, Windows tools), and in those
every ä/ö/ü/ß was dropped: 'Küss mich' became 'Kss mich', no longer matched
the library, and the song counted as never played — or came back from an
import as missing. They are now decoded strictly (BOM, UTF-8, cp1252). A file
that is none of them is skipped with a warning where a whole folder is walked,
and refused where it is the one file being imported.
"""

import shutil
import tempfile
import unittest
from pathlib import Path

from planner import config as planner_config
from planner.event import event_plan
from planner.event.competition import parse_competition_schedule
from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from planner.playlist.m3u_import import import_playlist_m3u, read_m3u_tracks
from planner.playlist.playlist_text import PlaylistEncodingError
from tests.library_support import relearn

TRACK = r"C:\music\standardcd\Küss mich (TG 32).mp3"
UNDECODABLE = b"\x81\x8d not text \x8f\x90\r\n"   # neither UTF-8 nor cp1252


class _Base(unittest.TestCase):

    def setUp(self):
        self.orig_dir = planner_config.PLAYLIST_DIR
        self.dir = Path(tempfile.mkdtemp(prefix="dp_umlaut_"))
        planner_config.set_playlist_dir(self.dir)
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.addCleanup(planner_config.set_playlist_dir, self.orig_dir)
        self.entry = MusicEntry(path=Path(TRACK), title="Küss mich",
                                dance="TG", bpm=32)

    def _lib(self):
        lib = MusicLibrary()
        lib.entries.append(self.entry)
        return lib

    def _write(self, name, data: bytes) -> Path:
        p = self.dir / name
        p.write_bytes(data)
        return p

    def _cp1252_list(self, name):
        return self._write(name, ("#EXTM3U\r\n" + TRACK + "\r\n").encode("cp1252"))


class PopularityTest(_Base):

    def test_a_cp1252_list_counts_its_umlaut_title(self):
        self._cp1252_list("Turnier 2026 Hgr B TG.m3u")
        lib = self._lib()
        self.assertEqual(relearn(lib), 1)
        self.assertEqual(self.entry.popularity, 1)

    def test_an_undecodable_list_is_skipped_out_loud(self):
        self._write("Turnier 2026 Hgr B TG.m3u", UNDECODABLE)
        with self.assertLogs("dancesport.library", "WARNING") as cm:
            relearn(self._lib())
        self.assertEqual(self.entry.popularity, 0)
        self.assertIn("Turnier 2026 Hgr B TG.m3u", "\n".join(cm.output))


class PastCompetitionTest(_Base):

    def setUp(self):
        super().setUp()
        self.spec = parse_competition_schedule("HGR B STD 1-1")[0]

    def test_the_round_pools_read_it_too(self):
        self._cp1252_list("Turnier Hgr B STD.m3u")
        found, _rounds, n_files, _sources = self._lib().past_competition_round_pools(
            self.spec, [1, 1], 5)
        self.assertEqual(n_files, 1)
        self.assertEqual(found, [self.entry])

    def test_an_undecodable_list_is_skipped_out_loud(self):
        self._write("Turnier Hgr B STD.m3u", UNDECODABLE)
        with self.assertLogs("dancesport.library", "WARNING"):
            found, _rounds, _n, _sources = self._lib().past_competition_round_pools(
                self.spec, [1, 1], 5)
        self.assertEqual(found, [])


class FileUrlLineTest(_Base):
    """A file:/// line spells the umlaut as %C3%BC and every blank as %20:
    read raw, its file name matched no library title."""

    URL = "file:///C:/music/standardcd/K%C3%BCss%20mich%20(TG%2032).mp3"

    def setUp(self):
        super().setUp()
        self.spec = parse_competition_schedule("HGR B STD 1-1")[0]

    def _url_list(self, name):
        return self._write(name, ("#EXTM3U\n" + self.URL + "\n").encode("utf-8"))

    def test_a_file_url_list_counts_its_title(self):
        self._url_list("Turnier 2026 Hgr B TG.m3u")
        relearn(self._lib())
        self.assertEqual(self.entry.popularity, 1)

    def test_the_round_pools_read_a_file_url_list_too(self):
        self._url_list("Turnier Hgr B STD.m3u")
        found, _rounds, _n, _sources = self._lib().past_competition_round_pools(
            self.spec, [1, 1], 5)
        self.assertEqual(found, [self.entry])

    def test_the_final_of_a_file_url_list_is_found_like_the_plain_ones(self):
        """The final is the last full pass of dances; the dance of each line
        was read off the raw URL, where '%28LW%2029%29' names none."""
        from urllib.parse import quote
        bpm = {"LW": 29, "TG": 32, "WW": 59, "SF": 29, "QS": 50}
        names = ([f"Heat{h} {d} ({d} {b}).mp3" for d, b in bpm.items() for h in (1, 2)]
                 + [f"Final {d} ({d} {b}).mp3" for d, b in bpm.items()])
        plain = self._write("plain.m3u", "\n".join(
            "C:/m/" + n for n in names).encode("utf-8"))
        url = self._write("url.m3u", "\n".join(
            "file:///C:/m/" + quote(n) for n in names).encode("utf-8"))
        lib = self._lib()
        lib._refresh_stem_dance()
        self.assertTrue(lib._m3u_keys(plain)[1])
        self.assertEqual(lib._m3u_keys(url), lib._m3u_keys(plain))

    def test_an_event_history_reads_a_file_url_list(self):
        m3u = self._url_list("HGR_B_STD.m3u")
        self.assertEqual(event_plan._read_entries(m3u, self._lib().line_resolver()),
                         [self.entry])


class ReadAndImportTest(_Base):

    def test_the_browsing_view_shows_the_umlaut_path(self):
        p = self._cp1252_list("list.m3u")
        self.assertEqual([t for t, _x in read_m3u_tracks(p)], [Path(TRACK)])

    def test_the_browsing_view_shows_an_undecodable_file_as_empty_and_says_why(self):
        p = self._write("list.m3u", UNDECODABLE)
        with self.assertLogs("dancesport.m3u", "WARNING"):
            self.assertEqual(read_m3u_tracks(p), [])

    def test_an_import_resolves_the_umlaut_title_to_the_library(self):
        p = self._cp1252_list("list.m3u")
        lib = MusicLibrary()
        lib.entries = [self.entry]
        res = import_playlist_m3u(p, lib, None)
        self.assertEqual(res["missing"], 0)
        self.assertIs(next(iter(res["playlist"].values()))[0][0], self.entry)

    def test_an_import_of_an_undecodable_file_fails(self):
        p = self._write("list.m3u", UNDECODABLE)
        with self.assertRaises(PlaylistEncodingError):
            import_playlist_m3u(p, MusicLibrary(), None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
