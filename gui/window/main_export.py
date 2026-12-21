"""💾 Writing playlists out: .m3u files, numbered folders and the USB bundle.

Split off gui/window/main_persist.py as a MainWindow mixin — everything that leaves the
app as a file the desk can carry to the hall.
"""
import logging
import re
import time
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QEventLoop, QThread, QTimer, Signal
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QDialog,
    QMessageBox,
)

from gui.common import (
    BusyDialog,
    open_folder,
    sanitize_filename,
)
from gui.decks.deck_snapshot import renumbered_rounds, without_hidden_dances
from gui.dialogs import (  # auto-resolved
    AUTOSAVE,
    default_save_dir,
)
from gui.dialogs.export_dialogs import SaveAllDialog
from gui.dialogs.venue_parts_dialog import ask_pack_parts
from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from gui.window.main_bundle import BundleExportMixin
from planner import i18n
from planner.config import OUTPUT_DIR
from planner.event import venue_pack
from planner.models import split_day_rounds
from planner.music.paths import PathRemapper, is_probeable
from planner.playlist.m3u import export_flat_m3u, export_m3u, m3u_suffix, m3u_target
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES
from planner.store import state_dir
from planner.terms import practice_name
from shared import ask
from shared.appearance import presenter_themes
from shared.stores import (
    CARTWALL,
    NOTEPAD,
    NOTEPAD_WRITER,
    SETTINGS,
    read_settings,
    save_settings,
)
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.export")


def _repaint():
    """Let a save's progress bar paint, and nothing else in. Its dialog only
    blocks the window once it shows, 250 ms in; before that a queued click
    (a second 💾 Save-all) would start a whole save inside this one."""
    QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)


OFF_REFERENCE_SHOWN = 15


class _ReferenceMapper:
    """Re-roots track paths under the Referenzpfad and remembers every track
    that has no copy there (in first-seen order, once each)."""

    def __init__(self, root: str):
        self.root = root
        self.remapper = PathRemapper([root])
        self.missing: list[Path] = []

    def __call__(self, path: Path) -> Path:
        hit = self.remapper.remap(path)
        if hit is not None:
            return hit
        if path not in self.missing:
            self.missing.append(path)
        return path


def _track_sizes(tracks) -> dict:
    """{track: size in bytes} for the tracks a venue pack can take along. A
    track that is gone by the time it is stat'ed (a NAS that dropped) is left
    out, as write_pack leaves it out."""
    sizes = {}
    for track in tracks:
        if not is_probeable(track):
            continue
        try:
            sizes[track] = Path(track).stat().st_size
        except OSError:
            continue
    return sizes


def _path_lines(paths: list[Path]) -> str:
    lines = [f"  • {p}" for p in paths[:OFF_REFERENCE_SHOWN]]
    if len(paths) > OFF_REFERENCE_SHOWN:
        lines.append(i18n.t("  … and %d more") % (len(paths) - OFF_REFERENCE_SHOWN))
    return "\n".join(lines)


def _badged(badge: str, name: str) -> str:
    """`name` behind its badge, once: a name that starts with it already
    ("⭐ Requests") keeps just its own."""
    if not badge or name.startswith(badge):
        return name
    return f"{badge} {name}"


class ReplaceAnswers:
    """💾 Save all's answers for files already there: each one is asked about
    (`ask_file(path)` → "replace", "all", "keep" or "keep_all") until
    Replace all or Keep all."""

    def __init__(self, ask_file):
        self.ask_file = ask_file
        self.replace_all = False
        self.keep_all = False
        self.kept: list[str] = []

    def allows(self, out: Path) -> bool:
        """May `out` be written? A kept file is noted for the summary."""
        if self.replace_all or not out.exists():
            return True
        answer = "keep_all" if self.keep_all else self.ask_file(out)
        self.replace_all = answer == "all"
        self.keep_all = answer == "keep_all"
        if answer in ("keep", "keep_all"):
            self.kept.append(out.name)
            return False
        return True


def unique_name(title: str, fallback: str, used_names: set[str]) -> str:
    """A file name for `title` that no earlier one in `used_names` has: two
    decks or competitions sharing a name get `_2`, `_3`, … Case-blind, since
    "Final" and "final" are one file on Windows and macOS. Records the name."""
    base = sanitize_filename(title) or fallback
    uniq = base
    n = 2
    while uniq.casefold() in used_names:
        uniq = f"{base}_{n}"
        n += 1
    used_names.add(uniq.casefold())
    return uniq


def _off_reference_text(path_for: _ReferenceMapper | None) -> str:
    """The ⚠ paragraphs naming the exported titles missing on the Referenzpfad,
    or "" when there are none. A title on no disk at all gets its own: its path
    can name the Referenzpfad itself, and moving files would not help it."""
    if path_for is None or not path_for.missing:
        return ""
    off = [p for p in path_for.missing if is_probeable(p)]
    gone = [p for p in path_for.missing if not is_probeable(p)]
    parts = []
    if off:
        parts.append(i18n.t("⚠ %d title(s) are not on the Reference path\n%s\n"
                            "and were saved with their own path:") % (len(off), path_for.root)
                     + "\n" + _path_lines(off))
    if gone:
        parts.append(i18n.t("⚠ %d title(s) are not on disk any more\n"
                            "and were saved with their old path:") % len(gone)
                     + "\n" + _path_lines(gone))
    return "\n\n".join(parts)





def with_m3u_suffix(path: Path) -> Path:
    """`path` as a playlist file: ".m3u"/".m3u8" stay, anything else is APPENDED —
    "Playlist v1.2" is a name with a dot in it, not a file type to replace."""
    if path.suffix.lower() in PLAYLIST_SUFFIXES:
        return path
    return path.with_name(path.name + m3u_suffix())







class _VenueJob(QThread):
    """Runs one venue-pack write or unpack off the GUI thread — with the music
    it copies hundreds of MB. `fn(progress, cancelled)`; the outcome is read
    from `result` / `error` once it has finished."""

    progress = Signal(int, int)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self.fn = fn
        self.cancelled = False
        self.result: Any = None   # what fn returned
        self.error: BaseException | None = None

    def cancel(self):
        self.cancelled = True

    def run(self):
        try:
            self.result = self.fn(self.progress.emit, lambda: self.cancelled)
        except BaseException as exc:    # handed to the GUI thread, raised there
            self.error = exc


class ExportMixin(BundleExportMixin, MainWindowHost):
    """💾 Playlists out to disk: single .m3u, day folders, USB bundle."""

    # ── 📦 Venue pack (⚙ Settings) ─────────────────────────────────────────────
    def _run_venue_job(self, message: str, fn):
        """Run `fn(progress, cancelled)` behind an abortable progress dialog and
        return what it returns; raises what it raised."""
        dlg = BusyDialog(self, message=message, cancelable=True)
        dlg.show_after(250)
        job = _VenueJob(fn, self)
        job.progress.connect(dlg.set_progress)
        dlg.cancel_requested.connect(job.cancel)
        loop = QEventLoop()
        job.finished.connect(loop.quit)
        job.start()
        loop.exec()
        dlg.finish()
        dlg.deleteLater()      # children of the window: kept, every job adds two
        job.deleteLater()
        if job.error is not None:
            raise job.error
        return job.result

    def _export_venue_pack(self):
        """📦 This desk — settings, decks, cartwall and keys, the notes, the
        music if wanted — to one file for another PC."""
        title = "Export venue pack"
        # What is on screen, not what was last written.
        landed = self._autosave_playlist()
        self._save_cartwall(edit=False)
        self.notepad_dock.save()
        NOTEPAD_WRITER.flush()
        save_settings(self._settings)
        docs = {}
        for store, read in ((SETTINGS, read_settings), (AUTOSAVE, AUTOSAVE.read),
                            (CARTWALL, CARTWALL.read)):
            obj = read()
            if store is SETTINGS and isinstance(obj, dict):
                # 🖥 A presenter theme of your own goes along, its picture inside.
                obj = presenter_themes.with_carried_theme(obj)
            if obj is not None:
                docs[store.name] = obj
        notes = NOTEPAD.read()
        # An empty sheet stays at home: it would wipe the venue laptop's notes.
        if isinstance(notes, dict) and notes.get("sheet"):
            docs[NOTEPAD.name] = notes
        if landed is False:
            # The file on disk is from before the latest edits (review B25):
            # the desk goes into the pack from memory instead.
            env = self._build_env()
            if env is None:
                return   # the snapshot failed and said so in the status bar
            docs[AUTOSAVE.name] = env
        tracks = venue_pack.track_paths(*docs.values())
        sizes = _track_sizes(tracks)
        present, size_mb = list(sizes), sum(sizes.values()) / 1e6
        with_music = ask.decide(
            self, title,
            i18n.t("Include the music files?\n\n"
                   "Yes: the %d track(s) the decks and the cartwall use go into "
                   "the pack too (%s MB) — the other PC needs nothing else.\n"
                   "No: settings, decks and cartwall only — the other PC has the "
                   "music already.") % (len(present), f"{size_mb:.0f}"),
            default=False)
        if with_music is None:
            return
        # The name tells a pack with music apart on the stick, before anyone opens it.
        mark = "-with-music" if with_music else ""
        chosen = ask.save_file(
            self, title,
            str(Path.home() / f"venue-{date.today().isoformat()}{mark}{venue_pack.SUFFIX}"),
            i18n.t("Venue packs") + f" (*{venue_pack.SUFFIX});;"
            + i18n.t("All files") + " (*)")
        if not chosen:
            return
        dest = Path(chosen)
        try:
            res = self._run_venue_job(
                "📦 Writing the venue pack…",
                lambda progress, cancelled: venue_pack.write_pack(
                    dest, docs, with_music, progress, cancelled))
        except venue_pack.VenuePackCancelled:
            self.statusBar().showMessage("📦 Venue pack cancelled — nothing was written.")
            return
        except OSError as exc:
            ask.warn(self, title, i18n.t("Could not write the file:") + "\n\n" + str(exc))
            return
        lines = [i18n.t("📦 Venue pack saved to:\n%s") % dest]
        if with_music:
            lines.append(i18n.t("%d track(s) included.") % res.tracks)
        if res.missing:
            lines.append(i18n.t("⚠ %d track(s) were missing on disk and are not "
                                "in the pack.") % len(res.missing))
        ask.inform(self, title, "\n\n".join(lines))

    def dragEnterEvent(self, e):
        if self._dropped_venue_pack(e) is not None:
            e.acceptProposedAction()

    def dropEvent(self, e):
        pack = self._dropped_venue_pack(e)
        if pack is not None:
            e.acceptProposedAction()
            self._import_venue_pack(pack)

    @staticmethod
    def _dropped_venue_pack(e) -> Path | None:
        """The venue pack among the dragged files, if there is one."""
        for url in e.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.suffix.lower() == venue_pack.SUFFIX:
                return path
        return None

    def _import_venue_pack(self, src: Path | None = None):
        """📥 A venue pack from another PC: staged now, put in place at the
        next start (closing the window would write over it otherwise).
        `src` is the dropped file; without it the file dialog asks."""
        title = "Import venue pack"
        if not isinstance(src, Path):
            chosen = ask.open_file(
                self, title, str(Path.home()),
                i18n.t("Venue packs") + f" (*{venue_pack.SUFFIX});;"
                + i18n.t("All files") + " (*)")
            if not chosen:
                return
            src = Path(chosen)
        try:
            pack = venue_pack.read_pack(src)
        except venue_pack.VenuePackError as exc:
            ask.warn(self, title, i18n.t("This is no venue pack:") + "\n\n" + str(exc))
            return
        # Not everything has to come: a pack carries settings, decks and
        # cartwall, and the operator may want only one of them from it. A
        # pack of one part is asked about too: a drop must not stage alone.
        parts = ask_pack_parts(
            self, [n for n in venue_pack.PACK_FILES if n in pack.docs])
        if parts is None:
            return
        music_dir = None
        # Settings alone name no track: nothing to unpack then.
        if pack.music and parts != [venue_pack.SETTINGS_FILE]:
            unpack = ask.decide(
                self, title,
                i18n.t("The pack carries %d music file(s).\n\n"
                       "Yes: unpack them into a folder of this PC — the decks and "
                       "the cartwall then play them from there.\n"
                       "No: leave them in the pack — this PC has the music "
                       "already (🧭 Fix paths finds it if it lives elsewhere).")
                % len(pack.music))
            if unpack is None:
                return
            if unpack:
                folder = ask.pick_folder(
                    self, i18n.t("Folder for the venue pack's music"), str(Path.home()))
                if not folder:
                    return
                music_dir = Path(folder)
        try:
            self._run_venue_job(
                "📥 Unpacking the venue pack…",
                lambda progress, cancelled: venue_pack.stage_import(
                    src, state_dir(), music_dir, progress, cancelled, only=parts))
        except venue_pack.VenuePackCancelled:
            self.statusBar().showMessage("📥 Venue pack import cancelled.")
            return
        except (OSError, venue_pack.VenuePackError) as exc:
            ask.warn(self, title, i18n.t("The import did not run:") + "\n\n" + str(exc))
            return
        log.info("📥 Venue pack staged\n"
                 "file: %s\n"
                 "music: %s", src, music_dir or "not unpacked")
        # After ⚙ Settings has closed and applied what it holds — the restart
        # closes the main window, which must not happen under an open dialog.
        QTimer.singleShot(0, lambda: self._offer_restart(
            title,
            "The venue pack takes over at the next start: settings, decks and "
            "cartwall are replaced then, and what they replace is kept in a "
            "before-venue-import folder.\n\n"
            "Anything you change before that is lost.\n\n"
            "Restart now?"))

    def _export_path_for(self) -> _ReferenceMapper | None:
        """The track-path mapper a saved .m3u is written through: every title
        with a copy under the Referenzpfad (Settings) is named by that copy, so
        a list gathered from the C: and the F: library leaves on one drive. A
        title with no copy there keeps its own path and is noted in the
        mapper's `missing`. None without a Referenzpfad."""
        root = ((getattr(self, "_settings", None) or {}).get("reference_path") or "").strip()
        return _ReferenceMapper(root) if root else None

    def _warn_off_reference(self, path_for: _ReferenceMapper | None):
        """⚠ After a single save: name the titles that are not on the Referenzpfad."""
        text = _off_reference_text(path_for)
        if text:
            ask.warn(self, "Titles saved with their own path", text)

    def _save_all_playlists(self, decks=None):
        """💾 Save-all: export every non-empty playlist deck to its own .m3u in the
        playlist folder in one go. Each file is named after the deck's title (dated in
        the playlist folder, so repeated saves don't clobber; the name only in a
        folder of your own). The 🤸 Eintanzen panel goes out with them, flat.
        Wishlists are saved too, into a separate ``wishlists`` sub-folder (also name +
        date/time). Given `decks` (a Group tab's page), only those are saved."""
        only = decks is not None
        decks = [t for t in (decks if only else self._deckset.decks + self._deckset.day_decks)
                 if t.rowCount() > 0]
        wishes = [] if only else [t for t in self._deckset.wishlists
                                  if t.wishlist_entries()]
        # The 🤸 Eintanzen panel is neither a deck nor a wishlist, and it is the
        # one list an evening is actually run from — it saves along with them,
        # flat and with its rounds, into the playlist folder.
        warmup = (self._deckset.warmup_table
                  if not only and self._warmup_has_content()
                  and self._deckset.warmup_table.row_meta.entries()
                  else None)
        if not decks and not wishes and warmup is None:
            self.statusBar().showMessage("Nothing to save — all playlists are empty.")
            return
        choice = self._ask_save_all(decks + ([warmup] if warmup is not None else []) + wishes)
        if choice is None:
            return
        picked, folder = choice
        decks = [t for t in decks if t in picked]
        warmup = warmup if warmup in picked else None
        wishes = [t for t in wishes if t in picked]
        out_dir = folder or OUTPUT_DIR
        # Dated in the playlist folder, where saves pile up; in a folder of
        # your own the list's name only (Marcel 2026-12-06).
        dated = folder is None
        saved, skipped, errors = [], [], []
        used_names = set()
        path_for = self._export_path_for()
        # One determinate dialog ticking over the decks (appears only if it takes a moment).
        dlg = BusyDialog(self, message="💾 Saving all playlists…")
        dlg.show_after(250)
        # The bar may show while a question waits, and it is modal: the
        # question is its child, so it stays on top (Marcel 2026-12-07).
        replacing = ReplaceAnswers(lambda path: self._ask_replace_file(path, parent=dlg))
        for i, t in enumerate(decks, 1):
            title = (self.deck(t).name or "Playlist").replace("·", "-")
            dlg.set_progress(i, len(decks), title)
            _repaint()
            try:
                data = self._serialize_playlist_state(t)
                if not data:
                    skipped.append(title)
                    continue
                if data.get("mode") == "Theme":
                    entries = [e for e in (self._resolve_entry(p)
                                           for p in data.get("theme_entries", [])) if e]
                    if not entries:
                        skipped.append(title)
                        continue
                    target = m3u_target(unique_name(title, "Playlist", used_names),
                                        dated, out_dir)
                    if not replacing.allows(target):
                        continue
                    out = export_flat_m3u(entries, target.stem, path_for=path_for,
                                          out_path=target)
                    t.m3u_path = Path(out)
                    saved.append(Path(out).name)
                    continue
                # A stacked 📅 day-plan deck splits into one M3U per competition.
                for comp, playlist, c_dances, c_cls in self._deck_export_jobs(data):
                    name = unique_name((comp or title).replace("·", "-"), "Playlist", used_names)
                    target = m3u_target(name, dated, out_dir)
                    if not replacing.allows(target):
                        continue
                    out = export_m3u(playlist, c_dances, name, c_cls, path_for=path_for,
                                     out_path=target)
                    t.m3u_path = Path(out)
                    saved.append(Path(out).name)
            except Exception as exc:
                errors.append(f"{title}: {exc}")
        if warmup is not None:
            title = (self.deck(warmup).name or practice_name()).replace("·", "-")
            dlg.set_progress(1, 1, title)
            _repaint()
            target = m3u_target(unique_name(title, practice_name(), used_names),
                                dated, out_dir)
            try:
                if replacing.allows(target):
                    out = export_flat_m3u(warmup.row_meta.entries(), target.stem,
                                          path_for=path_for, out_path=target,
                                          heat_rounds=warmup.heat_plan)
                    warmup.m3u_path = Path(out)
                    saved.append(Path(out).name)
            except Exception as exc:
                errors.append(f"{title}: {exc}")
        # Beside the playlist folder as before; inside a folder of your own.
        wish_dir = folder / "wishlists" if folder else OUTPUT_DIR.parent / "wishlists"
        saved_wish = self._save_wishlists(wishes, dlg, path_for, errors, wish_dir,
                                          dated=dated, replacing=replacing)
        dlg.finish()
        if saved or saved_wish:
            n_total = len(saved) + len(saved_wish)
            self.statusBar().showMessage(
                (i18n.t("💾 Saved %d playlist → %s") if n_total == 1
                 else i18n.t("💾 Saved %d playlists → %s")) % (n_total, out_dir))
        self._report_save_all(saved, saved_wish, (out_dir, wish_dir), skipped, errors,
                              path_for, kept=replacing.kept)

    def _ask_save_all(self, lists):
        """The 💾 Save all window: (the ticked `lists`, a folder of your own or
        None for the playlist folder), or None on Cancel. The folder becomes
        the one the single save opens in next, and the other way round."""
        settings = self._settings
        names = [self._save_all_label(t) for t in lists]
        dlg = SaveAllDialog(self, names, OUTPUT_DIR,
                            settings.get("save_dir") or str(default_save_dir()))
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return None
        folder = dlg.folder()
        if folder is not None:
            settings["save_dir"] = str(folder)
            save_settings(settings)
        return [lists[i] for i in dlg.picks()], folder

    def _save_all_label(self, table) -> str:
        """A list's line in the 💾 Save all window: its badge and its name."""
        deck = self.deck(table)
        if table in self._deckset.wishlists:
            return _badged("⭐", deck.name or "Wishlist")
        if table is self._deckset.warmup_table:
            return _badged("🤸", deck.name or practice_name())
        return _badged(deck.letter, deck.name or "Playlist")

    def _ask_replace_file(self, path: Path, *, parent=None) -> str:
        """`path` is already there: "replace", "all" (Replace all), "keep" or
        "keep_all" (Keep all).
        Keep is what Enter and Escape give, so nothing is lost by a key.
        `parent`: the progress bar, which the question must stand above."""
        box = QMessageBox(parent or self)
        box.setWindowTitle("Save all playlists")
        box.setIcon(QMessageBox.Icon.Question)
        box.setText(i18n.t("%s already exists.\n\nReplace it?") % path.name)
        replace = box.addButton("Replace", QMessageBox.ButtonRole.AcceptRole)
        replace_all = box.addButton("Replace all", QMessageBox.ButtonRole.YesRole)
        keep = box.addButton("Keep it", QMessageBox.ButtonRole.RejectRole)
        keep_all = box.addButton("Keep all", QMessageBox.ButtonRole.NoRole)
        box.setDefaultButton(keep)
        box.setEscapeButton(keep)
        box.exec()
        answers: dict[QAbstractButton, str] = {
            replace: "replace", replace_all: "all", keep_all: "keep_all"}
        return answers.get(box.clickedButton(), "keep")

    def _report_save_all(self, saved, saved_wish, dirs, skipped, errors,
                         path_for, *, kept=()):
        """The summary box after 💾 Save-all, with 📂 Open folder. `dirs`:
        (where the playlists went, where the wishlists went)."""
        out_dir, wish_dir = dirs
        lines = []
        if saved:
            lines.append(i18n.t("Saved %d playlist(s) to:\n%s") % (len(saved), out_dir)
                         + "\n\n" + "\n".join(f"  • {n}" for n in saved))
        if saved_wish:
            lines.append(i18n.t("Saved %d wishlist(s) to:\n%s") % (len(saved_wish), wish_dir)
                         + "\n\n" + "\n".join(f"  • {n}" for n in saved_wish))
        if skipped:
            lines.append(i18n.t("Skipped (empty): %s") % ", ".join(skipped))
        if kept:
            lines.append(i18n.t("Kept as they were: %s") % ", ".join(kept))
        off_reference = _off_reference_text(path_for)
        if off_reference:
            lines.append(off_reference)
        if errors:
            lines.append(i18n.t("Errors:") + "\n" + "\n".join(f"  • {e}" for e in errors))
        box = QMessageBox(self)
        box.setWindowTitle("Save all playlists")
        box.setIcon(QMessageBox.Icon.Warning if (errors or off_reference)
                    else QMessageBox.Icon.Information)
        box.setText("\n\n".join(lines))
        # Offer to jump straight to the folder when at least one file was written.
        open_btn = None
        if saved or saved_wish:
            open_btn = box.addButton("📂  Open folder", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        if open_btn is not None and box.clickedButton() is open_btn:
            open_folder(out_dir if saved else wish_dir, self)

    def _save_wishlists(self, wishes, dlg, path_for, errors, wish_dir, *, dated=True,
                        replacing):
        """Each wishlist into its own file in `wish_dir`, dated unless `dated`
        is False, a file already there only as `replacing` allows; the names
        written."""
        saved_wish = []
        wish_names = set()
        for i, t in enumerate(wishes, 1):
            title = (self.deck(t).name or "Wishlist").replace("·", "-")
            dlg.set_progress(i, len(wishes), title)
            _repaint()
            basename = sanitize_filename(title) or "Wishlist"
            uniq = basename
            n = 2
            while uniq.casefold() in wish_names:   # case-blind, as in save-all
                uniq = f"{basename}_{n}"
                n += 1
            wish_names.add(uniq.casefold())
            target = m3u_target(uniq, dated, wish_dir)
            if not replacing.allows(target):
                continue
            try:
                out = export_flat_m3u(t.wishlist_entries(), uniq, out_path=target,
                                      path_for=path_for)
                t.m3u_path = Path(out)
                saved_wish.append(Path(out).name)
            except Exception as exc:
                errors.append(f"{title}: {exc}")
        return saved_wish

    def _save_day_plan_m3us(self, file_in_tree: bool = False):
        """Right-click on the 📅 tab → save every competition held in the day
        decks to its own .m3u (a stacked deck splits into one file per
        competition, like 💾 Save-all). Asks for the target folder first and
        puts the files into a sub-folder named after the tab / the day.
        `file_in_tree` then files them in 🏆 Tournaments, in a folder named
        like that sub-folder."""
        decks = [t for t in self._deckset.day_decks if t.rowCount() > 0]
        if not decks:
            self.statusBar().showMessage("Nothing to save — the day decks are empty.")
            return
        root = ask.pick_folder(
            self, "Save tournament day — pick the target folder",
            str(default_save_dir()))
        if not root:
            return
        title = getattr(self, "day_tab_title", "").strip()
        sub = (sanitize_filename(title) if title
               else f"Tournament_day_{date.today().isoformat()}")
        picked = self._day_save_target(Path(root), sub)
        if picked is None:
            return
        target, sub = picked
        target.mkdir(parents=True, exist_ok=True)
        path_for = self._export_path_for()
        saved, written, errors = self._write_day_m3us(decks, target, path_for)
        if file_in_tree and written:
            self._file_in_tournaments(written, sub)
        elif saved:
            self.statusBar().showMessage(
                (i18n.t("💾 Saved %d competition playlist → %s") if len(saved) == 1
                 else i18n.t("💾 Saved %d competition playlists → %s"))
                % (len(saved), target))
        self._report_day_save(target, saved, errors, path_for)

    def _day_save_target(self, root: Path, sub: str) -> tuple[Path, str] | None:
        """The day's folder under `root` and its name, or None when the
        operator cancels. A folder that holds files already is asked about:
        Replace writes into it, Keep both picks `sub_2`, `sub_3`, …"""
        target = root / sub
        if not (target.is_dir() and any(target.iterdir())):
            return target, sub
        answer = self._ask_replace_or_keep_both(target)
        if answer == QMessageBox.StandardButton.Yes:
            return target, sub
        if answer == QMessageBox.StandardButton.No:
            n = 2
            while (root / f"{sub}_{n}").exists():
                n += 1
            return root / f"{sub}_{n}", f"{sub}_{n}"
        return None

    def _ask_replace_or_keep_both(self, target: Path):
        """An earlier save of this day: its files are written over, and the
        ones of competitions the plan has dropped since stay beside them.
        Yes = Replace, No = Keep both (the default), else Cancel."""
        box = QMessageBox(self)
        box.setWindowTitle("Save tournament day")
        box.setIcon(QMessageBox.Icon.Question)
        box.setText(i18n.t("“%s” already exists and holds files.\n"
                           "Replace writes the playlists over the files of the "
                           "same name; other files in it stay.\n"
                           "Keep both saves into a new folder.") % target)
        box.setStandardButtons(QMessageBox.StandardButton.Yes
                               | QMessageBox.StandardButton.No
                               | QMessageBox.StandardButton.Cancel)
        box.button(QMessageBox.StandardButton.Yes).setText("Replace")
        box.button(QMessageBox.StandardButton.No).setText("Keep both")
        box.setDefaultButton(QMessageBox.StandardButton.No)
        return box.exec()

    def _write_day_m3us(self, decks, target: Path, path_for):
        """One .m3u per competition of the day decks into `target`, names kept
        apart regardless of case. Returns (saved names, written paths, errors)."""
        errors = []
        written: list[Path] = []
        used_names = set()

        def write_deck(t, title):
            data = self._serialize_playlist_state(t)
            if not data:
                return
            for comp, playlist, c_dances, c_cls in self._deck_export_jobs(data):
                uniq = unique_name((comp or title).replace("·", "-"), "Playlist", used_names)
                out = Path(export_m3u(playlist, c_dances, uniq, c_cls,
                                      out_path=target / f"{uniq}{m3u_suffix()}",
                                      path_for=path_for))
                t.m3u_path = out
                written.append(out)

        dlg = BusyDialog(self, message="💾 Saving tournament-day playlists…")
        dlg.show_after(250)
        for i, t in enumerate(decks, 1):
            title = (self.deck(t).name or "Playlist").replace("·", "-")
            dlg.set_progress(i, len(decks), title)
            _repaint()
            try:
                write_deck(t, title)
            except Exception as exc:
                errors.append(f"{title}: {exc}")
        dlg.finish()
        return [p.name for p in written], written, errors

    def _report_day_save(self, target: Path, saved, errors, path_for):
        """The closing box: what went where, paths off the reference folder,
        the errors, and a button that opens the folder."""
        lines = []
        if saved:
            lines.append(i18n.t("Saved %d competition playlist(s) to:\n%s")
                         % (len(saved), target)
                         + "\n\n" + "\n".join(f"  • {n}" for n in saved))
        off_reference = _off_reference_text(path_for)
        if off_reference:
            lines.append(off_reference)
        if errors:
            lines.append(i18n.t("Errors:") + "\n" + "\n".join(f"  • {e}" for e in errors))
        box = QMessageBox(self)
        box.setWindowTitle("Save tournament day")
        box.setIcon(QMessageBox.Icon.Warning if (errors or off_reference)
                    else QMessageBox.Icon.Information)
        box.setText("\n\n".join(lines) or i18n.t("Nothing to save."))
        open_btn = None
        if saved:
            open_btn = box.addButton("📂  Open folder", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        if open_btn is not None and box.clickedButton() is open_btn:
            open_folder(target, self)

    def _deck_export_jobs(self, data: dict) -> list[tuple[str | None, dict, list[str], str]]:
        """(label, playlist, dances, class) export jobs for one serialized deck —
        a stacked 📅 day-plan deck yields one job per competition (plain round
        names, own dance columns), an ordinary deck one job with label None.
        A grid saved with gaps is renumbered first (review B0, W7)."""
        dances = data.get("dances") or []
        cls = data.get("dance_class", "S")
        rounds = renumbered_rounds(data.get("rounds") or [], len(dances))
        groups = split_day_rounds(rounds, dances)
        if not groups:
            rounds, dances = without_hidden_dances(rounds, dances)
            playlist = self._playlist_from_grid(rounds, len(dances))
            return [(None, playlist, dances, cls)]
        return [(g["comp"],
                 self._playlist_from_grid(g["rounds"], len(g["dances"])),
                 g["dances"], g.get("cls") or cls)
                for g in groups]

    def _on_table_save_requested(self, table: PlaylistTable, file_in_tree: bool = False):
        """Right-click → 'Save as M3U…' on a deck / wishlist: pick a destination file
        (the chooser opens in the configured save folder, default the Documents folder,
        and remembers wherever you last saved) and export the table's contents there.
        `file_in_tree` then files the saved playlist in 🏆 Tournaments."""
        default = (self.deck(table).name or "Playlist").replace("·", "-")
        basename = sanitize_filename(default) or "Playlist"
        # Resolve the export work first, so empty decks/wishlists are caught before
        # the user picks a file.
        is_wish = table in self._deckset.wishlists
        # The 🤸 Eintanzen panel is flat like a wishlist, and it is neither a deck
        # nor a wishlist — without this it fell through to the grid branch and a
        # party list came out wrapped in a competition draw's heat comments.
        is_flat = is_wish or getattr(table, "warmup", False)
        path_for = self._export_path_for()
        if is_flat:
            entries = table.row_meta.entries()
            if not entries:
                ask.inform(
                    self, "Save as M3U",
                    "This wishlist is empty." if is_wish else "This list is empty.")
                return
            export = lambda out: self._run_export(
                "💾 Saving wishlist…" if is_wish else "💾 Saving playlist…",
                lambda cb: export_flat_m3u(entries, basename, progress_cb=cb, out_path=out,
                                           path_for=path_for,
                                           heat_rounds=getattr(table, "heat_plan", None)))
        else:
            data = self._serialize_playlist_state(table)
            if not data:
                ask.inform(self, "Save as M3U", "This deck is empty.")
                return
            # Both branches resolve their tracks INSIDE the export closure: on a
            # long imported list that is the slow half of the save (tags read off
            # the disk per unknown path), and out here it would freeze the window
            # before the file chooser even opened, with nothing to look at.
            if data.get("mode") == "Theme":
                paths = list(data.get("theme_entries", []))
                export = lambda out: self._run_export(
                    "💾 Saving playlist…",
                    lambda cb: export_flat_m3u(self._resolve_paths(paths, cb),
                                               basename, progress_cb=cb,
                                               out_path=out, path_for=path_for))
            else:
                dances = data["dances"]
                rounds = data["rounds"]
                export = lambda out: self._run_export(
                    "💾 Saving playlist…",
                    lambda cb: export_m3u(
                        self._playlist_from_grid(rounds, len(dances), cb),
                        dances, basename, data["dance_class"],
                        progress_cb=cb, out_path=out, path_for=path_for))

        settings = getattr(self, "_settings", None) or {}
        start_dir = settings.get("save_dir") or str(default_save_dir())
        try:
            Path(start_dir).mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            log.debug("📁 Could not create the save folder %s: %s", start_dir, exc)
        suggested = str(Path(start_dir) / f"{basename}{m3u_suffix()}")
        chosen = ask.save_file(
            self, "Save as M3U", suggested,
            "M3U playlists (*.m3u *.m3u8);;All files (*)")
        if not chosen:
            return
        out_path = with_m3u_suffix(Path(chosen))
        # The dialog asked about the name as typed. A suffix added here can land
        # on a file it never looked at — "Playlist v1.2" next to "Playlist v1.2.m3u".
        if out_path != Path(chosen) and out_path.exists():
            ans = ask.confirm(self, "Save as M3U",
                i18n.t("%s already exists.\n\nReplace it?") % out_path.name, default=False)
            if not ans:
                return
        # Remember the folder the user chose for next time.
        if isinstance(getattr(self, "_settings", None), dict):
            self._settings["save_dir"] = str(out_path.parent)
            save_settings(self._settings)
        try:
            out = export(out_path)
        except Exception as exc:
            ask.error(self, "Save Error", str(exc))
            return
        table.m3u_path = Path(out)
        self.statusBar().showMessage(i18n.t("Saved → %s") % out)
        show_toast(self, i18n.t("💾  Saved → %s") % Path(out).name)
        if file_in_tree:
            self._file_in_tournaments([Path(out)])
        self._warn_off_reference(path_for)

    def _file_in_tournaments(self, paths: list[Path], folder: str | None = None):
        """File just-saved playlists in the 🏆 Tournaments tree — into its
        selected folder, like "Add playlists…"; a day as folder `folder` — and
        bring that tab to the front, the pane unfolded."""
        tree = getattr(self, "tourney_tree", None)
        if tree is None:
            return
        n = tree.file_saved(paths, folder)
        if getattr(self, "lib_pane_folded", False):
            self._toggle_lib_pane_fold(False)
        self.lib_tabs.setCurrentWidget(tree)
        self.statusBar().showMessage(
            ((i18n.t("🏆 Saved and added %d playlist to Tournaments") if n == 1
              else i18n.t("🏆 Saved and added %d playlists to Tournaments")) % n)
            if n else i18n.t("🏆 Saved — already in Tournaments"))

    def _save_focused(self):
        """Ctrl+S — save the currently focused playlist/wishlist as M3U, falling back
        to the active deck when nothing has been focused yet."""
        table = getattr(self, "focused_table", None) or self._deckset.table
        if table is None:
            self.statusBar().showMessage("Nothing to save yet.")
            return
        self._on_table_save_requested(table)

    def _clear_focused(self):
        """Ctrl+Shift+Del — empty the focused playlist/wishlist, after the
        same question Del asks."""
        table = getattr(self, "focused_table", None) or self._deckset.table
        if table is not None:
            table.clear_entire()

    def _run_export(self, message: str, fn):
        """Run a single export `fn(progress_cb)` behind a determinate progress dialog.

        The dialog only appears if the write takes longer than a moment (so small lists
        don't flash it). The export runs on the main thread; each tick repaints the bar
        — but only about twenty times a second: repainting per track cost more than
        writing the file did (600 tracks: 4 ms of writing, 250 ms of bar)."""
        dlg = BusyDialog(self, message=message)
        dlg.show_after(250)
        last = 0.0

        def _prog(done: int, total: int, name: str = ""):
            nonlocal last
            now = time.monotonic()
            if done < total and now - last < 0.05:
                return
            last = now
            dlg.set_progress(done, total, name)
            _repaint()

        try:
            return fn(_prog)
        finally:
            dlg.finish()

    def _save_m3u(self):
        # A focused wishlist or 🤸 warm-up list is saved directly (flat M3U with
        # a name prompt), like Ctrl+S does (review 12-07 F19).
        focused = getattr(self, "focused_table", None)
        if focused is not None and (focused in self._deckset.wishlists
                                    or focused is self._deckset.warmup_table):
            self._on_table_save_requested(focused)
            return
        # The rows shown, not the list the deck was generated with: ✋ free
        # order, a regrid and every edit since leave that one behind
        # (review 12-07 F3, F4).
        data = self._serialize_playlist_state(self._deckset.table)
        if not data:
            return
        if data.get("mode") == "Theme":
            self._save_flat_deck(data)
            return

        # A stacked 📅 day-plan deck saves one M3U per competition it holds.
        comps = {c.get("comp") for c in getattr(self._deckset.table, "round_ctx", {}).values()
                 if c.get("comp")}
        jobs = self._deck_export_jobs(data)
        if len(comps) > 1:
            outs = []
            path_for = self._export_path_for()
            for comp, playlist, c_dances, c_cls in jobs:
                base = sanitize_filename((comp or "Playlist").replace("·", "-")) or "Playlist"
                out = self._run_export(
                    i18n.t("💾 Saving %s…") % comp,
                    lambda cb, pl=playlist, dl=c_dances, b=base, cl=c_cls:
                        export_m3u(pl, dl, b, cl, progress_cb=cb, path_for=path_for))
                outs.append(Path(out).name)
            self.statusBar().showMessage(
                i18n.t("Saved %d competition playlist(s) → %s") % (len(outs), OUTPUT_DIR))
            show_toast(self, i18n.t("💾  Saved %d competition playlist(s)") % len(outs))
            self._warn_off_reference(path_for)
            return
        suffix = f"_v{self.iteration}" if self.iteration > 1 else ""
        # The deck's own dance columns, not the live checkboxes: a dance ticked
        # since the deck was generated has no song in any heat.
        _, grid, dances, cls = jobs[0]
        if not grid:
            return
        if self.replay_label:
            # Seeded from a past competition → name the export after that class
            basename = f"{self.replay_label}{suffix}"
        else:
            basename = f"{self.age.replace(' ', '_')}_{cls}_{self._style}{suffix}"
        path_for = self._export_path_for()
        out = self._run_export(
            "💾 Saving playlist…",
            lambda cb: export_m3u(grid, dances, basename, cls, progress_cb=cb,
                                  path_for=path_for))
        self.statusBar().showMessage(i18n.t("Saved → %s") % out)
        show_toast(self, i18n.t("💾  Saved → %s") % Path(out).name)
        self._warn_off_reference(path_for)

    def _save_flat_deck(self, data: dict):
        """💾 a 🎨 Theme deck or a ✋ free running order: its rows as one flat
        M3U, named after the theme."""
        label = data.get("theme_label") or self.theme_label
        safe = re.sub(r"[^\w]+", "_", label).strip("_") or "Theme"
        paths = list(data.get("theme_entries", []))
        path_for = self._export_path_for()
        out = self._run_export(
            "💾 Saving playlist…",
            lambda cb: export_flat_m3u(self._resolve_paths(paths, cb), f"Theme_{safe}",
                                       progress_cb=cb, path_for=path_for))
        self.statusBar().showMessage(i18n.t("Saved → %s") % out)
        show_toast(self, i18n.t("💾  Saved → %s") % Path(out).name)
        self._warn_off_reference(path_for)
