"""🏆 What a picked tournament slot holds: its finished track rows and its
slot meta (which rounds, which dances, how long), each cached per .m3u
against the file's stamp, and the round names read from a playlist or
from its file name.

Split off gui.tournament_tree as a mixin of TournamentTree.
"""
import itertools
import logging
import re
import threading
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, Signal

from gui.common import display_title, entry_tooltip, fmt_track_secs
from planner.generate.warmup import warmup_code
from planner.models import DEFAULT_DANCES, MusicEntry
from planner.music.parsing import detect_dance
from planner.music.path_text import path_stem
from planner.music.paths import is_probeable
from planner.playlist.m3u_import import m3u_marker_rounds_in_order, read_m3u_tracks, running_order_rounds
from planner.playlist.planned import path_key
from planner.terms import dance_name

if TYPE_CHECKING:
    from gui.window.hosts import TournamentTreeHost
else:
    TournamentTreeHost = object

log = logging.getLogger("dancesport.gui.tournament_tree")


class MissingNews(QObject):
    """⚠ The answers of `check_files`. One for the whole program and never
    deleted, so a check still running when its pane goes away has something
    to report to; the pane listens and keeps only its own latest ticket."""
    checked = Signal(int, object)   # ticket, path_keys of the files not on disk
    read = Signal(int, object)      # ticket, path_key → entry (None: unreadable)


MISSING_NEWS = MissingNews()
TICKETS = itertools.count(1)


def check_files(paths, on_disk: Callable[[str], bool], unread=(),
                read: Callable[[Path], MusicEntry | None] | None = None,
                stop: threading.Event | None = None) -> tuple[int, threading.Thread]:
    """Which of `paths` are not `on_disk`, asked on a worker thread: on a
    network or Dropbox drive one look per file froze the window (Marcel D3,
    2026-12-03). Answers on MISSING_NEWS with the returned ticket. The lines
    of a playlist are asked with `is_probeable`: they may be someone else's.
    Those of `unread` that are there are then `read` as well, tags and all,
    until `stop` is set: clicking on must not leave a reader behind per list."""
    ticket = next(TICKETS)
    wanted = [str(p) for p in paths]
    unread = {path_key(p): Path(p) for p in unread}

    def check():
        missing = {path_key(p) for p in wanted if not on_disk(p)}
        MISSING_NEWS.checked.emit(ticket, missing)
        if read is None:
            return
        found = {}
        for key, path in unread.items():
            if stop is not None and stop.is_set():
                break
            if key not in missing:
                try:
                    found[key] = read(path)
                except Exception as exc:
                    log.debug("🏆 Could not read %s: %s", path.name, exc)
                    found[key] = None
        if found:
            MISSING_NEWS.read.emit(ticket, found)

    worker = threading.Thread(target=check, name="tree-missing-check", daemon=True)
    worker.start()
    return ticket, worker


# Section tints, by which dances a playlist turns out to hold.
STD = frozenset(DEFAULT_DANCES["Standard"]["S"])
LAT = frozenset(DEFAULT_DANCES["Latin"]["S"])

ROUND_SHORT = {"vorrunde": "VR", "zwischenrunde": "ZR", "semifinale": "SF",
                "halbfinale": "SF", "finale": "ER", "endrunde": "ER"}
# The other direction: what a FILE NAME calls a round, in this app's words.
NAME_ROUNDS = {"VR": "Vorrunde", "VORRUNDE": "Vorrunde", "VOR": "Vorrunde",
                "ZR": "Zwischenrunde", "ZWISCHENRUNDE": "Zwischenrunde",
                "ZWISCHEN": "Zwischenrunde",
                "HF": "Semifinale", "HALBFINALE": "Semifinale",
                "SEMIFINALE": "Semifinale", "SEMI": "Semifinale",
                "ER": "Finale", "ENDRUNDE": "Finale", "FINALE": "Finale",
                "END": "Finale"}


def _rounds_in_name(stem: str) -> list[str]:
    """The rounds a playlist's FILE NAME names, in the order it names them.

    One file per round is how a weekend is usually filed — '01_VR_JUGD_KINC',
    '07 ZR_WDSF', '09 ER_WDSF' — and a single round is a single pass through
    the dances, which is exactly what the running order cannot cut into
    anything. So the name is the only thing that knows which round the file is,
    and it is the operator's own word for it.

    Whole tokens only: ERSATZ is not an Endrunde. Bare 'SF' is not read as the
    semifinal either — in this collection that is Slowfox."""
    out: list[str] = []
    for token in re.split(r"[^A-Za-z0-9]+", stem.upper()):
        nth = re.fullmatch(r"(\d)\.?ZR|ZR(\d)", token)
        name = (f"{nth.group(1) or nth.group(2)}. Zwischenrunde" if nth
                else NAME_ROUNDS.get(token))
        if name and name not in out:
            out.append(name)
    return out


def round_short(name: str) -> str:
    """'Vorrunde' → VR, '2. Zwischenrunde' → 2ZR, 'Finale' → ER.

    Short enough that a whole tournament's shape fits on one slot, so the
    operator can tell a two-round warm-up class from a five-round A-final
    without opening either."""
    text = re.sub(r"\s*\(\d+\)$", "", (name or "").strip())
    m = re.match(r"(\d+)\.\s*(.+)", text)
    lead, rest = (m.group(1), m.group(2)) if m else ("", text)
    short = ROUND_SHORT.get(rest.lower())
    if short is None:
        # Whatever the file called it: "Runde 3" → R3, anything else its initials.
        numbered = re.match(r"runde\s*(\d+)$", rest.lower())
        short = f"R{numbered.group(1)}" if numbered else rest[:2].upper()
    return lead + short


class TournamentRowsMixin(TournamentTreeHost):
    """The rows and the meta of a slot, built from its .m3u and cached."""

    def _entry_for(self, path: Path) -> MusicEntry | None:
        """The MusicEntry behind a track of the playlist. A tournament list can
        point at files outside the library (an older copy of the collection, a
        USB stick), and those would otherwise show up as bare file names — so
        what the library doesn't know is read off the file itself, once. Looks at
        the disk, so only for the one track the user double-clicked: a list shows
        `_known_entry` and has the rest read off this thread (`check_files`)."""
        if not self._is_unread(path):
            return self._known_entry(path)
        entry = None
        if self.resolve_entry is not None and is_probeable(path):
            try:
                entry = self.resolve_entry(path)
            except Exception as exc:
                log.debug("🏆 Could not read %s: %s", path.name, exc)
        self.external[path_key(path)] = entry
        return entry

    def _known_entry(self, path: Path) -> MusicEntry | None:
        """What the library, or an earlier reading of the file, says of a track."""
        key = path_key(path)
        return self.entries_by_path.get(key) or self.external.get(key)

    def _is_unread(self, path: Path) -> bool:
        key = path_key(path)
        return key not in self.entries_by_path and key not in self.external

    def _round_names(self, m3u_path, tracks, entries) -> list[str]:
        """The round each track is played in, one name per row ("" when the file
        yields none). Read from the '# ══ Round ══' markers this app writes into
        its own exports, otherwise derived from the running order — the very same
        two sources the deck uses, so the list here and the ─── strips there tell
        the same story about the same file."""
        marked = m3u_marker_rounds_in_order(m3u_path)
        if len({name for _p, name in marked}) > 1:
            # Walked rather than looked up: a track played in two rounds is two
            # lines in the file, and each row wants the round of ITS line.
            names, i = [], 0
            for p, _x in tracks:
                key = path_key(p)
                j = next((k for k in range(i, len(marked)) if marked[k][0] == key),
                         None)
                names.append("" if j is None else marked[j][1])
                i = i if j is None else j + 1
            return names
        # The name, when it names ONE round: then the whole file is that round,
        # and it says so more surely than any reading of the running order —
        # which sees a lone round as a single pass and calls it nothing.
        named = _rounds_in_name(Path(m3u_path).stem)
        if len(named) == 1:
            return [named[0]] * len(tracks)
        # A track the library doesn't know still has its dance in the file name,
        # which is all the round derivation reads.
        stand_ins = [e if e is not None else MusicEntry(path=p, title=x or path_stem(p))
                     for (p, x), e in zip(tracks, entries, strict=True)]
        # The order is only cut, never regrouped, so the segment lengths lay the
        # names back onto the rows — and a file listed twice keeps both rounds.
        names: list[str] = []
        for name, seg in running_order_rounds(stand_ins):
            names.extend([name] * len(seg))
        return names if len(names) == len(tracks) else [""] * len(tracks)

    @staticmethod
    def _stamp(path: Path):
        """(mtime, size) of a file, or None when it isn't there — what says
        whether a cached reading of it is still the file's own."""
        try:
            st = path.stat()
            return (st.st_mtime_ns, st.st_size)
        except OSError:
            return None

    def _rows_for(self, m3u_path) -> list[dict]:
        """The finished rows of a playlist: everything read off disk and looked
        up in the library, ready to be poured into the table.

        Cached per file, because clicking through a weekend means coming back:
        the reading is a file read and a library lookup per track, and doing that
        again on every click makes the tree stutter. The file's own (mtime, size)
        says when the reading is stale — an .m3u re-exported under the same name
        reads fresh. A track nobody has read yet shows what its line and its file
        name say, and such a list is not cached: `_on_tracks_read` completes it."""
        p = Path(m3u_path)
        key = path_key(p)
        stamp = self._stamp(p)
        hit = self.rows_cache.get(key)
        if hit is not None and hit[0] == stamp:
            return hit[1]
        tracks = read_m3u_tracks(p)
        entries = [self._known_entry(tp) for tp, _x in tracks]
        rounds = self._round_names(p, tracks, entries) if tracks else []
        rows = []
        for (path, extinf), entry, round_name in zip(tracks, entries, rounds, strict=True):
            secs = int(getattr(entry, "duration", 0) or 0) if entry is not None else 0
            rows.append({
                "path": path,
                "round": round_name,
                "dance": dance_name(warmup_code(entry), entry.dance
                                         or entry.other_genre
                                         or entry.tag_genre or "")
                         if entry is not None else "",
                "artist": getattr(entry, "tag_artist", None) or "",
                "title": (display_title(entry) if entry is not None else "")
                         or extinf or path_stem(path),
                "file": (entry.title if entry is not None else "") or path_stem(path),
                "found_tip": entry_tooltip(entry) if entry is not None else str(path),
                "bpm": entry.bpm if entry is not None else None,
                "secs": secs,
                "length": fmt_track_secs(secs) if secs else "",
                # None where the library has never heard of the track at all:
                # ✦ says "never played", and that is a thing only a track we
                # know can be.
                "pop": (entry.popularity or 0) if entry is not None else None,
                "classes": getattr(entry, "classes_ok", None) or [],
            })
        if self.resolve_entry is None or not any(self._is_unread(tp) for tp, _x in tracks):
            self.rows_cache[key] = (stamp, rows)
        return rows

    def _slot_meta(self, node: dict, key: str) -> dict:
        """The name-plate of one slot: how many songs, which dances, and the
        first titles for the tooltip.

        Read off the .m3u and the library ONLY — never off the tracks
        themselves. A board shows a whole folder at once, and the track list's
        habit of opening every file the library doesn't know to read its tags
        would turn picking a folder of foreign playlists into a wait. A dance
        the library can't name is taken from the file name, which is where the
        code sits in this collection anyway."""
        m3u = str(node["m3u"])
        cache_key = m3u.lower()
        stamp = self._stamp(Path(m3u))
        hit = self.meta_cache.get(cache_key)
        if hit is not None and hit[0] == stamp:
            meta = dict(hit[1])
            meta["key"] = key       # the same file can be filed twice
            meta["name"] = node["name"]
            return meta
        tracks = read_m3u_tracks(Path(m3u))
        codes, titles, entries = [], [], []
        for path, extinf in tracks:
            entry = self.entries_by_path.get(path_key(path))
            entries.append(entry)
            code = entry.dance if entry is not None else detect_dance(path.name)
            if code and code not in codes:
                codes.append(code)
            if len(titles) < 15:
                titles.append((entry.title if entry is not None else "")
                              or extinf or path_stem(path))
        full, short = self._slot_rounds(Path(m3u), tracks, entries)
        held = set(codes)
        style = ("Standard" if held and held <= STD else
                 "Latin" if held and held <= LAT else "")
        missing = stamp is None
        shown = codes[:5] + (["…"] if len(codes) > 5 else [])
        meta = {
            "m3u": m3u,
            "missing": missing,
            "style": style,
            "songs": len(tracks),
            "rounds": "" if missing else " - ".join(short),
            "subtitle": ("⚠  the file is gone" if missing else
                         f"{len(tracks)} ♪" + ("  ·  " + " ".join(shown)
                                               if shown else "")),
            "tip": (f"⚠ Not where the tree says it is:\n{m3u}" if missing else
                    m3u + ("\n" + "  →  ".join(full) if full else "")
                    + "\n\n" + "\n".join(titles)
                    + ("\n…" if len(tracks) > len(titles) else "")),
        }
        self.meta_cache[cache_key] = (stamp, meta)
        meta = dict(meta)
        meta["key"] = key
        meta["name"] = node["name"]
        return meta

    def _slot_rounds(self, m3u_path, tracks, entries) -> tuple[list, list]:
        """The rounds a playlist plays out, as (full names, short codes).

        Both are empty when the file names no rounds — a warm-up or a party set
        runs through the dances all evening and has no shape to show. Same two
        sources as the Runde column, so a slot and the list behind it cannot
        disagree about the same file."""
        if not tracks:
            return [], []
        rounds = self._round_names(m3u_path, tracks, entries)
        if not any(rounds):
            # A file holding rounds of SEVERAL classes — "08 ZR_WDSF_ER_JUGC" —
            # runs through the dances in a shape no reading can cut, but its
            # name still lists what is in it. A row can't be told which of them
            # it belongs to; a slot only has to say that both are there.
            rounds = _rounds_in_name(Path(m3u_path).stem)
        seen, full, short = set(), [], []
        for name in rounds:
            code = round_short(name) if name else ""
            if code and code not in seen:
                seen.add(code)
                full.append(name)
                short.append(code)
        return full, short
