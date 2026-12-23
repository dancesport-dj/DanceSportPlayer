"""PlaylistTable: dropped files and playlists resolved to MusicEntries.

Mixin of PlaylistTable, moved 1:1 out of gui/table/table_actions.py when that
module reached the 1000-line gate: reading a dropped .m3u, resolving its
lines (with a progress dialog for a big drop) and telling which files could
not be read."""
import time
from collections.abc import Set
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QApplication

from gui.common import BusyDialog
from gui.decks.playlist_entries import playlist_paths
from gui.drop_widgets import unreadable_playlist
from planner import i18n
from planner.models import MusicEntry
from planner.playlist.playlist_text import (
    PLAYLIST_SUFFIXES,
    PlaylistEncodingError,
    read_playlist_text,
    split_playlist_lines,
)
from shared import ask

if TYPE_CHECKING:
    from gui.window.hosts import PlaylistTableHost
else:
    PlaylistTableHost = object


class TableDropResolveMixin(PlaylistTableHost):
    """Dropped files and playlists resolved to MusicEntries."""

    def _m3u_track_paths(self, path: Path) -> list[Path]:
        """The track paths an .m3u/.m3u8 names, in file order. Reading the file is
        all that happens here — resolving those paths to entries is the slow part
        and belongs to `_entries_for_paths`, which can put a progress bar on it.
        A file that can't be decoded reads as empty, and a toast says why."""
        try:
            lines = split_playlist_lines(read_playlist_text(path)[0])
        except OSError:
            return []
        except PlaylistEncodingError as exc:
            unreadable_playlist(self, path, exc)
            return []
        return playlist_paths(lines, Path(path).parent)

    # A drop gets a progress dialog only once it has been running this long. Two
    # or three tracks resolve instantly, and a window flashing up for them is
    # worse than none at all. What this is for is a dropped FOLDER: every track
    # in it that isn't already in the library has its tags read here, and a few
    # hundred of those look exactly like a hung app without it.
    DROP_PROGRESS_AFTER = 0.5

    def _entries_for_paths(self, paths: list[Path],
                           m3u_lines: Set[int] = frozenset()) -> list[MusicEntry | None]:
        """Resolve audio paths to MusicEntries — one result per input path, None
        where the file couldn't be read, so a caller can pair them up by zip() and
        still tell WHICH path failed. `m3u_lines`: the positions that came out of a
        playlist. A line written on another PC is looked up where it is on this one,
        so the library's own entry (measured tempo, tags) is found.

        Cancelling the progress dialog stops the resolve where it stands and the
        list comes back SHORT: zip() then simply yields the ones that were done,
        and the tracks already found are kept rather than thrown away."""
        out: list[MusicEntry | None] = []
        with DropProgress(self.host.dialog_parent(), len(paths),
                          self.DROP_PROGRESS_AFTER) as progress:
            for i, p in enumerate(paths, 1):
                out.append(self._entry_for(
                    self.host.resolve_file(p) if i - 1 in m3u_lines else p))
                progress.step(i, p.name)
                if progress.cancelled:
                    break
        return out

    def _resolve_drop_entries(self, files: list[Path]) -> list[MusicEntry]:
        """Resolve dropped paths to MusicEntries (expanding .m3u playlists), keeping
        drop order. Unreadable single files surface a message; m3u lines are silent."""
        # Flattened first so the whole drop — a folder of three hundred included —
        # is ONE pass under one progress dialog, instead of a stutter per playlist.
        todo: list[tuple[Path, bool]] = []   # (path, came out of an .m3u)
        for p in files:
            if p.suffix.lower() in PLAYLIST_SUFFIXES:
                todo += [(tp, True) for tp in self._m3u_track_paths(p)]
            else:
                todo.append((p, False))
        out: list[MusicEntry] = []
        unreadable: list[Path] = []
        # Not strict: a cancelled resolve comes back short (see _entries_for_paths).
        for (p, from_m3u), ent in zip(todo, self._entries_for_paths(
                [tp for tp, _ in todo],
                {i for i, (_, line) in enumerate(todo) if line}), strict=False):
            if ent is not None:
                out.append(ent)
            elif not from_m3u:
                unreadable.append(p)
        if unreadable:
            # One message for the lot: a folder can hold a hundred files that
            # aren't music, and a hundred modal boxes is not a report.
            names = [p.name for p in unreadable[:8]]
            if len(unreadable) > 8:
                names.append(i18n.t("… plus %d more") % (len(unreadable) - 8))
            # Titled after the list dropped on — a playlist is no wishlist.
            title = self.host.deck_name() or (i18n.t("Wishlist") if self.flat_mode else "")
            ask.inform(
                self, title,
                i18n.t("Couldn't read as an audio track:") + "\n\n" + "\n".join(names)
            )
        return out


class DropProgress:
    """The progress dialog of one drop: raised only once the drop has run
    `after` seconds, repainted at most every 80 ms (repainting per file would
    cost more than the reads do), closed when the `with` block ends."""

    REPAINT_SECS = 0.08

    def __init__(self, parent, total: int, after: float):
        self.parent, self.total, self.after = parent, total, after
        self.dlg = None
        self.cancelled = False
        self.t0 = self.last = time.monotonic()

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        if self.dlg is not None:
            self.dlg.finish()

    def step(self, done: int, name: str) -> None:
        """`done` of `total` files are resolved, the last one `name`."""
        now = time.monotonic()
        dlg = self.dlg
        if dlg is None:
            # Nothing to report to on the last file — the dialog would
            # appear and close in the same breath.
            if done == self.total or now - self.t0 < self.after:
                return
            dlg = self._raise()
        if now - self.last >= self.REPAINT_SECS:
            self.last = now
            left = (now - self.t0) / done * (self.total - done)
            dlg.set_progress(done, self.total, name, left)
            QApplication.processEvents()

    def _raise(self) -> BusyDialog:
        self.dlg = BusyDialog(self.parent,
                              i18n.t("➕  Adding %s tracks…") % f"{self.total:,}",
                              cancelable=True)
        self.dlg.cancel_requested.connect(self._cancel)
        self.dlg.show_after(0)   # already past the delay — up on the next tick
        self.last = 0.0          # …which the forced repaint in step pumps
        return self.dlg

    def _cancel(self) -> None:
        self.cancelled = True
