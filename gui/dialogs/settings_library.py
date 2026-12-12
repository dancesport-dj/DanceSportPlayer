"""📚 The Settings dialog's Library tab: which folders the library reads,
which it leaves out, the 🌐 global search, and what a double-click on one
of its titles does."""
from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from planner.music.paths import parse_remap_paths
from planner.settings_defaults import setting


def wrapped_label(text: str) -> QLabel:
    """A label that wraps to the page: an unwrapped one sets the page's
    minimum width, and a long one made 📁 Paths scroll sideways."""
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class LibraryTabMixin:
    """📚 Library: Marcel, 2026-12-12: "do the move of library to general or
    a own tab library" — he picked the tab. The rows came from 📁 Paths,
    ⚙ General and ▶ Player."""

    rescan_cb: Callable | None   # set by SettingsDialog

    if TYPE_CHECKING:
        def _path_row(self, edit: QLineEdit) -> QHBoxLayout: ...
        def _append_folder(self, edit: QPlainTextEdit, caption: str) -> None: ...
        def _on_rescan_clicked(self) -> None: ...

    def _setup_library_tab(self, settings, tabs):
        lib_tab = QWidget()
        lyt = QVBoxLayout(lib_tab)
        lyt.setSpacing(10)
        self._add_library_folder_rows(settings, lyt)
        self._add_global_search_rows(settings, lyt)
        self._add_excluded_rows(settings, lyt)
        self._add_dblclick_rows(settings, lyt)
        # Stretch 1: the excluded folders' row stretches too, and took the slack.
        lyt.addStretch(1)
        tabs.addTab(lib_tab, "📚 Library")

    def _add_library_folder_rows(self, settings, lyt):
        """The two folders the library reads: ⭐ the favorites and 🌐 the
        whole repository, with its scan."""
        lyt.addWidget(wrapped_label(
            "<b>Favorites library</b> — scanned on start (your tanzcds folder):"))
        self.lib_edit = QLineEdit(settings.get("library_dir", ""))
        lyt.addLayout(self._path_row(self.lib_edit))

        lyt.addWidget(wrapped_label(
            "<b>Whole music repository</b> — used by global search (e.g. F:\\my music):"))
        self.glob_edit = QLineEdit(settings.get("global_dir", ""))
        lyt.addLayout(self._path_row(self.glob_edit))
        self.rescan_btn = QPushButton("🔄  Scan repository for new titles")
        self.rescan_btn.setToolTip(
            "Walk the whole music repository folder and read the tags of new and\n"
            "changed files, so 🌐 Whole library in the library pane and the global\n"
            "search know every title. No audio analysis; the scan runs in the\n"
            "background, its progress in the status bar.")
        self.rescan_btn.clicked.connect(self._on_rescan_clicked)
        self.rescan_btn.setEnabled(self.rescan_cb is not None)
        lyt.addWidget(self.rescan_btn)

    def _add_global_search_rows(self, settings, lyt):
        """🌐 Whether a dropped file is matched against the whole repository."""
        self.global_chk = QCheckBox(
            "🌐  Global search — match dropped files against the whole repository "
            "(default: favorites library only)")
        self.global_chk.setChecked(bool(setting(settings, "global_search")))
        lyt.addWidget(self.global_chk)

        note = QLabel(
            "Global search needs the repo's audio analyzed once (⚗ Analysis tab). "
            "Analysis only <i>reads</i> your files — it never modifies them. "
            "Results are cached, so repeat searches are fast.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#666; font-size:11px;")
        lyt.addWidget(note)

    def _add_excluded_rows(self, settings, lyt):
        """🙈 The folders whose titles stay out of both libraries."""
        lyt.addWidget(wrapped_label(
            "<b>Excluded folders</b> — titles in these folders and below stay out "
            "of the library, one folder per line:"))
        self.hidden_edit = QPlainTextEdit(
            "\n".join(parse_remap_paths(settings.get("hidden_folders"))))
        self.hidden_edit.setPlaceholderText("F:\\my music\\Party\nF:\\my music\\Hörbücher")  # i18n: data
        self.hidden_edit.setFixedHeight(66)
        self.hidden_edit.setToolTip(
            "Left out of ⭐ Favorites and 🌐 Whole library alike: not shown, not\n"
            "searched, never suggested. Nothing on disk changes, and the tags\n"
            "read so far stay cached, so a folder taken off the list is back\n"
            "after a restart.")
        hidden_row = QHBoxLayout()
        hidden_row.addWidget(self.hidden_edit, stretch=1)
        hidden_add = QPushButton("Add…")
        hidden_add.clicked.connect(lambda: self._append_folder(
            self.hidden_edit, "Hide a folder from the library"))
        hidden_col = QVBoxLayout()
        hidden_col.addWidget(hidden_add)
        hidden_col.addStretch(1)
        hidden_row.addLayout(hidden_col)
        lyt.addLayout(hidden_row)

    def _add_dblclick_rows(self, settings, lyt):
        """📂 What a double-click on a title does while planning."""
        # The keys are gui.common.DBLCLICK_ACTIONS.
        # Above its combo, like every row here: German and Russian run long.
        lyt.addWidget(wrapped_label("📂  Double-click on a title in 📚 the library:"))
        dbl_row = QHBoxLayout()
        self.dblclick_combo = QComboBox()
        self.dblclick_combo.setToolTip(
            "What a double-click on a title does in 📚 the library and the 🏆\n"
            "tournament lists.\n\n"
            "Nothing: the title stays as it is; ▶ plays it.\n"
            "Open external player: the program your system plays music with\n"
            "(on a Mac, Music) — in the decks and the dialogs too.\n"
            "Edit tags: the 🏷 Tags editor, where you choose what Save\n"
            "writes into the file and what stays in the app.\n\n"
            "Right-click still offers all of it, and in Playing mode a\n"
            "double-click always plays or cues the title.")
        for label, key in (("Nothing", "nothing"),
                           ("Open external player", "external"),
                           ("Edit tags", "tags")):
            self.dblclick_combo.addItem(label, key)
        self.dblclick_combo.setCurrentIndex(
            max(0, self.dblclick_combo.findData(setting(settings, "dblclick_action"))))
        dbl_row.addWidget(self.dblclick_combo)
        dbl_row.addStretch(1)
        lyt.addLayout(dbl_row)
        self.dblclick_note = QLabel(
            "Only for 📚 the library and the 🏆 lists while planning. In ▶ "
            "Playing mode a double-click always plays or cues the title.")
        self.dblclick_note.setWordWrap(True)
        self.dblclick_note.setStyleSheet("color:#666; font-size:11px;")
        lyt.addWidget(self.dblclick_note)
