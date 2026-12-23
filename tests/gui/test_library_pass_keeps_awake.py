"""A library pass, and the 🔬 audio-feature analysis, keep the machine out
of idle sleep while they run.

Run:  py -m unittest tests.gui.test_library_pass_keeps_awake -v

Marcel's Mac M3, 2026-11-30: the 📝 lyrics pass, left alone overnight, did
1251 titles in eleven hours. The log showed ~15-minute silences with 10-55 s
of work between them, and each title still took 3-6 s: the Mac slept after its
idle time and its maintenance wakes did two or three titles each.
"""
import os
import sys
import tempfile
import unittest
from contextlib import contextmanager
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pass_awake_"))

from gui import analysis_workers
from gui.analysis_workers import AudioAnalyzer, LibraryPass
from planner import system_info


class _Cache:
    def save(self):
        pass


class _P:
    def __init__(self, name):
        self.name = name

    def exists(self):
        return True


class _Pass(LibraryPass):
    def __init__(self, paths, held):
        super().__init__(_Cache(), paths)
        self.held = held
        self.seen = []

    def todo(self):
        return list(self.paths)

    def measure(self, path):
        self.seen.append(self.held["on"])
        return True


class PassKeepsAwakeTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_every_title_is_measured_while_the_system_is_held_awake(self):
        held = {"on": False, "reason": None}

        @contextmanager
        def fake_hold(reason):
            held["on"], held["reason"] = True, reason
            yield
            held["on"] = False

        p = _Pass([_P("a"), _P("b"), _P("c")], held)
        with mock.patch.object(analysis_workers, "system_kept_awake", fake_hold):
            p.run()
        self.assertEqual(p.seen, [True, True, True])
        self.assertFalse(held["on"])
        self.assertEqual(held["reason"], p.label)

    def test_the_neural_index_is_built_while_the_system_is_held_awake(self):
        """Review 2026-12-22 GA4."""
        from planner.music import embeddings
        held = {"on": False}
        seen = []

        @contextmanager
        def fake_hold(reason):
            held["on"], held["reason"] = True, reason
            yield
            held["on"] = False

        def build_index(*_args, **_kwargs):
            seen.append(held["on"])
            return 1, 0, ""

        worker = analysis_workers.EmbeddingIndexWorker(None, embeddings.MODEL_CHROMA, [object()])
        with mock.patch.object(analysis_workers, "system_kept_awake", fake_hold), \
                mock.patch.object(embeddings, "build_index", build_index):
            worker.run()
        self.assertEqual(seen, [True])
        self.assertFalse(held["on"])
        self.assertEqual(held["reason"], "🧠 Chroma index")

    def test_the_audio_feature_analysis_runs_while_the_system_is_held_awake(self):
        held = {"on": False}
        seen = []

        @contextmanager
        def fake_hold(reason):
            held["on"] = True
            yield
            held["on"] = False

        class _AnalysisCache:
            def analyze_entries(self, entries, **kwargs):
                seen.append(held["on"])
                return len(entries), 0, False

        analyzer = AudioAnalyzer(_AnalysisCache(), [object(), object()])
        with mock.patch.object(analysis_workers, "system_kept_awake", fake_hold):
            analyzer.run()
        self.assertEqual(seen, [True])
        self.assertFalse(held["on"])

    # ===== Core behavior =====

    def test_a_mac_holds_the_system_but_not_the_screen_and_lets_go(self):
        proc = mock.Mock()
        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(system_info.subprocess, "Popen",
                                  return_value=proc) as popen:
            with system_info.system_kept_awake("📝 Lyrics"):
                proc.terminate.assert_not_called()
        popen.assert_called_once_with(
            ["caffeinate", "-i", "-w", str(os.getpid())])
        proc.terminate.assert_called_once_with()
        # Reaped, not left a zombie until some later Popen.
        proc.wait.assert_called_once()

    def test_a_caffeinate_that_will_not_end_does_not_break_the_block(self):
        proc = mock.Mock()
        proc.wait.side_effect = system_info.subprocess.TimeoutExpired("caffeinate", 2)
        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(system_info.subprocess, "Popen", return_value=proc):
            with system_info.system_kept_awake("📝 Lyrics"):
                pass
        proc.terminate.assert_called_once_with()

    def test_windows_holds_the_system_on_this_thread_and_lets_go(self):
        kernel32 = mock.Mock()
        kernel32.SetThreadExecutionState.return_value = 1
        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(system_info.ctypes, "WinDLL",
                                  return_value=kernel32, create=True):
            with system_info.system_kept_awake("📝 Lyrics"):
                calls = kernel32.SetThreadExecutionState.call_args_list
                self.assertEqual(calls, [mock.call(
                    system_info.ES_CONTINUOUS | system_info.ES_SYSTEM_REQUIRED)])
        self.assertEqual(kernel32.SetThreadExecutionState.call_args,
                         mock.call(system_info.ES_CONTINUOUS))

    def test_a_system_that_refuses_still_runs_the_block(self):
        ran = []
        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(system_info.subprocess, "Popen",
                                  side_effect=OSError("no caffeinate")):
            with system_info.system_kept_awake("📝 Lyrics"):
                ran.append(True)
        self.assertEqual(ran, [True])

    # ===== Coverage and null checks =====

    def test_other_systems_run_the_block_without_a_hold(self):
        ran = []
        with mock.patch.object(sys, "platform", "linux"):
            with system_info.system_kept_awake("📝 Lyrics"):
                ran.append(True)
        self.assertEqual(ran, [True])


if __name__ == "__main__":
    unittest.main(verbosity=2)
