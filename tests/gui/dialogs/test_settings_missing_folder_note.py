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
import threading
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pl_label_"))

from PySide6.QtWidgets import QApplication, QLabel

import planner.config
from gui.dialogs import settings_dialog
from gui.window import main_global
from shared.appearance.icons import DANGER
from tests.qt_test_support import reap_widget, settle_path_looks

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
        settle_path_looks(dlg)
        return dlg.findChild(QLabel, "missingFolderNote")

    def _type(self, folder: str):
        self.dlg.pl_edit.setText(folder)
        settle_path_looks(self.dlg)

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

    def _looks(self, *folders):
        """Every folder of `folders` asked for from here on, with whether the
        window's own thread asked."""
        seen: list[tuple[str, bool]] = []
        real = Path.is_dir

        def is_dir(path, *a, **kw):
            if str(path) in folders:
                seen.append((str(path),
                             threading.current_thread() is threading.main_thread()))
            return real(path, *a, **kw)

        patch = mock.patch.object(Path, "is_dir", is_dir)
        patch.start()
        self.addCleanup(patch.stop)
        return seen

    def test_the_folder_is_never_looked_for_on_the_windows_thread(self):
        """On a network drive that is gone the look waits for seconds, on
        opening ⚙ Settings and for every character typed (DB2)."""
        half = GONE + "_h"
        seen = self._looks(GONE, half, GONE + "_ha")
        self._note(GONE)
        self.dlg.pl_edit.setText(half)
        self._type(GONE + "_ha")
        self.assertEqual(seen, [(GONE, False), (GONE + "_ha", False)])

    def test_a_share_being_typed_is_not_asked(self):
        """Half a host name typed is a stranger's share: asking opens an SMB
        session there. The stored folder is the user's own and is asked."""
        share = r"\\nas-x1\lists"
        seen = self._looks(share)
        note = self._note(GONE)
        self._type(share)
        self.assertEqual(seen, [])
        self.assertTrue(note.isHidden())

    def test_typing_or_picking_a_folder_updates_the_note(self):
        note = self._note(GONE)
        self._type(tempfile.gettempdir())
        self.assertTrue(note.isHidden())
        self._type(GONE)
        self.assertFalse(note.isHidden())

    def test_an_empty_field_checks_the_folder_in_use(self):
        planner.config.set_playlist_dir(GONE)
        self.assertFalse(self._note("").isHidden())
        planner.config.set_playlist_dir(tempfile.gettempdir())
        self.assertTrue(self._note("").isHidden())


if __name__ == "__main__":
    unittest.main(verbosity=2)
