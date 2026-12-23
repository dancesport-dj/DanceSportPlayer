"""🤖 The Settings dialog's AI tab: which CLI answers (claude, codex,
opencode or a command of your own) and with which model, the OpenRouter key and which of the host's
models to use, and which of the two answers first.

None of it is a setting like the others. It lives in openrouter_config.json, so
the key stays out of settings.json and out of every venue pack: the dialog's OK
calls save_ai_config(), and values() never holds it. Only claude's model is a
setting (`ai_model`), shared with the 🤖 AI Playlist dialog.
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
    QMenu,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from gui.ai_workers import OpenRouterModelsWorker
from gui.dialogs.path_look import PathLook
from gui.dialogs.settings_look import DialogHost
from planner import i18n
from planner.generate import ai, llm_backend
from planner.lyrics import ai_check
from shared import ask
from shared.plain_text import plain_label

MAMMOUTH = "https://api.mammouth.ai/v1"

# What the model field offers and hints per CLI; any name can be typed.
CLI_MODEL_ITEMS = {"claude": ["opus", "sonnet"], "codex": [], "opencode": [], "own": []}
CLI_MODEL_HINTS = {"claude": "opus", "codex": "empty = codex's default",
                   "opencode": "provider/model#variant, empty = default", "own": ""}
# How the combos name the own command and its ways to start; the shells keep
# their own names.
CLI_SHOWN = {"own": "own command"}
SHELL_SHOWN = {"program": "Program directly", "powershell": "PowerShell", "cmd": "cmd",
               "bash": "bash"}


class AiTabMixin(DialogHost):
    """The 🤖 AI tab of SettingsDialog."""

    settings_in: dict   # the stored settings, set by SettingsDialog

    def _setup_ai_tab(self, tabs):
        cfg = ai.load_openrouter_config()
        ai_tab = QWidget()
        alyt = QVBoxLayout(ai_tab)
        alyt.setSpacing(10)
        intro = QLabel(
            "Every AI button asks two ways: a CLI on this PC (claude, codex, "
            "opencode or a command of your own) and an OpenRouter connection, any model in its list on "
            "your own key. The other one steps in when the first fails.")
        intro.setWordWrap(True)
        alyt.addWidget(intro)
        alyt.addWidget(self._build_cli_box(cfg))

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

    def _build_cli_box(self, cfg) -> QGroupBox:
        """Which way answers first, which CLI, and that CLI's model."""
        box = QGroupBox("🖥  Which AI answers")
        lyt = QVBoxLayout(box)
        orow = QHBoxLayout()
        orow.addWidget(QLabel("Order:"))
        self.ai_order = QComboBox()
        self.ai_order.addItem("CLI first, OpenRouter as fallback", False)
        self.ai_order.addItem("OpenRouter first, CLI as fallback", True)
        self.ai_order.setCurrentIndex(1 if cfg.get("ask_first") else 0)
        orow.addWidget(self.ai_order, stretch=1)
        lyt.addLayout(orow)

        crow = QHBoxLayout()
        crow.addWidget(QLabel("CLI:"))
        self.ai_cli = QComboBox()
        for name in llm_backend.CLI_NAMES:
            self.ai_cli.addItem(i18n.t(CLI_SHOWN.get(name, name)), name)
        crow.addWidget(self.ai_cli)
        self.ai_cli_model_lbl = QLabel("Model:")
        crow.addWidget(self.ai_cli_model_lbl)
        self.ai_cli_model = QComboBox()
        self.ai_cli_model.setEditable(True)
        self.ai_cli_model.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        crow.addWidget(self.ai_cli_model, stretch=1)
        # Takes the width only when the model field is hidden (own command),
        # so the CLI combo stays beside its label.
        crow.addStretch()
        lyt.addLayout(crow)
        lyt.addWidget(self._build_own_row(cfg))
        self.ai_cli_where = plain_label()
        self.ai_cli_where.setStyleSheet("color:#666; font-size:11px;")
        lyt.addWidget(self.ai_cli_where)

        stored = cfg.get("cli_models") or {}
        self.cli_models = {
            "claude": self.settings_in.get("ai_model") or llm_backend.CLAUDE_MODEL,
            "codex": stored.get("codex", ""), "opencode": stored.get("opencode", ""),
            "own": ""}
        chosen = cfg.get("cli") if cfg.get("cli") in llm_backend.CLI_NAMES else "claude"
        self.cli_shown = chosen
        self.ai_cli.setCurrentIndex(self.ai_cli.findData(chosen))
        self._show_cli(chosen)
        self.ai_cli.currentIndexChanged.connect(
            lambda _i: self._switch_cli(self.ai_cli.currentData()))
        return box

    def _build_own_row(self, cfg) -> QWidget:
        """The own command: its line and how it is started."""
        own = cfg.get("own_cli") if isinstance(cfg.get("own_cli"), dict) else {}
        self.ai_own_row = QWidget()
        row = QHBoxLayout(self.ai_own_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel("Command:"))
        self.ai_own_cmd = QLineEdit(str(own.get("command", "")))
        self.ai_own_cmd.setPlaceholderText(i18n.t("e.g. ollama run llama3"))
        self.ai_own_cmd.setToolTip(
            "A program of your own that answers: the question goes in on its\n"
            "input (stdin), the answer is what it prints. It runs with your\n"
            "rights. Kept on this PC only, never in a venue pack.")
        row.addWidget(self.ai_own_cmd, stretch=1)
        row.addWidget(self._build_login_button())
        row.addWidget(QLabel("Run with:"))
        self.ai_own_shell = QComboBox()
        for shell in llm_backend.OWN_SHELLS:
            self.ai_own_shell.addItem(i18n.t(SHELL_SHOWN[shell]), shell)
        self.ai_own_shell.setCurrentIndex(max(0, self.ai_own_shell.findData(own.get("shell"))))
        self.ai_own_shell.setToolTip(
            "How the line is started: as a program, or read by a shell. A\n"
            "PowerShell script that reads $input gets umlauts in the console's\n"
            "code page; a program it starts gets them unchanged.")
        row.addWidget(self.ai_own_shell)
        self.own_look = PathLook(
            self, lambda asked: llm_backend.own_where(*asked),
            lambda found: self.ai_cli_where.setText(found or i18n.t("Not found on this PC.")))
        self.cli_look = PathLook(   # its own: a PATH folder may be on a drive that is gone
            self, lambda name: llm_backend.resolve_cli_bin(name), self.own_look.show)
        self.ai_own_cmd.textChanged.connect(lambda _t: self._show_own_where())
        self.ai_own_shell.currentIndexChanged.connect(lambda _i: self._show_own_where())
        return self.ai_own_row

    def _build_login_button(self) -> QToolButton:
        """▾ Each Claude Code login on this PC as a ready line; hidden when
        there is none."""
        self.ai_own_logins = QToolButton()
        self.ai_own_logins.setText("Claude login")
        self.ai_own_logins.setToolTip(
            "Fills in the line for another Claude Code login on this PC (a\n"
            "~/.claude-… folder): claude then answers with that login's account.")
        self.ai_own_logins.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.ai_own_logins)
        for name, line, shell in llm_backend.claude_logins():
            menu.addAction(name).triggered.connect(
                lambda _c=False, line=line, shell=shell: self._use_claude_login(line, shell))
        self.ai_own_logins.setMenu(menu)
        if not menu.actions():
            # Only ever hidden here: showing a widget that has no parent yet
            # makes it a window of its own; the row shows it with the dialog.
            self.ai_own_logins.hide()
        return self.ai_own_logins

    def _use_claude_login(self, line: str, shell: str):
        self.ai_own_cmd.setText(line)
        self.ai_own_shell.setCurrentIndex(max(0, self.ai_own_shell.findData(shell)))

    def _show_own_where(self):
        self.ai_cli_where.setText("")
        command = self.ai_own_cmd.text().strip()
        if command:
            self.own_look.ask((command, self.ai_own_shell.currentData()))
        else:
            self.own_look.forget()

    def _switch_cli(self, name: str):
        """Keep what was typed for the CLI left, show the one picked."""
        self.cli_models[self.cli_shown] = self.ai_cli_model.currentText().strip()
        self.cli_shown = name
        self._show_cli(name)

    def _show_cli(self, name: str):
        own = name == "own"
        self.ai_cli_model_lbl.setHidden(own)
        self.ai_cli_model.setHidden(own)
        self.ai_own_row.setHidden(not own)
        if own:
            self.cli_look.forget()
            self._show_own_where()
            return
        self.own_look.forget()
        self.ai_cli_model.clear()
        self.ai_cli_model.addItems(CLI_MODEL_ITEMS[name])
        self.ai_cli_model.setCurrentText(self.cli_models[name])
        edit = self.ai_cli_model.lineEdit()
        if edit is not None:   # an editable combo always has one
            edit.setPlaceholderText(CLI_MODEL_HINTS[name])
        self.ai_cli_where.setText("")
        self.cli_look.ask(name, now=True)

    def _cli_models_now(self) -> dict:
        models = dict(self.cli_models)
        models[self.cli_shown] = self.ai_cli_model.currentText().strip()
        return models

    def ai_cli_values(self) -> dict:
        """claude's model, a setting like the others (values() merges it); one
        it would refuse keeps the stored model. The untouched default is not
        written, so a later CLAUDE_MODEL still reaches this user."""
        stored = self.settings_in.get("ai_model") or llm_backend.CLAUDE_MODEL
        typed = self._cli_models_now()["claude"] or llm_backend.CLAUDE_MODEL
        if self._bad_cli_models({"claude": typed}):
            typed = stored
        if typed == stored and "ai_model" not in self.settings_in:
            return {}
        return {"ai_model": typed}

    @staticmethod
    def _bad_cli_models(models: dict) -> list[str]:
        """The CLIs whose typed model they must not be handed."""
        bad = []
        for name, model in models.items():
            try:
                llm_backend.check_cli_model(name, model)
            except ValueError:
                bad.append(name)
        return bad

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
                    ask_first=bool(self.ai_order.currentData()),
                    lyrics_check=self.ai_lyrics.isChecked(),
                    cli=self.ai_cli.currentData(),
                    cli_models={k: v for k, v in self._cli_models_now().items()
                                if k not in ("claude", "own")},
                    own_cli={"command": self.ai_own_cmd.text().strip(),
                             "shell": self.ai_own_shell.currentData()})

    def _save_ai_config(self):
        """Write the tab out, if it was touched: a key that came from the
        environment must not land in the file just because OK was pressed."""
        landed = True
        jev = self.ai_jev_key.text().strip()
        if jev != self._jev_given:
            landed = ai_check.save_jev_key(jev)
        now = self._ai_values()
        typed = self._cli_models_now()
        typed["claude"] = typed["claude"] or llm_backend.CLAUDE_MODEL
        bad = self._bad_cli_models(typed)
        if bad:
            # Not handed to a CLI later: the stored one stays (claude's in values()).
            now["cli_models"].update({k: self._ai_given["cli_models"].get(k, "")
                                      for k in bad if k != "claude"})
            ask.warn(self, i18n.t("AI settings"),
                     i18n.t("Not a model name this CLI accepts, the old one stays:")
                     + "\n" + "\n".join(f"{k}: {typed[k]}" for k in bad))
        if now != self._ai_given:
            key = now["api_key"] if now["api_key"] != self._ai_given["api_key"] else None
            landed = ai.save_openrouter_config(key, now["model"], now["base_url"],
                                               ask_first=now["ask_first"],
                                               lyrics_check=now["lyrics_check"],
                                               cli=now["cli"],
                                               cli_models=now["cli_models"],
                                               own_cli=now["own_cli"]) and landed
        if not landed:
            ask.warn(
                self, i18n.t("AI settings"),
                i18n.t("The AI settings could not be saved completely: the "
                       "file could not be written, or the old API key is still "
                       "in the credential store. Check the session log."))
