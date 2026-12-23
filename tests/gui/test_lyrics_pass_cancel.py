#!/usr/bin/env python3
"""📝 Cancelling a lyrics pass while its transcriber dies on a track.

cancel() runs on the GUI thread; the pass's own thread drops a dead
transcriber in `_process_died`. Between cancel's check and its close the
process could already be gone: AttributeError on None.

Run:  py -m unittest tests.gui.test_lyrics_pass_cancel -v
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_lyrics_cancel_"))

from PySide6.QtWidgets import QApplication

from gui.lyrics_pass import LyricsAnalyzer
from planner.lyrics.client import WorkerError


class _ClearedAfterOneRead(LyricsAnalyzer):
    """The worker thread clears `proc` right after anyone has read it once."""

    def __init__(self, proc):
        super().__init__(mock.Mock(), [])
        self.held = proc

    @property
    def proc(self):
        held, self.held = self.held, None
        return held

    @proc.setter
    def proc(self, value):
        self.held = value


class LyricsPassCancelTest(unittest.TestCase):
    """Review 2026-12-03 (gui/lyrics_pass.py:209)."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    # ===== Core behavior =====

    def test_cancel_closes_the_process_it_saw_even_when_it_is_dropped_meanwhile(self):
        proc = mock.Mock()
        lyrics = _ClearedAfterOneRead(proc)
        lyrics.cancel()
        proc.close.assert_called_once_with()


class CancelBeforeTheTranscriberRunsTest(unittest.TestCase):
    """Cancel while the first track is still fingerprinted or the model loads:
    the whole track was transcribed before the run ended."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.lyrics = LyricsAnalyzer(mock.Mock(), [])
        self.proc = mock.Mock()

    def measure(self) -> bool:
        with mock.patch("planner.lyrics.client.LyricsProcess", return_value=self.proc):
            return self.lyrics._measure(Path("a.mp3"), "fp", None, True)

    # ===== Core behavior =====

    def test_no_transcriber_starts_after_a_cancel(self):
        self.lyrics.cancel()
        self.assertFalse(self.measure())
        self.proc.start.assert_not_called()

    def test_a_cancel_while_the_model_loads_transcribes_nothing(self):
        self.proc.start.side_effect = self.lyrics.cancel
        self.assertFalse(self.measure())
        self.proc.analyse.assert_not_called()

    def test_a_transcriber_killed_while_it_loads_is_no_error(self):
        def killed():
            self.lyrics.cancel()
            raise WorkerError("the lyrics process ended")
        self.proc.start.side_effect = killed
        self.assertFalse(self.measure())

    # ===== Error handling =====

    def test_a_transcriber_that_cannot_start_is_still_reported(self):
        self.proc.start.side_effect = WorkerError("no model")
        with self.assertRaises(WorkerError):
            self.measure()


if __name__ == "__main__":
    unittest.main(verbosity=2)
