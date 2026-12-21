"""📜 The play log's trip to the file and the database, away from the music.

A play is logged from the play tick, 10 s into a title. Reading the composer
opens the file with mutagen, and the INSERT may wait out a scan or analysis
writer holding the database lock for up to its busy timeout. On the GUI thread
either would hold up the tick that runs the ramps and the crossfade, so the
plays go through a thread of their own (like on_air_note). Unlike the crash
note every play counts: they queue, none replaces another.
"""
import contextlib
import logging
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from planner.playing import play_log

log = logging.getLogger("dancesport.gui.player")


@dataclass(frozen=True)
class Play:
    """One play to log, as the tick saw it."""
    started: datetime
    path: Path
    artist: str
    title: str
    dance: str
    list_name: str
    length: float
    list_folder: str


class PlayLogWriter(QObject):
    """Logs plays in the background. `logged` fires for each play that is in
    the database, delivered on the thread that made the writer."""

    logged = Signal(object, object)   # path, started

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cond = threading.Condition()
        self.plays: list[Play] = []
        self.busy = False
        self.worker: threading.Thread | None = None

    def post(self, play: Play):
        with self.cond:
            self.plays.append(play)
            if self.worker is None:
                # Not a daemon, but the quit (exit_app) ends in os._exit, which
                # joins no thread: a play still queued then is lost unless the
                # window's closeEvent calls drain() first.
                self.worker = threading.Thread(target=self._run, name="play log")
                self.worker.start()
            self.cond.notify_all()

    def drain(self, timeout: float = 2.0) -> bool:
        """Wait until every play posted is carried out. False if that took
        longer than `timeout`."""
        with self.cond:
            return self.cond.wait_for(lambda: not self.plays and not self.busy,
                                      timeout)

    def _run(self):
        while True:
            with self.cond:
                if not self.plays:
                    self.worker = None    # the next post starts a new one
                    self.cond.notify_all()
                    return
                play = self.plays.pop(0)
                self.busy = True
            try:
                self._carry_out(play)
            except Exception:
                # Anything else (a tag reader, a path) costs this play only:
                # the thread lives on, so `self.worker` stays true to it.
                log.exception("📜 Play not logged\n"
                              "file: %s", play.path)
            finally:
                with self.cond:
                    self.busy = False
                    self.cond.notify_all()

    def _carry_out(self, play: Play):
        try:
            play_log.record(play.started, play.path, play.artist, play.title,
                            play.dance, play.list_name, play.length,
                            composer=play_log.composer_of(play.path),
                            list_folder=play.list_folder)
        except sqlite3.Error as exc:
            log.warning("📜 Play not logged\n"
                        "file: %s\n"
                        "error: %s", play.path, exc)
            return
        # The window may have gone down meanwhile: nothing left to count on.
        with contextlib.suppress(RuntimeError):
            self.logged.emit(play.path, play.started)


def post_play(win, play: Play):
    """Log `play` through the window's one writer, made on first use; the
    window's Plays columns count it once it is in (`_count_play`). Desks and
    cartwall pads alike."""
    writer = getattr(win, "play_log_writer", None)
    if writer is None:
        writer = win.play_log_writer = PlayLogWriter()
        writer.logged.connect(win._count_play)
    writer.post(play)
