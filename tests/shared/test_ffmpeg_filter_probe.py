"""shared.audio.audio_probes.ffmpeg_has_filter: a failed question is asked again.

Run:  py -m unittest tests.shared.test_ffmpeg_filter_probe -v

Review 12-07 F76: a listing that timed out (ffmpeg's first start on a cold
disk, a virus scan) was cached as "no such filter", which switched the
rubberband tempo stretch off for the rest of the session.
"""
import subprocess
import unittest
from unittest import mock

from shared.audio import audio_probes

LISTING = " ... rubberband        A->A       Apply time-stretching and pitch-shifting.\n"


class FilterProbeTest(unittest.TestCase):

    def setUp(self):
        patcher = mock.patch.dict(audio_probes.filters, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        found = mock.patch.object(audio_probes, "find_ffmpeg", return_value="ffmpeg.exe")
        found.start()
        self.addCleanup(found.stop)

    # ===== Acceptance criteria =====
    def test_a_listing_that_timed_out_is_asked_again(self):
        answers = [subprocess.TimeoutExpired("ffmpeg", 10),
                   subprocess.CompletedProcess([], 0, stdout=LISTING)]
        with mock.patch.object(audio_probes.subprocess, "run", side_effect=answers):
            self.assertFalse(audio_probes.ffmpeg_has_filter("rubberband"))
            self.assertTrue(audio_probes.ffmpeg_has_filter("rubberband"))

    # ===== Core behavior =====
    def test_a_clear_answer_is_asked_once(self):
        listing = subprocess.CompletedProcess([], 0, stdout=LISTING)
        with mock.patch.object(audio_probes.subprocess, "run", return_value=listing) as run:
            audio_probes.ffmpeg_has_filter("rubberband")
            audio_probes.ffmpeg_has_filter("rubberband")
        self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
