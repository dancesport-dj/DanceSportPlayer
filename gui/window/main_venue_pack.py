"""📦 Venue pack: this desk as one file for another PC, and back in again.

Split off gui/window/main_export.py as a MainWindow mixin.
"""
import logging
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QEventLoop, QThread, QTimer, Signal

from gui.common import BusyDialog
from gui.dialogs import AUTOSAVE
from gui.dialogs.venue_parts_dialog import ask_pack_parts
from planner import i18n
from planner.event import venue_pack
from planner.music.paths import is_probeable
from planner.store import state_dir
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

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.export")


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


class VenuePackMixin(MainWindowHost):
    """📦 Write a venue pack, and stage one for the next start."""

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
            staged = self._run_venue_job(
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
                 "music: %s\n"
                 "left out: %s", src, music_dir or "not unpacked", staged.skipped)
        if staged.skipped:
            ask.warn(self, title, i18n.t(
                "⚠ %d track(s) of the pack were not unpacked: this PC cannot take "
                "their file names. They keep the path of the other PC.") % len(staged.skipped))
        # After ⚙ Settings has closed and applied what it holds — the restart
        # closes the main window, which must not happen under an open dialog.
        QTimer.singleShot(0, lambda: self._offer_restart(
            title,
            "The venue pack takes over at the next start: settings, decks and "
            "cartwall are replaced then, and what they replace is kept in a "
            "before-venue-import folder.\n\n"
            "Anything you change before that is lost.\n\n"
            "Restart now?"))
