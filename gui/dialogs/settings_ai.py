"""🤖 The Settings dialog's AI tab: the OpenRouter key and which of the host's
models to use, and whether that model answers before the claude CLI does.

None of it is a setting like the others. It lives in openrouter_config.json, so
the key stays out of settings.json and out of every venue pack: the dialog's OK
calls save_ai_config(), and values() never holds it.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QCompleter,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gui.dialogs.settings_look import DialogHost
from gui.workers import OpenRouterModelsWorker
from planner import i18n
from planner.generate import ai
from planner.lyrics import ai_check
from shared import ask
from shared.plain_text import plain_label

MAMMOUTH = "https://api.mammouth.ai/v1"


class AiTabMixin(DialogHost):
    """The 🤖 AI tab of SettingsDialog."""

    def _setup_ai_tab(self, tabs):
        cfg = ai.load_openrouter_config()
        ai_tab = QWidget()
        alyt = QVBoxLayout(ai_tab)
        alyt.setSpacing(10)
        intro = QLabel(
            "The 🤖 AI Playlist runs on the claude CLI. OpenRouter is the second "
            "way to reach a model: any model in its list, on your own key.")
        intro.setWordWrap(True)
        alyt.addWidget(intro)

        box = QGroupBox("🤖  OpenRouter connection")
        blyt = QVBoxLayout(box)

        brow = QHBoxLayout()
        brow.addWidget(QLabel("API base URL:"))
        self.ai_base = QComboBox()
        self.ai_base.setEditable(True)
        self.ai_base.addItems([ai.DEFAULT_API_BASE, MAMMOUTH])
        self.ai_base.setCurrentText(cfg.get("base_url") or ai.DEFAULT_API_BASE)
        self.ai_base.setToolTip("Any OpenAI-compatible /chat/completions host.")
        brow.addWidget(self.ai_base, stretch=1)
        blyt.addLayout(brow)

        krow = QHBoxLayout()
        krow.addWidget(QLabel("API key:"))
        self.ai_key = QLineEdit(cfg.get("api_key", ""))
        self.ai_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.ai_key.setPlaceholderText("sk-or-…")
        self.ai_key.setToolTip(
            "From openrouter.ai/keys. Kept on this PC only, never in a venue pack.")
        krow.addWidget(self.ai_key, stretch=1)
        blyt.addLayout(krow)

        mrow = QHBoxLayout()
        mrow.addWidget(QLabel("Model:"))
        self.ai_model = QComboBox()
        self.ai_model.setEditable(True)
        self.ai_model.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.ai_model.addItem(cfg.get("model", ""))
        # Hundreds of ids: typing any part of one finds it.
        completer = self.ai_model.completer()
        if completer is not None:
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.ai_model.setToolTip(
            "The exact model ID. Load models fills this list from the host;\n"
            "type any part of a name to find it.")
        mrow.addWidget(self.ai_model, stretch=1)
        self.ai_load = QPushButton("Load models")
        self.ai_load.clicked.connect(self._load_ai_models)
        mrow.addWidget(self.ai_load)
        blyt.addLayout(mrow)

        self.ai_status = plain_label()
        self.ai_status.setWordWrap(True)
        self.ai_status.setStyleSheet("color:#666; font-size:11px;")
        blyt.addWidget(self.ai_status)

        self.ai_first = QCheckBox(
            "Ask this model first — the claude CLI becomes the fallback")
        self.ai_first.setChecked(bool(cfg.get("ask_first")))
        self.ai_first.setToolTip(
            "Off: the claude CLI answers, this model steps in when that fails.\n"
            "On: this model answers, the CLI steps in when it fails.")
        blyt.addWidget(self.ai_first)

        self.ai_lyrics = QCheckBox(
            "Check transcribed lyrics for kids with Jev (OpenRouter keys only)")
        self.ai_lyrics.setChecked(bool(cfg.get("lyrics_check")))
        self.ai_lyrics.setToolTip(
            "The lyrics analysis sends each transcript's text and title to\n"
            "OpenRouter, where TypeSafe's Jev model judges whether it suits\n"
            "children. Only those leave this PC, never a folder path.")
        blyt.addWidget(self.ai_lyrics)

        jrow = QHBoxLayout()
        jrow.addWidget(QLabel("OpenRouter key for Jev:"))
        self.ai_jev_key = QLineEdit(ai_check.jev_key() or "")
        self.ai_jev_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.ai_jev_key.setPlaceholderText("sk-or-…")
        self.ai_jev_key.setToolTip(
            "Jev runs on OpenRouter only. Put an OpenRouter key here when the\n"
            "API key above belongs to another host. Empty: the key above is used\n"
            "if it is OpenRouter's. Kept on this PC only.")
        # typed, not loaded: opening the dialog must not opt in on the DJ's behalf
        self.ai_jev_key.textEdited.connect(
            lambda text: text.strip() and self.ai_lyrics.setChecked(True))
        jrow.addWidget(self.ai_jev_key, stretch=1)
        blyt.addLayout(jrow)
        alyt.addWidget(box)
        alyt.addStretch()

        self._ai_given = self._ai_values()
        self._jev_given = self.ai_jev_key.text().strip()
        return tabs.addTab(ai_tab, "🤖 AI")

    def _load_ai_models(self):
        self.ai_load.setEnabled(False)
        self.ai_status.setText("Fetching the model list…")
        # On the window: Settings can close while the host thinks, and a QThread
        # must outlive it. The window waits for its threads at quit.
        worker = OpenRouterModelsWorker(
            self.ai_key.text().strip(), self.parent() or self,
            base_url=self.ai_base.currentText().strip(), free_only=False)
        worker.done.connect(self._on_ai_models)
        worker.error.connect(self._on_ai_models_error)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_ai_models(self, models):
        current = self.ai_model.currentText()
        self.ai_model.clear()
        self.ai_model.addItems(models)
        self.ai_model.setCurrentText(current)
        self.ai_status.setText(i18n.t("%d models loaded.") % len(models))
        self.ai_load.setEnabled(True)

    def _on_ai_models_error(self, msg):
        self.ai_status.setText(i18n.t("Could not fetch the model list: %s") % msg)
        self.ai_load.setEnabled(True)

    def _ai_values(self) -> dict:
        return dict(api_key=self.ai_key.text().strip(),
                    model=self.ai_model.currentText().strip(),
                    base_url=self.ai_base.currentText().strip(),
                    ask_first=self.ai_first.isChecked(),
                    lyrics_check=self.ai_lyrics.isChecked())

    def _save_ai_config(self):
        """Write the tab out, if it was touched: a key that came from the
        environment must not land in the file just because OK was pressed."""
        landed = True
        jev = self.ai_jev_key.text().strip()
        if jev != self._jev_given:
            landed = ai_check.save_jev_key(jev)
        now = self._ai_values()
        if now != self._ai_given:
            key = now["api_key"] if now["api_key"] != self._ai_given["api_key"] else None
            landed = ai.save_openrouter_config(key, now["model"], now["base_url"],
                                               ask_first=now["ask_first"],
                                               lyrics_check=now["lyrics_check"]) and landed
        if not landed:
            ask.warn(
                self, i18n.t("AI settings"),
                i18n.t("The AI settings could not be saved completely: the "
                       "file could not be written, or the old API key is still "
                       "in the credential store. Check the session log."))
