"""📝 The lyrics pass: transcribe the chosen library tracks, one at a time, in
the transcriber's own process (planner.lyrics.worker), and
store what comes back (planner.lyrics.store). With the AI tab's lyrics
check on, each transcript then goes to Jev (planner.lyrics.ai_check).

Not in gui/analysis_workers.py: the pass needs the optional faster-whisper
add-on, and its modules are imported only once a run starts. Every build
ships the engine and the word lists; the player build downloads the model
first (gui.lyrics_model).
"""
import logging
import time
from pathlib import Path

from gui.analysis_workers import LibraryPass
from planner.lyrics import ai_check, store, transcriber

log = logging.getLogger("dancesport.lyrics")


# How long one track may take before the transcriber counts as hung: three
# times the track's length, and never less than this floor (a 3-minute title
# takes about 40 s, the model load before the first one more).
MIN_TRACK_WAIT_SECS = 20 * 60


TRACK_WAIT_FACTOR = 3


# What one track takes, until this run has timed one of its own: Whisper on
# a 3-minute title, and Jev's answer on a transcript made before.
WHISPER_SECS_PER_TRACK = 40
JEV_SECS_PER_TRACK = 2


# The run report's reason for a track the transcriber died or hung on, apart
# from one it could not read (LyricsAnalyzer.fail_hint).
CRASHED_HINT = "the transcriber crashed or hung on it"


def track_secs(path: Path) -> float | None:
    """The track's length from its header, None when it cannot be read."""
    from planner.music.parsing import read_duration
    return float(read_duration(path)) or None


def track_wait(path: Path) -> float:
    secs = track_secs(path)
    return max(MIN_TRACK_WAIT_SECS, TRACK_WAIT_FACTOR * secs) if secs else MIN_TRACK_WAIT_SECS


def _needs_whisper(model: str, status: str) -> bool:
    """Not transcribed by this platform's engine yet, or it failed: the file
    may have been fixed."""
    return model not in transcriber.MODEL_TAGS or status == store.STATUS_FAILED


def _worth_keeping(lyrics) -> bool:
    """Read before by some engine, or skipped by its name: a later attempt
    that fails must not take its place."""
    return lyrics is not None and lyrics.status in (
        store.STATUS_OK, store.STATUS_LOOP, store.STATUS_SKIPPED)


def _sung(status: str, derived: dict | None) -> bool:
    """A transcript worth the AI's look: one came out, and it is not an
    instrumental."""
    return (status in (store.STATUS_OK, store.STATUS_LOOP)
            and derived is not None and not derived.get("instrumental"))


def _log_track(path: Path, lyrics, seconds: float) -> None:
    """One line per track: the run log writes every 5 % only, which is hours
    apart at ~40 s a track (Marcel: "by transcribing lyrics i dont get
    updated log entries?")."""
    derived = lyrics.derived or {}
    log.info("📝 Lyrics transcribed\n"
             "file: %s\n"
             "status: %s\n"
             "language: %s\n"
             "words: %s\n"
             "time: %.0f s", path.name, lyrics.status, derived.get("lang", "?"),
             derived.get("words", 0), seconds)


class LyricsAnalyzer(LibraryPass):
    """Transcribes the tracks this model has not done yet. A track whose
    status is failed is tried again: the file may have been fixed.

    With `ai_key`, a sung transcript Jev has not checked yet is checked too,
    the ones made in an earlier run included: switching the check on later
    must not need 40 hours of transcribing again.

    With `force`, every track is transcribed again, done or not: the 📝 dialog's
    "Transcribe again" for a transcript another engine made (the Mac's)."""
    save_every = 1
    fail_hint = "the lyrics could not be transcribed, see the log"
    label = "📝 Lyrics"
    # One: the model spreads one track over its own threads already, and a
    # second process would hold a second copy of it.
    workers = 1

    def __init__(self, cache, paths: list, parent=None, ai_key: str | None = None,
                 force: bool = False):
        super().__init__(cache, paths, parent)
        self.proc = None
        self.ai_key = ai_key
        self.force = force
        # How many of todo() need the transcriber (Whisper), for the time
        # estimate, and how many only Jev, their transcript made before.
        # Known up front when forced, so the run is named for Whisper at once.
        self.to_transcribe = len(paths) if force else 0
        self.to_ask_only = 0
        # (tracks, seconds) this run spent so far, per kind, for eta().
        self.transcribed = [0, 0.0]
        self.asked_only = [0, 0.0]
        # The tracks this run could not transcribe, for the question after it
        # (MainWindow._offer_lyrics_exclude), and those the transcriber died on.
        self.failed: list[Path] = []
        self.crashed: set[Path] = set()

    def todo(self) -> list:
        if self.force:
            self.to_transcribe, self.to_ask_only = len(self.paths), 0
            return list(self.paths)
        done = store.analysed()
        derived = store.derived_all() if self.ai_key else {}
        checked = store.ai_all() if self.ai_key else {}
        out = []
        self.to_transcribe = self.to_ask_only = 0
        for path in self.scanned():
            fp = self.cache.recorded_fingerprint(path)
            model, status = done.get(fp, ("", "")) if fp is not None else ("", "")
            if _needs_whisper(model, status):
                out.append(path)
                self.to_transcribe += 1
            elif (fp is not None and self.ai_key and _sung(status, derived.get(fp))
                  and checked.get(fp, ("",))[0] != ai_check.MODEL):
                out.append(path)
                self.to_ask_only += 1
        return out

    def measure(self, path: Path) -> bool:
        fp = self.cache.fingerprint(path)
        if fp is None:
            return False
        started = time.monotonic()
        lyrics = store.get(fp)
        needs_whisper = (self.force or lyrics is None
                         or _needs_whisper(lyrics.model, lyrics.status))
        try:
            return self._measure(path, fp, lyrics, needs_whisper)
        finally:
            spent = self.transcribed if needs_whisper else self.asked_only
            spent[0] += 1
            spent[1] += time.monotonic() - started

    def eta(self, done: int, total: int, elapsed: float) -> float:
        """A Whisper track takes ~40 s, a track only for Jev ~2: each kind
        left counts at its own average so far (Marcel: "the progressbar thinks
        everything need whisper analzed")."""
        return (self._left(self.to_transcribe, self.transcribed, WHISPER_SECS_PER_TRACK)
                + self._left(self.to_ask_only, self.asked_only, JEV_SECS_PER_TRACK))

    @staticmethod
    def _left(planned: int, spent: list, guess: float) -> float:
        count, secs = spent
        return max(0, planned - count) * (secs / count if count else guess)

    def _measure(self, path: Path, fp: str, lyrics, needs_whisper: bool) -> bool:
        from planner.lyrics.client import LyricsProcess, WorkerError
        if needs_whisper:
            before = lyrics
            if self.proc is None:
                if self._cancel:       # cancel() had no process to kill yet
                    return False
                self.proc = LyricsProcess()
                try:
                    self.proc.start()  # WorkerError: no model; the run reports it
                except (WorkerError, OSError, ValueError):
                    if not self._cancel:   # else cancel() killed it while it loaded
                        raise
                if self._cancel:
                    return False
            started = time.monotonic()
            try:
                lyrics = self.proc.analyse(path, timeout=track_wait(path))
            except (WorkerError, OSError, ValueError) as exc:
                if self._cancel:       # cancel() killed the process under us
                    return False
                lyrics = self._process_died(path, exc)
            _log_track(path, lyrics, time.monotonic() - started)
            if lyrics.status == store.STATUS_FAILED and _worth_keeping(before):
                log.warning("📝 Lyrics: the title keeps the transcript made before\n"
                            "file: %s", path)
                return False
            store.put(fp, lyrics)
            # Jev's answer read the old text; a damaged row lost its own.
            if before is None or before.text != lyrics.text:
                store.drop_ai(fp)
        self._ai_check(fp, lyrics, path.stem)
        if lyrics.status == store.STATUS_FAILED:
            self.failed.append(path)
            return False
        return True

    def _failure(self, path: Path) -> tuple[bool, str]:
        counts, why = super()._failure(path)
        return counts, (CRASHED_HINT if counts and path in self.crashed else why)

    def _process_died(self, path: Path, exc: Exception) -> store.Lyrics:
        """The transcriber died on `path`: that track is stored as failed and
        the next one gets a fresh process. Ending the pass instead left the
        track without a row, so every later run died on the same file again."""
        log.warning("📝 Lyrics: the transcriber died on a track, going on with the next\n"
                    "file: %s\n"
                    "error: %s", path, exc)
        if self.proc is not None:
            self.proc.close()
        self.proc = None
        self.crashed.add(path)
        return store.Lyrics(text="", model=transcriber.MODEL_TAG, status=store.STATUS_FAILED,
                            derived={"error": str(exc), "crashed": True})

    def _ai_check(self, fp: str, lyrics, title: str) -> None:
        """Ask Jev about a sung transcript and its title. A failed request
        leaves the track unchecked for the next run; a bad key or no credits
        stops asking."""
        if not self.ai_key or not _sung(lyrics.status, lyrics.derived):
            return
        if store.ai_model(fp) == ai_check.MODEL:
            return
        try:
            answers = ai_check.ask(self.ai_key, lyrics.text, title)
        except ai_check.AiCheckStop as exc:
            log.warning("📝🤖 Lyrics AI check stopped for this run\nerror: %s", exc)
            self.ai_key = None
            return
        except ai_check.AiCheckError as exc:
            log.warning("📝🤖 Lyrics AI check failed for one track\nerror: %s", exc)
            return
        store.put_ai(fp, ai_check.MODEL, answers)

    def cancel(self):
        super().cancel()
        # The track in progress may take a minute: kill it, don't wait for it.
        # Read once: the pass's thread drops a dead process in _process_died.
        proc = self.proc
        if proc is not None:
            proc.close()

    def run(self):
        try:
            super().run()
        finally:
            if self.proc is not None:
                self.proc.close()
