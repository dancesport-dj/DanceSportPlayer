"""📝 The Whisper model's download, off the GUI thread.

The player build carries the transcriber but not its model; the window asks
first and then runs this (planner.lyrics.model_fetch does the fetching).
"""
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from planner.lyrics import model_fetch


class ModelDownload(QThread):
    """Fetches the model into `dest`. `progressed` carries the bytes so far,
    `failed` why it stopped; `finished` comes either way. Setting `cancelled`
    stops it at the next chunk, and nothing half-done is left behind."""

    progressed = Signal(int)
    failed = Signal(str)

    def __init__(self, dest: Path, parent=None):
        super().__init__(parent)
        self.dest = dest
        self.cancelled = False

    def run(self):
        try:
            model_fetch.fetch(self.dest, self.progressed.emit, lambda: self.cancelled)
        except (model_fetch.FetchError, OSError) as exc:   # a full disk, a file held open
            self.failed.emit(str(exc))
