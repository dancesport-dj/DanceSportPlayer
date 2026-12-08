#!/usr/bin/env python3
"""❔ F1 — the cheat sheet names the 📝 notepad key.

Run:  py -m unittest tests.gui.test_shortcuts_notepad -v

Ctrl+Shift+N opens the notes sheet with the keyboard in it, goes into an open
sheet, and from inside closes it (gui.window.main_notepad._on_notepad_key).
Only the 📝 button's tooltip said so; the F1 sheet had no row for it.
"""

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_keys_notes_"))

from gui.dialogs.shortcuts import shortcut_rows


class NotepadKeySheetTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_sheet_has_a_row_for_ctrl_shift_n(self):
        rows = dict(shortcut_rows())
        self.assertIn("Ctrl + Shift + N", rows)
        self.assertIn("notes", rows["Ctrl + Shift + N"])


if __name__ == "__main__":
    unittest.main()
