"""What counts as an audio file, and the folder the music pickers open in.

The browse folder is module state: the desk seeds it from the settings at
startup and every picker, on either side, reads and updates the same one.
"""
import logging
from pathlib import Path

from PySide6.QtCore import QStandardPaths

import planner.config
from planner.music.parsing import AUDIO_EXTS  # noqa: F401  (the pickers' import of it)

log = logging.getLogger("dancesport.gui")


# Folder the "click to browse" file dialog opens in (first one that exists);
# falls back to the OS standard Music folder.
def _resolve_browse_dir() -> str:
    candidates = [planner.config.MUSIC_DIR]
    std = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MusicLocation)
    if std:
        candidates.append(Path(std))
    for p in candidates:
        if p and p.exists():
            return str(p)
    return std or ""

MUSIC_BROWSE_DIR = _resolve_browse_dir()

# Where the user picked last. The computed folder above is only the FIRST
# start: on a machine without the configured library (every Mac) it lands in
# ~/Music, and a picker that opens there every time makes the operator walk
# the same five folders on every add. Set from settings["open_dir"] at
# startup and persisted through `saver` on every pick.
last_browse_dir = ""
browse_dir_saver = None


def set_browse_dir(folder: str, saver=None) -> None:
    """Seed the remembered folder (settings) and say how to persist a new one."""
    global last_browse_dir, browse_dir_saver
    last_browse_dir = str(folder or "")
    browse_dir_saver = saver


def music_browse_dir() -> str:
    """Folder the music / playlist pickers open in: the last one the user
    picked from, while it is still there."""
    if last_browse_dir and Path(last_browse_dir).is_dir():
        return last_browse_dir
    return MUSIC_BROWSE_DIR


def remember_browse_dir(path) -> None:
    """Keep the folder a picker just took a file from, for the next one."""
    global last_browse_dir
    if not path:
        return
    p = Path(path)
    folder = str(p if p.is_dir() else p.parent)
    if folder == last_browse_dir:
        return
    last_browse_dir = folder
    if browse_dir_saver is not None:
        try:
            browse_dir_saver(folder)
        except Exception as exc:
            log.debug("📂 Could not store the browse folder %s: %s", folder, exc)
