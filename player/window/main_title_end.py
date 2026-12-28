"""⏹ How a title ends: at its file's end, at its play length, or unread, when
it gets a 🔧 repaired copy once before the list moves on.

A desk mixin (item 31): player.window.desk.Desk inherits it. The decks, the
library, the status bar, the labels and the window's PendingWork it reads on
`self.win`, which also parents the repair worker and the toast.
"""
import logging
import os
import time
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QThread,
    QUrl,
    Signal,
)

from planner import i18n
from planner.dances import Dance
from planner.music.paths import resolve_file
from player.audio.mp3_repair import repaired_copy
from player.window.main_advance import PLAYED_ENDS
from player.window.main_audio import (
    pendingWork,
)
from shared.widgets import (
    WARN_TOAST_MS,
    show_toast,
)

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QMediaPlayer
    HAS_MULTIMEDIA = True
else:
    try:
        from PySide6.QtMultimedia import QMediaPlayer
        HAS_MULTIMEDIA = True
    except ImportError:
        QMediaPlayer = None
        HAS_MULTIMEDIA = False

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost
else:
    DeskHost = object

log = logging.getLogger("dancesport.gui.player")


class _RepairWorker(QThread):
    """🔧 Makes a misread title's repaired copy in the background. `done`
    carries the worker (with the title, the play token and the backend's
    length at the start) and the copy, None when there is none."""
    done = Signal(object, object)

    def __init__(self, path: Path, src: Path, token: int, backend_ms: int, parent=None):
        super().__init__(parent)
        self.path, self.src, self.token, self.backend_ms = path, src, token, backend_ms

    def run(self):
        try:
            copy = repaired_copy(self.src)
        except Exception as exc:          # a thread must answer, whatever happens
            log.warning("🔧 Repair failed\n"
                        "file: %s\n"
                        "error: %s", self.src.name, exc)
            copy = None
        self.done.emit(self, copy)


class TitleEndMixin(DeskHost):
    """A title's end, whatever ended it, and the repair of an unread one."""

    def _log_song_end(self, reason: str):
        """The one 'Song ended' line: why, which file, and where it was."""
        log.info("⏹ Song ended\n"
                 "reason: %s\n"
                 "file: %s\n"
                 "position: %d / %d ms",
                 reason,
                 self._playback.path.name if self._playback.path else "?",
                 self.player.position() if self.player else -1,
                 self.player.duration() if self.player else -1)

    def _ended_before_it_began(self) -> bool:
        """The backend says "end of file" within seconds of the start, for a
        title whose length it measures wildly off the library's. That is not a
        title that ended: ffmpeg took a CBR mp3 for an MPEG program stream, gave
        it a length of some 77 000 s and "finished" it at once, without an
        error. (Windows Media Foundation reads such a file fine.)"""
        path, t0 = self._playback.path, self._playback.play_t0
        lib = getattr(getattr(self.win, "library", None), "lib", None)
        entry = lib.entry_for(path) if lib is not None and path is not None else None
        if (entry is None or not entry.duration or entry.duration < 10
                or t0 is None or self.player is None
                or time.perf_counter() - t0 > 5):
            return False
        known_ms = entry.duration * 1000
        return abs(self.player.duration() - known_ms) > max(5000, known_ms / 4)

    def _fail_unread_title(self):
        """Give the title a repaired copy to play from, once. Failing that, tell
        what the silent skip used to hide and move on like any title that would
        not play."""
        path = self._playback.path
        if path is None:
            return
        backend_ms = self.player.duration() if self.player else -1
        if str(path) not in self._playback.repaired:
            # The copy reads and writes the whole file: off the GUI thread, so
            # a large title on a slow drive does not freeze the window. The
            # player sits at the end of the misread file meanwhile.
            repairs = pendingWork(self.win).repairs
            if str(path) in repairs:
                return
            w = _RepairWorker(path, resolve_file(path, self.win._settings) or path,
                              self._playback.token, backend_ms, parent=self.win)
            w.done.connect(self._on_repair_done)
            w.finished.connect(w.deleteLater)
            repairs[str(path)] = w
            w.start()
            return
        self._title_unreadable(path, backend_ms)

    def _on_repair_done(self, worker, copy):
        path = worker.path
        pendingWork(self.win).repairs.pop(str(path), None)
        if self._playback.token != worker.token or self._playback.path != path:
            # Another title by now. The copy stays on disk, and the title's
            # next load opens it at once (main_load, cached_copy).
            return
        if copy is None:
            self._title_unreadable(path, worker.backend_ms)
            return
        self._keep_repaired(path, copy)
        log.warning("🔧 Title read wrongly by the audio engine\n"
                    "file: %s\n"
                    "backend length: %d ms\n"
                    "replaying from a repaired copy: %s",
                    path.name, worker.backend_ms, copy)
        self._between.lead_in_again(
            self._playback.called_in_pause or self._playback.called_at_start)
        self._play_or_stop(path)

    def _title_unreadable(self, path, backend_ms: int):
        """No copy to play from: tell what the silent skip used to hide and
        move on like any title that would not play."""
        lib = getattr(getattr(self.win, "library", None), "lib", None)
        log.error("🔇 Title ended before it began\n"
                  "file: %s\n"
                  "backend length: %d ms\n"
                  "library length: %s s",
                  path.name, backend_ms,
                  getattr(lib.entry_for(path) if lib else None, "duration", "?"))
        _table, row = self.win._playing_row()   # before the reset
        nxt = self._playback_failed(
            path, i18n.t("the audio engine cannot read the file"),
            i18n.t("⚠ Could not play: %s") % path.name)
        self._between.unreadable.append(path.stem)
        # A failover toasts for itself, and the end of the round or list names
        # the title. A follower above it is the list starting over: its end.
        if nxt is None or nxt[1] <= row:
            self._report_unreadable()

    def _report_unreadable(self):
        """At the end of a round or of the list, name the titles the audio
        engine misread in it, with the backend that reads them (manual 05)."""
        names = self._between.unreadable
        if not names:
            return
        self._between.unreadable = []
        text = (i18n.t("⚠ “%s” could not be played — the audio "
                       "engine cannot read the file.") % names[0]
                if len(names) == 1 else
                i18n.t("⚠ The audio engine cannot read these titles: %s") % ", ".join(names))
        if os.environ.get("QT_MEDIA_BACKEND") == "ffmpeg":
            text += i18n.t("\nTry ⚙ Settings ▸ Sound ▸ 🔊 Audio backend ▸ Windows.")
        show_toast(self.win, text, WARN_TOAST_MS, error=True)

    def _on_timed_end(self, reason: str = "play length"):
        """Play length reached — stop the song like a natural end.

        `reason` is only for the log: four different rules end a title this way
        and, from the hall, all four look identical — the music stops. When one
        of them fires where it should not have, the breadcrumb is what tells
        them apart afterwards."""
        self._log_song_end(reason)
        self._end_title(reason)

    def _end_title(self, reason: str):
        """The one end of a title, cut (_on_timed_end) or run out of file
        (EndOfMedia): the crossfade, the tick and the token end with it, the
        advance is queued, the player lets go of the file unless the next one
        is preloaded already, and the lists and the card stand down."""
        if reason != "crossfade":
            # 🔀 Any other end ends a running crossfade too — a 🔉↓ that ran
            # out took the fading title down with it.
            self._end_crossfade()
        held = self._ends_under_a_hold(reason)   # asked first: the timer's stop ends the fade
        self._stop_play_timer()
        # Before the buttons reset: both need the active row.
        if held and not self._closing_on_air():
            self._hold_at_the_end()
        else:
            self._queue_auto_advance()
        self._drop_played_title(reason)   # after: the advance holds the next title by path
        self._playback.token += 1
        if self.player:
            self.player.stop()
            if self._between.pending is None:
                # Release the file; with an armed advance the NEXT source is
                # already preloaded (see _queue_auto_advance) — keep it.
                self.player.setSource(QUrl())
        for t in self.win._deckset.all_tables:
            t.on_playback_stopped()
        self.win._reset_aux_play_markers()
        if self.win.preview:
            self.win.preview.hide()
        if self._between.pending is not None:
            self._show_pause_status()
        else:
            self.win.now_playing.setText("No song selected")
            if self._big_player:
                self._big_player.set_now("")
        self._cue_next_song()

    def _ends_under_a_hold(self, reason: str) -> bool:
        """🛑 The title comes to its own end while the red button fades it, or
        after the fade while the player has yet to pause. ☕ on a held title
        is the operator's wish, and leads into the pause as ever."""
        fading = self._fade_now.running and self._fade_now.hold
        return reason in PLAYED_ENDS and (fading or self._playback.panic_held)

    def _seek_preloaded(self):
        """A title opened ahead — by the pause before a dance or a 🔀
        crossfade — had its LoadedMedia before the load asked for the ↩
        resume seek; do what that status would have done, now."""
        if self.player is None:
            return
        status = self.player.mediaStatus()
        if status in (QMediaPlayer.MediaStatus.LoadedMedia,
                      QMediaPlayer.MediaStatus.BufferedMedia):
            self._on_media_status(status)

    def _loaded_is_the_title(self) -> bool:
        """Whether the file the player opened is the title on the desk. The
        pause before the next dance opens the next file while the desk still
        names the one that ended (see _queue_auto_advance)."""
        player = self.player
        return (player is not None
                and player.source() == self._source_url(self._playback.path))

    def _on_media_status(self, status):
        """Reset play buttons when a song finishes playing naturally."""
        if (status == QMediaPlayer.MediaStatus.LoadedMedia and self._playback.path
                and self._loaded_is_the_title()):
            # A file back on disk opens again — rows drawn while it was gone
            # still carry its red ❗, and a title that failed earlier its red row.
            failed = self._playback.failed.pop(str(self._playback.path), None)
            for t in self.win._deckset.all_tables:
                t.refresh_found(self._playback.path)
                if failed is not None:
                    t.refresh_issue_marks()
            # 🐂 Armed while loading from the scanned length; now the file's own
            # length is known, which decides whether the highlight is the finale.
            if self._playback.dance == Dance.PD and self._pd_highlight()[0]:
                self._arm_pd_stop(self._playback.path)
        if (not self._playback.ready_logged and self._playback.play_t0 is not None
                and status in (QMediaPlayer.MediaStatus.LoadedMedia,
                               QMediaPlayer.MediaStatus.BufferedMedia)):
            # ⏱ Click → decodable media: everything after our own blocking work.
            self._playback.ready_logged = True
            log.debug("⏱ Media ready\n"
                     "file: %s\n"
                     "total: %.0f ms",
                     self._playback.path.name if self._playback.path else "?",
                     1000 * (time.perf_counter() - self._playback.play_t0))
        if (self.resume_seek_ms is not None and self.player is not None
                and status in (QMediaPlayer.MediaStatus.LoadedMedia,
                               QMediaPlayer.MediaStatus.BufferedMedia)):
            # ↩ The media is open at last, so the position will hold. The ⏳ cut
            # is told to ignore what was skipped, exactly as the 🔇 silence skip
            # does — otherwise a title resumed past its play length stops the
            # instant it starts.
            ms = self.resume_seek_ms
            self.resume_seek_ms = None
            self._playback.offset_ms += ms
            self.player.setPosition(ms)
            self._sync_big_player_limit()   # the ⏳ marker moves on with it
            self.win.statusBar().showMessage(
                i18n.t("↩ Picked up at %s.") % f"{ms // 60_000}:{ms // 1000 % 60:02d}", 4000)
        if (self._playback.pre_roll_ms and self.player is not None
                and status in (QMediaPlayer.MediaStatus.LoadedMedia,
                               QMediaPlayer.MediaStatus.BufferedMedia)):
            # ⏩ The pre-roll: the same seek, and the ⏳ cut ignores it the same.
            ms = self._playback.pre_roll_ms
            self._playback.pre_roll_ms = 0
            self._playback.offset_ms += ms
            self.player.setPosition(ms)
            self._sync_big_player_limit()
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            live = getattr(self.player, "mediaStatus", None)
            if callable(live) and live() != QMediaPlayer.MediaStatus.EndOfMedia:
                # #62: a queued end of the title just replaced — the player is
                # already on the next one, which must not be stopped or unloaded.
                return
            if self._ended_before_it_began():
                self._fail_unread_title()
                return
            self._log_song_end("end of file")
            if self.win._is_playing_mode():
                # ↩ Heard out — no mark. Only in the big player: the overlay is
                # a pre-listen and never touches a mark, not even by running a
                # title to its end.
                self.win._clear_resume(self._playback.path)
            if self.play_panel.pd_editing():
                self._stop_play_timer()
                # ✏️ Hand-marking: the title ran out while it was being edited.
                # Nothing advances and nothing is unloaded — the track stays on
                # the card and in the player, so the scrubber can go straight
                # back to the crash and 🎯 keeps working on it.
                self.win.now_playing.setText(
                    i18n.t("⏸  editing: %s") % self._playback.path.stem[:70]
                    if self._playback.path is not None else "⏸  editing")
                self.win.statusBar().showMessage(
                    "✏️ Title ended — still loaded for editing; scrub back and "
                    "⏯ to listen.", 6000)
                for t in self.win._deckset.all_tables:
                    t.on_playback_stopped()
                self.win._reset_aux_play_markers()
                return
            # Song shorter than the play length: it ends like a cut one. The
            # player lets go of the file there — the backend holds it open as
            # long as it is the source, so the title just heard could not be
            # renamed or retagged. An armed advance has preloaded the next one.
            self._end_title("end of file")
