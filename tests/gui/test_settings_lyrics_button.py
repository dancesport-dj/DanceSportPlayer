#!/usr/bin/env python3
"""📝 ⚙ Settings → Analysis: the lyrics of the whole library, like the other
analyses, and how many tracks have theirs.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.test_settings_lyrics_button -v

Marcel 2026-11-30: "i also want a analyze lyrics button for whole library
under settings like the other analyzation". Before, only the library's
context menu could start it, for the tracks selected there.
"""
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_settings_lyrics_"))

from PySide6.QtWidgets import QApplication, QLabel

from gui import index_summary as summary_module
from gui.dialogs.settings_dialog import SettingsCallbacks, SettingsDialog
from gui.index_summary import index_summary
from planner.lyrics import store, transcriber
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget


class _Lib:
    def __init__(self, names):
        self.entries = [MusicEntry(path=Path(f"C:/lib/{n}.mp3"), title=n, dance="SA", bpm=51)
                        for n in names]


class _Cache:
    def coverage_counts(self, paths, audio_fps=None):
        return {"audiofp": 0, "loudness": 0, "silences": 0, "pd": 0}

    def audio_fp_keys(self):
        return set()

    def recorded_fingerprint(self, path):
        return f"FP:{Path(path).stem}"


class _Case(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def build(self, lyrics_cb=None, summ=None):
        dlg = SettingsDialog({}, callbacks=SettingsCallbacks(lyrics_cb=lyrics_cb),
                             index_summary=summ or {})
        self.addCleanup(reap_widget, dlg)
        return dlg


# ===== Acceptance criteria =====

class ButtonTest(_Case):

    def test_the_button_starts_the_whole_library_and_closes_settings(self):
        started = mock.Mock(return_value=True)
        dlg = self.build(lyrics_cb=started)
        with mock.patch.object(dlg, "accept") as accept:
            dlg.lyrics_btn.click()
        started.assert_called_once_with()
        accept.assert_called_once_with()

    def test_a_declined_run_leaves_settings_open(self):
        dlg = self.build(lyrics_cb=mock.Mock(return_value=False))
        with mock.patch.object(dlg, "accept") as accept:
            dlg.lyrics_btn.click()
        accept.assert_not_called()

    def test_the_tab_says_how_many_have_their_lyrics(self):
        dlg = self.build(summ={"lyrics": "Favorites 12/40"})
        # As read: the short count is wrapped in an amber <span>.
        texts = [re.sub(r"<[^>]+>", "", w.text()) for w in dlg.findChildren(QLabel)]
        self.assertTrue(any("Lyrics transcribed" in t and "12/40" in t for t in texts))


class CoverageTest(unittest.TestCase):

    def summary(self, analysed):
        with mock.patch.object(summary_module.lyrics_store, "analysed", return_value=analysed):
            return index_summary(_Cache(), None, _Lib(["a", "b", "c"]), None)

    def test_tracks_done_by_this_model_count(self):
        ok = (transcriber.MODEL_TAG, store.STATUS_OK)
        self.assertEqual(self.summary({"FP:a": ok, "FP:b": ok})["lyrics"], "Favorites 2/3")

    def test_tracks_done_by_the_other_platforms_engine_count(self):
        summ = self.summary({"FP:a": (transcriber.FASTER_WHISPER.tag, store.STATUS_OK),
                             "FP:b": (transcriber.WHISPER_CPP.tag, store.STATUS_OK)})
        self.assertEqual(summ["lyrics"], "Favorites 2/3")

    def test_failed_or_older_model_tracks_do_not_count(self):
        """The ones a run would do again are not done."""
        summ = self.summary({"FP:a": (transcriber.MODEL_TAG, store.STATUS_FAILED),
                             "FP:b": ("old-model", store.STATUS_OK)})
        self.assertEqual(summ["lyrics"], "Favorites 0/3")


# ===== Coverage and null checks =====

class NoCallbackTest(_Case):

    def test_without_a_callback_the_button_is_off(self):
        self.assertFalse(self.build().lyrics_btn.isEnabled())


if __name__ == "__main__":
    unittest.main()
