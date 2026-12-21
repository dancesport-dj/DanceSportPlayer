#!/usr/bin/env python3
"""A worker thread's database connection is closed when the thread ends.

Run:  py -m unittest tests.planner.music.test_db_thread_close -v

Every thread gets its own connection (planner.music.db.db). Left to the garbage
collector, a connection is closed late, with an "unclosed database"
ResourceWarning, and under pytest --cov the recorded warning kept the file
open until the end of the run.
"""
import sqlite3
import threading
import unittest
from unittest import mock

from PySide6.QtCore import QThread

from planner.music import db as pdb
from tests.qt_test_support import qapp


def _is_closed(conn: sqlite3.Connection) -> bool:
    try:
        conn.total_changes
    except sqlite3.ProgrammingError as exc:
        return "closed" in str(exc)
    return False


class ThreadConnectionCloseTest(unittest.TestCase):

    def test_a_python_thread_closes_its_connection_at_the_end(self):
        conns = []

        def work():
            conns.append(pdb.db())
            conns[0].execute("SELECT 1").fetchall()
        t = threading.Thread(target=work)
        t.start()
        t.join()
        self.assertTrue(_is_closed(conns[0]))

    def test_a_qthread_closes_its_connection_at_the_end(self):
        qapp()
        conns = []

        class Worker(QThread):
            def run(self):
                conns.append(pdb.db())
                conns[0].execute("SELECT 1").fetchall()
        w = Worker()
        w.start()
        self.assertTrue(w.wait(10000))
        self.assertTrue(_is_closed(conns[0]))

    def test_the_main_threads_connection_stays_open(self):
        conn = pdb.db()
        # Joined: left running, the thread opened whatever file the next test
        # module had pointed AUDIO_DB_FILE at, and locked it mid-migration.
        other = threading.Thread(target=pdb.db)
        other.start()
        other.join()
        self.assertIs(pdb.db(), conn)
        self.assertFalse(_is_closed(conn))

    def test_the_closer_still_closes_after_the_module_is_cleared_at_exit(self):
        # At interpreter exit the module's globals can be None before the main
        # thread's DB_LOCAL is freed ("Exception ignored ... 'NoneType' object
        # has no attribute 'suppress'" after every window session).
        conn = sqlite3.connect(":memory:")
        closer = pdb._ThreadConnCloser(conn)
        with mock.patch.object(pdb, "contextlib", None), \
                mock.patch.object(pdb, "sqlite3", None):
            closer.__del__()
        self.assertTrue(_is_closed(conn))


if __name__ == "__main__":
    unittest.main()
