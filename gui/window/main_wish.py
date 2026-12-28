"""⭐ The wishlists: their own grid, their headers, their counts.

Split off gui/window/main_decks.py as a MainWindow mixin. A wishlist is a flat list of
candidates, not a draw — it has its own layout beside the decks, its own
drag-to-swap header and its own housekeeping against the planned playlists.
"""
import logging
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QMimeData,
    Qt,
)
from PySide6.QtGui import (
    QDrag,
)
from PySide6.QtWidgets import (
    QApplication,
)

from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from planner import i18n
from planner.generate.suggester import PlaylistSuggester
from planner.models import ALLOW_REPEAT
from planner.playlist.planned import is_planned
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.wish")


class WishlistMixin(MainWindowHost):
    """⭐ Wishlist layout, headers, counts and housekeeping."""

    def _reset_wishlist_name(self, table: PlaylistTable):
        """Reset a wishlist's header title back to its default (called when it's
        emptied). `set_deck_name` refreshes the header and autosaves the session.
        An empty wishlist is no file any more either (📂 on its header)."""
        table.m3u_path = None
        default_name = self.deck(table).default_name
        if default_name:
            self.set_deck_name(table, default_name)

    def _wish_header_press(self, e, table: PlaylistTable):
        """Record the press origin (so a real drag can be told apart from a click),
        then fall through to the normal header click (focus / right-click menu)."""
        if e.button() == Qt.MouseButton.LeftButton:
            self.wish_drag_origin = e.position().toPoint()
        else:
            self.wish_drag_origin = None
        self._on_header_press(e, table)

    def _wish_header_move(self, e, table: PlaylistTable):
        """Start a wishlist-swap drag once the cursor leaves the click threshold."""
        if not (e.buttons() & Qt.MouseButton.LeftButton):
            return
        origin = getattr(self, "wish_drag_origin", None)
        pos = e.position().toPoint()
        if origin is None or (pos - origin).manhattanLength() < QApplication.startDragDistance():
            return
        self.wish_drag_origin = None
        header = self.deck(table).header
        if header is None:
            return
        drag = QDrag(header)
        mime = QMimeData()
        mime.setData(self.WISH_REORDER_MIME,
                     str(self._deckset.wishlists.index(table)).encode("ascii"))
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.MoveAction)

    def _wish_header_drag_enter(self, e):
        """Accept only another wishlist header being dragged over."""
        if e.mimeData().hasFormat(self.WISH_REORDER_MIME):
            e.acceptProposedAction()
        else:
            e.ignore()

    def _wish_header_drop(self, e, table: PlaylistTable):
        """Drop a dragged wishlist header onto this one → swap the two wishlists."""
        md = e.mimeData()
        if not md.hasFormat(self.WISH_REORDER_MIME):
            e.ignore()
            return
        try:
            src_idx = int(bytes(md.data(self.WISH_REORDER_MIME)).decode("ascii"))
        except ValueError:
            e.ignore()
            return
        if not (0 <= src_idx < len(self._deckset.wishlists)) or self._deckset.wishlists[src_idx] is table:
            e.ignore()
            return
        e.acceptProposedAction()
        self._swap_wishlists(self._deckset.wishlists[src_idx], table)

    def _swap_wishlists(self, a: PlaylistTable, b: PlaylistTable):
        """Exchange two wishlists' tracks and names — the user-visible effect of
        dragging one wishlist onto another to switch their positions.

        A title playing from one of them moves with its list and keeps
        playing: the marker comes off first (a list reloaded without its
        playing title stops the music) and goes back on where it landed."""
        a_entries = a.row_meta.entries()
        b_entries = b.row_meta.entries()
        a_name = self.deck(a).name
        b_name = self.deck(b).name
        held = next((t for t in (a, b) if t.current_play_row >= 0), None)
        playing = held.row_meta.entry_at(held.current_play_row) if held else None
        if held is not None:
            near = held.current_play_row
            held.current_play_row = -1
        a_placed, b_placed = a.row_meta.placements(), b.row_meta.placements()
        desk = self._acting_desk()
        desk._between.follow_swap(a, b)   # ⏸ a pause goes along too
        with self._autosave_held(), self._cues_held():
            a.load_wishlist(b_entries, a.play_cb, a.suggester)
            b.load_wishlist(a_entries, b.play_cb, b.suggester)
            a.adopt_row_ids(b_placed)
            b.adopt_row_ids(a_placed)
            if playing is not None:
                self._readopt_playing(b if held is a else a, playing.path, near)
            desk._trade_play_values(a, b)
            a.m3u_path, b.m3u_path = b.m3u_path, a.m3u_path
            if a_name is not None and b_name is not None:
                self.set_deck_name(a, b_name)
                self.set_deck_name(b, a_name)
        self._update_wish_counts()
        self._autosave_playlist()
        self.statusBar().showMessage(i18n.t("⭐ Swapped %s ⇄ %s") % (a_name, b_name))

    def _wire_wishlist(self, table: PlaylistTable):
        """Lazily attach playback / similar-track drop support to a wishlist."""
        if table.suggester is not None:
            return
        sug = self.suggester or (PlaylistSuggester(self.library.lib) if self.library.lib else None)
        if sug is not None:
            table.load_wishlist([], play_cb=self._play_on_desk, suggester=sug)

    def _wish_label(self) -> str:
        """Cycle-button caption for the current wishlist state (count, or 2×2 at grid)."""
        if getattr(self, "wish_grid", False):
            return "4 wishlists (2×2)"   # no ⭐: the button's icon paints it
        return self.WISH_LABELS[self.wish_state]

    def _rebuild_wish_layout(self):
        """Wire the wishlist splitter for the current shape: a single row of boxes, or
        — only with 4 wishlists and grid mode on — a 2×2 stack (wish 1/3 left, 2/4
        right, mirroring the deck grid). Reparents the 4 boxes between _wish_split and
        its two column splitters."""
        boxes = (self.grid.wish_box, self.grid.wish_box2, self.grid.wish_box3, self.grid.wish_box4)
        grid = bool(getattr(self, "wish_grid", False)) and self.wish_state == 4
        for w in (*boxes, self.grid.wish_col1, self.grid.wish_col2):
            w.setParent(None)
        if grid:
            self.grid.wish_col1.addWidget(self.grid.wish_box)
            self.grid.wish_col1.addWidget(self.grid.wish_box3)
            self.grid.wish_col2.addWidget(self.grid.wish_box2)
            self.grid.wish_col2.addWidget(self.grid.wish_box4)
            self.grid.wish_col1.setSizes([500, 500])
            self.grid.wish_col2.setSizes([500, 500])
            self.grid.wish_split.addWidget(self.grid.wish_col1)
            self.grid.wish_split.addWidget(self.grid.wish_col2)
            self.grid.wish_split.setSizes([500, 500])
        else:
            for b in boxes:
                self.grid.wish_split.addWidget(b)
        self.wish_grid_active = grid

    def _wish_grid_on(self) -> bool:
        return bool(getattr(self, "wish_grid_active", False))

    def _wish_col_pair(self, table) -> tuple:
        """The two wishlists sharing a column in 2×2 mode (left 1&3, right 2&4)."""
        if table in (self._deckset.wishlist, self._deckset.wishlist3):
            return (self._deckset.wishlist, self._deckset.wishlist3)
        return (self._deckset.wishlist2, self._deckset.wishlist4)

    def _wish_col_folded(self, table) -> bool:
        """True when every visible wishlist in this one's 2×2 column is folded."""
        vis = [t for t in self._wish_col_pair(table) if self._box_shown(t)]
        return bool(vis) and all(self.deck(t).folded for t in vis)

    def _wish_is_top(self, table) -> bool:
        """In 2×2 mode the upper wishlists (1, 2) are 'top'; a row reads all as top."""
        if self._wish_grid_on():
            return table in (self._deckset.wishlist, self._deckset.wishlist2)
        return True

    def _wish_is_left(self, table) -> bool:
        return table in (self._deckset.wishlist, self._deckset.wishlist3)

    def _wish_split_for(self, table):
        """The splitter a wishlist's box actually lives in (its column in 2×2 mode)."""
        if self._wish_grid_on():
            return (self.grid.wish_col1 if table in (self._deckset.wishlist, self._deckset.wishlist3)
                    else self.grid.wish_col2)
        return self.grid.wish_split

    def _wish_fold_group(self, table) -> tuple:
        """The fold-neighbour group: the 2×2 column pair, else all wishlists in a row."""
        return self._wish_col_pair(table) if self._wish_grid_on() else tuple(self._deckset.wishlists)

    def _wishes_beside(self, wl) -> list:
        """The other wishlists on screen."""
        return [t for t in self._deckset.wishlists
                if t is not wl and self._box_shown(t)]

    def _wish_is_expanded(self, wl) -> bool:
        """True if `wl` is the one open wishlist left."""
        return (not self.deck(wl).folded
                and all(self.deck(t).folded for t in self._wishes_beside(wl)))

    def _wish_expand_caption(self, wl) -> str | None:
        """↔ What the expand entry says for `wl`; None with no other wishlist shown."""
        if not self._wishes_beside(wl):
            return None
        return ("↔  Show all wishlists again\tCtrl+Shift+E" if self._wish_is_expanded(wl)
                else "↔  Expand this wishlist\tCtrl+Shift+E")

    def _expand_wishlist(self, wl) -> None:
        """↔ `wl` gets the area and the other wishlists go down to tabs; with that
        already so, they all open again."""
        back = self._wish_is_expanded(wl)
        self._toggle_deck_fold(wl, folded=False)   # first: never all folded on the way
        for t in self._wishes_beside(wl):
            self._toggle_deck_fold(t, folded=not back)

    def _expand_focused_wishlist(self) -> None:
        """Ctrl+Shift+E — the focused wishlist; a deck in focus has nothing to expand."""
        table = getattr(self, "focused_table", None)
        if table in self._deckset.wishlists and self._wishes_beside(table):
            self._expand_wishlist(table)

    def _update_wish_area(self):
        """The wishlist area follows the cycle (_wish_state): 0 off · 1..4 show that many
        wishlists, in every deck view. State 0 hides it entirely (even with multiple
        decks). With 4 wishlists and _wish_grid on they stack 2×2 instead of in a row."""
        state = self.wish_state
        show_area = state >= 1
        self.grid.wish_split.setVisible(show_area)
        boxes = (self.grid.wish_box, self.grid.wish_box2, self.grid.wish_box3, self.grid.wish_box4)
        for i, box in enumerate(boxes):
            box.setVisible(show_area and i < state)
        if show_area:
            for i, wl in enumerate(self._deckset.wishlists):
                if i < state:
                    self._wire_wishlist(wl)
            if self._wish_grid_on():
                # 2×2: two equal columns, each two equal rows.
                self.grid.wish_split.setSizes([500, 500])
                self.grid.wish_col1.setSizes([500, 500])
                self.grid.wish_col2.setSizes([500, 500])
            else:
                # Replay the user's remembered drag for this wish-state if there is one;
                # otherwise fall back to the default ratio. Wishlists 1 & 2 are the primary
                # lists (std / lat) and get ~2.5× the width of the scratch lists 3 & 4 — Qt
                # scales these weights proportionally, so 2 shown is a clean 50:50, 3 is
                # ~42:42:17, and 4 is ~36:36:14:14. Hidden boxes get 0; folded wishlists are
                # re-clamped right after by _sync_wish_fold_constraints.
                remembered = self.wish_sizes.get(state)
                if remembered and len(remembered) == len(boxes):
                    sizes = [remembered[i] if i < state else 0 for i in range(len(boxes))]
                else:
                    weights = (1000, 1000, 400, 400)
                    sizes = [weights[i] if i < state else 0 for i in range(len(boxes))]
                self.grid.wish_split.setSizes(sizes)
        # Which wishlists count as "all folded" depends on visibility.
        self._sync_wish_fold_constraints()

    def _on_wish_split_moved(self, *_):
        """User dragged a wishlist divider → remember this layout for the current
        wish-state so _update_wish_area replays it instead of the default ratio.
        (setSizes() doesn't re-emit splitterMoved, so our own resizes don't recurse.)
        The 2×2 grid keeps equal panes and isn't remembered here."""
        if self._wish_grid_on():
            return
        if self.wish_state >= 1:
            self.wish_sizes[self.wish_state] = self.grid.wish_split.sizes()

    def _set_wish_state(self, state: int, grid: bool = False):
        """Apply a wishlist-area state (0 off · 1..4 wishlists; grid stacks 4 as 2×2):
        rewire the splitter shape, update the cycle button label and re-render.
        Single source of truth used by the cycle button and the restore path.
        The view is kept in the session autosave, like the deck view: the ⭐
        button saves it there, a restore or an undo only applies it."""
        self.wish_state = state if state in (0, 1, 2, 3, 4) else 1
        self.wish_grid = bool(grid) and self.wish_state == 4
        self.dual_wish_btn.setProperty("countText", str(self.wish_state))
        self._set_toolbar_btn_text(self.dual_wish_btn, self._wish_label())
        self._rebuild_wish_layout()
        self._update_wish_area()

    def _cycle_wish_view(self, back: bool = False):
        """⭐ button: cycle off → 1 → 2 → 3 → 4 → 4 stacked 2×2 → off (the 'off' state
        disables wishlists completely, even with multiple decks). A right click
        (`back`) walks the same ring the other way."""
        if back:
            if self.wish_state == 4 and self.wish_grid:
                self._set_wish_state(4)
            elif self.wish_state == 0:
                self._set_wish_state(4, grid=True)
            else:
                self._set_wish_state(
                    {4: 3, 3: 2, 2: 1, 1: 0}.get(self.wish_state, 1))
        elif self.wish_state == 4 and not self.wish_grid:
            self._set_wish_state(4, grid=True)
        elif self.wish_state == 4 and self.wish_grid:
            self._set_wish_state(0)
        else:
            self._set_wish_state({0: 1, 1: 2, 2: 3, 3: 4}.get(self.wish_state, 1))
        self._say_wish_view()
        self._autosave_playlist()

    def _pick_wish_view(self):
        """⭐ click: off, 1-4 wishlists, or 4 stacked 2×2, picked in one go."""
        def choose(state, grid=False):
            self._set_wish_state(state, grid=grid)
            self._say_wish_view()
            self._autosave_playlist()
        cur = (self.wish_state, self.wish_grid)
        choices = [(self.WISH_LABELS[0], cur == (0, False), lambda: choose(0)), None]
        choices += [(self.WISH_LABELS[n], cur == (n, False), lambda n=n: choose(n))
                    for n in (1, 2, 3, 4)]
        choices.append(("4 wishlists (2×2)", cur == (4, True),
                        lambda: choose(4, grid=True)))
        self._pick_view(self.dual_wish_btn, choices)

    def _say_wish_view(self):
        """The status line names the wishlist view just set."""
        if self.wish_grid:
            msg = "⭐ 4 wishlists stacked 2×2"
        else:
            msg = {0: "⭐ Wishlists disabled",
                   1: "⭐ Single wishlist",
                   2: "⭐ 2 wishlists shown",
                   3: "⭐ 3 wishlists shown",
                   4: "⭐ 4 wishlists shown"}[self.wish_state]
        self.statusBar().showMessage(msg)

    def _planned_test(self, read_first=None):
        """entry → True when an open playlist deck already plans it — matched by
        full path OR content fingerprint (so renamed copies count too).
        ALLOW_REPEAT dances (PD) never are: they may play again in another round.
        `read_first`: the entries that will be asked about; those never hashed are
        read behind a please-wait bar. Without it each is hashed when asked, for a
        drop, which must not open a dialog."""
        paths, fps = self.deck_dedup_index()
        if read_first is not None:
            fingerprint = self.fingerprints_for(read_first, paths, fps)
        else:
            fingerprint = self.library.cache.fingerprint if self.library.cache is not None else None

        def planned(e) -> bool:
            if not (paths or fps) or (getattr(e, "dance", None) or "") in ALLOW_REPEAT:
                return False
            return is_planned(getattr(e, "path", None), paths, fps, fingerprint)
        return planned

    def _count_in_playlists(self, entries) -> int:
        """How many of `entries` an open playlist deck already plans — the
        "duplicate" hint of a wishlist drop."""
        planned = self._planned_test()
        return sum(1 for e in entries if planned(e))

    def _clean_wishlist_against_playlists(self, wishlist: PlaylistTable,
                                          announce: bool = True) -> int:
        """Remove from `wishlist` every track that's already in an open playlist deck —
        matched by full path OR content fingerprint (so renamed copies count too).
        ALLOW_REPEAT dances (PD) are kept: they may play again in another round,
        so the wishlist copy stays useful. Returns how many tracks were removed."""
        if wishlist is None or not getattr(wishlist, "flat_mode", False):
            return 0
        planned = self._planned_test(read_first=wishlist.row_meta.entries())
        rows = [r for r, m in wishlist.row_meta.numbered() if planned(m.entry)]
        n = len(rows)
        if n:
            wishlist.remove_rows(rows)
            if announce:
                show_toast(self, i18n.t("🧹  Removed %d track(s) already in a playlist") % n)
        elif announce:
            show_toast(self, "✅  No wishlist tracks are in an open playlist")
        return n

    def _update_wish_counts(self):
        """Refresh the title-count badge under each wishlist (total · fresh).
        Piggybacks the deck Σ-total badges — both refresh on the same events."""
        self._update_deck_totals()
        for d in self._deckset.deck_of.values():
            lbl = d.count_lbl
            if lbl is None:
                continue
            entries = d.table.wishlist_entries()
            n = len(entries)
            if not n:
                lbl.setText(i18n.t("🎵 0 titles"))
                continue
            fresh = sum(1 for e in entries if not getattr(e, "popularity", 0))
            # Translated BEFORE the count goes in: an f-string exists at no
            # call site, so the catalog — keyed by the English string — could
            # never reach it and the bar stayed English in German mode.
            txt = i18n.t("🎵 %d title" if n == 1 else "🎵 %d titles") % n
            if fresh:
                txt += i18n.t("  ·  ✦ %d new") % fresh
            lbl.setText(txt)

    def current_wishlist_paths(self) -> set:
        """Set of file paths currently in any wishlist (for wishlist-scoped search)."""
        paths = set()
        for wl in self._deckset.wishlists:
            for e in wl.wishlist_entries():
                if e is not None and e.path:
                    paths.add(str(e.path))
        return paths
