"""🔀 Merge the analysis of another database (a Mac's, say) into this one.

Run:  .venv/Scripts/python.exe -m unittest tests.planner.music.test_db_merge -v

Marcel: "usefull if we use mac for audio anaylsis and want it on windows too,
since files are fingerprinted it should work". The rows are keyed by the
content fingerprint, so they carry over as they are; what this PC measured
itself must never be overwritten, and the user's own rows stay out.
"""
import contextlib
import shutil
import sqlite3
import tempfile
import time
import unittest
import zlib
from pathlib import Path
from unittest import mock

import planner.music.db as pdb
from planner.lyrics import store
from planner.music import cache_writer, db_merge
from planner.music.embeddings import EmbeddingStore
from tests.db_support import use_scratch_db
from tests.planner.music.test_cache_writer import _HeldWriter


def _lyrics_row(fp: str, text: str) -> tuple:
    return (fp, zlib.compress(text.encode("utf-8")), "{}", "fw-small-int8-b1", "ok", time.time())


def _merge_analysis(src: Path) -> dict[str, int]:
    return db_merge.merge_database(db_merge.plan_merge(src, {"analysis"}), set())


class MergeAnalysisTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_merge_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.src = self.dir / "mac.db"
        use_scratch_db(self, self.src)
        mac = pdb.db()
        mac.execute("INSERT INTO features (fp, bpm) VALUES ('a', 120), ('b', 90)")
        mac.execute("INSERT INTO loudness (fp, lufs, tp) VALUES ('a', -9.0, -1.0)")
        mac.execute("INSERT INTO silences (fp, spans) VALUES ('a', '[[0, 1]]')")
        mac.execute("INSERT INTO pd_highlights (fp, times, manual) VALUES "
                    "('a', '[1, 2, 3]', 0), ('b', '[4, 5, 6]', 1)")
        mac.execute("INSERT INTO tag_edits (fp, rating) VALUES ('a', 5)")
        mac.execute("INSERT INTO lyrics (fp, text, derived, model, status, analysed_at) "
                    "VALUES (?,?,?,?,?,?)", _lyrics_row("a", "viva la vida"))
        EmbeddingStore.ensure_schema()
        mac.execute("INSERT INTO embeddings (fp, model, vec) VALUES ('a', 'mert', x'00000000')")
        # 'c' on the Mac is 'c2' here: the same audio under other tags.
        mac.execute("INSERT INTO features (fp, bpm) VALUES ('c', 100)")
        mac.execute("INSERT INTO audio_fps (fp, afp) VALUES ('c', 'audio-c')")
        use_scratch_db(self, self.dir / "windows.db")
        win = pdb.db()
        win.execute("INSERT INTO features (fp, bpm) VALUES ('b', 99)")
        win.execute("INSERT INTO audio_fps (fp, afp) VALUES ('c2', 'audio-c')")

    def _rows(self, sql):
        return pdb.db().execute(sql).fetchall()

    # ===== Acceptance criteria =====
    def test_the_other_databases_analysis_lands_here(self):
        added = _merge_analysis(self.src)
        self.assertEqual(self._rows("SELECT fp, bpm FROM features WHERE fp IN ('a', 'b') "
                                    "ORDER BY fp"), [("a", 120.0), ("b", 99.0)])
        self.assertEqual(self._rows("SELECT fp, lufs FROM loudness"), [("a", -9.0)])
        self.assertEqual(added["loudness"], 1)

    def test_a_copy_with_other_tags_gets_the_analysis_too(self):
        """Marcel: "the fingerprint is byte-based: what is with metadata like
        mp3 tags?" The audio fingerprint leaves the tags out."""
        _merge_analysis(self.src)
        self.assertEqual(self._rows("SELECT bpm FROM features WHERE fp = 'c2'"), [(100.0,)])

    def test_what_this_pc_measured_is_kept(self):
        _merge_analysis(self.src)
        self.assertEqual(self._rows("SELECT bpm FROM features WHERE fp = 'b'"), [(99.0,)])

    def test_a_transcript_with_damaged_derived_data_is_left_out(self):
        """It was merged unchecked, and its unreadable cell then stood in this
        database (review 2026-12-22 MA4)."""
        with contextlib.closing(sqlite3.connect(self.src)) as mac:
            mac.execute("INSERT INTO lyrics (fp, text, derived, model, status, analysed_at) "
                        "VALUES ('z', NULL, '{\"lang\": \"e', 'm', 'ok', 0)")
            mac.commit()
        _merge_analysis(self.src)
        self.assertEqual(self._rows("SELECT fp FROM lyrics"), [("a",)])

    def test_merged_lyrics_are_found_by_the_search(self):
        _merge_analysis(self.src)
        self.assertEqual(store.search("vida"), {"a"})

    def test_a_corrupt_transcript_is_left_out_and_the_merge_goes_on(self):
        """Review 12-07 F49: one blob zlib could not read aborted the merge."""
        with contextlib.closing(sqlite3.connect(self.src)) as mac:
            mac.execute("INSERT INTO lyrics (fp, text, derived, model, status, analysed_at) "
                        "VALUES ('z', x'0badbeef', '{}', 'm', 'ok', 0)")
            mac.commit()
        _merge_analysis(self.src)
        self.assertEqual(store.search("vida"), {"a"})
        self.assertIsNone(store.get("z"))

    # ===== Core behavior =====
    def test_the_users_own_rows_stay_out(self):
        _merge_analysis(self.src)
        self.assertEqual(self._rows("SELECT * FROM tag_edits"), [])
        self.assertEqual(self._rows("SELECT fp FROM pd_highlights"), [("a",)])

    def test_silences_probed_at_another_threshold_stay_out(self):
        import sqlite3
        with sqlite3.connect(self.src) as mac:
            mac.execute("UPDATE app_meta SET value = 'other' WHERE key = 'silence_noise_db'")
        added = _merge_analysis(self.src)
        self.assertNotIn("silences", added)
        self.assertEqual(self._rows("SELECT * FROM silences"), [])

    def test_a_second_merge_adds_nothing(self):
        _merge_analysis(self.src)
        again = _merge_analysis(self.src)
        self.assertEqual(sum(again.values()), 0)
        self.assertEqual(store.search("vida"), {"a"})

    def test_embeddings_come_across_when_this_pc_has_none_yet(self):
        pdb.db().execute("DROP TABLE IF EXISTS embeddings")
        _merge_analysis(self.src)
        self.assertEqual(self._rows("SELECT fp, model FROM embeddings"), [("a", "mert")])

    def test_an_older_database_without_a_column_merges_the_rest(self):
        """Review B20: a database from before pd_highlights.manual aborted the
        whole plan as "no DancePlaylist database"."""
        with contextlib.closing(sqlite3.connect(self.src)) as mac:
            mac.execute("DROP TABLE pd_highlights")
            mac.execute("CREATE TABLE pd_highlights (fp TEXT PRIMARY KEY, times TEXT)")
            mac.commit()
        plan = db_merge.plan_merge(self.src, {"analysis", "pd_marks"})
        self.assertEqual(len(plan.skipped), 2)
        self.assertTrue(all("pd_highlights" in note for note in plan.skipped))
        db_merge.merge_database(plan, set())
        self.assertEqual(self._rows("SELECT fp, lufs FROM loudness"), [("a", -9.0)])
        self.assertEqual(self._rows("SELECT * FROM pd_highlights"), [])

    def test_the_plan_holds_the_queries_not_the_rows(self):
        """Review P11: the plan held every analysis row of the other database
        (embeddings and waveforms: hundreds of MB) until the dialog closed.
        The merge reads them from the file in batches."""
        plan = db_merge.plan_merge(self.src, {"analysis"})
        self.assertTrue(all(isinstance(sql, str) for _cols, sql in plan.analysis.values()))
        db_merge.merge_database(plan, set())
        self.assertEqual(self._rows("SELECT bpm FROM features WHERE fp = 'c2'"), [(100.0,)])

    def test_each_title_looks_up_its_copies_once_per_table_pass(self):
        """Review P11: the same-audio lookup ran once per table and row. 'a'
        has a row in five tables before the audio fingerprints are written and
        in one after, so it is looked up once before and once after."""
        with mock.patch.object(db_merge, "_same_audio",
                               wraps=db_merge._same_audio) as looked_up:
            _merge_analysis(self.src)
        self.assertEqual([c.args[2] for c in looked_up.call_args_list].count("a"), 2)

    def test_only_a_missing_column_or_table_leaves_a_part_out(self):
        """Review R3: any OperationalError was taken for an older database,
        so a locked database silently left the hand-set marks out."""
        locked = sqlite3.OperationalError("database is locked")
        with mock.patch.object(db_merge, "_plan_marks", side_effect=locked), \
                self.assertRaises(sqlite3.OperationalError):
            db_merge.plan_merge(self.src, {"pd_marks"})

    def test_an_error_of_this_database_is_not_blamed_on_the_other_file(self):
        """Review R2: a lock or disk error of the app's own database during
        the merge read as "<src> is no DancePlaylist database"."""
        plan = db_merge.plan_merge(self.src, {"analysis"})
        locked = sqlite3.OperationalError("database is locked")
        with mock.patch.object(db_merge, "_write_analysis", side_effect=locked), \
                self.assertRaises(sqlite3.OperationalError) as caught:
            db_merge.merge_database(plan, set())
        self.assertNotIsInstance(caught.exception, db_merge.MergeError)

    # ===== Coverage and null checks =====
    def test_a_file_that_is_no_database_is_refused(self):
        bad = self.dir / "bad.db"
        bad.write_text("nope")
        with self.assertRaises(db_merge.MergeError):
            _merge_analysis(bad)

    def test_the_own_database_is_refused(self):
        with self.assertRaises(db_merge.MergeError):
            _merge_analysis(self.dir / "windows.db")


USER_PARTS = {"pd_marks", "kid_flags", "tag_edits", "play_log"}


class MergeUserDataTest(unittest.TestCase):
    """Marcel 2026-12-01: "for the db merge hand set marks should also be
    merged, if we have two soruces of truth ask the user be file liek a file
    copy dialog on windows would do", "also tag edits, play log"."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_merge_user_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.src = self.dir / "mac.db"
        use_scratch_db(self, self.src)
        mac = pdb.db()
        mac.execute("INSERT INTO features (fp, bpm) VALUES ('a', 120)")
        mac.execute("INSERT INTO pd_highlights (fp, times, manual) VALUES "
                    "('pd', '[10, 20, 30]', 1), ('pd2', '[1, 2, 3]', 1)")
        store.set_kid_override("kid", True)
        mac.execute("INSERT INTO tag_edits (fp, rating, genre) VALUES ('tag', 5, 'Latin')")
        mac.execute("INSERT INTO play_log (id, started_at, path, title) VALUES "
                    "(7, '2026-11-30T20:00:00', 'M:/a.mp3', 'A')")
        use_scratch_db(self, self.dir / "windows.db")

    def _rows(self, sql):
        return pdb.db().execute(sql).fetchall()

    def _merge(self, parts=USER_PARTS, replace=frozenset()):
        return db_merge.merge_database(db_merge.plan_merge(self.src, parts), set(replace))

    def _conflicts(self, parts=USER_PARTS):
        return {(c.part, c.fp): (c.mine, c.theirs)
                for c in db_merge.plan_merge(self.src, parts).conflicts}

    # ===== Acceptance criteria =====
    def test_hand_set_rows_this_pc_lacks_come_across(self):
        added = self._merge()
        self.assertEqual(self._rows("SELECT fp, times, manual FROM pd_highlights ORDER BY fp"),
                         [("pd", "[10, 20, 30]", 1), ("pd2", "[1, 2, 3]", 1)])
        self.assertEqual(store.kid_overrides(), {"kid": True})
        self.assertEqual(self._rows("SELECT fp, rating, genre FROM tag_edits"),
                         [("tag", 5, "Latin")])
        self.assertEqual(self._rows("SELECT started_at, path FROM play_log"),
                         [("2026-11-30T20:00:00", "M:/a.mp3")])
        self.assertEqual({k: added[k] for k in USER_PARTS},
                         {"pd_marks": 2, "kid_flags": 1, "tag_edits": 1, "play_log": 1})

    def test_two_different_hand_set_values_are_a_conflict(self):
        pdb.db().execute("INSERT INTO pd_highlights (fp, times, manual) VALUES ('pd', '[11, 20, 30]', 1)")
        store.set_kid_override("kid", False)
        pdb.db().execute("INSERT INTO tag_edits (fp, rating, genre) VALUES ('tag', 3, 'Latin')")
        self.assertEqual(self._conflicts(), {
            ("pd_marks", "pd"): ([11, 20, 30], [10, 20, 30]),
            ("kid_flags", "kid"): (False, True),
            ("tag_edits", "tag"): ({"rating": 3}, {"rating": 5}),
        })

    def test_a_conflict_set_to_replace_takes_the_other_databases_value(self):
        store.set_kid_override("kid", False)
        pdb.db().execute("INSERT INTO pd_highlights (fp, times, manual) VALUES ('pd', '[11, 20, 30]', 1)")
        self._merge(replace={("kid_flags", "kid")})
        self.assertEqual(store.kid_overrides(), {"kid": True})
        self.assertEqual(self._rows("SELECT times FROM pd_highlights WHERE fp = 'pd'"),
                         [("[11, 20, 30]",)])

    def test_a_mark_still_queued_is_part_of_the_plan(self):
        """P2: a mark set on the GUI thread waits in the cache writer's queue;
        the plan must see it, or the merge asks no question about it."""
        writer = _HeldWriter()
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            writer.post("INSERT OR REPLACE INTO pd_highlights (fp, times, manual) "
                        "VALUES ('pd', '[11, 20, 30]', 1)")
            conflicts = self._conflicts(parts={"pd_marks"})
        self.assertIn(("pd_marks", "pd"), conflicts)

    def test_a_mark_queued_before_the_merge_does_not_undo_the_choice(self):
        pdb.db().execute("INSERT INTO pd_highlights (fp, times, manual) VALUES ('pd', '[11, 20, 30]', 1)")
        plan = db_merge.plan_merge(self.src, {"pd_marks"})
        writer = _HeldWriter()
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            writer.post("INSERT OR REPLACE INTO pd_highlights (fp, times, manual) "
                        "VALUES ('pd', '[12, 20, 30]', 1)")
            db_merge.merge_database(plan, {("pd_marks", "pd")})
            writer.flush()
        self.assertEqual(self._rows("SELECT times FROM pd_highlights WHERE fp = 'pd'"),
                         [("[10, 20, 30]",)])

    def test_only_the_ticked_parts_come_across(self):
        added = self._merge(parts={"kid_flags"})
        self.assertEqual(store.kid_overrides(), {"kid": True})
        self.assertEqual(self._rows("SELECT * FROM tag_edits"), [])
        self.assertEqual(self._rows("SELECT * FROM play_log"), [])
        self.assertEqual(self._rows("SELECT * FROM features"), [])
        self.assertEqual(added, {"kid_flags": 1})

    def test_the_stats_name_size_tables_columns_and_rows(self):
        """Marcel: "also when merging a database that its stats like sizem
        table and column counts"."""
        stats = db_merge.inspect(self.src)
        self.assertEqual(stats.size, self.src.stat().st_size)
        tables = {t.name: (t.columns, t.rows) for t in stats.tables}
        self.assertEqual(tables["features"], (7, 1))
        self.assertEqual(tables["play_log"], (10, 1))
        self.assertFalse([n for n in tables if n.startswith(("sqlite_", "lyrics_fts"))])
        self.assertEqual(stats.parts, {"analysis": 1, "pd_marks": 2, "kid_flags": 1,
                                       "tag_edits": 1, "play_log": 1})

    def test_the_analysis_counts_titles_besides_rows(self):
        """Marcel 2026-12-01: the dialog said 88k under Analysis, the rows of
        every analysis table added up; "show both values with a label"."""
        with contextlib.closing(sqlite3.connect(self.src)) as mac:
            mac.execute("INSERT INTO loudness (fp, lufs) VALUES ('a', -18.0), ('b', -20.0)")
            mac.commit()
        stats = db_merge.inspect(self.src)
        self.assertEqual(stats.parts["analysis"], 3)    # features a, loudness a and b
        self.assertEqual(stats.analysis_titles, 2)      # a and b; hand marks are not analysis

    # ===== Core behavior =====
    def test_a_hand_set_mark_replaces_a_detected_one_without_asking(self):
        pdb.db().execute("INSERT INTO pd_highlights (fp, times, manual) VALUES ('pd', '[1, 1, 1]', 0)")
        self.assertEqual(self._conflicts(), {})
        self._merge()
        self.assertEqual(self._rows("SELECT times, manual FROM pd_highlights WHERE fp = 'pd'"),
                         [("[10, 20, 30]", 1)])

    def test_the_same_marks_written_otherwise_are_no_conflict(self):
        pdb.db().execute("INSERT INTO pd_highlights (fp, times, manual) VALUES ('pd', '[10.0, 20, 30]', 1)")
        self.assertEqual(self._conflicts(), {})

    def test_a_tag_field_only_one_side_set_is_no_conflict(self):
        """NULL is the file's own value: nothing to choose between."""
        pdb.db().execute("INSERT INTO tag_edits (fp, rating, title) VALUES ('tag', 5, 'Mine')")
        self.assertEqual(self._conflicts(), {})
        self._merge()
        self.assertEqual(self._rows("SELECT rating, genre, title FROM tag_edits"),
                         [(5, "Latin", "Mine")])

    def test_a_skipped_tag_conflict_still_fills_the_empty_fields(self):
        pdb.db().execute("INSERT INTO tag_edits (fp, rating) VALUES ('tag', 3)")
        self._merge()
        self.assertEqual(self._rows("SELECT rating, genre FROM tag_edits"), [(3, "Latin")])

    def test_a_second_merge_adds_no_play_twice(self):
        self._merge()
        again = self._merge()
        self.assertEqual(again["play_log"], 0)
        self.assertEqual(len(self._rows("SELECT * FROM play_log")), 1)

    def test_a_copy_with_other_tags_gets_the_flag_and_its_own_conflict(self):
        import sqlite3
        with sqlite3.connect(self.src) as mac:
            mac.execute("INSERT INTO audio_fps (fp, afp) VALUES ('kid', 'audio-kid')")
        pdb.db().execute("INSERT INTO audio_fps (fp, afp) VALUES ('kid2', 'audio-kid')")
        store.set_kid_override("kid2", False)
        self.assertEqual(self._conflicts({"kid_flags"}), {("kid_flags", "kid2"): (False, True)})
        self._merge(parts={"kid_flags"})
        self.assertEqual(store.kid_overrides(), {"kid": True, "kid2": False})

    def test_two_copies_with_their_own_values_there_keep_them_here(self):
        """MA3: each value was also written onto the other copy, the last one won."""
        with contextlib.closing(sqlite3.connect(self.src)) as mac:
            mac.executemany("INSERT INTO audio_fps (fp, afp) VALUES (?, 'one song')",
                            [("k1",), ("k2",)])
            mac.executemany("INSERT INTO tag_edits (fp, title) VALUES (?,?)",
                            [("k1", "First"), ("k2", "Second")])
            mac.executemany("INSERT INTO lyrics_override (fp, kid_unsuitable) VALUES (?,?)",
                            [("k1", 1), ("k2", 0)])
            mac.commit()
        pdb.db().executemany("INSERT INTO audio_fps (fp, afp) VALUES (?, 'one song')",
                             [("k1",), ("k2",)])
        self.assertEqual(self._conflicts(), {})
        self._merge()
        self.assertEqual(self._rows("SELECT fp, title FROM tag_edits WHERE fp LIKE 'k_' "
                                    "ORDER BY fp"), [("k1", "First"), ("k2", "Second")])
        self.assertEqual({fp: v for fp, v in store.kid_overrides().items() if fp != "kid"},
                         {"k1": True, "k2": False})

    def test_replacing_takes_a_backup_of_this_pcs_own_rows_first(self):
        store.set_kid_override("kid", False)
        with mock.patch.object(db_merge, "backup_before") as backup:
            self._merge(replace={("kid_flags", "kid")})
        backup.assert_called_once_with("merge")

    def test_a_quit_the_same_day_leaves_the_pre_merge_copy_alone(self):
        """Review B1: the pre-merge copy was the day's dated backup, which
        the quit's refresh rewrote with the merged rows."""
        from planner.music import db_upkeep
        store.set_kid_override("kid", False)
        with mock.patch.object(db_upkeep, "backup_folder", self.dir / "backups"):
            self._merge(replace={("kid_flags", "kid")})
            db_upkeep.backup_user_data(refresh=True)
            [bak] = db_upkeep._backup_dir().glob("user-data-before-merge-*.db")
        with contextlib.closing(sqlite3.connect(bak)) as b:
            self.assertEqual(b.execute("SELECT fp, kid_unsuitable FROM lyrics_override").fetchall(),
                             [("kid", 0)])

    def test_a_conflict_names_the_title_by_its_file(self):
        conn = pdb.db()
        conn.execute("INSERT INTO files (id, path) VALUES (1, 'C:/music/Rumba Song.mp3')")
        conn.execute("INSERT INTO fingerprints (file_id, mtime, fp) VALUES (1, 0, 'kid')")
        store.set_kid_override("kid", False)
        [conflict] = db_merge.plan_merge(self.src, {"kid_flags"}).conflicts
        self.assertEqual(conflict.name, "Rumba Song.mp3")

    # ===== Coverage and null checks =====
    def test_a_database_from_before_the_kid_flag_offers_none(self):
        import sqlite3
        with sqlite3.connect(self.src) as mac:
            mac.execute("DROP TABLE lyrics_override")
        self.assertEqual(db_merge.inspect(self.src).parts["kid_flags"], 0)
        self.assertNotIn("kid_flags", self._merge())

    def test_without_a_replace_no_backup_is_taken(self):
        with mock.patch.object(db_merge, "backup_before") as backup:
            self._merge()
        backup.assert_not_called()

    def test_the_stats_refuse_the_own_database(self):
        with self.assertRaises(db_merge.MergeError):
            db_merge.inspect(self.dir / "windows.db")


if __name__ == "__main__":
    unittest.main()
