#!/usr/bin/env python3
"""📝 The lyrics dialog's own lifetime: its online requests outlive it, it
goes away once closed, and a late answer leaves the desk alone.

Run:  py -m unittest tests.gui.dialogs.test_lyrics_dialog -v

No network: the translation and Jev's answer are held fakes that answer
only when the test ends.
"""
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_lyrics_dlg_"))

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtWidgets import QWidget

from gui.dialogs import lyrics_dialog
from gui.dialogs.lyrics_dialog import LyricsDialog
from gui.workers import ORPHANS
from planner.lyrics import ai_check, store, transcriber, translate
from shared import ask
from tests.db_support import use_scratch_db
from tests.qt_test_support import qapp, reap_widget


class LyricsDialogLifetimeTest(unittest.TestCase):
    """B4: opened with `exec()` from the library's row menu."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_lyrics_dlg_db_")) / "s.db")
        lyrics = store.Lyrics(text="quiero robarte un beso", derived={"lang": "es"})
        # A failure that still reaches the dialog would wait on a modal box;
        # patched before the dialog's cleanup, so it lasts through it.
        patcher = mock.patch.object(ask, "warn")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.dlg = LyricsDialog("Cha One", "fpCha", lyrics, lambda: None)
        self.addCleanup(self._reap)

    def test_opening_it_leaves_the_owners_parts_without_native_windows(self):
        """The taskbar icon goes on before the dialog has a window; making
        one with winId() gave every part of the owner a native window too."""
        owner = QWidget()
        self.addCleanup(reap_widget, owner)
        part = QWidget(owner)
        LyricsDialog("Cha One", "fpCha", store.Lyrics(text="un beso", derived={"lang": "es"}),
                     lambda: None, owner)
        self.assertFalse(part.testAttribute(Qt.WidgetAttribute.WA_NativeWindow))

    def _reap(self):
        # A closed dialog has its delete queued; let it go before reap_widget
        # runs the event loop with the dialog half gone.
        if shiboken6.isValid(self.dlg):
            QCoreApplication.sendPostedEvents(self.dlg, QEvent.Type.DeferredDelete)
        reap_widget(self.dlg)

    def _hold(self, target, error):
        """Patch `target` to wait until the test ends, then raise `error`."""
        release = threading.Event()

        def held(*_a, **_kw):
            release.wait(10)
            raise error
        patcher = mock.patch(target, held)
        patcher.start()
        self.addCleanup(patcher.stop)
        return release

    def _keep_until_done(self, worker, release):
        self.addCleanup(worker.wait, 10_000)
        self.addCleanup(release.set)      # cleanups run last-first: before the wait

    def _translating(self):
        release = self._hold("planner.lyrics.translate.to_english",
                             translate.TranslateError("answered after the close"))
        self.dlg._on_translate()
        self._keep_until_done(self.dlg.translate_worker, release)
        return self.dlg.translate_worker

    def _asking_jev(self):
        release = self._hold("planner.lyrics.ai_check.ask",
                             ai_check.AiCheckError("answered after the close"))
        self.dlg.jev_key = "sk-or-key"
        with mock.patch.object(ask, "confirm", return_value=True):
            self.dlg._ask_jev()
        self._keep_until_done(self.dlg.jev_worker, release)
        return self.dlg.jev_worker

    # ===== Acceptance criteria =====

    def test_closing_mid_translation_hands_the_worker_to_the_orphans(self):
        worker = self._translating()
        self.assertTrue(worker.isRunning())
        self.dlg.reject()
        self.assertIn(worker, ORPHANS)
        self.assertIsNone(worker.parent())

    def test_closing_while_jev_is_asked_hands_the_worker_to_the_orphans(self):
        worker = self._asking_jev()
        self.assertTrue(worker.isRunning())
        self.dlg.reject()
        self.assertIn(worker, ORPHANS)
        self.assertIsNone(worker.parent())

    def test_the_dialog_is_deleted_once_closed(self):
        self.dlg.reject()
        QCoreApplication.sendPostedEvents(self.dlg, QEvent.Type.DeferredDelete)
        self.assertFalse(shiboken6.isValid(self.dlg))

    # ===== Core behavior =====

    def test_a_late_failure_pops_no_warning_once_closed(self):
        self.dlg.reject()
        with mock.patch.object(ask, "warn") as box:
            self.dlg._translate_failed("Google refused")
            self.dlg._jev_failed("timeout")
        box.assert_not_called()

    def test_a_translation_finished_after_the_close_is_still_kept(self):
        """The closed dialog's worker sends nothing (adopt_running blocks its
        signals), so the worker stores the translation itself, as Jev's."""
        with mock.patch.object(translate, "to_english", return_value="I want to steal a kiss"):
            self.dlg._on_translate()
            worker = self.dlg.translate_worker
            self.dlg.reject()
            self.assertTrue(worker.wait(10_000))
        self.assertEqual(store.translation("fpCha", "quiero robarte un beso"),
                         "I want to steal a kiss")

    def test_a_translation_of_the_text_before_transcribe_again_is_not_shown(self):
        """Review 12-07 F41c: the old text's English came in over the new text."""
        with mock.patch.object(translate, "to_english", return_value="I want to steal a kiss"):
            self.dlg._on_translate()
            self.assertTrue(self.dlg.translate_worker.wait(10_000))
        self.dlg.lyrics = store.Lyrics(text="otra letra", derived={"lang": "es"})
        QCoreApplication.processEvents()
        self.assertFalse(self.dlg.showing_english)

    def test_a_late_translation_is_not_shown_once_closed(self):
        self.dlg.reject()
        self.dlg._translated("I want to steal a kiss")
        self.assertFalse(self.dlg.showing_english)

    # ===== Coverage and null checks =====

    def test_an_open_dialog_still_warns_on_a_failure(self):
        with mock.patch.object(ask, "warn") as box:
            self.dlg._translate_failed("Google refused")
        self.assertEqual(box.call_count, 1)


class TranscribeAgainTest(unittest.TestCase):
    """🎙 Whisper on the title again, from the dialog (Marcel 2026-12-06)."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_lyrics_again_db_")) / "s.db")
        for name, value in (("installed", True), ("model_dir", Path("model"))):
            patcher = mock.patch.object(transcriber, name, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.started = []

    def _dialog(self, lyrics, transcribe_again="default"):
        if transcribe_again == "default":
            transcribe_again = lambda then: self.started.append(then) or True  # noqa: E731
        store.put("fpNaked", lyrics)
        dlg = LyricsDialog("Naked", "fpNaked", lyrics, lambda: None,
                           transcribe_again=transcribe_again)
        self.addCleanup(reap_widget, dlg)
        return dlg

    # ===== Acceptance criteria =====

    def test_the_new_transcript_shows_once_the_run_ends(self):
        dlg = self._dialog(store.Lyrics(text="[Music]", derived={"lang": "en"}))
        dlg.transcribe_button.click()
        self.assertFalse(dlg.transcribe_button.isEnabled())
        self.assertIn("Transcribing", dlg.transcribe_button.text())
        store.put("fpNaked", store.Lyrics(text="te quiero desnuda", derived={"lang": "es"}))
        self.started[0]()
        self.assertIn("desnuda", dlg.text.toHtml())
        self.assertIn("Language: es", dlg.summary.text())
        self.assertTrue(dlg.transcribe_button.isEnabled())
        self.assertTrue(dlg.translate_button.isEnabled())   # no longer English

    def test_a_new_transcript_asks_whether_jev_should_check_it(self):
        """Marcel 2026-12-07: Whisper first, "then it should ask if jev should
        be asked". Jev's answer on the old text was dropped with it."""
        with mock.patch.object(ai_check, "usable_key", return_value="k"):
            dlg = self._dialog(store.Lyrics(text="[Music]", derived={"lang": "en"}))
        dlg.transcribe_button.click()
        store.put("fpNaked", store.Lyrics(text="te quiero desnuda", derived={"lang": "es"}))
        with mock.patch.object(lyrics_dialog.ask, "confirm", return_value=False) as confirm:
            self.started[0]()
        self.assertIn("Jev", confirm.call_args.args[2])

    # ===== Core behavior =====

    def test_jevs_answer_on_a_replaced_transcript_is_not_kept(self):
        """🤖 was pressed near the end of 🎙: Whisper's new text came first, the
        answer on the old one was stored for it, and Jev never asked again (DB3)."""
        release = threading.Event()

        def answer(_key, _text, _title):
            release.wait(10)
            return {"sexual": 0.9}
        with mock.patch.object(ai_check, "usable_key", return_value="k"):
            dlg = self._dialog(store.Lyrics(text="[Music]", derived={"lang": "en"}))
        dlg.transcribe_button.click()
        with mock.patch.object(ai_check, "ask", answer):
            with mock.patch.object(ask, "confirm", return_value=True):
                dlg._ask_jev()
            worker = dlg.jev_worker
            self.addCleanup(worker.wait, 10_000)
            self.addCleanup(release.set)
            store.put("fpNaked", store.Lyrics(text="un texto nuevo", derived={"lang": "es"}))
            with mock.patch.object(ask, "confirm", return_value=False) as confirm:
                self.started[0]()
                confirm.assert_not_called()          # the old question still runs
                release.set()
                self.assertTrue(worker.wait(10_000))
                QCoreApplication.processEvents()
                confirm.assert_called_once()         # now the new text is offered
        self.assertIsNone(store.ai_of("fpNaked"))
        self.assertTrue(dlg.jev_button.isEnabled())

    def test_the_same_transcript_again_does_not_ask_for_jev(self):
        with mock.patch.object(ai_check, "usable_key", return_value="k"):
            dlg = self._dialog(store.Lyrics(text="te quiero", derived={"lang": "es"}))
        dlg.transcribe_button.click()
        with mock.patch.object(lyrics_dialog.ask, "confirm") as confirm:
            self.started[0]()
        confirm.assert_not_called()

    def test_without_a_jev_key_a_new_transcript_asks_nothing(self):
        with mock.patch.object(ai_check, "usable_key", return_value=None):
            dlg = self._dialog(store.Lyrics(text="[Music]", derived={"lang": "en"}))
        dlg.transcribe_button.click()
        store.put("fpNaked", store.Lyrics(text="te quiero desnuda", derived={"lang": "es"}))
        with mock.patch.object(lyrics_dialog.ask, "confirm") as confirm:
            self.started[0]()
        confirm.assert_not_called()

    def test_a_title_skipped_by_its_name_cannot_be_transcribed(self):
        dlg = self._dialog(store.Lyrics(text="", status=store.STATUS_SKIPPED))
        self.assertFalse(dlg.transcribe_button.isEnabled())

    def test_without_the_model_the_button_is_off(self):
        with mock.patch.object(transcriber, "model_dir", return_value=None):
            dlg = self._dialog(store.Lyrics(text="[Music]", derived={"lang": "en"}))
        self.assertFalse(dlg.transcribe_button.isEnabled())

    def test_a_run_that_does_not_start_leaves_the_button_as_it_was(self):
        dlg = self._dialog(store.Lyrics(text="[Music]", derived={"lang": "en"}),
                           transcribe_again=lambda then: False)
        dlg.transcribe_button.click()
        self.assertTrue(dlg.transcribe_button.isEnabled())

    def test_a_run_ending_after_the_close_touches_nothing(self):
        dlg = self._dialog(store.Lyrics(text="[Music]", derived={"lang": "en"}))
        dlg.transcribe_button.click()
        dlg.closed = True
        store.put("fpNaked", store.Lyrics(text="te quiero desnuda", derived={"lang": "es"}))
        self.started[0]()
        self.assertNotIn("desnuda", dlg.text.toHtml())

    # ===== Coverage and null checks =====

    def test_without_a_window_to_run_it_the_button_is_off(self):
        dlg = self._dialog(store.Lyrics(text="[Music]", derived={"lang": "en"}),
                           transcribe_again=None)
        self.assertFalse(dlg.transcribe_button.isEnabled())


class LyricsSummaryTest(unittest.TestCase):
    """Why the dialog calls a title what it is. The marks in the text show
    only the lyrics' words, so a flag from the title says so in words."""

    # ===== Acceptance criteria =====

    def test_a_maybe_from_the_title_names_the_title(self):
        derived = {"lang": "en", "instrumental": True, "kid_maybe": True, "title_maybe": 1}
        text = lyrics_dialog._summary(store.Lyrics(text="[Music]", derived=derived), None)
        self.assertIn("🟡 Maybe for kids: a word in its title", text)

    # ===== Core behavior =====

    def test_a_no_from_the_title_names_the_title(self):
        derived = {"lang": "en", "kid_unsuitable": True, "profanity": 0, "masked": 0,
                   "title_swear": 1}
        text = lyrics_dialog._summary(store.Lyrics(text="la la", derived=derived), None)
        self.assertIn("🚫 Not for kids: a word in its title", text)

    def test_a_no_from_the_lyrics_points_at_the_marked_words(self):
        derived = {"lang": "en", "kid_unsuitable": True, "profanity": 1, "masked": 0,
                   "title_swear": 1}
        text = lyrics_dialog._summary(store.Lyrics(text="bitch", derived=derived), None)
        self.assertIn("🚫 Not for kids: the marked words", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
