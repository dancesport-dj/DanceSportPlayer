"""🤖 A playlist written by an AI model: asking for it, the running log, and
loading what comes back onto a deck; plus the AI suggest dialog.

Extracted from gui/window/main_generate.py as a MainWindow mixin.
"""
import logging
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog

from gui.ai_workers import AiPlaylistWorker
from gui.dialogs import AiPlaylistDialog, AiSuggestDialog, AiTranscriptDialog
from planner import i18n
from planner.event import event_plan
from planner.generate import llm, llm_backend, llm_catalog, llm_reply
from planner.generate.suggester import PlaylistSuggester
from shared import ask
from shared.stores import save_settings

if TYPE_CHECKING:
    from gui.table.playlist_table import PlaylistTable
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.generate")


class AiPlaylistMixin(MainWindowHost):
    """🤖 AI playlists: the request, its log and the picks it returns."""

    def _generate_ai_playlist(self):
        """🤖: let an LLM assemble the playlist instead of the scoring algorithm.

        The model first sees a per-dance summary of the TSO-conform candidates
        and asks for the slices it wants, then answers with the numbers it picked
        off those rows — it can never name a track that isn't in the library. Competition mode reuses the left panel's style / class / dances
        / rounds; flat mode just asks for N tracks in playing order; wish mode hands
        it the titles the user named and lets it find them."""
        if not self.library.lib or not self.library.lib.entries:
            ask.inform(
                self, "AI playlist",
                "The library is still loading — try again in a moment.")
            return

        dlg = AiPlaylistDialog(
            self._settings, self,
            event_plan_kept=getattr(self, "event_result", None) is not None)
        code = dlg.exec()
        # A child of the window: without this every opening stays alive.
        # values() below still reads it before control returns to the loop.
        dlg.deleteLater()
        if code not in (QDialog.DialogCode.Accepted, AiPlaylistDialog.REOPEN_PLAN):
            return
        opts = dlg.values()

        self._remember_ai_options(opts)

        if code == AiPlaylistDialog.REOPEN_PLAN:
            self._show_event_compare()
            return
        if opts["mode"] == "event":
            self._plan_event(opts)
            return
        if opts["mode"] == "competition":
            style, age, cls, dances, rounds, use_timbre = self.cfg.get_config()
            if not dances:
                ask.warn(self, "No Dances",
                         "Please select at least one dance.")
                return
            if not rounds:
                ask.warn(self, "No Rounds",
                         "Enter a valid round pattern (e.g. 6-3-2-1).")
                return
            candidates = llm_catalog.competition_candidates(
                self.library.lib.entries, style, cls, dances)
            task = llm.competition_task(style, age, cls, dances, rounds,
                                        opts["brief"],
                                        opts["mode_prompts"]["competition"])
            ctx: dict[str, Any] = dict(mode="competition", style=style, age=age, dance_class=cls,
                       dances=dances, rounds=rounds, use_timbre=use_timbre)
        elif opts["mode"] == "wishes":
            if not opts["wishes"]:
                ask.inform(
                    self, "AI playlist",
                    "The wish list is empty — write the titles you want, one\n"
                    "per line or a column per dance.")
                return
            cls = None
            candidates = llm_catalog.flat_candidates(self.library.lib.entries)
            task = llm.wish_task(opts["wishes"], opts["brief"],
                                 opts["mode_prompts"]["wishes"])
            # A wish list is a flat list that the user, not the model, ordered.
            ctx = dict(mode="flat", label="\U0001f4dd Wish list")
        else:
            cls = None
            candidates = llm_catalog.flat_candidates(self.library.lib.entries)
            task = llm.flat_task(opts["count"], opts["brief"], opts["flat_kind"],
                                opts["flat_prompt"])
            ctx = dict(mode="flat", count=opts["count"])

        # What the open decks already hold. The model does not have to avoid it,
        # but it is told, so it can keep a second list off the same twenty songs.
        try:
            used_paths, _fps = self.deck_dedup_index()
        except Exception as exc:
            log.debug("🤖 Could not read the planned decks: %s", exc)
            used_paths = set()

        if not candidates:
            ask.inform(
                self, "AI playlist",
                "No candidate tracks for those settings — check the dances, the\n"
                "start class and that the library actually holds those tempos.")
            return

        self._start_ai_run(opts, task, candidates, cls, used_paths, ctx)

    def _start_ai_run(self, opts, task, candidates, cls, used_paths, ctx):
        """💬 The transcript window and the worker that asks the model."""
        ctx["candidates"] = candidates
        self._pin_ai_deck(ctx)
        self.ai_ctx = ctx
        # The exchange goes into a window of its own instead of behind a
        # spinner: two prompts, two replies and the query pass between them,
        # written down as they happen. It is not modal, so the button has to
        # be the thing that stops a second run starting on top of this one.
        previous = getattr(self, "ai_log", None)
        if previous:                      # the last run's transcript, read or not
            previous.deleteLater()
        # Deliberately parentless: an owned window gets no taskbar button on
        # Windows, so minimising it during a long run loses it for good. This
        # reference is what keeps it alive, and closeEvent takes it down.
        self.ai_log = AiTranscriptDialog()
        self.ai_log.add_step(
            "note", "Pool",
            i18n.t("%d tracks are on the table, %d of them already in an open deck.")
            % (len(candidates), len(used_paths)) if used_paths
            else i18n.t("%d tracks are on the table.") % len(candidates))
        self.ai_log.show()
        self.cfg.ai_log_btn.setVisible(True)
        self.cfg.ai_playlist_btn.setEnabled(False)
        self.ai_worker = AiPlaylistWorker(
            opts["rules"], task, candidates, opts["model"],
            opts["config_dir"], self,
            dance_class=cls, used_paths=used_paths, lib=self.library.lib)
        w = self.ai_worker
        w.step.connect(self.ai_log.add_step)
        w.done.connect(self._on_ai_playlist_done)
        w.error.connect(self._on_ai_playlist_error)
        w.cancelled.connect(self._on_ai_playlist_cancelled)
        self.ai_log.stopRequested.connect(w.cancel)
        w.finished.connect(
            lambda: self.cfg.ai_playlist_btn.setEnabled(True))
        self.statusBar().showMessage("Asking the model for a playlist…")
        w.start()

    def _remember_ai_options(self, opts):
        """The dialog's answers into the settings, for the next run."""
        # Remember rules / model / brief for the next run.
        self._settings["ai_rules"] = llm.rules_to_remember(opts["rules"])
        self._settings["ai_model"] = opts["model"]
        self._settings["ai_brief"] = opts["brief"]
        self._settings["ai_wishes"] = opts["wishes"]
        self._settings["ai_flat_count"] = opts["count"]
        self._settings["ai_flat_kind"] = opts["flat_kind"]
        # Only what differs from the shipped prompts, so a later change to them
        # still reaches everyone who never edited them.
        self._settings["ai_flat_prompts"] = {
            k: v for k, v in opts["flat_prompts"].items()
            if v.strip() != llm.FLAT_PROMPTS[k].strip()}
        shipped = {"competition": llm.COMPETITION_PROMPT, "wishes": llm.WISH_PROMPT}
        self._settings["ai_mode_prompts"] = {
            k: v for k, v in opts["mode_prompts"].items()
            if v.strip() != shipped[k].strip()}
        self._settings["ai_claude_config_dir"] = opts["config_dir"]
        ev = opts["event"]
        self._settings["ai_event_schedule"] = ev["schedule"]
        self._settings["ai_event_series"] = ev["series_name"]
        self._settings["ai_event_new_share"] = round(ev["new_share"] * 100)
        self._settings["ai_event_rare_share"] = round(ev["rare_share"] * 100)
        self._settings["ai_event_variants"] = ev["variants"]
        self._settings["ai_event_variants_offered"] = list(event_plan.PROFILE_ORDER)
        self._settings["ai_event_use_event"] = ev["use_event"]
        self._settings["ai_event_use_class"] = ev["use_class"]
        self._settings["ai_event_ai_check"] = ev["ai_check"]
        save_settings(self._settings)

    def _show_ai_log(self):
        """💬 — put the kept conversation back on screen. Closing its window
        only hides it; nothing but the next run throws it away."""
        log_dlg = getattr(self, "ai_log", None)
        if not log_dlg:
            return
        log_dlg.show()
        log_dlg.setWindowState(
            log_dlg.windowState() & ~Qt.WindowState.WindowMinimized)
        log_dlg.raise_()
        log_dlg.activateWindow()

    def _on_ai_playlist_error(self, msg: str):
        log_dlg = getattr(self, "ai_log", None)
        if log_dlg:
            log_dlg.add_step("note", "It failed", msg)
            log_dlg.finish("Failed — nothing was changed.")
        ask.error(self, "AI playlist failed", msg)
        self.statusBar().showMessage("AI playlist failed.")

    def _on_ai_playlist_cancelled(self):
        log_dlg = getattr(self, "ai_log", None)
        if log_dlg:
            log_dlg.finish("Stopped — nothing was changed.")
        self.statusBar().showMessage("AI playlist stopped.")

    def _pin_ai_deck(self, ctx: dict):
        """The deck this run belongs to, pinned NOW: `self._table` follows the
        focus and a run takes minutes, so a click on another deck while the
        model thinks must not send the answer into that deck's playlist. What
        it holds is kept too: a list worked on meanwhile is not replaced."""
        ctx["table"] = self._deckset.table
        ctx["held"] = self._serialize_playlist_state(ctx["table"])

    def _ai_answer_deck(self, ctx: dict) -> PlaylistTable | None:
        """The deck the answer goes on: the one that asked, or the first free
        one when that is playing or was changed since. None: no deck is free
        and the user wants to keep the list."""
        asked = ctx.get("table") or self._deckset.table
        if not (self._deck_on_air(asked)
                or self._serialize_playlist_state(asked) != ctx.get("held")):
            return asked
        free = next((t for t in self._deckset.decks[:self._max_decks()]
                     if self._serialize_playlist_state(t) is None
                     and not self._deck_on_air(t)), None)
        if free is not None:
            return free
        replace = ask.confirm(
            self, "AI playlist",
            i18n.t("“%s” is playing or was changed while the model was working, and "
                   "no deck is free.\n\nReplace its list with the new one?")
            % self.deck(asked).name, default=False)
        return asked if replace else None

    def _back_to_ai_deck(self, ctx: dict) -> bool:
        """Make the deck the answer goes on the active one. False when there is
        none: the answer is dropped, and that is said.

        Called only once the answer is going to be written: a run that came
        back with nothing leaves the focus where the user put it. Going
        through `_reveal_deck` stashes the deck we are leaving and brings this
        deck's own generation context back, so everything after this writes to
        that deck."""
        table = self._ai_answer_deck(ctx)
        if table is None:
            self._finish_ai_log("The list was not used — the decks were left alone.")
            self.statusBar().showMessage("The list was not used — the decks were left alone.")
            return False
        if table is not self._deckset.table:
            self._reveal_deck(table)
        return True

    def _on_ai_playlist_done(self, picks, notes: str, backend: str):
        ctx = getattr(self, "ai_ctx", None) or {}
        candidates = ctx.get("candidates") or []

        if ctx.get("mode") == "competition":
            dances, rounds = ctx["dances"], ctx["rounds"]
            grid = llm_reply.assemble_grid(picks, candidates,
                                             dances, rounds)
            filled = sum(1 for heats in grid.values() for h in heats
                         for e in h if e is not None)
            if not filled:
                ask.inform(
                    self, "AI playlist",
                    "The model answered, but none of its picks matched the\n"
                    "catalog. Try again — or lower the round count.")
                self._finish_ai_log("Nothing usable — the decks were left alone.")
                self.statusBar().showMessage("AI playlist: nothing usable.")
                return
            if not self._back_to_ai_deck(ctx):
                return
            self.suggester = PlaylistSuggester(self.library.lib)
            self._stash_active_replay()
            self.replay_label = None
            self.replay_active = False
            self._clear_replay_sources()
            self._style = ctx["style"]
            self.age = ctx["age"]
            self.dance_class = ctx["dance_class"]
            self.dances = dances
            self.playlist = grid
            self.mode = "Favorites"
            self.ui_mode = "Favorites"
            self.theme_entries = []
            self._deckset.table.load(
                grid, dances, rounds, ctx["dance_class"],
                play_cb=self._play_on_desk,
                suggester=self.suggester,
                use_timbre=ctx["use_timbre"],
                style=ctx["style"],
            )
            self.set_deck_name(
                self._deckset.table,
                self._favorites_deck_name(ctx["age"], ctx["dance_class"],
                                          ctx["style"]))
            total = sum(rc.heats for rc in rounds) * len(dances)
            head = i18n.t("🤖 %d/%d slots filled by %s") % (filled, total, backend)
        else:
            seen, entries = set(), []
            for p in picks:
                n = p["n"]
                if not (1 <= n <= len(candidates)):
                    continue
                e = candidates[n - 1]
                if seen & llm_reply.song_marks(e):
                    continue
                seen |= llm_reply.song_marks(e)
                entries.append(e)
            if not entries:
                ask.inform(
                    self, "AI playlist",
                    "The model answered, but none of its picks matched the "
                    "catalog.")
                self._finish_ai_log("Nothing usable — the decks were left alone.")
                self.statusBar().showMessage("AI playlist: nothing usable.")
                return
            if not self._back_to_ai_deck(ctx):
                return
            self.suggester = PlaylistSuggester(self.library.lib)
            self._load_flat_list(entries, ctx.get("label") or "🤖 AI playlist")
            head = i18n.t("🤖 %d tracks by %s") % (len(entries), backend)

        self.cfg.save_btn.setEnabled(True)
        # The transcript window is not modal and the deck view may be hiding
        # the very deck this just filled — bring the playlist forward, and the
        # main window with it, so a finished run is visibly finished.
        self._reveal_deck(self._deckset.table)
        self.raise_()
        self.activateWindow()
        self._show_hints([head] + ([notes] if notes else []))
        # The reasoning is the part that gets lost otherwise: everywhere else a
        # pick is just a number in a grid.
        why = llm_reply.pick_reasons(picks, candidates, notes)
        if why and getattr(self, "ai_log", None):
            self.ai_log.add_step("received", "Why these tracks", why)
        self._finish_ai_log(head)
        self.statusBar().showMessage(head)

    def _load_flat_list(self, entries: list, label: str):
        """Load `entries` onto the active deck as one flat running order."""
        self._stash_active_replay()   # keep any worked competition grid before we replace it
        self.replay_label = None
        self.replay_active = False
        self._clear_replay_sources()
        self.mode = "Theme"
        self.ui_mode = "Theme"
        self.playlist = None
        self.theme_entries = entries
        self.theme_label = label
        self.set_deck_name(self._deckset.table, label)
        self._deckset.table.load_theme(entries, label,
                               play_cb=self._play_on_desk,
                               suggester=self.suggester)
        # A flat list is a running order, not a draw — so hand the deck over
        # in ✋ free order: every row can be dragged anywhere, and a title
        # dropped in is ADDED where it lands instead of replacing what was
        # there. A theme grid would only allow a move within the same dance.
        self._deckset.table.become_player_list()
        self._refresh_mode_btn(self._deckset.table)

    def _finish_ai_log(self, message: str):
        """Stop the transcript window's bar and say how the run ended. It stays
        open — reading back what was asked is the point of it."""
        log_dlg = getattr(self, "ai_log", None)
        if log_dlg:
            log_dlg.finish(message)

    def _open_ai_dialog(self):
        if not self.library.lib:
            return
        # Seed with the first selected dance (Favorites) or the chosen theme
        dance = self.dances[0] if self.dances else None
        theme = None
        if self.cfg.get_mode() == "Theme":
            _, theme, _ = self.cfg.get_theme_config()
            dance = None
        dlg = AiSuggestDialog(
            self.library.lib, self, play_cb=self._play_on_desk,
            dance=dance, theme=theme,
            cli_model=self._settings.get("ai_model") or llm_backend.CLAUDE_MODEL,
            config_dir=(self._settings.get("ai_claude_config_dir")
                        or llm_backend.default_claude_config_dir()),
        )
        dlg.exec()
        dlg.deleteLater()     # a child of the window, holding the library
