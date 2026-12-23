#!/usr/bin/env python3
"""⏎ Enter starts the next title after the last one ended, wherever the focus went.

Run:  py -m unittest tests.player.test_enter_after_title_end -v

"ein Titel ist in der Playliste markiert und durch "Enter" startet der Titel.
Nach Ablauf der eingestellten Zeit stoppt der Titel und die markierung wird
automatisch auf den nächsten Titel gelegt. Wenn ich jetzt wieder "Enter"
drücke, passiert NICHTS." … "i think the main player had the focus"
(Marcel, 2026-12-03).

Enter is the deck's own key; Space is caught app-wide and worked anyway. The
end of a title puts the cursor on the next one "under the finger"
(_focus_next_song), so it hands the keyboard to that list too.
"""
import os
import tempfile
import unittest
import wave
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_enterend_"))

from PySide6.QtWidgets import QApplication, QLineEdit

from planner.models import MusicEntry, RoundConfig
from tests.qt_test_support import reap_widget, stub_window_startup

ROUND = "Final"


def _settle():
    for _ in range(20):
        QApplication.processEvents()


def _entry(folder: str, name: str, dance: str) -> MusicEntry:
    path = Path(folder) / f"{name}.mp3"
    # It has to open: a cued title that fails leaves no title on air.
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", ""))
        wav.writeframes(bytes(2 * 8000 * 5))
    return MusicEntry(path=path, title=name, dance=dance, bpm=None, popularity=1)


class EnterAfterEndTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        # 🔁 off: with it on, the last title is followed by the first again.
        cls.gui = stub_window_startup(cls, {"app_mode": "player", "repeat_list": False})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.win.show()
        self.win.activateWindow()
        folder = tempfile.mkdtemp(prefix="dp_enterend_music_")
        songs = [_entry(folder, n, d) for n, d in (("A", "SW"), ("B", "TG"), ("C", "VW"))]
        self.table = self.win.focused_table
        self.table.load({ROUND: [songs]}, ["SW", "TG", "VW"],
                        [RoundConfig(name=ROUND, heats=1, tier="final")], "S",
                        play_cb=self.table.play_cb, suggester=None, use_timbre=False,
                        style="Standard")
        self.rows = [r for r in range(self.table.rowCount())
                     if self.table.row_meta.entry_at(r) is not None]
        self.table.cue_row(self.rows[0], scroll=False)   # A is the title on air
        _settle()

    def _focus(self, widget):
        widget.setFocus()
        _settle()
        self.assertIs(QApplication.focusWidget(), widget)   # the stage is set

    def _next_row(self) -> int:
        row, _ = self.table.next_song_row(self.table.current_play_row, +1)
        self.assertGreaterEqual(row, 0)
        return row

    # ===== Acceptance criteria =====

    def test_the_next_title_gets_the_keyboard_back_from_the_player(self):
        self._focus(self.win.desks[0].play_panel.stop_combo)
        nxt = self._next_row()
        self.win.desks[0]._focus_next_song()
        _settle()
        self.assertIs(QApplication.focusWidget(), self.table)
        self.assertEqual(self.table.currentRow(), nxt)

    # ===== Core behavior =====

    def test_a_field_being_typed_into_keeps_the_keyboard(self):
        field = QLineEdit(self.win)
        field.show()
        self._focus(field)
        nxt = self._next_row()
        self.win.desks[0]._focus_next_song()
        _settle()
        self.assertIs(QApplication.focusWidget(), field)
        self.assertEqual(self.table.currentRow(), nxt)

    # ===== Coverage and null checks =====

    def test_nothing_after_the_last_title_leaves_the_focus_alone(self):
        self.table.cue_row(self.rows[-1], scroll=False)
        self._focus(self.win.desks[0].play_panel.stop_combo)
        self.win.desks[0]._focus_next_song()
        _settle()
        self.assertIs(QApplication.focusWidget(), self.win.desks[0].play_panel.stop_combo)


if __name__ == "__main__":
    unittest.main()
