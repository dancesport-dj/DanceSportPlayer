"""Playlist generation: rounds, replay, themes, strategy.

Extracted from dancesport_gui.py (controller split) as a MainWindow mixin.
The 🤖 AI playlist, the 🏆 event plan, the 🤸 warm-up / party list and the
📅 tournament day are mixins of their own, in gui/window/main_ai.py,
gui/window/main_event.py, gui/window/main_warmup.py and
gui/window/main_day_plan.py.
"""
import dataclasses
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QEventLoop,
    QTimer,
)
from PySide6.QtWidgets import (
    QApplication,
)

import planner.generate.warmup
import planner.models
import planner.playlist.m3u
import planner.playlist.m3u_import
from gui.common import (
    BusyDialog,
    sanitize_filename,
)
from gui.decks.playlist_entries import playlist_paths, resolve_playlist_entries
from gui.dialogs.folder_scope_dialog import ask_library_folders
from gui.dialogs.library_gaps_dialog import LibraryGapsDialog
from gui.pool_source import Source, wishlist_titles
from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from gui.table.table_load import DeckCarry
from gui.window.main_ai import AiPlaylistMixin
from gui.window.main_ask import AskAiMixin
from gui.window.main_day_plan import DayPlanMixin
from gui.window.main_event import EventPlanMixin
from gui.window.main_warmup import WarmupMixin
from planner import i18n
from planner.generate.scoring import FRESH_STRATEGIES, STRATEGY_LABELS
from planner.generate.suggester import (
    PlaylistSuggester,
    generate_hints,
    mark_used,
    source_gap_hint,
)
from planner.lyrics.kids import for_kids, for_youth, kid_check, without_unsuitable
from planner.models import ALLOW_REPEAT, MusicEntry, Strategy
from planner.music.folder_scope import entries_in_folders
from planner.playlist.planned import is_planned, path_key
from planner.playlist.playlist_text import PlaylistEncodingError, read_playlist_text, split_playlist_lines
from planner.terms import dance_name
from shared import ask

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.generate")

# An .m3u of about this size (roughly 80 tracks) or more reads tags and looks
# up files for long enough that its progress dialog must be up before the read.
BIG_M3U_BYTES = 8_000
class GenerateMixin(EventPlanMixin, AiPlaylistMixin, AskAiMixin, WarmupMixin, DayPlanMixin):
    """Playlist generation: rounds, replay, themes, warm-up and strategy."""

    def _on_schedule_parsed(self):
        """A fresh schedule was parsed — the old per-competition stashes no longer
        match the new competition list, so drop them."""
        self.replay_work.clear()
        self.active_replay_idx = None

    def _on_replay_competition_changed(self, idx: int):
        """Switch the visible grid to the picked competition's saved work (tab-like).

        The competition we're leaving is stashed first, so its edits survive; the
        one we're entering is restored if it was worked on before, otherwise the
        current grid stays put for the user to ⚡ Generate from history.
        """
        if self.cfg.get_mode() != "Past Competitions" or not self.library.lib:
            return
        if idx == self.active_replay_idx:
            return
        if self.active_replay_idx is not None:
            self._stash_replay_work(self.active_replay_idx)
        self.active_replay_idx = idx
        if idx in self.replay_work:
            self._restore_replay_work(idx)
        else:
            # Not generated yet → show an empty grid, not the previous competition's.
            self._clear_replay_grid()
            self.statusBar().showMessage(
                "🆕 This competition has no saved work yet — "
                "press ⚡ Generate from History to seed it"
            )

    def _clear_replay_grid(self):
        """Blank the table when switching to a competition with no saved work yet."""
        if self._deckset.table.current_play_row >= 0:
            self._play_or_stop(None)
        self._deckset.table.clear_rows()
        self.playlist = None
        self.replay_active = False
        self.cfg.save_btn.setEnabled(False)
        self._show_hints([])

    def _blank_deck(self, table: PlaylistTable, keep_playing: bool = False):
        """Wipe one competition deck back to a blank/white table: clears the rows,
        drops its stored generation context, resets its title to the default, and
        (if it's the active deck) resets the ConfigPanel combos/toggles too.

        `keep_playing` leaves a title playing from this deck running: an undo
        rebuilds the deck at once and puts the marker back on it."""
        # Flush any half-typed inline rename so it can't resurrect a stale title.
        self._commit_inline_rename()
        if table.current_play_row >= 0 and not keep_playing:
            self._play_or_stop(None)
        table.clear_rows()
        table.current_play_row = -1
        table.playlist = None
        # Wiping a deck also drops its dynamic mode back to the default (static).
        table.dynamic = False
        table.dynamic_capacity = []
        table.dynamic_dances = []
        table.dynamic_backups = {}
        table.round_ctx = {}
        table.round_skip_dances = {}
        # …and its 🔁 "potential replace" marks, so a later restore/refill can't
        # resurrect orange rows the wipe was supposed to clear.
        table.marked_paths = set()
        table.pinned_paths = set()
        table.m3u_path = None   # an empty deck is no file any more
        # A blanked deck has no committed competition style — so the first track
        # dropped in defines it and the cross-style guard doesn't fire spuriously
        # against a stale "Latin"/"Standard" left over from the cleared list.
        table._style = ""
        self._refresh_mode_btn(table)
        if table is not self._deckset.table:   # the focused deck's context is reset below
            self.deck(table).ctx = None
        # Reset the deck's header title back to its default ("Playlist N").
        default_name = self.deck(table).default_name
        if default_name:
            self.set_deck_name(table, default_name)
        if table is self._deckset.table:
            self.playlist = None
            self.mode = "Favorites"
            self.ui_mode = "Favorites"
            self.replay_active = False
            self.active_replay_idx = None
            self.replay_label = None
            self.age = ""
            self.theme_entries = []
            self.theme_label = ""
            self.cfg.save_btn.setEnabled(False)
            self._show_hints([])
            self.cfg.reset_to_defaults()   # mode/style/age/class/dances/rounds

    def _on_table_cleared(self, table: PlaylistTable):
        """A deck's header got a Del → blank that deck (focus it first so the active
        context is the one being cleared)."""
        if self._is_deck(table) and table is not self._deckset.table:
            self.set_active_table(table)
        self._blank_deck(table)
        self._apply_deck_view()   # a cleared day-plan deck may retire the 📅 tab
        self._autosave_playlist()

    def _clear_replay_sources(self):
        """Drop stale 'Past Competitions' tooltip data from the shared entries."""
        if self.library.lib:
            for e in self.library.lib.entries:
                e.replay_sources = None

    def _source_library(self):
        """The library ⚡ Generate draws from, per the panel's source selector.

        Returns (library, source_label, problem). The default source is the whole
        Favorites library and carries an empty label; the other two hand back a
        RESTRICTED VIEW of it (`MusicLibrary.restricted_to`) holding only the
        tracks parked in the open ⭐ wishlists, or the ones in a chosen .m3u —
        so a dance that pool cannot cover stays blank instead of being filled
        from the whole library behind the user's back. `library` is None when the
        chosen source has nothing to give; `problem` then says why.
        """
        lib = self.library.lib
        if lib is None:
            return None, "", "The music library is not loaded yet."
        kind, path = self.cfg.get_source()
        if kind == Source.WISHLISTS:
            entries = wishlist_titles(self._deckset.wishlists)
            if not entries:
                return None, "", ("Your open wishlists are empty — park some "
                                  "tracks there first, or switch the source "
                                  "back to the Favorites library.")
            return lib.restricted_to(entries), i18n.t("⭐ the open wishlists"), ""
        if kind == Source.M3U:
            if not path:
                return None, "", "Choose an .m3u file first."
            dlg, tick = self._m3u_progress(path)
            try:
                entries = self._entries_from_m3u_file(path, tick)
            finally:
                dlg.finish()
            if not entries:
                return None, "", f"No resolvable tracks in {Path(path).name}."
            return (lib.restricted_to(entries),
                    f"📂 {Path(path).name}", "")
        if kind == Source.FOLDERS:
            folders = self.cfg.get_source_folders()
            if not folders:
                return None, "", "Choose at least one library folder first."
            entries = entries_in_folders(
                lib.entries, self._settings.get("library_dir", ""), folders)
            if not entries:
                return None, "", "The chosen folders hold no titles."
            return lib.restricted_to(entries), i18n.t("📁 the chosen folders"), ""
        return lib, "", ""

    def _choose_source_folders(self):
        """'Choose…' next to the folder source: tick the library folders the
        next ⚡ Generate draws from."""
        lib = self.library.lib
        if not lib:
            return
        picked = ask_library_folders(
            self, self._settings.get("library_dir", ""), lib.entries,
            self.cfg.get_source_folders())
        if picked is not None:
            self.cfg.set_source_folders(picked)

    def _browse_source_m3u(self):
        """'Browse…' next to the .m3u source: pick the file the next ⚡ Generate
        draws from."""
        start = self._settings.get("playlist_dir", "") or ""
        path = ask.open_file(
            self, "Generate from an .m3u playlist", start,
            "Playlists (*.m3u *.m3u8)")
        if path:
            self.cfg.set_source_m3u(path)

    def _skip_planned(self, lib):
        """`lib`, or a view of it without the titles other decks hold — planned
        or played, the played ones stay in their deck greyed — when the panel's
        tick says so. The deck being filled is left out of the count: what it
        holds is replaced by this run."""
        if not self.cfg.skip_planned():
            return lib
        paths, fps = self.deck_dedup_index(exclude=self._deckset.table)
        cache = self.library.cache
        fingerprint = cache.known_fingerprint if cache else None
        return lib.restricted_to(
            [e for e in lib.entries
             if not is_planned(e.path, paths, fps, fingerprint)])

    def _skip_unsuitable_for_kids(self, lib, age):
        """🧒 (the pool, a hint): a Kinder or Junioren list leaves out what the
        lyrics analysis or the operator flagged not for kids. Every other age
        class gets the pool untouched and no hint."""
        cache = self.library.cache
        if not for_kids(age) or cache is None:
            return lib, ""
        kept, dropped = without_unsuitable(lib.entries, cache.recorded_fingerprint)
        if not dropped:
            return lib, ""
        return (lib.restricted_to(kept),
                i18n.t("🧒 %d title(s) not for kids left out.") % dropped)

    def _youth_hint(self, age):
        """🧑 A Jugend list keeps the titles flagged not for kids, since some
        suit 16-18 year olds. The hint counts those in the new list, so the
        operator can judge each one."""
        cache = self.library.cache
        if not for_youth(age) or cache is None or not self.playlist:
            return ""
        paths = list(dict.fromkeys(e.path for heats in self.playlist.values()
                                   for heat in heats for e in heat if e is not None))
        flagged, _unchecked = kid_check(paths, cache.recorded_fingerprint)
        if not flagged:
            return ""
        return (i18n.t("🧑 Jugend: %d title(s) in this list are flagged not for kids "
                       "— check whether they fit.") % len(flagged))

    def _generate(self):
        if not self.library.lib:
            return
        mode = self.cfg.get_mode()
        if mode == "Theme":
            self._generate_theme()
            return
        if mode == "Past Competitions":
            self._generate_replay()
            return
        style, age, cls, dances, rounds, use_timbre = self.cfg.get_config()
        if not dances:
            ask.warn(self, "No Dances",
                     "Please select at least one dance.")
            return
        if not rounds or not self.cfg.rounds_valid:
            ask.warn(self, "No Rounds",
                     "Enter a valid round pattern (e.g. 6-3-2-1).")
            return

        pool_lib, source_label, problem = self._source_library()
        if pool_lib is None:
            ask.inform(self, "Generate", problem)
            return
        pool_lib = self._skip_planned(pool_lib)
        pool_lib, kids_hint = self._skip_unsuitable_for_kids(pool_lib, age)

        self.statusBar().showMessage("Generating playlist…")
        self.cfg.generate_btn.setEnabled(False)
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)   # flush UI so status bar + cursor update immediately

        try:
            suggester = PlaylistSuggester(pool_lib)
            playlist = suggester.suggest(cls, rounds, dances,
                                         use_timbre=use_timbre, style=style)
        except Exception as exc:
            self.cfg.generate_btn.setEnabled(True)
            self.statusBar().showMessage(
                i18n.t("Error generating playlist: %s") % exc)
            ask.error(self, "Generate Error", str(exc))
            return

        # Only a run that produced a grid becomes the window's current playlist:
        # after a failed one the deck still holds, and is described by, the old.
        self._stash_active_replay()   # keep any worked competition grid before we replace it
        self.replay_label = None
        self.replay_active = False
        self._clear_replay_sources()
        self.suggester = suggester
        self.playlist = playlist
        self._style = style
        self.age = age
        self.dance_class = cls
        self.dances = dances
        self.iteration += 1
        self.mode = "Favorites"
        self.ui_mode = "Favorites"
        self.theme_entries = []
        try:
            self._deckset.table.load(
                self.playlist, dances, rounds, cls,
                play_cb=self._play_or_stop,
                suggester=self.suggester,
                use_timbre=use_timbre,
                style=style,
            )
            self.set_deck_name(self._deckset.table, self._favorites_deck_name(age, cls, style))
            self._reveal_deck(self._deckset.table)   # never fill a deck the view is hiding
        finally:
            self.cfg.generate_btn.setEnabled(True)   # an error here must not leave it grey
        self.cfg.save_btn.setEnabled(True)

        hints = generate_hints(pool_lib, self.playlist, dances, cls, rounds)
        gaps = source_gap_hint(self.playlist, dances, source_label)
        self._show_hints([h for h in (kids_hint, self._youth_hint(age), gaps) if h] + hints)

        total = sum(rc.heats for rc in rounds) * len(dances)
        suffix = (i18n.t("  (iteration %d)") % self.iteration
                  if self.iteration > 1 else "")
        src = i18n.t(" — from %s") % source_label if source_label else ""
        self.statusBar().showMessage(
            i18n.t("Generated %d songs — %s, %s, %s")
            % (total, self._style, self.age, cls) + suffix + src
        )

    def _generate_replay(self):
        lib = self.library.lib
        if lib is None:
            return
        cfg = self.cfg.get_replay_config()
        if not cfg:
            ask.warn(
                self, "No Competition",
                "Paste a schedule and click 'Parse schedule', then pick a competition."
            )
            return
        spec, rounds, use_timbre = cfg
        if not rounds:
            ask.warn(self, "No Rounds",
                     "The selected competition has no valid heat counts.")
            return

        self.statusBar().showMessage(
            i18n.t("Seeding '%s' from past playlists…") % spec.label)
        self.cfg.generate_btn.setEnabled(False)
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)

        self._clear_replay_sources()   # drop stale matches from any earlier competition
        try:
            schedule_heats = [rc.heats for rc in rounds]
            entries, round_pools, n_files, round_sources = lib.past_competition_round_pools(
                spec, schedule_heats, len(spec.dances)
            )
            # The hover tooltip lists every past list of THIS competition a
            # track came from, across all rounds.
            for e in entries:
                labels = {lab for rnd in round_sources for lab in rnd.get(id(e), ())}
                e.replay_sources = sorted(labels) or None
        except Exception as exc:
            self.cfg.generate_btn.setEnabled(True)
            self.statusBar().showMessage(
                i18n.t("Error reading past playlists: %s") % exc)
            ask.error(self, "History Error", str(exc))
            return

        seeded = bool(entries)
        if not seeded:
            round_pools = None

        try:
            # One FULL-library suggester drives generation, the per-round pools, ↺ and
            # live strategy re-rolls. Candidates restrict each round to its history;
            # `_get_pool` falls back to the full library for a dance history never used.
            suggester = PlaylistSuggester(self.library.lib)

            # Live-regen context: a strategy-combo / 🎯-scope change re-rolls one round.
            # A failed run puts back what was there: the deck still holds the old grid.
            before = (self.suggester, self.replay_active, self.replay_rounds,
                      self.replay_pools, self.replay_use_timbre)
            self.suggester = suggester
            self.replay_active = True
            self.replay_rounds = rounds
            self.replay_pools = round_pools
            self.replay_use_timbre = use_timbre
            effective_pools = self._effective_replay_pools()

            try:
                playlist = suggester.suggest(
                    spec.dance_class, rounds, spec.dances,
                    use_timbre=use_timbre, style=spec.style,
                    round_pools=effective_pools,
                )
            except Exception as exc:
                (self.suggester, self.replay_active, self.replay_rounds,
                 self.replay_pools, self.replay_use_timbre) = before
                self.statusBar().showMessage(
                    i18n.t("Error generating playlist: %s") % exc)
                ask.error(self, "Generate Error", str(exc))
                return
            self.playlist = playlist
            self.iteration += 1

            self._adopt_replay_spec(spec)

            self._deckset.table.load(
                self.playlist, spec.dances, rounds, spec.dance_class,
                play_cb=self._play_or_stop,
                suggester=self.suggester,
                use_timbre=use_timbre,
                style=spec.style,
                carry=DeckCarry(round_pools=effective_pools),
            )
            self.set_deck_name(self._deckset.table, spec.label)   # name the deck after the competition
            self._reveal_deck(self._deckset.table)   # never fill a deck the view is hiding
        finally:
            self.cfg.generate_btn.setEnabled(True)
        self.cfg.save_btn.setEnabled(True)

        self._show_replay_hints(lib, spec, rounds, round_pools, seeded, n_files)

        total = sum(rc.heats for rc in rounds) * len(spec.dances)
        suffix = (i18n.t("  (iteration %d)") % self.iteration
                  if self.iteration > 1 else "")
        self.statusBar().showMessage(
            i18n.t("Generated %d songs — %s") % (total, spec.label) + suffix
        )

    def _show_replay_hints(self, lib, spec, rounds, round_pools, seeded, n_files):
        """🕑 The replay's hints, led by where its round pools came from."""
        hints = generate_hints(lib, self.playlist, spec.dances,
                               spec.dance_class, rounds)
        if seeded:
            per_round = ", ".join(
                f"{rc.name}:{len(round_pools[i]) if round_pools and i < len(round_pools) else 0}"
                for i, rc in enumerate(rounds)
            )
            hints.insert(0, i18n.t("🕑 Seeded from %d past “%s” list(s) — "
                                   "round pool sizes: %s") % (n_files, spec.label, per_round))
        else:
            hints.insert(0, i18n.t("⚠️ No past “%s” lists found — "
                                   "used the whole favorites library instead") % spec.label)
        self._show_hints(hints)

    def _adopt_replay_spec(self, spec):
        """Make the picked past competition the window's current playlist."""
        self.mode = "Favorites"
        self.ui_mode = "Past Competitions"
        self.theme_entries = []
        self._style = spec.style
        self.age = spec.label
        self.dance_class = spec.dance_class
        self.dances = spec.dances
        self.replay_label = sanitize_filename(spec.label)
        # This competition is now the active 'tab'; switching the combo will stash it.
        self.active_replay_idx = self.cfg.replay_combo.currentIndex()
        self.replay_work.pop(self.active_replay_idx, None)   # fresh seed supersedes old work

    def _effective_replay_pools(self):
        """Per-round candidate pools after applying each round's 🎯 scope toggle.

        Returns the history pool for rounds kept to THIS competition, and None
        (→ full library) for rounds the user opened up to all playlists. None when
        there is no history at all."""
        if not self.replay_pools:
            return None
        out = []
        for i, rc in enumerate(self.replay_rounds):
            pool = self.replay_pools[i] if i < len(self.replay_pools) else None
            out.append(pool if self.cfg.round_scope(rc.name) else None)
        return out

    def _on_timbre_toggled(self, on: bool):
        """Apply a 'Use Timbre Similarity' toggle live so the ↺ buttons (and the
        replay live re-roll) pick it up without a full regenerate."""
        self.replay_use_timbre = on
        if self._deckset.table is not None:
            self._deckset.table.set_use_timbre(on)
        self.statusBar().showMessage(
            "Timbre similarity on for ↺ regenerations" if on
            else "Timbre similarity off for ↺ regenerations"
        )

    def _on_strategy_changed(self, round_name: str, strategy: str):
        """Route a strategy-combo change to the handler for the active mode.

        Both handlers honour the shared 'Auto re-roll round on strategy change'
        checkbox: on → live re-roll that round; off → just remember the strategy
        so the ↺ buttons use it and the generated grid stays as-is."""
        if self.replay_active:
            self._on_replay_strategy_changed(round_name, strategy)
        else:
            self._on_favorites_strategy_changed(round_name, strategy)

    def _on_favorites_strategy_changed(self, round_name: str, strategy: str):
        """Apply a strategy-combo change in Favorites mode (no history pools)."""
        if self.mode != "Favorites" or not self.playlist or not self.suggester:
            return
        if round_name not in self.playlist:
            return
        rc = next((r for r in self.cfg.round_cfgs if r.name == round_name), None)
        if rc is None:
            return
        rc.strategy = Strategy.of(strategy)
        rc.prefer_fresh = (strategy in FRESH_STRATEGIES)

        # Auto re-roll off → keep the grid, just store the strategy for the ↺ buttons.
        if not self.cfg.auto_reroll_check.isChecked():
            self._deckset.table.update_strategy(round_name, strategy, strategy in FRESH_STRATEGIES)
            label = i18n.t(STRATEGY_LABELS.get(Strategy.of(strategy), strategy))
            self.statusBar().showMessage(
                i18n.t("%s: strategy set to %s — ↺ a song or dance to apply")
                % (round_name, label)
            )
            return

        # Hold every OTHER round's songs so the re-rolled round stays repeat-free.
        used: set = set()
        pd_used: set = set()
        for rn, heats in self.playlist.items():
            if rn == round_name:
                continue
            for heat in heats:
                for e in heat:
                    if e is None:
                        continue
                    if e.dance in ALLOW_REPEAT:
                        pd_used.add(str(e.path))
                    else:
                        mark_used(used, e)

        if self._deckset.table.current_play_row >= 0:
            self._play_or_stop(None)

        use_timbre = self.cfg.timbre_check.isChecked()
        try:
            self.playlist[round_name] = self.suggester.regenerate_round(
                rc, self.dances, self.dance_class, used, pd_used,
                use_timbre=use_timbre, style=self._style,
            )
        except Exception as exc:
            self.statusBar().showMessage(i18n.t("Re-roll failed: %s") % exc)
            return

        table = self._deckset.table
        table.load(
            self.playlist, self.dances, self.cfg.round_cfgs, self.dance_class,
            play_cb=self._play_or_stop,
            suggester=self.suggester,
            use_timbre=use_timbre,
            style=self._style,
            carry=table.carry_over(self.cfg.round_cfgs),
        )
        label = i18n.t(STRATEGY_LABELS.get(Strategy.of(strategy), strategy))
        self.statusBar().showMessage(
            i18n.t("↻ %s re-rolled — %s") % (round_name, label))

    def _on_replay_strategy_changed(self, round_name: str, strategy: str):
        """Live re-roll one round when its strategy combo changes (Past Competitions).

        Only the named round is replaced; the other rounds' songs are held in the
        exclusion set so nothing duplicates. The round draws from its own history
        pool (timbre-matched to the round anchor), falling back to the full library
        for any dance that history never used in that round.
        """
        if not self.replay_active or not self.playlist:
            return
        if round_name not in self.playlist or not self.suggester:
            return
        rc = next((r for r in self.replay_rounds if r.name == round_name), None)
        if rc is None:
            return
        rc.strategy = Strategy.of(strategy)
        rc.prefer_fresh = (strategy in FRESH_STRATEGIES)

        names = list(self.playlist.keys())

        # Auto re-roll disabled → keep the generated grid, but update what the ↺
        # buttons draw from: the new strategy AND the current 🎯 scope (this
        # competition's history pool when ticked, full library when unticked).
        if not self.cfg.auto_reroll_check.isChecked():
            self._deckset.table.update_strategy(round_name, strategy, strategy in FRESH_STRATEGIES)
            try:
                ri = names.index(round_name)
            except ValueError:
                ri = -1
            pool = (self.replay_pools[ri]
                    if (self.replay_pools and 0 <= ri < len(self.replay_pools)
                        and self.cfg.round_scope(round_name)) else None)
            self._deckset.table.set_round_pool(round_name, pool)
            label = i18n.t(STRATEGY_LABELS.get(Strategy.of(strategy), strategy))
            scope = (i18n.t("this comp") if self.cfg.round_scope(round_name)
                     else i18n.t("all playlists"))
            self.statusBar().showMessage(
                i18n.t("%s: %s · %s — ↺ a song or dance to apply")
                % (round_name, label, scope)
            )
            return
        try:
            ri = names.index(round_name)
        except ValueError:
            return
        # 🎯 ticked → this round's history pool; unticked → None (full library).
        pool = (self.replay_pools[ri]
                if (self.replay_pools and ri < len(self.replay_pools)
                    and self.cfg.round_scope(round_name)) else None)

        # Hold every OTHER round's songs so the re-rolled round stays repeat-free.
        used: set = set()
        pd_used: set = set()
        for rn, heats in self.playlist.items():
            if rn == round_name:
                continue
            for heat in heats:
                for e in heat:
                    if e is None:
                        continue
                    if e.dance in ALLOW_REPEAT:
                        pd_used.add(str(e.path))
                    else:
                        mark_used(used, e)

        # Stop playback if a row in this round is currently playing.
        if self._deckset.table.current_play_row >= 0:
            self._play_or_stop(None)

        try:
            self.playlist[round_name] = self.suggester.regenerate_round(
                rc, self.dances, self.dance_class, used, pd_used,
                use_timbre=self.replay_use_timbre, style=self._style,
                candidates=pool,
            )
        except Exception as exc:
            self.statusBar().showMessage(i18n.t("Re-roll failed: %s") % exc)
            return

        table = self._deckset.table
        table.load(
            self.playlist, self.dances, self.replay_rounds, self.dance_class,
            play_cb=self._play_or_stop,
            suggester=self.suggester,
            use_timbre=self.replay_use_timbre,
            style=self._style,
            # The pools follow the scope ticks, not what the table held before.
            carry=dataclasses.replace(table.carry_over(self.replay_rounds),
                                      round_pools=self._effective_replay_pools()),
        )
        scope = (i18n.t("this comp") if self.cfg.round_scope(round_name)
                 else i18n.t("all playlists"))
        label = i18n.t(STRATEGY_LABELS.get(Strategy.of(strategy), strategy))
        self.statusBar().showMessage(
            i18n.t("↻ %s re-rolled — %s · %s") % (round_name, label, scope))

    def _generate_theme(self):
        theme_key, theme_label, count = self.cfg.get_theme_config()
        if not theme_key:
            ask.warn(self, "No Theme", "Please select a theme.")
            return

        self.statusBar().showMessage(
            i18n.t("Building '%s' playlist…") % theme_label)
        self.cfg.generate_btn.setEnabled(False)
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)

        try:
            suggester = PlaylistSuggester(self.library.lib)
            entries = suggester.suggest_theme(theme_key, count=count)
        except Exception as exc:
            self.cfg.generate_btn.setEnabled(True)
            ask.error(self, "Theme Error", str(exc))
            return

        # Only now is the deck replaced (or emptied below): a theme that never
        # loads leaves its replay grid and suggester as they were.
        self._stash_active_replay()   # keep any worked competition grid before we replace it
        self.replay_label = None
        self.replay_active = False
        self._clear_replay_sources()
        self.suggester = suggester
        self.cfg.generate_btn.setEnabled(True)
        if not entries:
            self._show_hints([])
            # The rows AND what they stand for: Ctrl+S and the autosave read the
            # rows' meta, so a deck that only looked empty still saved the old list.
            if self._deckset.table.current_play_row >= 0:
                self._play_or_stop(None)
            self._deckset.table.clear_rows()
            self.cfg.save_btn.setEnabled(False)
            ask.inform(
                self, "No Matches",
                i18n.t("No tracks matched theme '%s'.") % theme_label + "\n\n"
                + i18n.t("Decade themes require year tags in your MP3s; you can also map\n"
                         "songs to themes in themes.json (track_themes).")
            )
            self.statusBar().showMessage(
                i18n.t("No tracks matched '%s'.") % theme_label)
            return

        self.mode = "Theme"
        self.ui_mode = "Theme"
        self.theme_entries = entries
        self.theme_label = theme_label
        self.playlist = None
        self._deckset.table.load_theme(
            entries, theme_label,
            play_cb=self._play_or_stop,
            suggester=self.suggester,
        )
        self._reveal_deck(self._deckset.table)   # never fill a deck the view is hiding
        self.cfg.save_btn.setEnabled(True)

        dance_mix = ", ".join(
            f"{dance_name(d, d)}×{sum(1 for e in entries if e.dance == d)}"
            for d in dict.fromkeys(e.dance for e in entries)
        )
        self._show_hints([i18n.t("🎯 %s: %d tracks  (%s)")
                          % (theme_label, len(entries), dance_mix)])
        self.statusBar().showMessage(
            i18n.t("Theme '%s' — %d tracks") % (theme_label, len(entries)))

    def _entries_from_m3u_file(self, path, progress_cb=None,
                               keep_repeats: bool = False) -> list[MusicEntry]:
        """Resolve every track line of an .m3u to a library MusicEntry (built as
        an external entry when not in the library). Used by the warm-up generator's
        'from an .m3u file' source. Order preserved, duplicates dropped, unless
        `keep_repeats` (a list loaded as it is: the player list, the Eintanzen
        panel).

        `progress_cb(done, total, detail)` is called every few lines: a long list
        reads the tags of everything that isn't in the library, which takes
        seconds, and a window that simply stops looks broken."""
        lib = self.library.lib
        if lib is None:
            return []
        try:
            lines = split_playlist_lines(read_playlist_text(path)[0])
        except OSError:
            return []
        except PlaylistEncodingError as exc:
            log.warning("⚠️ Party list not read\n"
                        "file: %s\n"
                        "reason: %s", path, exc)
            ask.warn(self, "Playlist not read", str(exc))
            return []
        # Count the TRACK lines, not the lines: an .m3u carries an #EXTINF
        # comment per track, so a 282-track party list has 565 of them — and a
        # progress bar counting those ran up past 500 and finished at 282, which
        # reads as half the file having been thrown away.
        return resolve_playlist_entries(playlist_paths(lines, Path(path).parent),
                                        lib, self.library.cache,
                                        self._file_finder(), progress_cb,
                                        keep_repeats=keep_repeats)

    def _m3u_progress(self, m3u_path):
        """A progress dialog for reading an .m3u, plus the tick that drives it.

        Returns (dialog, tick). The dialog only appears when the read takes
        longer than a moment, so a short list never flashes one — and a long one
        never leaves the window frozen with nothing to look at.

        The delayed show is a timer, and a read that blocks never lets it fire.
        So the file's size is looked at first: a big one gets its dialog up and
        painted before the read starts, not at the first tick."""
        dlg = BusyDialog(self, message=i18n.t("📂 Importing %s…") % Path(m3u_path).name)
        try:
            big = Path(m3u_path).stat().st_size >= BIG_M3U_BYTES
        except OSError:
            big = False
        if big:
            dlg.show_after(0)
            QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        else:
            dlg.show_after(250)

        def tick(done: int, total: int, detail: str = ""):
            dlg.set_progress(done, total, detail)
            QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)

        return dlg, tick

    def _player_round_sections(self, m3u_path, entries, *,
                               warmup: bool = True) -> dict:
        """Track path → the round it is played in, for the ─── strips of a running
        order. Read from the '# ══ Round ══' markers this app writes into its own
        exports, otherwise derived from the order itself (a new round each time the
        dances come round again, or the Standardrunde / Lateinrunde / Socialrunde
        of a warm-up list). Empty when neither yields named rounds — the list then
        heads its strips with the dance instead.

        `warmup=False` leaves the warm-up rounds out, for the panel that has its
        own cut for those."""
        marked = planner.playlist.m3u_import.m3u_marker_rounds(m3u_path)
        if len(set(marked.values())) > 1:
            return {str(e.path): marked[path_key(e.path)]
                    for e in entries if path_key(e.path) in marked}
        return {str(e.path): name
                for name, seg in planner.playlist.m3u_import.running_order_rounds(entries, warmup=warmup)
                for e in seg}

    def _load_player_list_from_m3u(self, table, m3u_path):
        """Load an .m3u into a DECK of a player-only install as its flat running
        order — the file is the order the evening is played in, not a draw to
        rebuild, and every later drop inserts straight into it."""
        dlg, tick = self._m3u_progress(m3u_path)
        try:
            entries = self._entries_from_m3u_file(m3u_path, progress_cb=tick,
                                                  keep_repeats=True)
            if not entries:
                self.statusBar().showMessage(
                    i18n.t("🎧 Nothing loadable from %s") % Path(m3u_path).name)
                return
            label = Path(m3u_path).stem
            # Building the rows is the other half of the wait on a long list.
            tick(len(entries), len(entries), "building the list…")
            sections = self._player_round_sections(m3u_path, entries)
            table.load_player_list(entries, label, play_cb=self._play_or_stop,
                                   suggester=PlaylistSuggester(self.library.lib),
                                   sections=sections)
            table.m3u_path = Path(m3u_path)
        finally:
            dlg.finish()
        self.set_deck_name(table, label)
        self.set_active_table(table)
        table.remove_duplicate_titles(on_load=True)
        self._autosave_playlist()
        log.info("🎧 Player list loaded\n"
                 "file: %s\n"
                 "tracks: %s\n"
                 "rounds: %s", Path(m3u_path).name, len(entries),
                 ", ".join(dict.fromkeys(sections.values())) or "none — grouped by dance")
        self.statusBar().showMessage(
            i18n.t("%s — %d tracks") % (label, len(entries)))

    # ── 🏆 Event: a whole day planned from its history ──────────────────────

    def _show_hints(self, hints: list[str]):
        self.hints_lbl.set_hints(hints)

    def _show_library_gaps(self):
        """📊 (Settings → 🎵 Checks): per dance × class pool statistics — where
        does the library run thin for a real competition?"""
        if self._library_still_loading():
            return
        if not self.library.lib or not self.library.lib.entries:
            ask.inform(
                self, "Library gaps",
                "The library is still loading — try again in a moment.")
            return
        dlg = LibraryGapsDialog(self.library.lib, self)
        dlg.exec()
        if not dlg.jump_to:
            return
        # 📚 "show these tracks": ⚙ Settings is still open on top of us, so close
        # it (keeping whatever was edited) and filter the pane once it is gone.
        dance, cls = dlg.jump_to
        settings_dlg = getattr(self, "settings_dlg", None)
        if settings_dlg is not None:
            settings_dlg.accept()
        QTimer.singleShot(
            0, lambda: self.show_library_filtered(dance=dance, cls=cls,
                                                  plays="never"))
