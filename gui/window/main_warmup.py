"""🤸 The warm-up / party list: built by the ETDS rules (or picked by hand),
shuffled again for this evening's guests, switched between auto and manual,
and loaded from an .m3u or from entries.

Split off gui.window.main_generate as a MainWindow mixin; GenerateMixin
inherits it, so MainWindow keeps its list of bases.
"""
import logging
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QEventLoop,
)
from PySide6.QtWidgets import (
    QApplication,
)

import planner.generate.training
import planner.generate.warmup
import planner.models
import planner.playlist.m3u
import planner.playlist.m3u_import
from gui.common import (
    BusyDialog,
    busy_slot_taken,
)
from gui.dialogs.party_shuffle_dialog import PastEvening, ask_party_shuffle
from gui.dialogs.warmup_dialog import ask_warmup_options
from gui.pool_source import Source, wishlist_titles
from gui.workers import (  # auto-resolved
    WarmupBuilder,
)
from planner import i18n
from planner.generate.suggester import (
    PlaylistSuggester,
)
from planner.generate.warmup import refresh_warmup_head, reshuffle_warmup, reshuffle_warmup_head
from planner.models import is_non_turnier
from planner.music.folder_scope import entries_in_folders
from planner.playing import play_log
from planner.playlist.planned import is_planned, path_key
from planner.terms import dance_name, practice_name
from shared import ask

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.generate")


# The same for rows dropped on the empty panel: building that many blocks the
# window long enough that the dialog's delayed show would never fire.
BIG_DROP_ROWS = 80


def _late_rules(window) -> dict:
    """The late WW / PD switches and the round order of this session's last
    ETDS build; no round order (None) when there was none."""
    etds = (getattr(window, "warmup_opts", None) or {}).get("etds") or {}
    return {"late_ww": etds.get("late_ww", True),
            "late_pd": etds.get("late_pd", True),
            "round_pattern": etds.get("round_pattern")}


def _play_log_lookup(evenings):
    """When a title last played on the given 📜 evenings; None for not there."""
    heard = play_log.last_heard(list(evenings))
    return lambda entry: heard.get(path_key(entry.path))


def _unheard_newcomers(before, after, head, last_heard) -> int:
    """How many titles that came into the first `head` these guests never heard."""
    head_before = {id(e) for e in before[:head]}
    return sum(1 for e in after[:head]
               if id(e) not in head_before and last_heard(e) is None)


def _past_evenings(table) -> tuple[PastEvening, ...]:
    """Every 📜 evening, newest first, ticked when its guests are taken for
    the guests of the party list on `table` (see play_log.same_event)."""
    folder = str(table.m3u_path.parent) if table.m3u_path else ""
    out = []
    for evening in play_log.evenings():
        plays = play_log.plays(evening)
        names = play_log.list_names(plays)
        folders = {p.list_folder for p in plays if p.list_folder}
        ticked = play_log.same_event(names, folders, table.warmup_label or "", folder)
        out.append(PastEvening(evening, _evening_text(evening, names, folders), ticked))
    return tuple(out)


def _evening_text(evening, names, folders) -> str:
    """'31.10.2030  ·  57 titles  ·  🤸 Party, ⭐ BW  ·  Autumn Ball Lakeside'."""
    parts = [evening.start.strftime("%d.%m.%Y"),
             i18n.t("%d titles") % evening.count, ", ".join(names[:4])]
    parts += sorted(Path(f).name for f in folders)
    return "  ·  ".join(p for p in parts if p)


class WarmupMixin(MainWindowHost):
    """The warm-up / party list of the 🤸 deck."""

    def _ask_warmup_options(self):
        """The 🤸 dialog for this window's library — see `ask_warmup_options`."""
        wishes = [(self.deck(t).name or "⭐  Wishlist", len(t.wishlist_entries()))
                  for t in self._wishlists_with_titles()]
        return ask_warmup_options(
            self, self.library.lib.entries if self.library.lib else [],
            self._settings.get("library_dir", "") or "", wishes,
            memory=self._settings)

    def _wishlists_with_titles(self):
        """The open ⭐ wishlists that hold at least one title, in tab order."""
        return [t for t in self._deckset.wishlists if t.wishlist_entries()]

    def _generate_warmup(self):
        """🤸: build a per-class warm-up or an ETDS party playlist into the focused
        deck. Heavy lifting runs in a WarmupBuilder thread with a progress dialog so
        a big library never freezes the UI."""
        if not self.library.lib or not self.library.lib.entries:
            ask.inform(
                self, "Practice",
                "The library is still loading — try again in a moment.")
            return
        if busy_slot_taken(self):
            return
        opts = self._ask_warmup_options()
        if opts is None:
            return

        # Resolve the candidate pool (whole library, minus already-planned, the
        # open wishlists, or a chosen .m3u).
        if opts["source"] == Source.M3U:
            src = self._entries_from_m3u_file(opts["m3u_path"])
            if not src:
                ask.inform(
                    self, "Practice",
                    "No resolvable tracks in that .m3u file.")
                return
        elif opts["source"] == Source.WISHLISTS:
            filled = self._wishlists_with_titles()
            src = wishlist_titles(
                filled[i] for i in opts.get("wishlist_picks", range(len(filled))))
            if not src:
                ask.inform(
                    self, "Practice",
                    "Your open wishlists are empty — park some tracks there first.")
                return
        elif opts["source"] == Source.FOLDERS:
            src = entries_in_folders(
                self.library.lib.entries, self._settings.get("library_dir", ""),
                opts["folders"])
            src = [e for e in src
                   if not getattr(e, "is_xmas", False) and not is_non_turnier(e)]
            if not src:
                ask.inform(
                    self, "Practice",
                    i18n.t("The chosen folders hold no titles.") if opts["folders"]
                    else i18n.t("Choose at least one library folder first."))
                return
        else:
            # The Favorites library (settings library_dir) — never the global
            # repository, which only ever feeds similarity search. Categorised
            # tracks (duplicates / wrong tempo / seasonal / background) live in
            # that folder but are not tournament music: `class_warmup_pool`
            # already drops them, the party build does not, so drop them here.
            src = [e for e in self.library.lib.entries
                   if not getattr(e, "is_xmas", False) and not is_non_turnier(e)]
        if opts["unused_only"]:
            planned_paths, planned_fps = self.deck_dedup_index()
            fingerprint = self.library.cache.known_fingerprint if self.library.cache else None
            src = [e for e in src
                   if not is_planned(e.path, planned_paths, planned_fps,
                                     fingerprint)]
            if not src:
                ask.inform(
                    self, "Practice",
                    i18n.t("Every title of that source is already in a deck."))
                return

        if opts["mode"] == "class":
            params = dict(style=opts["style"], dance_class=opts["dance_class"],
                          max_tracks=opts["max_tracks"],
                          fresh_ratio=opts["fresh_ratio"], relax=opts["relax"])
            label = f"{practice_name()} {opts['style']} {opts['dance_class']}"
        elif opts["mode"] == "competition":
            params = dict(opts["competition"], relax=True)
            label = (f"{i18n.t('Competition Training')} "
                     f"{params['style']} {params['dance_class']}")
        else:
            params = dict(opts["etds"])
            label = "Party"

        self.warmup_label = label
        # With the dances the list is drawn from, for the 🩺 check's openers.
        self.warmup_opts = dict(
            opts, dances={planner.generate.warmup.warmup_code(e) for e in src})
        self._busy = BusyDialog(self, i18n.t("🤸 Building %s…") % label)  # i18n: data
        busy = self._busy
        lib = self.library.lib
        self.warmup_worker = WarmupBuilder(
            src, opts["mode"], params, self, cache=self.library.cache,
            title_twins=lib.title_twins if lib is not None else None)
        w = self.warmup_worker
        w.progress.connect(lambda d, t: busy.set_progress(d, t))
        w.done.connect(self._on_warmup_done)
        w.error.connect(self._on_warmup_error)
        w.finished.connect(busy.finish)
        # i18n: data — the label is a name ("Practice Latin D", "Party")
        self.statusBar().showMessage(i18n.t("Building %s…") % label)
        # Show promptly: the in-memory build often finishes under the usual
        # 300 ms threshold, so the party/warm-up dialog would otherwise never
        # appear at all.
        busy.show_after(0)
        w.start()

    def _on_warmup_error(self, msg: str):
        ask.error(self, "Practice Error", msg)
        self.statusBar().showMessage("Practice failed.")

    def _on_warmup_done(self, entries):
        """Load the freshly built warm-up / party list into the dedicated Eintanzen
        panel (above the wishlist, below the playlists), renamed 'Eintanzen …'. Rows
        carry a 'warmup' tag so ↺ re-rolls a timbre match and drops can replace a
        slot. Never clobbers a playlist deck or a wishlist."""
        if not entries:
            ask.inform(
                self, "Practice",
                "No matching tracks for the chosen options — check the class, the "
                "source and that the library / .m3u actually has those dances.")
            self.statusBar().showMessage("Practice: no matching tracks.")
            return

        opts = getattr(self, "warmup_opts", {}) or {}
        heat_plan = []
        style = opts.get("style", "Latin")
        dance_class = opts.get("dance_class", "S")
        relax = bool(opts.get("relax", True))
        if opts.get("mode") == "competition":
            comp = opts["competition"]
            style, dance_class = comp["style"], comp["dance_class"]
            list_label = self._warmup_title(
                f"{i18n.t('Competition Training')} {style} {dance_class}")
            heat_plan = planner.generate.training.competition_plan(
                comp["dances"], comp["heats"], comp["rounds"],
                comp["final_heats"], len(entries))
        elif opts.get("mode") == "class":
            list_label = self._warmup_title(
                f"{practice_name()} {style} {dance_class}")
        else:
            list_label = self._warmup_title("Party")
            style = ""   # ETDS mixes styles → ↺ tries every style per dance

        target = self._deckset.warmup_table
        target.load_warmup(
            entries, list_label, style, dance_class, relax,
            play_cb=self._play_on_desk, suggester=PlaylistSuggester(self.library.lib),
            heat_plan=heat_plan,
        )
        target.m3u_path = None   # a fresh build is not the file shown before
        self.set_deck_name(target, list_label)
        self.warmup_closed = False
        self.grid.warmup_box.setVisible(True)   # reveal the panel now it has content
        self._toggle_warmup_fold(False)     # always open a freshly built list
        self._sync_warmup_toggle()          # enable + check the toolbar toggle
        self._party_list_alone()
        self._autosave_playlist()
        mix = Counter(planner.generate.warmup.warmup_code(e) for e in entries)
        dance_mix = ", ".join(f"{dance_name(d, d)}×{n}"
                              for d, n in mix.most_common())
        how = (i18n.t("↺ swaps with a title from the end, drag-drop replaces")
               if opts.get("mode") not in ("class", "competition")
               else i18n.t("↺ / drag-drop to replace by timbre"))
        # The title already carries the 🤸 logo; the hint adds its own.
        self._show_hints([i18n.t("🤸 %s: %d tracks  (%s)  — %s")
                          % (list_label.removeprefix(self.WARMUP_LOGO).strip(),
                             len(entries), dance_mix, how)])
        self.statusBar().showMessage(
            i18n.t("%s — %d tracks") % (list_label, len(entries)))

    def _party_list_alone(self) -> None:
        """A list just built or opened in the panel gets the column: the playlists
        go off, one wishlist stays and the panel takes the height they held. It
        takes the focus too, or Ctrl+S would save a deck that is no longer shown."""
        split = self.grid.right_split
        sizes = split.sizes()
        self._deckset.deck_count = 0
        self._apply_deck_view()
        self._set_wish_state(1)
        panel = split.indexOf(self.grid.warmup_box)
        wish = split.indexOf(self.grid.wish_split)
        room = sum(sizes)
        sizes[wish] = min(sizes[wish], room // 5)
        sizes[0] = 0
        sizes[panel] = room - sum(s for i, s in enumerate(sizes) if i != panel)
        split.setSizes(sizes)
        table = self._deckset.warmup_table
        table.setFocus()
        self._on_table_focused(table)

    def _sync_warmup_manual_btn(self, btn):
        """✋ shows while the panel holds a list with titles, pressed while that
        list is the running order edited by hand."""
        t = self._deckset.warmup_table
        manual = bool(t.player_list)
        btn.setVisible(bool(t.warmup and t.row_meta.song_rows()))
        btn.blockSignals(True)
        btn.setChecked(manual)
        btn.blockSignals(False)
        btn.setText("✋" if manual else "🔒")
        btn.setAccessibleName(
            i18n.t("Back to the automatic party list") if manual
            else i18n.t("Edit the party list by hand"))
        btn.setToolTip(
            i18n.t("Manual — every row can be dragged anywhere, like a playlist.\n"
                   "Click to get the automatic party list back.") if manual
            else i18n.t("Manual — keep the list as it is and edit it by hand:\n"
                        "every row can be dragged anywhere, like a playlist.\n"
                        "Click again to get the automatic list back."))

    def _warmup_toggle_manual(self, btn):
        """✋ clicked: manual <-> automatic."""
        if self._deckset.warmup_table.player_list:
            self._warmup_to_auto(btn)
        else:
            self._warmup_to_manual(btn)

    def _warmup_to_manual(self, btn):
        """✋: the panel's list becomes the flat running order, in the order it
        shows, and is saved so it comes back that way. What the automatic list
        was built with is kept on the table for the way back."""
        t = self._deckset.warmup_table
        t.auto_params = (t.warmup_style, t.warmup_class, t.warmup_relax,
                          list(t.heat_plan))
        t.become_player_list()
        self._sync_warmup_manual_btn(btn)
        self._autosave_playlist()
        self.statusBar().showMessage(
            i18n.t("✋ Manual — every row can be dragged anywhere"))

    def _warmup_to_auto(self, btn):
        """✋ pressed again: the same titles in the same order, grouped by the
        party list's own rules again (style, class and heat plan it was built
        with, or the plain defaults for a list that came in as a running order)."""
        t = self._deckset.warmup_table
        style, dance_class, relax, heat_plan = (
            getattr(t, "auto_params", None) or ("", "S", True, []))
        t.player_list = False
        t.warmup_style = style
        t.warmup_class = dance_class
        t.warmup_relax = relax
        t.heat_plan = list(heat_plan)
        t.reload_warmup(rebuild=True)
        self._sync_warmup_manual_btn(btn)
        self._autosave_playlist()
        self.statusBar().showMessage(
            i18n.t("✋ Automatic — the party list is grouped by its rules again"))

    def _sync_warmup_shuffle_btn(self, *_):
        """🔀 and ✓ show only while the panel holds an ETDS party list with
        titles. ✓ shares the gate: the rules it reads back are the ones that
        built THIS kind of list, and a competition running order dropped on the
        panel would break every one of them by design."""
        t = self._deckset.warmup_table
        on = bool(t.party_swap() and t.row_meta.song_rows())
        self.warmup_shuffle_btn.setVisible(on)
        self.warmup_check_btn.setVisible(on)

    def _shuffle_warmup(self):
        """🔀 Put the party list's titles in a fresh order, as a new build from
        scratch would. The late WW / PD rules follow this session's last ETDS
        build; the playing title keeps playing."""
        t = self._deckset.warmup_table
        entries = t.row_meta.entries()
        if not t.party_swap() or not entries:
            return
        order = reshuffle_warmup(entries, **_late_rules(self))
        t.reload_warmup(order)
        t.notify_changed()
        log.info("🔀 Party list shuffled\n"
                 "tracks: %d", len(order))
        self.statusBar().showMessage(
            i18n.t("🔀 %s shuffled — %d tracks")
            % (t.warmup_label or i18n.t("Party list"), len(order)))

    def _ask_and_shuffle_warmup(self):
        """🔀 clicked: ask how (random or a refresh of the proven start), then
        do it."""
        t = self._deckset.warmup_table
        choice = ask_party_shuffle(self, len(t.row_meta.entries()), self._settings,
                                   _past_evenings(t))
        if choice is None:
            return
        if choice.refresh:
            self._refresh_warmup(choice)
        else:
            self._shuffle_warmup()

    def _refresh_warmup(self, choice):
        """♻ Refresh: of the first titles, the share not kept makes room for
        titles of the same dance from further down — in place, or with the
        start shuffled again when the order need not stay."""
        t = self._deckset.warmup_table
        entries = t.row_meta.entries()
        if not t.party_swap() or not entries:
            return
        last_heard = _play_log_lookup(choice.heard_in)
        order, replaced = refresh_warmup_head(entries, choice.head, choice.fresh,
                                              last_heard=last_heard)
        unheard = _unheard_newcomers(entries, order, choice.head, last_heard)
        if not choice.keep_order:
            order = reshuffle_warmup_head(order, choice.head, **_late_rules(self))
        t.reload_warmup(order)
        t.notify_changed()
        log.info("♻ Party list refreshed\n"
                 "start: %d\n"
                 "asked: %d\n"
                 "replaced: %d\n"
                 "evenings ticked: %d\n"
                 "not heard there: %d\n"
                 "order kept: %s", choice.head, choice.fresh, replaced,
                 len(choice.heard_in), unheard, choice.keep_order)
        self.statusBar().showMessage(
            i18n.t("♻ %s refreshed — %d of the first %d titles came from below, "
                   "%d of them not played on the ticked evenings")
            % (t.warmup_label or i18n.t("Party list"), replaced,
               min(choice.head, len(entries)), unheard))

    def _load_warmup_from_m3u(self, table, m3u_path):
        """Load an .m3u dropped onto the warm-up panel as a flat list (not a
        round/heat import). Tracks gain the 'warmup' tag so ↺ / drag-drop replace
        by timbre, exactly like a generated list.

        The panel is not choosy about what is dropped on it — a competition
        running order lands here as readily as an Eintanzen list, and it is then
        cut into the rounds it is actually played in (Vorrunde, Zwischenrunde,
        Finale) instead of the warm-up's 'new round wherever a dance repeats'.
        Either way the panel is named after the file, not called 'Eintanzen'
        something it isn't."""
        dlg, tick = self._m3u_progress(m3u_path)
        try:
            entries = self._entries_from_m3u_file(m3u_path, progress_cb=tick,
                                                  keep_repeats=True)
            if not entries:
                self.statusBar().showMessage(
                    i18n.t("🤸 Practice: nothing loadable from %s")
                    % Path(m3u_path).name)
                return
            list_label = self._warmup_title(Path(m3u_path).stem)
            tick(len(entries), len(entries), "building the list…")
            # Competition rounds only: a warm-up list has its own cut in
            # `load_warmup`, which re-runs after every drop instead of holding on
            # to the rounds the file arrived with.
            # A competition training list (rounds with several heats) keeps its
            # rounds and heat counts, but only when every title loaded, or the
            # strips would be cut in the wrong places.
            heat_plan = planner.playlist.m3u_import.m3u_marker_heats(m3u_path)
            if (not any(r[1] > 1 for r in heat_plan)
                    or sum(r[2] for r in heat_plan) != len(entries)):
                heat_plan = []
            sections = (None if heat_plan else
                        self._player_round_sections(m3u_path, entries, warmup=False))
            if sections:
                table.auto_params = None   # ✋'s way back for the list before
                table.load_player_list(
                    entries, list_label, play_cb=self._play_on_desk,
                    suggester=PlaylistSuggester(self.library.lib), sections=sections)
            else:
                table.load_warmup(
                    entries, list_label, style="", dance_class="S", relax=True,
                    play_cb=self._play_on_desk, suggester=PlaylistSuggester(self.library.lib),
                    heat_plan=heat_plan,
                )
            table.m3u_path = Path(m3u_path)   # 📜 its folder goes into the play log
            log.info("🤸 Practice panel loaded\n"
                     "file: %s\n"
                     "tracks: %s\n"
                     "rounds: %s", Path(m3u_path).name, len(entries),
                     ", ".join(dict.fromkeys(sections.values() if sections
                                             else (r[0] for r in heat_plan)))
                     or "none — cut where a dance repeats")
        finally:
            dlg.finish()
        self._show_loaded_warmup(table, list_label, len(entries))

    def _load_warmup_from_entries(self, table, entries):
        """Rows dragged from a deck onto the EMPTY panel open there as a party
        list, in the order they were dragged — like an .m3u dropped on it. The
        deck's drop path sorted them into a competition grid instead, with no ✋
        and no progress while it worked."""
        list_label = self._warmup_title(self._warmup_default_name())
        dlg = BusyDialog(self, message=i18n.t("🤸 Building %s…") % list_label)
        dlg.show_after(0 if len(entries) >= BIG_DROP_ROWS else 250)
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        try:
            table.load_warmup(
                entries, list_label, style="", dance_class="S", relax=True,
                play_cb=self._play_on_desk, suggester=PlaylistSuggester(self.library.lib),
            )
            log.info("🤸 Practice panel loaded from a drop\n"
                     "tracks: %s", len(entries))
        finally:
            dlg.finish()
        self._show_loaded_warmup(table, list_label, len(entries))

    def _show_loaded_warmup(self, table, list_label: str, count: int):
        """A list just opened in the panel: named, shown unfolded on its own, its
        duplicates taken out and saved."""
        self.set_deck_name(table, list_label)
        self.warmup_closed = False
        self.grid.warmup_box.setVisible(True)
        self._toggle_warmup_fold(False)
        self._sync_warmup_toggle()
        self._party_list_alone()
        table.remove_duplicate_titles(on_load=True)
        self._autosave_playlist()
        self.statusBar().showMessage(
            i18n.t("%s — %d tracks") % (list_label, count))
