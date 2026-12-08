"""📝 The speech-to-text engine: Whisper "small", one engine per platform.

Windows and Linux run faster-whisper, int8 on the CPU. A Mac runs whisper.cpp
through pywhispercpp, which uses Apple's GPU (Metal): CTranslate2, under
faster-whisper, has no Metal and stays on the CPU there (Marcel, 2026-11-30:
"Avoid faster-whisper on Mac").

Optional: the app runs without either package, and `available()` says so
before anything heavy is imported. The model ships with the planner builds
(models/<engine folder>, fetched at build time by
tools/assets/fetch_whisper_model.py). The player build has the engine but not
the model: the app downloads it into the data folder after asking
(planner.lyrics.model_fetch), and `model_dir` finds it there too.

The settings are the lyrics spike's (2026-11-30): small with greedy decoding
(beam 1) read the swear words as well as beam 5 at half the time, VAD cut
sung lines off. It runs on 8 threads, with one core always left to playback.
"""
import importlib.util
import os
import queue
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

from planner.config import APP_DIR, INSTALL_DIR


@dataclass(frozen=True)
class Engine:
    """One speech-to-text engine: the package that runs it, the folder and
    file of its model, and the tag its transcripts are stored with."""
    tag: str
    package: str
    dir_name: str
    model_file: str


# The tags are stored with every transcript, so a better model later re-runs
# only what this one made.
FASTER_WHISPER = Engine("fw-small-int8-b1", "faster_whisper", "whisper-small", "model.bin")


# suppress_nst: whisper.cpp, unlike faster-whisper, lets Whisper write
# "[Music]" over a sung track unless the non-speech tokens are suppressed.
WHISPER_CPP = Engine("wcpp-small-nst", "pywhispercpp", "whisper-small-ggml", "ggml-small.bin")


# What the Mac stored before suppress_nst. Still counts as done: redoing
# all ~6000 of them would take days.
OLD_WHISPER_CPP_TAG = "wcpp-small-greedy"


def engine_for(platform: str) -> Engine:
    return WHISPER_CPP if platform == "darwin" else FASTER_WHISPER


ENGINE = engine_for(sys.platform)


MODEL_DIR_NAME = ENGINE.dir_name


MODEL_TAG = ENGINE.tag


# A transcript either engine made counts as done on every platform: the two
# run the same Whisper small, and the analysis merged from a Mac
# (planner.music.db_merge) is not transcribed again on Windows, nor the
# other way round.
MODEL_TAGS = frozenset({FASTER_WHISPER.tag, WHISPER_CPP.tag, OLD_WHISPER_CPP_TAG})


THREADS = 8


SAMPLE_RATE = 16000


def cpu_threads(cores: int | None) -> int:
    """THREADS, but one core always stays free for playback (Marcel: "capped
    at max threads from cpu, at least 1 should be free"); never below one."""
    return max(1, min(THREADS, (cores or 1) - 1))


def download_dir(engine: Engine = ENGINE) -> Path:
    """Where the app downloads the model: the data folder, which is writable
    where the install folder is not."""
    return APP_DIR / "models" / engine.dir_name


def model_dir(engine: Engine = ENGINE) -> Path | None:
    """The model: bundled inside a frozen build, beside it or in the repo, or
    downloaded into the data folder."""
    roots = [Path(getattr(sys, "_MEIPASS", INSTALL_DIR)), INSTALL_DIR]
    for path in [root / "models" / engine.dir_name for root in roots] + [download_dir(engine)]:
        if (path / engine.model_file).is_file():
            return path
    return None


def installed() -> bool:
    """The platform's engine is installed; the model may still have to be downloaded."""
    return importlib.util.find_spec(ENGINE.package) is not None


def available() -> bool:
    """The engine installed and the model there. Cheap: nothing is imported."""
    return installed() and model_dir() is not None


def load():
    """The platform's transcriber, model loaded (planner.lyrics.worker)."""
    return WhisperCppTranscriber() if ENGINE is WHISPER_CPP else WhisperTranscriber()


class WhisperTranscriber:
    """faster-whisper. Loads the model once; `transcribe` then hands out the
    segments as the model makes them, so the loop guard can stop it mid-track."""

    model_tag = FASTER_WHISPER.tag

    def __init__(self, path: Path | None = None):
        from faster_whisper import WhisperModel  # optional, and slow to import
        path = path or model_dir(FASTER_WHISPER)
        if path is None:
            raise RuntimeError(f"Whisper model not found (models/{FASTER_WHISPER.dir_name})")
        self.model = WhisperModel(str(path), device="cpu", compute_type="int8",
                                  cpu_threads=cpu_threads(os.cpu_count()), num_workers=1,
                                  local_files_only=True)

    def transcribe(self, path, language: str | None):
        """(the segments' texts, language, its probability).
        The probability is None when `language` was given, not guessed."""
        segments, info = self.model.transcribe(str(path), language=language, beam_size=1,
                                               vad_filter=False)
        texts = (s.text for s in segments)
        return texts, info.language, None if language else info.language_probability


def decode_audio(path):
    """The track as whisper.cpp reads it: 16 kHz mono float32. Decoded with
    PyAV, which every build carries; pywhispercpp itself would call an ffmpeg
    command, and a Mac build has none bundled."""
    import av
    import numpy as np
    resampler = av.AudioResampler(format="flt", layout="mono", rate=SAMPLE_RATE)
    chunks = []
    with av.open(str(path)) as container:
        for frame in container.decode(audio=0):
            chunks += [out.to_ndarray().reshape(-1) for out in resampler.resample(frame)]
    chunks += [out.to_ndarray().reshape(-1) for out in resampler.resample(None)]
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32, copy=False)


class WhisperCppTranscriber:
    """whisper.cpp with Metal on a Mac. Loads the model once; `transcribe`
    hands out the segments as whisper.cpp makes them, and when the loop guard
    stops reading, whisper.cpp is told to stop as well."""

    model_tag = WHISPER_CPP.tag

    def __init__(self, path: Path | None = None, model_cls=None):
        if model_cls is None:
            # pywhispercpp: optional, native, installed on macOS only.
            from pywhispercpp.model import Model as model_cls  # pyright: ignore[reportMissingImports]
        path = path or model_dir(WHISPER_CPP)
        if path is None:
            raise RuntimeError(f"Whisper model not found (models/{WHISPER_CPP.dir_name})")
        self.model = model_cls(str(path / WHISPER_CPP.model_file),
                               n_threads=cpu_threads(os.cpu_count()), print_progress=False,
                               print_realtime=False, print_timestamps=False, suppress_nst=True)

    def transcribe(self, path, language: str | None):
        """(the segments' texts, language, its probability).
        The probability is None when `language` was given, not guessed."""
        audio = decode_audio(path)
        probability = None
        if not language:
            language, probability = self._detect_language(audio)
        return self._texts(audio, language), language, probability

    def _detect_language(self, audio) -> tuple[str, float]:
        """The language whisper.cpp hears, and how sure it is."""
        (language, guessed), _all = self.model.auto_detect_language(audio)
        return language, float(guessed)

    def _texts(self, audio, language: str):
        """whisper.cpp returns its segments only at the end, so it runs on a
        thread and hands each one over as it comes. Closing this generator
        (the loop guard broke off) aborts the transcription."""
        segments: queue.Queue = queue.Queue()
        stop = threading.Event()
        finished = object()

        def run():
            try:
                self.model.transcribe(audio, language=language,
                                      new_segment_callback=lambda s: segments.put(s.text),
                                      abort_callback=stop.is_set)
            except Exception as exc:  # noqa: BLE001 - raised again on the reading side
                segments.put(exc)
            finally:
                segments.put(finished)

        thread = threading.Thread(target=run, name="whisper.cpp", daemon=True)
        thread.start()
        try:
            while (item := segments.get()) is not finished:
                if isinstance(item, Exception):
                    raise item
                yield item
        finally:
            stop.set()
            thread.join()
