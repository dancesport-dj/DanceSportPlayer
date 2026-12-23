"""🏆 The tournament pane: a folder tree of .m3u files, tabbed beside the library.

A competition weekend is not one playlist, it is dozens — DanceComp 2026 →
Freitag → Turnier 1, 2, 3 — and on the desk they have to be reachable in the
order the day runs, not in the order Explorer sorts them. So the operator
builds that tree here once and it is theirs: the folders are labels this app
keeps in a JSON file of its own, the leaves POINT at .m3u files wherever they
live. Nothing is copied, nothing is moved, nothing is renamed on disk — delete
a tournament here and the playlist file is still there.

Two grips on the same thing: drag a tournament out to load the whole round onto
a deck, or pick it and drag single tracks out of the list below it.
"""
import logging
import os
import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QKeySequence,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QSplitter,
    QStackedWidget,
    QTableWidgetItem,
    QToolButton,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QVBoxLayout,
    QWidget,
)

from gui.common import (
    C_NEW_FG,
    C_POP_FG,
    dblclick_action,
    fmt_track_secs,
    open_in_default_player,
    stopwatch_header,
)
from gui.library_parts import (
    LibPlayItem,
    LibSortItem,
    LibTable,
    PreviewColumnMixin,
    fill_track_columns,
)
from gui.tournament_edit import TournamentEditMixin
from gui.tournament_rows import MISSING_NEWS, TICKETS, TournamentRowsMixin, check_files, round_short
from gui.tournament_store import VIEW_LIST, VIEW_SLOTS, load_tree, load_view, save_tree
from gui.tournament_tiles import ROLE_KEY, SlotBoard, TourneyTree
from planner import i18n, terms
from planner.models import MusicEntry
from planner.music.paths import is_probeable
from planner.playing import play_counts
from planner.playlist.planned import path_key
from shared import ask
from shared.plain_text import plain_tip
from shared.widgets import name_by_tip, show_toast

log = logging.getLogger("dancesport.gui.tournament_tree")

# Track path on a row of the list below (what _LibTable.startDrag exports).
ROLE_PATH = Qt.ItemDataRole.UserRole
# id() of the folder node a tree row shows, set when the row is made: an edit
# changes the node list before the rebuild, and the row's index path then
# points at another node.
ROLE_NODE_ID = Qt.ItemDataRole.UserRole + 1
TRACK_COL_TITLE = 4
TRACK_COL_FILE = 9   # the cleaned-up file name, as the library's Filename column
TRACK_COL_PLAYS = 10  # 🔁 how often it played in the last 24 h, as in the library
TRACK_COLS = 11
# Fixed widths of the narrow columns; Artist (3) and Title (4) share the rest.
TRACK_COL_W = {0: 30, 1: 46, 2: 90, 5: 52, 6: 52, 7: 52, 8: 70, 9: 220, 10: 52}
# Readable names for the columns whose caption is a glyph, in the header menu.
TRACK_COL_MENU_NAMES = {0: "▶  Play", 6: "⏱  Length"}
# 🏷 The editor's field a double-click on a column opens on, as in 📚 the library.
TRACK_TAG_FIELDS = {2: "genre", 3: "artist", 4: "title", 8: "classes"}
# A track the playlist points at but the disk no longer has.
C_MISS_BG = QColor(255, 224, 178)   # orange

# The lists a filed playlist can be sent to from its menu: (kind, number, word, numbered).
# Kind and number are what MainWindow resolves to a table.
LOAD_TARGETS = tuple([("deck", n, "Playlist", True) for n in range(1, 5)]
                      + [("wish", n, "Wishlist", True) for n in (1, 2)]
                      + [("party", 1, "Party", False)])

# The view button's tip says where a click goes, not where it came from.
TIP_TO_TRACKS = ("Show the tracks of one playlist instead of the slots —\n"
                  "the whole tree on the left, the titles of whatever is\n"
                  "picked on the right (click again for the slots)")
TIP_TO_SLOTS = ("Back to the slots —\n"
                "the folders on the left, their playlists as tiles\n"
                "to drag (click again for the tracks)")


def load_columns(store) -> dict:
    """The ▤ track list's columns as they were left: {"hidden": [...],
    "order": [...]}. Filename and Plays wait until asked for, as in the
    library. A layout saved before Plays came (no "count") gets it hidden and
    at the end, so its order is not thrown away for being one short."""
    data = store.read()
    cols = data.get("columns") if isinstance(data, dict) else None
    cols = cols if isinstance(cols, dict) else {}
    hidden = cols.get("hidden", [TRACK_COL_FILE, TRACK_COL_PLAYS])
    hidden = ([c for c in hidden if isinstance(c, int)] if isinstance(hidden, list)
              else [TRACK_COL_FILE, TRACK_COL_PLAYS])
    order = cols.get("order") or []
    # Column numbers only: the pane sorts the order to check it, and a null
    # from a hand edit raised there, as the main window was being built.
    order = [c for c in order if isinstance(c, int)] if isinstance(order, list) else []
    if "hidden" in cols and cols.get("count") != TRACK_COLS:
        hidden.append(TRACK_COL_PLAYS)
        if sorted(order) == list(range(TRACK_COL_PLAYS)):
            order = order + [TRACK_COL_PLAYS]
    return {"hidden": hidden, "order": order}


class TournamentTree(TournamentEditMixin, TournamentRowsMixin, PreviewColumnMixin, QWidget):
    """The 🏆 tab: the filing on the left, what a pick of it holds on the right.

    Two views of the same tree, on the ▦/▤ button. ▦ is what it opens in —
    folders on the left, and the playlists of the picked folder laid out as
    slots to grab. ▤ is the reading view: the whole tree, and the titles of the
    picked playlist."""

    playRequested = Signal(object, int)   # (Path | None, table row) — None stops
    loadRequested = Signal(str)           # .m3u to load onto the focused deck
    loadIntoRequested = Signal(str, str, int)   # .m3u, "deck" | "wish" | "party", number
    playCountsResetWanted = Signal()      # 🔁 the header menu's reset

    # Path → MusicEntry for tracks that are NOT in the library, set by MainWindow.
    resolve_entry: Callable[[Path], MusicEntry | None] | None = None

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.entries_by_path: dict = {}
        self.external: dict = {}   # path → entry built off the library, memoised
        self.rows_cache: dict = {}   # m3u → (stamp, finished rows)
        self.meta_cache: dict = {}   # m3u → (stamp, slot meta)
        self.plays_shown: dict[str, int] = {}   # 🔁 counts the cells were last brought to
        self.collapsed = False      # ⊟: every folder folded away
        self.folds: dict[int, bool] = {}   # folder node id → open, across rebuilds
        self.view = load_view(self.store)   # ▦ slots / ▤ tree + track list
        self.nodes: list[dict] = load_tree(self.store)
        # ⚠ The disk is asked off this thread (check_files): the latest
        # ticket of each view, its worker (tests wait for it), and the rows
        # the track list shows by path_key.
        self.leaf_ticket = self.track_ticket = 0
        self.leaf_worker = self.track_worker = None
        self.shown_rows: dict[str, dict] = {}
        self.track_stop = threading.Event()   # ends the last list's tag reading
        self.missing_tracks: set[str] = set()   # …and which of them the last check missed
        self.entries_since = 0      # readings with an older ticket: from before set_entries
        MISSING_NEWS.checked.connect(self._on_missing_checked)
        MISSING_NEWS.read.connect(self._on_tracks_read)

        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)

        bar = self._build_toolbar()
        v.addLayout(bar)

        # Always side by side: this pane is the wide, short strip at the bottom
        # of the window, and both views put a list of names next to what that
        # name holds — stacking them halves the one dimension there is least of.
        split = self.split = QSplitter(Qt.Orientation.Horizontal)
        self._build_tree()
        split.addWidget(self.tree)

        # The library pane's columns plus the round each track is played in —
        # the same grouping the deck will head its ─── strips with once the
        # playlist is loaded, so the list can be read against the running order.
        self._build_track_table()

        self.board = SlotBoard()
        self.board.picked.connect(self._on_slot_picked)
        self.board.activated.connect(self._load_key)
        self.board.menuRequested.connect(self._on_slot_menu)
        self.board.setToolTip(
            "The playlists filed in the selected folder, one slot each.\n"
            "Drag a slot onto a deck to load that round · double-click it to\n"
            "load it onto the focused deck · right-click to rename, remove or\n"
            "read its tracks.")

        # One or the other, never both: the slots and the track list are two
        # answers to "which playlist" and there is room for one of them.
        self.right = QStackedWidget()
        self.right.addWidget(self.board)
        self.right.addWidget(self.table)
        split.addWidget(self.right)
        split.setChildrenCollapsible(False)
        # The tree names folders, the right half carries the weekend — so the
        # tree keeps its 300 px and everything else goes to what is beside it.
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([300, 700])
        v.addWidget(split, stretch=1)
        # Σ badge under the list, the same one every deck and the party panel
        # carry: how long the tournament is, before it is loaded onto a deck.
        self.total_lbl = QLabel("")
        self.total_lbl.setStyleSheet(
            "color:#2c4a73; background:#eef3fb; border:1px solid #c9d6ea; "
            "border-radius:4px; padding:2px 6px; font-size:11px;")
        self.total_lbl.setToolTip(
            "Songs and total play time of the selected playlist\n"
            "(tracks this library doesn't know count, but add no time)")
        self.total_lbl.setVisible(False)
        v.addWidget(self.total_lbl)

        self._apply_view()
        self._rebuild()

    def _build_toolbar(self):
        """The count, the ⊟ next to it, and the ▤ 📁 ＋ ✎ 🗑 buttons above the tree."""
        bar = QHBoxLayout()
        bar.setSpacing(4)
        self.count_lbl = QLabel("")
        self.count_lbl.setStyleSheet("color:#666;")
        bar.addWidget(self.count_lbl)
        # ⊟ folds the tree below, so it sits right next to the tree's count
        # rather than on a row of its own or at the far right edge.
        btn = self.collapse_btn = QToolButton()   # its face says what the next click does
        btn.setText("⊟")
        btn.setToolTip("Collapse every folder — click again to open them all\n"
                       "(a whole season of weekends is a long tree)")
        btn.setAccessibleName(i18n.t("Collapse every folder"))
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.clicked.connect(self._toggle_collapse_all)
        bar.addWidget(btn)
        bar.addStretch(1)
        for text, tip, slot in (
                ("▤", TIP_TO_TRACKS, self._toggle_view),
                ("📁", "New folder — a day, a venue, a competition", self._add_folder),
                ("＋", "Add playlist files (.m3u) to the selected folder",
                 self._add_playlists),
                ("✎", "Rename the selected entry (F2)", self._rename),
                ("🗑", "Remove the selected entry from the tree —\n"
                       "the playlist file on disk is left alone (Del)", self._remove)):
            btn = QToolButton()
            btn.setText(text)
            btn.setToolTip(tip)
            name_by_tip(btn)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.clicked.connect(slot)
            if text == "▤":
                self.view_btn = btn
            bar.addWidget(btn)
        return bar

    def _build_tree(self):
        """The tree of folders and 🎵 playlists, with its drops and menu."""
        self.tree = TourneyTree()
        self.tree.node_of = self._node_at
        self.tree.select_all_cb = self._select_all_slots
        self.tree.setHeaderHidden(True)
        # Extended, so Ctrl+A marks the whole tree for Del or one drag.
        self.tree.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tree.setDragEnabled(True)
        self.tree.setAcceptDrops(True)
        self.tree.setDropIndicatorShown(True)
        self.tree.setToolTip(
            "Your competitions, days and tournaments — folders are labels,\n"
            "the 🎵 entries point at .m3u files wherever they lie.\n\n"
            "Drop .m3u files or a whole folder in from Explorer · pick a folder\n"
            "to lay its playlists out as slots on the right · drag a slot onto\n"
            "a deck to load the round · double-click it to load it onto the\n"
            "focused deck.")
        self.tree.currentItemChanged.connect(lambda *_: self._show_current())
        # Clicking the folder again makes IT the picked thing once more — what
        # Del, 🗑 and F2 act on has to be what is highlighted.
        self.tree.itemPressed.connect(lambda *_: self.board.select(""))
        self.tree.itemDoubleClicked.connect(self._on_tree_double_click)
        self.tree.filesDropped.connect(self._on_files_dropped)
        self.tree.nodesMoved.connect(self._on_nodes_moved)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_context_menu)

    def _build_track_table(self):
        """The ▤ track list: one playlist's titles in playing order."""
        self.table = LibTable(0, TRACK_COLS)
        self.table.setHorizontalHeaderLabels(
            ["▶", "Round", "Dance", "Artist", "Title", "BPM", "⏱", "Pop", "Class",
             "Filename", "Plays"])
        hh = stopwatch_header(self.table, 6)
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        hh.setStretchLastSection(False)
        hh.setMinimumSectionSize(24)
        for c, w in enumerate((30, 46, 90, 160, 240, 52, 52, 52, 70, 220, 52)):
            self.table.setColumnWidth(c, w)
        # …and they stretch to the pane on every resize, exactly as the library's
        # do — the same track has to read the same in both lists.
        self.table.resize_cb = self._fill_track_columns
        # As the library's: drag a header to move it, right-click to tick
        # columns away. Both are kept in the tree's own file.
        cols = load_columns(self.store)
        for c in cols["hidden"]:
            if 0 <= c < self.table.columnCount() and c != TRACK_COL_TITLE:
                self.table.setColumnHidden(c, True)
        order = cols["order"]
        if sorted(order) == list(range(hh.count())):
            for visual_pos, logical in enumerate(order):
                hh.moveSection(hh.visualIndex(logical), visual_pos)
        hh.setSectionsMovable(True)
        hh.sectionMoved.connect(lambda *_: self._save())
        hh.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        hh.customContextMenuRequested.connect(
            lambda pos: self._build_column_menu().exec(hh.mapToGlobal(pos)))
        self.table.verticalHeader().setVisible(False)
        # Plain rows without cell borders, as a deck draws a playlist.
        self.table.setShowGrid(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setDragEnabled(True)
        self.table.space_cb = self._start_row   # Space plays the selected row
        self.table.setToolTip(
            "The tracks of the selected playlist, in playing order.\n"
            "▶ or Space previews · drag them onto a deck or the player list ·\n"
            "a double-click opens or 🏷 edits them as ⚙ Settings say.")
        self.table.cellClicked.connect(self._on_cell_clicked)
        self.table.cellDoubleClicked.connect(self._on_track_double_click)

    # ── Data ──

    def set_entries(self, entries: list[MusicEntry]):
        """The library, for showing dance / BPM of the tracks a playlist holds."""
        self.entries_by_path = {path_key(e.path): e for e in entries}
        self.external.clear()
        self.entries_since = next(TICKETS)
        self.rows_cache.clear()   # every row was read against the old library
        self.meta_cache.clear()   # …and every slot was named against it too
        self._show_current()

    def _leaf_count(self, nodes: list[dict]) -> int:
        return sum(1 if n.get("m3u") else self._leaf_count(n.get("children") or [])
                   for n in nodes)

    def _leaf_paths(self, nodes: list[dict]) -> list[str]:
        paths = []
        for n in nodes:
            if n.get("m3u"):
                paths.append(str(n["m3u"]))
            else:
                paths.extend(self._leaf_paths(n.get("children") or []))
        return paths

    def _on_missing_checked(self, ticket: int, missing: set[str]):
        """⚠ A disk check answered. Only the latest of each view counts: an
        older one describes a tree or a list no longer shown."""
        if ticket == self.leaf_ticket:
            self._mark_missing_leaves(missing)
        elif ticket == self.track_ticket:
            self.missing_tracks = missing
            self._mark_missing_rows(missing)

    def _on_tracks_read(self, ticket: int, found: dict[str, MusicEntry | None]):
        """The tracks the library doesn't know were read off their files. Kept
        also when another list is up by now; the list shown gets them in."""
        if ticket < self.entries_since or ticket > self.track_ticket:
            return
        self.external.update(found)
        if ticket == self.track_ticket:
            self._fill_tracks()
            self._mark_missing_rows(self.missing_tracks)

    def _mark_missing_leaves(self, missing: set[str]):
        it = QTreeWidgetItemIterator(self.tree)
        while it.value():
            item = it.value()
            node = self._node_at(item.data(0, ROLE_KEY))
            if node is not None and node.get("m3u") and path_key(node["m3u"]) in missing:
                item.setText(0, "⚠  " + node["name"])
                item.setToolTip(0, plain_tip("⚠ missing: " + node["m3u"]))
            it += 1

    def _node_at(self, key) -> dict | None:
        """The node an item's index path points at, or None if the tree has
        moved on since (a stale key from before a removal)."""
        nodes, node = self.nodes, None
        for part in str(key or "").split("/"):
            if not part.isdigit() or int(part) >= len(nodes):
                return None
            node = nodes[int(part)]
            nodes = node.get("children") or []
        return node

    def _rebuild(self):
        """Tree widget ← node list. The node dicts are the model; the items only
        show them, so every edit works on the dict and calls back in here."""
        current = self.tree.currentItem()
        keep = current.data(0, ROLE_KEY) if current else None
        self.folds = self._fold_states()
        self.tree.clear()
        # A playlist filed at the root has no folder to be picked under, so the
        # board would never show it. It gets one — but only while there is one,
        # or every tree grows a row that does nothing.
        if self.view == VIEW_SLOTS and any(n.get("m3u") for n in self.nodes):
            loose = QTreeWidgetItem(self.tree.invisibleRootItem())
            loose.setText(0, "📂  (not in a folder)")
            loose.setData(0, ROLE_KEY, "")
        self._fill(self.tree.invisibleRootItem(), self.nodes, "", keep)
        if self.view == VIEW_LIST:   # the board shows no playlist rows
            self.leaf_ticket, self.leaf_worker = check_files(
                self._leaf_paths(self.nodes), os.path.isfile)
        n = self._leaf_count(self.nodes)
        self.count_lbl.setText((i18n.t("(%d playlist)") if n == 1
                                 else i18n.t("(%d playlists)")) % n if n else "")
        self._show_current()

    def _fold_states(self) -> dict[int, bool]:
        """{id(node): open?} for every folder row in the tree right now.

        By node identity, not key: the node dicts outlive a rebuild and a
        reorder, an index path does not. A rebuild only has to ask this for
        the folders it already knew; a new folder takes the ⊟ default."""
        states: dict[int, bool] = {}
        it = QTreeWidgetItemIterator(self.tree)
        while it.value():
            item = it.value()
            node_id = item.data(0, ROLE_NODE_ID)
            if node_id is not None:
                states[node_id] = item.isExpanded()
            it += 1
        return states

    def _toggle_collapse_all(self):
        """⊟ / ⊞ — fold the whole tree away, or open it again. Kept as a flag,
        not just applied once: every edit rebuilds the tree from the node list,
        and a tree that springs open again on the next rename is no help."""
        self.collapsed = not self.collapsed
        if self.collapsed:
            self.tree.collapseAll()
        else:
            self.tree.expandAll()
        self.collapse_btn.setText("⊞" if self.collapsed else "⊟")
        self.collapse_btn.setAccessibleName(
            i18n.t("Open every folder") if self.collapsed else i18n.t("Collapse every folder"))

    def _apply_view(self):
        """Which half of the stack is showing, and what the button then offers.

        The two views also mean different things by "selected": on the board it
        is a FOLDER that is picked and its playlists are the tiles, in the list
        it is a playlist that is picked and its tracks are the rows. So the
        tree itself is not the same tree — the leaves are only in one of
        them — and switching has to rebuild it."""
        slots = self.view == VIEW_SLOTS
        self.right.setCurrentWidget(self.board if slots else self.table)
        self.view_btn.setText("▤" if slots else "▦")
        self.view_btn.setToolTip(TIP_TO_TRACKS if slots else TIP_TO_SLOTS)
        name_by_tip(self.view_btn)

    def _toggle_view(self):
        self.view = VIEW_LIST if self.view == VIEW_SLOTS else VIEW_SLOTS
        self._apply_view()
        self._rebuild()
        self._save()

    def _fill(self, parent, nodes: list[dict], prefix: str, keep):
        slots = self.view == VIEW_SLOTS
        for i, node in enumerate(nodes):
            key = f"{prefix}{i}"
            leaf = bool(node.get("m3u"))
            if leaf and slots:
                continue   # the playlists are the tiles on the board, not rows
            item = QTreeWidgetItem(parent)
            icon = "🎵  " if leaf else "🔗  " if node.get("source") else "📁  "
            item.setText(0, icon + node["name"])
            item.setData(0, ROLE_KEY, key)
            if slots:
                # What picking this folder will lay out. Silent when it holds no
                # playlists of its own — a "(0)" reads like something is broken.
                held = sum(1 for n in node.get("children") or [] if n.get("m3u"))
                if held:
                    item.setText(0, f"{item.text(0)}  ({held})")
            if leaf:
                # nothing goes INTO a playlist: a drop on it lands above or below
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDropEnabled)
                item.setToolTip(0, plain_tip(node["m3u"]))   # ⚠ follows (_mark_missing_leaves)
            else:
                if node.get("source"):
                    item.setToolTip(0, plain_tip(node["source"]))
                item.setData(0, ROLE_NODE_ID, id(node))
                item.setExpanded(self.folds.get(id(node), not self.collapsed))
                self._fill(item, node.get("children") or [], key + "/", keep)
            if key == keep:
                self.tree.setCurrentItem(item)

    def _save(self):
        """A tree that did not land says so: only logged, the next start
        brought back the old tree without a word."""
        hh = self.table.horizontalHeader()
        saved = save_tree(self.store, self.nodes, self.view, {
            "hidden": [c for c in range(self.table.columnCount())
                       if self.table.isColumnHidden(c)],
            "order": [hh.logicalIndex(v) for v in range(hh.count())],
            "count": self.table.columnCount()})
        if not saved:
            show_toast(self, i18n.t("Could not write file:\n%s") % self.store.path,
                       msec=5000, error=True)

    # ── The track list's columns (header right-click) ──

    def _fill_track_columns(self):
        fill_track_columns(self.table, TRACK_COL_W, artist_col=3,
                           title_col=TRACK_COL_TITLE)

    def _build_column_menu(self) -> QMenu:
        """The header's tick list. Title is never offered — a row without it
        cannot be told from any other."""
        menu = QMenu(self.table)
        head = menu.addAction("Columns in the track list")
        head.setEnabled(False)
        menu.addSeparator()
        for c in range(self.table.columnCount()):
            if c == TRACK_COL_TITLE:
                continue
            item = self.table.horizontalHeaderItem(c)
            act = menu.addAction(TRACK_COL_MENU_NAMES.get(
                c, item.text() if item else str(c)))
            act.setCheckable(True)
            act.setChecked(not self.table.isColumnHidden(c))
            act.setData(c)
            act.triggered.connect(lambda on, col=c: self._toggle_column(col, on))
        menu.addSeparator()
        reset = menu.addAction("Reset the play counters")
        reset.setEnabled(play_counts.any_counted())
        reset.triggered.connect(lambda: self.playCountsResetWanted.emit())
        return menu

    def _toggle_column(self, col: int, on: bool):
        self.table.setColumnHidden(col, not on)
        self._fill_track_columns()
        self._save()

    # ── The tracks of the selected playlist ──

    def _current_key(self) -> str:
        item = self.tree.currentItem()
        return (item.data(0, ROLE_KEY) or "") if item else ""

    def _current_node(self) -> dict | None:
        return self._node_at(self._current_key())

    def _picked_nodes(self) -> list[dict]:
        """What ✎ / 🗑 / F2 / Del act on: on the ▦ board the marked tiles,
        since the tree row there is their folder — otherwise the marked tree
        rows. An entry under a marked folder goes with the folder already."""
        if self.view == VIEW_SLOTS and self.board.selected_keys:
            keys = list(self.board.selected_keys)
        else:
            keys = ([it.data(0, ROLE_KEY) or "" for it in self.tree.selectedItems()]
                    or [self._current_key()])
        keys = [k for k in keys
                if not any(o and k.startswith(o + "/") for o in keys)]
        return [n for n in (self._node_at(k) for k in keys) if n is not None]

    def _select_all_slots(self) -> bool:
        """Ctrl+A on the ▦ board marks the folder's playlists, not the folders
        beside it — those are what the tab is about there."""
        if self.view != VIEW_SLOTS:
            return False
        self.board.select_all()
        return True

    # ── The slots of the selected folder ──

    def _folder_children(self) -> list[dict]:
        """The nodes the board lays out: what is filed DIRECTLY in the picked
        folder. Its sub-folders stay on the left, where they can be picked in
        turn — a whole weekend's rounds at once would need a board taller than
        this pane has ever been."""
        key = self._current_key()
        if not key:                     # 📂 the root's own loose playlists
            return self.nodes
        node = self._node_at(key)
        if node is None or node.get("m3u"):
            return []
        return node.get("children") or []

    def _show_slots(self):
        slots = [self._slot_meta(n, f"{self._current_key()}/{i}".lstrip("/"))
                 for i, n in enumerate(self._folder_children()) if n.get("m3u")]
        self.board.set_slots(
            slots, "Pick a folder on the left to see the playlists in it."
            if not self.nodes or self.tree.currentItem() is None
            else "No playlists filed directly in this folder.")
        songs = sum(m["songs"] for m in slots)
        self.total_lbl.setText(
            "Σ  " + (i18n.t("%d playlist") if len(slots) == 1 else i18n.t("%d playlists")) % len(slots)
            + "  ·  " + (i18n.t("%d song") if songs == 1 else i18n.t("%d songs")) % songs)
        self.total_lbl.setVisible(bool(slots))

    def _show_current(self):
        """Whichever of the two views is up gets refilled — both hang off the
        same selection change in the tree."""
        if self.view == VIEW_SLOTS:
            self._show_slots()
        else:
            self._show_tracks()

    def _on_slot_picked(self, key: str):
        # A press on one of several marked tiles keeps them marked — it may be
        # the start of dragging them all. A plain click narrows on release.
        if key not in self.board.selected_keys:
            self.board.select(key)

    def _load_key(self, key: str):
        node = self._node_at(key) or {}
        if not node.get("m3u"):
            return
        if not Path(node["m3u"]).is_file():
            ask.warn(self, "Load playlist",
                     i18n.t("The playlist file is gone:\n\n%s") % node['m3u'])
            return
        self.loadRequested.emit(str(node["m3u"]))

    def _on_slot_menu(self, key: str, pos):
        node = self._node_at(key)
        if node is None:
            return
        if key not in self.board.selected_keys:
            self.board.select(key)
        menu = QMenu(self)
        load_act = menu.addAction("▶  Load onto the focused deck")
        into = self._add_load_into(menu)
        tracks_act = menu.addAction("🎵  Show its tracks")
        menu.addSeparator()
        rename_act = menu.addAction("✎  Rename…")
        remove_act = menu.addAction("🗑  Remove from tree")
        chosen = menu.exec(pos)
        if chosen is load_act:
            self._load_key(key)
        elif chosen in into:
            self._load_key_into(key, *into[chosen])
        elif chosen is tracks_act:
            self._show_tracks_of(key)
        elif chosen is rename_act:
            self._rename_node(node)
        elif chosen is remove_act:
            self._remove()

    def _add_load_into(self, menu: QMenu) -> dict:
        """The "Load into…" submenu: one entry per list a playlist can be sent
        to. Returns {action: (kind, number)} for the caller to match `exec`'s
        answer against."""
        sub = menu.addMenu("📥  Load into…")
        return {sub.addAction(f"{i18n.t(word)} {n}" if numbered else i18n.t(word)):
                (kind, n) for kind, n, word, numbered in LOAD_TARGETS}

    def _load_key_into(self, key: str, kind: str, n: int):
        node = self._node_at(key) or {}
        if not node.get("m3u"):
            return
        if not Path(node["m3u"]).is_file():
            ask.warn(self, "Load playlist",
                     i18n.t("The playlist file is gone:\n\n%s") % node['m3u'])
            return
        self.loadIntoRequested.emit(str(node["m3u"]), kind, n)

    def _show_tracks_of(self, key: str):
        """The way back to the titles: switch to the ▤ view with this playlist
        already picked, so 'what is actually in it' is one click from a slot."""
        self.view = VIEW_LIST
        self._apply_view()
        self._save()
        self._rebuild()
        self._select_key(key)

    def _select_key(self, key: str):
        it = QTreeWidgetItemIterator(self.tree)
        while it.value():
            item = it.value()
            if item.data(0, ROLE_KEY) == key:
                self.tree.setCurrentItem(item)
                return
            it += 1

    def _update_total(self, rows: list[dict]):
        """The Σ badge under the list — songs and play time, worded like the
        deck badges so the same playlist reads the same on either side."""
        n = len(rows)
        secs = sum(r["secs"] for r in rows)
        self.total_lbl.setText(
            "Σ  " + (i18n.t("%d song") if n == 1 else i18n.t("%d songs")) % n
            + (f"  ·  ~{fmt_track_secs(secs)}" if secs else ""))
        self.total_lbl.setVisible(bool(n))

    def _show_tracks(self):
        rows = self._fill_tracks()
        # Not cached with the rows: a track moved away or put back leaves the
        # .m3u's stamp as it was.
        self.missing_tracks = set()
        self.track_stop.set()
        self.track_stop = threading.Event()
        self.track_ticket, self.track_worker = check_files(
            [row["path"] for row in rows], is_probeable,
            [row["path"] for row in rows if self._is_unread(row["path"])],
            self.resolve_entry, self.track_stop)

    def _fill_tracks(self) -> list[dict]:
        """The rows of the selected playlist into the table; the selection and
        the scroll position stay when it is the same list again."""
        node = self._current_node() or {}
        rows = self._rows_for(node["m3u"]) if node.get("m3u") else []
        self._update_total(rows)
        t = self.table
        playing = self._playing_path()   # the ■ lives only in the cell text
        t.setRowCount(len(rows))
        for r, row in enumerate(rows):
            play_it = LibPlayItem("■" if playing and row["path"] == playing else "▶")
            play_it.setData(ROLE_PATH, row["path"])   # what startDrag exports
            play_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            play_it.setToolTip("Play / stop this track")
            t.setItem(r, 0, play_it)
            # Short, as the slots write it: "1. Zwischenrunde" is wider than
            # the column, and VR / 1ZR / ER is how the desk says it anyway.
            round_it = QTableWidgetItem(
                round_short(row["round"]) if row["round"] else "")
            round_it.setToolTip(plain_tip(terms.round_name(row["round"])))
            round_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            t.setItem(r, 1, round_it)
            t.setItem(r, 2, QTableWidgetItem(row["dance"]))
            artist_it = QTableWidgetItem(row["artist"])
            t.setItem(r, 3, artist_it)   # Artist sits LEFT of Title
            title_it = QTableWidgetItem(row["title"])   # ⚠ follows (_mark_missing_rows)
            title_it.setToolTip(plain_tip(row["found_tip"]))
            artist_it.setToolTip(plain_tip(row["found_tip"]))
            t.setItem(r, 4, title_it)
            bpm_it = LibSortItem(str(row["bpm"]) if row["bpm"] else "")
            bpm_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            t.setItem(r, 5, bpm_it)
            len_it = LibSortItem(row["length"])
            len_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            t.setItem(r, 6, len_it)
            pop = row["pop"]
            pop_it = LibSortItem("" if pop is None else f"★{pop}" if pop else "✦")
            pop_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            pop_it.setForeground(C_POP_FG if pop else C_NEW_FG)
            t.setItem(r, 7, pop_it)
            classes = row["classes"]
            cls_it = QTableWidgetItem(f"[{','.join(classes)}]" if classes else "")
            cls_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            t.setItem(r, 8, cls_it)
            file_it = QTableWidgetItem(row["file"])
            file_it.setToolTip(plain_tip(row["path"]))
            t.setItem(r, TRACK_COL_FILE, file_it)
            plays = play_counts.count(row["path"])
            plays_it = LibSortItem(str(plays) if plays else "")
            plays_it.setData(Qt.ItemDataRole.UserRole, plays)
            plays_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            t.setItem(r, TRACK_COL_PLAYS, plays_it)
            t.setRowHeight(r, 22)
        self.shown_rows = {path_key(row["path"]): row for row in rows}
        return rows

    def _mark_missing_rows(self, missing: set[str]):
        """⚠ on the tracks that are not on disk, found by path: the list may
        have been sorted since it was filled."""
        t = self.table
        for r in range(t.rowCount()):
            path = self.row_path(r)
            row = self.shown_rows.get(path_key(path)) if path is not None else None
            if row is None or path_key(path) not in missing:
                continue
            tip = f"⚠ Not where the playlist says it is:\n{path}"
            title_cell, artist_cell = t.item(r, 4), t.item(r, 3)
            if title_cell is not None:
                title_cell.setText("⚠  " + row["title"])
                title_cell.setToolTip(plain_tip(tip))
            if artist_cell is not None:
                artist_cell.setToolTip(plain_tip(tip))
            # The ⚠ alone is easy to scroll past — a whole orange row is not,
            # and on the desk this is the one thing worth noticing early.
            for c in range(t.columnCount()):
                cell = t.item(r, c)
                if cell is not None:
                    cell.setBackground(C_MISS_BG)

    # ── Previewing a track ──

    def refresh_play_counts(self):
        """Rewrite the 🔁 Plays cells after a play or a reset: only those of
        the titles whose count changed (a fill writes today's count)."""
        counts = play_counts.counts()
        shown, self.plays_shown = self.plays_shown, counts
        changed = {k for k in counts.keys() | shown.keys()
                   if counts.get(k, 0) != shown.get(k, 0)}
        if not changed:
            return
        for r in range(self.table.rowCount()):
            it, path = self.table.item(r, TRACK_COL_PLAYS), self.row_path(r)
            if it is not None and path is not None and path_key(path) in changed:
                plays = counts.get(path_key(path), 0)
                it.setText(str(plays) if plays else "")
                it.setData(Qt.ItemDataRole.UserRole, plays)

    def row_path(self, row: int) -> Path | None:
        it = self.table.item(row, 0)
        return it.data(ROLE_PATH) if it else None

    def _playing_path(self) -> Path | None:
        """The title whose ▶ cell shows ■ (preview running), if any."""
        for r in range(self.table.rowCount()):
            cell = self.table.item(r, 0)
            if cell is not None and cell.text() == "■":
                return cell.data(ROLE_PATH)
        return None

    def _start_row(self, row: int):
        path = self.row_path(row)
        if path:
            self.on_playback_stopped()
            cell = self.table.item(row, 0)
            if cell is not None:
                cell.setText("■")
            self.playRequested.emit(path, row)

    def _on_track_double_click(self, row: int, col: int):
        if col == 0:   # the click handler above already toggled this row
            return
        path = self.row_path(row)
        if not path or not is_probeable(path):
            return
        action = dblclick_action()
        if action == "external":
            open_in_default_player(Path(path), self)
        elif action == "tags":
            # 🏷 The window's editor, as from 📚 the library; it feeds the
            # edited library back through `set_entries`.
            edit_tags = getattr(self.window(), "_edit_entry_tags", None)
            entry = self._entry_for(Path(path))
            if edit_tags is not None and entry is not None:
                edit_tags([entry], focus=TRACK_TAG_FIELDS.get(col))

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.StandardKey.SelectAll):
            if not self._select_all_slots():
                self.tree.selectAll()
            return
        if event.key() == Qt.Key.Key_F2:
            self._rename()
            return
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self._remove()
            return
        super().keyPressEvent(event)
