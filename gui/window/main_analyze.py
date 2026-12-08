"""🔬 The analysis runs over the library: librosa, loudness, silences, PD, vocals.

Split off gui/window/main_global.py as a MainWindow mixin. Each one is a worker plus
the four things that happen to it — progress, done, cancelled, error — so they
sit together, away from what the results are then used for.
"""
import importlib.util
import logging

import planner.config
from shared import ask

HAS_MULTIMEDIA = importlib.util.find_spec("PySide6.QtMultimedia") is not None

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QMessageBox,
)

from gui.analysis_workers import (
    AudioAnalyzer,
    BackgroundAnalyzer,
    LoudnessAnalyzer,
    PdHighlightAnalyzer,
    SilenceAnalyzer,
    VocalShareAnalyzer,
)
from gui.background_bar import BackgroundAnalysisBar
from gui.common import (
    BusyDialog,
    busy_slot_taken,
    fmt_duration,
)
from gui.dialogs import app_mode_of
from gui.dialogs.lyrics_dialog import LyricsDialog
from gui.lyrics_model import ModelDownload
from gui.lyrics_pass import WHISPER_SECS_PER_TRACK, LyricsAnalyzer
from gui.workers import KID_VERDICTS, LyricsRederiveWorker
from planner import i18n
from planner.dances import Dance
from planner.lyrics import ai_check as lyrics_ai_check
from planner.lyrics import model_fetch
from planner.lyrics import store as lyrics_store
from planner.lyrics.kids import KID_COLUMN
from planner.lyrics.transcriber import download_dir as lyrics_download_dir
from planner.lyrics.transcriber import installed as lyrics_installed
from planner.lyrics.transcriber import model_dir as lyrics_model_dir
from planner.music.vocals import (
    DEMUCS_INSTALL_HINT,
    apply_vocal_shares,
    demucs_available,
    learn_instrumental_probs,
)
from shared.audio.audio_probes import find_ffmpeg

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.analyze")

# 📝 How many failed tracks the question after a lyrics run names by name.
LISTED_FAILURES = 10

# 🔬 New titles are analyzed this long after the library came up, so a window
# opened to play has had the time to start its music.
BACKGROUND_ANALYSIS_DELAY_MS = 30_000
# More than this missing is a first run, an hour or more: that stays the
# question of the 🔬 button.
BACKGROUND_ANALYSIS_MAX = 200


class AnalysisMixin(MainWindowHost):
    """🔬 Library-wide analysis runs and what they report back."""

    def _library_paths(self, dance: str | None = None) -> list:
        """Every distinct track path of the loaded library, optionally of one
        dance only — the pool every pass below is offered."""
        lib = self.library.lib
        paths, seen = [], set()
        for e in (lib.entries if lib else []):
            if dance is not None and e.dance != dance:
                continue
            if str(e.path) not in seen:
                seen.add(str(e.path))
                paths.append(e.path)
        return paths

    def _run_library_pass(self, worker, caption: str, glyph: str,
                          noun: str, unit: str, after=None) -> bool:
        """Run one analysis pass and report it: the busy dialog, the cancel
        button, the four signals and the status line every pass shows.

        Each pass used to bring its own copy of this plus a quartet of handlers
        that differed in the glyph and the noun alone. `after` is what this
        particular pass has to touch once results exist (retrain, re-filter,
        drop a session cache) — the only thing that is really per-pass.

        False when another job holds the busy slot: the worker never starts,
        and the window lets go of it.
        """
        if busy_slot_taken(self):
            worker.setParent(None)
            return False
        self._busy = BusyDialog(self, caption, cancelable=True)
        self._busy.cancel_requested.connect(worker.cancel)
        self._busy.show_after(300)

        def on_progress(done, total, errors, name, eta):
            if self._busy:
                self._busy.set_progress(done, total, glyph + " " + name, eta)
            # `noun` and `unit` stay English at the call sites — the noun is
            # also handed to ask.warn below, where the patched QMessageBox
            # static translates it — so every line asks for its own here.
            eta_txt = (i18n.t("  ~%s left") % fmt_duration(eta)
                       if eta >= 0 else "")
            self.statusBar().showMessage(
                f"{i18n.t(noun)}: {done}/{total}{eta_txt}  "
                + (i18n.t("(%s errors)") % errors if errors else ""))

        def on_done(ok, errors):
            if self._busy:
                self._busy.finish()
            if after:
                after(ok)
            self.statusBar().showMessage(
                i18n.t("%s done — %s %s") % (i18n.t(noun), ok, i18n.t(unit))
                + (i18n.t(", %s errors") % errors if errors else "")
                + ("" if ok or errors
                   else i18n.t(" (all were already cached)")))

        def on_cancelled(done_so_far):
            if self._busy:
                self._busy.finish()
            if after:
                after(done_so_far)
            self.statusBar().showMessage(
                i18n.t("%s cancelled — %s %s so far.")
                % (i18n.t(noun), done_so_far, i18n.t(unit)))

        def on_error(msg):
            if self._busy:
                self._busy.finish()
            ask.warn(self, noun,
                     i18n.t("%s failed:\n%s") % (i18n.t(noun), msg))

        worker.progress.connect(on_progress)
        worker.done.connect(on_done)
        worker.cancelled.connect(on_cancelled)
        if hasattr(worker, "error"):
            worker.error.connect(on_error)
        worker.start()
        return True

    def _analyze_audio(self, force: bool = False):
        if self._library_still_loading():
            return False
        if not self.library.lib or not self.library.cache:
            return False
        missing = [e for e in self.library.lib.entries if e.features is None]
        if not force and not missing:
            # Nothing missing → offer a full refresh (e.g. after a tempo-method change).
            if ask.confirm(
                self, "Re-analyze Audio",
                i18n.t("All %s files are already cached.\n\n"
                       "Re-analyze the whole library anyway to refresh the "
                       "measured tempo with the current method?")
                % len(self.library.lib.entries),
                default=False,
            ):
                return self._analyze_audio(force=True)
            return False
        targets = list(self.library.lib.entries) if force else missing
        # The probe decodes up to three files: seconds the first time, longer
        # on a sleeping drive, so not on the GUI thread.
        why = self._run_behind_busy(i18n.t("🔬  Checking that audio can be decoded…"),
                                    lambda _say: self._librosa_unavailable(targets))
        if why:
            ask.warn(self, "Audio analysis unavailable", why)
            return False
        eta_min = max(1, int(len(targets) * 0.8 / 60))
        # Two whole sentences rather than one with a verb slot: German puts the
        # verb at the end, so "%s files will be %s" cannot hold both readings.
        body = (i18n.t("%s files will be re-analyzed (~%s min, cached "
                       "afterwards).\n\nRun now?") if force else
                i18n.t("%s files need librosa analysis (~%s min, cached "
                       "afterwards).\n\nRun now?"))
        if not ask.confirm(
            self, "Re-analyze All Audio" if force else "Analyze Audio (Timbre)",
            body % (len(targets), eta_min),
        ):
            return False

        self.statusBar().showMessage(
            i18n.t("Audio analysis started — %s files…") % len(targets)
        )
        self._stop_background_analysis()
        self.analyzer = AudioAnalyzer(self.library.cache, targets, self, force=force)
        return self._run_library_pass(self.analyzer, "Analyzing audio (timbre)…", "🔬",
                               "Audio analysis", "files cached",
                               after=self._apply_analysis_results)

    def _schedule_background_analysis(self):
        QTimer.singleShot(BACKGROUND_ANALYSIS_DELAY_MS, self, self._analyze_new_titles)

    def _schedule_lyrics_rederive(self):
        QTimer.singleShot(BACKGROUND_ANALYSIS_DELAY_MS, self, self._rederive_lyrics)

    def _rederive_lyrics(self):
        """📝 The stored transcripts derived again if the word lists changed
        since (an update, or a database merged from another machine); the
        Kids column and the kid filter follow when it ends. The window, its
        parent, keeps the worker and waits for it at quit (_stop_workers)."""
        worker = LyricsRederiveWorker(self)
        worker.done.connect(self._on_lyrics_rederived)
        worker.start()

    def _on_lyrics_rederived(self, count: int):
        if count:
            self._refresh_kid_column()
            self.lib_browser.refilter()

    def _analyze_new_titles(self):
        """🔬 Titles added since the last run, without anyone pressing the
        button. A show comes first: nothing starts in the player-only mode or
        under music, and music starting stops it (_on_playback_state). What
        was finished by then is saved, the rest waits for the next start."""
        lib, cache = self.library.lib, self.library.cache
        if not lib or not cache or app_mode_of(self._settings) == "player":
            return
        if self.player and self.player.isPlaying():
            return
        running = (self.analyzer, self.index_analyzer)
        if any(worker and worker.isRunning() for worker in running):
            return
        missing = [e for e in lib.entries if e.features is None]
        if not missing or len(missing) > BACKGROUND_ANALYSIS_MAX:
            return
        log.info("🔬 Analyzing new titles in the background\n"
                 "titles: %s", len(missing))
        self.analyzer = BackgroundAnalyzer(cache, missing, self)
        bar = self.library.background_bar
        if bar is None:
            bar = self.library.background_bar = BackgroundAnalysisBar()
            bar.stop_requested.connect(self._stop_background_analysis)
            self.statusBar().addPermanentWidget(bar)
        bar.start(len(missing))
        self.analyzer.progress.connect(bar.set_progress)
        self.analyzer.done.connect(self._on_background_analysis_done)
        # Stopped by the music: what it finished by then counts too (the
        # retrain takes milliseconds, no hitch at the start of a dance).
        self.analyzer.cancelled.connect(lambda ok: self._on_background_analysis_done(ok, 0))
        # `finished` too: a machine that cannot decode ends the thread without
        # any of the three signals, and the bar would stay up until the next start.
        for ended in (self.analyzer.done, self.analyzer.cancelled, self.analyzer.error,
                      self.analyzer.finished):
            ended.connect(bar.finish)
        self.analyzer.start()

    def _on_background_analysis_done(self, ok: int, _errors: int):
        if ok:
            self._apply_analysis_results(ok)

    def _stop_background_analysis(self):
        """The current title still ends, at this thread's low priority; the
        cache takes writes from two threads, so whoever comes next need not
        wait for it."""
        worker = self.analyzer
        if isinstance(worker, BackgroundAnalyzer) and worker.isRunning():
            worker.cancel()

    def _apply_analysis_results(self, _ok: int):
        if self.library.lib:
            # Newly analyzed tracks now have features → give them a vocal/instr
            # probability too (and retrain on any features analyzed fresh).
            learn_instrumental_probs(self.library.lib.entries)
        self._refresh_library_status()

    def _analyze_loudness(self):
        """📊 in the Playing panel: measure every library track that has no
        cached loudness yet (whole competition library, not just the decks)."""
        if not self.library.cache:
            return False
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            ask.warn(
                self, "Analyze loudness",
                "ffmpeg was not found (neither on PATH nor the copy bundled\n"
                "with the project) — loudness cannot be measured.")
            return False
        lib = self.library.lib
        if lib is None or not lib.entries:
            ask.inform(self, "Analyze loudness",
                       "The music library is not loaded yet.")
            return False
        paths = self._library_paths()
        if not ask.confirm(self, "Analyze loudness",
                i18n.t("Measure the loudness of the whole library "
                       "(%s tracks)?\n\n"
                       "Already-measured tracks are skipped — only new "
                       "ones are\ndecoded (≈1 s each). You can cancel "
                       "anytime; results so far\nare kept.") % len(paths)):
            return False
        self.loudness_worker = LoudnessAnalyzer(self.library.cache, paths, ffmpeg, self)
        return self._run_library_pass(self.loudness_worker,
                               "Measuring loudness (EBU R128)…", "📊",
                               "Loudness analysis", "tracks measured",
                               after=lambda _ok: self._sync_loudness_available())

    def _analyze_silences(self):
        """🔇 in ⚙ Settings: probe every library track that has no cached silence
        spans yet, so playback never has to run an ffmpeg decode of its own."""
        if not self.library.cache:
            return False
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            ask.warn(
                self, "Probe silences",
                "ffmpeg was not found (neither on PATH nor the copy bundled\n"
                "with the project) — silences cannot be probed.")
            return False
        lib = self.library.lib
        if lib is None or not lib.entries:
            ask.inform(self, "Probe silences",
                       "The music library is not loaded yet.")
            return False
        paths = self._library_paths()
        todo = sum(1 for p in paths
                   if self.library.cache.get_silences(p, touch_disk=False) is None)
        if not ask.confirm(self, "Probe silences",
                i18n.t("Probe the silent stretches of the whole library "
                       "(%s tracks, %s not probed yet)?\n\n"
                       "Already-probed tracks are skipped — only new "
                       "ones are\ndecoded (≈0.3 s each). You can "
                       "cancel anytime; results so far\nare kept.")
                % (len(paths), todo)):
            return False
        self.silence_analyzer = SilenceAnalyzer(self.library.cache, paths, ffmpeg, self)
        return self._run_library_pass(self.silence_analyzer,
                               "Probing silent stretches…", "🔇",
                               "Silence probe", "tracks probed",
                               after=lambda _ok: self._repaint_silence_flags(paths))

    def _repaint_silence_flags(self, paths) -> None:
        """Re-fill the rows of every open list showing one of `paths`, so the
        red ⏱ flag appears (or clears) as soon as the probe has an answer.
        Rows are painted at load time and would otherwise keep whatever the
        spans said then — for a freshly probed library, nothing at all."""
        for table in self._deckset.all_tables:
            table.refresh_paths(paths)

    def _sync_loudness_available(self):
        """Enable the 🔊 equalize checkbox only when EVERY track currently in
        the visible playlists has a measured loudness — a half-equalized round
        would jump in level between songs."""
        if self.library.cache is None or self.library.cache.lufs_count() == 0:
            self.play_panel.set_loudness_available(False, -1)
            return
        missing = 0
        seen = set()
        for t in self._visible_deck_tables():
            for e in t.row_meta.entries():
                if str(e.path) in seen:
                    continue
                seen.add(str(e.path))
                if self.library.cache.get_lufs(e.path, touch_disk=False) is None:
                    missing += 1
        self.play_panel.set_loudness_available(missing == 0, missing)

    def _analyze_vocals(self):
        """🎙️ in ⚙ Settings: measure the Demucs vocal-stem share of every
        library track not yet in the vocals table (optional demucs install)."""
        if self._library_still_loading():
            return False
        if not self.library.cache:
            return False
        if not demucs_available():
            ask.inform(self, "Analyze vocals (Demucs)",
                       DEMUCS_INSTALL_HINT)
            return False
        lib = self.library.lib
        if lib is None or not lib.entries:
            ask.inform(self, "Analyze vocals (Demucs)",
                       "The music library is not loaded yet.")
            return False
        paths = self._library_paths()
        remaining = sum(1 for p in paths
                        if self.library.cache.get_vocal_share(p, touch_disk=False) is None)
        if not remaining:
            ask.inform(
                self, "Analyze vocals (Demucs)",
                i18n.t("All %s tracks already have a measured vocal "
                       "share.") % len(paths))
            return False
        eta_min = max(1, int(remaining * 7 / 60))
        if not ask.confirm(self, "Analyze vocals (Demucs)",
                i18n.t("Separate the vocals of %s not-yet-measured "
                       "tracks (~%s min)?\n\n"
                       "Demucs actually extracts the singing from each "
                       "track — slow\n(~7 s per track) but far more "
                       "reliable than the heuristics.\nYou can cancel "
                       "anytime; results so far are kept.")
                % (remaining, eta_min)):
            return False
        self.vocals_worker = VocalShareAnalyzer(self.library.cache, paths, self)
        return self._run_library_pass(self.vocals_worker,
                               "Separating vocals (Demucs)…", "🎙️",
                               "Vocal separation", "tracks measured",
                               after=self._apply_vocals_results)

    def _apply_vocals_results(self, _ok: int):
        """Push freshly measured shares onto the entries and re-filter the
        library browser, so the Vocal/Instr. filter reflects them right away."""
        if self.library.lib and self.library.cache:
            apply_vocal_shares(self.library.lib.entries, self.library.cache)
            self.lib_browser.set_entries(self.library.lib.entries)

    def _analyze_pd_highlights(self):
        """🐂 in the Playing panel: detect the highlights of every Paso Doble
        of the library that has none stored yet → instant arming on playback."""
        if self._library_still_loading():
            return False
        if not self.library.cache:
            return False
        lib = self.library.lib
        if lib is None or not lib.entries:
            ask.inform(self, "Analyze PD highlights",
                       "The music library is not loaded yet.")
            return False
        paths = self._library_paths("PD")
        if not paths:
            ask.inform(self, "Analyze PD highlights",
                       "No Paso Doble tracks in the library.")
            return False
        box = QMessageBox(self)
        box.setWindowTitle("Analyze PD highlights")
        box.setIcon(QMessageBox.Icon.Question)
        box.setText(
            i18n.t("Detect the highlights of every Paso Doble in the "
                   "library (%s tracks)?\n\n"
                   "Already-analyzed tracks are skipped — only new "
                   "ones are\ndecoded (a few seconds each). You can "
                   "cancel anytime;\nresults so far are kept.")
            % len(paths))
        redo = QCheckBox("Re-analyze tracks that already have highlights")
        redo.setToolTip(
            "Redo the 🐂 auto-detection for the whole library — for after the\n"
            "detector changed. Hand-set 🎯 marks are kept untouched.")
        box.setCheckBox(redo)
        box.setStandardButtons(QMessageBox.StandardButton.Yes
                               | QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec() != QMessageBox.StandardButton.Yes:
            return False
        self.pd_analyzer = PdHighlightAnalyzer(self.library.cache, paths, self,
                                                force=redo.isChecked())
        return self._run_library_pass(self.pd_analyzer,
                               "Detecting Paso Doble highlights…", "🐂",
                               "PD highlight detection", "tracks analyzed",
                               after=self._apply_pd_results)

    def _apply_pd_results(self, ok: int):
        if not ok:
            return
        # The DB moved under the session cache — drop it so the next play
        # reads the fresh marks, and re-arm the track playing right now.
        self.pd_highlights.clear()
        if self._playback.dance == Dance.PD and self._playback.path is not None:
            self._ensure_pd_highlights(self._playback.path)

    def _analyze_lyrics(self, paths: list) -> bool:
        """📝 Transcribe these tracks' lyrics (the optional faster-whisper
        add-on). A build without the model offers to download it first."""
        if self._library_still_loading() or not self.library.cache:
            return False
        if not lyrics_installed():
            ask.inform(self, "Analyze lyrics",
                       "The lyrics analysis is not available in this build.\n"
                       "It needs the faster-whisper add-on.")
            return False
        if lyrics_model_dir() is None:
            return self._download_lyrics_model(paths)
        ai_key = self._lyrics_ai_key()
        worker = LyricsAnalyzer(self.library.cache, list(paths), self, ai_key=ai_key)
        remaining = len(worker.todo())
        if not remaining:
            worker.setParent(None)
            ask.inform(self, "Analyze lyrics",
                       i18n.t("All %s tracks already have their lyrics.") % len(paths))
            return False
        text = "\n\n".join([i18n.t("Analyze the lyrics of %s tracks?") % f"{remaining:,}",
                             *self._lyrics_run_lines(worker),
                             i18n.t("You can cancel anytime; results so far are kept.")])
        if not ask.confirm(self, "Analyze lyrics", text):
            worker.setParent(None)
            return False
        return self._start_lyrics_run(worker)

    def _transcribe_again(self, path, then) -> bool:
        """📝 The lyrics dialog's "Transcribe again": Whisper on this one title,
        its transcript done or not, then `then()`, also after a cancel. False
        when no run starts (no model, another job still busy)."""
        if (self.library.cache is None or not lyrics_installed()
                or lyrics_model_dir() is None or busy_slot_taken(self)):
            return False
        # Whisper alone: the dialog asks about Jev once the new text is there.
        worker = LyricsAnalyzer(self.library.cache, [path], self, force=True)
        worker.finished.connect(then)
        return self._start_lyrics_run(worker)

    def _start_lyrics_run(self, worker) -> bool:
        # Not kept on the window (its attribute budget): the window is the
        # worker's Qt parent, which keeps it alive while it runs. `done`, not
        # the pass's `after`: that one runs on a cancel too.
        worker.done.connect(lambda _ok, _errors: self._offer_lyrics_exclude(worker))
        worker.finished.connect(self._kid_verdicts_changed)   # a cancel keeps its results too
        if worker.to_transcribe:
            return self._run_library_pass(worker, "Transcribing lyrics…", "📝",
                                          "Lyrics analysis", "tracks transcribed")
        return self._run_library_pass(worker, "Asking Jev…", "🤖",
                                      "Lyrics AI check", "tracks checked")

    def _offer_lyrics_exclude(self, worker) -> None:
        """📝 After a finished run: name the tracks it could not transcribe
        and offer to leave them out of later runs. No is the default: a
        timeout on a busy machine may not happen again."""
        cache = self.library.cache
        fps = {path: fp for path in worker.failed
               if (fp := cache.recorded_fingerprint(path))} if cache else {}
        failed = list(fps)
        if not failed:
            return
        names = "\n".join(p.stem for p in failed[:LISTED_FAILURES])
        if len(failed) > LISTED_FAILURES:
            names += "\n…"
        text = (i18n.t("%d tracks could not be transcribed:\n%s\n\n"
                       "Leave them out of later lyrics runs? Otherwise every run "
                       "tries them again. A repaired file is transcribed afresh "
                       "either way.") % (len(failed), names))
        if ask.confirm(self, "Analyze lyrics", text, default=False):
            lyrics_store.exclude([fps[p] for p in failed])

    def _download_lyrics_model(self, paths: list) -> bool:
        """📝 The speech model, downloaded once after a yes; the analysis of
        `paths` is offered again once it is there."""
        text = i18n.t("The lyrics analysis needs a speech model first: %s MB from\n"
                      "huggingface.co, downloaded once into the app's data folder.\n\n"
                      "Download it now?") % model_fetch.SIZE_MB
        if not ask.confirm(self, "Analyze lyrics", text):
            return False
        self._start_model_download(
            lambda _download: lyrics_model_dir() is not None and self._analyze_lyrics(paths))
        return True

    def _start_model_download(self, then) -> None:
        """📝 Download the speech model behind a progress bar with Cancel;
        `then(download)` runs when it stopped, whether it got there or not."""
        dlg = BusyDialog(self, i18n.t("Downloading the speech model…"), cancelable=True)
        # Parented to the window, which keeps it alive while it runs (and off
        # the window's attribute budget).
        download = ModelDownload(lyrics_download_dir(), self)
        download.progressed.connect(lambda done: self._show_model_progress(dlg, done))
        dlg.cancel_requested.connect(lambda: setattr(download, "cancelled", True))
        download.failed.connect(lambda why: download.cancelled or ask.inform(
            self, "Analyze lyrics",
            i18n.t("The speech model could not be downloaded:\n%s") % why))
        download.finished.connect(lambda: (dlg.finish(), then(download)))
        dlg.show()
        download.start()

    @staticmethod
    def _show_model_progress(dlg, done: int) -> None:
        mb = done >> 20
        dlg.set_progress(mb, model_fetch.SIZE_MB, f"{mb} / {model_fetch.SIZE_MB} MB")

    @staticmethod
    def _lyrics_ai_key() -> str | None:
        """The OpenRouter key for the Jev kid check, None to run without it."""
        return lyrics_ai_check.usable_key()

    def _ask_lyrics_too(self, pool: list) -> bool:
        """🧱 Build ALL: whether its run transcribes the lyrics as well
        (Marcel: "when i click build all indexes ask if lyrics should be
        included"). Not asked where there is nothing to transcribe."""
        if not lyrics_installed() or self.library.cache is None:
            return False
        ai_key = self._lyrics_ai_key()
        worker = LyricsAnalyzer(self.library.cache, list({e.path for e in pool}),
                                ai_key=ai_key)
        remaining = len(worker.todo())
        if not remaining:
            return False
        lines = [i18n.t("Also analyze the lyrics of %s tracks?") % f"{remaining:,}",
                 *self._lyrics_run_lines(worker),
                 i18n.t("The library search then finds what a title sings too.")]
        if lyrics_model_dir() is None:
            lines.append(i18n.t("The speech model is downloaded first: %s MB "
                                "from huggingface.co.") % model_fetch.SIZE_MB)
        return ask.confirm(self, "Build ALL caches", "\n\n".join(lines))

    @staticmethod
    def _lyrics_run_lines(worker) -> list[str]:
        """📝 What a lyrics run does, after worker.todo(): how many tracks
        Whisper transcribes here, and how many Jev reads, or that Jev is off
        (Marcel: "i want to see if it is use whisper or only jev or both")."""
        lines = []
        if worker.to_transcribe:
            # Measured in the lyrics spike: 0.1-0.2 of the play time per track.
            lines.append(i18n.t("🎙 Whisper transcribes %s tracks on this computer (~%s min), "
                                "below the priority of playback.")
                         % (f"{worker.to_transcribe:,}",
                            f"{max(1, worker.to_transcribe * WHISPER_SECS_PER_TRACK // 60):,}"))
            if worker.ai_key:
                lines.append(i18n.t("🤖 Jev then reads the new transcripts: their text "
                                    "and title go to OpenRouter (Jev)."))
        if worker.to_ask_only:
            lines.append(i18n.t("🤖 Jev only reads %s tracks transcribed before: their "
                                "text and title go to OpenRouter (Jev).")
                         % f"{worker.to_ask_only:,}")
        if not worker.ai_key and not planner.config.player_build():
            lines.append(i18n.t("🤖 Jev is off (⚙ Settings → 🤖 AI): no AI kid check."))
        return lines

    def _wire_kid_verdicts(self) -> None:
        """🧒 A Jev answer reaches the Kids column, also one that arrives after
        its lyrics dialog closed (review 2026-12-03 R1). Queued: it comes from
        the worker's thread."""
        KID_VERDICTS.stored.connect(self._kid_verdicts_changed,
                                    Qt.ConnectionType.QueuedConnection)

    def _kid_verdicts_changed(self) -> None:
        """🧒 A flag or an AI answer changed: the Kids column and a kid
        filter that is set follow it."""
        self._refresh_kid_column()
        self.lib_browser.refilter()

    def _refresh_kid_column(self) -> None:
        """🧒 Read the kid marks again and rewrite the Kids cells that changed,
        in the library and in every deck."""
        changed = KID_COLUMN.reload()
        if not changed:
            return
        self.lib_browser.refresh_kid_marks(changed)
        for table in self._deckset.all_tables:
            table.refresh_kid_marks()

    def _show_lyrics(self, path) -> None:
        """📝 One title's transcript, its hits marked (gui/dialogs/lyrics_dialog.py)."""
        cache = self.library.cache
        fp = cache.fingerprint(path) if cache else None
        found = lyrics_store.get(fp) if fp else None
        if found is None or not fp:
            ask.inform(self, "Lyrics",
                       i18n.t("No transcript of this title yet: 📝 Analyze lyrics "
                              "in ⚙ Settings makes one."))
            return
        # A flag button used to refilter the library from inside its own
        # click, while the library's right-click still waited under the
        # dialog: the table was rebuilt under those events and Qt crashed
        # (access violation, 2 click runs in 3, 2026-12-02). Queued to the
        # event loop, the refresh ran 30 runs without one; why exactly that
        # is safe is not proven.
        refresh_queued = []

        def on_changed() -> None:
            if not refresh_queued:
                refresh_queued.append(True)
                QTimer.singleShot(0, self, refreshed)

        def refreshed() -> None:
            refresh_queued.clear()
            self._kid_verdicts_changed()
        LyricsDialog(path.stem, fp, found, on_changed, self,
                     search=self.lib_browser.lyrics_search(),
                     transcribe_again=lambda then: self._transcribe_again(path, then)).exec()
