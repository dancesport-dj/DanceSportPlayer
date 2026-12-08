#!/usr/bin/env python3
"""🤖 The AI dialogs go away once they are closed.

Run:  py -m unittest tests.gui.window.test_ai_dialog_lifetime -v

Both are children of the main window and run modal. Without a delete each
opening left one behind for the rest of the session, the suggest dialog with
a reference to the whole library.
"""

import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_ai_life_"))

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QDialog, QWidget

from gui.dialogs.ai_dialogs import AiPlaylistDialog, AiSuggestDialog
from gui.window.main_ai import AiPlaylistMixin
from tests.qt_test_support import qapp, reap_widget


class _Host(QWidget):
    """The bits of MainWindow the two openers read."""

    def __init__(self):
        super().__init__()
        self.library = SimpleNamespace(lib=SimpleNamespace(entries=[object()]))
        self.dances = []
        self.cfg = SimpleNamespace(get_mode=lambda: "Favorites")
        self._settings = {}
        self._play_or_stop = lambda *_a: None


class AiDialogLifetimeTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def setUp(self):
        self.host = _Host()
        self.addCleanup(reap_widget, self.host)

    def _left_behind(self, kind):
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        return self.host.findChildren(kind)

    # ===== Acceptance criteria =====

    def test_the_suggest_dialog_is_deleted_after_it_closes(self):
        with mock.patch.object(AiSuggestDialog, "exec", return_value=0):
            AiPlaylistMixin._open_ai_dialog(self.host)     # type: ignore[arg-type]
        self.assertEqual(self._left_behind(AiSuggestDialog), [])

    def test_the_playlist_dialog_is_deleted_after_it_closes(self):
        with mock.patch.object(AiPlaylistDialog, "exec",
                               return_value=QDialog.DialogCode.Rejected):
            AiPlaylistMixin._generate_ai_playlist(self.host)   # type: ignore[arg-type]
        self.assertEqual(self._left_behind(AiPlaylistDialog), [])


if __name__ == "__main__":
    unittest.main()
