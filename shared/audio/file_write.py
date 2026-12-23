"""🏷 The music file the app is rewriting right now, off the GUI thread.

A tag that grows moves the audio inside the file, so nobody may open it
halfway through. While the GUI thread wrote the tags itself nothing could; now
that the window lives on meanwhile, whoever puts a file into a player asks
`settled` first, and waits for that one file as before.
"""
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar

from PySide6.QtCore import QEventLoop, QObject, QThread, QUrl


def is_file(url: QUrl, path: Path) -> bool:
    """Whether `url` is the local file `path`."""
    local = url.toLocalFile()
    return bool(local) and (os.path.normcase(os.path.abspath(local))
                            == os.path.normcase(os.path.abspath(str(path))))


class FileWrite(QThread):
    """Runs `write(path)`; what it returned or raised is read once it is done."""

    running: ClassVar[FileWrite | None] = None   # set and read on the GUI thread

    def __init__(self, path: Path, write: Callable[[Path], Any], parent: QObject | None = None):
        super().__init__(parent)
        self.path = path
        self.write = write
        self.result: Any = None
        self.error: Exception | None = None

    def run(self):
        try:
            self.result = self.write(self.path)
        except Exception as exc:      # handed to the GUI thread, raised there
            self.error = exc


def write_off_thread(path: Path, write: Callable[[Path], Any], parent: QObject,
                     flags=QEventLoop.ProcessEventsFlag.AllEvents) -> Any:
    """`write(path)` on a thread of its own while the window goes on living.
    Returns what it returns, raises what it raised."""
    job = FileWrite(path, write, parent)
    loop = QEventLoop()
    job.finished.connect(loop.quit)
    FileWrite.running = job
    try:
        job.start()
        loop.exec(flags)
        job.wait()      # the app quitting ends the loop before the file is done
    finally:
        FileWrite.running = None
        job.deleteLater()
    if job.error is not None:
        raise job.error
    return job.result


def settled(url: QUrl) -> QUrl:
    """`url`, once nobody is rewriting its file any more."""
    job = FileWrite.running
    if job is not None and is_file(url, job.path):
        job.wait()
    return url
