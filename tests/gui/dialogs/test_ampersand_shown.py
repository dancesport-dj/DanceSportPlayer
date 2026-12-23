"""An "&" in a title or a list name is shown on ticks, radios and menu entries.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.dialogs.test_ampersand_shown -v

Qt reads a single "&" there as a shortcut mark and leaves it out: "Rock &
Roll" read "Rock  Roll" (review 2026-12-22, DA10).
"""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_ampersand_"))

from PySide6.QtWidgets import QApplication, QCheckBox, QGroupBox, QMenu, QRadioButton

from gui.dialogs.clear_dialog import ClearDialog
from gui.dialogs.duplicate_titles_dialog import DuplicateTitlesDialog
from gui.dialogs.event_compare import _data_action
from gui.dialogs.export_dialogs import SaveAllDialog, UsbExportDialog
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])

LISTS = ["Standard & Latin", "Sunday"]
SHOWN = "Standard && Latin"


class AmpersandShownTest(unittest.TestCase):

    def texts(self, dlg, kind):
        self.addCleanup(reap_widget, dlg)
        return [w.text() for w in dlg.findChildren(kind)]

    # ===== Acceptance criteria =====
    def test_the_lists_of_the_clear_dialog(self):
        names = {"decks": LISTS, "day": [], "wishes": [], "party": []}
        self.assertIn(SHOWN, self.texts(ClearDialog(None, names, 0), QCheckBox))

    def test_the_lists_of_save_all(self):
        self.assertIn(SHOWN, self.texts(SaveAllDialog(None, LISTS, Path("C:/m"), ""), QCheckBox))

    def test_the_lists_of_the_usb_export(self):
        self.assertIn(SHOWN, self.texts(UsbExportDialog(None, n_decks=2, deck_names=LISTS),
                                        QCheckBox))

    def test_the_titles_of_the_duplicate_titles(self):
        files = [MusicEntry(path=Path(f"C:/m/Rock & Roll{n}.mp3"), title="Rock & Roll",
                            dance="JI", bpm=None) for n in ("", " 2")]
        dlg = DuplicateTitlesDialog(None, identical=[], groups=[list(enumerate(files))])
        radios = self.texts(dlg, QRadioButton)
        self.assertTrue(radios[0].startswith("Rock && Roll.mp3"), radios[0])
        self.assertEqual(dlg.findChild(QGroupBox).title(), "≈  Rock && Roll   (JI)")

    def test_a_title_in_the_menu_of_the_event_compare_window(self):
        menu = QMenu()
        self.addCleanup(reap_widget, menu)
        self.assertEqual(_data_action(menu, "Rock & Roll").text(), "Rock && Roll")


if __name__ == "__main__":
    unittest.main()
