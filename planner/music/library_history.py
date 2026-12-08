"""🏆 What earlier competitions played: their saved round playlists, read back
per stage, so a new plan can lean on or steer clear of past rounds.

Mixin of MusicLibrary, split off planner/music/library.py, which keeps the
scan, the entries and their lookups.
"""
from collections import defaultdict
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING

from planner.config import playlist_dir
from planner.event.competition import (
    CompetitionSpec,
    competition_matches_file,
    is_competition_file,
    is_side_list,
    is_superseded_playlist,
    is_working_collection_path,
    round_stages_in_name,
)
from planner.models import MusicEntry
from planner.music.playlist_index import dq, warn_unreadable
from planner.music.song_titles import song_title_key, stem_key, title_key
from planner.playlist.playlist_text import (
    PlaylistEncodingError,
    playlist_files,
    playlist_line_path,
    read_playlist_text,
    split_playlist_lines,
)


def _counts_as_history(spec: CompetitionSpec | None, m3u: Path) -> bool:
    """A past list worth reading: not superseded, no side list, and the
    competition's own, or with `spec` None any tournament list that is not a
    working/pre-sorting draft."""
    if is_superseded_playlist(m3u) or is_side_list(m3u.stem):
        return False
    if spec is not None:
        return competition_matches_file(spec, m3u)
    return is_competition_file(m3u.stem) and not is_working_collection_path(m3u)


def _history_lists(spec: CompetitionSpec | None) -> Iterator[Path]:
    """The past lists under the playlist folder that count as history."""
    root = playlist_dir()
    if root.exists():
        yield from (m3u for m3u in playlist_files(root) if _counts_as_history(spec, m3u))


def _list_songs(m3u: Path, resolve: Callable[[str], MusicEntry | None]) -> list[MusicEntry | None]:
    """The library entry of every track line of `m3u`, None for a line the
    library lacks; empty when the file can't be read."""
    try:
        lines = split_playlist_lines(read_playlist_text(m3u)[0])
    except PlaylistEncodingError as exc:
        warn_unreadable(m3u, exc)
        return []
    except Exception:
        return []
    tracks = (line.strip() for line in lines)
    return [resolve(t) for t in tracks if t and not t.startswith('#')]


def _plain_list_rounds(songs: list[MusicEntry | None],
                       sizes: list[int]) -> list[tuple[int, MusicEntry]]:
    """(round index, entry) for a plain combined list, sliced bottom-up by the
    schedule's round `sizes`; history longer than the schedule goes to the
    first round."""
    placed: list[tuple[int, MusicEntry]] = []
    idx = len(songs)
    for s in range(len(sizes) - 1, -1, -1):
        placed += [(s, e) for e in songs[max(0, idx - sizes[s]):idx] if e is not None]
        idx -= sizes[s]
        if idx <= 0:
            break
    if idx > 0:
        placed += [(0, e) for e in songs[:idx] if e is not None]
    return placed


class RoundHistoryMixin:
    """🏆 The round playlists of past competitions."""

    if TYPE_CHECKING:
        @property
        def entries(self) -> list[MusicEntry]: ...
        def _line_dance(self, line: str) -> str | None: ...
        def _match_keys(self, entry: MusicEntry) -> set[str]: ...
        def _refresh_stem_dance(self) -> None: ...

    def line_resolver(self) -> Callable[[str], MusicEntry | None]:
        """A function from one M3U line to the library entry it names, or None.

        Path-independent: a list written on another machine, or before the
        library moved, still resolves by filename stem, then by the
        dance-qualified title / song-title keys — the same namespacing as
        `_match_keys` / `_line_keys`. Build it once per batch of lists."""
        # key → first library entry carrying it.
        self._refresh_stem_dance()
        key_index: dict[str, MusicEntry] = {}
        for e in self.entries:
            for k in self._match_keys(e):
                key_index.setdefault(k, e)

        def _resolve(line: str) -> MusicEntry | None:
            # quotes dropped, a file: URL decoded: its %20s match no title
            line = str(playlist_line_path(line, None))
            sk = stem_key(line)
            if sk in key_index:
                return key_index[sk]
            d = self._line_dance(line)
            tk = title_key(line)
            if tk and dq(d, tk) in key_index:
                return key_index[dq(d, tk)]
            qk = song_title_key(line)
            if len(qk) >= 3 and dq(d, qk) in key_index:
                return key_index[dq(d, qk)]
            return None
        return _resolve

    def _round_history_files(
        self,
        spec: CompetitionSpec | None,
        schedule_heats: list[int],
        num_dances: int,
        round_files: list[dict[int, set[Path]]],
    ) -> tuple[list[list[MusicEntry]], dict[int, list[tuple[MusicEntry, Path]]], int]:
        """Read every matching past list into per-round and per-stage pools.

        The file-reading half of `past_competition_round_pools`: returns the
        round pools a plain combined list was sliced into, the pools of the
        round-tagged files keyed by their stage, and how many files matched.
        `round_files` is filled in alongside (see the caller)."""
        n_rounds = len(round_files)
        round_pools_raw: list[list[MusicEntry]] = [[] for _ in range(n_rounds)]
        stage_pools: dict[int, list[tuple[MusicEntry, Path]]] = defaultdict(list)
        n_files = 0
        sizes = [max(0, heats) * max(1, num_dances) for heats in schedule_heats]
        resolve = self.line_resolver()
        for m3u in _history_lists(spec):
            n_files += 1
            songs = _list_songs(m3u, resolve)
            resolved = [e for e in songs if e is not None]
            if not resolved:
                continue
            # Round-tagged: range-restricted to the stage(s) the file names.
            stages = round_stages_in_name(m3u.stem)
            for st in stages:
                stage_pools[st].extend((e, m3u) for e in resolved)
            for s, e in ([] if stages else _plain_list_rounds(songs, sizes)):
                round_pools_raw[s].append(e)
                round_files[s][id(e)].add(m3u)
        return round_pools_raw, stage_pools, n_files

    def _align_stages(
        self,
        stage_pools: dict[int, list[tuple[MusicEntry, Path]]],
        round_pools_raw: list[list[MusicEntry]],
        round_files: list[dict[int, set[Path]]],
    ) -> None:
        """Place the round-tagged stages into the schedule's rounds, from the
        final upward: the highest stage present feeds the final, the next the
        semi, and so on. Each stage feeds one round only ("do not count twice"):
        rounds earlier than the history reaches get none, and history deeper
        than the schedule joins the first round. `event_plan.event_round_history`
        aligns the same way."""
        n_rounds = len(round_files)
        present = sorted(stage_pools.keys(), reverse=True)   # final-most first
        for rank, st in enumerate(present):                  # rank 0 = final
            s = max(0, n_rounds - 1 - rank)
            for e, m3u in stage_pools[st]:
                round_pools_raw[s].append(e)
                round_files[s][id(e)].add(m3u)

    def past_competition_round_pools(
        self,
        spec: CompetitionSpec | None,
        schedule_heats: list[int],
        num_dances: int,
    ) -> tuple[list[MusicEntry], list[list[MusicEntry]], int, list[dict[int, list[str]]]]:
        """Per-round candidate pools for a competition, so a new round draws only
        from songs that history used in the SAME round ('final↔final, semi↔semi').

        `spec=None` matches EVERY past list (no class/style gate) — used by the
        per-slot 'find planned before' look-up, which only cares about dance + tier.

        Two historical layouts are handled:
          • round-tagged files (VR/ZR/2ZR/SEMI/ER in the filename) — every song in
            the file is added to that stage's pool (multi-stage files contribute to
            each stage they name; we do not section them, only range-restrict);
          • plain per-class files with no round marker — sliced bottom-up by the
            new schedule's heat counts (final = last `heats[-1]·dances` songs, etc.).

        Tagged stages are aligned to the schedule from the FINAL upward: the
        highest stage present feeds the final, the next the semi, and so on; when
        the schedule has more rounds than history, the earliest rounds get no
        tagged history (each stage counts once). With `spec=None`, only files that look like real
        tournament lists (`is_competition_file`) are read. Returns (all matched
        entries, per-round pools aligned to `schedule_heats`, number of matched
        files, per-round source labels `id(entry) → list-names that placed it there`).
        """
        n_rounds = max(1, len(schedule_heats))
        # Per-round source attribution: which lists put a song into THAT round (so
        # 'planned before' shows only the lists where it sat in the matched round,
        # not every list it appears anywhere in).
        round_files: list[dict[int, set[Path]]] = [defaultdict(set) for _ in range(n_rounds)]

        round_pools_raw, stage_pools, n_files = self._round_history_files(
            spec, schedule_heats, num_dances, round_files)
        self._align_stages(stage_pools, round_pools_raw, round_files)

        # De-duplicate each round pool by path (preserve order).
        round_pools: list[list[MusicEntry]] = []
        for pool in round_pools_raw:
            seen: set[str] = set()
            dedup: list[MusicEntry] = []
            for e in pool:
                p = str(e.path)
                if p not in seen:
                    seen.add(p)
                    dedup.append(e)
            round_pools.append(dedup)

        # Union across rounds = full matched set. The entries are shared library
        # objects: their `replay_sources` is left to the caller (round_sources).
        all_entries: list[MusicEntry] = []
        seen_all: set[str] = set()
        for pool in round_pools:
            for e in pool:
                p = str(e.path)
                if p not in seen_all:
                    seen_all.add(p)
                    all_entries.append(e)

        # Per-round source labels (id(e) → lists that placed it in THAT round), so a
        # caller can show the round-correct subset instead of the cross-round union.
        round_sources: list[dict[int, list[str]]] = [
            {
                eid: sorted(f"{p.parent.name} / {p.stem}" for p in files)
                for eid, files in dct.items()
            }
            for dct in round_files
        ]
        return all_entries, round_pools, n_files, round_sources
