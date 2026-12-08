#!/usr/bin/env python3
"""Tests for planner.playlist.m3u_bundle.numbered_folder_m3u — the 🧳 USB-export copy step.

Run:  py -m unittest tests.planner.playlist.test_bundle_m3u -v

Each playlist becomes its own folder: the tracks are copied next to the M3U
as ``0_0_1 - Title WW29.mp3`` (index = play order, title from #EXTINF, dance
code + takt from the section header / [T29] tag / source filename) and the
path lines are rewritten to those bare filenames, so the folder plays in
order even without the M3U. Works on real temp files only: sources are tiny
fake .mp3 files, the folder is a second temp dir. No library, no GUI.
"""

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from planner.playlist.m3u_bundle import m3u_track_sizes, numbered_folder_m3u


class NumberedFolderM3uTest(unittest.TestCase):
    def setUp(self):
        self.src = Path(tempfile.mkdtemp(prefix="dp_bundle_src_"))
        self.folder = Path(tempfile.mkdtemp(prefix="dp_bundle_out_"))

    def tearDown(self):
        shutil.rmtree(self.src, ignore_errors=True)
        shutil.rmtree(self.folder, ignore_errors=True)

    def _mp3(self, rel: str, content: bytes = b"ID3fake") -> Path:
        p = self.src / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        return p

    def _m3u(self, name: str, lines) -> Path:
        p = self.folder / name
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return p

    def test_tracks_copied_numbered_and_rewritten_comments_kept(self):
        a = self._mp3("cha/Song A (CC 30).mp3", b"AAA")
        b = self._mp3("rumba/Song B (RB 26).mp3", b"BBB")
        m3u = self._m3u("comp.m3u", [
            "#EXTM3U",
            "# ══ Runde 1 (1 Heat) ══",
            "#EXTINF:120,Song A",
            str(a),
            "#EXTINF:110,Song B",
            str(b),
        ])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 0)
        # Dance code + takt come from the source filename convention "(CC 30)".
        self.assertEqual([p.name for p in copied],
                         ["0_0_1 - Song A CC30.mp3", "0_0_2 - Song B RB26.mp3"])

        lines = m3u.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "#EXTM3U")
        self.assertEqual(lines[1], "# ══ Runde 1 (1 Heat) ══")   # comments untouched
        self.assertEqual(lines[3], "0_0_1 - Song A CC30.mp3")
        self.assertEqual(lines[5], "0_0_2 - Song B RB26.mp3")
        # Copies land NEXT TO the M3U, contents intact.
        self.assertEqual((self.folder / "0_0_1 - Song A CC30.mp3").read_bytes(),
                         b"AAA")
        self.assertEqual((self.folder / "0_0_2 - Song B RB26.mp3").read_bytes(),
                         b"BBB")

    def test_dance_from_section_header_takt_from_extinf_tag(self):
        # No code in the source filename → the # ── Dance ── header and the
        # exporter's [T29] tag (stripped from the copied name) must fill in.
        a = self._mp3("misc/My Waltz Song.mp3")
        m3u = self._m3u("comp.m3u", [
            "#EXTM3U",
            "# ── Wiener Walzer ──",
            "#EXTINF:95,My Waltz Song [T29]",
            str(a),
        ])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 0)
        self.assertEqual(copied[0].name, "0_0_1 - My Waltz Song WW29.mp3")

    def test_missing_source_counted_line_left_index_consumed(self):
        a = self._mp3("cha/Song A (CC 30).mp3")
        ghost = str(self.src / "gone" / "Ghost (JI 42).mp3")
        m3u = self._m3u("comp.m3u", [
            "#EXTM3U",
            "#EXTINF:120,Song A",
            str(a),
            "#EXTINF:100,Ghost",
            ghost,
            "#EXTINF:110,Song A",
            str(a),
        ])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 1)
        lines = m3u.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[4], ghost)   # unresolved line stays absolute
        # The ghost consumed index 2, so the numbering mirrors the slots.
        self.assertEqual(lines[6], "0_0_3 - Song A CC30.mp3")

    def test_title_from_extinf_sanitized_filename_stem_fallback(self):
        a = self._mp3("cha/Song (CC 30).mp3")
        b = self._mp3("rumba/Plain Rumba (RB 26).mp3")
        m3u = self._m3u("comp.m3u", [
            "#EXTM3U",
            '#EXTINF:120,Bad/Title: "X?"',
            str(a),
            str(b),   # no EXTINF → cleaned filename stem is the title
        ])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 0)
        self.assertEqual(copied[0].name, "0_0_1 - Bad_Title_ _X__ CC30.mp3")
        self.assertEqual(copied[1].name, "0_0_2 - Plain Rumba RB26.mp3")

    def test_a_very_long_title_is_cut_on_a_word_so_the_copy_has_a_name(self):
        """#20.1: nothing bounded the name, and past 255 characters the copy failed."""
        a = self._mp3("cha/Song (CC 30).mp3")
        title = " ".join(["Wonderful"] * 60)
        m3u = self._m3u("comp.m3u", ["#EXTM3U", f"#EXTINF:120,{title}", str(a)])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 0)
        name = copied[0].name
        self.assertLessEqual(len(name), 130)
        self.assertTrue(name.startswith("0_0_1 - Wonderful Wonderful"))
        self.assertTrue(name.endswith(" CC30.mp3"))
        self.assertNotIn("Wonderful CC30", name.replace("Wonderful Wonderful", ""))   # no half word

    def test_a_line_into_the_bundle_in_other_capitals_is_not_copied_again(self):
        """#20.2: on macOS a Path compares by its spelling, so the same folder
        written with other capitals counted as another folder."""
        from pathlib import PurePosixPath
        from types import SimpleNamespace
        m3u = self._m3u("comp.m3u", ["#EXTM3U", "whatever.mp3"])
        there = SimpleNamespace(parent=PurePosixPath(str(self.folder).upper()),
                                name="0_0_1 - Song.mp3", stem="0_0_1 - Song",
                                suffix=".mp3", is_file=lambda: True)
        with mock.patch("planner.playlist.m3u_bundle._bundle_source", return_value=there),                 mock.patch("shutil.copy2") as copy:
            copied, missing = numbered_folder_m3u(m3u)
        copy.assert_not_called()
        self.assertEqual(copied, [there])
        self.assertIn("0_0_1 - Song.mp3", m3u.read_text(encoding="utf-8"))

    def test_same_track_twice_gets_two_numbered_copies(self):
        a = self._mp3("cha/Song A (CC 30).mp3")
        m3u = self._m3u("comp.m3u", [str(a), str(a)])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 0)
        self.assertEqual([p.name for p in copied],
                         ["0_0_1 - Song A CC30.mp3",
                          "0_0_2 - Song A CC30.mp3"])
        self.assertTrue(all(p.is_file() for p in copied))

    def test_underscore_index_beyond_ten(self):
        paths = [self._mp3(f"cha/Song {i:02d} (CC 30).mp3") for i in range(1, 13)]
        m3u = self._m3u("comp.m3u", [str(p) for p in paths])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 0)
        self.assertEqual(copied[9].name, "0_1_0 - Song 10 CC30.mp3")
        self.assertEqual(copied[11].name, "0_1_2 - Song 12 CC30.mp3")

    def test_a_second_run_finds_the_bundle_it_wrote(self):
        """The rewritten lines are bare names, relative to the M3U's folder —
        not to the process working directory."""
        a = self._mp3("cha/Song A (CC 30).mp3")
        b = self._mp3("rumba/Song B (RB 26).mp3")
        m3u = self._m3u("comp.m3u", ["#EXTINF:120,Song A", str(a),
                                     "#EXTINF:110,Song B", str(b)])
        first, _ = numbered_folder_m3u(m3u)
        written = m3u.read_text(encoding="utf-8")
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 0)
        self.assertEqual(copied, first)
        self.assertEqual(m3u.read_text(encoding="utf-8"), written)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()),
                         ["0_0_1 - Song A CC30.mp3", "0_0_2 - Song B RB26.mp3",
                          "comp.m3u"])

    def test_an_absolute_line_into_the_bundle_becomes_a_bare_name(self):
        """The app's own exports write absolute lines: one that already points
        at a file in the bundle folder must not keep the drive letter, or the
        stick finds nothing on another machine."""
        inside = self.folder / "0_0_1 - Song A CC30.mp3"
        inside.write_bytes(b"AAA")
        m3u = self._m3u("comp.m3u", ["#EXTINF:120,Song A", str(inside)])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual((copied, missing), ([inside], 0))
        self.assertEqual(m3u.read_text(encoding="utf-8").splitlines()[1],
                         "0_0_1 - Song A CC30.mp3")

    def test_a_failed_copy_skips_that_track_and_still_rewrites(self):
        """A locked file or a full stick: the rest of the folder still gets
        written, and the M3U still points at what is there."""
        a = self._mp3("cha/Song A (CC 30).mp3")
        b = self._mp3("rumba/Song B (RB 26).mp3")
        m3u = self._m3u("comp.m3u", [str(a), str(b)])
        real_copy = shutil.copy2

        def copy2(src, dst):
            if Path(src) == a:
                Path(dst).write_bytes(b"half")   # a partial file, then the error
                raise OSError(28, "No space left on device")
            return real_copy(src, dst)

        with mock.patch("shutil.copy2", copy2):
            copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 1)
        self.assertEqual([p.name for p in copied], ["0_0_2 - Song B RB26.mp3"])
        self.assertEqual(m3u.read_text(encoding="utf-8").splitlines(),
                         [str(a), "0_0_2 - Song B RB26.mp3"])
        self.assertFalse((self.folder / "0_0_1 - Song A CC30.mp3").exists())

    def test_a_half_copy_that_cannot_be_removed_does_not_end_the_export(self):
        """#7: the cleanup unlink after a failed copy may fail itself (the
        file is locked too); the rest of the folder must still be written."""
        a = self._mp3("cha/Song A (CC 30).mp3")
        b = self._mp3("rumba/Song B (RB 26).mp3")
        m3u = self._m3u("comp.m3u", [str(a), str(b)])
        real_copy = shutil.copy2

        def copy2(src, dst):
            if Path(src) == a:
                raise OSError(32, "In use")
            return real_copy(src, dst)

        def unlink(self_, missing_ok=False):
            raise PermissionError(13, "Locked")

        with mock.patch("shutil.copy2", copy2), \
                mock.patch.object(Path, "unlink", unlink):
            copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 1)
        self.assertEqual([p.name for p in copied], ["0_0_2 - Song B RB26.mp3"])

    def test_control_characters_in_a_title_are_stripped(self):
        """Review #45/#133: a NUL or bell in an EXTINF title must not abort the copy."""
        a = self._mp3("cha/Song A (CC 30).mp3")
        m3u = self._m3u("comp.m3u", ["#EXTINF:120,Song\x00 A\x07", str(a)])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 0)
        self.assertEqual([p.name for p in copied], ["0_0_1 - Song A CC30.mp3"])

    def test_a_value_error_from_the_copy_counts_as_missing(self):
        """Review #45: ValueError is handled like OSError, the rest still copies."""
        a = self._mp3("cha/Song A (CC 30).mp3")
        b = self._mp3("rumba/Song B (RB 26).mp3")
        m3u = self._m3u("comp.m3u", [str(a), str(b)])
        real_copy = shutil.copy2

        def copy2(src, dst):
            if Path(src) == a:
                raise ValueError("embedded null byte")
            return real_copy(src, dst)

        with mock.patch("shutil.copy2", copy2):
            copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 1)
        self.assertEqual(len(copied), 1)

    def test_a_line_that_names_no_audio_file_is_not_copied(self):
        """Review 2026-11-29: a foreign list could name any file the desk can
        read ("..\\..\\Documents\\keys.txt"), and the bundle copied it onto
        the stick that leaves the building."""
        secret = self._mp3("private/keys.txt", b"secret")
        a = self._mp3("cha/Song A (CC 30).mp3")
        m3u = self._m3u("comp.m3u", [str(secret), str(a)])
        copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(missing, 1)
        self.assertEqual([p.suffix for p in copied], [".mp3"])
        self.assertEqual([p.suffix for p in self.folder.iterdir() if p.suffix != ".m3u"],
                         [".mp3"])

    def test_a_network_line_in_a_foreign_list_is_never_touched(self):
        """A UNC line makes Windows open an SMB session (the NTLM hash goes to
        the host) and hangs on a dead one; the import refuses it, so must this."""
        a = self._mp3("cha/Song A (CC 30).mp3")
        unc = r"\\evil-host\share\Song X.mp3"
        m3u = self._m3u("comp.m3u", [unc, str(a)])
        real_is_file, real_stat = Path.is_file, Path.stat
        touched = []

        def is_file(self_, *args, **kw):
            if str(self_).startswith(("\\\\", "//")):
                touched.append(str(self_))
            return real_is_file(self_, *args, **kw)

        def stat(self_, *args, **kw):
            if str(self_).startswith(("\\\\", "//")):
                touched.append(str(self_))
            return real_stat(self_, *args, **kw)

        with mock.patch.object(Path, "is_file", is_file),                 mock.patch.object(Path, "stat", stat):
            sizes = m3u_track_sizes(m3u)
            copied, missing = numbered_folder_m3u(m3u)
        self.assertEqual(touched, [])
        self.assertEqual(sizes[0], 0)
        self.assertEqual(missing, 1)
        self.assertEqual(len(copied), 1)
        self.assertEqual(m3u.read_text(encoding="utf-8").splitlines()[0], unc)


if __name__ == "__main__":
    unittest.main()
