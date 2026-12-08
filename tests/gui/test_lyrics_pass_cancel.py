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
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_lyrics_cancel_"))

from PySide6.QtWidgets import QApplication

from gui.lyrics_pass import LyricsAnalyzer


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
