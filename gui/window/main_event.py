"""🏆 Event: a whole day planned from its history — asking for the plan, the
side-by-side comparison of its variants, and laying the chosen one onto the
decks.

Extracted from gui/window/main_generate.py as a MainWindow mixin.
"""
import time
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer

from gui.ai_workers import EventPlanWorker
from gui.dialogs import AiTranscriptDialog
from gui.dialogs.event_compare import EventCompareDialog
from planner import i18n
from planner.event import event_plan, event_refine
from planner.event.competition import competition_age
from planner.generate.suggester import PlaylistSuggester
from planner.music.similarity import SoundAlike
from planner.settings_defaults import setting
from shared import ask
from shared.widgets import show_toast

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


def spread_over_decks(decks: list, items: list) -> list[tuple]:
    """(deck, items) pairs: one item per deck, or contiguous chunks of several
    when there are more items than decks — the day's order stays readable."""
    n_decks = min(len(decks), len(items))
    base, rem = divmod(len(items), n_decks)
    sizes = [base + 1] * rem + [base] * (n_decks - rem)
    it = iter(items)
    return [(deck, [next(it) for _ in range(size)])
            # Fewer sizes than decks when there are fewer items: the rest stay empty.
            for deck, size in zip(decks, sizes, strict=False)]


class EventPlanMixin(MainWindowHost):
    """🏆 Event plans: the run, the comparison and the decks it fills."""

    def _plan_event(self, opts: dict):
        """Plan the pasted day's variants, the AI checking them if asked."""
        ev = opts["event"]
        if not ev["specs"]:
            ask.inform(
                self, "Event plan",
                "No competition could be read from the schedule. Each line\n"
                "needs a class, a style (STD/LAT) or its dances in brackets,\n"
                "and the heats per round, e.g.  'HGR S STD 3-2-1'.")
            return
        if not ev["variants"]:
            ask.inform(self, "Event plan",
                       "Tick at least one variant to plan.")
            return
        editions = (event_plan.past_editions(ev["series"], before_year=ev["year"])
                    if ev["use_event"] and ev["series"] else [])
        if editions:
            history = ", ".join(d.name for d in editions)
        elif ev["use_event"]:
            history = i18n.t("no earlier edition found — the class lists carry the plan")
        else:
            history = i18n.t("not used")
        self._drop_event_retry()      # it asks by the kept plan's numbers
        self._event_run(
            EventPlanWorker(self.library.lib, ev["specs"], editions,
                            profiles=ev["variants"], use_class=ev["use_class"],
                            new_share=ev["new_share"], rare_share=ev["rare_share"],
                            ask_ai=ev["ai_check"],
                            rules=opts["rules"], model=opts["model"],
                            config_dir=opts["config_dir"],
                            similar=self._event_sound(), parent=self),
            i18n.t("%d competitions. Earlier editions: %s")
            % (len(ev["specs"]), history), opts)

    def _drop_event_retry(self):
        """Forget the question that waits for the AI's limit, if there is one."""
        timer = getattr(self, "event_retry", None)
        if timer is not None:
            timer.stop()
            timer.deleteLater()
        self.event_retry = None

    def _event_sound(self) -> SoundAlike:
        """Timbre, groove and — where its index is built — the chroma cover
        match: a sound-alike must be close in all of them."""
        from planner.music import embeddings as ae
        store = self._embedding_store()
        chroma = (lambda e: store.recorded(e.path, ae.MODEL_CHROMA)) if store else None
        return SoundAlike(self.library.lib, chroma=chroma)

    def _continue_event_plan(self, only: list[int]):
        """Ask the AI again about `only`, starting from the plan as it stands."""
        timer = getattr(self, "event_retry", None)
        # An AI playlist run shares the transcript window: starting now would
        # delete it and put two runs side by side.
        busy = [getattr(self, "event_worker", None), getattr(self, "ai_worker", None)]
        if any(w is not None and w.isRunning() for w in busy):
            if timer is not None:           # still busy: try again shortly
                timer.start(5 * 60 * 1000)
            return
        if timer is not None:
            timer.stop()
        opts = self.event_opts
        self._event_run(
            EventPlanWorker.ask_again(self.event_result.variants, self.event_cands, only,
                                      rules=opts["rules"], model=opts["model"],
                                      config_dir=opts["config_dir"], parent=self),
            i18n.t("Asking again about: %s") % ", ".join(
                self.event_cands[i].spec.label for i in only), opts)

    def _event_run(self, worker, intro: str, opts: dict):
        """Start an event worker with its own transcript window. `opts`: what
        it was started with; the kept plan's stay until it is done."""
        worker.opts = opts
        previous = getattr(self, "ai_log", None)
        if previous:
            previous.deleteLater()
        self.ai_log = AiTranscriptDialog()
        self.ai_log.add_step("note", "Event", intro)
        self.ai_log.show()
        self.cfg.ai_log_btn.setVisible(True)
        self.cfg.ai_playlist_btn.setEnabled(False)
        self.event_worker = worker
        compare = getattr(self, "event_compare", None)
        if compare is not None:             # no edits while the AI is asked
            compare.set_busy(True)
            worker.finished.connect(lambda: compare.set_busy(False))
        worker.step.connect(self.ai_log.add_step)
        worker.done.connect(self._on_event_plan_done)
        worker.error.connect(self._on_ai_playlist_error)
        worker.cancelled.connect(self._on_ai_playlist_cancelled)
        self.ai_log.stopRequested.connect(worker.cancel)
        worker.finished.connect(
            lambda: self.cfg.ai_playlist_btn.setEnabled(True))
        self.statusBar().showMessage("🏆 Planning the event…")
        worker.start()

    def _on_event_plan_done(self, result, cands_list):
        self.event_result = result
        self.event_cands = cands_list
        self.event_opts = self.event_worker.opts
        if getattr(self, "ai_log", None):
            self.ai_log.add_step("note", "The plan",
                                  event_refine.describe_result(result, cands_list))
        head = i18n.t("🏆 %d competitions planned in %d variants") % (
            len(cands_list), len(result.variants))
        self._finish_ai_log(head)
        self.statusBar().showMessage(head)
        self._show_event_compare()
        if result.pending:
            self._offer_event_wait(result)

    def _offer_event_wait(self, result):
        """The AI's limit held competitions back: wait for it and go on."""
        delay = event_refine.retry_delay(result.reset_at, time.time())
        names = ", ".join(self.event_cands[i].spec.label for i in result.pending)
        ret = ask.confirm(self, "Event plan",
            i18n.t("The AI's limit held back: %s\n\n%s\n\n"
                   "Wait and ask again by itself in %d minutes?")
            % (names, result.limit, max(1, round(delay / 60))))
        if not ret:
            return
        self._drop_event_retry()            # one waiting question at a time
        timer = self.event_retry = QTimer(self)
        timer.setSingleShot(True)
        pending = list(result.pending)
        timer.timeout.connect(lambda: self._continue_event_plan(pending))
        timer.start(delay * 1000)
        self.statusBar().showMessage(
            i18n.t("🏆 Asking the AI again at %s")
            % time.strftime("%H:%M", time.localtime(time.time() + delay)))

    def _show_event_compare(self):
        """The kept plan side by side — opened once, then brought up to date."""
        dlg = getattr(self, "event_compare", None)
        if dlg is None:
            dlg = self.event_compare = EventCompareDialog(
                self.event_result, self.event_cands, self,
                play_cb=self.prehear, seek_cb=self.prehear_seek)
            dlg.continueRequested.connect(self._continue_event_plan)
            dlg.applyRequested.connect(self._apply_event_plan)
            dlg.prehearing.connect(self._on_event_prehear)
            dlg.tablesReplaced.connect(self._rehome_preview)
        else:
            dlg.set_result(self.event_result, self.event_cands)
        # show() and raise_() leave a minimized window down — the answer to
        # asking again would go into a window nobody sees.
        dlg.setWindowState(dlg.windowState() & ~Qt.WindowState.WindowMinimized)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def _on_event_prehear(self, table, row: int, title: str):
        """A cell of the event plan plays: the decks' ▶/■ go back, and the
        mini player comes up below its row, as for the library pane."""
        if self._cue_wanted():
            # 🎧 Pre-listening: the decks play on, their ■ stays.
            self._reset_aux_play_markers(keep=self.event_compare)
            self._show_cue_view(table, row, title)
            return
        for t in self._deckset.all_tables:
            t.on_playback_stopped()
        self._reset_aux_play_markers(keep=self.event_compare)
        if (self.preview and setting(self._settings, "preview_player")
                and not self._is_playing_mode()):
            self.preview.show_for(table, row, title)

    def _rehome_preview(self):
        """The event plan's tables are about to be deleted — the mini player
        sitting in one of their viewports would be deleted with them."""
        dlg = getattr(self, "event_compare", None)
        cue = self._cue_player()
        for view in (self.preview, cue.view if cue is not None else None):
            if view and dlg is not None and dlg.isAncestorOf(view):
                view.hide()
                view.setParent(None)

    def _apply_event_plan(self, profiles: list[str]):
        """📅 The event plan into the day decks, each competition as its tab
        chose (`profiles[i]`): a deck per competition, several sharing one
        when there are more than eight."""
        old_day = [t for t in self._deckset.day_decks
                   if self._serialize_playlist_state(t) is not None]
        if old_day:
            ret = ask.confirm(self, "Replace day plan",
                "The Tournament-day tab still holds an earlier day plan.\n\n"
                "Replace it with the new one?", default=False)
            if not ret:
                return
        with self._autosave_held():
            assign = self._fill_event_decks(profiles, old_day)
        ev = self.event_opts["event"]
        if ev["series_name"]:
            self._set_day_tab_title(f"{ev['series_name']} {ev['year']}")
        self._apply_deck_view()   # reveal the 📅 Tournament-day tab
        self.grid.deck_tabs.setCurrentWidget(self.grid.day_tabs)
        self.grid.day_tabs.setCurrentWidget(self.grid.day_split)
        self.set_active_table(assign[0][0])
        self.cfg.save_btn.setEnabled(True)
        self._autosave_playlist()
        names = {i18n.t(event_plan.PROFILE_NAMES.get(p, p)) for p in profiles}
        show_toast(self, i18n.t("🏆  %s: %d competitions into %d deck(s)")
                    % (" + ".join(sorted(names)), len(profiles), len(assign)))

    def _fill_event_decks(self, profiles: list[str], old_day: list) -> list:
        """Blank the old day decks and load each competition's variant into
        the day decks; returns which deck got which competitions."""
        for t in old_day:
            self._blank_deck(t)
        parts = [{"label": c.spec.label, "playlist": c.playlist(),
                  "dances": c.spec.dances, "rounds": c.rounds,
                  "cls": c.spec.dance_class, "style": c.spec.style,
                  "age": competition_age(c.spec), "suggester": PlaylistSuggester(self.library.lib)}
                 for c in (self.event_result.variants[p][i]
                           for i, p in enumerate(profiles))]
        self._clear_replay_sources()
        use_timbre = self.cfg.get_config()[-1]
        assign = spread_over_decks(self._deckset.day_decks, parts)
        for deck, deck_parts in assign:
            self._load_day_deck(deck, deck_parts, use_timbre)
        return assign
