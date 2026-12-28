"""The rows no rescan can rebuild (in-app tag edits, hand-set PD marks) get a
small dated backup at start and again at quit, and a backup merges back in."""
import contextlib
import datetime as dt
import json
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import planner.music.db as pdb
import planner.music.db_upkeep as upkeep
from planner.music import cache_writer
from tests.db_support import use_scratch_db


class UserBackupTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_user_backup_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        self.conn = pdb.db()
        self.backups = self.dir / "backups"

    def fill(self):
        c = self.conn
        c.execute("INSERT INTO tag_edits (fp, rating) VALUES ('fp1', 5)")
        c.execute("INSERT INTO pd_highlights (fp, times, manual) VALUES ('fp2', '[1,2,3]', 1)")
        c.execute("INSERT INTO pd_highlights (fp, times, manual) VALUES ('fp3', '[4,5,6]', 0)")
        c.execute("INSERT INTO audio_fps (fp, afp) VALUES ('fp2', 'a2')")
        c.execute("INSERT INTO audio_fps (fp, afp) VALUES ('fp9', 'a9')")
        c.execute("INSERT INTO loudness (fp, lufs) VALUES ('fp1', -18.0)")

    def tables(self, path: Path) -> dict:
        with contextlib.closing(sqlite3.connect(path)) as c:
            names = [r[0] for r in c.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            return {n: sorted(c.execute(f"SELECT * FROM {n}").fetchall()) for n in names}

    def test_backup_holds_only_the_rows_no_rescan_rebuilds(self):
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        self.assertEqual(out, self.backups / "user-data-2026-10-09.db")
        got = self.tables(out)
        self.assertEqual(got["tag_edits"], [("fp1", 5, *[None] * 10)])
        self.assertEqual(got["pd_highlights"], [("fp2", "[1,2,3]", 1)])
        self.assertEqual(got["audio_fps"], [("fp2", "a2")])
        self.assertNotIn("loudness", got)

    def test_nothing_to_keep_writes_nothing(self):
        self.assertIsNone(upkeep.backup_user_data(today=dt.date(2026, 10, 9)))
        self.assertFalse(self.backups.exists())

    def test_one_backup_per_day(self):
        self.fill()
        first = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        stamp = first.stat().st_mtime_ns
        self.assertIsNone(upkeep.backup_user_data(today=dt.date(2026, 10, 9)))
        self.assertEqual(first.stat().st_mtime_ns, stamp)

    def test_a_refresh_rewrites_todays_backup(self):
        """At quit the day's backup is written again, with what the session
        added: an evening's plays are safe the moment the app closes."""
        from planner.playing import play_log
        self.fill()
        first = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        play_log.record(dt.datetime(2026, 10, 9, 21, 5), "C:/m/a.mp3", "A", "a", "PD",
                        "Deck A", 120.0)
        again = upkeep.backup_user_data(today=dt.date(2026, 10, 9), refresh=True)
        self.assertEqual(again, first)
        self.assertEqual(len(self.tables(again)["play_log"]), 1)
        self.assertEqual(len(list(self.backups.glob("user-data-*"))), 1)

    def test_a_failed_backup_leaves_no_part_file(self):
        self.fill()
        replace = mock.patch.object(upkeep.os, "replace", side_effect=OSError("locked"))
        with replace, self.assertRaises(OSError):
            upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        self.assertEqual(list(self.backups.glob("*.part")), [])

    def test_a_failed_backup_never_stops_the_app(self):
        with mock.patch.object(upkeep, "backup_user_data", side_effect=OSError("disk full")), \
                self.assertLogs("dancesport.db", "WARNING"):
            upkeep.backup_safely(refresh=True)

    def test_rotation_keeps_the_newest_seven(self):
        self.fill()
        for day in range(1, 11):
            upkeep.backup_user_data(today=dt.date(2026, 10, day))
        kept = sorted(p.name for p in self.backups.glob("user-data-*.db"))
        self.assertEqual(kept, [f"user-data-2026-10-{d:02d}.db" for d in range(4, 11)])

    def test_a_copy_taken_before_a_reset_stays_out_of_the_rotation(self):
        """Review B1: the copy before a reset or merge has its own name, so
        neither the quit's refresh nor the rotation of the dated ones touches
        it, and it keeps none of them from their seven places."""
        self.fill()
        before = upkeep.backup_before("reset", now=dt.datetime(2026, 10, 1, 20, 5, 9))
        self.assertEqual(before, self.backups / "user-data-before-reset-2026-10-01-200509.db")
        for day in range(1, 11):
            upkeep.backup_user_data(today=dt.date(2026, 10, day))
        dated = sorted(p.name for p in self.backups.glob("user-data-2*.db"))
        self.assertEqual(dated, [f"user-data-2026-10-{d:02d}.db" for d in range(4, 11)])
        self.assertTrue(before.exists())

    def test_the_newest_five_copies_before_each_action_are_kept(self):
        """Marcel 2026-12-04: the copies before a reset or merge piled up for
        good. Each action keeps its newest five; one action never pushes out
        the copies of the other."""
        self.fill()
        merge = upkeep.backup_before("merge", now=dt.datetime(2026, 10, 1, 9, 0, 0))
        for minute in range(7):
            upkeep.backup_before("reset", now=dt.datetime(2026, 10, 2, 20, minute, 0))
        resets = sorted(p.name for p in self.backups.glob("user-data-before-reset-*.db"))
        self.assertEqual(resets, [f"user-data-before-reset-2026-10-02-20{m:02d}00.db"
                                  for m in range(2, 7)])
        self.assertTrue(merge.exists())

    def test_first_start_of_the_day_backs_up(self):
        self.fill()
        pdb.DB_LOCAL.conn.close()
        pdb.DB_LOCAL = threading.local()
        pdb.DB_INITIALIZED = False
        pdb.db()
        self.assertEqual(len(list(self.backups.glob("user-data-*.db"))), 1)

    def test_restore_merges_and_follows_the_audio(self):
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        c = self.conn
        c.execute("DELETE FROM tag_edits")
        c.execute("DELETE FROM pd_highlights")
        # A re-tagged copy of fp2 on this PC: same audio, new content key.
        c.execute("INSERT INTO audio_fps (fp, afp) VALUES ('fp2b', 'a2')")
        c.execute("INSERT INTO tag_edits (fp, rating) VALUES ('other', 3)")
        self.assertEqual(upkeep.restore_user_data(out), (1, 1, 0, 0, 0))
        rows = dict(c.execute("SELECT fp, rating FROM tag_edits").fetchall())
        self.assertEqual(rows, {"fp1": 5, "other": 3})
        pd = {fp: (json.loads(t), m) for fp, t, m in
              c.execute("SELECT fp, times, manual FROM pd_highlights")}
        self.assertEqual(pd, {"fp2": ([1, 2, 3], 1), "fp2b": ([1, 2, 3], 1)})

    def test_a_restore_keeps_a_copy_of_the_rows_it_replaces(self):
        """Review 2026-12-24 DP3: newer edits were gone for good, since the
        quit writes the day's backup again with the restored rows."""
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        self.conn.execute("UPDATE tag_edits SET rating = 1 WHERE fp = 'fp1'")
        upkeep.restore_user_data(out)
        [copy] = self.backups.glob("user-data-before-restore-*.db")
        upkeep.restore_user_data(copy)
        self.assertEqual(self.conn.execute(
            "SELECT rating FROM tag_edits WHERE fp = 'fp1'").fetchone(), (1,))

    def test_the_copy_being_restored_is_never_pruned(self):
        """The new copy is the sixth: the oldest goes, but not when it is the
        very file the operator picked."""
        self.fill()
        for day in range(1, upkeep.BEFORE_COPIES_KEPT + 1):
            upkeep.backup_before("restore", now=dt.datetime(2026, 1, day))
        oldest = min(self.backups.glob("user-data-before-restore-*.db"))
        upkeep.restore_user_data(oldest)
        self.assertTrue(oldest.exists())

    def test_an_old_copy_that_is_locked_does_not_stop_the_restore(self):
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        for day in range(1, upkeep.BEFORE_COPIES_KEPT + 1):
            upkeep.backup_before("restore", now=dt.datetime(2026, 1, day))
        oldest = min(self.backups.glob("user-data-before-restore-*.db"))
        with oldest.open("rb"):   # Dropbox reads it: Windows refuses the delete
            self.assertEqual(upkeep.restore_user_data(out).edits, 1)

    def test_a_file_that_is_no_backup_leaves_no_copy(self):
        self.fill()
        bad = self.backups / "bad.db"
        bad.parent.mkdir(parents=True, exist_ok=True)
        bad.write_bytes(b"no database at all" * 100)
        with self.assertRaises(ValueError):
            upkeep.restore_user_data(bad)
        self.assertEqual(list(self.backups.glob("user-data-before-*.db")), [])

    def test_a_mark_still_queued_does_not_replace_the_restored_one(self):
        # Review 2026-12-22 MA7.
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        writer = cache_writer.CacheWriter(inline=False)
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer), \
                mock.patch.object(writer, "_run"):     # its thread has not come to it yet
            writer.post("UPDATE pd_highlights SET times = '[9]' WHERE fp = 'fp2'")
            real_run = type(writer)._run
            with mock.patch.object(
                    writer, "flush", side_effect=lambda *_: real_run(writer)):
                upkeep.restore_user_data(out)
            real_run(writer)
        self.assertEqual(pdb.db().execute(
            "SELECT times FROM pd_highlights WHERE fp = 'fp2'").fetchone(), ("[1,2,3]",))

    def test_two_copies_of_one_recording_get_their_own_rows_back(self):
        """MA3: restoring the very database it came from wrote each copy's edit
        onto the other one too, and the last one won."""
        for i, fp in enumerate(("k1", "k2")):
            self.conn.execute("INSERT INTO audio_fps (fp, afp) VALUES (?, 'one song')", (fp,))
            self.conn.execute("INSERT INTO tag_edits (fp, title) VALUES (?,?)", (fp, f"T{i}"))
            self.conn.execute("INSERT INTO pd_highlights (fp, times, manual) VALUES (?,?,1)",
                              (fp, f"[{i}, 20, 30]"))
            self.conn.execute("INSERT INTO lyrics_override (fp, kid_unsuitable) VALUES (?,?)",
                              (fp, i))
        tables = ("tag_edits", "pd_highlights", "lyrics_override")
        before = [self.conn.execute(f"SELECT * FROM {t} ORDER BY fp").fetchall()
                  for t in tables]
        upkeep.restore_user_data(upkeep.backup_user_data())
        self.assertEqual([self.conn.execute(f"SELECT * FROM {t} ORDER BY fp").fetchall()
                          for t in tables], before)

    def test_the_play_log_is_backed_up_and_merged_back_once(self):
        from planner.playing import play_log
        when = dt.datetime(2026, 10, 3, 20, 0)
        play_log.record(when, "C:/m/a.mp3", "A", "a", "LW", "Deck A", 180.0)
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        self.assertIsNotNone(out)
        self.assertEqual(len(self.tables(out)["play_log"]), 1)
        play_log.record(when.replace(hour=21), "C:/m/b.mp3", "B", "b", "TG", "Deck A", 180.0)
        # Already here: counted as nothing new, and not doubled.
        self.assertEqual(upkeep.restore_user_data(out), (0, 0, 0, 0, 0))
        titles = [p.title for e in play_log.evenings() for p in play_log.plays(e)]
        self.assertEqual(titles, ["a", "b"])
        pdb.db().execute("DELETE FROM play_log WHERE title = 'a'")
        self.assertEqual(upkeep.restore_user_data(out), (0, 0, 1, 0, 0))

    def test_the_composer_goes_into_the_backup_and_back(self):
        from planner.playing import play_log
        play_log.record(dt.datetime(2026, 10, 3, 20, 0), "C:/m/a.mp3", "A", "a", "LW",
                        "Deck A", 180.0, composer="Gade")
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        pdb.db().execute("DELETE FROM play_log")
        self.assertEqual(upkeep.restore_user_data(out), (0, 0, 1, 0, 0))
        got = [p.composer for e in play_log.evenings() for p in play_log.plays(e)]
        self.assertEqual(got, ["Gade"])

    def test_the_list_folder_goes_into_the_backup_and_back(self):
        """Review 12-07 F45: restore named the columns and left this one out."""
        from planner.playing import play_log
        play_log.record(dt.datetime(2026, 10, 3, 20, 0), "C:/m/a.mp3", "A", "a", "LW",
                        "Deck A", 180.0, list_folder="D:/Turniere/Hamburg")
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        pdb.db().execute("DELETE FROM play_log")
        self.assertEqual(upkeep.restore_user_data(out), (0, 0, 1, 0, 0))
        got = [p.list_folder for e in play_log.evenings() for p in play_log.plays(e)]
        self.assertEqual(got, ["D:/Turniere/Hamburg"])

    @unittest.skipUnless(sys.platform == "win32", "UNC shares and drive letters are Windows'")
    def test_a_backup_on_a_network_share_is_read(self):
        """Review 12-07 F53: as_uri() made file://srv/share/..., which SQLite
        reads as a host name, so the backup was 'no user data backup'."""
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        unc = Path("\\\\localhost\\" + out.drive[0] + "$" + str(out)[2:])
        if not unc.exists():
            self.skipTest("no admin share on this machine")
        self.assertEqual(upkeep.restore_user_data(unc)[0], 1)

    @unittest.skipUnless(sys.platform == "win32", "UNC shares and drive letters are Windows'")
    def test_a_share_path_becomes_a_uri_without_a_host(self):
        self.assertEqual(upkeep.read_only_uri(Path("\\\\srv\\share\\m.db")),
                         "file:////srv/share/m.db?mode=ro")
        self.assertEqual(upkeep.read_only_uri(Path("C:\\m\\a b.db")),
                         "file:///C:/m/a%20b.db?mode=ro")

    def test_restore_reads_a_backup_from_before_the_composer(self):
        from planner.playing import play_log
        play_log.record(dt.datetime(2026, 10, 3, 20, 0), "C:/m/a.mp3", "A", "a", "LW",
                        "Deck A", 180.0)
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        with contextlib.closing(sqlite3.connect(out)) as c:
            c.execute("ALTER TABLE play_log DROP COLUMN composer")
            c.commit()
        pdb.db().execute("DELETE FROM play_log")
        self.assertEqual(upkeep.restore_user_data(out), (0, 0, 1, 0, 0))

    def test_restore_reads_a_backup_from_before_the_play_log(self):
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        with contextlib.closing(sqlite3.connect(out)) as c:
            c.execute("DROP TABLE play_log")
            c.commit()
        self.assertEqual(upkeep.restore_user_data(out), (1, 1, 0, 0, 0))

    def test_kid_flags_go_into_the_backup_and_back_and_follow_the_audio(self):
        """Marcel 2026-12-01: kid flags belong in the daily backup, so a merge
        that replaces them can be undone."""
        from planner.lyrics import store
        c = self.conn
        store.set_kid_override("fp4", True)
        store.set_kid_override("fp5", False)
        c.execute("INSERT INTO audio_fps (fp, afp) VALUES ('fp4', 'a4')")
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        self.assertIsNotNone(out)   # kid flags alone are worth a backup
        got = self.tables(out)
        self.assertEqual(got["lyrics_override"], [("fp4", 1), ("fp5", 0)])
        self.assertEqual(got["audio_fps"], [("fp4", "a4")])
        c.execute("DELETE FROM lyrics_override")
        c.execute("INSERT INTO audio_fps (fp, afp) VALUES ('fp4b', 'a4')")
        self.assertEqual(upkeep.restore_user_data(out), (0, 0, 0, 2, 0))
        self.assertEqual(store.kid_overrides(), {"fp4": True, "fp4b": True, "fp5": False})

    def test_restore_reads_a_backup_from_before_the_kid_flags(self):
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        with contextlib.closing(sqlite3.connect(out)) as c:
            c.execute("DROP TABLE IF EXISTS lyrics_override")
            c.commit()
        self.assertEqual(upkeep.restore_user_data(out), (1, 1, 0, 0, 0))

    def test_excluded_titles_go_into_the_backup_and_back_and_follow_the_audio(self):
        """A title left out of lyrics runs by hand is the operator's decision,
        like a kid flag (REVIEW 2026-12-07): the backup keeps it. Restored, it
        never hides a transcript that has worked since."""
        c = self.conn
        c.executemany("INSERT INTO lyrics (fp, status) VALUES (?, ?)",
                      [("fp6", "excluded"), ("fp7", "failed")])
        c.execute("INSERT INTO audio_fps (fp, afp) VALUES ('fp6', 'a6')")
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        self.assertIsNotNone(out)   # an exclusion alone is worth a backup
        got = self.tables(out)
        self.assertEqual(got["lyrics_excluded"], [("fp6",)])
        self.assertEqual(got["audio_fps"], [("fp6", "a6")])
        c.execute("DELETE FROM lyrics")
        c.executemany("INSERT INTO lyrics (fp, status) VALUES (?, ?)",
                      [("fp6b", "failed"), ("fp6c", "ok")])
        c.executemany("INSERT INTO audio_fps (fp, afp) VALUES (?, 'a6')", [("fp6b",), ("fp6c",)])
        self.assertEqual(upkeep.restore_user_data(out).excluded, 1)
        self.assertEqual(dict(c.execute("SELECT fp, status FROM lyrics")),
                         {"fp6": "excluded", "fp6b": "excluded", "fp6c": "ok"})

    def test_restore_reads_a_backup_from_before_the_exclusions(self):
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        with contextlib.closing(sqlite3.connect(out)) as c:
            c.execute("DROP TABLE IF EXISTS lyrics_excluded")
            c.commit()
        self.assertEqual(upkeep.restore_user_data(out), (1, 1, 0, 0, 0))

    def test_restore_refuses_a_file_that_is_no_backup(self):
        bad = self.dir / "bad.db"
        bad.write_text("not a database")
        with self.assertRaises(ValueError):
            upkeep.restore_user_data(bad)


class BackupFolderTest(unittest.TestCase):
    """Settings can send the backups to a folder of one's own - a Dropbox
    folder, so they live off this PC."""

    setUp = UserBackupTest.setUp
    fill = UserBackupTest.fill

    def configure(self, folder):
        self.addCleanup(upkeep.apply_settings, {})
        upkeep.apply_settings({"backup_dir": str(folder)})

    def test_a_configured_folder_takes_the_backups(self):
        dropbox = self.dir / "Dropbox" / "DancePlaylist"
        self.configure(dropbox)
        self.fill()
        with mock.patch.object(upkeep.platform, "node", return_value="LAPTOP"):
            out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        self.assertEqual(out, dropbox / "LAPTOP" / "user-data-2026-10-09.db")
        self.assertFalse(self.backups.exists())

    def test_two_pcs_sharing_the_folder_keep_their_own(self):
        """Dropbox syncs the folder to every PC: one PC's backup of the day must
        not overwrite another's, nor its rotation delete them."""
        dropbox = self.dir / "Dropbox"
        self.configure(dropbox)
        self.fill()
        with mock.patch.object(upkeep.platform, "node", return_value="DESKTOP"):
            theirs = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        with mock.patch.object(upkeep.platform, "node", return_value="LAPTOP"):
            for day in range(9, 20):
                upkeep.backup_user_data(today=dt.date(2026, 10, day))
        self.assertTrue(theirs.exists())
        self.assertEqual(len(list((dropbox / "LAPTOP").glob("user-data-*.db"))),
                         upkeep.BACKUPS_KEPT)

    def test_an_empty_setting_keeps_them_next_to_the_database(self):
        self.configure("  ")
        self.fill()
        out = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        self.assertEqual(out, self.backups / "user-data-2026-10-09.db")


class ExportDatabaseTest(unittest.TestCase):
    """📤 The whole database as one file, for 🔀 Merge on another PC. Marcel
    2026-12-01: "i miss an export dataabse function under settings"."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_export_db_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        conn = pdb.db()
        conn.execute("INSERT INTO tag_edits (fp, rating) VALUES ('fp1', 5)")
        conn.execute("INSERT INTO loudness (fp, lufs) VALUES ('fp1', -18.0)")

    # ===== Acceptance criteria =====
    def test_the_export_holds_the_analysis_and_the_user_data(self):
        out = self.dir / "export" / "copy.db"
        upkeep.export_database(out)
        with contextlib.closing(sqlite3.connect(out)) as c:
            self.assertEqual(c.execute("SELECT lufs FROM loudness").fetchall(), [(-18.0,)])
            self.assertEqual(c.execute("SELECT rating FROM tag_edits").fetchall(), [(5,)])

    # ===== Core behavior =====
    def test_an_older_export_is_replaced_and_no_part_file_is_left(self):
        out = self.dir / "copy.db"
        out.write_bytes(b"old")
        upkeep.export_database(out)
        self.assertNotEqual(out.read_bytes()[:3], b"old")
        self.assertEqual(list(self.dir.glob("*.part")), [])

    def test_the_database_itself_is_refused_as_the_target(self):
        with self.assertRaises(ValueError):
            upkeep.export_database(self.dir / "scratch.db")


if __name__ == "__main__":
    unittest.main()
