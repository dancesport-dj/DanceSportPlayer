"""🔗 Broken paths: finding the moved library again and rewriting what points at it.

Split off gui/window/main_import.py as a MainWindow mixin. A playlist written on
another machine names files that aren't there any more; this maps them onto the
search folders the operator picks — in the decks, in the 🎛 cartwall pads and in
dropped .m3u files.
"""
import html
import logging
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    Qt,
)
from PySide6.QtWidgets import (
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from gui.dialogs.drop_check import FileDropCheckPanel
from planner import i18n
from planner.models import MusicEntry
from planner.music.paths import (
    FileFinder,
    PathRemapper,
    foreign_name,
    is_foreign_network,
    search_roots,
)
from planner.playing import cartwall
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES, rerooted, rewrite_playlist_paths
from shared import ask
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.paths")


class FixPathsDialog(QDialog):
    """🧭 The path-fixer. Tab 1 re-roots broken references in the OPEN decks
    (live swap, Ctrl+Z undoes) the moment it opens and reports valid tracks off
    the Referenzpfad, which 🧭 Fix swaps onto their copy there; tab 2 lets you drag .m3u
    playlists in and rewrite their broken track paths on disk via the search folders.

    The work is the window's (PathFixMixin); this holds the two tabs, the shared
    summary line and the 🧭 Fix button that acts on the tab in front."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        # What the last look at the disk found, for each tab: a tab switch only
        # shows it again. It is looked at again when the dialog opens, on a
        # drop, and after a Fix.
        self.drop_info: dict = {}
        self.swappable = 0
        self.checking = False
        self.setWindowTitle("🧭  Fix paths")
        self.resize(720, 520)
        lyt = QVBoxLayout(self)
        self.tabs = QTabWidget()

        # Tab 1 — open decks: run the fix straight away (keeps the old one-click feel).
        self.deck_tab = QWidget()
        dv = QVBoxLayout(self.deck_tab)
        self.deck_result = QLabel(win._run_deck_path_fix())
        self.deck_result.setWordWrap(True)
        self.deck_result.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        dv.addWidget(self.deck_result)
        dv.addStretch(1)
        self.tabs.addTab(self.deck_tab, "🎚️  Open playlists")

        self.panel = self._add_drop_tab()
        lyt.addWidget(self.tabs, stretch=1)

        # Bottom row: summary (left) + 🧭 Fix (overwrite) + Close. The Fix button only
        # applies to the dropped-files tab and lights up (orange) when fixes are pending.
        self.summary = QLabel("")
        self.summary.setWordWrap(True)
        self.fix_btn = QPushButton("🧭  Fix (overwrite)")
        self.fix_btn.setEnabled(False)
        self.panel.resultsReady.connect(self._on_results)
        # Off while a check runs — a click mid-check would rewrite the playlists
        # it is still reading; `_on_fixable` lights it again from the result.
        self.panel.checkStarted.connect(self._on_check_started)
        # Re-evaluate the summary/button when switching tabs.
        self.tabs.currentChanged.connect(lambda *_: self._on_fixable(self.drop_info))
        self.fix_btn.clicked.connect(self._do_fix)

        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addWidget(self.summary, stretch=1)
        row.addWidget(self.fix_btn)
        row.addWidget(close)
        lyt.addLayout(row)
        self._check_deck_tab()

    def _add_drop_tab(self) -> FileDropCheckPanel:
        """📂 The tab that checks dropped .m3u playlists' track paths."""
        # Tab 2 — drag .m3u files in and rewrite their broken path lines on disk. The
        # Fix button + summary live in the dialog's shared bottom row, not in the
        # panel, so they sit next to Close.
        panel = FileDropCheckPanel(
            "Drag <b>.m3u playlists</b> here to check their track paths against the "
            "<b>search folders</b> (Settings). Broken references <b>and valid paths on a "
            "different root</b> (e.g. C:) that can be re-rooted there are listed per "
            "playlist; <b>🧭 Fix &amp; overwrite</b> rewrites those "
            "path lines <b>in place</b> — only the file path changes, every #EXTINF / "
            "comment line is kept exactly as-is.",
            run_fn=self.win._check_dropped_paths)
        self.tabs.addTab(panel, "📂  Drag files in")
        return panel

    def _on_check_started(self):
        self.checking = True
        self.fix_btn.setEnabled(False)

    def _on_results(self, info: dict):
        self.checking = False
        self.drop_info.clear()
        self.drop_info.update(info)
        self._on_fixable(info)

    def _on_fixable(self, info: dict):
        n = info.get("fixable", 0)
        on_drop_tab = self.tabs.currentWidget() is self.panel
        self.fix_btn.setEnabled(n > 0 and on_drop_tab and not self.checking)
        if on_drop_tab:
            self._drop_tab_state(info)
        else:
            self._deck_tab_state()

    def _drop_tab_state(self, info: dict):
        """Tab 2: how many path lines Fix would rewrite, of how many playlists."""
        n = info.get("fixable", 0)
        self.fix_btn.setText("🧭  Fix (overwrite)")
        n_pl = info.get("playlists", 0)
        counts = (i18n.t("%d valid · %d unresolved across %d playlist.") if n_pl == 1
                  else i18n.t("%d valid · %d unresolved across %d playlists.")) % (
            info.get("valid", 0), info.get("unresolved", 0), n_pl)
        if n:
            self.summary.setText(
                "<b style='color:#e07b00;'>"
                + (i18n.t("🔧 %d path line to fix") if n == 1
                   else i18n.t("🔧 %d path lines to fix")) % n
                + "</b> · " + counts)
        elif n_pl:
            self.summary.setText(
                "<span style='color:#2a7a45;'>" + i18n.t("✅ Nothing to fix")
                + "</span> · " + counts)
        else:
            self.summary.setText("")

    def _check_deck_tab(self):
        self.swappable = len(self.win._deck_reference_rows()[0])
        self._deck_tab_state()

    def _deck_tab_state(self):
        """Tab 1: Fix swaps the deck tracks that have a copy on the Referenzpfad."""
        n = self.swappable
        self.fix_btn.setText("🧭  Fix (swap in playlists)")
        self.fix_btn.setEnabled(n > 0)
        self.summary.setText(
            "<b style='color:#e07b00;'>"
            + (i18n.t("🔧 %d track can be moved onto the Reference path") if n == 1
               else i18n.t("🔧 %d tracks can be moved onto the Reference path")) % n
            + "</b>" if n else "")

    def _do_fix(self):
        if self.tabs.currentWidget() is self.deck_tab:
            self.win._swap_decks_to_reference()
            self.deck_result.setText(self.win._run_deck_path_fix())
            self._check_deck_tab()
            return
        self.win._fix_dropped_paths(self.panel.paths())
        self.panel.refresh()


class PathFixMixin(MainWindowHost):
    """🔗 Re-pointing broken track paths at a reference folder."""

    def _fix_deck_paths(self):
        """🧭: open the path-fixer (FixPathsDialog)."""
        dlg = FixPathsDialog(self)
        dlg.exec()
        dlg.deleteLater()

    def _remap_index(self):
        """(by_name, by_path, remapper) shared by deck and dropped-file path fixing:
        filename→library entries, full-path→entry, and the remapper built from the
        Referenzpfad, the extra search folders (Settings) and — away from Windows —
        the user's home folder, in that order."""
        by_name: dict[str, list[MusicEntry]] = {}
        by_path: dict[str, MusicEntry] = {}
        lib = self.library.lib
        if lib and lib.entries:
            for e in lib.entries:
                by_name.setdefault(Path(e.path).name.lower(), []).append(e)
                by_path[str(Path(e.path)).lower()] = e
        return by_name, by_path, PathRemapper(search_roots(self._settings))

    def _file_finder(self) -> FileFinder:
        """What an import looks through: everywhere playback finds a file."""
        return FileFinder(search_roots(self._settings))

    def _path_fix_tables(self) -> list:
        """The tables the "Open playlists" tab checks: the visible decks, every
        wishlist, and the 🤸 Eintanzen panel.

        The panel is neither a deck nor a wishlist, and while it was left out the
        dialog answered a party list full of dead references with "all valid" —
        it had only ever looked at the decks."""
        tables = self._visible_deck_tables() + list(self._deckset.wishlists)
        if self._warmup_has_content():
            tables.append(self._deckset.warmup_table)
        return tables

    def _run_deck_path_fix(self) -> str:
        """Relocate broken track references in the visible deck(s) — first by re-rooting
        under the search folders, then by a same-named library file — applying the swaps
        live. Returns an HTML summary for the dialog."""
        lib = self.library.lib
        if not lib or not lib.entries:
            return "The library is still loading — try again in a moment."
        by_name, by_path, remapper = self._remap_index()
        checked = ok = fixed = 0
        unresolved: list[str] = []
        with self._autosave_held():
            for table in self._path_fix_tables():
                changed = False
                for r, m in table.row_meta.numbered():
                    e = m.entry
                    checked += 1
                    p = Path(e.path)
                    try:
                        # someone else's UNC/URL line: no SMB session for it
                        exists = not is_foreign_network(p) and p.exists()
                    except OSError:
                        exists = False
                    if exists:
                        ok += 1
                        continue
                    repl = None
                    # 1) Re-root under the search folders, keeping the subfolder + filename
                    #    — handles the files living at a different base path on this PC.
                    remapped = remapper.remap(p)
                    if remapped is not None:
                        repl = (by_path.get(str(remapped).lower())
                                or self._external_entry(remapped))
                    # 2) Else match a same-named file already in the library.
                    if repl is None:
                        cands = by_name.get(foreign_name(p).lower(), [])
                        if len(cands) == 1:
                            repl = cands[0]
                        elif cands:
                            same = [c for c in cands
                                    if getattr(c, "dance", None) == getattr(e, "dance", None)]
                            # Several files of that name: take one only when
                            # its dance settles it, never a guess.
                            repl = same[0] if len(same) == 1 else None
                    if repl is not None and str(repl.path) != str(e.path):
                        if self._replace_occurrence(table, r, repl):
                            fixed += 1
                            changed = True
                    else:
                        unresolved.append(e.title or foreign_name(p))
                if changed:
                    table.notify_changed()
        if fixed:
            self._autosave_playlist()
        pads = self._fix_cartwall_paths(remapper)

        if checked == 0:
            return (i18n.t("No tracks in the visible playlists or the wishlists.")
                    + (f"<br>{self._pad_fix_line(pads)}" if pads else ""))
        msg = [i18n.t("Checked %d tracks — %d already valid.") % (checked, ok)]
        if pads:
            msg.append(self._pad_fix_line(pads))
        if fixed:
            msg.append((i18n.t("🧭  Relocated %d broken reference to their real files "
                               "(Ctrl+Z undoes).") if fixed == 1
                        else i18n.t("🧭  Relocated %d broken references to their real "
                                    "files (Ctrl+Z undoes).")) % fixed)
        if unresolved:
            msg.append(i18n.t("⚠  %d still unresolved — no matching file in the "
                              "library:") % len(unresolved))
            msg.extend("&nbsp;&nbsp;&nbsp;• " + html.escape(t) for t in unresolved[:20])
            if len(unresolved) > 20:
                msg.append("&nbsp;&nbsp;&nbsp;"
                           + i18n.t("… and %d more") % (len(unresolved) - 20) + ".")
        # Valid tracks off the Referenzpfad are only reported here; 🧭 Fix swaps
        # the ones with a copy there (`_swap_decks_to_reference`).
        ref_copies, off_ref_none = self._deck_reference_rows()
        off_ref_copy = len(ref_copies)
        off_ref = off_ref_copy + len(off_ref_none)
        if off_ref:
            ref_root = self._settings.get("reference_path") or ""
            msg.append((i18n.t("⚠  %d valid track is not on the Reference path %s")
                        if off_ref == 1
                        else i18n.t("⚠  %d valid tracks are not on the Reference path %s"))
                       % (off_ref, html.escape(ref_root)))
            if off_ref_copy:
                msg.append("&nbsp;&nbsp;&nbsp;"
                           + (i18n.t("↪ %d has a copy there — 🧭 Fix swaps them in the "
                                     "playlists.") if off_ref_copy == 1
                              else i18n.t("↪ %d have a copy there — 🧭 Fix swaps them in "
                                          "the playlists.")) % off_ref_copy)
            if off_ref_none:
                msg.append("&nbsp;&nbsp;&nbsp;"
                           + (i18n.t("⚠ %d has no copy there:") if len(off_ref_none) == 1
                              else i18n.t("⚠ %d have no copy there:")) % len(off_ref_none))
                msg.extend("&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;• " + html.escape(t)
                           for t in off_ref_none[:20])
                if len(off_ref_none) > 20:
                    msg.append("&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
                               + i18n.t("… and %d more") % (len(off_ref_none) - 20) + ".")
        if not unresolved and not fixed and not off_ref:
            msg.append(i18n.t("✅  All track paths are valid."))
        if fixed:
            show_toast(self, (i18n.t("🧭  Fixed %d track path") if fixed == 1
                               else i18n.t("🧭  Fixed %d track paths")) % fixed)
        return "<br>".join(msg)

    def _deck_reference_rows(self) -> tuple[list, list[str]]:
        """The valid tracks in the visible decks that are not on the Referenzpfad:
        ([(table, row, copy path)] for those with a copy there, [title] for the
        rest). Both empty without a Referenzpfad."""
        root = (self._settings.get("reference_path") or "").strip()
        if not root:
            return [], []
        remapper = PathRemapper([root])
        copies: list = []
        no_copy: list[str] = []
        for table in self._path_fix_tables():
            for r, m in table.row_meta.numbered():
                p = Path(m.entry.path)
                try:
                    if is_foreign_network(p) or not p.exists():
                        continue
                except OSError:
                    continue
                hit = remapper.remap(p)
                if hit is None:
                    no_copy.append(m.entry.title or p.name)
                elif str(hit).lower() != str(p).lower():
                    copies.append((table, r, hit))
        return copies, no_copy

    def _swap_decks_to_reference(self) -> int:
        """🧭 Fix on the "Open playlists" tab: point every valid deck track that has
        a copy on the Referenzpfad at that copy. The song stays the same entry
        (title, dance, BPM), only its path changes. Returns the number swapped."""
        copies, _no_copy = self._deck_reference_rows()
        swapped = 0
        changed = []
        for table, r, hit in copies:
            entry = table.row_meta[r].entry
            if self._replace_occurrence(table, r, replace(entry, path=hit)):
                swapped += 1
                if table not in changed:
                    changed.append(table)
        for table in changed:
            table.notify_changed()
        if swapped:
            log.info("🧭 Deck tracks moved onto the Reference path\n"
                     "tracks: %s\n"
                     "first: %s", swapped, copies[0][2])
            show_toast(self, (
                i18n.t("🧭  Moved %d track onto the Reference path") if swapped == 1
                else i18n.t("🧭  Moved %d tracks onto the Reference path")) % swapped)
        return swapped

    def _fix_cartwall_paths(self, remapper) -> list:
        """Re-point the 🎛 cartwall pads whose sample is gone, and save the wall.

        The pads are filled once and played by muscle memory, so they are worth
        as much as the decks on a new PC — and unlike a deck they are never
        rebuilt by a generate run."""
        wall = getattr(self, "cartwall", None)
        if wall is None or not remapper:
            return []
        moved = cartwall.remap_pads(wall.pages(), remapper.remap)
        if moved:
            self._save_cartwall()
            wall.refresh_missing()
            log.info("🎛 Cartwall pads re-pointed\n"
                     "pads: %s\n"
                     "first: %s → %s", len(moved), moved[0][2], moved[0][3])
        return moved

    @staticmethod
    def _pad_fix_line(moved: list) -> str:
        n = len(moved)
        return (i18n.t("🎛  Re-pointed %d cartwall pad at its real sample.") if n == 1
                else i18n.t("🎛  Re-pointed %d cartwall pads at their real samples.")) % n

    def _check_dropped_paths(self, paths: list, progress_cb=None):
        """Tab 2 of Fix paths: per dropped .m3u, classify each track path as valid /
        re-rootable under the search folders / unresolved. Read-only — 🧭 Fix & overwrite
        is what actually rewrites them. Returns (results widget, summary dict) so the
        host dialog can drive its bottom summary + Fix button."""
        _, _, remapper = self._remap_index()
        m3us = [p for p in paths if p.suffix.lower() in PLAYLIST_SUFFIXES]
        box = QWidget()
        v = QVBoxLayout(box)
        if not remapper:
            v.addWidget(QLabel(
                "⚠  No <b>search folder</b> set — open Settings and name the base folder(s) "
                "the music lives in on this PC."))
        if not m3us:
            v.addWidget(QLabel("Drop <b>.m3u playlists</b> here — only playlists carry "
                               "track paths to fix."))
            v.addStretch(1)
            return box, {"valid": 0, "fixable": 0, "unresolved": 0, "playlists": 0}
        total = sum(len(self._m3u_track_paths(m)) for m in m3us)
        done = 0
        tot_valid = tot_fixable = tot_unresolved = 0
        for m3u in m3us:
            valid = fixable = 0
            unresolved: list[Path] = []
            for t in self._m3u_track_paths(m3u):
                try:
                    # someone else's UNC/URL line: no SMB session for it
                    exists = not is_foreign_network(t) and t.exists()
                except OSError:
                    exists = False
                if rerooted(t, remapper) is not None:
                    fixable += 1
                elif exists:
                    valid += 1
                else:
                    unresolved.append(t)
                done += 1
                if progress_cb and (done == 1 or done % 5 == 0 or done == total):
                    progress_cb(done, total)
            tot_valid += valid
            tot_fixable += fixable
            tot_unresolved += len(unresolved)
            mark = "🔧  " if fixable else ("⚠  " if unresolved else "✅  ")
            grp = QGroupBox(f"{mark}📁  {m3u.name}".replace("&", "&&"))   # not a mnemonic
            gv = QVBoxLayout(grp)
            gv.addWidget(QLabel(
                i18n.t("%d tracks — <span style='color:#2a7a45;'>%d valid</span> · "
                       "<b style='color:#e07b00; font-size:13px;'>🔧 %d to fix</b> · "
                       "<span style='color:#a33;'>%d unresolved</span>")
                % (valid + fixable + len(unresolved), valid, fixable, len(unresolved))))
            if unresolved:
                lst = QLabel(i18n.t("⚠  unresolved (no match under the search folders):")
                             + "<br>" + "<br>".join("&nbsp;&nbsp;• " + html.escape(str(u))
                                                    for u in unresolved[:15])
                             + ("<br>&nbsp;&nbsp;" + i18n.t("… and %d more") % (len(unresolved) - 15)
                                if len(unresolved) > 15 else ""))
                lst.setWordWrap(True)
                lst.setStyleSheet("color:#a33; font-size:11px;")
                gv.addWidget(lst)
            v.addWidget(grp)
        v.addStretch(1)
        return box, {"valid": tot_valid, "fixable": tot_fixable,
                     "unresolved": tot_unresolved, "playlists": len(m3us)}

    def _fix_dropped_paths(self, paths: list):
        """🧭 Fix & overwrite: rewrite the broken, re-rootable path lines of each dropped
        .m3u IN PLACE — only the file-path lines change. Confirms first (irreversible)."""
        _, _, remapper = self._remap_index()
        if not remapper:
            ask.inform(
                self, "Fix paths",
                "Set a Reference path or a search folder in Settings before fixing "
                "dropped playlists.")
            return
        m3us = [p for p in paths if p.suffix.lower() in PLAYLIST_SUFFIXES]
        fixable = 0
        for m3u in m3us:
            for t in self._m3u_track_paths(m3u):
                if rerooted(t, remapper) is not None:
                    fixable += 1
        if not fixable:
            ask.inform(
                self, "Fix paths",
                "No track paths that can be re-rooted under the search folders.")
            return
        if not ask.confirm(self, "Fix & overwrite",
                i18n.t("Rewrite %d path line(s) across %d playlist(s) in place?\n\n"
                       "Only the file-path lines change — #EXTINF and every other line stay "
                       "exactly as-is. This overwrites the .m3u files on disk; each "
                       "original is kept next to it as <name>.m3u.bak.") % (fixable, len(m3us)), default=False):
            return
        fixed = files_changed = 0
        errors: list[str] = []
        for m3u in m3us:
            try:
                n = rewrite_playlist_paths(m3u, remapper)
            except Exception as exc:
                errors.append(f"{m3u.name}: {exc}")
                continue
            if n:
                fixed += n
                files_changed += 1
        msg = [i18n.t("🧭  Rewrote %d path line(s) in %d playlist(s).") % (fixed, files_changed)]
        if errors:
            msg.append(i18n.t("⚠  Left unchanged:"))
            msg.extend("   • " + e for e in errors)
        # Shown as text (every message box is, see shared/plain_text.py): the
        # lines carry file names and error text.
        ask.inform(self, "Fix paths", "\n".join(msg))
        if fixed:
            # One fixed path lives in one file; more can share one or spread.
            if fixed == 1:
                done = i18n.t("🧭  Fixed 1 path in 1 file")
            elif files_changed == 1:
                done = i18n.t("🧭  Fixed %d paths in 1 file") % fixed
            else:
                done = i18n.t("🧭  Fixed %d paths in %d files") % (fixed, files_changed)
            show_toast(self, done)
