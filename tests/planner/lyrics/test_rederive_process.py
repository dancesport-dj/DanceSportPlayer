#!/usr/bin/env python3
"""📝 The stored transcripts derived again in a process of their own.

Run:  py -m unittest tests.planner.lyrics.test_rederive_process -v

Why a process: the ~30 s of pure-Python text rules held the lock the GUI
thread needs, and a lowest-priority thread holding it froze the window for
seconds on a busy PC. A process has a lock of its own.
"""
import io
import json
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import planner.music.db as pdb
from planner.lyrics import rederive, store
from tests.db_support import use_scratch_db

ROOT = Path(__file__).resolve().parents[3]
SUNG = "\n".join(["We dance all night under the stars", "hold my hand and sing",
                  "the city lights are calling us", "oh shit"])
STALE = {"lang": "en", "lang_prob": 0.9, "profanity": 1, "masked": 0,
         "kid_unsuitable": True}


class RederiveProcessTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_rederive_process_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.db_file = use_scratch_db(self, self.dir / "scratch.db")
        store.put("fpCha", store.Lyrics(text=SUNG, derived=dict(STALE)))

    def _derived(self) -> dict:
        row = pdb.db().execute("SELECT derived FROM lyrics WHERE fp = 'fpCha'").fetchone()
        return json.loads(row[0])

    # ===== Acceptance criteria =====
    def test_the_transcripts_are_derived_again_in_another_process(self):
        with mock.patch.object(rederive, "rederive_stale",
                               side_effect=AssertionError("ran in the app's process")):
            count = rederive.in_process(self.db_file, cwd=ROOT)
        self.assertEqual(count, 1)
        self.assertNotEqual(self._derived(), STALE)

    def test_a_cancel_ends_the_process_with_an_answer(self):
        """The process may finish the one transcript before it reads the
        cancel, so only the answer and the end are certain."""
        started = time.monotonic()
        count = rederive.in_process(self.db_file, lambda: True, cwd=ROOT)
        self.assertIn(count, (0, 1))
        self.assertLess(time.monotonic() - started, rederive.STOP_TIMEOUT_SECS)

    def test_a_cancel_raises_the_process_above_the_other_programs(self):
        """With every core busy, its start and its database reads alone took
        past STOP_TIMEOUT_SECS, so the process raises itself the moment the
        app closes its stdin. Itself, not from the app: from a venv the app's
        child is a launcher, and the real interpreter is that one's child."""
        stop = threading.Event()
        with mock.patch.object(rederive, "raise_process_priority") as raised:
            rederive._wait_for_cancel(io.StringIO(""), stop)
        self.assertTrue(stop.is_set())
        raised.assert_called_once_with()

    def test_a_cancel_raises_the_process_back_to_normal_priority(self):
        """At lowest priority on a busy PC, the cancelled process took past
        STOP_TIMEOUT_SECS to store what it derived and was killed, losing the
        whole pass. From the cancel on it must finish quickly instead."""
        stop = threading.Event()
        with mock.patch.object(rederive, "normal_thread_priority") as normal:
            stopped = rederive._stopped_at_normal_priority(stop)
            self.assertFalse(stopped())
            normal.assert_not_called()
            stop.set()
            self.assertTrue(stopped())
            self.assertTrue(stopped())
        normal.assert_called_once()

    # ===== Core behavior =====
    def test_a_failure_in_the_process_is_raised_here(self):
        not_a_db = self.dir / "folder"
        not_a_db.mkdir()
        with self.assertRaises(rederive.RederiveError):
            rederive.in_process(not_a_db, cwd=ROOT)

    def test_a_frozen_build_starts_itself_with_the_switch(self):
        db_file = Path("C:/data/audio_features.db")
        self.assertEqual(rederive.command(db_file, frozen=True, executable="app.exe"),
                         ["app.exe", rederive.SWITCH, str(db_file)])
        self.assertEqual(rederive.command(db_file, frozen=False, executable="python"),
                         ["python", "-m", "planner.lyrics.rederive", str(db_file)])

    def test_the_app_branches_off_on_the_switch_before_qt_loads(self):
        source = (ROOT / "dancesport_gui.py").read_text(encoding="utf-8")
        self.assertIn(f'sys.argv[1:2] == ["{rederive.SWITCH}"]', source)
        self.assertLess(source.index(rederive.SWITCH), source.index("from PySide6"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
