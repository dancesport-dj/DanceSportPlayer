"""🎧 A wishlist title is pre-listened like one in the library pane.

Marcel 2026-12-06: "Currently I can't pre hear a wishlist title. I would
like to be able to check music for not in library". ▶ on a wishlist row
stays the hall's music; the row menu's 🎧 Pre-listen plays the title on the
pre-listen player with its mini player under the row, as ▶ in the 📚 pane
does. Picked again while it plays, it stops.

Run:  .venv\\Scripts\\python.exe -m unittest tests.gui.window.test_wishlist_prelisten -v
"""
import unittest
from pathlib import Path
from unittest import mock

from gui.window.main_libpane import LibraryPaneMixin

SONG = Path("C:/music/request.mp3")


def _window(cue_path=None):
    win = mock.Mock()
    win._cue_player.return_value = mock.Mock(path=cue_path)
    return win


class WishlistPrelistenTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_a_row_is_heard_on_the_pre_listen_player_with_its_mini_player(self):
        win = _window()
        table = object()
        LibraryPaneMixin._prehear_list_row(win, table, 3, SONG)
        win.prehear.assert_called_once_with(SONG, always=True)
        win._show_cue_view.assert_called_once_with(table, 3, SONG.stem)

    # ===== Core behavior =====

    def test_the_title_already_pre_listened_stops(self):
        win = _window(cue_path=SONG)
        LibraryPaneMixin._prehear_list_row(win, object(), 3, SONG)
        win.prehear.assert_called_once_with(None, always=True)
        win._show_cue_view.assert_not_called()

    def test_another_title_takes_the_pre_listen_over(self):
        win = _window(cue_path=Path("C:/music/other.mp3"))
        LibraryPaneMixin._prehear_list_row(win, object(), 3, SONG)
        win.prehear.assert_called_once_with(SONG, always=True)

    def test_the_panes_give_their_stop_back(self):
        win = _window()
        table = object()
        LibraryPaneMixin._prehear_list_row(win, table, 3, SONG)
        win._reset_aux_play_markers.assert_called_once_with(keep=table)

    # ===== Coverage and null checks =====

    def test_without_a_pre_listen_player_it_still_asks_prehear(self):
        win = _window()
        win._cue_player.return_value = None
        LibraryPaneMixin._prehear_list_row(win, object(), 0, SONG)
        win.prehear.assert_called_once_with(SONG, always=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
