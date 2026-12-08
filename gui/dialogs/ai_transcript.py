"""The AI playlist transcript: what actually went over the wire, shown as
chat bubbles (the request, the model's thinking, its answer).

Split off gui.dialogs.ai_dialogs.
"""
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from gui.common import apply_taskbar_icon, lbl
from planner import i18n
from shared.plain_text import plain_label


# ─────────────────────────────────────────────────────────────────────────────
# AI Playlist Transcript (what actually went over the wire)
# ─────────────────────────────────────────────────────────────────────────────
class Bubble(QFrame):
    """One chat bubble: who said it, and what they said.

    Long turns — the catalog of rows is hundreds of lines — open with a preview
    and a link that unfolds the rest, so the shape of the conversation stays
    readable while every word is still one click away. The same link folds it
    back up: an unfolded catalog buries the turns after it."""

    PREVIEW_LINES = 14

    SKIN = {
        # role: (background, border, header colour)
        "sent": ("#dce9fb", "#b6d0ee", "#1d4f86"),
        "received": ("#ffffff", "#d7dbe2", "#3a3f47"),
    }

    def __init__(self, role: str, speaker: str, title: str, text: str,
                 parent=None):
        super().__init__(parent)
        bg, border, head = self.SKIN.get(role, self.SKIN["received"])
        self.setStyleSheet(
            f"Bubble {{ background:{bg}; border:1px solid {border};"
            f" border-radius:10px; }}")
        self.setSizePolicy(QSizePolicy.Policy.Maximum,
                           QSizePolicy.Policy.Preferred)

        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(12, 8, 12, 10)
        lyt.setSpacing(4)

        hdr = QLabel(f"{speaker}  ·  {title}")
        hdr.setTextFormat(Qt.TextFormat.PlainText)
        hdr.setStyleSheet(f"color:{head}; font-weight:bold; border:none;")
        lyt.addWidget(hdr)

        # Only the blank edges go: a leading space is column alignment in
        # a catalog row, not padding.
        self.full = text.replace("\r\n", "\n").strip("\n").rstrip()
        lines = self.full.split("\n")
        self.hidden = max(0, len(lines) - self.PREVIEW_LINES)

        self.body = QLabel()
        # Verbatim: a prompt or a reply may hold anything, and none of it is markup.
        self.body.setTextFormat(Qt.TextFormat.PlainText)
        self.body.setFont(
            QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.body.setWordWrap(True)
        self.body.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        self.body.setStyleSheet("border:none;")
        self.body.setText("\n".join(lines[:self.PREVIEW_LINES])
                           if self.hidden else self.full)
        lyt.addWidget(self.body)

        self.folded = bool(self.hidden)
        self.more = None
        if self.hidden:
            self.more = QPushButton()
            self.more.setFlat(True)
            self.more.setCursor(Qt.CursorShape.PointingHandCursor)
            self.more.setStyleSheet("text-align:left; color:#1d4f86;"
                                     " border:none; padding:0;")
            self.more.clicked.connect(self._toggle_fold)
            lyt.addWidget(self.more)
            self._apply_fold()

    def _toggle_fold(self):
        """Unfold the rest of the turn, or fold it back to the preview."""
        self.folded = not self.folded
        self._apply_fold()

    def _apply_fold(self):
        lines = self.full.split("\n")
        self.body.setText("\n".join(lines[:self.PREVIEW_LINES])
                           if self.folded else self.full)
        if self.more is not None:
            self.more.setText(i18n.t("▾  %d more lines") % self.hidden if self.folded
                               else "▴  fold back")


class ThinkingBubble(QFrame):
    """The model's side of the thread while it is still typing.

    A turn takes minutes, and a still window with a finished prompt in it looks
    exactly like a window that has died. The dots move and the clock counts, so
    the wait is visibly a wait."""

    FRAMES = ("●··", "·●·", "··●")
    INTERVAL_MS = 400

    def __init__(self, speaker: str, what: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet(
            "ThinkingBubble { background:#ffffff; border:1px solid #d7dbe2;"
            " border-radius:10px; }")
        self.setSizePolicy(QSizePolicy.Policy.Maximum,
                           QSizePolicy.Policy.Preferred)
        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(12, 8, 12, 10)
        lyt.setSpacing(4)

        hdr = QLabel(f"{speaker}  ·  {what}")
        hdr.setTextFormat(Qt.TextFormat.PlainText)
        hdr.setStyleSheet("color:#3a3f47; font-weight:bold; border:none;")
        lyt.addWidget(hdr)

        self.label = QLabel()
        self.label.setTextFormat(Qt.TextFormat.PlainText)
        self.label.setStyleSheet("color:#6b727c; border:none;")
        lyt.addWidget(self.label)

        self.frame = 0
        self._secs = 0
        self._paint()
        self.timer = QTimer(self)
        self.timer.setInterval(self.INTERVAL_MS)
        self.timer.timeout.connect(self._tick)
        self.timer.start()

    def _tick(self):
        self.frame += 1
        # The clock is counted in ticks, not read off a wall clock: it stays in
        # step with the dots and needs no second timer.
        self._secs = self.frame * self.INTERVAL_MS // 1000
        self._paint()

    def _paint(self):
        self.label.setText(f"{self.FRAMES[self.frame % len(self.FRAMES)]}   "
                            + i18n.t("thinking…") + f"  {self._elapsed_text()}")

    def _elapsed_text(self) -> str:
        return f"{self._secs // 60}:{self._secs % 60:02d}"

    def stop(self):
        self.timer.stop()

    def restart(self):
        """The clock from zero — a retry is a new attempt."""
        self.frame = 0
        self._secs = 0
        self._paint()


class AiTranscriptDialog(QDialog):
    """The whole exchange with the model, written down as it happens.

    A run is two questions and two answers with a query pass in between, and
    all of it used to be invisible — the grid simply filled itself. This window
    lays it out the way a chat client does: what the planner sends on the
    right, what the model answers on the left, the program's own steps as a
    thin line between them.

    Not modal: the run is on a worker thread, and the window stays open with
    the finished transcript once the playlist has landed. It is also a window
    in its own right — minimise + maximise buttons and a taskbar button of its
    own — because a run takes minutes and a dialog that is merely owned by the
    main window has nowhere to be minimised TO: it just disappears."""

    SPEAKER = {"sent": "📋  Planner", "received": "🤖  Model"}

    stopRequested = Signal()   # ⏹ — the worker is asked to cancel the run

    # No tokenizer ships with the app and the backends (claude -p --output-format
    # text, the OpenAI-compatible endpoint as it is called here) hand back no
    # usage numbers, so the size is counted in characters and divided. Four
    # characters per token is the usual rule of thumb for English prose and
    # holds well enough for these catalog rows; everything shown is marked ≈.
    CHARS_PER_TOKEN = 4

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Window
                            | Qt.WindowType.WindowMinMaxButtonsHint
                            | Qt.WindowType.WindowCloseButtonHint)
        self.setWindowTitle("🤖  Conversation with the model")
        self.resize(860, 660)
        self.steps: list[tuple[str, str, str]] = []
        # How much text this run has moved, for the readout below the thread.
        self.sent_chars = 0
        self.recv_chars = 0
        self.turn_max = 0
        # The questions still out, oldest first, as [label, row, prompt size]:
        # the event planner asks every competition at once, so several can
        # wait side by side and their answers land in any order.
        self._open: list[list] = []

        lyt = QVBoxLayout(self)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setStyleSheet("QScrollArea { background:#f2f4f7; }")
        inner = QWidget()
        inner.setStyleSheet("background:#f2f4f7;")
        self._thread = QVBoxLayout(inner)
        self._thread.setContentsMargins(14, 12, 14, 12)
        self._thread.setSpacing(10)
        self._thread.addStretch(1)        # bubbles are inserted above this
        self._scroll.setWidget(inner)
        lyt.addWidget(self._scroll, stretch=1)

        self.bar = QProgressBar()
        self.bar.setRange(0, 0)          # indeterminate while the model thinks
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        lyt.addWidget(self.bar)

        row = QHBoxLayout()
        self.status = plain_label("Asking the model…")
        row.addWidget(self.status, stretch=1)
        self.usage = lbl("")
        self.usage.setStyleSheet("color:#6b727c; font-size:11px;")
        self.usage.setToolTip(
            "How much text this run moves.\n\n"
            "Sent is everything the model was given (the rules, the library "
            "summary, the catalog rows), back is what it answered. The biggest "
            "turn is the one that has to fit the model's context window: one "
            "prompt plus its reply.\n\n"
            "Token counts are estimated at ~4 characters each — no backend "
            "here reports its real usage.")
        row.addWidget(self.usage)
        self.stop_btn = QPushButton("⏹  Stop")
        self.stop_btn.setToolTip(
            "Stop the run. A model that is still thinking is cut off and "
            "nothing is changed.")
        self.stop_btn.clicked.connect(self._request_stop)
        row.addWidget(self.stop_btn)
        copy_btn = QPushButton("📋  Copy")
        copy_btn.setToolTip("Put the whole transcript on the clipboard.")
        copy_btn.clicked.connect(
            lambda: QApplication.clipboard().setText(self._transcript()))
        row.addWidget(copy_btn)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        row.addWidget(close_btn)
        lyt.addLayout(row)

    def showEvent(self, ev):
        """The taskbar button is created with the native window — this is the
        first moment it can be handed the app icon instead of a generic one."""
        super().showEvent(ev)
        apply_taskbar_icon(self)

    # ── The conversation ──────────────────────────────────────────────────────
    def add_step(self, role: str, title: str, text: str):
        """Append one prompt / reply / note and scroll to it."""
        self.steps.append((role, title, text))
        # Above the waiting bubbles, which stay at the end of the thread.
        self._thread.insertWidget(self._waiting_index(),
                                  self._row_for(role, title, text))
        asked = 0
        if role == "sent":
            # The question is out; whatever comes next is the model's turn.
            self._start_waiting(title, len(text or ""))
        else:
            turn = self._turn_for(title)
            if turn is not None:
                # Its answer — or, for a note, the question failed for good.
                asked = turn[2]
                self._stop_waiting(turn)
            elif role == "note" and len(self._open) == 1 and title.startswith("⏳"):
                # A retry after a server-side wobble: the question is still
                # out, so the waiting goes on; the clock starts over because
                # the attempt did.
                self._open[0][1].findChild(ThinkingBubble).restart()
            elif role == "note" and len(self._open) == 1:
                # Any other note while the one question is out says it failed
                # for good ("1 · The search round failed"): left open, the next
                # turn's answer would close this bubble instead of its own.
                self._stop_waiting(self._open[0])
            elif role == "received" and self._open:
                turn = self._open[0]
                asked = turn[2]
                self._stop_waiting(turn)
        # The scrollbar only knows its new range after the layout has run.
        QTimer.singleShot(0, self._to_bottom)
        self.status.setText(self._status_text())
        self._count(role, text, asked)

    @staticmethod
    def _turn_label(title: str) -> str:
        """What a question and its answer share: the event planner titles both
        after the competition, "HGR S STD — the drafts to check" and
        "HGR S STD — its swaps — <backend>"."""
        return title.split(" — ")[0]

    def _turn_for(self, title: str):
        label = self._turn_label(title)
        return next((t for t in self._open if t[0] == label), None)

    def _status_text(self) -> str:
        if not self._open:
            return i18n.t("Working…")
        text = i18n.t("Waiting for the model…")
        return f"{text} ({len(self._open)})" if len(self._open) > 1 else text

    def _waiting_index(self) -> int:
        """Where a new row goes: above the first waiting bubble, else at the
        end (before the stretch)."""
        if self._open:
            return self._thread.indexOf(self._open[0][1])
        return self._thread.count() - 1

    def _start_waiting(self, what: str, size: int):
        """Put a live "the model is typing" bubble at the end of the thread."""
        bubble = ThinkingBubble(self.SPEAKER["received"], what)
        bubble.setMaximumWidth(self._bubble_width())
        row = QWidget()
        box = QHBoxLayout(row)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(bubble)      # the model answers on the left
        box.addStretch(1)
        self._thread.insertWidget(self._thread.count() - 1, row)
        self._open.append([self._turn_label(what), row, size])

    def _stop_waiting(self, turn=None):
        """Take an indicator away — its answer landed — or, without a turn,
        all of them: the run is over."""
        for label, row, size in [turn] if turn is not None else list(self._open):
            self._open.remove([label, row, size])
            for bubble in row.findChildren(ThinkingBubble):
                bubble.stop()
            self._thread.removeWidget(row)
            row.setParent(None)
            row.deleteLater()

    # ── How much text the run moves ───────────────────────────────────────────
    def _count(self, role: str, text: str, asked: int = 0):
        """Add one turn to the size readout. Notes are the planner talking to
        itself — they never reach the model, so they do not count. `asked` is
        the size of the question a reply answers."""
        size = len(text or "")
        if role == "sent":
            self.sent_chars += size
        elif role == "received":
            self.recv_chars += size
            self.turn_max = max(self.turn_max, asked + size)
        else:
            return
        self.usage.setText(self._usage_text())

    @classmethod
    def _tokens(cls, chars: int) -> int:
        return round(chars / cls.CHARS_PER_TOKEN)

    @staticmethod
    def _short(n: int) -> str:
        return f"{n / 1000:.1f}k" if n >= 1000 else str(n)

    def _usage_text(self) -> str:
        """The one-line context readout: what went out, what came back, and the
        biggest single turn — the one that has to fit the context window."""
        parts = [f"📤 {self._short(self.sent_chars)} chars "
                 f"(≈{self._short(self._tokens(self.sent_chars))} tok)",
                 f"📥 {self._short(self.recv_chars)} chars "
                 f"(≈{self._short(self._tokens(self.recv_chars))} tok)"]
        if self.turn_max:
            parts.append(f"biggest turn ≈{self._short(self._tokens(self.turn_max))} tok")
        return "   ·   ".join(parts)

    def _row_for(self, role: str, title: str, text: str) -> QWidget:
        """A note is a thin line across the thread; anything else is a bubble,
        pushed to its speaker's side."""
        row = QWidget()
        box = QHBoxLayout(row)
        box.setContentsMargins(0, 0, 0, 0)
        if role == "note":
            note = QLabel(f"{title} — {text.strip()}" if text.strip() else title)
            note.setTextFormat(Qt.TextFormat.PlainText)
            note.setWordWrap(True)
            note.setAlignment(Qt.AlignmentFlag.AlignCenter)
            note.setStyleSheet("color:#6b727c; font-size:11px;")
            box.addWidget(note, stretch=1)
            return row
        bubble = Bubble(role, self.SPEAKER.get(role, "•"), title, text)
        bubble.setMaximumWidth(self._bubble_width())
        if role == "sent":                # the planner speaks on the right
            box.addStretch(1)
            box.addWidget(bubble)
        else:                             # the model answers on the left
            box.addWidget(bubble)
            box.addStretch(1)
        return row

    def _bubble_width(self) -> int:
        """How wide a bubble may grow — a chat bubble stops well short of the
        far edge, and that is also what makes long lines wrap."""
        return max(320, int(self._scroll.viewport().width() * 0.80))

    def resizeEvent(self, ev):
        """Bubbles follow the window: the wrap width is a width, not a constant."""
        super().resizeEvent(ev)
        width = self._bubble_width()
        for bubble in self.findChildren(Bubble):
            bubble.setMaximumWidth(width)

    def _to_bottom(self):
        bar = self._scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _transcript(self) -> str:
        """The whole exchange as plain text — what 📋 Copy puts on the clipboard."""
        return "\n\n".join(
            f"{'─' * 70}\n{self.SPEAKER.get(role, '·')}  {title}\n{'─' * 70}\n"
            f"{text.strip()}"
            for role, title, text in self.steps)

    def _request_stop(self):
        self.stop_btn.setEnabled(False)
        self.status.setText("Stopping…")
        self.stopRequested.emit()

    def finish(self, message: str):
        """The run is over — stop the bar and say how it ended."""
        self.stop_btn.hide()
        self._stop_waiting()
        self.bar.setRange(0, 1)
        self.bar.setValue(1)
        self.status.setText(message)
