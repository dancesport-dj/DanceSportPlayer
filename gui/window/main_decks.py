"""Deck layout: the decks, their grid, modes, view and focus.

Extracted from dancesport_gui.py (controller split) as a MainWindow mixin.
"""
import logging
import re

from PySide6.QtCore import (
    Qt,
)
from PySide6.QtWidgets import (
    QMenu,
)

from gui.decks.deck import Deck, DeckContext
from gui.dialogs import (  # auto-resolved
    app_mode_of,
    warmup_name,
)
from gui.dialogs.preview import PREVIEW_NEWS
from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from gui.table.table_load import DeckCarry, HeatGrid
from gui.window.main_deck_box import DeckBoxMixin
from gui.window.main_deck_tabs import DeckTabsMixin
from gui.window.main_fold import FoldMixin
from gui.window.main_libpane import LibraryPaneMixin
from gui.window.main_wish import WishlistMixin
from gui.window.session_env import ALL_DECK_KEYS, WISH_KEYS
from planner import i18n
from planner.config import player_build
from planner.generate.suggester import PlaylistSuggester
from planner.playing.play_sets import upgrade_xfade
from planner.playlist.m3u_import import grid_from_running_order
from shared import ask
from shared.stores import (
    save_settings,
)
from shared.widgets import name_by_tip

log = logging.getLogger("dancesport.gui.decks")

class DeckLayoutMixin(LibraryPaneMixin, FoldMixin, WishlistMixin, DeckTabsMixin,
                      DeckBoxMixin):
    """The decks themselves: their boxes, tabs, names, modes and totals.

    What grew around them lives next door still: 📐 folding (gui.window.main_fold),
    ⭐ the wishlists (gui.window.main_wish), 🎼 the library pane that sits under
    them (gui.window.main_libpane), the tab strip (gui.window.main_deck_tabs) and
    each deck's box with its header and totals (gui.window.main_deck_box).
    MainWindow keeps importing this one name.
    """

    def deck(self, table: PlaylistTable) -> Deck:
        """Everything this window keeps about `table`, made on first ask.

        Decks come into existence as their box is built, and the wishlists and
        the Eintanzen panel are asked about before that — hence on first ask
        rather than up front."""
        d = self._deckset.deck_of.get(table)
        if d is None:
            d = self._deckset.deck_of[table] = Deck(table)
        return d

    def _deck_header_text(self, table: PlaylistTable, active: bool) -> str:
        """Header label: fixed 🅰/🅱/🅲/🅳 deck badge + ● focus dot + (renamed) title.
        Wishlists carry no letter."""
        name = self.deck(table).name
        letter = self.deck(table).letter
        if self.deck(table).folded:
            # Folded to a tab: in a sideways-collapsed strip only the fixed badge
            # fits (the strip is width-clamped to the header's size hint), but a
            # full-width tab has room — keep the title there.
            if self._folded_tab_is_sideways(table):
                return letter or name[:1]
            return (letter + "  " + name) if letter else name
        dot = "●  " if active else ""
        if not letter:
            return dot + name
        return letter + "  " + dot + name

    def _is_deck(self, table: PlaylistTable) -> bool:
        """True for any full playlist deck — the normal decks A–H AND the 📅 day
        decks (wishlists and the Eintanzen panel are not decks)."""
        return table in self._deckset.decks or table in self._deckset.day_decks

    def _deck_on_air(self, table: PlaylistTable) -> bool:
        """The music comes from this list: one of its rows plays or is paused,
        or a desk waits to go on in it (the pause before its next title, a 🏁
        round-end stop). A title that is only cued does not count. Ask this
        before an answer that arrives late replaces a list."""
        if table.current_play_row >= 0 and not self._acting_desk().cued:
            return True
        waiting = [spot for desk in self.desks
                   for spot in (desk._between.pending, desk._between.round_start)]
        return any(spot is not None and spot[0] is table for spot in waiting)

    # ── Deck grid geometry (2×2 grids: A/C·B/D on tab 1, E/G·F/H on tab 2, and
    #    two more of 📅 day decks on the Tournament-day tab's sub-tabs) ──
    def _deck_columns(self):
        """Every deck column as (column_splitter, (top_deck, bottom_deck), grid_splitter).
        All grids are listed; callers scope to what's visible via `_box_shown`."""
        d = self._deckset.day_decks
        return (
            (self.grid.decks_col1, (self._deckset.tableA, self._deckset.tableC), self.grid.decks_split),
            (self.grid.decks_col2, (self._deckset.tableB, self._deckset.tableD), self.grid.decks_split),
            (self.grid.decks_col3, (self._deckset.tableE, self._deckset.tableG), self.grid.decks_split2),
            (self.grid.decks_col4, (self._deckset.tableF, self._deckset.tableH), self.grid.decks_split2),
            (self.grid.day_col1, (d[0], d[2]), self.grid.day_split),
            (self.grid.day_col2, (d[1], d[3]), self.grid.day_split),
            (self.grid.day_col3, (d[4], d[6]), self.grid.day_split2),
            (self.grid.day_col4, (d[5], d[7]), self.grid.day_split2),
        )

    def _deck_col_pair(self, table: PlaylistTable):
        """The (top, bottom) deck pair sharing `table`'s column."""
        for _col, pair, _grid in self._deck_columns():
            if table in pair:
                return pair
        return (self._deckset.tableA, self._deckset.tableC)

    def _deck_col_split(self, table: PlaylistTable):
        """The vertical column splitter holding `table`."""
        for col, pair, _grid in self._deck_columns():
            if table in pair:
                return col
        return self.grid.decks_col1

    def _deck_is_top(self, table: PlaylistTable) -> bool:
        """True for the upper deck of its column (folds up / expands down).
        Pure identity check — safe to call before the column splitters exist."""
        d = self._deckset.day_decks
        return table in (self._deckset.tableA, self._deckset.tableB, self._deckset.tableE, self._deckset.tableF,
                         d[0], d[1], d[4], d[5])

    def _deck_is_left(self, table: PlaylistTable) -> bool:
        """True for the left column of its grid (sideways tab expands right ▸)."""
        d = self._deckset.day_decks
        return table in (self._deckset.tableA, self._deckset.tableC, self._deckset.tableE, self._deckset.tableG,
                         d[0], d[2], d[4], d[6])

    def set_deck_name(self, table: PlaylistTable, name: str):
        """Set a deck/wishlist header title and refresh its label (keeps focus mark)."""
        name = (name or "").strip()
        if not name:
            return
        # Strip any legacy leading deck emoji (🅰/🅱/3️⃣/4️⃣) from old autosaves so the
        # fixed A/B/C/D badge isn't doubled up.
        if self.deck(table).letter:
            name = re.sub(r"^(?:🅰|🅱|🅲|🅳|3️⃣|4️⃣)️?\s*", "", name).strip() or name
        self.deck(table).name = name
        hdr = self.deck(table).header
        if hdr is not None:
            active = self.deck(table).active
            hdr.setText(self._deck_header_text(table, active))
        if table is self._deckset.table:
            self._show_generate_target(table)
        # The title is part of the saved session. Generate/Import set it AFTER the
        # content autosave already ran, so persist it here too (skipped mid-restore).
        if not getattr(self, "restoring", False):
            self._autosave_playlist()

    def _warmup_default_name(self) -> str:
        """What an unnamed 🤸 panel is called here — see gui.dialogs.warmup_name."""
        return warmup_name(app_mode_of(self._settings))

    def _warmup_title(self, label: str) -> str:
        """Eintanzen panel title with its 🤸 logo pinned in front of the name
        (and never doubled up if the label already carries one)."""
        label = (label or self._warmup_default_name()).strip()
        while label.startswith(self.WARMUP_LOGO):
            label = label[len(self.WARMUP_LOGO):].strip()
        return f"{self.WARMUP_LOGO}  {label}" if label else self.WARMUP_LOGO

    def _favorites_deck_name(self, age: str, cls: str, style: str) -> str:
        """Deck title for a Favorites playlist — the export name without the date."""
        parts = [p for p in (age, cls, style) if p]
        return " · ".join(parts) if parts else "Playlist"

    # ── Dynamic mode (per-deck drag-to-build) ───────────────────────────────────
    def _current_capacity(self) -> list[int]:
        """Per-round heat capacity from the '6-3-2-1' Rounds field (default 6-3-2-1)."""
        raw = self.cfg.rounds_edit.text().strip()
        try:
            caps = [int(p) for p in re.split(r"[-,\s]+", raw) if p]
        except ValueError:
            caps = []
        caps = [c for c in caps if c > 0]
        return caps or [6, 3, 2, 1]

    # The three ways a deck can take a drag, in the order the button cycles them.
    DECK_MODES = ("static", "dynamic", "free")
    DECK_MODE_GLYPH = {"static": "🔒", "dynamic": "🔓", "free": "✋"}
    DECK_MODE_TIP = {
        "static": ("Static deck — drops replace a single slot.\n"
                   "Click to switch to Dynamic: drag songs in to\n"
                   "build rounds & heats automatically."),
        "dynamic": ("Dynamic deck — drag songs in to build rounds & heats.\n"
                    "Click to switch to Free order: one running order,\n"
                    "every row draggable anywhere (like the party list)."),
        "free": ("Free order — one running order, drag any row anywhere\n"
                 "and a dropped song lands where you drop it.\n"
                 "Click to go back to a planned Static grid."),
    }
    DECK_MODE_MSG = {
        "static": "🔒 Static mode — a drop now replaces a single slot",
        "dynamic": ("🔓 Dynamic mode — drag songs from the wishlist or another "
                    "deck to build rounds & heats"),
        "free": ("✋ Free order — every row can be dragged anywhere, and a "
                 "dropped song lands where you drop it"),
    }

    def _deck_own_mode(self, table: PlaylistTable) -> str:
        """The mode the deck itself is in, ignoring what the install implies.

        This is the one that gets SAVED: a deck that is only free because nobody
        plans here must not come back free in an install that does."""
        if getattr(table, "player_list", False):
            return "free"
        return "dynamic" if table.dynamic else "static"

    def _deck_mode(self, table: PlaylistTable) -> str:
        """Which of the three drag modes a deck is in right now.

        A player-only install plans nothing, so its decks are the free running
        order from the start — an empty one included, before it has been handed
        a single track (`plays_flat`)."""
        if table.plays_flat():
            return "free"
        return self._deck_own_mode(table)

    def _cycle_deck_mode(self, table: PlaylistTable):
        """The mode button: static → dynamic → free order → static again."""
        cur = self._deck_mode(table)
        nxt = self.DECK_MODES[(self.DECK_MODES.index(cur) + 1) % len(self.DECK_MODES)]
        self._set_deck_mode(table, nxt)

    def _set_deck_mode(self, table: PlaylistTable, mode: str):
        """Put one deck into 'static', 'dynamic' or 'free' mode.

        Static ⇄ dynamic keep the grid as it is. Free order throws it away for a
        flat running order — the way back builds a fresh grid out of that list
        (see `_regrid_deck`), which is what makes the third state a state and not
        a one-way door."""
        if not self._is_deck(table) or mode not in self.DECK_MODES:
            return
        cur = self._deck_mode(table)
        if cur == mode:
            self._refresh_mode_btn(table)
            return
        extra = ""
        if mode == "free":
            table.become_player_list()
        elif cur == "free":
            unknown = self._regrid_deck(table, dynamic=(mode == "dynamic"))
            if unknown is None:
                self._refresh_mode_btn(table)
                return
            if unknown:
                extra = (i18n.t(" — %d track(s) of no known dance left out")
                         % unknown)
        elif mode == "dynamic":
            table.enter_dynamic(self._current_capacity())
        else:
            table.dynamic = False
        # The deck's grid is the table's now: none in free order, the rebuilt one
        # on the way back. The old one, loaded again by a strategy re-roll,
        # replaced the list and its edits (review 12-07 F3).
        ctx = self.deck(table).ctx
        if ctx is not None:
            ctx.playlist = table.playlist
        self._refresh_mode_btn(table)
        self._autosave_playlist()
        self.statusBar().showMessage(i18n.t(self.DECK_MODE_MSG[mode]) + extra)

    def _restore_deck_modes(self, modes: dict):
        """Put the decks that came back EMPTY into the mode they were left in.

        A deck with tracks restores its mode along with them (the saved state
        says `player_list` or `dynamic`); an empty one has no saved state at
        all, so its 🔒/🔓/✋ toggle needs replaying by hand. Only empty decks,
        which is also what keeps this off `_set_deck_mode`: the trip back from
        free order re-builds a grid and can ask a question, and startup is no
        place for either.

        A player-only install replays NOTHING: nobody plans there, `_deck_mode`
        already calls every deck free, and putting one back into dynamic would
        leave it contradicting that — free on the button, dynamic underneath,
        with no toggle on screen to get out of it again. The saved mode is left
        in the file for the install that does plan; an empty deck's dynamic flag
        is not worth carrying, which is why `_blank_deck` drops it too."""
        player_only = app_mode_of(self._settings) == "player"
        for key, table in zip(ALL_DECK_KEYS, self._deckset.decks + self._deckset.day_decks, strict=True):
            mode = modes.get(key)
            if mode not in self.DECK_MODES or table.row_meta or player_only:
                continue
            if mode == "free":
                table.become_player_list()
            elif mode == "dynamic":
                table.enter_dynamic(self._current_capacity())
            self._refresh_mode_btn(table)

    def _restore_list_play(self, list_play: dict, legacy_advance: dict):
        """Give every list back the play values it was left with.

        `list_play` holds each list's whole set; a file written before that
        only knew a ⏭/✋ answer per list (`deck_advance`), which seeds the list
        the usual way and then takes that answer. A list in neither keeps
        nothing, so it is seeded on first use like a fresh one."""
        desk = self._acting_desk()
        for key, table in zip(ALL_DECK_KEYS + WISH_KEYS + ("warmup",),
                              self._deckset.decks + self._deckset.day_decks
                              + self._deckset.wishlists + [self._deckset.warmup_table], strict=True):
            if isinstance(list_play.get(key), dict):
                table.play_vals = None
                desk._list_vals(table).update(upgrade_xfade(list_play[key]))
            elif key in legacy_advance:
                desk._list_vals(table).set("advance", legacy_advance[key])
            else:
                continue
            table.refresh_advance_toggle()
        # The panel shows its list — show that list's restored values.
        panel_list = self._panel_list()
        if panel_list is not None and panel_list.play_vals is not None:
            desk.panel_table = None
            desk._bind_panel(panel_list)

    def _regrid_deck(self, table: PlaylistTable, dynamic: bool) -> int | None:
        """Read a deck's free running order back into a round/heat grid.

        Free mode holds no grid at all (the flat load drops it), so the way back
        is to work one out of the list AS IT STANDS — including whatever was
        dragged around while it was free. The rounds its ─── strips are headed
        with become the rounds of the grid, so what comes back is what was on
        screen. Returns how many tracks had no detectable dance (they have no
        column to sit in and are left out), or None when nothing danceable is
        left at all — the deck then stays free rather than going blank."""
        entries = table.row_meta.entries()
        # The rounds as the STRIPS read them, not the raw map behind them: a song
        # dropped in while the list was free belongs to no round of its own and
        # is shown inside the one it landed in — that is where it goes back, too.
        # With no rounds known at all the strips name DANCES, which would cut a
        # round per dance: leave the rounds to the import heuristic instead.
        labels = (table.player_section_labels(entries)
                  if getattr(table, "player_sections", None) else None)
        res = grid_from_running_order(entries, labels)
        if not res["playlist"] or not res["dances"]:
            ask.inform(
                self, "Free order",
                "None of these tracks says which dance it is, so there is no "
                "grid to build from them — the list stays a free running order.")
            return None
        # A grid has a column per dance and nowhere else to put a track, so
        # everything it cannot place falls out of the deck. That is a deletion,
        # and a deletion gets ASKED for — the old status-bar line said it after
        # the fact and scrolled away, which is how a list comes back short and
        # nobody knows why. Counted off the grid, so a track lost for any other
        # reason is in the number too.
        lost = len(entries) - int(res["total"])
        if lost > 0:
            go = ask.confirm(self, "Free order",
                i18n.t("%d of these %d tracks say nothing about which "
                       "dance they are. A grid has no column to put them in, so "
                       "building one leaves them out of the deck.\n\n"
                       "Build the grid without them?") % (lost, len(entries)), default=False)
            if not go:
                log.info("🧩 Grid declined — the list stays free\n"
                         "deck: %s\n"
                         "would have lost: %s", self.deck(table).name, lost)
                return None
        latin = {'CC', 'SA', 'RB', 'PD', 'JI'}
        dances = res["dances"]
        style = ("Latin" if sum(d in latin for d in dances) >= len(dances) / 2
                 else "Standard")
        log.info("🧩 Running order re-built as a grid\n"
                 "deck: %s\n"
                 "rounds: %s\n"
                 "dropped: %s", self.deck(table).name,
                 len(res["rounds"]), lost)
        table.load(
            res["playlist"], dances, res["rounds"],
            table.dance_class or "S",
            play_cb=table.play_cb,
            suggester=table.suggester,
            use_timbre=bool(table.use_timbre),
            style=style,
            grid=HeatGrid(dynamic,
                          [int(getattr(r, "heats", 0) or 0) for r in res["rounds"]],
                          res["backups"]),
            # Keyed by path, so they hold across the rebuilt rounds — the free
            # list painted its rows from them, and the load resets what it is not
            # handed. (Round-keyed state is not: the rounds were re-derived.)
            carry=DeckCarry(marked=set(table.marked_paths),
                            pinned=set(table.pinned_paths),
                            m3u_path=table.m3u_path),
        )
        return lost

    def _refresh_mode_btn(self, table: PlaylistTable):
        """Sync a deck's mode button to its current mode."""
        btn = self.deck(table).mode_btn
        if btn is None:
            return
        # A player-only install never plans a round, so there is nothing to
        # choose between: its decks always take a drop as an addition. Folding
        # is checked here too, so this stays the ONE place that decides whether
        # the button shows — an unfold that set it visible by itself brought the
        # toggle back in an install that hides it.
        btn.setVisible(not table.player_only() and not self.deck(table).folded)
        mode = self._deck_mode(table)
        btn.setText(self.DECK_MODE_GLYPH[mode])
        btn.setToolTip(self.DECK_MODE_TIP[mode])
        name_by_tip(btn)

    def _warmup_has_content(self) -> bool:
        """True when the Eintanzen panel holds a warm-up list (something to show)."""
        t = self._deckset.warmup_table
        return bool(getattr(t, "warmup", False) and t.row_meta)

    def _decks_to_player_lists(self) -> int:
        """Re-render every deck that still shows a planned grid as the running
        order it has to be in a player-only install. Returns how many changed.

        Switching the app mode needs no restart, so a draw planned a moment ago
        is still on screen — with its slots, where a title can only be moved into
        another slot of its own dance. Nobody is planning any more, so the same
        songs, in the same order, become one list that can be dragged freely."""
        changed = 0
        for t in self._deckset.decks + self._deckset.day_decks:
            if t.plays_flat() and not t.player_list and t.row_meta:
                t.become_player_list()
                changed += 1
        if changed:
            log.info("🎧 Decks re-rendered as running orders\n"
                     "decks: %s", changed)
            self._autosave_playlist()
        return changed

    def _ensure_empty_warmup(self):
        """Arm the Eintanzen panel as an empty warm-up list so it can be shown and
        accept a dropped Eintanzen .m3u even when nothing was generated yet."""
        if self._warmup_has_content():
            return
        label = self._warmup_title(self._warmup_default_name())
        self._deckset.warmup_table.load_warmup(
            [], label, style="", dance_class="S", relax=True,
            play_cb=self._play_on_desk,
            suggester=PlaylistSuggester(self.library.lib) if self.library.lib else None,
        )
        self.set_deck_name(self._deckset.warmup_table, label)

    def _on_warmup_toggle(self, on: bool):
        """🤸 Eintanzen toolbar toggle: show / hide the warm-up panel. When nothing
        was built yet, opening arms an empty panel ready to receive a dropped
        Eintanzen .m3u (mirror of the ⭐ wishlist toggle)."""
        if on:
            self._ensure_empty_warmup()
        self.warmup_closed = not on
        self.grid.warmup_box.setVisible(on)
        if not on and self.focused_table is self._deckset.warmup_table:
            self.set_active_table(self._deckset.tableA)
        self._autosave_playlist()
        name = self._warmup_default_name()
        if on:
            self.statusBar().showMessage(
                i18n.t("🤸 %s panel shown — drop an .m3u here "
                       "or build one with 🤸 %s.") % (name, name))
        else:
            self.statusBar().showMessage(i18n.t("🤸 %s panel hidden") % name)

    def _sync_warmup_toggle(self):
        """Reconcile the 🤸 Eintanzen toolbar toggle with the panel's state: always
        clickable (opens an empty panel on demand), checked when it's shown."""
        btn = getattr(self, "warmup_toggle_btn", None)
        if btn is None:
            return
        btn.setEnabled(True)
        btn.blockSignals(True)
        btn.setChecked(self._warmup_has_content() and not self.warmup_closed)
        btn.blockSignals(False)

    def _on_deck_dynamic_changed(self, table: PlaylistTable):
        """A deck flipped mode on its own (e.g. an empty deck's first drop)."""
        self._refresh_mode_btn(table)
        self._autosave_playlist()

    def _ensure_deck_ready(self, table: PlaylistTable):
        """Wire a never-generated deck with a suggester / play callback / cache so a
        dynamic drop onto an empty deck can resolve and render tracks."""
        if self.library.lib is None:
            return
        if table.suggester is None:
            table.suggester = self.suggester or PlaylistSuggester(self.library.lib)
        if table.play_cb is None:
            table.play_cb = self._play_on_desk
        if table.cache is None:
            table.cache = self.library.cache

    WISH_REORDER_MIME = "application/x-wishlist-reorder"

    def _on_table_focused(self, table: PlaylistTable):
        desk = self._acting_desk()
        self.focused_table = table  # Ctrl+S target (deck OR wishlist)
        self.set_active_table(table)
        desk._bind_panel(table)   # the play panel shows THIS list's values

    def set_active_table(self, table: PlaylistTable):
        """Mark `table` as focused. Decks (not the wishlist) also become the target
        of Generate / Save / ↺, with their generation context swapped in."""
        # Highlight whichever of the tables has focus.
        for d in self._deckset.deck_of.values():
            if d.header is None:
                continue
            active = d.active = (d.table is table)
            d.header.setStyleSheet(self._deck_hdr_style(d.table, active))
            d.header.setText(self._deck_header_text(d.table, active))
        # Generation target only ever a full deck; Save/Import follow the focused
        # table, so a focused wishlist enables the Save button for itself.
        if self._is_deck(table):
            deck = self.deck(table)
            fresh = deck.ctx is None
            if fresh:
                # Empty / never-generated deck → KEEP the user's last combo selection
                # on screen (mode/style/age/class/dances stay put) so e.g. a
                # Past-Competitions schedule is ready for the next competition
                # without re-picking the mode. Only the per-deck CONTENT starts empty
                # so nothing leaks in from the deck we just left. (Clearing a deck
                # still resets the combos — that's _blank_deck.)
                deck.ctx = self.focused_ctx().carried_over(self.cfg.get_mode())
            self._deckset.table = table
            self._show_generate_target(table)
            self._ensure_deck_tab_visible(table)   # 8-mode: front its tab page
            if not fresh:
                self._show_deck_ctx(table)         # this deck's context on the combos
            self.cfg.save_btn.setEnabled(bool(table.row_meta))
        elif table in self._deckset.wishlists or table is self._deckset.warmup_table:
            self.cfg.save_btn.setEnabled(bool(table.row_meta))

    def _show_generate_target(self, table: PlaylistTable):
        deck = self.deck(table)
        self.cfg.show_target(deck.letter, deck.name or deck.default_name)

    def focused_ctx(self) -> DeckContext:
        """The focused deck's generation context: what `self._style` and the
        other DeckFields read and write. Before the decks exist, the one deck
        A starts with; a deck focused without ever being generated starts
        from the defaults."""
        if not self._deckset.deck_of:
            return self.boot_ctx
        deck = self.deck(self._deckset.table)
        if deck.ctx is None:
            deck.ctx = DeckContext()
        return deck.ctx

    def _show_deck_ctx(self, table: PlaylistTable):
        """Put the focused deck's generation context on the combos."""
        # The grid is the source of truth for which dances this deck holds. Re-sync
        # `_dances` from the table's actual columns so the checkboxes can't drift to a
        # stale subset (e.g. an imported 5-dance Latin deck showing only CC+PD because
        # `_dances` got clobbered by an edit/generate elsewhere).
        deck_dances = table.current_dances()
        if deck_dances:
            self.dances = deck_dances
        # Mirror the restored context into the visible combos so the controls follow
        # the focused deck. Drive the mode combo from _ui_mode so a Past-Competitions
        # deck comes back as "Past Competitions", not the engine's "Favorites".
        self.cfg.apply_config(
            mode=getattr(self, "ui_mode", None) or getattr(self, "mode", None),
            style=getattr(self, "_style", None),
            age=getattr(self, "age", None),
            cls=getattr(self, "dance_class", None),
            dances=getattr(self, "dances", None),
            replay_idx=getattr(self, "active_replay_idx", None),
        )

    def _max_decks(self) -> int:
        """Most decks the view will show. A player build stops at four: a venue
        runs one competition at a time, and eight decks only exist so a planner
        can lay several out side by side. Every path that raises the deck count
        — the ⧉ ring, a reveal, an import, a restored layout — comes through
        _apply_deck_view, which clamps to this."""
        return 4 if player_build() else 8

    def _apply_deck_view(self):
        """Show exactly `_deck_count` decks (1 → A · 2 → A,B · 4 → A,B,C,D · 8 → two
        tabs of four) and keep the wishlist area in sync. If the active deck got
        hidden, refocus deck A."""
        n = min(self._deckset.deck_count, self._max_decks())
        self._deckset.deck_count = n   # a restored 8-deck layout lands here in a player build
        # No-playlist view: hide the whole deck-tab area so the Eintanzen /
        # wishlist / library panes below take over the space.
        self.grid.deck_tabs.setVisible(n >= 1)
        if n == 0:
            self.dual_btn.setProperty("countText", "0")
            self._set_toolbar_btn_text(self.dual_btn, "No playlist")
            self._update_wish_area()
            return
        eight = (n == 8)
        g1 = min(n, 4)   # decks shown on the first grid (tab "Group A–D")
        self.grid.decks_col2.setVisible(g1 >= 2)   # right column (decks B+D)
        self.grid.deckC_box.setVisible(g1 >= 4)    # bottom decks only at 4+
        self.grid.deckD_box.setVisible(g1 >= 4)
        # Second grid (E–H) is a full 2×2; it shows on its own tab in 8-mode. The
        # 📅 Tournament-day tab (its own eight day decks in two sub-tabs) shows
        # whenever a day plan is loaded, independent of the deck-count view.
        for b in (self.grid.deckE_box, self.grid.deckF_box, self.grid.deckG_box, self.grid.deckH_box):
            b.setVisible(True)
        day = self._day_plan_active() or getattr(self, "day_tab_keep", False)
        self.grid.deck_tabs.setTabVisible(self.grid.group_page(), True)
        self.grid.deck_tabs.setTabVisible(self.grid.group_page(True), eight)
        self.grid.deck_tabs.setTabVisible(self.grid.day_page(), day)
        self.grid.deck_tabs.tabBar().setVisible(eight or day)
        if not self.grid.deck_tabs.isTabVisible(self.grid.deck_tabs.currentIndex()):
            self.grid.deck_tabs.setCurrentWidget(self.grid.decks_split)
        self.dual_btn.setProperty("countText", str(n))
        self._set_toolbar_btn_text(
            self.dual_btn,
            (i18n.t("%d playlist") if n == 1 else i18n.t("%d playlists")) % n)
        self._update_wish_area()
        # Single-playlist view must never end up as a lone folded tab.
        if n == 1 and self.deck(self._deckset.tableA).folded:
            self._toggle_deck_fold(self._deckset.tableA, False)
        # Which decks count as "whole column folded" depends on visibility.
        self._sync_col_fold_constraints()
        if self._deckset.table is not None and not self._box_shown(self._deckset.table):
            self.set_active_table(self._deckset.tableA)

    def _cycle_deck_view(self, back: bool = False):
        """Cycle the deck view 1 → 2 → 4 → 8 → 0 (no playlists) → 1, stopping at
        4 where that is the cap (_max_decks).

        A right click (`back`) walks the same ring the other way: one view too
        far then costs one click back instead of four more forward."""
        ring = ({1: 2, 2: 4, 4: 8, 8: 0, 0: 1} if self._max_decks() >= 8
                else {1: 2, 2: 4, 4: 0, 0: 1})
        if back:
            ring = {nxt: cur for cur, nxt in ring.items()}
        self._set_deck_view(ring.get(self._deckset.deck_count, 1))

    def _set_deck_view(self, n: int):
        """Show `n` decks (0 = no playlists), say so, and keep it."""
        self._deckset.deck_count = n
        self._apply_deck_view()
        msg = {0: "No-playlist view — decks hidden; only Practice / wishlist / library show",
               1: "Single-playlist view",
               2: "🎚️ Two-playlist view — focus a deck; its controls drive Generate / Save / ↺",
               4: "🎚️ Four-playlist view — focus a deck to drive Generate / Save / ↺",
               8: "🎚️ Eight-playlist view — two tabs (Group A–D / E–H); focus a deck to drive Generate / Save / ↺"}
        self.statusBar().showMessage(msg[self._deckset.deck_count])
        self._autosave_playlist()

    def _reveal_deck(self, table) -> None:
        """Bring one deck on screen: widen the deck view if it is hidden, front
        its tab, unfold it and make it the active deck.

        A run that fills a deck the current view hides looks exactly like a run
        that did nothing — the 'No playlist' view (`_deck_count == 0`) swallows
        the whole grid. Whatever the view was, the deck that was just filled
        comes forward."""
        if not self._is_deck(table):
            return
        if not self._box_shown(table):
            # Day decks live on the 📅 tab (shown while they hold tracks) and
            # need no deck-count at all; a normal deck may need a wider view
            # first. Either way the page holding it comes to the front.
            if table not in self._deckset.day_decks:
                idx = self._deckset.decks.index(table)
                want = 8 if idx >= 4 else 4 if idx >= 2 else 2 if idx >= 1 else 1
                want = min(want, self._max_decks())
                if want > self._deckset.deck_count:
                    self._deckset.deck_count = want
                    self._apply_deck_view()
            self._ensure_deck_tab_visible(table)
        if self.deck(table).folded:   # deck folded to a slim tab strip
            self._toggle_deck_fold(table, folded=False)
        self.set_active_table(table)

    def _focus_list(self, kind: str, n: int) -> None:
        """🎯 A controller's focus button: playlist n ("deck") or wishlist n
        ("wish") comes on screen and becomes the active list. A playlist past
        what this build shows (a player stops at four) does nothing.

        Wishlists open up to n if fewer are shown.

        The list takes the keyboard too: Space plays the selection of the
        list that has it, and lighting one up alone left Space on the old one."""
        if kind == "deck":
            if n <= self._max_decks():
                table = self._deckset.decks[n - 1]
                self._reveal_deck(table)
                table.setFocus(Qt.FocusReason.ShortcutFocusReason)
            return
        wl = self._deckset.wishlists[n - 1]
        self._show_wishlist(wl)
        self.set_active_table(wl)
        wl.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _show_wishlist(self, wl: PlaylistTable) -> None:
        """Wishlist `wl` on screen and unfolded: the area opens up to it."""
        n = self._deckset.wishlists.index(wl) + 1
        if self.wish_state < n:
            self._set_wish_state(n)
        if self.deck(wl).folded:
            self._toggle_deck_fold(wl, folded=False)

    def _pick_view(self, btn, choices):
        """A view button's left click: a menu under `btn` lists `choices` —
        (caption, ticked, apply) each, None for a separator — and runs the
        `apply` of the one picked. Dismissed, it changes nothing."""
        menu = QMenu(self)
        picks = {}
        for choice in choices:
            if choice is None:
                menu.addSeparator()
                continue
            caption, ticked, apply = choice
            act = menu.addAction(caption)
            act.setCheckable(True)
            act.setChecked(ticked)
            picks[act] = apply
        act = menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))
        if act in picks:
            picks[act]()

    def _pick_deck_view(self):
        """⧉ click: 1, 2, 4 (8 where the build has it) playlists, or none."""
        cur = self._deckset.deck_count
        counts = [n for n in (1, 2, 4, 8) if n <= self._max_decks()]
        choices = [((i18n.t("%d playlist") if n == 1 else i18n.t("%d playlists")) % n,
                    n == cur, lambda n=n: self._set_deck_view(n))
                   for n in counts]
        choices += [None, ("No playlist", cur == 0, lambda: self._set_deck_view(0))]
        self._pick_view(self.dual_btn, choices)

    def _pick_compact(self):
        """🗜 click: one of the four header views. The button is checkable, so
        the click already flipped it: the label is set back from the state
        whatever the menu did."""
        captions = ("Full headers", "🗜  Compact", "🚫  No groups", "🔢  Numbers")
        self._pick_view(self.compact_btn, [
            (caption, i == self.compact_state,
             lambda i=i: self._set_compact_state(i))
            for i, caption in enumerate(captions)])
        self._apply_compact_label()

    def _cycle_compact(self, back: bool = False):
        """🗜 wheel: full headers → compact → no grouping → numbers → full, or
        the other way round (`back`)."""
        self._set_compact_state((self.compact_state + (-1 if back else 1)) % 4)

    def _set_compact_state(self, state: int):
        """Apply a header view (0 full · 1 🗜 compact · 2 🚫 no grouping ·
        3 🔢 numbers) to every list on the desk, then persist it.

        The wishlists included: they are flat, so steps 0-2 have no headers to
        drop there, but 🔢 numbers their titles like any other list."""
        self.compact_state = state
        for t in self._deckset.all_tables:
            t.set_grouping(state)
        self._apply_compact_label()
        self._settings["compact"] = state
        save_settings(self._settings)
        self.statusBar().showMessage(
            {0: "🗜 Full view — round and dance headers shown",
             1: "🗜 Compact view — dance headers hidden",
             2: "🚫 No grouping — flat song list, no round headers",
             3: "🔢 Numbers — flat song list, every title numbered"}[state])

    def _apply_compact_label(self):
        """Caption + pressed look of the 🗜 button for the current state."""
        self.compact_btn.setChecked(self.compact_state > 0)
        self._set_toolbar_btn_text(
            self.compact_btn,
            {2: "🚫  No groups", 3: "🔢  Numbers"}.get(self.compact_state,
                                                      "🗜  Compact"))

    def _on_deck_play(self, source: PlaylistTable):
        """One shared player: when a deck starts a song, clear the others' ■ markers."""
        desk = self._acting_desk()
        desk.preview_src = source   # anchor for the preview overlay in _play_or_stop
        for t in self._deckset.all_tables:
            if t is not source:
                t.on_playback_stopped()
        cue = self._cue_player()
        if cue is not None and not self._cue_wanted():
            cue.stop()   # a pane's title on the music's own output: one at a time
        self._reset_aux_play_markers()
        desk._on_list_play(source)   # its own TSO / pause, never re-applied

    def release_play_markers(self):
        """A preview window (Similar tracks) takes the shared player over: every
        deck's ■ and the panes' markers go back to ▶, as when another deck
        starts — the row that was running is no longer what plays.
        Not while 🎧 pre-listen takes the preview: the deck plays on."""
        if self._cue_wanted():
            return
        for t in self._deckset.all_tables:
            t.on_playback_stopped()
        self._reset_aux_play_markers()

    def _reset_aux_play_markers(self, keep=None):
        """Clear the ▶/■ toggle of the library pane, the tournament pane, the
        event plan and the BPM-check dialog — the shared player stopped or
        another widget took it over. `keep` is the pane that just STARTED
        playing, if any. While 🎧 pre-listen plays, the panes' ■ is its
        own: only a pane starting one moves it. The open windows with ▶
        buttons hear of it too, and look whether their title is over."""
        PREVIEW_NEWS.stopped.emit()
        cue = getattr(getattr(self, "audio_device", None), "cue", None)
        if keep is None and cue is not None and cue.path is not None:
            return
        for pane in (getattr(self, "lib_browser", None),
                     getattr(self, "tourney_tree", None),
                     getattr(self, "event_compare", None)):
            if pane is not None and pane is not keep:
                pane.on_playback_stopped()
        dlg = getattr(self, "bpm_dlg", None)
        if dlg is not None:
            try:
                dlg.reset_play_marker()
            except RuntimeError:   # dialog already deleted
                self.bpm_dlg = None

    # ----- duplicate detection / resolution -----------------------------------
    def _visible_deck_tables(self) -> list[PlaylistTable]:
        """The deck tables currently shown (matches the 1 / 2 / 4 / 8 deck view).
        In 8-mode all eight count, even those on the inactive tab page; an active
        📅 day plan adds the eight day decks the same way."""
        tables = [self._deckset.tableA]
        if self._deckset.deck_count >= 2:
            tables.append(self._deckset.tableB)
        if self._deckset.deck_count >= 4:
            tables += [self._deckset.tableC, self._deckset.tableD]
        if self._deckset.deck_count >= 8:
            tables += [self._deckset.tableE, self._deckset.tableF, self._deckset.tableG, self._deckset.tableH]
        if self._day_plan_active():
            tables += self._deckset.day_decks
        return tables

    def planned_source_tables(self) -> list[PlaylistTable]:
        """Every list that counts as "already planned": the playlists in view and
        the party / competition list, while it is open and holds titles."""
        tables = list(self._visible_deck_tables())
        party = self._deckset.warmup_table
        if (self._warmup_has_content() and not self.warmup_closed
                and party.row_meta.has_songs()):
            tables.append(party)
        return tables

    def _checkable_deck_tables(self) -> list[PlaylistTable]:
        """Every deck that currently HOLDS tracks — across all tabs / view modes,
        not just the on-screen ones. This is what the Music check scans, so an
        'open' playlist sitting on the inactive 8-mode tab still gets checked."""
        return [t for t in self._deckset.decks + self._deckset.day_decks if t.row_meta.has_songs()]
