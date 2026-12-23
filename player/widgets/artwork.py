"""🖼 Cover art for the player card.

Same fallback chain as the iPad app, one step longer at the front because a
tournament playlist can carry its own picture: the playlist's image if the .m3u
names one (or one lies beside it), the track's embedded cover otherwise, and a
coloured tile with a ♪ when there is neither — so the card never collapses just
because a file has no artwork.

Results are memoized, including "this one has none": the card asks again on
every track change, and re-reading an ID3 tag mid-tournament is wasted work.
"""
import logging
import zlib
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)

from planner.music.paths import is_foreign_network, is_network_path
from planner.playlist.playlist_text import PlaylistEncodingError, read_playlist_text

log = logging.getLogger("dancesport.gui.artwork")

# Cover files sitting next to a playlist or a track, in the order players look.
ART_STEMS = ("cover", "folder", "front", "albumart", "artwork")
ART_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
# Playlist tags that name a picture. #EXTIMG is the common one; the other two
# turn up in lists exported by media servers.
ART_TAGS = ("#EXTIMG:", "#EXTALBUMARTURL:", "#EXTART:")

cache: dict = {}       # (kind, path, size) → QPixmap
no_art: set = set()    # files already known to carry no cover
refs_cache: dict = {}  # (playlist, mtime_ns, size) → the picture names it gives


def _beside(path: Path) -> Path | None:
    """A cover image next to `path`: same name first, then the usual names."""
    folder = path.parent
    for ext in ART_EXTS:
        cand = folder / (path.stem + ext)
        if cand.exists():
            return cand
    for stem in ART_STEMS:
        for ext in ART_EXTS:
            cand = folder / (stem + ext)
            if cand.exists():
                return cand
    return None


def _art_refs(m3u: Path) -> tuple:
    """The picture names a playlist's tag lines give, in file order. Read once
    per version of the file: cover() asks on every paint and track change, and
    a tournament list runs to thousands of lines. Whether a named file exists
    is not remembered here, only what the playlist says."""
    st = m3u.stat()
    key = (str(m3u), st.st_mtime_ns, st.st_size)
    hit = refs_cache.get(key)
    if hit is None:
        refs = []
        for line in read_playlist_text(m3u)[0].splitlines():
            line = line.strip()
            for tag in ART_TAGS:
                if line.upper().startswith(tag):
                    ref = line[len(tag):].strip()
                    if ref:
                        refs.append(ref)
        hit = tuple(refs)
        if len(refs_cache) >= 64:
            refs_cache.clear()
        refs_cache[key] = hit
    return hit


def playlist_art(m3u: Path | None) -> Path | None:
    """The image a whole playlist stands for — a picture tag inside the .m3u,
    or an image file next to it."""
    if not m3u or is_foreign_network(m3u):
        return None         # someone else's share is never stat-ed (review 7.B)
    m3u = Path(m3u)
    try:
        for ref in _art_refs(m3u):
            if is_network_path(ref):
                # A network host named by someone else's playlist:
                # touching it opens a connection, so no art at all.
                log.warning("⚠️ Playlist artwork on a network path ignored\n"
                            "file: %s", m3u)
                return None
            cand = Path(ref)
            if not cand.is_absolute():
                cand = m3u.parent / ref
            if cand.exists():
                return cand
    except (OSError, PlaylistEncodingError) as exc:
        log.debug("🖼 Playlist artwork unreadable\nfile: %s\nerror: %s", m3u, exc)
        return None
    return _beside(m3u)


def embedded_art(track: Path | None) -> bytes | None:
    """The cover stored inside the audio file itself (ID3 APIC, MP4 covr,
    FLAC picture block)."""
    if not track or is_foreign_network(track):
        return None         # opening it would log on to someone else's host
    try:
        from mutagen import File as MutagenFile
        f = MutagenFile(str(track))
    except Exception as exc:
        log.debug("🖼 Cover unreadable\nfile: %s\nerror: %s", track, exc)
        return None
    if f is None:
        return None
    for pic in getattr(f, "pictures", None) or []:
        return pic.data
    tags = getattr(f, "tags", None)
    if tags is None:
        return None
    for key in list(tags.keys()):
        if str(key).startswith("APIC"):
            return tags[key].data
        if str(key) == "covr" and tags[key]:
            return bytes(tags[key][0])
    return None


def placeholder(size: int, key: str) -> QPixmap:
    """The art-less tile: a colour derived from the name, so the same title
    always gets the same one, with a ♪ on it (the iPad app's stand-in)."""
    # crc32, not hash(): str hashes are salted per process, the colour changed every start.
    hue = (zlib.crc32(key.encode("utf-8")) % 360) / 360.0
    top = QColor.fromHsvF(hue, 0.55, 0.80)
    bottom = QColor.fromHsvF(hue, 0.55, 0.50)
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, top)
    grad.setColorAt(1.0, bottom)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), size * 0.10, size * 0.10)
    p.fillPath(path, grad)
    f = QFont()
    f.setPixelSize(int(size * 0.5))
    p.setFont(f)
    p.setPen(QColor("#ffffff"))
    p.drawText(QRectF(0, 0, size, size), int(Qt.AlignmentFlag.AlignCenter), "♪")
    p.end()
    return pm


def _rounded(pm: QPixmap, size: int) -> QPixmap:
    """Scale to a square and round the corners, like the player's cover."""
    scaled = pm.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                       Qt.TransformationMode.SmoothTransformation)
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), size * 0.10, size * 0.10)
    p.setClipPath(path)
    p.drawPixmap(int((size - scaled.width()) / 2),
                 int((size - scaled.height()) / 2), scaled)
    p.end()
    return out


def cover(track: Path | None, playlist: Path | None,
          size: int, dpr: float = 1.0) -> QPixmap:
    """The picture to show for `track` played out of `playlist`, `size`
    logical pixels wide and drawn in the screen's own pixels (`dpr`).

    Playlist image first — a tournament list with its own artwork means that
    picture, not the cover of whichever CD the track came off. Never returns a
    null pixmap: the coloured tile is the last step."""
    # A copy (shared data, no pixels copied): the cached one keeps its ratio.
    out = QPixmap(_cover_pixels(track, playlist, round(size * dpr)))
    out.setDevicePixelRatio(dpr)
    return out


def _cover_pixels(track: Path | None, playlist: Path | None, size: int) -> QPixmap:
    for kind, src in (("list", playlist_art(playlist)), ("track", track)):
        if src is None:
            continue
        key = (kind, str(src), size)
        hit = cache.get(key)
        if hit is not None:
            return hit
        if str(src) in no_art:
            continue
        pm = QPixmap()
        if kind == "list":
            pm.load(str(src))
        else:
            data = embedded_art(src)
            if data:
                pm.loadFromData(data)
        if pm.isNull():
            no_art.add(str(src))
            continue
        out = _rounded(pm, size)
        cache[key] = out
        return out
    return placeholder(size, Path(track).stem if track else "—")
