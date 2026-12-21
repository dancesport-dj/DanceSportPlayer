#!/usr/bin/env python3
"""⏮ / ⏭ from the Windows taskbar thumbnail never ask the ↩ question.

Run:  py -m unittest tests.player.test_taskbar_skip -v

Marcel, 2026-12-17: "for back the dialog came up, but these cant be seen when
use thumbnail controls so they should get skipped if control is from thumbn".
Whoever reaches for the thumbnail has the window covered, so a modal box opens
where nobody sees it, and the skip it holds back is dropped later. Nobody is
there to ask, as with the list walking on by itself, so the title starts from
the top, the way auto-advance starts it.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_taskbar_skip_"))

from unittest import mock

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from gui.decks.running_order import Row, RunningOrder
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget, stub_window_startup

MUSIC = Path(tempfile.mkdtemp(prefix="dp_taskbar_skip_m_"))


class _FakeTaskbar(QObject):
    """The thumbnail toolbar without the Windows shell behind it."""
    prevClicked = Signal()
    playPauseClicked = Signal()
    nextClicked = Signal()

    def __init__(self, _parent=None):
        super().__init__()

    def attach(self, _window) -> bool:
        return True

    def set_playing(self, _on: bool):
        pass

    def set_title(self, _text: str):
        pass

    def shutdown(self):
        pass


def _row(name: str, h_idx: int) -> Row:
    path = MUSIC / f"{name}.mp3"
    path.write_bytes(b"x")
    return Row(entry=MusicEntry(path=path, title=name, dance="SA", bpm=51),
               dance="SA", h_idx=h_idx)


class TaskbarSkipTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings

        cls.qs_dir = tempfile.mkdtemp(prefix="dp_taskbar_skip_qs_")
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,
                          QSettings.Scope.UserScope, cls.qs_dir)
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    def setUp(self):
        win = self.win = self.gui.MainWindow()
        win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, win)
        win.show()
        self.app.processEvents()
        win._set_play_mode(True)
        with mock.patch("player.window.main_desktop.TaskbarPlayer", _FakeTaskbar):
            win._init_taskbar()
        t = self.table = win._deckset.tableA
        t.setRowCount(2)
        t.row_meta = RunningOrder([_row("first", 0), _row("second", 1)])
        for row in range(2):
            t._refill_row(row, t.row_meta[row])
        t.set_play_highlight_enabled(True)
        self.played = []
        t.play_cb = self.played.append
        self.asked = []
        t.ask_resume_mark = lambda *a: self.asked.append(a) or "mark"

    def mark(self, row: int) -> Path:
        """A ↩ time marker 65 s into the title on `row`."""
        path = self.table.row_meta[row].entry.path
        self.win.resume.note(path, 65_000, 180_000)
        self.win._refresh_resume_marks(path)
        return path

    # ===== Acceptance criteria =====

    def test_next_on_the_thumbnail_starts_a_marked_title_without_asking(self):
        self.table.current_play_row = 0
        path = self.mark(1)
        self.win.taskbar.nextClicked.emit()
        self.assertEqual(self.asked, [])
        self.assertEqual(self.played, [path])
        self.assertIsNone(self.win.resume.get(path), "it starts at its marker")

    def test_back_on_the_thumbnail_starts_a_marked_title_without_asking(self):
        self.table.current_play_row = 1
        path = self.mark(0)
        self.win.taskbar.prevClicked.emit()
        self.assertEqual(self.asked, [])
        self.assertEqual(self.played, [path])
        self.assertIsNone(self.win.resume.get(path), "it starts at its marker")

    def test_next_after_play_on_a_cued_title_walks_its_list(self):
        """Marcel, 2026-12-17: the first title sat cued on the card, ⏯ started
        it, and ⏭ on the thumbnail went nowhere: no row of playlist 1 was
        marked as running, so the skip found no list to walk on in."""
        desk = self.win.desks[0]
        first = self.table.row_meta[0].entry.path
        desk._playback.path = first
        desk.cued = True
        desk._play_or_stop = lambda path, start=True: None   # no backend here
        self.assertEqual(self.table.current_play_row, -1)
        self.assertTrue(desk._start_cued())
        self.win.taskbar.nextClicked.emit()
        self.assertEqual(self.played, [self.table.row_meta[1].entry.path])

    # ===== Core behavior =====

    def test_the_card_still_asks(self):
        """Only the thumbnail is out of sight: the card's ⏭ keeps the question."""
        self.table.current_play_row = 0
        path = self.mark(1)
        self.win.desks[0]._on_player_next()
        self.assertEqual(len(self.asked), 1)
        self.assertEqual(self.win.resume.get(path), 65_000)

    def test_an_unmarked_title_keeps_other_marks(self):
        """Only the title the skip lands on loses its marker."""
        self.table.current_play_row = 1
        path = self.mark(1)
        self.win.taskbar.prevClicked.emit()
        self.assertEqual(self.win.resume.get(path), 65_000)


if __name__ == "__main__":
    unittest.main()
