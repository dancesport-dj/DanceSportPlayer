"""Filling a playlist table: a generated playlist, a theme, the warm-up, the
evening's player list and the wishlist, plus the round and dance header rows
they are drawn with.

Mixin of PlaylistTable, split off gui/table/playlist_table.py.
"""
import dataclasses
import logging
from collections import Counter
from itertools import accumulate
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QTableWidgetItem,
    QWidget,
)

from gui.common import (
    C_DANCE_BG,
    C_DANCE_FG,
    C_ROUND_BG,
    C_ROUND_FG,
    fmt_track_secs,
    row_stripe,
)
from gui.decks.running_order import Row, RunningOrder
from planner import i18n, terms
from planner.generate.suggester import PlaylistSuggester
from planner.generate.warmup import warmup_code, warmup_rounds
from planner.models import MusicEntry, RoundConfig, RoundTier, Strategy
from planner.music.audio_cache import path_case_key
from planner.music.paths import is_network_path, is_own_share
from planner.playlist.m3u_import import running_order_rounds
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from planner.terms import dance_name
from shared import ask
from shared.columns import COL_HEAT, COL_REGEN, COL_TITLE, N_COLS
from shared.widgets import name_by_tip

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object

log = logging.getLogger("dancesport.gui.playlist_table")


# A file not on disk: a light-red row, paler than the issue red so the two
# stay apart — the orange mark's counterpart for the red ❗.
C_MISSING_BG = QColor(255, 222, 222)


class HeaderLine(NamedTuple):
    """A round's header row in a deck, or with a `dance` the header of that dance."""
    round_name: str
    text: str
    dance: str = ""
    d_idx: int = -1


@dataclasses.dataclass
class DeckCarry:
    """The per-deck state a load keeps. What a load is not handed, it resets:
    an in-place re-render hands back the table's own carry-over, a fresh load
    hands nothing."""
    round_pools: list[list[MusicEntry]] | None = None
    round_skip_dances: dict | None = None
    round_ctx: dict | None = None
    marked: set | None = None
    pinned: set | None = None
    m3u_path: Path | None = None


@dataclasses.dataclass
class HeatGrid:
    """The deck's grid: dynamic or static, the heat capacity per round and the
    stacked backups. Static ⇄ dynamic keep the grid as it is."""
    dynamic: bool = False
    capacity: list[int] | None = None
    backups: dict | None = None


class TableLoadMixin(PlaylistTableHost):
    """Loading a playlist, theme, warm-up, player list or wishlist into the table."""

    # A dropped folder is read whole, subfolders included — a tournament's music
    # sits in one folder per dance. Past this many tracks it is more likely a slip
    # of the hand than an intention (a library root holds thousands, and every one
    # of them has its tags read on the way in), so ask before doing it.
    DIR_DROP_ASK = 100

    def load(
        self,
        playlist: dict,
        dances: list[str],
        rounds: list[RoundConfig],
        dance_class: str,
        play_cb,
        suggester: PlaylistSuggester | None,
        use_timbre: bool = True,
        style: str | None = "Latin",
        carry: DeckCarry | None = None,
        grid: HeatGrid | None = None,
    ):
        carry = carry or DeckCarry()
        grid = grid or HeatGrid()
        self.playlist = playlist
        self.warmup = False
        self.player_list = False
        # 🖼 A fresh load is not the imported .m3u any more — the importer sets
        # this again right after, so the deck's cover follows what it holds. Only
        # an in-place re-render of the same deck hands the file back.
        self.m3u_path = carry.m3u_path
        self.dance_class = dance_class
        self.play_cb = play_cb
        self.suggester = suggester
        self.use_timbre = use_timbre
        self._style = style
        self.loaded_dances = list(dances)
        # Its own copies: every deck generated from the panel is handed the
        # panel's round list, and a strategy set for one deck must not reach another.
        self.loaded_rounds = [dataclasses.replace(rc) for rc in rounds]
        with self._rebuilding_rows() as playing:
            self.row_meta = RunningOrder()
            self.played_saved.clear()   # rows are rebuilt with fresh colors
            self._drop_find_marks()      # …and so is the find tint
            # Dynamic-mode state: a static (combo-generated) load resets it; a dynamic
            # load / rebuild carries the pattern, column order and stacked backups.
            self.dynamic = grid.dynamic
            self.dynamic_capacity = (list(grid.capacity) if grid.capacity
                                     else ([] if not grid.dynamic else self.dynamic_capacity))
            self.dynamic_dances = list(dances) if grid.dynamic else []
            self.dynamic_backups = grid.backups or {}
            self.round_skip_dances = ({k: set(v) for k, v in carry.round_skip_dances.items()}
                                       if carry.round_skip_dances else {})
            self.round_ctx = ({k: dict(v) for k, v in carry.round_ctx.items()}
                               if carry.round_ctx else {})
            # 🔁 "potential replace" marks: a fresh (generated / imported) load starts
            # clean — otherwise a re-picked song would come back already orange. Only a
            # restore hands its saved set in, so the rows below are painted marked.
            self.marked_paths = set(carry.marked) if carry.marked else set()
            # 📌 Pins likewise: only a restore or a re-render hands them in.
            self.pinned_paths = set(carry.pinned) if carry.pinned else set()
            # 'Past competitions': per-round history pool keyed by round name, so a row
            # ↺ re-rolls from the same round's history first (library as fallback).
            self.round_pools_by_name = {}
            if carry.round_pools:
                for rc, pool in zip(rounds, carry.round_pools, strict=True):
                    self.round_pools_by_name[rc.name] = pool
            self._reset_collapse_state()
            self.setRowCount(0)
            lines = self.deck_lines(rounds)
            self.setRowCount(len(lines))
            for row, line in enumerate(lines):
                self.place_line(row, line)
                self.draw_line(row, line)
        self.deck_drawn(playing)

    def deck_drawn(self, playing: bool) -> None:
        """The rows of a deck stand: the playing and the played marks, the change
        and `loaded`. `playing` as `_rebuilding_rows` gave it."""
        self.update_play_row_hl()
        self._grey_played_rows()   # re-apply played greys after the rebuild
        self.notify_changed()
        self._emit_loaded(playing)

    def deck_lines(self, rounds: list[RoundConfig]) -> list[HeaderLine | Row]:
        """The rows the deck's playlist is shown as, from the top: each round's
        header, then each dance's header and heats, with the final-round backups
        stacked under their slot. Compact view has no dance headers (the songs
        fall under the round's), without grouping there are none at all."""
        rc_map = {rc.name: rc for rc in rounds}
        lines: list[HeaderLine | Row] = []
        for round_name, heats in (self.playlist or {}).items():
            rc = rc_map.get(round_name)
            if not self.nogroup:
                lines.append(HeaderLine(round_name, self._round_title(round_name, heats)))
            for d_idx, dance in enumerate(self.loaded_dances):
                # A dance explicitly removed from THIS round is not rendered (its slots
                # stay None in the data, d_idx stays aligned for the other rounds).
                if dance in self.round_skip_dances.get(round_name, ()):
                    continue
                if not (self.compact or self.nogroup):
                    lines.append(HeaderLine(round_name, f"    {dance_name(dance, dance)}",
                                            dance, d_idx))
                for h_idx, heat in enumerate(heats):
                    slot = Row(
                        round_name=round_name,
                        dance=dance,
                        h_idx=h_idx,
                        d_idx=d_idx,
                        tier=rc.tier if rc else RoundTier.EARLY,
                        prefer_fresh=rc.prefer_fresh if rc else False,
                        strategy=rc.strategy if rc else Strategy.DEFAULT,
                        entry=heat[d_idx],
                        multi=len(heats) > 1,
                    )
                    lines.append(slot)
                    lines.extend(slot.spare(entry, n) for n, entry in
                                 enumerate(self.dynamic_backups.get(slot.slot(), []), 1))
        return lines

    @staticmethod
    def _round_title(round_name: str, heats: list) -> str:
        """The label of a round's header row."""
        total = sum(1 for h in heats for e in h if e is not None)
        # Total play time of the round; "~" because tracks without a probed
        # duration count as 0 (and timed fade-out may cut songs early anyway).
        round_secs = sum(getattr(e, "duration", 0) or 0
                         for h in heats for e in h if e is not None)
        time_s = f",  ~{fmt_track_secs(round_secs)}" if round_secs else ""
        heat_s = "heat" if len(heats) == 1 else "heats"
        return (f"  ═══  {terms.round_name(round_name).upper()}   "
                f"({len(heats)} {heat_s},  {total} songs{time_s})  ═══")

    def place_line(self, row: int, line: HeaderLine | Row) -> None:
        """Note what `row`, the next one from the top, holds and which headers
        it stands under."""
        if isinstance(line, Row):
            self.row_meta.append(line)
            round_hdr = max(self.round_hdr_rows, default=-1)
            self.row_round_hdr[row] = round_hdr
            self.row_dance_hdr[row] = max(self.dance_hdr_rows, default=round_hdr)
            return
        self.row_meta.append(None)
        self.row_round_name[row] = line.round_name
        self.hdr_base_text[row] = line.text
        if line.dance:
            self.row_round_hdr[row] = max(self.round_hdr_rows)   # collapsing round hides it
            self.dance_hdr_rows.add(row)
            self.dance_hdr_dance[row] = line.dance
        else:
            self.round_hdr_rows.add(row)

    def draw_line(self, row: int, line: HeaderLine | Row) -> None:
        """Fill the cells of an existing row with a placed line."""
        if isinstance(line, Row):
            self.fill_song_row(row, line, row_stripe(line.h_idx))
        elif line.dance:
            # A ↺ that re-rolls every heat of THIS dance in THIS round,
            # respecting the round strategy.
            self._paint_span_row(
                row, line.text, C_DANCE_BG, C_DANCE_FG, bold=False,
                regen_cb=lambda: self._regen_dance(line.round_name, line.d_idx, line.dance),
                collapsible=True,
                regen_tip="Regenerate every heat of this dance (this round only)")
        else:
            self._paint_span_row(
                row, line.text, C_ROUND_BG, C_ROUND_FG, bold=True,
                regen_cb=lambda: self._regen_round(line.round_name),
                collapsible=True, regen_tip="Regenerate every dance in this round")

    def _emit_loaded(self, playing: bool):
        """`loaded`, with `_play_dropped` set while it runs: this table was
        `playing` before its rows were rebuilt and the title is gone from them
        — the desk's stop handler tells that apart from music running elsewhere."""
        self.play_dropped = playing and self.current_play_row < 0
        try:
            self.loaded.emit(self)
        finally:
            self.play_dropped = False

    def _is_theme_list(self) -> bool:
        """Does this deck hold a 🎬 theme: titles in a row, without heats or slots?"""
        return (not self.flat_mode and not self.warmup
                and any(m.theme for _r, m in self.row_meta.numbered()))

    def _theme_header(self, entries: list[MusicEntry]) -> str:
        secs = sum(getattr(e, "duration", 0) or 0 for e in entries)
        time_s = f",  ~{fmt_track_secs(secs)}" if secs else ""
        return f"  ═══  {self.theme_label}   ({len(entries)} tracks{time_s})  ═══"

    def _drop_theme_rows(self, row_set, select_after: bool = False) -> bool:
        """Take titles out of a theme list. There is no slot to keep under them,
        so the rows go, and the header counts what is left."""
        if not self.remove_rows(set(self.row_meta.song_rows()) & set(row_set), select_after):
            return False
        self.hdr_plain_text[0] = self._theme_header(self.row_meta.entries())
        self._set_header_text(0)
        return True

    def load_theme(
        self,
        entries: list[MusicEntry],
        theme_label: str,
        play_cb,
        suggester: PlaylistSuggester | None,
    ):
        """Load a flat themed playlist (no rounds / heats)."""
        self.playlist = None
        self.m3u_path = None   # a theme comes from no file
        self.warmup = False
        self.player_list = False
        # A theme has no heat grid: a grid deck's state left here would autosave
        # nothing and send a drop down the dynamic path.
        self.dynamic = False
        self.dynamic_dances = []
        self.dynamic_capacity = []
        self.dynamic_backups = {}
        self.dance_class = "S"
        self.play_cb = play_cb
        self.suggester = suggester
        self.use_timbre = False
        with self._rebuilding_rows() as playing:
            self.row_meta = RunningOrder()
            self.played_saved.clear()   # rows are rebuilt with fresh colors
            self._drop_find_marks()      # …and so is the find tint
            self._reset_collapse_state()
            self.setRowCount(0)

            self.theme_label = theme_label
            self._add_span_row(self._theme_header(entries), C_ROUND_BG, C_ROUND_FG, bold=True)
            for i, e in enumerate(entries):
                meta = Row(dance=e.dance or "", entry=e, theme=True)
                row = self.rowCount()
                self.insertRow(row)
                self.row_meta.append(meta)
                bg = row_stripe(i)
                self.fill_song_row(row, meta, bg)
        self.update_play_row_hl()
        self._grey_played_rows()   # re-apply played greys after the rebuild
        self.notify_changed()
        self._emit_loaded(playing)

    def _warmup_sections(self, entries: list[MusicEntry]) -> list:
        """The ─── strips a warm-up / running-order list is cut into, as
        [(section, [entries])] — a pure function of the ORDER, which is why a
        drop re-cuts them.

        A running order is grouped by what is actually being played: the round
        each track belongs to where that could be derived, otherwise one strip
        per run of the same dance. A warm-up list follows the ETDS rule instead
        and starts a fresh round wherever a dance REPEATS — which would cut a
        dance-major order (all Walzer, then all Tango, …) into one strip per
        song, so a running order never uses it."""
        if not self.player_list:
            cut = self._heat_rounds(entries)
            return cut if cut else warmup_rounds(entries)
        rounds: list[tuple[str, list[MusicEntry]]] = []
        for section, e in zip(self.player_section_labels(entries), entries, strict=True):
            if not rounds or rounds[-1][0] != section:
                rounds.append((section, []))
            rounds[-1][1].append(e)
        return rounds

    def _heat_rounds(self, entries: list[MusicEntry]) -> list:
        """A competition training list cut into the rounds it was planned
        with, [(round, [entries])] — or [] when it has no plan or an edit left
        it with another number of titles (the order rule cuts it then)."""
        plan = self.heat_plan
        if not plan or sum(songs for _name, _heats, songs in plan) != len(entries):
            return []
        cut, start = [], 0
        for name, _heats, songs in plan:
            cut.append((name, entries[start:start + songs]))
            start += songs
        return cut

    def _section_title(self, section: str, songs: list[MusicEntry]) -> str:
        """The ─── strip over a section: what it is, and what is in it."""
        r_secs = sum(getattr(s, "duration", 0) or 0 for s in songs)
        r_time = f",  ~{fmt_track_secs(r_secs)}" if r_secs else ""
        song_s = "song" if len(songs) == 1 else "songs"
        if self.player_list:
            # The strip names the round — or the dance, when the rounds couldn't
            # be derived — never a heat count: a running order is played straight
            # through.
            title = (f"{terms.round_name(section)}   "
                     f"({len(songs)} {song_s}{r_time})")
        else:
            heats = next((h for name, h, _n in self.heat_plan if name == section), 1)
            heat_s = "heat" if heats == 1 else "heats"
            title = (f"{terms.round_name(section)}   "
                     f"({heats} {heat_s},  {len(songs)} {song_s}{r_time})")
        return f"    ───  {title}  ───"

    def load_warmup(self, entries: list[MusicEntry], label: str,
                    style: str, dance_class: str, relax: bool,
                    play_cb, suggester: PlaylistSuggester | None,
                    running_order: bool = False, heat_plan: list | None = None,
                    ids: list | None = None):
        """Load a flat warm-up ("Eintanzen") list as its OWN category. Like a theme,
        but each row keeps a 'warmup' tag so the ↺ button re-rolls a timbre-matched,
        TSO-conform track of the same dance and a drag-drop can replace a slot.

        `running_order` says the list is a competition order rather than a warm-up
        (see `load_player_list`) — the panel then heads its strips with the rounds
        instead of cutting a fresh one wherever a dance repeats. A plain warm-up
        list clears that again, so a panel that held an order once doesn't keep
        grouping the next Eintanzen list by rounds it no longer has.

        `heat_plan` is a competition training list's [(round, heats, songs)]:
        its strips are those rounds, not one strip per pass through the dances.

        `ids`: the row ids an edit of this list hands on (RunningOrder.adopt)."""
        self.heat_plan = list(heat_plan or [])
        self.player_list = bool(running_order)
        if not running_order:
            self.player_sections = {}
        self.flat_mode = False
        self.playlist = None
        self.dynamic = False
        self.warmup = True
        self.warmup_style = style
        self.warmup_class = dance_class
        self.warmup_relax = bool(relax)
        self.warmup_label = label
        self.dance_class = dance_class
        self._style = style
        self.play_cb = play_cb
        self.suggester = suggester
        self.use_timbre = True
        with self._rebuilding_rows(ids) as playing:
            self.row_meta = RunningOrder()
            self.played_saved.clear()   # rows are rebuilt with fresh colors
            self._drop_find_marks()      # …and so is the find tint
            self._reset_collapse_state()
            self.setRowCount(0)
            # Separate the flat list into the rounds it was built from, numbered per
            # section — Standardrunde 1, Lateinrunde 1, Socialrunde 1, … `warmup_rounds`
            # is where that cut lives, so a deck reading the same list back off disk
            # heads its strips with the very same rounds. Each header carries the
            # competition-style "(1 heat, N songs, ~t)" summary (a warm-up round is
            # always a single heat).
            rounds = self._warmup_sections(entries)
            try:
                self._fill_warmup_rows(rounds)
            finally:
                self.loading_rounds = None
            self._paint_player_heats()
        self.update_play_row_hl()
        self._grey_played_rows()   # re-apply played greys after the rebuild
        self.notify_changed()
        self._emit_loaded(playing)

    def _fill_warmup_rows(self, rounds: list) -> None:
        """load_warmup's rows, strip by strip. Each row's round is its strip's,
        handed to `round_at` as it goes: the order is still being built, so
        working it out from the rows so far would be wrong, and once per row."""
        self.loading_rounds = {}
        i = 0
        for section, songs in rounds:
            # A section header counts as this list's round header, so ⊟ / ⊞ and a
            # click on the ─── strip fold it exactly like a competition round.
            round_hdr = -1
            if section and not self.nogroup:
                round_hdr = self._add_span_row(
                    self._section_title(section, songs),
                    C_ROUND_BG, C_ROUND_FG, bold=True, collapsible=True,
                )
                self.round_hdr_rows.add(round_hdr)
            for e in songs:
                # Social tracks have no .dance; warmup_code resolves their
                # genre (Discofox, Salsa, …) so the Dance column isn't blank.
                meta = Row(dance=warmup_code(e) or e.dance or "", d_idx=i,
                           entry=e, warmup=True)
                row = self.rowCount()
                self.insertRow(row)
                self.row_meta.append(meta)
                self.row_round_hdr[row] = round_hdr
                self.loading_rounds[row] = section
                bg = row_stripe(i)
                self.fill_song_row(row, meta, bg)
                i += 1

    def _warmup_plan(self, entries: list[MusicEntry]) -> list:
        """The rows load_warmup would render for `entries`: ("H", section) for a
        ─── strip header, ("S", entry) for a song. What the in-place edit below
        compares, so it can only ever skip a rebuild that would have come out
        the same way."""
        plan = []
        for section, songs in self._warmup_sections(entries):
            if section and not self.nogroup:
                plan.append(("H", section))
            plan.extend(("S", e) for e in songs)
        return plan

    def _warmup_edit_in_place(self, entries: list[MusicEntry],
                              ids: list | None = None) -> bool:
        """Show an edit to a warm-up / running-order list by touching only the
        rows that actually changed. True when that was possible.

        Dragging one title between two 250-row running orders used to re-render
        both lists from scratch — a second of frozen window per drag, nearly all
        of it spent rebuilding rows that did not change. Adding or dropping a
        track moves the rows under it and re-shades them, and that is all this
        does.

        Only a clean insertion or removal is taken: the row plans before and
        after must agree apart from ONE run of songs, with no ─── strip
        appearing or vanishing. A re-order, a sort, a dropped dance that splits
        a strip in three — those say False and are rendered by load_warmup, as
        is a list with a folded strip (whose collapse state is keyed by row
        number and would be left pointing at the wrong rows)."""
        if not self.warmup or self.collapsed:
            return False
        old = self._warmup_plan(self.row_meta.entries())
        if len(old) != self.rowCount():
            return False              # the table is not what this plan describes
        new = self._warmup_plan(entries)

        def same(a, b) -> bool:
            # Songs by identity: two different tracks can share a title, and the
            # edited list is built from the very objects the old one held.
            return a[0] == b[0] and (a[1] is b[1] if a[0] == "S" else a[1] == b[1])

        head = 0
        while head < len(old) and head < len(new) and same(old[head], new[head]):
            head += 1
        tail = 0
        while (tail < len(old) - head and tail < len(new) - head
               and same(old[-1 - tail], new[-1 - tail])):
            tail += 1
        gone = old[head:len(old) - tail]
        added = new[head:len(new) - tail]
        if gone and added:
            return False              # changed on both sides: not an insert or a drop

        # The find tint is saved by row number, and the rows are about to move.
        self._clear_find_marks()
        with self._rebuilding_rows(ids) as playing:
            for _ in gone:
                self.removeRow(head)
            for i in range(len(added)):
                self.insertRow(head + i)
            # Every row number below the edit moved, so the row-keyed bookkeeping is
            # re-derived wholesale — it is a few dicts, not a few hundred widgets.
            self.row_meta = RunningOrder()
            self.row_round_hdr = {}
            self.round_hdr_rows = set()
            self.hdr_base_text = {}
            def fresh(row: int) -> bool:
                """Is this one of the blank rows just inserted? Every other row is
                already drawn, and re-drawing it is the cost this exists to avoid."""
                return head <= row < head + len(added)

            row = 0
            i = 0
            round_hdr = -1
            for section, songs in self._warmup_sections(entries):
                if section and not self.nogroup:
                    round_hdr = row
                    self.round_hdr_rows.add(row)
                    title = self._section_title(section, songs)
                    if fresh(row):
                        self._paint_span_row(row, title, C_ROUND_BG, C_ROUND_FG,
                                             bold=True, collapsible=True)
                    else:
                        # The strip was already there; only what it counts changed.
                        self.hdr_base_text[row] = title
                        self._set_header_text(row)
                    self.row_meta.append(None)
                    row += 1
                for e in songs:
                    meta = Row(dance=warmup_code(e) or e.dance or "", d_idx=i,
                               entry=e, warmup=True)
                    self.row_meta.append(meta)
                    self.row_round_hdr[row] = round_hdr
                    if fresh(row):
                        bg = row_stripe(i)
                        self.fill_song_row(row, meta, bg)
                    i += 1
                    row += 1
            self._restripe_song_rows(head)
            self._paint_player_heats()
        self.notify_changed()
        self._emit_loaded(playing)
        return True

    def _restripe_song_rows(self, from_row: int) -> None:
        """Re-shade the song rows from `from_row` down. The stripes count songs,
        so inserting or dropping one flips the colour of everything under it —
        but only the colour, which is 500 brushes rather than 500 rebuilt rows.
        A row painted red by a live 🎵 issue, light red for a missing file or
        orange by a replace mark (or lavender by a 📨 wish) keeps what fill_song_row
        gave it."""
        for i, (row, meta) in enumerate(self.row_meta.numbered()):
            if row < from_row:
                continue
            path = meta.path_str
            if path and (meta.issue_key() in self.issue_slots or path in self.marked_paths
                         or path in self.pinned_paths or path in self.wish_marks):
                continue
            title = self.item(row, COL_TITLE)
            if title is not None and title.background().color() == C_MISSING_BG:
                continue
            bg = row_stripe(i)
            for col in range(self.columnCount()):
                it = self.item(row, col)
                if it is not None:
                    it.setBackground(bg)

    def player_section_labels(self, entries: list[MusicEntry]) -> list[str]:
        """One ─── strip label per entry of a running order.

        The round it is played in when the caller could work that out, the dance
        otherwise. A track dropped in later belongs to no round of its own — it
        takes the one it landed in, so the strips stay whole instead of tearing
        open around every wish. So does a title the order holds more than once
        (one Paso Doble in every round): the sections are keyed by path and know
        only one of its rounds."""
        if not self.player_sections:
            return [warmup_code(e) or e.dance or "" for e in entries]
        times = Counter(str(e.path) for e in entries)
        out: list[str] = []
        last = ""
        for e in entries:
            p = str(e.path)
            last = (self.player_sections.get(p) if times[p] == 1 else None) or last
            out.append(last)
        # Anything dropped ahead of the first known track joins that first round.
        first = next((lbl for lbl in out if lbl), "")
        return [lbl or first for lbl in out]

    def round_at(self, row: int) -> str:
        """The round `row` is danced in, "" where the list knows none: a grid
        row carries it, a running order's ─── strips name it."""
        meta = self.row_meta.at(row)
        if meta is None:
            return ""
        if meta.round_name or not (self.player_list and self.player_sections):
            return meta.round_name
        loading = self.loading_rounds
        if loading is not None and row in loading:
            return loading[row]
        rows = self.row_meta.numbered()
        labels = self.player_section_labels([m.entry for _, m in rows])
        return next((lbl for (i, _m), lbl in zip(rows, labels, strict=True)
                     if i == row), "")

    def _paint_player_heats(self) -> None:
        """Write "Heat 2" into the Heat column of a running order: the place of
        a title among the same dance in its round. Like the strips, a pure
        function of the order, so a drop renumbers its round. A dance played
        once in its round (a final, a party round) names no heat, and without
        known rounds there are none to count in. A training list loaded with a
        heat plan counts in the plan's rounds."""
        self.player_heat_text = {}
        rows = self.row_meta.numbered()
        entries = [m.entry for _, m in rows]
        if self.player_list and self.player_sections:
            labels = self.player_section_labels(entries)
        elif cut := self._heat_rounds(entries):
            # A competition training list: the plan its strips are cut from
            # (“3 heats”) is the rounds, and the order inside one is the same.
            labels = [name for name, seg in cut for _ in seg]
        else:
            return
        # Counted within one run of rows under a strip: a title whose round
        # stands far off (moved to the end by a guest request) is not a second
        # heat of that round.
        runs = list(accumulate(int(i > 0 and lbl != labels[i - 1]) for i, lbl in enumerate(labels)))
        keys = [(run, m.dance) for run, (_, m) in zip(runs, rows, strict=True)]
        total = Counter(keys)
        seen: Counter = Counter()
        for key, (row, _) in zip(keys, rows, strict=True):
            seen[key] += 1
            text = i18n.t("Heat %d") % seen[key] if total[key] > 1 else ""
            if text:
                self.player_heat_text[row] = text
            it = self.item(row, COL_HEAT)
            if it is not None:
                it.setText(text)

    def load_player_list(self, entries: list[MusicEntry], label: str,
                         play_cb, suggester: PlaylistSuggester | None = None,
                         sections: dict[str, str] | None = None):
        """Load a deck as the flat running order of a player-only install.

        There is no draw to plan in such an install: the deck IS the list the
        evening is played from, so it behaves like the ETDS party list — one
        running order, a dropped title lands where it was dropped, any row can be
        dragged anywhere. It keeps the ─── strips, because seeing where one round
        ends and the next begins is worth having; `sections` (track path → round
        name) is what heads them with 'Vorrunde' / 'Finale', and without it they
        fall back to naming the dance being played. Either way they are derived
        from the order and simply re-cut themselves around whatever was just
        dragged in. What they never do is refuse a drop.

        Handed no `sections`, the list works the rounds out of its own order —
        a grid that carried no round names into the conversion, a running order
        restored from a file saved before the strips knew about rounds, a list
        assembled by hand: all of them would otherwise be stuck naming dances
        for good, because nothing ever derives the rounds a second time."""
        self.player_sections = dict(sections or {})
        if not self.player_sections:
            self.player_sections = {str(e.path): name
                                     for name, seg in running_order_rounds(entries)
                                     for e in seg}
            if self.player_sections:
                log.info("🏁 Rounds derived from the running order\n"
                         "tracks: %s\n"
                         "rounds: %s", len(entries),
                         ", ".join(dict.fromkeys(self.player_sections.values())))
        self.load_warmup(entries, label, style="", dance_class="S", relax=True,
                         play_cb=play_cb, suggester=suggester, running_order=True)

    def load_wishlist(self, entries: list[MusicEntry], play_cb,
                      suggester: PlaylistSuggester | None):
        """Load the flat scratch Wishlist. Like a theme list but drops append to it."""
        self.flat_mode = True
        self.warmup = False
        self.playlist = None
        self.dance_class = "S"
        self.play_cb = play_cb
        self.suggester = suggester
        self.use_timbre = False
        with self._rebuilding_rows() as playing:
            self.row_meta = RunningOrder()
            self.played_saved.clear()   # rows are rebuilt with fresh colors
            self._drop_find_marks()      # …and so is the find tint
            self._reset_collapse_state()
            self.setRowCount(0)
            self._append_entries(entries)
        self.update_play_row_hl()
        self._grey_played_rows()   # re-apply played greys after the rebuild
        self.notify_changed()
        self._emit_loaded(playing)

    def append_entry(self, entry: MusicEntry, notify: bool = True):
        """Append one track as a flat row (Wishlist)."""
        if entry is None:
            return
        # Skip duplicates already parked in the wishlist; on Windows a case
        # variant of a path is the same file.
        if path_case_key(entry.path) in self._parked_paths():
            return
        self._append_row(entry)
        if notify:
            self.notify_changed()

    def _append_entries(self, entries):
        """`append_entry` for a whole list, without telling anyone: the rows
        are walked once for the duplicates, not once per title."""
        parked = self._parked_paths()
        for entry in entries:
            if entry is None or path_case_key(entry.path) in parked:
                continue
            parked.add(path_case_key(entry.path))
            self._append_row(entry)

    def _parked_paths(self) -> set[str]:
        return {path_case_key(m.entry.path) for m in self.row_meta
                if m and m.entry is not None}

    def _append_row(self, entry: MusicEntry):
        meta = Row(dance=entry.dance or "", entry=entry, theme=True)
        row = self.rowCount()
        self.insertRow(row)
        self.row_meta.append(meta)
        bg = row_stripe(row)
        self.fill_song_row(row, meta, bg)

    def _files_from_dir(self, folder: Path) -> list[Path]:
        """Every audio file in a dropped FOLDER, subfolders included, in path order.
        Playlists inside it are skipped: what was dropped is the folder's own music,
        and an .m3u lying next to it would add every track a second time.

        Past `_DIR_DROP_ASK` tracks it asks before walking on: a music root
        dropped by accident would otherwise freeze the window while the whole
        tree is walked, only to be answered No."""
        found: list[Path] = []
        asked = False
        try:
            for p in folder.rglob("*"):
                if p.suffix.lower() in self.AUDIO_DROP_EXTS and p.is_file():
                    found.append(p)
                    if not asked and len(found) > self.DIR_DROP_ASK:
                        if not self._confirm_big_dir_drop(folder, self.DIR_DROP_ASK):
                            return []
                        asked = True
        except OSError as exc:
            log.warning("📂 Dropped folder could not be read\n"
                        "folder: %s\n"
                        "error: %s", folder, exc)
            return []
        return sorted(found, key=lambda q: str(q).lower())

    def _confirm_big_dir_drop(self, folder: Path, n: int) -> bool:
        ans = ask.confirm(self, "Add folder",
            i18n.t("“%s” holds more than %d tracks (subfolders included).\n\nReading them "
                   "all takes a moment — every file's tags are read on the way in.\n\n"
                   "Add them?")
            % (folder.name, n))
        return ans

    def _wishlist_droppables(self, e, expand_dirs: bool = True) -> list[Path]:
        """All local audio files and .m3u playlists carried by a drop (for the
        Wishlist's append-anything behaviour). A dropped FOLDER stands for the audio
        files inside it. Falls back to the text payload and finally the raw-mime path
        dig used for DJ apps.

        `expand_dirs=False` leaves a folder in the list as itself. That's for the
        drag accept-checks, which only ask whether there is anything to drop at all
        and must not walk a music tree on every mouse move of the drag. Those
        checks look at the drag once (see `_once_per_drag`)."""
        if not expand_dirs:
            return list(self._once_per_drag(
                e, "droppables", lambda ev: self._read_droppables(ev, expand_dirs=False)))
        return self._read_droppables(e, expand_dirs=True)

    def _read_droppables(self, e, expand_dirs: bool) -> list[Path]:
        md = e.mimeData()
        out: list[Path] = []
        ok = self.AUDIO_DROP_EXTS + PLAYLIST_SUFFIXES
        seen: set = set()

        def _add(s: str):
            s = (s or "").strip().strip('"').strip("'")
            if not s:
                return
            if s.lower().startswith("file:"):
                u = QUrl(s)
                if u.isLocalFile():
                    s = u.toLocalFile()
            if is_network_path(s) and not is_own_share(s, self.host.settings()):
                return   # someone else's UNC path: a stat of it leaks the NTLM hash
            p = Path(s)
            key = str(p).lower()
            if key in seen:
                return
            if p.suffix.lower() in ok and p.is_file():
                seen.add(key)
                out.append(p)
            elif p.is_dir():
                seen.add(key)
                out.extend(self._files_from_dir(p) if expand_dirs else [p])

        if md and md.hasUrls():
            for url in md.urls():
                _add(url.toLocalFile() if url.isLocalFile() else url.toString())
        if not out and md and md.hasText():
            for line in md.text().splitlines():
                _add(line)
        if not out:
            p = self._path_from_raw_mime(md)
            if p is not None:
                out.append(p)
        return out

    def wishlist_entries(self) -> list[MusicEntry]:
        return self.row_meta.entries()

    def _add_span_row(self, text: str, bg: QColor, fg: QColor, bold: bool,
                      regen_cb=None, collapsible: bool = False,
                      regen_tip: str = "Regenerate every heat of this dance (this round only)") -> int:
        row = self.rowCount()
        self.insertRow(row)
        self.row_meta.append(None)
        self._paint_span_row(row, text, bg, fg, bold, regen_cb, collapsible, regen_tip)
        return row

    def _paint_span_row(self, row: int, text: str, bg: QColor, fg: QColor, bold: bool,
                        regen_cb=None, collapsible: bool = False,
                        regen_tip: str = "") -> None:
        """Dress an EXISTING row as a header. Split out of `_add_span_row` so a
        row inserted in the middle of a list can be given the same look without
        being appended to the order."""
        if collapsible:
            # Store the bare label; the ▼/▶ arrow is rendered by _set_header_text.
            self.hdr_base_text[row] = text
            text = f"▼ {text}"
        else:
            # A strip that does not fold still has to follow a column drag, so
            # its bare label is kept too.
            self.hdr_plain_text[row] = text
        # The label sits in the leftmost column and the row is filled right
        # across, so a header reads as one band whatever order the columns were
        # dragged into - Dance is no longer nailed to the left edge.
        first = self.horizontalHeader().logicalIndex(0)
        self.hdr_text_col[row] = first
        for col in range(N_COLS):
            item = QTableWidgetItem(text if col == first else "")
            item.setBackground(bg)
            item.setForeground(fg)
            if bold:
                f = item.font()
                f.setBold(True)
                item.setFont(f)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)   # not selectable / draggable
            if collapsible and col == first:
                item.setToolTip("Click to collapse / expand")
            self.setItem(row, col, item)
        if regen_cb is not None:
            # ↺ keeps a per-dance regenerate button in its own column, which the
            # operator may have dragged anywhere.
            btn = QPushButton("↺")
            btn.setFixedSize(26, 20)
            btn.setStyleSheet("padding: 0;")
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)   # keep keyboard focus on the table
            btn.setToolTip(regen_tip)
            name_by_tip(btn)
            btn.clicked.connect(lambda _: regen_cb())
            # Centered like the song rows' painted ↺, not top-left as Qt puts a cell widget.
            holder = QWidget()
            lay = QHBoxLayout(holder)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.addWidget(btn, 0, Qt.AlignmentFlag.AlignCenter)
            self.setCellWidget(row, COL_REGEN, holder)
        self._span_header(row, first)
        self.setRowHeight(row, 22)
