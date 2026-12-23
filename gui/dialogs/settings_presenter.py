"""🖥 The Settings dialog's Presenter tab: the presenter screen's colours,
a picture of the evening behind it, and the AI's colours and font for it.

Split off gui/dialogs/settings_look.py, where it began as a few rows under
the 🎨 Look tab, once it grew past them.
"""
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gui.ai_workers import PictureLandscapeWorker, PictureStyleWorker
from gui.dialogs import app_mode_of
from gui.dialogs.ai_transcript import AiTranscriptDialog
from gui.dialogs.presenter_theme_editor import PresenterThemeEditor
from gui.dialogs.settings_look import DialogHost
from planner import i18n
from planner.generate import llm_backend
from planner.settings_defaults import setting
from shared import ask
from shared.appearance import presenter_picture, presenter_themes
from shared.appearance.presenter_theme import (
    DEFAULT_KEY,
    OWN,
    PICTURE_KEY,
    Theme,
    theme_choices,
)
from shared.appearance.user_looks import slug

# 🖥 The presenter preview under the theme list: a beamer's 16:9, small.
PREVIEW_SIZE = QSize(288, 162)


class PresenterTabMixin(DialogHost):
    """The 🖥 Presenter tab of SettingsDialog."""

    presenter_live_cb: Callable | None
    presenter_preview_cb: Callable | None
    settings_in: dict   # the stored settings, set by SettingsDialog

    def _setup_presenter_tab(self, settings, tabs):
        """🖥 Presenter: the palette, the picture and the AI's style for it."""
        presenter_tab = QWidget()
        plyt = QVBoxLayout(presenter_tab)
        plyt.setSpacing(10)

        # 🖥 The palette the presenter screen wears: a hall wants the
        # black screen, a wedding the creme one — set once per venue.
        plyt.addWidget(QLabel(
            "<b>🖥 Presenter screen</b> — the colours it wears:"))
        self.presenter_theme_combo = QComboBox()
        self.presenter_theme_combo.setToolTip(
            "The colours of the presenter screen. 'Default' is the black hall\n"
            "display; 'Light' is creme paper with warm brown type and rose\n"
            "gold for the next dance — made for a lit room, where black on a\n"
            "beamer is just a grey rectangle. Applies straight away.")
        self._fill_presenter_themes(str(setting(settings, "presenter_theme")))
        self.presenter_theme_combo.currentIndexChanged.connect(self._show_own_theme_buttons)
        self.presenter_theme_combo.currentIndexChanged.connect(self._presenter_changed)
        plyt.addWidget(self.presenter_theme_combo)
        # 🖥 …seen small right under it, without opening the screen.
        self.presenter_preview_lbl = QLabel()
        self.presenter_preview_lbl.setFixedSize(PREVIEW_SIZE)
        self.presenter_preview_lbl.setToolTip("How the presenter screen looks in this theme.")
        plyt.addWidget(self.presenter_preview_lbl)
        self._make_own_theme_buttons()

        # 🖼 …or a picture of the evening's own behind it: the flyer, a screenshot.
        self.presenter_picture_path = str(setting(settings, "presenter_picture") or "")
        # The picture the saved settings show, until OK: a theme deleted here
        # must not take it along.
        self.saved_presenter_picture = self.presenter_picture_path
        self.presenter_picture_btn = QPushButton("🖼 Choose picture…")
        self.presenter_picture_btn.setToolTip(
            "A picture behind the presenter screen: a flyer, a screenshot or a\n"
            "photo (JPEG, PNG, JFIF). It fills the screen under a veil, and the\n"
            "text takes colours that read on it. A copy is kept with the app.")
        self.presenter_picture_btn.clicked.connect(self._choose_presenter_picture)
        self.presenter_picture_lbl = QLabel()
        # 🤖 …dressed by the AI: colours and a font that suit the picture.
        # Planning side only, like the 🤖 AI tab where its key is set.
        self.picture_style = dict(setting(settings, "presenter_picture_style") or {})
        self.style_fonts: list[str] = []
        self.picture_runs: set[str] = set()   # "style", "landscape": the AI is at it
        self.presenter_style_btn = QPushButton("🤖 Colours and font by AI")
        self.presenter_style_btn.setToolTip(
            "Shows the picture to the AI of ⚙ Settings → 🤖 AI (the chosen CLI\n"
            "and the host, in the order set there) and takes its colours and font\n"
            "for the presenter screen. The model must be able to see pictures.\n"
            "The veil stays, so the text reads.")
        self.presenter_style_btn.clicked.connect(self._ask_presenter_style)
        # 🤖 …or made again by a claude script or an image model: wide, without
        # the flyer's text.
        self.presenter_landscape_btn = QPushButton("🤖 Landscape without text by AI")
        self.presenter_landscape_btn.setToolTip(
            "Makes the picture a wide background for the beamer, without its\n"
            "text (date, prices), in the order of ⚙ Settings → 🤖 AI: the chosen\n"
            "CLI edits a copy with a script, an image model on OpenRouter paints\n"
            "it anew for a few cents. The result becomes the picture; every try\n"
            "turns out differently.")
        self.presenter_landscape_btn.clicked.connect(self._paint_presenter_landscape)
        ai_row = QHBoxLayout()
        ai_row.addWidget(self.presenter_style_btn)
        ai_row.addWidget(self.presenter_landscape_btn)
        ai_row.addStretch(1)
        if app_mode_of(settings) == "player":
            # Hidden only: showing a button not in a window yet opens it as one.
            self.presenter_style_btn.hide()
            self.presenter_landscape_btn.hide()
        self._show_presenter_picture()
        # New, Edit and the picture side by side; the file buttons below the
        # AI's. Rows of three at most: German pushes a longer one wider than
        # the dialog.
        plyt.addLayout(self._button_row(self.presenter_theme_new, self.presenter_theme_edit,
                                        self.presenter_picture_btn))
        plyt.addWidget(self.presenter_picture_lbl)
        plyt.addLayout(ai_row)
        plyt.addLayout(self._button_row(self.presenter_theme_delete,
                                        self.presenter_theme_import,
                                        self.presenter_theme_export))
        plyt.addStretch(1)
        self._show_own_theme_buttons()
        # What the presenter shows while the dialog is open; Cancel goes back to it.
        self.presenter_opened = self.presenter_shown = self._presenter_look()
        self._show_presenter_preview(self.presenter_shown)
        tabs.addTab(presenter_tab, "🖥 Presenter")

    def _presenter_look(self) -> tuple:
        return (self.presenter_theme(), self.presenter_picture(),
                dict(self.presenter_picture_style()))

    def _presenter_changed(self, _index=None) -> None:
        """🖥 Show what the tab holds now on an open presenter screen."""
        look = self._presenter_look()
        if look != self.presenter_shown:
            self._show_on_presenter(look)

    def _presenter_take_back(self) -> None:
        """Cancel or ✕: the presenter shows what it showed when the dialog opened."""
        if self.presenter_shown != self.presenter_opened:
            self._show_on_presenter(self.presenter_opened)

    def _show_presenter_preview(self, look: tuple) -> None:
        """🖥 Draw `look` (theme, picture, AI style) into the preview; left
        out where no window draws it."""
        if self.presenter_preview_cb is None:
            self.presenter_preview_lbl.hide()
            return
        self.presenter_preview_lbl.setPixmap(self.presenter_preview_cb(*look, PREVIEW_SIZE))

    def _show_on_presenter(self, look: tuple) -> None:
        self.presenter_shown = look
        self._show_presenter_preview(look)
        if self.presenter_live_cb is not None:
            self.presenter_live_cb(*look)

    def _make_own_theme_buttons(self) -> None:
        """＋ New, ✎ Edit, 🗑 Delete, Import and Export: the presenter themes
        of your own."""
        self.presenter_theme_new = QPushButton("＋  Save as new theme…")
        self.presenter_theme_new.setToolTip(
            "Keeps the theme picked above under a name of your own: with a\n"
            "picture, the picture and its colours and font too. Its colours\n"
            "can be changed by hand before saving.")
        self.presenter_theme_new.clicked.connect(self._new_presenter_theme)
        self.presenter_theme_edit = QPushButton("✎  Edit colours…")
        self.presenter_theme_edit.clicked.connect(self._edit_presenter_theme)
        self.presenter_theme_delete = QPushButton("🗑  Delete")
        self.presenter_theme_delete.clicked.connect(self._delete_presenter_theme)
        self.presenter_theme_import = QPushButton("Import…")
        self.presenter_theme_import.setToolTip("Add a presenter theme someone exported.")
        self.presenter_theme_import.clicked.connect(self._import_presenter_theme)
        self.presenter_theme_export = QPushButton("Export…")
        self.presenter_theme_export.setToolTip(
            "Save the selected theme of your own as a file, its picture\n"
            "inside, to give it to another PC or person.")
        self.presenter_theme_export.clicked.connect(self._export_presenter_theme)

    @staticmethod
    def _button_row(*buttons) -> QHBoxLayout:
        row = QHBoxLayout()
        for button in buttons:
            row.addWidget(button)
        row.addStretch(1)
        return row

    def _fill_presenter_themes(self, select: str) -> None:
        combo = self.presenter_theme_combo
        combo.blockSignals(True)
        combo.clear()
        for key, label in theme_choices():
            combo.addItem(label, key)
        combo.setCurrentIndex(max(0, combo.findData(select)))
        combo.blockSignals(False)

    def _selected_own_theme(self) -> Theme | None:
        return OWN.get(self.presenter_theme())

    def _show_own_theme_buttons(self, _index=None) -> None:
        own = self._selected_own_theme() is not None
        self.presenter_theme_edit.setEnabled(own)
        # Shown even when off, with the reason: a disabled button keeps its tip.
        if own:
            self.presenter_theme_edit.setToolTip(
                "Change the colours and the font of a theme of your own by hand.")
        else:
            self.presenter_theme_edit.setToolTip(
                "Only a theme of your own can be edited. Pick one in the list,\n"
                "or first keep this one with ＋ Save as new theme…")
        self.presenter_theme_delete.setEnabled(own)
        self.presenter_theme_export.setEnabled(own)

    def _new_presenter_theme(self) -> None:
        shown = presenter_picture.chosen_theme(
            self.presenter_theme(), self.presenter_picture(), self.presenter_picture_style())
        if shown.picture and self.presenter_theme() == PICTURE_KEY:
            name = Path(presenter_picture.picture_name(shown.picture)).stem
        else:
            name = i18n.t("%s (own)") % i18n.t(shown.label)
        self._edit_presenter_theme_as(presenter_themes.copy_of(shown, name))

    def _edit_presenter_theme(self) -> None:
        own = self._selected_own_theme()
        if own is not None:
            self._edit_presenter_theme_as(own)

    def _edit_presenter_theme_as(self, start: Theme) -> None:
        editor = PresenterThemeEditor(start, self)
        if editor.exec() != QDialog.DialogCode.Accepted:
            return
        edited = editor.theme()
        if not presenter_themes.put(edited):
            self._presenter_theme_not_saved()
            return
        self._fill_presenter_themes(edited.key)
        self._show_own_theme_buttons()
        # Re-coloured under the same key: shown again even so.
        self._show_on_presenter(self._presenter_look())

    def _delete_presenter_theme(self) -> None:
        own = self._selected_own_theme()
        if own is None:
            return
        # An instance, not the static: the name is the user's own, and the
        # static's auto format renders markup in it.
        box = QMessageBox(
            QMessageBox.Icon.Question, i18n.t("Delete presenter theme"),
            i18n.t("Delete the presenter theme “%s”? This cannot be undone.")
            % own.label,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        if box.exec() != QMessageBox.StandardButton.Yes.value:
            return
        in_use = (self.presenter_picture_path, self.saved_presenter_picture)
        if not presenter_themes.remove(own.key, in_use):
            self._presenter_theme_not_saved()
            return
        self._fill_presenter_themes(DEFAULT_KEY)
        self._show_own_theme_buttons()
        self._presenter_changed()

    def _import_presenter_theme(self) -> None:
        # QFileDialog is not one of the patched statics: its texts ask here.
        path = ask.open_file(self, i18n.t("Import a presenter theme"), "",
                             i18n.t("Presenter themes (*.json)"))
        if not path:
            return
        try:
            imported = presenter_themes.import_file(Path(path))
        except presenter_themes.NotSaved:
            self._presenter_theme_not_saved()
            return
        except (ValueError, OSError) as exc:
            ask.warn(self, "Presenter theme not imported",
                     i18n.t("This file holds no presenter theme the app can use:\n%s")
                     % exc)
            return
        self._fill_presenter_themes(imported.key)
        self._show_own_theme_buttons()
        self._presenter_changed()

    def _export_presenter_theme(self) -> None:
        own = self._selected_own_theme()
        if own is None:
            return
        name = (slug(own.label) or "presenter_theme") + ".json"
        path = ask.save_file(self, i18n.t("Export the presenter theme"), name,
                             i18n.t("Presenter themes (*.json)"))
        if not path:
            return
        try:
            presenter_themes.export(own, Path(path))
        except OSError as exc:
            ask.warn(self, "Presenter theme not exported",
                     i18n.t("The file could not be written:\n%s") % exc)

    def _presenter_theme_not_saved(self) -> None:
        ask.warn(self, "Presenter theme not saved",
                 "The presenter themes file could not be written. "
                 "The log names the reason.")

    def presenter_theme(self) -> str:
        """The key of the palette picked for the presenter screen."""
        return str(self.presenter_theme_combo.currentData() or DEFAULT_KEY)

    def _choose_presenter_picture(self):
        """🖼 Pick a picture: kept as a copy, and the picture theme picked with it."""
        source = ask.open_file(self, i18n.t("Picture for the presenter screen"), "",
                               presenter_picture.PICTURE_FILTER)
        if not source:
            return
        try:
            self.presenter_picture_path = presenter_picture.keep_picture(source)
        except OSError as exc:
            ask.warn(self, "Picture for the presenter screen",
                     i18n.t("The picture could not be copied:\n%s") % exc)
            return
        self._show_presenter_picture()
        self.presenter_theme_combo.setCurrentIndex(
            self.presenter_theme_combo.findData(PICTURE_KEY))
        self._presenter_changed()   # the picture theme was picked already

    def _show_presenter_picture(self):
        name = Path(self.presenter_picture_path).name if self.presenter_picture_path else ""
        if name and self.presenter_picture_style():
            name += " · 🤖 " + self.picture_style.get("font", "AI colours")
        self.presenter_picture_lbl.setText(name or "No picture chosen")
        chosen = bool(self.presenter_picture_path)
        self.presenter_style_btn.setEnabled(chosen and "style" not in self.picture_runs)
        self.presenter_landscape_btn.setEnabled(chosen and "landscape" not in self.picture_runs)

    def presenter_picture(self) -> str:
        """The kept copy of the picture for the presenter screen, or ''."""
        return self.presenter_picture_path

    def presenter_picture_style(self) -> dict:
        """The AI's colours and font for the chosen picture, or {} when it has
        none: a style made for an earlier picture is not kept."""
        if self.picture_style.get("picture") != self.presenter_picture_path:
            return {}
        return self.picture_style

    def _ask_presenter_style(self):
        """🤖 Show the picture to the AI and ask for colours and a font."""
        title = "Colours and font by AI"
        self.style_fonts = presenter_picture.offered_fonts()
        question = presenter_picture.style_question(self.presenter_picture_path,
                                                    self.style_fonts)
        if question is None:
            ask.warn(self, title, i18n.t("The picture cannot be read."))
            return
        system, parts = question
        self.picture_runs.add("style")
        self.presenter_style_btn.setEnabled(False)
        self.presenter_style_btn.setText("🤖 Asking…")
        chat = PictureStyleWorker(system, parts, self.presenter_picture_path,
                                  **self._picture_cli(), parent=self)
        chat.setProperty("picture", self.presenter_picture_path)
        self._show_picture_talk(chat, i18n.t("🤖 Colours and font chosen."),
                                self._style_answered)
        chat.done.connect(self._take_presenter_style)
        chat.error.connect(self._presenter_style_failed)
        chat.start()

    def _take_presenter_style(self, reply: str):
        picture = self.sender().property("picture")
        self._style_answered()
        style = presenter_picture.parse_style(reply, picture, self.style_fonts)
        if style is None or len(style) == 1:
            ask.warn(self, "Colours and font by AI",
                     i18n.t("The AI sent no colours:") + "\n\n" + reply[:300])
            return
        self.picture_style = style
        self._show_presenter_picture()
        self._presenter_changed()

    def _presenter_style_failed(self, message: str):
        self._style_answered()
        ask.warn(self, "Colours and font by AI",
                 i18n.t("The AI did not answer:") + "\n\n" + message)

    def _style_answered(self):
        self.picture_runs.discard("style")
        self.presenter_style_btn.setText("🤖 Colours and font by AI")
        self._show_presenter_picture()

    def _paint_presenter_landscape(self):
        """🤖 Have the picture painted again: wide, without its text."""
        title = "Landscape without text by AI"
        references = presenter_picture.landscape_references(self.presenter_picture_path)
        if references is None:
            ask.warn(self, title, i18n.t("The picture cannot be read."))
            return
        self.picture_runs.add("landscape")
        self.presenter_landscape_btn.setEnabled(False)
        self.presenter_landscape_btn.setText("🤖 Painting…")
        flyer = self.presenter_picture_path
        paint = PictureLandscapeWorker(
            presenter_picture.LANDSCAPE_PROMPT, flyer, references,
            image_model=presenter_picture.LANDSCAPE_MODEL,
            check=lambda data: presenter_picture.check_painted(flyer, data),
            **self._picture_cli(), parent=self)
        paint.setProperty("picture", self.presenter_picture_path)
        self._show_picture_talk(paint, i18n.t("🖼 Landscape painted."),
                                self._landscape_answered)
        paint.done.connect(self._take_presenter_landscape)
        paint.error.connect(self._presenter_landscape_failed)
        paint.start()

    def _show_picture_talk(self, worker, done_text: str, stopped) -> None:
        """The exchange with the AI in the transcript window the other AI
        parts use, open while it runs; its ⏹ stops the run. Connected before
        the result handlers, so the window has its last word before a warning."""
        old = getattr(self, "picture_ai_log", None)
        if old is not None:
            old.deleteLater()
        talk = self.picture_ai_log = AiTranscriptDialog(self)
        worker.step.connect(talk.add_step)
        talk.stopRequested.connect(worker.cancel)
        worker.done.connect(lambda _result: talk.finish(done_text))

        def failed(message: str) -> None:
            talk.add_step("note", "It failed", message)
            talk.finish("Failed — nothing was changed.")

        worker.error.connect(failed)
        worker.cancelled.connect(lambda: talk.finish("Stopped — nothing was changed."))
        worker.cancelled.connect(stopped)
        talk.show()

    def _picture_cli(self) -> dict:
        """The claude CLI's model and login, as the AI dialogs use them."""
        return {"model": self.settings_in.get("ai_model") or llm_backend.CLAUDE_MODEL,
                "config_dir": (self.settings_in.get("ai_claude_config_dir")
                               or llm_backend.default_claude_config_dir())}

    def _take_presenter_landscape(self, data: bytes):
        flyer = self.sender().property("picture")
        try:
            landscape = presenter_picture.keep_landscape(flyer, data)
        except OSError as exc:
            self._landscape_answered()
            ask.warn(self, "Landscape without text by AI",
                     i18n.t("The file could not be written:\n%s") % exc)
            return
        if flyer == self.presenter_picture_path:   # else another was chosen meanwhile
            self.presenter_picture_path = landscape
            self.presenter_theme_combo.setCurrentIndex(
                self.presenter_theme_combo.findData(PICTURE_KEY))
            self._presenter_changed()
        self._landscape_answered()

    def _presenter_landscape_failed(self, message: str):
        self._landscape_answered()
        ask.warn(self, "Landscape without text by AI",
                 i18n.t("The AI did not answer:") + "\n\n" + message)

    def _landscape_answered(self):
        self.picture_runs.discard("landscape")
        self.presenter_landscape_btn.setText("🤖 Landscape without text by AI")
        self._show_presenter_picture()
