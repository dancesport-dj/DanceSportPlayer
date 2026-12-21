"""What a dropped-files list takes from a drop.

Run:  py -m unittest tests.gui.test_dropped_list_filter -v

The plain list (Check duplicates, Similar tracks) takes .m3u playlists and audio
files; the one under the USB export takes playlists only, since a bundle folder
can only be built from a playlist file. Anything else in the same drop is left
out, and a drop with nothing it takes is ignored.
"""

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_dropped_list_"))

from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication

from gui.dialogs.export_dialogs import _M3uDroppedList
from gui.drop_widgets import DroppedFilesList
from tests.qt_test_support import reap_widget

PLAYLIST = os.path.join(tempfile.gettempdir(), "round one.m3u")
SONG = os.path.join(tempfile.gettempdir(), "slow waltz.mp3")
NOTE = os.path.join(tempfile.gettempdir(), "notes.txt")
# A Qt event does not own its mime data: keep each one alive past the call.
ALIVE: list[QMimeData] = []


def _mime(*paths: str) -> QMimeData:
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(p) for p in paths])
    ALIVE.append(mime)
    return mime


def _drop(widget, *paths: str) -> QDropEvent:
    mime = _mime(*paths)
    ev = QDropEvent(QPointF(5, 5), Qt.DropAction.CopyAction, mime,
                    Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    widget.dropEvent(ev)
    return ev


def _enter(widget, *paths: str) -> QDragEnterEvent:
    mime = _mime(*paths)
    ev = QDragEnterEvent(QPointF(widget.rect().center()), Qt.DropAction.CopyAction, mime,
                         Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    widget.dragEnterEvent(ev)
    return ev


def _norm(paths) -> list[str]:
    return [os.path.normcase(os.path.normpath(p)) for p in paths]


class DroppedListFilterTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _make(self, cls):
        w = cls()
        self.addCleanup(reap_widget, w)
        return w

    # ===== Acceptance criteria =====

    def test_the_usb_list_takes_only_the_playlists_of_a_drop(self):
        w = self._make(_M3uDroppedList)
        ev = _drop(w, PLAYLIST, SONG, NOTE)
        self.assertTrue(ev.isAccepted())
        self.assertEqual(_norm(w.paths()), _norm([PLAYLIST]))

    def test_the_plain_list_takes_playlists_and_songs(self):
        w = self._make(DroppedFilesList)
        _drop(w, PLAYLIST, SONG, NOTE)
        self.assertEqual(_norm(w.paths()), _norm([PLAYLIST, SONG]))

    # ===== Core behavior =====

    def test_the_usb_list_ignores_a_drop_of_songs_only(self):
        w = self._make(_M3uDroppedList)
        ev = _drop(w, SONG)
        self.assertFalse(ev.isAccepted())
        self.assertEqual(w.paths(), [])

    def test_a_drag_of_songs_only_is_refused_by_the_usb_list(self):
        self.assertFalse(_enter(self._make(_M3uDroppedList), SONG).isAccepted())
        self.assertTrue(_enter(self._make(DroppedFilesList), SONG).isAccepted())

    def test_a_drag_with_a_playlist_is_welcome_on_both(self):
        self.assertTrue(_enter(self._make(_M3uDroppedList), SONG, PLAYLIST).isAccepted())
        self.assertTrue(_enter(self._make(DroppedFilesList), PLAYLIST).isAccepted())

    # ===== Coverage and null checks =====

    def test_the_plain_list_ignores_a_drop_of_other_files(self):
        w = self._make(DroppedFilesList)
        ev = _drop(w, NOTE)
        self.assertFalse(ev.isAccepted())
        self.assertEqual(w.paths(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
