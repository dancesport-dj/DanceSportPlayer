"""The heats, rounds and backups of a dynamic (tournament) deck: added,
removed, reordered and kept in step with the round list."""

from collections import Counter
from typing import TYPE_CHECKING, NamedTuple

from PySide6.QtWidgets import (
    QAbstractItemView,
)

from gui.table.table_dupes import TableDupesMixin
from planner import i18n
from planner.models import (
    DAY_COMP_SEP,
    MusicEntry,
    round_names,
)
from planner.terms import dance_name
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object


class RoundPlace(NamedTuple):
    """The place of a round within its competition, counted from 0."""
    label: str   # "" on a deck that stacks no competitions
    position: int
    n_rounds: int

    def round_name(self) -> str:
        name = round_names(self.n_rounds)[self.position]
        return f"{self.label}{DAY_COMP_SEP}{name}" if self.label else name


class DynamicRoundsMixin(TableDupesMixin):
    """The heats, rounds and backups of a dynamic deck, edited."""

    def _remove_dynamic_heat(self, row: int):
        """Remove a whole heat (one grid row across every dance) in dynamic mode.
        Empties the round if it was the last heat; backups re-key to follow."""
        if not self.dynamic or not (0 <= row < len(self.row_meta)):
            return
        meta = self.row_meta[row]
        if not meta or meta.backup:
            return
        rname = meta.round_name
        h_idx = meta.h_idx
        heats = (self.playlist or {}).get(rname)
        if heats is None or not (0 <= h_idx < len(heats)):
            return
        question = i18n.t("Remove this whole heat (all dances) from %s?") % rname
        backups = sum(len(entries) for (r, hi, _di), entries in self.dynamic_backups.items()
                      if (r, hi) == (rname, h_idx))
        if backups and len(heats) > 1:   # after the last heat they become the heats
            question += "\n\n" + i18n.t("Its backup titles (%d) go with it.") % backups
        if not self.confirm_delete("Remove heat", question):
            return
        # The playing title may move up and stay: the desk stops it on `loaded`,
        # only when it is gone from the deck.
        moved = self._move_up_from_heat(heats, h_idx)
        del heats[h_idx]
        if moved:
            show_toast(self, i18n.t("⬆  %d song(s) moved up into empty slots") % moved)
        if heats:
            # Round keeps other heats → just re-key its backups around the gap.
            self._reindex_backups_for_heat(rname, h_idx)
        elif not self._promote_backups_to_heats(rname):
            # Last heat gone and no backups to take its place → drop the round, then
            # re-progress the remaining round names (Vorrunde, Zwischenrunde…, Finale).
            self._pop_round(rname)
            self._resync_dynamic_rounds()
        self._rebuild_after_removal()

    def _rebuild_after_removal(self):
        """Re-render without the removed rows. The desk plays on while the deck
        holds the playing file anywhere, so the marker goes to a place it has
        left; of several the last, as the ids are handed back from the first on."""
        playing = self.row_meta.at(self.current_play_row)
        self._rebuild_dynamic()
        if playing is None or self.current_play_row >= 0:
            return
        left = [r for r, m in self.row_meta.numbered() if m.path_str == playing.path_str]
        if left:
            self.current_play_row = left[-1]
            self.sync_play_glyph()

    @staticmethod
    def _move_up_from_heat(heats: list, h_idx: int) -> int:
        """Before heat `h_idx` goes: move each of its titles into the first empty
        slot of the same dance in another heat of the round, so shrinking a round
        only drops titles that have no room left. Returns how many moved."""
        moved = 0
        for d_idx, entry in enumerate(heats[h_idx]):
            if entry is None:
                continue
            for i, h in enumerate(heats):
                if i != h_idx and d_idx < len(h) and h[d_idx] is None:
                    h[d_idx] = entry
                    moved += 1
                    break
        return moved

    def _add_dynamic_heat(self, row: int):
        """Append one empty heat (a blank slot for every dance) to the round the
        clicked row belongs to — the counterpart of _remove_dynamic_heat, so a
        loaded playlist can grow heat by heat. Works from a heat, a backup, OR a
        round/dance header row (round resolved via _round_of_row)."""
        if not self.dynamic:
            return
        rname = self._round_of_row(row)
        heats = (self.playlist or {}).get(rname)
        if heats is None:
            return
        heats.append(self._new_heat())
        self._rebuild_dynamic()

    def _remove_dynamic_round(self, row: int):
        """Remove an ENTIRE round (all its heats and stacked backups) in dynamic
        mode — the largest-scope shrink. The remaining rounds are renamed back to
        the standard progression (Vorrunde, Zwischenrunde…, Finale)."""
        if not self.dynamic:
            return
        rname = self._round_of_row(row)
        if rname is None or rname not in (self.playlist or {}):
            return
        n_heats = len(self._dyn_playlist()[rname])
        if not self.confirm_delete(
                "Remove round",
                i18n.t("Remove the entire round “%s” and all %d of its heats?") % (rname, n_heats)):
            return
        if self.current_play_row == row and self.play_cb:
            self.play_cb(None)
            self.current_play_row = -1
        self._pop_round(rname)
        self._resync_dynamic_rounds()
        self._rebuild_after_removal()

    def _pop_round(self, rname: str):
        """Take one round out of the grid and out of every table kept per
        round: its capacity (by position, so the rounds after it keep their
        own sizes), its stacked backups, skipped dances, context, candidate
        pool and strategy. _resync_dynamic_rounds then renames the survivors,
        and nothing of the gone round is left to land on a renamed one."""
        grid = self._dyn_playlist()
        pos = list(grid).index(rname)
        grid.pop(rname)
        caps = list(self.dynamic_capacity)
        if pos < len(caps):
            caps.pop(pos)
        self.dynamic_capacity = caps
        self.dynamic_backups = {k: v for k, v in self.dynamic_backups.items()
                                if k[0] != rname}
        for per_round in (self.round_skip_dances, self.round_ctx,
                          self.round_pools_by_name):
            per_round.pop(rname, None)
        self.loaded_rounds = [rc for rc in self.loaded_rounds if rc.name != rname]

    def _remove_dance_from_round(self, round_name: str, dance: str):
        """Remove ONE dance from a SINGLE round (e.g. Quickstep out of the Vorrunde):
        empty all of that dance's slots in this round, drop its stacked backups here,
        and hide its row for this round only — the heats and every other dance stay.
        Other rounds keep the dance. Dragging the dance back into the round restores it."""
        if not self.dynamic or self.playlist is None:
            return
        heats = self.playlist.get(round_name)
        if heats is None or dance not in self.dynamic_dances:
            return
        d_idx = self.dynamic_dances.index(dance)
        dn = dance_name(dance, dance)
        n = sum(1 for h in heats if d_idx < len(h) and h[d_idx] is not None)
        msg = (i18n.t("Remove %s from %s?\n%d song(s) in this round will be cleared.")
               % (dn, round_name, n)
               if n else i18n.t("Hide the empty %s from %s?") % (dn, round_name))
        if not self.confirm_delete("Remove dance", msg):
            return
        # Stop playback if the playing row is one of the slots about to be cleared.
        cpr = self.current_play_row
        if 0 <= cpr < len(self.row_meta) and self.play_cb:
            cm = self.row_meta[cpr]
            if cm and cm.round_name == round_name and cm.dance == dance:
                self.play_cb(None)
                self.current_play_row = -1
        for h in heats:
            if d_idx < len(h):
                h[d_idx] = None
        self.dynamic_backups = {k: v for k, v in self.dynamic_backups.items()
                                 if not (k[0] == round_name and k[2] == d_idx)}
        self.round_skip_dances.setdefault(round_name, set()).add(dance)
        self._rebuild_dynamic()

    def _remove_dance_everywhere(self, dance: str):
        """Remove ONE dance from EVERY round and heat: empty all its slots, drop its
        backups, and hide its row in all rounds. The heats and other dances stay.
        Dragging the dance back into a round restores it for that round."""
        if not self.dynamic or self.playlist is None:
            return
        if dance not in self.dynamic_dances:
            return
        d_idx = self.dynamic_dances.index(dance)
        dn = dance_name(dance, dance)
        n = sum(1 for heats in self.playlist.values()
                for h in heats if d_idx < len(h) and h[d_idx] is not None)
        msg = (i18n.t("Remove %s from all rounds and heats?\n"
                      "%d song(s) across the playlist will be cleared.") % (dn, n)
               if n else i18n.t("Hide the empty %s from all rounds?") % dn)
        if not self.confirm_delete("Remove dance", msg):
            return
        # Stop playback if the playing row is a slot of this dance.
        cpr = self.current_play_row
        if 0 <= cpr < len(self.row_meta) and self.play_cb:
            cm = self.row_meta[cpr]
            if cm and cm.dance == dance:
                self.play_cb(None)
                self.current_play_row = -1
        for round_name, heats in self.playlist.items():
            for h in heats:
                if d_idx < len(h):
                    h[d_idx] = None
            self.round_skip_dances.setdefault(round_name, set()).add(dance)
        self.dynamic_backups = {k: v for k, v in self.dynamic_backups.items()
                                 if k[2] != d_idx}
        self._rebuild_dynamic()

    def _reindex_backups_for_heat(self, rname: str, removed: int):
        """After deleting heat `removed` from round `rname`, drop that heat's backups
        and shift the backups of later heats down by one."""
        rekeyed: dict[tuple[str, int, int], list[MusicEntry]] = {}
        for (r, hi, di), entries in self.dynamic_backups.items():
            if r != rname:
                rekeyed[(r, hi, di)] = entries
            elif hi == removed:
                continue
            else:
                rekeyed[(r, hi - 1 if hi > removed else hi, di)] = entries
        self.dynamic_backups = rekeyed

    def _promote_backups_to_heats(self, rname: str) -> bool:
        """Rebuild an emptied final round's heats from its stacked backups (each
        dance's backups become successive heats). Returns False if there were none."""
        per_dance: dict[int, list[MusicEntry]] = {}
        for (r, _hi, di), entries in list(self.dynamic_backups.items()):
            if r == rname:
                per_dance.setdefault(di, []).extend(entries)
                self.dynamic_backups.pop((r, _hi, di), None)
        if not per_dance:
            return False
        n_heats = max(len(v) for v in per_dance.values())
        heats = [self._new_heat() for _ in range(n_heats)]
        for di, entries in per_dance.items():
            for j, ent in enumerate(entries):
                heats[j][di] = ent
        self._dyn_playlist()[rname] = heats
        return True

    def _discard_backup_entry(self, meta) -> bool:
        """Drop the single backup entry described by a '↳ backup N' row's `meta` from
        the `_dynamic_backups` overlay (matched by identity, else by path). Returns True
        if it was found and removed. Does NOT re-render — callers do that once."""
        key = (meta.round_name, meta.h_idx, meta.d_idx)
        entry = meta.entry
        lst = self.dynamic_backups.get(key)
        if not lst:
            return False
        for i, e in enumerate(lst):
            if e is entry or (e is not None and entry is not None
                              and str(e.path) == str(entry.path)):
                del lst[i]
                break
        else:
            return False
        if not lst:
            self.dynamic_backups.pop(key, None)
        return True

    def _remove_dynamic_backup(self, row: int):
        """Remove a single stacked backup (final-round '↳ backup N' row)."""
        if not self.dynamic or not (0 <= row < len(self.row_meta)):
            return
        meta = self.row_meta[row]
        if not meta or not meta.backup:
            return
        if not self.confirm_delete("Remove backup", "Remove this backup song?"):
            return
        if self.current_play_row == row and self.play_cb:
            self.play_cb(None)
            self.current_play_row = -1
        if self._discard_backup_entry(meta):
            self._rebuild_dynamic()

    def _remove_empty_dynamic_slot(self, row: int):
        """Clear a single empty (no-song) heat slot from the context menu. If a backup is
        stacked under it, that backup steps up to fill the slot — the whole point of a
        stand-in; otherwise the dance's empty slot is dropped from this round."""
        if not self.dynamic or not (0 <= row < len(self.row_meta)):
            return
        meta = self.row_meta[row]
        if not meta or meta.backup or meta.entry is not None:
            return
        rname = meta.round_name
        dance = meta.dance
        if rname is None or self.playlist is None:
            return
        key = (rname, meta.h_idx, meta.d_idx)
        backups = self.dynamic_backups.get(key)
        if backups:
            self.playlist[rname][meta.h_idx][meta.d_idx] = backups.pop(0)
            if not backups:
                self.dynamic_backups.pop(key, None)
            self._rebuild_dynamic()
            show_toast(self, "⬆  Backup moved up into the empty slot")
            return
        if dance:
            self._remove_dance_from_round(rname, dance)

    def _append_dynamic_round(self) -> str:
        """Manually add one empty round to the dynamic deck (it becomes the new last
        round). All rounds are then re-named to the standard dancesport progression
        for the new count (Vorrunde, Zwischenrunde…, Halbfinale, Finale) — so adding
        rounds never produces 'Finale (2)'. Returns the new round's name."""
        return self._insert_dynamic_round(None)

    def _insert_dynamic_round(self, after_row: int | None) -> str:
        """Add one empty round to the dynamic deck. If `after_row` points at a round,
        the new round is inserted directly AFTER that round; otherwise it is appended
        last. Either way every round is then re-named positionally to the standard
        progression (Vorrunde, Zwischenrunde…, Halbfinale, Finale) — so inserting from
        the Vorrunde grows the front, and inserting from the Finale pushes the old
        final down to Halbfinale and makes the new round the Finale. Returns the new
        round's name."""
        if not self.dynamic:
            return ""
        if self.playlist is None:
            self.playlist = {}
        new_key = f"__new_{len(self.playlist)}"
        after_name = (self._round_of_row(after_row)
                      if after_row is not None else None)
        if after_name is not None and after_name in self.playlist:
            pos = list(self.playlist.keys()).index(after_name) + 1
        else:
            pos = len(self.playlist)
        # A manually-added round always starts with a single empty heat — the user
        # grows it with "Add a heat to this round" as needed. (The Rounds field only
        # sizes auto-generated rounds; hand-building is fully explicit so e.g. a
        # 1-heat Vorrunde + 1-heat Finale takes just two clicks.)
        default_cap = 1
        rounds = list(self.playlist.keys())
        self._join_competition(new_key, rounds[pos - 1] if pos else "")
        rounds.insert(pos, new_key)
        self.playlist[new_key] = [self._new_heat() for _ in range(default_cap)]
        # In place: the window holds this same dict as the deck's playlist.
        ordered = {k: self.playlist[k] for k in rounds}
        self.playlist.clear()
        self.playlist.update(ordered)
        caps = list(self.dynamic_capacity)
        caps.insert(pos, default_cap)
        self.dynamic_capacity = caps
        self._resync_dynamic_rounds()       # renames new_key → its positional name
        self._rebuild_dynamic()
        keys = list(self.playlist.keys())
        new_name = keys[pos] if 0 <= pos < len(keys) else (keys[-1] if keys else "")
        self._focus_round(new_name)         # move the view/selection to the new round
        return new_name

    def _join_competition(self, new_round: str, neighbour: str):
        """On a stacked day-plan deck a round added after `neighbour` belongs to
        the same competition, and hides the dances that one does not dance."""
        ctx = self.round_ctx.get(neighbour)
        if not ctx:
            return
        hidden = [self.round_skip_dances.get(name, set())
                  for name, other in self.round_ctx.items()
                  if other.get("comp") == ctx.get("comp")]
        self.round_ctx[new_round] = dict(ctx)
        if absent := set.intersection(*hidden):
            self.round_skip_dances[new_round] = absent

    def _places_in_competition(self, rounds: list[str]) -> list[RoundPlace]:
        """Where each of `rounds` stands within its own competition. A deck that
        stacks no competitions (📅 day plan) is one competition without a label."""
        labels = [self.round_ctx.get(name, {}).get("comp") or "" for name in rounds]
        sizes = Counter(labels)
        reached: Counter[str] = Counter()
        places = []
        for label in labels:
            places.append(RoundPlace(label, reached[label], sizes[label]))
            reached[label] += 1
        return places

    def _focus_round(self, name: str):
        """Scroll the new/target round into view and select its header row, so the
        focus follows the round just created instead of staying where it was."""
        rows = [r for r in self.round_hdr_rows
                if self.row_round_name.get(r) == name]
        if not rows:
            # 🚫 No-grouping view: there is no header row — take the round's
            # first song row instead, so the focus still follows the round.
            rows = [r for r, m in enumerate(self.row_meta)
                    if m and m.round_name == name]
        if not rows:
            return
        row = min(rows)
        item = self.item(row, 0)
        if item is not None:
            self.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtCenter)
        self.clearSelection()
        self.setCurrentCell(row, 0)

    def _resync_dynamic_rounds(self):
        """Keep the dynamic structure self-consistent: the capacity pattern tracks the
        round count, and rounds are renamed positionally to the standard progression
        (`ROUND_NAMES[count]`: Vorrunde, Zwischenrunde…, Halbfinale, Finale), each
        stacked competition by itself and under its own label. Heat
        contents and stacked backups follow their round to the new name."""
        rounds = list((self.playlist or {}).keys())
        n = len(rounds)
        # Capacity length tracks the round count (pad with the last value, else trim).
        caps = list(self.dynamic_capacity)
        last = caps[-1] if caps else 1
        if n > len(caps):
            caps += [max(1, last)] * (n - len(caps))
        self.dynamic_capacity = caps[:n]
        if n == 0:
            return
        names = [place.round_name() for place in self._places_in_competition(rounds)]
        if rounds == names:
            return   # already correctly named
        mapping = {old: names[i] for i, old in enumerate(rounds)}
        grid = self._dyn_playlist()
        renamed = {names[i]: grid[old] for i, old in enumerate(rounds)}
        grid.clear()
        grid.update(renamed)
        for rc in self.loaded_rounds:
            rc.name = mapping.get(rc.name, rc.name)
        if self.dynamic_backups:
            self.dynamic_backups = {
                (mapping.get(r, r), h, d): v
                for (r, h, d), v in self.dynamic_backups.items()}
        if self.round_skip_dances:
            self.round_skip_dances = {
                mapping.get(r, r): v for r, v in self.round_skip_dances.items()}
        if self.round_ctx:
            self.round_ctx = {mapping.get(r, r): v for r, v in self.round_ctx.items()}
        if self.round_pools_by_name:
            self.round_pools_by_name = {
                mapping.get(r, r): v for r, v in self.round_pools_by_name.items()}
