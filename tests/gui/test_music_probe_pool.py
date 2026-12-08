#!/usr/bin/env python3
"""The Check-music drop tab runs its ffmpeg probes side by side.

Run:  py -m unittest tests.gui.test_music_probe_pool -v

With 🔇 on, every uncached track costs a 2-3 s noise probe, and borderline
short ones a silence probe on top. Run one after the other on the GUI thread,
20 tournament lists (741 probes) took over half an hour. The probes now run on
a small pool while the check walks the tracks in order. A barrier the fake
probes must pass together proves they overlap; a serial run would break it.
"""

import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

import gui.window.main_music as main_music
from gui.window.drop_probes import DropProbes
from gui.window.main_music import MusicCheckMixin
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])


class _Cache:
    def __init__(self):
        self.noise = {}
        self.silences = {}
        self.saves = 0

    def get_noise_floor(self, path, touch_disk=True):
        return self.noise.get(str(path))

    def put_noise_floor(self, path, floor_db):
        self.noise[str(path)] = floor_db

    def get_silences(self, path, touch_disk=True):
        return self.silences.get(str(path))

    def put_silences(self, path, spans):
        self.silences[str(path)] = spans

    def save(self):
        self.saves += 1


class _Host(QWidget, MusicCheckMixin):
    MIN_PLAY_SECS = 105
    _check_noise = True

    def __init__(self, durations):
        super().__init__()
        self._settings = {}
        self.library = SimpleNamespace(lib=object(), cache=_Cache(),
                                       drop_probes=DropProbes())
        self.durations = durations
        self.seen = []

    def _external_entry(self, path):
        return SimpleNamespace(path=path, duration=self.durations[path.name])

    def track_issues(self, e, probe_silence=True, in_final=False):
        # What the real one asks for, minus the tempo / length rules.
        dur = int(e.duration)
        self.seen.append((e.path.name, self._track_noise_floor(e),
                          self._track_silences(e, dur)))
        return []


class ProbePoolTest(unittest.TestCase):

    def _run(self, durations, barrier_parties):
        host = _Host(durations)
        self.addCleanup(reap_widget, host)
        barrier = threading.Barrier(barrier_parties, timeout=3)

        def meet():
            try:
                barrier.wait()
                return True
            except threading.BrokenBarrierError:
                return False

        def noise(ffmpeg, p):
            return -60.0 if meet() else None

        def silences(ffmpeg, p):
            return [[0.0, 2.5]] if meet() else None

        tracks = [Path(f"C:/t/{n}") for n in durations]
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"), \
                mock.patch.object(main_music, "measure_noise_floor", noise), \
                mock.patch.object(main_music, "detect_silences", silences):
            box = host._dropped_music_results(tracks, lambda d, t: None)
        self.addCleanup(reap_widget, box)
        return host

    def test_noise_probes_overlap(self):
        host = self._run({"a.mp3": 200, "b.mp3": 200, "c.mp3": 200}, 3)
        self.assertEqual(host.seen, [("a.mp3", -60.0, None),
                                     ("b.mp3", -60.0, None),
                                     ("c.mp3", -60.0, None)])
        self.assertEqual(len(host.library.cache.noise), 3)

    def test_silence_probes_overlap_with_noise(self):
        # A borderline-short track gets both probes; all four meet at once.
        host = self._run({"a.mp3": 100, "b.mp3": 100}, 4)
        self.assertEqual(host.seen, [("a.mp3", -60.0, [[0.0, 2.5]]),
                                     ("b.mp3", -60.0, [[0.0, 2.5]])])
        self.assertEqual(host.library.cache.silences,
                         {str(Path("C:/t/a.mp3")): [[0.0, 2.5]],
                          str(Path("C:/t/b.mp3")): [[0.0, 2.5]]})

    def test_open_deck_probes_overlap(self):
        # The open-deck tab of Check music probes the same way.
        host = _Host({})
        self.addCleanup(reap_widget, host)
        host.BEATS_PER_BAR = {}
        songs = [SimpleNamespace(entry=SimpleNamespace(
                     path=Path(f"C:/t/{n}.mp3"), duration=200, bpm=0, dance="",
                     features=None, title=n),
                     round_name="Vorrunde", tier="") for n in "abc"]
        table = SimpleNamespace(row_meta=SimpleNamespace(songs=lambda: songs))
        host._checkable_deck_tables = lambda: [table]
        host.deck = lambda t: SimpleNamespace(name="Deck")
        host._playlist_structure_findings = lambda t: []
        barrier = threading.Barrier(3, timeout=3)

        def noise(ffmpeg, p):
            try:
                barrier.wait()
                return -60.0
            except threading.BrokenBarrierError:
                return None

        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"), \
                mock.patch.object(main_music, "measure_noise_floor", noise):
            host._compute_music_suspects(lambda d, t, n: None)
        self.assertEqual([s[1] for s in host.seen], [-60.0, -60.0, -60.0])


class DropProbeTest(unittest.TestCase):
    """Review P7: a drop's probes ran ffmpeg inline on the GUI thread."""

    def test_a_drop_probes_off_the_gui_thread_and_reports_when_done(self):
        host = _Host({})
        self.addCleanup(reap_widget, host)
        release = threading.Event()
        threads = []

        def noise(ffmpeg, p):
            threads.append(threading.current_thread())
            release.wait(5)
            return -60.0

        entries = [SimpleNamespace(path=Path(f"C:/t/{n}.mp3"), duration=200) for n in "ab"]
        done = []
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"), \
                mock.patch.object(main_music, "measure_noise_floor", noise):
            host.probe_tracks_later(entries, lambda: done.append(True))
            self.assertEqual(done, [], "the drop waited for the probes")
            release.set()
            for _ in range(500):   # until the pool is done; no time is asserted
                if done:
                    break
                QTest.qWait(10)
        self.assertEqual(done, [True])
        self.assertNotIn(threading.main_thread(), threads)
        self.assertEqual(sorted(host.library.cache.noise.values()), [-60.0, -60.0])
        # Probed once: the live marks don't decode the same files again inline.
        with mock.patch.object(main_music, "measure_noise_floor") as inline:
            host.library.cache.noise.clear()
            host._track_noise_floor(entries[0])
        inline.assert_not_called()

    def wait_for(self, done):
        for _ in range(500):   # until the pool is done; no time is asserted
            if done:
                return
            QTest.qWait(10)

    def test_a_file_replaced_at_the_same_path_is_probed_again(self):
        # Review W5: the tried set held bare paths and was never cleared.
        folder = Path(tempfile.mkdtemp(prefix="dp_probe_replaced_"))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        song = folder / "a.mp3"
        song.write_bytes(b"old" * 100)
        host = _Host({})
        self.addCleanup(reap_widget, host)
        done = []
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"), \
                mock.patch.object(main_music, "measure_noise_floor", return_value=None):
            host.probe_tracks_later([SimpleNamespace(path=song, duration=200)],
                                    lambda: done.append(True))
            self.wait_for(done)
        song.write_bytes(b"new, longer content" * 100)
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"), \
                mock.patch.object(main_music, "measure_noise_floor",
                                  return_value=-60.0) as inline:
            self.assertEqual(host._track_noise_floor(SimpleNamespace(path=song)), -60.0)
        inline.assert_called_once()

    def test_a_cache_that_fails_to_store_still_reports_the_drop_done(self):
        host = _Host({})
        self.addCleanup(reap_widget, host)
        host.library.cache.put_noise_floor = mock.Mock(side_effect=OSError("locked"))
        done = []
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"), \
                mock.patch.object(main_music, "measure_noise_floor", return_value=-60.0), \
                self.assertLogs("dancesport.gui.music", "WARNING"):
            host.probe_tracks_later([SimpleNamespace(path=Path("C:/t/a.mp3"), duration=200)],
                                    lambda: done.append(True))
            self.wait_for(done)
        self.assertEqual(done, [True])

    def test_a_second_drop_of_a_file_still_decoding_starts_no_second_decode(self):
        host = _Host({})
        self.addCleanup(reap_widget, host)
        release = threading.Event()
        decodes = []

        def noise(ffmpeg, p):
            decodes.append(p)
            release.wait(5)
            return -60.0

        entry = SimpleNamespace(path=Path("C:/t/a.mp3"), duration=200)
        done = []
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"), \
                mock.patch.object(main_music, "measure_noise_floor", noise):
            host.probe_tracks_later([entry], lambda: done.append(1))
            host.probe_tracks_later([entry], lambda: done.append(2))
            release.set()
            for _ in range(500):   # until the first drop is done; no time is asserted
                if 1 in done:
                    break
                QTest.qWait(10)
        self.assertEqual(decodes, [Path("C:/t/a.mp3")])
        self.assertEqual(sorted(done), [1, 2])

    def test_a_second_drop_of_a_file_still_decoding_waits_for_that_decode(self):
        """W5 recheck: the second drop started no decode of its own and
        reported done at once, before the first decode was cached. Its marks
        ran without the result, and the file counted as tried, so they did not
        decode it inline either: the second drop's toast missed its issues."""
        host = _Host({})
        self.addCleanup(reap_widget, host)
        release = threading.Event()

        def noise(ffmpeg, p):
            release.wait(5)
            return -60.0

        entry = SimpleNamespace(path=Path("C:/t/a.mp3"), duration=200)
        cached_at_done = []
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"), \
                mock.patch.object(main_music, "measure_noise_floor", noise):
            host.probe_tracks_later([entry], lambda: None)
            host.probe_tracks_later([entry], lambda: cached_at_done.append(
                dict(host.library.cache.noise)))
            self.assertEqual(cached_at_done, [], "the second drop did not wait")
            release.set()
            self.wait_for(cached_at_done)
        self.assertEqual(cached_at_done, [{str(Path("C:/t/a.mp3")): -60.0}])

    def test_a_drop_with_the_noise_check_off_leaves_the_noise_untried(self):
        """Review 2026-12-04: the drop marked every file as tried, also for a
        probe it never ran. With 🔇 turned on after the drop, the live marks
        skipped the noise floor of the dropped files for the whole session."""
        host = _Host({})
        self.addCleanup(reap_widget, host)
        host._check_noise = False
        entry = SimpleNamespace(path=Path("C:/t/a.mp3"), duration=300)
        host.probe_tracks_later([entry], lambda: None)
        host._check_noise = True
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"),                 mock.patch.object(main_music, "measure_noise_floor",
                                  return_value=-60.0) as inline:
            self.assertEqual(host._track_noise_floor(entry), -60.0)
        inline.assert_called_once()

    def test_a_long_file_dropped_leaves_its_silences_untried(self):
        # Too long to be probed for silences by the drop: a later check that
        # finds it borderline after all (a shorter minimum) still probes it.
        host = _Host({})
        self.addCleanup(reap_widget, host)
        host._check_noise = False
        entry = SimpleNamespace(path=Path("C:/t/a.mp3"), duration=400)
        host.probe_tracks_later([entry], lambda: None)
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"),                 mock.patch.object(host, "_check_min_secs", return_value=360),                 mock.patch.object(main_music, "detect_silences",
                                  return_value=[[0.0, 1.0]]) as inline:
            self.assertEqual(host._track_silences(entry, 400), [[0.0, 1.0]])
        inline.assert_called_once()

    def test_nothing_to_probe_reports_at_once(self):
        host = _Host({})
        self.addCleanup(reap_widget, host)
        host._check_noise = False
        done = []
        host.probe_tracks_later([SimpleNamespace(path=Path("C:/t/a.mp3"), duration=300)],
                                lambda: done.append(True))
        self.assertEqual(done, [True])


class ProbeStartTest(unittest.TestCase):
    """Review 2026-12-03 (Marcel, 2026-12-04: fix it): starting the probes
    asked the cache with a fingerprint per track, a stat and maybe a whole-file
    hash, on the GUI thread, all of them before the first progress tick. The
    start now goes by the fingerprints on record; a file changed since then
    is still probed, inline, by track_issues."""

    def _lookups(self, entries):
        host = _Host({})
        self.addCleanup(reap_widget, host)
        asked = []
        cache = host.library.cache
        for name in ("get_noise_floor", "get_silences"):
            real = getattr(cache, name)
            setattr(cache, name, lambda p, touch_disk=True, real=real:
                    asked.append(touch_disk) or real(p, touch_disk))
        pool = mock.Mock()
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"):
            jobs = host._submit_probes(pool, entries)
        return asked, jobs, cache

    # ===== Acceptance criteria =====

    def test_starting_the_probes_touches_no_file(self):
        asked, jobs, _cache = self._lookups(
            [SimpleNamespace(path=Path(f"C:/t/{n}.mp3"), duration=100) for n in "ab"])
        self.assertEqual(len(jobs), 2)
        self.assertEqual(asked, [False] * 4)      # noise and silence, two tracks

    # ===== Core behavior =====

    def test_a_track_measured_before_is_not_probed_again(self):
        host = _Host({})
        self.addCleanup(reap_widget, host)
        host.library.cache.noise[str(Path("C:/t/a.mp3"))] = -70.0
        with mock.patch.object(main_music, "find_ffmpeg", return_value="ffmpeg"):
            self.assertEqual(host._submit_probes(
                mock.Mock(), [SimpleNamespace(path=Path("C:/t/a.mp3"), duration=200)]), {})


if __name__ == "__main__":
    unittest.main()
