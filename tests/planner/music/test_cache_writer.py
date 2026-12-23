#!/usr/bin/env python3
"""💾 The audio cache's writes from the GUI thread do not wait out a scan's
lock (review 2026-12-03, P2).

Run:  .venv/Scripts/python.exe -m unittest tests.planner.music.test_cache_writer -v

Every thread has its own connection with a 10 s busy timeout. A loudness or
silence measurement put on the GUI thread while a scan held the write lock
froze the player for up to those 10 s. The in-memory mirror now takes the
value at once and the INSERT runs on planner.music.cache_writer's thread;
other threads keep writing inline on their own connection.

The suite runs every other test with DANCEPLAYLIST_SYNC_CACHE=1 (tests/
__init__.py). These tests put a writer with the thread switched on in place.
"""
import os
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from planner.music import cache_writer, raw_tags
from planner.music.audio_cache import AudioCache
from planner.music.db import db
from planner.music.scan_caches import ScanCache
from tests.db_support import use_scratch_db
from tests.planner.music.test_retag_reattach import AUDIO, _mp3, _v1

# Far below the connection's 10 s busy timeout, far above a dict update and a
# queue append: a call that waited for the lock cannot come in under it.
PROMPT_SECS = 2.0


class _HeldWriter:
    """A writer whose thread never comes: statements wait until someone
    flushes, then run on the flushing thread. Stands for a writer stuck
    behind a scan's lock, without timing anything."""

    def __init__(self):
        self.ops = []

    def post(self, sql, params=(), keep=False):
        self.ops.append((sql, params))

    def flush(self, timeout=10.0):
        while self.ops:
            db().execute(*self.ops.pop(0))
        return True


def _track(folder: Path, name: str) -> Path:
    p = folder / name
    p.write_bytes(name.encode() * 4096)
    return p


class CacheWriterTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_cache_writer_"))
        self.db_file = use_scratch_db(self, self.dir / "audio.db")
        self.writer = cache_writer.CacheWriter(inline=False)
        patcher = mock.patch.object(cache_writer, "CACHE_WRITER", self.writer)
        patcher.start()
        self.addCleanup(patcher.stop)
        # After use_scratch_db's cleanup is registered, so it runs first: the
        # writer must be done with this test's file before it is swapped back.
        self.addCleanup(self.writer.flush)
        self.cache = AudioCache()
        self.track = _track(self.dir, "a.mp3")

    def _hold_write_lock(self) -> sqlite3.Connection:
        """Another connection takes the write lock, as a scan's write does."""
        conn = sqlite3.connect(str(self.db_file), isolation_level=None)
        self.addCleanup(conn.close)
        conn.execute("BEGIN IMMEDIATE")
        return conn

    def _stored_lufs(self) -> list:
        conn = sqlite3.connect(str(self.db_file))
        try:
            return [r[0] for r in conn.execute("SELECT lufs FROM loudness")]
        finally:
            conn.close()

    @staticmethod
    def _locked_for(times: int):
        """A `db` whose first statements fail as after the busy timeout."""
        left = [times]

        def connection():
            if left[0] <= 0:
                return db()
            left[0] -= 1
            locked = sqlite3.OperationalError("database is locked")
            locked.sqlite_errorcode = sqlite3.SQLITE_BUSY
            return mock.Mock(execute=mock.Mock(side_effect=locked))
        return connection

    # ===== Acceptance criteria =====

    def test_a_gui_put_returns_while_another_writer_holds_the_lock(self):
        lock = self._hold_write_lock()
        started = time.monotonic()
        self.cache.put_lufs(self.track, -9.5, -0.3)
        self.cache.save()
        self.assertLess(time.monotonic() - started, PROMPT_SECS)
        self.assertEqual(self.cache.get_lufs(self.track), -9.5)
        lock.rollback()
        self.assertTrue(self.writer.flush(10))
        self.assertEqual(self._stored_lufs(), [-9.5])

    def test_the_fingerprint_rows_of_a_new_track_land_too(self):
        lock = self._hold_write_lock()
        self.cache.put_silences(self.track, [[0.0, 1.5]])
        lock.rollback()
        self.assertTrue(self.writer.flush(10))
        self.assertEqual(AudioCache().get_silences(self.track), [[0.0, 1.5]])

    def test_a_chromaprint_put_on_the_gui_thread_waits_in_the_queue(self):
        # Marcel, 2026-12-04 (P2 rest): the drop check's Chromaprints too.
        writer = _HeldWriter()
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            self.cache.put_chroma(self.track, [1, 2, 3, 4], 150.0)
            self.assertTrue(any("chroma_fps" in sql for sql, _ in writer.ops))
            writer.flush()
        self.assertEqual(list(self.cache.get_chroma(self.track).words), [1, 2, 3, 4])

    def test_the_audio_fingerprint_counts_include_the_queued_ones(self):
        # The index summary counted a track hashed a moment ago as not done.
        writer = _HeldWriter()
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            fp = self.cache.fingerprint(self.track)
            self.assertIn(fp, self.cache.audio_fp_keys())
            self.assertEqual(self.cache.coverage_counts([self.track])["audiofp"], 1)
            self.assertNotEqual(writer.ops, [])     # still queued, no wait for them

    def test_the_chromaprint_reads_include_the_queued_ones(self):
        writer = _HeldWriter()
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            self.cache.put_chroma(self.track, [1, 2, 3, 4], 150.0)
            fp = self.cache.fingerprint(self.track)
            self.assertIn(fp, self.cache.chroma_keys())
            self.assertEqual(self.cache.chroma_count(), 1)
            self.assertEqual(list(self.cache.all_chromas()[fp]), [1, 2, 3, 4])

    def test_a_tag_reread_on_the_gui_thread_waits_in_the_queue(self):
        # Review 12-07 F51: the 🏷 re-read forgets and puts the scan cache's
        # row on the GUI thread, which waited out a scan's lock.
        writer = _HeldWriter()
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            scan = ScanCache(self.cache)
            scan.forget(self.track)
            scan.put(self.track, {"title": "A"}, raw_tags.RawTags())
            self.assertEqual(
                {sql.split()[0] for sql, _ in writer.ops}, {"DELETE", "INSERT"})
            self.assertEqual(ScanCache(self.cache).get(self.track)["title"], "A")

    def test_a_worker_thread_writes_inline_on_its_own_connection(self):
        worker = threading.Thread(target=self.cache.put_lufs, args=(self.track, -7.0))
        worker.start()
        worker.join(10)
        self.assertEqual(self.writer.ops, [])
        self.assertIsNone(self.writer.thread)
        self.assertEqual(self._stored_lufs(), [-7.0])

    # ===== Core behavior =====

    def test_writes_land_in_the_order_they_were_put(self):
        lock = self._hold_write_lock()
        self.cache.put_lufs(self.track, -9.0)
        self.cache.put_lufs(self.track, -8.0)
        self.cache.put_pd_highlights(self.track, [1.0, 2.0, 3.0], manual=True)
        self.cache.clear_pd_highlights(self.track)
        lock.rollback()
        self.assertTrue(self.writer.flush(10))
        self.assertEqual(self._stored_lufs(), [-8.0])
        self.assertEqual(db().execute("SELECT COUNT(*) FROM pd_highlights").fetchone()[0], 0)

    def test_a_worker_detection_lands_after_a_clear_still_queued(self):
        # The GUI's clear waited in the queue while the batch detection wrote
        # its new highlights inline; the DELETE then wiped them on disk.
        writer = _HeldWriter()
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            self.cache.put_pd_highlights(self.track, [1.0, 2.0, 3.0])
            self.cache.clear_pd_highlights(self.track)
            worker = threading.Thread(target=self.cache.put_pd_highlights,
                                      args=(self.track, [4.0, 5.0, 6.0]))
            worker.start()
            worker.join(10)
            writer.flush()
        self.assertEqual(AudioCache().get_pd_highlights(self.track), [4.0, 5.0, 6.0])

    def test_a_failing_write_is_logged_and_costs_only_itself(self):
        with self.assertLogs("dancesport.db", "WARNING") as logs:
            self.writer.post("INSERT INTO no_such_table VALUES (?)", (1,))
            self.cache.put_lufs(self.track, -6.0)
            self.assertTrue(self.writer.flush(10))
        self.assertIn("💾 Audio cache write lost", logs.output[0])
        self.assertEqual(self._stored_lufs(), [-6.0])

    def test_a_hand_set_mark_waits_out_a_lock_longer_than_the_timeout(self):
        # Review 2026-12-22 MA6: the mark was dropped, and gone at the next start.
        self.cache.fingerprint(self.track)
        self.assertTrue(self.writer.flush(10))
        with mock.patch.object(cache_writer, "db", self._locked_for(2)):
            self.cache.put_pd_highlights(self.track, [1.0, 2.0, 3.0], manual=True)
            self.cache.put_lufs(self.track, -6.0)
            self.assertTrue(self.writer.flush(10))
        self.assertTrue(AudioCache().is_pd_manual(self.track))
        self.assertEqual(self._stored_lufs(), [-6.0])

    def test_a_removed_mark_waits_too(self):
        self.cache.put_pd_highlights(self.track, [1.0, 2.0, 3.0], manual=True)
        self.assertTrue(self.writer.flush(10))
        with mock.patch.object(cache_writer, "db", self._locked_for(2)):
            self.cache.clear_pd_highlights(self.track)
            self.assertTrue(self.writer.flush(10))
        self.assertFalse(AudioCache().is_pd_manual(self.track))

    def test_a_lock_that_never_goes_ends_in_an_error(self):
        self.cache.fingerprint(self.track)
        self.assertTrue(self.writer.flush(10))
        with mock.patch.object(cache_writer, "db", self._locked_for(10_000)), \
                self.assertLogs("dancesport.db", "ERROR") as logs:
            self.cache.put_pd_highlights(self.track, [1.0, 2.0, 3.0], manual=True)
            self.assertTrue(self.writer.flush(10))
        self.assertIn("pd_highlights", logs.output[0])

    def test_a_new_cache_sees_the_writes_still_queued(self):
        writer = _HeldWriter()
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            self.cache.put_lufs(self.track, -5.0)
            self.assertNotEqual(writer.ops, [])
            self.assertEqual(AudioCache().get_lufs(self.track), -5.0)

    def test_a_tag_edit_keeps_a_measurement_still_queued(self):
        # The old key's audio_fps and loudness rows wait in the queue while a
        # scan holds the lock; the re-tagged file must still find them.
        track = self.dir / "song.mp3"
        track.write_bytes(_mp3(AUDIO, front=120, id3v1=_v1(b"Old Title")))
        writer = _HeldWriter()
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            self.cache.put_lufs(track, -14.5)
            track.write_bytes(_mp3(AUDIO, front=900, id3v1=_v1(b"New Title")))
            st = track.stat()
            os.utime(track, (st.st_atime, st.st_mtime + 60))
            self.assertEqual(self.cache.get_lufs(track), -14.5)

    # ===== Coverage and null checks =====

    def test_flush_with_nothing_queued_returns_at_once(self):
        self.assertTrue(self.writer.flush(0))

    def test_an_inline_writer_writes_on_the_caller_thread(self):
        writer = cache_writer.CacheWriter(inline=True)
        with mock.patch.object(cache_writer, "CACHE_WRITER", writer):
            self.cache.put_lufs(self.track, -4.0)
        self.assertIsNone(writer.thread)
        self.assertEqual(self._stored_lufs(), [-4.0])


if __name__ == "__main__":
    unittest.main()
