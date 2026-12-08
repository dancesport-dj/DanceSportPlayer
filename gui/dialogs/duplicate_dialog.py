"""The duplicate-resolve dialog (🔁 Check duplicates across the decks).

Extracted 1:1 from gui/dialogs/__init__.py in the big-module split; gui.dialogs
re-exports the class(es), so existing importers keep working unchanged."""
import contextlib
import html
import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import (
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QKeySequence,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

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
    BusyDialog,
    LoadingDialog,
    apply_taskbar_icon,
    entry_tooltip,
    fmt_duration,
    fmt_track_secs,
    open_folder,
    open_in_default_player,
    reveal_in_explorer,
    sanitize_filename,
)
from gui.dialogs.duplicate_reference import ReferenceTabMixin
from gui.dialogs.row_keys import RowKeys
from gui.drop_widgets import DragTable, DroppedFilesList, DropZone, MultiFileDropZone, PathListWidget  # noqa: F401
from planner import i18n
from planner.terms import dance_name
from shared import ask
from shared.plain_text import plain_label, plain_tip

log = logging.getLogger("dancesport.gui")


class DropCheckStopped(Exception):
    """Raised from the dropped-files check's progress: the dialog was closed."""


class DuplicateResolveDialog(ReferenceTabMixin, QDialog):
    """Resolve songs that appear more than once across the playlist decks.

    Each duplicate set lists its occurrences; the user keeps the ones they want
    and switches the rest to **Replace**, picking a similar track for each from
    the standard Similar-Tracks picker. On accept, `resolutions` holds the
    `(slot, new_entry)` swaps the caller should apply — a slot being the copy
    number the report gave each occurrence, which only the caller can turn back
    into a deck and a row."""

    on_cancel: Callable[[], None] | None = None   # set by the caller that opens it

    def __init__(self, deck_report: dict, parent, pick_fn, drop_check_fn=None,
                 ref_clean_factory=None, play_cb=None, seek_cb=None,
                 single_list=False):
        super().__init__(parent)
        # One list only (opened by a drop that brought duplicates, not by the
        # global check): no tabs, no list names, nothing shared between lists.
        self.single_list = single_list
        self.setWindowTitle(i18n.t("Duplicates in this list") if single_list
                            else "Check duplicates")
        self.resize(900, 300)
        self.setMinimumWidth(760)
        self.pick_fn = pick_fn      # pick_fn(entry) -> MusicEntry | None
        self.drop_check_fn = drop_check_fn  # drop_check_fn(paths) -> [ {title, files} ]
        self.ref_clean_factory = ref_clean_factory  # () -> ReferenceCleanWorker
        self.play_cb = play_cb      # play_cb(path|None): preview / stop a file
        self.play_btn = None         # the ▶ button currently showing ■ (playing)
        self.occ_state = []           # one record per resolvable occurrence
        self.row_keys = RowKeys(self, {Qt.Key.Key_K: "keep", Qt.Key.Key_R: "replace",
                                        Qt.Key.Key_D: "remove", Qt.Key.Key_X: "remove"})
        self.occ_seen = {}           # slot → state, dedup across sections
        self.cross_cliques = {}           # clique root → member copies (built per report)
        self.slot_clique = {}           # slot → clique root
        self.drop_busy = False        # a tab-2 check is running
        self.drop_dirty = False        # files arrived mid-check → re-run after
        self.drop_stop = False         # the dialog was closed mid-check
        self.ref_path = None         # tab-3 reference .m3u
        self.ref_worker = None         # running ReferenceCleanWorker (kept alive)
        self.ref_result = None         # last comparison result (awaiting export)
        self.ref_gen = 0               # bumped when the inputs change: older results are stale (#74)
        self.play_path = ""            # the file the ■ button started (#73)
        self.resolutions = []           # filled on accept
        self.finished.connect(lambda _=0: self._stop_preview())
        self.finished.connect(self._let_ref_worker_go)

        # Ctrl+←/→ seek the previewed file ∓30 s — window-level so it fires even when
        # a row's ▶ button (not the dialog) holds keyboard focus.
        if seek_cb is not None:
            QShortcut(QKeySequence("Ctrl+Left"), self, lambda: seek_cb(-30000),
                      Qt.ShortcutContext.WindowShortcut)
            QShortcut(QKeySequence("Ctrl+Right"), self, lambda: seek_cb(30000),
                      Qt.ShortcutContext.WindowShortcut)

        deck_report = deck_report or {"within": [], "cross": []}
        self.has_dups = bool(deck_report.get("within") or deck_report.get("cross"))
        self.drop_tab_w = None
        self.ref_tab_w = None

        root = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.decks_tab_w = self._build_decks_tab(deck_report)
        self.tabs.addTab(self.decks_tab_w, "🎚️  Open playlists")
        if drop_check_fn is not None:
            self.drop_tab_w = self._build_drop_tab()
            self.tabs.addTab(self.drop_tab_w, "📂  Drag files in")
        if ref_clean_factory is not None:
            self.ref_tab_w = self._build_reference_tab()
            self.tabs.addTab(self.ref_tab_w, "🧹  Reference base")
        self.tabs.tabBar().setVisible(not single_list)
        self.tabs.currentChanged.connect(self._update_tab_action)
        self.tabs.currentChanged.connect(self._sync_modality)
        root.addWidget(self.tabs, stretch=1)

        # The right-hand button is context-sensitive per tab: Apply (resolve open-deck
        # duplicates), OK (read-only Drag-files tab) or Export unused (Reference base).
        btns = QHBoxLayout()
        btns.addStretch(1)
        close = QPushButton("Cancel" if self.has_dups else "Close")
        close.clicked.connect(self.reject)
        btns.addWidget(close)
        self.action_btn = QPushButton()
        self.action_btn.clicked.connect(self._on_tab_action)
        btns.addWidget(self.action_btn)
        root.addLayout(btns)
        self._update_tab_action()
        # Enter applies: the Keep / Replace choices are made above, and Apply
        # is the answer almost every time the dialog comes up.
        if self.action_btn.isVisibleTo(self) and self.action_btn.isEnabled():
            self.action_btn.setFocus()
        self._sync_modality()

    def _sync_modality(self, *_):
        """Block the windows below only on the 🎚️ Open playlists tab: its report
        names each copy by its deck row, so the decks must hold still under it.
        The other tabs check files dragged in from outside and never touch a
        deck — there the decks stay usable beside the window."""
        want = (Qt.WindowModality.ApplicationModal
                if self.tabs.currentWidget() is self.decks_tab_w
                else Qt.WindowModality.NonModal)
        if self.windowModality() == want:
            return
        # Qt applies a new modality only when the window is shown again.
        shown = self.isVisible()
        if shown:
            self.hide()
        self.setWindowModality(want)
        if shown:
            self.show()

    def _update_tab_action(self, *_):
        """Relabel / enable the bottom-right action button for the active tab."""
        w = self.tabs.currentWidget()
        btn = self.action_btn
        if w is self.ref_tab_w and w is not None:
            btn.setText("🧹  Export unused")
            btn.setVisible(True)
            # Exportable once a compare has produced tracks — even with 0 duplicates
            # removed, the user may still want the dance-sorted list written out.
            btn.setEnabled(bool(self.ref_result and self.ref_result.get("kept_blocks")))
        elif w is self.drop_tab_w and w is not None:
            btn.setText("OK")
            btn.setVisible(True)
            btn.setEnabled(True)
        elif w is self.decks_tab_w and self.has_dups:
            btn.setText("✅  Apply")
            btn.setVisible(True)
            btn.setEnabled(True)
        else:
            btn.setVisible(False)
        # Enter does the tab's action when it has one on show.
        btn.setDefault(not btn.isHidden() and btn.isEnabled())

    def _on_tab_action(self):
        w = self.tabs.currentWidget()
        if w is self.ref_tab_w and w is not None:
            self._on_ref_export_now()
        elif w is self.decks_tab_w and self.has_dups:
            self._on_apply()
        else:
            self.accept()

    def _build_decks_tab(self, report: dict) -> QWidget:
        """Tab 1 — duplicate songs across the open playlist decks, listed in each deck's
        running order: 🔁 doubled inside one deck, 🔀 shared between two decks. Each real
        occurrence carries a Keep / Replace control so duplicates can be resolved here."""
        w = QWidget()
        lyt = QVBoxLayout(w)
        within = report.get("within", [])
        cross = report.get("cross", [])
        head = QLabel(
            "Duplicate songs in this list, in running order."
            "<br><span style='color:#666'>🟰 <b>Exact</b> = identical audio. "
            "≈ <b>Similar</b> = same title, a different recording. Keep the ones you "
            "want; switch the others to <b>Replace</b> and pick a track for each, or "
            "to <b>Remove</b>.</span>" if self.single_list else
            "Duplicate songs across your open playlist(s), in playlist order."
            "<br><span style='color:#666'>🟰 <b>Exact</b> = identical audio. "
            "≈ <b>Similar</b> = same title, a different recording. Keep the ones you "
            "want; switch the others to <b>Replace</b> and pick a track for each, or "
            "to <b>Remove</b>.</span>")
        head.setWordWrap(True)
        lyt.addWidget(head)
        if not within and not cross:
            ok = QLabel("✅  No duplicate songs across your open playlist(s).")
            ok.setWordWrap(True)
            lyt.addWidget(ok)
            lyt.addStretch(1)
            return w

        self.cross_cliques, self.slot_clique = self._build_cross_cliques(cross)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        iv = QVBoxLayout(inner)
        iv.setContentsMargins(2, 2, 2, 2)
        self._fill_report_layout(iv, within, cross,
                                 None if self.single_list
                                 else "🔁  Doubled inside one playlist",
                                 "🔀  Shared between playlists", resolvable=True)
        iv.addStretch(1)
        scroll.setWidget(inner)
        lyt.addWidget(scroll, stretch=1)
        return w

    def _fill_report_layout(self, iv, within, cross, within_label, shared_label,
                            resolvable: bool = False):
        """Render a within/cross duplicate report into layout `iv`. Shared by tab 1
        (open decks, resolvable) and tab 2 (dropped files, read-only)."""
        if within:
            if within_label:
                iv.addWidget(self._section_heading(within_label))
            for fe in within:
                iv.addWidget(self._within_box(fe, resolvable, named=bool(within_label)))
        if cross:
            iv.addWidget(self._section_heading(shared_label))
            for pe in cross:
                iv.addWidget(self._cross_box(pe, resolvable))

    def _build_drop_tab(self) -> QWidget:
        """Tab 2 — drag loose files in and report which are duplicates of each other."""
        w = QWidget()
        lyt = QVBoxLayout(w)
        info = QLabel("Drag <b>.m3u playlists</b> here (audio files work too) to check "
                      "whether any of their tracks are duplicates of <b>each other</b> — "
                      "across the dropped playlists, by audio content, else title.")
        info.setWordWrap(True)
        lyt.addWidget(info)

        self.drop_zone = MultiFileDropZone()
        self.drop_zone.filesDropped.connect(lambda ps: self.drop_files.add_paths(ps))
        lyt.addWidget(self.drop_zone)

        self.drop_files = DroppedFilesList()
        self.drop_files.changed.connect(self._refresh_drop_results)
        lyt.addWidget(self.drop_files)

        self.drop_pbar = QProgressBar()
        self.drop_pbar.setVisible(False)
        lyt.addWidget(self.drop_pbar)

        self.drop_results = QScrollArea()
        self.drop_results.setWidgetResizable(True)
        lyt.addWidget(self.drop_results, stretch=1)
        self._refresh_drop_results()
        return w

    def _drop_progress(self, done: int, total: int):
        # Only bother showing the bar for sizeable loads — short ones finish instantly.
        if total <= 12:
            return
        self.drop_pbar.setVisible(True)
        self.drop_pbar.setRange(0, total)
        self.drop_pbar.setValue(done)
        QApplication.processEvents()
        if self.drop_stop:
            raise DropCheckStopped

    def done(self, result: int):
        """Closed mid-check (the bar's processEvents lets that through): the
        check stops at its next file instead of reading them all."""
        self.drop_stop = True
        super().done(result)

    def _refresh_drop_results(self):
        # processEvents() during the check can deliver another drop, re-entering here;
        # defer it instead so the running pass finishes first.
        if self.drop_busy:
            self.drop_dirty = True
            return
        self.drop_busy = True
        self.drop_stop = False
        try:
            self._run_drop_check()
        except DropCheckStopped:
            self.drop_dirty = False
            log.info("⏹ Duplicate check of the dropped files stopped: dialog closed")
        finally:
            self.drop_busy = False
            self.drop_pbar.setVisible(False)
        if self.drop_dirty:
            self.drop_dirty = False
            QTimer.singleShot(0, self._refresh_drop_results)

    def _run_drop_check(self):
        paths = self.drop_files.paths()
        n = len(paths)
        report = (self.drop_check_fn([Path(p) for p in paths],
                                      progress_cb=self._drop_progress)
                  if n and self.drop_check_fn else {"within": [], "cross": []})
        within, cross = report.get("within", []), report.get("cross", [])
        inner = QWidget()
        iv = QVBoxLayout(inner)
        iv.setContentsMargins(2, 2, 2, 2)
        if not n:
            iv.addWidget(QLabel("Drop some files above to check them."))
        elif not within and not cross:
            iv.addWidget(QLabel((i18n.t("✅  No duplicates among the %d file added.") if n == 1
                                 else i18n.t("✅  No duplicates among the %d files added.")) % n))
        else:
            self._fill_report_layout(iv, within, cross,
                                     "🔁  Doubled inside a playlist",
                                     "🔀  Shared between playlists")
        iv.addStretch(1)
        self.drop_results.setWidget(inner)

    @staticmethod
    def _section_heading(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("font-weight:bold; font-size:13px; color:#2c3e60;"
                          " margin-top:8px;")
        return lbl

    @staticmethod
    def _dup_badge(kind: str) -> str:
        if kind == "exact":
            return "<span style='color:#b3261e; font-weight:bold;'>🟰 Exact copy</span>"
        if kind == "recording":
            return ("<span style='color:#6a1b9a; font-weight:bold;'>"
                    + html.escape(i18n.t("🎼 Same recording")) + "</span>")
        return "<span style='color:#1565c0; font-weight:bold;'>≈ Similar title</span>"

    def _within_box(self, fe: dict, resolvable: bool = False,
                    named: bool = True) -> QGroupBox:
        box = QGroupBox(f"📁  {fe['file']}".replace("&", "&&") if named else "")   # not a mnemonic
        bv = QVBoxLayout(box)
        for cl in fe["clusters"]:
            idxs = " ↔ ".join(f"#{m['idx']}" for m in cl["members"])
            head = QLabel(f"{self._dup_badge(cl['kind'])} &nbsp; {idxs}")
            bv.addWidget(head)
            # Similar (not exact) → the files differ, so show each filename to compare.
            similar = cl["kind"] in ("similar", "recording")
            for m in cl["members"]:
                bv.addWidget(self._dup_track_widget(m, show_file=similar,
                                                    resolvable=resolvable))
        return box

    def _cross_box(self, pe: dict, resolvable: bool = False) -> QGroupBox:
        """Songs shared between two playlists, side by side: one column per playlist
        (📁 its name, then '#position  filename' per shared song) and — when the decks
        are live — an Action column to Keep both or Replace the copy in either one."""
        box = QGroupBox()
        grid = QGridLayout(box)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(4)
        grid.addWidget(self._col_header(f"📁  {pe['file_a']}"), 0, 0)
        grid.addWidget(self._col_header(f"📁  {pe['file_b']}"), 0, 1)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 3)
        if resolvable:
            grid.addWidget(self._col_header("Action"), 0, 2)
            grid.setColumnStretch(2, 2)
        r = 1
        for kind, pairs in (("exact", pe["exact"]), ("similar", pe["similar"]),
                            ("recording", pe.get("recording") or [])):
            if not pairs:
                continue
            badge = QLabel(f"{self._dup_badge(kind)} &nbsp; "
                           f"<span style='color:#556;'>({len(pairs)})</span>")
            grid.addWidget(badge, r, 0, 1, 3 if resolvable else 2)
            r += 1
            for pr in pairs:
                a, b = pr["a"], pr["b"]
                grid.addWidget(self._pair_cell(a), r, 0)
                grid.addWidget(self._pair_cell(b), r, 1)
                if resolvable:
                    grid.addWidget(self._pair_action_cell(a, b, pe), r, 2)
                r += 1
        return box

    @staticmethod
    def _col_header(text: str) -> QLabel:
        lbl = plain_label(text)   # carries a playlist's file name
        lbl.setStyleSheet("font-weight:bold; font-size:11px; color:#2c3e60;")
        lbl.setWordWrap(True)
        return lbl

    @staticmethod
    def _short(name: str, n: int = 16) -> str:
        return name if len(name) <= n else name[:n - 1] + "…"

    def _pair_cell(self, rec: dict) -> QWidget:
        """'#position  filename' for one shared song, with the title + path as tooltip
        and a ▶ button to preview the file (when a player callback is available)."""
        name = Path(rec["path"]).name if rec.get("path") else rec.get("title", "")
        lbl = QLabel(f"<b>#{rec.get('idx', '')}</b>&nbsp; {html.escape(name)}")
        lbl.setWordWrap(True)
        # Escaped like every other tooltip built from track metadata (see
        # _entry_tooltip): a tooltip is rich text too, so an <img> in a title
        # would be fetched.
        lbl.setToolTip(plain_tip(
            f"{rec.get('title', '')}\n{rec.get('path', '')}".strip()))
        lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lbl.setStyleSheet("font-size:11px;")
        btn = self._make_play_btn(rec.get("path", ""))
        if btn is None:
            return lbl
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        row.addWidget(btn, 0, Qt.AlignmentFlag.AlignTop)
        row.addWidget(lbl, 1)
        return w

    def _make_play_btn(self, path: str) -> QPushButton | None:
        """A ▶ preview button wired to _toggle_play, or None when there's no player
        callback / path. Shared by the shared-pair cells and the within-playlist rows.
        (Named _make_play_btn — _play_btn is the instance attr for the playing button.)"""
        if not (self.play_cb and path):
            return None
        btn = QPushButton("▶")
        btn.setFixedSize(26, 20)
        btn.setStyleSheet("padding:0;")
        btn.setToolTip("Play / stop this file")
        btn.setProperty("path", path)
        btn.clicked.connect(lambda _=False, p=path, b=btn: self._toggle_play(p, b))
        return btn

    def _toggle_play(self, path: str, btn: QPushButton):
        """Preview one file, or stop it if it's the one already playing."""
        if not self.play_cb:
            return
        if self.play_btn is btn:                 # same file → stop
            self._stop_preview()
            return
        if self.play_btn is not None:            # switch from another file
            with contextlib.suppress(RuntimeError):
                self.play_btn.setText("▶")
        self.play_btn = btn
        self.play_path = path
        btn.setText("■")
        self._release_decks()
        self.play_cb(Path(path))

    def _pick_replacement(self, entry):
        """Open the replacement picker. A title being previewed stops first: it
        would play on under the picker with its ■ still showing, and the new
        title's ▶ then needed a second click."""
        self._stop_preview()
        return self.pick_fn(entry)

    def _release_decks(self):
        """The preview takes the decks' shared player over — the row that was
        running has to give its ■ back, or it keeps claiming the music (as in
        SimilarTracksDialog)."""
        host = self.parentWidget()
        release = getattr(host.window(), "release_play_markers", None) if host else None
        if release is not None:
            release()

    def _stop_preview(self):
        """Stop the preview (its ■, or the dialog closing) — but only while the
        player is still on it. The decks share the player and stay usable beside
        the drag-in tabs, so a title started there since is the live music."""
        btn, self.play_btn = self.play_btn, None
        if btn is None or not self.play_cb:
            return
        with contextlib.suppress(RuntimeError):     # the report was rebuilt: the button is gone (#73)
            btn.setText("▶")
        host = self.parentWidget()
        deck_path = getattr(host.window(), "deck_path", None) if host else None
        if deck_path is not None and deck_path() != Path(self.play_path):
            return
        self.play_cb(None)

    @staticmethod
    def _build_cross_cliques(cross):
        """Group cross-playlist duplicate slots into cliques (a song in N playlists is
        one clique of N copies, however the pairwise rows split it up). Returns
        (cliques, slot_root): `cliques[root]` is the member list [{slot,entry,
        playlist,idx,path}, …]; `slot_root[slot]` maps each slot to its clique
        root. Slots are unioned whenever they share a duplicate pair."""
        parent = {}

        def find(x):
            parent.setdefault(x, x)
            r = x
            while parent[r] != r:
                r = parent[r]
            while parent[x] != r:
                parent[x], x = r, parent[x]
            return r

        occ = {}
        for pe in cross or []:
            for kind in ("exact", "similar", "recording"):
                for pr in pe.get(kind, []):
                    keys = []
                    for side, fname in ((pr.get("a"), pe.get("file_a")),
                                        (pr.get("b"), pe.get("file_b"))):
                        if (not side or side.get("entry") is None
                                or side.get("slot") is None):
                            continue
                        k = side["slot"]
                        occ[k] = {"slot": k, "entry": side["entry"],
                                  "playlist": fname or "", "idx": side.get("idx"),
                                  "path": side.get("path", "")}
                        find(k)
                        keys.append(k)
                    if len(keys) == 2:
                        parent[find(keys[1])] = find(keys[0])

        cliques, slot_root = {}, {}
        for k in occ:
            r = find(k)
            cliques.setdefault(r, []).append(occ[k])
            slot_root[k] = r
        for members in cliques.values():
            members.sort(key=lambda m: (str(m["playlist"]), m["idx"] or 0))
        return cliques, slot_root

    def _pair_action_cell(self, a: dict, b: dict, pe: dict) -> QWidget:
        """A Keep / Replace combo for the song shared on this row. It lists EVERY
        playlist the song is in (so a 3- or 4-playlist duplicate is reachable from any
        row), and the SAME combo is repeated on each row the song occupies: pick a
        different copy on each row to replace several at once. The per-row choices are
        merged — deduped by slot — when Apply is pressed. Copies already controlled by
        the within-playlist section are skipped (no double control)."""
        root = None
        for side in (a, b):
            if side.get("slot") is not None:
                root = self.slot_clique.get(side["slot"])
                if root is not None:
                    break
        members = [m for m in self.cross_cliques.get(root, [])
                   if m["slot"] not in self.occ_seen]
        if not members:
            return self._resolved_above_label()
        return self._clique_control(members)

    @staticmethod
    def _resolved_above_label() -> QLabel:
        lbl = QLabel("↑ resolved above")
        lbl.setStyleSheet("color:#aaa; font-size:11px;")
        lbl.setToolTip(
            "Every copy of this song is already controlled by the within-playlist\n"
            "section above, so there is nothing left to resolve on this row.")
        return lbl

    def _clique_control(self, members: list) -> QWidget:
        """One Keep-all / Replace-in / Remove-from-<playlist> combo covering every copy
        of a song. 'Keep all' is a no-op for this row; Replace in a playlist opens the
        track picker for that one copy, Remove from it takes the copy out. One such
        combo is built per row the song occupies, each an independent 'clique'
        state; Apply merges them (dedup by slot). The chosen
        slots are NOT registered in `_occ_seen` — the within-playlist section owns that
        dedup, and several rows pointing at the same copy is resolved at Apply, not here."""
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        combo = QComboBox()
        combo.addItem("✅  Keep all", -1)
        for i, m in enumerate(members):
            combo.addItem(i18n.t("🔁  Replace in %s") % self._short(m['playlist']), i)
        for i, m in enumerate(members):
            combo.addItem(i18n.t("🗑  Remove from %s") % self._short(m['playlist']),
                          ("remove", i))
        combo.setMinimumWidth(170)
        row.addWidget(combo)
        # 3+ playlists → flag the row to the RIGHT of the combo (so the combo keeps its
        # size/position): replacing one copy still leaves the rest, so the user must act
        # on more than this single row to clear the song everywhere.
        if len(members) > 2:
            mark = QLabel("❗")
            mark.setStyleSheet("color:#c62828; font-weight:bold;")
            mark.setToolTip(
                i18n.t("This song is in %d open playlists. Replacing it on one\n"
                       "row leaves the other copies — pick a copy on each of its rows to\n"
                       "replace them all (the choices are merged when you press Apply).")
                % len(members))
            row.addWidget(mark)
        repl_lbl = QLabel("")
        repl_lbl.setTextFormat(Qt.TextFormat.PlainText)   # _repl_text carries a track title
        repl_lbl.setStyleSheet("color:#1565c0; font-size:11px;")
        repl_lbl.setToolTip("Pick a playlist again to choose a different track")
        row.addWidget(repl_lbl, stretch=1)

        state = {"kind": "clique", "combo": combo, "repl_lbl": repl_lbl,
                 "replacement": None, "members": members}
        self.occ_state.append(state)

        def on_action(_idx, st=state):
            st["replacement"] = None
            st["repl_lbl"].setText("")
            i = st["combo"].currentData()
            if not isinstance(i, int) or i < 0:   # Keep all, or a Remove
                return
            new = self._pick_replacement(st["members"][i]["entry"])
            if new is not None:
                st["replacement"] = new
                st["repl_lbl"].setText(self._repl_text(new))
            else:
                st["combo"].setCurrentIndex(0)        # cancelled → back to Keep all
        combo.activated.connect(on_action)
        return w

    def _dup_track_widget(self, rec: dict, show_file: bool, resolvable: bool):
        """One track line in the duplicate report. Read-only → a plain label; resolvable
        and backed by a real deck slot → the same line plus a Keep / Replace control
        (created once per occurrence, deduped across sections via `_occ_seen`)."""
        title = self._title_with_file(rec) if show_file else html.escape(rec.get("title", ""))
        prefix = f"#{rec.get('idx', '')}"
        key = rec.get("slot")
        if (not resolvable or key is None or rec.get("entry") is None
                or key in self.occ_seen):
            lbl = self._track_line(title, rec.get("path", ""), prefix=prefix)
            btn = self._make_play_btn(rec.get("path", ""))
            if btn is None:
                return lbl
            w = QWidget()
            row = QHBoxLayout(w)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(4)
            row.addWidget(btn, 0, Qt.AlignmentFlag.AlignTop)
            row.addWidget(lbl, 1)
            return w
        return self._resolve_row(rec, title, prefix, key)

    def _resolve_row(self, rec: dict, title: str, prefix: str, key) -> QWidget:
        """A track line with a Keep / Replace combo, registered for the Apply step."""
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 0, 0, 0)
        btn = self._make_play_btn(rec.get("path", ""))
        if btn is not None:
            row.addWidget(btn, 0, Qt.AlignmentFlag.AlignTop)
        lbl = QLabel(f"<b>{prefix}</b> &nbsp; {title}")
        lbl.setWordWrap(True)
        lbl.setToolTip(plain_tip(rec.get("path", "")))
        lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lbl.setStyleSheet("font-size:11px; margin-left:10px;")
        row.addWidget(lbl, stretch=2)

        combo = QComboBox()
        combo.addItem("✅  Keep", "keep")
        combo.addItem("🔁  Replace…", "replace")
        combo.addItem("🗑  Remove", "remove")
        combo.setFixedWidth(130)
        combo.setToolTip(i18n.t("K = keep · R = replace · D / X = remove"))
        self.row_keys.add(combo, w)
        row.addWidget(combo)

        repl_lbl = QLabel("")
        repl_lbl.setTextFormat(Qt.TextFormat.PlainText)   # _repl_text carries a track title
        repl_lbl.setStyleSheet("color:#1565c0; font-size:11px;")
        repl_lbl.setToolTip("Pick “Replace…” again to choose a different track")
        row.addWidget(repl_lbl, stretch=1)

        state = {"kind": "single",
                 "occ": {"entry": rec["entry"], "slot": rec["slot"]},
                 "combo": combo, "repl_lbl": repl_lbl, "replacement": None}
        self.occ_state.append(state)
        self.occ_seen[key] = state

        def on_action(_idx, st=state):
            if st["combo"].currentData() != "replace":
                st["replacement"] = None
                st["repl_lbl"].setText("")
                return
            self._choose_replacement(st, auto=True)
        combo.activated.connect(on_action)
        return w

    @staticmethod
    def _title_with_file(rec: dict) -> str:
        """'Title · filename.mp3' — the filename muted, so similar (different-file)
        matches can be told apart at a glance."""
        fname = html.escape(Path(rec["path"]).name)
        return (f"{html.escape(rec['title'])}"
                f"  <span style='color:#777;'>· {fname}</span>")

    @staticmethod
    def _track_line(title: str, path_tip: str, prefix: str = "") -> QLabel:
        head = f"<b>{prefix}</b> &nbsp; " if prefix else ""
        lbl = QLabel(f"{head}{title}")
        lbl.setWordWrap(True)
        lbl.setToolTip(plain_tip(path_tip))
        lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lbl.setStyleSheet("font-size:11px; margin-left:10px;")
        return lbl

    @staticmethod
    def _repl_text(entry) -> str:
        genre = dance_name(entry.dance, entry.dance or "")
        prefix = f"[{genre}] " if genre else ""
        return f"→ {prefix}{entry.title[:40]}"

    def _choose_replacement(self, st: dict, auto: bool = False):
        new = self._pick_replacement(st["occ"]["entry"])
        if new is not None:
            st["replacement"] = new
            st["repl_lbl"].setText(self._repl_text(new))
        elif auto and st["replacement"] is None:
            # Auto-opened picker was cancelled with nothing chosen → revert to Keep.
            st["combo"].setCurrentIndex(0)

    def pending_replacements(self) -> list:
        """The tracks picked as replacements so far, not yet applied."""
        return [st["replacement"] for st in self.occ_state
                if st["replacement"] is not None]

    @staticmethod
    def _chosen_occ(st: dict):
        """(occurrence, action) a state resolves to — the occurrence is its entry +
        slot, the action "replace" or "remove" — or None when set to Keep. A
        within-playlist 'single' state acts on its one slot; a cross-playlist
        'clique' state on the slot of the playlist picked in its combo."""
        data = st["combo"].currentData()
        if st.get("kind") == "clique":
            if isinstance(data, int) and data >= 0:
                return st["members"][data], "replace"
            if isinstance(data, tuple):
                return st["members"][data[1]], "remove"
            return None
        return (st["occ"], data) if data in ("replace", "remove") else None

    def _on_apply(self):
        # A song in N playlists shows the same Keep / Replace combo on each of its N
        # rows, so the user may target the same copy from more than one row. Consolidate:
        # collect every Replace / Remove choice keyed by deck slot, so each slot is
        # changed at most once. Two rows asking to replace the SAME slot with
        # DIFFERENT tracks, or to replace one copy another row removes, is a genuine
        # conflict the user must settle. A removal travels as (slot, None).
        chosen = {}          # slot → (slot, replacement or None)
        missing = 0
        conflicts = 0
        for st in self.occ_state:
            picked = self._chosen_occ(st)
            if picked is None:
                continue
            occ, action = picked
            new = st["replacement"] if action == "replace" else None
            if action == "replace" and new is None:
                missing += 1
                continue
            slot = occ["slot"]
            prev = chosen.get(slot)
            if prev is not None and not self._same_entry(prev[1], new):
                conflicts += 1
                continue
            chosen[slot] = (slot, new)
        if missing:
            ask.warn(
                self, "Resolve duplicates",
                i18n.t("%d occurrence(s) are set to Replace but have no replacement "
                       "track yet.\nPick a track for each, or switch them back to Keep.") % missing)
            return
        if conflicts:
            ask.warn(
                self, "Resolve duplicates",
                i18n.t("%d copy/copies are set to two different changes on "
                       "different rows.\nChoose the same on each, or set one back "
                       "to Keep all.") % conflicts)
            return
        resolutions = list(chosen.values())
        if not resolutions:
            ask.inform(
                self, "Resolve duplicates",
                "Nothing to change — no occurrence is set to Replace or Remove.")
            return
        self.resolutions = resolutions
        self.accept()

    @staticmethod
    def _same_entry(a, b) -> bool:
        """Whether two replacement entries point at the same track (by path, falling
        back to identity for entries without a path)."""
        pa = getattr(a, "path", None)
        pb = getattr(b, "path", None)
        if pa is not None and pb is not None:
            return str(pa) == str(pb)
        return a is b


