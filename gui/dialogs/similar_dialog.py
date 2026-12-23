"""The Similar-Tracks dialog (timbre / embedding ranked matches for one song).

Extracted 1:1 from gui/dialogs/__init__.py in the big-module split; gui.dialogs
re-exports the class(es), so existing importers keep working unchanged."""
import html
import logging
from datetime import date
from pathlib import Path

from PySide6.QtCore import (
    Qt,
)
from PySide6.QtGui import (
    QKeySequence,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
)

import planner.config
from gui.analysis_workers import EmbeddingIndexWorker, EmbeddingRankWorker, SimilarFromFileWorker
from gui.common import (  # noqa: F401  (shared primitives)
    C_DANCE_BG,
    C_DANCE_FG,
    C_DEFAULT,
    C_NEW_FG,
    C_POP_FG,
    C_ROUND_BG,
    C_ROUND_FG,
    C_ROW_EVEN,
    C_ROW_ODD,
    C_SIM_FG,
    C_WARN_FG,
    PROVEN_MIN_PLAYS,
    BusyDialog,
    LoadingDialog,
    apply_taskbar_icon,
    dblclick_opens_external,
    entry_tooltip,
    fmt_duration,
    fmt_track_secs,
    open_folder,
    open_in_default_player,
    reveal_in_explorer,
    sanitize_filename,
    stopwatch_header,
)
from gui.dialogs.preview import PREVIEW_NEWS, preview_over, release_decks, stop_own_preview
from gui.dialogs.similar_ranking import SimilarRankingMixin
from gui.drop_widgets import DragTable, DroppedFilesList, DropZone, MultiFileDropZone, PathListWidget  # noqa: F401
from gui.workers import adopt_running_children
from planner import i18n
from planner.event.event_plan import sounds_alike_text
from planner.models import MusicEntry
from planner.music.analysis import HAS_LIBROSA
from planner.music.song_titles import song_title_key
from planner.music.vocals import entry_is_instrumental
from planner.terms import dance_name
from shared.plain_text import plain_label
from shared.widgets import name_by_tip

log = logging.getLogger("dancesport.gui")


# ─────────────────────────────────────────────────────────────────────────────
# Similar Tracks Dialog
# ─────────────────────────────────────────────────────────────────────────────
class SimilarTracksDialog(SimilarRankingMixin, QDialog):
    """Shows the tracks most similar (by timbre) to a chosen song.

    Each row has a ▶ play button to preview the track, and the result table
    is drag-enabled so rows can be dropped straight into VLC / Explorer / etc.
    If `lib` and `cache` are supplied, a drop field lets you drop another file
    to refresh the results in place.
    """

    COLS = ["▶", "Sim", "Dance", "Title", "BPM", "⏱", "Pop"]

    # Methods served by the cached-vector ranking path (embedding_similar), as opposed
    # to the in-memory timbre metrics (gaussian_kl / librosa) served by similar_tracks.
    EMBED_METHODS = ("mert", "chroma2dftm")
    COMBINED = ("combined", "combined_mert")

    def __init__(self, source: MusicEntry | None, results, parent=None, *, play_cb=None,
                 lib=None, cache=None, same_dance=True, seek_cb=None, is_global=False,
                 wishlist_paths=None, wishlist_only=False, pick_cb=None,
                 history_title=None, fresh_only=False, round_history_cb=None,
                 round_name=None, hide_fn=None):
        super().__init__(parent)
        # Close and Esc end the window through accept() / reject(), which send
        # no closeEvent — and it still deletes itself on close.
        self.finished.connect(self._shut_down)
        PREVIEW_NEWS.stopped.connect(self._on_preview_news)
        # Tall by default so a long result list (up to 100 rows) is mostly visible without
        # scrolling — capped to ~90% of the screen so it still fits on smaller displays.
        screen = self.screen() or QApplication.primaryScreen()
        avail_h = screen.availableGeometry().height() if screen else 900
        self.resize(560, max(480, int(avail_h * 0.9)))
        self.setMinimumHeight(480)
        self.play_cb = play_cb
        self.seek_cb = seek_cb
        # Pick mode: when set, the dialog is a one-shot replacement picker — double-
        # clicking a row (or the "Use this track" button) calls pick_cb(entry) and
        # closes, instead of opening the file in the system player.
        self.pick_cb = pick_cb
        # The caller's own filter, results → results kept (🔁 Check duplicates
        # hides what its next check would flag). Applied on every render: the
        # window ranks anew as it opens and on each method switch.
        self.hide_fn = hide_fn
        # History mode ('find planned before'): a static list of tracks used in past
        # competitions for one dance + round. No source track, no similarity re-ranking
        # — just preview / drag onto the slot. `history_title` is its window title.
        self.history_title = history_title
        self.row_entries: list = []
        self.cur_row = -1
        self.lib = lib
        self.cache = cache
        self._source = source
        self.same_dance = same_dance
        self.is_global = is_global
        self._init_wishlist_match(wishlist_paths, cache)
        # 📜 Round history: called once, on the first tick of the checkbox, for the
        # (paths, title keys) past competitions played in the source slot's round.
        self.round_history_cb = round_history_cb
        self.round_history: tuple[set, set] | None = None
        self.all_results = list(results)   # unfiltered; dedup is applied on render
        self.paths = []
        self.base_playing = False
        self.started: Path | None = None   # the title this window put on the player
        self.worker: SimilarFromFileWorker | None = None
        self._busy: BusyDialog | None = None
        # Deep-embedding (MERT / Chroma) ranking state
        self.method = "gaussian_kl"        # "gaussian_kl" | "librosa" | "mert" | "chroma2dftm" | "combined" | "combined_mert"
        self.sound = {}                    # the SoundAlike behind each combined method, built on first use
        self.method_lbl: QLabel | None = None
        self.emb_store = None
        self.idx_worker: EmbeddingIndexWorker | None = None
        self.rank_worker: EmbeddingRankWorker | None = None
        self.emb_busy: BusyDialog | None = None

        lyt = QVBoxLayout(self)

        self._build_head(lyt, source)
        self._build_behavior_box(lyt, lib)
        self._build_wishlist_box(lyt, wishlist_only)
        self._build_round_box(lyt, round_history_cb, history_title, round_name)
        self._build_method_row(lyt, lib, cache, history_title)
        self._build_dedup_box(lyt, is_global)
        self._build_instr_box(lyt)
        self._build_fresh_combo(lyt, fresh_only)
        self._build_table(lyt, history_title, seek_cb)
        self._build_drop(lyt, lib, cache, history_title)
        self._build_footer(lyt)

        if self._searches_all() and self.lib is not None:
            # ⭐/🌱 picked from the menu: the caller's list is the top 100 only.
            self._source = source
            self._recompute()
        else:
            self._populate_ranked(source, results)

    def _init_wishlist_match(self, wishlist_paths, cache):
        """Wishlist paths, title keys and fingerprints, so another copy still counts."""
        # Paths currently in the user's wishlist(s) — lets the dialog narrow results
        # to that curated set so they can pick the best-matching one to add next.
        # We also key the set by normalised song title and content fingerprint so a
        # DIFFERENT file copy of a wishlisted song still counts as "in the wishlist".
        self.wishlist_paths = {str(p) for p in (wishlist_paths or [])}
        self.wishlist_keys = set()
        self.wishlist_fps = set()
        for p in self.wishlist_paths:
            try:
                k = song_title_key(p)
                if k:
                    self.wishlist_keys.add(k)
            except Exception as exc:
                log.debug("🔑 No title key for %s: %s", p, exc)
            if cache is not None:
                try:
                    fp = cache.known_fingerprint(Path(p))   # in-memory only, no I/O
                    if fp:
                        self.wishlist_fps.add(fp)
                except Exception as exc:
                    log.debug("🔑 No cached fingerprint for %s: %s", p, exc)

    def _build_head(self, lyt, source):
        """The ▶ base-track button and the heading beside it."""
        # Header row: a small ▶ button (like the table) left of the base-track label
        self.head = QLabel()
        self.head.setWordWrap(True)
        self.base_btn = QPushButton("▶")
        self.base_btn.setFixedSize(26, 20)
        self.base_btn.setStyleSheet("padding: 0;")
        self.base_btn.setToolTip("Play / stop the base track these results are based on")
        name_by_tip(self.base_btn)
        self.base_btn.clicked.connect(self._toggle_play_base)
        self.base_btn.setEnabled(bool(self.play_cb and source and source.path))
        head_row = QHBoxLayout()
        head_row.setContentsMargins(0, 0, 0, 0)
        head_row.addWidget(self.base_btn, 0, Qt.AlignmentFlag.AlignTop)
        head_row.addWidget(self.head, 1)
        lyt.addLayout(head_row)

    def _build_behavior_box(self, lyt, lib):
        """📋 Sound-alike vs. played-together, with a library."""
        # Mode switch: timbre (sound-alike) vs. behaviour (played together).
        # Only meaningful when we have the library to query playlist history.
        self.behavior_chk: QCheckBox | None = None
        if lib is not None:
            self.behavior_chk = QCheckBox(
                "📋  Based on my playlist history (tracks I play together)")
            self.behavior_chk.setToolTip(
                "Off: sound-alike tracks (audio timbre).\n"
                "On: tracks that keep appearing in the same old playlists as this one.")
            self.behavior_chk.toggled.connect(self._on_mode_toggled)
            lyt.addWidget(self.behavior_chk)

    def _build_wishlist_box(self, lyt, wishlist_only):
        """⭐ Only tracks in the wishlist(s)."""
        # Restrict the matches to songs already in the wishlist(s), so you can find
        # the best-matching track from your curated list to add next. Only useful
        # when the wishlist isn't empty.
        self.wishlist_chk = QCheckBox("⭐  Only tracks in my wishlist(s)")
        n_wl = len(self.wishlist_paths)
        if n_wl:
            self.wishlist_chk.setToolTip(
                i18n.t("Show only the %d track(s) currently in your wishlist(s),\n"
                       "ranked by how well they match this song — pick the best one to add.\n"
                       "Matches by song (title / fingerprint), so a different copy still counts.")
                % n_wl)
        else:
            self.wishlist_chk.setEnabled(False)
            self.wishlist_chk.setToolTip(
                "Your wishlist is empty — add tracks to a wishlist first.")
        # Opened via the "Find similar (in my wishlist only)" context entry → start
        # already restricted to the wishlist. Ticked before the handler is wired:
        # the list is drawn once the window is built, not through filters that
        # do not exist yet.
        if wishlist_only and n_wl:
            self.wishlist_chk.setChecked(True)
        self.wishlist_chk.toggled.connect(self._on_wishlist_toggled)
        lyt.addWidget(self.wishlist_chk)

    def _build_round_box(self, lyt, round_history_cb, history_title, round_name):
        """📜 Only titles played in this slot's round before (deck slots only)."""
        # Narrow the matches to what past competitions played in this slot's round
        # (a final: other finals; round 2: any heat of past second rounds). Only a
        # deck slot has a round, so the library pane and history mode go without.
        self.round_chk: QCheckBox | None = None
        if round_history_cb is not None and history_title is None:
            self.round_chk = QCheckBox(
                i18n.t("📜  Only titles I played in this round before (%s)") % round_name)
            self.round_chk.setToolTip(
                "Show only titles your past competitions played in this round —\n"
                "any heat of it, from lists of a class and age category that fit\n"
                "this deck (the same history as 📜 Find planned before).\n"
                "Still ranked by how much they sound like this one.")
            self.round_chk.toggled.connect(self._on_round_toggled)
            lyt.addWidget(self.round_chk)

    def _build_method_row(self, lyt, lib, cache, history_title):
        """The Method: combo; Combined is the default."""
        # Similarity method: librosa timbre+rhythm vector vs. MERT deep embedding.
        # MERT is optional (heavy ML dep) — only offered when it can be used.
        self.method_combo: QComboBox | None = None
        if lib is not None and cache is not None and history_title is None:
            from planner.music import embeddings as ae
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            self.method_lbl = QLabel("Method:")
            row.addWidget(self.method_lbl)
            self.method_combo = QComboBox()
            self.method_combo.addItem("🔬  Timbre Gaussian / KL (Mandel-Ellis)", "gaussian_kl")
            self.method_combo.addItem("🎚️  Timbre + Rhythm (librosa)", "librosa")
            # A frozen .exe hides methods whose backend isn't bundled (a pip
            # hint is useless there); a dev install keeps the hint items.
            dev = planner.config.build_flavor() == "dev"
            if dev or ae.chroma_available():
                chroma_label = i18n.t("🎼  Chroma cover / remix (melody/harmony, same tune)")
                if not ae.chroma_available():
                    chroma_label += i18n.t("  – not installed")
                self.method_combo.addItem(chroma_label, "chroma2dftm")
            if dev or ae.mert_available():
                mert_label = i18n.t("🧠  MERT (deep embedding)")
                if not ae.mert_available():
                    mert_label += i18n.t("  – not installed")
                self.method_combo.addItem(mert_label, "mert")
            self.method_combo.addItem(
                i18n.t("⚖️  Combined: timbre + groove + melody (mean)"), "combined")
            if dev or ae.mert_available():
                self.method_combo.addItem(
                    i18n.t("⚖️  Combined + MERT: timbre + groove + melody + MERT (mean)"),
                    "combined_mert")
            # Combined is the default: the titles all three methods rank high.
            self.method = "combined"
            self.method_combo.setCurrentIndex(self.method_combo.findData("combined"))
            self.method_combo.setToolTip(
                "Gaussian/KL: per-song MFCC distribution (mean+covariance)\n"
                "compared by symmetric KL — the Mandel-Ellis model, like the old Java\n"
                "app. Cleanest sound-alike ranking; genuine matches read ≳ 80 %.\n"
                "Librosa: fast hand-crafted timbre+rhythm vector (cosine).\n"
                "MERT: a pretrained neural music embedding — often closer to\n"
                "perceived 'sounds-alike'. Needs:  pip install torch transformers\n"
                "Chroma cover/remix: matches MELODY/harmony, not timbre — finds\n"
                "remixes & covers of the same tune even with a different sound,\n"
                "key or tempo. librosa only; build its index once like the others.\n"
                "Combined (default): where a title ranks by Gaussian/KL, librosa and chroma,\n"
                "averaged — the ones all three rank high come first.\n"
                "Combined + MERT: the same, with MERT as a fourth view.")
            self.method_combo.currentIndexChanged.connect(self._on_method_changed)
            row.addWidget(self.method_combo, 1)
            # Index (re)building lives in ⚙ Settings now — no per-window button here.
            lyt.addLayout(row)

    def _build_dedup_box(self, lyt, is_global):
        """🧹 Hide duplicate copies, on by default for the whole-repo search."""
        # Libraries surface several copies of the same song under slightly different
        # names ('… DJ Ice', 'jive(43) - …', '16 …'). Offer to collapse them. Shown in
        # both scopes; defaults ON for the whole-repo search (where copies are rife).
        self.dedup_chk = QCheckBox(
            "🧹  Hide duplicate copies (same song, ignoring DJ / dance / BPM tags)")
        self.dedup_chk.setToolTip(
            "Several copies of a song often exist under slightly different names\n"
            "(e.g. '… DJ Ice', 'jive(43) - Bim Bam', '16 Bim Bam'). When on, only the\n"
            "first copy of each song title is shown.")
        self.dedup_chk.setChecked(bool(is_global))   # default: hide for global searches
        self.dedup_chk.toggled.connect(self._on_dedup_toggled)
        lyt.addWidget(self.dedup_chk)

    def _build_instr_box(self, lyt):
        """🎙️ Only instrumental tracks."""
        # Restrict the matches to instrumental tracks (no vocals) — handy when the
        # tournament calls for neutral music.
        self.instr_chk = QCheckBox("🎙️  Only instrumental tracks (no vocals)")
        self.instr_chk.setToolTip(
            "Show only tracks considered instrumental: an explicit 'instr' tag /\n"
            "'(Instr.)' filename marker, a Demucs-measured vocal share (🎙️ Analyze\n"
            "vocals), or the learned audio probability. Unknown tracks count as\n"
            "vocal, so they are hidden while this is on.")
        self.instr_chk.toggled.connect(self._on_instr_toggled)
        lyt.addWidget(self.instr_chk)

    def _build_fresh_combo(self, lyt, fresh_only):
        """🌱 The freshness selector: all / never / rarely / not since 1 y."""
        # Narrow the matches to music the floor hasn't heard from you — the
        # point of a similarity search when the old title is simply worn out.
        self.fresh_combo = QComboBox()
        self.fresh_combo.addItem("🌱  Freshness: all tracks", "")
        self.fresh_combo.addItem("✦  Only never played", "never")
        self.fresh_combo.addItem(
            i18n.t("★  Only rarely played (1–%d playlists)") % (PROVEN_MIN_PLAYS - 1), "rare")
        self.fresh_combo.addItem("📅  Only not since 1 y", "stale1")
        self.fresh_combo.setToolTip(
            i18n.t("The same three picks as 📚 the library's ★ Plays selector.\n"
                   "'Never played': the track is in none of your old playlists.\n"
                   "'Rarely played': in 1–%d of them — %d+ is a proven title.\n"
                   "'Not since 1 y': it is played, but the newest playlist carrying\n"
                   "it is from an earlier year — the year comes from the playlist's\n"
                   "path, so lists without a date never count as old.")
            % (PROVEN_MIN_PLAYS - 1, PROVEN_MIN_PLAYS))
        if fresh_only:
            self.fresh_combo.setCurrentIndex(1)
        self.fresh_combo.currentIndexChanged.connect(self._on_fresh_changed)
        lyt.addWidget(self.fresh_combo)

    def _build_table(self, lyt, history_title, seek_cb):
        """The draggable result table with its play and seek keys."""
        self.table = DragTable(self.paths)
        table = self.table
        table.setColumnCount(len(self.COLS))
        table.setHorizontalHeaderLabels(self.COLS)
        stopwatch_header(table, 5)
        if history_title is not None:
            # No similarity score here — column 1 shows the matched competition class.
            hi = table.horizontalHeaderItem(1)
            if hi is not None:
                hi.setText("Class")
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setShowGrid(False)
        table.setDragEnabled(True)
        table.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        table.setToolTip(
            "Space: play / stop the selected track\n"
            "Ctrl + ← / → : seek 30 s back / forward")
        # Keyboard playback control (Space toggles, Ctrl+←/→ seeks the player)
        table.seek_cb = seek_cb
        table.play_toggle_cb = self._toggle_play
        # Window-level seek shortcuts so Ctrl+←/→ works even when a row's ▶ button
        # (not the table) holds keyboard focus — fires for any focused child widget.
        if seek_cb is not None:
            QShortcut(QKeySequence("Ctrl+Left"), self, lambda: seek_cb(-30000),
                      Qt.ShortcutContext.WindowShortcut)
            QShortcut(QKeySequence("Ctrl+Right"), self, lambda: seek_cb(30000),
                      Qt.ShortcutContext.WindowShortcut)
        # Double-click a row → open the file in the system's default music player
        table.cellDoubleClicked.connect(self._on_row_double_clicked)
        lyt.addWidget(table)

    def _build_drop(self, lyt, lib, cache, history_title):
        """The drop field that chains to another file's matches."""
        # Drop field for chaining to another file (only if we can analyze)
        if lib is not None and cache is not None and HAS_LIBROSA and history_title is None:
            self.drop = DropZone(
                text="🎵  Drop another file here (or click to browse) for its similar tracks")
            self.drop.setMinimumHeight(44)
            self.drop.fileDropped.connect(self._on_dropped)
            lyt.addWidget(self.drop)

    def _build_footer(self, lyt):
        """The status line and the Close / Use-this-track buttons."""
        self.status = plain_label()
        self.status.setStyleSheet("color:#666; font-size:11px;")
        lyt.addWidget(self.status)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        if self.pick_cb is not None:
            self.pick_btn = QPushButton("✅  Use this track as replacement")
            self.pick_btn.setToolTip("Replace the duplicate with the selected track "
                                      "(Enter, or double-click a row)")
            self.pick_btn.clicked.connect(self._pick_selected)
            btn_row.addWidget(self.pick_btn)
            # Enter / Return (incl. numpad) confirms the selected row, no matter which
            # child widget holds focus (window-context shortcut, like the seek keys).
            for _key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                QShortcut(QKeySequence(_key), self, self._on_enter,
                          Qt.ShortcutContext.WindowShortcut)
        btn_row.addStretch(1)
        close = self.close_btn = QPushButton("Cancel" if self.pick_cb is not None else "Close")
        close.clicked.connect(self.reject if self.pick_cb is not None else self.accept)
        btn_row.addWidget(close)
        lyt.addLayout(btn_row)

    # ── Pick mode (replacement chooser) ──────────────────────────────────────────
    def _on_enter(self):
        """Enter takes the selected row from wherever the focus is, a row's
        clicked ▶ too, except on Cancel: there it cancels."""
        if self.focusWidget() is self.close_btn:
            self.close_btn.click()
            return
        self._pick_selected()

    def _pick_selected(self):
        """Confirm the table's current row as the replacement and close."""
        if self.pick_cb is None:
            return
        row = self.table.currentRow()
        self._pick_row(row)

    def _pick_row(self, row: int):
        if self.pick_cb is None or not (0 <= row < len(self.row_entries)):
            return
        entry = self.row_entries[row]
        if entry is None:
            return
        self._stop_own_preview()
        try:
            self.pick_cb(entry)
        finally:
            self.accept()

    # ── Duplicate filtering (whole-repository searches) ──────────────────────────
    def _visible_results(self, results):
        """Collapse re-encoded copies of the same song.

        Keys on the normalised song title (`_song_title_key`, which strips
        DJ tags and dance/BPM codes) so e.g. 'Upside Down DJ Ice' and 'Upside Down
        (JI43)' count as one. The first hit (highest similarity, list is sorted)
        is kept. Score is intentionally NOT part of the key — different encodings
        of the same song get slightly different similarity scores."""
        if self.dedup_chk is None or not self.dedup_chk.isChecked():
            return list(results), 0
        seen = set()
        out = []
        for sim, e in results:
            key = song_title_key(str(e.path) if e.path else (e.title or ""))
            if key and key in seen:
                continue
            seen.add(key)
            out.append((sim, e))
        return out, len(results) - len(out)

    def _without_source(self, source, results):
        """Drop the title the window was opened for — its own file and every copy
        of its song. The rankings leave the anchor out by identity only, so the
        library's entry for a playlist row's file came back at 100 %. The
        'planned before' history lists past picks, the current one included."""
        if self.history_title is not None or source is None or not source.path:
            return list(results)
        own = str(source.path)
        key = song_title_key(own)
        return [(sim, e) for sim, e in results
                if not (e.path and str(e.path) == own)
                and not (key and song_title_key(
                    str(e.path) if e.path else (e.title or "")) == key)]

    def _on_dedup_toggled(self, _checked: bool):
        self._populate(self._source, self.all_results)

    # ── Wishlist scoping ─────────────────────────────────────────────────────────
    def _in_wishlist(self, e) -> bool:
        """True if `e` is a wishlisted track — matched by exact path, normalised song
        title (so '… DJ Ice' / '(JI43)' copies count), or content fingerprint."""
        if e is None:
            return False
        if e.path and str(e.path) in self.wishlist_paths:
            return True
        try:
            key = song_title_key(str(e.path) if e.path else (e.title or ""))
        except Exception:
            key = ""
        if key and key in self.wishlist_keys:
            return True
        if self.wishlist_fps and self.cache is not None and e.path:
            try:
                fp = self.cache.known_fingerprint(Path(e.path))
            except Exception:
                fp = None
            if fp and fp in self.wishlist_fps:
                return True
        return False

    def _filter_to_wishlist(self, results):
        """Keep only results whose track is in the current wishlist(s)."""
        if self.wishlist_chk is None or not self.wishlist_chk.isChecked():
            return list(results), 0
        out = [(sim, e) for (sim, e) in results if self._in_wishlist(e)]
        return out, len(results) - len(out)

    def _on_wishlist_toggled(self, _checked: bool):
        self._search_again()

    def _round_only(self) -> bool:
        return self.round_chk is not None and self.round_chk.isChecked()

    def _searches_all(self) -> bool:
        """📜 round, ⭐ wishlist and 🌱 freshness each keep a few titles out of
        the whole dance, so they must see all of them — not only the top 100
        above 50 %."""
        wishlist = self.wishlist_chk is not None and self.wishlist_chk.isChecked()
        return self._round_only() or wishlist or bool(self.fresh_combo.currentData())

    def _limits(self) -> tuple[int, float]:
        """(n, min_display) for a similarity query."""
        return (1_000_000, 0.0) if self._searches_all() else (100, 0.5)

    def _filter_to_round_history(self, results):
        """Keep only results past competitions played in this slot's round,
        matched by path or by song title (another copy counts too)."""
        if not self._round_only() or self.round_history_cb is None:
            return list(results), 0
        history = self.round_history
        if history is None:
            history = self.round_history = self.round_history_cb()
        paths, keys = history

        def keep(e) -> bool:
            if e.path and str(e.path) in paths:
                return True
            key = song_title_key(str(e.path) if e.path else (e.title or ""))
            return bool(key) and key in keys

        out = [(sim, e) for (sim, e) in results if keep(e)]
        return out, len(results) - len(out)

    def _on_round_toggled(self, _checked: bool):
        self._search_again()

    def _search_again(self):
        # The unfiltered list is capped at 100, so switching a filter re-queries.
        if self.lib is None:
            self._populate(self._source, self.all_results)
        else:
            self._recompute()

    def _filter_to_instrumental(self, results):
        """Keep only results whose track reads as instrumental (see planner.music.vocals)."""
        if not self.instr_chk.isChecked():
            return list(results), 0
        out = [(sim, e) for (sim, e) in results if entry_is_instrumental(e)]
        return out, len(results) - len(out)

    def _on_instr_toggled(self, _checked: bool):
        self._populate(self._source, self.all_results)

    def _filter_to_fresh(self, results):
        """Keep only results matching the 🌱 freshness pick (see the combo)."""
        mode = self.fresh_combo.currentData() or ""
        if not mode:
            return list(results), 0
        cutoff = (date.today().year - int(mode[-1])
                  if mode.startswith("stale") else None)

        def keep(e) -> bool:
            pop = getattr(e, "popularity", 0) or 0
            if cutoff is not None:
                last = getattr(e, "last_played", None)
                return bool(pop) and bool(last) and last <= cutoff
            if mode == "never":
                return not pop
            return 1 <= pop < PROVEN_MIN_PLAYS

        out = [(sim, e) for (sim, e) in results if keep(e)]
        return out, len(results) - len(out)

    def _on_fresh_changed(self, _index: int):
        self._search_again()

    # ── Open in default player (double-click) ────────────────────────────────────
    def _on_row_double_clicked(self, row: int, _col: int):
        # In pick mode a double-click confirms the replacement instead of opening it.
        if self.pick_cb is not None:
            self._pick_row(row)
            return
        if not (0 <= row < len(self.paths)):
            return
        path = self.paths[row]
        if not path or not dblclick_opens_external():
            return
        open_in_default_player(Path(path), self)

    # ── Populate / refresh ──────────────────────────────────────────────────────
    def _populate(self, source: MusicEntry | None, results):
        self._stop_own_preview()
        self.cur_row = -1
        self._reset_base_btn()
        self._source = source
        self.all_results = list(results)
        self.base_btn.setEnabled(bool(self.play_cb and source and source.path))
        behavior = self.behavior_chk is not None and self.behavior_chk.isChecked()
        head_tpl = (i18n.t("%d %s tracks most often played together with this one — ▶ to preview, double-click to open, drag rows into another app") if behavior
                    else i18n.t("%d %s tracks most similar (sound-alike) to this one — ▶ to preview, double-click to open, drag rows into another app"))
        if self.hide_fn is not None:
            results = self.hide_fn(results)
        results = self._without_source(source, results)
        results, _off_wishlist = self._filter_to_wishlist(results)
        results, _off_round = self._filter_to_round_history(results)
        results, off_instr = self._filter_to_instrumental(results)
        results, off_fresh = self._filter_to_fresh(results)
        results, hidden = self._visible_results(results)
        hidden_note = self._hidden_note(off_instr, off_fresh, hidden)
        if self.history_title is not None:
            self.setWindowTitle(self.history_title)
            self.head.setText(
                f"<b>{html.escape(self.history_title)}</b>"
                f"<br><span style='color:#666'>"
                + i18n.t("%d track(s) you planned for this dance &amp; round in past "
                         "competitions — best competition match first (see Class) — ▶ to preview, "
                         "drag a row onto the slot, double-click to open") % len(results)
                + f"</span>{hidden_note}"
            )
        elif source is not None:
            self.setWindowTitle(i18n.t("Similar to: %s") % source.title[:50])
            self.head.setText(
                f"<b>{html.escape(source.title[:60])}</b>"
                f"<br><span style='color:#666'>"
                + head_tpl % (len(results), dance_name(source.dance, source.dance or ''))
                + f"</span>{hidden_note}"
            )
        self.paths = [e.path for _, e in results]
        self.row_entries = [e for _, e in results]
        self.table.paths = self.paths

        table = self.table
        table.clearContents()
        table.setRowCount(len(results))
        ctr = Qt.AlignmentFlag.AlignCenter
        sim_label = "Played together" if behavior else "Match"
        for r, (sim, e) in enumerate(results):
            tip = entry_tooltip(e, None if self.history_title is not None else sim,
                                 sim_label)
            sound = self.sound.get(self.method)
            if not behavior and self.method in self.COMBINED and sound is not None:
                views = sound.views(source, e, self.same_dance)
                if views:
                    tip += "\n" + sounds_alike_text(views)
            play_btn = QPushButton("▶")
            play_btn.setFixedSize(26, 20)
            play_btn.setStyleSheet("padding: 0;")
            play_btn.setToolTip(tip)
            play_btn.setAccessibleName(i18n.t("Play / stop this title"))
            if self.play_cb:
                play_btn.clicked.connect(lambda _, rr=r: self._toggle_play(rr))
            else:
                play_btn.setEnabled(False)
            table.setCellWidget(r, 0, play_btn)
            if self.history_title is not None:
                # `sim` carries the matched competition class string in history mode.
                sim_it = QTableWidgetItem(str(sim) if sim else "")
            else:
                sim_it = QTableWidgetItem(f"{sim * 100:.2f}%")
            sim_it.setTextAlignment(ctr)
            sim_it.setForeground(C_SIM_FG)
            table.setItem(r, 1, sim_it)
            d_it = QTableWidgetItem(dance_name(e.dance, e.dance or ""))
            d_it.setTextAlignment(ctr)
            table.setItem(r, 2, d_it)
            table.setItem(r, 3, QTableWidgetItem(e.title[:60]))
            bpm_it = QTableWidgetItem("" if e.bpm is None else f"T{e.bpm}")
            bpm_it.setTextAlignment(ctr)
            table.setItem(r, 4, bpm_it)
            secs = int(getattr(e, "duration", 0) or 0)
            len_it = QTableWidgetItem(fmt_track_secs(secs) if secs else "")
            len_it.setTextAlignment(ctr)
            table.setItem(r, 5, len_it)
            pop_it = QTableWidgetItem(f"★{e.popularity}" if e.popularity
                                      else i18n.t("new"))
            pop_it.setTextAlignment(ctr)
            table.setItem(r, 6, pop_it)
            for c in range(1, 7):
                it = table.item(r, c)
                if it is not None:
                    it.setToolTip(tip)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        for c in (0, 1, 2, 4, 5, 6):
            table.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)

    def _hidden_note(self, off_instr, off_fresh, hidden):
        """The grey "(⭐ wishlist only, 3 duplicates hidden)" after the heading."""
        notes = []
        if self.wishlist_chk is not None and self.wishlist_chk.isChecked():
            notes.append(i18n.t("⭐ wishlist only"))
        if self._round_only():
            notes.append(i18n.t("📜 played in this round before"))
        if self.instr_chk.isChecked():
            notes.append(i18n.t("🎙 instrumental only (%d vocal hidden)") % off_instr)
        if self.fresh_combo.currentData():
            notes.append(i18n.t("%s (%d hidden)")
                          % (self.fresh_combo.currentText().strip(), off_fresh))
        if hidden:
            notes.append((i18n.t("%d duplicate hidden") if hidden == 1
                          else i18n.t("%d duplicates hidden")) % hidden)
        hidden_note = (f" <span style='color:#999'>({', '.join(notes)})</span>"
                       if notes else "")
        return hidden_note

    # ── Mode switch (timbre ↔ playlist behaviour) ───────────────────────────────
    def _on_mode_toggled(self, behavior: bool):
        self._grey_method(behavior)
        self._recompute()

    def _grey_method(self, behavior: bool):
        # Playlist-history mode uses ONLY the playlists (no audio method at all),
        # so grey out the method picker while it's active.
        # setEnabled(False) alone is barely visible in Fusion, so also restyle the
        # combo (greyed text/background + "not used" hint) for an obvious off-state.
        if self.method_lbl is not None:
            self.method_lbl.setEnabled(not behavior)
            self.method_lbl.setText(
                "Method <span style='color:#b00'>(not used in playlist mode)</span>:"
                if behavior else "Method:")
            self.method_lbl.setTextFormat(Qt.TextFormat.RichText)
        if self.method_combo is not None:
            self.method_combo.setEnabled(not behavior)
            self.method_combo.setStyleSheet(
                "QComboBox:disabled { color:#999; background:#e6e6e6; "
                "font-style:italic; border:1px solid #cfcfcf; }"
                if behavior else "")
    def _toggle_play(self, row: int):
        if not self.play_cb:
            return
        if row == self.cur_row:                      # same row → stop
            self._set_btn(row, "▶")
            self.cur_row = -1
            self._stop_own_preview()
            return
        if self.cur_row >= 0:                         # switch from another row
            self._set_btn(self.cur_row, "▶")
        self._reset_base_btn()                         # row playback supersedes base
        self.cur_row = row
        self._set_btn(row, "■")
        if 0 <= row < len(self.paths):
            self.started = None      # the title before gives way
            self._release_decks()
            self.started = self.paths[row]
            self.play_cb(self.paths[row])

    def _toggle_play_base(self):
        """Play / stop the analysed base track these results were built from."""
        if not self.play_cb or not self._source or not self._source.path:
            return
        if self.base_playing:                         # playing → stop
            self._reset_base_btn()
            self._stop_own_preview()
            return
        if self.cur_row >= 0:                          # stop any row first
            self._set_btn(self.cur_row, "▶")
            self.cur_row = -1
        self.base_playing = True
        self.base_btn.setText("■")
        self.started = None          # the title before gives way
        self._release_decks()
        self.started = self._source.path
        self.play_cb(self._source.path)

    def _on_preview_news(self):
        """▶ back on the row, or the base track, that ran to its end."""
        if self.started is None or not preview_over(self, self.started):
            return
        self.started = None
        self._set_btn(self.cur_row, "▶")
        self.cur_row = -1
        self._reset_base_btn()

    def _release_decks(self):
        release_decks(self)

    def _stop_own_preview(self):
        started, self.started = self.started, None
        stop_own_preview(self, started, self.play_cb)

    def _reset_base_btn(self):
        if self.base_playing:
            self.base_playing = False
            self.base_btn.setText("▶")

    def _set_btn(self, row: int, text: str):
        w = self.table.cellWidget(row, 0)
        if isinstance(w, QPushButton):
            w.setText(text)

    def _shut_down(self, _result=0):
        self._stop_own_preview()                       # stop preview on close
        # The window deletes itself on close, and a rank / index / drop worker
        # still running would go down with it.
        adopt_running_children(self)

    def closeEvent(self, event):
        self._shut_down()
        super().closeEvent(event)


