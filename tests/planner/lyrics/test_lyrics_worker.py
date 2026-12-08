#!/usr/bin/env python3
"""📝 The transcriber's own process: the JSON-lines protocol it serves, the
client that drives it, and the normal priority it runs at.

Run:  py -m unittest tests.planner.lyrics.test_lyrics_worker -v

Why a process of its own: the app raises itself to ABOVE_NORMAL for playback,
and CTranslate2's native threads would inherit that in-process. The client
is tested against tests/planner/lyrics/fake_lyrics_worker.py, which serves
the real protocol with a fake transcriber.
"""
import io
import json
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from planner.lyrics import client, worker
from planner.lyrics.client import LyricsProcess, WorkerError
from planner.lyrics.store import STATUS_OK
from tests.planner.lyrics.test_lyrics_analysis import SONG, FakeTranscriber, _segs

FAKE_WORKER = Path(__file__).with_name("fake_lyrics_worker.py")
ROOT = Path(__file__).resolve().parents[3]


def _serve(lines, transcriber):
    out = io.StringIO()
    worker.serve(io.StringIO("".join(json.dumps(x) + "\n" for x in lines)), out, lambda: transcriber)
    return [json.loads(line) for line in out.getvalue().splitlines()]


class ServeTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_each_request_gets_its_lyrics_back(self):
        replies = _serve([{"path": "a.mp3"}, {"path": "b.mp3"}], FakeTranscriber(_segs(SONG)))
        self.assertEqual(replies[0], {"ready": True})
        self.assertEqual([r["path"] for r in replies[1:]], ["a.mp3", "b.mp3"])
        self.assertEqual(replies[1]["lyrics"]["status"], STATUS_OK)
        self.assertIn("city lights", replies[1]["lyrics"]["text"])

    def test_a_library_print_does_not_reach_the_protocol(self):
        class Chatty(FakeTranscriber):
            def transcribe(self, path, language):
                print("Processing audio with duration 03:12.000")
                return super().transcribe(path, language)

        replies = _serve([{"path": "a.mp3"}], Chatty(_segs(SONG)))
        self.assertEqual(len(replies), 2)

    # ===== Coverage and null checks =====
    def test_a_broken_request_is_answered_and_the_next_one_still_runs(self):
        out = io.StringIO()
        worker.serve(io.StringIO('not json\n{"path": "b.mp3"}\n'), out,
                     lambda: FakeTranscriber(_segs(SONG)))
        replies = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertIn("error", replies[1])
        self.assertEqual(replies[2]["path"], "b.mp3")

    def test_a_model_that_does_not_load_is_reported(self):
        def no_model():
            raise RuntimeError("model.bin not found")

        out = io.StringIO()
        worker.serve(io.StringIO('{"path": "a.mp3"}\n'), out, no_model)
        reply = json.loads(out.getvalue().splitlines()[0])
        self.assertIn("model.bin not found", reply["error"])


class ClientTest(unittest.TestCase):

    def setUp(self):
        self.proc = LyricsProcess(command=[sys.executable, str(FAKE_WORKER)], cwd=ROOT)
        self.addCleanup(self.proc.close)

    # ===== Acceptance criteria =====
    def test_the_client_gets_the_lyrics_from_the_process(self):
        self.proc.start()
        got = self.proc.analyse(Path("song.mp3"))
        self.assertEqual(got.status, STATUS_OK)
        self.assertEqual(got.model, "fake-model")
        self.assertIn("city lights", got.text)

    def test_close_ends_the_process(self):
        self.proc.start()
        popen = self.proc.popen
        self.proc.close()
        self.assertIsNotNone(popen.poll())

    # ===== Core behavior =====
    def test_a_process_that_hangs_is_an_error_after_the_timeout(self):
        """A transcriber that hangs without dying held the whole pass until
        someone clicked Cancel: the answer was read without a time limit."""
        proc = LyricsProcess(command=[sys.executable, "-c",
                                      "import time; print('{\"ready\": true}', flush=True); "
                                      "time.sleep(600)"], cwd=ROOT)
        self.addCleanup(proc.close)
        proc.start()
        started = time.monotonic()
        with self.assertRaisesRegex(WorkerError, "no answer"):
            proc.analyse(Path("song.mp3"), timeout=1.0)
        self.assertLess(time.monotonic() - started, 30)
        self.assertIsNotNone(proc.popen.poll())     # killed, not left running

    def test_a_model_load_that_hangs_is_an_error_after_the_ready_timeout(self):
        """Review B19: the ready line was read without a time limit, so a hung
        model load held the lyrics worker thread for good."""
        proc = LyricsProcess(command=[sys.executable, "-c", "import time; time.sleep(600)"],
                             cwd=ROOT)
        self.addCleanup(proc.close)
        with mock.patch.object(client, "READY_TIMEOUT_SECS", 1.0), \
                self.assertRaisesRegex(WorkerError, "no answer"):
            proc.start()
        self.assertIsNotNone(proc.popen.poll())     # killed, not left running

    def test_a_track_without_a_timeout_still_gets_one(self):
        proc = LyricsProcess(command=[sys.executable, "-c",
                                      "import time; print('{\"ready\": true}', flush=True); "
                                      "time.sleep(600)"], cwd=ROOT)
        self.addCleanup(proc.close)
        proc.start()
        with mock.patch.object(client, "TRACK_TIMEOUT_SECS", 1.0), \
                self.assertRaisesRegex(WorkerError, "no answer"):
            proc.analyse(Path("song.mp3"))
        self.assertIsNotNone(proc.popen.poll())

    # ===== Coverage and null checks =====
    def test_a_process_that_dies_is_an_error_not_a_hang(self):
        proc = LyricsProcess(command=[sys.executable, "-c", "print('{\"ready\": true}')"],
                             cwd=ROOT)
        self.addCleanup(proc.close)
        proc.start()
        with self.assertRaises(WorkerError):
            proc.analyse(Path("song.mp3"))

    def test_a_failed_model_load_is_an_error_at_start(self):
        proc = LyricsProcess(command=[sys.executable, "-c",
                                      "print('{\"error\": \"no model\"}')"], cwd=ROOT)
        self.addCleanup(proc.close)
        with self.assertRaisesRegex(WorkerError, "no model"):
            proc.start()


class LaunchTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_the_process_runs_at_normal_priority(self):
        """Marcel: the pass is a blocking dialog, it should run at normal
        priority, not below (the app itself is above normal on Windows)."""
        kwargs = worker.popen_priority()
        if sys.platform == "win32":
            self.assertTrue(kwargs["creationflags"] & 0x20)        # NORMAL_PRIORITY_CLASS
            self.assertFalse(kwargs["creationflags"] & 0x4000)     # BELOW_NORMAL_PRIORITY_CLASS
        else:
            self.assertNotIn("preexec_fn", kwargs)                 # no nice

    def test_a_frozen_app_starts_itself_with_the_worker_switch(self):
        self.assertEqual(worker.command(frozen=True, executable="DanceSport.exe"),
                         ["DanceSport.exe", worker.SWITCH])
        self.assertEqual(worker.command(frozen=False, executable="python.exe"),
                         ["python.exe", "-m", "planner.lyrics.worker"])

    def test_the_launcher_routes_the_switch_before_qt(self):
        """Run_gui takes the single-instance lock: the worker must branch off first."""
        text = (ROOT / "dancesport_gui.py").read_text(encoding="utf-8")
        route = text.index(f'sys.argv[1:2] == ["{worker.SWITCH}"]')
        self.assertLess(route, text.index("from PySide6"))
        self.assertLess(route, text.index("from planner.lyrics import worker"))

    def test_the_real_entry_point_starts_and_answers(self):
        """`-m planner.lyrics.worker` without faster-whisper says so and ends."""
        if worker.available():
            self.skipTest("faster-whisper is installed here")
        done = subprocess.run([sys.executable, "-m", "planner.lyrics.worker"], cwd=ROOT,
                              input="", capture_output=True, text=True, timeout=60)
        self.assertIn("error", json.loads(done.stdout.splitlines()[0]))


if __name__ == "__main__":
    unittest.main()
