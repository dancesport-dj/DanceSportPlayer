#!/usr/bin/env python3
"""🎵 `AudioCache.analyze_missing`: what a library load does about unanalysed files.

Run:  py -m unittest tests.planner.music.test_analyze_missing -v

Cached features go onto the entries; byte-identical copies are analysed
once; the GUI load (non-interactive) never analyses here; the CLI asks
first and gives up early without a decoder. No test took these paths;
pinned before `AudioCache` is split up.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from planner.models import MusicEntry
from planner.music import audio_cache_analysis
from planner.music.audio_cache import AudioCache
from tests.db_support import use_scratch_db


class AnalyzeMissingTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_analyze_missing_"))
        use_scratch_db(self, self.dir / "scratch.db")
        self.cache = AudioCache()
        self.cached = MusicEntry(path=self.dir / "cached.mp3", title="cached", dance="LW")
        self.new = MusicEntry(path=self.dir / "new.mp3", title="new", dance="LW")
        self.copy = MusicEntry(path=self.dir / "copy of new.mp3", title="new", dance="LW")
        self.feat = object()
        fps = {self.cached.path: "fp_c", self.new.path: "fp_n", self.copy.path: "fp_n"}
        patches = [
            mock.patch.object(audio_cache_analysis, "HAS_LIBROSA", True),
            mock.patch.object(AudioCache, "get",
                              lambda _self, p: self.feat if p == self.cached.path else None),
            mock.patch.object(AudioCache, "fingerprint", lambda _self, p: fps[p]),
            mock.patch.object(AudioCache, "analyze_entries", return_value=(1, 0, 0)),
            mock.patch.object(audio_cache_analysis, "probe_decode_backend_any", return_value=None),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def run_cli(self, answer="y", entries=None):
        entries = entries or [self.cached, self.new, self.copy]
        with mock.patch("builtins.input", return_value=answer):
            self.cache.analyze_missing(entries, interactive=True)
        return entries

    # ===== Acceptance criteria =====

    def test_the_cli_analyses_the_missing_files_once_each(self):
        entries = self.run_cli()

        AudioCache.analyze_entries.assert_called_once()
        self.assertIs(AudioCache.analyze_entries.call_args.args[0], entries)
        audio_cache_analysis.probe_decode_backend_any.assert_called_once_with([self.new.path])

    def test_a_gui_load_applies_cached_features_and_analyses_nothing(self):
        with mock.patch("builtins.input") as ask:
            self.cache.analyze_missing([self.cached, self.new], interactive=False)

        self.assertIs(self.cached.features, self.feat)
        self.assertIsNone(self.new.features)
        ask.assert_not_called()
        AudioCache.analyze_entries.assert_not_called()

    # ===== Core behavior =====

    def test_a_no_at_the_prompt_skips_the_analysis(self):
        self.run_cli(answer="n")
        AudioCache.analyze_entries.assert_not_called()

    def test_without_a_decoder_nothing_is_analysed(self):
        for why in (audio_cache_analysis.PROBE_NO_BACKEND, "decode error"):
            with self.subTest(why=why):
                audio_cache_analysis.probe_decode_backend_any.return_value = why
                with self.assertLogs("dancesport", "ERROR"):
                    self.run_cli()
                AudioCache.analyze_entries.assert_not_called()

    def test_everything_cached_asks_nothing(self):
        with mock.patch("builtins.input") as ask:
            self.cache.analyze_missing([self.cached], interactive=True)
        ask.assert_not_called()
        AudioCache.analyze_entries.assert_not_called()

    # ===== Coverage and null checks =====

    def test_without_librosa_every_entry_loses_its_features(self):
        self.cached.features = self.feat
        with mock.patch.object(audio_cache_analysis, "HAS_LIBROSA", False):
            self.cache.analyze_missing([self.cached], interactive=True)
        self.assertIsNone(self.cached.features)


if __name__ == "__main__":
    unittest.main(verbosity=2)
