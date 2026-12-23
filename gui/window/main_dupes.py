"""♊ Duplicate checks: the same song twice in one evening, and what to do about it.

Split off gui/window/main_import.py as a MainWindow mixin. Covers the decks' own check,
the one run over dropped .m3u files and the resolve dialog's aftermath.
"""
import contextlib
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtWidgets import (
    QDialog,
)

from gui.analysis_workers import ChromaAnalyzer
from gui.common import (
    row_stripe,
)
from gui.dialogs import (  # auto-resolved
    DuplicateResolveDialog,
    SimilarTracksDialog,
)
from gui.drop_widgets import unreadable_playlist
from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from planner import i18n
from planner.models import ALLOW_REPEAT, MusicEntry
from planner.music import cache_writer
from planner.music.song_titles import song_title_keys
from planner.playlist.checks import build_dropped_dup_report, dup_clashes
from planner.playlist.m3u_import import playlist_text_paths
from planner.playlist.planned import is_planned, path_key
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES, PlaylistEncodingError, read_playlist_text
from shared import ask
from shared.audio.chromaprint import find_fpcalc, fingerprint_file
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.dupes")

# fpcalc running side by side for a drop's late check (read_chroma_later).
CHROMA_LATER_WORKERS = 2
# Titles a list's prefill hands to the record at a time (_prefill_chroma).
PREFILL_BATCH = 20


def _missing_chroma(cache, fpcalc: str, path: Path):
    """fpcalc over `path`, unless its Chromaprint is on record already (None
    then). Runs on a pool thread, so a list's prefill stats no file on the GUI
    thread."""
    if cache.get_chroma(path) is not None:
        return None
    return fingerprint_file(fpcalc, path)


def m3u_track_paths(m3u: Path) -> list[Path]:
    """The audio file paths referenced by an .m3u (non-comment lines), resolved
    relative to the playlist's own folder when they aren't absolute, quotes
    dropped and a file: URL read as its path. Empty when
    the file can't be read; PlaylistEncodingError when it can't be decoded."""
    try:
        text = read_playlist_text(m3u)[0]
    except OSError:
        return []
    return playlist_text_paths(text, Path(m3u).parent)


class DuplicateCheckMixin(MainWindowHost):
    """♊ Duplicate detection over the decks and over dropped lists."""

    def _exact_key(self, entry) -> str | None:
        """Identity for the SAME audio file: the content fingerprint (so re-encoded /
        renamed copies collapse), else the plain path. Two tracks with the same exact
        key are byte-identical music."""
        if entry is None:
            return None
        if entry.path and self.library.cache is not None:
            try:
                fp = self.library.cache.known_fingerprint(Path(entry.path))   # in-memory only
                if fp:
                    return f"fp:{fp}"
            except Exception as exc:
                log.debug("🔑 No cached fingerprint for %s: %s", entry.path, exc)
        return f"p:{path_key(entry.path)}" if entry.path else None

    def _chroma_words(self, path):
        """The stored Chromaprint words of a track, or None when it has none
        (the 🎼 pass was not run for it). From the recorded fingerprint only:
        no disk access per track."""
        cache = self.library.cache
        if cache is None or not path:
            return None
        try:
            got = cache.get_chroma(Path(path), touch_disk=False)
        except Exception as exc:
            log.debug("🎼 No Chromaprint for %s: %s", path, exc)
            return None
        return got.words if got is not None else None

    def _title_keys(self, entry) -> list[str]:
        """The candidate cleaned-title keys (track number / dance code / BPM stripped)
        used for ≈ Similar matching: the full title plus, for an 'Artist - Title' name,
        each side — so a match on ANY of them flags the pair (see _song_title_keys).
        Two tracks whose cleaned titles are within the Levenshtein threshold but whose
        exact keys differ are different recordings of one song — which content
        fingerprints can never match."""
        if entry is None:
            return []
        # Prefer the ID3 title tag: filenames in this library are frequently truncated
        # ('… (From Twilight) (.mp3', '… (Tg 32.mp3'), so a path-derived key misses real
        # duplicates the tag would catch. Fall back to the path, then the cleaned title.
        tag = (getattr(entry, "tag_title", "") or "").strip()
        src = tag or (str(entry.path) if entry.path else (entry.title or ""))
        if not src:
            return []
        try:
            return song_title_keys(src)
        except Exception:
            return []

    def deck_dedup_index(self, exclude=None):
        """(paths, fingerprints) of every track in the visible playlist DECKS (wishlists
        excluded). Used to keep a wishlist free of tracks already planned somewhere.
        `exclude` leaves one deck out — what the OTHER decks hold, for cleaning that
        one against them."""
        paths: set = set()
        fps: set = set()
        for t in self.planned_source_tables():
            if exclude is not None and t is exclude:
                continue
            entries = t.row_meta.entries()
            if getattr(t, "playlist", None):   # dynamic decks: also the model + backups
                try:
                    entries.extend(t.iter_planned_entries())
                except Exception as exc:
                    log.debug("📋 Could not read planned entries off a dynamic deck: %s", exc)
            for e in entries:
                if not getattr(e, "path", None):
                    continue
                paths.add(path_key(e.path))
                if self.library.cache is not None:
                    # Rebuilt on every edit: what is on record, not a stat per
                    # track. A title never fingerprinted still matches by path.
                    fp = self.library.cache.recorded_fingerprint(e.path)
                    if fp:
                        fps.add(fp)
        return paths, fps

    def fingerprints_for(self, entries, paths: set, fps: set):
        """The lookup `is_planned` needs to hold `entries` against the index
        (`paths`, `fps`): what is on record. A title that needs one and has none
        is read first, in a worker behind the please-wait bar: on a sleeping
        drive each read is a wait. None without a cache."""
        cache = self.library.cache
        if cache is None:
            return None
        unread = {Path(e.path) for e in entries
                  if fps and getattr(e, "path", None)
                  and (getattr(e, "dance", None) or "") not in ALLOW_REPEAT
                  and path_key(e.path) not in paths
                  and cache.recorded_fingerprint(e.path) is None}

        def read(_say) -> None:
            for path in unread:
                try:
                    cache.fingerprint(path)
                except Exception as exc:    # counts as no match, as in is_planned
                    log.debug("🔑 Fingerprinting failed for %s: %s", path, exc)
        if unread:
            self._run_behind_busy(
                i18n.t("🧹  Comparing titles with the other playlists…"), read)
        return cache.recorded_fingerprint

    def _clean_deck_against_others(self, table) -> int:
        """🧹 Empty every slot of `table` holding a track another OPEN playlist plans.

        The evening is one thing to the people in the hall: a title that ran in
        the last competition should not come round again in the next. Which
        playlists count is what is on screen — two decks in view means the other
        one, eight means the other seven, and a 📅 day plan's decks come along.

        Matched by path OR content fingerprint, so a renamed copy of the same
        recording counts. ALLOW_REPEAT dances (PD) are left alone — they are
        meant to come back. Only the deck the menu was opened on loses tracks;
        the others are read, never touched. Returns how many slots were emptied.
        """
        if table is None or getattr(table, "flat_mode", False):
            return 0
        others = [t for t in self.planned_source_tables()
                  if t is not table and t.row_meta.has_songs()]
        if not others:
            show_toast(self, "✅  No other open playlist to compare against")
            return 0
        paths, fps = self.deck_dedup_index(exclude=table)
        fingerprint = self.fingerprints_for(table.row_meta.entries(), paths, fps)
        rows = []
        for r, m in table.row_meta.numbered():
            e = m.entry
            if (getattr(e, "dance", None) or "") in ALLOW_REPEAT:
                continue
            if is_planned(getattr(e, "path", None), paths, fps, fingerprint):
                rows.append(r)
        here = self._deck_report_name(table)
        against = ", ".join(self._deck_report_name(t) for t in others)
        if not rows:
            show_toast(self, "✅  Nothing here is in another open playlist")
            return 0
        n = len(rows)
        if not table.confirm_delete(
                "Remove duplicates",
                (i18n.t("Remove %d title from %s?\nIt is already planned in: %s") if n == 1
                 else i18n.t("Remove %d titles from %s?\nThey are already planned in: %s"))
                % (n, here, against)):
            return 0
        if table.warmup:
            table.drop_running_order_rows(set(rows))   # a party list has no grid
        else:
            table.clear_slots_at(set(rows))
        log.info("🧹 Deck cleaned against the other open playlists\n"
                 "deck: %s\n"
                 "removed: %d\n"
                 "compared against: %s", here, n, against)
        show_toast(self, (
            i18n.t("🧹  Removed %d title already in another playlist") if n == 1
            else i18n.t("🧹  Removed %d titles already in another playlist")) % n)
        return n

    def _check_duplicates(self, on_cancel=None, table=None):
        """Scan the playlists (see _dup_check_tables) for duplicate songs → open the
        resolve dialog, which lists them in playlist order (🔁 doubled inside one
        list, 🔀 shared between two)
        with a Keep / Replace control per occurrence. Reports both 🟰 exact copies
        (identical audio) and ≈ similar songs (same title, a different recording)."""
        if self._library_still_loading():
            return
        if not self.library.lib:
            ask.inform(self, "Check duplicates",
                       "Load the music library first.")
            return
        open_dlg = getattr(self, "dup_dlg", None)
        if open_dlg is not None:
            # One at a time: its report owns `_dup_slots`, and a second one
            # would renumber them under the first one's ✅ Apply.
            open_dlg.raise_()
            open_dlg.activateWindow()
            return
        if table is None and self._offer_chroma_pass():
            return
        self._open_dup_dialog(on_cancel, table)

    def _offer_chroma_pass(self) -> bool:
        """Before the check: read the Chromaprint of the deck tracks that have
        none, so one recording under different files is found too. True when
        the pass was started (it opens the dialog when it ends); False when
        there is nothing to read, fpcalc is missing or the answer was No."""
        cache = getattr(self.library, "cache", None)
        fpcalc = find_fpcalc()
        if cache is None or not fpcalc:
            return False
        paths = []
        for table in self._dup_check_tables():
            paths += [Path(m.entry.path) for _r, m in table.row_meta.numbered()
                      if getattr(m.entry, "path", None)]
        paths = list(dict.fromkeys(p for p in paths if cache.get_chroma(p, touch_disk=False) is None))
        if not paths:
            return False
        if not ask.confirm(self, "Check duplicates",
                i18n.t("Also find the same recording under different file names?\n\n"
                       "That reads the sound of %s track(s), about 0.2 s each. "
                       "You can cancel anytime; results so far are kept.")
                % len(paths)):
            return False
        worker = ChromaAnalyzer(cache, paths, fpcalc, self)
        return self._run_library_pass(worker, "Reading Chromaprints…", "🎼",
                                      "Chromaprint", "tracks read",
                                      after=lambda _ok: self._open_dup_dialog())

    def can_read_chroma_later(self) -> bool:
        """A drop may leave the Chromaprints it lacks to `read_chroma_later`."""
        return getattr(self.library, "cache", None) is not None and find_fpcalc() is not None

    def read_chroma_later(self, paths, done) -> None:
        """Read the Chromaprint of `paths` off the GUI thread, store it there,
        then call `done()` there. Two fpcalc at a time, so a title playing
        keeps its share of the machine. A file another read is still on is
        not read twice: `done()` waits for that read instead."""
        def compare():
            # The comparison that follows reads them: wait for the writer.
            cache_writer.CACHE_WRITER.flush(2.0)
            done()
        pool = ThreadPoolExecutor(max_workers=CHROMA_LATER_WORKERS)
        self._read_chroma_on(pool, paths, compare)
        pool.shutdown(wait=False)

    def _prefill_chroma(self, table) -> None:
        """A list was loaded: read the Chromaprints its titles lack, one
        fpcalc at a time, so a later drop onto it compares recordings before
        it adds. Quiet, and nothing without a cache or fpcalc."""
        if not self.can_read_chroma_later():
            return
        paths = [e.path for e in table.row_meta.entries()
                 if e is not None and getattr(e, "path", None)]
        self._prefill_batch(paths)

    def _prefill_batch(self, paths: list) -> None:
        """Hand the next `PREFILL_BATCH` of `paths` to the prefill thread and
        the rest after it. Batch by batch, so a drop of a file the prefill
        has not reached yet reads it itself instead of waiting for the queue.
        After the quit's stop_prefill a batch still running ends the chain:
        its pool takes nothing more."""
        if not paths or self.library.prefill_stopped:
            return
        pool = self.library.chroma_prefill
        if pool is None:
            pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="chroma-prefill")
            self.library.chroma_prefill = pool
        rest = paths[PREFILL_BATCH:]
        self._read_chroma_on(pool, paths[:PREFILL_BATCH], lambda: self._prefill_batch(rest))

    def _prefill_shutdown(self) -> None:
        """Quit: the list prefill stops (LibraryService.stop_prefill)."""
        self.library.stop_prefill()

    def _read_chroma_on(self, pool: ThreadPoolExecutor, paths, done) -> None:
        """`read_chroma_later` on the threads of `pool`."""
        cache = self.library.cache
        fpcalc = find_fpcalc()
        reads = self.library.drop_chroma
        if cache is None or fpcalc is None:
            done()
            return
        wanted = list(dict.fromkeys(str(p) for p in paths))
        busy = set(wanted) & reads.running
        fresh = [p for p in wanted if p not in busy]
        if not fresh:
            reads.after(busy, done)
            return
        jobs = {p: [(None, pool.submit(_missing_chroma, cache, fpcalc, Path(p)))] for p in fresh}
        reads.watch(self, jobs, self._store_chroma, lambda: reads.after(busy, done))

    def _store_chroma(self, jobs: dict) -> None:
        """Put what the background fpcalc read on record. No wait for the
        writer here: a list's prefill has no reader waiting, and a drop's
        read waits for it itself (read_chroma_later)."""
        cache = self.library.cache
        if cache is None:
            return
        for path, todo in jobs.items():
            for _put, fut in todo:
                try:
                    got = fut.result()
                except Exception as exc:
                    log.warning("🎼 Chromaprint not read\n"
                                "file: %s\n"
                                "error: %s", Path(path).name, exc)
                    continue
                if got is not None:
                    cache.put_chroma(Path(path), got.words, got.duration)

    def _open_dup_dialog(self, on_cancel=None, table=None):
        if getattr(self, "dup_dlg", None) is not None:
            return
        if table is not None:
            # A drop brought duplicates into this one list: only its own, no tabs.
            report = self._deck_dup_report([table])
            if not report.get("within"):
                return          # nothing to resolve there: the files stay
            dlg = DuplicateResolveDialog(report, self, self._pick_dup_replacement,
                                         play_cb=self.prehear, seek_cb=self.prehear_seek,
                                         single_list=True)
        else:
            report = self._deck_dup_report()
            # Always open the dialog (even with no deck duplicates) so its second tab —
            # "drag loose files in to check them against each other" — stays reachable.
            dlg = DuplicateResolveDialog(report, self, self._pick_dup_replacement,
                                         drop_check_fn=self._check_dropped_duplicates,
                                         ref_clean_factory=self._make_reference_clean_worker,
                                         play_cb=self.prehear, seek_cb=self.prehear_seek)
        # show(), not exec(): on the tabs for dragged-in files it stays open beside
        # the decks (see _sync_modality), which can be worked on meanwhile —
        # `_apply_dup_resolutions` finds each copy where it sits by then.
        dlg.finished.connect(lambda result, d=dlg: self._on_dup_dialog_finished(d, result))
        dlg.on_cancel = on_cancel
        self.dup_dlg = dlg
        dlg.show()

    def _on_dup_dialog_finished(self, dlg, result: int):
        self.dup_dlg = None
        resolutions = dlg.resolutions
        on_cancel = getattr(dlg, "on_cancel", None)
        if on_cancel is not None and result != QDialog.DialogCode.Accepted:
            on_cancel()
        # A child of this window: without this, every check leaves one behind.
        # A compare still running was adopted when the dialog finished.
        dlg.deleteLater()
        if result == QDialog.DialogCode.Accepted and resolutions:
            self._apply_dup_resolutions(resolutions)

    def _deck_report_name(self, table) -> str:
        """Display name of a deck for the duplicate report (with its 🅰/🅱 letter)."""
        d = self.deck(table)
        return f"{d.letter} {d.title}" if d.letter else d.title

    def _dup_check_tables(self) -> list[PlaylistTable]:
        """The lists 🔁 Check duplicates compares: every deck that holds titles,
        on whichever tab or view it sits (five playlists don't fit on one
        screen), plus the wishlists and the Eintanzen panel that are shown and
        hold titles. A folded list still counts as shown."""
        tables = self._checkable_deck_tables()
        for t in [*self._deckset.wishlists, self._deckset.warmup_table]:
            box = self.deck(t).box
            if box is not None and box.isVisibleTo(self) and t.row_meta.has_songs():
                tables.append(t)
        return tables

    def _deck_dup_report(self, tables=None) -> dict:
        """Build the within/cross duplicate report (same shape as the dropped-files
        report) for the lists of _dup_check_tables, each one's songs in running
        order.

        Every record that came from a real deck carries a `slot` — its number in
        `self.dup_slots`, which is where the (table, row) it actually sits in is
        kept, with the entry it held then. The report used to carry the deck widget itself, through a planner
        function that only ever sorted and grouped the records: the dialog then
        had to key its dedup on `id(table)`, and a rule the planner owns could not
        be exercised without a live QTableWidget. Records from dropped files have
        no slot at all — nothing in them can be replaced."""
        self.dup_slots: list[tuple] = []
        files: list[tuple] = []
        for table in (tables or self._dup_check_tables()):
            recs: list[dict] = []
            for pos, (row, m) in enumerate(table.row_meta.numbered(), 1):
                e = m.entry
                self.dup_slots.append((table, row, e))
                recs.append({"idx": pos, "title": e.title or "?",
                             "path": str(e.path) if getattr(e, "path", None) else "",
                             "exact": self._exact_key(e), "tkeys": self._title_keys(e),
                             "dance": getattr(e, "dance", None) or None,
                             "chroma": self._chroma_words(getattr(e, "path", None)),
                             "entry": e, "slot": len(self.dup_slots) - 1})
            files.append((self._deck_report_name(table), recs))
        return build_dropped_dup_report(files)

    def _m3u_track_paths(self, m3u: Path) -> list[Path]:
        """`m3u_track_paths` for a drop: a file that can't be decoded reads as
        empty, and a toast says why."""
        try:
            return m3u_track_paths(m3u)
        except PlaylistEncodingError as exc:
            unreadable_playlist(self, m3u, exc)
            return []

    def _make_reference_clean_worker(self, ref_path, tournament_paths):
        """Build the threaded reference-base cleaner for the '🧹 Reference base' tab:
        compares the dropped reference .m3u against the tournament files and finds the
        hard (byte-identical) duplicates so they can be exported out. Paso Doble is
        excluded (handled inside the worker).

        The worker gets the reader that raises: a tournament list read as empty
        would make every reference track look unused."""
        from gui.workers import ReferenceCleanWorker
        return ReferenceCleanWorker(ref_path, tournament_paths,
                                    self.library.cache, m3u_track_paths)

    def _check_dropped_duplicates(self, paths: list, progress_cb=None) -> dict:
        """Tab 2 of Check duplicates: check the dragged-in .m3u playlists (raw audio is
        treated as a one-track list) for duplicate songs, the way the old TurnierCheck
        did — but tidier. Two views are returned:
          • within  — songs doubled INSIDE one playlist (a real listing error),
          • cross   — songs shared BETWEEN a pair of playlists.
        'Exact' = byte-identical file (content fingerprint, or same path); 'Similar' =
        same normalised title but a different file. Each track keeps its 1-based line
        number in its own playlist. Returns
        {'within': [...], 'cross': [...]}; calls progress_cb(done, total) while reading."""
        if not self.library.lib or self.library.cache is None:
            return {"within": [], "cross": []}
        # One (name, [rec]) per dropped file, in drop order.
        file_tracks: list[tuple] = []
        for p in paths:
            if p.suffix.lower() in PLAYLIST_SUFFIXES:
                file_tracks.append((Path(p).name, self._m3u_track_paths(p)))
            else:
                file_tracks.append((Path(p).name, [Path(p)]))
        total = sum(len(ts) for _, ts in file_tracks)
        done = 0
        files: list[tuple] = []
        for name, tracks in file_tracks:
            recs: list[dict] = []
            for i, t in enumerate(tracks, 1):
                entry = self._external_entry(t)
                title = (entry.title if entry and entry.title else t.stem)
                fp = None
                if entry is not None:
                    try:
                        fp = self.library.cache.known_fingerprint(Path(t))
                    except Exception:
                        fp = None
                exact = f"fp:{fp}" if fp else f"p:{str(t).lower()}"
                # Key off the ID3 title tag when we have it (filenames are often
                # truncated), else the path — same rule as the open-deck check.
                tkeys = self._title_keys(entry) if entry is not None else []
                if not tkeys:
                    try:
                        tkeys = song_title_keys(str(t))
                    except Exception:
                        tkeys = []
                recs.append({"idx": i, "title": title, "path": str(t),
                             "exact": exact, "tkeys": tkeys,
                             "dance": getattr(entry, "dance", None) or None,
                             "chroma": self._chroma_words(t)})
                done += 1
                if progress_cb and (done == 1 or done % 5 == 0 or done == total):
                    progress_cb(done, total)
            files.append((name, recs))
        return build_dropped_dup_report(files)

    def _dup_rec(self, entry) -> dict:
        """The match keys of one track, as the duplicate report records them."""
        return {"exact": self._exact_key(entry), "tkeys": self._title_keys(entry),
                "dance": getattr(entry, "dance", None) or None}

    def _pick_dup_replacement(self, entry) -> MusicEntry | None:
        """The picker 🔁 Check duplicates opens: it leaves out every track the next
        check would flag again — anything in the lists it covers, and the
        replacements already chosen in its dialog. Otherwise a replacement is the
        next duplicate, and the check plays ping-pong. The wishlists stay on
        offer: they are where a replacement comes from (its ⭐ option)."""
        taken = [m.entry for t in self._dup_check_tables() if t not in self._deckset.wishlists
                 for _r, m in t.row_meta.numbered()]
        dlg = getattr(self, "dup_dlg", None)
        if dlg is not None:
            taken += dlg.pending_replacements()
        return self._pick_replacement(entry, avoid=[self._dup_rec(e) for e in taken])

    def _pick_replacement(self, entry, avoid=None) -> MusicEntry | None:
        """Open the Similar-Tracks picker for `entry`; return the chosen track or None.
        `avoid` (duplicate-report records) hides the tracks that clash with them."""
        lib = self.library.lib
        if lib is None:
            return None
        results = lib.similar_tracks(entry, n=100, same_dance=True, min_display=0.5)
        if not results:
            ask.inform(
                self, "Replace duplicate",
                "No similar tracks found — the song may not be audio-analyzed yet.")
            return None
        hide = None
        if avoid:
            def hide_clashes(res):
                clash = dup_clashes([self._dup_rec(e) for _s, e in res], avoid)
                return [r for i, r in enumerate(res) if i not in clash]
            hide = hide_clashes
            results = hide(results)
            if not results:
                ask.inform(
                    self, "Replace duplicate",
                    "Every similar track is already in an open playlist.")
                return None
        holder = {"entry": None}
        dlg = SimilarTracksDialog(
            entry, results, self, play_cb=self.prehear, lib=lib,
            cache=self.library.cache, seek_cb=self.prehear_seek,
            wishlist_paths=self.current_wishlist_paths(), hide_fn=hide,
            pick_cb=lambda e: holder.__setitem__("entry", e))
        dlg.setModal(True)
        dlg.exec()
        dlg.deleteLater()
        return holder["entry"]

    def _apply_dup_resolutions(self, resolutions: list):
        """Apply (slot, new_entry) swaps from the resolve dialog — the dialog names
        the copies it wants changed, this side knows where they sit (see
        _deck_dup_report). A new_entry of None takes the copy out."""
        changed = set()
        removals: dict = {}          # table → rows to take out
        taken = []                   # replacements placed outside the wishlists
        n = 0
        gone = 0
        for slot, new_entry in resolutions:
            table, row = self._dup_slot_now(slot)
            if table is None:
                gone += 1
                continue
            if new_entry is None:
                removals.setdefault(table, set()).add(row)
            elif self._replace_occurrence(table, row, new_entry):
                changed.add(table)
                n += 1
                if table not in self._deckset.wishlists:
                    taken.append(new_entry)
        for table in changed:
            table.notify_changed()   # persists + feeds the undo timeline
        # After the swaps: taking a wishlist row out renumbers the rows below it.
        removed = sum(len(rows) for table, rows in removals.items()
                      if self._remove_occurrences(table, rows))
        self._take_out_of_wishlists(taken)
        if n:
            msg = (i18n.t("🔁  Replaced %d duplicate") if n == 1
                   else i18n.t("🔁  Replaced %d duplicates")) % n
            self.statusBar().showMessage(msg)
            show_toast(self, msg)
        if removed:
            msg = (i18n.t("🗑  Removed %d duplicate") if removed == 1
                   else i18n.t("🗑  Removed %d duplicates")) % removed
            self.statusBar().showMessage(msg)
            show_toast(self, msg)
        if gone:
            msg = (i18n.t("⚠  %d duplicate was no longer in its playlist — left as it is")
                   if gone == 1 else
                   i18n.t("⚠  %d duplicates were no longer in their playlist — left as they are")
                   ) % gone
            self.statusBar().showMessage(msg, 8000)
            show_toast(self, msg, error=True)

    def _take_out_of_wishlists(self, entries: list):
        """A replacement taken from a wishlist MOVES out of it, as a title dragged
        from there into a deck does — left in, the next check flags it
        wishlist↔deck. Matched by path or audio (a copy dropped from elsewhere)."""
        paths, fps = set(), set()
        for e in entries:
            if not getattr(e, "path", None):
                continue
            paths.add(path_key(e.path))
            if self.library.cache is not None:
                try:
                    fp = self.library.cache.fingerprint(Path(e.path))
                    if fp:
                        fps.add(fp)
                except Exception as exc:
                    log.debug("🔁 Could not fingerprint a replacement: %s", exc)
        if not paths:
            return
        fingerprint = self.library.cache.fingerprint if self.library.cache is not None else None
        for wishlist in self._deckset.wishlists:
            rows = [r for r, m in wishlist.row_meta.numbered()
                    if is_planned(getattr(m.entry, "path", None), paths, fps, fingerprint)]
            if rows:
                wishlist.remove_rows(rows)

    def _dup_slot_now(self, slot: int) -> tuple:
        """(table, row) where the copy the report named as `slot` sits NOW, or
        (None, -1) when it is gone. The dialog does not block the decks, so a
        title may have moved since the check, or been swapped for another."""
        table, row, entry = self.dup_slots[slot]
        if not shiboken6.isValid(table):
            return None, -1
        meta = table.row_meta
        if 0 <= row < len(meta) and meta[row] is not None and meta[row].entry is entry:
            return table, row
        rows = [r for r, m in meta.numbered() if m.entry is entry]
        return (table, rows[0]) if len(rows) == 1 else (None, -1)

    @staticmethod
    def _remove_occurrences(table: PlaylistTable, rows: set) -> bool:
        """Take the copies at `rows` out the way Del does in that list: a wishlist
        drops the rows, the Eintanzen panel re-cuts its order, a deck empties the
        heat slots."""
        if table.flat_mode:
            return table.remove_rows(rows)
        if table.warmup:
            return table.drop_running_order_rows(rows)
        return table.clear_slots_at(rows)

    def _replace_occurrence(self, table: PlaylistTable, row: int, new_entry) -> bool:
        """Swap the song at one grid slot for `new_entry`, in both the model and the
        rendered row. Replace keeps the grid shape, so row indices stay valid.
        A playing title keeps playing, as on a ↺ or a drop-replace: the cursor
        stays on the slot so the evening runs on from it."""
        if not (0 <= row < len(table.row_meta)):
            return False
        meta = table.row_meta[row]
        if not meta or meta.entry is None:
            return False
        rn = meta.round_name
        h, d = meta.h_idx, meta.d_idx
        # Keep the underlying model in sync so the change survives serialization.
        playlist = getattr(table, "playlist", None)
        if meta.backup:
            lst = table.dynamic_backups.get((rn, h, d))
            bn = meta.backup_n - 1
            if lst is not None and 0 <= bn < len(lst):
                lst[bn] = new_entry
        elif isinstance(playlist, dict) and rn in playlist:
            with contextlib.suppress(IndexError, KeyError, TypeError):
                playlist[rn][h][d] = new_entry
        table._hand_on_round(meta, new_entry)
        meta.entry = new_entry
        if meta.theme or meta.warmup:
            # A flat list has no heats; its stripes count songs (_restripe_song_rows).
            h = next(i for i, (r, _m) in enumerate(table.row_meta.numbered()) if r == row)
        bg = row_stripe(h)
        table.fill_song_row(row, meta, bg)
        if row == table.current_play_row:
            table.sync_play_glyph()
        return True
