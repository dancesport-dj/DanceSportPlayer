#!/usr/bin/env python3
"""📝 The real transcriber, end to end: the model loads from a folder without
any download, and a file goes through its decoder (slow, optional).

Run:  py -m unittest tests.planner.lyrics.test_lyrics_real_model -v

Skipped unless faster-whisper is installed and the model is there: bundled
under models/whisper-small, or a folder named in DANCEPLAYLIST_TEST_WHISPER_MODEL
(the dev .venv has neither). This is the test that found faster-whisper
1.2.1 calling av.open(metadata_errors=...), which PyAV 19 no longer takes.
"""
import importlib.util
import os
import tempfile
import unittest
import wave
from pathlib import Path

from planner.lyrics import analysis, transcriber
from planner.lyrics.store import STATUS_OK


def _model() -> Path | None:
    env = os.environ.get("DANCEPLAYLIST_TEST_WHISPER_MODEL")
    return Path(env) if env else transcriber.model_dir()


@unittest.skipUnless(importlib.util.find_spec("faster_whisper") and _model(),
                     "faster-whisper or the Whisper model is not installed")
class RealModelTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_silent_file_is_transcribed_as_nothing(self):
        path = Path(tempfile.mkdtemp(prefix="dp_lyrics_real_")) / "quiet.wav"
        with wave.open(str(path), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(16000)
            out.writeframes(bytes(16000 * 2 * 3))
        got = analysis.analyse(path, transcriber.WhisperTranscriber(_model()))
        self.assertEqual(got.status, STATUS_OK)
        self.assertEqual(got.model, transcriber.MODEL_TAG)
        self.assertLess(got.derived["words"], 8)


if __name__ == "__main__":
    unittest.main()
