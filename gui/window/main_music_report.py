"""🔎 The music check's report window: its shell, the thresholds line, the
structure findings, and the table of suspect titles with their actions.

Split off gui/window/main_music.py as a MainWindow mixin;
MusicCheckMixin inherits it.
"""
import html
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from gui.common import entry_tooltip
from gui.dialogs.drop_check import FileDropCheckPanel
from gui.window.music_report import MusicReportDialog
from planner import i18n
from planner.terms import dance_name
from shared.plain_text import plain_tip
from shared.widgets import name_by_tip, show_toast

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


class MusicReportMixin(MainWindowHost):
    """🔎 The report the music check lands in."""

    def _show_music_report(self, suspects, checked: int, skipped: int,
                           structure=None):
        """Non-modal suspect list with per-row ▶ listen / 🗑 remove / ↺ replace,
        so the playlists stay usable while working through the report.

        The dialog shell (info line, Close, Ctrl+←/→ seek) is built once and
        kept; only the body (structure panel + suspects table) is rebuilt on a
        re-run — so refreshing doesn't flash a brand-new window."""
        dlg = getattr(self, "bpm_dlg", None)
        fresh = dlg is None or not dlg.isVisible()
        if dlg is None or fresh:
            dlg = self._build_music_report_shell()

        self._set_music_report_texts(dlg, suspects, checked, skipped, structure)

        # Stop any track left playing by the previous body, then clear the body.
        st = dlg.play_state
        if st["row"] >= 0:
            self._play_on_desk(None)
            st["row"] = -1
        body_lyt = dlg.body_lyt
        while body_lyt.count():
            item = body_lyt.takeAt(0)
            w = item.widget() if item is not None else None
            if w is not None:
                w.setParent(None)   # leave the hierarchy now (no lingering ghost)
                w.deleteLater()

        # Playlist-level round-structure warnings (uneven dance counts, heat
        # taper, heat tempo spread). Slot segments become links that jump to
        # the exact round/heat/dance row in the deck, like the suspects table.
        if structure:
            struct_lbl = self._build_structure_label(structure)
            body_lyt.addWidget(struct_lbl)

        if not suspects:
            none_lbl = QLabel(
                "✅  No tempo / length issues in the current tracks."
                if checked else
                "No tracks in any open playlist — drag playlists into the "
                "📂 tab to check loose files.")
            none_lbl.setStyleSheet("color:#2a7a45;")
            body_lyt.addWidget(none_lbl)
            body_lyt.addStretch(1)
            if fresh:
                dlg.show()
            return

        t = self._build_suspects_table(dlg, suspects)
        body_lyt.addWidget(t, stretch=1)

        if fresh:
            dlg.show()   # non-modal: the decks stay clickable next to the report

    def _build_music_report_shell(self):
        """The kept dialog shell: info line, check toggles, tabs, Close, seek keys."""
        dlg = MusicReportDialog(self)
        dlg.setWindowTitle("🎵  Music check")
        dlg.resize(1040, 480)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.bpm_dlg = dlg
        dlg.play_state = {"row": -1}

        lyt = QVBoxLayout(dlg)
        info = QLabel()
        info.setWordWrap(True)
        lyt.addWidget(info)
        dlg.info = info

        def rerun():
            result = self._music_suspects_with_progress()
            if result is None:
                return   # aborted — keep the current report
            s, c, sk, st, _ = result
            self._show_music_report(s, c, sk, st)
            dlg.music_panel.refresh()

        long_chk = QCheckBox()
        long_chk.setChecked(bool(getattr(self, "check_long", False)))
        dlg.long_chk = long_chk

        def on_long_toggled(on: bool):
            self.check_long = on
            rerun()
        long_chk.toggled.connect(on_long_toggled)
        lyt.addWidget(long_chk)

        noise_chk = QCheckBox()
        noise_chk.setChecked(bool(getattr(self, "_check_noise", False)))
        dlg.noise_chk = noise_chk

        def on_noise_toggled(on: bool):
            self._check_noise = on
            rerun()
        noise_chk.toggled.connect(on_noise_toggled)
        lyt.addWidget(noise_chk)

        body = QWidget()
        body_lyt = QVBoxLayout(body)
        body_lyt.setContentsMargins(0, 0, 0, 0)
        dlg.body_lyt = body_lyt

        music_panel = FileDropCheckPanel(
            "Drag <b>.m3u playlists</b> (or audio files) here to check their tracks "
            "for the same issues — tempo label vs measured, TSO takt range, play "
            "length — plus the playlists' round structure (heat tempo spread).",
            run_fn=self._dropped_music_results)
        dlg.music_panel = music_panel
        tabs = QTabWidget()
        tabs.addTab(body, "🎚️  Open playlists")
        tabs.addTab(music_panel, "📂  Drag files in")
        lyt.addWidget(tabs, stretch=1)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dlg.close)
        lyt.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignRight)

        # Ctrl+←/→ seek the player ∓30 s while the (non-modal) report is focused.
        sk_back = QShortcut(QKeySequence("Ctrl+Left"), dlg)
        sk_back.activated.connect(lambda: self._seek_on_desk(-30000))
        sk_fwd = QShortcut(QKeySequence("Ctrl+Right"), dlg)
        sk_fwd.activated.connect(lambda: self._seek_on_desk(30000))

        def on_finished(_result=0):
            st = getattr(dlg, "play_state", None)
            if st and st["row"] >= 0:
                self._play_on_desk(None)
            if getattr(self, "drop_play_btn", None) is not None:
                self._play_on_desk(None)
                self.drop_play_btn = None
            if getattr(self, "bpm_dlg", None) is dlg:
                self.bpm_dlg = None
        dlg.finished.connect(on_finished)
        return dlg

    def _set_music_report_texts(self, dlg, suspects, checked: int, skipped: int, structure):
        """The info line and the toggle captions for this run's findings."""
        mn = self._check_min_secs()
        mx = self._check_max_secs()
        n_struct = sum(len(w) for _, w, _ in structure) if structure else 0
        mn_txt = f"{mn // 60}:{mn % 60:02d}"
        mx_txt = f"{mx // 60}:{mx % 60:02d}"
        info = (i18n.t("<b>%d</b> of %d checked tracks have at least one issue.")
                % (len(suspects), checked))
        if n_struct:
            info += " " + (
                i18n.t("Plus <b>%d</b> 🧩 round-structure issue — see the yellow box below.")
                if n_struct == 1 else
                i18n.t("Plus <b>%d</b> 🧩 round-structure issues — see the yellow box below.")) % n_struct
        if skipped:
            info += "<br>" + i18n.t("%d tracks skipped — no label/dance/length or not "
                                    "audio-analyzed.") % skipped
        info += "<br>" + i18n.t("⚡ tempo label vs measured off > %.0f%% (×2, ×3, ×1.5 … slips "
                                "excused) · 🐢/🐇 takt outside the official TSO range · "
                                "⏱ real play ≤ %s") % (self._check_tempo_pct(), mn_txt)
        if getattr(self, "check_long", False):
            info += " · " + i18n.t("⏳ longer than %s") % mx_txt
        if getattr(self, "_check_noise", False):
            info += " · " + i18n.t("🔇 noise floor above %.0f dB") % self._check_noise_db()
        dlg.info.setText(info + ". " + i18n.t("Thresholds: ⚙ Settings → 🎵 Checks."))
        dlg.long_chk.setText(
            i18n.t("⏳  Also flag long tracks (> %s) — only relevant when building a "
                   "Practice playlist") % mx_txt)
        dlg.noise_chk.setText(
            i18n.t("🔇  Also flag hissy tracks (never quieter than %.0f dB) — measures "
                   "each track once with ffmpeg, so the first run takes a moment")
            % self._check_noise_db())

    def _build_structure_label(self, structure):
        """The yellow round-structure box; its slot links jump into the decks."""
        targets = []   # href index → (deck table, (round, h_idx, d_idx))
        lines = []
        for name, findings, table in structure:
            lines.append(f"<b>{html.escape(name)}</b>")
            for segs in findings:
                parts = []
                for text, slot in segs:
                    esc = html.escape(text)
                    if slot is None:
                        parts.append(esc)
                    else:
                        targets.append((table, slot))
                        parts.append(f'<a href="{len(targets) - 1}">{esc}</a>')
                lines.append("&nbsp;&nbsp;• " + "".join(parts))
        struct_lbl = QLabel(i18n.t("🧩 <b>Round structure</b> — click a spot to "
                                   "jump to it") + "<br>" + "<br>".join(lines))
        struct_lbl.setWordWrap(True)
        struct_lbl.setStyleSheet(
            "background:#fff6e0; border:1px solid #e0c060;"
            "border-radius:4px; padding:6px;")

        def on_struct_link(href, targets=targets):
            table, (rname, h_idx, d_idx) = targets[int(href)]
            if not self._focus_slot_in_deck(table, rname, h_idx, d_idx):
                self.statusBar().showMessage(
                    "⚠  That spot is no longer in an open deck.")
        struct_lbl.linkActivated.connect(on_struct_link)
        return struct_lbl

    def _build_suspects_table(self, dlg, suspects):
        """One row per suspect track, with ▶ listen / 🗑 remove / ↺ replace."""
        t = self._new_suspects_table(suspects)

        state = dlg.play_state
        play_btns: list[QPushButton] = []

        def reset_play_marker():
            if 0 <= state["row"] < len(play_btns):
                play_btns[state["row"]].setText("▶")
            state["row"] = -1
        dlg.reset_play_marker = reset_play_marker

        def on_play(row: int, path: Path):
            if state["row"] == row:
                reset_play_marker()
                self._play_on_desk(None)
                return
            reset_play_marker()
            for tb in self._deckset.all_tables:
                tb.on_playback_stopped()
            self.lib_browser.on_playback_stopped()
            self._play_on_desk(path)
            play_btns[row].setText("■")
            state["row"] = row

        def mark_done(row: int, note: str, new_title: str = ""):
            if state["row"] == row:   # the handled song was playing — stop it
                reset_play_marker()
                self._play_on_desk(None)
            for col in (0, 7):
                w = t.cellWidget(row, col)
                if w is not None:
                    w.setEnabled(False)
            it = t.item(row, 3)
            if it is not None:
                if new_title:
                    it.setText(f"↺  {new_title}")
                else:
                    f = it.font()
                    f.setStrikeOut(True)
                    it.setFont(f)
                it.setToolTip(plain_tip(note))
            self.statusBar().showMessage(note)
            show_toast(self, note)

        def on_remove(row: int, e):
            n = self._remove_track_everywhere(e.path)
            if not n:
                note = i18n.t("⚠  Track no longer in any open deck")
            elif n == 1:
                note = i18n.t("🗑  Removed “%s” from 1 slot — Ctrl+Z undoes") % e.title
            else:
                note = (i18n.t("🗑  Removed “%s” from %d slots — Ctrl+Z undoes")
                        % (e.title, n))
            mark_done(row, note)

        def on_replace(row: int, e):
            new_entry = self._pick_replacement(e)
            if new_entry is None:
                return
            n = self._replace_track_everywhere(e.path, new_entry)
            if not n:
                note = i18n.t("⚠  Track no longer in any open deck")
            elif n == 1:
                note = (i18n.t("↺  Replaced “%s” with “%s” in 1 slot — Ctrl+Z undoes")
                        % (e.title, new_entry.title))
            else:
                note = (i18n.t("↺  Replaced “%s” with “%s” in %d slots — Ctrl+Z undoes")
                        % (e.title, new_entry.title, n))
            mark_done(row, note, new_title=new_entry.title if n else "")

        for r, suspect in enumerate(suspects):
            play_btns.append(self._fill_suspect_row(t, r, suspect, on_play, on_remove, on_replace))

        # Cap the Playlist column to its natural width but never past _PL_COL_CAP,
        # so a multi-playlist Paso Doble can't starve the Title column.
        _PL_COL_CAP = 220
        t.resizeColumnToContents(1)
        if t.columnWidth(1) > _PL_COL_CAP:
            t.setColumnWidth(1, _PL_COL_CAP)

        def on_row_double(row: int, _col: int = 0):
            if 0 <= row < len(suspects):
                e = suspects[row][0]
                if not self._focus_track_in_deck(e.path):
                    self.statusBar().showMessage(
                        i18n.t("⚠  “%s” is no longer in an open deck.") % e.title)
        t.cellDoubleClicked.connect(on_row_double)
        return t

    def _new_suspects_table(self, suspects):
        """The empty suspects table: its columns and how they size."""
        t = QTableWidget(len(suspects), 8)
        t.setHorizontalHeaderLabels(["▶", "Playlist", "Dance", "Title", "Label",
                                     "Length", "Issue(s)", "Action"])
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.verticalHeader().setVisible(False)
        hh = t.horizontalHeader()
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)   # Title
        hh.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)   # Issue(s)
        for c in (0, 2, 4, 5, 7):
            hh.setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        # Playlist (1): size to content but CAPPED — a track that sits in many
        # playlists (typical for Paso Doble) would otherwise blow this column up
        # and crush the Title to the point it's unreadable. Full list is in the
        # cell tooltip + the item elides with "…" when the cap kicks in.
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        hh.setMinimumSectionSize(24)
        return t

    def _fill_suspect_row(self, t, r: int, suspect, on_play, on_remove, on_replace):
        """Fill row `r` for one suspect; returns its ▶ button."""
        e, _bpb, _measured, dur, issues, pnames = suspect
        pb = QPushButton("▶")
        pb.setFixedSize(26, 22)
        pb.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        pb.setToolTip("Listen to this track")
        name_by_tip(pb)
        pb.clicked.connect(lambda _=False, row=r, p=e.path: on_play(row, p))
        t.setCellWidget(r, 0, pb)
        pl_txt = ", ".join(pnames)
        pl_it = QTableWidgetItem(pl_txt)
        pl_it.setToolTip(plain_tip(i18n.t("In playlist: %s") % pl_txt))
        t.setItem(r, 1, pl_it)
        tip = entry_tooltip(e)
        dance_it = QTableWidgetItem(dance_name(e.dance, e.dance or "?"))
        dance_it.setToolTip(tip)
        t.setItem(r, 2, dance_it)
        title_it = QTableWidgetItem(e.title or "")
        title_it.setToolTip(tip)
        t.setItem(r, 3, title_it)
        label_txt = f"T{e.bpm}" if getattr(e, "bpm", 0) else "—"
        len_txt = f"{dur // 60}:{dur % 60:02d}" if dur else "—"
        for col, txt, center in ((4, label_txt, True), (5, len_txt, True),
                                 (6, "  ·  ".join(issues), False)):
            it = QTableWidgetItem(txt)
            if center:
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                it.setToolTip(tip)
            else:
                it.setToolTip("\n".join(issues))
            t.setItem(r, col, it)
        act = QWidget()
        ah = QHBoxLayout(act)
        ah.setContentsMargins(2, 0, 2, 0)
        ah.setSpacing(4)
        rm = QPushButton("🗑")
        rm.setFixedSize(26, 22)
        rm.setToolTip("Remove from the playlist(s) — the slot stays "
                      "empty (Ctrl+Z undoes)")
        name_by_tip(rm)
        rm.clicked.connect(lambda _=False, row=r, ent=e: on_remove(row, ent))
        rp = QPushButton("↺")
        rp.setFixedSize(26, 22)
        rp.setToolTip("Replace via the similar-tracks picker")
        name_by_tip(rp)
        rp.clicked.connect(lambda _=False, row=r, ent=e: on_replace(row, ent))
        ah.addWidget(rm)
        ah.addWidget(rp)
        t.setCellWidget(r, 7, act)
        t.setRowHeight(r, 26)
        return pb
