"""The rows a drop edits on a PlaylistTable: dropped files fitted into slots
(held titles, empty slots, replacements) and rows moved, swapped or reordered."""

import copy
import logging
from pathlib import Path
from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import (
    Qt,
    QTimer,
)
from PySide6.QtWidgets import (
    QApplication,
    QMessageBox,
)

from gui.common import (
    row_stripe,
)
from planner import i18n
from planner.generate.warmup import warmup_code
from planner.models import ALLOW_REPEAT, MusicEntry
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from planner.terms import dance_name
from shared import ask
from shared.columns import (
    COL_TITLE,
)
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.decks.running_order import Row
    from gui.table.playlist_table import PlaylistTable
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object


# `PlaylistTable` is late-bound into this module by gui.table.playlist_table, as
# into table_dnd (a top-level import would be circular).
if not TYPE_CHECKING:
    PlaylistTable = None


log = logging.getLogger("dancesport.gui.playlist_table")


# What the question about a title the list already holds can offer.
HELD_BUTTONS = {"add": "Add", "move": "Replace",
                 "replace": "Replace", "swap": "Swap"}


class _DropSnapshot:
    """What a drop event told, kept for after it is over: the answer of the
    "already in this list" box comes later, when the event itself is gone."""

    def __init__(self, e):
        try:
            self._source = e.source()
        except Exception:
            self._source = None
        try:
            self.mods = e.modifiers()
        except Exception:
            self.mods = QApplication.keyboardModifiers()
        # The source forgets its dragged rows when the drag ends: keep them by
        # id, which still names the same titles once the rows have shifted.
        meta = getattr(self._source, "row_meta", None)
        rows = getattr(self._source, "drag_src_rows", None) or []
        self.drag_uids = ([meta[r].uid for r in rows
                            if 0 <= r < len(meta) and meta[r] is not None]
                           if meta is not None else [])

    def drag_rows(self) -> list[int]:
        """The source rows the drag carried, where they sit now."""
        meta = getattr(self._source, "row_meta", None)
        if meta is None:
            return []
        return [r for r in (meta.row_of(u) for u in self.drag_uids) if r >= 0]

    def source(self):
        return self._source

    def modifiers(self):
        return self.mods


class TableDropRowsMixin(PlaylistTableHost):
    """Drag & drop, the row edits: fit dropped files into slots, move and swap rows."""

    def _drop_static(self, e, row: int):
        """A static deck or warm-up list: add, replace or fill slots with the tracks."""
        # Static deck / warm-up: collect EVERY dropped track.
        paths = [p for p in self._wishlist_droppables(e)
                 if p.suffix.lower() not in PLAYLIST_SUFFIXES]
        if not paths:
            path = self._droppable_path(e)
            paths = [path] if path is not None else []
        if self.warmup and not self._warmup_replace_drop(e, row):
            # ETDS party list: people wish for a song mid-evening — ADD it where it
            # was dropped and let the rounds re-cut around it. Shift+drop is the
            # way to overwrite a planned title instead.
            if not paths:
                e.ignore()
                return
            e.setDropAction(Qt.DropAction.CopyAction)
            e.accept()
            pre_planned = self._planned_keys()
            with self._one_change_report():
                added = self._insert_warmup_files(paths, self._drop_index(e))
                if added:
                    self._move_from_drag_source(e, pre_planned=pre_planned)
            if added:
                show_toast(self, (i18n.t("➕  Added %d track(s)") if self.player_list
                                   else i18n.t("➕  Added %d track(s) — rounds re-cut"))
                            % added)
            elif len(paths) == 1 and self._settle_held_insert(paths[0], self._drop_index(e), e):
                pass                            # the box that asks says it
            elif self.drop_held:                # not after Cancel or an unreadable file
                show_toast(self, "Already in the list — nothing added")
            return
        if not paths or not (0 <= row < len(self.row_meta)):
            e.ignore()
            return
        e.setDropAction(Qt.DropAction.CopyAction)
        e.accept()
        pre_planned = self._planned_keys()
        plan = self._static_drop_plan(paths)
        if plan is None:
            return                              # cancelled: nothing was placed
        paths, replaced_rows, add_too = plan
        placed_rows = list(replaced_rows)
        kw = {"decided": True} if add_too else {}
        aim_taken = row in replaced_rows    # the slot aimed at holds a title of this drop
        if paths and aim_taken:
            placed_rows += self._fill_empty_slots_with(paths, row + 1, **kw)
        elif paths:
            if self._replace_row_with_path(row, paths[0], **kw):
                placed_rows.insert(0, row)
            if len(paths) > 1:
                placed_rows += self._fill_empty_slots_with(paths[1:], row + 1, **kw)
        if len(paths) > 1 or (paths and aim_taken):
            skipped = len(paths) - sum(1 for r in placed_rows if r not in replaced_rows)
            if placed_rows:
                msg = i18n.t("🎯  Placed %d track(s)") % len(placed_rows)
                if skipped:
                    msg += i18n.t("  (%d skipped — no free slot)") % skipped
                show_toast(self, msg)
        if placed_rows:
            # dragging from another deck / wishlist is a MOVE
            self._move_from_drag_source(e, pre_planned=pre_planned)
            # Instant Check-Music on the landed rows — AFTER the queued
            # fill_song_row repaints, so the red marks paint over the final bg.
            QTimer.singleShot(0, self, lambda: self._probe_then_mark(placed_rows))

    def _static_drop_plan(self, paths: list[Path]):
        """Titles dropped on a static deck that it holds already (same audio, name,
        title or Chromaprint) are asked about once, before anything is placed:
        Replace (the new file takes the old one's slot), Add too, Skip.
        Returns (paths still to place, rows already filled by a Replace, whether
        any "Add too" was said), or None when cancelled. One exact copy keeps
        the held-title question of `_replace_row_with_path`."""
        cur = [e for e in self.row_meta.entries() if e is not None]
        if not cur:
            return paths, [], False
        resolved = self._entries_for_paths(paths)
        # Cancelled, the resolve comes back short: only what it read is placed.
        paths = paths[:len(resolved)]
        found = [(p, e) for p, e in zip(paths, resolved, strict=True) if e is not None]
        # One call for the whole drop: the Chromaprints are read, and the
        # progress shown, once, not once per dropped file.
        path_of = {id(e): p for p, e in found}
        dups = self._drop_dup_pairs([e for _p, e in found], cur)
        if dups is None:
            return None
        pairs = [(path_of[id(t[0])], *t) for t in dups]
        if len(paths) == 1 and pairs and pairs[0][3]:
            return paths, [], False
        answers = self._ask_drop_duplicates([t[1:] for t in pairs])
        if answers is None:
            return None
        gone, replaced_rows, add_too = set(), [], False
        for (p, _ent, held, _same), a in zip(pairs, answers, strict=True):
            if a == "skip":
                gone.add(p)
            elif a == "add":
                add_too = True
            else:
                held_row = next((r for r, m in self.row_meta.numbered()
                                 if m.entry is held), None)
                gone.add(p)
                if held_row is not None and self._replace_row_with_path(
                        held_row, p, aimed=False, decided=True):
                    replaced_rows.append(held_row)
        return [p for p in paths if p not in gone], replaced_rows, add_too

    def _fill_empty_slots_with(self, paths: list[Path], start_row: int,
                               decided: bool = False) -> list[int]:
        """Static deck multi-drop: place each extra track into the first EMPTY heat
        slot of its own dance, scanning from `start_row` downward and wrapping to
        the top. Tracks with no free slot are skipped. Returns the filled rows."""
        placed: list[int] = []
        n = len(self.row_meta)
        order = list(range(max(0, start_row), n)) + list(range(max(0, start_row)))
        # Resolved in one pass so a folder's worth of tracks gets the progress
        # dialog rather than reading tags silently in the placement loop. Not
        # strict: a cancelled resolve comes back short and places what it found.
        for p, ent in zip(paths, self._entries_for_paths(paths), strict=False):
            dance = getattr(ent, "dance", None) if ent else None
            for r in order:
                m = self.row_meta[r]
                if (m and not m.theme and not m.backup
                        and m.entry is None
                        and (dance is None or m.dance == dance)):
                    kw = {"decided": True} if decided else {}
                    if self._replace_row_with_path(r, p, aimed=False, **kw):
                        placed.append(r)
                    break
        return placed

    def _probe_then_mark(self, rows: list[int]) -> None:
        """Probe the landed tracks' silences / noise floor in the background
        (the window's probe pool), then mark and toast them. Inline, a 10-file
        drop with 🔇 on decoded 10 whole files on the GUI thread (review P7).
        The rows are found again afterwards: the deck may have changed."""
        metas = [m for r in rows if 0 <= r < len(self.row_meta)
                 if (m := self.row_meta[r]) is not None]
        entries = [m.entry for m in metas if m.entry is not None]

        def probed():
            if shiboken6.isValid(self):
                self._mark_drop_issues([r for m in metas
                                        if (r := self._row_now(m)) is not None])
        self.host.probe_tracks(entries, probed)

    def _mark_drop_issues(self, rows: list[int]) -> None:
        """Instant Check-Music after a slot drop: re-evaluate the deck's live
        issue marks (probing the dropped files' silences on the way) and toast
        the problems of the rows that just landed. Offending rows stay RED
        until the issue is resolved (refresh_issue_marks re-runs on every grid
        edit)."""
        issues = self.refresh_issue_marks(probe_rows=set(rows))
        msgs: list[str] = []
        for r in rows:
            for msg in issues.get(r, ()):
                if msg not in msgs:   # the 🧩 spread message spans several rows
                    msgs.append(msg)
        if len(msgs) > 6:
            msgs = msgs[:6] + [i18n.t("… plus %d more") % (len(msgs) - 6)]
        if msgs:
            show_toast(self, "⚠  " + "\n".join(msgs), msec=4200, error=True)

    def _entry_for(self, path: Path) -> MusicEntry | None:
        """The entry for a dropped file: the library's own if it knows the path,
        otherwise one built from the file (VLC, Explorer, a foreign .m3u).
        Before this table has a library — a wishlist while the scan still runs —
        the window's stand-in builds it. None when the file can't be read."""
        lib = self.suggester.lib if self.suggester else None
        if lib is None:
            return self.host.entry_for(path)
        return lib.entry_for(path, self.cache)

    def _replace_row_with_path(self, row: int, path: Path, aimed: bool = True,
                               decided: bool = False) -> bool:
        """Replace the song in `row` with a dropped track. Returns True if the slot was
        actually replaced (so a wishlist source can then MOVE the track out).

        The track may come from the Similar-Tracks window (already in the library)
        or be dragged in from outside it (VLC / Windows Explorer) — in which case a
        fresh entry is built from the file's tags/filename.

        `aimed`: the user pointed this track at this row. A track the list already
        holds is then asked about (`_settle_held_slot`, which leaves the source
        alone); the extra tracks of a multi-drop were aimed at nothing and just
        stay out.

        `decided`: the user chose Add too / Replace for a title the list holds
        already (`_static_drop_plan`): it goes in without the refusal."""
        try:
            meta = self.row_meta[row]
            if not meta or (meta.theme and not meta.warmup):
                return False   # header / theme row — but a warm-up / heat slot IS fillable
            new_entry = self._entry_for(path)
            if new_entry is None:
                ask.inform(
                    self, "Replace",
                    i18n.t("Couldn't read “%s” as an audio track.") % Path(path).name
                )
                return False

            # Genre/dance guard: if the dropped track's detected dance doesn't match
            # this slot's dance, confirm before replacing (a slot keeps its dance —
            # this just catches accidental drops of the wrong dance). Skipped when the
            # dropped file's dance can't be determined.
            slot_dance = meta.dance
            drop_dance = getattr(new_entry, "dance", None)
            if drop_dance and slot_dance and drop_dance != slot_dance:
                a = dance_name(drop_dance, drop_dance)
                b = dance_name(slot_dance, slot_dance)
                ans = ask.confirm(self, "Different dance",
                    i18n.t("“%s” looks like a %s track, but this slot is %s.\n\nReplace anyway?")
                    % (new_entry.title, a, b), default=False)
                if not ans:
                    return False

            # Don't allow a song that's already planned elsewhere in this list — the
            # same audio counts, whichever drive or folder the copy lies in.
            if not decided and meta.dance not in ALLOW_REPEAT and self._holds_same_audio(
                    new_entry, [m.entry for r, m in self.row_meta.numbered() if r != row]):
                held_row = (self._held_row(new_entry, row)
                            if aimed and self._swappable(meta) else None)
                if held_row is not None:
                    self._settle_held_slot(held_row, row)
                    return False
                ask.inform(
                    self, "Already planned",
                    i18n.t("“%s” is already used in this playlist.") % new_entry.title
                )
                return False

            # Recompute the timbral similarity to the round anchor so ≈ / hover-% match.
            # When dropping onto the anchor (first) song, anchor on the next song instead
            # so the score reflects the rest of the round, not the song being replaced.
            if self.suggester:
                self.suggester.set_similarity(
                    new_entry, meta.round_name,
                    self.suggester.anchor_similarity(
                        new_entry, meta.round_name,
                        anchor=self._effective_anchor(meta.round_name, {row}))
                    if self.use_timbre else None)

            # A playing title keeps playing; the cursor stays on the slot.
            self._store_pick(meta, new_entry)

            bg = self._row_base_bg(row, meta)
            # Every slot of a multi-drop joins one deferred repaint, which
            # reports the change once: per slot, a 40-file drop autosaved
            # and pushed an ↶ Undo step 40 times (review P1).
            self.slot_repaints.append((meta, bg))
            if len(self.slot_repaints) == 1:
                QTimer.singleShot(0, self, self._repaint_slots)
            return True
        except Exception as exc:
            ask.error(self, "Replace Error", str(exc))
            return False

    def _repaint_slots(self) -> None:
        """The deferred repaint of the replaced slots, each at the row it holds
        now: a row removed above it in the meantime has moved it."""
        pending, self.slot_repaints = self.slot_repaints, []
        if any(m.warmup and m.entry is not None
               and m.dance != (warmup_code(m.entry) or m.entry.dance or "")
               for m, _bg in pending):
            # A running-order row takes its dance from its title, and so do
            # the ─── strips around it: another dance re-cuts the list.
            self.reload_warmup(rebuild=True)
            return
        for meta, bg in pending:
            row = self._row_now(meta)
            if row is not None:
                self.fill_song_row(row, meta, bg)
        self.sync_play_glyph()
        self.notify_changed()

    def _row_now(self, meta) -> int | None:
        return next((r for r, m in self.row_meta.numbered() if m is meta), None)

    def _swappable(self, m) -> bool:
        """Can this row's title change places? A '↳ backup N' row and a theme row
        live outside the grid; in a warm-up list every row is its own place."""
        return self.warmup or not (m.backup or m.theme)

    def _held_row(self, entry: MusicEntry | None, row: int = -1) -> int | None:
        """The row holding `entry`'s audio, other than `row`, or None. Only a
        title that can change places counts: the question offers nothing else."""
        held = [(r, m.entry) for r, m in self.row_meta.numbered()
                if r != row and self._swappable(m)]
        same = self._holds_same_audio(entry, [e for _r, e in held])
        return next((r for r, e in held if e is same), None)

    def _ask_held_drop(self, title: str, lines: list[str], choices: list[str],
                       done) -> None:
        """Ask what a dropped title this list already holds should do. The box does
        not block: the player stays usable while it is up. `lines[i]` is the hint
        (tooltip) of `choices[i]`. `done` gets the choice picked, "" for Cancel."""
        old = getattr(self, "held_box", None)
        if old is not None:
            old.close()                     # one question at a time
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(i18n.t("Already in this list"))
        box.setText(i18n.t("“%s” is already in this list.") % title)
        buttons = []
        for c, hint in zip(choices, lines, strict=False):
            btn = box.addButton(i18n.t(HELD_BUTTONS[c]), QMessageBox.ButtonRole.AcceptRole)
            btn.setToolTip(hint)
            buttons.append((btn, c))
        box.setDefaultButton(box.addButton(i18n.t("Cancel"), QMessageBox.ButtonRole.RejectRole))
        box.setWindowModality(Qt.WindowModality.NonModal)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.held_box = box

        def finished(_code):
            self.held_box = None
            done(next((c for b, c in buttons if box.clickedButton() is b), ""))

        box.finished.connect(finished)
        box.show()

    def _find_placement(self, placed: Row) -> int:
        """The row number `placed` has by now, or -1. A re-render keeps the id of
        a title's row; an empty slot is found by its place in the draw."""
        row = self.row_meta.row_of(placed.uid)
        if row >= 0 or placed.filled:
            return row
        return next((r for r, m in enumerate(self.row_meta)
                     if m and not m.backup and m.slot() == placed.slot()), -1)

    def _settle_held_slot(self, held_row: int, row: int) -> None:
        """A title dropped ONTO `row` sits in `held_row` already. A Replace runs as
        a swap whose other half then leaves, so a running title's marker goes with
        it. For the same reason the running title itself can't be replaced: its
        leaving would stop the music, and a replace never cuts the floor."""
        held = self.row_meta[held_row].entry
        target = self.row_meta[row].entry
        lines, choices = [i18n.t("Move it to this slot?")], ["move"]
        if target is not None:
            lines, choices = [i18n.t("Swap: it changes places with “%s”.") % target.title], ["swap"]
            if row != self.current_play_row:
                lines.insert(0, i18n.t("Replace: it moves here and “%s” leaves the list.")
                             % target.title)
                choices.insert(0, "replace")
        before = self.row_meta.entries()
        asked_target, asked_held = self.row_meta[row], self.row_meta[held_row]

        def settle(choice):
            # The list may have moved on while the box was up: then the rows
            # asked about are not these any more. The same titles can still sit
            # on other row numbers (the header view was switched).
            if not choice:
                return
            row = self._find_placement(asked_target)
            held_row = self._find_placement(asked_held)
            if self.row_meta.entries() != before or min(row, held_row) < 0:
                show_toast(self, i18n.t("The list changed meanwhile — nothing done"))
                return
            # The music went on while the box was up: the title a Replace would
            # throw out may be the one playing by now.
            if choice == "replace" and target is not None and row == self.current_play_row:
                show_toast(self, i18n.t("“%s” is playing now — nothing replaced")
                           % target.title, error=True)
                return
            leaving = self.row_meta[row].uid
            if self.warmup:
                self._swap_song_rows(row, held_row)
            else:
                self._move_or_swap_rows(held_row, row)
            # A slot refuses a title of another dance: then nothing moved, and the
            # old place still holds the only copy. Found by its id: a warm-up
            # swap can re-cut the strips and shift the rows, and the same title
            # may stand in another round too.
            if choice == "replace":
                spot = self.row_meta.row_of(leaving) if target is not None else -1
                if spot not in (-1, row):
                    if self.warmup:   # a party list has no slot to keep
                        self.drop_running_order_rows({spot})
                    else:
                        self.clear_slots_at({spot})
                self._pulse_entry(held, held_row)   # the same flash a swap gives

        self._ask_held_drop(held.title, lines, choices, settle)

    def _settle_held_insert(self, path: Path, at: int, e) -> bool:
        """One title dropped at the gap `at` of a party list that already holds it.
        A plain drop there inserts and overwrites nothing, so a Replace only moves
        the title. While playing the floor may want it twice, so that is offered
        too; planning keeps to one copy. True when that was asked, False when
        there is nothing to ask: the title is dropped back where it stands, or the
        list can't place it."""
        dropped = self._entry_for(path)
        held_row = self._held_row(dropped)
        if held_row is None:
            return False
        rows = self.row_meta.song_rows()
        pos = self._song_pos_at(at)
        if rows[pos:pos + 1] == [held_row]:
            return False
        lines, choices = [i18n.t("Replace: it moves here from its old place.")], ["replace"]
        if pos < len(rows):
            lines.append(i18n.t("Swap: it changes places with “%s”.")
                         % self.row_meta[rows[pos]].entry.title)
            choices.append("swap")
        if self.play_hl_enabled:
            lines.insert(0, i18n.t("Add here too: it plays here and stays at its "
                                   "old place as well."))
            choices.insert(0, "add")
        held = self.row_meta[held_row].entry
        snap = _DropSnapshot(e)
        before = self.row_meta.entries()
        held_pos = rows.index(held_row)

        def settle(choice):
            if not choice:
                return
            if self.row_meta.entries() != before:
                show_toast(self, i18n.t("The list changed meanwhile — nothing done"))
                return
            # The same titles, but maybe on other row numbers: the header view
            # can be switched while the box is up.
            rows = self.row_meta.song_rows()
            held_row = rows[held_pos]
            if choice == "add":
                # Its own object: the rows of the two are told apart by identity.
                twin = copy.copy(dropped)
                cur = self.row_meta.entries()
                with self._one_change_report():
                    ids = self.row_meta.song_ids()
                    self.reload_warmup(cur[:pos] + [twin] + cur[pos:],
                                       ids=ids[:pos] + [None] + ids[pos:])
                    self._focus_rows([r for r, m in self.row_meta.numbered()
                                      if m.entry is twin])
                    src = snap.source()
                    if isinstance(src, PlaylistTable) and src is not self:
                        # Answered after the drag ended: hand the source its rows back.
                        saved, src.drag_src_rows = src.drag_src_rows, snap.drag_rows()
                        try:
                            self._move_from_drag_source(snap)
                        finally:
                            src.drag_src_rows = saved
            elif choice == "swap":
                self._swap_song_rows(rows[pos], held_row)
            elif choice == "replace":
                order = [r for r in rows if r != held_row]
                order.insert(pos - (held_pos < pos), held_row)
                self._apply_song_reorder(order, select=[held])
                self._pulse_entry(held, held_row)   # the same flash a swap gives

        self._ask_held_drop(held.title, lines, choices, settle)
        return True

    def _pulse_entry(self, entry, old_row: int | None = None) -> None:
        """Flash the row `entry` sits in now, so the eye finds where a Replace
        put it, and `old_row`, the place it came from. The landing row is
        looked up by identity: the rows may have shifted meanwhile."""
        def flash():
            rows = [r for r, m in self.row_meta.numbered() if m.entry is entry][:1]
            if old_row is not None and old_row < self.rowCount() and old_row not in rows:
                rows.append(old_row)
            if rows:
                self.pulse_rows(rows)
        # After the slot move's own deferred redraw (and its swap flash), so
        # the Replace is the flash that stays.
        QTimer.singleShot(0, self, flash)

    def _dance_at_row(self, row: int) -> str | None:
        """Dance code a drag at `row` targets: the dance header itself or any
        song/backup row of a dance section. None on round headers / empty space."""
        if row in self.dance_hdr_rows:
            return self.dance_hdr_dance.get(row)
        if 0 <= row < len(self.row_meta):
            m = self.row_meta[row]
            if m and not m.theme:
                return m.dance
        return None

    def _reorder_dance(self, src: str, dst: str):
        """Move dance `src` to dance `dst`'s position — EVERY heat in EVERY round
        is permuted (the dance order is one per deck). Dragging down lands after
        the target, dragging up before it, like an ordinary list reorder."""
        old = list(self.dynamic_dances) if self.dynamic else list(self.loaded_dances)
        if src not in old or dst not in old or src == dst or not self.playlist:
            return
        new = [d for d in old if d != src]
        pos = new.index(dst) + (1 if old.index(src) < old.index(dst) else 0)
        new.insert(pos, src)
        perm = [old.index(d) for d in new]
        for heats in self.playlist.values():
            for i, h in enumerate(heats):
                heats[i] = [(h[p] if p < len(h) else None) for p in perm]
        if self.dynamic_backups:
            npos = {i: new.index(d) for i, d in enumerate(old)}
            self.dynamic_backups = {
                (rn, hi, npos.get(di, di)): entries
                for (rn, hi, di), entries in self.dynamic_backups.items()
            }
        log.info("🔀 Dance reordered\n"
                 "dance: %s\n"
                 "order: %s", src, " ".join(new))
        if self.dynamic:
            self.dynamic_dances = new
            self._rebuild_dynamic()
            return
        scroll = self.verticalScrollBar().value()
        rounds = list(self.loaded_rounds)
        self.load(self.playlist, new, rounds, self.dance_class,
                  play_cb=self.play_cb, suggester=self.suggester,
                  use_timbre=self.use_timbre, style=self._style,
                  carry=self.carry_over(rounds), grid=self.current_grid())
        self._restore_scroll(scroll)

    def _move_or_swap_rows(self, src: int, dst: int):
        """Move the track in row `src` into slot `dst` (e.g. from one round to
        another). Same-dance only. If `dst` already holds a song the two are
        swapped so every heat slot stays filled; if `dst` is empty, `src` becomes
        empty. Playback follows the moved song so it isn't interrupted."""
        try:
            if src == dst:
                return
            sm = self.row_meta[src] if 0 <= src < len(self.row_meta) else None
            dm = self.row_meta[dst] if 0 <= dst < len(self.row_meta) else None
            if not sm or not dm or sm.theme or dm.theme:
                return
            src_entry = sm.entry
            if src_entry is None:
                return
            dst_entry = dm.entry

            # A dance slot may only hold a track of that dance.
            if sm.dance != dm.dance:
                a = dance_name(sm.dance, sm.dance)
                b = dance_name(dm.dance, dm.dance)
                ask.inform(
                    self, "Move track",
                    i18n.t("A %s track can only move into another %s slot — not a %s slot.") % (a, a, b)
                )
                return

            # Swap (or move into an empty slot) in the row meta + live playlist grid.
            # A playing song takes its id along, so its marker follows it and the
            # audio keeps playing uninterrupted (no restart).
            self.row_meta.swap(src, dst)
            if self.playlist is not None:
                if sm.round_name is not None:
                    self.playlist[sm.round_name][sm.h_idx][sm.d_idx] = dst_entry
                if dm.round_name is not None:
                    self.playlist[dm.round_name][dm.h_idx][dm.d_idx] = src_entry

            # Recompute each moved song's timbral similarity vs its NEW round's anchor
            # so the ≈ flag / hover-% reflect the round it now lives in.
            if self.use_timbre and self.suggester:
                self.suggester.set_similarity(
                    src_entry, dm.round_name, self.suggester.anchor_similarity(
                        src_entry, dm.round_name,
                        anchor=self._effective_anchor(dm.round_name, {dst})))
                if dst_entry is not None:
                    self.suggester.set_similarity(
                        dst_entry, sm.round_name, self.suggester.anchor_similarity(
                            dst_entry, sm.round_name,
                            anchor=self._effective_anchor(sm.round_name, {src})))

            bg_s = row_stripe(sm.h_idx)
            bg_d = row_stripe(dm.h_idx)

            def _after():
                self.fill_song_row(src, sm, bg_s)
                self.fill_song_row(dst, dm, bg_d)
                # A fresh fill says ▶: the ■ goes back on the playing song's row.
                if self.current_play_row in (src, dst):
                    self.sync_play_glyph()
                self.setCurrentCell(dst, COL_TITLE)
                self.setFocus(Qt.FocusReason.OtherFocusReason)
                if dst_entry is not None:      # a swap: show both places
                    self.pulse_rows([src, dst])
                self.notify_changed()
            QTimer.singleShot(0, self, _after)
        except Exception as exc:
            ask.error(self, "Move Error", str(exc))

    def _slot_row(self, round_name, dance, d_idx, h_idx) -> int | None:
        """Row index of a real (non-backup) song slot identified by its grid
        coordinates, or None if that heat/dance doesn't exist in the round."""
        for r, m in enumerate(self.row_meta):
            if (m and not m.theme and not m.backup
                    and m.round_name == round_name and m.dance == dance
                    and m.d_idx == d_idx and m.h_idx == h_idx):
                return r
        return None

    def _move_rows_block(self, src_rows, dst: int):
        """Move/swap SEVERAL selected song rows at once from one round into another.
        The first selected row is the anchor: it lands on the drop slot `dst`, the
        rest keep their heat offset relative to it (so a whole block of heats shifts
        together). Each track swaps with whatever sits in its destination slot —
        same-dance only, like the single-row move."""
        try:
            heats = self.row_meta.heat_rows()
            srcs = sorted(r for r in src_rows if r in heats)
            if not srcs:
                return
            anchor = srcs[0]
            am = self.row_meta[anchor]
            dm0 = self.row_meta[dst] if 0 <= dst < len(self.row_meta) else None
            if not dm0 or dm0.dance != am.dance:
                # Anchor and drop slot disagree on dance → defer to the single-row
                # path, which shows the "can only move into the same dance" notice.
                self._move_or_swap_rows(anchor, dst)
                return
            base_h = am.h_idx
            dst_round = dm0.round_name
            dst_h = dm0.h_idx
            # Resolve every (src, dst) pair against the CURRENT grid before mutating.
            # Rows of two rounds can aim at one slot: the first one takes it.
            plan = []
            claimed = set()
            for s in srcs:
                sm = self.row_meta[s]
                tgt = self._slot_row(dst_round, sm.dance, sm.d_idx,
                                     dst_h + (sm.h_idx - base_h))
                if tgt is None or tgt == s or tgt in claimed:
                    continue
                claimed.add(tgt)
                plan.append((s, tgt))
            if not plan:
                return
            # Each dragged track goes to its target; the tracks it displaces fill
            # the slots the block left, in heat order, per dance column. A block
            # shifted onto itself (LW1+LW2 dropped on LW2) is then a rotation,
            # not a set of swaps, and no track is lost or duplicated.
            moves = dict(plan)
            lanes: dict = {}
            for s, t in plan:
                sm = self.row_meta[s]
                lanes.setdefault((sm.dance, sm.d_idx), []).append((s, t))
            for pairs in lanes.values():
                froms = {s for s, _t in pairs}
                tos = {t for _s, t in pairs}
                moves.update(zip(sorted(tos - froms), sorted(froms - tos), strict=True))
            # The rotation as swaps, cycle by cycle: swapping a cycle's first row
            # with each next row in turn sends every track one step along.
            swaps = []
            done = set()
            for a in sorted(moves):
                x = moves[a]
                done.add(a)
                while x not in done:
                    swaps.append((a, x))
                    done.add(x)
                    x = moves[x]

            # A playing song takes its id along, so its marker follows it; any
            # other keeps its row and its ■ marker.
            for s, t in swaps:
                self.row_meta.swap(s, t)
            affected = sorted(moves)
            for r in affected:
                m = self.row_meta[r]
                if self.playlist is not None and m.round_name is not None:
                    self.playlist[m.round_name][m.h_idx][m.d_idx] = m.entry
                if self.use_timbre and self.suggester and m.entry is not None:
                    self.suggester.set_similarity(
                        m.entry, m.round_name, self.suggester.anchor_similarity(
                            m.entry, m.round_name,
                            anchor=self._effective_anchor(m.round_name, {r})))

            anchor_dst = plan[0][1]

            def _after():
                for r in affected:
                    m = self.row_meta[r]
                    bg = row_stripe(m.h_idx)
                    self.fill_song_row(r, m, bg)
                # A fresh fill says ▶: the ■ goes back on the playing song's row.
                if self.current_play_row in affected:
                    self.sync_play_glyph()
                self.setCurrentCell(anchor_dst, COL_TITLE)
                self.setFocus(Qt.FocusReason.OtherFocusReason)
                self.notify_changed()
            QTimer.singleShot(0, self, _after)
        except Exception as exc:
            ask.error(self, "Move Error", str(exc))
