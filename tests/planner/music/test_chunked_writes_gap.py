"""A long scan leaves the other writers a turn between its chunks.

Run:  .venv/Scripts/python.exe -m pytest tests/planner/music/test_chunked_writes_gap.py -n0

ChunkedWrites committed and took the write lock back at once. A writer in
SQLite's busy wait (the play log, a tag edit, the player on the same file)
retries on its own clock and kept landing inside the next chunk: in a probe
every one of five writes gave up with 'database is locked'.
"""
import shutil
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import planner.music.db as pdb
from tests.db_support import use_scratch_db


class WriterDuringAScanTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_gap_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.db_path = use_scratch_db(self, self.dir / "scratch.db")
        pdb.db().execute("CREATE TABLE IF NOT EXISTS probe (x)")
        patcher = mock.patch.object(pdb, "COMMIT_EVERY", 5)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _scan_until(self, stop):
        with pdb.ChunkedWrites() as writes:
            while not stop.is_set():
                writes.step()
                pdb.db().execute("INSERT INTO probe VALUES (1)")
                time.sleep(0.001)

    # ===== Core behavior =====
    def test_another_connection_gets_its_write_in(self):
        stop = threading.Event()
        scan = threading.Thread(target=self._scan_until, args=(stop,))
        scan.start()
        self.addCleanup(scan.join)
        self.addCleanup(stop.set)
        time.sleep(0.2)
        other = sqlite3.connect(str(self.db_path), timeout=1.5)
        self.addCleanup(other.close)
        self.assertEqual(self._write_once(other), "written")

    @staticmethod
    def _write_once(conn):
        try:
            conn.execute("INSERT INTO probe VALUES (2)")
            conn.commit()
        except sqlite3.OperationalError as exc:
            return str(exc)
        return "written"


if __name__ == "__main__":
    unittest.main()
