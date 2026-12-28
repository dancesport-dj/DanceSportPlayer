"""📥 Restoring a saved state: an autosave env back into the decks.

Split off gui/window/main_persist.py as a MainWindow mixin — the reading half of the
serialize/restore pair, one deck kind at a time (grid, favorites, running order,
theme list).
"""
import contextlib
import logging
from collections import Counter
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from typing import TYPE_CHECKING

from gui.decks.deck_snapshot import grid_columns
from gui.dialogs import (  # auto-resolved
    keep_autosave_copy,
    load_autosave,
    localized_deck_name,
    localized_wishlist_name,
)
from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from gui.table.table_load import DeckCarry, HeatGrid
from gui.window.session_env import (
    ALL_DECK_KEYS,
    WISH_KEYS,
    SessionEnv,
)
from planner import i18n
from planner.generate.suggester import PlaylistSuggester
from planner.models import MusicEntry, RoundConfig, RoundTier, Strategy
from planner.music.paths import is_foreign_network, resolve_file
from planner.playlist.playlist_text import PLAYLIST_SUFFIXES

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.restore")


def _lost_tracks_message(lost) -> str:
    """How many saved tracks did not come back. The drive is named only when
    every one of them sits on a drive that is not there: deleted files and
    another PC's paths are lost for reasons of their own. A damaged file can
    hold a number where a path was: it counts, but names no drive. So does a
    path on a foreign share, whose host is not asked."""
    message = i18n.t("⚠  %d saved track(s) not found.") % sum(lost.values())
    anchors = {"" if is_foreign_network(p) else Path(p).anchor
               for p in lost if isinstance(p, str)}
    if anchors and all(a and not Path(a).exists() for a in anchors):
        message += " " + i18n.t("Is the music drive plugged in?")
    return message


def _as_resolved(saved: Counter, memo: dict) -> Counter:
    """The saved tracks under the paths the restore found them at: a library
    that moved brings a track back under a new path, which is no lost track."""
    out: Counter = Counter()
    for path, count in saved.items():
        entry = memo.get(path) if isinstance(path, str) else None
        out[str(entry.path) if entry is not None else path] += count
    return out


def _saved_m3u_path(value) -> Path | None:
    """A list's own playlist file from the autosave, or None. It is where
    "save to its file" writes, so a hand-edited or foreign autosave must not
    aim it at another kind of file or at someone else's share."""
    if not isinstance(value, str) or is_foreign_network(value):
        return None
    path = Path(value)
    return path if path.suffix.lower() in PLAYLIST_SUFFIXES else None


class RestoreMixin(MainWindowHost):
    """📥 Putting a saved environment back into the decks."""

    def _restore_env(self, data: dict, *, deck_modes: bool = False,
                     wish_default: bool = False) -> list[str]:
        """Put one saved env back on the desk: sixteen decks, the 📅 tab title,
        four wishlists, the Eintanzen panel, every custom title, the deck view
        and the wishlist view.

        Both readers of an env run this — the startup restore and every
        undo/redo — and they used to be two copies of it that had already
        drifted apart. They really differ only in what a MISSING piece of the
        env means. At startup the file is all there is, so an env that says
        nothing about the wishlist view leaves the view alone, and the
        🔒/🔓/✋ toggle of a deck that came back empty is replayed by hand
        (`deck_modes`). An undo step is the whole truth about one moment, so a
        missing wishlist view there means "one wishlist" (`wish_default`), not
        "keep whatever is on screen".

        Returns the names of the parts that could not come back."""
        # The Eintanzen panel and the wishlists name a deck's titles again, and
        # a title outside the library is rebuilt from its file on every resolve.
        # A caller that set a memo of its own keeps it, to read afterwards.
        if self.library.restore_memo is not None:
            return self._restore_env_body(data, deck_modes, wish_default)
        self.library.restore_memo = {}
        try:
            return self._restore_env_body(data, deck_modes, wish_default)
        finally:
            self.library.restore_memo = None

    def _restore_env_body(self, data: dict, deck_modes: bool,
                          wish_default: bool) -> list[str]:
        """Each part of the env comes back on its own: a damaged part is
        logged and named in the result, and the parts after it still come
        back. One bad round used to cost every wishlist, name and view."""
        skipped = []

        def part(name, restore, *args):
            try:
                restore(*args)
            except Exception:
                log.exception("📥 Saved part not restored: %s", name)
                skipped.append(name)

        all_decks = self._deckset.decks + self._deckset.day_decks
        for key, table in zip(ALL_DECK_KEYS, all_decks, strict=True):
            if data.get(key):
                part(key, self._restore_into_deck, table, data[key])
        if deck_modes:
            part("deck_modes", self._restore_deck_modes, data.get("deck_modes") or {})
            part("list_play", self._restore_list_play, data.get("list_play") or {},
                 data.get("deck_advance") or {})
        part("tab titles", self._restore_tab_titles, data)
        for key, tbl in zip(WISH_KEYS, self._deckset.wishlists, strict=True):
            part(key, self._restore_wishlist, tbl, data.get(key) or [])
        part("warmup", self._restore_warmup_state, data.get("warmup"))

        self._restore_names(data.get("names") or {}, part)
        self._restore_m3u_paths(data.get("m3u_paths") or {})

        part("deck_count", self._restore_deck_view, data)
        part("wish_state", self._restore_wish_view, data, wish_default)
        self.set_active_table(self._deckset.tableA)
        return skipped

    def _restore_names(self, names: dict, part) -> None:
        """Every custom deck and wishlist title, each as its own `part`."""
        all_decks = self._deckset.decks + self._deckset.day_decks
        for n, (key, table) in enumerate(zip(ALL_DECK_KEYS, all_decks, strict=True), start=1):
            if names.get(key):
                localize = localized_deck_name if table in self._deckset.decks else None
                part(f"names.{key}", self._restore_name, table, n, names[key], localize)
        for n, (key, table) in enumerate(zip(WISH_KEYS, self._deckset.wishlists,
                                             strict=True), start=1):
            if names.get(key):
                part(f"names.{key}", self._restore_name, table, n, names[key],
                     localized_wishlist_name)

    def _restore_m3u_paths(self, files: dict) -> None:
        """The playlist file each list was loaded from or saved to."""
        tables = self._deckset.decks + self._deckset.day_decks + self._deckset.wishlists
        for key, table in zip(ALL_DECK_KEYS + WISH_KEYS, tables, strict=True):
            table.m3u_path = _saved_m3u_path(files.get(key))

    def _restore_tab_titles(self, data: dict):
        self._set_day_tab_title(data.get("day_tab") or "")
        groups = data.get("group_tabs") or ["", ""]
        for second, title in enumerate(groups[:2]):
            self._set_group_tab_title(bool(second), title if isinstance(title, str) else "")
        self.day_tab_keep = bool(data.get("day_tab_keep"))

    def _restore_wishlist(self, table: PlaylistTable, paths: list):
        ents = [e for e in (self._resolve_entry(p) for p in paths) if e]
        if ents:
            table.load_wishlist(ents, play_cb=self._play_on_desk,
                                suggester=PlaylistSuggester(self.library.lib))

    def _restore_name(self, table: PlaylistTable, n: int, name: str, localize):
        self.set_deck_name(table, localize(n, name) if localize else name)

    def _restore_deck_view(self, data: dict):
        self._deckset.deck_count = self._env_deck_count(data)
        self._apply_deck_view()

    def _restore_wish_view(self, data: dict, wish_default: bool):
        grid = bool(data.get("wish_grid"))
        if "wish_state" in data:
            self._set_wish_state(int(data.get("wish_state") or 0), grid=grid)
        elif data.get("dual_wish") or data.get("wishlist2"):
            # Legacy snapshot: the boolean flag, or a 2nd wishlist's tracks.
            self._set_wish_state(2, grid=grid)
        elif wish_default:
            self._set_wish_state(1, grid=grid)

    @staticmethod
    def _env_deck_count(data: dict) -> int:
        """How many decks the view showed. Trust a valid saved count; only INFER
        it from content for legacy files that lack one — decks E–H can still hold
        tracks after the view was cycled back down to 4, so content alone must
        not force the count up."""
        count = data.get("deck_count")
        if count in (0, 1, 2, 4, 8):
            return count
        count = 2 if (data.get("dual") or data.get("deck_b")
                      or data.get("wishlist")) else 1
        if data.get("deck_c") or data.get("deck_d"):
            count = 4
        if any(data.get(k) for k in ("deck_e", "deck_f", "deck_g", "deck_h")):
            count = 8
        return count

    @contextlib.contextmanager
    def _cues_held(self):
        """Lists rebuilt inside the block put no title on an empty player until
        the block is through: then every playing title has its row again, and
        the title cued is marked on rows that stay."""
        self._deckset.landed = landed = []
        try:
            yield
        finally:
            self._deckset.landed = None
        for table in landed:
            self._cue_landed(table)

    def _cue_landed(self, table):
        """▶ A list landed: its first title goes on an empty player."""
        if self._deckset.landed is not None:
            self._deckset.landed.append(table)
        else:
            self._acting_desk()._cue_first_track(table)

    def _apply_env(self, data: dict):
        """Put an undo step back (`_rebuild_from`); an empty player gets its
        title afterwards."""
        with self._cues_held():
            return self._rebuild_from(data)

    def _rebuild_from(self, data: dict):
        """Restore a full snapshot built by _build_env: wipe every deck + wishlist,
        then rebuild from the snapshot. Guarded so the rebuild's edit hooks don't
        feed back into the undo timeline.

        An undo mid-heat must not stop the floor: the title playing from a deck
        keeps running through the wipe, and the marker goes back onto it."""
        # An edit's write still waiting goes first: run after the restore, it
        # would put the state from before the restore back on disk.
        self._flush_autosave()
        self._acting_desk()._find_waiting_rows()
        decks = self._deckset.decks + self._deckset.day_decks
        party = self._deckset.warmup_table
        held = next((t for t in [*decks, *self._deckset.wishlists, party]
                     if t.current_play_row >= 0), None)
        if held is not None:
            near = held.current_play_row
            entry = held.row_meta.entry_at(near)
            if entry is None:   # a cursor left on a header or an emptied slot
                held = None
            else:
                path = entry.path
        focused = self.focused_table
        names = {id(wl): self.deck(wl).name for wl in self._deckset.wishlists}
        placed = self._rows_now()
        self.restoring = True
        try:
            self.library.restore_memo = self._entries_of_step(data)
            for table in decks:
                self._blank_deck(table, keep_playing=True)
            for wl in self._deckset.wishlists:
                # Off the marker first, as _blank_deck(keep_playing=True) does:
                # an emptied list still marked reads as its title dropped.
                wl.current_play_row = -1
                wl.load_wishlist([], play_cb=self._play_on_desk, suggester=None)
            party.current_play_row = -1
            skipped = self._restore_env(data, wish_default=True)
            # The blank above dropped every deck to 🔒 static; a deck that
            # holds nothing carries its 🔓/✋ only in the snapshot's list.
            self._restore_deck_modes(data.get("deck_modes") or {})
            failed = ", ".join(skipped) or None
        except Exception as exc:
            failed = exc
        finally:
            self.restoring = False
            self.library.restore_memo = None
        applied = failed is None
        if not applied:
            # The next edit autosaves the half-wiped desk over the file, so the
            # file as it is now goes aside first, as at a startup restore.
            kept = keep_autosave_copy()
            msg = i18n.t("Could not apply snapshot: %s") % failed
            if kept:
                msg += " " + i18n.t("The saved session is kept as %s.") % kept.name
            self.statusBar().showMessage(msg)
        desk = self._acting_desk()
        traded = self._wishlists_traded_back(placed, names)
        if traded is not None:
            a, b = traded
            desk._between.follow_swap(a, b)
            placed[id(a)], placed[id(b)] = placed[id(b)], placed[id(a)]
            held = b if held is a else a if held is b else held
        # The rows are new, the titles are not: whatever waits knows its place
        # by their ids. The step's own rows also know a title deleted since.
        placed |= self.undo_timeline.rows_of(data)
        for table in self._deckset.all_tables:
            table.adopt_row_ids(placed[id(table)])
            desk._stop_if_undone_from(table)
        if held is not None and not self._recued(held, path, near):
            self._readopt_playing(held, path, near)
        desk._card_follows_undo()
        if traded is not None:
            desk._trade_play_values(*traded)
        self._refocus(focused)
        self._update_wish_counts()
        # A snapshot that did not come back must not replace the file: the
        # desk is half-wiped, and the file is the one honest copy left.
        if applied:
            # The step does not touch the play values, so the file keeps today's.
            self._write_autosave({**data, "list_play": self._list_play_state()})
        return applied

    def _wishlists_traded_back(self, placed: dict, names: dict) -> tuple | None:
        """The two wishlists that hold each other's titles of `placed` and
        names of `names` now: the step undid or redid their swap
        (`_swap_wishlists`). None otherwise. The names tell it from a drag of
        every title into an empty list."""
        def paths(placements) -> list:
            return [path for _uid, _entry, path, _slot in placements]

        for a, b in combinations(self._deckset.wishlists, 2):
            had_a, had_b = paths(placed[id(a)]), paths(placed[id(b)])
            if ((self.deck(a).name, self.deck(b).name) == (names[id(b)], names[id(a)])
                    and names[id(a)] != names[id(b)]
                    and paths(a.row_meta.placements()) == had_b
                    and paths(b.row_meta.placements()) == had_a):
                return a, b
        return None

    def _entries_of_step(self, data: dict) -> dict[str, MusicEntry | None]:
        """Every title of an undo step by its path. Unlike a restore at the
        start it drops none whose file is not there now: its stick was pulled
        a moment ago, and the row says so."""
        shown = {str(e.path): e for t in self._deckset.all_tables
                 for e in t.row_meta.entries() if e is not None}
        lib, cache = self.library.resolver(), self.library.cache
        found = {}
        for path in SessionEnv(data).all_paths():
            found[path] = (self._resolve_entry(path) or shown.get(path)
                           or (lib.entry_for(path, cache) if lib is not None else None))
        return found

    def _refocus(self, table):
        """Give the focus back to the list worked on before `_apply_env`: the
        restore makes deck A active, while Ctrl+S and Clear follow
        focused_table, so both must name the same list again. A list the
        snapshot no longer has hands the focus to deck A."""
        lists = self._deckset.decks + self._deckset.day_decks + self._deckset.wishlists
        if not any(t is table for t in lists):
            table = self._deckset.tableA
        self._on_table_focused(table)

    def _recued(self, table, path, near: int) -> bool:
        """A title that only waits for ⏯ gives way to the one an undo or redo
        put in its slot: over a ↺, or because the title itself is gone."""
        desk = self._acting_desk()
        held = table.row_meta.entry_at(near)
        if not desk.cued or (held is not None and str(held.path) == str(path)):
            return False
        stays = any(str(e.path) == str(path) for e in table.row_meta.entries() if e is not None)
        return ((self.undo_timeline.over_reroll or not stays)
                and desk._cue_in_its_stead(table, near))

    def _readopt_playing(self, table, path, near: int):
        """Put the marker back on the title still playing after `_apply_env`
        rebuilt its deck: the copy of it nearest its old row. A title the
        snapshot no longer has in that deck stops, as on any other reload.

        After a ↺ on the playing row the title that sounds is not the one the
        row held; the undo of it puts the sounding one back."""
        def rows_of(title) -> list[int]:
            return [r for r, m in table.row_meta.numbered()
                    if m.entry is not None and str(m.entry.path) == str(title)]

        rows = rows_of(path) or rows_of(self._acting_desk()._playback.path)
        if not rows:
            self._play_on_desk(None)
            return
        table.current_play_row = min(rows, key=lambda r: abs(r - near))
        table.sync_play_glyph()
        table.update_play_row_hl()

    def _resolve_entry(self, path: str) -> MusicEntry | None:
        """Find a saved path in the library, else rebuild it as an external entry,
        else None (file gone). Asked twice within one restore, it answers once."""
        lib = self.library.resolver()
        if lib is None:
            return None
        memo = self.library.restore_memo
        if memo is not None and path in memo:
            return memo[path]
        entry = lib.entry_for(path, self.library.cache, require_file=True)
        if entry is None:
            # Written on another PC, or the stick came back under another
            # letter: the copy under the Reference path / search folders.
            hit = resolve_file(path, self._settings)
            if hit is not None and str(hit) != str(path):
                entry = lib.entry_for(hit, self.library.cache, require_file=True)
        if memo is not None:
            memo[path] = entry
        return entry

    def _restore_playlist(self):
        """Reload the autosaved decks + wishlist from the last session, if any."""
        # A new session starts with a clean slate: nothing counts as already
        # played, even though the decks themselves are restored.
        for t in self._deckset.all_tables:
            t.reset_played_marks()
        data = load_autosave()
        if not data or self.library.resolver() is None:
            return
        # Guard the whole restore: each table.load() fires the change-callback
        # autosave, which would otherwise re-save the file with the still-default
        # deck names (applied only at the end) and clobber the real titles.
        self.restoring = True
        failed = None
        lost = {}
        unreadable = False
        try:
            if data.get("version") == 1:
                # Legacy single-playlist file → restore into deck A.
                self._restore_into_deck(self._deckset.tableA, data)
                # Front the primary deck's context again (a deck B restore
                # leaves the globals stale) — _restore_env does this itself.
                self.set_active_table(self._deckset.tableA)
            else:
                self.library.restore_memo = {}
                skipped = self._restore_env(data, deck_modes=True)
                if skipped:
                    failed = ", ".join(skipped)
            # Whatever did not come back would be gone from the file with the
            # first edit, so the file as it was is kept aside first. Inside
            # the guard: a damaged file must not crash the start a second time.
            now = self._build_env()
            unreadable = now is None   # _build_env already said why
            if not unreadable:
                saved = _as_resolved(SessionEnv(data).all_paths(),
                                     self.library.restore_memo or {})
                lost = saved - SessionEnv(now).all_paths()
        except Exception as exc:
            failed = exc
        finally:
            self.restoring = False
            self.library.restore_memo = None
        if unreadable:
            return
        if failed is not None or lost:
            kept = keep_autosave_copy()
            why = (i18n.t("Could not restore saved playlist: %s") % failed if failed is not None
                   else _lost_tracks_message(lost))
            self.statusBar().showMessage(
                why + (" " + i18n.t("The saved session is kept as %s.") % kept.name if kept else ""))

    def _restore_into_deck(self, table: PlaylistTable, data: dict):
        """Restore one serialized grid into a specific deck; what it restores
        lands in that deck's own context."""
        if self.deck(table).ctx is None:
            # The restore sets what the file holds; the rest starts as the
            # focused deck has it, as the combos did when restores swapped them.
            self.deck(table).ctx = replace(self.focused_ctx())
        prev = self._deckset.table
        self._deckset.table = table
        try:
            if data.get("player_list"):
                self._restore_player_list(data)
            elif data.get("mode") == "Theme":
                self._restore_theme(data)
            else:
                self._restore_favorites(data)
                # A draw saved while the install still planned: it renders as a
                # grid, where a title can only move within its own dance. Here it
                # is the running order — same songs, same order, free to drag.
                if table.plays_flat():
                    table.become_player_list()
            self._refresh_mode_btn(table)
        finally:
            self._deckset.table = prev

    def _backups_from_grid(self, rounds_data: list, n_dances: int) -> dict:
        """The stacked spare titles of a saved grid: {(round, heat, dance): entries}."""
        backups: dict[tuple[str, int, int], list[MusicEntry]] = {}
        # Backups sit under a grid column, so a gapped old grid moves them up too.
        columns = grid_columns(rounds_data, n_dances)
        for r in rounds_data:
            for key, paths in (r.get("backups") or {}).items():
                try:
                    h, d = (int(x) for x in str(key).split("/"))
                except ValueError:
                    continue
                d = columns.get(d, d)
                for p in paths:
                    ent = self._resolve_entry(p)
                    if ent is not None:
                        backups.setdefault((r["name"], h, d), []).append(ent)
        return backups

    def _restore_favorites(self, data: dict):
        dances = data.get("dances") or []
        rounds_data = data.get("rounds") or []
        if not dances or not rounds_data:
            return
        dance_class = data.get("dance_class", "S")
        style = data.get("style", "Latin")
        use_timbre = bool(data.get("use_timbre", True))
        n_dances = len(dances)

        rounds = [RoundConfig(name=r["name"], heats=int(r.get("heats", 1)),
                              tier=RoundTier.of(r.get("tier")),
                              prefer_fresh=bool(r.get("prefer_fresh", False)),
                              strategy=Strategy.of(r.get("strategy", "")))
                  for r in rounds_data]

        playlist = self._playlist_from_grid(rounds_data, n_dances)

        # Dynamic-mode state + stacked final-round backups.
        dynamic = bool(data.get("dynamic"))
        capacity = data.get("dynamic_capacity") or []
        backups = self._backups_from_grid(rounds_data, n_dances)

        round_skip_dances: dict[str, set] = {}
        for r in rounds_data:
            skipped = r.get("skip_dances") or []
            if skipped:
                round_skip_dances[r["name"]] = set(skipped)

        round_ctx = {r["name"]: r["ctx"] for r in rounds_data if r.get("ctx")}

        seed = data.get("seed")
        suggester = PlaylistSuggester(self.library.lib, seed=seed if isinstance(seed, int) else None)
        self.suggester = suggester
        self.playlist = playlist
        self.mode = "Favorites"
        # A damaged file's number here overflowed the mode combo's findData.
        ui_mode = data.get("ui_mode")
        self.ui_mode = ui_mode if isinstance(ui_mode, str) else "Favorites"
        self.theme_entries = []
        self._style = style
        self.dance_class = dance_class
        self.dances = dances
        self.age = data.get("age", self.age)

        self._deckset.table.load(
            playlist, dances, rounds, dance_class,
            play_cb=self._play_on_desk, suggester=suggester,
            use_timbre=use_timbre, style=style,
            grid=HeatGrid(dynamic, capacity, backups),
            carry=DeckCarry(
                round_skip_dances=round_skip_dances,
                round_ctx=round_ctx,
                marked={str(p) for p in (data.get("marked") or [])},
                pinned={str(p) for p in (data.get("pinned") or [])},
            ),
        )
        self.cfg.save_btn.setEnabled(True)
        total = sum(1 for hl in playlist.values()
                    for h in hl for e in h if e is not None)
        self.statusBar().showMessage(
            i18n.t("↩  Restored your in-progress playlist — %d songs (%s, %s)")
            % (total, style, dance_class)
        )

    def _restore_player_list(self, data: dict):
        """Bring a player-only install's flat running order back into its deck —
        same tracks, same order, still freely re-orderable."""
        entries = [e for e in (self._resolve_entry(p)
                               for p in (data.get("theme_entries") or [])) if e]
        if not entries:
            return
        suggester = PlaylistSuggester(self.library.lib)
        self.suggester = suggester
        self.playlist = None
        # Set before the load, not after: the rows read the mark set as they are
        # filled, so this way they come back orange in one pass with no re-render.
        self._deckset.table.marked_paths = {str(p) for p in (data.get("marked") or [])}
        self._deckset.table.load_player_list(
            entries, data.get("theme_label") or "",
            play_cb=self._play_on_desk, suggester=suggester,
            sections=data.get("player_sections") or None,
        )
        self.statusBar().showMessage(
            i18n.t("↩  Restored your running order — %d tracks") % len(entries))

    def _restore_theme(self, data: dict):
        entries = []
        for p in (data.get("theme_entries") or []):
            e = self._resolve_entry(p)
            if e is not None:
                entries.append(e)
        if not entries:
            return
        suggester = PlaylistSuggester(self.library.lib)
        self.suggester = suggester
        self.mode = "Theme"
        self.ui_mode = "Theme"
        self.theme_entries = entries
        self.theme_label = data.get("theme_label", "")
        self.playlist = None
        self._style = data.get("style", self._style)
        self.dance_class = data.get("dance_class", self.dance_class)

        self._deckset.table.load_theme(
            entries, self.theme_label or "Theme",
            play_cb=self._play_on_desk, suggester=suggester,
        )
        self.cfg.save_btn.setEnabled(True)
        self.statusBar().showMessage(
            i18n.t("↩  Restored your themed playlist — %d tracks") % len(entries)
        )

    def _restore_warmup_state(self, state: dict | None):
        """Re-load the Eintanzen panel from `_warmup_state()`; reveal it when filled,
        hide it otherwise."""
        state = state or {}
        entries = [e for e in (self._resolve_entry(p) for p in state.get("paths", [])) if e]
        m3u = state.get("m3u_path")
        if not entries:
            if self._deckset.warmup_table.current_play_row >= 0:
                self._play_on_desk(None)   # its title goes with the list
            self._deckset.warmup_table.m3u_path = None
            self._deckset.warmup_table.warmup = False
            self._deckset.warmup_table.clear_rows()
            self.warmup_folded = False
            self.warmup_closed = False
            self.grid.warmup_box.setVisible(False)
            self._sync_warmup_toggle()
            return
        label = self._warmup_title(state.get("label") or "")
        if state.get("player_list"):
            auto = state.get("auto")
            self._deckset.warmup_table.auto_params = (
                (*auto[:3], [tuple(r) for r in auto[3]]) if auto else None)
            self._deckset.warmup_table.load_player_list(
                entries, label, play_cb=self._play_on_desk,
                suggester=PlaylistSuggester(self.library.lib),
                sections=state.get("player_sections") or None)
        else:
            self._deckset.warmup_table.load_warmup(
                entries, label, state.get("style", "") or "",
                state.get("dance_class", "S"), bool(state.get("relax", True)),
                play_cb=self._play_on_desk, suggester=PlaylistSuggester(self.library.lib),
                heat_plan=[tuple(r) for r in state.get("heat_plan") or []])
        self._deckset.warmup_table.m3u_path = _saved_m3u_path(m3u)
        self.set_deck_name(self._deckset.warmup_table, label)
        self.warmup_closed = bool(state.get("closed", False))
        self.grid.warmup_box.setVisible(not self.warmup_closed)
        if not self.warmup_closed:
            self._toggle_warmup_fold(bool(state.get("folded", False)))
        self._sync_warmup_toggle()
