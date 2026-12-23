"""▶ comes back on a pre-heard title that ran to its end by itself.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.dialogs.test_preview_ends -v

REVIEW 2026-12-22 (DB7): the dialogs drew their ▶/■ only on a click of their
own, so a title that had ended kept its ■, and the next click "stopped" it
instead of playing it again.
"""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_preview_ends_"))

from PySide6.QtWidgets import QPushButton, QWidget

from gui.dialogs.duplicate_dialog import DuplicateResolveDialog
from gui.dialogs.duplicate_titles_dialog import DuplicateTitlesDialog
from gui.dialogs.kid_titles_dialog import COL_PLAY, KidTitle, KidTitlesDialog
from gui.dialogs.promote_swap_dialog import PromoteSwapDialog
from gui.dialogs.similar_dialog import SimilarTracksDialog
from gui.window.main_decks import DeckLayoutMixin
from planner.lyrics import kids
from planner.models import MusicEntry
from tests.qt_test_support import qapp, reap_widget


def _entry(name: str) -> MusicEntry:
    return MusicEntry(path=Path(f"C:/m/{name}.mp3"), title=name, dance="LW", duration=150)


ONE, TWO = _entry("One"), _entry("Two")


class _Window(QWidget):
    """The main window as far as a preview sees it. The real report of a stop
    runs, over a player that is only a name."""
    _reset_aux_play_markers = DeckLayoutMixin._reset_aux_play_markers

    def __init__(self):
        super().__init__()
        self.now: Path | None = None
        self.played: list = []

    def play(self, path):
        self.played.append(path)
        self.now = path

    def prehear_sounding(self):
        return self.now

    deck_sounding = prehear_path = deck_path = prehear_sounding

    def end(self, sounding=None):
        """The player stopped; `sounding` is what plays all the same."""
        self.now = sounding
        self._reset_aux_play_markers()


class PreviewEndsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def dialogs(self, win):
        """Each dialog with the ▶ button of ONE."""
        swap = PromoteSwapDialog(TWO, [(1, ONE)], win, play_cb=win.play)
        yield swap, swap.table.cellWidget(0, 0).findChild(QPushButton)
        rows = [KidTitle(ONE.path, kids.FINE, "✅", "Kids")]
        table = KidTitlesDialog("🧒", lambda: rows, prehear=win.play,
                                prehearing=lambda p: p == win.now, show_lyrics=win.play,
                                changed=lambda: None, parent=win)
        yield table, table.table.cellWidget(0, COL_PLAY)
        similar = SimilarTracksDialog(TWO, [(0.9, ONE)], win, play_cb=win.play)
        yield similar, similar.table.cellWidget(0, 0)
        copies = DuplicateResolveDialog({"within": [], "cross": []}, win,
                                        pick_fn=lambda e: None, play_cb=win.play)
        yield copies, copies._make_play_btn(str(ONE.path))
        titles = DuplicateTitlesDialog(win, identical=[], groups=[[(0, ONE), (1, TWO)]],
                                       play_cb=win.play)
        yield titles, next(b for b in titles.findChildren(QPushButton) if b.text() == "▶")

    def each(self):
        win = _Window()
        self.addCleanup(reap_widget, win)
        for dlg, button in self.dialogs(win):
            self.addCleanup(reap_widget, dlg)
            with self.subTest(dialog=type(dlg).__name__):
                win.played.clear()
                win.now = None
                button.click()
                self.assertEqual(button.text(), "■")
                yield win, dlg, button

    # ===== Acceptance criteria =====
    def test_an_ended_title_gets_its_play_button_back(self):
        for win, _dlg, button in self.each():
            win.end()
            self.assertEqual(button.text(), "▶")
            button.click()
            self.assertEqual(win.played, [ONE.path, ONE.path])
            self.assertEqual(button.text(), "■")

    def test_closing_leaves_a_title_started_since_playing(self):
        """REVIEW 2026-12-22 (DB1): a controller or a phone starts the live
        title while the window is open; closing "↺ Swap further up" stopped it."""
        for win, dlg, _button in self.each():
            win.now = TWO.path
            dlg.reject()
            self.assertEqual(win.played, [ONE.path])

    # ===== Core behavior =====
    def test_another_player_stopping_leaves_the_running_title_marked(self):
        """The library pane's title ends on the pre-listen while the window's
        own plays on the deck."""
        for win, dlg, button in self.each():
            win.end(sounding=ONE.path)
            self.assertEqual(button.text(), "■")
            dlg.reject()
            self.assertEqual(win.played, [ONE.path, None])

    def test_a_duplicate_window_on_the_pre_listen_leaves_the_deck_playing(self):
        """Owner's decision, 2026-12-23: the duplicate windows pre-listen as
        Similar titles does. The deck's title is another one meanwhile."""
        for kind in (DuplicateResolveDialog, DuplicateTitlesDialog):
            win = _Window()
            self.addCleanup(reap_widget, win)
            win.deck_path = win.deck_sounding = lambda: TWO.path
            dlg, button = next((d, b) for d, b in self.dialogs(win) if type(d) is kind)
            self.addCleanup(reap_widget, dlg)
            with self.subTest(dialog=kind.__name__):
                button.click()
                win._reset_aux_play_markers()       # the deck reports a stop
                self.assertEqual(button.text(), "■")
                dlg.reject()
                self.assertEqual(win.played, [ONE.path, None])

    def test_the_base_track_of_the_similar_window_gets_it_back_too(self):
        win = _Window()
        self.addCleanup(reap_widget, win)
        dlg = SimilarTracksDialog(TWO, [(0.9, ONE)], win, play_cb=win.play)
        self.addCleanup(reap_widget, dlg)
        dlg.base_btn.click()
        self.assertEqual(dlg.base_btn.text(), "■")
        win.end()
        self.assertEqual(dlg.base_btn.text(), "▶")


if __name__ == "__main__":
    unittest.main()
