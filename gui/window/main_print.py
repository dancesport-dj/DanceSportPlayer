"""🖨 The running order on paper: the HTML for it and the PDF it is written to.

Split off gui/window/main_import.py as a MainWindow mixin — what the desk hands the
chairman, and what the same builder makes of dropped .m3u files.
"""
import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QMarginsF,
    QSizeF,
)
from PySide6.QtGui import (
    QFont,
    QPageLayout,
    QPageSize,
    QPdfWriter,
    QTextDocument,
)
from PySide6.QtWidgets import (
    QDialog,
)

from gui.common import (
    open_with_default_app,
    sanitize_filename,
)
from gui.decks.running_order import Row
from gui.dialogs import (  # auto-resolved
    PrintExportDialog,
)
from gui.print_sheet import deck_print_html
from planner import i18n
from planner.config import OUTPUT_DIR, replacing_file
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from shared import ask

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.print")


class PrintMixin(MainWindowHost):
    """🖨 The printed running order: HTML per deck, then a PDF."""

    def _print_running_order(self):
        """🖨: export playlists as a PDF — one section per round, songs in play order
        with dance / heat / artist / title / album / BPM / length. A small dialog picks
        the source: the focused deck, every open deck, or .m3u/audio files dragged in."""
        dlg = PrintExportDialog(self, deck_count=len(self._visible_deck_tables()))
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        dlg.deleteLater()
        if not accepted:
            return
        mode = dlg.mode()
        if mode == "all":
            decks = [(self.deck(t).name or "Playlist",
                      t.row_meta.songs())
                     for t in self._visible_deck_tables()]
            decks = [(n, ms) for n, ms in decks if ms]
            default_name = "Playlists"
        elif mode == "dropped":
            decks = self._dropped_print_decks(dlg.dropped_paths())
            default_name = "Dropped"
        else:
            table = self._deckset.table
            metas = table.row_meta.songs()
            decks = [(self.deck(table).name or "Playlist", metas)] if metas else []
            default_name = self.deck(table).name or "Playlist"

        if not decks:
            ask.inform(self, "Print playlist",
                       "Nothing to print — no songs found.")
            return

        parts: list[str] = []
        for di, (name, metas) in enumerate(decks):
            if di:
                parts.append("<div style='page-break-before:always;'></div>")
            parts.extend(deck_print_html(name, metas))

        name = decks[0][0] if len(decks) == 1 else default_name
        self._write_print_pdf(parts, name)

    def _dropped_print_decks(self, paths: list) -> list:
        """Build (name, metas) sections from dragged-in .m3u/audio files: one section
        per dropped .m3u (its tracks in file order), plus a 'Dropped files' section for
        any raw audio. Metas are flat (no round/heat) so the print loop renders them as
        a single table."""
        if not self.library.lib or self.library.cache is None:
            return []
        decks: list[tuple] = []
        loose: list[Row] = []
        for p in paths:
            p = Path(p)
            if p.suffix.lower() in PLAYLIST_SUFFIXES:
                metas = [Row(entry=e, dance=getattr(e, "dance", ""))
                         for e in (self._external_entry(t)
                                   for t in self._m3u_track_paths(p)) if e]
                if metas:
                    decks.append((p.stem, metas))
            else:
                e = self._external_entry(p)
                if e:
                    loose.append(Row(entry=e, dance=getattr(e, "dance", "")))
        if loose:
            decks.append(("Dropped files", loose))
        return decks

    def _external_entry(self, path: Path):
        lib = self.library.lib
        return lib.entry_for(path, self.library.cache) if lib is not None else None

    def _write_print_pdf(self, parts: list, name: str):
        target = OUTPUT_DIR / (f"{time.strftime('%Y-%m-%d')}_"
                               f"{sanitize_filename(name)}.pdf")
        try:
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            # QPdfWriter empties its file when painting begins: a second print
            # on one day, or a write that dies half-way, would have left a
            # cut-off PDF where a whole one was. It writes to a temp file that
            # replaces the target once it is complete.
            with replacing_file(target) as tmp:
                writer = QPdfWriter(str(tmp))
                writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
                writer.setPageMargins(QMarginsF(12, 12, 12, 12),
                                      QPageLayout.Unit.Millimeter)
                # 96 dpi: the document lays out in CSS-pixel terms, so the 100%-
                # wide table really spans the printable width (at the default
                # 1200 dpi it rendered into a tiny corner of the page).
                writer.setResolution(96)
                doc = QTextDocument()
                font = QFont("Segoe UI")
                font.setPointSize(11)
                doc.setDefaultFont(font)
                doc.setHtml("".join(parts))
                doc.setPageSize(QSizeF(writer.width(), writer.height()))
                doc.print_(writer)
                del writer   # closes the file before it is swapped in
        except Exception as exc:
            ask.error(self, "Print playlist",
                      i18n.t("Could not write the PDF:\n%s") % exc)
            return
        self.statusBar().showMessage(i18n.t("🖨 Playlist saved — %s") % target.name)
        if ask.confirm(self, "Print playlist",
                i18n.t("Playlist saved as\n%s\n\nOpen it now?") % target.name):
            # The shared helper, not os.startfile: off Windows that attribute
            # does not exist at all and the AttributeError would sail straight
            # past an `except OSError`.
            open_with_default_app(target, self)
