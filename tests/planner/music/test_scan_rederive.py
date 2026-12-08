#!/usr/bin/env python3
"""A changed detection rule is worked out again from the stored tag values.

Run:  py -m unittest tests.planner.music.test_scan_rederive -v

Every bump of the dance detection used to throw the whole scan cache away, so
the next scan opened every file of the library again. The scan now keeps each
file's tag values as written (RawTags) beside its row. A rule change is applied
to those, no file opened. A row is only reused when that is safe:

- a row without stored tag values, or with values from before a field was
  added to them, is read from the file again;
- a change in how tags are READ (which comment wins, …) reads every file again.
"""
import json
import os
import shutil
import tempfile
import unittest
from dataclasses import fields
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_rederive_"))

from mutagen.id3 import COMM, ID3, POPM, TBPM, TCON, TDRC, TIT2, TPE1, TXXX

import planner.music.db as pdb
import planner.music.library as library
import planner.music.library_scan as library_scan
import planner.music.library_similar as library_similar
import planner.music.raw_tags as raw_tags
from planner.music import audio_cache
from planner.music.library import MusicLibrary, derive_meta
from planner.music.raw_tags import RawTags
from planner.music.scan_caches import ScanCache
from tests.db_support import use_scratch_db

AUDIO = b"\xff\xfb\x90\x00" + b"\x00" * 4000


def _v1_tail(comment: bytes) -> bytes:
    return (b"TAG" + b"T".ljust(30, b"\0") + b"A".ljust(30, b"\0")
            + b"Al".ljust(30, b"\0") + b"2000" + comment.ljust(28, b"\0")
            + b"\0\x01" + b"\xff")


class _Scratch(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_rederive_db_"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        use_scratch_db(self, self.dir / "scratch.db")
        self.cache = audio_cache.AudioCache()
        self.lib = MusicLibrary()

    def mp3(self, name, *frames, v1=None) -> Path:
        p = self.dir / "music" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(AUDIO + name.encode())     # each file its own content
        if frames:
            tags = ID3()
            for f in frames:
                tags.add(f)
            tags.save(p, v2_version=3, v23_sep=None)
        if v1 is not None:
            with open(p, "ab") as fh:
                fh.write(_v1_tail(v1))
        return p

    def scan_cache(self):
        return ScanCache(self.cache)

    def sql(self, statement, *args):
        conn = pdb.db()
        rows = conn.execute(statement, args).fetchall()
        conn.commit()
        return rows

    def rule_changed(self):
        """What a bump of DANCE_DETECT_VERSION does on the next start."""
        self.sql("UPDATE app_meta SET value = ? WHERE key = 'dance_detect_version'",
                 str(pdb.DANCE_DETECT_VERSION - 1))
        pdb.invalidate_stale_metadata(pdb.db())

    def no_file_reads(self):
        """Any read of a file's tags fails the test, the heal's own reads too."""
        boom = mock.Mock(side_effect=AssertionError("the file was opened"))
        for module, name in ((library, "read_tags_once"), (raw_tags, "read_id3v1_comment"),
                             (library_scan, "read_id3v1_comment"), (library_scan, "get_title_artist_tags"),
                             (library_similar, "get_title_artist_tags"),
                             (library_scan, "get_comment_tag"), (library_scan, "read_duration")):
            patcher = mock.patch.object(module, name, boom)
            patcher.start()
            self.addCleanup(patcher.stop)


class RederiveTest(_Scratch):

    # ===== Acceptance criteria =====

    def test_a_changed_rule_is_worked_out_without_opening_the_file(self):
        p = self.mp3("Song.mp3", TCON(encoding=3, text="TG"), TIT2(encoding=3, text="Song"))
        self.assertEqual(self.lib._make_entry(p, self.scan_cache()).dance, "TG")
        # The row as an older rule had it, the version it was worked out with.
        self.sql("UPDATE scan_meta SET dance = 'WW'")
        self.sql("UPDATE scan_raw SET detect = detect - 1")
        self.no_file_reads()
        sc = self.scan_cache()
        self.assertEqual(self.lib._make_entry(p, sc).dance, "TG")
        self.assertEqual(self.sql("SELECT dance FROM scan_meta"), [("TG",)])
        self.assertEqual(self.sql("SELECT detect FROM scan_raw"),
                         [(pdb.DANCE_DETECT_VERSION,)])

    def test_a_rule_change_keeps_the_rows_it_can_work_out_again(self):
        p = self.mp3("Song.mp3", TCON(encoding=3, text="TG"))
        self.lib._make_entry(p, self.scan_cache())
        self.rule_changed()
        self.assertEqual(len(self.sql("SELECT ckey FROM scan_meta")), 1)
        self.no_file_reads()
        self.assertEqual(self.lib._make_entry(p, self.scan_cache()).dance, "TG")

    def test_a_row_without_tag_values_is_read_again_after_a_rule_change(self):
        """Rows written before the values were kept carry none."""
        p = self.mp3("Song.mp3", TCON(encoding=3, text="TG"))
        self.lib._make_entry(p, self.scan_cache())
        self.sql("DELETE FROM scan_raw")
        self.rule_changed()
        self.assertEqual(self.sql("SELECT ckey FROM scan_meta"), [])

    def test_a_change_in_how_tags_are_read_reads_every_file_again(self):
        p = self.mp3("Song.mp3", TCON(encoding=3, text="TG"))
        self.lib._make_entry(p, self.scan_cache())
        self.sql("UPDATE app_meta SET value = ? WHERE key = 'tag_read_version'",
                 str(pdb.TAG_READ_VERSION - 1))
        pdb.invalidate_stale_metadata(pdb.db())
        self.assertEqual(self.sql("SELECT ckey FROM scan_meta"), [])
        self.assertEqual(self.sql("SELECT ckey FROM scan_raw"), [])

    # ===== Core behavior =====

    def test_values_from_before_a_new_field_are_read_from_the_file_again(self):
        p = self.mp3("Song.mp3", TCON(encoding=3, text="TG"))
        self.lib._make_entry(p, self.scan_cache())
        stored = json.loads(self.sql("SELECT raw FROM scan_raw")[0][0])
        del stored["um_style"]        # as if um_style were added after the row
        self.sql("UPDATE scan_raw SET raw = ?, detect = detect - 1", json.dumps(stored))
        reads = []
        real = library.read_tags_once
        with mock.patch.object(library, "read_tags_once",
                               side_effect=lambda path: reads.append(path) or real(path)):
            self.assertEqual(self.lib._make_entry(p, self.scan_cache()).dance, "TG")
        self.assertEqual(reads, [p])

    def test_the_global_rows_go_with_a_rule_change(self):
        """They are entries put together from the scan rows: the next look
        builds them again from the rows, without opening a file."""
        self.sql("INSERT INTO files (id, path) VALUES (1, 'x.mp3')")
        self.sql("INSERT INTO global_meta (file_id, mtime, dance) VALUES (1, 1, 'TG')")
        self.rule_changed()
        self.assertEqual(self.sql("SELECT file_id FROM global_meta"), [])

    def test_a_healed_row_keeps_its_tag_values(self):
        p = self.mp3("Song.mp3", TCON(encoding=3, text="TG"))
        sc = self.scan_cache()
        self.lib._make_entry(p, sc)
        before = self.sql("SELECT raw, detect FROM scan_raw")
        sc.put(p, {**sc.get(p), "bpm": 99})       # a heal writes without them
        self.assertEqual(self.sql("SELECT raw, detect FROM scan_raw"), before)

    def test_forgetting_a_file_forgets_its_tag_values(self):
        p = self.mp3("Song.mp3", TCON(encoding=3, text="TG"))
        sc = self.scan_cache()
        self.lib._make_entry(p, sc)
        sc.forget(p)
        self.assertEqual(self.sql("SELECT ckey FROM scan_raw"), [])

    def test_the_orphan_cleanup_takes_the_tag_values_of_a_gone_file(self):
        from planner.music import db_upkeep
        p = self.mp3("Song.mp3", TCON(encoding=3, text="TG"))
        sc = self.scan_cache()
        self.lib._make_entry(p, sc)
        sc.save()
        p.unlink()
        db_upkeep.cleanup_orphans()
        self.assertEqual(self.sql("SELECT ckey FROM scan_raw"), [])

    # ===== Coverage and null checks =====

    def test_the_stored_values_read_back_as_written(self):
        raw = RawTags(genre="TG\0Pop", um_style="SW", comments=(("", "D;C"), ("x", "y")),
                      v1_comment="AS", title="t", artist="a", album="al", tbpm="120",
                      years={"TDRC": "2001"}, ratings=(("e", 128),))
        for f in fields(RawTags):     # a new field must be filled in here too
            self.assertNotEqual(getattr(raw, f.name), getattr(RawTags(), f.name), f.name)
        self.assertEqual(raw_tags.from_json(raw_tags.to_json(raw)), raw)

    def test_damaged_stored_values_count_as_none(self):
        whole = json.loads(raw_tags.to_json(RawTags()))
        broken = [{**whole, "genre": 1}, {**whole, "ratings": [["e", "x"]]},
                  {**whole, "comments": [["only one"]]}, {**whole, "years": []}]
        for text in ("", "not json", "[]", '{"genre": ""}', None,
                     *(json.dumps(b) for b in broken)):
            self.assertIsNone(raw_tags.from_json(text), text)


class SameAsAFreshReadTest(_Scratch):
    """The values worked out again are the values a fresh read gives: both go
    through derive_meta, and the stored tag values are the read ones."""

    def files(self):
        return [
            self.mp3("Plain Song.mp3"),
            self.mp3("Je Ne Serai Jamais Ta Parisienne.mp3", TCON(encoding=3, text="LW")),
            self.mp3("Cha Chicki Salsa 2.mp3", TCON(encoding=3, text="SL")),
            self.mp3("Ballroom.mp3", TCON(encoding=3, text=["Pop", "Ballroom SW"])),
            self.mp3("Um.mp3", TXXX(encoding=3, desc="ultramixer_dancestyle", text="Rumba")),
            self.mp3("Classes (Instr.).mp3",
                     COMM(encoding=3, lang="eng", desc="", text="D;C;B;vocal_f"),
                     COMM(encoding=3, lang="eng", desc="iTunNORM", text="0000 1111")),
            self.mp3("Old Tag.mp3", TIT2(encoding=3, text="Old"), v1=b"vocal AS"),
            self.mp3("Tempo LW 29.mp3", TBPM(encoding=3, text="87,5"),
                     TDRC(encoding=3, text="1999"), TPE1(encoding=3, text="Band")),
            self.mp3("Rated.mp3", POPM(email="no@email", rating=200, count=0),
                     POPM(email="Windows Media Player 9 Series", rating=64, count=0)),
            self.mp3("Weihnacht.mp3", TCON(encoding=3, text="Weihnachten")),
        ]

    def test_every_value_matches_a_fresh_read(self):
        for p in self.files():
            sc = self.scan_cache()
            fresh = self.lib._make_entry(p, sc)
            row = sc.get(p)
            stored = self.sql("SELECT raw FROM scan_raw WHERE ckey LIKE ?", f"%::{p.stem}")
            raw = raw_tags.from_json(stored[0][0])
            data, again = derive_meta(p, raw, row["custom"], row["duration"])
            with self.subTest(file=p.name):
                self.assertEqual(again, row)
                self.assertEqual({k: v for k, v in data.items() if k != "duration"},
                                 {k: getattr(fresh, k) for k in data if k != "duration"})


if __name__ == "__main__":
    unittest.main()
