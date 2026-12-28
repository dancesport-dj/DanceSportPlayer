#!/usr/bin/env python3
"""✨ Ask AI's dialog and its button (gui.dialogs.ask_ai_dialog, gui.window.main_ask).

Run:  py -m unittest tests.gui.test_ask_ai_dialog -v

The two workers are replaced by stand-ins that answer at once with a fixed
reply, so no test reaches a model; the plan itself runs for real on a small
fake library.
"""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_askdialog_"))

import shiboken6
from PySide6.QtCore import QObject, QPoint, Qt, QThread, Signal
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QStyledItemDelegate, QWidget

from gui.dialogs.ask_ai_dialog import AskRunWorker
from gui.dialogs.preview import PREVIEW_NEWS
from planner.generate import ask_ai, ask_plan
from planner.models import MusicEntry
from tests.qt_test_support import qapp, reap_widget


def entry(dance, title):
    return MusicEntry(path=Path(f"C:/m/{dance}/{title}.mp3"), title=title, dance=dance,
                      added=time.mktime((2026, 1, 10, 12, 0, 0, 0, 0, -1)), popularity=3)


LIB = [entry("LW", "Moon River"), entry("LW", "Old Waltz"), entry("CC", "Cha One")]


RATED_PLAN = {"plan": [{"op": "filter", "dances": ["LW"]},
                       {"op": "rate", "criteria": "kids"}], "notes": ""}


class FakeWorker(QObject):
    """Answers with `reply` the moment it is started; remembers its request."""
    done = Signal(object)
    error = Signal(str)
    step = Signal(str, str, str)
    cancelled = Signal()
    finished = Signal()
    reply: dict = {}
    requests: list = []
    last = None   # the newest one: the dialog's worker may be its plan run by now

    def __init__(self, request, setup, parent=None):
        super().__init__(parent)
        FakeWorker.requests.append(request)
        FakeWorker.last = self
        self.setup = setup

    def start(self):
        self.done.emit(self.reply)
        self.finished.emit()

    def cancel(self):
        pass

    def isRunning(self):
        return False


class StuckWorker(FakeWorker):
    """Still thinking: never answers. Over once a test emits `finished`."""

    def __init__(self, request, setup, parent=None):
        super().__init__(request, setup, parent)
        self.running = True
        self.finished.connect(self.end)

    def end(self):
        self.running = False

    def start(self):
        pass

    def isRunning(self):
        return self.running


class SyncRunWorker(AskRunWorker):
    """The real plan run, done the moment it is started."""

    def start(self):
        self.run()
        self.finished.emit()

    def isRunning(self):
        return False


class StuckRunWorker(AskRunWorker):
    """A plan run still going: `run()` by hand ends it."""

    def start(self):
        pass

    def isRunning(self):
        return True


class FakeHost:
    """The window's side, without a window."""

    def __init__(self, repository_loaded=True):
        self.loaded = repository_loaded
        self.waiting = []
        self.added = []

    def ask_sources(self):
        return ask_plan.AskSources(favorites=LIB)

    def ask_setup(self):
        return ask_ai.AskSetup(today="2026-11-29")

    def repository_loaded(self):
        return self.loaded

    def ensure_repository(self, then):
        self.waiting.append(then)

    def ask_add_to_wishlist(self, entries):
        self.added.append(("wishlist", entries))
        return "added to the wishlist"

    def ask_add_to_deck(self, entries):
        self.added.append(("deck", entries))
        return "added to the deck"

    def ask_add_as_new_list(self, entries, label):
        self.added.append((label, entries))
        return "new list"


class AskAiDialogTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def setUp(self):
        from gui.dialogs import ask_ai_dialog
        FakeWorker.requests = []
        for name, value in (("AskPlanWorker", FakeWorker), ("AskRunWorker", SyncRunWorker),
                            ("save_settings", mock.Mock())):
            patcher = mock.patch.object(ask_ai_dialog, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.saved = ask_ai_dialog.save_settings
        self.played = []
        self.host = FakeHost()
        self.settings = {}
        self.dlg = ask_ai_dialog.AskAiDialog(lambda: self.settings, self.host,
                                             play_cb=self.played.append)
        self.addCleanup(reap_widget, self.dlg)
        self.dlg.show()

    def ask(self, reply, text="new waltzes for kids"):
        FakeWorker.reply = reply
        self.dlg.request_box.setPlainText(text)
        self.dlg.ask_btn.click()

    def type_lines(self, field, lines):
        """Types the lines into the field, Shift+Enter between them."""
        for i, line in enumerate(lines):
            if i:
                QTest.keyClick(field, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
            QTest.keyClicks(field, line)

    def table_titles(self):
        col = self.column("Title")
        return [self.dlg.table.item(r, col).text() for r in range(self.dlg.table.rowCount())]

    def click_cell(self, row, header):
        table = self.dlg.table
        item = table.item(row, self.column(header))
        self.assertIsNotNone(item, f"{header} is an item of the row, not a cell widget")
        QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton,
                         pos=table.visualItemRect(item).center())

    def tick(self, row):
        item = self.dlg.table.item(row, self.column("✔"))
        self.assertIsNotNone(item, "✔ is a checkable item, not a cell widget")
        item.setCheckState(Qt.CheckState.Checked)

    def style_combo(self):
        from PySide6.QtWidgets import QComboBox
        combos = self.dlg.findChildren(QComboBox)
        self.assertEqual(len(combos), 1, "one All / Standard / Latin filter")
        return combos[0]

    def column(self, header):
        table = self.dlg.table
        return next(c for c in range(table.columnCount())
                    if table.horizontalHeaderItem(c).text() == header)

    def hints(self):
        col = self.column("AI hint")
        return [self.dlg.table.item(r, col).text() for r in range(self.dlg.table.rowCount())]

    # ===== Acceptance criteria =====
    def test_the_result_lands_in_the_table_and_asks_before_rating(self):
        self.ask(RATED_PLAN)
        self.assertEqual(self.table_titles(), ["Moon River", "Old Waltz"])
        self.assertFalse(self.dlg.rate_lbl.isHidden())
        self.assertIn("2 titles, rate them?", self.dlg.rate_lbl.text())
        self.assertTrue(self.dlg.rate_btn.isDefault())

    def test_skip_hides_the_question_and_says_not_rated(self):
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        self.assertTrue(self.dlg.rate_lbl.isHidden())
        self.assertIn("not rated", self.dlg.plan_lbl.text())

    def test_the_conversation_is_open_above_the_table(self):
        """The talk with the model reads like a chat, the result comes below it."""
        talk, table = self.dlg.talk_scroll, self.dlg.table
        self.assertTrue(talk.isVisible())
        self.assertLess(talk.mapTo(self.dlg, talk.rect().bottomLeft()).y(),
                        table.mapTo(self.dlg, table.rect().topLeft()).y())

    def test_a_chat_scroll_still_waiting_goes_with_the_window(self):
        """The random key walk, 2026-12-23: the dialog went with its window
        between a chat line and the scroll it had put off to the next event."""
        self.dlg._scroll_talk_down()
        with mock.patch.object(sys, "excepthook") as raised:
            shiboken6.delete(self.dlg)
            self.app.processEvents()
        raised.assert_not_called()

    def test_the_chat_scrolls_to_the_top_of_the_models_newest_answer(self):
        """Marcel: "scroll to lates speech bubble of the model so we can read
        it drectly"; a note after it must not push it out of view."""
        from gui.dialogs import ask_ai_dialog
        self.dlg.resize(900, 700)
        long = "\n".join(f"line {i}" for i in range(80))
        with mock.patch.object(ask_ai_dialog, "AskPlanWorker", StuckWorker):
            self.ask(RATED_PLAN)
        self.dlg.add_step("sent", "Prompt", long)
        self.dlg.add_step("received", "Reply", long)
        self.dlg.add_step("note", "How it read the request", "only waltzes")
        self.app.processEvents()
        self.app.processEvents()
        bar = self.dlg.talk_scroll.verticalScrollBar()
        self.assertGreater(bar.maximum(), 0, "the chat must be taller than its view")
        self.assertEqual(bar.value(), self.dlg.reply_bubble.y())

    def test_before_the_model_answers_the_chat_follows_the_bottom(self):
        from gui.dialogs import ask_ai_dialog
        self.dlg.resize(900, 700)
        with mock.patch.object(ask_ai_dialog, "AskPlanWorker", StuckWorker):
            self.ask(RATED_PLAN)
        self.dlg.add_step("sent", "Prompt", "\n".join(f"line {i}" for i in range(80)))
        self.app.processEvents()
        self.app.processEvents()
        bar = self.dlg.talk_scroll.verticalScrollBar()
        self.assertEqual(bar.value(), bar.maximum())

    def test_the_model_is_shown_thinking_until_it_answers(self):
        from gui.dialogs import ask_ai_dialog
        with mock.patch.object(ask_ai_dialog, "AskPlanWorker", StuckWorker):
            self.ask(RATED_PLAN)
        self.assertTrue(self.dlg.thinking.isVisible())
        self.dlg.worker.finished.emit()
        self.assertFalse(self.dlg.thinking.isVisible())

    def test_rating_shows_the_model_thinking_too(self):
        from gui.dialogs import ask_ai_dialog
        self.ask(RATED_PLAN)
        with mock.patch.object(ask_ai_dialog, "AskRateWorker",
                               lambda *_a, **_k: StuckWorker("rate", None)):
            self.dlg.rate_btn.click()
        self.assertTrue(self.dlg.thinking.isVisible())

    def test_a_stopped_or_failed_rating_can_still_be_rated_or_skipped(self):
        """Rate/Skip stayed hidden for good and the run was never finished.
        The batches rated before the stop were kept, unsorted, under a line
        saying nothing was changed: they go back to how they were."""
        from gui.dialogs import ask_ai_dialog
        for end in ("cancelled", "error"):
            with self.subTest(end=end):
                self.ask(RATED_PLAN)
                with mock.patch.object(ask_ai_dialog, "AskRateWorker",
                                       lambda *_a, **_k: StuckWorker("rate", None)):
                    self.dlg.rate_btn.click()
                first = self.dlg.run.items[0]
                first.rating, first.hint = 9.0, "lovely"   # the first batch came back
                worker = self.dlg.worker
                worker.cancelled.emit() if end == "cancelled" else worker.error.emit("timeout")
                worker.finished.emit()
                self.assertFalse(self.dlg.rate_lbl.isHidden())
                self.assertTrue(self.dlg.rate_btn.isEnabled())
                self.assertEqual((first.rating, first.hint), (None, ""))
                self.dlg.skip_btn.click()
                self.assertIn("not rated", self.dlg.plan_lbl.text())

    def test_closing_while_it_rates_leaves_a_result_that_can_still_be_rated(self):
        """The window keeps the dialog: reopened, it still said "Rating…",
        without Rate or Skip, on half the scores (DA1)."""
        from gui.dialogs import ask_ai_dialog
        self.ask(RATED_PLAN)
        with mock.patch.object(ask_ai_dialog, "AskRateWorker",
                               lambda *_a, **_k: StuckWorker("rate", None)):
            self.dlg.rate_btn.click()
        first = self.dlg.run.items[0]
        first.rating, first.hint = 9.0, "lovely"
        self.dlg.done(0)
        self.dlg.show()
        self.assertEqual((first.rating, first.hint), (None, ""))
        self.assertNotIn("Rating", self.dlg.plan_lbl.text())
        self.assertTrue(self.dlg.rate_btn.isVisible() and self.dlg.rate_btn.isEnabled())
        self.dlg.skip_btn.click()
        self.assertIn("not rated", self.dlg.plan_lbl.text())

    def test_closing_during_a_question_does_not_leave_it_asking(self):
        from gui.dialogs import ask_ai_dialog
        with mock.patch.object(ask_ai_dialog, "AskPlanWorker", StuckWorker):
            self.ask(RATED_PLAN)
        self.dlg.done(0)
        self.assertIn("Stopped", self.dlg.plan_lbl.text())

    def test_closing_while_the_repository_loads_does_not_leave_it_loading(self):
        self.host.loaded = False
        self.ask({"plan": [{"op": "filter", "root": "repository"}], "notes": ""})
        self.dlg.done(0)
        self.assertIn("Stopped", self.dlg.plan_lbl.text())

    def test_closing_with_nothing_running_keeps_the_plan_line(self):
        self.ask(RATED_PLAN)
        line = self.dlg.plan_lbl.text()
        self.dlg.done(0)
        self.assertEqual(self.dlg.plan_lbl.text(), line)

    def fail_a_question(self, text, end="error"):
        """A second question that brings no answer: A's result stays on show."""
        from gui.dialogs import ask_ai_dialog
        with mock.patch.object(ask_ai_dialog, "AskPlanWorker", StuckWorker):
            self.ask({}, text)
        worker = self.dlg.worker
        worker.cancelled.emit() if end == "cancelled" else worker.error.emit("timeout")
        worker.finished.emit()

    def test_after_a_failed_question_the_result_keeps_its_own_request(self):
        """A's titles went on as the result of B: in the next follow-up and as
        the name of the new list (DA2)."""
        self.ask(RATED_PLAN, "waltz A")
        self.dlg.skip_btn.click()
        self.fail_a_question("samba B")
        self.tick(0)
        self.dlg._add_as_new_list()
        self.assertEqual(self.host.added[-1][0], "✨ waltz A")
        self.narrow_to_one()
        self.assertIn("waltz A", FakeWorker.last.setup.previous)
        self.assertNotIn("samba B", FakeWorker.last.setup.previous)

    def test_a_rating_not_answered_yet_is_asked_again_after_a_failed_question(self):
        from gui.dialogs import ask_ai_dialog
        for end in ("cancelled", "error"):
            with self.subTest(end=end):
                self.ask(RATED_PLAN, "waltz A")
                self.fail_a_question("samba B", end)
                self.assertTrue(self.dlg.rate_btn.isVisible() and self.dlg.rate_btn.isEnabled())
        with mock.patch.object(ask_ai_dialog, "AskRateWorker") as rate:
            self.dlg.rate_btn.click()
        self.assertEqual(rate.call_args.args[1], "waltz A", "rated against the other question")

    def test_back_asks_the_rating_it_left_open(self):
        self.ask(RATED_PLAN)
        self.narrow_to_one()
        self.assertTrue(self.dlg.rate_lbl.isHidden())
        self.dlg.back_btn.click()
        self.assertTrue(self.dlg.skip_btn.isVisible() and self.dlg.skip_btn.isEnabled())
        self.assertIn("2 titles", self.dlg.rate_lbl.text())
        self.dlg.skip_btn.click()
        self.assertIn("not rated", self.dlg.plan_lbl.text())

    def test_play_starts_the_title_and_a_second_click_stops_it(self):
        self.ask(RATED_PLAN)
        self.click_cell(1, "▶")
        self.assertEqual(self.dlg.table.item(1, 0).text(), "■")
        self.click_cell(1, "▶")
        self.assertEqual(self.dlg.table.item(1, 0).text(), "▶")
        self.assertEqual(self.played, [LIB[1].path, None])

    def test_closing_stops_the_title_it_started(self):
        self.ask(RATED_PLAN)
        self.click_cell(0, "▶")
        self.dlg.close()
        self.assertEqual(self.played, [LIB[0].path, None])

    def test_a_title_that_ran_to_its_end_plays_again_on_the_next_click(self):
        """REVIEW 2026-12-22 (DB7): it kept its ■, and the click only stopped."""
        self.ask(RATED_PLAN)
        self.click_cell(0, "▶")
        PREVIEW_NEWS.stopped.emit()
        self.assertEqual(self.dlg.table.item(0, 0).text(), "▶")
        self.click_cell(0, "▶")
        self.assertEqual(self.played, [LIB[0].path, LIB[0].path])

    def key_on_cell(self, row, header, key):
        table = self.dlg.table
        table.setCurrentCell(row, self.column(header))
        QTest.keyClick(table, key)

    def test_space_on_the_tick_column_ticks_the_title_and_plays_nothing(self):
        self.ask(RATED_PLAN)
        self.key_on_cell(1, "✔", Qt.Key.Key_Space)
        self.assertEqual((self.dlg.checked_entries(), self.played), ([LIB[1]], []))
        self.key_on_cell(1, "✔", Qt.Key.Key_Space)
        self.assertEqual(self.dlg.checked_entries(), [])

    def test_enter_on_the_tick_column_still_plays(self):
        self.ask(RATED_PLAN)
        self.key_on_cell(1, "✔", Qt.Key.Key_Return)
        self.assertEqual((self.played, self.dlg.checked_entries()), ([LIB[1].path], []))

    def test_space_on_another_column_still_plays(self):
        self.ask(RATED_PLAN)
        self.key_on_cell(1, "Title", Qt.Key.Key_Space)
        self.assertEqual(self.played, [LIB[1].path])

    def test_a_question_back_is_shown_and_answered_with_the_request(self):
        self.ask({"clarify": "Which age class?"})
        self.assertIn("Which age class?", self.dlg.plan_lbl.text())
        self.assertTrue(self.dlg.follow_up.isEnabled())
        FakeWorker.reply = RATED_PLAN
        self.dlg.follow_up.setPlainText("Kinder")
        self.dlg.follow_btn.click()
        self.assertEqual(FakeWorker.requests[-1],
                         "new waltzes for kids\nYou asked: Which age class?\nAnswer: Kinder")

    def test_a_step_after_the_rating_that_cannot_run_asks_back(self):
        """Review 2026-12-24 DP6."""
        self.ask({"plan": [*RATED_PLAN["plan"], {"op": "filter", "added_since": "lately"}]})
        self.dlg.skip_btn.click()
        self.assertIn("lately", self.dlg.plan_lbl.text())
        self.assertEqual(len(self.table_titles()), 2)      # the result stays on show
        FakeWorker.reply = RATED_PLAN
        self.dlg.follow_up.setPlainText("since May")
        self.dlg.follow_btn.click()
        self.assertIn("new waltzes for kids\nYou asked: ", FakeWorker.requests[-1])
        self.assertIn("Answer: since May", FakeWorker.requests[-1])

    LATE_STEP = {"plan": [*RATED_PLAN["plan"], {"op": "filter", "added_since": "lately"}]}

    def test_a_question_after_the_rating_leaves_the_rating_message(self):
        self.ask(self.LATE_STEP)
        self.dlg._on_rated(self.dlg.run, "not all were rated")
        self.assertIn("not all were rated", self.dlg.plan_lbl.text())
        self.assertIn("❓", self.dlg.plan_lbl.text())

    def test_back_to_a_run_with_an_open_question_asks_it_again(self):
        self.ask(self.LATE_STEP)
        self.dlg.skip_btn.click()
        question = self.dlg.question
        FakeWorker.reply = RATED_PLAN
        self.dlg.follow_up.setPlainText("since May")
        self.dlg.follow_btn.click()
        self.dlg.back_btn.click()
        self.assertEqual(self.dlg.question, question)
        self.assertIn(question, self.dlg.plan_lbl.text())

    def test_a_failed_answer_leaves_the_question_open(self):
        self.ask(self.LATE_STEP)
        self.dlg.skip_btn.click()
        question = self.dlg.question
        for end in (lambda: self.dlg._on_error("timed out"), self.dlg._on_cancelled):
            self.dlg.request, self.dlg.question = "since May", ""   # the answer is out
            end()
            self.assertEqual(self.dlg.question, question)
            self.assertEqual(self.dlg.request, "new waltzes for kids")
            self.assertIn(question, self.dlg.plan_lbl.text())

    def test_the_answer_goes_with_the_result_its_run_narrowed(self):
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        FakeWorker.reply = self.LATE_STEP
        self.dlg.follow_up.setPlainText("only old ones")
        self.dlg.follow_btn.click()          # its rating stays open
        self.ask(RATED_PLAN)                 # a new question
        self.dlg.back_btn.click()
        self.dlg.skip_btn.click()
        self.dlg.follow_up.setPlainText("since May")
        self.dlg.follow_btn.click()
        self.assertIn("new waltzes for kids", FakeWorker.last.setup.previous)

    def test_each_target_receives_the_checked_titles(self):
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        self.tick(1)
        for action in self.dlg.add_menu.actions():
            action.trigger()
        self.assertEqual(self.host.added, [("wishlist", [LIB[1]]), ("deck", [LIB[1]]),
                                           ("✨ new waltzes for kids", [LIB[1]])])
        self.assertEqual(self.dlg.action_lbl.text(), "new list")

    def test_copy_puts_the_checked_titles_on_the_clipboard(self):
        self.ask(RATED_PLAN)
        self.tick(0)
        self.dlg.copy_btn.click()
        self.assertEqual(self.app.clipboard().text(), "LW\tMoon River")

    def test_save_writes_the_checked_titles_as_m3u(self):
        from gui.dialogs import ask_ai_dialog
        self.ask(RATED_PLAN)
        self.tick(0)
        self.tick(1)
        out = Path(tempfile.mkdtemp(prefix="dp_askm3u_")) / "kids.m3u"
        with mock.patch.object(ask_ai_dialog.ask, "save_file", return_value=str(out)):
            self.dlg.save_btn.click()
        self.assertTrue(out.exists())
        text = out.read_text(encoding="utf-8-sig")
        self.assertLess(text.index("Moon River"), text.index("Old Waltz"))

    def test_a_save_that_fails_says_so_and_drops_the_old_saved_line(self):
        """Only the log knew: the line of an earlier save read like this one's (DA4)."""
        from gui.dialogs import ask_ai_dialog
        self.ask(RATED_PLAN)
        self.tick(0)
        self.dlg.action_lbl.setText("💾 2 titles saved to kids.m3u")
        with mock.patch.object(ask_ai_dialog.ask, "save_file", return_value="E:/x/kids.m3u"), \
                mock.patch.object(ask_ai_dialog, "export_flat_m3u",
                                  side_effect=PermissionError("write-protected")), \
                mock.patch.object(ask_ai_dialog.ask, "error") as said:
            self.dlg.save_btn.click()
        self.assertIn("write-protected", said.call_args.args[2])
        self.assertEqual(self.dlg.action_lbl.text(), "")

    def test_my_rules_go_with_every_question_and_are_kept(self):
        self.dlg.rules_edit.setPlainText("no titles under 2:30")
        self.ask(RATED_PLAN)
        self.assertEqual(FakeWorker.last.setup.house_rules, "no titles under 2:30")
        self.assertEqual(self.settings["ask_ai_rules"], "no titles under 2:30")
        self.saved.assert_called_with(self.settings)

    def test_the_last_questions_are_offered_newest_first(self):
        self.ask(RATED_PLAN, text="first")
        self.ask(RATED_PLAN, text="second")
        self.ask(RATED_PLAN, text="first")
        captions = [action.text() for action in self.dlg.history_menu.actions()]
        self.assertEqual(captions, ["first", "second"])
        self.assertEqual(self.settings["ask_ai_history"], ["first", "second"])

    def test_an_ampersand_in_a_question_or_a_file_name_is_shown(self):
        """Qt takes a single one for a shortcut mark and leaves it out (DA10)."""
        from gui.dialogs import ask_ai_dialog
        self.ask(RATED_PLAN, text="Rock & Roll")
        self.assertEqual(self.dlg.history_menu.actions()[0].text(), "Rock && Roll")
        self.dlg.history_menu.actions()[0].trigger()
        self.assertEqual(self.dlg.request_box.toPlainText(), "Rock & Roll")
        with mock.patch.object(ask_ai_dialog.ask, "open_files",
                               return_value=["C:/m/Standard & Latin.m3u"]):
            self.dlg._pick_reference()
        self.assertEqual(self.dlg.reference_btn.text(), "📂  Standard && Latin.m3u")

    def test_enter_sends_the_question_and_clears_the_field(self):
        FakeWorker.reply = RATED_PLAN
        self.type_lines(self.dlg.request_box, ["new waltzes"])
        QTest.keyClick(self.dlg.request_box, Qt.Key.Key_Return)
        self.assertEqual(FakeWorker.requests, ["new waltzes"])
        self.assertEqual(self.dlg.request_box.toPlainText(), "")

    def test_shift_enter_starts_a_new_line_and_sends_nothing(self):
        self.type_lines(self.dlg.request_box, ["waltzes", "for kids"])
        self.assertEqual(FakeWorker.requests, [])
        self.assertEqual(self.dlg.request_box.toPlainText(), "waltzes\nfor kids")

    def test_a_question_of_several_lines_reaches_the_model_whole(self):
        FakeWorker.reply = RATED_PLAN
        self.type_lines(self.dlg.request_box, ["  waltzes", "", "for kids  "])
        QTest.keyClick(self.dlg.request_box, Qt.Key.Key_Return)
        self.assertEqual(FakeWorker.requests, ["waltzes\n\nfor kids"])

    def test_ctrl_enter_sends_too(self):
        FakeWorker.reply = RATED_PLAN
        self.type_lines(self.dlg.request_box, ["waltzes", "for kids"])
        QTest.keyClick(self.dlg.request_box, Qt.Key.Key_Return,
                       Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(FakeWorker.requests, ["waltzes\nfor kids"])

    def test_the_follow_up_takes_several_lines_and_enter_sends_it(self):
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        self.type_lines(self.dlg.follow_up, ["only one", "and no remixes"])
        self.assertEqual(len(FakeWorker.requests), 1)
        QTest.keyClick(self.dlg.follow_up, Qt.Key.Key_Return)
        self.assertEqual(FakeWorker.requests[-1], "only one\nand no remixes")
        self.assertEqual(self.dlg.follow_up.toPlainText(), "")

    def test_the_fields_grow_with_their_text_up_to_eight_lines(self):
        for field in (self.dlg.request_box, self.dlg.follow_up):
            field.setEnabled(True)
            start = field.height()
            self.type_lines(field, ["line"] * 3)
            self.assertEqual(field.height(), start, "three lines high from the start")
            self.type_lines(field, ["line"] * 4)   # six lines now: three plus three new ones
            six = field.height()
            self.assertGreater(six, start)
            self.type_lines(field, ["line"] * 3)
            eight = field.height()
            self.type_lines(field, ["line"] * 7)
            self.assertEqual(field.height(), eight, "stops growing at eight lines")
            self.assertGreater(eight, six)

    def test_a_long_result_fills_the_table_without_freezing_the_window(self):
        """What made it slow is counted, so a busy machine changes nothing.
        Columns sized to their contents measured all rows again on each new
        row (400 rows took 19.6 s), a widget in a cell of every row took 72 s
        for 5000."""
        table, count = self.dlg.table, 400
        measured, told = [], []

        class Counting(QStyledItemDelegate):
            def sizeHint(self, option, index):
                measured.append(index.row())
                return super().sizeHint(option, index)

        table.setItemDelegate(Counting(table))
        table.model().dataChanged.connect(lambda *_: told.append(1))
        widgets = len(table.findChildren(QWidget))
        self.dlg.run = ask_plan.AskRun(items=[
            ask_plan.AskItem(entry("LW", f"Title {i}"), hint="fits") for i in range(count)])
        self.dlg._show_result()
        self.app.processEvents()
        self.assertEqual(table.rowCount(), count)
        self.assertLessEqual(len(measured), count * table.columnCount(),
                             "a cell is measured more than once")
        self.assertEqual(len(table.findChildren(QWidget)), widgets, "rows carry widgets")
        self.assertEqual(len(told), 1, "the view hears of the rows once, not cell by cell")

    def test_the_table_has_the_library_columns_and_the_ai_ones(self):
        self.ask(RATED_PLAN)
        table = self.dlg.table
        headers = [table.horizontalHeaderItem(c).text() for c in range(table.columnCount())]
        self.assertEqual(headers, ["▶", "Dance", "Artist", "Title", "BPM", "⏱", "Pop",
                                   "Class", "Added", "AI hint", "Last year", "✔"])
        self.assertEqual([table.item(r, 0).text() for r in range(2)], ["▶", "▶"])
        self.assertEqual(table.item(0, self.column("Added")).text(), "2026-01-10")
        self.assertEqual(table.item(0, self.column("Pop")).text(), "★3")

    def test_the_rows_carry_the_library_tooltips(self):
        # Marcel: the result table should show the same row tooltips as the library.
        from gui.common import bpm_tooltip, entry_tooltip
        items = [ask_plan.AskItem(LIB[2], rating=4, hint="a bright cha cha the kids know"),
                 ask_plan.AskItem(LIB[0])]
        self.dlg.run = ask_plan.AskRun(items=items)
        self.dlg._show_result()
        tip = self.dlg.table.tooltip_cb
        self.assertEqual(tip(0, self.column("Title")), entry_tooltip(LIB[2]))
        self.assertEqual(tip(1, self.column("Artist")), entry_tooltip(LIB[0]))
        self.assertEqual(tip(0, self.column("BPM")), bpm_tooltip(LIB[2]))
        self.assertIn("a bright cha cha the kids know", tip(0, self.column("AI hint")))
        self.assertEqual(tip(1, self.column("AI hint")), "")

    def test_no_row_carries_a_cell_widget(self):
        self.ask(RATED_PLAN)
        table = self.dlg.table
        widgets = [(r, c) for r in range(table.rowCount()) for c in range(table.columnCount())
                   if table.cellWidget(r, c) is not None]
        self.assertEqual(widgets, [])

    def test_a_header_click_sorts_and_play_and_tick_follow_the_rows(self):
        self.ask({"plan": [{"op": "filter"}], "notes": ""})
        header = self.dlg.table.horizontalHeader()
        x = header.sectionViewportPosition(self.column("Title")) + 5
        for _ in range(2):   # ascending, then descending
            QTest.mouseClick(header.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(x, 5))
        self.assertEqual(self.table_titles(), ["Old Waltz", "Moon River", "Cha One"])
        self.click_cell(0, "▶")
        self.assertEqual(self.played, [LIB[1].path])
        self.tick(0)
        self.assertEqual(self.dlg.checked_entries(), [LIB[1]])

    def test_a_new_result_comes_in_the_plans_order_not_the_last_header_sort(self):
        self.ask({"plan": [{"op": "filter"}], "notes": ""})
        header = self.dlg.table.horizontalHeader()
        x = header.sectionViewportPosition(self.column("Title")) + 5
        for _ in range(2):   # Title, descending
            QTest.mouseClick(header.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(x, 5))
        self.ask({"plan": [{"op": "filter"}, {"op": "sort", "by": "title"}], "notes": ""})
        self.assertEqual(self.table_titles(), ["Cha One", "Moon River", "Old Waltz"])
        self.assertEqual(header.sortIndicatorSection(), -1)

    def test_play_rewrites_only_the_row_it_leaves_and_the_row_it_starts(self):
        from PySide6.QtWidgets import QTableWidgetItem
        items = [ask_plan.AskItem(entry("LW", f"Title {i}")) for i in range(50)]
        self.dlg.run = ask_plan.AskRun(items=items)
        self.dlg._show_result()
        self.click_cell(1, "▶")
        written = []
        real = QTableWidgetItem.setText

        def spy(item, text):
            written.append(item.row())
            real(item, text)

        with mock.patch.object(QTableWidgetItem, "setText", spy):
            self.click_cell(3, "▶")
        self.assertEqual(sorted(written), [1, 3])
        self.assertEqual([self.dlg.table.item(r, 0).text() for r in (1, 3)], ["▶", "■"])

    def test_space_plays_the_selected_row_but_types_in_the_question_field(self):
        self.ask(RATED_PLAN)
        table = self.dlg.table
        table.setCurrentCell(1, self.column("Title"))
        table.setFocus()
        QTest.keyClick(table, Qt.Key.Key_Space)
        self.assertEqual(self.played, [LIB[1].path])
        self.dlg.request_box.setFocus()
        QTest.keyClick(self.dlg.request_box, Qt.Key.Key_Space)
        self.assertEqual(self.dlg.request_box.toPlainText(), " ")
        self.assertEqual(self.played, [LIB[1].path])

    def row_numbers(self):
        table = self.dlg.table
        return [table.verticalHeaderItem(r).text() for r in range(table.rowCount())
                if not table.isRowHidden(r)]

    def test_the_rows_are_numbered(self):
        self.ask({"plan": [{"op": "filter"}], "notes": ""})
        self.assertTrue(self.dlg.table.verticalHeader().isVisible())
        self.assertEqual(self.row_numbers(), ["1", "2", "3"])

    def test_the_numbers_count_only_the_rows_on_show(self):
        self.ask({"plan": [{"op": "filter"}], "notes": ""})
        combo = self.style_combo()
        combo.setCurrentIndex(combo.findData("Latin"))
        self.assertEqual(self.row_numbers(), ["1"])

    def test_the_style_filter_shows_one_dance_family(self):
        self.ask({"plan": [{"op": "filter"}], "notes": ""})
        combo = self.style_combo()

        def shown():
            return [t for r, t in enumerate(self.table_titles())
                    if not self.dlg.table.isRowHidden(r)]

        combo.setCurrentIndex(combo.findData("Latin"))
        self.assertEqual(shown(), ["Cha One"])
        combo.setCurrentIndex(combo.findData("Standard"))
        self.assertEqual(shown(), ["Moon River", "Old Waltz"])
        self.tick(2)
        self.assertEqual(self.dlg.checked_entries(), [], "a hidden row is not taken")
        combo.setCurrentIndex(combo.findData(""))
        self.assertEqual(shown(), ["Moon River", "Old Waltz", "Cha One"])

    def test_a_tick_hidden_by_the_style_filter_survives_a_header_sort(self):
        self.ask({"plan": [{"op": "filter"}], "notes": ""})
        combo = self.style_combo()
        self.tick(2)                                  # Cha One
        combo.setCurrentIndex(combo.findData("Standard"))
        header = self.dlg.table.horizontalHeader()
        x = header.sectionViewportPosition(self.column("Title")) + 5
        QTest.mouseClick(header.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(x, 5))
        combo.setCurrentIndex(combo.findData(""))
        self.assertEqual(self.dlg.checked_entries(), [LIB[2]])

    def test_a_plan_without_rating_hints_what_matched(self):
        # The user's click test: a plain question got a plan with no rate step,
        # only the plan call ran, and every hint stayed empty.
        from planner.terms import dance_name
        self.ask({"plan": [{"op": "filter", "dances": ["LW"]}], "notes": ""})
        self.assertEqual(self.hints(), [dance_name("LW")] * 2)
        self.assertFalse(self.dlg.table.isColumnHidden(self.column("AI hint")))

    def test_a_skipped_rating_still_hints_what_matched(self):
        from planner.terms import dance_name
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        self.assertEqual(self.hints(), [dance_name("LW")] * 2)

    def test_the_hint_column_hides_when_nothing_can_be_said(self):
        self.ask({"plan": [{"op": "filter"}], "notes": ""})
        self.assertEqual(len(self.table_titles()), 3)
        self.assertTrue(self.dlg.table.isColumnHidden(self.column("AI hint")))

    def test_several_reference_files_reach_the_prompt_and_mark_their_titles(self):
        from gui.dialogs import ask_ai_dialog
        folder = Path(tempfile.mkdtemp(prefix="dp_askref_"))
        picked = []
        for name, e in (("Kinder 2025.m3u", LIB[0]), ("Junioren 2025.m3u", LIB[2])):
            path = folder / name
            path.write_text(f"#EXTM3U\n#EXTINF:0,{e.title}\n{e.path}\n", encoding="utf-8")
            picked.append(str(path))
        with mock.patch.object(ask_ai_dialog.ask, "open_file", return_value=""), \
                mock.patch.object(ask_ai_dialog.ask, "open_files", return_value=picked):
            self.dlg.reference_btn.click()
        self.ask({"plan": [{"op": "filter"}, {"op": "reference", "file": "picked"}],
                  "notes": ""})
        _system, user = ask_ai.build_plan_prompt("q", FakeWorker.last.setup)
        self.assertIn("Kinder 2025.m3u", user)
        self.assertIn("Junioren 2025.m3u", user)
        self.assertNotIn(str(folder), user, "names only, never a path")
        col = self.column("Last year")
        marks = {t: self.dlg.table.item(r, col).text() for r, t in enumerate(self.table_titles())}
        self.assertEqual(marks, {"Moon River": "✔", "Old Waltz": "", "Cha One": "✔"})

    # ===== Core behavior =====
    def test_a_reopened_dialog_brings_rules_and_questions_back(self):
        from gui.dialogs.ask_ai_dialog import AskAiDialog
        stored = {"ask_ai_rules": "kids only", "ask_ai_history": ["a", "b"]}
        dlg = AskAiDialog(lambda: stored, self.host)
        self.addCleanup(reap_widget, dlg)
        self.assertEqual(dlg.rules_edit.toPlainText(), "kids only")
        self.assertEqual(len(dlg.history_menu.actions()), 2)
        self.assertEqual(dlg.request_box.toPlainText(), "")

    def test_a_question_from_the_history_comes_back_with_all_its_lines(self):
        self.ask(RATED_PLAN, text="waltzes\nfor kids")
        action = self.dlg.history_menu.actions()[0]
        self.assertEqual(action.text(), "waltzes for kids")
        action.trigger()
        self.assertEqual(self.dlg.request_box.toPlainText(), "waltzes\nfor kids")

    def test_the_history_keeps_twenty_questions(self):
        for n in range(22):
            self.ask(RATED_PLAN, text=f"q{n}")
        self.assertEqual(len(self.settings.get("ask_ai_history", [])), 20)
        self.assertEqual(self.settings["ask_ai_history"][0], "q21")

    def test_a_follow_up_carries_the_last_result(self):
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        FakeWorker.reply = {"plan": [{"op": "filter", "root": "previous"},
                                     {"op": "limit", "n": 1}], "notes": ""}
        self.dlg.follow_up.setPlainText("only one")
        self.dlg.follow_btn.click()
        self.assertEqual(self.table_titles(), ["Moon River"])
        self.assertIn("new waltzes for kids", FakeWorker.last.setup.previous)

    def narrow_to_one(self):
        FakeWorker.reply = {"plan": [{"op": "filter", "root": "previous"},
                                     {"op": "limit", "n": 1}], "notes": ""}
        self.dlg.follow_up.setPlainText("only one")
        self.dlg.follow_btn.click()

    def test_back_shows_the_result_before_the_follow_up(self):
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        before = self.table_titles()
        self.assertFalse(self.dlg.back_btn.isEnabled(), "nothing to go back to yet")
        self.narrow_to_one()
        self.assertEqual(len(self.table_titles()), 1)
        self.dlg.back_btn.click()
        self.assertEqual(self.table_titles(), before)
        self.assertFalse(self.dlg.back_btn.isEnabled())

    def test_back_drops_a_plan_that_waits_for_the_repository(self):
        """It ran when the repository arrived and replaced the result just
        brought back (DA3)."""
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        before = self.table_titles()
        self.narrow_to_one()
        self.host.loaded = False
        self.ask({"plan": [{"op": "filter", "root": "repository", "dances": ["CC"]}],
                  "notes": ""})
        self.dlg.back_btn.click()
        self.host.waiting[0]()
        self.assertEqual(self.table_titles(), before)

    def test_a_follow_up_after_back_narrows_the_restored_result(self):
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        self.narrow_to_one()
        self.dlg.back_btn.click()
        self.narrow_to_one()
        self.assertIn("new waltzes for kids", FakeWorker.last.setup.previous)
        self.assertNotIn("only one", FakeWorker.last.setup.previous)

    def test_enter_while_a_question_runs_starts_no_second_one(self):
        from gui.dialogs import ask_ai_dialog
        with mock.patch.object(ask_ai_dialog, "AskPlanWorker", StuckWorker):
            self.ask(RATED_PLAN)
            self.dlg.request_box.setPlainText("again")
            QTest.keyClick(self.dlg.request_box, Qt.Key.Key_Return)
        self.assertEqual(FakeWorker.requests, ["new waltzes for kids"])

    def test_the_plan_runs_off_the_window_thread(self):
        """REVIEW 2026-12-07: filtering the whole repository and reading the
        reference playlists froze the window for a third of a second and more."""
        from gui.dialogs import ask_ai_dialog
        ran_on = []
        real_run = ask_plan.run_plan

        def run_plan(plan, sources):
            ran_on.append(QThread.currentThread())
            return real_run(plan, sources)

        with (mock.patch.object(ask_ai_dialog, "AskRunWorker", AskRunWorker),
              mock.patch.object(ask_plan, "run_plan", run_plan)):
            self.ask(RATED_PLAN)
            deadline = time.monotonic() + 5
            while self.dlg.stop_btn.isEnabled() and time.monotonic() < deadline:
                QTest.qWait(10)
        self.assertEqual(len(ran_on), 1)
        self.assertIsNot(ran_on[0], self.app.thread())
        self.assertEqual(self.table_titles(), ["Moon River", "Old Waltz"])

    def test_the_window_stays_busy_while_the_plan_runs(self):
        """The model's answer ends its own thread while the plan's has just
        started: that end must not hand Ask and Follow-up back."""
        from gui.dialogs import ask_ai_dialog
        with mock.patch.object(ask_ai_dialog, "AskRunWorker", StuckRunWorker):
            self.ask(RATED_PLAN)
        self.assertTrue(self.dlg.stop_btn.isEnabled())
        self.assertFalse(self.dlg.ask_btn.isEnabled())

    def test_a_plan_run_stopped_leaves_the_last_result_as_it_was(self):
        from gui.dialogs import ask_ai_dialog
        self.ask(RATED_PLAN)
        self.dlg.skip_btn.click()
        before = self.table_titles()
        with mock.patch.object(ask_ai_dialog, "AskRunWorker", StuckRunWorker):
            self.narrow_to_one()
        self.dlg.stop_btn.click()
        worker = self.dlg.worker
        worker.run()   # the plan ends after the stop: its result is dropped
        worker.finished.emit()
        self.assertEqual(self.table_titles(), before)
        self.assertIn("Stopped", self.dlg.plan_lbl.text())
        self.assertTrue(self.dlg.ask_btn.isEnabled())

    def test_a_plan_on_the_repository_waits_for_it_to_load(self):
        self.host.loaded = False
        self.ask({"plan": [{"op": "filter", "root": "repository"}], "notes": ""})
        self.assertEqual(self.table_titles(), [])
        self.assertEqual(len(self.host.waiting), 1)

    def test_a_plan_waiting_for_the_repository_is_dropped_when_the_dialog_closed(self):
        self.host.loaded = False
        self.ask({"plan": [{"op": "filter", "root": "repository"}], "notes": ""})
        self.dlg.done(0)
        self.host.loaded = True
        with mock.patch.object(self.dlg, "_execute") as executed:
            self.host.waiting[0]()
        executed.assert_not_called()

    def test_rated_titles_show_score_hint_and_twin(self):
        item = ask_plan.AskItem(LIB[0], rating=4, hint="bright", twin="Old Waltz")
        from gui.dialogs.ask_ai_table import hint_text
        self.assertEqual(hint_text(item), "4/5 · bright   ≈ Old Waltz")

    def test_a_doubtful_title_says_why_in_the_hint_column(self):
        item = ask_plan.AskItem(LIB[0], rating=4, hint="bright",
                                kid_note="maybe not for kids (sexual words)")
        from gui.dialogs.ask_ai_table import hint_text
        self.assertEqual(hint_text(item), "4/5 · bright   maybe not for kids (sexual words)")

    # ===== Coverage and null checks =====
    def test_nothing_checked_sends_nothing(self):
        self.ask(RATED_PLAN)
        self.dlg.add_menu.actions()[0].trigger()
        self.assertEqual(self.host.added, [])
        self.assertIn("Tick the titles first", self.dlg.action_lbl.text())

    def test_an_empty_request_asks_the_grey_default(self):
        """Marcel: the kids' question of the last 18 months, grey in the field,
        is asked when nothing else is typed."""
        default = self.dlg.request_box.placeholderText()
        self.assertIn("18 months", default)
        self.ask(RATED_PLAN, text="  ")
        self.assertEqual(FakeWorker.requests, [default])


class AskAiButtonTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    # ===== Acceptance criteria =====
    def test_the_button_waits_for_the_library(self):
        from gui.config_panel import ConfigPanel
        cfg = ConfigPanel()
        self.addCleanup(reap_widget, cfg)
        self.assertFalse(cfg.ask_ai_btn.isEnabled())
        cfg.set_library_status("ready", enable_generate=True)
        self.assertTrue(cfg.ask_ai_btn.isEnabled())


class AskAiWindowTest(unittest.TestCase):
    """The real MainWindow opens one dialog and keeps it."""

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings

        from tests.qt_test_support import stub_window_startup
        cls.qs_dir = tempfile.mkdtemp(prefix="dp_askdialog_qs_")
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, cls.qs_dir)
        cls.app = qapp()
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    # ===== Acceptance criteria =====
    def test_the_button_opens_one_dialog_and_finds_it_again(self):
        from gui.dialogs.ask_ai_dialog import AskAiDialog
        win = self.window()
        win.cfg.ask_ai_requested.emit()
        win.cfg.ask_ai_requested.emit()
        self.assertEqual(len(win.findChildren(AskAiDialog)), 1)
        self.assertTrue(win.findChild(AskAiDialog).isVisible())

    def test_checked_titles_go_onto_the_focused_wishlist(self):
        """Review 2026-12-22 WA1: they always went onto wishlist 1."""
        win = self.window()
        first, second = win._deckset.wishlists[:2]
        for wl in (first, second):
            wl._resolve_drop_entries = lambda files: [by_path(p) for p in files]
        win._on_table_focused(second)
        msg = win.ask_add_to_wishlist(LIB[:2])
        self.assertEqual(paths_on(second), [LIB[0].path, LIB[1].path])
        self.assertEqual(paths_on(first), [])
        self.assertIn("2 of 2", msg)

    def test_with_a_deck_focused_they_go_onto_the_first_wishlist(self):
        win = self.window()
        wl = win._deckset.wishlists[0]
        wl._resolve_drop_entries = lambda files: [by_path(p) for p in files]
        win._on_table_focused(win._deckset.table)
        win.ask_add_to_wishlist(LIB[:2])
        self.assertEqual(paths_on(wl), [LIB[0].path, LIB[1].path])

    def test_checked_titles_fill_an_empty_active_deck_as_a_flat_list(self):
        win = self.window()
        table = win._deckset.table
        win.ask_add_to_deck(LIB[:2])
        self.assertEqual(paths_on(table), [LIB[0].path, LIB[1].path])
        self.assertTrue(table.plays_flat())

    def test_a_flat_active_deck_grows_at_its_end_without_repeats(self):
        win = self.window()
        table = win._deckset.table
        win.ask_add_to_deck(LIB[:1])
        msg = win.ask_add_to_deck(LIB[:2])
        self.assertEqual(paths_on(table), [LIB[0].path, LIB[1].path])
        self.assertIn("1 of 2", msg)

    def test_a_new_flat_list_takes_the_first_empty_deck(self):
        win = self.window()
        first = win._deckset.decks[0]
        win.ask_add_to_deck(LIB[:1])
        win.ask_add_as_new_list(LIB[1:], "✨ kids")
        second = win._deckset.table
        self.assertIsNot(second, first)
        self.assertEqual(paths_on(second), [LIB[1].path, LIB[2].path])
        self.assertEqual(paths_on(first), [LIB[0].path])

    def test_a_question_after_settings_ok_lands_in_the_new_settings(self):
        """Review 12-07 F1: ⚙ Settings OK hands the window a new dict; the
        dialog kept the old one and wrote it back over the new settings."""
        from gui.dialogs import ask_ai_dialog
        win = self.window()
        win.cfg.ask_ai_requested.emit()
        dlg = win.findChild(ask_ai_dialog.AskAiDialog)
        win._settings = {**win._settings, "new_after_ok": True}
        with mock.patch.object(ask_ai_dialog, "save_settings") as save:
            dlg._remember_question("waltzes for kids")
        self.assertEqual(win._settings["ask_ai_history"][0], "waltzes for kids")
        self.assertIs(save.call_args.args[0], win._settings)

    # ===== Core behavior =====
    def test_the_sources_read_an_empty_library(self):
        win = self.window()
        sources = win.ask_sources()
        self.assertEqual(list(sources.favorites), [])
        self.assertIsNone(win.ask_sources().resolve(Path("C:/gone/x.mp3")))

    def window(self):
        win = self.gui.MainWindow()
        win.loading_dlg.accept()
        self.addCleanup(reap_widget, win)
        return win


def by_path(p):
    return next(e for e in LIB if str(e.path) == str(p))


def paths_on(table):
    return [e.path for e in table.row_meta.entries()]


if __name__ == "__main__":
    unittest.main()
