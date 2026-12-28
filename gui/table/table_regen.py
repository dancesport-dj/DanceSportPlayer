"""Re-rolling titles in a playlist table: ↺ one song, a whole dance or a
round, the warm-up's and the party list's swaps, and the strategy, pool and
timbre settings a re-roll draws with.

Mixin of PlaylistTable, split off gui/table/playlist_table.py.
"""
import logging
import math
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QDialog

from gui.common import row_stripe
from gui.dialogs.promote_swap_dialog import PromoteSwapDialog
from gui.table.table_dupes import LazyDupIndex
from planner import i18n
from planner.generate.warmup import warmup_promote_candidates, warmup_swap_partner
from planner.models import ALLOW_REPEAT, Strategy
from planner.terms import dance_name
from shared import ask
from shared.columns import COL_TITLE
from shared.widgets import show_toast

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object

log = logging.getLogger("dancesport.gui.playlist_table")


class TableRegenMixin(PlaylistTableHost):
    """Re-rolling a song, a dance or a round, and what a re-roll draws from."""

    # The party list's last ↺ swap: (song index, title now there, titles it had).
    swap_trail = None

    def _effective_anchor(self, round_name: str | None, exclude_rows: set):
        """Audio features to use as the round's timbral anchor for a regen/replace.

        The anchor is normally the round's FIRST song. But when that song is the one
        being re-rolled/replaced (its row is in `exclude_rows`), anchoring on it would
        just match the song we're removing — so fall back to the next song in the round
        (in display order) that still has features. Returns None when timbre is off or
        no surviving song in the round has features."""
        if not round_name or not self.use_timbre:
            return None
        for r, m in self.row_meta.numbered():
            if m.theme or m.round_name != round_name or r in exclude_rows:
                continue
            if m.entry.features is not None:
                return m.entry.features
        return None

    def _round_cls_style(self, round_name: str | None) -> tuple[str, str | None]:
        """Class + style a ↺ re-roll must respect — the round's own competition
        on a stacked 📅 day-plan deck, the deck's otherwise."""
        ctx = self.round_ctx.get(round_name or "") or {}
        return (ctx.get("cls") or self.dance_class,
                ctx.get("style") or self._style)

    def _follow_reroll(self, row: int):
        """The playing row got a new pick. At the desk the music on the floor
        keeps running and the ■ stays. In a planning preview nobody is on the
        floor: the new pick sounds instead, so the ■ never sits on a row whose
        music is another title (it would take a second click to hear it). A
        title that was only cued gives way: ⏯ starts the new pick."""
        if row != self.current_play_row:
            return
        entry = self.row_meta[row].entry
        play_cb = self.play_cb   # None: no preview sounds (_preview_is_sounding)
        if not self._preview_is_sounding() or entry is None or play_cb is None:
            self.sync_play_glyph()
            if self.host.title_cued():
                self.host.cue_slot(row)
            return
        self.sync_play_glyph(True)
        # As a ▶ click does: the window anchors the mini player to this deck,
        # which a load without it hides (main_load._show_preview).
        self.playRequested.emit(self)
        play_cb(entry.path)

    def _preview_is_sounding(self) -> bool:
        """A planning preview whose music runs: a new title on the playing row
        is heard at once. At the desk, or with a title only cued, it is not."""
        return (not self.pauses_on_stop() and not self._player_stopped()
                and bool(self.play_cb))

    def _store_pick(self, meta, new_entry):
        """Put a new title (a re-roll's pick, a drop) where the row's title
        lives and onto the row.
        A '↳ backup N' row carries its slot's round / heat / dance, so writing
        it to the grid would replace the primary title: its title lives in the
        `_dynamic_backups` overlay instead (matched by identity, else by path,
        as _discard_backup_entry does)."""
        old = meta.entry
        self._hand_on_round(meta, new_entry)
        if meta.backup:
            backups = self.dynamic_backups.get(meta.slot()) or []
            for i, e in enumerate(backups):
                if e is old or (e is not None and old is not None
                                and str(e.path) == str(old.path)):
                    backups[i] = new_entry
                    break
        elif self.playlist is not None and meta.round_name is not None:
            self.playlist[meta.round_name][meta.h_idx][meta.d_idx] = new_entry
        meta.entry = new_entry

    def _hand_on_round(self, meta, new_entry):
        """A running order's strips follow the titles' paths: `new_entry` takes
        over the round of the row it is about to be put on."""
        if not (self.player_list and self.player_sections):
            return
        round_name = self.round_at(self.row_meta.row_of(meta.uid))
        if meta.entry is not None:
            old_path = str(meta.entry.path)
            if sum(str(e.path) == old_path for e in self.row_meta.entries()) == 1:
                self.player_sections.pop(old_path, None)
        self.player_sections[str(new_entry.path)] = round_name

    def _regen(self, row: int):
        try:
            if row >= len(self.row_meta) or not self.row_meta[row]:
                return
            meta = self.row_meta[row]
            if meta.warmup and self.party_swap():
                self._swap_from_list_end(row)
                return
            if meta.warmup:
                self._regen_warmup(row)
                return
            if meta.theme:
                return   # theme rows have no round/tier context to regenerate from
            if self.is_row_pinned(row):
                show_toast(self, i18n.t("📌  Pinned — unpin the title to re-roll it"), error=True)
                return
            suggester = self.suggester
            if not suggester or not self.playlist:
                return

            dance = meta.dance
            tier = meta.tier

            # Build exclusion set: every current entry AND any library copy of it
            # (same filename / fingerprint), so a re-roll can't return a duplicate of
            # a song already planned here. This slot's own song is only the
            # fallback when no alternative exists: left in the draw, it came back
            # about once in as many ↺ as the dance has titles.
            planned = self.row_meta.entries()
            exclude = self._exclude_with_dupes(planned)
            current = meta.entry

            r_cls, r_style = self._round_cls_style(meta.round_name)

            def pick():
                return suggester.regenerate(
                    dance, r_cls, tier, exclude,
                    prefer_fresh=meta.prefer_fresh,
                    round_name=meta.round_name,
                    use_timbre=self.use_timbre,
                    strategy=meta.strategy,
                    style=r_style,
                    candidates=self.round_pools_by_name.get(meta.round_name),
                    anchor=self._effective_anchor(meta.round_name, {row}),
                )
            new_entry = pick()
            if not new_entry and current and dance not in ALLOW_REPEAT:
                exclude.discard(str(current.path))
                new_entry = pick()
            if not new_entry:
                ask.inform(self, "Regenerate", "No alternative song found.")
                return

            # Update metadata + live playlist. The cursor stays on the slot, so
            # the evening runs on from here (see _follow_reroll for the music).
            self._store_pick(meta, new_entry)

            # Defer row redraw so it happens after the clicked signal returns.
            # Replacing a cell widget while inside its signal handler can crash.
            bg = row_stripe(meta.h_idx)

            def _after():
                self.fill_song_row(row, meta, bg)
                self._follow_reroll(row)
                # Keep the row selected AND the keyboard focus on the table so the
                # Space / Ctrl+R / Ctrl+N shortcuts keep firing after a re-roll.
                self.setCurrentCell(row, COL_TITLE)
                self.setFocus(Qt.FocusReason.OtherFocusReason)
                self.notify_changed()
                self.host.rerolled()
            QTimer.singleShot(0, self, _after)

        except Exception as exc:
            ask.error(self, "Regenerate Error", str(exc))

    def party_swap(self) -> bool:
        """Does ↺ swap within this list instead of re-rolling from the library?
        True on the ETDS party list: an Eintanzen list without a style (a
        per-class warm-up always has one) that is not a running order."""
        return self.warmup and not self.player_list and not self.warmup_style

    def _swap_from_list_end(self, row: int):
        """↺ on the party list: swap the title on `row` with one of the same
        dance from the end of the list (see warmup_swap_partner)."""
        song_rows = self.row_meta.song_rows()
        if row not in song_rows:
            return
        entries = self.row_meta.entries()
        index = song_rows.index(row)
        had = self._swap_trail_of(index, entries[index])
        k = warmup_swap_partner(entries, index, had=had)
        if k is None:
            dance = self.row_meta[row].dance
            show_toast(self, i18n.t("↺  This is the last %s in the list, nothing to swap with")
                        % dance_name(dance, dance), error=True)
            return
        partner = song_rows[k]
        self.swap_trail = (index, entries[k], [*had, entries[k]])
        # Deferred: the ↺ button that fired this is one of the widgets redrawn.
        QTimer.singleShot(0, self, lambda: self._reroll_by_swap(row, partner))

    def _promote_candidates(self, row: int) -> list[int]:
        """The song rows above `row` holding its dance: what ↺ further up may swap with."""
        song_rows = self.row_meta.song_rows()
        if row not in song_rows:
            return []
        above = warmup_promote_candidates(self.row_meta.entries(), song_rows.index(row))
        return [song_rows[i] for i in above]

    def _swap_from_above(self, row: int):
        """↺ further up (context menu): a window lists the titles of the row's dance
        further up, top first, each with ▶ to hear it; the one taken swaps
        places with the row, which so moves up the list."""
        rows = self._promote_candidates(row)
        if not rows:
            return
        song_rows = self.row_meta.song_rows()
        candidates = [(song_rows.index(r) + 1, self.row_meta[r].entry) for r in rows]
        # The list can change while the window is open: rows are found again.
        asked = self.row_meta[row]
        offered = [self.row_meta[r] for r in rows]
        held = [m.entry for m in (asked, *offered)]
        uids = [m.uid for m in (asked, *offered)]
        dlg = PromoteSwapDialog(asked.entry, candidates, self,
                                play_cb=self.host.preview_cb() or self.play_cb)
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        dlg.deleteLater()
        if not accepted or dlg.chosen is None:
            return
        here, there = (self._row_still_holding(uids[i], held[i])
                       for i in (0, dlg.chosen + 1))
        if here < 0 or there < 0:
            show_toast(self, i18n.t("The list changed meanwhile — nothing done"))
            return
        self._reroll_by_swap(here, there)

    def _row_still_holding(self, uid, entry) -> int:
        """The row of placement `uid` while it holds `entry`, else -1."""
        row = self.row_meta.row_of(uid)
        return row if row >= 0 and self.row_meta[row].entry is entry else -1

    def _swap_trail_of(self, index: int, entry) -> list:
        """The titles the song at `index` held through ↺ in a row, `entry`
        (the one there now) last. A row whose title changed any other way
        starts a fresh trail."""
        if self.swap_trail is not None:
            at, holds, had = self.swap_trail
            if at == index and holds is entry:
                return had
        return [entry]

    def pulse_rows(self, rows) -> None:
        """Pulse the rows blue for about a second, so the eye finds where a swap
        happened. The rows are painted back to normal when it is over."""
        self._end_pulse()
        rows = [r for r in rows if 0 <= r < self.rowCount()]
        if not rows:
            return
        metas = {r: self.row_meta.at(r) for r in rows}
        flash = QColor(21, 101, 192)

        def tick(t):
            strength = 0.55 * (1 - t) * (0.5 + 0.5 * math.cos(4 * math.pi * t))
            for r, m in metas.items():
                base = self._row_base_bg(r, m)
                mix = QColor(
                    round(base.red() + (flash.red() - base.red()) * strength),
                    round(base.green() + (flash.green() - base.green()) * strength),
                    round(base.blue() + (flash.blue() - base.blue()) * strength))
                for c in range(self.columnCount()):
                    it = self.item(r, c)
                    if it is not None:
                        it.setBackground(mix)

        anim = QVariantAnimation(self)
        anim.setDuration(1100)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.valueChanged.connect(tick)
        anim.finished.connect(self._end_pulse)
        self.pulse = (anim, metas)
        anim.start()

    def _end_pulse(self) -> None:
        """Stop a running flash and put its rows right again."""
        cur = getattr(self, "pulse", None)
        self.pulse = None
        if cur is None:
            return
        anim, metas = cur
        anim.stop()
        anim.deleteLater()
        for r, m in metas.items():
            # Rebuilt meanwhile (a re-cut, a reload): the row is not this one any more.
            if r < self.rowCount() and self.row_meta.at(r) is m and m is not None:
                self._refill_row(r, m)

    def _reroll_by_swap(self, row: int, partner: int):
        """↺ trades two titles: another one was asked for in the slot, so a
        pause leading into it plays what stands there now. After a swap or a
        drag by hand the title itself still comes."""
        was, comes = self.row_meta.at(row), self.row_meta.at(partner)
        if was is None or comes is None:
            return   # the list got shorter meanwhile
        asked, taken = was.uid, comes.uid
        self._swap_song_rows(row, partner)
        if self.row_meta.row_of(taken) == row:   # not refused
            self.host.titles_rerolled(asked, taken)

    def _swap_song_rows(self, a: int, b: int):
        """Swap the titles on two song rows in place and redraw just those two.
        At the desk the playing title keeps playing; its marker moves with it.
        In a planning preview the ■ stays on its row and the title swapped in
        sounds, as after a ↺ re-roll (see _follow_reroll). It runs as a
        reorder of the list: two titles of different dances swapped in a warm-up
        list change each row's dance and can move the ─── strips."""
        ma, mb = self.row_meta.at(a), self.row_meta.at(b)
        if ma is None or mb is None or ma.entry is None or mb.entry is None:
            return
        ea, eb = ma.entry, mb.entry
        playing = self.current_play_row
        swapped_in = eb if playing == a else ea if playing == b else None
        if not self._apply_song_reorder(self._swapped_order(a, b), select=[eb]):
            return
        if swapped_in is not None and self._preview_is_sounding():
            self._play_swapped_in(swapped_in)
        self.setFocus(Qt.FocusReason.OtherFocusReason)
        self.pulse_rows([r for r, m in self.row_meta.numbered()
                         if m.entry is ea or m.entry is eb])
        log.info("⇅ Titles swapped\n"
                 "row %d: %s\n"
                 "row %d: %s", a, ea.title, b, eb.title)

    def _play_swapped_in(self, entry) -> None:
        """The ■ goes to the row `entry` now sits on, the playing title's old
        row, and that title sounds."""
        row = next(r for r, m in self.row_meta.numbered() if m.entry is entry)
        self.current_play_row = row
        self._follow_reroll(row)

    def _regen_warmup(self, row: int):
        """Re-roll one warm-up row: pick a fresh timbre-matched, TSO-conform track
        of the same dance for this class (excluding tracks already in the list)."""
        meta = self.row_meta[row]
        if not self.suggester:
            return
        dance = meta.dance or ""
        # Exclude tracks already in THIS list AND any track planned in the open
        # playlist decks, so a re-roll never picks music used elsewhere.
        exclude = self.row_meta.paths()
        try:
            exclude |= self.host.planned_paths()
        except Exception as exc:
            log.debug("♻️ Deck dedup index unavailable — re-roll may reuse a planned track: %s", exc)
        current = meta.entry
        new_entry = self.suggester.regenerate_warmup(
            dance, self.warmup_style, self.warmup_class, exclude,
            anchor_entry=current, relax=self.warmup_relax,
        )
        if not new_entry:
            ask.inform(self, "Regenerate",
                       "No alternative Practice track found.")
            return
        self._store_pick(meta, new_entry)
        # Striped by song, as load_warmup does: a section header has its own row.
        song_idx = self.row_meta.song_rows().index(row)
        bg = row_stripe(song_idx)

        def _after():
            self.fill_song_row(row, meta, bg)
            self._follow_reroll(row)
            self.setCurrentCell(row, COL_TITLE)
            self.setFocus(Qt.FocusReason.OtherFocusReason)
            self.notify_changed()
            self.host.rerolled()
        QTimer.singleShot(0, self, _after)

    def _pick_another(self, meta, exclude: set, anchor, dup_index):
        """A title for one row of a dance or round re-roll: another one than it
        holds, its own only when nothing else is left (as `_regen`)."""
        suggester = self.suggester
        if suggester is None:
            return None
        r_cls, r_style = self._round_cls_style(meta.round_name)

        def pick(held_out: set):
            return suggester.regenerate(
                meta.dance, r_cls, meta.tier, held_out,
                prefer_fresh=meta.prefer_fresh,
                round_name=meta.round_name,
                use_timbre=self.use_timbre,
                strategy=meta.strategy,
                style=r_style,
                candidates=self.round_pools_by_name.get(meta.round_name),
                anchor=anchor,
            )
        if meta.dance in ALLOW_REPEAT:   # only a preference there: no copies to look up
            return pick(exclude | {str(meta.entry.path)} if meta.entry else exclude)
        return (pick(exclude | self._exclude_with_dupes([meta.entry], dup_index))
                or pick(exclude))

    def _regen_dance(self, round_name: str, d_idx: int, dance: str):
        """Re-roll EVERY heat of one dance within one round.

        Same behaviour as the per-song ↺ (honours the round's strategy, BPM,
        class and timbre), but applied to the whole dance segment at once. Other
        dances and other rounds stay untouched; picks stay unique across the
        whole playlist (except ALLOW_REPEAT dances, e.g. PD)."""
        try:
            if not self.suggester or not self.playlist:
                return

            # Rows that hold this dance in this round.
            target_rows = [
                r for r, m in enumerate(self.row_meta)
                if m and not m.theme
                and m.round_name == round_name and m.d_idx == d_idx
                and not self.is_row_pinned(r)   # 📌 stays
            ]
            if not target_rows:
                return

            # Exclude every other current entry across the whole playlist (and any
            # library copy of it), but NOT the ones we're replacing, so other slots
            # stay unique and no duplicate of a planned song can be re-picked.
            replacing = set(target_rows)
            keep = [m.entry for r, m in self.row_meta.numbered()
                    if r not in replacing]
            # The library indexed once for this re-roll, when first needed.
            dup_index = LazyDupIndex(self._library_dup_index)
            exclude = self._exclude_with_dupes(keep, dup_index)

            # Anchor on the first surviving song NOT in this dance segment, so re-rolling
            # the anchor dance (e.g. the first one) matches the rest of the round.
            seg_anchor = self._effective_anchor(round_name, replacing)

            picked_any = False
            for r in target_rows:
                meta = self.row_meta[r]
                new_entry = self._pick_another(meta, exclude, seg_anchor, dup_index)
                if not new_entry:
                    continue
                picked_any = True
                # Keep heats within this dance unique (PD may repeat) — exclude the
                # pick AND its library copies so a later heat can't grab a duplicate.
                if dance not in ALLOW_REPEAT:
                    exclude |= self._exclude_with_dupes([new_entry], dup_index)

                self._store_pick(meta, new_entry)

            if not picked_any:
                ask.inform(self, "Regenerate", "No alternative song found.")
                return

            # Defer redraw so widgets aren't replaced inside the clicked handler.
            def _redraw():
                for r in target_rows:
                    meta = self.row_meta[r]
                    bg = row_stripe(meta.h_idx)
                    self.fill_song_row(r, meta, bg)
                # A playing title keeps playing at the desk; a preview plays
                # the new pick. Either way the row gets its ■ back.
                if self.current_play_row in target_rows:
                    self._follow_reroll(self.current_play_row)
                # Keep keyboard focus on the table so shortcuts keep working.
                self.setFocus(Qt.FocusReason.OtherFocusReason)
                self.notify_changed()
                self.host.rerolled()
            QTimer.singleShot(0, self, _redraw)

        except Exception as exc:
            ask.error(self, "Regenerate Error", str(exc))

    def _regen_round(self, round_name: str):
        """Re-roll EVERY dance / heat of one whole round at once.

        Like the per-dance ↺ but applied to the entire round: each dance is
        re-rolled from its own pool (honouring the round's strategy, BPM, class
        and timbre), picks stay unique across the whole playlist (except
        ALLOW_REPEAT dances, e.g. PD). Other rounds stay untouched."""
        try:
            if not self.suggester or not self.playlist:
                return

            # Group this round's song rows by dance, preserving display order.
            rows_by_dance: dict[int, list[int]] = {}
            for r, m in enumerate(self.row_meta):
                if (m and not m.theme
                        and m.round_name == round_name
                        and not self.is_row_pinned(r)):   # 📌 stays
                    rows_by_dance.setdefault(m.d_idx, []).append(r)
            if not rows_by_dance:
                return

            all_rows = [r for rows in rows_by_dance.values() for r in rows]
            picked_any = False
            # The library indexed once for this re-roll, when first needed.
            dup_index = LazyDupIndex(self._library_dup_index)

            # Re-roll dance by dance. `exclude` is rebuilt per dance so that
            # already-replaced dances (with their new picks) and untouched
            # rounds keep every slot unique.
            for d_idx in sorted(rows_by_dance):
                seg_rows = rows_by_dance[d_idx]
                dance = self.row_meta[seg_rows[0]].dance

                replacing = set(seg_rows)
                keep = [m.entry for r, m in self.row_meta.numbered()
                        if r not in replacing]
                exclude = self._exclude_with_dupes(keep, dup_index)

                seg_anchor = self._effective_anchor(round_name, replacing)

                for r in seg_rows:
                    meta = self.row_meta[r]
                    new_entry = self._pick_another(meta, exclude, seg_anchor, dup_index)
                    if not new_entry:
                        continue
                    picked_any = True
                    if dance not in ALLOW_REPEAT:
                        exclude |= self._exclude_with_dupes([new_entry], dup_index)

                    self._store_pick(meta, new_entry)

            if not picked_any:
                ask.inform(self, "Regenerate", "No alternative song found.")
                return

            def _redraw():
                for r in all_rows:
                    meta = self.row_meta[r]
                    bg = row_stripe(meta.h_idx)
                    self.fill_song_row(r, meta, bg)
                if self.current_play_row in all_rows:
                    self._follow_reroll(self.current_play_row)
                self.setFocus(Qt.FocusReason.OtherFocusReason)
                self.notify_changed()
                self.host.rerolled()
            QTimer.singleShot(0, self, _redraw)

        except Exception as exc:
            ask.error(self, "Regenerate Error", str(exc))

    def update_strategy(self, round_name: str, strategy: Strategy | str,
                        prefer_fresh: bool):
        """Update the stored strategy for every row of a round WITHOUT re-rolling.

        Lets the ↺ buttons (per-song / per-dance) draw from the newly selected
        strategy's pool while the already-generated grid stays untouched."""
        strategy = Strategy.of(strategy)
        for m in self.row_meta:
            if m and m.round_name == round_name:
                m.strategy = strategy
                m.prefer_fresh = prefer_fresh
        # …and in the deck's own rounds, which a re-render builds the rows from.
        for rc in self.loaded_rounds:
            if rc.name == round_name:
                rc.strategy = strategy
                rc.prefer_fresh = prefer_fresh

    def set_round_pool(self, round_name: str, pool):
        """Update the candidate pool a round's ↺ buttons draw from (Past
        Competitions 🎯 scope), without re-rolling the grid. `pool=None` means
        the full library (🎯 unticked)."""
        self.round_pools_by_name[round_name] = pool

    def set_use_timbre(self, on: bool):
        """Toggle timbre-similarity scoring for the ↺ buttons live, without
        re-rolling the grid (anchors stay cached on the suggester)."""
        self.use_timbre = on
