#!/usr/bin/env python3
"""An analysis pass may decode several tracks at once, and still write one.

Run:  py -m unittest tests.gui.test_library_pass_parallel -v

Measured 2026-09-18 on the 3859-track library: one ffmpeg at a time is 30
minutes with fifteen of sixteen cores idle, eight at a time is five. The
expensive half of a pass (`compute`) is cache-free and may therefore run in a
pool; the half that writes (`store`) stays on the pass thread, so SQLite keeps
seeing a single writer and the save cadence, the ETA and the error tally are
unchanged. A pass that overrides neither keeps its old serial `measure`.
"""

import os
import tempfile
import threading
import time
import unittest
from typing import Any
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pass_par_"))

from PySide6.QtWidgets import QApplication

from gui import analysis_workers
from gui.analysis_workers import LibraryPass


class _Cache:
    def __init__(self):
        self.saves = 0

    def save(self):
        self.saves += 1


class _Paths(list):
    """Path-like enough for the run loop (it only reads `.name`)."""


class _P:
    def __init__(self, name):
        self.name = name

    def exists(self):
        return True


class _Pass(LibraryPass):
    """Counts how many computes overlap, and in what order stores happen."""
    workers = 4

    def __init__(self, paths, fail=(), delay=0.05):
        super().__init__(_Cache(), paths)
        self.fail = set(fail)
        self.delay = delay
        self.stored = []
        self.store_threads = set()
        self.live = 0
        self.peak = 0
        self.lock = threading.Lock()

    def todo(self):
        return list(self.paths)

    def compute(self, path):
        with self.lock:
            self.live += 1
            self.peak = max(self.peak, self.live)
        time.sleep(self.delay)
        with self.lock:
            self.live -= 1
        return None if path.name in self.fail else f"v:{path.name}"

    def store(self, path, result):
        self.store_threads.add(threading.current_thread().ident)
        self.stored.append((path.name, result))
        return True


def _run(p):
    """Run the pass body synchronously — QThread.run() without a thread."""
    got = {}
    p.report.connect(lambda d: got.update(d))
    p.run()
    return got


class ParallelPassTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _paths(self, n):
        return _Paths(_P(f"t{i}.mp3") for i in range(n))

    def test_the_computes_actually_overlap(self):
        p = _Pass(self._paths(8))
        _run(p)
        self.assertGreater(p.peak, 1)

    def test_four_compute_at_the_same_time(self):
        # Not a stopwatch: next to a full suite 8 × 50 ms took up to 1.4 s with
        # four at a time. Four computes that all wait for each other only get
        # through if they really run at once; one at a time, the first one
        # waits alone until the barrier breaks.
        meet = threading.Barrier(_Pass.workers)

        class _Meet(_Pass):
            def compute(self, path):
                meet.wait(timeout=10)
                return super().compute(path)

        p = _Meet(self._paths(8), delay=0)
        rep = _run(p)
        self.assertEqual(rep["ok"], 8)
        self.assertEqual(rep["errors"], 0)

    def test_results_are_stored_in_the_order_of_the_list(self):
        p = _Pass(self._paths(8))
        _run(p)
        self.assertEqual([n for n, _ in p.stored],
                         [f"t{i}.mp3" for i in range(8)])

    def test_every_store_happens_on_one_single_thread(self):
        p = _Pass(self._paths(8))
        _run(p)
        self.assertEqual(len(p.store_threads), 1)

    def test_a_failed_compute_is_never_stored_and_is_counted(self):
        p = _Pass(self._paths(4), fail={"t1.mp3"})
        rep = _run(p)
        self.assertEqual([n for n, _ in p.stored],
                         ["t0.mp3", "t2.mp3", "t3.mp3"])
        self.assertEqual(rep["ok"], 3)
        self.assertEqual(rep["errors"], 1)

    def test_a_cancelled_pass_stops_and_keeps_what_it_had(self):
        p = _Pass(self._paths(40), delay=0.02)
        done = []
        p.cancelled.connect(done.append)
        p.progress.connect(lambda i, *a: p.cancel() if i >= 4 else None)
        p.run()
        self.assertTrue(done, "the pass never reported itself cancelled")
        self.assertLess(len(p.stored), 40)
        self.assertGreaterEqual(p.cache.saves, 1)

    def test_a_cancelled_pass_reports_only_once_its_decodes_ran_out(self):
        # The decodes in the pool are ffmpeg or Demucs runs. `cancelled` is what
        # closes the busy dialog and frees the GUI to start the next pass, and a
        # pass that has returned is what quitting no longer waits for — so
        # neither may happen while one is still decoding.
        class _FirstFast(_Pass):
            def compute(self, path):
                if path.name == "t0.mp3":
                    return f"v:{path.name}"
                return super().compute(path)

        p = _FirstFast(self._paths(8), delay=0.3)
        live_at_cancel = []
        p.cancelled.connect(lambda n: live_at_cancel.append(p.live))
        p.progress.connect(lambda *a: p.cancel())
        p.run()
        self.assertEqual(live_at_cancel, [0])

    def test_a_cancel_landing_just_before_a_submit_is_still_a_cancel(self):
        # The GUI thread's cancel() shuts the pool down; it may land after the
        # pass looked at `_cancel` and before it handed the pool the next track.
        # That submit then raised, and the pass ended in an error box without
        # saving its last batch (BUG_REVIEW B5.7).
        holder = {}
        real_pool = analysis_workers.ThreadPoolExecutor

        class _LatePool(real_pool):
            calls = 0

            def submit(self, *args, **kwargs):
                _LatePool.calls += 1
                if _LatePool.calls == _Pass.workers * 2 + 3:
                    holder["pass"].cancel()
                return super().submit(*args, **kwargs)

        p = _Pass(self._paths(40), delay=0.01)
        holder["pass"] = p
        done, errors = [], []
        p.cancelled.connect(done.append)
        p.error.connect(errors.append)
        with mock.patch.object(analysis_workers, "ThreadPoolExecutor", _LatePool):
            p.run()
        self.assertEqual(errors, [])
        self.assertTrue(done, "the pass never reported itself cancelled")
        cache: Any = p.cache   # the _Cache stand-in
        self.assertGreaterEqual(cache.saves, 1)


class _FakeProc:
    """A Popen stand-in that runs until it is killed."""

    def __init__(self):
        self.killed = threading.Event()

    def poll(self):
        return -9 if self.killed.is_set() else None

    def kill(self):
        self.killed.set()


class CancelKillsTheRunningDecodeTest(unittest.TestCase):
    """cancel() must kill the ffmpeg/fpcalc already decoding, not wait for it.

    One ffmpeg pass over a long track takes many seconds, and quitting waits for
    the pass; a cancel that only drops the queued tracks leaves up to eight of
    them running to the end."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _killed_on_cancel(self, make_pass, probe_name):
        started = threading.Event()
        procs = []

        def probe(*args, on_proc=None, **kwargs):
            proc = _FakeProc()
            procs.append(proc)
            if on_proc is not None:
                on_proc(proc)
            started.set()
            proc.killed.wait(timeout=2)
            return None

        cache: Any = _Cache()
        p = make_pass(cache, [_P("t0.mp3")])
        p.todo = lambda: list(p.paths)
        with mock.patch.object(analysis_workers, probe_name, probe):
            t = threading.Thread(target=p.run)
            t.start()
            self.assertTrue(started.wait(timeout=5))
            p.cancel()
            t.join(timeout=10)
        return procs[0].killed.is_set()

    def test_silence_pass(self):
        self.assertTrue(self._killed_on_cancel(
            lambda c, ps: analysis_workers.SilenceAnalyzer(c, ps, "ffmpeg"),
            "detect_silences"))

    def test_loudness_pass(self):
        self.assertTrue(self._killed_on_cancel(
            lambda c, ps: analysis_workers.LoudnessAnalyzer(c, ps, "ffmpeg"),
            "measure_loudness"))

    def test_chromaprint_pass(self):
        self.assertTrue(self._killed_on_cancel(
            lambda c, ps: analysis_workers.ChromaAnalyzer(c, ps, "fpcalc"),
            "fingerprint_file"))

    def test_paso_doble_pass(self):
        self.assertTrue(self._killed_on_cancel(
            lambda c, ps: analysis_workers.PdHighlightAnalyzer(c, ps),
            "detect_pd_highlights"))


class SerialPassStaysSerialTest(unittest.TestCase):
    """A pass that overrides only `measure` must behave exactly as before."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    class _Old(LibraryPass):
        def __init__(self, paths):
            super().__init__(_Cache(), paths)
            self.seen = []

        def todo(self):
            return list(self.paths)

        def measure(self, path):
            self.seen.append(path.name)
            return path.name != "t1.mp3"

    def test_measure_is_still_what_runs(self):
        p = self._Old(_Paths(_P(f"t{i}.mp3") for i in range(3)))
        rep = {}
        p.report.connect(lambda d: rep.update(d))
        p.run()
        self.assertEqual(p.seen, ["t0.mp3", "t1.mp3", "t2.mp3"])
        self.assertEqual(rep["ok"], 2)
        self.assertEqual(rep["errors"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
