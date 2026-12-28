"""A title that runs out of file and one that is cut (play length, 🐂 stop,
🔉↓) end the same way: player.window.main_player._on_media_status(EndOfMedia)
and _on_timed_end both go through one end of the title.

The two had drifted: the natural end bumped no play token, so callbacks still
waiting for the title just heard (the start watchdog, a LUFS answer) acted on
the next one, and it left a running 🔀 crossfade's tail playing on."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QMediaPlayer

from player.audio.between_dances import BetweenDances
from player.audio.fade_now import FadeNow
from player.audio.playback_state import PlaybackState


def _player_mixin():
    # player.window.main_player pulls in gui.dialogs, which resolves the state
    # files at import time.
    os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                          tempfile.mkdtemp(prefix="dp_title_end_"))
    from tests.player.desk_support import windowAsDesk
    return windowAsDesk()


class _Player:
    def __init__(self):
        self.calls = []

    def mediaStatus(self):
        return QMediaPlayer.MediaStatus.EndOfMedia

    def stop(self):
        self.calls.append("stop")

    def setSource(self, url):
        self.calls.append(("source", url.isEmpty()))


class _Desk:
    """A desk at the end of a title, with its collaborators recording."""

    preview = None
    _big_player = None
    resume_seek_ms = None

    def __init__(self):
        self._playback = PlaybackState()
        self._playback.path = Path(r"C:\music\waltz.mp3")
        self._playback.ready_logged = True
        self._playback.token = 7
        self.player = _Player()
        self._between = BetweenDances()
        self._between.pending = None
        self._fade_now = FadeNow()
        self.play_panel = SimpleNamespace(pd_editing=lambda: False)
        self._deckset = SimpleNamespace(all_tables=())
        self.now_playing = SimpleNamespace(setText=lambda _t: None)
        self.did = []

    def _is_playing_mode(self):
        return True

    def _ended_before_it_began(self):
        return False

    def _clear_resume(self, _path):
        pass

    def _log_song_end(self, _why):
        pass

    def _end_crossfade(self):
        self.did.append("end crossfade")

    def _stop_play_timer(self):
        self.did.append("stop timer")

    def _queue_auto_advance(self):
        self.did.append("advance")

    def _drop_played_title(self, _reason):
        pass

    def _reset_aux_play_markers(self):
        pass

    def _show_pause_status(self):
        pass

    def _cue_next_song(self):
        self.did.append("cue next")


class TitleEndTest(unittest.TestCase):

    def setUp(self):
        class Desk(_Desk, _player_mixin()):
            pass
        self.Desk = Desk

    def natural_end(self):
        d = self.Desk()
        d._on_media_status(QMediaPlayer.MediaStatus.EndOfMedia)
        return d

    def cut(self):
        d = self.Desk()
        d._on_timed_end("play length reached")
        return d

    # ===== Acceptance criteria =====

    def test_the_end_of_the_file_bumps_the_play_token_like_a_cut(self):
        self.assertEqual(self.cut()._playback.token, 8)
        self.assertEqual(self.natural_end()._playback.token, 8)

    def test_the_end_of_the_file_ends_a_running_crossfade_like_a_cut(self):
        self.assertIn("end crossfade", self.cut().did)
        self.assertIn("end crossfade", self.natural_end().did)

    # ===== Core behavior =====

    def test_both_ends_do_the_same_steps_to_the_player_and_the_desk(self):
        cut, end = self.cut(), self.natural_end()
        self.assertEqual(end.did, cut.did)
        self.assertEqual(end.player.calls, cut.player.calls)

    def test_a_crossfade_hand_over_does_not_end_the_crossfade_it_starts(self):
        d = self.Desk()
        d._on_timed_end("crossfade")
        self.assertNotIn("end crossfade", d.did)


class RepairedReplayTest(unittest.TestCase):
    """🔧 The title starts once more, from its repaired copy."""

    def desk(self, called_in_pause: bool):
        class Desk(_Desk, _player_mixin()):
            def _pv(self, _key):
                return True

            def _playing_advance(self):
                return True

            def _keep_repaired(self, _path, _copy):
                pass

            def _play_or_stop(self, path, start=True):
                # What the load takes from the pause, without the media.
                self._playback.called_in_pause = self._between.take_lead_in()

        d = Desk()
        d._playback.dance = "LW"
        d._playback.called_in_pause = called_in_pause
        return d

    def replay(self, d):
        worker = SimpleNamespace(path=d._playback.path, token=d._playback.token,
                                 backend_ms=0)
        d._on_repair_done(worker, Path("copy.mp3"))

    def test_a_dance_called_in_the_pause_is_not_called_again(self):
        d = self.desk(called_in_pause=True)
        self.replay(d)
        self.assertFalse(d._wants_start_call())

    def test_a_dance_called_at_the_misread_start_is_not_called_again(self):
        """Followup F12: named over (or before) the first bars, then the file
        ended at once, and its replay named the dance a second time."""
        d = self.desk(called_in_pause=False)
        d.announcer = SimpleNamespace(speak=lambda *_a, **_k: True)
        d.play_panel.announce_heat_only = lambda: False
        d._playing_row = lambda: (None, -1)
        d._heat_of = lambda *_a: None
        self.assertTrue(d._speak_start_call())
        self.replay(d)
        self.assertFalse(d._wants_start_call())

    def test_a_title_no_pause_came_before_still_gets_its_call(self):
        d = self.desk(called_in_pause=False)
        self.replay(d)
        self.assertTrue(d._wants_start_call())


class _Preloaded(_Player):
    """The pause before the next dance has opened the next file already."""

    def __init__(self, source: Path):
        super().__init__()
        self.url = QUrl.fromLocalFile(str(source))

    def source(self):
        return self.url

    def mediaStatus(self):
        return QMediaPlayer.MediaStatus.LoadedMedia


class LoadedMediaOfTheNextTitleTest(unittest.TestCase):
    """Review 2026-11-29: the preload's LoadedMedia came in while
    `_playback.path` still named the title that had just ended, and was
    booked to it: its ❗ "would not play" was cleared, a 🐂 stop re-armed."""

    def setUp(self):
        class Desk(_Desk, _player_mixin()):
            def _source_url(self, path):
                return QUrl.fromLocalFile(str(path))
        self.desk = Desk()
        self.old = str(self.desk._playback.path)
        self.desk._playback.failed[self.old] = "would not play"

    def test_the_next_files_load_leaves_the_old_title_alone(self):
        self.desk.player = _Preloaded(Path(r"C:\music\tango.mp3"))
        self.desk._on_media_status(QMediaPlayer.MediaStatus.LoadedMedia)
        self.assertIn(self.old, self.desk._playback.failed)

    def test_the_titles_own_load_clears_its_mark(self):
        self.desk.player = _Preloaded(self.desk._playback.path)
        self.desk._on_media_status(QMediaPlayer.MediaStatus.LoadedMedia)
        self.assertNotIn(self.old, self.desk._playback.failed)


if __name__ == "__main__":
    unittest.main()
