"""A scan over slow files (iCloud-evicted, network volume) stays cancellable and says where it is.

Run:  .venv/Scripts/python.exe -m unittest tests.planner.music.test_scan_slow_files -v

A tester's scan of 34132 files sat for minutes with no progress and a slow
cancel: cancel and progress were only looked at every 25 files, so 25 slow
opens in a row were 25 waits. Cancel is now asked before every file, progress
is also reported by the clock.
"""
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import planner.music.library as library
from planner.music import audio_cache
from planner.music.library import MusicLibrary, ScanCancelled, ScanHooks
from tests.db_support import use_scratch_db
from tests.library_support import only_stuck

FILES = 12


class ScanSlowFilesTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_slow_files_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        self.root = self.dir / "music" / "standardcd"
        self.root.mkdir(parents=True)
        for i in range(FILES):
            (self.root / f"Waltz {i:02d} LW 29.mp3").write_bytes(bytes([i]) * 64)

    def scan(self, **kw):
        lib = MusicLibrary()
        lib.scan(audio_cache.AudioCache(), music_dir=self.root.parent,
                 learn=False, interactive=False, hooks=ScanHooks(**kw))
        return lib

    def test_cancel_is_asked_before_every_file(self):
        asked = []

        def cancel():
            asked.append(1)
            return len(asked) >= 3

        with self.assertRaises(ScanCancelled):
            self.scan(should_cancel=cancel)
        self.assertEqual(len(asked), 3)

    def test_progress_is_also_reported_by_the_clock(self):
        reports = []
        with mock.patch.object(library, "PROGRESS_SECS", 0.0, create=True):
            self.scan(progress_cb=lambda *a: reports.append(a[0]) if a[0] else None)
        self.assertEqual(reports, list(range(1, FILES + 1)))

    def test_a_hanging_file_is_set_aside_and_read_at_the_end(self):
        # One file whose read waits (an evicted iCloud file) must not hold up the
        # rest: the others are scanned, the slow one comes last.
        release = threading.Event()
        slow = "Waltz 03 LW 29.mp3"
        real = library.read_new_file
        real_late = library.ReadAhead.late

        def read(path, *args):
            if path.name == slow:
                release.wait(10)
            return real(path, *args)

        def late(self_, path, should_quit):
            # Freed once the scan has set it aside and is done with the others:
            # a timer raced the scan's own start under load.
            release.set()
            return real_late(self_, path, should_quit)

        self.addCleanup(release.set)
        with only_stuck(slow), \
                mock.patch.object(library, "read_new_file", read), \
                mock.patch.object(library.ReadAhead, "late", late):
            lib = self.scan()
        names = [e.path.name for e in lib.entries]
        self.assertEqual(len(names), FILES)
        self.assertEqual(names[-1], slow)

    def test_the_wait_for_a_set_aside_file_holds_no_write_lock(self):
        # Review 5.A: the scan waited for the stuck file inside its open write
        # transaction, so every other writer (the play log on the GUI thread,
        # tag edits) waited out its busy timeout and failed.
        import sqlite3
        slow = "Waltz 03 LW 29.mp3"
        real_read = library.read_new_file
        real_late = library.ReadAhead.late
        waiting = threading.Event()
        other_writer = []

        def late(self_, path, should_quit):
            waiting.set()
            return real_late(self_, path, should_quit)

        def read(path, *args):
            if path.name == slow:
                waiting.wait(10)
                conn = sqlite3.connect(self.dir / "scratch.db", timeout=0.5)
                try:
                    conn.execute("BEGIN IMMEDIATE")
                    conn.rollback()
                    other_writer.append("wrote")
                except sqlite3.OperationalError as exc:
                    other_writer.append(str(exc))
                finally:
                    conn.close()
            return real_read(path, *args)

        with mock.patch.object(library, "STALL_SECS", 0.2), \
                mock.patch.object(library, "read_new_file", read), \
                mock.patch.object(library.ReadAhead, "late", late):
            lib = self.scan()
        self.assertEqual(other_writer, ["wrote"])
        self.assertEqual(len(lib.entries), FILES)

    def test_waiting_for_a_slow_read_holds_no_write_lock(self):
        # A read that is slow but not yet stuck (under STALL_SECS) was waited
        # for in `take` inside the scan's open BEGIN IMMEDIATE, so a writer on
        # another connection (the play log, a tag edit) could time out with
        # "database is locked" for as long as the read took.
        import sqlite3
        slow = "Waltz 03 LW 29.mp3"
        real_read = library.read_new_file
        real_take = library.ReadAhead.take
        waiting = threading.Event()
        other_writer = []

        def take(self_, path):
            if path.name == slow:
                waiting.set()
            return real_take(self_, path)

        def read(path, *args):
            if path.name == slow:
                waiting.wait(10)
                time.sleep(0.1)   # the scan thread is now inside take()
                conn = sqlite3.connect(self.dir / "scratch.db", timeout=0.2)
                try:
                    conn.execute("BEGIN IMMEDIATE")
                    conn.rollback()
                    other_writer.append("wrote")
                except sqlite3.OperationalError as exc:
                    other_writer.append(str(exc))
                finally:
                    conn.close()
            return real_read(path, *args)

        with mock.patch.object(library, "STALL_SECS", 5.0), \
                mock.patch.object(library, "read_new_file", read), \
                mock.patch.object(library.ReadAhead, "take", take):
            lib = self.scan()
        self.assertEqual(other_writer, ["wrote"])
        self.assertEqual(len(lib.entries), FILES)

    def test_the_late_read_can_still_be_cancelled(self):
        release = threading.Event()
        self.addCleanup(release.set)
        real = library.read_new_file

        def read(path, *args):
            if path.name == "Waltz 03 LW 29.mp3":
                release.wait(10)
            return real(path, *args)

        cancel = {"on": False}

        def should_cancel():
            return cancel["on"]

        threading.Timer(0.6, lambda: cancel.update(on=True)).start()
        with mock.patch.object(library, "STALL_SECS", 0.2),                 mock.patch.object(library, "read_new_file", read),                 self.assertRaises(ScanCancelled):
            self.scan(should_cancel=should_cancel)


class ReadAheadStopTest(unittest.TestCase):
    """Review 2026-12-22 MB5, MB6: a read that hangs or fails while the scan stops."""

    def setUp(self):
        self.go = threading.Event()
        self.addCleanup(self.go.set)

    def test_a_stop_does_not_wait_for_a_set_aside_read_that_hangs(self):
        with mock.patch.object(library, "STALL_SECS", 0.05):
            with library.ReadAhead(["a"], lambda _p: self.go.wait(20)) as ahead:
                self.assertIs(ahead.take("a")[0], library.STALLED)
                self.assertEqual(ahead.late("a", lambda: True), (None, None))
                began = time.monotonic()
            self.assertLess(time.monotonic() - began, 5)

    def test_a_stop_does_not_wait_for_a_read_nobody_came_to_yet(self):
        with library.ReadAhead(["a", "b"], lambda _p: self.go.wait(20)):
            began = time.monotonic()
        self.assertLess(time.monotonic() - began, 5)

    def test_a_read_failing_with_a_timeout_is_a_failed_read(self):
        def read(_path):
            self.go.wait(20)
            raise TimeoutError("10060")
        asked = []

        def quit_after_a_while():
            asked.append(1)
            return len(asked) > 50
        with mock.patch.object(library, "STALL_SECS", 0.05), \
                library.ReadAhead(["a"], read) as ahead:
            self.assertIs(ahead.take("a")[0], library.STALLED)
            self.go.set()
            self.assertEqual(ahead.late("a", quit_after_a_while), (None, None))
        self.assertLess(len(asked), 5)

    def test_a_read_failing_with_a_timeout_at_once_is_not_set_aside(self):
        def read(_path):
            raise TimeoutError("10060")
        with library.ReadAhead(["a"], read) as ahead:
            self.assertEqual(ahead.take("a"), (None, None))


if __name__ == "__main__":
    unittest.main()
