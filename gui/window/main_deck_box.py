"""The box around each deck: its header (badge, name, mode and warm-up
buttons, the click menu, renaming in place) and the badge row with the
running totals under it.

Split off gui.window.main_decks as a MainWindow mixin; DeckLayoutMixin
inherits it, so MainWindow keeps its list of bases.
"""
import logging
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from gui.common import (
    DANCE_SHORT,
    fmt_track_secs,
    plain_tooltip,
    platform_keys,
    reveal_own_file,
)
from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from planner import i18n
from planner.generate.warmup import WARMUP_ORDER, warmup_code
from shared.stores import (
    save_settings,
)

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.decks")


def dance_counts_line(entries) -> str:
    """Songs per dance in running order — "LW 3 · TG 3 · DF 2 · other 1".
    Social dances go by their short code; a track of no known dance counts as
    "other"."""
    counts: dict = {}
    for e in entries:
        code = warmup_code(e)
        counts[code] = counts.get(code, 0) + 1
    order = sorted(counts, key=lambda c: (c is None, WARMUP_ORDER.get(c, 99), c or ""))
    return " · ".join(
        f"{i18n.t('other') if c is None else DANCE_SHORT.get(c, c)}"
        f" {counts[c]}" for c in order)


class _TotalBadge(QLabel):
    """The Σ badge under a playlist; a click opens / closes its per-dance line."""
    clicked = Signal()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            ev.accept()
            return
        super().mousePressEvent(ev)


class DeckBoxMixin(MainWindowHost):
    """Each deck's box: header, header menu, inline rename, badge row, totals."""

    def _make_deck_box(self, table: PlaylistTable, title: str) -> QWidget:
        """A titled container (header label + table) used for each deck/wishlist.
        Click the header to focus the deck; double-click it to rename."""
        box = QWidget()
        self.deck(table).box = box
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        hdr = QLabel()
        hdr.setTextFormat(Qt.TextFormat.PlainText)      # a deck name is text
        hdr.setStyleSheet(self.DECK_HDR_IDLE)
        hdr.setToolTip("Click to focus · right-click or double-click to rename")
        plain_tooltip(hdr)
        hdr.mouseDoubleClickEvent = lambda _e, t=table: self._begin_inline_rename(t)
        if table in self._deckset.wishlists:
            # Wishlist headers can be dragged onto one another to swap the two
            # wishlists' position (their tracks + name trade places). Works in the
            # 2-up row and the 2×2 grid alike, since it just swaps content.
            hdr.setAcceptDrops(True)
            hdr.mousePressEvent = lambda e, t=table: self._wish_header_press(e, t)
            hdr.mouseMoveEvent = lambda e, t=table: self._wish_header_move(e, t)
            hdr.dragEnterEvent = self._wish_header_drag_enter
            hdr.dragMoveEvent = self._wish_header_drag_enter
            hdr.dropEvent = lambda e, t=table: self._wish_header_drop(e, t)
        else:
            hdr.mousePressEvent = lambda e, t=table: self._on_header_press(e, t)
        self.deck(table).header = hdr
        self.deck(table).name = title
        self.deck(table).default_name = title
        hdr.setText(self._deck_header_text(table, False))
        # Per-deck mode button, cycling 🔒 static → 🔓 dynamic → ✋ free order
        # (decks only; the flat wishlist has none).
        hb = QHBoxLayout()
        hb.setContentsMargins(0, 0, 0, 0)
        hb.setSpacing(3)
        if self._is_deck(table):
            # Parented to the box straight away: _refresh_mode_btn below calls
            # setVisible(), and on a widget that has no parent yet that means
            # "show a top-level WINDOW" — sixteen 44×19 windows flashing across
            # the desktop before the loading splash even appears.
            mode_btn = QToolButton(box)
            mode_btn.setText("🔒")
            mode_btn.setAutoRaise(True)
            mode_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            mode_btn.clicked.connect(lambda _=False, t=table: self._cycle_deck_mode(t))
            self.deck(table).mode_btn = mode_btn
            self._refresh_mode_btn(table)   # glyph + tooltip for the current mode
            hb.addWidget(mode_btn)
        # Fold-to-tab toggle (decks AND wishlists): collapse to the header strip so
        # the other open playlists dynamically get the space. The stand-alone warm-up
        # panel has no fold (it's a single full-width list).
        hb.addWidget(hdr, stretch=1)
        if self._is_deck(table) or table in self._deckset.wishlists:
            fold_btn = QToolButton()
            fold_btn.setAutoRaise(True)
            fold_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            fold_btn.clicked.connect(lambda _=False, t=table: self._toggle_deck_fold(t))
            self.deck(table).fold_btn = fold_btn
            self._refresh_fold_btn(table)   # arrow + tooltip for the open state
            hb.addWidget(fold_btn)
        # The stand-alone warm-up (Eintanzen) panel gets a compact toggle (fold to a
        # header tab), the twin of the decks' fold. Showing / hiding it entirely is
        # the 🤸 Eintanzen toolbar toggle (mirrors the ⭐ wishlist toggle).
        if table is self._deckset.warmup_table:
            self._add_warmup_buttons(table, hb)
        v.addLayout(hb)
        v.addWidget(table, stretch=1)
        row = self._make_badge_row(table)
        v.addWidget(row)
        # Zero-stretch spacer: invisible while the table is shown, but when the
        # playlist is folded it soaks up any leftover height so the header tab
        # stays pinned to the TOP of the box instead of floating centered.
        v.addStretch(0)
        return box

    def _add_warmup_buttons(self, table, hb):
        """🔀 shuffle, 🩺 check-up and ▾ fold on the warm-up panel's header."""
        # 🔀 only on the ETDS party list: the same titles in a fresh order.
        self.warmup_shuffle_btn = QToolButton()
        self.warmup_shuffle_btn.setText("🔀")
        self.warmup_shuffle_btn.setAutoRaise(True)
        self.warmup_shuffle_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.warmup_shuffle_btn.setToolTip(
            "Shuffle — the whole list at random, or refresh the proven\n"
            "start with titles from further down (asks how).")
        self.warmup_shuffle_btn.setAccessibleName(i18n.t("Shuffle the party list"))
        self.warmup_shuffle_btn.clicked.connect(
            lambda _=False: self._ask_and_shuffle_warmup())
        hb.addWidget(self.warmup_shuffle_btn)
        # 🩺 the rules the list was built from, read back off the list as
        # it now stands — it gets edited after the build, and nothing else
        # re-checks it. A check-up, not a tick: ✓ read as "this list is
        # fine" when the button is what goes looking.
        self.warmup_check_btn = QToolButton()
        self.warmup_check_btn.setText("🩺")
        self.warmup_check_btn.setAutoRaise(True)
        self.warmup_check_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.warmup_check_btn.setToolTip(
            "Check the party list — rounds, the late WW / PD rules,\n"
            "duplicates, takt and over-long titles.")
        self.warmup_check_btn.setAccessibleName(i18n.t("Check the party list"))
        self.warmup_check_btn.clicked.connect(
            lambda _=False: self._check_party_list())
        hb.addWidget(self.warmup_check_btn)
        # ✋ the list as a running order edited by hand: any row dragged
        # anywhere, nothing re-cut or re-rolled. A switch: pressed = manual,
        # a second click builds the automatic grouping again. On the LEFT of
        # the header, where a deck's 🔒/🔓/✋ mode button sits.
        manual_btn = QToolButton()
        manual_btn.setText("✋")
        manual_btn.setAutoRaise(True)
        manual_btn.setCheckable(True)
        manual_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        manual_btn.clicked.connect(
            lambda _=False: self._warmup_toggle_manual(manual_btn))
        hb.insertWidget(0, manual_btn)
        table.loaded.connect(lambda *_: self._sync_warmup_manual_btn(manual_btn))
        table.cleared.connect(lambda *_: self._sync_warmup_manual_btn(manual_btn))
        self._sync_warmup_manual_btn(manual_btn)
        # Connected after the window's own cleared handler, so it sees the
        # list already wiped.
        table.loaded.connect(self._sync_warmup_shuffle_btn)
        table.cleared.connect(self._sync_warmup_shuffle_btn)
        self._sync_warmup_shuffle_btn()
        self.warmup_fold_btn = QToolButton()
        self.warmup_fold_btn.setText("▾")
        self.warmup_fold_btn.setAutoRaise(True)
        self.warmup_fold_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.warmup_fold_btn.setToolTip(
            i18n.t("Compact the %s panel to its header tab —\n"
                   "click the tab (or this arrow) to open it again.")
            % self._warmup_default_name())
        self.warmup_fold_btn.setAccessibleName(i18n.t("Fold the panel to its header"))
        self.warmup_fold_btn.clicked.connect(
            lambda _=False: self._toggle_warmup_fold())
        hb.addWidget(self.warmup_fold_btn)

    def _make_badge_row(self, table):
        """The bar under the table: Σ or count badge, and the ⏭/✋ switch."""
        # The bar under the table: the song counter filling it, the ⏭/✋
        # auto-advance switch on the right. The switch used to float in the
        # table's own bottom-right corner, where it covered the last rows and
        # ended up across the middle of the list once the rows scrolled under
        # it; down here it is next to the count and covers nothing.
        badge = None
        # Σ total play time badge below each deck (the whole playlist) — the
        # Eintanzen / party panel is a playlist too, so it gets one as well.
        if self._is_deck(table) or table is self._deckset.warmup_table:
            tot = _TotalBadge("")
            tot.setStyleSheet(
                "color:#2c4a73; background:#eef3fb; border:1px solid #c9d6ea; "
                "border-radius:4px; padding:2px 6px; font-size:11px;")
            tot.setToolTip("Total play time of this playlist\n"
                           "(↳ backup rows not counted — they only play as stand-ins)\n"
                           "Click ▸ for the songs per dance")
            plain_tooltip(tot)
            tot.setCursor(Qt.CursorShape.PointingHandCursor)
            tot.clicked.connect(self._toggle_totals_by_dance)
            tot.setVisible(False)
            self.deck(table).total_lbl = tot
            badge = tot
        # Title-count badge below each wishlist (like the "✦new" fresh indicator).
        if table in self._deckset.wishlists:
            cnt = QLabel("")
            cnt.setStyleSheet(
                "color:#7a5b00; background:#fff8e6; border:1px solid #e6d28a; "
                "border-radius:4px; padding:2px 6px; font-size:11px;")
            cnt.setToolTip("Number of titles in this wishlist")
            plain_tooltip(cnt)
            self.deck(table).count_lbl = cnt
            badge = cnt
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(6)
        # The badge takes the width instead of a spacer, so its highlight runs
        # the length of the bar the way it did before the switch moved down
        # here — no stripe of bare background between the count and the switch.
        if badge is not None:
            rl.addWidget(badge, 1)
        # No alignment flag, so the switch is given the whole height of the bar
        # and grows with it: opened to its per-dance line the Σ badge is two
        # rows tall, and a one-row switch pinned to the top of it read as a
        # button dropped beside a badge rather than the other half of one strip.
        # The width is still its own — the badge above takes the stretch.
        switch = table.advance_toggle()
        switch.setSizePolicy(QSizePolicy.Policy.Fixed,
                             QSizePolicy.Policy.Ignored)
        rl.addWidget(switch, 0)
        self.deck(table).badge_row = row
        return row

    def _on_header_press(self, e, table: PlaylistTable):
        """Left-click focuses the deck (and clears its row selection, so a following
        Del wipes the whole playlist); right-click opens rename + 💾 save + the
        static⇄dynamic toggle (decks), or rename + 📂 Show in Explorer + 💾 save +
        fold (wishlists)."""
        if e.button() == Qt.MouseButton.RightButton:
            if self._is_deck(table):
                is_folded = self.deck(table).folded
                menu = QMenu(self)
                ren = menu.addAction("✏  Rename")
                ren.setEnabled(not is_folded)
                # The playlist's own file, like the song rows offer theirs.
                m3u = table.m3u_path
                reveal = menu.addAction("📂  Show in Explorer" if m3u else
                                        "📂  Show in Explorer (not saved as a file yet)")
                reveal.setEnabled(m3u is not None)
                save_acts = self._add_header_save_actions(menu, table)
                mode_acts = {}
                if not table.player_only():   # nothing to switch where nobody plans
                    menu.addSeparator()
                    cur_mode = self._deck_mode(table)
                    for mode, label in (
                            ("static", "🔒  Static — a drop replaces one slot"),
                            ("dynamic", "🔓  Dynamic — drops build rounds & heats"),
                            ("free", "✋  Free order — drag any row anywhere")):
                        act = menu.addAction(label)
                        act.setCheckable(True)
                        act.setChecked(mode == cur_mode)
                        act.setEnabled(not is_folded)
                        mode_acts[act] = mode
                fold_btn = self.deck(table).fold_btn
                # Under a 🎨 look the arrow is the button's icon, not its text.
                fold_arrow = ((fold_btn.property("lookGlyph") or fold_btn.text())
                              if fold_btn is not None else "▾")
                fold = menu.addAction(
                    f"{fold_arrow}  " + i18n.t("Unfold this playlist" if is_folded
                                               else "Fold to a tab"))
                menu.addSeparator()
                clear = menu.addAction("🧹  Empty this playlist")
                clear.setEnabled(table.rowCount() > 0)
                # With 1–4 playlists there is no tab bar to right-click.
                new_day = self._add_new_day_action(menu)
                chosen = menu.exec(e.globalPosition().toPoint())
                if chosen is ren:
                    self._begin_inline_rename(table)
                elif chosen is reveal and m3u is not None:
                    reveal_own_file(m3u, self)
                elif chosen in save_acts:
                    save_acts[chosen]()
                elif chosen in mode_acts:
                    self._set_deck_mode(table, mode_acts[chosen])
                elif chosen is fold:
                    self._toggle_deck_fold(table, not is_folded)
                elif chosen is clear:
                    table.clear_entire()
                elif chosen is new_day:
                    self._new_day_tab()
            elif table is self._deckset.warmup_table:
                if self.warmup_folded:
                    self._toggle_warmup_fold(False)
                else:
                    self._begin_inline_rename(table)
            else:
                # A wishlist: rename, its file and the fold — the deck menu minus the
                # planning modes.
                is_folded = self.deck(table).folded
                menu = QMenu(self)
                ren = menu.addAction("✏  Rename")
                ren.setEnabled(not is_folded)
                m3u = table.m3u_path
                reveal = menu.addAction("📂  Show in Explorer" if m3u else
                                        "📂  Show in Explorer (not saved as a file yet)")
                reveal.setEnabled(m3u is not None)
                save_acts = self._add_header_save_actions(menu, table)
                fold = menu.addAction("Unfold this wishlist" if is_folded
                                      else "Fold to a tab")
                caption = self._wish_expand_caption(table)
                expand = menu.addAction(caption) if caption else None
                if expand is not None:
                    expand.setText(platform_keys(expand.text()))
                chosen = menu.exec(e.globalPosition().toPoint())
                if chosen is ren:
                    self._begin_inline_rename(table)
                elif chosen is reveal and m3u is not None:
                    reveal_own_file(m3u, self)
                elif chosen in save_acts:
                    save_acts[chosen]()
                elif chosen is fold:
                    self._toggle_deck_fold(table, not is_folded)
                elif expand is not None and chosen is expand:
                    self._expand_wishlist(table)
        else:
            # Clicking a folded tab re-opens the deck.
            if table is self._deckset.warmup_table:
                if self.warmup_folded:
                    self._toggle_warmup_fold(False)
            elif self.deck(table).folded:
                self._toggle_deck_fold(table, False)
            table.clearSelection()
            table.setFocus(Qt.FocusReason.MouseFocusReason)

    def _add_header_save_actions(self, menu: QMenu, table: PlaylistTable) -> dict:
        """💾 Save as M3U… (and 🏆 filing, where a Tournaments tree is kept) in a
        header menu, as a song row offers them: {action: what it runs}."""
        has_songs = table.row_meta.has_songs()
        save = menu.addAction("💾  Save as M3U…")
        save.setEnabled(has_songs)
        acts = {save: lambda: self._on_table_save_requested(table)}
        if getattr(self, "tourney_tree", None) is not None:
            tree = menu.addAction("🏆  Save and add to Tournaments…")
            tree.setEnabled(has_songs)
            acts[tree] = lambda: self._on_table_save_requested(table, file_in_tree=True)
        return acts

    def _begin_inline_rename(self, table: PlaylistTable):
        """Edit a deck/wishlist title in place (tab-style) — no dialog. The header
        label is swapped for a QLineEdit; Enter / focus-out commits, Esc cancels."""
        hdr = self.deck(table).header
        if hdr is None or self.deck(table).folded:
            return   # no in-place rename inside a folded tab strip
        # Tear down any rename still open (commit it). A stale edit that never got
        # focus-out would otherwise block EVERY future rename — the "can't rename"
        # symptom — so never silently bail on a dangling editor.
        if getattr(self, "rename_edit", None) is not None:
            self._commit_inline_rename()
        box = hdr.parentWidget()
        lyt = box.layout() if box else None
        if lyt is None:
            return
        # Deck headers sit in a nested HBox (mode toggle + label); indexOf on the
        # outer VBox returns -1 there, which used to append the editor at the
        # BOTTOM of the deck box — find the layout that actually holds the label.
        idx = lyt.indexOf(hdr)
        if idx < 0:
            for i in range(lyt.count()):
                item = lyt.itemAt(i)
                sub = item.layout() if item is not None else None
                if sub is not None and sub.indexOf(hdr) >= 0:
                    lyt = sub
                    idx = sub.indexOf(hdr)
                    break
        if idx < 0 or not isinstance(lyt, QBoxLayout):
            return
        edit = QLineEdit(self.deck(table).name)
        edit.setStyleSheet(self.DECK_HDR_IDLE)
        hdr.setVisible(False)
        lyt.insertWidget(idx, edit)
        self.rename_edit = edit
        edit.selectAll()
        edit.setFocus(Qt.FocusReason.MouseFocusReason)

        def _finish(commit: bool):
            if self.rename_edit is not edit:
                return   # already torn down (guards the editingFinished/Esc race)
            self.rename_edit = None
            self.rename_finish = None
            if commit:
                txt = edit.text().strip()
                if txt:
                    self.set_deck_name(table, txt)   # autosaves the new title
            lyt.removeWidget(edit)
            edit.deleteLater()
            hdr.setVisible(True)

        def _key(e, _orig=edit.keyPressEvent):
            if e.key() == Qt.Key.Key_Escape:
                _finish(False)
                return
            _orig(e)

        # Expose the active editor's teardown so a re-entrant rename can flush it.
        self.rename_finish = _finish
        edit.keyPressEvent = _key
        edit.returnPressed.connect(lambda: _finish(True))
        edit.editingFinished.connect(lambda: _finish(True))

    def _commit_inline_rename(self):
        """Flush the in-progress inline rename (if any), committing its text."""
        finish = getattr(self, "rename_finish", None)
        if finish is not None:
            finish(True)

    def _update_deck_totals(self):
        """Refresh the Σ total-play-time badge under each deck (whole playlist)
        and under the Eintanzen / party panel."""
        by_dance = bool(self._settings.get("totals_by_dance"))
        for d in self._deckset.deck_of.values():
            lbl = d.total_lbl
            if lbl is None:
                continue
            table = d.table
            entries = table.row_meta.heat_entries()
            n = len(entries)
            secs = sum(int(getattr(e, "duration", 0) or 0) for e in entries)
            if n:
                # Two whole keys rather than a word glued onto a number: the
                # plural is not an "s" in every language.
                count = (i18n.t("Σ  %d song") if n == 1
                         else i18n.t("Σ  %d songs")) % n
                lbl.setText(f"{'▾' if by_dance else '▸'}  " + count
                            + (f"  ·  ~{fmt_track_secs(secs)}" if secs else "")
                            + (f"\n{dance_counts_line(entries)}" if by_dance else ""))
            else:
                lbl.setText("")
            folded = (self.warmup_folded if table is self._deckset.warmup_table
                      else self.deck(table).folded)
            lbl.setVisible(bool(n) and not folded)

    def _toggle_totals_by_dance(self):
        """▸ / ▾ on a Σ badge: show or hide the songs per dance — under every
        playlist at once, remembered across restarts."""
        self._settings["totals_by_dance"] = not self._settings.get("totals_by_dance")
        save_settings(self._settings)
        self._update_deck_totals()
