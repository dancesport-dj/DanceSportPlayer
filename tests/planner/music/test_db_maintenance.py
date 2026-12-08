#!/usr/bin/env python3
"""🧹 Clean up database: what it must throw away, and what it must not.

Run:  py -m unittest tests.planner.music.test_db_maintenance -v

The cleanup deletes rows and then VACUUMs, so it points at a scratch database
here — `AUDIO_DB_FILE` is a module global with no env override, and the real one
is the user's whole analysed library.

The rule it follows: a row is stale when nothing on disk points at it any more.
For the content-addressed tables that means "no live fingerprint", for the
playlist index "no such folder", and the expensive rows of a file that is still
there must survive untouched — re-measuring them costs hours.
"""

import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_maint_"))

import planner.music.db as pdb
import planner.music.db_upkeep as upkeep
from planner.music import audio_cache
from tests.db_support import use_scratch_db


class MaintenanceTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_maint_db_"))
        use_scratch_db(self, self.dir / "scratch.db")
        self.conn = pdb.db()
        # embeddings lives in planner/music/embeddings.py, so a bare DB has no such table
        self.conn.execute("CREATE TABLE IF NOT EXISTS embeddings ("
                          "  fp TEXT NOT NULL, model TEXT NOT NULL, vec BLOB NOT NULL,"
                          "  PRIMARY KEY (fp, model))")

    # ── fixtures ────────────────────────────────────────────────────────────
    def _track(self, name: str, fp: str, on_disk: bool = True) -> str:
        """A registered file, with the analysis a real one accumulates."""
        path = self.dir / name
        if on_disk:
            path.write_bytes(b"music")
        fid = self.conn.execute("INSERT INTO files (path) VALUES (?)",
                                (str(path),)).lastrowid
        self.conn.execute(
            "INSERT INTO fingerprints (file_id, mtime, fp) VALUES (?, ?, ?)",
            (fid, 1.0, fp))
        self.conn.execute("INSERT INTO features (fp, bpm, centroid, rms, mfcc) "
                          "VALUES (?, ?, ?, ?, ?)", (fp, 120.0, 1.0, 0.5, b"\x00" * 8))
        self.conn.execute("INSERT INTO loudness (fp, lufs) VALUES (?, ?)", (fp, -14.0))
        self.conn.execute("INSERT INTO audio_fps (fp, afp) VALUES (?, ?)",
                          (fp, f"audio-of-{fp}"))
        self.conn.execute("INSERT INTO embeddings (fp, model, vec) VALUES (?, ?, ?)",
                          (fp, "chroma2dftm", b"\x00" * 16))
        return str(path)

    def _playlist_root(self, name: str, on_disk: bool) -> str:
        root = self.dir / name
        if on_disk:
            root.mkdir()
        self.conn.execute(
            "INSERT INTO playlist_index (root, pl_id, sig, cls, mkeys) "
            "VALUES (?, ?, ?, ?, ?)", (str(root), f"{root}/a.m3u", "sig", None, "k"))
        self.conn.execute("INSERT INTO app_meta (key, value) VALUES (?, ?)",
                          (f"playlist_index_dance:{root}", "3:digest"))
        return str(root)

    def _rows(self, table: str) -> list:
        return self.conn.execute(f"SELECT * FROM {table}").fetchall()

    def _digest_keys(self) -> list:
        return [k for (k,) in self.conn.execute(
            "SELECT key FROM app_meta WHERE key LIKE 'playlist_index_dance:%'")]

    # ── content-addressed side of the DB ────────────────────────────────────
    def test_a_deleted_track_takes_its_whole_analysis_with_it(self):
        self._track("gone.mp3", "fp-dead", on_disk=False)
        res = upkeep.db_maintenance()
        for table in ("features", "loudness", "embeddings", "fingerprints", "files"):
            self.assertEqual(self._rows(table), [], f"{table} kept a dead row")
        self.assertEqual(res["removed"]["files"], 1)

    def test_a_manual_highlight_survives_its_fingerprint_going_stale(self):
        """A mark the user set by hand is not recomputable, so it is not pruned."""
        self.conn.execute("INSERT INTO pd_highlights (fp, times, manual) VALUES "
                          "('fp-old-auto', '[1]', 0), ('fp-old-hand', '[2]', 1)")
        upkeep.db_maintenance()
        self.assertEqual([fp for (fp,) in self.conn.execute("SELECT fp FROM pd_highlights")],
                         ["fp-old-hand"])

    def test_a_json_cell_that_is_not_a_list_is_ignored_on_load(self):
        self.conn.execute("INSERT INTO pd_highlights (fp, times, manual) VALUES ('a', '{}', 0)")
        self.conn.execute("INSERT INTO silences (fp, spans) VALUES ('a', '5')")
        cache = audio_cache.AudioCache()
        self.assertEqual(cache.pd_hl, {})
        self.assertEqual(cache.silences, {})

    def test_the_audio_fingerprint_of_a_deleted_track_goes_too(self):
        """It only exists to re-attach that fp's rows, which have just been dropped."""
        self._track("gone.mp3", "fp-dead", on_disk=False)
        res = upkeep.db_maintenance()
        self.assertEqual(self._rows("audio_fps"), [])
        self.assertEqual(res["removed"]["audio_fps"], 1)

    def test_the_audio_fingerprint_of_kept_user_data_stays(self):
        """Review 2026-11-29: in-app tag edits and hand-set PD marks outlive
        their track, but the audio_fps row they re-attach by went. A track
        that came back re-tagged could no longer find its edits and marks."""
        self._track("edited.mp3", "fp-edit", on_disk=False)
        self._track("marked.mp3", "fp-mark", on_disk=False)
        self.conn.execute("INSERT INTO tag_edits (fp, rating) VALUES ('fp-edit', 5)")
        self.conn.execute("INSERT INTO pd_highlights (fp, times, manual) "
                          "VALUES ('fp-mark', '[30]', 1)")
        upkeep.db_maintenance()
        self.assertEqual(sorted(fp for fp, _afp in self._rows("audio_fps")),
                         ["fp-edit", "fp-mark"])

    def test_the_audio_fingerprint_of_a_hand_set_kid_flag_stays(self):
        """Marcel 2026-12-04: hand-made lyrics flags are kept. The flag row
        outlived its track, but the audio_fps row it re-attaches by went, so a
        track that came back re-tagged lost its flag."""
        from planner.lyrics import store
        self._track("flagged.mp3", "fp-kid", on_disk=False)
        store.set_kid_override("fp-kid", True)
        upkeep.db_maintenance()
        self.assertEqual([fp for fp, _afp in self._rows("audio_fps")], ["fp-kid"])
        self.assertTrue(store.kid_override("fp-kid"))

    def test_the_lyrics_of_a_title_no_longer_in_the_library_go(self):
        """Review item 6, Marcel: the transcript, its word index, the AI's kid
        check and the translation go with the title. The kid flag set by hand
        stays, like a hand-set highlight."""
        from planner.lyrics import store
        self._track("gone.mp3", "fp-dead", on_disk=False)
        self._track("here.mp3", "fp-live")
        for fp in ("fp-dead", "fp-live"):
            store.put(fp, store.Lyrics(text=f"moonlight serenade {fp}"))
            store.put_ai(fp, "model", {"kid": 0.1})
            store.put_translation(fp, "text", "english")
        store.set_kid_override("fp-dead", True)
        res = upkeep.db_maintenance()
        for table in ("lyrics", "lyrics_ai", "lyrics_translation"):
            self.assertEqual([fp for (fp,) in self.conn.execute(f"SELECT fp FROM {table}")],
                             ["fp-live"], table)
        self.assertEqual(res["removed"]["lyrics"], 1)
        self.assertEqual(store.search("moonlight"), {"fp-live"})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM lyrics_fts").fetchone()[0], 1)
        self.assertTrue(store.kid_override("fp-dead"))

    def test_a_title_left_out_of_lyrics_runs_by_hand_stays_left_out(self):
        """Review 2026-12-04: the exclusion is the operator's choice, like the
        kid flag. Pruned while the share was not mounted, the file that hangs
        the transcriber came back and cost its full wait on every run again."""
        from planner.lyrics import store
        self._track("hangs.mp3", "fp-hangs", on_disk=False)
        store.put("fp-hangs", store.Lyrics(text="", status=store.STATUS_FAILED))
        store.exclude(["fp-hangs"])
        upkeep.db_maintenance()
        self.assertEqual(store.get("fp-hangs").status, store.STATUS_EXCLUDED)
        self.assertEqual([fp for fp, _afp in self._rows("audio_fps")], ["fp-hangs"])

    def test_a_track_that_is_still_there_keeps_everything(self):
        """Re-measuring costs hours — over-deleting is the expensive mistake here."""
        self._track("here.mp3", "fp-live")
        upkeep.db_maintenance()
        for table in ("features", "loudness", "embeddings", "audio_fps",
                      "fingerprints", "files"):
            self.assertEqual(len(self._rows(table)), 1, f"{table} lost a live row")

    def test_the_vectors_of_a_retired_model_go_even_for_a_live_track(self):
        """MERT replaced OpenL3, and the CLAP text search is gone: nothing reads
        their vectors any more, yet every analysed title still carried them."""
        self._track("here.mp3", "fp-live")
        for model in ("openl3", "clap_audio", "mert"):
            self.conn.execute("INSERT INTO embeddings (fp, model, vec) VALUES (?, ?, ?)",
                              ("fp-live", model, b"\x00" * 16))
        res = upkeep.db_maintenance()
        self.assertEqual(sorted(m for (m,) in self.conn.execute(
            "SELECT model FROM embeddings")), ["chroma2dftm", "mert"])
        self.assertEqual(res["removed"]["embeddings"], 2)

    # ── playlist index ──────────────────────────────────────────────────────
    def test_a_playlist_folder_that_is_gone_loses_its_index(self):
        self._playlist_root("old_tournaments", on_disk=False)
        res = upkeep.db_maintenance()
        self.assertEqual(self._rows("playlist_index"), [])
        self.assertEqual(res["removed"]["playlist_index"], 1)

    def test_the_dance_digest_does_not_outlive_the_index_it_belongs_to(self):
        """The immortal row: the digest key is only ever cleaned by walking the
        roots still present IN playlist_index, so one whose rows were already
        dropped could never be reached again (1,285 of these had piled up)."""
        root = self.dir / "vanished"
        self.conn.execute("INSERT INTO app_meta (key, value) VALUES (?, ?)",
                          (f"playlist_index_dance:{root}", "3:digest"))
        res = upkeep.db_maintenance()
        self.assertEqual(self._digest_keys(), [])
        self.assertEqual(res["removed"]["app_meta"], 1)

    def test_a_playlist_folder_that_is_still_there_is_left_alone(self):
        self._playlist_root("turniere", on_disk=True)
        upkeep.db_maintenance()
        self.assertEqual(len(self._rows("playlist_index")), 1)
        self.assertEqual(len(self._digest_keys()), 1)

    def test_settings_rows_are_not_playlist_keys(self):
        """app_meta also holds real settings — only the path-keyed ones are pruned."""
        self.conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES (?, ?)",
                          ("dance_detect_version", "7"))
        upkeep.db_maintenance()
        self.assertEqual(
            self.conn.execute("SELECT value FROM app_meta WHERE key = ?",
                              ("dance_detect_version",)).fetchone()[0], "7")

    def test_an_unplugged_drive_is_not_a_deleted_folder(self):
        """The playlist tree lives on an external drive — "not there" while the
        drive is out must not throw away a whole tournament index."""
        free = next((d for d in "QYZ" if not Path(f"{d}:\\").exists()), None)
        if free is None:
            self.skipTest("no free drive letter to stand in for an unplugged disk")
        self.assertFalse(upkeep._vanished(Path(f"{free}:\\Turniere")))
        self.assertTrue(upkeep._vanished(self.dir / "definitely-not-here"))

    def test_build_all_keeps_the_rows_of_a_track_on_an_unplugged_drive(self):
        """🔨 Build ALL runs cleanup_orphans with no abort guard, and it took
        "not there" for "deleted" — every file, fingerprint and metadata row
        of the music drive went the moment it was run with F: out."""
        free = next((d for d in "QYZ" if not Path(f"{d}:\\").exists()), None)
        if free is None:
            self.skipTest("no free drive letter to stand in for an unplugged disk")
        fid = self.conn.execute("INSERT INTO files (path) VALUES (?)",
                                (f"{free}:\\tanzcds\\LW\\Mondschein.mp3",)).lastrowid
        self.conn.execute(
            "INSERT INTO fingerprints (file_id, mtime, fp) VALUES (?, ?, ?)",
            (fid, 1.0, "fp-away"))
        self._track("gone.mp3", "fp-dead", on_disk=False)
        removed = upkeep.cleanup_orphans()
        self.assertEqual(removed["files"], 1)
        self.assertEqual([fp for (_i, _m, fp) in
                          self.conn.execute("SELECT file_id, mtime, fp FROM fingerprints")],
                         ["fp-away"])

    # ── the guard that protects the whole library ───────────────────────────
    def test_an_unmounted_music_drive_aborts_instead_of_wiping_the_library(self):
        for i in range(200):
            self._track(f"gone{i}.mp3", f"fp{i}", on_disk=False)
        with self.assertRaises(RuntimeError):
            upkeep.db_maintenance()
        self.assertEqual(len(self._rows("features")), 200)

    def test_a_small_library_on_an_unmounted_drive_is_protected_too(self):
        """#39: the abort needed more than 100 missing files, so a library of
        100 or fewer was wiped the first time its drive was out."""
        for i in range(20):
            self._track(f"gone{i}.mp3", f"fp{i}", on_disk=False)
        with self.assertRaises(RuntimeError):
            upkeep.db_maintenance()
        self.assertEqual(len(self._rows("features")), 20)

    def test_build_all_does_not_wipe_a_library_whose_folder_is_there_but_empty(self):
        """Build ALL calls cleanup_orphans alone, without db_maintenance's guard.
        A drive that is mounted with the music gone from it (an empty share, a
        renamed folder) answers for its drive, so every row read as deleted."""
        for i in range(200):
            self._track(f"gone{i}.mp3", f"fp{i}", on_disk=False)
        with self.assertRaises(RuntimeError):
            upkeep.cleanup_orphans()
        self.assertEqual(len(self._rows("files")), 200)
        self.assertEqual(len(self._rows("fingerprints")), 200)

    def test_a_few_deleted_files_are_still_cleaned(self):
        for i in range(30):
            self._track(f"here{i}.mp3", f"fp-live{i}")
        for i in range(3):
            self._track(f"gone{i}.mp3", f"fp-dead{i}", on_disk=False)
        self.assertEqual(upkeep.cleanup_orphans()["files"], 3)
        self.assertEqual(len(self._rows("files")), 30)

    def test_a_library_that_lost_half_its_files_is_not_cleaned_silently(self):
        for i in range(20):
            self._track(f"here{i}.mp3", f"fp-live{i}")
        for i in range(21):
            self._track(f"gone{i}.mp3", f"fp-dead{i}", on_disk=False)
        with self.assertRaises(RuntimeError):
            upkeep.cleanup_orphans()
        self.assertEqual(len(self._rows("files")), 41)

    def test_it_reports_what_it_freed(self):
        self._track("here.mp3", "fp-live")
        res = upkeep.db_maintenance()
        self.assertGreater(res["size_before"], 0)
        self.assertGreater(res["size_after"], 0)
        self.assertIn("audio_fps", res["removed"])

    # ── next to a running library scan ──────────────────────────────────────
    def test_it_gets_the_database_while_a_library_scan_writes(self):
        """The scan's ChunkedWrites took the write lock back the moment it
        committed a chunk, so the cleanup's busy wait never got a turn and it
        gave up with 'database is locked'."""
        self._track("gone.mp3", "fp-dead", on_disk=False)
        self.conn.execute("PRAGMA busy_timeout = 500")   # 10 s in the app
        writing = threading.Event()
        stop = threading.Event()

        def scan():
            with pdb.ChunkedWrites() as writes:
                n = 0
                while not stop.is_set():
                    writes.step()
                    pdb.db().execute("INSERT OR REPLACE INTO app_meta (key, value) "
                                      "VALUES ('scan', ?)", (str(n),))
                    n += 1
                    writing.set()

        scanner = threading.Thread(target=scan)
        scanner.start()
        self.addCleanup(scanner.join)
        self.addCleanup(stop.set)
        self.assertTrue(writing.wait(5))
        res = upkeep.db_maintenance()
        self.assertEqual(res["removed"]["files"], 1)

    # ── the orphan cleanup on its own ───────────────────────────────────────
    def test_an_orphan_cleanup_that_fails_half_way_deletes_nothing(self):
        """Each DELETE committed on its own, so an error after the files rows
        went left their scan_meta and the rest behind, half cleaned."""
        self._track("gone.mp3", "fp-dead", on_disk=False)
        conn = self.conn

        class Flaky:
            def __getattr__(self, name):
                return getattr(conn, name)

            def executemany(self, sql, rows):
                if "scan_meta" in sql:
                    raise OSError("disk full")
                return conn.executemany(sql, rows)

        with mock.patch.object(upkeep, "db", return_value=Flaky()), self.assertRaises(OSError):
            upkeep.cleanup_orphans()
        self.assertEqual(len(self._rows("files")), 1)
        self.assertEqual(len(self._rows("fingerprints")), 1)

    def test_the_drive_of_missing_files_is_checked_once(self):
        for i in range(3):
            self._track(f"gone{i}.mp3", f"fp{i}", on_disk=False)
        anchor = Path(self.dir.anchor)
        real_exists = Path.exists
        anchor_checks = []

        def exists(path, *a, **kw):
            if path == anchor:
                anchor_checks.append(path)
            return real_exists(path, *a, **kw)

        with mock.patch.object(Path, "exists", exists):
            removed = upkeep.cleanup_orphans()
        self.assertEqual(removed["files"], 3)
        self.assertEqual(len(anchor_checks), 1)

    def test_maintenance_looks_at_each_registered_file_once(self):
        """Review appendix A: the mount guard stat'ed every path, then the
        orphan cleanup stat'ed every path again."""
        kept = self._track("kept.mp3", "fp-kept")
        gone = self._track("gone.mp3", "fp-gone", on_disk=False)
        real_exists = Path.exists
        checked = []

        def exists(path, *a, **kw):
            if str(path) in (kept, gone):
                checked.append(str(path))
            return real_exists(path, *a, **kw)

        with mock.patch.object(Path, "exists", exists):
            result = upkeep.db_maintenance()
        self.assertEqual(result["removed"]["files"], 1)
        self.assertEqual(sorted(checked), sorted([kept, gone]))

    # ── one commit, not one per row ─────────────────────────────────────────
    def test_no_delete_commits_on_its_own(self):
        """The connection autocommits, so every row the side-table and
        playlist-index deletes dropped was a commit of its own."""
        self._track("here.mp3", "fp-live")
        for i in range(3):
            self.conn.execute("INSERT INTO loudness (fp, lufs) VALUES (?, ?)",
                              (f"fp-stale{i}", -14.0))
            self._playlist_root(f"old{i}", on_disk=False)
        lone = []
        conn = self.conn
        conn.set_trace_callback(
            lambda sql: lone.append(sql) if sql.lstrip().upper().startswith("DELETE")
            and not conn.in_transaction else None)
        self.addCleanup(conn.set_trace_callback, None)
        res = upkeep.db_maintenance()
        self.assertEqual(res["removed"]["loudness"], 3)
        self.assertEqual(res["removed"]["playlist_index"], 3)
        self.assertEqual(lone, [])


class BulkWritesHeldTest(unittest.TestCase):
    """The hold is taken by Database maintenance; two holds that overlap (one
    inside the other, or two threads) must not free the writers early."""

    def test_a_nested_hold_keeps_the_writers_held_until_the_outer_one_ends(self):
        with pdb.bulk_writes_held():
            with pdb.bulk_writes_held():
                self.assertFalse(pdb.BULK_WRITES_FREE.is_set())
            self.assertFalse(pdb.BULK_WRITES_FREE.is_set())
        self.assertTrue(pdb.BULK_WRITES_FREE.is_set())

    def test_overlapping_holds_on_two_threads_free_the_writers_once_both_end(self):
        inner_in, outer_done = threading.Event(), threading.Event()

        def other():
            with pdb.bulk_writes_held():
                inner_in.set()
                outer_done.wait(5)

        with pdb.bulk_writes_held():
            t = threading.Thread(target=other)
            t.start()
            inner_in.wait(5)
        self.assertFalse(pdb.BULK_WRITES_FREE.is_set())   # the other still holds
        outer_done.set()
        t.join(5)
        self.assertTrue(pdb.BULK_WRITES_FREE.is_set())

    def test_an_error_inside_still_frees_the_writers(self):
        with self.assertRaises(RuntimeError), pdb.bulk_writes_held():
            with pdb.bulk_writes_held():
                raise RuntimeError("boom")
        self.assertTrue(pdb.BULK_WRITES_FREE.is_set())


if __name__ == "__main__":
    unittest.main(verbosity=2)
