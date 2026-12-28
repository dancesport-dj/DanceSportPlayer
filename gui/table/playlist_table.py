"""The playlist grid widget (drag & drop, play toggle, per-row regen).

Extracted from dancesport_gui.py (view split): PlaylistTable is the editable
song grid used by every deck and the wishlist. Shared GUI primitives come from
gui.dialogs / gui.workers; planner data types from dancesport_planner. Filling
the grid (playlist, theme, warm-up, player list, wishlist) is in
gui.table.table_load, the ↺ re-rolls in gui.table.table_regen, the columns and
the Nb. gutter in gui.table.table_columns.
"""
import itertools
import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import (
    QPoint,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QPalette,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHeaderView,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
)

from gui import screen_mode
from gui.common import (
    CUSTOM_HEADER_TIP,
    KIDS_HEADER_TIP,
    row_stripe,
    set_header_tip,
    stopwatch_header,
)
from gui.decks.running_order import RunningOrder
from gui.table import table_actions, table_dnd, table_drop_rows, table_dynamic
from gui.table.number_gutter import NumberGutter
from gui.table.row_buttons import LOOK_ROLE, RowButtonDelegate
from gui.table.star_rating import StarDelegate
from gui.table.table_actions import TableActionsMixin
from gui.table.table_columns import TableColumnsMixin
from gui.table.table_dnd import TableDragDropMixin
from gui.table.table_dynamic import DynamicModeMixin
from gui.table.table_host import TableHost
from gui.table.table_load import TableLoadMixin
from gui.table.table_play_marks import PlayMarksMixin
from gui.table.table_play_start import PlayStartMixin
from gui.table.table_regen import TableRegenMixin
from gui.table.table_row_fill import RowFillMixin
from planner import i18n
from planner.generate.suggester import PlaylistSuggester
from planner.generate.warmup import warmup_code
from planner.lyrics.kids import KID_COLUMN
from planner.models import MusicEntry, RoundConfig
from planner.music.audio_cache import AudioCache
from planner.playing import play_counts
from planner.playing.play_sets import PlayValues
from planner.playlist.checks import is_final_round
from planner.terms import dance_name
from shared.columns import (
    COL_ALBUM,
    COL_ARTIST,
    COL_BPM,
    COL_CLASS,
    COL_COMMENT,
    COL_CUSTOM,
    COL_DANCE,
    COL_FILE,
    COL_HEAT,
    COL_KIDS,
    COL_LEN,
    COL_PLAY,
    COL_PLAYS,
    COL_POP,
    COL_RATING,
    COL_REGEN,
    N_COLS,
)

log = logging.getLogger("dancesport.gui.playlist_table")
# A cell the undo flash tinted carries the key of the colour it gets back:
# (flash token, row, column), so two flashes that overlap never share a key.
FLASH_ROLE = Qt.ItemDataRole.UserRole + 45
FLASH_TOKENS = itertools.count(1)


class _MarkSelectionDelegate(QStyledItemDelegate):
    """Selecting a marked song highlights the row in ORANGE — the same full-row,
    opaque selection the rest of the grid draws in blue, just recoloured. We swap the
    palette's Highlight brush to orange for marked + selected cells and let the normal
    style paint it, so every column of the row is covered (not a single cell)."""

    SEL = QColor(232, 126, 14)   # orange counterpart of the default blue selection
    PIN_SEL = QColor(140, 82, 196)   # …and the lila one of a 📌 pinned row

    def __init__(self, table: PlaylistTable):
        super().__init__(table)
        self.table = table

    def paint(self, painter, option, index):
        sel = None
        if option.state & QStyle.StateFlag.State_Selected:
            row = index.row()
            sel = (self.SEL if self.table.is_row_marked(row)
                   else self.PIN_SEL if self.table.is_row_pinned(row) else None)
        if sel is not None:
            opt = QStyleOptionViewItem(option)
            self.initStyleOption(opt, index)
            opt.palette.setColor(QPalette.ColorRole.Highlight, sel)
            super().paint(painter, opt, index)
        else:
            super().paint(painter, option, index)


# ─────────────────────────────────────────────────────────────────────────────
# Playlist Table
# ─────────────────────────────────────────────────────────────────────────────
class PlaylistTable(PlayStartMixin, PlayMarksMixin, RowFillMixin, TableColumnsMixin,
                    TableRegenMixin, TableLoadMixin, TableDragDropMixin,
                    DynamicModeMixin, TableActionsMixin, QTableWidget):
    """Shows the suggested playlist; supports drag-and-drop (file URIs)."""

    focused = Signal(object)  # emitted (self) when this table gains focus
    playRequested = Signal(object)  # emitted (self) right before this deck starts playing
    saveRequested = Signal(object)  # emitted (self) when "Save as M3U…" is chosen
    saveToTournamentsRequested = Signal(object)  # … "Save and add to Tournaments…"
    cleared = Signal(object)  # emitted (self) when DEL on the header wipes the deck
    loaded = Signal(object)  # emitted (self) when a whole playlist lands in this table
    dynamicChanged = Signal(object)  # emitted (self) when the deck flips static⇄dynamic

    def __init__(self, parent=None):
        super().__init__(0, N_COLS, parent)
        self._init_state()
        self._build_drag_overlays()
        self._build_advance_button()
        # Tracks already played this session (playing mode greys them out).
        self.played_paths: set = set()
        self.played_saved: dict[tuple[int, int], QBrush] = {}
        # Undo flash: the brush each tinted cell gets back, by its FLASH_ROLE key.
        self.flash_saved: dict[tuple[int, int, int], QBrush] = {}
        # 🔍 Find in list: the rows the last search tinted, and the backgrounds
        # to put back when the next search runs or the rows are rebuilt. The
        # query is kept too, so only the SAME search steps to its next match.
        self.find_rows: list[int] = []
        self.find_saved: dict[tuple[int, int], QBrush] = {}
        self.last_find_query: tuple[str, str] | None = None
        self.find_bar = None     # 🔍 made on the first Ctrl+F
        # Songs the user flagged "for potential replace" (dynamic decks), keyed by file
        # path so the orange mark survives structural re-renders. Persisted per deck
        # in the autosave/undo snapshot ("marked" key of _serialize_playlist_state).
        self.marked_paths: set = set()
        # 📌 Pinned titles, keyed by path like the marks: the ↻ / ↺ re-rolls of
        # their round or dance leave them where they are. Persisted per deck
        # ("pinned" key of the snapshot).
        self.pinned_paths: set = set()
        # Live Check-Music marks: (path, slot) → issue text, recomputed after
        # every grid edit (refresh_issue_marks). Keyed by path AND slot: red
        # survives re-renders, yet the same title planned in two rounds is red
        # only where its issue is (the short Paso Doble is a final-only rule).
        self.issue_slots: dict[tuple, str] = {}
        # The same marks per path, for "how many titles came up red".
        self.issue_paths: dict[str, str] = {}
        # ↩ Resume marks: path → position in ms where the title was left. Session
        # only (the player owns the dict), keyed by path so the badge survives
        # re-renders. Only marked titles get one.
        self.resume_marks: dict[str, int] = {}
        # 📨 Files a guest asked for, and the letter icon their title wears
        # (handed in by the desk: the presenter's own glyph).
        self.wish_marks: set[str] = set()
        self.wish_icon = None
        # Custom delegate so a marked row's orange shows through the selection colour.
        self.setItemDelegate(_MarkSelectionDelegate(self))

        # Collapsible headers: maps a managed row → its round / dance header row, so a
        # collapsed header hides all rows beneath it. Rebuilt on every load().
        self.row_round_hdr: dict[int, int] = {}
        self.row_dance_hdr: dict[int, int] = {}
        self.round_hdr_rows: set = set()
        self.dance_hdr_rows: set = set()
        self.dance_hdr_dance: dict[int, str] = {}   # dance header row → dance code
        self.row_round_name: dict[int, str] = {}    # header row → its round name
        self.collapsed: set = set()
        self.hdr_base_text: dict[int, str] = {}
        self.hdr_plain_text: dict[int, str] = {}   # strips that do not fold
        self.theme_label = ""   # what a theme list's header names it
        # Which column of a header row currently carries its label - the leftmost
        # one, which changes when the operator drags a column elsewhere.
        self.hdr_text_col: dict[int, int] = {}

        self._build_columns()
        self._build_headers()
        self._configure_view()

    def _init_state(self):
        """The list's own state: its modes, the window's callbacks, the play cursor."""
        # The glide of the auto-play scroll, built on first use and reused after.
        self.scroll_anim = None
        # The .m3u this list was loaded from or last saved to (📂 Show in Explorer
        # on the header, 🖼 the playlist's own cover); None = never a file.
        self.m3u_path: Path | None = None
        # Flat scratch list (the Wishlist) instead of a rounds/heats grid: drops
        # append a row instead of replacing a slot.
        self.flat_mode = False
        # Dynamic mode: drops BUILD the rounds/heats grid (vs static decks generated
        # from the combos, where a drop just replaces one slot). Per-deck — deck 1 can
        # stay static while deck 2 is dynamic.
        self.dynamic = False
        self.dynamic_capacity: list[int] = []   # heats/round pattern, e.g. [6,3,2,1]
        self.dynamic_dances: list[str] = []     # column order (first-placed first)
        # Final-round backups stacked under a slot: (round_name, h_idx, d_idx) → entries.
        self.dynamic_backups: dict[tuple[str, int, int], list[MusicEntry]] = {}
        # Dances explicitly removed from a single round (round_name → {dance codes}); that
        # round skips rendering them even though the deck still has the column elsewhere.
        self.round_skip_dances: dict[str, set] = {}
        # Stacked 📅 day-plan deck: round_name → {"comp", "cls", "style"} so each
        # round keeps its own competition's class/style for ↺ and export split.
        self.round_ctx: dict[str, dict] = {}
        # Compact view: skip the per-dance header rows (the Dance column already names
        # each row's dance), so a round lists its songs straight under its header.
        self.compact = False
        # No grouping at all: on top of the dance headers, drop the round / ─── section
        # headers too, so the list is one flat run of songs (party playlists mostly).
        self.nogroup = False
        # 🔢 Numbers view: the Nb. column (vertical header) counts the titles.
        self.numbered = False
        # Warm-up ("Eintanzen") list: a flat, own-category list whose rows carry a
        # 'warmup' tag so ↺ re-rolls a timbre-matched, TSO-conform track of the same
        # dance and a drop can replace a slot (set by load_warmup).
        self.warmup = False
        self.warmup_style = ""
        self.warmup_class = ""
        self.warmup_relax = True
        self.heat_plan: list = []   # competition training: [(round, heats, songs)]
        self.warmup_label = ""
        # Player-only install: this deck holds the flat running order of the
        # evening (set by load_player_list). It rides on the warm-up list's
        # machinery — free reorder, a drop lands where it was dropped — and its
        # ─── strips head the rounds it plays out (path → round name below), or
        # each run of a dance when no round could be derived.
        self.player_list = False
        self.player_sections: dict[str, str] = {}
        # Row → "Heat 2" in such a list, derived from its order (_paint_player_heats).
        self.player_heat_text: dict[int, str] = {}
        # Row → round while load_warmup builds a running order (its strips').
        self.loading_rounds: dict[int, str] | None = None
        # Set by MainWindow on decks: returns the current "6-3-2-1" Rounds-field pattern,
        # used as the capacity when an empty deck turns dynamic on its first drop.
        self.capacity_provider: Callable[[], list[int]] | None = None
        self.row_meta = RunningOrder()
        self.playlist: dict | None = None
        self.suggester: PlaylistSuggester | None = None
        self.cache: AudioCache | None = None   # set by MainWindow for chained drops
        # The last wishlist drop: the titles it added, and how many it skipped
        # as held already (insert_drop_files).
        self.drop_added: list[MusicEntry] = []
        self.drop_held = 0
        self.dance_class = "C"
        self._style = "Latin"
        self.play_cb = None
        self.seek_cb = None   # set by MainWindow: fn(delta_ms) seeks the player
        # Set by MainWindow: fn() → configured play length in s; tracks shorter than
        # this get an orange ⏱ cell. None/0 → no flagging.
        self.short_secs_cb: Callable[[str, str], int] | None = None   # dance, round → length
        # Set by MainWindow: fn(entry) → seconds the track will really PLAY once
        # the 🔇 stillness skip has cut the dead air off its edges, or None when
        # the track was never probed. Reported in the cell's tooltip whenever it
        # differs from the file's length, flagged or not.
        self.play_secs_cb: Callable[[MusicEntry], int | None] | None = None
        # Longest single edge of stillness, in seconds — what decides the amber ⏱
        # (see planner.playlist.checks.FLAG_EDGE_SILENCE).
        self.edge_silence_cb: Callable[[MusicEntry], float] | None = None
        # The play cursor: the id of the placement that plays (Row.uid), and
        # the row it was last found on. See current_play_row.
        self.play_uid: int | None = None
        self.play_hint = -1
        # True only while `loaded` fires after a load() that took the playing
        # title out of this deck: the desk still has to know the music came
        # from here, though the marker is gone (see _stop_if_playing_from).
        self.play_dropped = False
        self.use_timbre: bool = True
        self.round_pools_by_name: dict[str, list[MusicEntry]] = {}
        # Last load() arguments, kept so the table can re-render itself (e.g. after
        # a dance-header drag reorders the dance columns of a STATIC deck).
        self.loaded_dances: list[str] = []
        self.loaded_rounds: list[RoundConfig] = []
        self.drag_src_rows: list[int] = []   # song rows of an in-flight internal drag
        self.dance_drag: str | None = None   # dance code of an in-flight header drag
        self.hdr_press: tuple[int, QPoint] | None = None   # pressed dance header (row, pos)
        # Notified (by MainWindow) after every grid edit so the working playlist can
        # be autosaved. Set via set_change_callback(); fired through notify_changed().
        self.change_cb: Callable[[], object] | None = None
        # Replaced slots waiting for their one deferred repaint (_repaint_slots).
        self.slot_repaints: list = []

    def _build_drag_overlays(self):
        """Drag auto-scroll, the drop line / row highlight and the playing-row marker."""
        # Edge auto-scroll while a drag is held near the top/bottom of the viewport.
        self.autoscroll_dir = 0
        self.autoscroll_speed = self.AUTOSCROLL_MIN_PX
        self.autoscroll_timer = QTimer(self)
        self.autoscroll_timer.setInterval(40)
        self.autoscroll_timer.timeout.connect(self._drag_autoscroll)

        # Red drop-indicator line (UltraMixer-style) painted between rows while a
        # Wishlist drag hovers, marking the exact insert position. It's a child of
        # the viewport so it draws over the rows; hidden whenever no drag is active.
        self.drop_line = QFrame(self.viewport())
        self.drop_line.setFrameShape(QFrame.Shape.HLine)
        self.drop_line.setStyleSheet("background:#e53935; border:none;")
        self.drop_line.setFixedHeight(1)
        self.drop_line.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.drop_line.hide()
        # Deck (rounds/heats grid) drops REPLACE one slot, so instead of a gap line
        # we highlight the whole target row the track would land on.
        self.drop_row_hl = QFrame(self.viewport())
        self.drop_row_hl.setStyleSheet(
            "background:rgba(229,57,53,45); border:2px solid #e53935;")
        self.drop_row_hl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.drop_row_hl.hide()
        # Playing-mode marker: a blue twin of the red replace-highlight that
        # sits on the row currently playing (enabled by MainWindow per mode).
        self.play_row_hl = QFrame(self.viewport())
        self.play_row_hl.setStyleSheet(
            "background:rgba(21,101,192,40); border:2px solid #1565c0;")
        self.play_row_hl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.play_row_hl.hide()
        self.play_hl_enabled = False

    def _build_advance_button(self):
        """The ⏭/✋ auto-advance switch the deck box lays out next to Σ."""
        # ⏭/✋ auto-advance switch: the difference between a round running by
        # itself and every title started by hand, and it gets flipped between
        # heats — so it sits on every deck instead of only on the play panel.
        # The SETTING is MainWindow's; this button only reads and flips it,
        # which is why all decks show the same state.
        #
        # It is built here but laid out by the deck box, which puts it in the
        # same bar as the Σ song counter (`advance_toggle()`). It floated in the
        # viewport's corner before, and there it lay ON the playlist: covering
        # the bottom rows, and parked across the middle of the list as soon as
        # the rows scrolled under it.
        self.advance_get: Callable[[], bool] | None = None
        self.advance_set: Callable[[bool], None] | None = None
        # This list's OWN play values (`play_set()`'s keys plus `tso`), None
        # until the window first gives it some — see `_list_vals` there. One
        # player, several lists: the party list runs full length and
        # hands-free while the round beside it cuts at 1:30.
        self.play_vals: PlayValues | None = None
        # What this list stood on before 🎉/🏆 was pressed on it: the way back
        # when the lit set is clicked off (`_leave_set`). Never saved.
        self.before_set: dict | None = None
        # Whether the switch is wanted — asked instead of the button's own
        # isVisible(), which is False for as long as the WINDOW is unmapped and
        # would leave a deck wired during start-up with no caption at all.
        self.advance_on = False
        # Whether this is the list a title was last started from — the one
        # whose switch decides what follows. Every deck has a switch, and
        # flipping the one beside it changed nothing on the floor.
        self.advance_live = False
        # Parented to the table until a bar adopts it: a parentless QPushButton
        # is a top-level window and would flash up as one.
        self.advance_btn = QPushButton("", self)
        self.advance_btn.setObjectName("AdvanceCorner")
        self.advance_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        # The decks keep the keyboard: Space plays, Ctrl+←/→ seeks.
        self.advance_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        # Sized and coloured like the Σ badge it stands next to, so the two
        # read as one bar rather than a badge with a button dropped beside it.
        self.advance_btn.setStyleSheet(
            "#AdvanceCorner { background:#eef3fb; color:#2c4a73;"
            " border:1px solid #c9d6ea; border-radius:4px;"
            " padding:2px 8px; font-size:11px; font-weight:bold; }"
            "#AdvanceCorner:hover { background:#d6e6fa; }"
            "#AdvanceCorner[live=\"true\"] { background:#c6daf5; color:#1f3a5f;"
            " border-color:#7a9ccc; }"
            "#AdvanceCorner[live=\"true\"]:hover { background:#b5cef0; }")
        self.advance_btn.clicked.connect(self._on_advance_clicked)
        self.advance_btn.hide()
        self.verticalScrollBar().valueChanged.connect(
            lambda _: self.update_play_row_hl())

    def _build_columns(self):
        """Column captions, header tooltips, cell delegates and the column-tick state."""
        self.setHorizontalHeaderLabels(
            ["Dance", "Heat", "▶", "Artist", "Title", "BPM", "⏱", "Pop", "Class", "★",
             "Custom", "Filename", "Album", "Comment", "Plays", "Kids", "↺"]
        )
        stopwatch_header(self, COL_LEN)
        set_header_tip(self, COL_LEN,
            "Track length (m:ss)\n"
            "orange = shorter than the configured play length, or 5 s or more\n"
            "of stillness at an edge that the player skips (the cell's own\n"
            "tooltip says which, and how long it really plays)"
        )
        set_header_tip(self, COL_CLASS,
            "≈  timbral similarity to round anchor\n"
            "    (only shown after running Audio Analysis)\n"
            "[D,C,…]  class tags from MP3 COMM field"
        )
        set_header_tip(self, COL_RATING,
            "Rating — click a star to set it, the last lit one again to clear it.\n"
            "Kept in the app's database; the MP3 itself is not changed."
        )
        self.setItemDelegateForColumn(COL_RATING, StarDelegate(self._on_star_clicked, self))
        buttons = RowButtonDelegate(self, self._on_row_button, self.is_row_marked)
        self.setItemDelegateForColumn(COL_PLAY, buttons)
        self.setItemDelegateForColumn(COL_REGEN, buttons)
        set_header_tip(self, COL_CUSTOM, CUSTOM_HEADER_TIP)
        set_header_tip(self, COL_PLAYS,
            "How often the title has played in the last 24 hours, in any list\n"
            "Right-click the header to reset the counters"
        )
        set_header_tip(self, COL_KIDS, KIDS_HEADER_TIP)
        # `cb(entry, stars)` — the window stores the rating (see set_rating_callback).
        self.rating_cb: Callable | None = None
        # The header menu's reset of the 🔁 play counters — the window owns them.
        self.play_counts_cb: Callable[[], None] | None = None
        self.played_reset_cb: Callable[[], None] | None = None
        # Which kind of list this table is — "playlist" (a deck), "wishlist" or
        # "party" (the Eintanzen panel). Set by the window that builds them; the
        # column ticks are remembered per kind, not per table.
        self.list_kind = "playlist"
        self.columns_cb: Callable[[str, list], None] | None = None
        self.widths_cb: Callable[[str, dict], None] | None = None
        self.order_cb: Callable[[str, list], None] | None = None
        self.dance_cb: Callable[[str, bool], None] | None = None
        self._short_dances = False             # Dance column: "LW", not "Langsamer Walzer"
        self.col_width: dict[int, int] = {}   # width a column had when it was hidden
        self.filling = False                  # guard: our own resizes are not the user's
        # A drag arrives a pixel at a time — save it once, when it comes to rest.
        self.width_timer = QTimer(self)
        self.width_timer.setSingleShot(True)
        self.width_timer.setInterval(400)
        self.width_timer.timeout.connect(self.notify_widths)

    @property
    def song_row_height(self) -> int:
        """A song row: 24 px, 22 under 📐 Compact."""
        return 22 if screen_mode.compact() else 24

    def apply_row_height(self):
        """Give the song rows the current 📐 height; headers keep theirs."""
        height = self.song_row_height
        for r in range(self.rowCount()):
            if self.row_meta.at(r) is not None:
                self.setRowHeight(r, height)

    def _build_headers(self):
        """Column widths and resizing, the column menu and the Nb. number column."""
        hh = self.horizontalHeader()
        # Every column is user-resizable (drag the handles) — Interactive throughout
        # with seeded default widths, exactly like the library browser. Title was the
        # one exception, on Stretch so it soaked up the leftover width; Qt does not
        # let a stretched section be dragged, so its handle was the one that did
        # nothing. It is Interactive like the rest now and `_fill_title_column` does
        # the soaking up — on a table resize, and when a neighbour is dragged.
        hh.setMinimumSectionSize(24)
        for c in range(N_COLS):
            hh.setSectionResizeMode(c, QHeaderView.ResizeMode.Interactive)
        for c, w in ((COL_DANCE, 80), (COL_HEAT, 56), (COL_PLAY, 30),
                     (COL_ARTIST, 150), (COL_BPM, 52), (COL_LEN, 48),
                     (COL_POP, 50), (COL_CLASS, 60), (COL_RATING, 72),
                     (COL_CUSTOM, 90), (COL_FILE, 220), (COL_ALBUM, 180),
                     (COL_COMMENT, 180), (COL_PLAYS, 50), (COL_KIDS, 52),
                     (COL_REGEN, 30)):
            self.setColumnWidth(c, w)
        hh.sectionResized.connect(self._on_section_resized)
        # Drag a header to reorder the columns, like the library's; the window
        # keeps the order per KIND of list, as it does the ticks and widths.
        self.set_column_order(self.DEFAULT_ORDER)
        hh.setSectionsMovable(True)
        hh.sectionMoved.connect(self._on_section_moved)
        # Right-click the header → tick the columns this KIND of list shows.
        hh.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        hh.customContextMenuRequested.connect(self._show_column_menu)

        self.gutter = NumberGutter(self, self.song_number_label,
                                   lambda: len(self.row_meta.song_rows()),
                                   self.notify_widths)
        self.nb_label = self.gutter.label
        self.nb_grip = self.gutter.grip

    def _configure_view(self):
        """Selection, drag-and-drop, scrolling and the click / double-click wiring."""
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setDragEnabled(True)
        # DragDrop (not DragOnly): rows still drag OUT to VLC/Explorer, and tracks
        # dragged from the Similar-Tracks window can be dropped ONTO a row to replace it.
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        # Pixel (not per-item) scrolling so the edge auto-scroll during a drag can
        # move in small, fine-grained steps near the boundary instead of jumping a
        # whole row per tick — lets the user ease onto the exact drop point.
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        # Disable Qt's built-in drag auto-scroll: it ran ALONGSIDE our own
        # proportional one (below), doubling the speed near the edge and making the
        # drop point hard to hit. Our _drag_autoscroll is now the only one, so the
        # behaviour is identical and controllable across every deck / wishlist /
        # warm-up list (all PlaylistTable).
        self.setAutoScroll(False)
        self.setAlternatingRowColors(False)
        self.setShowGrid(False)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        # Double-click a row → play it, or — while planning, ⚙ setting, off by
        # default — open the file in the system's default music player.
        # Handled in mouseDoubleClickEvent, NOT via cellDoubleClicked — see there.
        # Single-click a round / dance header → collapse or expand it.
        self.cellClicked.connect(self._on_header_click)
        # Double-click a column header → sort by that column: the Wishlist and a
        # deck in ✋ free order, which are lists. A rounds/heats grid ignores it —
        # its rows ARE the running order. Doing it again flips the direction.
        # Double, not single: a header takes single clicks for resizing and for
        # dragging a column, and a list that reorders itself under a stray click
        # is a list you have to undo.
        self.horizontalHeader().setSectionsClickable(True)
        self.horizontalHeader().sectionDoubleClicked.connect(
            self._on_header_section_double_clicked)
        self.flat_sort_col = -1
        self.flat_sort_desc = False

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.focused.emit(self)

    def mousePressEvent(self, event):
        # A click selects this list even when it already has focus: code can
        # put the play panel on another list without moving focus, and then
        # no focusIn comes. Without focus, the press gives it and focusIn emits.
        if self.hasFocus():
            self.focused.emit(self)
        super().mousePressEvent(event)

    @property
    def host(self) -> TableHost:
        """The window around this table: everything the table asks of it."""
        return TableHost(self)

    def player_only(self) -> bool:
        """True where this install runs the music but never plans it (⚙ app mode
        'player'). A deck there has no static/dynamic choice to make — the toggle
        is hidden and every drop ADDS the title to the list, the way any media
        player behaves."""
        return self.host.player_only()

    def pauses_on_stop(self) -> bool:
        """True at the desk: there the row's button PAUSES the running title
        instead of unloading it. Playing mode has the big player's ⏯ right next
        to the grid, the track keeps its position, and a resume is instant — the
        two buttons must mean the same thing. A planning-mode preview is
        throw-away, so it keeps the plain stop that frees the file."""
        return bool(self.play_hl_enabled and self.host.has_big_player())


    def clear_rows(self):
        """Empty the list: the widget's rows and the running order behind them,
        together. One without the other leaves rows the code still reads."""
        self.setRowCount(0)
        self.row_meta.clear()

    def adopt_row_ids(self, placements):
        """Hand the rows, built anew from outside, the ids their titles had in
        `placements` (RunningOrder.adopt): one by one when the same titles
        stand in the same order, which also tells two copies of a file apart."""
        paths = [path for _uid, _entry, path, _slot in placements]
        same = paths == [m.path_str for m in self.row_meta.songs()]
        self.row_meta.adopt(placements, [uid for uid, *_ in placements] if same else None)

    def clear_deck(self):
        """Empty the list and all it stood for: heat grid, mode, spares, the
        stacked context, marks, pins and its file. What stays behind here comes
        back with the next drop."""
        self.clear_rows()
        self.playlist = None
        # Wiping a deck also drops its dynamic mode back to the default (static).
        self.dynamic = False
        self.dynamic_capacity = []
        self.dynamic_dances = []
        self.dynamic_backups = {}
        self.round_ctx = {}
        self.round_skip_dances = {}
        # …and its 🔁 "potential replace" marks, so a later restore/refill can't
        # resurrect orange rows the wipe was supposed to clear.
        self.marked_paths = set()
        self.pinned_paths = set()
        self.m3u_path = None   # an empty deck is no file any more
        # A blanked deck has no committed competition style — so the first track
        # dropped in defines it and the cross-style guard doesn't fire spuriously
        # against a stale "Latin"/"Standard" left over from the cleared list.
        self._style = ""

    def set_change_callback(self, cb: Callable[[], object] | None):
        """Register a callback fired after every grid edit (for autosave)."""
        self.change_cb = cb

    def notify_changed(self):
        if self.change_cb is not None:
            try:
                self.change_cb()
            except Exception as exc:
                log.warning("💾 Change callback failed — autosave may be stale: %s", exc)
        # Live Check-Music marks follow every grid edit: a red row clears the
        # moment its issue is resolved (track replaced, spread evened out, …).
        try:
            self.refresh_issue_marks()
        except Exception:
            logging.exception("⚠ issue-mark refresh failed")

    def _compute_issue_marks(self, probe_rows=()) -> dict[int, list[str]]:
        """Instant Check-Music over the whole grid: per-track problems (⚡ tempo,
        🐢/🐇 TSO takt, ⏱ play length — via the window's track_issues) plus the
        heat-tempo evenness of every (round, dance) column. Returns {row: [msg]};
        ffmpeg silence probing only for `probe_rows` (freshly dropped files)."""
        host = self.host
        if self.playlist is None or not host.can_check_tracks():
            return {}
        out: dict[int, list[str]] = {}
        cols: dict[tuple, list] = {}   # (round_name, d_idx) → [(row, takt)]
        for r, m in self.row_meta.numbered():
            e = m.entry
            if m.theme or m.backup or not m.round_name:
                continue
            try:
                trk = host.track_issues(
                    e, probe_silence=(r in probe_rows),
                    in_final=is_final_round(m.round_name, m.tier))
            except Exception as exc:
                # Every grid edit runs this: debug, not a warning per edit.
                log.debug("⚠ No issue check for %s: %s", e.path, exc)
                trk = []
            if trk:
                out[r] = [i18n.t("“%s” — %s") % (e.title, '; '.join(trk))]
            takt = host.entry_takt(e)
            if takt:
                cols.setdefault((m.round_name, m.d_idx), []).append((r, takt))
        for (rname, _d), pairs in cols.items():
            vals = [t for _, t in pairs]
            if len(vals) >= 2 and max(vals) - min(vals) > 1:
                dance = self.row_meta[pairs[0][0]].dance
                msg = (i18n.t("🧩 “%s” %s heats differ by %d takte (allowed: 1)")
                       % (rname, dance_name(dance, dance), max(vals) - min(vals)))
                for r, _ in pairs:
                    out.setdefault(r, []).append(msg)
        return out

    def refresh_issue_marks(self, probe_rows=()) -> dict[int, list[str]]:
        """Re-evaluate the live Check-Music marks and repaint the rows whose
        state changed: offenders turn RED (kept until resolved), resolved rows
        get their normal striping back. Returns {row: [messages]} for toasts."""
        issues = self._compute_issue_marks(probe_rows)
        new: dict[tuple, str] = {}
        for r, msgs in issues.items():
            m = self.row_meta[r]
            if m.path_str:
                new[m.issue_key()] = "\n".join(msgs)
        # getattr: a stand-in table built without __init__ starts with none.
        old = getattr(self, "issue_slots", {})
        if new != old:
            self.issue_slots = new
            self.issue_paths = {path: text for (path, _slot), text in new.items()}
            for r, m in self.row_meta.numbered():
                if not m.path_str or m.theme:
                    continue
                key = m.issue_key()
                if old.get(key) != new.get(key):
                    self._refill_row(r, m)
        return issues

    def set_resume_marks(self, marks: dict[str, int]) -> None:
        """Show “↩ m:ss” on every row whose title carries a resume mark, and drop
        the badge from the rows that lost theirs. `marks` is the player's whole
        session dict (path → ms), so this is safe to call on every deck."""
        marks = {str(k): int(v) for k, v in (marks or {}).items()}
        old = self.resume_marks
        if marks == old:
            return
        self.resume_marks = marks
        for r, m in self.row_meta.numbered():
            p = m.path_str
            if p and old.get(p) != marks.get(p):
                self._refill_row(r, m)   # a fresh fill says ▶: it puts the ■ back

    def set_wish_marks(self, paths, icon) -> None:
        """📨 Put `icon` beside the title of every row whose file a guest
        asked for, and take it off the rows no longer asked for."""
        paths = {str(p) for p in paths}
        old, self.wish_marks = self.wish_marks, paths
        changed_icon = icon is not self.wish_icon
        self.wish_icon = icon
        for r, m in self.row_meta.numbered():
            p = m.path_str
            if p and (changed_icon or (p in old) != (p in paths)):
                self._refill_row(r, m)

    def refresh_paths(self, paths) -> int:
        """Repaint every row showing one of `paths`, and say how many that was.

        For the case the table can't see coming: the MusicEntry behind a row
        changed underneath it (a 🏷 tag re-read), while the row itself did not.
        Cheap enough to call on every deck."""
        wanted = {str(p) for p in paths}
        if not wanted:
            return 0
        # A warm-up / running-order row takes its dance from the title, and so
        # do the ─── strips and "Heat n" around it: a re-tag to another dance
        # re-cuts the whole list.
        moved = [m for _r, m in self.row_meta.numbered()
                 if m.warmup and m.path_str in wanted
                 and m.dance != (warmup_code(m.entry) or m.entry.dance or "")]
        if moved:
            self.reload_warmup(rebuild=True)
            return len(moved)
        done = flat = 0
        for r, m in self.row_meta.numbered():
            p = m.path_str
            if m.theme:
                flat += 1
            if not p or p not in wanted:
                continue
            if m.theme:
                # A wishlist / theme row: its dance is the title's own, not a
                # heat's, so a re-tag to another dance shows there.
                m.dance = m.entry.dance or ""
                bg = row_stripe(flat - 1)
            else:
                bg = self._row_base_bg(r, m)
            self.fill_song_row(r, m, bg)
            if r == self.current_play_row:
                self.sync_play_glyph()   # a fresh fill says ▶
            done += 1
        return done

    def refresh_play_counts(self):
        """Rewrite the 🔁 Plays cells: a title has just played, or the counters
        were reset. Only the text changes, so no row is filled again."""
        for r, m in self.row_meta.numbered():
            it = self.item(r, COL_PLAYS)
            if it is not None and m.entry is not None:
                plays = play_counts.count(m.entry.path)
                it.setText(str(plays) if plays else "")

    def refresh_kid_marks(self):
        """Rewrite the 🧒 Kids cells: a flag was set by hand, or a lyrics run
        ended (planner.lyrics.kids.KID_COLUMN read them again)."""
        for r, m in self.row_meta.numbered():
            it = self.item(r, COL_KIDS)
            if it is not None and m.entry is not None:
                it.setText(KID_COLUMN.mark(m.entry.path))

    def refresh_found(self, path) -> int:
        """Repaint the rows that still show `path` as missing, now it plays
        again (renamed back, drive plugged in) — a play only swaps the glyph."""
        p = str(path)
        if not any(m.path_str == p and (it := self.item(r, COL_PLAY)) is not None
                   and it.data(LOOK_ROLE) == "missing"
                   for r, m in self.row_meta.numbered()):
            return 0
        return self.refresh_paths([path])

    def flash_rows(self, rows: list[int],
                   color: QColor | None = None, msec: int = 2400):
        """Briefly tint the given rows (then restore their exact backgrounds) so the
        user can SEE which songs an undo/redo just changed. Captures each cell's
        current brush and restores it, so it works for any row type.

        Each tinted cell carries the key of its brush, and the restore looks for
        the cells by that key: a row that moved meanwhile gets its own colour
        back, and one refilled since (fresh cells, no key) keeps its new paint.
        The key holds a token of this flash: a cell a later flash took over
        belongs to that one, and keeps the brush from before both."""
        if color is None:
            color = QColor(255, 236, 160)
        rows = [r for r in rows if 0 <= r < self.rowCount()]
        if not rows:
            return
        token = next(FLASH_TOKENS)
        for r in rows:
            for c in range(self.columnCount()):
                it = self.item(r, c)
                if it is not None:
                    key = (token, r, c)
                    self.flash_saved[key] = self._brush_before_flash(it)
                    it.setData(FLASH_ROLE, key)
                    it.setBackground(color)
        first = self.item(rows[0], 0)
        if first is not None:
            self.scrollToItem(first, QAbstractItemView.ScrollHint.PositionAtCenter)
        # The table as context: a deck closed before the restore takes the timer with it.
        QTimer.singleShot(msec, self, lambda: self._end_flash(token))

    def _brush_before_flash(self, it: QTableWidgetItem) -> QBrush:
        """The cell's own brush: under a flash still running, the one it saved."""
        earlier = it.data(FLASH_ROLE)
        if earlier is not None:
            return self.flash_saved.get(tuple(earlier), it.background())
        return it.background()

    def _end_flash(self, token: int):
        for r in range(self.rowCount()):
            for c in range(self.columnCount()):
                it = self.item(r, c)
                if it is None:
                    continue
                key = it.data(FLASH_ROLE)
                if key is not None and key[0] == token:
                    it.setData(FLASH_ROLE, None)
                    it.setBackground(self.flash_saved[tuple(key)])
        self.flash_saved = {k: v for k, v in self.flash_saved.items()
                            if k[0] != token}


    # ── Collapse / expand rounds and dance sections ────────────────────────────

    def _reset_collapse_state(self):
        self.row_round_hdr = {}
        self.row_dance_hdr = {}
        self.round_hdr_rows = set()
        self.dance_hdr_rows = set()
        self.dance_hdr_dance = {}
        self.row_round_name = {}
        self.collapsed = set()
        self.hdr_base_text = {}
        self.hdr_plain_text = {}
        self.hdr_text_col = {}

    def _set_header_text(self, row: int):
        """Render a header row's label in whichever column is leftmost right
        now — with the current ▼/▶ arrow when the row collapses."""
        base = self.hdr_base_text.get(row)
        if base is not None:
            arrow = "▶" if row in self.collapsed else "▼"
            text = f"{arrow} {base}"
        else:
            text = self.hdr_plain_text.get(row)
            if text is None:
                return
        new_col = self.horizontalHeader().logicalIndex(0)
        old_col = self.hdr_text_col.get(row, 0)
        if new_col != old_col:
            self.setSpan(row, old_col, 1, 1)
            previous, now = self.item(row, old_col), self.item(row, new_col)
            if previous is not None and now is not None:
                now.setToolTip(previous.toolTip())
                previous.setToolTip("")
                previous.setText("")
            self.hdr_text_col[row] = new_col
        it = self.item(row, new_col)
        if it is not None:
            it.setText(text)
        self._span_header(row, new_col)

    def _span_header(self, row: int, first: int):
        """Give a header's label the band to run along, or it is cut at its own
        column: from the left edge up to the row's ↺, wherever that was dragged,
        and to the end on a row without one."""
        width = self.columnCount()
        if self.cellWidget(row, COL_REGEN) is not None:
            width = max(1, self.horizontalHeader().visualIndex(COL_REGEN))
        self.setSpan(row, first, 1, width)

    def _on_header_click(self, row: int, _col: int):
        if row in self.round_hdr_rows or row in self.dance_hdr_rows:
            if row in self.collapsed:
                self.collapsed.discard(row)
            else:
                self.collapsed.add(row)
            self._set_header_text(row)
            self._apply_collapse_visibility()

    def _apply_collapse_visibility(self):
        """Hide every row whose round OR dance header is collapsed; show the rest.
        A dance header itself is hidden only when its round is collapsed."""
        for r in range(self.rowCount()):
            rh = self.row_round_hdr.get(r)
            dh = self.row_dance_hdr.get(r)
            hidden = (rh in self.collapsed) or (dh in self.collapsed)
            self.setRowHidden(r, hidden)
        # Columns are user-resizable (Interactive), so there's nothing to re-fit on
        # collapse — their widths are whatever the user dragged them to.

    def collapse_all(self):
        """Collapse every round (one row per round visible)."""
        self.collapsed = set(self.round_hdr_rows)
        for r in (*self.round_hdr_rows, *self.dance_hdr_rows):
            self._set_header_text(r)
        self._apply_collapse_visibility()

    def expand_all(self):
        """Expand every round and dance section."""
        self.collapsed = set()
        for r in (*self.round_hdr_rows, *self.dance_hdr_rows):
            self._set_header_text(r)
        self._apply_collapse_visibility()


    # ── Play / stop toggle ────────────────────────────────────────────────────


# Late-bind the concrete class into the mixin modules: their methods
# isinstance-check drag sources against PlaylistTable, but a top-level import
# there would be circular. Module globals resolve at call time, so this is
# all they need.
table_dnd.PlaylistTable = PlaylistTable
table_drop_rows.PlaylistTable = PlaylistTable
table_dynamic.PlaylistTable = PlaylistTable
table_actions.PlaylistTable = PlaylistTable
