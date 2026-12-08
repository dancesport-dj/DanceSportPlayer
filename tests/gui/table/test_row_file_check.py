"""A row fill asks the disk once per title, not once per row and refill.

Run:  py -m unittest tests.gui.table.test_row_file_check -v

Review P9: every row fill called `resolve_file` for its title, and a missing
title went on to look for the same path on every other drive and under every
search folder, on the GUI thread, again on every refill. The window now keeps
what it last saw (`files_seen`, refreshed by the 🔌 drive look), and a row
fill reads that. A press on ▶ still looks at the disk itself.
"""
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_row_file_"))

from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from gui.table import table_host
from gui.table.playlist_table import PlaylistTable
from gui.table.row_buttons import LOOK_ROLE
from planner.models import MusicEntry
from shared.columns import COL_PLAY
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])

GONE = "Z:/gone/a.mp3"
ALSO_GONE = "Z:/gone/b.mp3"


class _Window(QWidget):
    """The drive hub's memo of what the last look saw, nothing else."""

    def __init__(self):
        super().__init__()
        self._settings = {}
        self.drive_hub = SimpleNamespace(files_seen={})


def _entry(path) -> MusicEntry:
    return MusicEntry(path=Path(path), title=Path(path).stem, dance="LW", duration=150)


class RowFileCheckTest(unittest.TestCase):

    def setUp(self):
        self.win = _Window()
        self.addCleanup(reap_widget, self.win)
        self.table = PlaylistTable()
        QVBoxLayout(self.win).addWidget(self.table)
        self.resolve = mock.Mock(return_value=None)
        patcher = mock.patch.object(table_host, "resolve_file", self.resolve)
        patcher.start()
        self.addCleanup(patcher.stop)

    def load(self, paths):
        self.table.load_warmup([_entry(p) for p in paths], "Party", "Standard", "S",
                               False, mock.Mock(), None)

    def looks(self) -> Counter:
        return Counter(str(Path(c.args[0])) for c in self.resolve.call_args_list)

    def row_look(self, path) -> str:
        row = next(r for r, m in self.table.row_meta.numbered()
                   if m.path_str == str(Path(path)))
        return self.table.item(row, COL_PLAY).data(LOOK_ROLE)

    # ===== Acceptance criteria =====

    def test_a_refill_asks_the_disk_once_per_title(self):
        self.load([GONE, ALSO_GONE, GONE])
        self.table.refresh_paths([str(Path(GONE)), str(Path(ALSO_GONE))])
        self.load([GONE, ALSO_GONE])
        self.assertEqual(self.looks(), {str(Path(GONE)): 1, str(Path(ALSO_GONE)): 1})
        self.assertEqual(self.row_look(GONE), "missing")

    def test_what_the_drive_look_saw_is_not_asked_again(self):
        self.win.drive_hub.files_seen = {str(Path(GONE)): False}
        self.load([GONE])
        self.resolve.assert_not_called()
        self.assertEqual(self.row_look(GONE), "missing")

    # ===== Core behavior =====

    def test_a_press_looks_at_the_disk_and_the_row_follows(self):
        # The look said "there"; the file went since. ▶ refuses and the row turns red.
        self.win.drive_hub.files_seen = {str(Path(GONE)): True}
        self.load([GONE])
        self.assertNotEqual(self.row_look(GONE), "missing")
        row = next(r for r, _m in self.table.row_meta.numbered())
        with mock.patch("gui.table.table_play_start.show_toast"):
            self.table._start_refused(row, str(Path(GONE)))
        self.assertEqual(self.row_look(GONE), "missing")

    # ===== Coverage and null checks =====

    def test_a_table_outside_the_window_asks_every_time(self):
        table = PlaylistTable()
        self.addCleanup(reap_widget, table)
        table.load_warmup([_entry(GONE)], "Party", "Standard", "S", False, mock.Mock(), None)
        table.refresh_paths([str(Path(GONE))])
        self.assertEqual(self.resolve.call_count, 2)


if __name__ == "__main__":
    unittest.main()
