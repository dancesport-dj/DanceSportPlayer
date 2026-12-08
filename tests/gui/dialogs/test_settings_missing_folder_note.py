"""📁 A missing playlist folder is named next to its setting, not in the window.

Run:  py -m unittest tests.gui.dialogs.test_settings_missing_folder_note -v

A missing playlist folder gets no stand-in (apply_path_fallbacks), so the scan
learns no playlists. That used to be a permanent red label on the status bar.
On a PC without tournament playlists the missing folder is a choice, so the
note moved under the Tournament playlists field in ⚙ Settings → Paths.
Marcel, 2026-12-01: "it would be better to show this info next to the setting
where the path is wrong not in the main window".
"""

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pl_label_"))

from PySide6.QtWidgets import QApplication, QLabel

import planner.config
from gui.dialogs import settings_dialog
from gui.window import main_global
from shared.appearance.icons import DANGER
from tests.qt_test_support import reap_widget

GONE = os.path.join(tempfile.gettempdir(), "dp_no_such_turniere")


class MissingPlaylistFolderNoteTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.addCleanup(planner.config.set_playlist_dir, planner.config.playlist_dir())

    def _note(self, folder: str) -> QLabel:
        dlg = settings_dialog.SettingsDialog({"playlist_dir": folder})
        self.addCleanup(reap_widget, dlg)
        self.dlg = dlg
        return dlg.findChild(QLabel, "missingFolderNote")

    # ===== Acceptance criteria =====

    def test_a_missing_folder_is_named_under_its_field(self):
        note = self._note(GONE)
        self.assertFalse(note.isHidden())
        self.assertIn(f"color:{DANGER}", note.styleSheet())

    def test_the_main_window_has_no_note_for_it_any_more(self):
        self.assertFalse(hasattr(main_global, "PLAYLIST_NOTE"))
        self.assertFalse(hasattr(main_global.GlobalIndexMixin,
                                 "_show_playlist_folder_state"))

    def test_a_folder_that_is_there_shows_nothing(self):
        self.assertTrue(self._note(tempfile.gettempdir()).isHidden())

    # ===== Core behavior =====

    def test_typing_or_picking_a_folder_updates_the_note(self):
        note = self._note(GONE)
        self.dlg.pl_edit.setText(tempfile.gettempdir())
        self.assertTrue(note.isHidden())
        self.dlg.pl_edit.setText(GONE)
        self.assertFalse(note.isHidden())

    def test_an_empty_field_checks_the_folder_in_use(self):
        planner.config.set_playlist_dir(GONE)
        self.assertFalse(self._note("").isHidden())
        planner.config.set_playlist_dir(tempfile.gettempdir())
        self.assertTrue(self._note("").isHidden())


if __name__ == "__main__":
    unittest.main(verbosity=2)
