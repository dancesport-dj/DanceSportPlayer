"""🏷 Writing MP3 tags asks which desk's player holds the title: that player
refuses a write while it plays and reloads the title after one. With more
than one desk that is the desk holding the file, not the one in front."""
import unittest
from pathlib import Path
from types import SimpleNamespace

from gui.window.main_tags import TagEditMixin


def _player(path: str):
    url = SimpleNamespace(toLocalFile=lambda: path)
    return SimpleNamespace(source=lambda: url)


def _window(*players):
    return SimpleNamespace(desks=[SimpleNamespace(player=p) for p in players])


def _holding(win, path):
    return TagEditMixin._player_holding(win, Path(path))


class PlayerHoldingTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_it_is_the_player_of_the_desk_with_the_title(self):
        first, second = _player("C:/music/a.mp3"), _player("C:/music/b.mp3")
        self.assertIs(_holding(_window(first, second), "C:/music/b.mp3"), second)

    def test_a_title_no_desk_holds_has_no_player(self):
        win = _window(_player("C:/music/a.mp3"))
        self.assertIsNone(_holding(win, "C:/music/c.mp3"))

    # ===== Coverage and null checks =====

    def test_a_desk_without_a_player_or_a_source_is_skipped(self):
        held = _player("C:/music/a.mp3")
        win = _window(None, _player(""), held)
        self.assertIs(_holding(win, "C:/music/a.mp3"), held)


if __name__ == "__main__":
    unittest.main()
