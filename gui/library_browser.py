"""The library browser pane (searchable table of the whole music library).

Extracted from dancesport_gui.py (view split): LibraryBrowser. Its table, items
and filter widgets are in gui.library_parts.
"""
import logging
import time
from collections.abc import Callable
from datetime import date
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QActionGroup,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QSplitter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from gui.common import (
    CUSTOM_HEADER_TIP,
    KIDS_HEADER_TIP,
    PROVEN_MIN_PLAYS,
    set_header_tip,
    stopwatch_header,
)
from gui.library_columns import (
    LIB_COL_ADDED,
    LIB_COL_ALBUM,
    LIB_COL_COMMENT,
    LIB_COL_CUSTOM,
    LIB_COL_FILE,
    LIB_COL_KIDS,
    LIB_COL_MODIFIED,
    LIB_COL_PLAYS,
    LIB_COL_RATING,
    LIB_COL_YEAR,
    LibraryColumnsMixin,
)
from gui.library_fill import Filled, LibraryFillMixin
from gui.library_folders import FolderTree, funnel_icon
from gui.library_parts import (
    ClassFilterCombo,
    HdrButton,
    KidFilterCombo,
    LibTable,
    LoadOverlay,
    cap_filter_combo,
)
from gui.library_rows import LibraryRowsMixin
from gui.library_view_state import LibraryViewStateMixin
from gui.table.number_gutter import NumberGutter
from gui.table.star_rating import StarDelegate
from planner import i18n
from planner.lyrics import store as lyrics_store
from planner.lyrics import verdict as kid_verdict
from planner.lyrics.search_phrases import without_apostrophes
from planner.models import (  # auto-resolved
    DANCE_NAMES,
    DEFAULT_DANCES,
    LIBRARY_CATEGORIES,
    TEMPO_RANGES,
    MusicEntry,
    is_non_turnier,
    library_category,
)
from planner.music.vocals import entry_is_instrumental
from planner.playlist.planned import path_key
from planner.terms import dance_name
from shared.widgets import (
    FlowLayout,
    name_by_tip,
)

log = logging.getLogger("dancesport.gui.library_browser")

# 🧒 The kid filter's combo data → the verdict it shows.
KID_FILTER_VERDICTS = {"fine": kid_verdict.FINE, "maybe": kid_verdict.MAYBE,
                       "unsuitable": kid_verdict.UNSUITABLE}





class LibraryBrowser(LibraryColumnsMixin, LibraryFillMixin, LibraryRowsMixin,
                     LibraryViewStateMixin, QWidget):
    """Dockable library pane under the wishlists: filter by text / dance,
    sort by any column, drag tracks into the decks, ▶ to preview (a
    double-click opens the system's music player only if ⚙ Settings say so).

    Folds to its header strip via the ▾ arrow (like the playlist decks) and
    can be hidden entirely with the 📚 toolbar toggle."""

    playRequested = Signal(object, int)   # (Path | None, table row) — None stops
    foldToggled = Signal(bool)            # folded? — MainWindow persists it
    columnOrderChanged = Signal(list)     # logical indices in visual order — persisted
    # Signal(object), NOT Signal(dict): PySide6 marshals a `dict`-typed signal arg to a
    # C++ QVariantMap, which only allows STRING keys — emitting our {int col -> width px}
    # map aborts the app ("Cannot copy-convert (dict) to C++"). `object` passes the Python
    # dict through untouched (int keys preserved).
    columnWidthsChanged = Signal(object)  # {logical col -> width px} — persisted
    columnsChanged = Signal(list)         # columns ticked away — persisted
    dateOnlyChanged = Signal(bool)        # time columns written as the day only? - persisted
    numbersChanged = Signal(bool)         # 🔢 Nb. gutter in front of the rows? — persisted
    danceNamesChanged = Signal(bool)      # Dance column written short? — persisted
    unplannedToggled = Signal(bool)       # 🆕 filter on? — MainWindow feeds it the planned set
    wholeLibraryWanted = Signal()         # 🌐 clicked — MainWindow loads the global index
    wholeLibraryDropped = Signal()        # ⭐ clicked while 🌐 still loads — stop waiting
    wholeRescanWanted = Signal()          # 🔄 clicked — MainWindow walks the repository again
    playCountsResetWanted = Signal()      # 🔁 the header menu's reset — MainWindow does it
    folderViewChanged = Signal(bool)      # 📁 tree beside the table? — persisted
    viewStateChanged = Signal(object)     # 🔁 filters, sort, folder, selection — persisted

    DUPLICATE_MARK = "♊"   # 📁 the same music is planned from another folder

    # Dance codes per style (S-class = the full dance set), for the combo's group filters.
    STYLE_DANCES = {style: set(DEFAULT_DANCES[style]["S"])
                     for style in ("Standard", "Latin")}
    # Narrow columns keep their width while Artist/Title share the rest — the
    # 🏆 pane's default has no Added/Last, so this list carries them.
    FIXED_COL_W = {0: 30, 1: 90, 4: 52, 5: 52, 6: 52, 7: 70, 8: 82, 9: 52, 10: 72,
                    11: 90, 12: 220, 13: 180, 14: 180, 15: 52, 16: 120, 17: 120, 18: 52}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.entries: list[MusicEntry] = []
        # ⭐ The favorites library; _entries is whichever list is shown, which
        # is the global index instead while 🌐 is on.
        self.favorites: list[MusicEntry] = []
        self.by_path: dict[str, MusicEntry] = {}   # the rows on screen, by path
        self.shown: list[MusicEntry] = []          # …and in their order
        # 🔁 What the table's rows hold (row r = entry r, hidden or not), the
        # rows of each path key (built on the first play after a fill), and
        # the counts the Plays cells were last brought up to.
        self.row_entries: list[MusicEntry] = []
        self.plays_rows: dict[str, list[int]] | None = None
        self.plays_shown: dict[str, int] = {}
        self.fill_gen = 0   # bumped per fill: a step of an older fill stops
        # The fill that is being written, and the last one that finished.
        self.fill_meta: tuple | None = None
        self.filled: Filled | None = None
        # What each step of a fill puts back: the ■ on the title playing, and
        # the selection as far as its rows are not written yet.
        self.playing_path: str | None = None
        self.unwritten_picks: set[str] = set()
        self.own_selecting = False
        # 🔢 A filter that hides rows in place: row → place among those shown.
        # None while every row is shown, and row + 1 is the place.
        self.shown_place: dict[int, int] | None = None
        self._whole_shown = False
        self.whole_loading = False   # ⏳ on the button: 🌐 asked for, not there yet
        # What a keystroke's refilter would otherwise read again each time:
        # every lyrics row (🗣), the kid verdicts per ticked set (🧒), each
        # title's search text by id(). Read afresh by refilter() and a new list.
        self.sung_langs: dict[str, str] | None = None
        self.kid_sets: dict[tuple, set[str]] = {}
        self.search_texts: dict[int, str] = {}
        self.folded = False
        # Paths of tracks already used in the open playlist decks; fed by
        # MainWindow so the 🆕 "Unplanned" filter can hide them.
        self.planned_paths: set = set()
        # …the ones among them that are a copy of a planned file, not that file.
        self.planned_copies: set = set()
        self.marked: set = set()   # the rows on screen that carry DUPLICATE_MARK
        # 📝 How a path becomes its recorded fingerprint, which the lyrics are
        # stored under; fed by MainWindow, which holds the audio cache.
        self.fp_of: Callable[[Path], str | None] | None = None

        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)

        # ── Header strip (stays visible when folded) ──
        self._build_header()
        v.addWidget(self.hdr)

        # ── Content (filter row + table) — hidden while folded ──
        self.content = QWidget()
        cv = QVBoxLayout(self.content)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(2)

        # A flow layout, not a row: six combos plus the search box do not fit
        # across a pane docked at half the window, and a clipped filter strip
        # would keep the whole pane wider than the screen. They wrap instead.
        flt = FlowLayout(spacing=4)
        # Every filter on one line when the pane has room. Without it the
        # less-used ones (vocal, plays, added) wait behind ⋯ Filters: all of
        # them wrapped the row on a 13″ laptop and left the table 1-2 rows.
        first, self.more_filters = [], []
        self._add_filters(first, self.more_filters)
        self._add_fresh_filters(first, self.more_filters)
        self.more_btn = QToolButton()
        self.more_btn.setCheckable(True)
        self.more_btn.setToolTip("Show the vocal, play-history, added-date, language and kid filters.")
        self.more_btn.toggled.connect(self._fit_filters)
        self.clear_btn = QToolButton()
        self.clear_btn.setText("🧹 Clear filters")
        self.clear_btn.setToolTip(
            "Reset every library filter: the search text, the lists, the ticks and the 📁 folder.")
        self.clear_btn.clicked.connect(lambda: self.focus_filter())
        for w in first + [self.more_btn, self.clear_btn] + self.more_filters:
            flt.addWidget(w)
        self.filter_flow = flt
        self.filter_spacing = flt.spacing()
        self._sync_more_btn()
        cv.addLayout(flt)
        self.content.installEventFilter(self)

        self._build_table()
        self.folders = FolderTree()
        self.folders.folderChosen.connect(self._refilter)
        body = QSplitter(Qt.Orientation.Horizontal)
        body.setChildrenCollapsible(False)
        self.folder_search = QLineEdit()
        self.folder_search.setClearButtonEnabled(True)
        self.folder_search.setPlaceholderText(i18n.t("Find a folder…"))
        self.folder_search.textChanged.connect(self.folders.set_search)
        # Like the filter funnel in a spreadsheet: one icon, a menu behind it, and the
        # button stays pressed while something other than the default is chosen.
        self.folder_filter = QToolButton()
        self.folder_filter.setIcon(funnel_icon())
        self.folder_filter.setCheckable(True)
        self.folder_filter.setToolTip(i18n.t("Sort the folders"))
        name_by_tip(self.folder_filter)
        self.folder_filter.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        sort_menu = QMenu(self.folder_filter)
        sort_group = QActionGroup(sort_menu)
        for caption, mode in ((i18n.t("Sort by name"), "name"),
                              (i18n.t("Sort by size"), "count")):
            act = sort_menu.addAction(caption)
            act.setData(mode)
            act.setCheckable(True)
            act.setChecked(mode == "name")
            sort_group.addAction(act)
        sort_group.triggered.connect(self._on_folder_sort)
        self.folder_filter.setMenu(sort_menu)
        self.folder_pane = QWidget()
        self.folder_pane.setVisible(False)
        fp = QVBoxLayout(self.folder_pane)
        fp.setContentsMargins(0, 0, 0, 0)
        fp.setSpacing(2)
        search_row = QHBoxLayout()
        search_row.setSpacing(2)
        search_row.addWidget(self.folder_search, stretch=1)
        search_row.addWidget(self.folder_filter)
        fp.addLayout(search_row)
        fp.addWidget(self.folders)
        body.addWidget(self.folder_pane)
        body.addWidget(self.table)
        body.setStretchFactor(1, 1)
        cv.addWidget(body, stretch=1)
        v.addWidget(self.content, stretch=1)

        # Debounced re-filter so typing doesn't rebuild 3k rows per keystroke.
        self.filter_timer = QTimer(self)
        self.filter_timer.setSingleShot(True)
        self.filter_timer.setInterval(180)
        self.filter_timer.timeout.connect(self._refilter)
        self.filter_edit.textChanged.connect(
            lambda _: self.filter_timer.start())
        # Deck edits come in bursts: the planned set is asked for once they settle.
        self.planned_timer = QTimer(self)
        self.planned_timer.setSingleShot(True)
        self.planned_timer.setInterval(300)
        self.planned_timer.timeout.connect(self._ask_for_planned_set)
        self.dance_combo.currentIndexChanged.connect(lambda _: self._refilter())
        self.class_combo.ticksChanged.connect(self._refilter)
        self.vocal_combo.currentIndexChanged.connect(lambda _: self._refilter())
        self.cat_combo.currentIndexChanged.connect(lambda _: self._refilter())
        self.plays_combo.currentIndexChanged.connect(lambda _: self._refilter())
        self.added_combo.currentIndexChanged.connect(lambda _: self._refilter())
        # Picking one reads the lyrics afresh: a lyrics run may have ended
        # since, and only refilter() and a new list forget the kept ones.
        self.lang_combo.currentIndexChanged.connect(lambda _: self.refilter())
        self.kid_combo.ticksChanged.connect(self.refilter)
        self.unplanned_chk.toggled.connect(self._on_unplanned_toggled)
        self.class_only_chk.toggled.connect(lambda _: self._refilter())
        self._watch_view_state()

    def _build_header(self):
        """The header strip: ▾ fold, the title, the ⭐/🌐 switch and the count."""
        self.hdr = QWidget()
        self.hdr.setStyleSheet("background:#e8edf6; border-radius:3px;")
        hh = QHBoxLayout(self.hdr)
        hh.setContentsMargins(4, 1, 6, 1)
        hh.setSpacing(6)
        self.fold_btn = QToolButton()
        self.fold_btn.setText("▾")
        self.fold_btn.setToolTip("Fold the library pane to its header")
        name_by_tip(self.fold_btn)
        self.fold_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.fold_btn.clicked.connect(lambda: self.set_folded(not self.folded))
        hh.addWidget(self.fold_btn)
        self.title_lbl = QLabel("📚  Library")
        self.title_lbl.setStyleSheet("font-weight:bold; color:#2c3e60;")
        # On a tight pane the word gives way and 📚 stays: the header must not
        # be what keeps the window wider than a small screen.
        self.title_lbl.setMinimumWidth(
            self.title_lbl.fontMetrics().horizontalAdvance("📚") + 4)
        hh.addWidget(self.title_lbl)
        # The header's flat background cascades onto its children, so without a
        # frame of their own the ⭐/🌐 switch and 🔄 read like the title. A thin
        # outline in the header's blues, no white fill: a white one broke the strip.
        hdr_btn_qss = (
            "QToolButton { background:transparent; color:#2c3e60; border:1px solid #b9c5dd;"
            " border-radius:4px; padding:0px 4px; }"
            "QToolButton:hover { background:#f4f7fc; border-color:#4a6fa5; }"
            "QToolButton:pressed { background:#c3d4f0; }"
            "QToolButton:checked { background:#d3e1f7; border-color:#8ea6cf; }")
        self.source_btn = HdrButton()
        self.source_btn.setCheckable(True)
        self.source_btn.setStyleSheet(hdr_btn_qss)
        self.source_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.source_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.source_btn.clicked.connect(self._on_source_clicked)
        # 🔄 Under 🌐 only: the global index comes from the database, and a
        # title added to the repository since its last walk is not in it.
        self.rescan_btn = HdrButton()
        self.rescan_btn.setText("🔄")
        self.rescan_btn.setToolTip(
            "Scan the whole music repository again for new and changed titles.\n"
            "Reads the tags only, no audio analysis; the progress shows in the\n"
            "status bar.")
        name_by_tip(self.rescan_btn)
        self.rescan_btn.setStyleSheet(hdr_btn_qss)
        self.rescan_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.rescan_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.rescan_btn.clicked.connect(self.wholeRescanWanted)
        self._sync_source_btn()
        self.folder_btn = HdrButton()
        self.folder_btn.setCheckable(True)
        self.folder_btn.setText("📁 Folders")
        self.folder_btn.setToolTip(
            "Show the folders beside the list: choosing one lists only the titles\n"
            "directly in it. Here 🆕 Unplanned hides the planned file itself, and\n"
            "the same music in another folder stays, marked with ♊.")
        self.folder_btn.setStyleSheet(hdr_btn_qss)
        self.folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.folder_btn.clicked.connect(self._on_folder_btn)
        hh.addWidget(self.source_btn)
        hh.addWidget(self.rescan_btn)
        hh.addWidget(self.folder_btn)
        # 📝 In the header, not the filter row: one more box there wraps the row.
        # The glyph alone: with a word the header kept a 520 px pane wider.
        self.lyrics_btn = HdrButton()
        self.lyrics_btn.setCheckable(True)
        self.lyrics_btn.setText("📝")
        self.lyrics_btn.setToolTip(
            "Search the transcribed lyrics too: the search box then also finds\n"
            "the titles that sing the typed words, in that order. Only tracks\n"
            "whose lyrics were analysed (⚙ Settings → Analysis) can match.")
        self.lyrics_btn.setAccessibleName(i18n.t("Search the transcribed lyrics too"))
        self.lyrics_btn.setStyleSheet(hdr_btn_qss)
        self.lyrics_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lyrics_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.lyrics_btn.toggled.connect(lambda _: self._refilter())
        hh.addWidget(self.lyrics_btn)
        self.count_lbl = QLabel("")
        self.count_lbl.setStyleSheet("color:#666;")
        hh.addWidget(self.count_lbl)
        hh.addStretch(1)

    def _add_filters(self, first: list, more: list):
        """🔍 The search box and the dance, class and category combos in
        `first`, the vocal combo in `more`."""
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText(
            "🔍  Filter title / artist / comment tag…")
        self.filter_edit.setToolTip(
            "Substring of the title, the artist, or a comment marker\n"
            "(vocal_f, classic, eintanzen, …)")
        self.filter_edit.setClearButtonEnabled(True)
        first.append(self.filter_edit)
        self.dance_combo = QComboBox()
        self.dance_combo.addItem("All dances", "")
        # Style groups first (Standard / Latin), then the individual dances. A group
        # entry filters to every dance of that style; carries a "grp:" data prefix so
        # _refilter can tell it apart from a single-dance code.
        self.dance_combo.addItem("— Standard —", "grp:Standard")
        self.dance_combo.addItem("— Latin —", "grp:Latin")
        # Tournament order (Samba, Cha-Cha, Rumba…), then the social dances.
        danced = DEFAULT_DANCES["Standard"]["S"] + DEFAULT_DANCES["Latin"]["S"]
        for code in danced + [c for c in DANCE_NAMES if c not in danced]:
            self.dance_combo.addItem(dance_name(code, code), code)
        first.append(cap_filter_combo(self.dance_combo))
        self.class_combo = ClassFilterCombo()
        self.class_combo.setToolTip(
            "Only tracks suited for one of the ticked starting classes\n"
            "(tick several; tracks without a class tag show only with all classes)")
        first.append(cap_filter_combo(self.class_combo))
        self.vocal_combo = QComboBox()
        self.vocal_combo.addItem("Vocal + instr.", "")
        self.vocal_combo.addItem("🎤 Vocal", "vocal")
        self.vocal_combo.addItem("🎻 Instrumental", "instr")
        self.vocal_combo.setToolTip("Filter by the instrumental tag")
        more.append(cap_filter_combo(self.vocal_combo))
        # Library category: tournament tracks vs the non-tournament folders
        # (anthems, background, wrong-tempo, duplicates, seasonal) that are kept
        # out of generation but stay here to browse — e.g. party music.
        self.cat_combo = QComboBox()
        self.cat_combo.addItem("All categories", "")
        self.cat_combo.addItem("🏆 Tournament only", "turnier")
        for cid, (label, _folders) in LIBRARY_CATEGORIES.items():
            self.cat_combo.addItem(label, cid)
        self.cat_combo.setToolTip(
            "Browse by library category — 🏆 Tournament hides the non-tournament\n"
            "folders (anthems, background, wrong-tempo, duplicates, seasonal);\n"
            "pick a category to look only at those (handy for parties).")
        first.append(cap_filter_combo(self.cat_combo))

    def _add_fresh_filters(self, first: list, more: list):
        """✦ Plays and 🆕 added in `more`, unplanned and class-only in `first`:
        is this fresh?"""
        # ── The two "is this fresh?" filters ──
        # Play history: how often (and how recently) the track was used in a real
        # tournament, read off the playlist index (popularity / last_played).
        self.plays_combo = QComboBox()
        self.plays_combo.addItem("Plays: all", "")
        self.plays_combo.addItem("✦ Never played", "never")
        self.plays_combo.addItem(
            i18n.t("★ Rarely (1–%d)") % (PROVEN_MIN_PLAYS - 1), "rare")
        self.plays_combo.addItem(
            i18n.t("★ Proven (≥%d)") % PROVEN_MIN_PLAYS, "proven")
        self.plays_combo.addItem("📅 Not since 1 y", "stale1")
        self.plays_combo.setToolTip(
            i18n.t("Filter by how the track was used so far:\n"
                   "✦ never — in none of your playlists\n"
                   "★ rarely / proven — in 1–%d vs. %d+ of them\n"
                   "📅 not since — played, but the newest playlist\n"
                   "carrying it is that old (the year comes from the\n"
                   "playlist's path; undated lists don't count as old).")
            % (PROVEN_MIN_PLAYS - 1, PROVEN_MIN_PLAYS))
        more.append(cap_filter_combo(self.plays_combo))
        # When the file arrived in the library — a copied file gets a fresh
        # creation time, so this really is "new music I put in".
        self.added_combo = QComboBox()
        self.added_combo.addItem("Added: all", "")
        self.added_combo.addItem("🆕 Last 30 days", "30")
        self.added_combo.addItem("🆕 Last 90 days", "90")
        self.added_combo.addItem("🆕 Last 12 months", "365")
        self.added_combo.addItem("🆕 Last 18 months", "548")
        self.added_combo.addItem("🆕 Last 24 months", "730")
        self.added_combo.setToolTip(
            "Only tracks whose file was created in the library that\n"
            "recently. Combine with ✦ Never played to see what you\n"
            "copied in but have never actually used.")
        more.append(cap_filter_combo(self.added_combo))
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("🗣 Any language", "")
        for code, name in (("en", "🗣 English"), ("de", "🗣 German"),
                           ("es", "🗣 Spanish"), ("ru", "🗣 Russian")):
            self.lang_combo.addItem(name, code)
        self.lang_combo.addItem("🗣 Other language", "other")
        self.lang_combo.setToolTip(
            "Only tracks whose lyrics are sung in this language. Known for the\n"
            "tracks whose lyrics were analysed (⚙ Settings → Analysis).")
        more.append(cap_filter_combo(self.lang_combo))
        self.kid_combo = KidFilterCombo()
        self.kid_combo.setToolTip(
            "By the kid flag: your own flag first, else the lyrics analysis.\n"
            "Fine needs your ✅ or the whole song heard without a hit;\n"
            "maybe is a mild word, or the word lists and the AI check disagree;\n"
            "a title nobody analysed shows only under 🧒 Kids: all.")
        more.append(cap_filter_combo(self.kid_combo))
        self.unplanned_chk = QCheckBox("🆕 Unplanned")
        self.unplanned_chk.setToolTip(
            "Show only tracks not already used in any open playlist deck —\n"
            "handy for finding fresh music while building rounds.")
        first.append(self.unplanned_chk)
        self.class_only_chk = QCheckBox("🏷 Only with a class")
        self.class_only_chk.setToolTip(
            "Hide competition titles without a class tag — the class filter\n"
            "shows those for every class.")
        first.append(self.class_only_chk)

    def _build_table(self):
        """The track table: its columns, header menu, widths and clicks."""
        self.table = LibTable(0, 20)
        self.table.setHorizontalHeaderLabels(
            ["▶", "Dance", "Artist", "Title", "BPM", "⏱", "Pop", "Class",
             "Added", "Last", "★", "Custom", "Filename", "Album", "Comment", "Plays",
             "Created", "Modified", "Year", "Kids"])
        set_header_tip(self.table, LIB_COL_KIDS, KIDS_HEADER_TIP)
        set_header_tip(self.table, LIB_COL_CUSTOM, CUSTOM_HEADER_TIP)
        set_header_tip(
            self.table, LIB_COL_RATING,
            "Rating — click a star to set it, the last lit one again to clear it.\n"
            "Kept in the app's database; the MP3 itself is not changed."
        )
        self.table.setItemDelegateForColumn(
            LIB_COL_RATING, StarDelegate(self._on_star_clicked, self.table))
        hh2 = stopwatch_header(self.table, 5)
        # Every column is user-resizable; the widths are persisted by MainWindow.
        # (Stretch / ResizeToContents modes would lock the handles, so we use
        # Interactive throughout and seed sensible defaults instead.)
        hh2.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        hh2.setStretchLastSection(False)
        hh2.setMinimumSectionSize(24)
        for c, w in enumerate((30, 90, 200, 280, 52, 52, 52, 70, 82, 52, 72, 90, 220, 180, 180,
                               52, 120, 120, 52, 52)):
            self.table.setColumnWidth(c, w)
        # Until the user drags a handle (or saved widths are restored), the
        # columns stretch to fill the whole pane on every resize.
        self.auto_fill = True
        self.filling = False
        self.col_width: dict[int, int] = {}   # width a column had when it was hidden
        self._short_dances = False             # Dance column: "LW", not "Langsamer Walzer"
        self._date_only = False                # Added / Created / Modified: the day, not the hour
        self.set_hidden_columns([LIB_COL_ADDED, LIB_COL_RATING, LIB_COL_CUSTOM, LIB_COL_FILE,
                                LIB_COL_ALBUM, LIB_COL_COMMENT,
                                LIB_COL_PLAYS, LIB_COL_MODIFIED,
                                LIB_COL_YEAR, LIB_COL_KIDS])   # wait until asked for
        self.table.resize_cb = self._on_table_resized
        # Right-click the header to tick columns away or shorten the dance names.
        hh2.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        hh2.customContextMenuRequested.connect(self._show_column_menu)
        # Drag headers to reorder columns; the order is persisted by MainWindow.
        hh2.setSectionsMovable(True)
        hh2.sectionMoved.connect(
            lambda *_: self.columnOrderChanged.emit(self.column_order()))
        # Debounce width changes so a single drag saves once, not per pixel.
        self.width_timer = QTimer(self)
        self.width_timer.setSingleShot(True)
        self.width_timer.setInterval(400)
        self.width_timer.timeout.connect(
            lambda: self.columnWidthsChanged.emit(self.column_widths()))
        hh2.sectionResized.connect(self._on_section_resized)
        # 🔢 The playlist's Nb. column, hidden until the header menu asks for it.
        # A dragged width is saved with the column widths, debounced the same way.
        self.gutter = NumberGutter(self.table, self.row_number_label,
                                   lambda: len(self.shown), self.width_timer.start)
        self.table.gutter = self.gutter
        # One height for every row, instead of a setRowHeight per row (2.4 s
        # of a 54 000-title fill).
        self.table.verticalHeader().setMinimumSectionSize(22)
        self.table.verticalHeader().setDefaultSectionSize(22)
        self.table.tooltip_cb = self._cell_tooltip
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setDragEnabled(True)
        # A header click sorts the list in Python and fills it again (see
        # _populate): Qt's own sort compares the shown text of the plain items
        # the fill writes, "9" after "30". No initial sort indicator.
        hh2.setSectionsClickable(True)
        hh2.setSortIndicatorShown(True)
        hh2.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        hh2.sortIndicatorChanged.connect(self._on_sort_changed)
        self.table.setToolTip(
            "Drag a track onto a deck or wishlist to use it.\n"
            "▶ to preview · right-click for more · a double-click opens it in\n"
            "the system's music player if ⚙ Settings say so.")
        self.table.cellClicked.connect(self._on_cell_clicked)
        self.table.cellDoubleClicked.connect(self._on_double_click)
        self.table.space_cb = lambda row: self._on_cell_clicked(row, 0)
        self.table.lyrics_cb = self._show_lyrics_of
        self.table.tags_cb = self._edit_selected_tags
        self.table.context_menu_cb = self._on_context_menu
        self.overlay = LoadOverlay(self.table)
        self.fill_started = 0.0

    # ── Fold to header strip ──

    def set_folded(self, folded: bool):
        self.folded = folded
        self.content.setVisible(not folded)
        self.fold_btn.setText("▸" if folded else "▾")
        self.fold_btn.setToolTip(
            "Unfold the library pane" if folded
            else "Fold the library pane to its header")
        name_by_tip(self.fold_btn)
        self.setMaximumHeight(
            self.hdr.sizeHint().height() + 4 if folded else 16777215)
        self.foldToggled.emit(folded)

    def is_folded(self) -> bool:
        return self.folded

    # ── Column order (drag to reorder, persisted by MainWindow) ──

    # ── Column widths (drag the handles, persisted by MainWindow) ──

    # ── Data ──

    def set_entries(self, entries: list[MusicEntry]):
        """The ⭐ favorites library. Under 🌐 it is kept for the way back."""
        self.favorites = list(entries)
        self._forget_filter_sources()
        if not self._whole_shown:
            self.entries = self.favorites
            self._refilter()

    def set_whole_entries(self, entries: list[MusicEntry]):
        """🌐 The global index, once MainWindow has it loaded."""
        self._whole_shown = True
        self.entries = list(entries)
        self._forget_filter_sources()
        self._sync_source_btn()
        if self.unplanned_chk.isChecked():
            # The planned set was matched against the favorites: ask for it
            # again, now that the index's copies can be matched too.
            self.unplannedToggled.emit(True)
        self._refilter()

    def show_whole_loading(self, on: bool):
        """🌐 clicked while the whole library still loads in the background:
        the button and a cover over the table say so until it is there (or
        the load failed)."""
        self.whole_loading = on
        if not on:
            self._sync_source_btn()
            self.overlay.finish(covering=True)
            return
        btn = self.source_btn
        btn.setChecked(True)
        btn.setText("⏳ Whole library…")
        btn.setToolTip("The whole library is still loading in the background.\n"
                       "It is listed here when it is there; keep working meanwhile.")
        self.overlay.show_loading(i18n.t("🌐 Loading the whole library…"))

    def _on_source_clicked(self):
        if self.whole_loading:
            # Back to the favorites while 🌐 still loads: asking again was
            # the only thing a click did, and the cover never went.
            self.show_whole_loading(False)
            self.wholeLibraryDropped.emit()
        elif self._whole_shown:
            self._whole_shown = False
            self.entries = self.favorites
            self._sync_source_btn()
            self._refilter()
        else:
            # The click already ticked it; it switches once the index is here.
            self._sync_source_btn()
            self.wholeLibraryWanted.emit()

    @property
    def whole_shown(self) -> bool:
        """🌐 Is the global index on screen, rather than the favorites?"""
        return self._whole_shown

    def _sync_source_btn(self):
        btn = self.source_btn
        btn.setChecked(self._whole_shown)
        self.rescan_btn.setVisible(self._whole_shown)
        if self._whole_shown:
            btn.setText("🌐 Whole library")
            btn.setToolTip("Listing the whole music repository.\n"
                           "Click to go back to the favorites library.")
        else:
            btn.setText("⭐ Favorites")
            btn.setToolTip("Listing the favorites library.\n"
                           "Click to list the whole music repository instead.")

    def set_folder_view(self, on: bool):
        """📁 The folder tree beside the table, or the whole list alone."""
        self.folder_btn.setChecked(on)
        self.folder_pane.setVisible(on)
        self._refilter()

    def _on_folder_sort(self, action):
        mode = action.data()
        self.folders.set_sort(mode)
        self.folder_filter.setChecked(mode != "name")

    def _on_folder_btn(self, on: bool):
        self.set_folder_view(on)
        self.folderViewChanged.emit(on)

    def _on_unplanned_toggled(self, on: bool):
        # Ask MainWindow to (re)build the planned-path set, then refilter.
        self.unplannedToggled.emit(bool(on))
        self._refilter()

    def set_planned_paths(self, paths, copies=()):
        """MainWindow feeds the set of file paths already used in the open decks
        so the 🆕 Unplanned filter can hide them. `copies` are those that only
        share their music with a planned file: the folder view keeps and marks them."""
        self.planned_paths = set(paths or ())
        self.planned_copies = set(copies)
        if self.unplanned_chk.isChecked():
            self._refilter()

    def unplanned_active(self) -> bool:
        return self.unplanned_chk.isChecked()

    def planned_set_changed(self):
        """A deck changed: with 🆕 Unplanned on, ask MainWindow for the new
        planned set once the edits settle, not once per edit."""
        self.planned_timer.start()

    def _ask_for_planned_set(self):
        if self.unplanned_chk.isChecked():
            self.unplannedToggled.emit(True)

    def focus_filter(self, dance: str = "", cls: str = "", plays: str = "",
                     added: str = ""):
        """Apply one filter set from outside (📊 the gap dashboard jumps here).

        Every other filter is reset, so what lands on screen is exactly what was
        asked for — a leftover category or 🎙️ vocal filter silently eating half
        the result would be read as 'the library has nothing'."""
        self.class_combo.blockSignals(True)
        self.class_combo.set_classes([cls] if cls else [])
        self.class_combo.blockSignals(False)
        combos = ((self.dance_combo, dance),
                  (self.plays_combo, plays), (self.added_combo, added),
                  (self.vocal_combo, ""), (self.cat_combo, ""), (self.lang_combo, ""))
        for combo, value in combos:
            combo.blockSignals(True)
            idx = combo.findData(value)
            combo.setCurrentIndex(idx if idx >= 0 else 0)
            combo.blockSignals(False)
        self.kid_combo.blockSignals(True)
        self.kid_combo.set_ticked(())
        self.kid_combo.blockSignals(False)
        # Signals on: the field hides its ✖ from its own textChanged. The
        # debounce that starts is stopped; the _refilter below runs at once.
        self.filter_edit.clear()
        self.filter_timer.stop()
        for chk in (self.unplanned_chk, self.class_only_chk):
            chk.blockSignals(True)
            chk.setChecked(False)
            chk.blockSignals(False)
        self.folders.choose_all()
        if self.folded:
            self.set_folded(False)
        if plays or added:
            self.more_btn.setChecked(True)   # the filter it set must show
        self._refilter()

    def _fit_filters(self, *_):
        """All filters on one line when they fit, the ⋯ button otherwise."""
        widgets = [self.filter_edit, self.dance_combo, self.class_combo,
                   self.cat_combo, self.unplanned_chk, self.class_only_chk,
                   self.clear_btn, *self.more_filters]
        need = (sum(w.sizeHint().width() for w in widgets)
                + self.filter_spacing * (len(widgets) - 1))
        fits = need <= self.content.width()
        self._order_filters(fits)
        self.more_btn.setVisible(not fits)
        show = fits or self.more_btn.isChecked()
        # 🧹 waits behind ⋯ too: on the line it would wrap it again (Marcel).
        for w in [*self.more_filters, self.clear_btn]:
            w.setVisible(show)

    def _order_filters(self, fits: bool):
        """With room the original order, the combos first and then the
        checkboxes (Marcel). Without, the checkboxes stay on the line and
        ⋯ Filters comes last, also after the combos and the 🧹 it opened
        (hidden, they take no room)."""
        boxes = [self.unplanned_chk, self.class_only_chk]
        combos = [self.filter_edit, self.dance_combo, self.class_combo,
                  self.cat_combo]
        if fits:
            want = combos + self.more_filters + boxes + [self.more_btn, self.clear_btn]
        else:
            want = combos + boxes + self.more_filters + [self.clear_btn, self.more_btn]
        flow = self.filter_flow
        if [item.widget() if (item := flow.itemAt(i)) is not None else None
                for i in range(flow.count())] == want:
            return
        while flow.count():
            flow.takeAt(0)
        for w in want:
            flow.addWidget(w)

    def eventFilter(self, obj, ev):
        if obj is self.content and ev.type() == QEvent.Type.Resize:
            self._fit_filters()
        return super().eventFilter(obj, ev)

    def _sync_more_btn(self):
        """⋯ Filters, with the count of the filters behind it that are set."""
        n = sum(1 for c in (self.vocal_combo, self.plays_combo, self.added_combo,
                            self.lang_combo)
                if c.currentIndex() > 0) + bool(self.kid_combo.ticked())
        self.more_btn.setText(i18n.t("⋯ Filters (%d)") % n if n else i18n.t("⋯ Filters"))

    def _refilter(self):
        self._sync_more_btn()
        text = self.filter_edit.text().strip().lower()
        dance = self.dance_combo.currentData() or ""
        classes = set(self.class_combo.classes())
        some_classes = 0 < len(classes) < self.class_combo.count() - 1
        vocal = self.vocal_combo.currentData() or ""
        cat = self.cat_combo.currentData() or ""
        plays = self.plays_combo.currentData() or ""
        added = self.added_combo.currentData() or ""
        added_after = time.time() - int(added) * 86400 if added else None
        stale_before = (date.today().year - int(plays[-1])) if plays.startswith("stale") else None
        unplanned_only = self.unplanned_chk.isChecked()
        class_only = self.class_only_chk.isChecked()
        typed = without_apostrophes(text)
        folder_view = self.folder_btn.isChecked()
        if folder_view and not self.folders.shows(self.entries):
            self.folders.set_titles(self.entries)
        folder = self.folders.folder() if folder_view else ""
        # The folder view hides per file; a copy elsewhere stays, marked.
        hidden = self.planned_paths - self.planned_copies if folder_view \
            else self.planned_paths
        self.marked = self.planned_copies if folder_view and unplanned_only else set()
        sung = self._lyrics_hits(text)
        sung_in = self._sung_in(self.lang_combo.currentData() or "")
        kids = self.kid_combo.ticked()
        known_for_kids = self._known_for_kids(kids) if kids else set()
        fp_of = self.fp_of   # None: no title's lyrics or verdict can be known
        rows = []
        for e in self.folders.titles(folder) if folder else self.entries:
            if unplanned_only and path_key(e.path) in hidden:
                continue
            if plays:
                pop = e.popularity or 0
                if stale_before is not None:
                    # Played, but the newest playlist carrying it is that old.
                    # An undated play history says nothing — don't call it stale.
                    if not pop or not e.last_played or e.last_played > stale_before:
                        continue
                elif (
                    (plays == "never" and pop)
                    or (plays == "rare" and not (1 <= pop < PROVEN_MIN_PLAYS))
                    or (plays == "proven" and pop < PROVEN_MIN_PLAYS)
                ):
                    continue
            if added_after is not None and (e.added or 0) < added_after:
                continue
            if cat == "turnier":
                if is_non_turnier(e):
                    continue       # 🏆 only what generation draws from
            elif cat and library_category(e) != cat:
                continue           # a specific non-tournament category
            if dance.startswith("grp:"):
                # Style group (Standard / Latin): keep any dance of that style.
                if (e.dance or "") not in self.STYLE_DANCES.get(dance[4:], ()):
                    continue
            elif (dance and e.dance != dance
                    # Social dances (Forró, Salsa, …) carry no dance code — they
                    # are labelled via other_genre; match that against the combo.
                    and (e.other_genre or "") != DANCE_NAMES.get(dance, dance)):
                continue
            classes_ok = getattr(e, "classes_ok", None)
            if classes and classes_ok and classes.isdisjoint(classes_ok):
                continue
            # Untagged competition titles show only under all classes.
            if ((class_only or some_classes) and not classes_ok
                    and e.dance in TEMPO_RANGES):
                continue   # social dances have no classes — they stay
            # Tag/filename marker first, then the learned audio probability
            # (planner.music.vocals) for the untagged rest.
            if vocal and entry_is_instrumental(e) != (vocal == "instr"):
                continue
            if sung_in is not None and (fp_of is None or fp_of(e.path) not in sung_in):
                continue
            if kids and (fp_of is None or fp_of(e.path) not in known_for_kids):
                continue
            if text:
                hay = self.search_texts.get(id(e))
                if hay is None:
                    hay = self.search_texts[id(e)] = self._search_text(e)
                if typed not in hay and not (sung and fp_of is not None and fp_of(e.path) in sung):
                    continue
            rows.append(e)
        self._populate(rows, self._keep_state())
        self.state_timer.start()
        self.count_lbl.setText(
            i18n.t("(%d/%d tracks)") % (len(rows), len(self.entries))
            if self.entries else "")

    def _search_text(self, e: MusicEntry) -> str:
        """What the search box matches, lower case. The file name too: the
        card, the log and the deck name a title by its file, and that is what
        gets typed here. The album too: "Very Ballroom" is often only in the tag.
        Without apostrophes, as they are typed or left out at will."""
        return without_apostrophes(" ".join(filter(None, (
            e.title, e.path.stem, getattr(e, "tag_artist", None),
            getattr(e, "tag_title", None), getattr(e, "tag_album", None),
            *(getattr(e, "comment_tags", None) or ()))))).lower()

    def _forget_filter_sources(self):
        """The kept languages, kid verdicts and search texts are read again on
        the next refilter: the titles or what is known about them changed."""
        self.sung_langs = None
        self.kid_sets.clear()
        self.search_texts.clear()

    def lyrics_search(self) -> str:
        """📝 What the search box looks for in the lyrics, "" when it does not."""
        return self.filter_edit.text().strip() if self.lyrics_btn.isChecked() else ""

    def _lyrics_hits(self, text: str) -> set[str]:
        """The fingerprints whose lyrics sing `text`, when 📝 Lyrics is ticked."""
        if not text or self.fp_of is None or not self.lyrics_btn.isChecked():
            return set()
        return lyrics_store.search_typed(text)

    def _sung_in(self, lang: str) -> set[str] | None:
        """🗣 The fingerprints sung in `lang` ("other": in a language the
        combo has no entry of); None when no language is chosen."""
        if not lang:
            return None
        if self.fp_of is None:
            return set()
        named = {self.lang_combo.itemData(i) for i in range(self.lang_combo.count())}
        if self.sung_langs is None:
            self.sung_langs = lyrics_store.languages()
        return {fp for fp, sung in self.sung_langs.items()
                if sung == lang or (lang == "other" and sung not in named)}

    def _known_for_kids(self, kids: list[str]) -> set[str]:
        """🧒 The fingerprints with one of the verdicts ticked ("fine",
        "maybe", "unsuitable"); an unanalysed title is in none."""
        key = tuple(sorted(kids))
        if key not in self.kid_sets:
            self.kid_sets[key] = kid_verdict.with_verdict(
                *(KID_FILTER_VERDICTS[k] for k in kids))
        return self.kid_sets[key]

    def _keep_state(self) -> set[str]:
        """The selected paths for `_populate` to put back (#75), those a
        running fill has not reached included."""
        selected = {str(self.row_path(i.row()))
                    for i in self.table.selectionModel().selectedRows()}
        return selected | self.unwritten_picks | self.wanted_paths

    def _on_sort_changed(self, *_):
        """A header click: the same rows again, in the new order, keeping the
        selection and the ■ marker that Qt's own sort used to carry along."""
        self._populate(self.shown, self._keep_state())

    def refilter(self):
        """Filter the rows again: what puts a title in a category changed."""
        self._forget_filter_sources()
        self._refilter()
