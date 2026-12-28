"""✨ Ask AI: a free question about the music library, and its answer as a table.

Top to bottom: the request (with the last questions behind 🕘); the
conversation with the model, read like a chat with a "thinking" line while it
works, and under it a follow-up field that keeps the result as context; then,
below a splitter, the plan as readable lines, the rate question ("84 titles,
rate them?") and the result table (gui.dialogs.ask_ai_table: the library's
columns, ▶ pre-hear).

Not modal: the operator keeps working on the decks while the model thinks.
The window's side (the library, the decks) is reached through `AskHost`.
"""
import dataclasses
import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from gui.ai_workers import AskPlanWorker, AskRateWorker
from gui.chat_input import ChatInput
from gui.dialogs.ai_transcript import Bubble
from gui.dialogs.ask_ai_table import AskResultTable
from gui.dialogs.preview import PREVIEW_NEWS, preview_over, release_decks, stop_own_preview
from gui.workers import adopt_running
from planner import i18n
from planner.generate import ask_ai, ask_plan
from planner.models import MusicEntry
from planner.playlist.m3u import export_flat_m3u
from shared import ask
from shared.plain_text import plain_label, plain_tip
from shared.stores import save_settings
from shared.widgets import name_by_tip

log = logging.getLogger("dancesport.ask_ai")


class AskRunWorker(QThread):
    """✨ Ask AI, between the turns: the plan's own steps. Filtering the whole
    repository and reading reference playlists take a third of a second and
    more, so they run off the window's thread. A stop cannot cut the steps
    short; their result is dropped instead."""
    done = Signal(object, object)      # (the model's reply, the AskRun)
    error = Signal(str)
    step = Signal(str, str, str)       # unused: `_start` connects every worker's
    cancelled = Signal()

    def __init__(self, reply: dict, sources: ask_plan.AskSources, parent=None):
        super().__init__(parent)
        self.reply = reply
        self.sources = sources
        self.stop_flag = threading.Event()

    def cancel(self):
        self.stop_flag.set()

    def run(self):
        try:
            run = ask_plan.run_plan(self.reply["plan"], self.sources)
        except Exception as exc:
            log.exception("✨ Ask AI plan run failed")
            self.error.emit(str(exc))
            return
        if self.stop_flag.is_set():
            log.info("⏹ Ask AI plan run stopped")
            self.cancelled.emit()
        else:
            self.done.emit(self.reply, run)


class AskHost(Protocol):
    """What the dialog needs of the main window."""

    def ask_sources(self) -> ask_plan.AskSources: ...
    def ask_setup(self) -> ask_ai.AskSetup: ...
    def repository_loaded(self) -> bool: ...
    def ensure_repository(self, then: Callable[[], None]) -> None: ...
    def ask_add_to_wishlist(self, entries: list[MusicEntry]) -> str: ...
    def ask_add_to_deck(self, entries: list[MusicEntry]) -> str: ...
    def ask_add_as_new_list(self, entries: list[MusicEntry], label: str) -> str: ...


HISTORY_MAX = 20


SPEAKER = {"sent": "📋  Planner", "received": "🤖  Model"}


class AskAiDialog(QDialog):
    """✨ Ask AI. One request at a time; a follow-up starts from the last result."""

    @property
    def settings(self) -> dict:
        """The window's settings as they are now. ⚙ Settings OK hands the window
        a new dict; a dict kept from the first open wrote the old settings back
        (review 12-07 F1)."""
        return self.settings_of()

    def __init__(self, settings_of: Callable[[], dict], host: AskHost, parent=None, *,
                 play_cb=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowMinMaxButtonsHint
                            | Qt.WindowType.WindowCloseButtonHint)
        self.setWindowTitle("✨  Ask AI")
        self.resize(1180, 720)
        self.settings_of = settings_of
        self.host = host
        self.play_cb = play_cb
        self.started: Path | None = None      # the title this window put on the player
        PREVIEW_NEWS.stopped.connect(self._on_preview_news)
        self.request = ""                     # the request the current run answers
        self.question = ""                    # what the model asked back, if anything
        self.run: ask_plan.AskRun | None = None
        self.sources: ask_plan.AskSources | None = None
        self.previous: tuple[str, ask_plan.AskRun] | None = None
        self.run_request = ""                 # the request self.run answered
        self.run_sources: ask_plan.AskSources | None = None   # and what it ran on
        self.run_previous: tuple[str, ask_plan.AskRun] | None = None   # and what it narrowed
        # ↩ Back: the results a newer run replaced, newest last.
        self.earlier: list[tuple[str, ask_plan.AskRun, ask_plan.AskSources | None,
                                 tuple[str, ask_plan.AskRun] | None]] = []
        self.picked_references: tuple[Path, ...] = ()
        # While a rating runs: each title's (item, rating, unknown, hint) from
        # before it, to put back when the rating fails or is stopped.
        self.unrated: list[tuple] | None = None
        # The plan that waits for the repository to load; a newer question or
        # closing the dialog drops it (review 12-07 F33).
        self.waiting_reply: dict | None = None
        self.worker = None
        self.refocus: ChatInput | None = None   # the field to give the focus back after a turn
        self.reply_bubble: QWidget | None = None   # the model's newest answer in this turn

        lyt = QVBoxLayout(self)
        lyt.addLayout(self._request_row())
        lyt.addWidget(self._rules_area())
        split = QSplitter(Qt.Orientation.Vertical, self)
        split.setChildrenCollapsible(False)
        split.addWidget(self._chat_pane())
        split.addWidget(self._result_pane())
        split.setStretchFactor(1, 1)
        split.setSizes([260, 460])
        lyt.addWidget(split, stretch=1)
        # Only once the buttons sit in the dialog: set earlier, the panes' move
        # into it took the default away again.
        self.rate_btn.setDefault(True)
        self._show_rate_question(False)

    # ── building ─────────────────────────────────────────────────────────────
    def _chat_pane(self) -> QWidget:
        """The talk with the model on top, read like a chat, the follow-up under it."""
        pane = QWidget()
        lyt = QVBoxLayout(pane)
        lyt.setContentsMargins(0, 0, 0, 0)
        lyt.addWidget(self._conversation_area(), stretch=1)
        lyt.addLayout(self._follow_up_row())
        self.talk_btn.setChecked(True)
        return pane

    def _result_pane(self) -> QWidget:
        pane = QWidget()
        lyt = QVBoxLayout(pane)
        lyt.setContentsMargins(0, 0, 0, 0)
        self.plan_lbl = plain_label("Type a request about your music, e.g. “new favorites for "
                                    "LW CC RB JV that suit kids, mark last year's Kinder list”.")
        self.plan_lbl.setWordWrap(True)
        lyt.addWidget(self.plan_lbl)
        lyt.addLayout(self._rate_row())
        self.table = AskResultTable(self._toggle_play)
        lyt.addWidget(self.table, stretch=1)
        lyt.addLayout(self._action_row())
        return pane

    def _request_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self.request_box = ChatInput()
        self.request_box.setPlaceholderText(
            i18n.t("Dance music for kids from the last 18 months"))
        self.request_box.submitted.connect(self._ask_new)
        row.addWidget(self.request_box, stretch=1)
        self.history_btn = QToolButton()
        self.history_btn.setText("🕘")
        self.history_btn.setToolTip("Your last questions")
        name_by_tip(self.history_btn)
        self.history_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.history_menu = QMenu(self.history_btn)
        self.history_btn.setMenu(self.history_menu)
        self._fill_history()
        row.addWidget(self.history_btn)
        self.ask_btn = QPushButton("✨  Ask")
        self.ask_btn.clicked.connect(self._ask_new)
        row.addWidget(self.ask_btn)
        self.reference_btn = QPushButton("📂  Reference…")
        self.reference_btn.setToolTip("Pick one or more playlists to compare with, instead\n"
                                      "of the one found by year and age class.")
        self.reference_btn.clicked.connect(self._pick_reference)
        row.addWidget(self.reference_btn)
        self.stop_btn = QPushButton("⏹  Stop")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop)
        row.addWidget(self.stop_btn)
        return row

    def _rate_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self.family_combo = QComboBox()
        self.family_combo.addItem("All dances", "")
        self.family_combo.addItem("— Standard —", "Standard")
        self.family_combo.addItem("— Latin —", "Latin")
        self.family_combo.currentIndexChanged.connect(
            lambda _i: self.table.set_family(self.family_combo.currentData()))
        row.addWidget(self.family_combo)
        self.rate_lbl = plain_label("")
        row.addWidget(self.rate_lbl, stretch=1)
        self.rate_btn = QPushButton("✨  Rate")
        self.rate_btn.clicked.connect(self._rate)
        row.addWidget(self.rate_btn)
        self.skip_btn = QPushButton("Skip")
        self.skip_btn.clicked.connect(self._skip_rating)
        row.addWidget(self.skip_btn)
        return row

    def _action_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self.add_btn = QPushButton("➕  Add checked to…")
        self.add_menu = QMenu(self.add_btn)
        self.add_menu.addAction("⭐  Wishlist", self._add_to_wishlist)
        self.add_menu.addAction("📋  Active deck", self._add_to_deck)
        self.add_menu.addAction("🆕  New flat list", self._add_as_new_list)
        self.add_btn.setMenu(self.add_menu)
        row.addWidget(self.add_btn)
        self.save_btn = QPushButton("💾  Save M3U…")
        self.save_btn.clicked.connect(self._save_m3u)
        row.addWidget(self.save_btn)
        self.copy_btn = QPushButton("📄  Copy as text")
        self.copy_btn.clicked.connect(self._copy_text)
        row.addWidget(self.copy_btn)
        self.action_lbl = plain_label("")
        row.addWidget(self.action_lbl, stretch=1)
        return row

    def _follow_up_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self.follow_up = ChatInput()
        self.follow_up.setPlaceholderText(i18n.t("Follow-up, e.g. “only the Cha Chas”"))
        self.follow_up.submitted.connect(self._ask_follow_up)
        self.follow_up.setEnabled(False)
        row.addWidget(self.follow_up, stretch=1)
        self.follow_btn = QPushButton("↪  Ask")
        self.follow_btn.clicked.connect(self._ask_follow_up)
        self.follow_btn.setEnabled(False)
        row.addWidget(self.follow_btn)
        self.back_btn = QPushButton("↩  Back")
        self.back_btn.setToolTip(i18n.t("Show the result before the last question again"))
        self.back_btn.clicked.connect(self._go_back)
        self.back_btn.setEnabled(False)
        row.addWidget(self.back_btn)
        return row

    def _rules_area(self) -> QWidget:
        self.rules_edit = QPlainTextEdit(self.settings.get("ask_ai_rules") or "")
        self.rules_edit.setPlaceholderText(i18n.t("Rules for every question, e.g. “no titles "
                                                  "under 2:30”, “no remixes”."))
        self.rules_edit.setMaximumHeight(90)
        box, _btn = folding("📜  My rules", self.rules_edit)
        return box

    def _conversation_area(self) -> QWidget:
        self.talk_scroll = QScrollArea()
        self.talk_scroll.setWidgetResizable(True)
        self.talk_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.talk_scroll.setMinimumHeight(120)
        inner = QWidget()
        self.talk = QVBoxLayout(inner)
        self.thinking = plain_label("")
        self.thinking.setVisible(False)
        self.talk.addWidget(self.thinking)
        self.talk.addStretch(1)
        self.thinking_dots = 0
        self.thinking_timer = QTimer(self)
        self.thinking_timer.setInterval(400)
        self.thinking_timer.timeout.connect(self._tick_thinking)
        self.talk_scroll.setWidget(inner)
        self.talk_scroll.verticalScrollBar().rangeChanged.connect(
            lambda *_: self._scroll_to_reply())
        box, self.talk_btn = folding("💬  Conversation with the model", self.talk_scroll)
        return box

    def add_step(self, role: str, title: str, text: str):
        """One prompt, reply or note of the conversation, as a bubble; the
        thinking line stays last."""
        if role == "note":
            # The note can carry the model's own words and error texts.
            widget = plain_label(f"{title} — {text.strip()}" if text.strip() else title)
            widget.setWordWrap(True)
        else:
            widget = Bubble(role, SPEAKER.get(role, "•"), title, text)
            if role == "received":
                self.reply_bubble = widget
        self.talk.insertWidget(self.talk.indexOf(self.thinking), widget)
        self._scroll_talk_down()

    def _show_thinking(self, shown: bool):
        self.thinking.setVisible(shown)
        if shown:
            self.thinking_dots = 0
            self._tick_thinking()
            self.thinking_timer.start()
            self._scroll_talk_down()
        else:
            self.thinking_timer.stop()

    def _tick_thinking(self):
        self.thinking_dots = self.thinking_dots % 3 + 1
        self.thinking.setText(i18n.t("🤖  The model is thinking") + " " + "●" * self.thinking_dots)

    def _scroll_talk_down(self):
        """To the top of the model's newest answer in this turn, so it reads
        from its first line (Marcel: "scroll to lates speech bubble of the
        model so we can read it drectly"); before it answers, to the bottom
        with the thinking line. After the layout took the new line in, or the
        bar's maximum and the bubble's place are old."""
        self._scroll_to_reply()
        QTimer.singleShot(0, self, self._scroll_to_reply)

    def _scroll_to_reply(self):
        """Also run when the bar's range changes: a new bubble is laid out a
        few events later, and a scroll before that went to the old end."""
        bar = self.talk_scroll.verticalScrollBar()
        bubble = self.reply_bubble
        bar.setValue(bar.maximum() if bubble is None else bubble.y())

    # ── asking ───────────────────────────────────────────────────────────────
    def _ask_new(self):
        # The grey default is the question asked when nothing else is typed.
        text = self.request_box.toPlainText().strip() or self.request_box.placeholderText()
        if text and not self._turn_running():
            self.previous = None
            self._remember_question(text)
            self.request_box.clear()
            self._ask(text)

    def _remember_question(self, text: str):
        """The request goes on top of the 🕘 menu, kept for the next session."""
        history = [text] + [q for q in self.settings.get("ask_ai_history") or [] if q != text]
        self.settings["ask_ai_history"] = history[:HISTORY_MAX]
        save_settings(self.settings)
        self._fill_history()

    def _fill_history(self):
        history = self.settings.get("ask_ai_history") or []
        self.history_menu.clear()
        with i18n.verbatim():   # the questions are the operator's words, not chrome
            for question in history:
                self.history_menu.addAction(history_caption(question).replace("&", "&&"),
                                            lambda q=question: self._recall_question(q))
        self.history_btn.setEnabled(bool(history))

    def _recall_question(self, question: str):
        self.request_box.setPlainText(question)
        self.request_box.setFocus()

    def _ask_follow_up(self):
        text = self.follow_up.toPlainText().strip()
        if not text:
            return
        self.follow_up.clear()
        self.refocus = self.follow_up
        if self.question:
            # The answer to its question goes along with the request it asked about.
            self._ask(f"{self.request}\nYou asked: {self.question}\nAnswer: {text}")
            return
        if self.run is not None:
            self.previous = (self.run_request, self.run)
        self._ask(text)

    def _turn_running(self) -> bool:
        """Enter in the request field still works while the model thinks;
        a second turn then would orphan the first one's worker."""
        return self.worker is not None and self.worker.isRunning()

    def _ask(self, request: str):
        if self._turn_running():
            return
        self._stop_preview()
        self._show_rate_question(False)
        self.request, self.question = request, ""
        self.reply_bubble = None
        self.waiting_reply = None
        setup = self._setup()
        if self.previous:
            setup.previous = ask_ai.previous_text(*self.previous)
        self.add_step("note", "✨ " + request.splitlines()[0], "")
        self.plan_lbl.setText("Asking the model…")
        self._start(AskPlanWorker(request, setup, self), self._on_plan)

    def _setup(self) -> ask_ai.AskSetup:
        """The window's setup plus "My rules", saved when they changed."""
        rules = self.rules_edit.toPlainText().strip()
        if rules != (self.settings.get("ask_ai_rules") or ""):
            self.settings["ask_ai_rules"] = rules
            save_settings(self.settings)
        return dataclasses.replace(self.host.ask_setup(), house_rules=rules,
                                   picked=tuple(p.name for p in self.picked_references))

    def _start(self, worker, on_done: Callable):
        self.worker = worker
        worker.step.connect(self.add_step)
        worker.done.connect(on_done)
        worker.error.connect(self._on_error)
        worker.cancelled.connect(self._on_cancelled)
        worker.finished.connect(self._on_worker_finished)
        self._set_busy(True)
        worker.start()

    def _set_busy(self, busy: bool):
        self.stop_btn.setEnabled(busy)
        self._show_thinking(busy)
        for w in (self.ask_btn, self.follow_btn, self.follow_up, self.rate_btn, self.skip_btn):
            w.setEnabled(not busy)
        if not busy and self.run is None and not self.question:
            self.follow_up.setEnabled(False)
            self.follow_btn.setEnabled(False)
        self.back_btn.setEnabled(not busy and bool(self.earlier))

    def _on_worker_finished(self):
        if self.sender() is not self.worker:
            return   # the model's answer, ending after its plan run started
        self._set_busy(False)
        # Disabled while the model thought, the follow-up field lost the focus.
        if self.refocus is not None and self.refocus.isEnabled() and self.rate_lbl.isHidden():
            self.refocus.setFocus()
        self.refocus = None

    def _stop(self):
        if self.worker is not None:
            self.worker.cancel()

    def _on_error(self, msg: str):
        self.add_step("note", i18n.t("It failed"), msg)
        self._put_rating_back()
        self.plan_lbl.setText(i18n.t("The model could not answer: %s") % msg)
        self._ask_open_question()

    def _on_cancelled(self):
        self._put_rating_back()
        self.plan_lbl.setText("Stopped — nothing was changed.")
        self._ask_open_question()

    def _put_rating_back(self):
        """A turn that failed or was stopped: the scores a rating's finished
        batches wrote go, and Rate / Skip come back, so the run on show can
        still be rated or finished."""
        if self.unrated is not None:
            for item, rating, unknown, hint in self.unrated:
                item.rating, item.unknown, item.hint = rating, unknown, hint
            self.unrated = None
            if self.run is not None:
                self.table.show_items(self.run.items)
        self._ask_open_rating()

    def _pick_reference(self):
        start = str(self.host.ask_sources().playlist_dir or "")
        paths = ask.open_files(self, "Reference playlists", start, "Playlists (*.m3u *.m3u8)")
        if not paths:
            return
        self.picked_references = tuple(Path(p) for p in paths)
        if len(paths) == 1:
            with i18n.verbatim():   # a file name, not chrome
                self.reference_btn.setText("📂  " + Path(paths[0]).name.replace("&", "&&"))
        else:
            self.reference_btn.setText(i18n.t("📂  %d playlists") % len(paths))
        self.reference_btn.setToolTip(plain_tip("\n".join(p.name for p in self.picked_references)))

    # ── running the plan ─────────────────────────────────────────────────────
    def _on_plan(self, reply: dict):
        if "clarify" in reply:
            self._ask_back(reply["clarify"])
            return
        if ask_plan.needs_repository(reply["plan"]) and not self.host.repository_loaded():
            self.plan_lbl.setText("Loading the whole repository…")
            self.waiting_reply = reply
            self.host.ensure_repository(lambda: self._execute_waiting(reply))
            return
        self._execute(reply)

    def _ask_back(self, question: str):
        """The model wants to know more before it plans: the follow-up field
        takes the answer."""
        self.question = question
        self.plan_lbl.setText("❓ " + question)
        self.follow_up.setPlaceholderText(i18n.t("Your answer…"))
        self.follow_up.setEnabled(True)
        self.follow_btn.setEnabled(True)
        self.follow_up.setFocus()

    def _execute_waiting(self, reply: dict):
        if self.waiting_reply is reply:
            self.waiting_reply = None
            self._execute(reply)

    def _execute(self, reply: dict):
        sources = self.host.ask_sources()
        previous = self.previous[1].items if self.previous else ()
        # Copies of the live lists: a rescan must not change them under the run.
        repository = list(sources.repository) if sources.repository is not None else None
        self.sources = dataclasses.replace(sources, favorites=list(sources.favorites),
                                           repository=repository, previous=tuple(previous),
                                           picked_references=self.picked_references)
        self._start(AskRunWorker(reply, self.sources, self), self._on_ran)

    def _on_ran(self, reply: dict, run: ask_plan.AskRun):
        if run.question:
            self._ask_back(run.question)
            return
        if self.run is not None:
            self.earlier.append((self.run_request, self.run, self.run_sources,
                                 self.run_previous))
        self.run, self.run_request, self.run_sources = run, self.request, self.sources
        self.run_previous = self.previous
        if reply.get("notes"):
            self.add_step("note", i18n.t("How it read the request"), reply["notes"])
        if run.reference_files:
            self.add_step("note", i18n.t("Playlists read"), "\n".join(run.reference_files))
        self.follow_up.setPlaceholderText(i18n.t("Follow-up, e.g. “only the Cha Chas”"))
        self.table.clear_sort()
        self._show_result()
        if run.rate is not None and not run.items and self.sources is not None:
            ask_plan.skip_rating(run, self.sources)
            self._show_finished()
        self._ask_open_rating()

    def _ask_open_rating(self):
        """Rate / Skip for the run on show, while its rating is unanswered."""
        if self.run is not None and self.run.rate is not None and self.run.items:
            self._ask_to_rate(len(self.run.items))

    def _ask_to_rate(self, count: int):
        text = i18n.t("%d titles, rate them?") % count
        extra = ask_ai.rate_count_message(count)
        self.rate_lbl.setText(f"{text}  {extra}" if extra else text)
        self._show_rate_question(True)
        self.rate_btn.setFocus()

    def _show_rate_question(self, shown: bool):
        for w in (self.rate_lbl, self.rate_btn, self.skip_btn):
            w.setVisible(shown)

    def _rate(self):
        """Rates the run on show with its own request and sources: a later
        question that failed left others in `request` and `sources`."""
        if self.run is None or self.run_sources is None:
            return
        self._show_rate_question(False)
        self.unrated = [(it, it.rating, it.unknown, it.hint) for it in self.run.items]
        self.reply_bubble = None
        self.plan_lbl.setText(self.plan_lbl.text() + "\n" + i18n.t("Rating…"))
        worker = AskRateWorker(self.run, self.run_request, self._setup(),
                               sound=self.run_sources.sound, lyrics=self.run_sources.lyrics,
                               parent=self)
        self._start(worker, self._on_rated)

    def _on_rated(self, run: ask_plan.AskRun, message: str):
        self.unrated = None
        if self.run_sources is not None:
            ask_plan.finish_plan(run, self.run_sources)
        self.table.clear_sort()   # best first, as the plan line says
        self._show_finished(message)

    def _show_finished(self, message: str = ""):
        """The result once its rating is settled. A step after the rating that
        could not run asks."""
        self._show_result(message)
        self._ask_open_question()

    def _ask_open_question(self):
        """The question the run on show still has, under the text that is
        there. Its answer goes with that run's request and the result it
        narrowed."""
        if self.run is not None and self.run.question:
            self.request, self.previous = self.run_request, self.run_previous
            shown = self.plan_lbl.text()
            self._ask_back(self.run.question)
            self.plan_lbl.setText(f"{shown}\n{self.plan_lbl.text()}")

    def _skip_rating(self):
        if self.run is None or self.run_sources is None:
            return
        self._show_rate_question(False)
        ask_plan.skip_rating(self.run, self.run_sources)
        self._show_finished()

    def _go_back(self):
        """↩ The result the last run replaced comes back; a follow-up then
        narrows that one."""
        if not self.earlier or self._turn_running():
            return
        self.run_request, self.run, self.run_sources, self.run_previous = self.earlier.pop()
        self.sources = self.run_sources
        self.waiting_reply = None   # the question behind it is given up
        self.request, self.question, self.previous = self.run_request, "", None
        self._show_rate_question(False)
        self.add_step("note", "↩ " + self.run_request.splitlines()[0], "")
        self.table.clear_sort()
        self.follow_up.setPlaceholderText(i18n.t("Follow-up, e.g. “only the Cha Chas”"))
        self._show_finished()
        self._ask_open_rating()
        self.back_btn.setEnabled(bool(self.earlier))

    # ── the result ───────────────────────────────────────────────────────────
    def _show_result(self, message: str = ""):
        run = self.run
        if run is None:
            return
        self.plan_lbl.setText("\n".join(run.lines + ([message] if message else [])))
        self._stop_preview()
        self.table.show_items(run.items)
        self.follow_up.setEnabled(True)
        self.follow_btn.setEnabled(True)

    def checked_entries(self) -> list[MusicEntry]:
        """The ticked titles on show, in table order."""
        return self.table.checked_entries() if self.run is not None else []

    # ── actions ──────────────────────────────────────────────────────────────
    def _checked_or_say(self) -> list[MusicEntry]:
        entries = self.checked_entries()
        if not entries:
            self.action_lbl.setText("Tick the titles first (the ✔ column).")
        return entries

    def _add_to_wishlist(self):
        if entries := self._checked_or_say():
            self.action_lbl.setText(self.host.ask_add_to_wishlist(entries))

    def _add_to_deck(self):
        if entries := self._checked_or_say():
            self.action_lbl.setText(self.host.ask_add_to_deck(entries))

    def _add_as_new_list(self):
        if entries := self._checked_or_say():
            label = "✨ " + self.run_request.splitlines()[0][:40]
            self.action_lbl.setText(self.host.ask_add_as_new_list(entries, label))

    def _save_m3u(self):
        entries = self._checked_or_say()
        if not entries:
            return
        start = Path(self.host.ask_sources().playlist_dir or "") / "Ask AI.m3u"
        path = ask.save_file(self, "Save as M3U", str(start), "Playlists (*.m3u *.m3u8)")
        if not path:
            return
        self.action_lbl.clear()   # an earlier "saved" is not this file's
        try:
            out = export_flat_m3u(entries, Path(path).stem, out_path=Path(path))
        except OSError as exc:
            log.warning("💾 Ask AI could not save %s: %s", path, exc)
            ask.error(self, "Save as M3U", i18n.t("Could not write file:\n%s") % exc)
            return
        self.action_lbl.setText(i18n.t("💾 %d titles saved to %s") % (len(entries), out.name))

    def _copy_text(self):
        if entries := self._checked_or_say():
            QApplication.clipboard().setText(entries_text(entries))
            self.action_lbl.setText(i18n.t("📄 %d titles copied") % len(entries))

    # ── pre-hear ─────────────────────────────────────────────────────────────
    def _toggle_play(self, row: int):
        """▶ / Space on a row: play it, or stop it when it is the one playing."""
        if not self.play_cb or self.run is None or not 0 <= row < len(self.table.shown):
            return
        path = self.table.entry_at(row).path
        if path == self.started:
            self._stop_preview()
            return
        release_decks(self)      # first: it reports the title before as over
        self.started = path
        self.table.mark_playing(path)
        self.play_cb(path)

    def _on_preview_news(self):
        """▶ back on the row whose title ran to its end."""
        if self.started is not None and preview_over(self, self.started):
            self.started = None
            self.table.mark_playing(None)

    def _stop_preview(self):
        self.table.mark_playing(None)
        started, self.started = self.started, None
        stop_own_preview(self, started, self.play_cb)

    def done(self, result: int):
        """Close, ✕ and Esc all end here: give the player back, let a running
        turn finish on its own. The window shows this same dialog again, so it
        is left the way a stop leaves it: the turn's own signals are gone."""
        self._stop_preview()
        unfinished = self.waiting_reply is not None or self._turn_running()
        self.waiting_reply = None
        if self.worker is not None:
            adopt_running(self.worker)
            self.worker = None
            self._set_busy(False)
        if unfinished:
            self._on_cancelled()
        super().done(result)


def folding(title: str, content: QWidget) -> tuple[QWidget, QToolButton]:
    """`content` under a ▸ button that unfolds it; folded at first."""
    box = QWidget()
    lyt = QVBoxLayout(box)
    lyt.setContentsMargins(0, 0, 0, 0)
    btn = QToolButton()
    btn.setText(title)
    btn.setCheckable(True)
    btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    btn.setArrowType(Qt.ArrowType.RightArrow)

    def fold(on: bool):
        content.setVisible(on)
        btn.setArrowType(Qt.ArrowType.DownArrow if on else Qt.ArrowType.RightArrow)

    btn.toggled.connect(fold)
    lyt.addWidget(btn)
    lyt.addWidget(content)
    content.setVisible(False)
    return box, btn


def history_caption(question: str, width: int = 80) -> str:
    """One line of the 🕘 menu: the question's lines joined, a long one cut."""
    line = " ".join(question.split())
    return line if len(line) <= width else line[:width - 1] + "…"


def entries_text(entries: list[MusicEntry]) -> str:
    """The titles as plain lines: dance, then artist – title."""
    lines = []
    for e in entries:
        artist = (e.tag_artist or "").strip()
        name = f"{artist} – {e.title}" if artist else e.title
        lines.append(f"{e.dance or ''}\t{name}")
    return "\n".join(lines)
