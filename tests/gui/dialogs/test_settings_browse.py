#!/usr/bin/env python3
"""📁 Settings "Browse…" writes the folder the way the setting already holds it.

Run:  py -m unittest tests.gui.dialogs.test_settings_browse -v

Qt's folder picker answers with forward slashes on Windows, and the window
compares the folder settings as strings: re-picking the music folder that is
already set counted as a change — a restart prompt and a global-library reset,
for the playlist folder a full relearn (BUG_REVIEW B4.5).
"""

import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLineEdit, QPlainTextEdit, QPushButton

from gui.dialogs import settings_dialog
from shared import ask


class BrowseTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_the_picked_folder_is_stored_in_the_platform_s_form(self):
        edit = QLineEdit(os.path.normpath("D:/Music/Latin"))
        with mock.patch.object(ask, "pick_folder",
                               return_value="D:/Music/Latin"):
            settings_dialog.SettingsDialog._browse(None, edit)
        self.assertEqual(edit.text(), os.path.normpath("D:/Music/Latin"))

    def test_each_add_button_fills_its_own_list(self):
        """The three "Add…" buttons share one picker; each must still land in
        the list next to it, not in another one."""
        dlg = settings_dialog.SettingsDialog({})
        self.addCleanup(dlg.deleteLater)
        lists = {dlg.remap_edit: "remap", dlg.hidden_edit: "hidden",
                 dlg.ceremony_edit: "ceremony"}
        for edit in lists:
            edit.setPlainText("")
        with mock.patch.object(ask, "pick_folder", return_value="D:/Music/Latin"):
            for button in dlg.findChildren(QPushButton):
                if button.text() == "Add…":
                    before = {e: e.toPlainText() for e in lists}
                    button.click()
                    changed = [lists[e] for e in lists if e.toPlainText() != before[e]]
                    self.assertEqual(len(changed), 1, changed)
        self.assertTrue(all(e.toPlainText() for e in lists), "a list got nothing")

    def test_an_added_folder_already_listed_is_not_added_again(self):
        """The folder lists' "Add…" goes through the same picker: a folder
        listed already came in a second time, slashes the other way round,
        and the list compared as changed."""
        listed = os.path.normpath("D:/Music/Latin")
        edit = QPlainTextEdit(listed)
        with mock.patch.object(ask, "pick_folder",
                               return_value="D:/Music/Latin"):
            settings_dialog.SettingsDialog._append_folder(None, edit, "Add…")
        self.assertEqual(edit.toPlainText(), listed)


if __name__ == "__main__":
    unittest.main()
