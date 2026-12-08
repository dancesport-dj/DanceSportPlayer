#!/usr/bin/env python3
"""📝 One speech-to-text engine per platform: faster-whisper on Windows and
Linux, whisper.cpp (Metal) on a Mac.

Run:  py -m unittest tests.planner.lyrics.test_transcriber_engines -v

Marcel, 2026-11-30: "Avoid faster-whisper on Mac: Its underlying engine
(CTranslate2) does not support Apple's GPU/Metal". The whisper.cpp adapter is
tested against a fake pywhispercpp Model; whether Metal really runs can only
be checked on the Mac (`Model.system_info()`).
"""
import tempfile
import threading
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

from planner.lyrics import transcriber


class FakeSegment:
    def __init__(self, text):
        self.text = text


class FakeModel:
    """pywhispercpp.model.Model as the adapter uses it."""
    instances: list = []

    def __init__(self, model, **params):
        self.model = model
        self.params = params
        self.calls = []
        FakeModel.instances.append(self)

    def auto_detect_language(self, media):
        return ("de", 0.875), {"de": 0.875, "en": 0.1}

    def transcribe(self, media, language=None, new_segment_callback=None, abort_callback=None):
        self.calls.append(language)
        for text in (" Eins", " Zwei"):
            new_segment_callback(FakeSegment(text))
        return []


class EndlessModel(FakeModel):
    """Sings forever until it is told to stop, like a looping transcript."""
    aborted = False

    def transcribe(self, media, language=None, new_segment_callback=None, abort_callback=None):
        while not abort_callback():
            new_segment_callback(FakeSegment(" la"))
        EndlessModel.aborted = True
        return []


def _model_dir(root: Path) -> Path:
    path = root / transcriber.WHISPER_CPP.dir_name
    path.mkdir()
    (path / transcriber.WHISPER_CPP.model_file).write_bytes(b"ggml")
    return path


class EngineChoiceTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_mac_runs_whisper_cpp(self):
        self.assertIs(transcriber.engine_for("darwin"), transcriber.WHISPER_CPP)
        self.assertEqual(transcriber.WHISPER_CPP.package, "pywhispercpp")

    def test_windows_and_linux_keep_faster_whisper(self):
        for platform in ("win32", "linux"):
            with self.subTest(platform=platform):
                self.assertIs(transcriber.engine_for(platform), transcriber.FASTER_WHISPER)

    # ===== Core behavior =====
    def test_the_windows_tag_is_unchanged(self):
        """Changing it would transcribe every stored Windows transcript again."""
        self.assertEqual(transcriber.FASTER_WHISPER.tag, "fw-small-int8-b1")

    def test_both_engines_transcripts_count_as_done(self):
        self.assertEqual(transcriber.MODEL_TAGS,
                         {transcriber.FASTER_WHISPER.tag, transcriber.WHISPER_CPP.tag,
                          "wcpp-small-greedy"})

    def test_each_engine_has_its_own_model_folder(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(transcriber, "INSTALL_DIR", Path(tmp)), \
                mock.patch.object(transcriber, "APP_DIR", Path(tmp) / "data"):
            models = Path(tmp) / "models"
            models.mkdir()
            _model_dir(models)
            self.assertIsNotNone(transcriber.model_dir(transcriber.WHISPER_CPP))
            self.assertIsNone(transcriber.model_dir(transcriber.FASTER_WHISPER))


class WhisperCppTranscriberTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = _model_dir(Path(tmp.name))
        patcher = mock.patch.object(transcriber, "decode_audio",
                                    return_value=np.zeros(16000, dtype=np.float32))
        patcher.start()
        self.addCleanup(patcher.stop)

    def make(self, model_cls=FakeModel):
        return transcriber.WhisperCppTranscriber(self.dir, model_cls=model_cls)

    # ===== Acceptance criteria =====
    def test_the_segments_come_back_with_the_guessed_language(self):
        texts, language, probability = self.make().transcribe("a.mp3", None)
        self.assertEqual(list(texts), [" Eins", " Zwei"])
        self.assertEqual((language, probability), ("de", 0.875))

    def test_a_given_language_is_not_guessed(self):
        tr = self.make()
        texts, language, probability = tr.transcribe("a.mp3", "es")
        list(texts)
        self.assertEqual((language, probability), ("es", None))
        self.assertEqual(tr.model.calls, ["es"])

    def test_closing_the_texts_stops_whisper_cpp(self):
        """The loop guard stops reading; whisper.cpp must not go on singing."""
        EndlessModel.aborted = False
        texts, _lang, _prob = self.make(EndlessModel).transcribe("a.mp3", "en")
        self.assertEqual(next(texts), " la")
        texts.close()
        self.assertTrue(EndlessModel.aborted)
        self.assertFalse(any(t.name == "whisper.cpp" for t in threading.enumerate()))

    # ===== Core behavior =====
    def test_the_model_loads_quietly_on_the_free_cores(self):
        tr = self.make()
        self.assertEqual(tr.model.model, str(self.dir / "ggml-small.bin"))
        self.assertEqual(tr.model.params["n_threads"],
                         transcriber.cpu_threads(transcriber.os.cpu_count()))
        for flag in ("print_progress", "print_realtime", "print_timestamps"):
            self.assertIs(tr.model.params[flag], False)

    def test_whisper_cpp_may_not_write_music_over_the_words(self):
        """Without it the Mac stored [Music] for sung tracks (2-10 Naked)."""
        self.assertIs(self.make().model.params["suppress_nst"], True)

    def test_an_engine_error_reaches_the_reader(self):
        class Broken(FakeModel):
            def transcribe(self, media, **kwargs):
                raise RuntimeError("whisper failed")
        texts, _lang, _prob = self.make(Broken).transcribe("a.mp3", "en")
        with self.assertRaisesRegex(RuntimeError, "whisper failed"):
            list(texts)

    def test_its_transcripts_carry_the_whisper_cpp_tag(self):
        self.assertEqual(self.make().model_tag, transcriber.WHISPER_CPP.tag)

    # ===== Coverage and null checks =====
    def test_without_the_model_it_says_which_folder(self):
        with mock.patch.object(transcriber, "model_dir", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "whisper-small-ggml"):
                transcriber.WhisperCppTranscriber(model_cls=FakeModel)


class DecodeAudioTest(unittest.TestCase):

    def test_a_stereo_track_becomes_16k_mono_float(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tone.wav"
            tone = (np.sin(np.arange(44100) / 10) * 8000).astype(np.int16)
            with wave.open(str(path), "wb") as out:
                out.setnchannels(2)
                out.setsampwidth(2)
                out.setframerate(44100)
                out.writeframes(np.repeat(tone, 2).tobytes())
            audio = transcriber.decode_audio(path)
        self.assertEqual(audio.ndim, 1)
        self.assertEqual(audio.dtype, np.float32)
        self.assertAlmostEqual(len(audio), 16000, delta=200)
        self.assertLess(np.abs(audio).max(), 1.0)


if __name__ == "__main__":
    unittest.main()
