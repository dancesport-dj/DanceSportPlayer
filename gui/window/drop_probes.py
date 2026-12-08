"""What a drop's probes did (review P7, W5), kept by the library service so
the live marks of the music check do not decode a probed file again inline."""
import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QTimer

log = logging.getLogger("dancesport.gui.music")

# The two ffmpeg probes of the music check, tried apart: a drop with 🔇 off
# runs no noise probe, and a long file no silence probe.
NOISE = "noise"
SILENCES = "silences"


def probes_wanted(e, noise: bool, min_secs: Callable[[], int]) -> set[str]:
    """The ffmpeg probes the music check runs for the entry `e`: the noise
    floor with 🔇 on (`noise`), the silences of a track too short by under a
    minute (`min_secs()`, the ⏱ threshold, asked only for a track with a length)."""
    dur = int(getattr(e, "duration", 0) or 0)
    wanted = {NOISE} if noise else set()
    if 0 < dur < min_secs() + 60:
        wanted.add(SILENCES)
    return wanted


def _file_stamp(path: Path) -> tuple:
    """The path with its size and mtime: a file replaced at the same path
    gets a new stamp. A file that cannot be read keeps the bare path."""
    try:
        st = path.stat()
    except OSError:
        return (str(path), -1, -1)
    return (str(path), st.st_size, st.st_mtime_ns)


class DropProbes:
    """What the drop probes did (review P7, W5): the files they probed, by
    stamp and probe, so the live marks do not decode them again inline unless the file
    changed, and the paths whose decode is still running, with the drops
    that wait for them."""

    def __init__(self):
        self.tried: set[tuple] = set()
        self.running: set[str] = set()
        self.waiting: list[tuple[set[str], Callable[[], None]]] = []

    def was_tried(self, path: Path, probe: str) -> bool:
        return (_file_stamp(path), probe) in self.tried

    def mark_tried(self, path: Path, probes) -> None:
        stamp = _file_stamp(path)
        self.tried |= {(stamp, probe) for probe in probes}

    def after(self, paths: set[str], done: Callable[[], None]) -> None:
        """Call `done()` once none of `paths` is decoding any more: at once,
        or when the last of their running decodes is stored. A second drop
        of a file still decoding starts no decode of its own, so its marks
        wait for that one's result."""
        busy = paths & self.running
        if busy:
            self.waiting.append((busy, done))
        else:
            done()

    def _wake_waiting(self) -> None:
        """Call the drops whose files have all finished decoding."""
        ready = [done for busy, done in self.waiting if not busy & self.running]
        self.waiting = [(busy, done) for busy, done in self.waiting
                        if busy & self.running]
        for done in ready:
            done()

    def watch(self, parent, jobs: dict, store, done) -> None:
        """Wait on the GUI thread until every probe in `jobs` (path → [(put,
        future)]) finished, then `store(jobs)` and call `done()`, also when
        storing fails. Their paths count as running meanwhile."""
        self.running |= set(jobs)
        futures = [fut for todo in jobs.values() for _put, fut in todo]
        timer = QTimer(parent)
        timer.setInterval(100)

        def check():
            if not all(f.done() for f in futures):
                return
            timer.stop()
            timer.deleteLater()
            self.running -= set(jobs)
            try:
                store(jobs)
            except Exception as exc:
                log.warning("🔇 Probe results not cached\n"
                            "error: %s", exc)
            finally:
                try:
                    done()
                finally:
                    self._wake_waiting()
        timer.timeout.connect(check)
        timer.start()
