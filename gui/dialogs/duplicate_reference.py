"""The reference-base tab of the duplicate-resolve dialog: one reference .m3u
and the tournament files it is compared against, the comparison run, its
overview, and the export of the reference without the hard duplicates.

Split off gui.dialogs.duplicate_dialog as a mixin of DuplicateResolveDialog.
"""
import logging
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gui.drop_widgets import DroppedFilesList, MultiFileDropZone
from gui.workers import adopt_running
from planner import i18n
from planner.config import replacing_text
from planner.dances import TOURNAMENT_ORDER
from planner.music.parsing import detect_bpm, detect_dance
from planner.playlist.m3u import m3u_encoding, m3u_suffix
from planner.playlist.planned import path_key
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from shared import ask
from shared.plain_text import plain_label, plain_tip

if TYPE_CHECKING:
    from PySide6.QtWidgets import QDialog as DialogHost
else:
    DialogHost = object

log = logging.getLogger("dancesport.gui")

# Tournament dance order for the reference-base export; the codes are the real ones from
# planner/dances.py, and the export's sort question lists them as its legend.


class ReferenceTabMixin(DialogHost):
    """Tab 3 of DuplicateResolveDialog, the reference base."""

    ref_clean_factory: Callable | None

    if TYPE_CHECKING:
        @staticmethod
        def _section_heading(text: str) -> QLabel: ...
        def _update_tab_action(self, *_) -> None: ...

    # ── Tab 3 — reference base (export unused) ────────────────────────────────
    def _build_reference_tab(self) -> QWidget:
        """Tab 3 — the old TurnierCheck 'Referenzbasis': drop one reference .m3u and the
        tournament files it should be compared against, then export the reference minus
        every hard (byte-identical) duplicate that already appears in the tournament
        files. Paso Doble is left untouched (excluded from the comparison)."""
        w = QWidget()
        lyt = QVBoxLayout(w)
        info = QLabel(
            "Drop a <b>reference playlist</b> (.m3u) and the <b>tournament files</b> "
            "(.m3u playlists or audio) below. The reference is compared against the "
            "tournament tracks and every <b>hard duplicate</b> (byte-identical audio) is "
            "removed; the leftover <b>unused</b> tracks are exported to a new .m3u. "
            "<span style='color:#666'>Paso Doble is excluded from the comparison and "
            "always kept.</span>")
        info.setWordWrap(True)
        lyt.addWidget(info)

        lyt.addWidget(self._section_heading("📌  Reference base (single .m3u)"))
        self.ref_zone = MultiFileDropZone()
        self.ref_zone.filesDropped.connect(self._on_ref_dropped)
        lyt.addWidget(self.ref_zone)
        self.ref_lbl = plain_label("No reference playlist yet.")   # later holds a file name
        self.ref_lbl.setStyleSheet("color:#556; font-size:11px;")
        lyt.addWidget(self.ref_lbl)

        lyt.addWidget(self._section_heading("🎯  Tournament files (compared against)"))
        self.ref_tour_zone = MultiFileDropZone()
        self.ref_tour_zone.filesDropped.connect(
            lambda ps: self.ref_tour_files.add_paths(ps))
        lyt.addWidget(self.ref_tour_zone)
        self.ref_tour_files = DroppedFilesList(clear_hook=self._reset_reference_base)
        self.ref_tour_files.changed.connect(self._on_ref_inputs_changed)
        lyt.addWidget(self.ref_tour_files)

        self.ref_pbar = QProgressBar()
        self.ref_pbar.setVisible(False)
        lyt.addWidget(self.ref_pbar)

        self.ref_compare_btn = QPushButton("🔍  Compare")
        self.ref_compare_btn.setEnabled(False)
        self.ref_compare_btn.clicked.connect(self._on_ref_compare)
        lyt.addWidget(self.ref_compare_btn)

        self.ref_summary = QLabel("")
        self.ref_summary.setWordWrap(True)
        lyt.addWidget(self.ref_summary)

        # Overview of what the export will drop / keep — a playlist-style table,
        # shown after a comparison.
        self.ref_overview = QTableWidget(0, 5)
        self.ref_overview.setHorizontalHeaderLabels(["", "Dance", "Title", "Takt", "File"])
        self.ref_overview.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.ref_overview.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.ref_overview.setAlternatingRowColors(True)
        self.ref_overview.verticalHeader().setVisible(False)
        hh = self.ref_overview.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.ref_overview.setVisible(False)
        lyt.addWidget(self.ref_overview, stretch=1)

        # Export action lives on the dialog's bottom button row (see _update_tab_action).
        lyt.addStretch(0)
        return w

    def _on_ref_dropped(self, paths: list):
        m3us = [p for p in paths if str(p).lower().endswith(PLAYLIST_SUFFIXES)]
        if not m3us:
            ask.warn(self, "Reference base",
                     "The reference base must be a single .m3u playlist.")
            return
        self.ref_path = Path(m3us[0])
        self.ref_lbl.setText(f"📌  {self.ref_path.name}")
        self._on_ref_inputs_changed()

    def _reset_reference_base(self):
        """Clear the chosen reference .m3u (used as the 🗑 Clear hook on the tournament
        list, so one Clear wipes both the reference base and the tournament files)."""
        self.ref_path = None
        self.ref_lbl.setText("No reference playlist yet.")
        self._on_ref_inputs_changed()

    def _on_ref_inputs_changed(self):
        # Inputs changed → any earlier comparison is stale; hide the overview.
        self.ref_gen += 1
        self.ref_result = None
        self.ref_summary.setText("")
        self.ref_overview.setVisible(False)
        self._update_tab_action()
        self.ref_compare_btn.setEnabled(
            bool(self.ref_path) and bool(self.ref_tour_files.paths())
            and self.ref_worker is None)

    def _on_ref_progress(self, done: int, total: int):
        self.ref_pbar.setVisible(True)
        self.ref_pbar.setRange(0, total)
        self.ref_pbar.setValue(done)

    def _on_ref_compare(self):
        tour = self.ref_tour_files.paths()
        factory = self.ref_clean_factory   # set whenever this tab exists
        if (not (self.ref_path and tour) or self.ref_worker is not None
                or factory is None):
            return
        self.ref_summary.setText("⏳  Comparing…")
        self.ref_overview.setVisible(False)
        self._update_tab_action()
        self.ref_compare_btn.setEnabled(False)
        worker = factory(self.ref_path, tour)
        worker.progress.connect(self._on_ref_progress)
        gen = self.ref_gen
        worker.done.connect(lambda r, g=gen: g == self.ref_gen and self._on_ref_done(r))
        worker.failed.connect(lambda m, g=gen: g == self.ref_gen and self._on_ref_failed(m))
        worker.finished.connect(self._on_ref_worker_finished)
        self.ref_worker = worker
        worker.start()

    def _let_ref_worker_go(self, _result=0):
        """The compare has no parent, only this dialog holds it — and the
        dialog goes when the main window does. Destroying it mid-run aborts
        the process, and `_stop_workers` only finds children."""
        if self.ref_worker is not None:
            adopt_running(self.ref_worker)

    def _on_ref_worker_finished(self):
        self.ref_worker = None
        self.ref_pbar.setVisible(False)
        self.ref_compare_btn.setEnabled(
            bool(self.ref_path) and bool(self.ref_tour_files.paths()))

    def _on_ref_failed(self, msg: str):
        self.ref_summary.setText("")
        ask.error(self, "Reference base", i18n.t("Comparison failed:\n%s") % msg)

    def _on_ref_done(self, result: dict):
        removed = result.get("removed", [])
        kept_blocks = result.get("kept_blocks", [])
        ref_total = result.get("ref_total", 0)
        pd_kept = result.get("pd_kept", 0)
        self.ref_result = result
        self.ref_summary.setText(
            i18n.t("✅  %d hard duplicate(s) to remove, %d unused track(s) to export "
                   "(of %d; %d Paso Doble kept). Review below, then export.")
            % (len(removed), len(kept_blocks), ref_total, pd_kept))
        # Overview: the tracks that will be removed, then the ones that will be kept.
        rows = [("🗑", "#b3261e", Path(p), title) for p, title in removed]
        rows += [("✅", "#1b7f3b", blk["path"], blk.get("title") or blk["path"].stem)
                 for blk in kept_blocks]
        self._fill_ref_overview(rows)
        self._update_tab_action()
        if not removed:
            ask.inform(
                self, "Reference base",
                "No hard duplicates of the tournament files were found in the "
                "reference — nothing to remove.")

    def _fill_ref_overview(self, rows: list):
        """Render the overview table from rows of (mark, colour_hex, Path, title)."""
        self.ref_overview.setRowCount(len(rows))
        for r, (mark, colour, path, title) in enumerate(rows):
            dance = detect_dance(path.name.replace("_", " ")) or ""
            bpm = detect_bpm(path.name)
            takt = str(bpm) if bpm else ""
            cells = [mark, dance, title, takt, path.name]
            for c, text in enumerate(cells):
                it = QTableWidgetItem(text)
                it.setForeground(QColor(colour))
                if c == 4:
                    it.setToolTip(plain_tip(path))
                self.ref_overview.setItem(r, c, it)
        self.ref_overview.resizeColumnsToContents()
        hh = self.ref_overview.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.ref_overview.setVisible(True)

    def _on_ref_export_now(self):
        result = self.ref_result
        if not result:
            return
        kept_blocks = result.get("kept_blocks", [])
        # The first export empties "removed"; keep the count so a second export reports it too.
        removed_count = result.setdefault("removed_count", len(result.get("removed", [])))
        ref_path = Path(result["ref_path"])
        default = ref_path.with_name(f"{ref_path.stem}_cleaned{m3u_suffix()}")
        out = ask.save_file(
            self, "Export unused tracks", str(default),
            "Playlists (*.m3u *.m3u8);;All files (*)")
        if not out:
            return
        sort_by_dance = ask.confirm(self, "Export unused tracks",
            i18n.t("Sort the exported tracks by dance?\n\n(%s)")
            % ", ".join(TOURNAMENT_ORDER))
        blocks = kept_blocks
        if sort_by_dance:
            # Tournament dance order; underscores normalised so 'PD_58_…' is detected.
            rank: dict[str, int] = {d: i for i, d in enumerate(TOURNAMENT_ORDER)}
            blocks = sorted(kept_blocks, key=lambda b: rank.get(
                detect_dance(b["path"].name.replace("_", " ")) or "",
                len(TOURNAMENT_ORDER)))  # stable: unknown dances keep their order, at the end
        try:
            lines = ["#EXTM3U"]
            for blk in blocks:
                # The track's own comments, and its file as an absolute path: a
                # relative line means nothing in another folder or on another drive.
                lines.extend(blk["raw"][:-1])
                lines.append(str(blk["path"]))
            with replacing_text(Path(out), encoding=m3u_encoding()) as f:
                f.write("\n".join(lines) + "\n")
        except Exception as exc:
            ask.error(self, "Reference base", i18n.t("Could not write file:\n%s") % exc)
            return
        # Only claim the reference is untouched when it really is a different file.
        try:
            overwrote_ref = Path(out).resolve() == ref_path.resolve()
        except Exception:
            overwrote_ref = path_key(out) == path_key(ref_path)
        note = (i18n.t("The reference playlist itself was overwritten with the cleaned list.")
                if overwrote_ref else i18n.t("The reference playlist was left unchanged."))
        # Reflect what was actually written: drop the removed rows and adopt the exported
        # (possibly re-sorted) order in both the table and the stored result.
        result["kept_blocks"] = blocks
        result["removed"] = []
        self._fill_ref_overview(
            [("✅", "#1b7f3b", blk["path"], blk.get("title") or blk["path"].stem)
             for blk in blocks])
        self.ref_summary.setText(
            (i18n.t("📤  Exported %d track(s) (sorted by dance) → %s") if sort_by_dance
             else i18n.t("📤  Exported %d track(s) → %s")) % (len(blocks), Path(out).name))
        ask.inform(
            self, "Reference base",
            i18n.t("Exported %d unused track(s) to:\n%s\n\n%d hard duplicate(s) removed. %s")
            % (len(blocks), out, removed_count, note))
