#!/usr/bin/env python3
"""Tests for 🧭 Fix & overwrite — rewriting the path lines of a dropped .m3u.

Run:  py -m unittest tests.gui.test_path_fix_rewrite -v

About 500 of the playlists in the tournament folder are cp1252, written by
the old Java app and by Windows tools. They used to be read as UTF-8 with the
errors thrown away and written back as UTF-8, so every umlaut in them was gone
for good — with no copy to go back to.
"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from planner.playlist.playlist_text import (
    PlaylistEncodingError,
    rerooted,
    rewrite_playlist_paths,
)

OLD = r"C:\old\tanzcds\LW\Mondschein über Wien (LW 29).mp3"
NEW = r"F:\my music\tanzcds\LW\Mondschein über Wien (LW 29).mp3"


class _Remapper:
    def __init__(self, new=NEW):
        self.new = new

    def remap(self, path):
        # A file URL line comes as C:/old/...; only Windows' Path turns it to \.
        return Path(self.new) if str(path).replace("/", "\\") == OLD else None


def _rewrite(m3u, remapper=None):
    return rewrite_playlist_paths(m3u, remapper or _Remapper())


class RewriteKeepsTheTextTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_pathfix_m3u_"))
        self.m3u = self.dir / "Grünwald Latein.m3u"

    def _write(self, text, encoding):
        self.m3u.write_bytes(text.encode(encoding))
        return self.m3u.read_bytes()

    def test_a_cp1252_playlist_keeps_its_umlauts_and_its_encoding(self):
        self._write("#EXTM3U\r\n#EXTINF:90,Mondschein über Wien\r\n"
                    + OLD + "\r\n", "cp1252")
        self.assertEqual(_rewrite(self.m3u), 1)
        self.assertEqual(self.m3u.read_bytes().decode("cp1252"),
                         "#EXTM3U\r\n#EXTINF:90,Mondschein über Wien\r\n"
                         + NEW + "\r\n")

    def test_a_utf8_playlist_with_a_bom_keeps_the_bom(self):
        self._write("#EXTM3U\n#EXTINF:90,Grüße\n" + OLD + "\n", "utf-8-sig")
        _rewrite(self.m3u)
        raw = self.m3u.read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(raw.decode("utf-8-sig"),
                         "#EXTM3U\n#EXTINF:90,Grüße\n" + NEW + "\n")

    def test_the_original_is_kept_next_to_it(self):
        before = self._write("#EXTM3U\n" + OLD + "\n", "cp1252")
        _rewrite(self.m3u)
        backup = self.m3u.with_name(self.m3u.name + ".bak")
        self.assertEqual(backup.read_bytes(), before)

    def test_a_second_fix_keeps_the_first_original(self):
        """The .bak is the only way back to what the user had. A second fix
        pass copied the already-rewritten file over it."""
        before = self._write("#EXTM3U\n" + OLD + "\n", "cp1252")
        _rewrite(self.m3u)
        newer = r"G:\other\tanzcds\LW\Mondschein über Wien (LW 29).mp3"

        class _Again:
            def remap(self, path):
                return Path(newer) if str(path) == NEW else None

        self.assertEqual(rewrite_playlist_paths(self.m3u, _Again()), 1)
        self.assertIn(newer, self.m3u.read_bytes().decode("cp1252"))
        backup = self.m3u.with_name(self.m3u.name + ".bak")
        self.assertEqual(backup.read_bytes(), before)

    def test_a_line_separator_in_a_title_is_no_path_line(self):
        """`splitlines()` also ends a line at U+2028: the rest of the title
        read as a broken track path, and the fix overwrote it with one."""
        class _Anything:
            def remap(self, path):
                return Path(r"F:\my music") / path.name

        text = "#EXTM3U\n#EXTINF:90,Wien\u2028Teil zwei\n" + OLD + "\n"
        self._write(text, "utf-8")
        self.assertEqual(_rewrite(self.m3u, _Anything()), 1)
        moved = str(Path(r"F:\my music") / Path(OLD).name)
        self.assertEqual(self.m3u.read_bytes().decode("utf-8"),
                         "#EXTM3U\n#EXTINF:90,Wien\u2028Teil zwei\n" + moved + "\n")

    def test_a_quoted_path_line_is_fixed(self):
        """Read with Path() as it stood, the quotes became part of the name:
        a path the search folders never know, so the line stayed broken."""
        self._write('#EXTM3U\n"' + OLD + '"\n', "utf-8")
        self.assertEqual(_rewrite(self.m3u), 1)
        self.assertEqual(self.m3u.read_bytes().decode("utf-8"),
                         "#EXTM3U\n" + NEW + "\n")

    def test_a_file_url_line_is_fixed(self):
        """A file:/// line was joined to the playlist's folder as a relative
        name."""
        url = "file:///C:/old/tanzcds/LW/Mondschein%20%C3%BCber%20Wien%20(LW%2029).mp3"
        self._write("#EXTM3U\r\n" + url + "\r\n", "utf-8")
        self.assertEqual(_rewrite(self.m3u), 1)
        self.assertEqual(self.m3u.read_bytes().decode("utf-8"),
                         "#EXTM3U\r\n" + NEW + "\r\n")

    def test_an_undecodable_playlist_is_left_alone(self):
        before = self.m3u.write_bytes(b"#EXTM3U\n\x81\x8d " + OLD.encode("cp1252")
                                      + b"\n") and self.m3u.read_bytes()
        with self.assertRaises(PlaylistEncodingError):
            _rewrite(self.m3u)
        self.assertEqual(self.m3u.read_bytes(), before)

    def test_a_new_path_the_encoding_cannot_hold_writes_nothing(self):
        """A cp1252 file cannot take a path with a Polish ł in it — writing it
        as UTF-8 would turn every other umlaut in the file to garbage."""
        before = self._write("#EXTINF:90,Grüße\n" + OLD + "\n", "cp1252")
        with self.assertRaises(UnicodeEncodeError):
            _rewrite(self.m3u, _Remapper(r"F:\my music\Łódź.mp3"))
        self.assertEqual(self.m3u.read_bytes(), before)
        self.assertFalse(self.m3u.with_name(self.m3u.name + ".bak").exists())

    def test_another_writers_temp_file_is_not_shared(self):
        """The temp name was fixed (<name>.tmp), so two writers on the same
        playlist wrote into one file and one of them swapped in the mix."""
        self._write("#EXTM3U\n" + OLD + "\n", "cp1252")
        other = self.m3u.with_name(self.m3u.name + ".tmp")
        other.write_bytes(b"the other writer's half-written text")
        _rewrite(self.m3u)
        self.assertEqual(other.read_bytes(), b"the other writer's half-written text")
        self.assertIn(NEW, self.m3u.read_bytes().decode("cp1252"))
        leftovers = [p.name for p in self.dir.iterdir()
                     if p.name.endswith(".tmp") and p != other]
        self.assertEqual(leftovers, [])

    def test_the_text_is_synced_before_it_replaces_the_playlist(self):
        self._write("#EXTM3U\n" + OLD + "\n", "cp1252")
        with mock.patch("planner.playlist.playlist_text.os.fsync") as fsync:
            _rewrite(self.m3u)
        fsync.assert_called_once()


class ReRootedTest(unittest.TestCase):
    """Which path lines 🧭 counts, lists and rewrites as fixable."""

    def test_a_path_found_elsewhere_is_re_rooted(self):
        self.assertEqual(rerooted(Path(OLD), _Remapper()), Path(NEW))

    def test_a_path_the_search_folders_do_not_know_is_left(self):
        self.assertIsNone(rerooted(Path(r"C:\x\gone.mp3"), _Remapper()))

    def test_a_path_already_where_it_belongs_is_left_whatever_the_case(self):
        self.assertIsNone(rerooted(Path(OLD), _Remapper(new=OLD.upper())))


class AWorkingPathTest(unittest.TestCase):
    """11-11 review #10: the remapper matches down to the bare file name, so a
    file that plays fine (other/Album/Track01.mp3) was pointed at an unrelated
    ref/Track01.mp3. A working path only moves to the same folder name."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_reroot_"))

    def _file(self, *parts):
        p = self.dir.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x")
        return p

    def _to(self, new):
        class _To:
            def remap(self, path):
                return new
        return _To()

    def test_a_bare_file_name_match_does_not_move_it(self):
        old = self._file("other", "Album", "Track01.mp3")
        new = self._file("ref", "Track01.mp3")
        self.assertIsNone(rerooted(old, self._to(new)))

    def test_the_same_folder_under_the_search_folder_still_moves_it(self):
        old = self._file("old", "LW", "Mondschein (LW 29).mp3")
        new = self._file("music", "LW", "Mondschein (LW 29).mp3")
        self.assertEqual(rerooted(old, self._to(new)), new)

    def test_a_broken_path_still_takes_the_file_name_match(self):
        new = self._file("ref", "Track01.mp3")
        self.assertEqual(rerooted(self.dir / "gone" / "Album" / "Track01.mp3",
                                  self._to(new)), new)


if __name__ == "__main__":
    unittest.main()
