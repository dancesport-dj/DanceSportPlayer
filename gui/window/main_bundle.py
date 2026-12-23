"""🧳 The USB bundle: every deck's playlist with its music copied into one
numbered folder on a stick, written off the GUI thread.

Split off gui.window.main_export as a MainWindow mixin.
"""
import logging
import os
import re
import shutil
import time
from collections import Counter
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QEventLoop, QThread, Signal
from PySide6.QtWidgets import QDialog, QMessageBox

from gui.common import BusyDialog, open_folder, sanitize_filename
from gui.dialogs import UsbBundleFolderDialog, UsbExportDialog, default_save_dir
from planner import i18n
from planner.config import OUTPUT_DIR, playlist_dir
from planner.music.paths import resolve_file
from planner.playlist.m3u import export_flat_m3u, export_m3u, m3u_suffix
from planner.playlist.m3u_bundle import copy_m3u_absolute, m3u_track_sizes, numbered_folder_m3u
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from planner.terms import practice_name
from shared import ask

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.export")

def bundle_name_guess(m3us) -> str:
    """The 🧳 bundle folder's name: the tournament's folder, guessed from the
    folders the exported playlists were loaded from or saved to (`m3us`, None
    for a deck that has no file). Lists in sibling folders name the folder
    above them; otherwise the folder most of them lie in. The app's own output
    folders, the playlist root and a year folder name nothing, and then the
    dated ``Turnier_<date>`` it always was."""
    root = playlist_dir()
    generic = {OUTPUT_DIR, OUTPUT_DIR.parent / "wishlists"}

    def tells(folder: Path) -> bool:
        return (bool(folder.name) and not folder.name.isdigit()
                and folder not in generic
                and folder != root and folder not in root.parents)

    folders = [Path(p).parent for p in m3us if p]
    try:
        common = Path(os.path.commonpath(folders)) if folders else None
    except ValueError:      # on different drives
        common = None
    if common is not None and tells(common):
        return common.name
    for folder, _n in Counter(folders).most_common():
        if tells(folder):
            return folder.name
    return f"Turnier_{date.today().isoformat()}"
def _folder_name(name: str) -> str:
    """A typed folder name made safe on every drive: the signs Windows forbids
    become ``_``; spaces stay, a tournament's name has them."""
    return re.sub(r'[<>:"/\\|?*]', "_", name).strip().rstrip(". ")
BUNDLE_TRACK_RE = re.compile(r"\d(_\d)+ - ")   # "0_0_1 - Title WW29.mp3"
def _is_bundle_dir(folder: Path) -> bool:
    """Whether `folder` holds no more than a USB export writes, so Replace
    deletes nothing else: playlist folders, each with exactly one M3U named
    after it and otherwise only tracks the export numbered (``0_0_1 - …``).
    A person's own library of playlist folders, with its music under the
    songs' own names, is not one. Hidden entries (a Mac's ``._`` files)
    don't count."""
    try:
        for p in folder.iterdir():
            if p.name.startswith("."):
                continue
            if not p.is_dir():
                return False
            m3us = []
            for f in p.iterdir():
                if f.name.startswith("."):
                    continue
                if f.suffix.lower() in PLAYLIST_SUFFIXES:
                    m3us.append(f)
                elif f.is_dir() or not BUNDLE_TRACK_RE.match(f.name):
                    return False
            if len(m3us) != 1 or m3us[0].stem != p.name:
                return False
    except OSError:
        return False
    return True
def _holds_any(folder: Path, paths) -> bool:
    """Whether any of `paths` lies inside `folder` (case folded, no disk access)."""
    root = os.path.normcase(os.path.abspath(folder))
    for p in paths:
        if not p:
            continue
        q = os.path.normcase(os.path.abspath(p))
        if q == root or q.startswith(root.rstrip(os.sep) + os.sep):
            return True
    return False
def bundle_detail(name: str, moved: float, whole: float) -> str:
    """The USB export's file line, led by how far the whole transfer is:
    "312 / 1,204 MB · Title" (the size first, a long title is cut short)."""
    if whole <= 0:
        return name
    return f"{moved / 1e6:,.0f} / {whole / 1e6:,.0f} MB · {name}"
def _copied_bytes(files) -> int:
    """What the copies weigh. A copy gone already (the stick pulled) counts
    nothing: the size is for the summary, not worth losing it over."""
    total = 0
    for p in files:
        try:
            total += p.stat().st_size
        except OSError as exc:
            log.warning("🧳 Copied track no longer readable\n"
                        "path: %s\n"
                        "error: %s", p, exc)
    return total
class _BundleAbort(Exception):
    """Raised inside the USB-export progress callback when the user hit Cancel."""
class _BundleWriter(QThread):
    """Writes the USB-export jobs into the bundle off the GUI thread — every
    track is copied to the stick, seconds per file on a slow one. The outcome
    is read from its attributes once it has finished."""

    message = Signal(str)
    # (done, total, title, eta_seconds, bytes_done, bytes_total)
    progress = Signal(int, int, str, float, float, float)

    def __init__(self, bundle: Path, jobs: list, parent=None):
        super().__init__(parent)
        self.bundle = bundle
        self.jobs = jobs
        self.cancelled = False
        self.aborted = False
        self.copied_files: list[Path] = []
        self.copied_bytes = 0
        self.created: list[Path] = []   # the playlist folders made, for an abort
        self.written: list[str] = []
        self.errors: list[str] = []
        self.missing_total = 0

    def cancel(self):
        self.cancelled = True

    def _prog(self, done: int, sizes: list[int], name: str, t0: float):
        """Track `done` of the whole bundle's `sizes` is up next. The time
        left runs over the whole transfer: the time per byte so far times the
        bytes still to go, so a long title weighs as much as it takes; none
        before the first one is through."""
        if self.cancelled:
            raise _BundleAbort()
        moved = float(sum(sizes[:done - 1]))
        whole = float(sum(sizes))
        elapsed = time.monotonic() - t0
        eta = elapsed * (whole - moved) / moved if moved > 0 else -1.0
        self.progress.emit(done, len(sizes), name, eta, moved, whole)

    def run(self):
        used_names = set()

        def _uniq_name(title: str, fallback: str) -> str:
            base = sanitize_filename(title) or fallback
            uniq = base
            k = 2
            # Never into a folder already there: in a picked folder that may
            # be an older export the new copies would mix with.
            while uniq.lower() in used_names or (self.bundle / uniq).exists():
                uniq = f"{base}_{k}"
                k += 1
            used_names.add(uniq.lower())
            return uniq

        try:
            # Every M3U first — quick, no music yet — so the progress and the
            # time left can run over all the tracks of the bundle.
            m3us = []
            for title, write_fn in self.jobs:
                self.message.emit(title)
                if self.cancelled:
                    raise _BundleAbort()
                try:
                    uniq = _uniq_name(title, "Playlist")
                    folder = self.bundle / uniq
                    folder.mkdir(parents=True)
                    self.created.append(folder)
                    out = write_fn(folder / f"{uniq}{m3u_suffix()}")
                    m3us.append((title, uniq, out, m3u_track_sizes(out)))
                except Exception as exc:
                    self.errors.append(f"{title}: {exc}")
            sizes = [s for *_rest, own in m3us for s in own]
            before = 0
            t0 = time.monotonic()
            for title, uniq, out, own in m3us:
                self.message.emit(title)
                try:
                    files, miss = numbered_folder_m3u(
                        out, progress_cb=lambda i, _n, name, b=before:
                        self._prog(b + i, sizes, name, t0))
                    self.copied_files += files
                    self.copied_bytes += _copied_bytes(files)
                    self.missing_total += miss
                    self.written.append(uniq)
                except _BundleAbort:
                    raise
                except Exception as exc:
                    self.errors.append(f"{title}: {exc}")
                before += len(own)
        except _BundleAbort:
            self.aborted = True


class BundleExportMixin(MainWindowHost):
    """🧳 Playlists and their music out to a USB stick, in one folder."""

    def _export_bundle(self):
        """🧳 USB export: each exported playlist becomes its own sub-folder holding
        the tracks copied in numbered play order (``0_0_1 - Title WW29.mp3``) plus
        the playlist's M3U pointing at those copies — so each folder plays in
        order even without the M3U (imported file-by-file on a USB player /
        UltraMixer at the venue, no 🧭 path fixing needed there).

        Asks first WHAT to bundle, in any combination: the open decks, the 📅
        tournament day, the party list, the ⭐ wishlists with titles, saved .m3u
        files dragged in. Each gets a folder of its own. The 📦 venue pack is
        offered there too, and runs `_export_venue_pack` instead."""
        decks = [t for t in self._deckset.decks if t.rowCount() > 0]
        day = [t for t in self._deckset.day_decks if t.rowCount() > 0]
        wishes = [t for t in self._deckset.wishlists if t.wishlist_entries()]
        party = self._deckset.warmup_table
        party_entries = party.row_meta.entries() if self._warmup_has_content() else []
        usb_dialog = UsbExportDialog(
            self, n_decks=len(decks), n_day=len(day),
            day_selected=self.grid.deck_tabs.currentWidget() is self.grid.day_tabs,
            n_wish=len(wishes), n_party=len(party_entries),
            deck_names=[self.deck(t).name or "Playlist" for t in decks],
            wish_names=[self.deck(t).name or "Wishlist" for t in wishes])
        accepted = usb_dialog.exec() == QDialog.DialogCode.Accepted
        usb_dialog.deleteLater()
        if not accepted:
            return
        if usb_dialog.venue_pack():
            self._export_venue_pack()
            return
        if usb_dialog.include_decks() and usb_dialog.deck_picks():
            decks = [decks[i] for i in usb_dialog.deck_picks()]
        if usb_dialog.include_wishlists() and usb_dialog.wish_picks():
            wishes = [wishes[i] for i in usb_dialog.wish_picks()]
        selected = (decks if usb_dialog.include_decks() else []) + (day if usb_dialog.include_day() else [])
        jobs, skipped = self._bundle_jobs_for_decks(selected)
        flat = []
        if usb_dialog.include_party():
            flat.append((party, self.deck(party).name or practice_name(), party_entries))
        if usb_dialog.include_wishlists():
            flat += [(t, self.deck(t).name or "Wishlist", t.wishlist_entries()) for t in wishes]
        for _t, title, entries in flat:
            jobs.append((title.replace("·", "-"), lambda out, e=entries:
                         Path(export_flat_m3u(e, out.stem, out_path=out))))
        sources = [getattr(t, "m3u_path", None) for t in selected + [f[0] for f in flat]]
        in_use = []
        for p in usb_dialog.dropped_paths():
            # Pre-saved playlists: each dropped .m3u is copied into its folder
            # with its track lines made absolute (an earlier bundle names bare
            # files next to it), then the copy is rewritten to the numbered
            # track names.
            jobs.append((p.stem, lambda out, src=p: copy_m3u_absolute(src, out)))
            sources.append(p)
            in_use += self._m3u_track_paths(p)
        if not jobs:
            self.statusBar().showMessage("Nothing to export — all playlists are empty.")
            return
        in_use += sources + [e.path for t in selected for e in t.wishlist_entries()]
        in_use += [e.path for _t, _title, entries in flat for e in entries]
        # …and the copy the app plays instead of a file that is gone.
        in_use += [resolve_file(p, self._settings) for p in in_use if p]
        picked = self._pick_bundle_dir(bundle_name_guess(sources), in_use)
        if picked is None:
            return
        bundle, own_folder = picked
        self._write_bundle(bundle, jobs, skipped, own_folder=own_folder)

    def _bundle_jobs_for_decks(self, decks) -> tuple[list, list[str]]:
        """(title, write_fn) bundle jobs for the given decks — ``write_fn(out)``
        writes the playlist's M3U at `out` and returns its path. A stacked 📅
        day-plan deck yields one job per competition. Second value: the titles
        skipped because their deck had nothing to export."""
        jobs, skipped = [], []
        for t in decks:
            title = (self.deck(t).name or "Playlist").replace("·", "-")
            data = self._serialize_playlist_state(t)
            if not data:
                skipped.append(title)
                continue
            if data.get("mode") == "Theme":
                entries = self._resolve_paths(data.get("theme_entries", []),
                                              self._export_resolver(t))
                if not entries:
                    skipped.append(title)
                    continue
                jobs.append((title, lambda out, e=entries:
                             Path(export_flat_m3u(e, out.stem, out_path=out))))
                continue
            for comp, playlist, c_dances, c_cls in self._deck_export_jobs(
                    data, self._export_resolver(t)):
                jobs.append(((comp or title).replace("·", "-"),
                             lambda out, pl=playlist, dl=c_dances, cl=c_cls:
                             Path(export_m3u(pl, dl, out.stem, cl, out_path=out))))
        return jobs, skipped

    def _pick_bundle_dir(self, guess: str, in_use=()) -> tuple[Path, bool] | None:
        """Pick the target drive / folder, then the bundle folder in it, named
        after the tournament (`guess` filled in): on a drive's top level
        always, in a sub folder only if wanted, else straight into it. A
        folder to make that already exists asks Replace / Keep both / Cancel,
        so nothing is ever silently overwritten. `in_use`: the files this
        export reads — an old bundle holding one of them (a deck loaded from
        the stick) cannot be replaced, it would be gone before the copy.
        → (bundle, whether the bundle folder was made for it); None: cancelled."""
        root = ask.pick_folder(
            self, "USB export — pick the target drive / folder",
            str(default_save_dir()))
        if not root:
            return None
        root = Path(root)
        folder_dialog = UsbBundleFolderDialog(self, root, guess, os.path.ismount(root))
        accepted = folder_dialog.exec() == QDialog.DialogCode.Accepted
        folder_dialog.deleteLater()
        if not accepted:
            return None
        if folder_dialog.into_root():
            return root, False
        name = _folder_name(folder_dialog.name()) or guess
        bundle = root / name
        if bundle.exists():
            # Only an older export can be replaced: a folder of that name
            # with anything else in it is the user's, and stays.
            replaceable = _is_bundle_dir(bundle)
            reads_it = replaceable and _holds_any(bundle, in_use)
            box = QMessageBox(self)
            box.setWindowTitle("USB export")
            box.setIcon(QMessageBox.Icon.Question)
            if replaceable and not reads_it:
                box.setText(i18n.t("“%s” already exists in the target folder.\n"
                                   "Replace it, or keep both?") % bundle)
                replace_btn = box.addButton("Replace",
                                            QMessageBox.ButtonRole.DestructiveRole)
            elif reads_it:
                box.setText(i18n.t("“%s” already exists in the target folder, and "
                                   "this export reads tracks from it, so it cannot "
                                   "be replaced.\nKeep both?") % bundle)
                replace_btn = None
            else:
                box.setText(i18n.t("“%s” already exists in the target folder and "
                                   "holds more than a USB export, so it cannot be "
                                   "replaced.\nKeep both?") % bundle)
                replace_btn = None
            keep_btn = box.addButton("Keep both", QMessageBox.ButtonRole.ActionRole)
            box.addButton(QMessageBox.StandardButton.Cancel)
            box.setDefaultButton(keep_btn)
            box.exec()
            if replace_btn is not None and box.clickedButton() is replace_btn:
                try:
                    shutil.rmtree(bundle)
                except OSError as exc:
                    log.warning("⚠️ USB export could not remove the old bundle\n"
                                "folder: %s\n"
                                "error: %s", bundle, exc)
                    ask.error(self, "USB export", i18n.t(
                        "Could not remove “%s”:\n%s\n\n"
                        "It may be partly deleted; nothing was exported.")
                        % (bundle, exc))
                    return None
            elif box.clickedButton() is keep_btn:
                n = 2
                while bundle.exists():
                    bundle = root / f"{name}_{n}"
                    n += 1
            else:
                return None
        try:
            bundle.mkdir(parents=True)
        except OSError as exc:
            log.warning("⚠️ USB export could not create the bundle folder\n"
                        "folder: %s\n"
                        "error: %s", bundle, exc)
            ask.error(self, "USB export", i18n.t(
                "Could not create “%s”:\n%s") % (bundle, exc))
            return None
        return bundle, True

    def _write_bundle(self, bundle: Path, jobs: list, skipped: list[str],
                      own_folder: bool = True):
        """Write the (title, write_fn) jobs into the bundle — one numbered folder
        per playlist — behind an abortable progress dialog. Cancel (or ESC) stops
        the copy and removes the incomplete bundle folder; written into a folder
        the user picked (`own_folder` False), only the playlist folders made."""
        dlg = BusyDialog(self, message="🧳 Exporting venue bundle…", cancelable=True)
        dlg.show_after(250)
        worker = _BundleWriter(bundle, jobs, self)
        worker.message.connect(lambda title: dlg.set_message(f"🧳 {title}"))
        worker.progress.connect(
            lambda done, total, name, eta, moved, whole: dlg.set_progress(
                done, total, bundle_detail(name, moved, whole), eta))
        dlg.cancel_requested.connect(worker.cancel)
        # Queued from the worker's thread, so a quit posted before exec()
        # starts still ends the loop.
        loop = QEventLoop()
        worker.finished.connect(loop.quit)
        worker.start()
        loop.exec()
        dlg.deleteLater()      # children of the window: kept, every export adds two
        worker.deleteLater()   # (deferred: finish() below still reaches the dialog)

        copied_files = worker.copied_files
        written, errors = worker.written, worker.errors
        missing_total = worker.missing_total
        if worker.aborted:
            dlg.finish()
            for folder in ([bundle] if own_folder else worker.created):
                shutil.rmtree(folder, ignore_errors=True)
            log.info("🧳 USB export aborted by the user\n"
                     "removed incomplete bundle: %s", bundle)
            self.statusBar().showMessage(
                "🧳 USB export aborted — incomplete bundle removed.")
            return
        dlg.finish()

        size_mb = worker.copied_bytes / 1e6
        log.info("🧳 Venue bundle written\n"
                 "folder: %s\n"
                 "playlist folders: %d\n"
                 "tracks copied: %d (%.0f MB)\n"
                 "missing: %d", bundle.name, len(written), len(copied_files),
                 size_mb, missing_total)
        self.statusBar().showMessage(
            i18n.t("🧳 Bundle: %d playlist folder(s), %d track(s), %s MB → %s")
            % (len(written), len(copied_files), f"{size_mb:.0f}", bundle))
        lines = [i18n.t("Bundle written to:\n%s") % bundle,
                 i18n.t("%d playlist folder(s) · %d track(s) · %s MB — each folder "
                        "holds the tracks numbered in play order plus the playlist's "
                        "M3U, so it plays even without the M3U.")
                 % (len(written), len(copied_files), f"{size_mb:.0f}")]
        if missing_total:
            lines.append(i18n.t("⚠ %d track(s) were missing on disk and kept "
                                "their original absolute path.") % missing_total)
        if skipped:
            lines.append(i18n.t("Skipped (empty): %s") % ", ".join(skipped))
        if errors:
            lines.append(i18n.t("Errors:") + "\n" + "\n".join(f"  • {e}" for e in errors))
        box = QMessageBox(self)
        box.setWindowTitle("USB export")
        box.setIcon(QMessageBox.Icon.Warning if (errors or missing_total)
                    else QMessageBox.Icon.Information)
        box.setText("\n\n".join(lines))
        open_btn = None
        if written:
            open_btn = box.addButton("📂  Open folder", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        if open_btn is not None and box.clickedButton() is open_btn:
            open_folder(bundle, self)
