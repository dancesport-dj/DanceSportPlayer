"""PlaylistTable dynamic mode: drops build / extend the rounds & heats grid.

Mixin of PlaylistTable — extracted 1:1 from gui/table/playlist_table.py in the
big-module split; behaviour unchanged."""
import dataclasses
import logging
from itertools import groupby
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QTimer,
)

import planner.models
from gui.decks.deck_snapshot import static_dances
from gui.decks.running_order import Row, RunningOrder
from gui.dialogs.drop_duplicates_dialog import ADD, REPLACE, SKIP
from gui.table.table_dupes import DupScope
from gui.table.table_dynamic_rounds import DynamicRoundsMixin
from gui.table.table_load import DeckCarry, HeatGrid
from planner import i18n
from planner.models import (
    MusicEntry,
    RoundConfig,
    RoundTier,
    Strategy,
    default_round_name,
    round_names,
    tier_by_position,
)
from planner.music.parsing import detect_dance
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from planner.terms import dance_name
from shared import ask
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.table.playlist_table import PlaylistTable
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object

log = logging.getLogger("dancesport.gui.playlist_table")


# `PlaylistTable` is late-bound into this module by gui.table.playlist_table after
# the class is defined (a top-level import would be circular): the methods
# here isinstance-check drag sources against it at call time.
if not TYPE_CHECKING:
    PlaylistTable = None


def _runs(flags) -> list[tuple[int, int]]:
    """(start, length) of each unbroken run of true `flags`."""
    runs, row = [], 0
    for on, group in groupby(flags):
        n = len(list(group))
        if on:
            runs.append((row, n))
        row += n
    return runs


class DynamicModeMixin(DynamicRoundsMixin):
    """Dynamic-deck concern: unlocked decks grow rounds/heats from dropped
    songs (6-3-2-1 field), incl. final-round backups stacked under a slot."""

    dup_scope: DupScope | None = None

    # ── Dynamic mode: drops build / extend the rounds & heats grid ──────────────

    def _dyn_playlist(self) -> dict:
        """The rounds → heats dict a dynamic edit works on. Entering dynamic mode
        turns a missing playlist into {}, so None here is a bug."""
        if self.playlist is None:
            raise RuntimeError("dynamic edit without a playlist")
        return self.playlist

    def _can_dynamic_drop(self, e) -> bool:
        """Cheap check (for dragMove) that a drop carries something placeable."""
        src = e.source()
        if isinstance(src, PlaylistTable) and src is not self and src.drag_src_rows:
            return True
        # expand_dirs=False: a dropped folder counts as "something placeable"
        # without its tree being walked once per mouse move of the drag.
        return bool(self._wishlist_droppables(e, expand_dirs=False))

    def _collect_drop_entries(self, e) -> list[MusicEntry]:
        """Resolve every track carried by a drop to a MusicEntry — from another deck
        / wishlist (via its dragged rows) or from external files / .m3u playlists."""
        src = e.source()
        out: list[MusicEntry] = []
        if isinstance(src, PlaylistTable) and src is not self:
            for r in src.drag_src_rows:
                if 0 <= r < len(src.row_meta):
                    m = src.row_meta[r]
                    if m and m.entry is not None:
                        out.append(m.entry)
            if out:
                return out
        # Flattened to one path list first, so a whole dropped folder resolves in
        # a single pass under a single progress dialog (see _entries_for_paths).
        paths: list[Path] = []
        m3u_lines: set[int] = set()
        for p in self._wishlist_droppables(e):
            if p.suffix.lower() in PLAYLIST_SUFFIXES:
                tracks = self._m3u_track_paths(p)
                m3u_lines.update(range(len(paths), len(paths) + len(tracks)))
                paths += tracks
            else:
                paths.append(p)
        return [ent for ent in self._entries_for_paths(paths, m3u_lines) if ent is not None]

    def enter_dynamic(self, default_capacity: list[int]):
        """Flip this deck to dynamic mode. A deck with an existing (static) grid keeps
        its structure — capacity becomes its per-round heat counts; an empty deck takes
        the supplied default pattern (from the '6-3-2-1' Rounds field)."""
        self.dynamic = True
        if self.dynamic_backups is None:
            self.dynamic_backups = {}
        if self.playlist:
            self.dynamic_capacity = [len(heats) for heats in self.playlist.values()]
            if not self.dynamic_dances:
                self.dynamic_dances = self._recover_dynamic_dances()
        else:
            self.playlist = self.playlist or {}
            self.dynamic_capacity = list(default_capacity) or [6, 3, 2, 1]
            self.dynamic_dances = []

    def _field_capacity(self) -> list[int]:
        """The configured '6-3-2-1' Rounds-field pattern (via the deck's capacity
        provider), or the 6-3-2-1 default when no provider is wired."""
        if self.capacity_provider is not None:
            try:
                cap = self.capacity_provider()
                if cap:
                    return list(cap)
            except Exception as exc:
                log.debug("🔢 Capacity provider failed — falling back to 6-3-2-1: %s", exc)
        return [6, 3, 2, 1]

    def _enter_dynamic_from_drop(self):
        """Empty deck → its first drop turns it dynamic, capacity from the Rounds field."""
        self.enter_dynamic(self._field_capacity())
        self.dynamicChanged.emit(self)

    def current_dances(self) -> list[str]:
        """The dance columns actually present in this deck's grid — the source of
        truth for the config checkboxes. A dynamic deck's live column list wins (so
        empty columns still count); otherwise the dances the grid was loaded with.
        Used on deck-focus switch so the checkboxes follow what the user sees, not a
        possibly-stale `self._dances` that drifted out of sync."""
        if self.dynamic and self.dynamic_dances:
            return list(self.dynamic_dances)
        return list(self.loaded_dances)

    def _recover_dynamic_dances(self) -> list[str]:
        """The dance column order of the current grid: the loaded list, which the
        heats are indexed by, when the rows agree with it; else recovered from
        the rows. Rows alone miss a dance hidden in every round, and the heats
        would no longer line up with the shorter list (review B0)."""
        rows = [m for m in self.row_meta
                if m and not m.theme and m.round_name and not m.backup]
        return static_dances(self.loaded_dances, rows)

    def _new_heat(self) -> list[MusicEntry | None]:
        return [None] * len(self.dynamic_dances)

    def _canonical_order(self, dances: list[str]) -> list[str]:
        """Order dance codes by the standard competition sequence (LW,TG,WW,SF,QS /
        SA,CC,RB,PD,JI / social dances). Codes outside that reference keep their
        first-seen order, after the known ones. Style-independent: the per-style
        code sets don't overlap, so one master order sorts any deck correctly."""
        ref: list[str] = []
        for st in ("Standard", "Latin", "Others"):
            ref.extend(planner.models.DEFAULT_DANCES.get(st, {}).get("S", []))
        rank = {d: i for i, d in enumerate(ref)}
        seen = {d: i for i, d in enumerate(dances)}
        return sorted(dances, key=lambda d: rank.get(d, len(ref) + seen.get(d, 0)))

    def _ensure_dynamic_dance(self, dance: str):
        """Make sure `dance` is a grid column, kept in the canonical dance order
        (so e.g. Langsamer Walzer stays at the top even if dropped last). When a new
        column shifts the layout, existing heats and backups are reordered to match."""
        if dance in self.dynamic_dances:
            return
        old = list(self.dynamic_dances)
        new = self._canonical_order(old + [dance])
        self.dynamic_dances = new
        old_idx = {d: i for i, d in enumerate(old)}
        width = len(new)
        for heats in (self.playlist or {}).values():
            for h_i, heat in enumerate(heats):
                row: list[MusicEntry | None] = [None] * width
                for ni, d in enumerate(new):
                    oi = old_idx.get(d)
                    if oi is not None and oi < len(heat):
                        row[ni] = heat[oi]
                heats[h_i] = row
        if self.dynamic_backups:
            new_idx = {d: i for i, d in enumerate(new)}
            rekey: dict[tuple[str, int, int], list[MusicEntry]] = {}
            for (rname, h_i, d_i), entries in self.dynamic_backups.items():
                d = old[d_i] if d_i < len(old) else dance
                rekey[(rname, h_i, new_idx.get(d, d_i))] = entries
            self.dynamic_backups = rekey

    def _dynamic_specs(self) -> list[tuple[str, int]]:
        """(round_name, capacity) per round, in order. Existing rounds keep their names;
        not-yet-created rounds borrow the standard names for the pattern length."""
        caps = self.dynamic_capacity or self._field_capacity()
        existing = list(self.playlist.keys()) if self.playlist else []
        names = round_names(len(caps))
        specs: list[tuple[str, int]] = []
        for i, cap in enumerate(caps):
            if i < len(existing):
                name = existing[i]
            elif i < len(names):
                name = names[i]
            else:
                name = default_round_name(i)
            specs.append((name, cap))
        return specs

    def _dynamic_round_configs(self) -> list[RoundConfig]:
        """RoundConfigs for the rounds that currently hold heats (in pattern order).
        A round with a strategy picked for it keeps that; the others go by their tier."""
        picked = {rc.name: rc for rc in self.loaded_rounds
                  if rc.strategy != Strategy.DEFAULT}
        specs = self._dynamic_specs()
        names = [name for name, _cap in specs]
        cfgs: list[RoundConfig] = []
        for name, place in zip(names, self._places_in_competition(names), strict=True):
            if not self.playlist or name not in self.playlist:
                continue
            tier = tier_by_position(place.position, place.n_rounds)
            known = picked.get(name)
            cfgs.append(RoundConfig(
                name=name, heats=len(self.playlist[name]), tier=tier,
                prefer_fresh=known.prefer_fresh if known else tier == RoundTier.PRE_SEMI,
                strategy=known.strategy if known else Strategy.DEFAULT))
        return cfgs

    def _round_of_row(self, row: int) -> str | None:
        """Round name a drop at `row` targets. Heat / backup rows carry it in their
        meta; a drop onto a round- or dance-HEADER row resolves to that header's round
        (so dropping a dance that doesn't exist in the round yet — e.g. a Latin track
        onto a Standard round's header — still lands in the focused round, not round 1).
        None only for truly empty space below the grid."""
        if 0 <= row < len(self.row_meta):
            m = self.row_meta[row]
            if m and m.round_name:
                return m.round_name
        return self.row_round_name.get(row)

    def iter_planned_entries(self):
        """Yield every entry already in this deck — grid heats AND stacked backups."""
        for heats in (self.playlist or {}).values():
            for heat in heats:
                for e in heat:
                    if e is not None:
                        yield e
        for entries in self.dynamic_backups.values():
            for e in entries:
                yield e


    def _replace_planned_entry(self, old: MusicEntry, new: MusicEntry) -> bool:
        """Swap `old` (matched by identity) for `new` wherever it sits — heat or backup."""
        for heats in (self.playlist or {}).values():
            for heat in heats:
                for i, e in enumerate(heat):
                    if e is old:
                        heat[i] = new
                        return True
        for entries in self.dynamic_backups.values():
            for i, e in enumerate(entries):
                if e is old:
                    entries[i] = new
                    return True
        return False


    def _move_from_drag_source(self, e, pre_planned: set | None = None) -> int:
        """A drop into THIS deck that came from another deck or a wishlist MOVES the
        tracks (unless Ctrl forces a copy): every dragged source row whose track now
        lives in this deck is vacated in the source — a wishlist row is removed, a deck
        slot is emptied. Warm-up rows are left alone (dragging out of Eintanzen is a
        copy). A track that was ALREADY planned before this drop (in `pre_planned`) was
        not added by it, so vacating the source would silently lose it — confirm first.
        Returns how many source rows were vacated."""
        if self._drop_ctrl(e):
            return 0
        src = e.source()
        if not (isinstance(src, PlaylistTable) and src is not self and src.drag_src_rows):
            return 0
        src_flat = getattr(src, "flat_mode", False)
        # Dragging out of the Eintanzen panel is a copy: it is a source of music,
        # not a list anything is taken from. A DECK in free order is a list, and
        # it carries the very same warm-up rows — so tell the two apart before the
        # panel's rule sends the drag off as a copy and leaves the title sitting
        # in both decks.
        src_free_deck = (getattr(src, "player_list", False)
                         and src is not self.host.warmup_table())
        if not src_flat and getattr(src, "warmup", False) and not src_free_deck:
            return 0
        auto, ask = [], []
        for r in self._rows_held_here(src, src.drag_src_rows):
            ent = src.row_meta[r].entry
            if pre_planned and (self._entry_keys(ent) & pre_planned):
                ask.append(r)       # already planned before this drop
            else:
                auto.append(r)      # newly placed by this drop
        rows = list(auto)
        before = src.row_meta.layout()
        if ask and self._confirm_remove_already_planned(src, ask, src_flat):
            rows += ask
        if src.row_meta.layout() != before:   # the row numbers mean other titles now
            show_toast(self, i18n.t("The list changed meanwhile — nothing done"))
            return 0
        if not rows:
            return 0
        ok = (src.remove_rows(rows, select_after=True) if src_flat
              else src.clear_slots_at(set(rows), select_after=True))
        return len(rows) if ok else 0

    def _confirm_remove_already_planned(self, src, rows, src_flat: bool) -> bool:
        """Ask whether to pull tracks that were already planned out of the source
        (wishlist / deck). Returns True to remove them, False to keep them."""
        titles = [src.row_meta[r].entry.title for r in rows
                  if 0 <= r < len(src.row_meta) and src.row_meta[r]
                  and src.row_meta[r].entry]
        if len(titles) == 1:
            text = (i18n.t("“%s” is already in this playlist.\n\nRemove it from the wishlist anyway?")
                    if src_flat else
                    i18n.t("“%s” is already in this playlist.\n\nRemove it from the playlist anyway?")
                    ) % titles[0]
        else:
            text = (i18n.t("%d dragged track(s) are already in this playlist.\n\n"
                           "Remove them from the wishlist anyway?")
                    if src_flat else
                    i18n.t("%d dragged track(s) are already in this playlist.\n\n"
                           "Remove them from the playlist anyway?")) % len(titles)
        ans = ask.confirm(self, "Already planned", text, default=False)
        return ans

    @staticmethod
    def _drop_dance(entry: MusicEntry) -> str | None:
        """Which dance a dropped track is, for a deck that sorts by dance.

        The entry's own answer first. Failing that the FILE NAME, which is
        where this library writes the code ("(WW 29)", "T50") — and not the
        title, which is that very name with exactly those markers taken back
        out of it, so asking the title could only ever come up empty."""
        dance = getattr(entry, "dance", None)
        if dance:
            return dance
        path = getattr(entry, "path", None) if entry is not None else None
        name = Path(str(path)).name.replace("_", " ") if path else ""
        return detect_dance(name) or detect_dance(getattr(entry, "title", "") or "")

    def _dynamic_place_one(self, entry: MusicEntry, target_row: int,
                           prefer_existing: bool = False,
                           decided: bool = False) -> str:
        """Place one track into the dynamic grid. Returns "" if it was placed,
        otherwise WHY it was not: "dance" (no dance to file it under) or "dup"
        (this list already holds it). The caller says so once for the whole
        drop — one toast lives per window, so a message per track is a message
        the next one wipes out.

        `prefer_existing` (the extra tracks of a multi-drop) fills any EXISTING
        empty slot of this dance, deck-wide, before falling back to extending a
        round — so dropping N tracks tops up N empty slots instead of stacking
        new heats.

        `decided`: the user chose "Add too" for a title the list holds already
        (`_ask_drop_duplicates`): it is not skipped or asked about again."""
        dance = self._drop_dance(entry)
        if not dance:
            return "dance"
        dup = self._find_duplicate(entry)
        if dup is not None:
            kind, existing = dup
            if decided:
                pass                  # the user said to add it too
            elif kind == "hard":
                return "dup"
            # soft duplicate (same filename, different file) → let the user decide
            elif self._ask_soft_duplicate(entry, existing) == "replace":
                if self.keep_on_air(existing):
                    return "dup"
                if self._replace_planned_entry(existing, entry):
                    show_toast(self, i18n.t("🔁  Replaced “%s” with “%s”")
                                % (existing.title, entry.title))
                    return ""
                # couldn't locate it (shouldn't happen) → fall through to a normal add
            else:
                return "dup"
        self._ensure_dynamic_dance(dance)
        # Extra tracks of a multi-drop: fill an existing empty slot of this dance
        # anywhere in the deck first (never create a heat while a slot is free).
        if prefer_existing and self._fill_existing_empty_slot(dance, entry):
            return ""
        # Exact-slot drop: an EMPTY same-dance slot right under the cursor takes
        # the track 1:1 (h_idx stays valid even if a new dance column was added
        # earlier in this batch; d_idx is recomputed, the meta one may be stale).
        if not prefer_existing:
            m = self.row_meta[target_row] if 0 <= target_row < len(self.row_meta) else None
            if (m and not m.theme and not m.backup
                    and m.dance == dance
                    and m.round_name in (self.playlist or {})):
                heats = self._dyn_playlist()[m.round_name]
                d_idx = self.dynamic_dances.index(dance)
                if m.h_idx < len(heats):
                    heat = heats[m.h_idx]
                    if d_idx < len(heat) and heat[d_idx] is None:
                        heat[d_idx] = entry
                        return ""
        tgt = self._round_of_row(target_row)
        if tgt is not None and tgt in (self.playlist or {}):
            self._dynamic_extend_round(tgt, dance, entry)
        else:
            self._dynamic_autofill(dance, entry)
        return ""

    def _dynamic_replace_slot(self, target_row: int, entry: MusicEntry) -> bool:
        """Ctrl + drop onto a FILLED dynamic slot: overwrite the song there with
        `entry`, keeping the slot's dance column. Returns True if the slot was
        replaced, False if the user cancelled a dance mismatch, the track would
        duplicate another slot, or `target_row` isn't a filled main slot."""
        if not (0 <= target_row < len(self.row_meta)):
            return False
        m = self.row_meta[target_row]
        if (not m or m.theme or m.backup
                or m.entry is None
                or m.round_name not in (self.playlist or {})):
            return False
        slot_dance = m.dance
        if not slot_dance or slot_dance not in self.dynamic_dances:
            return False
        old = m.entry
        if (getattr(entry, "path", None) and getattr(old, "path", None)
                and self._same_path(str(entry.path), str(old.path))):
            return False   # the same track already sits here — nothing to replace
        # Dance-mismatch guard, mirroring the static-deck replace.
        drop_dance = self._drop_dance(entry)
        if drop_dance and drop_dance != slot_dance:
            a = dance_name(drop_dance, drop_dance)
            b = dance_name(slot_dance, slot_dance)
            ans = ask.confirm(self, "Different dance",
                i18n.t("“%s” looks like a %s track, but this slot is %s.\n\nReplace anyway?")
                % (entry.title, a, b), default=False)
            if not ans:
                return False
        # Block a duplicate that lives in ANOTHER slot; the one being overwritten is fine.
        dup = self._find_duplicate(entry)
        if dup is not None and dup[1] is not old:
            show_toast(self, i18n.t("⚠  “%s” is already in this playlist — not replaced")
                        % entry.title, error=True)
            return False
        if self.keep_on_air(old):
            return False
        heats = self._dyn_playlist()[m.round_name]
        d_idx = self.dynamic_dances.index(slot_dance)
        if not (m.h_idx < len(heats)):
            return False
        heat = heats[m.h_idx]
        if d_idx >= len(heat):
            return False
        heat[d_idx] = entry
        return True

    def _fill_existing_empty_slot(self, dance: str, entry: MusicEntry) -> bool:
        """Drop `entry` into the first EXISTING empty slot of `dance`, scanning the
        rounds in progression order then heats top-to-bottom. Never adds a heat;
        returns True only when a free slot took the track."""
        if not self.playlist or dance not in self.dynamic_dances:
            return False
        d_idx = self.dynamic_dances.index(dance)
        for rname, _cap in self._dynamic_specs():
            skip = self.round_skip_dances.get(rname)
            if skip and dance in skip:
                continue
            heats = self.playlist.get(rname)
            if not heats:
                continue
            for h in heats:
                if d_idx < len(h) and h[d_idx] is None:
                    h[d_idx] = entry
                    return True
        return False

    def _dynamic_extend_round(self, rname: str, dance: str, entry: MusicEntry):
        """Targeted drop into round `rname`: fill the round's first EMPTY slot for
        this dance; only when none is left does a fresh heat get added (empty slots
        for every other dance). The full final round stacks extras as backups."""
        # Dropping this dance back in un-hides it if it had been removed from the round.
        skip = self.round_skip_dances.get(rname)
        if skip:
            skip.discard(dance)
        d_idx = self.dynamic_dances.index(dance)
        heats = (self.playlist or {}).get(rname)
        if heats is None:
            self._dyn_playlist()[rname] = [self._new_heat()]
            self._dyn_playlist()[rname][0][d_idx] = entry
            return
        for h in heats:
            if d_idx < len(h) and h[d_idx] is None:
                h[d_idx] = entry
                return
        order = [n for n, _ in self._dynamic_specs()]
        places = dict(zip(order, self._places_in_competition(order), strict=True))
        place = places.get(rname)
        if place is not None and place.position == place.n_rounds - 1:
            self._add_backup(rname, len(heats) - 1, d_idx, entry)
            return
        heats.append(self._new_heat())
        heats[-1][d_idx] = entry

    def _dynamic_autofill(self, dance: str, entry: MusicEntry):
        """Place a track into the first round with free capacity for its dance; spill
        into the next round when full. The final round stacks extras as backups.
        A round that hides the dance is passed over; when every round hides it,
        the first round shows it again, as a targeted drop would."""
        d_idx = self.dynamic_dances.index(dance)
        specs = [(rname, cap) for rname, cap in self._dynamic_specs()
                 if dance not in self.round_skip_dances.get(rname, ())]
        if not specs:
            specs = self._dynamic_specs()[:1]
            self.round_skip_dances.get(specs[0][0], set()).discard(dance)
        final_i = len(specs) - 1
        for i, (rname, cap) in enumerate(specs):
            is_final = (i == final_i)
            heats = (self.playlist or {}).get(rname)
            if heats is None:
                self._dyn_playlist()[rname] = [self._new_heat()]
                self._dyn_playlist()[rname][0][d_idx] = entry
                return
            filled = sum(1 for h in heats if d_idx < len(h) and h[d_idx] is not None)
            if not is_final and filled >= cap:
                continue
            for h in heats:
                if d_idx < len(h) and h[d_idx] is None:
                    h[d_idx] = entry
                    return
            if is_final:
                self._add_backup(rname, len(heats) - 1, d_idx, entry)
                return
            heats.append(self._new_heat())
            heats[-1][d_idx] = entry
            return
        # Every round full → stack onto the final round as a backup.
        rname = specs[final_i][0]
        heats = self._dyn_playlist().setdefault(rname, [self._new_heat()])
        self._add_backup(rname, len(heats) - 1, d_idx, entry)

    def _add_backup(self, rname: str, h_idx: int, d_idx: int, entry: MusicEntry):
        self.dynamic_backups.setdefault((rname, h_idx, d_idx), []).append(entry)


    def _dance_style(self, dance: str | None) -> str | None:
        """Competition style ('Standard'/'Latin'/'Others') a dance code belongs to,
        or None if unknown. Built from planner.DEFAULT_DANCES (S-class = full set)."""
        if not dance:
            return None
        for st in ("Standard", "Latin", "Others"):
            if dance in planner.models.DEFAULT_DANCES.get(st, {}).get("S", ()):
                return st
        return None

    def _confirm_cross_style(self, entries: list[MusicEntry]) -> bool:
        """Dropping track(s) whose dance belongs to a different competition style than
        this deck (e.g. a Standard dance onto a Latin list) confirms once before
        placing. Returns True to proceed, False to cancel the whole drop. Only guards
        Standard ⇄ Latin decks; an 'Others' deck mixes social dances freely."""
        deck_style = self._style
        if deck_style not in ("Standard", "Latin"):
            return True
        foreign: dict[str, int] = {}
        for ent in entries:
            dance = self._drop_dance(ent)
            st = self._dance_style(dance)
            if st and st != deck_style:
                foreign[st] = foreign.get(st, 0) + 1
        if not foreign:
            return True
        other = " / ".join(sorted(foreign))
        n = sum(foreign.values())
        ans = ask.confirm(self, "Different style",
            i18n.t("%d dropped track(s) look like %s dances, but this is a "
                   "%s list.\n\nAdd them anyway?") % (n, other, deck_style), default=False)
        return ans

    def _dynamic_drop(self, e, target_row: int, replace: bool = False):
        """Resolve and place every dropped track, then re-render the grid once.

        `replace` (Ctrl held): the FIRST track overwrites the song in the OCCUPIED
        slot under the cursor instead of filling the next free slot / adding a heat;
        any extra tracks of a multi-drop fall back to the normal top-up behaviour.

        True when the source of the drag keeps what it has: the drop was one
        title the deck holds and the user was asked (`_dynamic_held_drop`), so
        it only rearranged this deck; or the user cancelled a question, so
        nothing of the drop is wanted here."""
        if self.suggester is None:
            self.host.ensure_deck_ready()
        entries = self._collect_drop_entries(e)
        if not entries:
            show_toast(self, "Couldn't read the dropped track(s).", error=True)
            return
        # The dropped entries are the source list's (and the library's) own
        # objects: a dance read off the file name goes onto a copy for this deck.
        entries = [dataclasses.replace(en, dance=dance)
                   if not en.dance and (dance := self._drop_dance(en)) else en
                   for en in entries]
        if not self._confirm_cross_style(entries):
            return True
        if not self.dynamic:
            self._enter_dynamic_from_drop()
            # An empty/cleared deck adopts the style of its first drop, so the
            # cross-style guard re-arms for any later foreign-style tracks.
            if not self._style:
                styles = [self._dance_style(self._drop_dance(en))
                          for en in entries]
                styles = [s for s in styles if s]
                if styles:
                    self._style = max(set(styles), key=styles.count)
        if self.playlist is None:
            self.playlist = {}
        if len(entries) == 1 and self._dynamic_held_drop(entries[0], target_row):
            return True
        # Ctrl + drop on a filled slot: the first track REPLACES the song there.
        m0 = self.row_meta[target_row] if 0 <= target_row < len(self.row_meta) else None
        replace_first = (replace and m0 and not m0.theme
                         and not m0.backup and m0.entry is not None)
        placed = replaced = 0
        skipped: dict[str, list] = {}   # why it stayed out → the tracks
        landed = []   # the entry objects that actually went into the grid
        # Titles the deck holds already (same audio, name, title or recording):
        # asked once, before anything is placed — Replace / Add too / Skip.
        planned = list(self.iter_planned_entries())
        if planned:   # an empty deck holds nothing to be a twin of
            later = self._prime_chroma(list(entries) + planned)
            if later:
                self._check_recordings_later(entries, later)
        chosen = self._ask_deck_duplicates(entries, bool(replace_first))
        if chosen is None:
            return True
        entries = [en for en in entries if chosen.get(id(en), ("",))[0] != SKIP]
        if not entries:
            return
        for i, ent in enumerate(entries):
            if i == 0 and replace_first:
                # A cancelled dance-mismatch / blocked duplicate just drops the track;
                # it must NOT silently add a heat instead of the asked-for replace.
                if self._dynamic_replace_slot(target_row, ent):
                    placed += 1
                    replaced += 1
                    landed.append(ent)
                continue
            # Only the first track is aimed at the cursor slot; the rest top up the
            # deck's existing empty slots of their dance before any heat is added.
            answer, held = chosen.get(id(ent), ("", None))
            if answer == REPLACE and self.keep_on_air(held):
                skipped.setdefault("dup", []).append(ent)
                continue
            if answer == REPLACE and self._replace_planned_entry(held, ent):
                placed += 1
                replaced += 1
                landed.append(ent)
                continue
            why = self._dynamic_place_one(ent, target_row, prefer_existing=(i > 0),
                                          decided=answer in (ADD, REPLACE))
            if why:
                skipped.setdefault(why, []).append(ent)
            else:
                placed += 1
                landed.append(ent)
        if placed:
            self._rebuild_dynamic()
            self.notify_changed()
            # Instant Check-Music on the landed rows (resolved AFTER the rebuild
            # re-created the grid) — play length / takt issues mark the rows red.
            rows = [r for r, m in enumerate(self.row_meta)
                    if m and any(m.entry is en for en in landed)]
            if rows:
                QTimer.singleShot(0, self, lambda: self._probe_then_mark(rows))
            if replaced and placed == replaced:
                msg = i18n.t("🔁  Replaced %d track(s)") % replaced
            elif replaced:
                msg = (i18n.t("🔁  Replaced %d, ➕ added %d track(s)")
                       % (replaced, placed - replaced))
            else:
                msg = i18n.t("➕  Added %d track(s)") % placed
            if skipped:
                msg += i18n.t("  (%s — skipped)") % self._skipped_tail(skipped)
            show_toast(self, msg)
        elif skipped:
            show_toast(self, self._nothing_added(skipped))


    def _dynamic_held_drop(self, entry: MusicEntry, row: int) -> bool:
        """One title dropped on a FILLED slot of a deck that holds its audio in
        another slot: ask (`_settle_held_slot`). False when that isn't the case."""
        m = self.row_meta[row] if 0 <= row < len(self.row_meta) else None
        dup = self._find_duplicate(entry)
        if (m is None or m.entry is None or not self._swappable(m)
                or dup is None or dup[0] != "hard"):
            return False
        held_row = self._held_row(entry, row)
        if held_row is None:
            return False
        self._settle_held_slot(held_row, row)
        return True

    @staticmethod
    def _skipped_tail(skipped: dict) -> str:
        """"2 already planned, 1 with no dance" — what a drop left behind."""
        parts = []
        if skipped.get("dup"):
            parts.append(i18n.t("%d already planned") % len(skipped["dup"]))
        if skipped.get("dance"):
            parts.append(i18n.t("%d with no dance") % len(skipped["dance"]))
        return ", ".join(parts)

    def _nothing_added(self, skipped: dict) -> str:
        """Why a drop placed nothing. A single track is worth naming — "already
        planned" over a track that is nowhere in the list is the kind of answer
        that sends somebody looking for it."""
        dups, no_dance = skipped.get("dup", []), skipped.get("dance", [])
        if len(dups) + len(no_dance) == 1:
            if no_dance:
                return (i18n.t("⚠  Couldn't tell what dance “%s” is — nothing added")
                        % no_dance[0].title)
            return (i18n.t("⚠  “%s” is already in this playlist — nothing added")
                    % dups[0].title)
        return i18n.t("Nothing added — %s") % self._skipped_tail(skipped)

    def carry_over(self, rounds: list[RoundConfig]) -> DeckCarry:
        """The per-deck state `load()` resets unless it is handed back: pins, marks,
        hidden dances, the stacked day-plan context, the per-round history pools
        and the .m3u the deck came from.
        Every in-place re-render (view toggle, column reorder, dynamic rebuild) passes
        this, or the autosave stores the emptied state."""
        pools = ([self.round_pools_by_name.get(rc.name, []) for rc in rounds]
                 if self.round_pools_by_name else None)
        return DeckCarry(
            round_pools=pools,
            round_skip_dances=self.round_skip_dances or None,
            round_ctx=self.round_ctx or None,
            marked=set(self.marked_paths),
            pinned=set(self.pinned_paths),
            m3u_path=self.m3u_path,
        )

    def current_grid(self) -> HeatGrid:
        """The heat grid as it stands: mode, capacity and the stacked backups, for
        an in-place re-render. A static deck keeps its grid too, or `load()`
        empties the backups."""
        return HeatGrid(self.dynamic, list(self.dynamic_capacity),
                        dict(self.dynamic_backups))

    def _rebuild_dynamic(self):
        """Re-render the dynamic grid from the working `_playlist` + backups.
        Keeps the current scroll offset so edits don't jump the view to the top."""
        scroll = self.verticalScrollBar().value()
        rounds = self._dynamic_round_configs()
        if self._edit_deck_in_place(rounds):
            self._restore_scroll(scroll)
            return
        self.load(
            self.playlist or {}, list(self.dynamic_dances),
            rounds, self.dance_class,
            play_cb=self.play_cb, suggester=self.suggester,
            use_timbre=self.use_timbre, style=self._style,
            carry=self.carry_over(rounds),
            grid=HeatGrid(True, list(self.dynamic_capacity), dict(self.dynamic_backups)),
        )
        self._restore_scroll(scroll)

    def _edit_deck_in_place(self, rounds: list[RoundConfig]) -> bool:
        """Show an edit of the grid by touching only the rows it changed: the
        others stay as they are drawn, and move. False when the deck needs a
        `load()`: other rows than the grid's, another dance order, or a folded
        header, which a load folds out again."""
        if (self.flat_mode or self.warmup or self.player_list or self.collapsed
                or self.loaded_dances != self.dynamic_dances
                or len(self.row_meta) != self.rowCount()
                or any(m is not None and m.theme for m in self.row_meta)):
            return False
        self.round_pools_by_name = ({rc.name: self.round_pools_by_name.get(rc.name, [])
                                     for rc in rounds} if self.round_pools_by_name else {})
        self.loaded_rounds = [dataclasses.replace(rc) for rc in rounds]
        lines = self.deck_lines(rounds)
        # A slot and a header stand once in a grid, and in the same order after an
        # edit, so the rows to keep are those found on both sides.
        old_rows = [self._line_key(row) for row in range(self.rowCount())]
        new_rows = [(ln.slot(), ln.backup_n) if isinstance(ln, Row)
                    else (ln.round_name, ln.dance) for ln in lines]
        stays, kept = set(new_rows), set(old_rows)
        if [k for k in old_rows if k in stays] != [k for k in new_rows if k in kept]:
            return False                      # the rounds changed places
        self.selectionModel().clear()         # as a load leaves it
        self._clear_find_marks()              # saved by row number, like the grey
        self._ungrey_played_rows()
        with self._rebuilding_rows() as playing:
            drawn = {key: (meta, self.hdr_text_col.get(row, 0)) for row, (key, meta) in
                     enumerate(zip(old_rows, self.row_meta, strict=True))}
            for start, count in reversed(_runs(k not in stays for k in old_rows)):
                self.model().removeRows(start, count)
            for start, count in _runs(k not in kept for k in new_rows):
                self.model().insertRows(start, count)
            self.row_meta = RunningOrder()
            self._reset_collapse_state()
            for row, (key, line) in enumerate(zip(new_rows, lines, strict=True)):
                self.place_line(row, line)
                if key not in drawn:
                    self.draw_line(row, line)
                elif isinstance(line, Row):
                    self._keep_song_row(row, line, drawn[key][0])
                else:
                    self.hdr_text_col[row] = drawn[key][1]
                    self._set_header_text(row)
        self.deck_drawn(playing)
        return True

    def _line_key(self, row: int) -> tuple:
        """What the grid row `row` is, for finding it again after an edit."""
        meta = self.row_meta.at(row)
        if meta is not None:
            return meta.slot(), meta.backup_n
        return self.row_round_name.get(row), self.dance_hdr_dance.get(row, "")

    def _keep_song_row(self, row: int, line: Row, before: Row) -> None:
        """Leave a row drawn from `before` alone if `line` looks the same."""
        if (before.drawn is None or before.drawn[0] is not line.entry
                or before.drawn[1] != self.row_look(row, line)):
            self.draw_line(row, line)
            return
        line.drawn = before.drawn
        self._set_play_glyph(row, False)      # the marker is put back where it belongs

    def _reselect_song(self, path: str) -> bool:
        """Put the selection back on `path` after a re-render renumbered the rows.

        False when there was no selected song, or it is not in the list any more —
        then the caller falls back to restoring the old scroll position."""
        if not path:
            return False
        for row, r in self.row_meta.numbered():
            if r.path_str == path:
                self._focus_row(row, focus=False)
                return True
        return False

    def set_grouping(self, state: int):
        """Header view of this table, re-rendered in place: 0 = all headers,
        1 = 🗜 compact (no per-dance headers), 2 = 🚫 no grouping (no round /
        ─── section headers either), 3 = 🔢 numbers (no grouping plus the Nb.
        column). Flat lists have no headers to drop."""
        compact = state >= 1
        nogroup = state >= 2
        self.set_numbered(state >= 3)
        if compact == self.compact and nogroup == self.nogroup:
            return
        self.compact = compact
        self.nogroup = nogroup
        # Dropping or restoring header rows renumbers everything under them, so the
        # selected row number would end up on whatever slid into its place. Follow
        # the song instead of the row number.
        cur = self.row_meta.at(self.currentRow())
        keep = cur.path_str if cur is not None else ""
        if self.warmup:
            self.reload_warmup()   # its ─── headers are cut during load_warmup
            self._reselect_song(keep)
            return
        if self.flat_mode or self.playlist is None:
            return   # nothing with headers to re-render
        scroll = self.verticalScrollBar().value()
        if self.dynamic:
            self._rebuild_dynamic()
        else:
            rounds = list(self.loaded_rounds)
            self.load(self.playlist, list(self.loaded_dances), rounds,
                      self.dance_class, play_cb=self.play_cb,
                      suggester=self.suggester, use_timbre=self.use_timbre,
                      style=self._style, carry=self.carry_over(rounds),
                      grid=self.current_grid())
        if self._reselect_song(keep):
            return   # _focus_row scrolled the song into view already
        self._restore_scroll(scroll)

