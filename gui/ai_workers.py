#!/usr/bin/env python3
"""Background QThread workers that ask a language model: the AI playlist, the
event plan, Ask AI's plan and rating, the AI suggestions, the presenter
picture's colours and landscape, the match of the suggestions against the
library and the model list fetch.

Split off gui.workers, which keeps the scans, the database jobs and the
warm-up builder. Pure logic + signals only, no widgets.
"""

import logging
import threading

from PySide6.QtCore import QThread, Signal

from planner import i18n
from planner.event import event_plan, event_refine
from planner.generate import ask_ai, llm, llm_backend
from planner.generate.ai import (
    match_suggestions_to_library,
    openrouter_free_models,
    openrouter_models,
)

log = logging.getLogger("dancesport.workers")


class AiPlaylistWorker(QThread):
    """Asks an LLM for a playlist off the UI thread — `claude -p` can easily
    think for a couple of minutes over a 1500-track catalog.

    Emits the raw picks (catalog numbers); turning those back into MusicEntry
    rows is the window's job, since only it knows the round structure."""
    done = Signal(object, str, str)   # (picks, notes, backend)
    error = Signal(str)
    step = Signal(str, str, str)      # (role, title, text) — the live transcript
    cancelled = Signal()               # ⏹ — stopped on request, nothing to show

    def __init__(self, rules, task, candidates, model, config_dir, parent=None,
                 dance_class=None, used_paths=(), lib=None):
        super().__init__(parent)
        self.rules = rules
        self.task = task
        self.candidates = list(candidates)
        self.model = model
        self.config_dir = config_dir
        # Only used to describe a track to the model: the play count is weighted
        # for the start class, and "used" means an open deck already took it.
        self.dance_class = dance_class
        self.used_paths = set(used_paths)
        # The library's playlist index, so the model can be told which of the
        # tracks on the table have been played in the same events. Read-only
        # lookups in a dict of sets — safe to reach into from this thread.
        self.lib = lib
        self._cancel = threading.Event()

    def cancel(self):
        """Ask the run to stop. Safe from the UI thread: a `claude -p` still
        thinking is killed, a retry wait ends, no fallback is started, and a
        request to the fallback host that waits for its answer is cut off."""
        self._cancel.set()

    def run(self):
        try:
            picks, notes, backend = llm.ask_playlist(
                self.rules, self.task, self.candidates,
                model=self.model, config_dir=self.config_dir,
                dance_class=self.dance_class, used_paths=self.used_paths,
                on_step=self.step.emit,
                playlists_of=self.lib.playlists_for if self.lib else None,
                cancel=self._cancel)
            self.done.emit(picks, notes, backend)
        except llm_backend.Cancelled:
            log.info("⏹ AI playlist stopped")
            self.cancelled.emit()
        except Exception as exc:
            log.exception("🤖 AI playlist failed")
            self.error.emit(str(exc))


class AskPlanWorker(QThread):
    """✨ Ask AI, turn 1: the model reads the request and answers with a plan
    (or a question back) off the UI thread. The plan itself runs in the
    dialog's AskRunWorker, once the whole repository is loaded if it needs it."""
    done = Signal(object)              # {"plan": [...], "notes": str} or {"clarify": str}
    error = Signal(str)
    step = Signal(str, str, str)       # (role, title, text) — the conversation
    cancelled = Signal()

    def __init__(self, request, setup, parent=None):
        super().__init__(parent)
        self.request = request
        self.setup = setup
        self.stop_flag = threading.Event()

    def cancel(self):
        """Ask the run to stop; safe from the UI thread (see AiPlaylistWorker)."""
        self.stop_flag.set()

    def run(self):
        try:
            self.done.emit(ask_ai.ask_for_plan(self.request, self.setup,
                                               on_step=self.step.emit, cancel=self.stop_flag))
        except llm_backend.Cancelled:
            log.info("⏹ Ask AI stopped")
            self.cancelled.emit()
        except Exception as exc:
            log.exception("✨ Ask AI plan failed")
            self.error.emit(str(exc))


class AskRateWorker(QThread):
    """✨ Ask AI, turn 2: the model scores the result's titles. Writes the
    scores into `run.items`, so the dialog leaves the run alone meanwhile."""
    done = Signal(object, str)         # (the run, what to say about the 200 cap)
    error = Signal(str)
    step = Signal(str, str, str)
    cancelled = Signal()

    def __init__(self, run, request, setup, sound=None, lyrics=None, parent=None):
        super().__init__(parent)
        self.ask_run = run
        self.request = request
        self.setup = setup
        self.sound = sound
        self.lyrics = lyrics
        self.stop_flag = threading.Event()

    def cancel(self):
        self.stop_flag.set()

    def run(self):
        try:
            message = ask_ai.rate_items(self.ask_run, self.request, self.setup, sound=self.sound,
                                        lyrics=self.lyrics, on_step=self.step.emit, cancel=self.stop_flag)
            self.done.emit(self.ask_run, message)
        except llm_backend.Cancelled:
            log.info("⏹ Ask AI rating stopped")
            self.cancelled.emit()
        except Exception as exc:
            log.exception("✨ Ask AI rating failed")
            self.error.emit(str(exc))


class EventPlanWorker(QThread):
    """🏆 Event: plans the day's variants off the UI thread and, if asked, has
    the AI check them — one question per competition, all at once.
    `ask_again` builds one that only asks again about an earlier run."""
    done = Signal(object, object)      # (event_refine.RefineResult, cands_list)
    error = Signal(str)
    step = Signal(str, str, str)       # (role, title, text) — the live transcript
    cancelled = Signal()

    def __init__(self, lib, specs, editions, *, profiles=(), use_class=True,
                 new_share=None, rare_share=None, ask_ai=True, rules="", model="",
                 config_dir="", ask=None, similar=None, parent=None):
        super().__init__(parent)
        self.lib = lib
        self._specs = list(specs)
        self.editions = list(editions)
        self.profiles = list(profiles)
        self.use_class = use_class
        self.new_share = new_share
        self.rare_share = rare_share
        self.ask_ai = ask_ai
        self.rules = rules
        self.model = model
        self.config_dir = config_dir
        self.variants = None
        self.cands_list = None
        self.only = None
        self.ask = ask            # tests: stands in for the model
        self.similar = similar    # tests: stands in for the timbre look-up
        self._cancel = threading.Event()

    @classmethod
    def ask_again(cls, variants, cands_list, only, *, rules="", model="",
                  config_dir="", ask=None, parent=None) -> EventPlanWorker:
        """A worker that gathers and plans nothing and only asks the AI again
        about the `variants` and `cands_list` of an earlier run, for the
        competitions in `only` (the ones a rate limit held back, or the
        second round)."""
        worker = cls(None, [], [], rules=rules, model=model, config_dir=config_dir,
                     ask=ask, parent=parent)
        worker.variants, worker.cands_list, worker.only = variants, cands_list, only
        return worker

    def cancel(self):
        self._cancel.set()

    def run(self):
        try:
            cands_list = self.cands_list
            if cands_list is None:
                cands_list = []
                for spec in self._specs:
                    if self._cancel.is_set():
                        raise llm_backend.Cancelled()
                    cands_list.append(event_plan.gather_candidates(
                        self.lib, spec, self.editions, similar=self.similar,
                        use_class=self.use_class))
                self.step.emit("note", "Titles to choose from", "\n".join(
                    f"{c.spec.label}: "
                    + i18n.t("%d from this event's past years, %d from other "
                             "events' lists of the class, %d new in the archive, "
                             "%d rarely played at the class (new ones included)") % (
                        len({str(p.entry.path) for rnd in c.event
                             for picks in rnd.values() for p in picks}),
                        len({str(p.entry.path) for rnd in c.klass
                             for picks in rnd.values() for p in picks}),
                        sum(len(picks) for picks in c.new.values()),
                        sum(len(picks) for picks in c.rare.values()))
                    for c in cands_list))
            variants = self.variants
            if variants is None:
                if self._cancel.is_set():
                    raise llm_backend.Cancelled()
                variants = {p: event_plan.plan_variant(
                                cands_list, p, new_share=self.new_share,
                                rare_share=self.rare_share)
                            for p in self.profiles}
            if self.ask_ai:
                result = event_refine.refine_with_ai(
                    variants, cands_list, rules=self.rules, ask=self.ask,
                    model=self.model, config_dir=self.config_dir,
                    on_step=self.step.emit, cancel=self._cancel,
                    only=self.only)
            else:
                result = event_refine.RefineResult(variants)
            self.done.emit(result, cands_list)
        except llm_backend.Cancelled:
            log.info("⏹ event plan stopped")
            self.cancelled.emit()
        except Exception as exc:
            log.exception("🏆 event plan failed")
            self.error.emit(str(exc))


class TieredChatWorker(QThread):
    """One text question off the UI thread, through the backends in the order
    ⚙ Settings → 🤖 AI sets: the CLI and the OpenAI-compatible host, each the
    other's fallback."""
    done = Signal(str)
    error = Signal(str)

    def __init__(self, system, user, *, model, config_dir, parent=None, timeout=300,
                 host=None):
        super().__init__(parent)
        self.system, self.user = system, user
        self.model, self.config_dir, self.timeout = model, config_dir, timeout
        self.host = host

    def run(self):
        try:
            text, backend = llm._ask(self.system, self.user, model=self.model,
                                     config_dir=self.config_dir, timeout=self.timeout,
                                     host=self.host)
            log.info("🤖 AI suggestions answered\n"
                     "backend: %s", backend)
            self.done.emit(text)
        except Exception as exc:
            log.exception("🤖 AI suggestion request failed")
            self.error.emit(str(exc))


class PictureStyleWorker(QThread):
    """✨ The presenter's colours and font: one question about a picture off
    the UI thread, through the chosen CLI and the host in the set order."""
    done = Signal(str)
    error = Signal(str)
    step = Signal(str, str, str)       # (role, title, text) — the live transcript
    cancelled = Signal()

    def __init__(self, system, parts, picture, *, model, config_dir, parent=None):
        super().__init__(parent)
        self.system, self.parts, self.picture = system, parts, picture
        self.model, self.config_dir = model, config_dir
        self.stop_flag = threading.Event()

    def cancel(self):
        """Ask the run to stop; safe from the UI thread (see AiPlaylistWorker)."""
        self.stop_flag.set()

    def run(self):
        try:
            ask_text = next(p["text"] for p in self.parts if p.get("type") == "text")
            text, backend = llm.ask_about_picture(self.system, ask_text, self.parts, self.picture,
                                                  model=self.model, config_dir=self.config_dir,
                                                  cancel=self.stop_flag, on_step=self.step.emit)
            log.info("🤖 presenter colours answered\n"
                     "backend: %s", backend)
            self.done.emit(text)
        except llm_backend.Cancelled:
            log.info("⏹ presenter colours stopped")
            self.cancelled.emit()
        except Exception as exc:
            log.exception("🤖 presenter colours request failed")
            self.error.emit(str(exc))


class PictureLandscapeWorker(QThread):
    """🖼 The presenter's landscape: the picture painted again off the UI
    thread, by a script of the chosen CLI or the host's image model, in the set order."""
    done = Signal(bytes)
    error = Signal(str)
    step = Signal(str, str, str)       # (role, title, text) — the live transcript
    cancelled = Signal()

    def __init__(self, prompt, picture, references, *, image_model, check, model,
                 config_dir, parent=None):
        super().__init__(parent)
        self.prompt, self.picture, self.references = prompt, picture, references
        self.image_model, self.check = image_model, check
        self.model, self.config_dir = model, config_dir
        self.stop_flag = threading.Event()

    def cancel(self):
        """Ask the run to stop; safe from the UI thread (see AiPlaylistWorker)."""
        self.stop_flag.set()

    def run(self):
        try:
            data, backend = llm.paint_picture(
                self.prompt, self.picture, self.references, image_model=self.image_model,
                check=self.check, model=self.model, config_dir=self.config_dir,
                cancel=self.stop_flag, on_step=self.step.emit)
            log.info("🖼 presenter landscape painted\n"
                     "backend: %s", backend)
            self.done.emit(data)
        except llm_backend.Cancelled:
            log.info("⏹ presenter landscape stopped")
            self.cancelled.emit()
        except Exception as exc:
            log.exception("🖼 presenter landscape request failed")
            self.error.emit(str(exc))


class SuggestionMatchWorker(QThread):
    """Fuzzy-matches the model's suggestions against the library off the UI
    thread: a big library takes seconds."""
    done = Signal(object)
    error = Signal(str)

    def __init__(self, lib, suggestions, parent=None):
        super().__init__(parent)
        self.lib, self.suggestions = lib, suggestions

    def run(self):
        try:
            self.done.emit(match_suggestions_to_library(self.lib, self.suggestions))
        except Exception as exc:
            log.exception("🤖 Matching the AI suggestions to the library failed")
            self.error.emit(str(exc))


class OpenRouterModelsWorker(QThread):
    """Fetches the host's model list off the UI thread: all of it, or with
    `free_only` the free ones (only OpenRouter prices that list)."""
    done = Signal(object)
    error = Signal(str)

    def __init__(self, api_key, parent=None, base_url="", free_only=True):
        super().__init__(parent)
        self.key = api_key
        self.base = base_url
        self.fetch = openrouter_free_models if free_only else openrouter_models

    def run(self):
        try:
            self.done.emit(self.fetch(self.key, base_url=self.base))
        except Exception as exc:
            log.exception("🤖 Fetching the OpenRouter models failed")
            self.error.emit(str(exc))
