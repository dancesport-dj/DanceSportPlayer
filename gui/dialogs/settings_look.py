"""🎨 The Settings dialog's Look tab: the theme list, own looks and the accent.

Split off gui/dialogs/settings_dialog.py: building the tab, listing the
built-in and own looks, making, editing, importing, exporting and deleting
an own look, and picking the accent colour.
"""
from pathlib import Path
from typing import TYPE_CHECKING, cast

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QGraphicsEffect,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gui.dialogs import THEME_CHOICES, ThemePreview
from gui.dialogs.look_editor import LookEditor, LookPreview
from gui.screen_mode import SCREEN_MODE_CHOICES, screen_mode_of
from planner import i18n
from planner.settings_defaults import clock_mode, setting
from shared import ask
from shared.appearance import looks, theme, user_looks
from shared.appearance.presenter_theme import DEFAULT_KEY, theme_choices
from shared.widgets import hsep

# Typed as the dialog it is mixed into, so `self` passes as a parent widget.
if TYPE_CHECKING:
    DialogHost = QDialog
else:
    DialogHost = object


def add_reset_footer(layout, button) -> None:
    """Pins a tab's reset button to the bottom, right-aligned under a rule,
    away from the settings it would wipe."""
    layout.addStretch()
    layout.addWidget(hsep())
    layout.addWidget(button, 0, Qt.AlignmentFlag.AlignRight)


class LookTabMixin(DialogHost):
    """The 🎨 Look tab of SettingsDialog."""

    # ── 🎨 Look ───────────────────────────────────────────────────────────────
    OWN_BLURB = ("A look of your own, kept on this computer. ✎ Edit changes it, "
                  "Export passes it on.")
    # What ＋ New copies when Light or Dark is selected: the look nearest to it.
    NEW_FROM_CLASSIC = {"light": "paper", "dark": "graphite"}

    def _setup_look_tab(self, settings, tabs):
        """🎨 Look: the theme list, its preview and the accent colour."""
        # ═══ Tab 2: Look — theme and accent colour ═══
        look_tab = QWidget()
        llyt = QVBoxLayout(look_tab)
        llyt.setSpacing(10)

        llyt.addWidget(QLabel(
            "<b>🎨 Theme</b> — the classic light or dark, or one of the looks:"))
        pick_row = self._make_theme_picker()
        llyt.addLayout(pick_row, stretch=1)

        llyt.addWidget(hsep())

        llyt.addWidget(QLabel(
            "<b>🎚 Accent colour</b> — the blue the buttons, sliders and the "
            "▶ player panel are built around:"))
        self.accent = theme.accent_of(settings)
        accent_row = QHBoxLayout()
        self.accent_btn = QPushButton("  Pick a colour…")
        self.accent_btn.setToolTip(
            "Only the accent's own family of tints follows this colour.\n"
            "A red warning, a green proven mark and the popularity amber mean\n"
            "something, so they keep their hue.")
        self.accent_btn.clicked.connect(self._pick_accent)
        accent_row.addWidget(self.accent_btn, stretch=1)
        self.accent_reset = QPushButton("↺  Default blue")
        self.accent_reset.clicked.connect(
            lambda: self._set_accent(theme.ACCENT_DEFAULT))
        accent_row.addWidget(self.accent_reset)
        llyt.addLayout(accent_row)
        self.accent_note = QLabel(
            "A look brings its own accent colour — this one is for Light and Dark.")
        self.accent_note.setStyleSheet("color:#666; font-size:11px;")
        llyt.addWidget(self.accent_note)
        self._set_accent(self.accent)
        self.theme_list.currentItemChanged.connect(self._on_theme_picked)
        self._select_theme(theme.theme_of(settings))

        llyt.addWidget(hsep())

        llyt.addWidget(QLabel(
            "<b>🌐 Language</b> — menus, buttons and dialogs:"))
        self.language_combo = QComboBox()
        for code, caption, blurb in i18n.LANGUAGES:
            self.language_combo.addItem(caption, code)
            # The caption reaches German through the patched addItem; the
            # blurb rides setItemData, which stays unpatched on purpose, so
            # it asks for itself.
            self.language_combo.setItemData(
                self.language_combo.count() - 1, i18n.t(blurb),
                Qt.ItemDataRole.ToolTipRole)
        self.language_combo.setCurrentIndex(
            max(0, self.language_combo.findData(i18n.language_of(settings))))
        llyt.addWidget(self.language_combo)

        self.german_terms_chk = QCheckBox(
            "Keep the German dance and round names on a screen in another language "
            "(Langsamer Walzer, Vorrunde, Standardrunde 1, Eintanzen …)")
        self.german_terms_chk.setToolTip(
            "On: the presenter screen and the recorded announcements are "
            "German too, a 🤸 practice list is called Eintanzen, also in "
            "its saved file, and the tempo rules are named TSO (off: WDSF "
            "CR).\n"
            "Off: Slow Waltz, Round 1, Standard round 1, Practice … — the "
            "playlists and exports keep the German dance and round names "
            "either way.")
        self.german_terms_chk.setChecked(bool(setting(settings, "german_dance_terms")))
        llyt.addWidget(self.german_terms_chk)

        # 🔠 Bigger for a desk read from a step back, or a touch screen.
        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("🔠  Text size:"))
        self.font_scale_combo = QComboBox()
        self.font_scale_combo.setToolTip(
            "Every text in the app, menus and tables included.\n"
            "Above 115 % the buttons grow with it.\n"
            "Read when the app starts, like the theme.")
        for pct in theme.FONT_SCALES:
            self.font_scale_combo.addItem(f"{pct} %", pct)
        self.font_scale_combo.setCurrentIndex(max(0, self.font_scale_combo.findData(
            theme.font_scale_of(settings))))
        size_row.addWidget(self.font_scale_combo)
        size_row.addStretch(1)
        llyt.addLayout(size_row)

        # 📐 The shape for a small laptop screen.
        screen_row = QHBoxLayout()
        screen_row.addWidget(QLabel("📐  Screen:"))
        self.screen_mode_combo = QComboBox()
        self.screen_mode_combo.setToolTip(
            "Compact: the hints fold to one line, an empty wishlist starts\n"
            "folded and the rows sit tighter — for a 13″ laptop.\n"
            "Auto: Compact when the screen is less than 800 px high.\n"
            "Read when the app starts, like the theme.")
        for key, label in SCREEN_MODE_CHOICES:
            self.screen_mode_combo.addItem(label, key)
        self.screen_mode_combo.setCurrentIndex(max(0, self.screen_mode_combo.findData(
            screen_mode_of(settings))))
        screen_row.addWidget(self.screen_mode_combo)
        screen_row.addStretch(1)
        llyt.addLayout(screen_row)

        look_note = QLabel(
            "Theme, accent and language are read when the app starts, so a "
            "change takes effect after a restart — you are asked once you save.")
        look_note.setWordWrap(True)
        look_note.setStyleSheet("color:#666; font-size:11px;")
        llyt.addWidget(look_note)

        llyt.addWidget(hsep())
        clock_row = QHBoxLayout()
        clock_row.addWidget(QLabel("⛶  Fullscreen clock:"))
        self.fullscreen_clock_combo = QComboBox()
        for key, label in (("date", "Date and time (Sat, 10.10.2026 20:45:12)"),
                           ("time", "Only the time (20:45:12)"),
                           ("off", "Off")):
            self.fullscreen_clock_combo.addItem(label, key)
        self.fullscreen_clock_combo.setCurrentIndex(
            self.fullscreen_clock_combo.findData(clock_mode(settings)))
        clock_row.addWidget(self.fullscreen_clock_combo)
        clock_row.addStretch(1)
        llyt.addLayout(clock_row)

        # 🖥 …and the palette the presenter screen wears: a hall wants the
        # black screen, a wedding the creme one — set once per venue.
        llyt.addWidget(hsep())
        llyt.addWidget(QLabel(
            "<b>🖥 Presenter screen</b> — the colours it wears:"))
        self.presenter_theme_combo = QComboBox()
        self.presenter_theme_combo.setToolTip(
            "The colours of the presenter screen. 'Default' is the black hall\n"
            "display; 'Light' is creme paper with warm brown type and rose\n"
            "gold for the next dance — made for a lit room, where black on a\n"
            "beamer is just a grey rectangle. Applies straight away.")
        for key, label in theme_choices():
            self.presenter_theme_combo.addItem(label, key)
        want = str(setting(settings, "presenter_theme"))
        self.presenter_theme_combo.setCurrentIndex(
            max(0, self.presenter_theme_combo.findData(want)))
        llyt.addWidget(self.presenter_theme_combo)

        tabs.addTab(look_tab, "🎨 Look")

    def _make_theme_picker(self):
        """The theme list with its own-look buttons, beside the previews."""
        pick_row = QHBoxLayout()
        # One list with section headers rather than a combo: the classic pair
        # stands apart from the looks, and every entry is visible at once.
        # QListWidgetItem is not among the hooked setters, so each caption asks
        # for its translation itself.
        self.theme_list = QListWidget()
        self.theme_list.setMinimumWidth(230)
        self.theme_blurbs: dict[str, str] = {}
        # Keys of looks of your own made, changed or deleted while this is
        # open: when the running look is among them, saving offers a restart.
        self.looks_touched: set[str] = set()
        self._fill_theme_list()
        list_col = QVBoxLayout()
        list_col.addWidget(self.theme_list, stretch=1)
        own_row = QGridLayout()
        self.look_new = QPushButton("＋  New look…")
        self.look_new.setToolTip(
            "A look of your own, starting as a copy of the selected one.")
        self.look_new.clicked.connect(self._new_look)
        self.look_edit = QPushButton("✎  Edit…")
        self.look_edit.clicked.connect(self._edit_look)
        self.look_delete = QPushButton("🗑  Delete")
        self.look_delete.clicked.connect(self._delete_look)
        self.look_import = QPushButton("Import…")
        self.look_import.setToolTip("Add a look someone exported.")
        self.look_import.clicked.connect(self._import_look)
        self.look_export = QPushButton("Export…")
        self.look_export.setToolTip("Save the selected look of your own as a "
                                     "file, to pass it on.")
        self.look_export.clicked.connect(self._export_look)
        own_row.addWidget(self.look_new, 0, 0, 1, 2)
        own_row.addWidget(self.look_edit, 1, 0)
        own_row.addWidget(self.look_delete, 1, 1)
        own_row.addWidget(self.look_import, 2, 0)
        own_row.addWidget(self.look_export, 2, 1)
        list_col.addLayout(own_row)
        pick_row.addLayout(list_col)
        preview_col = QVBoxLayout()
        self.theme_preview = ThemePreview()
        preview_col.addWidget(self.theme_preview)
        # A look of your own has no picture of the main window: these controls,
        # dressed in it, stand in.
        self.look_preview = LookPreview()
        self.look_preview.hide()
        preview_col.addWidget(self.look_preview)
        self.theme_blurb = QLabel()
        self.theme_blurb.setWordWrap(True)
        preview_col.addWidget(self.theme_blurb)
        preview_col.addStretch()
        pick_row.addLayout(preview_col, stretch=1)
        return pick_row

    def _fill_theme_list(self) -> None:
        """The sections: the classic pair, the built-in groups, your own looks.
        Own captions are names you gave, so they are shown as they are."""
        self.theme_list.blockSignals(True)
        self.theme_list.clear()
        self.theme_blurbs.clear()
        sections = [("Standard", [(k, i18n.t(c), i18n.t(b))
                                  for k, c, b in THEME_CHOICES])]
        for group, label in looks.GROUPS:
            sections.append((label, [(look.key, i18n.t(look.caption), i18n.t(look.blurb))
                                     for look in looks.LOOKS.values()
                                     if look.group == group]))
        sections.append(("Own looks", [(look.key, look.caption, i18n.t(self.OWN_BLURB))
                                       for look in user_looks.mine()]))
        for label, entries in sections:
            head = QListWidgetItem(i18n.t(label))
            head.setFlags(Qt.ItemFlag.NoItemFlags)
            font = head.font()
            font.setBold(True)
            head.setFont(font)
            self.theme_list.addItem(head)
            for key, caption, blurb in entries:
                item = QListWidgetItem("   " + caption)
                item.setData(Qt.ItemDataRole.UserRole, key)
                self.theme_list.addItem(item)
                self.theme_blurbs[key] = blurb
        if not user_looks.mine():
            empty = QListWidgetItem("   " + i18n.t("none yet — ＋ New look…"))
            empty.setFlags(Qt.ItemFlag.NoItemFlags)
            self.theme_list.addItem(empty)
        self.theme_list.blockSignals(False)

    def _selected_own(self) -> looks.Look | None:
        look = looks.get(self._selected_theme())
        return look if look is not None and look.group == user_looks.GROUP else None

    def running_look_touched(self) -> bool:
        """Whether the look the app runs in was changed or deleted here — saved
        at once, so the app has to restart to show it even with the same pick."""
        return theme.active_theme() in self.looks_touched

    def _relist(self, select: str) -> None:
        self._fill_theme_list()
        self._select_theme(select)
        self._on_theme_picked()

    def _new_look(self) -> None:
        key = self._selected_theme()
        source = looks.get(self.NEW_FROM_CLASSIC.get(key, key))
        if source is None:
            return
        own = source.group == user_looks.GROUP
        name = i18n.t("%s (own)") % (source.caption if own else i18n.t(source.caption))
        self._edit(user_looks.copy_of(source, name))

    def _edit_look(self) -> None:
        look = self._selected_own()
        if look is not None:
            self._edit(look)

    def _edit(self, look: looks.Look) -> None:
        editor = LookEditor(look, self)
        if editor.exec() != QDialog.DialogCode.Accepted:
            return
        look = editor.look()
        if not user_looks.put(look):
            self._not_saved()
            return
        self.looks_touched.add(look.key)
        self._relist(look.key)

    def _not_saved(self) -> None:
        ask.warn(self, "Look not saved",
                 "The looks file could not be written. "
                            "The log names the reason.")

    def _delete_look(self) -> None:
        look = self._selected_own()
        if look is None:
            return
        # An instance, not the static: the name may come from an imported file,
        # and the static's auto format renders markup in it. The statics are
        # translated by a hook, so title and text are translated here.
        box = QMessageBox(
            QMessageBox.Icon.Question, i18n.t("Delete look"),
            i18n.t("Delete the look “%s”? This cannot be undone; "
                   "an exported file of it stays.") % look.caption,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        if box.exec() != QMessageBox.StandardButton.Yes.value:
            return
        if not user_looks.remove(look.key):
            self._not_saved()
            return
        self.looks_touched.add(look.key)
        self._relist("light")

    def _import_look(self) -> None:
        # QFileDialog is not one of the patched statics: its texts ask here.
        path = ask.open_file(
            self, i18n.t("Import a look"), "", i18n.t("Looks (*.json)"))
        if not path:
            return
        try:
            look = user_looks.import_file(Path(path))
        except user_looks.NotSaved:
            self._not_saved()
            return
        except (ValueError, OSError) as exc:
            ask.warn(self, "Look not imported",
                     i18n.t("This file holds no look the app can use:\n%s")
                     % exc)
            return
        self._relist(look.key)

    def _export_look(self) -> None:
        look = self._selected_own()
        if look is None:
            return
        name = (user_looks.slug(look.caption) or "look") + ".json"
        path = ask.save_file(
            self, i18n.t("Export the look"), name, i18n.t("Looks (*.json)"))
        if not path:
            return
        try:
            user_looks.export(look, Path(path))
        except OSError as exc:
            ask.warn(self, "Look not exported",
                     i18n.t("The file could not be written:\n%s") % exc)

    def presenter_theme(self) -> str:
        """The key of the palette picked for the presenter screen."""
        return str(self.presenter_theme_combo.currentData() or DEFAULT_KEY)

    def _selected_theme(self) -> str:
        item = self.theme_list.currentItem()
        key = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        return key or "light"

    def _select_theme(self, key: str) -> None:
        for row in range(self.theme_list.count()):
            item = self.theme_list.item(row)
            if item.data(Qt.ItemDataRole.UserRole) == key:
                self.theme_list.setCurrentItem(item)
                return

    def _on_theme_picked(self, _item=None, _previous=None):
        key = self._selected_theme()
        mine = self._selected_own()
        if mine is None:
            self.theme_preview.show_theme(key)
        else:
            self.look_preview.set_look(mine)
        self.theme_preview.setVisible(mine is None)
        self.look_preview.setVisible(mine is not None)
        for button in (self.look_edit, self.look_delete, self.look_export):
            button.setEnabled(mine is not None)
        self.theme_blurb.setText(self.theme_blurbs.get(key, ""))
        # A look's accent is part of its design; the picker is for the classic pair.
        own = looks.get(key) is None
        self.accent_btn.setEnabled(own)
        self.accent_reset.setEnabled(own)
        self.accent_note.setVisible(not own)
        # The swatch is painted in the picked colour on purpose, so it shows no
        # disabled state of its own; fade it instead.
        fade = None if own else QGraphicsOpacityEffect(self.accent_btn)
        if fade is not None:
            fade.setOpacity(0.35)
        # None drops the effect; the stubs only take an effect.
        self.accent_btn.setGraphicsEffect(cast(QGraphicsEffect, fade))

    def _pick_accent(self):
        # Not one of the patched statics — only QMessageBox and QInputDialog
        # are — so the picker's own title is translated here.
        chosen = QColorDialog.getColor(
            QColor(self.accent), self, i18n.t("Accent colour"))
        if chosen.isValid():
            self._set_accent(chosen.name())

    def _set_accent(self, color: str):
        """Remember the accent and paint the button in it.

        The swatch is the only preview there is — the app itself only picks the
        accent up on the next start — so the button has to show the colour
        honestly, with text that stays readable on whatever was picked."""
        self.accent = theme.rgb_to_hex(theme.hex_to_rgb(color))
        on_dark = theme.contrast_ratio(self.accent, "#ffffff") >= 3.0
        ink = "#ffffff" if on_dark else "#141414"
        # Not via the themed setStyleSheet hook: this swatch must be exactly the
        # colour that was picked, not that colour shaded for the active theme.
        theme.set_stylesheet_unthemed(
            self.accent_btn,
            f"background:{self.accent}; color:{ink};"
            f" border:1px solid #888; padding:6px; font-weight:bold;")
        self.accent_btn.setText(i18n.t("  %s  —  pick a colour…") % self.accent)
