"""PlaylistTable drag & drop: external drops, dance-header drag, where a drop lands.

The rows a drop then edits (slots filled, rows moved or swapped) are in
gui/table/table_drop_rows.py, the mixin this one builds on.

Mixin of PlaylistTable — extracted 1:1 from gui/table/playlist_table.py in the
big-module split; behaviour unchanged."""
import re
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import (
    QMimeData,
    Qt,
    QTimer,
    QUrl,
)
from PySide6.QtGui import (
    QDrag,
)
from PySide6.QtWidgets import (
    QApplication,
)

from gui.table.table_drop_rows import TableDropRowsMixin
from planner import i18n
from planner.music.paths import is_network_path, is_own_share
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from shared import ask
from shared.audio.audio_files import (
    AUDIO_EXTS,
)
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.table.playlist_table import PlaylistTable
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object


# `PlaylistTable` is late-bound into this module by gui.table.playlist_table after
# the class is defined (a top-level import would be circular): the methods
# here isinstance-check drag sources against it at call time.
if not TYPE_CHECKING:
    PlaylistTable = None


class TableDragDropMixin(TableDropRowsMixin):
    """Drag & drop concern: accept external tracks/playlists, start drags,
    reorder dances by header drag, move/swap tracks between slots."""

    # What the accept-checks found in the mime data of the drag over this
    # table, so its mouse moves don't stat the same files again. A class
    # default: the mixin also serves tables that are no PlaylistTable.
    drag_seen: tuple[object, dict[str, Any]] | None = None

    # ── Drag & Drop ──────────────────────────────────────────────────────────

    # ── Dance-header drag: reorder whole dances ─────────────────────────────────
    # Dance HEADER rows aren't Qt-draggable (not selectable), so the drag is
    # hand-started: press is remembered here, the move threshold launches it.

    def mousePressEvent(self, event):
        self.hdr_press = None
        if (event.button() == Qt.MouseButton.LeftButton
                and not self.flat_mode and self.playlist):
            pos = event.position().toPoint()
            row = self.rowAt(pos.y())
            if row in self.dance_hdr_rows:
                self.hdr_press = (row, pos)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (self.hdr_press is not None
                and event.buttons() & Qt.MouseButton.LeftButton):
            row, origin = self.hdr_press
            if ((event.position().toPoint() - origin).manhattanLength()
                    >= QApplication.startDragDistance()):
                dance = self.dance_hdr_dance.get(row)
                self.hdr_press = None
                if dance:
                    self._start_dance_drag(dance)
                    return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.hdr_press = None
        super().mouseReleaseEvent(event)

    def _start_dance_drag(self, dance: str):
        """Drag a dance HEADER to reorder whole dances: the payload is the dance
        code (internal-only mime), the drop target is another dance section."""
        self.dance_drag = dance
        mime = QMimeData()
        mime.setData("application/x-dancesport-dance", dance.encode("utf-8"))
        drag = QDrag(self)
        drag.setMimeData(mime)
        try:
            drag.exec(Qt.DropAction.MoveAction)
        finally:
            self.dance_drag = None
            self._stop_autoscroll()
            self._hide_drop_line()

    def startDrag(self, _supported_actions):
        """Build a file-URI drag compatible with external Windows applications (VLC, etc.)."""
        rows = {idx.row() for idx in self.selectedIndexes()}
        # Fallback: if nothing is selected use the current (last-clicked) index
        if not rows:
            cur = self.currentIndex()
            if cur.isValid():
                rows = {cur.row()}

        paths = []
        song_rows = []
        for r in sorted(rows):
            if r < len(self.row_meta) and self.row_meta[r]:
                m = self.row_meta[r]
                entry = m.entry
                # Any row with a real entry is draggable out (file-URI drag) — this
                # includes flat Wishlist rows and Theme-mode rows, which carry
                # theme=True. Round/dance HEADERS are stored as None and skipped
                # above. The theme flag only gates internal slot-to-slot moves
                # (see _internal_drag_src), not dragging a track out of the table.
                if entry:
                    paths.append(entry.path)
                    song_rows.append(r)
        if not paths:
            return

        # Remember the dragged song rows so an internal drop onto another slot can
        # move/swap the track between rounds (see dropEvent). Cleared after exec.
        self.drag_src_rows = song_rows

        mime = QMimeData()
        # setUrls → Qt translates to CF_HDROP (Windows shell drag format)
        mime.setUrls([QUrl.fromLocalFile(str(p)) for p in paths])
        # Plain-text fallback: some external apps (UltraMixer et al.) probe
        # text/plain before/instead of CF_HDROP.
        mime.setText("\n".join(str(p) for p in paths))

        drag = QDrag(self)
        drag.setMimeData(mime)
        # Copy and Link only: with Move on offer the Windows shell picks it on a
        # same-drive drop (or with Shift) and takes the real MP3 out of the
        # library. Internal slot-to-slot moves are handled manually in
        # dropEvent (keyed off e.source() is self) and never ask for a Move.
        try:
            drag.exec(Qt.DropAction.CopyAction | Qt.DropAction.LinkAction,
                      Qt.DropAction.CopyAction)
        finally:
            self.drag_src_rows = []
            self._stop_autoscroll()
            self._hide_drop_line()

    # ── Accept a track dropped from Similar-Tracks / Explorer / VLC (replace a song) ──

    # Shared with _open_in_default_player so the drop gate and the open gate can
    # never drift apart.
    AUDIO_DROP_EXTS = AUDIO_EXTS

    # Windows / UNC / POSIX path ending in an audio extension. Used to dig a
    # real file path out of opaque drag payloads (e.g. UltraMixer's Java-serialized
    # PlayListFile object, which carries no file:// URL or plain-text path).
    # A lookahead, so a candidate starts at every position: a POSIX path may begin
    # at any slash, and a failed try from an earlier one ("application/x-...")
    # must not swallow the real path behind it. No candidate starts with "//" or
    # "/\" (a share), nor at a slash after a backslash or inside a URL's "://".
    RAW_PATH_RE = re.compile(
        r"(?=((?:[A-Za-z]:[\\/]|\\\\|(?<![:\\])(?<!:/)/(?![/\\]))[^\x00\r\n\t\"<>|]+?"
        r"\.(?:mp3|m4a|m4b|flac|wav|ogg|oga|opus|aac|wma|aiff|aif)))",
        re.IGNORECASE,
    )

    def _path_from_raw_mime(self, md) -> Path | None:
        """Last resort: scan every drag payload's raw bytes for an embedded audio
        file path (covers players that drop a serialized object, not a URL)."""
        if md is None:
            return None
        for fmt in md.formats():
            try:
                raw = bytes(md.data(fmt))
            except Exception:
                continue
            for enc in ("utf-8", "latin-1", "utf-16-le"):
                text = raw.decode(enc, "ignore")
                for m in self.RAW_PATH_RE.finditer(text):
                    p = self._coerce_audio_path(m.group(1))
                    if p is not None:
                        return p
        return None

    def _coerce_audio_path(self, raw: str) -> Path | None:
        """Turn a dragged string (a bare path, a quoted path or a file:// URL — as
        VLC and other players hand off) into a real local audio file path, or None."""
        if not raw:
            return None
        s = raw.strip().strip('"').strip("'")
        if not s:
            return None
        if s.lower().startswith("file:"):
            u = QUrl(s)
            if u.isLocalFile():
                s = u.toLocalFile()
        if is_network_path(s) and not is_own_share(s, self.host.settings()):
            return None   # someone else's UNC path: a stat of it leaks the NTLM hash
        p = Path(s)
        if p.suffix.lower() in self.AUDIO_DROP_EXTS and p.is_file():
            return p
        return None

    def _once_per_drag(self, e, name: str, check):
        """`check(e)` answered once per drag: the accept-checks run on every
        mouse move, and the files a drag carries don't change under it. Keyed
        by the drag's mime data, and forgotten when a drag enters, leaves or
        drops (see `_forget_drag`)."""
        md = e.mimeData()
        if self.drag_seen is None or self.drag_seen[0] is not md:
            self.drag_seen = (md, {})
        seen = self.drag_seen[1]
        if name not in seen:
            seen[name] = check(e)
        return seen[name]

    def _forget_drag(self):
        self.drag_seen = None

    def _droppable_path(self, e) -> Path | None:
        """Local audio-file path carried by a drag, from any source (looked at
        once per drag, see `_once_per_drag`)."""
        return self._once_per_drag(e, "path", self._find_droppable_path)

    def _find_droppable_path(self, e) -> Path | None:
        """Local audio-file path carried by a drag, from any source.

        Explorer hands off file URLs (CF_HDROP); VLC and some players instead pass
        a file:// URL or the raw path as text — so we check urls() first, then fall
        back to the text payload (one path per line)."""
        md = e.mimeData()
        if not md:
            return None
        if md.hasUrls():
            for url in md.urls():
                p = (self._coerce_audio_path(url.toLocalFile())
                     if url.isLocalFile()
                     else self._coerce_audio_path(url.toString()))
                if p is not None:
                    return p
        if md.hasText():
            for line in md.text().splitlines():
                p = self._coerce_audio_path(line)
                if p is not None:
                    return p
        # Players that drop a serialized object (UltraMixer, some DJ apps) carry the
        # path only inside raw bytes — dig it out as a last resort.
        return self._path_from_raw_mime(md)

    def _has_droppable(self, e) -> bool:
        """True if a drag carries something a DECK can take: an audio file, or a
        folder of them. Cheap enough for the per-pixel dragMove check — the folder
        is counted here, never walked (see `_wishlist_droppables`)."""
        if self._droppable_path(e) is not None:
            return True
        return any(p.is_dir() for p in self._wishlist_droppables(e, expand_dirs=False))

    def _dropped_m3u(self, e) -> Path | None:
        """If a drop carries exactly ONE .m3u/.m3u8 playlist file (from Explorer), return
        it — else None. Used to IMPORT a playlist file dropped onto a deck, the way the
        📂 Import M3U button loads it into the focused deck."""
        m3us = self._dropped_m3us(e)
        return m3us[0] if len(m3us) == 1 else None

    def _dropped_m3us(self, e) -> list[Path]:
        """The playlist files of a drop that carries nothing else, else []."""
        if isinstance(e.source(), PlaylistTable):
            return []   # internal drag (deck / wishlist rows) is never a file import
        # expand_dirs=False: a dropped FOLDER stays itself here, so a folder that
        # happens to hold a single .m3u doesn't get read as "import this playlist,
        # replacing the deck" — it means its music, like every other folder drop.
        files = self._wishlist_droppables(e, expand_dirs=False)
        if files and all(f.suffix.lower() in PLAYLIST_SUFFIXES for f in files):
            return files
        return []

    def confirm_m3u_replaces(self, m3u: Path) -> bool:
        """Ask before an .m3u dropped onto a list that already holds tracks wipes
        it: importing a playlist file REPLACES the list, it never appends to it,
        and a file dragged in from Explorer is an easy thing to do by accident.
        Nothing to lose on an empty list, so nothing to ask."""
        songs = self.row_meta.song_count()
        if not songs:
            return True
        name = self.host.deck_name()
        ans = ask.confirm(self, "Import M3U",
            i18n.t("%s already holds %d track(s).\n\nImporting %s REPLACES them — the list is "
                   "loaded fresh from the file, the tracks in it now are dropped.\n\nImport anyway?")
            % (f"“{name}”" if name else i18n.t("This list"), songs, m3u.name), default=False)
        return ans

    def _event_row(self, e) -> int:
        """Row under the cursor for a drag event (Qt5/Qt6 position API safe)."""
        return self.rowAt(self._event_y(e))

    def _event_y(self, e) -> int:
        """Vertical pixel of a drag event in the viewport (Qt5/Qt6 safe)."""
        return e.position().toPoint().y() if hasattr(e, "position") else e.pos().y()

    def _dynamic_drop_row(self, e) -> int:
        """Target row for a dynamic-mode drop. Like _event_row, but a drop that lands
        in a GAP between rows or in the empty area below the grid snaps to the nearest
        VISIBLE row, so it still resolves to the round the cursor is over instead of
        falling through to the first round (the old 'dropped here, landed in Vorrunde'
        bug). -1 only when the grid is completely empty."""
        row = self._event_row(e)
        if row >= 0:
            return row
        y = self._event_y(e)
        best, best_d = -1, None
        for r in range(self.rowCount()):
            if self.isRowHidden(r):
                continue
            center = self.rowViewportPosition(r) + self.rowHeight(r) / 2
            d = abs(y - center)
            if best_d is None or d < best_d:
                best, best_d = r, d
        return best

    def _deck_adds_on_drop(self) -> bool:
        """True for a playlist DECK in a player-only install: a dropped title is
        ADDED to the list at the place it was dropped, never swapped in for the
        one under the cursor. Replacing a slot is planning work — the operator
        running the evening drags a song in because it should also be played,
        and losing the title that was there is never what they meant. The flat
        wishlists and the ETDS party list already insert; they keep their own
        paths below."""
        return not self.flat_mode and not self.warmup and self.player_only()

    def plays_flat(self) -> bool:
        """True for a deck that is — or that the next load should make — the flat
        running order of a player-only install (see `load_player_list`)."""
        return bool(self.player_list or self._deck_adds_on_drop())

    def become_player_list(self):
        """Turn this deck into the flat running order, keeping the order it is
        already showing — which for a competition grid IS its playing order.

        A draw that was planned before the install was switched to player mode
        still renders as a round/heat grid, and in that grid a title can only
        move into another slot of its own dance. There is nobody planning here,
        so the grid is only in the way: re-render it as the running order and
        every row can be dragged wherever the evening needs it. The rounds it was
        drawn into are the one thing worth keeping — they head the ─── strips."""
        entries = self.row_meta.entries()
        sections: dict = {}
        for m in self.row_meta.songs():
            if m.round_name:
                sections.setdefault(m.path_str, m.round_name)
        # A deck that was never generated has no play callback yet — the same
        # wiring the dynamic drop relies on.
        if self.play_cb is None:
            self.host.ensure_deck_ready()
        label = self.host.deck_name()
        self.load_player_list(entries, label, self.play_cb, self.suggester,
                              sections=sections)

    def _supports_row_reorder(self) -> bool:
        """True for lists whose own rows may be freely reordered by an internal
        drag (drop into the red-line gap): the flat wishlists AND the warm-up
        ("Eintanzen") list. Playlist decks instead swap within a dance only."""
        return self.flat_mode or self.warmup

    def _internal_drag_src(self) -> int | None:
        """First still-valid song row of an in-flight internal drag, or None.
        A "↳ backup" row is none: it carries its primary's slot, so a swap
        would write into the primary."""
        for r in self.drag_src_rows:
            if 0 <= r < len(self.row_meta):
                m = self.row_meta[r]
                if m and not m.theme and not m.backup and m.entry is not None:
                    return r
        return None

    def _resolve_internal_drop(self, row: int, src: int | None) -> int:
        """Target slot for an internal slot-to-slot drag, from the row the cursor
        is over. Taking that row as-is makes every round boundary a dead zone: the
        round and dance HEADER rows carry no meta, so a track aimed at the start of
        the next round has nothing to land on and the drop is silently refused.
        Resolve a header row to the first slot of the DRAGGED track's dance inside
        the round it belongs to. A real song row of another dance is left alone —
        that's a wrong-dance aim, not a boundary."""
        if src is None or self._internal_drop_ok(src, row):
            return row
        if 0 <= row < len(self.row_meta) and self.row_meta[row] is not None:
            return row
        rname = self._round_of_row(row)
        if rname is None:
            return row
        dance = self.row_meta[src].dance
        for r, m in enumerate(self.row_meta):
            if (m and not m.theme and not m.backup
                    and m.round_name == rname and m.dance == dance):
                return r
        return row

    def _internal_drop_ok(self, src: int | None, row: int) -> bool:
        """True if the dragged track (row `src`) may drop onto slot `row`:
        a real same-dance heat slot in another (or the same) position."""
        if src is None or not (0 <= row < len(self.row_meta)) or row == src:
            return False
        m = self.row_meta[row]
        return (m is not None and not m.theme and not m.backup
                and m.dance == self.row_meta[src].dance)

    def dragEnterEvent(self, e):
        self._forget_drag()
        if e.source() is self:
            # Dance-header drag: reorder whole dance sections within this deck.
            if self.dance_drag:
                e.setDropAction(Qt.DropAction.MoveAction)
                e.accept()
                return
            # Wishlist / warm-up list: reorder its own rows by drag-and-drop.
            # (CopyAction keeps us inside startDrag's offered actions; the reorder
            # itself is manual.)
            if self._supports_row_reorder() and self.drag_src_rows:
                e.setDropAction(Qt.DropAction.CopyAction)
                e.accept()
                return
            # Internal slot-to-slot move (e.g. a track from one round to another).
            if self._internal_drag_src() is not None:
                e.setDropAction(Qt.DropAction.CopyAction)
                e.accept()
            else:
                e.ignore()
            return
        if self.flat_mode:
            # Wishlist: accept audio + .m3u + whole folders from anywhere — Explorer,
            # another deck, or the OTHER wishlist (drag-and-drop between wishlists).
            if self._wishlist_droppables(e, expand_dirs=False):
                e.setDropAction(Qt.DropAction.CopyAction)
                e.accept()
            else:
                e.ignore()
            return
        # A single .m3u dropped onto a deck = import it into this deck; several
        # go into the free decks, one each.
        if self._dropped_m3us(e):
            e.setDropAction(Qt.DropAction.CopyAction)
            e.accept()
            return
        # External track drop (Similar-Tracks / file managers) onto a real song row.
        if not self._has_droppable(e):
            e.ignore()
            return
        e.setDropAction(Qt.DropAction.CopyAction)
        e.accept()

    def _drag_y(self, e) -> int:
        return e.position().toPoint().y() if hasattr(e, "position") else e.pos().y()

    def _drop_index(self, e) -> int:
        """Flat (Wishlist) insert position for a drop: the row GAP under the cursor.
        Cursor in a row's upper half → insert before it, lower half → after it;
        below the last row → append. Returns an index in 0..rowCount."""
        y = self._drag_y(e)
        row = self.rowAt(y)
        if row < 0:
            return self.rowCount()
        mid = self.rowViewportPosition(row) + self.rowHeight(row) / 2
        return row if y < mid else row + 1

    def _show_drop_line(self, idx: int):
        """Place the red drop-indicator line at insert gap `idx` (0..rowCount)."""
        n = self.rowCount()
        if idx >= n:
            y = (self.rowViewportPosition(n - 1) + self.rowHeight(n - 1)) if n else 0
        else:
            y = self.rowViewportPosition(idx)
        self.drop_line.setGeometry(0, max(0, y - 1), self.viewport().width(), 3)
        self.drop_line.raise_()
        self.drop_line.show()
        self.drop_row_hl.hide()

    def _show_drop_row(self, row: int):
        """Highlight the whole deck row `row` a drop would replace/land on."""
        if not (0 <= row < self.rowCount()):
            self._hide_drop_line()
            return
        y = self.rowViewportPosition(row)
        self.drop_row_hl.setGeometry(0, y, self.viewport().width(), self.rowHeight(row))
        self.drop_row_hl.raise_()
        self.drop_row_hl.show()
        self.drop_line.hide()

    def _hide_drop_line(self):
        """Clear any drop marker (the gap line AND the row highlight)."""
        self.drop_line.hide()
        self.drop_row_hl.hide()

    def _drop_ctrl(self, e) -> bool:
        """True if Ctrl is held during a drop (forces copy instead of move)."""
        try:
            mods = e.modifiers()
        except Exception:
            mods = QApplication.keyboardModifiers()
        return bool(mods & Qt.KeyboardModifier.ControlModifier)

    def _drop_shift(self, e) -> bool:
        """True if Shift is held during a drop. On the warm-up / ETDS party list
        that means "replace the title under the cursor" instead of the default
        "insert the wish at this spot"."""
        try:
            mods = e.modifiers()
        except Exception:
            mods = QApplication.keyboardModifiers()
        return bool(mods & Qt.KeyboardModifier.ShiftModifier)

    def _warmup_replace_drop(self, e, row: int) -> bool:
        """True when a drop onto the warm-up list should REPLACE row `row`: Shift
        held and the cursor actually on a song row (a ─── header has nothing to
        replace, so that stays an insert)."""
        m = self.row_meta[row] if 0 <= row < len(self.row_meta) else None
        return (self._drop_shift(e) and m is not None
                and m.entry is not None)

    # Edge auto-scroll speed (px per 40 ms tick): gentle just inside the margin so
    # the user can ease onto the exact drop point, ramping up only at the very edge.
    AUTOSCROLL_MIN_PX = 1
    AUTOSCROLL_MAX_PX = 14

    def _update_drag_autoscroll(self, e):
        """Scroll the table while a drag is held near its top/bottom edge so slots
        that are off-screen (e.g. a later round) can be reached. Speed scales with
        how far into the edge margin the cursor is, so it crawls near the boundary
        and only races at the very edge — fine control over where it lands."""
        y = self._drag_y(e)
        h = self.viewport().height()
        margin = 40
        if y < margin:
            self.autoscroll_dir = -1
            depth = (margin - y) / margin
        elif y > h - margin:
            self.autoscroll_dir = 1
            depth = (y - (h - margin)) / margin
        else:
            self.autoscroll_dir = 0
            depth = 0.0
        # Ease-in (depth²) from MIN to MAX so the first part of the margin is slow.
        depth = max(0.0, min(1.0, depth))
        self.autoscroll_speed = int(round(
            self.AUTOSCROLL_MIN_PX
            + depth * depth * (self.AUTOSCROLL_MAX_PX - self.AUTOSCROLL_MIN_PX)))
        if self.autoscroll_dir and not self.autoscroll_timer.isActive():
            self.autoscroll_timer.start()
        elif not self.autoscroll_dir:
            self.autoscroll_timer.stop()

    def _drag_autoscroll(self):
        if not self.autoscroll_dir:
            self.autoscroll_timer.stop()
            return
        sb = self.verticalScrollBar()
        step = max(1, getattr(self, "autoscroll_speed", self.AUTOSCROLL_MIN_PX))
        sb.setValue(sb.value() + self.autoscroll_dir * step)

    def _stop_autoscroll(self):
        self.autoscroll_dir = 0
        self.autoscroll_timer.stop()

    def dragLeaveEvent(self, e):
        self._forget_drag()
        self._stop_autoscroll()
        self._hide_drop_line()
        super().dragLeaveEvent(e)

    def dragMoveEvent(self, e):
        self._update_drag_autoscroll(e)
        row = self._event_row(e)
        if e.source() is self:
            self._drag_move_internal(e, row)
            return
        if self.flat_mode:
            # Wishlist: accept audio files, .m3u playlists AND whole folders, dropped
            # anywhere — they're inserted at the cursor's gap (shown by the red line).
            if self._wishlist_droppables(e, expand_dirs=False):
                e.setDropAction(Qt.DropAction.CopyAction)
                self._show_drop_line(self._drop_index(e))
                e.accept()
            else:
                self._hide_drop_line()
                e.ignore()
            return
        # A single .m3u dropped onto a deck imports the whole playlist into it;
        # several go into the free decks, one each.
        if self._dropped_m3us(e):
            e.setDropAction(Qt.DropAction.CopyAction)
            self._hide_drop_line()
            e.accept()
            return
        if not self.flat_mode and (self.dynamic or not self.row_meta
                                    or self._deck_adds_on_drop()):
            # Dynamic deck — or an EMPTY deck that this first drop turns dynamic,
            # or any deck of a player-only install. Drops BUILD the grid
            # (auto-fill rounds / extend heats) instead of replacing one slot,
            # so accept anywhere on the table.
            if self._can_dynamic_drop(e):
                e.setDropAction(Qt.DropAction.CopyAction)
                snap = self._dynamic_drop_row(e)
                if 0 <= snap < len(self.row_meta) and self.row_meta[snap]:
                    self._show_drop_row(snap)
                else:
                    self._hide_drop_line()
                e.accept()
            else:
                self._hide_drop_line()
                e.ignore()
            return
        if self.warmup:
            # Eintanzen / ETDS party list: a wish dragged in is INSERTED at the gap
            # under the cursor (red line) — the ─── rounds re-cut around it. Shift
            # replaces the title under the cursor instead.
            if (not self._wishlist_droppables(e, expand_dirs=False)
                    and self._droppable_path(e) is None):
                self._hide_drop_line()
                e.ignore()
                return
            e.setDropAction(Qt.DropAction.CopyAction)
            if self._warmup_replace_drop(e, row):
                self._show_drop_row(row)
            else:
                self._show_drop_line(self._drop_index(e))
            e.accept()
            return
        # Accept onto any heat slot — filled OR empty ("⚠ No song found") — but never
        # onto headers (meta is None) or flat theme rows.
        m = self.row_meta[row] if 0 <= row < len(self.row_meta) else None
        ok = (self._has_droppable(e) and m is not None and not m.theme)
        if ok:
            e.setDropAction(Qt.DropAction.CopyAction)
            self._show_drop_row(row)
            e.accept()
        else:
            self._hide_drop_line()
            e.ignore()

    def _drag_move_internal(self, e, row):
        """A drag inside this list: a dance section, a row reorder or a slot."""
        if self.dance_drag:
            # Highlight the dance section the dragged dance would move to.
            tgt = self._dance_at_row(row)
            if tgt is not None and tgt != self.dance_drag:
                hdr = (row if row in self.dance_hdr_rows
                       else self.row_dance_hdr.get(row, -1))
                if hdr is not None and hdr >= 0:
                    self._show_drop_row(hdr)
                e.setDropAction(Qt.DropAction.MoveAction)
                e.accept()
            else:
                self._hide_drop_line()
                e.ignore()
            return
        if self._supports_row_reorder() and self.drag_src_rows:
            e.setDropAction(Qt.DropAction.CopyAction)   # reorder within this list
            if self._drop_ctrl(e):
                # Ctrl held → SWAP with the target track (deck-style row
                # highlight) instead of moving to a gap.
                if self._swap_reorder_src(row) is None:
                    self._hide_drop_line()
                    e.ignore()
                    return
                self._show_drop_row(row)
            else:
                self._show_drop_line(self._drop_index(e))
            e.accept()
            return
        src = self._internal_drag_src()
        # _dynamic_drop_row: empty space below the grid snaps to the nearest
        # visible row instead of falling through as "no row".
        tgt = self._resolve_internal_drop(self._dynamic_drop_row(e), src)
        if self._internal_drop_ok(src, tgt):
            e.setDropAction(Qt.DropAction.CopyAction)
            self._show_drop_row(tgt)   # the RESOLVED slot, not the cursor row
            e.accept()
        else:
            self._hide_drop_line()
            e.ignore()

    def dropEvent(self, e):
        self._forget_drag()
        self._stop_autoscroll()
        self._hide_drop_line()
        row = self._event_row(e)
        src_tbl = e.source()
        if src_tbl is self:
            self._drop_internal(e, row)
            return
        if self.flat_mode:
            self._drop_on_wishlist(e, src_tbl)
            return
        # Several .m3u at once (the 🏆 tab's marked playlists) go into the free
        # decks, one each — what 📂 Import M3U does with several picked files.
        m3us = self._dropped_m3us(e)
        if len(m3us) > 1 and self.host.warmup_table() is not self:
            fan_out = self.host.import_m3u_multi_loader()
            if fan_out is not None:
                e.setDropAction(Qt.DropAction.CopyAction)
                e.accept()
                fan_out([str(p) for p in m3us])
                return
        # A single .m3u dropped onto a deck = IMPORT it into this deck (like 📂 Import),
        # detecting rounds / heats / dances — not a track-by-track append.
        m3u = self._dropped_m3u(e)
        if m3u is not None:
            host = self.host
            if host.warmup_table() is self:
                # The Eintanzen panel keeps a flat list — load the .m3u as one, not
                # as a round/heat import. It is recognised by BEING the panel, not
                # by `_warmup`: that flag is only raised once a list has been
                # loaded (an empty panel fell through to the deck import, which has
                # no grid here and left it blank) and it is raised on a player
                # deck too, which has its own loader below. Asked before
                # `plays_flat()`, true of a panel already holding a running order —
                # else the second file dropped on it would arrive as a deck and
                # lose the 🤸 title.
                load = host.warmup_m3u_loader()
            elif self.plays_flat():
                # Player-only install: the deck IS the running order, so the file
                # is one flat list — there is no draw in it to rebuild.
                load = host.player_list_m3u_loader()
            else:
                load = None
            load = load or host.import_m3u_loader()
            if load is not None:
                if not self.confirm_m3u_replaces(m3u):
                    e.ignore()
                    return
                e.setDropAction(Qt.DropAction.CopyAction)
                e.accept()
                load(self, m3u)
                return
        if self.host.warmup_table() is self and not self.row_meta.song_rows():
            # Rows dropped on the EMPTY panel open there as a party list, in the
            # order they came — what an .m3u dropped on it does. Below, an empty
            # table is a deck to plan, which sorted them into a grid.
            load = self.host.warmup_rows_loader()
            entries = self._collect_drop_entries(e) if load is not None else []
            if entries and load is not None:
                e.setDropAction(Qt.DropAction.CopyAction)
                e.accept()
                load(self, entries)
                self._move_from_drag_source(e, pre_planned=set())
                return
        if self._deck_adds_on_drop():
            # A deck of a player-only install: make it the flat running order —
            # empty or still showing a planned grid — then let the insert path
            # below place the dropped track where it was dropped.
            songs = self.row_meta.song_rows()
            nth = songs.index(row) if row in songs else None
            self.become_player_list()
            # The grid's row number means nothing in the running order: find the
            # title by its place in the playing order, which is kept (8.A). Off
            # a title, -1 leaves a Shift+drop an insert at the cursor gap.
            songs = self.row_meta.song_rows()
            row = songs[nth] if nth is not None and nth < len(songs) else -1
        elif (not self.flat_mode and not self.player_list
              and (self.dynamic or not self.row_meta)):
            self._drop_dynamic(e)
            return
        self._drop_static(e, row)

    def _drop_internal(self, e, row: int):
        """A drag from this table onto itself: a dance, a reorder, or a slot move."""
        # Dance-header drag: move the whole dance to the target section.
        if self.dance_drag:
            tgt = self._dance_at_row(row)
            if tgt is not None and tgt != self.dance_drag:
                e.setDropAction(Qt.DropAction.MoveAction)
                e.accept()
                self._reorder_dance(self.dance_drag, tgt)
            else:
                e.ignore()
            return
        # Wishlist / warm-up list: reorder its own rows. Ctrl held → SWAP the
        # dragged track with the one under the cursor; otherwise move it to the
        # gap shown by the red line. The reorder re-fills ONLY the rows that
        # actually changed (see _apply_song_reorder), so the scroll position
        # holds at the drop point and there's no full-table rebuild. It's still
        # deferred to the next event-loop tick (QTimer.singleShot(0)) so the
        # drag gesture ends immediately before the autosave/disk-write runs.
        if self._supports_row_reorder() and self.drag_src_rows:
            e.setDropAction(Qt.DropAction.CopyAction)
            e.accept()
            src_rows = list(self.drag_src_rows)   # cleared after drag.exec()
            drop_idx = self._drop_index(e)
            ctrl = self._drop_ctrl(e)
            tgt_row = row

            def _do():
                self.drag_src_rows = src_rows      # restore for the helpers
                try:
                    if ctrl:
                        self._swap_reorder(tgt_row)
                    elif self.warmup:
                        self._reorder_warmup(drop_idx)
                    else:
                        self._reorder_flat(drop_idx)
                finally:
                    self.drag_src_rows = []
            QTimer.singleShot(0, self, _do)
            return
        src = self._internal_drag_src()
        # _dynamic_drop_row: empty space below the grid snaps to the nearest
        # visible row instead of falling through as "no row".
        tgt = self._resolve_internal_drop(self._dynamic_drop_row(e), src)
        if src is not None and self._internal_drop_ok(src, tgt):
            e.setDropAction(Qt.DropAction.CopyAction)
            e.accept()
            # Multiple selected song rows → move the whole block, keeping each
            # track's heat offset from the anchor (single row keeps the old path).
            heats = self.row_meta.heat_rows()
            movable = [r for r in self.drag_src_rows if r in heats]
            if len(movable) > 1:
                self._move_rows_block(movable, tgt)
            else:
                self._move_or_swap_rows(src, tgt)
        else:
            e.ignore()

    def _drop_on_wishlist(self, e, src_tbl):
        """Files dropped onto a wishlist: insert at the gap, moved from their source."""
        # Wishlist: insert every dropped audio file at the cursor gap; expand
        # any dropped .m3u in place. The red drop line marked the spot.
        files = self._wishlist_droppables(e)
        if not files:
            e.ignore()
            return
        # A .m3u dropped onto an EMPTY wishlist names it after the file (keeping
        # the ⭐ Wishlist prefix): "⭐  Wishlist: <m3u name>".
        was_empty = self.rowCount() == 0
        m3u_drop = next((f for f in files
                         if f.suffix.lower() in PLAYLIST_SUFFIXES), None)
        e.setDropAction(Qt.DropAction.CopyAction)
        e.accept()
        ctrl = self._drop_ctrl(e)
        from_deck = (isinstance(src_tbl, PlaylistTable) and src_tbl is not self
                     and not src_tbl.flat_mode)
        from_wishlist = (isinstance(src_tbl, PlaylistTable) and src_tbl is not self
                         and src_tbl.flat_mode)
        moved = False
        with self._one_change_report():
            added = self.insert_drop_files(files, self._drop_index(e))
            if was_empty and added and m3u_drop is not None:
                self.host.name_after_playlist(m3u_drop.stem)
            # Both wishlist → wishlist AND deck → wishlist are a MOVE unless Ctrl is
            # held (then a copy). A deck source has its dragged slots emptied so the
            # track is taken OUT of the playlist and lands in the wishlist ("dragged
            # back").
            # Only the rows that landed leave: a title skipped on the duplicate
            # question stays in the source.
            landed = (self._rows_held_here(src_tbl, src_tbl.drag_src_rows)
                      if added and not ctrl and (from_wishlist or from_deck) else [])
            if landed and from_wishlist:
                moved = src_tbl.remove_rows(landed, select_after=True)
            elif landed and src_tbl.warmup:
                # No grid behind a warm-up list: an emptied row would be a hole
                # nothing fills, so the title leaves the list.
                moved = src_tbl.drop_running_order_rows(set(landed), select_after=True)
            elif landed:
                moved = src_tbl.clear_slots_at(set(landed), select_after=True)
        # A title an open playlist already plans is still dropped — the operator
        # put it here on purpose — and only named in the toast. (The drop used to
        # clean the wishlist against the playlists and took it straight out
        # again; 🧹 in the menu still does that by hand.) A deck → wishlist drop
        # is the title leaving that playlist, so it isn't counted.
        planned = 0
        if added and not from_deck:
            planned = self.host.count_in_playlists(self.drop_added)
        # Duplicates are auto-filtered by _not_yet_held, so `added` only counts
        # genuinely new tracks; tell the user when everything was a dup. A file
        # that couldn't be read at all is no dup: its message box said so.
        if added:
            msg = (i18n.t("⭐  Moved %d track(s) to the wishlist") if moved
                   else i18n.t("⭐  Added %d track(s) to the wishlist")) % added
            if planned:
                msg += i18n.t("  ·  ⚠ %d already in a playlist (duplicate)") % planned
            show_toast(self, msg)
        elif self.drop_held:
            show_toast(self, "⭐  Already in the wishlist — nothing added")

    @contextmanager
    def _one_change_report(self):
        """Hold this list's change report until the block is done, then give it
        once. The report snapshots the whole desk as one ↶ Undo step: given while
        a move is half done (here added, the source not yet emptied), that step
        would hold the title in both lists."""
        cb = self.change_cb
        asked = []
        self.change_cb = lambda: asked.append(True)
        try:
            yield
        finally:
            self.change_cb = cb
        if asked:
            self.notify_changed()

    def _drop_dynamic(self, e):
        """A dynamic deck (or an empty one going dynamic) builds or extends its grid."""
        # Dynamic deck, or an empty one going dynamic now: build/extend the grid.
        # A deck in free order is never one of them — emptied out, its next drop
        # would otherwise silently hand it a grid back.
        if not self._can_dynamic_drop(e):
            e.ignore()
            return
        e.setDropAction(Qt.DropAction.CopyAction)
        e.accept()
        pre_planned = self._planned_keys()
        with self._one_change_report():
            if self._dynamic_drop(e, self._dynamic_drop_row(e), replace=self._drop_ctrl(e)):
                return
            # dragging from another deck / wishlist is a MOVE
            self._move_from_drag_source(e, pre_planned=pre_planned)


    # ── A dropped title this list already holds: ask what it should do ──────────


    # ── Dance-header drag: reorder whole dance sections ─────────────────────────


    # ── Internal drag: move/swap a track between slots (e.g. across rounds) ─────


