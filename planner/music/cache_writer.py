"""💾 The audio cache's writes from the GUI thread, carried out on a thread of
their own.

Every thread has its own connection to the shared database (planner.music.db.db),
which waits out another writer's lock for up to its 10 s busy timeout. A scan or
an analysis run holds that lock again and again, so an INSERT on the GUI thread
(a loudness or silence measurement put while the music plays) could freeze the
player for seconds. AudioCache keeps updating its in-memory mirrors at once and
hands the statement to this writer, which runs them in order on its own thread.

Not a daemon, but the quit (exit_app) ends in os._exit, which joins no thread:
the window's closeEvent flushes the writer before its backup. The thread ends
whenever the queue is empty, so its connection is closed with it and the next
burst opens the database the test suite currently points at.
"""
import logging
import os
import sqlite3
import threading

from planner.music.db import db

log = logging.getLogger("dancesport.db")

# How often a write the user made by hand is tried while the database stays
# locked; each try waits out the 10 s busy timeout, so about five minutes.
KEEP_TRIES = 30


class CacheWriter:
    """Runs (sql, params) statements on a background thread, first in, first
    out. `inline` runs them on the caller's thread instead: the test suite sets
    DANCEPLAYLIST_SYNC_CACHE=1, since many tests read the database right after
    a put."""

    def __init__(self, inline=None):
        if inline is None:
            inline = os.environ.get("DANCEPLAYLIST_SYNC_CACHE") == "1"
        self.inline = inline
        self.cond = threading.Condition()
        self.ops: list[tuple[str, tuple, bool]] = []
        self.busy = False
        self.thread = None

    def post(self, sql: str, params: tuple = (), keep: bool = False) -> None:
        if self.inline:
            db().execute(sql, params)
            return
        with self.cond:
            self.ops.append((sql, params, keep))
            if self.thread is None:
                self.thread = threading.Thread(target=self._run, name="cache writer")
                self.thread.start()
            self.cond.notify_all()

    def flush(self, timeout: float = 10.0) -> bool:
        """Wait until every statement posted is carried out. False if that took
        longer than `timeout`."""
        with self.cond:
            return self.cond.wait_for(lambda: not self.ops and not self.busy, timeout)

    def _run(self):
        while True:
            with self.cond:
                if not self.ops:
                    self.thread = None    # the next post starts a new one
                    self.cond.notify_all()
                    return
                sql, params, keep = self.ops.pop(0)
                self.busy = True
            try:
                self._execute(sql, params, KEEP_TRIES if keep else 1)
            except Exception as exc:
                # A lock held past the busy timeout, a full disk: it costs this
                # write only, the ones behind it still go.
                log.log(logging.ERROR if keep else logging.WARNING,
                        "💾 Audio cache write lost\n"
                        "statement: %s\n"
                        "error: %s", sql, exc)
            finally:
                with self.cond:
                    self.busy = False
                    self.cond.notify_all()


    @staticmethod
    def _execute(sql: str, params: tuple, tries: int) -> None:
        """Run one statement; a locked database is tried `tries` times."""
        while True:
            try:
                db().execute(sql, params)
                return
            except sqlite3.OperationalError as exc:
                tries -= 1
                if tries <= 0 or exc.sqlite_errorcode & 0xFF != sqlite3.SQLITE_BUSY:
                    raise


CACHE_WRITER = CacheWriter()


def write(sql: str, params: tuple = (), keep: bool = False) -> None:
    """One cache write whose value an in-memory mirror already holds.

    From the GUI thread it goes to the writer thread: a scan or analysis
    writer holding the lock would otherwise stop the player for up to the
    10 s busy timeout. Other threads write inline on their own connection,
    as before: they read back rows they just wrote (`_reattach_retagged`
    looks up `audio_fps`) and some write under a transaction or the bulk
    gate, which a queue would break. Each thread's writes thus land in the
    order it made them; between threads no order was ever kept, and a GUI
    put and a worker put of one track carry the same measurement.

    `keep` is for what the user set by hand: no measurement brings it back, so
    the writer tries it again while the database is locked."""
    if threading.current_thread() is threading.main_thread():
        CACHE_WRITER.post(sql, params, keep)
    else:
        db().execute(sql, params)
