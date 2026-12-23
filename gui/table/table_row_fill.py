"""Filling one song row of the grid: title, class, length and its warnings,
the flags and tooltips, and the row's buttons.

Split off gui.table.playlist_table, whose PlaylistTable composes it.
"""

import html
from typing import TYPE_CHECKING, NamedTuple

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QTableWidgetItem

from gui.common import (
    C_DEFAULT,
    C_LEN_WARN_FG,
    C_NEW_FG,
    C_POP_FG,
    C_SIM_FG,
    C_WARN_FG,
    bpm_tooltip,
    display_title,
    entry_tooltip,
    fmt_track_secs,
)
from gui.decks.running_order import Row
from gui.table.row_buttons import BUTTON_ROLE, LOOK_ROLE, PATH_ROLE
from gui.table.star_rating import RATING_ROLE
from gui.table.table_load import C_MISSING_BG
from gui.table.table_play_start import missing_tip
from planner import i18n
from planner.lyrics.kids import KID_COLUMN
from planner.music.parsing import fmt_bpm
from planner.playing import play_counts
from planner.playlist.checks import FLAG_EDGE_SILENCE
from planner.terms import dance_name
from shared.columns import (
    COL_ALBUM,
    COL_ARTIST,
    COL_BPM,
    COL_CLASS,
    COL_COMMENT,
    COL_CUSTOM,
    COL_DANCE,
    COL_FILE,
    COL_HEAT,
    COL_KIDS,
    COL_LEN,
    COL_PLAY,
    COL_PLAYS,
    COL_POP,
    COL_RATING,
    COL_REGEN,
    COL_TITLE,
)

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object
from shared.plain_text import plain_tip

# "Marked for potential replace" (dynamic decks): a light-orange row underlay and
# an orange title — no ❗, which belongs to a missing file alone.
C_MARK_BG = QColor(255, 224, 178)


C_MARK_FG = QColor(216, 96, 24)


# 📌 Pinned: the orange mark's look in lila. The title sits out the round's ↻
# and the dance's ↺ re-rolls.
C_PIN_BG = QColor(231, 214, 247)


C_PIN_FG = QColor(122, 63, 176)


# 📨 A title a guest asked for: a lavender ground under its row, a bluer lila
# than 📌's (owner's pick, 2026-12-20).
C_WISH_BG = QColor(221, 216, 251)


# Live Check-Music mark: a row whose track (play length / takt) or round
# (heat-tempo spread) has an issue stays RED until the issue is resolved.
C_ISSUE_BG = QColor(255, 183, 183)


class RowLook(NamedTuple):
    """What a song row shows beside its title's tags, 🔁 plays and 🧒 mark: those
    repaint their cells themselves when they change."""
    slot: tuple
    backup_n: int
    multi: bool
    dance_text: str
    dance_class: str
    missing: bool
    marked: bool
    pinned: bool
    wished: bool
    issue_text: str | None
    resume_ms: int | None
    sim: float | None
    length: tuple[int, bool, int]
    popularity: int
    bpm: int | None
    features: int                 # id(): the measured features, for the tooltip


class RowFillMixin(PlaylistTableHost):
    """Filling one song row: its cells, flags, tooltips and buttons."""

    def fill_song_row(self, row: int, meta: Row, bg: QColor):
        dance = meta.dance
        h_idx = meta.h_idx
        multi = meta.multi
        entry = meta.entry
        dance_class = self.dance_class

        def cell(col, text, fg=C_DEFAULT,
                 align=Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft):
            it = QTableWidgetItem(str(text))
            it.setBackground(bg)
            it.setForeground(fg)
            it.setTextAlignment(align)
            it.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsDragEnabled
            )
            self.setItem(row, col, it)
            return it

        ctr = Qt.AlignmentFlag.AlignCenter
        is_backup = meta.backup
        look = self.row_look(row, meta)
        sim, missing, marked, pinned = look.sim, look.missing, look.marked, look.pinned
        # Live Check-Music issue (play length / takt / round tempo spread): the
        # row stays RED until the issue is resolved. Red outranks the orange
        # replace-mark; a genuinely missing file keeps its own styling.
        issue_text = look.issue_text
        if missing:
            bg = C_MISSING_BG
        elif issue_text:
            bg = C_ISSUE_BG
        elif marked and not missing:
            bg = C_MARK_BG
        elif look.wished:
            bg = C_WISH_BG
        elif pinned:
            bg = C_PIN_BG

        # Dance column (also holds path for drag)
        cell(COL_DANCE, "" if is_backup else look.dance_text)

        # Heat column
        if is_backup:
            cell(COL_HEAT, f"↳ backup {meta.backup_n or ''}".rstrip(), align=ctr)
        elif meta.warmup:
            cell(COL_HEAT, self.player_heat_text.get(row, ""), align=ctr)
        else:
            cell(COL_HEAT, f"Heat {h_idx + 1}" if multi else "", align=ctr)

        if entry:
            pin = "📌 " if pinned else ""
            shown = display_title(entry)
            title_txt = ("    " + pin + shown[:61]) if is_backup else pin + shown[:65]
            resume_ms = look.resume_ms
            if resume_ms:
                title_txt += f"   ↩ {fmt_track_secs(resume_ms // 1000)}"
            cell(COL_TITLE, title_txt,
                 fg=(C_WARN_FG if missing else C_MARK_FG if marked
                     else C_PIN_FG if pinned
                     else C_NEW_FG if is_backup else C_DEFAULT))
            # Hover the title → same rich track description as the Similar-Tracks window.
            title_it = self.item(row, COL_TITLE)
            if title_it is not None and self.wish_icon is not None and look.wished:
                title_it.setIcon(self.wish_icon)      # 📨 a guest asked for it
            if title_it is not None:
                if missing:
                    title_it.setToolTip(plain_tip(
                        i18n.t("⚠ File not found on disk:\n%s") % entry.path))
                else:
                    tip = self._title_tooltip(entry, sim, resume_ms, marked, issue_text)
                    title_it.setToolTip(tip)

            cell(COL_ARTIST, getattr(entry, "tag_artist", None) or "")
            artist_it = self.item(row, COL_ARTIST)
            if artist_it is not None:
                artist_it.setToolTip(entry_tooltip(entry))

            bpm_s = fmt_bpm(entry.bpm, dance, dance_class).strip()
            bpm_fg = QColor(200, 130, 80) if bpm_s.endswith("*") else C_DEFAULT
            cell(COL_BPM, bpm_s, fg=bpm_fg, align=ctr).setToolTip(bpm_tooltip(entry))

            self._fill_length_cell(cell, entry, look.length, ctr)

            if entry.popularity:
                cell(COL_POP, f"★{entry.popularity}", fg=C_POP_FG, align=ctr)
            else:
                cell(COL_POP, i18n.t("✦new"), fg=C_NEW_FG, align=ctr)

            self._fill_class_cell(cell, entry, sim, ctr)
            cell(COL_RATING, "").setData(RATING_ROLE, entry.rating or 0)
            custom_it = cell(COL_CUSTOM, entry.custom or "")
            if entry.custom:
                custom_it.setToolTip(plain_tip(entry.custom))
            cell(COL_FILE, entry.title or "").setToolTip(plain_tip(entry.path))
            cell(COL_ALBUM, getattr(entry, "tag_album", None) or "")
            comment = getattr(entry, "tag_comment", None) or ""
            cell(COL_COMMENT, comment).setToolTip(plain_tip(comment))
            plays = play_counts.count(entry.path)
            cell(COL_PLAYS, str(plays) if plays else "", align=ctr)
            cell(COL_KIDS, KID_COLUMN.mark(entry.path), align=ctr)
        else:
            cell(COL_TITLE, "⚠  No song found", fg=C_WARN_FG)
            for c in (COL_ARTIST, COL_BPM, COL_LEN, COL_POP, COL_CLASS, COL_RATING,
                      COL_CUSTOM, COL_FILE, COL_ALBUM, COL_COMMENT, COL_PLAYS, COL_KIDS):
                cell(c, "")

        self._fill_row_buttons(row, meta, bg, missing, marked)

        self.setRowHeight(row, self.song_row_height)
        # Fresh items: the colours saved off the old ones are no one's now, and
        # left in place they would keep this row from greying again.
        for c in range(self.columnCount()):
            self.played_saved.pop((row, c), None)
            self.find_saved.pop((row, c), None)
        self._grey_row_if_played(row, meta)
        meta.drawn = (entry, look)

    def row_look(self, row: int, meta: Row) -> RowLook:
        """What the song row `row` has to show now."""
        entry = meta.entry
        path = meta.path_str
        missing, marked, pinned = self._row_flags(entry)
        return RowLook(
            slot=meta.slot(), backup_n=meta.backup_n, multi=meta.multi,
            dance_text=self._dance_cell_text(meta), dance_class=self.dance_class,
            missing=missing, marked=marked, pinned=pinned,
            wished=entry is not None and path in self.wish_marks,
            issue_text=(self.issue_slots.get(meta.issue_key())
                        if entry is not None else None),
            resume_ms=self.resume_marks.get(path) if entry is not None else None,
            sim=(self.suggester.similarity(entry, meta.round_name)
                 if entry and self.suggester else None),
            length=self._length_look(row, entry),
            popularity=entry.popularity if entry is not None else 0,
            bpm=entry.bpm if entry is not None else None,
            features=id(getattr(entry, "features", None)))

    def _fill_class_cell(self, cell, entry, sim, ctr):
        """Class column: ≈ for a sound-alike, then the classes it suits."""
        cls_parts = []
        if sim is not None and sim >= 0.7:
            cls_parts.append("≈")
        if entry.classes_ok:
            cls_parts.append(f"[{','.join(entry.classes_ok)}]")
        cls_fg = C_SIM_FG if cls_parts and cls_parts[0] == "≈" else C_DEFAULT
        cell(COL_CLASS, " ".join(cls_parts), fg=cls_fg, align=ctr)

    def _row_flags(self, entry):
        """What colours this title's row: missing file, replace mark, 📌 pin."""
        # Flag tracks whose file has vanished from disk since the playlist was made
        # (moved / deleted / drive offline) — red title + a red ❗ in the last column.
        # Found on another drive or under 🧭's search folders, it plays from there.
        missing = bool(entry) and not self.host.file_seen_there(entry.path)
        # "Marked for potential replace": orange row underlay + an orange title.
        # A genuinely missing file wins the styling (its red ❗ is the more urgent flag).
        marked = bool(entry is not None and getattr(entry, "path", None)
                      and str(entry.path) in self.marked_paths)
        # 📌 Pinned: the same look in lila, below the orange mark.
        pinned = bool(entry is not None and getattr(entry, "path", None)
                      and str(entry.path) in self.pinned_paths)
        return missing, marked, pinned

    def _title_tooltip(self, entry, sim, resume_ms, marked, issue_text):
        """The title's hover text, with the resume / mark / issue notes on top."""
        tip = entry_tooltip(entry, sim, "Similarity")
        if resume_ms:
            tip = ("<div style='color:#2e9e5b'><b>"
                   + i18n.t("↩ Left at %s — starts there again")
                   % fmt_track_secs(resume_ms // 1000)
                   + "</b></div><hr>" + tip)
        if marked:
            # Same HTML treatment as the ⚠ issue block below — the
            # base tooltip is rich text, plain \n prefixes mangle it.
            tip = ("<div style='color:#d86018'><b>"
                   + i18n.t("🔁 Marked for potential replace  (Ctrl+M to toggle)")
                   + "</b></div><hr>" + tip)
        if issue_text:
            # The base tooltip is rich text (<div>…</div>) — the
            # issue lines must be an HTML block too, or Qt mangles
            # the layout (plain \n text glued above the div).
            issue_html = "<br>".join(
                "⚠ " + html.escape(line)
                for line in issue_text.split("\n"))
            tip = (f"<div style='color:#c62828'><b>{issue_html}"
                   "</b></div><hr>" + tip)
        return tip

    def _length_look(self, row: int, entry) -> tuple[int, bool, int]:
        """(seconds it plays, long silence trimmed, configured play length)."""
        secs = int(getattr(entry, "duration", 0) or 0)
        if not secs:
            return 0, False, 0
        play = self.play_secs_cb(entry) if self.play_secs_cb else None
        play_secs = int(play) if play is not None else secs
        # Red is for an edge long enough to notice on the floor, not for
        # every file with a couple of seconds of room tone (which is
        # most of them). The tooltip still reports any trim.
        edge = self.edge_silence_cb(entry) if self.edge_silence_cb else 0.0
        meta = self.row_meta.at(row)
        limit = (self.short_secs_cb(meta.dance if meta is not None else "",
                                    self.round_at(row))
                 if self.short_secs_cb else 0)
        return play_secs, play_secs != secs and edge >= FLAG_EDGE_SILENCE, limit

    def _fill_length_cell(self, cell, entry, length: tuple[int, bool, int], ctr):
        """The ⏱ cell: the length, amber when it plays short or trims long silence."""
        secs = int(getattr(entry, "duration", 0) or 0)
        if secs:
            play_secs, flagged, limit = length
            trimmed = play_secs != secs
            too_short = bool(limit) and play_secs < limit
            # Orange, not red: red in this table is a file that is MISSING,
            # and a track that merely ends early is not that. Both length
            # warnings share the amber; the tooltip says which one fired.
            fg = C_LEN_WARN_FG if (flagged or too_short) else C_DEFAULT
            len_it = cell(COL_LEN, fmt_track_secs(secs), fg=fg, align=ctr)
            tips = []
            if trimmed:
                tips.append(
                    i18n.t("Plays %s — the stillness at the edges of the file is skipped")
                    % fmt_track_secs(play_secs))
            if too_short:
                tips.append(i18n.t("Shorter than the configured play length (%s)")
                            % fmt_track_secs(limit))
            if tips:
                len_it.setToolTip("\n".join(tips))
        else:
            cell(COL_LEN, "", align=ctr)

    def _fill_row_buttons(self, row: int, meta, bg: QColor, missing: bool, marked: bool):
        """The ▶ and ↺ cells, or ❗ where the file is gone."""
        entry = meta.entry
        ctr = Qt.AlignmentFlag.AlignCenter
        # ── Play button ── (painted by RowButtonDelegate; a click reads its row
        # off the index then, so a row removed above never plays the wrong track)
        def cell_button(col, glyph, look, tip=""):
            it = QTableWidgetItem()
            it.setData(BUTTON_ROLE, glyph)
            it.setData(LOOK_ROLE, look)
            it.setBackground(bg)                # the row's tint runs under the button
            if tip:
                it.setToolTip(tip)
            it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.setItem(row, col, it)
            return it

        if self.cellWidget(row, COL_REGEN) is not None:   # a header's ↺ held the cell
            self.removeCellWidget(row, COL_REGEN)
        # Playing mode hides the ↺ column — the ▶ is what stays on screen, and
        # it could not play the file anyway. One ❗ per row, so ↺ then stays ↺.
        missing_on_play = missing and bool(self.play_cb)
        if missing_on_play:
            cell_button(COL_PLAY, "❗", "missing",
                   missing_tip(entry.path)).setData(PATH_ROLE, entry.path)
        elif entry and self.play_cb:
            cell_button(COL_PLAY, "▶", "plain").setData(PATH_ROLE, entry.path)
        else:
            cell_button(COL_PLAY, "▶", "off")

        # ── Regenerate button ── (a flat Wishlist has no rounds to re-roll from)
        if not self.flat_mode:
            if self.party_swap():
                dname = dance_name(meta.dance, meta.dance) or "title"
                regen_hint = (i18n.t("↺ click to swap it with a %s from the end "
                                     "of the list") % dname)
            else:
                regen_hint = i18n.t("↺ click to re-roll a replacement")
            if missing and not missing_on_play:
                cell_button(COL_REGEN, "❗", "missing",
                       i18n.t("⚠ File not found on disk:\n%s") % entry.path
                       + "\n\n" + regen_hint)
            elif marked:
                # The orange row is the mark — a ❗ here read like a missing file.
                cell_button(COL_REGEN, "↺", "plain",
                       i18n.t("🔁 Marked for potential replace  "
                              "(Ctrl+M to toggle)") + "\n" + regen_hint)
            elif self.party_swap():
                cell_button(COL_REGEN, "↺", "plain",
                       i18n.t("Swap with a %s from the end of the list — a "
                              "leftover that fits no round first; clicked again, "
                              "one from the bottom 30%% as well  (Ctrl+R / Ctrl+N)")
                       % dname)
            else:
                cell_button(COL_REGEN, "↺", "plain",
                       "Re-roll this song — best timbre match first  (Ctrl+R / Ctrl+N)")
        elif missing and not missing_on_play:
            # Flat list (wishlist / Eintanzen) has no ↺ button — mark the dead file
            # with a red ❗ in the last column instead.
            warn = QTableWidgetItem("❗")
            warn.setBackground(bg)
            warn.setForeground(C_WARN_FG)
            warn.setTextAlignment(ctr)
            warn.setToolTip(plain_tip(
                i18n.t("⚠ File not found on disk:\n%s") % entry.path))
            warn.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.setItem(row, COL_REGEN, warn)
