"""Drag and drop widgets: the table that drags its rows' files out, the
drop zone for one file and for many, the dropped-files list, and the
notice for a dropped playlist that could not be read.

Split off gui.common.
"""
import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QMimeData, Qt, QUrl, Signal
from PySide6.QtGui import QDrag, QTextDocumentFragment
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from shared import ask
from shared.audio.audio_files import AUDIO_EXTS, music_browse_dir, remember_browse_dir
from shared.widgets import show_toast

log = logging.getLogger("dancesport.gui")


def unreadable_playlist(anchor: QWidget, m3u, exc) -> None:
    """A dropped playlist whose text could not be decoded without losing
    characters: it counts as empty, and the window says so instead of
    silently showing nothing from it."""
    log.warning("⚠️ Playlist not read\n"
                "file: %s\n"
                "reason: %s", m3u, exc)
    show_toast(anchor, i18n.t("⚠️  Not read — %s") % exc, 6000, error=True)


class DragTable(QTableWidget):
    """Minimal QTableWidget that drags the file paths of selected rows.

    `paths` is row-aligned; entries that are None (e.g. AI suggestions not in
    the library) are simply skipped when building the drag payload.
    Right-click a row to copy its file path to the clipboard.
    """

    def __init__(self, paths, parent=None):
        super().__init__(parent)
        self.paths = paths
        self.seek_cb = None         # fn(delta_ms): seek the shared player
        self.play_toggle_cb: Callable[[int], None] | None = None  # play/stop the given row

    def keyPressEvent(self, event):
        """Space: play/stop the current row.  Ctrl+←/→: seek ∓30 s.
        (Ctrl+arrows are intercepted here so the table's default column
        navigation doesn't swallow them.)"""
        key = event.key()
        mods = event.modifiers()
        if (key in (Qt.Key.Key_Left, Qt.Key.Key_Right)
                and (mods & Qt.KeyboardModifier.ControlModifier)
                and self.seek_cb):
            self.seek_cb(-30000 if key == Qt.Key.Key_Left else 30000)
            event.accept()
            return
        if (key == Qt.Key.Key_Space and mods == Qt.KeyboardModifier.NoModifier
                and self.play_toggle_cb):
            r = self.currentRow()
            if r >= 0:
                self.play_toggle_cb(r)
                event.accept()
                return
        super().keyPressEvent(event)

    def startDrag(self, _actions):
        rows = sorted({idx.row() for idx in self.selectedIndexes()})
        urls = [QUrl.fromLocalFile(str(self.paths[r])) for r in rows
                if 0 <= r < len(self.paths) and self.paths[r]]
        if not urls:
            return
        mime = QMimeData()
        mime.setUrls(urls)
        mime.setText("\n".join(u.toLocalFile() for u in urls))
        drag = QDrag(self)
        drag.setMimeData(mime)
        # No Move: the shell would take the MP3 out of the library.
        drag.exec(Qt.DropAction.CopyAction | Qt.DropAction.LinkAction,
                  Qt.DropAction.CopyAction)

    def contextMenuEvent(self, event):
        row = self.rowAt(event.pos().y())
        path = (self.paths[row]
                if 0 <= row < len(self.paths) and self.paths[row] else None)
        # The full hover tooltip is stored on the row's items — recover it (as plain
        # text) so its content can be copied; tooltips themselves can't be selected.
        it = self.item(row, 3) if row >= 0 else None
        details = (QTextDocumentFragment.fromHtml(it.toolTip()).toPlainText()
                   if it is not None and it.toolTip() else "")
        menu = QMenu(self)
        copy_act = menu.addAction("📋  Copy file path")
        if path is None:
            copy_act.setEnabled(False)
            copy_act.setText("📋  Copy file path (not in your library)")
        details_act = menu.addAction("📝  Copy details")
        details_act.setEnabled(bool(details))
        chosen = menu.exec(event.globalPos())
        if chosen is copy_act and path is not None:
            QApplication.clipboard().setText(str(path))
            show_toast(self, "📋  Path copied to clipboard")
        elif chosen is details_act and details:
            QApplication.clipboard().setText(details)
            show_toast(self, "📝  Details copied to clipboard")


class DropZone(QFrame):
    """A drop target: drop a single audio file to find similar library tracks."""
    fileDropped = Signal(str)

    def __init__(self, parent=None,
                 text="🎵  Drop a music file here, or click to browse,\nto find similar tracks"):
        super().__init__(parent)
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(52)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Drop an audio file here, or click to browse")
        self.base = ("#DropZone { border:2px dashed #9aa6c0; border-radius:6px;"
                      " background:#f3f6fc; }")
        self.hot = ("#DropZone { border:2px dashed #4a82d2; border-radius:6px;"
                     " background:#e3ecfb; }")
        self.setStyleSheet(self.base)
        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(6, 4, 6, 4)
        self.lbl = QLabel(text)
        self.lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl.setStyleSheet("color:#556; font-size:11px; border:0; background:transparent;")
        lyt.addWidget(self.lbl)

    @staticmethod
    def _is_audio(url) -> bool:
        return url.isLocalFile() and url.toLocalFile().lower().endswith(AUDIO_EXTS)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and any(self._is_audio(u) for u in e.mimeData().urls()):
            e.acceptProposedAction()
            self.setStyleSheet(self.hot)
        else:
            e.ignore()

    def dragLeaveEvent(self, e):
        self.setStyleSheet(self.base)

    def dropEvent(self, e):
        self.setStyleSheet(self.base)
        for u in e.mimeData().urls():
            if self._is_audio(u):
                e.acceptProposedAction()
                self.fileDropped.emit(u.toLocalFile())
                return
        e.ignore()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._browse()
        super().mousePressEvent(e)

    def _browse(self):
        path = pick_audio_file(self)
        if path:
            self.fileDropped.emit(path)


def pick_audio_file(parent: QWidget) -> str:
    """One music file from a file dialog in the last browsed folder, or ""."""
    exts = " ".join(f"*{x}" for x in AUDIO_EXTS)
    path = ask.open_file(
        parent, "Select a music file", music_browse_dir(),
        f"Audio files ({exts});;All files (*)",
    )
    if path:
        remember_browse_dir(path)
    return path


class PathListWidget(QListWidget):
    """A list whose items can be dragged OUT as file URLs (the full path is held in
    each item's tooltip), so a dropped title can be dragged on into another zone — e.g.
    promoting one of the listed playlists into the reference-base field. Dragging an
    item to a target inside the app removes it from this list, reported via
    `draggedOut`; the file itself is only ever offered for Copy|Link."""
    draggedOut = Signal(list)   # full paths of the items dragged out

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        # Files the running drag brought back to the list they came from.
        self.given_back: set[str] = set()

    def startDrag(self, supportedActions):
        paths = [it.toolTip() for it in self.selectedItems() if it.toolTip()]
        if not paths:
            return
        md = QMimeData()
        md.setUrls([QUrl.fromLocalFile(p) for p in paths])
        drag = QDrag(self)
        drag.setMimeData(md)
        self.given_back.clear()
        # No Move: the shell would take the real file (like LibTable: Copy|Link).
        result = drag.exec(Qt.DropAction.CopyAction | Qt.DropAction.LinkAction,
                           Qt.DropAction.CopyAction)
        # The title leaves this list only when it was dropped on a target inside the
        # app (the reference field) — not on Esc, on nothing, or in the Explorer.
        # Nor when it came straight back, over this list or its own drop zone.
        gone = [p for p in paths if p not in self.given_back]
        if gone and result != Qt.DropAction.IgnoreAction and drag.target() is not None:
            self.draggedOut.emit(gone)


class DroppedFilesList(QWidget):
    """A visible list of the files added so far, with ➕ Add… / ➖ Remove selected /
    🗑 Clear controls. Lets the user review what was dropped and curate it (add from
    other folders, drop the wrong ones) before running. Emits `changed` on every edit."""
    changed = Signal()

    def __init__(self, parent=None, clear_hook=None):
        super().__init__(parent)
        self._paths: list[str] = []
        self.clear_hook = clear_hook   # extra reset run by 🗑 Clear (e.g. wipe the ref)
        # Accept drops on the whole widget; the inner list keeps external drops
        # disabled (DragOnly) so the events fall through to here.
        self.setAcceptDrops(True)
        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(0, 0, 0, 0)
        self.list = PathListWidget()
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.list.setMaximumHeight(90)
        self.list.setToolTip("Drag .m3u playlists or audio files here; "
                              "drag a title out (e.g. to the reference field) to remove it")
        self.list.draggedOut.connect(self._remove_paths)
        lyt.addWidget(self.list)
        bar = QHBoxLayout()
        add = QPushButton("➕  Add files…")
        add.clicked.connect(self._browse)
        rem = QPushButton("➖  Remove selected")
        rem.clicked.connect(self._remove_selected)
        clr = QPushButton("🗑  Clear")
        clr.clicked.connect(self.clear)
        bar.addWidget(add)
        bar.addWidget(rem)
        bar.addStretch(1)
        bar.addWidget(clr)
        lyt.addLayout(bar)

    def paths(self) -> list[str]:
        return list(self._paths)

    def add_paths(self, paths: list):
        have = set(self._paths)
        added = False
        for p in paths:
            p = str(p)
            self.list.given_back.add(p)
            if p not in have:
                self._paths.append(p)
                have.add(p)
                added = True
        if added:
            self._rebuild()
            self.changed.emit()

    def clear(self):
        had = bool(self._paths)
        if had:
            self._paths = []
            self._rebuild()
        # Run the extra reset even when the list was already empty (so 🗑 Clear still
        # wipes a set reference base), then signal the change once.
        if self.clear_hook is not None:
            self.clear_hook()
        if had:
            self.changed.emit()

    def _remove_paths(self, paths: list):
        drop = set(paths)
        kept = [p for p in self._paths if p not in drop]
        if len(kept) != len(self._paths):
            self._paths = kept
            self._rebuild()
            self.changed.emit()

    def _remove_selected(self):
        rows = sorted((self.list.row(i) for i in self.list.selectedItems()),
                      reverse=True)
        if not rows:
            return
        for r in rows:
            del self._paths[r]
        self._rebuild()
        self.changed.emit()

    def _rebuild(self):
        self.list.clear()
        for p in self._paths:
            it = QListWidgetItem(f"  {Path(p).name}")
            it.setToolTip(str(p))
            self.list.addItem(it)

    def _browse(self):
        audio = " ".join(f"*{x}" for x in AUDIO_EXTS)
        paths = ask.open_files(
            self, "Add playlists or music files", music_browse_dir(),
            f"Playlists & audio (*.m3u *.m3u8 {audio});;All files (*)")
        if paths:
            remember_browse_dir(paths[0])
            self.add_paths(paths)

    def _accepts(self, url) -> bool:
        """Whether a dragged-in file may join the list: playlists and audio."""
        return MultiFileDropZone.is_droppable(url)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and any(self._accepts(u) for u in e.mimeData().urls()):
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        e.acceptProposedAction()

    def dropEvent(self, e):
        files = [u.toLocalFile() for u in e.mimeData().urls() if self._accepts(u)]
        if files:
            e.acceptProposedAction()
            self.add_paths(files)
        else:
            e.ignore()


class MultiFileDropZone(QFrame):
    """A drop target that accepts SEVERAL files at once — .m3u/.m3u8 playlists and/or
    plain audio files (and click-to-browse, multi-select). Emits the dropped local
    file paths as a list."""
    filesDropped = Signal(list)
    DROP_EXTS = PLAYLIST_SUFFIXES + AUDIO_EXTS

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(60)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Drop .m3u playlists or audio files here, or click to browse")
        self.base = ("#DropZone { border:2px dashed #9aa6c0; border-radius:6px;"
                      " background:#f3f6fc; }")
        self.hot = ("#DropZone { border:2px dashed #4a82d2; border-radius:6px;"
                     " background:#e3ecfb; }")
        self.setStyleSheet(self.base)
        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(6, 6, 6, 6)
        lbl = QLabel("📂  Drop .m3u playlists (or audio files) here, or click to browse")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("color:#556; font-size:11px; border:0; background:transparent;")
        lyt.addWidget(lbl)

    @classmethod
    def is_droppable(cls, url) -> bool:
        return url.isLocalFile() and url.toLocalFile().lower().endswith(cls.DROP_EXTS)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and any(self.is_droppable(u) for u in e.mimeData().urls()):
            e.acceptProposedAction()
            self.setStyleSheet(self.hot)
        else:
            e.ignore()

    def dragLeaveEvent(self, e):
        self.setStyleSheet(self.base)

    def dropEvent(self, e):
        self.setStyleSheet(self.base)
        files = [u.toLocalFile() for u in e.mimeData().urls() if self.is_droppable(u)]
        if files:
            e.acceptProposedAction()
            self.filesDropped.emit(files)
        else:
            e.ignore()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            audio = " ".join(f"*{x}" for x in AUDIO_EXTS)
            paths = ask.open_files(
                self, "Select playlists or music files", music_browse_dir(),
                f"Playlists & audio (*.m3u *.m3u8 {audio});;All files (*)",
            )
            if paths:
                remember_browse_dir(paths[0])
                self.filesDropped.emit(paths)
        super().mousePressEvent(e)
