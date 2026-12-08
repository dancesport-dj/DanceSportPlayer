"""🔗 Titles like a given one: by their sound features, by the playlists they
share, or for a file outside the library.

Mixin of MusicLibrary, split off planner/music/library.py, which keeps the
scan, the entries and their lookups.
"""
from pathlib import Path
from typing import TYPE_CHECKING

from planner.models import MusicEntry
from planner.music.analysis import tempo_prior
from planner.music.audio_cache import AudioCache
from planner.music.parsing import detect_bpm_tagged, detect_dance, get_tag_bpm, get_title_artist_tags
from planner.music.similarity import timbre_similarity
from planner.music.song_titles import title_for


class SimilarTracksMixin:
    """🔗 Titles that sound or are played like a given one."""

    if TYPE_CHECKING:
        @property
        def entries(self) -> list[MusicEntry]: ...
        def by_dance(self, dance: str) -> list[MusicEntry]: ...
        def _match_keys(self, entry: MusicEntry) -> set[str]: ...
        def _playlists_for(self, entry: MusicEntry, keys: set[str] | None = None) -> set[str]: ...

    def similar_tracks(
        self,
        entry: MusicEntry,
        n: int = 10,
        same_dance: bool = True,
        min_display: float = 0.0,
        method: str | None = None,
    ) -> list[tuple[float, MusicEntry]]:
        """Return up to n tracks most similar to `entry` by timbre.

        Requires that audio analysis has run (entry.features must be set).
        Ranking z-scores every feature dimension across the candidate pool first
        (`_pool_similarity`), then takes the cosine — this stops the loudness term
        (MFCC-0) from dominating, so the scores spread out and the order is
        perceptual rather than bunched at ~99.9 %. `min_display` (0..1) drops
        results scoring below it (e.g. 0.5 → only tracks at least as aligned as
        orthogonal). Returns (display 0..1, MusicEntry) best-first; Christmas
        songs and the query itself are excluded.
        """
        if not entry.features:
            return []

        def _pool(base) -> list[MusicEntry]:
            return [
                e for e in base
                if e is not entry and e.features is not None and not e.is_xmas
            ]

        want_same = bool(same_dance and entry.dance)
        cands = _pool(self.by_dance(entry.dance) if same_dance and entry.dance else self.entries)
        # Graceful degradation while a full analysis is still running: if no track of
        # the SAME dance is analyzed yet, fall back to whatever subset IS analyzed
        # (any dance) so the user still gets results instead of an empty list.
        if not cands and want_same:
            cands = _pool(self.entries)
        if not cands:
            return []
        sims = timbre_similarity(entry.features, cands, method)
        scored = [(sims[str(e.path)], e) for e in cands]
        scored.sort(key=lambda x: x[0], reverse=True)
        scored = [(d, e) for d, e in scored if d >= min_display]
        return scored[:n]

    def similar_by_playlists(
        self,
        entry: MusicEntry,
        n: int = 12,
        same_dance: bool = True,
    ) -> list[tuple[float, MusicEntry]]:
        """Return tracks that you tend to play *together* with `entry`.

        Behaviour-based: instead of timbre, this learns from your old M3U
        playlists. Two tracks score high when they keep showing up in the same
        playlists. Score is the Jaccard overlap of their playlist sets (0..1):
        shared playlists / total distinct playlists either appears in.
        Eintanzen/party playlists are excluded (same as for popularity).
        Tracks are matched to playlist entries by filename and by ID3 title/
        artist (not full path), so moved or renamed files still match. Returns
        (score, MusicEntry) sorted best-first.
        """
        # Each track's keys once: they are regex-heavy, and both the same-track
        # check and its playlists need them.
        my_keys = self._match_keys(entry)
        mine = self._playlists_for(entry, my_keys)
        if not mine:
            return []
        pool = self.by_dance(entry.dance) if (same_dance and entry.dance) else self.entries
        scored: list[tuple[float, MusicEntry]] = []
        for e in pool:
            if e is entry or e.is_xmas:
                continue
            keys = self._match_keys(e)
            if keys & my_keys:   # same track under any key → skip
                continue
            theirs = self._playlists_for(e, keys)
            if not theirs:
                continue
            inter = len(mine & theirs)
            if inter == 0:
                continue
            score = inter / len(mine | theirs)   # Jaccard 0..1
            scored.append((score, e))
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[:n]

    def similar_to_file(
        self,
        path: Path,
        cache: AudioCache,
        n: int = 12,
        same_dance: bool = True,
        min_display: float = 0.0,
    ) -> tuple[MusicEntry, list[tuple[float, MusicEntry]]]:
        """Analyze an arbitrary (possibly external) audio file and find similar library tracks.

        Returns (pseudo_entry_for_the_file, results). Requires librosa for the analysis;
        the file's features are cached so repeated drops are fast.
        """
        tag_title = get_title_artist_tags(path)[0]
        dance = detect_dance(path.stem)
        takt = detect_bpm_tagged(path.stem, tag_title, get_tag_bpm(path), dance)
        feat = cache.get(path)
        if feat is None:
            # raises if librosa/ffmpeg unavailable; seed the beat tracker with the
            # dance's expected tempo so syncopated grooves don't lock to a harmonic.
            feat = cache._analyze_file(path, tempo_prior(dance, takt))
            cache.put(path, feat)
            cache.save()
        entry = MusicEntry(
            path=path,
            title=title_for(path.stem, tag_title),
            dance=dance,
            bpm=takt,
        )
        entry.features = feat
        return entry, self.similar_tracks(
            entry, n=n, same_dance=same_dance, min_display=min_display)
