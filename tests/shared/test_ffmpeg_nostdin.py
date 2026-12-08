"""🎚️ Every ffmpeg probe leaves the parent's stdin alone (#20.11).

Launched from a console, an ffmpeg that inherits stdin can read the keys typed
there, and on a Unix terminal stop on SIGTTIN, so the probe sat until its
timeout and reported "probe failed". `-nostdin` keeps it off the input.
"""
import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from player.audio import announce
from shared.audio import audio_probes as ap


class NoStdinTest(unittest.TestCase):

    def setUp(self):
        folder = Path(tempfile.mkdtemp(prefix="dp_nostdin_"))
        self.clip = folder / "clip.mp3"
        self.clip.write_bytes(b"ID3")
        self.calls = []

        def fake(args, *a, **kw):
            self.calls.append(list(args))
            return mock.MagicMock(returncode=1, stdout="", stderr="",
                                  communicate=lambda timeout=None: ("", ""))

        for target in ("subprocess.run", "subprocess.Popen"):
            patch = mock.patch(target, side_effect=fake)
            patch.start()
            self.addCleanup(patch.stop)

    def _asked(self, call):
        with contextlib.suppress(Exception):    # the fake process answers nothing useful
            call()
        self.assertEqual(len(self.calls), 1)
        return self.calls[0]

    def _probes(self):
        return {
            "loudness": lambda: ap.measure_loudness("ffmpeg", self.clip),
            "pcm": lambda: _with_ffmpeg(lambda: ap.decode_pcm_mono(self.clip)),
            "silences": lambda: ap.detect_silences("ffmpeg", self.clip),
            "lead silence": lambda: ap.detect_lead_silence("ffmpeg", self.clip),
            "tail silence": lambda: ap.detect_tail_silence("ffmpeg", self.clip),
            "hard end": lambda: ap.detect_hard_end("ffmpeg", self.clip),
            "noise floor": lambda: ap.measure_noise_floor("ffmpeg", self.clip),
            "announcement trim": lambda: announce._silencedetect("ffmpeg", self.clip),
        }

    def test_each_probe_says_nostdin(self):
        for name, probe in self._probes().items():
            with self.subTest(name):
                self.calls.clear()
                self.assertIn("-nostdin", self._asked(probe))

    def test_each_probe_opens_local_files_only(self):
        """Review 2026-11-29: a file named .mp3 can hold an HLS or concat
        playlist whose lines are URLs, and ffmpeg follows them. The input
        whitelist keeps every probe on local files."""
        for name, probe in self._probes().items():
            with self.subTest(name):
                self.calls.clear()
                args = self._asked(probe)
                self.assertIn("-protocol_whitelist", args)
                at = args.index("-protocol_whitelist")
                self.assertEqual(args[at + 1], "file")
                self.assertLess(at, args.index("-i"))


def _with_ffmpeg(call):
    with mock.patch.object(ap, "find_ffmpeg", return_value="ffmpeg"):
        return call()


if __name__ == "__main__":
    unittest.main()
