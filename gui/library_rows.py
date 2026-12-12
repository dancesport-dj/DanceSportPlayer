"""What the library pane's rows do: their tooltips, the ★ and tag cells, a
click, a double-click and the context menu, the tag editor and rescan, and
▶ playing a row and skipping from it.

Mixin of LibraryBrowser, split off gui.library_browser.
"""
import html
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMenu

from gui.common import bpm_tooltip, dblclick_action, entry_tooltip, open_in_default_player, reveal_in_explorer
from gui.library_columns import (
    LIB_COL_ADDED,
    LIB_COL_ALBUM,
    LIB_COL_ARTIST,
    LIB_COL_BPM,
    LIB_COL_CLASS,
    LIB_COL_COMMENT,
    LIB_COL_CREATED,
    LIB_COL_CUSTOM,
    LIB_COL_DANCE,
    LIB_COL_FILE,
    LIB_COL_LAST_PLAYED,
    LIB_COL_MODIFIED,
    LIB_COL_PLAY,
    LIB_COL_RATING,
    LIB_COL_TITLE,
    LIB_COL_YEAR,
)
from gui.library_parts import LibTable, PreviewColumnMixin
from gui.table.star_rating import RATING_ROLE
from gui.table.table_menu import with_key
from planner import i18n
from planner.models import MusicEntry
from planner.playlist.planned import path_key
from shared.plain_text import plain_tip
from shared.widgets import show_toast

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget as WidgetHost
else:
    WidgetHost = object


# 🏷 The editor's field a double-click on a column opens on (TagEditDialog's
# `focus`); the dance is read from the genre tag.
LIB_TAG_FIELDS = {LIB_COL_DANCE: "genre", LIB_COL_ARTIST: "artist", LIB_COL_TITLE: "title",
                   LIB_COL_CLASS: "classes", LIB_COL_CUSTOM: "custom", LIB_COL_ALBUM: "album",
                   LIB_COL_COMMENT: "comment"}


def cell_tooltip(e: MusicEntry, col: int) -> str:
    """The hover text of a library column for one title, past the ▶ and
    the ♊ mark ('' = none). The ✨ Ask AI result table shares it."""
    if col in (LIB_COL_ARTIST, LIB_COL_TITLE):
        return entry_tooltip(e)
    if col == LIB_COL_BPM:
        return bpm_tooltip(e)
    if col == LIB_COL_CLASS:
        return (i18n.t("Class tags from the MP3 comment field")
                if getattr(e, "classes_ok", None) else "")
    if col == LIB_COL_ADDED:
        return i18n.t("When the library first saw the file (the date it was imported)")
    if col == LIB_COL_CREATED:
        return i18n.t("When the file was created on disk (a copied file gets a new creation time)")
    if col == LIB_COL_LAST_PLAYED:
        return i18n.t(
            "Newest playlist carrying this track" if getattr(e, "last_played", None)
            else "Never played" if not (e.popularity or 0)
            else "Played, but none of those playlists is dated")
    if col == LIB_COL_CUSTOM:
        return plain_tip(e.custom)
    if col == LIB_COL_FILE:
        return plain_tip(e.path)
    if col == LIB_COL_COMMENT:
        return plain_tip(getattr(e, "tag_comment", None))
    if col == LIB_COL_MODIFIED:
        return i18n.t("When the file was last written, tag edits included")
    if col == LIB_COL_YEAR:
        return i18n.t("Year from the MP3 tag; the file name only when the tag has none")
    return ""


class LibraryRowsMixin(PreviewColumnMixin, WidgetHost):
    """The rows of the library pane."""

    # built by LibraryBrowser
    # Narrower than PreviewColumnMixin's QTableWidget: built once, never reassigned.
    table: LibTable  # pyright: ignore[reportIncompatibleVariableOverride]
    entries: list[MusicEntry]
    by_path: dict[str, MusicEntry]
    marked: set

    row_entries: list[MusicEntry]

    if TYPE_CHECKING:
        def _rows_by_path_key(self) -> dict[str, list[int]]: ...

    def _cell_tooltip(self, row: int, col: int) -> str:
        """The hover text of one cell, built when the mouse rests on it ('' =
        none, Qt then shows the table's own help)."""
        e = self.by_path.get(str(self.row_path(row))) if 0 <= row < self.table.rowCount() else None
        if e is None:
            return ""
        if col == LIB_COL_PLAY:
            return i18n.t("Play / stop this track")
        if col == LIB_COL_TITLE and path_key(e.path) in self.marked:
            # Joined inside the markup: Qt decides rich or plain from the
            # first line, and a plain one showed the rest as raw tags (10.A).
            head = i18n.t("♊ The same music is planned from another folder")
            return "<p>" + html.escape(head) + "</p>" + entry_tooltip(e)
        return cell_tooltip(e, col)

    def _put_tag_cells(self, row: int, e: MusicEntry):
        """The ★ and Custom cells of one row (the ★ delegate paints RATING_ROLE)."""
        model = self.table.model()
        stars = int(getattr(e, "rating", 0) or 0)
        i = model.index(row, LIB_COL_RATING)
        model.setData(i, stars, Qt.ItemDataRole.UserRole)
        model.setData(i, stars, RATING_ROLE)
        model.setData(model.index(row, LIB_COL_CUSTOM), e.custom or "")

    def _on_star_clicked(self, index, stars: int):
        """★ clicked: MainWindow owns the library and the cache and stores the
        rating, then hands the changed paths back through `show_tag_cells`."""
        set_rating = getattr(self.window(), "_set_entry_rating", None)
        path = self.row_path(index.row())
        if path is None or set_rating is None:
            return
        entry = self.by_path.get(str(path))
        if entry is not None:
            set_rating(entry, stars)

    def show_tag_cells(self, paths):
        """Repaint the ★ and Custom cells of the rows showing `paths` — two
        cells each, not a rebuild of the whole pane on every click, and no
        walk over every row to find them."""
        rows_of = self._rows_by_path_key()
        written = self.table.rowCount()
        for p in paths:
            for r in rows_of.get(path_key(p), ()):
                if r < written:   # the chunked fill writes it with today's tags
                    self._put_tag_cells(r, self.row_entries[r])

    def _on_double_click(self, row: int, col: int):
        if col == LIB_COL_PLAY:   # the click handler above already toggled this row
            return
        if col == LIB_COL_RATING:   # two quick star clicks, not "open the file"
            return
        path = self.row_path(row)
        if not path:
            return
        action = dblclick_action()
        if action == "external":
            self._open_external(path)
        elif action == "tags":
            self._edit_tags({str(path)}, LIB_TAG_FIELDS.get(col))

    def row_path(self, row: int) -> Path | None:
        it = self.table.item(row, LIB_COL_PLAY)
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def _open_external(self, path: Path):
        """Hand the file to the system's default audio player.

        Through the shared helper, not os.startfile: that one does not exist off
        Windows, and it raises AttributeError rather than the OSError this used
        to catch — an uncaught crash instead of a shrug.
        """
        open_in_default_player(path, self)

    def _on_context_menu(self, event):
        row = self.table.rowAt(event.pos().y())
        path = self.row_path(row) if row >= 0 else None
        if not path:
            return
        menu = QMenu(self.table)
        copy_act = menu.addAction("📋  Copy file path")
        reveal_act = menu.addAction("📂  Show in Explorer")
        open_act = menu.addAction("🎧  Open in external player")
        retag_act = menu.addAction("🏷  Re-read MP3 tags")
        # Inside a selection the editor takes the whole selection, outside it
        # only the row under the mouse — the decks' rule.
        sel = self._shown_selected_rows()
        rows = sorted(sel) if row in sel else [row]
        edit_paths = {str(p) for p in map(self.row_path, rows) if p}
        edit_act = menu.addAction(with_key(
            i18n.t("🏷  Edit tags of %d tracks…") % len(edit_paths)
            if len(edit_paths) > 1 else "🏷  Edit tags…", "Ctrl+T"))
        menu.addSeparator()
        # Every cache of 🧱 Build ALL, for these tracks only; it asks whether
        # the lyrics come too.
        caches_act = menu.addAction(
            i18n.t("🧱  Build all caches for %d tracks…") % len(edit_paths)
            if len(edit_paths) > 1 else i18n.t("🧱  Build all caches for this track…"))
        lyrics_act = menu.addAction(with_key("📝  Show lyrics…", "Ctrl+L"))
        # A file from anywhere, not this row: it replaced the drop box under
        # the Planning panel (Marcel, 2026-12-12).
        similar_act = None
        if self._window_call("similar_to_file_offered"):
            menu.addSeparator()
            similar_act = menu.addAction("🔎  Similar to a file…")
        chosen = menu.exec(event.globalPos())
        if chosen is copy_act:
            QApplication.clipboard().setText(str(path))
            show_toast(self, "📋  Path copied to clipboard")
        elif chosen is reveal_act:
            reveal_in_explorer(path, self)
        elif chosen is open_act:
            self._open_external(path)
        elif chosen is retag_act:
            self._rescan_tags(path)
        elif chosen is edit_act:
            self._edit_tags(edit_paths)
        elif chosen is caches_act:
            self._window_call("_build_caches_for", [Path(p) for p in sorted(edit_paths)])
        elif chosen is lyrics_act:
            self._show_lyrics_of(row)
        elif chosen is not None and chosen is similar_act:
            self._window_call("find_similar_to_picked_file")

    def _shown_selected_rows(self) -> set[int]:
        """The selected rows a filter has not hidden."""
        return {ix.row() for ix in self.table.selectedIndexes()
                if not self.table.isRowHidden(ix.row())}

    def _edit_selected_tags(self) -> None:
        """🏷 Ctrl+T: the tags of the selected titles, as in the decks."""
        paths = {str(p) for p in map(self.row_path, sorted(self._shown_selected_rows())) if p}
        if paths:
            self._edit_tags(paths)

    def _show_lyrics_of(self, row: int) -> None:
        """📝 The lyrics of `row`, from the menu or Ctrl+L."""
        path = self.row_path(row)
        if path:
            self._window_call("_show_lyrics", Path(path))

    def _window_call(self, name: str, *args):
        """A MainWindow action on these rows, and its answer; a pane outside
        it has none."""
        action = getattr(self.window(), name, None)
        return action(*args) if action is not None else None

    def _rescan_tags(self, path: Path):
        """🏷 Re-read one file's ID3 tags. MainWindow owns the library and the
        cache, and its re-read feeds every pane back through `set_entries` — so
        a row whose new dance or takt drops it out of the active filter goes
        away here, which is the correct answer."""
        rescan = getattr(self.window(), "_rescan_entry_tags", None)
        if rescan is None:
            return
        entry = self.by_path.get(str(path))
        if entry is not None:
            rescan(entry)

    def _edit_tags(self, paths: set, focus=None):
        """🏷 Open the window's tag editor on these rows, on the `focus` field
        if one is named. The window stores the edit and feeds every pane back
        through `set_entries`."""
        edit_tags = getattr(self.window(), "_edit_entry_tags", None)
        if edit_tags is None:
            return
        entries = [e for e in self.entries if str(e.path) in paths]
        if entries:
            edit_tags(entries, focus=focus)

    def _start_row(self, row: int):
        it = self.table.item(row, LIB_COL_PLAY)
        path = it.data(Qt.ItemDataRole.UserRole) if it else None
        if it is not None and path:
            self.on_playback_stopped()
            it.setText("■")
            self.playRequested.emit(path, row)

    def current_play_row(self) -> int:
        """Visual row currently marked ■ (playing), -1 when none."""
        model = self.table.model()
        # Qt's own search: a Python item() per row is 0.14 s over 54 000 rows.
        hit = model.match(model.index(0, LIB_COL_PLAY), Qt.ItemDataRole.DisplayRole, "■", 1,
                          Qt.MatchFlag.MatchExactly)
        return hit[0].row() if hit else -1

    def skip(self, step: int) -> bool:
        """⏮/⏭ while previewing from the library: play the previous / next
        visible (filtered + sorted) row. Returns False when nothing is
        playing here or the edge of the list is reached."""
        row = self.current_play_row()
        if row < 0:
            return False
        nrow = row + step
        while 0 <= nrow < self.table.rowCount() and self.table.isRowHidden(nrow):
            nrow += step   # a row the filter hides is not "next"
        if not (0 <= nrow < self.table.rowCount()):
            return False
        self._start_row(nrow)
        item = self.table.item(nrow, LIB_COL_ARTIST)
        if item:
            self.table.scrollToItem(item)
        return True
