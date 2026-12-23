"""📅 The tournament day: every competition of the day generated at once into
the eight day decks, from one shared no-repeat pool.

Split off gui.window.main_generate as a MainWindow mixin; GenerateMixin
inherits it, so MainWindow keeps its list of bases.
"""
import logging
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QEventLoop,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
)

import planner.generate.warmup
import planner.models
import planner.playlist.m3u
from gui.common import (
    BusyDialog,
)
from gui.dialogs.tournament_day_dialog import TournamentDayDialog
from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from gui.table.table_load import DeckCarry
from gui.window.main_event import spread_over_decks
from planner import i18n
from planner.generate.suggester import (
    PlaylistSuggester,
)
from planner.models import ALLOW_REPEAT
from shared import ask
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.generate")


class DayPlanMixin(MainWindowHost):
    """Every competition of a tournament day, into the day decks."""

    def _plan_tournament_day(self):
        """📅: generate several competitions in one go into the Tournament-day
        tab's own eight day decks (two sub-tabs of four), one deck per
        competition — fully separated from the normal working decks A–H. All
        competitions share one 'already played today' exclusion pool, so no
        song repeats anywhere across the day (Paso Doble excepted).
        Every deck it blanks or fills is one ↶ Undo step together."""
        with self._autosave_held():
            planned = self._plan_day_decks()
        if planned is not None:
            self._report_day_plan(*planned)

    def _plan_day_decks(self):
        """Ask for the day's competitions and fill the day decks with them.
        Returns what `_report_day_plan` reports, or None when nothing was
        asked for."""
        if not self.library.lib:
            return
        day_decks = self._deckset.day_decks
        old_day = [t for t in day_decks
                   if self._serialize_playlist_state(t) is not None]
        free = [t for t in day_decks if self._serialize_playlist_state(t) is None]

        style, age, cls, _dances, _rounds, use_timbre = self.cfg.get_config()
        dlg = TournamentDayDialog(
            style=style or "Latin", age=age or "Hauptgruppe", cls=cls or "S",
            pattern=self.cfg.rounds_edit.text().strip() or "6-3-2-1",
            parent=self)
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        dlg.deleteLater()
        if not accepted:
            return
        comps = dlg.competitions()
        if not comps:
            return

        used_today: set = set()   # paths played in ANY earlier competition today
        if old_day:
            ret = ask.confirm(self, "Replace day plan",
                "The Tournament-day tab still holds an earlier day plan.\n\n"
                "Replace it with the new one?", default=False)
            if ret:
                for t in old_day:
                    self._blank_deck(t)
                free = [t for t in day_decks
                        if self._serialize_playlist_state(t) is None]
            elif not free:
                return
            else:       # planned beside the kept decks: their titles are spent too
                for t in old_day:
                    self._mark_played(t.row_meta.entries(), used_today)

        # More competitions than free decks → stack several per deck (contiguous
        # chunks keep the day's order readable top-to-bottom).
        assign = spread_over_decks(free, comps)
        targets = [deck for deck, _ in assign]
        self._clear_replay_sources()

        busy = BusyDialog(self, message="📅 Planning tournament day…")
        busy.show_after(250)

        built = 0
        done = 0
        decks_used = 0
        skipped: list[str] = []
        try:
            for deck, comp_list in assign:
                parts: list[dict] = []
                for comp in comp_list:
                    c_style, c_age, c_cls = comp["style"], comp["age"], comp["cls"]
                    label = self._favorites_deck_name(c_age, c_cls, c_style)
                    busy.set_progress(done, len(comps), label)
                    QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
                    done += 1

                    dances = planner.models.DEFAULT_DANCES.get(c_style, {}).get(c_cls) or []
                    rounds = planner.models.rounds_from_pattern(comp["pattern"])
                    if not dances or not rounds:
                        skipped.append(label)
                        continue
                    try:
                        suggester = PlaylistSuggester(self.library.lib)
                        playlist = suggester.suggest(
                            c_cls, rounds, dances,
                            use_timbre=use_timbre, style=c_style,
                            exclude=used_today,
                        )
                    except Exception as exc:
                        log.warning("📅 Day plan: %s failed: %s", label, exc)
                        skipped.append(f"{label} — {exc}")
                        continue

                    # Everything just planned is spent for the REST of the day (PD may repeat).
                    self._mark_day_played(playlist, used_today)
                    parts.append({"label": label, "playlist": playlist,
                                  "dances": dances, "rounds": rounds,
                                  "cls": c_cls, "style": c_style, "age": c_age,
                                  "suggester": suggester})
                    built += 1

                if not parts:
                    continue
                decks_used += 1
                self._load_day_deck(deck, parts, use_timbre)

        finally:
            busy.finish()

        return targets, built, used_today, decks_used, skipped

    def _report_day_plan(self, targets, built, used_today, decks_used, skipped):
        """📅 Reveal the planned day decks and say what was built or skipped."""
        if built:
            self._apply_deck_view()   # reveal the 📅 Tournament-day tab
            self.grid.deck_tabs.setCurrentWidget(self.grid.day_tabs)
            self.grid.day_tabs.setCurrentWidget(self.grid.day_split)
            self.set_active_table(targets[0])
            self.cfg.save_btn.setEnabled(True)
            self._autosave_playlist()
            self._show_hints([
                i18n.t("📅 Day plan: %d competition(s) generated — %d songs locked "
                       "for the day (Paso Doble may repeat)") % (built, len(used_today))
            ])
            show_toast(self, i18n.t("📅  Planned %d competition(s) into %d deck(s)")
                        % (built, decks_used))
        if skipped:
            ask.warn(
                self, "Day plan",
                i18n.t("Skipped competition(s):") + "\n\n"
                + "\n".join(f"• {s}" for s in skipped))
        self.statusBar().showMessage(
            i18n.t("📅 Day plan: %d generated, %d skipped") % (built, len(skipped))
            if skipped else i18n.t("📅 Day plan: %d competition(s) generated") % built)

    def _mark_day_played(self, playlist, used_today):
        """Add every title of `playlist` but Paso Doble to the day's spent set."""
        for heats in playlist.values():
            for heat in heats:
                self._mark_played(heat, used_today)

    @staticmethod
    def _mark_played(entries, used_today: set):
        """The same for a plain run of titles (None: an empty slot)."""
        used_today.update(str(e.path) for e in entries
                          if e is not None and e.dance not in ALLOW_REPEAT)

    def _load_day_deck(self, deck: PlaylistTable, parts: list[dict],
                       use_timbre: bool):
        """Load one 📅 day deck with its competition(s). Each part needs:
        label, playlist, dances, rounds, cls, style, age, suggester."""
        first = parts[0]
        self.set_active_table(deck)
        # The replay belongs to the deck being replaced, not to the one that
        # had the focus when the plan started.
        self._stash_active_replay()
        self.replay_label = None
        self.replay_active = False
        self._style = first["style"]
        self.age = first["age"]
        self.dance_class = first["cls"]
        self.mode = "Favorites"
        self.ui_mode = "Favorites"
        self.theme_entries = []
        if len(parts) == 1:
            self.dances = first["dances"]
            self.suggester = first["suggester"]
            self.playlist = first["playlist"]
            self._deckset.table.load(
                first["playlist"], first["dances"], first["rounds"],
                first["cls"],
                play_cb=self._play_on_desk,
                suggester=first["suggester"],
                use_timbre=use_timbre,
                style=first["style"],
            )
            deck_label = first["label"]
        else:
            # Several competitions share this deck: union dance columns,
            # competition-prefixed round headers, per-round skip/ctx so
            # rendering, ↺ and export stay per-competition.
            merged, union, mrounds, skips, rctx = planner.models.merge_day_playlists(parts)
            self.dances = union
            self.suggester = first["suggester"]
            self.playlist = merged
            self._deckset.table.load(
                merged, union, mrounds, first["cls"],
                play_cb=self._play_on_desk,
                suggester=first["suggester"],
                use_timbre=use_timbre,
                style=first["style"],
                carry=DeckCarry(round_skip_dances=skips, round_ctx=rctx),
            )
            deck_label = "  +  ".join(p["label"] for p in parts)
        # 📅 prefix marks the deck as part of the day plan (shared no-repeat
        # pool) — otherwise it would look like an ordinary generated playlist.
        # _sanitize_filename strips it again, so export names stay clean.
        self.set_deck_name(self._deckset.table, f"📅  {deck_label}")
