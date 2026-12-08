"""🧹 A modal dialog is deleted once it has been answered.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.dialogs.test_modal_dialogs_deleted -v

These dialogs are built per use as children of the window and were never
deleted (REVIEW 2026-12-07): each About, F1 sheet or venue-pack question
added one more hidden dialog to the window for the rest of the session.
"""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_modal_deleted_"))

from PySide6.QtCore import QCoreApplication, QEvent, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QWidget

from gui.dialogs.about import show_about
from gui.dialogs.clear_dialog import ask_clear
from gui.dialogs.folder_scope_dialog import ask_library_folders
from gui.dialogs.party_shuffle_dialog import ask_party_shuffle
from gui.dialogs.shortcuts import show_shortcuts
from gui.dialogs.venue_parts_dialog import ask_pack_parts
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])

ENTRIES = [MusicEntry(path=Path("C:/fav/vlt/a.mp3"), title="a", dance="SA", bpm=51)]

DIALOGS = {
    "folder scope": lambda parent: ask_library_folders(parent, "C:/fav", ENTRIES),
    "clear": lambda parent: ask_clear(parent, {"decks": ["Saturday"], "day": [],
                                               "wishes": [], "party": []}),
    "venue parts": lambda parent: ask_pack_parts(parent, ["gui_settings.json"]),
    "party shuffle": lambda parent: ask_party_shuffle(parent, 40, {}),
    "about": lambda parent: show_about(parent, "DanceSport Player"),
    "shortcuts": show_shortcuts,
}


class ModalDialogDeletedTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_cancelled_dialog_leaves_nothing_on_the_window(self):
        for name, ask in DIALOGS.items():
            with self.subTest(dialog=name):
                parent = QWidget()
                self.addCleanup(reap_widget, parent)
                QTimer.singleShot(0, lambda p=parent: p.findChild(QDialog).reject())
                ask(parent)
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                self.assertEqual(parent.findChildren(QDialog), [])


if __name__ == "__main__":
    unittest.main()
