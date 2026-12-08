"""M3U playlist writing: export_m3u / export_flat_m3u and the file format
they write in.

Extracted from dancesport_planner.py (logical split). Reading a saved .m3u
back into a deck is in m3u_import, the USB venue bundle in m3u_bundle.
"""
import logging
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path

from planner.config import (  # auto-resolved
    OUTPUT_DIR,
    replacing_text,
)
from planner.generate.warmup import (  # auto-resolved
    warmup_rounds,
)
from planner.models import (  # auto-resolved
    DANCE_NAMES,
    MusicEntry,
    Playlist,
)
from planner.music.parsing import (  # auto-resolved
    fmt_bpm,
)

log = logging.getLogger("dancesport.m3u")


# How many warm-up rounds a list has to fall into before it is read as one. A
# tournament tops out at the seven rounds ROUND_NAMES knows, so anything the
# competition naming can't name and that still cuts into this many rounds is an
# Eintanzen / party list — while a themed single pass through the dances stays
# below it and keeps its old naming.
WARMUP_MIN_ROUNDS = 3


# ── M3U Export ─────────────────────────────────────────────────────────────────
# The file format every export writes (⚙ Settings → Paths), key → (encoding,
# extension). Plain UTF-8 is what current players read; the BOM is for Windows
# tools that guess ANSI without one, and .m3u8 says UTF-8 in the name itself.
M3U_FORMATS = {
    "utf-8": ("utf-8", ".m3u"),
    "utf-8-sig": ("utf-8-sig", ".m3u"),
    "m3u8": ("utf-8", ".m3u8"),
}
m3u_format = "utf-8"


def set_m3u_format(key) -> None:
    """Point the exports at the ⚙ setting; anything unknown → plain UTF-8."""
    global m3u_format
    m3u_format = key if key in M3U_FORMATS else "utf-8"


def m3u_encoding() -> str:
    return M3U_FORMATS[m3u_format][0]


def m3u_suffix() -> str:
    return M3U_FORMATS[m3u_format][1]


def m3u_target(basename: str, timestamp: bool = True,
               out_dir: Path | None = None) -> Path:
    """Where an export named `basename` lands: `out_dir` (the playlist folder
    when None), dated to the minute unless `timestamp` is False."""
    target_dir = Path(out_dir) if out_dir is not None else OUTPUT_DIR
    ts = datetime.now().strftime("%Y%m%d_%H%M_") if timestamp else ""
    return target_dir / f"{ts}{basename}{m3u_suffix()}"


def _one_line(text: str) -> str:
    """A tag title or a round name on one line: a newline in it would start
    a line the importers read as a track path."""
    return " ".join(str(text).split())


def _extinf_secs(duration) -> int:
    """The #EXTINF length: -1 when it is not known, as m3u readers expect;
    0 would read as a track 0 seconds long."""
    return duration if duration and duration > 0 else -1


def export_m3u(playlist: Playlist, dances: list[str], basename: str,
               dance_class: str = "C", timestamp: bool = True,
               progress_cb: Callable[[int, int, str], None] | None = None,
               out_path: Path | None = None,
               path_for: Callable[[Path], Path] | None = None,
               out_dir: Path | None = None) -> Path:
    """`path_for` maps each track path before it is written (the desk re-roots
    them under the Referenzpfad); None writes the paths as they are.
    `out_dir`: where the dated file goes instead of the playlist folder."""
    if out_path is not None:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
    else:
        out = m3u_target(basename, timestamp, out_dir)
        out.parent.mkdir(parents=True, exist_ok=True)

    total = sum(1 for heats in playlist.values() for heat in heats
                for e in heat if e is not None)
    track_text = _draw_track_text(dance_class, path_for)
    lines = _reported(_draw_lines(playlist, dances, track_text), total, progress_cb)
    with replacing_text(out, encoding=m3u_encoding()) as f:
        f.write("#EXTM3U\n")
        f.writelines(lines)
    return out


DrawLine = tuple[str, MusicEntry | None]


def _draw_lines(playlist: Playlist, dances: list[str],
                track_text: Callable[[MusicEntry, str], str]) -> Iterator[DrawLine]:
    """The lines of a competition draw, round by round and dance by dance;
    each comes with the entry it writes, None for a marker line."""
    for round_name, heats in playlist.items():
        yield f"\n# ══ {_one_line(round_name)} ({len(heats)} {'Heat' if len(heats)==1 else 'Heats'}) ══\n", None
        for d_idx, dance in enumerate(dances):
            yield from _dance_lines(dance, [heat[d_idx] for heat in heats], track_text)


def _dance_lines(dance: str, entries: list,
                 track_text: Callable[[MusicEntry, str], str]) -> Iterator[DrawLine]:
    """One dance of a round (`entries`: its title in each heat): its
    '# ── Waltz ──' head, then per heat its marker (only when there are
    several) and its track."""
    yield f"\n# ── {DANCE_NAMES.get(dance, dance)} ──\n", None
    multi = len(entries) > 1
    for h_idx, entry in enumerate(entries, 1):
        if multi:
            yield f"# Heat {h_idx}\n", None
        yield (track_text(entry, dance), entry) if entry else ("# (no song found)\n", None)


def _draw_track_text(dance_class: str, path_for: Callable[[Path], Path] | None
                     ) -> Callable[[MusicEntry, str], str]:
    """How a draw track is written for `dance_class`: its #EXTINF line
    (title plus the bar speed) and its path."""
    def track_text(entry: MusicEntry, dance: str) -> str:
        bpm_s = fmt_bpm(entry.bpm, dance, dance_class)
        path = path_for(entry.path) if path_for else entry.path
        return f"#EXTINF:{_extinf_secs(entry.duration)},{_one_line(entry.title)}{bpm_s}\n{path}\n"
    return track_text


def _reported(lines: Iterator[DrawLine], total: int,
              progress_cb: Callable[[int, int, str], None] | None) -> Iterator[str]:
    """The text of `lines`, reporting each track to `progress_cb` once it is written."""
    done = 0
    for text, entry in lines:
        yield text
        done += entry is not None
        if entry is not None and progress_cb:
            progress_cb(done, total, entry.title)


def export_flat_m3u(entries: list[MusicEntry], basename: str,
                    timestamp: bool = True,
                    progress_cb: Callable[[int, int, str], None] | None = None,
                    out_dir: Path | None = None,
                    out_path: Path | None = None,
                    path_for: Callable[[Path], Path] | None = None,
                    heat_rounds: list[tuple[str, int, int]] | None = None) -> Path:
    """Export a flat playlist – a simple ordered song list.
    `path_for` maps each track path before it is written, as in export_m3u.

    `heat_rounds` is a competition training list's [(round, heats, songs)]: it
    is written like a competition draw — a '# ══ Runde 1 (3 Heats) ══' marker per
    round, a '# ── Samba ──' line per dance and '# Heat n' before each track — so
    that an import gets the rounds and heats back (`m3u_marker_heats`). Ignored
    when its song counts do not add up to the list.

    An Eintanzen / party list gets its ROUNDS written in as comments — the same
    'Standardrunde 1' / 'Lateinrunde 1' / 'Socialrunde 1' the panel heads its
    ─── strips with — because that is what the operator reads the printed file
    for. It is the one thing the flat file cannot say by itself: a party list
    has no heats and no draw, so the competition scaffolding `export_m3u`
    writes would only be noise. Anything shorter than `WARMUP_MIN_ROUNDS`
    rounds is not a party list (a theme list, a wishlist) and goes out bare,
    exactly as before."""
    if out_path is not None:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
    else:
        out = m3u_target(basename, timestamp, out_dir)
        out.parent.mkdir(parents=True, exist_ok=True)
    total = len(entries)
    if heat_rounds and sum(n for _name, _heats, n in heat_rounds) == total:
        return _write_heat_rounds(out, entries, heat_rounds, path_for, progress_cb)
    round_at = _flat_round_starts(entries)
    with replacing_text(out, encoding=m3u_encoding()) as f:
        f.write("#EXTM3U\n")
        for i, e in enumerate(entries, 1):
            name = round_at.get(i - 1)
            if name:
                f.write(f"\n# ── {_one_line(name)} ──\n")
            dn = DANCE_NAMES.get(e.dance or '', e.dance or '')
            tag = f" [{dn}]" if dn else ""
            yr = f" ({e.year})" if e.year else ""
            f.write(f"#EXTINF:{_extinf_secs(e.duration)},{_one_line(e.title)}{tag}{yr}\n")
            f.write(f"{path_for(e.path) if path_for else e.path}\n")
            if progress_cb:
                progress_cb(i, total, e.title)
    return out


def _write_heat_rounds(out: Path, entries: list[MusicEntry],
                       heat_rounds: list[tuple[str, int, int]],
                       path_for, progress_cb) -> Path:
    """A competition training list, written round by round (see export_flat_m3u).
    Inside a round the entries run dance by dance, `heats` titles each."""
    done, at = 0, 0
    with replacing_text(out, encoding=m3u_encoding()) as f:
        f.write("#EXTM3U\n")
        for name, heats, songs in heat_rounds:
            f.write(f"\n# ══ {_one_line(name)} ({heats} {'Heat' if heats == 1 else 'Heats'}) ══\n")
            for i, e in enumerate(entries[at:at + songs]):
                if i % heats == 0:
                    dn = DANCE_NAMES.get(e.dance or '', e.dance or '')
                    f.write(f"\n# ── {_one_line(dn)} ──\n")
                if heats > 1:
                    f.write(f"# Heat {i % heats + 1}\n")
                yr = f" ({e.year})" if e.year else ""
                f.write(f"#EXTINF:{_extinf_secs(e.duration)},{_one_line(e.title)}{yr}\n")
                f.write(f"{path_for(e.path) if path_for else e.path}\n")
                done += 1
                if progress_cb:
                    progress_cb(done, len(entries), e.title)
            at += songs
    return out


def _flat_round_starts(entries: list[MusicEntry]) -> dict[int, str]:
    """{index of the first track of a round → round name} for a party list,
    empty for anything that does not read as one."""
    starts: dict[int, str] = {}
    at = 0
    for name, songs in warmup_rounds(entries, min_rounds=WARMUP_MIN_ROUNDS):
        starts[at] = name
        at += len(songs)
    return starts
