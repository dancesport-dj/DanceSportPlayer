"""📝 One title's transcript, read-only, from the library's row menu: what the
transcriber heard, the words behind the kid flag marked, so the operator can
judge it and give their own word with the kid buttons."""
from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)

from gui.common import apply_taskbar_icon
from gui.dialogs.round_order_box import GREYED_WHEN_DISABLED
from gui.workers import JevAskWorker, TranslateWorker, adopt_running_children
from planner import i18n
from planner.lyrics import ai_check, store, transcriber, verdict
from planner.lyrics.view import marked_html
from shared import ask
from shared.plain_text import plain_label

MAYBE_LINES = {
    verdict.MAYBE_WORDS: "🟡 Maybe for kids: a mild or sexual word",
    verdict.MAYBE_TITLE: "🟡 Maybe for kids: a word in its title",
    verdict.AI_CLEARED: "🟡 Maybe for kids: a swear word heard, the AI check disagrees",
    verdict.AI_ONLY: "🟡 Maybe for kids: the AI check marks it, the word lists heard nothing",
}


def _summary(lyrics: store.Lyrics, override: bool | None, jev: dict | None = None) -> str:
    """The language, the kid verdict and why, Jev's answer, and what is odd
    about the transcript, one line each."""
    derived = lyrics.derived
    lang = derived.get("lang") or "?"
    lines = [i18n.t("Language: %s") % (lang + (" (?)" if derived.get("lang_uncertain") else ""))]
    lines += _kid_lines(lyrics, override, jev)
    if jev is not None:
        lines.append(_jev_line(jev))
    if lyrics.status == store.STATUS_LOOP:
        lines.append(i18n.t("⚠ The transcriber got stuck in a loop: this is what it heard until then."))
    elif lyrics.status == store.STATUS_FAILED:
        lines.append(i18n.t("⚠ The transcriber could not read this file."))
    elif lyrics.status == store.STATUS_EXCLUDED:
        lines.append(i18n.t("⚠ The transcriber failed on this file, and it was left "
                            "out of later lyrics runs by hand."))
    elif lyrics.status == store.STATUS_SKIPPED:
        lines.append(i18n.t("Skipped by its name (instrumental or karaoke)."))
    return "\n".join(lines)



def _kid_lines(lyrics: store.Lyrics, override: bool | None, jev: dict | None) -> list[str]:
    """The verdict the filter and the generators act on (planner.lyrics.verdict)."""
    if override is not None:
        return [i18n.t("🚫 Not for kids (set by hand)") if override
                else i18n.t("✅ Fine for kids (set by hand)")]
    found = verdict.kid_verdict(lyrics.derived, lyrics.status, None, jev)
    if found == verdict.UNSUITABLE:
        heard = lyrics.derived.get("profanity") or lyrics.derived.get("masked")
        if not heard and verdict.printed_in_title(lyrics.derived):
            return [i18n.t("🚫 Not for kids: a word in its title")]
        return [i18n.t("🚫 Not for kids: the marked words")]
    if found == verdict.MAYBE:
        return [i18n.t(MAYBE_LINES[verdict.maybe_reason(lyrics.derived)])]
    if found == verdict.FINE:
        # The flag the generators act on, then why it is not certain.
        return [i18n.t("✅ Fine for kids (lyrics analysis)"),
                i18n.t("No swear word heard. Whisper can mishear one: "
                       "no hit is no proof.")]
    return []


def _jev_line(jev: dict) -> str:
    """Jev's stored probabilities, in the order it is asked."""
    parts = [f"{i18n.t(ai_check.REASON_LABELS[q])} {round(jev[q] * 100)} %"
             for q in ai_check.QUESTIONS if jev.get(q) is not None]
    if not parts:
        return i18n.t("🤖 AI check (Jev): no answer")
    return i18n.t("🤖 AI check (Jev): %s") % ", ".join(parts)


# The operator's own word on the title.
KID_CHOICES = {True: "🚫  Not for kids", False: "✅  Fine for kids",
               None: "↺  As the lyrics analysis says"}


class LyricsDialog(QDialog):
    """`on_changed()` tells the window the title's kid verdict changed, so
    the library's Kids column and its kid filter follow. `search` is the
    library's lyrics search, marked in the text. `transcribe_again(then)`
    starts Whisper on the title again and calls `then()` when it ends; it
    answers False when no run starts. None: no such button."""

    def __init__(self, title: str, fp: str, lyrics: store.Lyrics,
                 on_changed: Callable[[], None], parent=None, *, search: str = "",
                 transcribe_again: Callable[[Callable[[], None]], bool] | None = None):
        super().__init__(parent)
        apply_taskbar_icon(self)
        # Opened with exec() from the row menu: without this every opening
        # stayed behind as a hidden child of the window.
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.closed = False
        self.title = title
        self.fp = fp
        self.lyrics = lyrics
        self.on_changed = on_changed
        self.jev_worker = None
        self.translate_worker = None
        self.showing_english = False
        self.search = search
        self.transcribe_again = transcribe_again
        self.english = store.translation(fp, lyrics.text)
        self.setWindowTitle(i18n.t("📝  Lyrics — %s") % title)
        self.resize(520, 600)
        lyt = QVBoxLayout(self)
        # The language comes from the database, which a merge can fill from
        # another machine's: shown as typed, never read as markup.
        self.summary = plain_label("")
        self.summary.setWordWrap(True)
        lyt.addWidget(self.summary)
        lyt.addLayout(self._kid_row())
        self._show_summary()
        self.text = QTextBrowser()
        self.original_html = marked_html(lyrics.text, lyrics.derived, search)
        self.text.setHtml(self.original_html)
        lyt.addWidget(self.text, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.addButton(self._translate_button(), QDialogButtonBox.ButtonRole.ActionRole)
        buttons.addButton(self._transcribe_button(), QDialogButtonBox.ButtonRole.ActionRole)
        lyt.addWidget(buttons)

    def _transcribe_button(self) -> QPushButton:
        """🎙 Whisper on this title again. Decoding is greedy, so the same
        engine hears the same text again; it pays off for a transcript the
        Mac's engine made, which Windows' engine never redoes by itself."""
        self.transcribe_button = QPushButton(i18n.t("🎙  Transcribe again"))
        self.transcribe_button.setToolTip(i18n.t(
            "Lets Whisper listen to this title again, on this computer. The same\n"
            "engine hears the same text again; a transcript made on the Mac gets\n"
            "this computer's engine, which may hear more. Jev's answer on the old\n"
            "text is dropped."))
        self.transcribe_button.setStyleSheet(GREYED_WHEN_DISABLED)
        self.transcribe_button.setEnabled(
            self.transcribe_again is not None and self.lyrics.status != store.STATUS_SKIPPED
            and transcriber.installed() and transcriber.model_dir() is not None)
        self.transcribe_button.clicked.connect(self._on_transcribe_again)
        return self.transcribe_button

    def _on_transcribe_again(self) -> None:
        transcribe_again = self.transcribe_again
        if transcribe_again is None or not transcribe_again(self._transcribed_again):
            return
        self.transcribe_button.setEnabled(False)
        self.transcribe_button.setText(i18n.t("🎙  Transcribing…"))

    def _transcribed_again(self) -> None:
        """The run ended, done or cancelled: show what the store has now."""
        if self.closed:
            return
        self.transcribe_button.setText(i18n.t("🎙  Transcribe again"))
        self.transcribe_button.setEnabled(True)
        found = store.get(self.fp)
        if found is None:
            return
        heard_new = found.text != self.lyrics.text
        self.lyrics = found
        self.original_html = marked_html(found.text, found.derived, self.search)
        self.english = store.translation(self.fp, found.text)
        self.showing_english = False
        self.text.setHtml(self.original_html)
        self._translate_ready()
        self.translate_button.setEnabled(self._translatable())
        self._show_summary()
        # The run is Whisper alone; Jev's answer on the old text went with it,
        # so the new one is offered to Jev here (Marcel 2026-12-07).
        if heard_new and found.text.strip() and self.jev_button.isEnabled():
            self._ask_jev()

    def _translate_button(self) -> QPushButton:
        """🌐 Online, and named so (Marcel 2026-12-01: "make it ecplicit on
        button like "online translate" to EN"). English lyrics need none."""
        self.translate_button = QPushButton()
        self.translate_button.setToolTip(i18n.t(
            "Shows the lyrics in English, translated online for free by Google\n"
            "Translate, or by MyMemory when Google refuses. Only the lyrics text is\n"
            "sent, never the title or path; the translation is kept for the next\n"
            "time. A second click shows the original."))
        self._translate_ready()
        # The look only dims a disabled button's text (Marcel: "not visible greyed out").
        self.translate_button.setStyleSheet(GREYED_WHEN_DISABLED)
        self.translate_button.setEnabled(self._translatable())
        self.translate_button.clicked.connect(self._on_translate)
        return self.translate_button

    def _translatable(self) -> bool:
        sung_in = (self.lyrics.derived or {}).get("lang")
        return sung_in != "en" and bool(self.lyrics.text.strip())

    def _on_translate(self) -> None:
        if self.showing_english:
            self.showing_english = False
            self.text.setHtml(self.original_html)
            self._translate_ready()
            return
        if self.english is not None:   # kept from an earlier translation
            self._show_english(self.english)
            return
        self.translate_button.setEnabled(False)
        self.translate_button.setText(i18n.t("🌐  Translating…"))
        self.translate_worker = TranslateWorker(
            self.fp, self.lyrics.text, (self.lyrics.derived or {}).get("lang"), self)
        self.translate_worker.done.connect(self._translated)
        self.translate_worker.failed.connect(self._translate_failed)
        self.translate_worker.start()

    def done(self, result: int):
        """Close and Esc end here. A translation or Jev question still running
        outlives the dialog: deleted on close, it would take the thread down."""
        self.closed = True
        adopt_running_children(self)
        super().done(result)

    def _translated(self, english: str) -> None:
        worker = self.translate_worker
        if worker is not None and worker.text != self.lyrics.text:
            return   # 🎙 Transcribe again replaced the text it translated
        self.english = english     # the worker has stored it
        if not self.closed:
            self._show_english(english)

    def _show_english(self, english: str) -> None:
        """Marked with the English word lists (Marcel 2026-12-01: "the higlight
        words should be mapped"): a swear word mostly translates into one."""
        self.showing_english = True
        self.text.setHtml(marked_html(english, {"lang": "en"}, self.search))
        self.translate_button.setText(i18n.t("📝  Show original"))
        self.translate_button.setEnabled(True)

    def _translate_failed(self, why: str) -> None:
        if self.closed:     # no box over the desk for a dialog already gone
            return
        self._translate_ready()
        # `why` is one of planner.lyrics.translate's own messages, never the library's.
        ask.warn(self, "Online translate", i18n.t(why))

    def _translate_ready(self) -> None:
        self.translate_button.setText(i18n.t("🌐  Show English") if self.english is not None
                                      else i18n.t("🌐  Online translate → EN"))
        self.translate_button.setEnabled(True)

    def _kid_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        group = QButtonGroup(self)
        self.kid_buttons = {}
        for value, label in KID_CHOICES.items():
            button = QPushButton(label)
            button.setCheckable(True)
            group.addButton(button)
            button.clicked.connect(lambda _checked, v=value: self._set_kid_flag(v))
            row.addWidget(button)
            self.kid_buttons[value] = button
        row.addStretch(1)
        self.jev_button = QPushButton(i18n.t("🤖  Ask Jev"))
        self.jev_key = ai_check.usable_key()
        self.jev_button.setEnabled(self.jev_key is not None)
        self.jev_button.clicked.connect(self._ask_jev)
        row.addWidget(self.jev_button)
        return row

    def _ask_jev(self) -> None:
        """🤖 Jev's answer on this title now, not at the next lyrics run."""
        key = self.jev_key
        if key is None:   # the button stays disabled without a key
            return
        if not ask.confirm(self, "Ask Jev", i18n.t(
                "Ask Jev whether this title suits children? Its name and its lyrics "
                "text go to OpenRouter (Jev), never its folder path.")):
            return
        self.jev_button.setEnabled(False)
        self.jev_button.setText(i18n.t("🤖  Asking Jev…"))
        self.jev_worker = JevAskWorker(key, self.fp, self.lyrics.text, self.title,
                                       self)
        self.jev_worker.done.connect(self._jev_answered)
        self.jev_worker.failed.connect(self._jev_failed)
        self.jev_worker.start()

    def _jev_answered(self) -> None:
        # The window hears of the answer through KID_VERDICTS, also after close.
        if self.closed:
            return
        self._jev_ready()
        self._show_summary()
        worker = self.jev_worker
        if worker is not None and worker.text != self.lyrics.text and self.lyrics.text.strip():
            self._ask_jev()   # 🎙 Transcribe again replaced the text it answered on

    def _jev_failed(self, why: str) -> None:
        if self.closed:
            return
        self._jev_ready()
        ask.warn(self, "Ask Jev", i18n.t("Jev did not answer:\n%s") % why)

    def _jev_ready(self) -> None:
        self.jev_button.setText(i18n.t("🤖  Ask Jev"))
        self.jev_button.setEnabled(True)

    def _set_kid_flag(self, value: bool | None) -> None:
        """🧒 The operator's own word, kept apart from the analysis."""
        store.set_kid_override(self.fp, value)
        self.on_changed()
        self._show_summary()

    def _show_summary(self) -> None:
        """The summary and the ticked kid choice, as the store has them now."""
        override = store.kid_override(self.fp)
        self.kid_buttons[override].setChecked(True)
        self.summary.setText(_summary(self.lyrics, override, verdict.jev_of(self.fp)))
