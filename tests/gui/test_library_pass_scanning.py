#!/usr/bin/env python3
"""A pass says how far its "what is left to do" check has got.

Run:  py -m unittest tests.gui.test_library_pass_scanning -v

Marcel 2026-12-06, on the Mac: "Build all caches" seemed frozen. Before a
pass measures its first track, `todo()` looks every track up in the cache,
and the lookup stats the file (10 s over 54k tracks here, more on a USB
stick). All that time the bar only pulsed, with nothing to say what it did.
Now the check emits `scanning(done, total)` as it goes, and a Cancel during
it stops the pass before anything is measured.
"""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pass_scan_"))

from PySide6.QtWidgets import QApplication

from gui import analysis_workers as aw
from gui import lyrics_pass
from tests.gui.test_library_pass_parallel import _P, _Pass, _Paths, _run


class _SerialPass(_Pass):
    """Checks the cache through the scan, like the real passes."""
    workers = 1

    def __init__(self, paths, cancel_at=None):
        super().__init__(paths, delay=0)
        self.cancel_at = cancel_at
        self.measured = []

    def todo(self):
        out = []
        for i, path in enumerate(self.scanned(), 1):
            if i == self.cancel_at:
                self.cancel()
            out.append(path)
        return out

    def measure(self, path):
        self.measured.append(path.name)
        return True


def _events(p):
    seen = []
    p.scanning.connect(lambda d, t: seen.append(("scan", d, t)))
    p.progress.connect(lambda d, t, e, n, eta: seen.append(("progress", d, t)))
    return seen


class ScanningTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _paths(self, n):
        return _Paths(_P(f"t{i}.mp3") for i in range(n))

    # ===== Acceptance criteria =====

    def test_the_check_reports_before_the_first_track_is_measured(self):
        p = _SerialPass(self._paths(3))
        seen = _events(p)
        _run(p)
        first_progress = seen.index(("progress", 1, 3))
        self.assertIn(("scan", 0, 3), seen[:first_progress])
        self.assertIn(("scan", 3, 3), seen[:first_progress])

    def test_the_bar_starts_the_measuring_at_zero(self):
        """Marcel 2026-12-08: after the check the bar stood at "3735 / 3735
        (0 left)" for seconds, until the first of eight decodes came back, and
        read as done but stuck."""
        p = _SerialPass(self._paths(3))
        seen = _events(p)
        _run(p)
        self.assertEqual(seen[seen.index(("scan", 3, 3)) + 1], ("progress", 0, 3))

    def test_a_cancel_during_the_check_measures_nothing(self):
        p = _SerialPass(self._paths(120), cancel_at=10)
        cancelled = []
        p.cancelled.connect(cancelled.append)
        _run(p)
        self.assertEqual(p.measured, [])
        self.assertEqual(cancelled, [0])

    # ===== Core behavior =====

    def test_a_long_list_reports_in_steps_not_per_track(self):
        p = _SerialPass(self._paths(120))
        seen = _events(p)
        _run(p)
        scans = [d for kind, d, _t in seen if kind == "scan"]
        self.assertEqual(scans, [0, 50, 100, 120])

    def test_every_pass_checks_through_the_scan(self):
        cache = mock.Mock()
        cache.audio_fp_keys.return_value = set()
        cache.known_fingerprint.return_value = None
        cache.recorded_fingerprint.return_value = None
        for name in ("get_silences", "get_lufs", "get_tp", "get_chroma",
                     "get_vocal_share", "get_pd_highlights"):
            getattr(cache, name).return_value = None
        paths = self._paths(2)
        passes = [aw.AudioFpAnalyzer(cache, paths),
                  aw.SilenceAnalyzer(cache, paths, "ffmpeg"),
                  aw.LoudnessAnalyzer(cache, paths, "ffmpeg"),
                  aw.ChromaAnalyzer(cache, paths, "fpcalc"),
                  aw.VocalShareAnalyzer(cache, paths),
                  aw.PdHighlightAnalyzer(cache, paths),
                  lyrics_pass.LyricsAnalyzer(cache, paths)]
        for p in passes:
            with self.subTest(cls=type(p).__name__), \
                    mock.patch.object(lyrics_pass, "store") as store:
                store.analysed.return_value = {}
                seen = _events(p)
                p.todo()
                self.assertIn(("scan", 2, 2), seen)

    def test_the_librosa_worker_passes_its_check_on(self):
        """Marcel 2026-12-06: the librosa step still checked in silence."""
        class _Cache:
            def analyze_entries(self, entries, scan_cb=None, **kw):
                scan_cb(50, 200)
                return 0, 0, False
        worker = aw.AudioAnalyzer(_Cache(), [])
        seen = []
        worker.scanning.connect(lambda d, t: seen.append((d, t)))
        worker.run()
        self.assertEqual(seen, [(50, 200)])

    def test_the_embedding_worker_passes_its_check_on(self):
        def build(entries, model, store, scan_cb=None, **kw):
            scan_cb(50, 200)
            return 0, 0, None
        worker = aw.EmbeddingIndexWorker(None, "mert", [])
        seen = []
        worker.scanning.connect(lambda d, t: seen.append((d, t)))
        with mock.patch("planner.music.embeddings.build_index", side_effect=build):
            worker.run()
        self.assertEqual(seen, [(50, 200)])

    # ===== Coverage and null checks =====

    def test_an_empty_list_reports_nothing_to_check(self):
        p = _SerialPass(_Paths())
        seen = _events(p)
        _run(p)
        self.assertEqual(seen, [("scan", 0, 0)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
