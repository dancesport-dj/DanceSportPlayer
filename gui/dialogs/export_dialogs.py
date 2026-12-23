"""The export dialogs: what the print button exports, the USB venue bundle and the M3U drop."""
from pathlib import Path

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
)

from gui.drop_widgets import DroppedFilesList, MultiFileDropZone
from planner import i18n
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from shared import ask


class PrintExportDialog(QDialog):
    """🖨 choose what the print button exports: the focused deck, every open deck,
    or a set of .m3u/audio files dragged in (like the Check-duplicates drop tab).
    `mode()` → 'focused' | 'all' | 'dropped'; `dropped_paths()` → list[Path]."""

    def __init__(self, parent=None, deck_count: int = 1):
        super().__init__(parent)
        self.setWindowTitle("Print / Export")
        self.setMinimumWidth(420)
        self.dropped: list[Path] = []
        lyt = QVBoxLayout(self)

        self.grp = QButtonGroup(self)
        self.rb_focused = QRadioButton("Focused playlist (current deck)")
        self.rb_all = QRadioButton((i18n.t("All open playlists (%d deck)") if deck_count == 1
                                     else i18n.t("All open playlists (%d decks)")) % deck_count)
        self.rb_dropped = QRadioButton("Drag in playlists / files…")
        for rb in (self.rb_focused, self.rb_all, self.rb_dropped):
            self.grp.addButton(rb)
            lyt.addWidget(rb)
        self.rb_focused.setChecked(True)
        if deck_count <= 1:
            self.rb_all.setEnabled(False)

        self.drop_zone = MultiFileDropZone()
        self.drop_zone.filesDropped.connect(self._on_dropped)
        lyt.addWidget(self.drop_zone)
        self.drop_lbl = QLabel("No files added yet.")
        self.drop_lbl.setStyleSheet("color:#556; font-size:11px;")
        lyt.addWidget(self.drop_lbl)

        self.grp.buttonToggled.connect(self._sync_drop_enabled)
        self._sync_drop_enabled()

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.ok = btns.addButton("🖨  Export PDF",
                                  QDialogButtonBox.ButtonRole.AcceptRole)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lyt.addWidget(btns)

    def _sync_drop_enabled(self, *_):
        on = self.rb_dropped.isChecked()
        self.drop_zone.setEnabled(on)
        self.drop_lbl.setEnabled(on)

    def _on_dropped(self, paths: list):
        have = set(self.dropped)
        for p in paths:
            pp = Path(p)
            if pp not in have:
                self.dropped.append(pp)
                have.add(pp)
        if not self.rb_dropped.isChecked():
            self.rb_dropped.setChecked(True)
        n = len(self.dropped)
        self.drop_lbl.setText((i18n.t("%d file added.") if n == 1
                                else i18n.t("%d files added.")) % n)

    def mode(self) -> str:
        if self.rb_all.isChecked():
            return "all"
        if self.rb_dropped.isChecked():
            return "dropped"
        return "focused"

    def dropped_paths(self) -> list[Path]:
        return list(self.dropped)

class _M3uOnlyDropZone(MultiFileDropZone):
    """A drop zone accepting only .m3u/.m3u8 playlists — a venue folder can only
    be built from a playlist file, not from single tracks."""
    DROP_EXTS = PLAYLIST_SUFFIXES

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setToolTip("Drop saved .m3u playlists here, or click to browse")
        lbl = self.findChild(QLabel)
        if lbl is not None:
            lbl.setText("📂  Drop saved .m3u playlists here, or click to browse")

    def mousePressEvent(self, e):
        # Bypass _MultiFileDropZone's browse (it offers audio files too).
        if e.button() == Qt.MouseButton.LeftButton:
            paths = ask.open_files(
                self, "Select playlists", str(dialogs.default_save_dir()),
                "M3U playlists (*.m3u *.m3u8);;All files (*)",
            )
            if paths:
                self.filesDropped.emit(paths)
        QFrame.mousePressEvent(self, e)

class _M3uDroppedList(DroppedFilesList):
    """The reviewable list under the USB-export drop zone — what was added so
    far, with ➕ / ➖ / 🗑 curation — restricted to .m3u/.m3u8 (a bundle folder
    can only be built from a playlist file)."""

    def _browse(self):
        paths = ask.open_files(
            self, "Select playlists", str(dialogs.default_save_dir()),
            "M3U playlists (*.m3u *.m3u8);;All files (*)",
        )
        if paths:
            self.add_paths(paths)

    def _accepts(self, url) -> bool:
        return _M3uOnlyDropZone.is_droppable(url)

class UsbExportDialog(QDialog):
    """🧳 choose what goes into the USB venue bundle, any combination of: the open
    playlist decks, the 📅 tournament day, the party list, the ⭐ wishlists and
    saved .m3u files dragged in (like the Check-duplicates drop tab). Or, instead
    of a bundle, the 📦 venue pack (the one ⚙ Settings exports too): a button of
    its own, since it combines with nothing.
    `include_decks()`, `include_day()`, `include_party()`, `include_wishlists()`,
    `venue_pack()` → bool; `dropped_paths()` → list[Path].
    `deck_names` / `wish_names` (only the ones with titles): each gets a tick of
    its own under its box; `deck_picks()` / `wish_picks()` → the ticked positions."""

    def __init__(self, parent=None, n_decks: int = 0, n_day: int = 0,
                 day_selected: bool = False, n_wish: int = 0, n_party: int = 0,
                 deck_names=(), wish_names=()):
        super().__init__(parent)
        self.setWindowTitle("🧳 USB export")
        self.setMinimumWidth(440)
        self._venue_pack = False
        lyt = QVBoxLayout(self)
        lyt.addWidget(QLabel("What should be exported?"))

        self.cb_decks = QCheckBox((i18n.t("All open playlists (%d deck)") if n_decks == 1
                                    else i18n.t("All open playlists (%d decks)")) % n_decks)
        self.cb_day = QCheckBox((i18n.t("📅 Tournament day (%d playlist)") if n_day == 1
                                  else i18n.t("📅 Tournament day (%d playlists)")) % n_day)
        self.cb_party = QCheckBox((i18n.t("🎉 Practice / party list (%d title)") if n_party == 1
                                    else i18n.t("🎉 Practice / party list (%d titles)")) % n_party)
        self.cb_wish = QCheckBox(i18n.t("⭐ Include wishlists (%d)") % n_wish)
        self.cb_wish.setToolTip(
            "Each ⭐ wishlist with titles in it gets its own numbered\n"
            "folder in the bundle, beside the playlists.")
        self.cb_dropped = QCheckBox("Saved playlists dragged in (.m3u)…")
        boxes = ((self.cb_decks, n_decks), (self.cb_day, n_day),
                 (self.cb_party, n_party), (self.cb_wish, n_wish),
                 (self.cb_dropped, 1))
        self.deck_ticks = []
        self.wish_ticks = []
        for box, count in boxes:
            box.setEnabled(count > 0)
            lyt.addWidget(box)
            for names, ticks, owner in ((deck_names, self.deck_ticks, self.cb_decks),
                                        (wish_names, self.wish_ticks, self.cb_wish)):
                if box is owner and len(names) > 1:
                    for name in names:
                        tick = QCheckBox(name.replace("&", "&&"))   # not a mnemonic
                        tick.setChecked(True)
                        tick.setStyleSheet("margin-left:24px;")
                        tick.toggled.connect(self._sync_state)
                        owner.toggled.connect(tick.setEnabled)
                        tick.setEnabled(owner.isChecked())
                        lyt.addWidget(tick)
                        ticks.append(tick)
        # What the export took before there were boxes; the party list and the
        # wishlists are asked for, unless the party list is all there is.
        if day_selected and n_day:
            self.cb_day.setChecked(True)
        elif n_decks or n_day:
            self.cb_decks.setChecked(n_decks > 0)
            self.cb_day.setChecked(n_day > 0)
        elif n_party:
            self.cb_party.setChecked(True)
        else:
            self.cb_dropped.setChecked(True)

        self.drop_zone = _M3uOnlyDropZone()
        self.drop_zone.filesDropped.connect(self._on_dropped)
        lyt.addWidget(self.drop_zone)
        self.files = _M3uDroppedList()
        self.files.changed.connect(self._on_files_changed)
        lyt.addWidget(self.files)

        # A plain row, not a QDialogButtonBox: in the Windows style that box sits
        # 6 px in from the left, off the edge of the Add files row above it.
        btns = QHBoxLayout()
        self.ok = QPushButton("🧳  Export")
        self.ok.setDefault(True)
        self.venue = QPushButton("📦 Venue pack: this desk for another PC…")
        cancel = QPushButton("Cancel")
        self.venue.setToolTip(
            "One file with the settings, every deck and wishlist and the\n"
            "cartwall, the music they use if you want: the same as\n"
            "⚙ Settings → 📦 Venue pack → Export venue pack….")
        self.venue.clicked.connect(self._accept_venue_pack)
        self.ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        for button in (self.ok, self.venue):
            btns.addWidget(button)
        btns.addStretch(1)
        btns.addWidget(cancel)
        lyt.addLayout(btns)
        for box, _count in boxes:
            box.toggled.connect(self._sync_state)
        self._sync_state()

    def _sync_state(self, *_):
        self.ok.setEnabled(self.include_decks() or self.include_day()
                            or self.include_party() or self.include_wishlists()
                            or bool(self.dropped_paths()))

    def _on_dropped(self, paths: list):
        self.files.add_paths(paths)

    def _on_files_changed(self):
        # Touching the list means the user wants the dropped files along.
        if self.files.paths():
            self.cb_dropped.setChecked(True)
        self._sync_state()

    def _accept_venue_pack(self):
        self._venue_pack = True
        self.accept()

    def venue_pack(self) -> bool:
        return self._venue_pack

    def include_decks(self) -> bool:
        return self.cb_decks.isChecked() and self._any(self.deck_ticks)

    @staticmethod
    def _any(ticks) -> bool:
        return not ticks or any(t.isChecked() for t in ticks)

    def deck_picks(self) -> list[int]:
        """Positions of the ticked playlists; all when there is no list of them."""
        return [i for i, t in enumerate(self.deck_ticks) if t.isChecked()]

    def wish_picks(self) -> list[int]:
        return [i for i, t in enumerate(self.wish_ticks) if t.isChecked()]

    def include_day(self) -> bool:
        return self.cb_day.isChecked()

    def include_party(self) -> bool:
        return self.cb_party.isChecked()

    def include_wishlists(self) -> bool:
        return self.cb_wish.isChecked() and self._any(self.wish_ticks)

    def dropped_paths(self) -> list[Path]:
        if not self.cb_dropped.isChecked():
            return []
        return [Path(p) for p in self.files.paths()]

class UsbBundleFolderDialog(QDialog):
    """🧳 the folder the USB bundle goes into, inside the picked `root`, named
    after the tournament (`guess` filled in). `at_top`: `root` is a drive's
    top level, so a folder is always made; otherwise writing straight into
    `root` is offered too. `name()` → the typed name; `into_root()` → bool."""

    def __init__(self, parent, root: Path, guess: str, at_top: bool):
        super().__init__(parent)
        self.setWindowTitle("🧳 USB export")
        self.setMinimumWidth(440)
        self._into_root = False
        lyt = QVBoxLayout(self)
        lyt.addWidget(QLabel(
            (i18n.t("Name the folder for the bundle on “%s”:") if at_top
             else i18n.t("Make a folder named after the tournament in “%s”?"))
            % root))
        self.edit = QLineEdit(guess)
        self.edit.selectAll()
        lyt.addWidget(self.edit)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self._create = btns.addButton("📁  Create folder",
                                      QDialogButtonBox.ButtonRole.AcceptRole)
        self.into = None
        if not at_top:
            self.into = btns.addButton(
                i18n.t("Straight into “%s”") % (root.name or root),
                QDialogButtonBox.ButtonRole.ActionRole)
            self.into.clicked.connect(self._accept_into_root)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lyt.addWidget(btns)
        # Only once the box is in the dialog: set before, the dialog never
        # learns of it and Enter in the name went to Cancel.
        self._create.setDefault(True)
        self.edit.textChanged.connect(
            lambda text: self._create.setEnabled(bool(text.strip())))

    def _accept_into_root(self):
        self._into_root = True
        self.accept()

    def name(self) -> str:
        return self.edit.text().strip()

    def into_root(self) -> bool:
        return self._into_root

class M3uDropDialog(QDialog):
    """A QDialog that accepts a dropped .m3u/.m3u8 file anywhere on it, emitting its
    path via m3uDropped — so e.g. the Eintanzen dialog can be filled by dragging a
    playlist onto it instead of clicking Browse…."""
    m3uDropped = Signal(str)
    # Set by the 🤸 dialog (gui/dialogs/warmup_dialog.py) that builds it.
    library_entries: list
    rb_folders: QRadioButton
    folders_chosen: list

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)

    @staticmethod
    def _m3u_of(e) -> str | None:
        md = e.mimeData()
        if md.hasUrls():
            for u in md.urls():
                if u.isLocalFile() and u.toLocalFile().lower().endswith(PLAYLIST_SUFFIXES):
                    return u.toLocalFile()
        return None

    def dragEnterEvent(self, e):
        if self._m3u_of(e):
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        if self._m3u_of(e):
            e.acceptProposedAction()
        else:
            e.ignore()

    def dropEvent(self, e):
        path = self._m3u_of(e)
        if path:
            e.acceptProposedAction()
            self.m3uDropped.emit(path)
        else:
            e.ignore()


class SaveAllDialog(QDialog):
    """💾 Save all: which lists, and where. "save all playlist should ask if we
    want a specific folder (last remembered one like for single export) or if
    it should be under root path like current", and "a list where we can
    select what we want to export" (Marcel, 2026-12-04).

    `names`: one tick each, all ticked. Where: the playlist folder `root`, as
    before, or a folder of your own, filled in with `last_dir`.
    `picks()` → the ticked positions; `folder()` → the own folder, or None for
    the playlist folder."""

    def __init__(self, parent, names: list[str], root: Path, last_dir: str):
        super().__init__(parent)
        self.setWindowTitle("💾 Save all playlists")
        self.setMinimumWidth(440)
        lyt = QVBoxLayout(self)
        lyt.addWidget(QLabel("What should be saved?"))
        self.ticks = []
        for name in names:
            tick = QCheckBox(name.replace("&", "&&"))   # not a mnemonic
            tick.setChecked(True)
            tick.toggled.connect(self._sync_state)
            lyt.addWidget(tick)
            self.ticks.append(tick)

        lyt.addWidget(QLabel("Where?"))
        self.rb_root = QRadioButton(i18n.t("The playlist folder: %s") % root)
        self.rb_own = QRadioButton("A folder of your own:")
        self.rb_root.setChecked(True)
        where = QButtonGroup(self)
        where.addButton(self.rb_root)
        where.addButton(self.rb_own)
        lyt.addWidget(self.rb_root)
        lyt.addWidget(self.rb_own)
        row = QHBoxLayout()
        row.setContentsMargins(24, 0, 0, 0)
        self.own_dir = QLineEdit(last_dir)
        self.own_dir.setReadOnly(True)
        choose = QPushButton("📂  Choose…")
        choose.clicked.connect(self._choose_folder)
        row.addWidget(self.own_dir, 1)
        row.addWidget(choose)
        lyt.addLayout(row)

        btns = QHBoxLayout()
        self.ok = QPushButton("💾  Save")
        self.ok.setDefault(True)
        cancel = QPushButton("Cancel")
        self.ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        btns.addWidget(self.ok)
        btns.addStretch(1)
        btns.addWidget(cancel)
        lyt.addLayout(btns)
        self.rb_own.toggled.connect(self._sync_state)
        self._sync_state()

    def _choose_folder(self):
        chosen = ask.pick_folder(self, "Save all playlists into", self.own_dir.text())
        if chosen:
            self.own_dir.setText(str(chosen))
            self.rb_own.setChecked(True)

    def _sync_state(self, *_):
        self.ok.setEnabled(bool(self.picks())
                           and (self.rb_root.isChecked() or bool(self.own_dir.text())))

    def picks(self) -> list[int]:
        return [i for i, t in enumerate(self.ticks) if t.isChecked()]

    def folder(self) -> Path | None:
        return Path(self.own_dir.text()) if self.rb_own.isChecked() else None


# Imported last: gui.dialogs imports this module's code back, and the code
# above reads its names only when it runs, so either module can be imported first.
from gui import dialogs  # noqa: E402
