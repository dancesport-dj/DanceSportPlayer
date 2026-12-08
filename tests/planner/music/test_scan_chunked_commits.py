"""The library scan commits its cache rows in chunks, not one per row.

Run:  py -m unittest tests.planner.music.test_scan_chunked_commits -v

The audio DB connection is autocommit, so a cold scan paid a commit for every
INSERT: fingerprint, audio fingerprint, file id and scan row, about eight per
file (19k statements for 2.4k files). One transaction around the whole scan
would hold the write lock for minutes, longer than the 10 s the audio worker
waits for it. So the scan commits every few hundred files, and whatever it
wrote is committed when it is cancelled or fails.
"""
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import planner.music.db as pdb
import planner.music.library as library
from planner.music import audio_cache
from planner.music.library import MusicLibrary, ScanCancelled, ScanHooks
from tests.db_support import use_scratch_db

FILES = 29


class ScanChunkedCommitsTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_chunked_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.db_path = use_scratch_db(self, self.dir / "scratch.db")
        self.root = self.dir / "music" / "standardcd"
        self.root.mkdir(parents=True)
        for i in range(FILES):
            (self.root / f"Waltz {i} LW 29.mp3").write_bytes(bytes([i]) * 64)
        self.statements = []
        pdb.db().set_trace_callback(self.statements.append)
        patcher = mock.patch.object(pdb, "COMMIT_EVERY", 10)
        patcher.start()
        self.addCleanup(patcher.stop)

    def scan(self, **kw):
        MusicLibrary().scan(audio_cache.AudioCache(), music_dir=self.root.parent,
                            learn=False, interactive=False, hooks=ScanHooks(**kw))

    def rows_seen_by_another_connection(self):
        other = sqlite3.connect(str(self.db_path))
        try:
            return other.execute("SELECT COUNT(*) FROM scan_meta").fetchone()[0]
        finally:
            other.close()

    def test_writes_run_in_a_few_transactions(self):
        # A read that is late commits the chunk early, so the other writers are
        # not held up while it finishes. Under a full parallel run a 64-byte
        # file's read took that long; here every read counts as in time. A chunk
        # that runs past COMMIT_SECONDS commits early too: one 64-byte file took
        # 2.2 s under 8 workers, a fourth commit. Here only the count ends one.
        with mock.patch.object(library, "LOCKED_WAIT_SECS", 600), \
                mock.patch.object(pdb, "COMMIT_SECONDS", 600):
            self.scan()
        in_txn = False
        commits = 0
        for sql in self.statements:
            word = sql.split(None, 1)[0].upper()
            if word == "BEGIN":
                in_txn = True
            elif word == "COMMIT":
                in_txn = False
                commits += 1
            elif word in ("INSERT", "UPDATE", "DELETE"):
                self.assertTrue(in_txn, f"written outside a transaction: {sql}")
        # 29 files in chunks of 10: after file 10, after file 20, and at the end.
        self.assertEqual(commits, 3)
        self.assertEqual(self.rows_seen_by_another_connection(), FILES)

    def test_a_cancelled_scan_keeps_its_rows(self):
        # Polled before every file: asked "yes" the 25th time, it stops before the 25th.
        asked = []
        with self.assertRaises(ScanCancelled):
            self.scan(should_cancel=lambda: asked.append(1) or len(asked) >= 25)
        self.assertFalse(pdb.db().in_transaction)
        self.assertEqual(self.rows_seen_by_another_connection(), 24)

    def test_a_failed_scan_keeps_its_rows(self):
        # One file failing is skipped (#40); a failure of the scan itself, here
        # raised past the per-file guard, still ends it with the rows kept.
        orig = MusicLibrary._make_entry_or_none
        made = []

        def make_entry(lib, path, scan_cache, *rest):
            if len(made) == 5:
                raise RuntimeError("disk gone")
            made.append(path)
            return orig(lib, path, scan_cache, *rest)

        with mock.patch.object(MusicLibrary, "_make_entry_or_none", make_entry), self.assertRaises(RuntimeError):
            self.scan()
        self.assertFalse(pdb.db().in_transaction)
        self.assertEqual(self.rows_seen_by_another_connection(), 5)


if __name__ == "__main__":
    unittest.main()
