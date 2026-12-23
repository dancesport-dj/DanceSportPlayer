"""🏷 Writing MP3 tags asks which players hold the title: one that plays it
refuses the write, the others load the title again after it. That is the desk
holding the file, not the one in front, its crossfade's outgoing player and
the 🎧 pre-listen."""
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PySide6.QtMultimedia import QMediaPlayer

from gui.window.main_tags import TagEditMixin


def _player(path: str):
    url = SimpleNamespace(toLocalFile=lambda: path)
    return SimpleNamespace(source=lambda: url)


def _voice(path: str, pad=None):
    """A cartwall voice: at rest it keeps its file, paused, without a pad."""
    player = mock.Mock()
    player.source.return_value.toLocalFile.return_value = path
    player.playbackState.return_value = QMediaPlayer.PlaybackState.PausedState
    return SimpleNamespace(player=player, pad=pad)


def _write(*voices):
    """Write into a.mp3 with `voices` in the 🎛 pool; the write that was asked."""
    win = _window()
    win.cart_voices = SimpleNamespace(pool=list(voices))
    win.library = mock.Mock()
    win._copies_of = lambda _entry: []
    win._players_holding = lambda p: TagEditMixin._players_holding(win, p)
    win._voices_holding = lambda p: TagEditMixin._voices_holding(win, p)
    write = mock.Mock()
    with mock.patch("gui.window.main_tags.show_toast"):
        TagEditMixin._write_into_mp3(
            win, SimpleNamespace(path=Path("C:/music/a.mp3")), write, "x")
    return write


def _window(*players, tail=None, cue=None):
    """Desks with `players`; the first one's crossfade fades out `tail`."""
    desks = [SimpleNamespace(player=p, _between=SimpleNamespace(
        xfade=SimpleNamespace(player=tail if n == 0 else None)))
        for n, p in enumerate(players)]
    listen = SimpleNamespace(media_player=cue) if cue else None
    return SimpleNamespace(desks=desks, _cue_player=lambda: listen)


def _holding(win, path):
    return TagEditMixin._players_holding(win, Path(path))


class PlayerHoldingTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_it_is_the_player_of_the_desk_with_the_title(self):
        first, second = _player("C:/music/a.mp3"), _player("C:/music/b.mp3")
        self.assertEqual(_holding(_window(first, second), "C:/music/b.mp3"), [second])

    def test_a_title_no_desk_holds_has_no_player(self):
        win = _window(_player("C:/music/a.mp3"))
        self.assertEqual(_holding(win, "C:/music/c.mp3"), [])

    def test_the_title_fading_out_is_held_by_the_crossfades_player(self):
        tail = _player("C:/music/a.mp3")
        win = _window(_player("C:/music/b.mp3"), tail=tail)
        self.assertEqual(_holding(win, "C:/music/a.mp3"), [tail])

    def test_the_title_in_the_headphones_is_held_by_the_pre_listen(self):
        desk, cue = _player("C:/music/a.mp3"), _player("C:/music/a.mp3")
        self.assertEqual(_holding(_window(desk, cue=cue), "C:/music/a.mp3"), [desk, cue])

    def test_a_title_cued_on_the_desk_is_refused_while_the_headphones_play_it(self):
        state = QMediaPlayer.PlaybackState
        desk, cue = _player("C:/music/a.mp3"), _player("C:/music/a.mp3")
        desk.playbackState = lambda: state.StoppedState
        cue.playbackState = lambda: state.PlayingState
        win = mock.MagicMock()
        win._players_holding.return_value = [desk, cue]
        win._player_holding.return_value = desk
        write = mock.Mock()
        with mock.patch("gui.window.main_tags.show_toast"):
            TagEditMixin._write_into_mp3(
                win, SimpleNamespace(path=Path("C:/music/a.mp3")), write, "x")
        write.assert_not_called()

    def test_a_title_sounding_on_a_pad_is_refused(self):
        """Followup F7: the cartwall was not asked, a pad may hold a title."""
        _write(_voice("C:/music/a.mp3", pad=object())).assert_not_called()

    def test_a_pad_voice_at_rest_loads_the_title_again_after_the_write(self):
        rest, other = _voice("C:/music/a.mp3"), _voice("C:/music/b.mp3", pad=object())
        _write(rest, other).assert_called_once()
        self.assertEqual(rest.player.setSource.call_args.args,
                         (rest.player.source.return_value,))
        other.player.setSource.assert_not_called()

    # ===== Coverage and null checks =====

    def test_a_desk_without_a_player_or_a_source_is_skipped(self):
        held = _player("C:/music/a.mp3")
        win = _window(None, _player(""), held)
        self.assertEqual(_holding(win, "C:/music/a.mp3"), [held])


if __name__ == "__main__":
    unittest.main()
