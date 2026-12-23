"""🏆 The tournament pane's parts: the folder tree, a playlist's slot tile and
the board the tiles sit on.

Split off gui/tournament_tree.py, which keeps the pane (TournamentTree) and
the tree's model.
"""
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QMimeData, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDrag, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFrame,
    QLabel,
    QScrollArea,
    QTreeWidget,
    QVBoxLayout,
    QWidget,
)

from planner.music.parsing import AUDIO_EXTS
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from shared.plain_text import plain_tip
from shared.widgets import FlowLayout

# Where a tree item sits in the node list, as "0/2/1". NOT the node dict
# itself: PySide6 marshals a dict through QVariant as a C++ QVariantMap and
# hands back a COPY, so edits would never reach the model and `is` comparisons
# would all miss. An index path is a string, which survives the round trip.
ROLE_KEY = Qt.ItemDataRole.UserRole
# A drag that starts in the tree carries this, so the tree knows it is its own
# rows coming back (and moves them) instead of .m3u files from outside (and
# files them). The second one is only there so Qt draws its drop line.
NODES_MIME = "application/x-danceplaylist-tourney-nodes"
QT_ITEMS_MIME = "application/x-qabstractitemmodeldatalist"
# One slot. Wide enough for "Turnier 3 Sen I S" and two rows of them fit the
# strip the pane gets at the bottom of the window.
SLOT_W, SLOT_H = 200, 62
# Section tints, by which dances a playlist turns out to hold.
SLOT_TINTS = {"Standard": "#3b6ea5", "Latin": "#b5533c", "": "#9aa3ad"}


class TourneyTree(QTreeWidget):
    """The tree itself: .m3u files dropped in from Explorer become leaves,
    and a leaf dragged out is that .m3u file — so it lands on a deck exactly
    as it would coming from Explorer."""

    filesDropped = Signal(object, object)   # (target item | None, [Path, …])
    # Rows dragged within the tree: ([node, …], node dropped at | None, where) with
    # where one of "before" | "after" | "into" | "first" | "end". Nodes, not keys:
    # an index path goes stale the moment the tree is rebuilt.
    nodesMoved = Signal(object, object, str)

    node_of: Callable[[object], dict | None] | None = None  # set by TournamentTree: item key → node dict
    # set by TournamentTree: Ctrl+A → True when it marked something else instead
    select_all_cb: Callable[[], bool] | None = None

    def __init__(self, parent=None):
        super().__init__(parent)
        self.dragged: list[dict] | None = None   # the nodes of the drag now under way
        self.spot: tuple | None = None            # (target node | None, where) it would drop at
        self.takes_files = False                  # the files dragged over it hold a playlist

    def keyPressEvent(self, event):
        if (event.matches(QKeySequence.StandardKey.SelectAll)
                and self.select_all_cb is not None and self.select_all_cb()):
            return
        super().keyPressEvent(event)

    @staticmethod
    def _m3u_urls(mime) -> list[Path]:
        """The dropped .m3u files AND folders — a whole competition folder
        dropped in is the fastest way to get a weekend into the tree, and the
        folder itself says how it is organised. Asks the disk for what neither
        a playlist's nor a track's name gives away."""
        out = []
        for u in mime.urls():
            if not u.isLocalFile():
                continue
            p = Path(u.toLocalFile())
            name = p.name.lower()
            if name.endswith(PLAYLIST_SUFFIXES) or (
                    not name.endswith(AUDIO_EXTS) and p.is_dir()):
                out.append(p)
        return out

    def _own_drag(self, mime) -> bool:
        return self.dragged is not None and mime.hasFormat(NODES_MIME)

    @staticmethod
    def contains(root: dict, node: dict) -> bool:
        """`node` is `root` or lies anywhere below it (by identity)."""
        return root is node or any(TourneyTree.contains(c, node)
                                   for c in root.get("children") or [])

    def _spot_at(self, pos) -> tuple | None:
        """Where a drop at `pos` would put the dragged rows: (target node |
        None, where), None when that is not allowed. The row's top and bottom
        edges mean beside it, its middle means into it — the same split Qt draws
        its drop line by."""
        item = self.itemAt(pos)
        if item is None:
            return (None, "end")
        node = self.node_of(item.data(0, ROLE_KEY)) if self.node_of else None
        if node is None or any(self.contains(d, node) for d in self.dragged or ()):
            return None   # a folder cannot go into itself or what it holds
        rect = self.visualItemRect(item)
        margin = max(2, min(12, round(rect.height() / 5.5)))
        folder = not node.get("m3u")
        if pos.y() - rect.top() < margin:
            return (node, "before")
        if rect.bottom() - pos.y() < margin or (not folder and pos.y() > rect.center().y()):
            # the line under an open folder sits above its first child
            if folder and item.isExpanded() and item.childCount():
                return (node, "first")
            return (node, "after")
        if not folder:
            return (node, "before")
        return (node, "into")

    def dragEnterEvent(self, event):
        if self._own_drag(event.mimeData()):
            super().dragEnterEvent(event)   # Qt's drag state: drop line, auto-scroll
            event.acceptProposedAction()
            return
        # Once per drag: thousands of titles cost seconds at every mouse move.
        self.takes_files = bool(self._m3u_urls(event.mimeData()))
        if self.takes_files:
            event.acceptProposedAction()
            return
        event.ignore()

    def dragMoveEvent(self, event):
        if self._own_drag(event.mimeData()):
            super().dragMoveEvent(event)
            self.spot = self._spot_at(event.position().toPoint())
            if self.spot is None:
                event.ignore()
            else:
                event.acceptProposedAction()
            return
        if self.takes_files:
            event.acceptProposedAction()
            return
        event.ignore()

    def dropEvent(self, event):
        if self._own_drag(event.mimeData()):
            spot, nodes = self.spot, list(self.dragged or ())
            self.spot = None
            self.setState(QAbstractItemView.State.NoState)   # Qt's own drop would re-file the rows itself
            self.viewport().update()
            if spot is None:
                event.ignore()
                return
            event.acceptProposedAction()
            QTimer.singleShot(0, lambda: self.nodesMoved.emit(nodes, *spot))
            return
        paths = self._m3u_urls(event.mimeData())
        if not paths:
            event.ignore()
            return
        event.acceptProposedAction()
        # Handled on the next tick: reading a dropped folder walks everything
        # under it and puts a progress dialog up, and neither belongs inside the
        # drag gesture — Explorer stays frozen until this handler returns.
        item = self.itemAt(event.position().toPoint())
        QTimer.singleShot(0, lambda: self.filesDropped.emit(item, paths))

    def startDrag(self, _actions):
        """Grab the marked rows. The playlists among them leave as files too (a
        deck takes those); every row, folders included, can be dropped back on
        the tree to rearrange it — resolved to nodes HERE, since the tree may be
        rebuilt before the drop is handled."""
        if self.node_of is None:
            return
        paths = []
        keys = []
        for item in self.selectedItems():
            key = item.data(0, ROLE_KEY) or ""
            node = self.node_of(key) or {}
            if node.get("m3u"):
                paths.append(str(node["m3u"]))
            if key:
                keys.append(key)
        # a marked folder takes its marked rows along: they move once, in tree order
        keys = [k for k in keys if not any(k.startswith(o + "/") for o in keys)]
        keys.sort(key=lambda k: [int(p) for p in k.split("/")])
        nodes = [n for n in (self.node_of(k) for k in keys) if n is not None]
        if not nodes:
            return
        mime = QMimeData()
        if paths:
            mime.setUrls([QUrl.fromLocalFile(p) for p in paths])
            mime.setText("\n".join(paths))
        mime.setData(NODES_MIME, b"1")
        mime.setData(QT_ITEMS_MIME, b"")
        self.dragged = nodes
        try:
            drag = QDrag(self)
            drag.setMimeData(mime)
            drag.exec(Qt.DropAction.CopyAction | Qt.DropAction.LinkAction,
                      Qt.DropAction.CopyAction)
        finally:
            self.dragged = None
            self.spot = None


class _SlotTile(QFrame):
    """One playlist as a thing to grab.

    It is a drag source first and a label second: what the operator does with a
    tournament at the desk is pull it onto a deck, and that gesture has to work
    from anywhere on the tile. So the press is remembered and the drag starts
    only past the system's drag distance — otherwise a click that wandered two
    pixels would be a drag and the tile could never simply be selected.
    """

    picked = Signal(str)        # key — this tile is now the selected one
    released = Signal(str)      # key — a click that did not become a drag
    activated = Signal(str)     # key — load it (double-click)
    menuRequested = Signal(str, object)   # key, global pos

    def __init__(self, key: str, meta: dict, parent=None):
        super().__init__(parent)
        self.key = key
        self.m3u = meta["m3u"]
        self._missing = meta["missing"]
        self._style = meta["style"]
        self.press = None
        self.selected = False
        # What a drag from here carries — set by the board, so a tile among
        # several marked ones takes them all along.
        self.drag_paths = lambda: [self.m3u]
        self.setObjectName("slot")
        self.setFixedSize(SLOT_W, SLOT_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(
            lambda pos: self.menuRequested.emit(self.key,
                                                self.mapToGlobal(pos)))

        box = QVBoxLayout(self)
        box.setContentsMargins(7, 4, 7, 4)
        box.setSpacing(0)
        self.name_lbl = QLabel()
        self.name_lbl.setStyleSheet("font-weight:600; font-size:11px;")
        self.sub_lbl = QLabel(meta["subtitle"])
        self.sub_lbl.setStyleSheet("color:#6b7480; font-size:10px;")
        # How far the tournament runs. Its own line and a shade darker than the
        # song count: which rounds are in the file is what says whether this is
        # the whole event or one round of it.
        self.round_lbl = QLabel()
        self.round_lbl.setStyleSheet("color:#4c5563; font-size:10px;")
        for lbl in (self.name_lbl, self.sub_lbl, self.round_lbl):
            lbl.setTextFormat(Qt.TextFormat.PlainText)    # names come from files
            box.addWidget(lbl)
        # Elided by hand: a QLabel would just clip, and the tail of "Turnier 3
        # Sen I S" is the half that says which tournament it is.
        self.name_lbl.setText(self.name_lbl.fontMetrics().elidedText(
            meta["name"], Qt.TextElideMode.ElideRight, SLOT_W - 20))
        self.round_lbl.setText(self.round_lbl.fontMetrics().elidedText(
            meta.get("rounds", ""), Qt.TextElideMode.ElideRight, SLOT_W - 20))
        self.setToolTip(plain_tip(meta["tip"]))    # titles come from the playlist
        self._paint()

    def _paint(self):
        """The tile's own look. Written as a stylesheet rather than painted so
        the hover state comes for free — a slot has to answer the mouse, or
        nobody believes it can be picked up."""
        tint = "#e08a2e" if self._missing else SLOT_TINTS[self._style]
        bg = "#fff5e6" if self._missing else ("#eaf1fb" if self.selected
                                              else "#ffffff")
        self.setStyleSheet(
            f"QFrame#slot {{ background:{bg}; border:1px solid "
            f"{'#7aa0d0' if self.selected else '#d3dae3'}; "
            f"border-left:4px solid {tint}; border-radius:6px; }}"
            f"QFrame#slot:hover {{ background:#f2f7ff; border-color:#7aa0d0; "
            f"border-left:4px solid {tint}; }}")

    def set_selected(self, on: bool):
        if on != self.selected:
            self.selected = on
            self._paint()

    # ── the grab ──

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.press = event.position().toPoint()
            self.picked.emit(self.key)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.press is None:
            return
        if ((event.position().toPoint() - self.press).manhattanLength()
                < QApplication.startDragDistance()):
            return
        self.press = None
        paths = self.drag_paths()
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(p) for p in paths])
        mime.setText("\n".join(paths))
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.setPixmap(self.grab())   # the tile itself rides the cursor
        drag.exec(Qt.DropAction.CopyAction | Qt.DropAction.LinkAction,
                  Qt.DropAction.CopyAction)

    def mouseReleaseEvent(self, event):
        if self.press is not None:
            self.released.emit(self.key)
        self.press = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.activated.emit(self.key)


class SlotBoard(QScrollArea):
    """The tiles of one folder, wrapped across whatever width there is."""

    picked = Signal(str)
    activated = Signal(str)
    menuRequested = Signal(str, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.inner = QWidget()
        self.flow = FlowLayout(self.inner, spacing=6)
        self.setWidget(self.inner)
        self.tiles: dict[str, _SlotTile] = {}
        self.selected_keys: list[str] = []   # the marked tiles, in filed order
        self.empty = QLabel("", self.inner)
        self.empty.setStyleSheet("color:#8a929c; font-size:11px;")

    def set_slots(self, slots: list[dict], hint: str):
        """slots: one meta dict per playlist, in the order they are filed."""
        while self.flow.count():
            item = self.flow.takeAt(0)
            w = item.widget() if item is not None else None
            if w is not None:
                # Never setParent(None) on a tile that is showing: for that moment
                # it is a top-level window, a little blank "python" one on screen.
                w.hide()
                w.deleteLater()
        self.tiles.clear()
        self.selected_keys = []
        for meta in slots:
            tile = _SlotTile(meta["key"], meta)
            tile.drag_paths = lambda k=meta["key"]: self._drag_paths_of(k)
            tile.picked.connect(self.picked)
            tile.released.connect(self.select)
            tile.activated.connect(self.activated)
            tile.menuRequested.connect(self.menuRequested)
            self.tiles[meta["key"]] = tile
            self.flow.addWidget(tile)
        self.empty.setVisible(not slots)
        self.empty.setText(hint)
        if not slots:
            self.empty.adjustSize()
            self.empty.move(4, 4)

    def select(self, key: str):
        self._mark([key] if key in self.tiles else [])

    def select_all(self):
        self._mark(list(self.tiles))

    def _mark(self, keys: list[str]):
        self.selected_keys = keys
        for k, tile in self.tiles.items():
            tile.set_selected(k in keys)

    def _drag_paths_of(self, key: str) -> list[str]:
        """The playlists a drag from tile `key` carries: every marked one when
        it is among them, else just its own."""
        keys = self.selected_keys if key in self.selected_keys else [key]
        return [self.tiles[k].m3u for k in keys]
