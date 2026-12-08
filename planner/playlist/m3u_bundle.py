"""The venue bundle (USB export): a numbered folder per playlist, the
tracks copied into it under safe file names, and an .m3u that points at
the copies.

Split off planner.playlist.m3u.
"""
import contextlib
import logging
import re
from collections.abc import Callable
from pathlib import Path

from planner.config import replacing_text
from planner.music.parsing import AUDIO_EXTS, detect_bpm, detect_dance
from planner.music.paths import is_network_path
from planner.music.song_titles import clean_title
from planner.playlist.m3u_import import IMPORT_DANCE_RE, IMPORT_EXTINF_RE, dance_from_header
from planner.playlist.planned import path_key
from planner.playlist.playlist_text import playlist_line_path, read_playlist_text
from planner.playlist.playlist_text import split_playlist_lines as _split_lines

log = logging.getLogger("dancesport.m3u")


# ── Venue bundle (USB export): numbered per-playlist folder ────────────────────
def _index_prefix(i: int) -> str:
    """0_0_1-style track number (the M3U Copy Tool's underscore index format)."""
    return "_".join(f"{i:03d}")


TITLE_MAX = 100     # a file name is limited to 255, and a whole path to 260 on Windows


def _safe_filename(name: str) -> str:
    """Strip filesystem-hostile characters from a title used as a filename."""
    name = re.sub(r'[<>:"/\\|?*]', "_", name.strip())
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)    # control chars fail the copy
    name = re.sub(r"\s+", " ", name).strip()
    if len(name) > TITLE_MAX:
        cut = name[:TITLE_MAX]
        name = (cut.rsplit(" ", 1)[0] if " " in cut else cut).rstrip()
    return name


BPM_TAG_RE = re.compile(r"\s*\[(?:T(\d+)\*?|\?BPM)\]")


def _bundle_source(line: str, folder: Path) -> Path:
    """The file an M3U track line points at, a bare name next to the M3U."""
    return playlist_line_path(line, folder)


def copy_m3u_absolute(src: Path, out: Path) -> Path:
    """Copy the M3U at `src` to `out` with every track line made absolute
    against `src`'s folder: a bundle's bare file names would otherwise be read
    against the folder of the copy. Comments stay as they are; the copy is
    written in the encoding `src` was read in."""
    text, encoding = read_playlist_text(src)
    base = Path(src).parent
    lines = [ln if not ln.strip() or ln.lstrip().startswith("#")
             else str(playlist_line_path(ln, base))
             for ln in _split_lines(text)]
    with replacing_text(Path(out), encoding=encoding) as f:
        f.write("\n".join(lines) + "\n")
    return Path(out)


def m3u_track_sizes(m3u_path: Path) -> list[int]:
    """The bytes of every track `numbered_folder_m3u` will go through for this
    M3U, in play order; 0 for one that is not there."""
    text, _encoding = read_playlist_text(m3u_path)
    folder = Path(m3u_path).parent
    sizes = []
    for ln in _split_lines(text):
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        src = _bundle_source(ln, folder)
        try:
            sizes.append(0 if is_network_path(src) else src.stat().st_size)
        except (OSError, ValueError):
            sizes.append(0)
    return sizes


def numbered_folder_m3u(m3u_path: Path,
                        progress_cb: Callable[[int, int, str], None] | None = None,
                        ) -> tuple[list[Path], int]:
    """Turn the already-written M3U at `m3u_path` into a self-contained numbered
    folder (the 🧳 USB-export layout, matching the user's M3U Copy Tool): every
    referenced track is copied NEXT TO the M3U as ``0_0_1 - Title WW29.mp3`` —
    the index is the play order, the title comes from the #EXTINF line, and the
    trailing tag is the dance code + takt (dance from the ``# ── Dance ──``
    section header or the source filename; takt from the ``[T29]`` EXTINF tag
    or the source filename) — and the path line is rewritten to that bare
    filename. Sorted by name the folder plays in playlist order even WITHOUT
    the M3U (e.g. imported file-by-file on a USB player / UltraMixer). Missing
    files keep their original absolute line but still consume their index, so
    the numbering mirrors the playlist slots.
    Returns (copied target paths, missing count)."""
    import shutil

    folder = Path(m3u_path).parent
    # Written back in what it was read in: a BOM is kept, and not read as a
    # track line.
    text, encoding = read_playlist_text(m3u_path)
    lines = _split_lines(text)
    total = sum(1 for ln in lines
                if ln.strip() and not ln.lstrip().startswith("#"))
    copied: list[Path] = []
    missing = 0
    idx = 0
    pending_title = ""
    cur_dance: str | None = None
    for i, raw in enumerate(lines):
        ln = raw.strip()
        if not ln:
            continue
        m = IMPORT_EXTINF_RE.match(ln)
        if m:
            pending_title = m.group(2).strip()
            continue
        m = IMPORT_DANCE_RE.match(ln)
        if m:
            cur_dance = dance_from_header(m.group(1))
            continue
        if ln.startswith("#"):
            continue
        idx += 1
        src = _bundle_source(ln, folder)
        raw_title = pending_title or clean_title(src.stem) or src.stem
        pending_title = ""
        m = BPM_TAG_RE.search(raw_title)
        title = BPM_TAG_RE.sub("", raw_title).strip() or src.stem
        if progress_cb:
            progress_cb(idx, total, title)
        # The list may be someone else's: a network line is no file to open,
        # and only audio may go onto the stick that leaves the building.
        if (is_network_path(src) or src.suffix.lower() not in AUDIO_EXTS
                or not src.is_file()):
            missing += 1
            continue
        if path_key(src.parent) == path_key(folder):
            copied.append(src)     # already in the bundle, already numbered
            lines[i] = src.name    # an absolute line would tie it to this drive
            continue
        bpm = (m.group(1) if m and m.group(1) else None) or detect_bpm(src.name)
        dance = cur_dance or detect_dance(src.name) or detect_dance(title)
        tag = f" {dance or ''}{bpm or ''}" if (dance or bpm) else ""
        name = f"{_index_prefix(idx)} - {_safe_filename(title)}{tag}{src.suffix}"
        try:
            shutil.copy2(src, folder / name)
        except (OSError, ValueError) as exc:
            # A locked file or a full stick: leave no half copy, keep the
            # source line, and go on with the rest.
            log.warning("🧳 Copy failed\n"
                        "source: %s\n"
                        "error: %s", src, exc)
            with contextlib.suppress(OSError, ValueError):   # locked as well: nothing more to do
                (folder / name).unlink(missing_ok=True)
            missing += 1
            continue
        copied.append(folder / name)
        lines[i] = name
    with replacing_text(Path(m3u_path), encoding=encoding) as f:
        f.write("\n".join(lines) + "\n")
    return copied, missing
