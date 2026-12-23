"""Reading a playlist's text without losing a character of it.

The tournament folder holds the app's own UTF-8 playlists (with or without a
BOM) next to cp1252 ones written by the old Java app and by Windows tools, and
the odd UTF-16 export. Each is decoded strictly, in that order of likelihood.
A file that is none of them raises: read with the errors thrown away it loses
every umlaut, and a title with an umlaut in its path no longer matches the
library — so it is counted as never played, or re-imported as missing.
"""
import os
import re
import shutil
from pathlib import Path
from urllib.parse import unquote

from planner.config import replacing_file
from planner.music.paths import is_foreign_network
from planner.playlist.planned import path_key

BOMS = ((b"\xef\xbb\xbf", "utf-8-sig"),
         (b"\xff\xfe", "utf-16"),
         (b"\xfe\xff", "utf-16"))


PLAYLIST_SUFFIXES = (".m3u", ".m3u8")


class PlaylistEncodingError(ValueError):
    """A playlist that is neither UTF-8 nor cp1252 (nor UTF-16 with a BOM)."""


def playlist_files(root: Path) -> list[Path]:
    """Every .m3u and .m3u8 under `root`, sorted — the exports can write
    either (⚙ Settings → Paths), and a glob for '*.m3u' misses the second."""
    return sorted(p for p in Path(root).rglob("*.m3u*")
                  if p.suffix.lower() in PLAYLIST_SUFFIXES)


def read_playlist_text(path) -> tuple[str, str]:
    """The text of the playlist at `path` and the encoding it was read in —
    the one to write it back in. Raises PlaylistEncodingError."""
    raw = Path(path).read_bytes()
    for bom, encoding in BOMS:
        if raw.startswith(bom):
            try:
                return raw.decode(encoding), encoding
            except UnicodeDecodeError as e:
                raise PlaylistEncodingError(
                    f"{Path(path).name}: starts like {encoding} but is not ({e})"
                ) from e
    for encoding in ("utf-8", "cp1252"):
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise PlaylistEncodingError(
        f"{Path(path).name}: neither UTF-8 nor cp1252 — not read, so that no "
        "umlaut in it is lost")


def split_playlist_lines(text: str, keepends: bool = False) -> list[str]:
    """The lines of a playlist: only LF, CRLF and CR end one. `splitlines()` also
    cuts at U+2028, U+0085 and the control codes 0B/0C/1C-1E, so a title that holds
    one would make a bogus track line. `keepends` keeps each line's terminator."""
    if keepends:
        return re.findall(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+\Z", text)
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


# A line that names a root of its own — a drive (`F:`), a UNC share or a leading
# separator. It is never joined to the playlist's folder, even on a Mac, where
# `Path` does not see a Windows path as absolute.
ROOTED_LINE_RE = re.compile(r"^([A-Za-z]:|[\\/])")


def _file_url_path(url: str) -> str:
    """The path in a `file:` URL: file:///C:/x.mp3 -> C:/x.mp3, file:///home/x ->
    /home/x, file://nas/x.mp3 -> //nas/x.mp3. Cut by hand, not by `urlparse`:
    that one ends the path at a "#" or "?" the writing tool left unescaped."""
    path = unquote(url[len("file:"):])
    if path.startswith("//"):
        host, slash, rest = path[2:].partition("/")
        if host.lower() in ("", "localhost"):
            path = slash + rest
        elif re.fullmatch(r"[A-Za-z]:", host):   # file://C:/x.mp3, a slash short
            path = path[2:]
    return path[1:] if re.match(r"/[A-Za-z]:", path) else path


def playlist_line_path(line: str, base: Path | None) -> Path:
    """The file a playlist's track line names: quotes around it dropped, and a
    relative line — the 🧳 USB bundle writes bare filenames — taken as relative
    to the playlist's folder `base`. A line with a root of its own stays as is."""
    line = line.strip().strip('"')
    if line[:5].lower() == "file:":
        line = _file_url_path(line)
    p = Path(line)
    if base is not None and not p.is_absolute() and not ROOTED_LINE_RE.match(line):
        p = Path(base) / p
    return p


def rerooted(path: Path, remapper) -> Path | None:
    """Where 🧭 Fix paths points `path` instead, or None to leave it.

    Covers broken references AND valid-but-off-root paths (normalised to the
    search folders); a path that is already canonical — the remap equals it,
    case aside — is left alone.

    The remapper matches down to the bare file name, which is fine for a
    broken path but not for one that plays: other/Album/Track01.mp3 must not
    become an unrelated ref/Track01.mp3. A working path only moves to a file in
    a folder of the same name."""
    remap = remapper.remap(path)
    if remap is None or path_key(remap) == path_key(path):
        return None
    if _plays(path) and Path(remap).parent.name.lower() != path.parent.name.lower():
        return None
    return remap


def _plays(path: Path) -> bool:
    try:
        # someone else's UNC/URL line: no SMB session for it
        return not is_foreign_network(path) and path.is_file()
    except OSError:
        return False


def rewrite_playlist_paths(m3u: Path, remapper) -> int:
    """Rewrite ONLY the broken track-path lines of an .m3u in place, re-rooting each
    under the search folders. Every comment / #EXTINF line and each line's terminator
    are preserved exactly. Returns the number of path lines changed.

    The file is written back in the encoding it was read in — about 500 of
    the tournament playlists are cp1252 — and the original is kept next to
    it as `<name>.bak` (the first one only: a later pass never overwrites an
    existing `.bak`, which would replace the original by a fixed copy). A file that decodes as neither UTF-8 nor cp1252
    (PlaylistEncodingError), or a new path its encoding cannot hold
    (UnicodeEncodeError), raises before anything is written."""
    raw, encoding = read_playlist_text(m3u)
    lines = split_playlist_lines(raw, keepends=True)
    base = Path(m3u).parent
    changed = 0
    for i, ln in enumerate(lines):
        body = ln.rstrip("\r\n")
        stripped = body.strip()
        if not stripped or stripped.startswith("#"):
            continue
        remap = rerooted(playlist_line_path(stripped, base), remapper)
        if remap is None:
            continue
        lines[i] = str(remap) + ln[len(body):]   # keep this line's terminator
        changed += 1
    if changed:
        data = "".join(lines).encode(encoding)
        m3u = Path(m3u)
        backup = m3u.with_name(m3u.name + ".bak")
        if not backup.exists():   # the FIRST original is the one worth keeping
            shutil.copy2(m3u, backup)
        # A temp file of its own (two writers must not share one) that is
        # synced before it replaces the playlist, so a power cut cannot leave
        # the rename ahead of the data.
        with replacing_file(m3u) as tmp, open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    return changed
