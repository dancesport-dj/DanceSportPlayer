"""What a PlaylistTable asks of the window around it — the whole list.

The table used to reach for MainWindow's private members through
`self.window()` in 33 places, each behind its own hasattr. They are all here
now: the table talks to `table.host` only, and this is the one file that
knows MainWindow's member names.

Every question has the answer a table outside the main window gets — in a
dialog, or in a test's bare window: a window without the member means
"nothing to do", never an AttributeError.
"""
import logging
from pathlib import Path
from typing import Any

from gui.dialogs import app_mode_of
from planner.music.paths import resolve_file

log = logging.getLogger("dancesport.gui.playlist_table")


class TableHost:
    """The window of one table, seen from that table."""

    def __init__(self, table):
        self.table = table

    def _win(self):
        return self.table.window()

    def _call(self, name, *args, default=None, **kwargs) -> Any:
        fn = getattr(self._win(), name, None)
        return fn(*args, **kwargs) if fn is not None else default

    def _desk(self):
        """The desk the window sends this table's player commands to, or None
        outside the main window."""
        return self._call("_acting_desk")

    def _desk_call(self, name, *args, default=None) -> Any:
        fn = getattr(self._desk(), name, None)
        return fn(*args) if fn is not None else default

    def dialog_parent(self):
        """The window a dialog opened from the table centres on."""
        return self._win()

    # ── Settings ────────────────────────────────────────────────────────────
    def settings(self) -> dict:
        return getattr(self._win(), "_settings", None) or {}

    def has_tournaments(self) -> bool:
        """The window keeps a 🏆 Tournaments tree a saved list can be filed in."""
        return getattr(self._win(), "tourney_tree", None) is not None

    def player_only(self) -> bool:
        """⚙ app mode 'player': this install runs the music, never plans it."""
        return app_mode_of(self.settings()) == "player"

    def list_vals(self) -> dict | None:
        """This list's own play values (wishlist, party, tournament), or None
        where the window keeps none."""
        return self._desk_call("_list_vals", self.table)

    # ── The player ──────────────────────────────────────────────────────────
    def has_big_player(self) -> bool:
        return bool(getattr(self._desk(), "_big_player", None))

    def toggle_play(self):
        """⏯ on the player card: pause or resume the running title."""
        self._desk()._big_player.toggle_play()

    def is_player_running(self) -> bool:
        return bool(self._desk_call("_is_player_running"))

    def is_player_stopped(self) -> bool:
        """Fully stopped — a cued title, not a paused one."""
        return bool(self._desk_call("_is_player_stopped"))

    def title_cued(self) -> bool:
        """The desk's title is only loaded, not started: a list marks its first
        row that way."""
        return bool(getattr(self._desk(), "cued", False))

    def waiting_titles(self) -> list[tuple[int, Path]]:
        """(row, path) of each title of this table a desk waits to go on with:
        the pause before the next title, a 🏁 round-end stop."""
        waiting = [spot for desk in getattr(self._win(), "desks", ())
                   for spot in (desk._between.pending, desk._between.round_start)]
        return [(spot[1], spot[2]) for spot in waiting
                if spot is not None and spot[0] is self.table]

    def rerolled(self) -> None:
        """The edit just made was ↺ on a title, a dance or a round."""
        self._call("_mark_reroll_step")

    def titles_rerolled(self, asked: int, taken: int) -> None:
        """↺ traded the places of these two titles (Row.uid)."""
        self.rerolled()
        self._desk_call("_pause_keeps_the_slot", self.table, asked, taken)
        self._desk_call("_cue_keeps_the_slot", self.table, asked, taken)

    def cue_slot(self, row: int) -> None:
        """The title that waits for ⏯ was traded: `row` holds the one that
        starts now."""
        self._desk_call("_cue_slot", self.table, row)

    def preview_cb(self):
        """How a preview window opened from the table plays a title: the
        window's 🎧 pre-listen route, which falls back to the deck's player
        when no pre-listen output is chosen. None outside the main window."""
        return getattr(self._win(), "prehear", None)

    def prehear_row(self, row: int, path):
        """🎧 Pre-listen the title of `row`, or stop it if it is the one."""
        self._call("_prehear_list_row", self.table, row, Path(path))

    def prehearing(self, path) -> bool:
        """The 🎧 pre-listen plays this title right now."""
        cue = self._call("_cue_player")
        return cue is not None and cue.path == Path(path)

    def preview_seek_cb(self):
        """Ctrl+←/→ in such a window: the 🎧 pre-listen while it plays.
        None outside the main window."""
        return getattr(self._win(), "prehear_seek", None)

    def cue(self, path: str):
        """Load the title on the player card and leave it silent."""
        self._call("_on_player_drop", path)

    def clear_resume(self, path):
        """Forget the title's ↩ time marker."""
        self._call("_clear_resume", path)

    # ── Checks on single tracks ─────────────────────────────────────────────
    def can_check_tracks(self) -> bool:
        win = self._win()
        return hasattr(win, "track_issues") and hasattr(win, "entry_takt")

    def track_issues(self, entry, probe_silence: bool, in_final: bool) -> list[str]:
        return self._win().track_issues(entry, probe_silence=probe_silence,
                                         in_final=in_final)

    def probe_tracks(self, entries, done) -> None:
        """Run the ffmpeg probes the checks want for `entries` off the GUI
        thread, then call `done()` on it. At once without a window to probe."""
        probe = getattr(self._win(), "probe_tracks_later", None)
        if probe is None:
            done()
        else:
            probe(entries, done)

    def can_read_chroma_later(self) -> bool:
        """The window reads Chromaprints in the background, so a drop need
        not wait for them. False outside the main window: there it waits."""
        return bool(self._call("can_read_chroma_later", default=False))

    def read_chroma_later(self, paths, done) -> None:
        """Read the Chromaprint of `paths` off the GUI thread, then call
        `done()` on it. At once without a window to read them."""
        read = getattr(self._win(), "read_chroma_later", None)
        if read is None:
            done()
        else:
            read(paths, done)

    def entry_takt(self, entry):
        return self._win().entry_takt(entry)

    def check_track_speed(self, entry):
        self._call("_check_track_speed", entry)

    def rescan_entry_tags(self, entry):
        self._call("_rescan_entry_tags", entry)

    def edit_entry_tags(self, entries):
        self._call("_edit_entry_tags", entries)

    def show_lyrics(self, path):
        self._call("_show_lyrics", Path(path))

    # ── This table as a deck ────────────────────────────────────────────────
    def deck_name(self) -> str:
        win = self._win()
        return win.deck(self.table).name if hasattr(win, "deck") else ""

    def name_after_playlist(self, stem: str):
        """A wishlist that an .m3u filled is named after it."""
        win = self._win()
        if hasattr(win, "set_deck_name"):
            base = win.deck(self.table).default_name or "⭐  Wishlist"
            win.set_deck_name(self.table, f"{base}: {stem}")

    def reset_wishlist_name(self):
        self._call("_reset_wishlist_name", self.table)

    def set_deck_mode(self, mode: str):
        self._call("_set_deck_mode", self.table, mode)

    def ensure_deck_ready(self):
        """Wire a deck that was never generated: play callback, suggester."""
        self._call("_ensure_deck_ready", self.table)

    def warmup_table(self):
        """The Eintanzen panel's table, or None."""
        tables = getattr(self._win(), "_deckset", None)
        return tables.warmup_table if tables else None

    # ── The other lists ─────────────────────────────────────────────────────
    def planned_paths(self) -> set:
        """Every path the open playlist decks plan. Raises what the window's
        index raises; the caller decides what a failure costs."""
        if not hasattr(self._win(), "deck_dedup_index"):
            return set()
        planned, _ = self._win().deck_dedup_index()
        return planned

    def wishlist_paths(self):
        """The paths in the wishlists, or None where there are none to ask."""
        return self._call("current_wishlist_paths")

    def wish_expand_caption(self):
        """What the ↔ entry says for this wishlist; None where there is none."""
        return self._call("_wish_expand_caption", self.table)

    def expand_wishlist(self) -> None:
        self._call("_expand_wishlist", self.table)

    def can_clean_decks(self) -> bool:
        return hasattr(self._win(), "_clean_deck_against_others")

    def visible_deck_tables(self):
        return self._win().planned_source_tables()

    def clean_deck_against_others(self):
        self._call("_clean_deck_against_others", self.table)

    def clean_wishlist_against_playlists(self, **kwargs) -> int:
        return self._call("_clean_wishlist_against_playlists", self.table,
                          default=0, **kwargs)

    def count_in_playlists(self, entries) -> int:
        """How many of `entries` an open playlist deck already plans."""
        return self._call("_count_in_playlists", entries, default=0)

    # ── Playlists and the library ───────────────────────────────────────────
    def import_m3u_into(self):
        self._call("_import_m3u_into", self.table)

    def import_venue_pack(self):
        self._call("_import_venue_pack")

    def warmup_m3u_loader(self):
        return getattr(self._win(), "_load_warmup_from_m3u", None)

    def warmup_rows_loader(self):
        return getattr(self._win(), "_load_warmup_from_entries", None)

    def player_list_m3u_loader(self):
        return getattr(self._win(), "_load_player_list_from_m3u", None)

    def entry_for(self, path):
        """The window's entry for a dropped file, for a table not wired to a
        library yet — a wishlist while the scan still runs. None without one."""
        service = getattr(self._win(), "library", None)
        if service is None:
            return None
        lib = service.resolver()
        return lib.entry_for(path, service.cache) if lib is not None else None

    def resolve_file(self, path) -> Path:
        """The file behind a path written on another PC — re-rooted under the
        Reference path and the search folders (⚙ Settings), as 🧭 Fix paths
        does it. The path unchanged when nothing is found."""
        return resolve_file(path, self.settings()) or Path(path)

    def file_there(self, path) -> bool:
        """The title can play here: its file, the same path on another drive
        (the stick came back as G:), or 🧭's copy (see `resolve_file`).
        Looked at on disk now; the answer goes into the drive hub's
        `files_seen` too, so the row a press repaints shows what the press saw."""
        there = resolve_file(path, self.settings()) is not None
        seen = self._files_seen()
        if seen is not None:
            seen[str(path)] = there
        return there

    def file_seen_there(self, path) -> bool:
        """`file_there` as last seen, for a row fill: the 🔌 drive look's answer
        (at most one look old, and a change it sees repaints the row), else a
        look on disk once. A missing title would otherwise search every drive
        and search folder again on every refill, on the GUI thread."""
        seen = self._files_seen()
        known = seen.get(str(path)) if seen is not None else None
        return self.file_there(path) if known is None else known

    def _files_seen(self) -> dict[str, bool] | None:
        """The 🔌 drive look's memo; None for a table outside the window."""
        hub = getattr(self._win(), "drive_hub", None)
        return hub.files_seen if hub is not None else None

    def library_entries(self) -> list:
        """Every track the library knows; none while it has not been read."""
        service = getattr(self._win(), "library", None)
        lib = service.resolver() if service is not None else None
        return list(lib.entries) if lib is not None else []

    def import_m3u_loader(self):
        return getattr(self._win(), "_import_dropped_playlist", None)

    def import_m3u_multi_loader(self):
        return getattr(self._win(), "_import_m3u_multi", None)

    def show_library_filtered(self, dance: str, cls):
        self._call("show_library_filtered", dance=dance, cls=cls)

    def show_status(self, msg: str):
        """A short note in the main window's status bar, if there is one."""
        win = self._win()
        try:
            if win is not None and hasattr(win, "statusBar"):
                win.statusBar().showMessage(msg, 4000)
        except Exception as exc:
            log.debug("💬 Could not show a status message: %s", exc)
