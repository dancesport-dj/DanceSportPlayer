#!/usr/bin/env python3
"""Every worker the UI waits on ends with a signal, even on an error nobody
expected: without one, its button stays at "Asking Jev…" or "Translating…".

Run:  py -m unittest tests.gui.test_worker_terminal_signals -v

`run()` is called on the test's own thread, so the signals arrive at once and
the error is logged where assertLogs sees it.
"""
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from gui import workers
from tests.qt_test_support import qapp


class TerminalSignalTest(unittest.TestCase):
    """B15."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def _run(self, worker, signal):
        """Run `worker` and the arguments of each `signal` it sent."""
        sent = []
        signal.connect(lambda *args: sent.append(args))
        with self.assertLogs("dancesport.workers", "ERROR") as logged:
            worker.run()
        self.assertIn("Traceback", logged.output[0])
        return sent

    # ===== Core behavior =====

    def test_an_unexpected_error_asking_jev_ends_in_failed(self):
        worker = workers.JevAskWorker("sk-or-key", "fp", "la la la", "Cha One")
        with mock.patch.object(workers.ai_check, "ask", side_effect=KeyError("choices")):
            sent = self._run(worker, worker.failed)
        self.assertEqual(len(sent), 1)

    def test_an_unexpected_error_translating_ends_in_one_of_its_own_messages(self):
        worker = workers.TranslateWorker("fp", "la la la", "es")
        with mock.patch.object(workers.translate, "to_english",
                               side_effect=AttributeError("NoneType")):
            sent = self._run(worker, worker.failed)
        self.assertEqual(sent, [(workers.translate.NOTHING_BACK,)])

    def test_an_unexpected_error_deriving_the_lyrics_again_ends_in_done(self):
        worker = workers.LyricsRederiveWorker()
        with (mock.patch.object(workers, "lower_thread_priority"),
              mock.patch.object(workers.rederive, "in_process", side_effect=ValueError("json"))):
            sent = self._run(worker, worker.done)
        self.assertEqual(sent, [(0,)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
