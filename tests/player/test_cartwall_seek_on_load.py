"""A pad's start position survives a voice that still has to open its file.

Review 2026-12-03, B6: a seek right after setSource is dropped by the backend
(the media is not open yet, see main_load's resume seek). A 🔇 skip-silence
pad on a fresh voice played its silent lead-in, and a looping bed's next
round on a fresh voice restarted at 0 instead of where its music starts.
The voice keeps the seek and performs it once its media is loaded.

Runs on a stub player that drops a seek before its media is loaded.
"""
import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_seekload_"))

from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication

from player.audio import cart_voices
from tests.player.test_cartwall_voices import _pad, _StubOutput, _StubPlayer

app = QApplication.instance() or QApplication(sys.argv)

KEY = (0, 0, 0)
LEAD_MS = 500 - cart_voices.LEAD_PREROLL_MS
LOADED = QMediaPlayer.MediaStatus.LoadedMedia


class _OpeningPlayer(_StubPlayer):
    """Like the real backend: a seek before the media is open is lost."""

    def __init__(self):
        super().__init__()
        self.loaded = False

    def setSource(self, url):
        super().setSource(url)
        self.loaded = False

    def setPosition(self, ms):
        self.calls.append(("setPosition", ms))
        if self.loaded:
            self._pos = ms

    def mediaStatus(self):
        return LOADED if self.loaded else QMediaPlayer.MediaStatus.LoadingMedia

    def load(self):
        self.loaded = True
        self.mediaStatusChanged.emit(LOADED)


def _factory():
    return _OpeningPlayer(), _StubOutput()


class SeekOnLoadTest(unittest.TestCase):

    def setUp(self):
        self.v = cart_voices.CartVoices(voices=4, factory=_factory)
        self.v.set_level(1.0)

    def tearDown(self):
        self.v.shutdown()

    # ===== Acceptance criteria =====
    def test_a_skip_silence_pad_on_a_fresh_voice_starts_at_the_music(self):
        pad = _pad(skip_silence=True)
        self.v.set_edges(pad.path, [[0.0, 0.5]])
        self.v.fire(KEY, pad)
        voice = self.v._voice_for(KEY)
        voice.player.load()
        self.assertEqual(voice.player.position(), LEAD_MS)

    def test_a_loop_round_on_a_fresh_voice_starts_where_its_music_does(self):
        self.v.set_wall_fade(1000)
        pad = _pad("bed.mp3", loop=True, duck=False, skip_silence=True)
        self.v.set_edges(pad.path, [[0.0, 0.5]])
        self.v.fire(KEY, pad)
        first = self.v._voice_for(KEY)
        first.player.load()
        first.player.setPosition(first.player.duration() - 900)
        self.v._emit_tick()
        second = self.v._voice_for(KEY)
        self.assertIsNot(second, first)
        second.player.load()
        self.assertEqual(second.player.position(), LEAD_MS)

    # ===== Core behavior =====
    def test_the_seek_is_performed_once(self):
        pad = _pad(skip_silence=True)
        self.v.set_edges(pad.path, [[0.0, 0.5]])
        self.v.fire(KEY, pad)
        voice = self.v._voice_for(KEY)
        voice.player.load()
        voice.player._pos = 4_000          # it played on
        voice.player.mediaStatusChanged.emit(QMediaPlayer.MediaStatus.BufferedMedia)
        self.assertEqual(voice.player.position(), 4_000)

    def test_a_refire_on_the_same_file_still_opening_keeps_its_seek(self):
        """R5: the voice is handed the same file again before it opened;
        the source is unchanged, but the seek still has to wait."""
        pad = _pad(skip_silence=True)
        self.v.set_edges(pad.path, [[0.0, 0.5]])
        self.v.fire(KEY, pad)
        voice = self.v._voice_for(KEY)
        self.v._finish_fade(voice)            # released before it opened
        self.v.fire(KEY, pad, tapped=False)
        self.assertIs(self.v._voice_for(KEY), voice)
        voice.player.load()
        self.assertEqual(voice.player.position(), LEAD_MS)

    def test_a_voice_already_on_the_file_seeks_at_once(self):
        pad = _pad(skip_silence=True)
        self.v.set_edges(pad.path, [[0.0, 0.5]])
        self.v.fire(KEY, pad)
        voice = self.v._voice_for(KEY)
        voice.player.load()
        self.v._finish_fade(voice)            # released, its file kept
        self.v.fire(KEY, pad, tapped=False)
        self.assertIs(self.v._voice_for(KEY), voice)
        self.assertEqual(voice.player.position(), LEAD_MS)
        self.assertIsNone(voice.pending_ms)


if __name__ == "__main__":
    unittest.main(verbosity=2)
