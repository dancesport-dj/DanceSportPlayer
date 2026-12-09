"""Chroma, MERT and the Demucs vocal pass read .m4a / .wma through ffmpeg too.

librosa 1.0 reads through libsndfile only. `analysis.load_audio` falls back to
the ffmpeg decode for what libsndfile cannot open, but the embedding and vocal
passes called `librosa.load` themselves: those titles failed, and since a
failure is not stored, they were tried again every run.
"""
import importlib.util
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from planner.music import analysis, embeddings, vocals


def _tone(sr: int, seconds: float):
    t = np.arange(int(sr * seconds), dtype=np.float32) / sr
    return (0.3 * np.sin(2 * np.pi * 440.0 * t)).astype(np.float32)


class _Separated(Exception):
    """The excerpt reached Demucs: decoding worked."""


class EmbedDecodeFallbackTest(unittest.TestCase):

    def unreadable_by_libsndfile(self, sr: int, seconds: float):
        """librosa refuses the file; ffmpeg decodes `seconds` of a tone at `sr`."""
        load = mock.patch.object(analysis.librosa, "load",
                                 side_effect=RuntimeError("Format not recognised"))
        ffmpeg = mock.patch.object(analysis, "fallback_decoder",
                                   return_value=_tone(sr, seconds))
        for patcher in (load, ffmpeg):
            patcher.start()
            self.addCleanup(patcher.stop)

    # ===== Acceptance criteria =====

    def test_the_chroma_descriptor_is_taken_from_the_ffmpeg_decode(self):
        self.unreadable_by_libsndfile(embeddings.CHROMA_SR, 40)
        vec = embeddings._ChromaBackend().embed_file(Path("x.m4a"))
        self.assertGreater(len(vec), 0)

    @unittest.skipUnless(vocals.demucs_available(), "the vocal pass runs on demucs")
    def test_the_vocal_excerpt_is_taken_from_the_ffmpeg_decode(self):
        model = mock.Mock(samplerate=44100)
        self.unreadable_by_libsndfile(model.samplerate, 90)
        with mock.patch.object(vocals, "_get_demucs_model", return_value=model), \
                mock.patch("demucs.apply.apply_model", side_effect=_Separated):
            with self.assertRaises(_Separated):
                vocals.measure_vocal_share(Path("x.wma"))

    # ===== Core behavior =====

    @unittest.skipUnless(importlib.util.find_spec("torch"), "MERT runs on torch")
    def test_the_mert_excerpt_is_taken_from_the_ffmpeg_decode(self):
        self.unreadable_by_libsndfile(embeddings.MERT_SR, 5)
        backend = embeddings._MertBackend()
        with mock.patch.object(backend, "_ensure_model",
                               side_effect=_Separated):
            with self.assertRaises(_Separated):
                backend.embed_file(Path("x.m4a"))


if __name__ == "__main__":
    unittest.main()
