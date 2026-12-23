"""🏷 A title's tags: re-read, rated, edited, and written into the MP3.

Split off gui/window/main_music.py: re-reading a file's tags, the ★ rating,
the tag dialog and what it writes (the library, every copy of the title and,
when the user says so, the MP3 itself), and the custom field's frame.
"""
import logging
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from mutagen import MutagenError
from PySide6.QtCore import QEventLoop, Qt, QTimer, QUrl
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication, QDialog

from gui.common import BusyDialog
from gui.dialogs.custom_source_dialog import CustomSourceDialog
from gui.dialogs.tag_edit_dialog import (
    TagEditDialog,
    marker_suggestions,
    read_mp3_tags,
    with_filename_title,
)
from gui.workers import CustomFieldReader
from planner import i18n
from planner.models import MusicEntry
from planner.music import custom_field, id3_frames
from planner.music.parsing import read_tags_once
from planner.music.paths import foreign_name, resolve_file
from shared.audio.file_write import is_file, write_off_thread
from shared.widgets import WARN_TOAST_MS, show_toast

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.music")

# From this many titles on, the 🏷 editor's files are read behind a wait bar.
TAGS_BEHIND_BAR = 20


# What a re-read tag field is called in the toast — the DB column names mean
# nothing to the user, and 'bpm' is the takt (bars/min) everywhere in the UI.
TAG_FIELD_LABELS = {
    "title": "title", "dance": "dance", "bpm": "takt", "year": "year",
    "other_genre": "genre", "classes_ok": "classes",
    "is_instrumental": "instrumental", "is_xmas": "christmas",
    "tag_title": "ID3 title", "tag_artist": "artist", "duration": "length",
    "tag_album": "album", "comment_tags": "markers", "rating": "stars",
    "custom": "custom", "tag_comment": "comment",
}
# The app's own tag fields the 🏷 editor's "Also write these into the MP3 file"
# writes. Custom only while it is mapped to a frame (planner.music.custom_field).
APP_TAG_FIELDS = ("rating", "classes_ok", "is_instrumental", "comment_tags", "custom")


def _write_summary(raw, form, app) -> str:
    """What one 🏷 write changed, for the log."""
    parts = []
    if raw:
        parts.append("table: changed %d, deleted %d, added %d" % (
            len(raw.get("sets") or {}), len(raw.get("deletes") or ()),
            len(raw.get("adds") or ())))
    if form:
        parts.append("form: " + ", ".join(form))
    if app:
        parts.append("app fields: " + ", ".join(app))
    return "\n".join(parts)


def _tag_value_text(value) -> str:
    """One tag value as the toast shows it ('—' for empty, so a field that was
    CLEARED still reads as a change and not as a half-written line)."""
    if isinstance(value, (list, tuple)):
        return "/".join(str(v) for v in value) if value else "—"
    if value is None or value == "" or value is False:
        return "—"
    return str(value)


def tag_change_summary(changed: dict, translate: bool = False) -> str:
    """'dance SF → RB, takt 29 → 25' for a rescan_tags result. `translate`
    names the fields in the UI language (the toast); the log stays English."""
    def label(col):
        name = TAG_FIELD_LABELS.get(col, col)
        return i18n.t(name) if translate else name
    return ", ".join(
        f"{label(col)} {_tag_value_text(old)} → {_tag_value_text(new)}"
        for col, (old, new) in changed.items())


class _TitleEdit(NamedTuple):
    """What the 🏷 editor's Save does to one title."""
    entry: MusicEntry
    write: Callable[[Path], object] | None   # into its MP3
    what: str                                # …for the log
    changes: dict | None                     # the app's own fields; None: forget them all


def _holds(player: QMediaPlayer, path: Path) -> bool:
    """Whether `path` is the file `player` has loaded."""
    return is_file(player.source(), path)


class TagEditMixin(MainWindowHost):
    """🏷 Reading and writing a title's tags (MainWindow mixin)."""

    def _rescan_entry_tags(self, entry) -> dict:
        """Context-menu 🏷 'Re-read MP3 tags' for ONE track: drop what the scan
        cache holds for it, read its ID3 tags again and repaint every row that
        shows it. For tags edited (mp3tag & co.) while the app is running —
        a restart or a full library rebuild is otherwise the only way to see
        them. Returns the {field: (old, new)} the re-read changed."""
        lib, cache = self.library.lib, self.library.cache
        if entry is None or not getattr(entry, "path", None) or lib is None or cache is None:
            return {}
        name = foreign_name(entry.path)
        file = resolve_file(entry.path, self._settings)   # what playback would open
        if file is None:
            show_toast(self, i18n.t("🏷  %s is not on disk any more") % name, error=True)
            return {}
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            changed = lib.rescan_tags(entry, cache, file)
        except Exception as exc:
            log.warning("🏷 Couldn't re-read the tags of %s:\n%s", name, exc)
            show_toast(self, i18n.t("🏷  Couldn't re-read %s: %s") % (name, exc), error=True)
            return {}
        finally:
            QApplication.restoreOverrideCursor()

        for table in self._deckset.all_tables:
            table.refresh_paths([Path(entry.path)])
        browser = getattr(self, "lib_browser", None)
        if browser is not None:
            browser.set_entries(lib.entries)
        if changed:
            log.info("🏷 Tags re-read for %s:\n%s", name,
                     tag_change_summary(changed))
            show_toast(self, "🏷  %s: %s" % (name, tag_change_summary(changed, translate=True)))
        else:
            show_toast(self, i18n.t("🏷  %s: tags unchanged") % name)
        return changed

    def _set_entry_rating(self, entry, stars: int):
        """★ clicked in a deck or 📚 library row: store the rating as an in-app
        tag edit (the DB, not the MP3) and repaint every row showing the track,
        in the library one cell rather than the whole pane. Rows holding
        another MusicEntry object for the same file — an outside copy restored
        from an M3U — are handed in too, so they don't keep the old stars."""
        lib, cache = self.library.lib, self.library.cache
        if entry is None or lib is None or cache is None:
            return
        try:
            paths = lib.edit_tags(self._copies_of(entry), cache, {"rating": stars})
        except (ValueError, sqlite3.Error) as exc:
            log.warning("★ Couldn't store the rating of %s:\n%s", Path(entry.path).name, exc)
            show_toast(self, i18n.t("★  Couldn't store the rating: %s") % exc, error=True)
            return
        for table in self._deckset.all_tables:
            table.refresh_paths(paths)
        browser = getattr(self, "lib_browser", None)
        if browser is not None:
            browser.show_tag_cells(paths)

    def _copies_of(self, entry) -> list:
        """`entry` and every other MusicEntry object an open list holds for the
        same file — an edit must reach those rows too."""
        path = str(entry.path)
        out = [entry]
        for t in self._deckset.all_tables:
            for e in t.row_meta.entries():
                if str(e.path) == path and not any(e is x for x in out):
                    out.append(e)
        return out

    def _edit_entry_tags(self, entries, focus=None):
        """Context-menu 🏷 'Edit tags…' for one track or every selected one —
        or a double-click's ⚙ Edit tags, opened on the field of the column
        double-clicked (`focus`, see TagEditDialog)."""
        seen, todo = set(), []
        for e in entries:
            if e is not None and getattr(e, "path", None) and str(e.path) not in seen:
                seen.add(str(e.path))
                todo.append(e)
        lib = self.library.lib
        if not todo or lib is None or self.library.cache is None:
            return
        tags = None
        if len(todo) >= TAGS_BEHIND_BAR:
            tags = self._run_behind_busy(
                i18n.t("🏷  Reading the tags of %d titles…") % len(todo),
                lambda _say: read_mp3_tags(todo))
        dlg = TagEditDialog(todo, marker_suggestions(lib.entries), self,
                            custom_source=custom_field.source(),
                            map_custom=self._set_custom_source, focus=focus, tags=tags)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._apply_tag_dialog(todo, dlg)
        dlg.deleteLater()

    def _apply_tag_dialog(self, entries, dlg):
        """Store what the 🏷 editor says each track becomes, then repaint every
        list showing one of them. What goes into the MP3 — the extended table,
        the form (into every selected MP3) and, with the editor's "Also write
        these into the MP3 file" ticked, stars, classes, instrumental, markers
        and, while it is mapped to a frame, Custom — is written first, one save
        per file. The title's app fields then go into the DB, keyed by the file's
        fingerprint as it is after the write, which keeps only what the file
        can't say (edit_tags drops a value equal to the file's)."""
        lib, cache = self.library.lib, self.library.cache
        if lib is None or cache is None:
            return
        # ↺ Back to the file's tags forgets what was typed before it too:
        # nothing goes into the MP3.
        reset = dlg.reset_requested
        form = {} if reset else dlg.form_changes()
        # The MP3s whose tags the editor read; one it could not read is skipped.
        readable = {id(e) for e in dlg.form_mp3s()}
        form_to = readable if form else set()
        # Asked before anything is stored: a half-ticked class reads the
        # track's own classes, which a write changes.
        todo = {} if reset else {
            id(e): c for e in entries if (c := dlg.changes_for(e))}
        mapped = custom_field.writable()   # the old ID3v1 comment is read only
        writable = [f for f in APP_TAG_FIELDS if mapped or f != "custom"]
        app = {i: mp3 for i, c in todo.items()
               if i in readable
               and (mp3 := {k: v for k, v in c.items() if k in writable})
               } if dlg.write_app_to_mp3() else {}
        edits = []
        for e in entries:
            raw = None if reset else dlg.raw_edits(e)
            f = with_filename_title(form, e.path) if id(e) in form_to else None
            a = app.get(id(e))
            write = (lambda p, r=raw, f=f, a=a: id3_frames.write_tags(p, r, f, a)
                     ) if raw or f or a else None
            if write is not None or reset or id(e) in todo:
                edits.append(_TitleEdit(e, write, _write_summary(raw, f, a),
                                        None if reset else todo.get(id(e), {})))
        paths = self._store_titles(edits)
        lib = self.library.lib      # a scan may have ended while the files were written
        if not paths or lib is None:
            return
        for table in self._deckset.all_tables:
            table.refresh_paths(paths)
        browser = getattr(self, "lib_browser", None)
        if browser is not None:
            browser.set_entries(lib.entries)   # a class edit may change the filter
        tree = getattr(self, "tourney_tree", None)
        if tree is not None:
            tree.set_entries(lib.entries)      # its rows hold title and artist as text

    def _store_titles(self, edits: list[_TitleEdit]) -> list:
        """Every edit in turn, each title whole (its MP3, then the DB) before
        the next: a Cancel, a locked DB or the app closing leaves the rest as
        it was. One title is a moment under the wait cursor; more run behind a bar.
        Returns the paths to repaint."""
        if len(edits) < 2:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                return [p for edit in edits for p in self._store_title(edit)[0]]
            finally:
                QApplication.restoreOverrideCursor()
        bar = BusyDialog(self, "🏷  Writing the tags…", cancelable=True)
        stop = []
        bar.cancel_requested.connect(lambda: stop.append(True))
        self.closing.stop_job = bar.on_cancel
        bar.show_after(250)

        def flags():
            # Until the bar stands in front of it, the window takes no click.
            return (QEventLoop.ProcessEventsFlag.AllEvents if bar.shown
                    else QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        paths, done, refused = [], 0, ""
        try:
            for edit in edits:
                bar.set_progress(done, len(edits), Path(edit.entry.path).name)
                QApplication.processEvents(flags())
                if stop or refused:
                    break
                touched, refused = self._store_title(edit, flags)
                paths += touched
                done += 1
        finally:
            bar.finish()
            bar.deleteLater()
            if self.closing.end_job():
                QTimer.singleShot(0, self, self.close)
        if done < len(edits):
            log.warning("🏷 Tag edit stopped\n"
                        "titles: %d of %d", done, len(edits))
            stopped = i18n.t("🏷  Stopped after %d of %d titles. The others "
                             "are unchanged.") % (done, len(edits))
            show_toast(self, "\n".join(filter(None, (refused, stopped))),
                       WARN_TOAST_MS, error=bool(refused))
        return paths

    def _store_title(self, edit: _TitleEdit, flags=None) -> tuple[list, str]:
        """One title's edit → (the paths to repaint, why the DB takes no more).
        A file that could not be written keeps its app fields in the DB."""
        paths = []
        if edit.write is not None:
            paths += self._write_into_mp3(edit.entry, edit.write, edit.what, flags)
        lib, cache = self.library.lib, self.library.cache
        if lib is None or cache is None:
            return paths, ""
        copies = self._copies_of(edit.entry)
        try:
            if edit.changes is None:
                paths += lib.reset_tag_edits(copies, cache)
            elif edit.changes:
                paths += lib.edit_tags(copies, cache, edit.changes)
        except (ValueError, sqlite3.Error) as exc:
            log.warning("🏷 Couldn't store the tag edit:\n%s", exc)
            why = i18n.t("🏷  Couldn't store the tags: %s") % exc
            show_toast(self, why, WARN_TOAST_MS, error=True)
            # A file that is gone (ValueError) is that title's trouble alone.
            return paths, why if isinstance(exc, sqlite3.Error) else ""
        return paths, ""

    def map_custom_field(self):
        """Header right-click "Map Custom to an MP3 tag…": ask which frame
        fills the Custom field, then read that frame of every track the
        library and the lists show — off the GUI thread, a whole library is
        some seconds of ID3 reads — and repaint."""
        if self.custom_reader is not None or self.library.cache is None:
            return
        answer = self._ask_custom_source()
        if answer is not None:
            self._set_custom_source(*answer)

    def _set_custom_source(self, frame, desc="") -> bool:
        """Map Custom to `frame` (None: the app only) and read it anew — from
        the header menu or a row of the 🏷 editor's Extended tab. False while
        a reading is still under way: the mapping is left as it was then."""
        lib = self.library.lib
        if self.custom_reader is not None or lib is None or self.library.cache is None:
            # The 🏷 editor hands its "Fill Custom" over on Save, when it is
            # closing: without a word the refusal looked like it had worked.
            log.warning("🏷 Custom field not mapped, the last reading still runs\n"
                        "frame: %s %s", frame, desc)
            show_toast(self, i18n.t("🏷  Custom was not mapped — the tags are still "
                                     "being read. Try again in a moment."),
                       WARN_TOAST_MS, error=True)
            return False
        try:
            if not custom_field.set_source(frame, desc):
                return True
        except sqlite3.Error as exc:
            log.warning("🏷 Couldn't map the Custom field: %s", exc)
            show_toast(self, i18n.t("🏷  Couldn't store the tags: %s") % exc,
                       WARN_TOAST_MS, error=True)
            return False
        entries = list(lib.entries)
        for t in self._deckset.all_tables:
            entries += t.row_meta.entries()
        paths = list(dict.fromkeys(str(e.path) for e in entries))
        reader = CustomFieldReader(paths, self)
        reader.done.connect(lambda values: self._on_custom_read(entries, values))
        reader.finished.connect(reader.deleteLater)
        self.custom_reader = reader
        reader.start()
        return True

    def _ask_custom_source(self):
        """(frame id or None, description) from the mapping dialog; None
        when it was cancelled."""
        # A look into some MP3s of the archive, for the descriptions they use.
        lib = self.library.lib
        paths = [e.path for e in lib.entries if str(e.path).lower().endswith(".mp3")] if lib else []
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            samples = id3_frames.sample_custom(paths)
        finally:
            QApplication.restoreOverrideCursor()
        dlg = CustomSourceDialog(custom_field.source(), self, samples=samples)
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        dlg.deleteLater()
        if not accepted:
            return None
        return dlg.source()

    def _on_custom_read(self, entries, values: dict):
        self.custom_reader = None
        lib, cache = self.library.lib, self.library.cache
        if lib is None or cache is None:
            return
        paths = lib.read_custom(entries, cache, values)
        src = custom_field.source()
        log.info("🏷 Custom field mapped\n"
                 "frame: %s\n"
                 "tracks changed: %d", ":".join(src) if src else "app only", len(paths))
        if not paths:
            return
        for table in self._deckset.all_tables:
            table.refresh_paths(paths)
        browser = getattr(self, "lib_browser", None)
        if browser is not None:
            browser.show_tag_cells(paths)

    def _write_into_mp3(self, entry, write, what: str, flags=None) -> list:
        """Run `write(path)` on the entry's file, then read its tags again onto
        every row showing it. Returns the paths to repaint.

        The write changes the file's content fingerprint, the key of its
        analysis and its in-app tag edits; `ensure_audio_fp` first puts the
        tag-free audio fingerprint on record, so the next hash finds those rows
        and moves them over (AudioCache._reattach_retagged).

        A title playing or paused in a player is refused: a tag that grows
        moves the audio under the decoder, mid-song. A title only cued there
        (every deck load cues its first one) is written and then loaded again,
        so ⏯ starts from where the audio now begins. A 🎛 pad's voice at rest
        is paused, not stopped: it is asked for its pad instead.

        With `flags`, the event loop's while a bar is up, the file is written
        off the GUI thread. Not one a player holds: ⏯ could start it halfway
        through. A player that wants it meanwhile waits (`file_write.settled`)."""
        p = Path(entry.path)
        lib, cache = self.library.lib, self.library.cache
        if lib is None or cache is None:
            return []
        players, voices = self._players_holding(p), self._voices_holding(p)
        if (any(player.playbackState() != QMediaPlayer.PlaybackState.StoppedState
                for player in players)
                or any(voice.pad is not None for voice in voices)):
            show_toast(self, i18n.t("🏷  %s is in the player — stop it to write "
                                     "its MP3 tags") % p.name, WARN_TOAST_MS, error=True)
            return []
        try:
            cache.ensure_audio_fp(p)
            read = None
            if flags is None or players or voices:
                write(p)
            else:
                read = write_off_thread(p, lambda p: (write(p), read_tags_once(p))[1],
                                        self, flags())
        except (OSError, ValueError, MutagenError) as exc:
            log.warning("🏷 Couldn't write the MP3 tags of %s:\n%s", p.name, exc)
            show_toast(self, i18n.t("🏷  Couldn't write the MP3 tags: %s") % exc,
                       WARN_TOAST_MS, error=True)
            return []
        for player in players + [voice.player for voice in voices]:
            src = player.source()
            player.setSource(QUrl())
            player.setSource(src)
        try:
            for e in self._copies_of(entry):
                lib.rescan_tags(e, cache, read=read)
        except Exception as exc:
            log.warning("🏷 Couldn't re-read the tags of %s:\n%s", p.name, exc)
            show_toast(self, i18n.t("🏷  Couldn't re-read %s: %s") % (p.name, exc), error=True)
        cache.save()
        log.info("🏷 MP3 tags written\n"
                 "file: %s\n"
                 "%s", p.name, what)
        return [p]

    def _players_holding(self, path: Path) -> list[QMediaPlayer]:
        """The players that have `path` loaded — playing, paused or cued: a
        desk's, the one its crossfade fades out, the 🎧 pre-listen's. The
        refusal and the reload after the write go to these, not to the desk
        the user works with."""
        cue = self._cue_player()
        players = [player for desk in self.desks
                   for player in (desk.player, desk._between.xfade.player)]
        players.append(cue.media_player if cue is not None else None)
        return [player for player in players if player is not None and _holds(player, path)]

    def _voices_holding(self, path: Path) -> list:
        """The 🎛 cartwall's voices with `path` loaded, sounding or at rest."""
        pool = self.cart_voices.pool if self.cart_voices is not None else []
        return [voice for voice in pool if _holds(voice.player, path)]
