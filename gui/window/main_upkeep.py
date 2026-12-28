"""The upkeep of the music database and the user data behind it: clean up and
reset the database, export and import the hand-set PD stops, restore a
backup, and learn the playlists anew.

Split off gui.window.main_global as a MainWindow mixin.
"""
import datetime
import json
import logging
import platform
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QDialog

import planner.config
import planner.music.db_upkeep
import planner.music.scan_caches
import planner.playlist.m3u
from gui.common import BusyDialog, busy_slot_taken
from gui.dialogs.db_merge_dialog import ask_conflicts, ask_merge_parts
from gui.dialogs.reset_db_dialog import ResetDatabaseDialog
from gui.workers import (
    DbExportWorker,
    DbMaintenanceWorker,
    DbMergePlanWorker,
    DbMergeWorker,
    DbResetWorker,
    PlaylistRelearnWorker,
)
from planner import i18n
from planner.lyrics import store as lyrics_store
from planner.music.db_merge import MergeError
from planner.music.db_merge import inspect as inspect_database
from shared import ask

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.global")

# 🧹 Clean up database reports what it removed; the DB table names mean nothing
# to whoever clicked the button.
MAINT_LABELS = {
    "files": "deleted tracks", "scan_meta": "tag records",
    "features": "feature vectors", "audio_fps": "audio fingerprints",
    "embeddings": "AI embeddings", "loudness": "loudness values",
    "pd_highlights": "PD highlights", "silences": "silence maps",
    "vocals": "vocal shares", "noise": "noise floors",
    "playlist_index": "playlist index entries", "app_meta": "stale index markers",
    "waveforms": "waveforms", "chroma_fps": "chroma fingerprints",
    "lyrics": "lyrics", "lyrics_ai": "AI lyrics checks",
    "pd_marks": "hand-set PD highlights", "kid_flags": "kid flags",
    "tag_edits": "tag edits", "play_log": "plays",
}


def _transcripts_kept() -> str:
    """📝 What the lyrics take up, for the cleanup question. They stay, also
    those of deleted files: a merged database brings transcripts of files
    this one has not hashed yet."""
    count, size = lyrics_store.transcripts()
    if not count:
        return ""
    return "\n\n" + i18n.t("📝 %s transcripts (%s KB) are kept: Clean up does not "
                           "remove lyrics.") % (f"{count:,}", f"{size / 1024:,.0f}")


class LibraryUpkeepMixin(MainWindowHost):
    """🧹 Database upkeep and user data, offered on the Settings dialog."""

    # ── Maintenance (⚙ Settings) ──────────────────────────────────────────────
    def _run_db_maintenance(self):
        """🧹 Clean up database: orphan cleanup + VACUUM, off the UI thread."""
        db_file = planner.config.audio_db_file()
        size_mb = db_file.stat().st_size / 1e6 if db_file.exists() else 0.0
        ans = ask.confirm(self, "Clean up database",
            i18n.t("Remove cached data of deleted music files and compact "
                   "%s (%s MB)?") % (db_file.name, f"{size_mb:,.0f}") + "\n\n"
            + i18n.t("Feature vectors, embeddings and loudness of files that no longer "
                     "exist on disk are removed for good (they would simply be re-analyzed "
                     "if the files ever come back). Compacting can take a few minutes.")
            + _transcripts_kept())
        if not ans:
            return False
        if busy_slot_taken(self):
            return False
        self._busy = BusyDialog(self, "Cleaning up database…")
        self._busy.show_after(200)
        self.maint_worker = DbMaintenanceWorker(self)
        self.maint_worker.done.connect(self._on_maintenance_done)
        self.maint_worker.error.connect(self._on_maintenance_error)
        self.maint_worker.start()
        return True

    def _on_maintenance_done(self, res: dict):
        if self._busy:
            self._busy.finish()
        removed = res.get("removed", {})
        before = res.get("size_before", 0)
        after = res.get("size_after", 0)
        # Table names are not a report — say what was thrown away.
        lines = ", ".join(f"{i18n.t(MAINT_LABELS.get(t, t))} {c:,}"
                          for t, c in removed.items() if c)
        ask.inform(
            self, "Clean up database",
            i18n.t("🧹 Database compacted: %s MB → %s MB (%s MB freed).")
            % (f"{before / 1e6:,.1f}", f"{after / 1e6:,.1f}",
               f"{max(0, before - after) / 1e6:,.1f}") + "\n\n"
            + i18n.t("Removed rows: %s.")
            % (lines or i18n.t("none — everything is still in use")))
        self.statusBar().showMessage("Database cleanup done.")

    def _on_maintenance_error(self, msg: str):
        if self._busy:
            self._busy.finish()
        ask.warn(self, "Clean up database",
                 i18n.t("Cleanup did not run:") + "\n\n" + msg)

    def _reset_database(self):
        """🗑 Reset database: the dialog picks the parts, a worker empties
        them, then the app restarts - its in-memory caches still hold the rows."""
        dlg = ResetDatabaseDialog(self)
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        dlg.deleteLater()
        if not accepted or not dlg.chosen():
            return False
        if busy_slot_taken(self):
            return False
        self._busy = BusyDialog(self, "Resetting database…")
        self._busy.show_after(200)
        self.maint_worker = DbResetWorker(dlg.chosen(), self)
        self.maint_worker.done.connect(self._on_reset_done)
        self.maint_worker.error.connect(self._on_reset_error)
        self.maint_worker.start()
        return True

    def _on_reset_done(self, removed: dict):
        if self._busy:
            self._busy.finish()
        lines = ", ".join(f"{i18n.t(MAINT_LABELS.get(t, t))} {c:,}"
                          for t, c in removed.items() if c)
        self._offer_restart(
            "🗑 Reset database",
            i18n.t("Removed rows: %s.") % (lines or i18n.t("none")) + "\n\n"
            + i18n.t("The app still shows the old data until it restarts. "
                     "Restart now?"))

    def _on_reset_error(self, msg: str):
        if self._busy:
            self._busy.finish()
        ask.warn(self, "🗑 Reset database",
                 i18n.t("Reset did not run:") + "\n\n" + msg)

    def _export_manual_pd(self):
        """📤 The hand-set Paso Doble highlights to a JSON file for another PC."""
        title = "Export manual PD marks"
        marks = self.library.cache.export_manual_pd() if self.library.cache else []
        if not marks:
            ask.inform(self, title, "No Paso Doble highlight has been set by hand yet.")
            return
        chosen = ask.save_file(
            self, title, str(Path.home() / "manual_pd_marks.json"),
            "JSON files (*.json);;All files (*)")
        if not chosen:
            return
        try:
            Path(chosen).write_text(
                json.dumps({"manual_pd_marks": marks}, ensure_ascii=False, indent=1),
                encoding="utf-8")
        except OSError as exc:
            ask.warn(self, title, i18n.t("Could not write the file:") + "\n\n" + str(exc))
            return
        log.info("📤 Manual PD marks exported\n"
                 "tracks: %d\n"
                 "file: %s", len(marks), chosen)
        ask.inform(self, title,
                   i18n.t("📤 %d hand-set Paso Doble highlight(s) saved to:\n%s")
                   % (len(marks), chosen))

    def _import_manual_pd(self):
        """📥 Hand-set Paso Doble highlights from a file another PC exported."""
        title = "Import manual PD marks"
        if not self.library.cache:
            return
        chosen = ask.open_file(
            self, title, str(Path.home()), "JSON files (*.json);;All files (*)")
        if not chosen:
            return
        try:
            marks = json.loads(Path(chosen).read_text(encoding="utf-8"))["manual_pd_marks"]
            n, found = self.library.cache.import_manual_pd(marks)
        except (OSError, ValueError, KeyError, TypeError, AttributeError,
                sqlite3.Error) as exc:
            ask.warn(self, title, i18n.t("This is no manual-PD-marks file:") + "\n\n" + str(exc))
            return
        log.info("📥 Manual PD marks imported\n"
                 "tracks: %d\n"
                 "found in this library: %d\n"
                 "file: %s", n, found, chosen)
        ask.inform(self, title,
                   i18n.t("📥 %d hand-set Paso Doble highlight(s) imported — "
                                       "%d of them belong to a track this PC already knows.\n\n"
                                       "The others are kept and apply as soon as that "
                                       "music turns up here.") % (n, found))

    def _restore_user_data(self):
        """♻ Merge a daily user-data backup (tag edits, hand-set PD marks, kid
        flags, lyrics exclusions, play log) back in."""
        title = "Restore user data backup"
        chosen = ask.open_file(
            self, title, str(planner.music.db_upkeep._backup_dir()),
            "Backups (user-data-*.db);;All files (*)")
        if not chosen:
            return
        try:
            restored = planner.music.db_upkeep.restore_user_data(Path(chosen))
        except ValueError as exc:
            ask.warn(self, title, i18n.t("This is no user data backup:") + "\n\n" + str(exc))
            return
        except (OSError, sqlite3.Error) as exc:   # the copy taken first, a locked database
            ask.warn(self, title, i18n.t("Nothing was restored:\n%s") % exc)
            return
        log.info("♻ User data backup restored\n"
                 "tag edits: %d\n"
                 "manual PD marks: %d\n"
                 "kid flags: %d\n"
                 "left out of lyrics runs: %d\n"
                 "plays added: %d\n"
                 "file: %s", restored.edits, restored.marks, restored.kids,
                 restored.excluded, restored.plays, chosen)
        ask.inform(self, title,
                   i18n.t("♻ %d tag edit(s), %d hand-set Paso Doble highlight(s), %d kid "
                          "flag(s) and %d title(s) left out of lyrics runs restored, %d "
                          "played title(s) added to the play log.\n\n"
                          "They take effect after a restart of the app.")
                   % (restored.edits, restored.marks, restored.kids, restored.excluded,
                      restored.plays))

    def _merge_database(self):
        """🔀 Merge another PC's database (a Mac's, say): show its stats and
        let the operator tick the parts, plan off the UI thread, ask about each
        value both hold differently, then write; the app restarts to read it."""
        chosen = ask.open_file(
            self, "🔀 Merge database", str(Path.home()),
            "Databases (*.db);;All files (*)")
        if not chosen or busy_slot_taken(self):
            return False
        try:
            stats = inspect_database(Path(chosen))
        except MergeError as exc:
            self._on_merge_error(str(exc))
            return False
        parts = ask_merge_parts(self, Path(chosen).name, stats)
        if not parts:
            return False
        self._busy = BusyDialog(self, "Reading the other database…")
        self._busy.show_after(200)
        self.maint_worker = DbMergePlanWorker(Path(chosen), parts, self)
        self.maint_worker.done.connect(self._on_merge_planned)
        self.maint_worker.error.connect(self._on_merge_error)
        self.maint_worker.start()
        return True

    def _on_merge_planned(self, plan):
        if self._busy:
            self._busy.finish()
        replace = ask_conflicts(self, plan.conflicts)
        if replace is None:
            log.info("🔀 Merge stopped at a conflict question, nothing written")
            return
        self._busy = BusyDialog(self, "Merging the database…")
        self._busy.show_after(200)
        self.maint_worker = DbMergeWorker(plan, replace, self)
        # B20: what the other database was too old for reaches the closing message.
        self.maint_worker.done.connect(
            lambda added: self._on_merge_done(added, plan.skipped))
        self.maint_worker.error.connect(self._on_merge_error)
        self.maint_worker.start()

    def _on_merge_done(self, added: dict, skipped=()):
        if self._busy:
            self._busy.finish()
        log.info("🔀 Another database merged\n%s",
                 "\n".join(f"{t}: {n}" for t, n in added.items()))
        lines = ", ".join(f"{i18n.t(MAINT_LABELS.get(t, t))} {c:,}"
                          for t, c in added.items() if c)
        left_out = _not_merged_note(skipped)
        if not lines:
            ask.inform(self, "🔀 Merge database",
                       i18n.t("Nothing to add: this database already has all of that.")
                       + left_out)
            return
        self._offer_restart(
            "🔀 Merge database",
            i18n.t("Added rows: %s.") % lines + left_out + "\n\n"
            + i18n.t("The app still shows the old data until it restarts. "
                     "Restart now?"))

    def _on_merge_error(self, msg: str):
        if self._busy:
            self._busy.finish()
        ask.warn(self, "🔀 Merge database",
                 i18n.t("The merge did not run:") + "\n\n" + msg)

    def _export_database(self):
        """📤 Write the whole database to a file of the user's choice, off the
        UI thread: what 🔀 Merge on another PC reads."""
        name = f"dancesport-{platform.node() or 'this-pc'}-{datetime.date.today()}.db"
        chosen = ask.save_file(
            self, "📤 Export database", str(Path.home() / name),
            "Databases (*.db);;All files (*)")
        if not chosen or busy_slot_taken(self):
            return False
        self._busy = BusyDialog(self, "Exporting the database…")
        self._busy.show_after(200)
        self.maint_worker = DbExportWorker(Path(chosen), self)
        self.maint_worker.done.connect(self._on_export_done)
        self.maint_worker.error.connect(self._on_export_error)
        self.maint_worker.start()
        return True

    def _on_export_done(self, path: str):
        if self._busy:
            self._busy.finish()
        log.info("📤 Database exported\n"
                 "file: %s", path)
        ask.inform(self, "📤 Export database",
                   i18n.t("The database is in %s.\n\nOn the other PC, "
                          "⚙ Settings → Analysis → 🔀 Merge another database… "
                          "brings it in.") % path)

    def _on_export_error(self, msg: str):
        if self._busy:
            self._busy.finish()
        ask.warn(self, "📤 Export database",
                 i18n.t("The export did not run:") + "\n\n" + msg)

    def _relearn_playlists(self):
        """📜 Rebuild playlist popularity from the M3U folder — no library rescan."""
        if self._library_still_loading():
            return
        if self.library.lib is None:
            ask.inform(self, "Re-learn playlists",
                       "The library is still loading — try again in a moment.")
            return
        worker = getattr(self, "relearn_worker", None)
        if worker is not None and worker.isRunning():
            return   # one at a time — the busy dialog shows only after 200 ms
        if busy_slot_taken(self):
            return
        self._busy = BusyDialog(self, "Re-learning playlist popularity…")
        self._busy.show_after(200)
        self.relearn_worker = PlaylistRelearnWorker(self.library.lib, self)
        self.relearn_worker.done.connect(self._on_relearn_done)
        self.relearn_worker.error.connect(self._on_relearn_error)
        self.relearn_worker.start()

    def _on_relearn_done(self, learned):
        if self._busy:
            self._busy.finish()
        lib = self.library.lib
        if lib is None:
            return      # the library went away while the worker ran
        n = lib.adopt_playlist_index(learned)
        # The global library borrows the competition library's playlist index —
        # re-share so 'based on my playlist history' sees the fresh counts too.
        if self.library.global_lib is not None:
            self.library.global_lib.share_playlist_index_from(lib)
        self._refresh_library_status()
        self.statusBar().showMessage(
            i18n.t("Playlist popularity re-learned from %s playlists.") % f"{n:,}")
        ask.inform(
            self, "Re-learn playlists",
            i18n.t("📜 %s playlists analyzed (M3U files + tournament folders) — "
                   "popularity and co-occurrence are "
                   "up to date, so a just-exported tournament counts now.\n\n"
                   "Rows already in the grid keep their old Pop value until regenerated.")
            % f"{n:,}")

    def _on_relearn_error(self, msg: str):
        if self._busy:
            self._busy.finish()
        ask.warn(self, "Re-learn playlists",
                 i18n.t("Re-learn failed:") + "\n\n" + msg)


def _not_merged_note(skipped) -> str:
    """The parts an older database could not give, as a paragraph to append;
    "" when nothing was left out."""
    if not skipped:
        return ""
    return ("\n\n" + i18n.t("Not merged, the other database is too old for it:")
            + "\n" + "\n".join(f"• {part}" for part in skipped))
