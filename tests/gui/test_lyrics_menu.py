#!/usr/bin/env python3
"""📝 The lyrics analysis from the library pane's context menu, the manual 🧒
kid flag beside it, and the pass that runs the transcriber process.

Run:  py -m unittest tests.gui.test_lyrics_menu -v

The transcriber is never started here: the pass is driven with a fake
process, and the window's run of it is recorded instead of started.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_lyrics_menu_"))

from gui import lyrics_pass
from gui.window import main_analyze
from planner.lyrics import ai_check, model_fetch, store, transcriber, translate, verdict
from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from tests.db_support import use_scratch_db
from tests.qt_test_support import reap_widget, stub_window_startup

MUSIC = Path(tempfile.mkdtemp(prefix="dp_lyrics_music_"))


class _Cache:
    """The AudioCache calls the menu and the pass make, keyed by path (the temp
    files are empty, there is nothing to hash)."""

    def __init__(self, fps: dict[str, str]):
        self.fps = fps

    def fingerprint(self, path):
        return self.fps.get(str(path))

    def recorded_fingerprint(self, path):
        return self.fps.get(str(path))

    def get_silences(self, *_a, **_kw):
        return None

    def lufs_count(self):
        return 0

    def save(self):
        pass


def _entry(name: str, dance: str) -> MusicEntry:
    path = MUSIC / f"{name}.mp3"
    path.touch()
    return MusicEntry(path=path, title=name, dance=dance, bpm=30)


def _lyrics(model=transcriber.MODEL_TAG, status=store.STATUS_OK, kid=None):
    return store.Lyrics(text="quiero robarte un beso", model=model, status=status,
                        derived={"lang": "es", "kid_unsuitable": kid})


class _Fixture(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_lyrics_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_lyrics_db_")) / "scratch.db")
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.cha = _entry("Cha One (CC 30)", "CC")
        self.rum = _entry("Rum One (RB 25)", "RB")
        lib = MusicLibrary()
        lib.entries.extend([self.cha, self.rum])
        self.win.library.lib = lib
        self.cache = _Cache({str(self.cha.path): "fpCha", str(self.rum.path): "fpRum"})
        self.win.library.cache = self.cache


class LyricsMenuTest(_Fixture):

    def _lib_menu(self, row, choose):
        """Right-click library `row` and pick `choose`."""
        from PySide6.QtCore import QPoint
        from PySide6.QtWidgets import QMenu

        from gui import library_rows
        browser = self.win.lib_browser

        class _Menu(QMenu):
            def exec(self, *_args):
                return next(a for a in self.actions() if a.text() == choose)

        class _Event:
            def pos(self):
                return QPoint(5, browser.table.rowViewportPosition(row) + 2)

            def globalPos(self):
                return QPoint(0, 0)

        with mock.patch.object(library_rows, "QMenu", _Menu):
            browser._on_context_menu(_Event())

    def _row(self, entry) -> int:
        browser = self.win.lib_browser
        return next(r for r in range(browser.table.rowCount())
                    if browser.row_path(r) == entry.path)

    def setUp(self):
        super().setUp()
        self.win.lib_browser.set_entries(self.win.library.lib.entries)

    # ===== Acceptance criteria =====
    def test_the_menu_builds_every_cache_of_the_row(self):
        """Marcel 2026-11-30: no lyrics item on a single track; if anything,
        every kind of cache for these tracks."""
        handed = []
        self.win._build_caches_for = handed.append
        self._lib_menu(self._row(self.rum), "🧱  Build all caches for this track…")
        self.assertEqual(handed, [[self.rum]])

    def test_the_menu_builds_every_cache_of_the_selection(self):
        handed = []
        self.win._build_caches_for = handed.append
        t = self.win.lib_browser.table
        t.setSelectionMode(t.SelectionMode.MultiSelection)
        t.selectRow(self._row(self.cha))
        t.selectRow(self._row(self.rum))
        self._lib_menu(self._row(self.rum), "🧱  Build all caches for 2 tracks…")
        self.assertEqual(handed, [[self.cha, self.rum]])

    def test_the_menu_builds_the_caches_of_a_track_only_the_whole_library_has(self):
        """Marcel 2026-12-23: under 🌐 Whole library the action did nothing, it
        looked the track up in the favorites."""
        from gui.window import main_allcache
        far = _entry("Jive Far (JI 42)", "JI")
        self.win.lib_browser.set_whole_entries([self.cha, far])
        with mock.patch.object(self.win, "_plan_allcache",
                               return_value=("", ["audiofp"], [])) as plan, \
                mock.patch.object(main_allcache.ask, "confirm", return_value=False):
            self._lib_menu(self._row(far), "🧱  Build all caches for this track…")
        plan.assert_called_once_with([far])

    def test_the_menu_has_no_lyrics_item_any_more(self):
        self.win._analyze_lyrics = mock.Mock()    # no modal question, should it be there
        with self.assertRaises(StopIteration):
            self._lib_menu(self._row(self.rum), "📝  Analyze lyrics…")

    def test_the_menu_has_no_kid_flag_any_more(self):
        """Marcel 2026-12-02: "that you can remove, we use the buttons in the
        dialog". The flag is set in 📝 Show lyrics."""
        with self.assertRaises(StopIteration):
            self._lib_menu(self._row(self.cha), "🧒  Kid flag")

    def test_the_menu_shows_the_transcript_with_its_hits_marked(self):
        from gui.dialogs import lyrics_dialog
        store.put("fpCha", store.Lyrics(text="you fucking fool", derived={"lang": "en"}))
        store.set_kid_override("fpCha", True)
        shown = []
        with mock.patch.object(lyrics_dialog.LyricsDialog, "exec",
                               lambda dlg: shown.append(dlg)):
            self._lib_menu(self._row(self.cha), "📝  Show lyrics…\tCtrl+L")
        dlg = shown[0]
        self.addCleanup(reap_widget, dlg)
        self.assertIn("Cha One", dlg.windowTitle())
        self.assertIn("fucking", dlg.text.toHtml())
        self.assertTrue(dlg.text.isReadOnly())
        self.assertIn("set by hand", dlg.summary.text())

    def test_a_flag_set_in_the_dialog_refilters_the_library_afterwards(self):
        """Not inside the library's right-click, which the dialog runs on top
        of: a refilter there rebuilt the table under that event - an access
        violation in 2 click runs of 3 (2026-12-02). It runs once, on the
        next turn of the event loop."""
        from gui.dialogs import lyrics_dialog
        store.put("fpCha", store.Lyrics(text="la la la", derived={"lang": "en"}))
        refilters = []
        self.win._kid_verdicts_changed = lambda: refilters.append(1)
        self.addCleanup(lambda: self.win.__dict__.pop("_kid_verdicts_changed", None))
        open_refilters = []

        def press_and_close(dlg):
            dlg.kid_buttons[True].click()
            open_refilters.append(len(refilters))
            self.assertIs(store.kid_override("fpCha"), True)
            self.assertTrue(dlg.kid_buttons[True].isChecked())
        with mock.patch.object(lyrics_dialog.LyricsDialog, "exec", press_and_close):
            self._lib_menu(self._row(self.cha), "📝  Show lyrics…\tCtrl+L")
        self.assertEqual(open_refilters, [0])
        self.assertEqual(refilters, [], "refiltered inside the right-click")
        self.app.processEvents()
        self.assertEqual(len(refilters), 1)

    def test_the_dialog_shows_the_stored_ai_answer(self):
        from gui.dialogs import lyrics_dialog
        store.put("fpCha", store.Lyrics(text="you fool", derived={"lang": "en"}))
        store.put_ai("fpCha", ai_check.MODEL, {"profanity": 0.3})
        shown = []
        with mock.patch.object(lyrics_dialog.LyricsDialog, "exec",
                               lambda dlg: shown.append(dlg)):
            self._lib_menu(self._row(self.cha), "📝  Show lyrics…\tCtrl+L")
        self.addCleanup(reap_widget, shown[0])
        self.assertIn("swearing 30 %", shown[0].summary.text())

    def _dialog_of(self, entry):
        """The lyrics dialog of `entry`, opened from its row menu, not shown."""
        from gui.dialogs import lyrics_dialog
        shown = []
        with mock.patch.object(lyrics_dialog.LyricsDialog, "exec",
                               lambda dlg: shown.append(dlg)):
            self._lib_menu(self._row(entry), "📝  Show lyrics…\tCtrl+L")
        self.addCleanup(reap_widget, shown[0])
        return shown[0]

    def test_the_dialog_sets_the_kid_flag_and_its_line_follows(self):
        """Marcel 2026-12-01: the kid flag can be chosen in the dialog too."""
        store.put("fpCha", store.Lyrics(text="you fool", derived={"lang": "en"}))
        dlg = self._dialog_of(self.cha)
        dlg.kid_buttons[True].click()
        self.assertIs(store.kid_override("fpCha"), True)
        self.assertIn("🚫 Not for kids (set by hand)", dlg.summary.text())
        dlg.kid_buttons[None].click()
        self.assertIsNone(store.kid_override("fpCha"))
        self.assertIn("✅ Fine for kids (lyrics analysis)", dlg.summary.text())

    def test_the_dialog_ticks_the_flag_already_set(self):
        store.put("fpCha", store.Lyrics(text="you fool", derived={"lang": "en"}))
        store.set_kid_override("fpCha", False)
        dlg = self._dialog_of(self.cha)
        self.assertEqual([v for v, b in dlg.kid_buttons.items() if b.isChecked()], [False])

    def test_a_flag_set_in_the_dialog_reaches_the_kids_column(self):
        from planner.lyrics.kids import KID_COLUMN
        store.put("fpCha", store.Lyrics(text="you fool", derived={"lang": "en"}))
        KID_COLUMN.reload()
        self._dialog_of(self.cha).kid_buttons[True].click()
        self.app.processEvents()   # the window refreshes on the next loop turn
        self.assertEqual(KID_COLUMN.mark(self.cha.path), "🚫 ✋")

    def test_the_dialog_marks_what_the_lyrics_search_found(self):
        """Marcel 2026-12-01: the searched term marked in the dialog."""
        import re

        from planner.lyrics.view import SEARCH_STYLE
        store.put("fpCha", store.Lyrics(text="cha cha, you fool", derived={"lang": "en"}))
        browser = self.win.lib_browser
        browser.filter_edit.setText("cha")
        browser.lyrics_btn.setChecked(True)
        colour = re.search(r"background:(#\w+)", SEARCH_STYLE).group(1)
        self.assertIn(colour, self._dialog_of(self.cha).text.toHtml())
        browser.lyrics_btn.setChecked(False)   # the title alone matches "cha" now
        self.assertNotIn(colour, self._dialog_of(self.cha).text.toHtml())

    def _jev_dialog(self, key="k"):
        store.put("fpCha", store.Lyrics(text="you fool", derived={"lang": "en"}))
        with mock.patch.object(ai_check, "usable_key", return_value=key):
            return self._dialog_of(self.cha)

    def _ask_jev(self, dlg, answers=None, *, confirmed=True, error=None):
        """Click 🤖 Ask Jev, Jev answering `answers` (or raising `error`), and
        wait for the request. (the confirm mock, the ask mock, the warn mock)"""
        from gui.dialogs import lyrics_dialog
        with mock.patch.object(lyrics_dialog.ask, "confirm", return_value=confirmed) as confirm, \
                mock.patch.object(lyrics_dialog.ask, "warn") as warn, \
                mock.patch.object(ai_check, "ask", return_value=answers,
                                  side_effect=error) as asked:
            dlg.jev_button.click()
            if dlg.jev_worker is not None:
                self.assertTrue(dlg.jev_worker.wait(10_000))
            self.app.processEvents()   # the worker's signal is queued to this thread
        return confirm, asked, warn

    def test_ask_jev_stores_the_answer_and_shows_it(self):
        """Marcel 2026-12-01: an Ask Jev button in the lyrics dialog."""
        from planner.lyrics.kids import KID_COLUMN
        answers = {"profanity": 0.9, "sexual": 0.1, "drugs": 0.0, "violence": 0.0}
        dlg = self._jev_dialog()
        KID_COLUMN.reload()
        _confirm, asked, _warn = self._ask_jev(dlg, answers)
        self.assertEqual(asked.call_args.args, ("k", "you fool", "Cha One (CC 30)"))
        self.assertEqual(store.ai_of("fpCha"), (ai_check.MODEL, answers))
        self.assertIn("🤖 AI check (Jev): swearing 90 %", dlg.summary.text())
        self.assertIn("🟡 Maybe for kids: the AI check marks it", dlg.summary.text())
        self.app.processEvents()   # the window refreshes on the next loop turn
        self.assertEqual(KID_COLUMN.mark(self.cha.path), "🟡")

    def test_ask_jev_asks_first_and_a_no_sends_nothing(self):
        confirm, asked, _warn = self._ask_jev(self._jev_dialog(), confirmed=False)
        self.assertIn("OpenRouter (Jev)", confirm.call_args.args[2])
        asked.assert_not_called()

    def test_without_a_key_ask_jev_is_off(self):
        """No key, or the player build (ai_check.usable_key): nothing to ask with."""
        self.assertFalse(self._jev_dialog(key=None).jev_button.isEnabled())

    def test_a_failed_ask_says_why_and_stores_nothing(self):
        dlg = self._jev_dialog()
        _confirm, _asked, warn = self._ask_jev(
            dlg, error=ai_check.AiCheckError("openrouter.ai HTTP 500: busy"))
        self.assertIn("HTTP 500", warn.call_args.args[2])
        self.assertIsNone(store.ai_of("fpCha"))
        self.assertTrue(dlg.jev_button.isEnabled())

    def test_a_jev_answer_after_the_dialog_closed_still_refreshes_the_kids(self):
        """Review 2026-12-03 R1: a closed dialog hands its request over with
        its signals blocked, so the answer was stored but the 🧒 column and
        a kid filter never heard of it."""
        from gui import workers
        answers = {"profanity": 0.9, "sexual": 0.1, "drugs": 0.0, "violence": 0.0}
        self._jev_dialog()   # the window listens from the first dialog on
        worker = workers.JevAskWorker("k", "fpCha", "you fool", "Cha One (CC 30)")
        self.addCleanup(worker.deleteLater)
        worker.blockSignals(True)   # what adopt_running does on close
        with mock.patch.object(self.win.lib_browser, "refilter") as refilter, \
                mock.patch.object(ai_check, "ask", return_value=answers):
            worker.run()
            self.app.processEvents()
        self.assertEqual(store.ai_of("fpCha"), (ai_check.MODEL, answers))
        refilter.assert_called_once_with()

    def _translate(self, dlg, english="I want to steal a kiss", error=None):
        """Click 🌐 Online translate → EN, Google answering `english` (or
        raising `error`), and wait for it. The warn mock."""
        from gui.dialogs import lyrics_dialog
        with mock.patch.object(lyrics_dialog.ask, "warn") as warn, \
                mock.patch.object(translate, "to_english", return_value=english,
                                  side_effect=error):
            dlg.translate_button.click()
            if dlg.translate_worker is not None:
                self.assertTrue(dlg.translate_worker.wait(10_000))
            self.app.processEvents()   # the worker's signal is queued to this thread
        return warn

    def test_online_translate_shows_the_lyrics_in_english(self):
        """Marcel 2026-12-01: "use deep translator with GoogleTranslator for
        free translate but make it ecplicit on button like "online translate"
        to EN"."""
        store.put("fpCha", store.Lyrics(text="quiero robarte un beso", derived={"lang": "es"}))
        dlg = self._dialog_of(self.cha)
        self.assertIn("Online translate", dlg.translate_button.text())
        with mock.patch.object(translate, "to_english",
                               return_value="I want to steal a kiss") as asked:
            dlg.translate_button.click()
            self.assertTrue(dlg.translate_worker.wait(10_000))
            self.app.processEvents()
        # The sung language, for MyMemory when Google refuses.
        asked.assert_called_once_with("quiero robarte un beso", "es")
        self.assertEqual(dlg.text.toPlainText(), "I want to steal a kiss")

    def test_a_second_click_shows_the_original_again(self):
        store.put("fpCha", store.Lyrics(text="quiero robarte un beso", derived={"lang": "es"}))
        dlg = self._dialog_of(self.cha)
        self._translate(dlg)
        dlg.translate_button.click()
        self.assertIn("quiero robarte un beso", dlg.text.toPlainText())
        self.assertIn("Show English", dlg.translate_button.text())

    def test_english_lyrics_need_no_translation(self):
        store.put("fpCha", store.Lyrics(text="you fool", derived={"lang": "en"}))
        button = self._dialog_of(self.cha).translate_button
        self.assertFalse(button.isEnabled())
        # Marcel 2026-12-01: "it seem not clickable but is not visible greyed out".
        from gui.dialogs.round_order_box import GREYED_WHEN_DISABLED
        self.assertIn(GREYED_WHEN_DISABLED, button.styleSheet())

    def test_a_failed_translation_says_why_and_keeps_the_original(self):
        store.put("fpCha", store.Lyrics(text="quiero robarte un beso", derived={"lang": "es"}))
        dlg = self._dialog_of(self.cha)
        warn = self._translate(dlg, error=translate.TranslateError(
            translate.REFUSED, "Server Error: You made too many requests"))
        # Marcel 2026-12-01: "its an exception from the lib, so we should wrap it for our users".
        self.assertEqual(warn.call_args.args[2], translate.REFUSED)
        self.assertIn("quiero robarte un beso", dlg.text.toPlainText())
        self.assertTrue(dlg.translate_button.isEnabled())

    def test_a_translation_is_kept_and_shown_again_without_asking(self):
        """Marcel 2026-12-01: "we shouls save a translation in our db so we can
        use it cached and switch between"."""
        store.put("fpCha", store.Lyrics(text="quiero robarte un beso", derived={"lang": "es"}))
        self._translate(self._dialog_of(self.cha))
        dlg = self._dialog_of(self.cha)
        self.assertIn("Show English", dlg.translate_button.text())
        with mock.patch.object(translate, "to_english") as asked:
            dlg.translate_button.click()
        asked.assert_not_called()
        self.assertEqual(dlg.text.toPlainText(), "I want to steal a kiss")
        dlg.translate_button.click()
        self.assertIn("quiero robarte un beso", dlg.text.toPlainText())
        self.assertIn("Show English", dlg.translate_button.text())

    def test_the_translation_marks_its_english_swear_words(self):
        """Marcel 2026-12-01: "also the higlight words should be mapped"; marked
        with the English word lists."""
        import re

        from planner.lyrics.view import SWEAR_STYLE
        store.put("fpCha", store.Lyrics(text="eres una perra", derived={"lang": "es"}))
        dlg = self._dialog_of(self.cha)
        self._translate(dlg, english="you are a bitch")
        colour = re.search(r"background:(#\w+)", SWEAR_STYLE).group(1)
        self.assertIn(colour, dlg.text.toHtml())

    def test_ctrl_l_shows_the_lyrics_of_the_selected_title(self):
        """Marcel 2026-12-01: "add a keyboard shortcut for opening lyrics"."""
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        shown = []
        self.win._show_lyrics = shown.append
        t = self.win.lib_browser.table
        t.selectRow(self._row(self.rum))
        QTest.keyClick(t, Qt.Key.Key_L, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(shown, [self.rum.path])

    def test_the_menu_names_the_key(self):
        shown = []
        self.win._show_lyrics = shown.append
        self._lib_menu(self._row(self.cha), "📝  Show lyrics…\tCtrl+L")
        self.assertEqual(shown, [self.cha.path])

    def test_a_title_without_a_transcript_says_how_to_get_one(self):
        with mock.patch.object(main_analyze.ask, "inform") as inform:
            self._lib_menu(self._row(self.rum), "📝  Show lyrics…\tCtrl+L")
        self.assertIn("Analyze lyrics", inform.call_args.args[2])


class LyricsSummaryKidFlagTest(unittest.TestCase):
    """📝 The dialog names the kid flag the title carries. Marcel 2026-12-01:
    "if i used it for analyze it should show the flag and addtional this hitn
    with information"."""

    def _lines(self, derived: dict, override=None, jev=None,
               status=store.STATUS_OK) -> list[str]:
        from gui.dialogs.lyrics_dialog import _summary
        lyrics = store.Lyrics(text="la la", derived=derived, status=status)
        return _summary(lyrics, override, jev).splitlines()

    # ===== Acceptance criteria =====
    def test_nothing_heard_states_the_flag_then_the_hint(self):
        lines = self._lines({"lang": "en", "kid_unsuitable": False})
        self.assertEqual(lines[1], "✅ Fine for kids (lyrics analysis)")
        self.assertIn("no hit is no proof", lines[2])

    def test_the_ai_answer_is_shown_with_its_percentages(self):
        """Marcel 2026-12-01: show Jev's stored answer in the dialog."""
        jev = {"profanity": 0.12, "sexual": 0.8, "drugs": None, "violence": 0.0}
        self.assertIn("🤖 AI check (Jev): swearing 12 %, sexual 80 %, violence 0 %",
                      self._lines({"lang": "en"}, jev=jev))

    def test_a_maybe_word_makes_a_maybe(self):
        lines = self._lines({"lang": "en", "kid_maybe": True})
        self.assertEqual(lines[1], "🟡 Maybe for kids: a mild or sexual word")

    def test_a_swear_word_the_ai_clears_makes_a_maybe(self):
        jev = {"profanity": 0.1, "sexual": 0.05}
        lines = self._lines({"lang": "en", "kid_unsuitable": True, "profanity": 1}, jev=jev)
        self.assertEqual(lines[1], "🟡 Maybe for kids: a swear word heard, the AI check disagrees")

    def test_the_ai_alone_marking_it_makes_a_maybe(self):
        lines = self._lines({"lang": "en"}, jev={"sexual": 0.8})
        self.assertEqual(lines[1],
                         "🟡 Maybe for kids: the AI check marks it, the word lists heard nothing")

    # ===== Core behavior =====
    def test_a_hit_states_the_flag_without_the_hint(self):
        lines = self._lines({"lang": "en", "kid_unsuitable": True})
        self.assertEqual(lines[1], "🚫 Not for kids: the marked words")
        self.assertFalse(any("no proof" in ln for ln in lines))

    def test_a_hand_set_flag_needs_no_hint(self):
        lines = self._lines({"lang": "en"}, override=False)
        self.assertEqual(lines[1], "✅ Fine for kids (set by hand)")
        self.assertFalse(any("no proof" in ln for ln in lines))

    def test_a_transcript_that_heard_nothing_is_not_called_fine(self):
        lines = self._lines({"error": "x"}, status=store.STATUS_FAILED)
        self.assertFalse(any(ln.startswith(("✅", "🚫", "🟡")) for ln in lines))

    # ===== Coverage and null checks =====
    def test_without_an_ai_answer_there_is_no_ai_line(self):
        self.assertFalse(any("🤖" in ln for ln in self._lines({"lang": "en"})))

    def test_an_ai_that_answered_nothing_says_so(self):
        self.assertIn("🤖 AI check (Jev): no answer",
                      self._lines({"lang": "en"}, jev={"profanity": None}))


class RederiveOnStartTest(_Fixture):
    """The stored transcripts derived again after a word-list change, off the
    UI thread, and the Kids column following when it ends."""

    # ===== Acceptance criteria =====
    def test_a_finished_rederive_updates_the_kids_column(self):
        from planner.lyrics.kids import KID_COLUMN
        sung = "\n".join(["We dance all night under the stars", "hold my hand and sing",
                          "the city lights are calling us", "oh shit"])
        store.put("fpCha", store.Lyrics(text=sung, derived={
            "lang": "en", "lang_prob": 0.9, "profanity": 1, "masked": 0,
            "kid_unsuitable": True}))
        KID_COLUMN.reload()
        self.assertEqual(KID_COLUMN.mark(self.cha.path), "🚫")
        # The derivation itself, in the worker's thread: the process around it
        # has its own tests (tests.planner.lyrics.test_rederive_process), and
        # started at lowest priority beside 8 busy test workers it took past
        # any wait here. The thread keeps normal priority for the same reason:
        # at the lowest a full machine hardly ever lets it run.
        from gui import workers
        from planner.lyrics import rederive
        with (mock.patch.object(rederive, "in_process",
                                lambda _db, cancelled: rederive.rederive_stale(cancelled)),
              mock.patch.object(workers, "lower_thread_priority")):
            self.win._rederive_lyrics()
            worker = self.win.findChild(workers.LyricsRederiveWorker)
            self.assertTrue(worker.wait(60_000), "the derivation still runs after 60 s")
        self.app.processEvents()   # the worker's `done` is queued to this thread
        self.assertEqual(KID_COLUMN.mark(self.cha.path), "🟡")


class BuildCachesForTest(_Fixture):
    """🧱 Build ALL caches over the chosen tracks instead of a whole library."""

    def _confirm_text(self, entries) -> str:
        from gui.window import main_allcache
        with mock.patch.object(self.win, "_plan_allcache",
                               return_value=("", ["audiofp", "loudness"], [])), \
                mock.patch.object(main_allcache.ask, "confirm",
                                  return_value=False) as confirm:
            self.win._build_caches_for(entries)
        return confirm.call_args.args[2]

    # ===== Acceptance criteria =====
    def test_it_offers_the_chosen_tracks_only(self):
        text = self._confirm_text([self.rum])
        self.assertIn("over 1 tracks from the selected tracks", text)

    def test_a_declined_build_starts_nothing(self):
        self._confirm_text([self.cha, self.rum])
        self.assertIsNone(getattr(self.win, "allcache", None))

    # ===== Coverage and null checks =====
    def test_a_track_listed_twice_is_built_once(self):
        text = self._confirm_text([self.cha, self.cha])
        self.assertIn("over 1 tracks", text)


class _Signal:
    def __init__(self):
        self.slots = []

    def connect(self, slot):
        self.slots.append(slot)

    def emit(self, *args):
        for slot in self.slots:
            slot(*args)


class _FakeDownload:
    """The model download, recorded instead of fetched."""
    made: list = []

    def __init__(self, dest, parent=None):
        self.dest = dest
        self.cancelled = False
        self.started = False
        self.progressed, self.failed, self.finished = _Signal(), _Signal(), _Signal()
        _FakeDownload.made.append(self)

    def start(self):
        self.started = True


class AnalyzeLyricsTest(_Fixture):

    def setUp(self):
        super().setUp()
        self.runs, self.titles = [], []
        self.win._run_library_pass = lambda worker, title, *a, **kw: (
            self.runs.append(worker), self.titles.append(title))
        self.model = MUSIC          # any folder: the model is there
        _FakeDownload.made = []
        for name, value in (("lyrics_installed", lambda: True),
                            ("lyrics_model_dir", lambda: self.model),
                            ("ModelDownload", _FakeDownload),
                            ("BusyDialog", mock.MagicMock())):
            patcher = mock.patch.object(main_analyze, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    # ===== Acceptance criteria =====
    def test_without_the_add_on_it_says_so_and_runs_nothing(self):
        with mock.patch.object(main_analyze, "lyrics_installed", return_value=False), \
                mock.patch.object(main_analyze.ask, "inform") as inform:
            self.assertFalse(self.win._analyze_lyrics([self.cha.path]))
        self.assertEqual(self.runs, [])
        self.assertIn("not available", inform.call_args.args[2])

    def test_a_confirmed_run_starts_the_pass_on_the_tracks(self):
        with mock.patch.object(main_analyze.ask, "confirm", return_value=True):
            self.assertTrue(self.win._analyze_lyrics([self.cha.path, self.rum.path]))
        self.assertIsInstance(self.runs[0], lyrics_pass.LyricsAnalyzer)
        self.assertEqual(self.runs[0].paths, [self.cha.path, self.rum.path])
        self.assertIsNone(self.runs[0].ai_key)

    def test_a_declined_run_leaves_no_worker_on_the_window(self):
        """Review 2026-12-07: every No left a LyricsAnalyzer parented to the
        window for the rest of the session."""
        with mock.patch.object(main_analyze.ask, "confirm", return_value=False):
            self.assertFalse(self.win._analyze_lyrics([self.cha.path, self.rum.path]))
        self.assertEqual(self.win.findChildren(lyrics_pass.LyricsAnalyzer), [])

    def test_transcribe_again_runs_the_one_title_forced_and_calls_back_at_the_end(self):
        store.put("fpCha", _lyrics())
        ended = []
        with mock.patch.object(main_analyze.ask, "confirm") as confirm:
            self.assertTrue(self.win._transcribe_again(self.cha.path, lambda: ended.append(1)))
        confirm.assert_not_called()       # the button click was the question
        worker = self.runs[0]
        self.assertEqual((worker.paths, worker.force), ([self.cha.path], True))
        worker.finished.emit()
        self.assertEqual(ended, [1])

    def test_transcribe_again_is_whisper_alone_and_says_so(self):
        """Marcel 2026-12-07: "when i use the trancribing button in lyrics
        dialog it says asking jev but at first it uses whisper". Jev is the
        dialog's question afterwards, not part of the run."""
        store.put("fpCha", _lyrics())
        with mock.patch.object(main_analyze, "lyrics_ai_check") as ai:
            ai.usable_key.return_value = "k"
            self.win._transcribe_again(self.cha.path, lambda: None)
        self.assertIsNone(self.runs[0].ai_key)
        self.assertEqual(self.titles[0], "Transcribing lyrics…")

    def test_transcribe_again_starts_nothing_while_another_job_is_busy(self):
        with mock.patch.object(main_analyze, "busy_slot_taken", return_value=True):
            self.assertFalse(self.win._transcribe_again(self.cha.path, lambda: None))
        self.assertEqual(self.runs, [])

    def _run_that_failed_on_cha(self):
        with mock.patch.object(main_analyze.ask, "confirm", return_value=True):
            self.win._analyze_lyrics([self.cha.path, self.rum.path])
        worker = self.runs[0]
        store.put("fpCha", _lyrics(status=store.STATUS_FAILED))
        worker.failed = [self.cha.path]
        return worker

    def test_a_finished_run_offers_to_leave_the_failed_tracks_out(self):
        worker = self._run_that_failed_on_cha()
        with mock.patch.object(main_analyze.ask, "confirm", return_value=True) as confirm:
            worker.done.emit(1, 1)
        self.assertIn("Cha One", confirm.call_args.args[2])
        self.assertIs(confirm.call_args.kwargs["default"], False)
        self.assertEqual(store.get("fpCha").status, store.STATUS_EXCLUDED)

    def test_a_no_leaves_them_for_the_next_run(self):
        worker = self._run_that_failed_on_cha()
        with mock.patch.object(main_analyze.ask, "confirm", return_value=False):
            worker.done.emit(1, 1)
        self.assertEqual(store.get("fpCha").status, store.STATUS_FAILED)

    def test_a_cancelled_run_asks_nothing(self):
        worker = self._run_that_failed_on_cha()
        with mock.patch.object(main_analyze.ask, "confirm") as confirm:
            worker.cancelled.emit(1)
        confirm.assert_not_called()

    def test_the_end_of_a_run_refilters_the_library(self):
        """Review 2026-12-03 R2: the run's new languages and kid verdicts
        reach a set filter, not only the Kids column."""
        worker = self._run_that_failed_on_cha()
        with mock.patch.object(self.win.lib_browser, "refilter") as refilter:
            worker.finished.emit()
        refilter.assert_called_once_with()

    def test_the_end_of_the_lyrics_step_of_build_all_caches_refilters_too(self):
        from gui.window import main_allcache
        worker = mock.MagicMock()
        self.win.allcache = {"reports": {}, "notes": [], "steps": ["lyrics"], "i": 0}
        self.addCleanup(setattr, self.win, "allcache", None)
        with mock.patch.object(main_allcache, "LyricsAnalyzer", return_value=worker), \
                mock.patch.object(main_allcache, "lyrics_model_dir", return_value=MUSIC), \
                mock.patch.object(main_allcache, "BusyDialog"):
            self.win._allcache_run_probe("lyrics", "lyrics", [self.cha])
        (on_finished,), _ = worker.finished.connect.call_args
        with mock.patch.object(self.win.lib_browser, "refilter") as refilter:
            on_finished()
        refilter.assert_called_once_with()

    def _question(self, paths, key) -> str:
        with mock.patch.object(main_analyze.lyrics_ai_check, "usable_key", return_value=key),                 mock.patch.object(main_analyze.ask, "confirm", return_value=True) as confirm:
            self.win._analyze_lyrics(paths)
        return confirm.call_args.args[2]

    def test_the_question_says_what_whisper_and_jev_each_do(self):
        """Marcel 2026-12-01: "when i reanalyze lyrics i want to see if it is
        use whisper or only jev or both"."""
        store.put("fpCha", _lyrics())          # transcribed, Jev has not read it
        text = self._question([self.cha.path, self.rum.path], "k")
        self.assertIn("🎙 Whisper transcribes 1 tracks on this computer", text)
        self.assertIn("🤖 Jev only reads 1 tracks transcribed before", text)
        self.assertEqual(self.titles, ["Transcribing lyrics…"])

    def test_a_run_for_jev_alone_says_whisper_is_not_used(self):
        store.put("fpCha", _lyrics())
        text = self._question([self.cha.path], "k")
        self.assertIn("🤖 Jev only reads 1 tracks transcribed before", text)
        self.assertNotIn("Whisper transcribes", text)
        self.assertEqual(self.titles, ["Asking Jev…"])

    def test_with_jev_off_the_question_says_whisper_runs_alone(self):
        text = self._question([self.cha.path], None)
        self.assertIn("🎙 Whisper transcribes 1 tracks on this computer", text)
        self.assertIn("🤖 Jev is off", text)

    def test_without_the_model_it_asks_before_downloading(self):
        self.model = None
        with mock.patch.object(main_analyze.ask, "confirm", return_value=False) as confirm:
            self.assertFalse(self.win._analyze_lyrics([self.cha.path]))
        text = confirm.call_args.args[2]
        self.assertIn(f"{model_fetch.SIZE_MB} MB", text)
        self.assertIn("huggingface.co", text)
        self.assertEqual(_FakeDownload.made, [])
        self.assertEqual(self.runs, [])

    def test_a_yes_downloads_into_the_data_folder(self):
        self.model = None
        with mock.patch.object(main_analyze.ask, "confirm", return_value=True):
            self.assertTrue(self.win._analyze_lyrics([self.cha.path]))
        download = _FakeDownload.made[0]
        self.assertTrue(download.started)
        self.assertEqual(download.dest, transcriber.download_dir())
        self.assertEqual(self.runs, [])

    def test_once_downloaded_the_analysis_is_offered(self):
        self.model = None
        with mock.patch.object(main_analyze.ask, "confirm", return_value=True):
            self.win._analyze_lyrics([self.cha.path])
            self.model = MUSIC
            _FakeDownload.made[0].finished.emit()
        self.assertEqual(self.runs[0].paths, [self.cha.path])

    def test_the_player_build_never_sends_lyrics_to_jev(self):
        with mock.patch("planner.config.player_build", return_value=True), \
                mock.patch.object(main_analyze.lyrics_ai_check, "configured_key",
                                  return_value="k"), \
                mock.patch.object(main_analyze.ask, "confirm", return_value=True) as confirm:
            self.win._analyze_lyrics([self.cha.path])
        self.assertNotIn("OpenRouter", confirm.call_args.args[2])
        self.assertIsNone(self.runs[0].ai_key)

    def test_with_the_ai_check_on_the_question_says_the_text_leaves(self):
        with mock.patch.object(main_analyze.lyrics_ai_check, "configured_key",
                               return_value="k"), \
                mock.patch.object(main_analyze.ask, "confirm", return_value=True) as confirm:
            self.win._analyze_lyrics([self.cha.path])
        self.assertIn("OpenRouter (Jev)", confirm.call_args.args[2])
        self.assertEqual(self.runs[0].ai_key, "k")

    # ===== Core behavior =====
    def test_a_failed_download_says_why_and_runs_nothing(self):
        self.model = None
        with mock.patch.object(main_analyze.ask, "confirm", return_value=True), \
                mock.patch.object(main_analyze.ask, "inform") as inform:
            self.win._analyze_lyrics([self.cha.path])
            download = _FakeDownload.made[0]
            download.failed.emit("model.bin: no route")
            download.finished.emit()
        self.assertIn("no route", inform.call_args.args[2])
        self.assertEqual(self.runs, [])

    def test_a_cancelled_download_is_not_reported_as_a_failure(self):
        self.model = None
        with mock.patch.object(main_analyze.ask, "confirm", return_value=True), \
                mock.patch.object(main_analyze.ask, "inform") as inform:
            self.win._analyze_lyrics([self.cha.path])
            download = _FakeDownload.made[0]
            download.cancelled = True
            download.failed.emit("cancelled")
            download.finished.emit()
        inform.assert_not_called()
        self.assertEqual(self.runs, [])

    # ===== Coverage and null checks =====
    def test_tracks_already_done_are_not_asked_about(self):
        store.put("fpCha", _lyrics())
        with mock.patch.object(main_analyze.ask, "inform") as inform,                 mock.patch.object(main_analyze.ask, "confirm") as confirm:
            self.assertFalse(self.win._analyze_lyrics([self.cha.path]))
        confirm.assert_not_called()
        inform.assert_called_once()

    def test_a_declined_run_starts_nothing(self):
        with mock.patch.object(main_analyze.ask, "confirm", return_value=False):
            self.assertFalse(self.win._analyze_lyrics([self.cha.path]))
        self.assertEqual(self.runs, [])


class BuildAllLyricsTest(_Fixture):
    """🧱 Build ALL asks whether the lyrics come too (Marcel 2026-11-30: "when i
    click build all indexes ask if lyrics should be included")."""

    def setUp(self):
        super().setUp()
        from gui.window import main_allcache
        self.allcache = main_allcache
        self.model = MUSIC
        _FakeDownload.made = []
        for module, name, value in (
                (main_analyze, "lyrics_installed", lambda: True),
                (main_analyze, "lyrics_model_dir", lambda: self.model),
                (main_allcache, "lyrics_model_dir", lambda: self.model),
                (main_analyze, "ModelDownload", _FakeDownload),
                (main_analyze, "BusyDialog", mock.MagicMock()),
                (main_allcache, "BusyDialog", mock.MagicMock()),
                (lyrics_pass.LyricsAnalyzer, "start", lambda _self: None)):
            patcher = mock.patch.object(module, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _questions(self, answers) -> list:
        """Build ALL over Cha; the texts of the questions asked, in order."""
        with mock.patch.object(self.win, "_plan_allcache",
                               return_value=("", ["audiofp", "loudness"], [])), \
                mock.patch.object(self.allcache.ask, "confirm",
                                  side_effect=answers) as confirm:
            self.win._build_caches_for([self.cha])
        return [c.args[2] for c in confirm.call_args_list]

    def _run_step(self):
        self.win._allcache_run_probe("lyrics", "lyrics", [self.cha])

    # ===== Acceptance criteria =====
    def test_build_all_asks_whether_the_lyrics_come_too(self):
        lyrics_q, build_q = self._questions([True, False])
        self.assertIn("Also analyze the lyrics of 1 tracks", lyrics_q)
        self.assertIn("🎙 Whisper transcribes 1 tracks", lyrics_q)
        self.assertIn("→ lyrics", build_q)

    def test_a_no_leaves_the_lyrics_out(self):
        _lyrics_q, build_q = self._questions([False, False])
        self.assertNotIn("lyrics", build_q)

    def test_the_lyrics_step_runs_the_lyrics_pass(self):
        self._run_step()
        worker = self.win.allcache_worker
        self.assertIsInstance(worker, lyrics_pass.LyricsAnalyzer)
        self.assertEqual(worker.paths, [self.cha.path])

    def test_without_the_model_the_step_downloads_it_first(self):
        self.model = None
        self._run_step()
        self.assertTrue(_FakeDownload.made[0].started)
        self.model = MUSIC
        _FakeDownload.made[0].finished.emit()
        self.assertIsInstance(self.win.allcache_worker, lyrics_pass.LyricsAnalyzer)

    # ===== Core behavior =====
    def test_without_the_model_the_question_names_the_download(self):
        self.model = None
        lyrics_q, _build_q = self._questions([False, False])
        self.assertIn(f"{model_fetch.SIZE_MB} MB", lyrics_q)

    def test_a_cancelled_download_stops_the_pipeline(self):
        self.model = None
        self.win._allcache_cancel = mock.Mock()
        self._run_step()
        _FakeDownload.made[0].cancelled = True
        _FakeDownload.made[0].finished.emit()
        self.win._allcache_cancel.assert_called_once_with("lyrics", 0)

    def test_a_failed_download_counts_the_tracks_as_failed(self):
        self.model = None
        self.win._allcache_step_done = mock.Mock()
        self._run_step()
        _FakeDownload.made[0].finished.emit()
        self.win._allcache_step_done.assert_called_once_with("lyrics", 0, 1)

    # ===== Coverage and null checks =====
    def test_without_the_add_on_it_is_not_asked(self):
        with mock.patch.object(main_analyze, "lyrics_installed", return_value=False):
            self.assertEqual(len(self._questions([False])), 1)

    def test_when_every_track_has_its_lyrics_it_is_not_asked(self):
        store.put("fpCha", _lyrics())
        self.assertEqual(len(self._questions([False])), 1)


class _FakeProcess:
    started = 0
    closed = 0

    def __init__(self):
        self.answers = {}

    def start(self):
        _FakeProcess.started += 1

    def analyse(self, path, timeout=None):
        return _lyrics(kid=True) if "Cha" in Path(path).name else _lyrics(status="failed")

    def close(self):
        _FakeProcess.closed += 1


class LyricsPassTest(unittest.TestCase):

    def setUp(self):
        use_scratch_db(self, Path(tempfile.mkdtemp(prefix="dp_lyrics_pass_db_")) / "s.db")
        self.cha = _entry("Cha One (CC 30)", "CC")
        self.rum = _entry("Rum One (RB 25)", "RB")
        self.cache = _Cache({str(self.cha.path): "fpCha", str(self.rum.path): "fpRum"})
        _FakeProcess.started = _FakeProcess.closed = 0

    # ===== Acceptance criteria =====
    def test_the_pass_stores_what_the_process_answers(self):
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path, self.rum.path])
        reports = []
        worker.report.connect(reports.append)
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess):
            worker.run()
        self.assertEqual(verdict.verdict_of("fpCha"), verdict.UNSUITABLE)
        self.assertEqual(store.get("fpRum").status, store.STATUS_FAILED)
        self.assertEqual((reports[0]["ok"], reports[0]["errors"]), (1, 1))
        self.assertEqual((_FakeProcess.started, _FakeProcess.closed), (1, 1))

    def test_a_process_that_dies_on_one_track_does_not_end_the_pass(self):
        """A crash in the transcriber on one file ended the whole pass, and the
        next run died on the same file again: nothing was stored for it."""
        from planner.lyrics.client import WorkerError

        class _DiesOnCha(_FakeProcess):
            def analyse(self, path, timeout=None):
                if "Cha" in Path(path).name:
                    raise WorkerError("the lyrics process ended")
                return _lyrics()

        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path, self.rum.path])
        errors, reports = [], []
        worker.error.connect(errors.append)
        worker.report.connect(reports.append)
        with mock.patch("planner.lyrics.client.LyricsProcess", _DiesOnCha):
            worker.run()
        self.assertEqual(errors, [])
        self.assertEqual(store.get("fpCha").status, store.STATUS_FAILED)
        self.assertEqual(store.get("fpRum").status, store.STATUS_OK)
        self.assertEqual((reports[0]["ok"], reports[0]["errors"]), (1, 1))
        # The dead process was closed and a fresh one started for the next track.
        self.assertEqual((_DiesOnCha.started, _DiesOnCha.closed), (2, 2))

    def test_each_track_is_waited_for_only_so_long(self):
        """A hung transcriber held the pass until Cancel. The wait is three
        times the track's length, and never less than the floor."""
        waits = []

        class _Records(_FakeProcess):
            def analyse(self, path, timeout=None):
                waits.append(timeout)
                return _lyrics()

        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path, self.rum.path])
        lengths = {self.cha.path: 3600.0, self.rum.path: None}
        with mock.patch("planner.lyrics.client.LyricsProcess", _Records), \
                mock.patch.object(lyrics_pass, "track_secs", side_effect=lengths.get):
            worker.run()
        self.assertEqual(waits, [3 * 3600.0, lyrics_pass.MIN_TRACK_WAIT_SECS])

    def test_every_transcribed_track_gets_its_own_log_line(self):
        """Marcel: "by transcribing lyrics i dont get updated log entries?" The
        run log writes every 5 %, which is hours apart at ~40 s a track."""
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path, self.rum.path])
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess), \
                self.assertLogs("dancesport.lyrics", "INFO") as logs:
            worker.run()
        tracks = [m for m in logs.output if "Lyrics transcribed" in m]
        self.assertEqual(len(tracks), 2)
        self.assertIn("file: Cha One (CC 30).mp3", tracks[0])
        self.assertIn("language: es", tracks[0])
        self.assertIn("status: failed", tracks[1])

    def test_only_tracks_this_model_has_not_done_are_left(self):
        store.put("fpCha", _lyrics())
        store.put("fpRum", _lyrics(model="fw-tiny-int8-b1"))
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path, self.rum.path])
        self.assertEqual(worker.todo(), [self.rum.path])

    def test_a_track_the_other_platforms_engine_did_counts_as_done(self):
        """A transcript merged from a Mac (whisper.cpp) is not run again on
        Windows (faster-whisper), nor the other way round."""
        store.put("fpCha", _lyrics(model=transcriber.FASTER_WHISPER.tag))
        store.put("fpRum", _lyrics(model=transcriber.WHISPER_CPP.tag))
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path, self.rum.path])
        self.assertEqual(worker.todo(), [])

    def test_a_failed_track_is_tried_again(self):
        store.put("fpCha", _lyrics(status=store.STATUS_FAILED))
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path])
        self.assertEqual(worker.todo(), [self.cha.path])

    def test_a_track_left_out_by_hand_is_not_tried_again(self):
        store.put("fpCha", _lyrics(status=store.STATUS_FAILED))
        store.exclude(["fpCha"])
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path])
        self.assertEqual(worker.todo(), [])

    def test_the_pass_names_the_tracks_it_could_not_transcribe_and_why(self):
        from planner.lyrics.client import WorkerError

        class _DiesOnCha(_FakeProcess):
            def analyse(self, path, timeout=None):
                if "Cha" in Path(path).name:
                    raise WorkerError("gave no answer within 1200 s")
                return _lyrics(status="failed")

        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path, self.rum.path])
        reports = []
        worker.report.connect(reports.append)
        with mock.patch("planner.lyrics.client.LyricsProcess", _DiesOnCha):
            worker.run()
        self.assertEqual(worker.failed, [self.cha.path, self.rum.path])
        self.assertEqual(reports[0]["reasons"], {lyrics_pass.CRASHED_HINT: 1,
                                                 worker.fail_hint: 1})

    def test_with_the_ai_check_on_each_sung_transcript_is_checked(self):
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path], ai_key="k")
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess), \
                mock.patch.object(ai_check, "ask", return_value={"profanity": 0.9}) as ask:
            worker.run()
        self.assertEqual(ask.call_args.args, ("k", "quiero robarte un beso", "Cha One (CC 30)"))
        self.assertEqual(store.ai_all(), {"fpCha": (ai_check.MODEL, {"profanity": 0.9})})

    def test_a_forced_run_transcribes_a_track_another_engine_already_did(self):
        """The dialog's "Transcribe again": a Mac transcript ([Music] only) is
        never redone by itself on Windows."""
        store.put("fpCha", store.Lyrics(text="[Music]", model=transcriber.WHISPER_CPP.tag))
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path], force=True)
        self.assertEqual(worker.todo(), [self.cha.path])
        self.assertEqual((worker.to_transcribe, worker.to_ask_only), (1, 0))
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess):
            worker.run()
        self.assertEqual(_FakeProcess.started, 1)
        self.assertEqual(store.get("fpCha").text, "quiero robarte un beso")

    def test_a_new_transcript_drops_jev_answer_on_the_old_text(self):
        store.put("fpCha", store.Lyrics(text="[Music]", model=transcriber.WHISPER_CPP.tag))
        store.put_ai("fpCha", ai_check.MODEL, {"sexual": 0.1})
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path], force=True)
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess):
            worker.run()
        self.assertEqual(store.ai_all(), {})

    def test_a_transcription_that_fails_leaves_the_transcript_made_before(self):
        """Review 2026-12-22 GB4: "Transcribe again" on a title Whisper then
        crashed on, or could not read, left an empty text, and Jev's answer
        was gone with it. An older engine's transcript is run again unforced."""
        from planner.lyrics.client import WorkerError

        class _Dies(_FakeProcess):
            def analyse(self, path, timeout=None):
                raise WorkerError("gave no answer within 1200 s")

        class _CannotRead(_FakeProcess):
            def analyse(self, path, timeout=None):
                return store.Lyrics(text="", model=transcriber.MODEL_TAG,
                                    status=store.STATUS_FAILED)

        old_engine = "fw-tiny-int8-b1"
        for process in (_Dies, _CannotRead):
            for status in (store.STATUS_OK, store.STATUS_LOOP, store.STATUS_SKIPPED):
                for model, force in ((transcriber.MODEL_TAG, True), (old_engine, False)):
                    with self.subTest(process=process.__name__, status=status, force=force):
                        before = _lyrics(model=model, status=status, kid=True)
                        store.put("fpCha", before)
                        store.put_ai("fpCha", ai_check.MODEL, {"sexual": 0.1})
                        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path],
                                                            force=force)
                        reports = []
                        worker.report.connect(reports.append)
                        with mock.patch("planner.lyrics.client.LyricsProcess", process):
                            worker.run()
                        self.assertEqual(store.get("fpCha"), before)
                        self.assertIn("fpCha", store.ai_all())
                        self.assertEqual(reports[0]["errors"], 1)
                        # Nothing to leave out of later runs: it has its text.
                        self.assertEqual(worker.failed, [])

    def test_a_title_left_out_before_that_fails_again_is_failed(self):
        store.put("fpCha", _lyrics(status=store.STATUS_FAILED))
        store.exclude(["fpCha"])
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path], force=True)
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess), \
                mock.patch.object(_FakeProcess, "analyse",
                                  lambda *_a, **_kw: _lyrics(status=store.STATUS_FAILED)):
            worker.run()
        self.assertEqual(store.get("fpCha").status, store.STATUS_FAILED)
        self.assertEqual(worker.failed, [self.cha.path])

    def test_a_damaged_row_transcribed_again_drops_jev_answer(self):
        """Review 2026-12-22 F2: a row that cannot be read counts as not
        analysed, and Jev's answer on its lost text stayed for the new one."""
        store.put("fpCha", _lyrics())
        store.put_ai("fpCha", ai_check.MODEL, {"sexual": 0.1})
        store.db().execute("UPDATE lyrics SET text = ? WHERE fp = ?", (b"damaged", "fpCha"))
        self.assertIsNone(store.get("fpCha"))
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path], force=True)
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess):
            worker.run()
        self.assertEqual(store.get("fpCha").text, "quiero robarte un beso")
        self.assertEqual(store.ai_all(), {})

    def test_the_same_transcript_again_keeps_jev_answer(self):
        store.put("fpCha", _lyrics())
        store.put_ai("fpCha", ai_check.MODEL, {"sexual": 0.1})
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path], force=True)
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess):
            worker.run()
        self.assertIn("fpCha", store.ai_all())

    def test_switching_the_check_on_later_checks_old_transcripts_without_transcribing(self):
        """Re-transcribing the library takes 40 hours; asking Jev a second."""
        store.put("fpCha", _lyrics())
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path], ai_key="k")
        self.assertEqual(worker.todo(), [self.cha.path])
        self.assertEqual(worker.to_transcribe, 0)
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess), \
                mock.patch.object(ai_check, "ask", return_value={"sexual": 0.1}):
            worker.run()
        self.assertEqual(_FakeProcess.started, 0)
        self.assertIn("fpCha", store.ai_all())
        self.assertEqual(worker.todo(), [])

    def test_the_time_left_counts_jev_only_tracks_as_quick(self):
        """Marcel: "the time calc is off because the progressbar thinks
        everything need whisper analzed". After a Whisper track (~40 s) the
        tracks left that only need Jev count at Jev's pace, not Whisper's."""
        third = _entry("Rum Two (RB 25)", "RB")
        self.cache = _Cache({str(self.cha.path): "fpCha", str(self.rum.path): "fpRum",
                             str(third.path): "fpRum2"})
        store.put("fpRum", _lyrics())
        store.put("fpRum2", _lyrics())
        clock = [0.0]

        class _Slow(_FakeProcess):
            def analyse(self, path, timeout=None):
                clock[0] += 40
                return _lyrics()

        def jev(*_args, **_kw):
            clock[0] += 2
            return {"profanity": 0.0}

        worker = lyrics_pass.LyricsAnalyzer(
            self.cache, [self.cha.path, self.rum.path, third.path], ai_key="k")
        etas = []
        # After each track measured; the opening 0 of 3 has no time left yet.
        worker.progress.connect(lambda done, *args: done and etas.append(args[-1]))
        with mock.patch("planner.lyrics.client.LyricsProcess", _Slow), \
                mock.patch.object(ai_check, "ask", side_effect=jev), \
                mock.patch("time.monotonic", lambda: clock[0]):
            worker.run()
        self.assertEqual(etas, [2 * lyrics_pass.JEV_SECS_PER_TRACK, 2.0, 0.0])

    # ===== Core behavior =====
    def test_without_the_check_nothing_leaves_the_pc(self):
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path])
        with mock.patch("planner.lyrics.client.LyricsProcess", _FakeProcess), \
                mock.patch.object(ai_check, "ask") as ask:
            worker.run()
        ask.assert_not_called()

    def test_an_instrumental_is_not_sent(self):
        store.put("fpCha", store.Lyrics(text="Music", model=transcriber.MODEL_TAG,
                                        derived={"instrumental": True}))
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path], ai_key="k")
        self.assertEqual(worker.todo(), [])

    def test_a_bad_key_stops_asking_for_the_rest_of_the_run(self):
        store.put("fpCha", _lyrics())
        store.put("fpRum", _lyrics())
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path, self.rum.path],
                                            ai_key="k")
        with mock.patch.object(ai_check, "ask",
                               side_effect=ai_check.AiCheckStop("HTTP 401")) as ask:
            worker.run()
        self.assertEqual(ask.call_count, 1)
        self.assertEqual(store.ai_all(), {})

    def test_a_failed_request_leaves_the_track_for_the_next_run(self):
        store.put("fpCha", _lyrics())
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path], ai_key="k")
        with mock.patch.object(ai_check, "ask", side_effect=ai_check.AiCheckError("502")):
            worker.run()
        self.assertEqual(worker.todo(), [self.cha.path])

    # ===== Coverage and null checks =====
    def test_a_process_that_will_not_start_is_the_run_error(self):
        from planner.lyrics.client import WorkerError

        class _NoModel(_FakeProcess):
            def start(self):
                raise WorkerError("Whisper model not found")

        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path])
        errors = []
        worker.error.connect(errors.append)
        with mock.patch("planner.lyrics.client.LyricsProcess", _NoModel):
            worker.run()
        self.assertIn("model not found", errors[0])

    def test_cancel_kills_the_process(self):
        worker = lyrics_pass.LyricsAnalyzer(self.cache, [self.cha.path])
        worker.proc = _FakeProcess()
        worker.cancel()
        self.assertEqual(_FakeProcess.closed, 1)


if __name__ == "__main__":
    unittest.main()
