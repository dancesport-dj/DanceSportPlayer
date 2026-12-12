"""⚙ Settings: no tab scrolls sideways. A QLabel without word wrap and a row
of controls side by side both set the page's minimum width; on 📁 Paths and
🎛 Playsets that was 935 and 1003 px in English (1127 and 1247 in German and
Russian) in a page 820 px wide.

Measured in pixels only on the Windows platform: the offscreen font is about
twice as wide, so these tests check the structure that keeps the width down.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_settings_wrap_"))

from PySide6.QtWidgets import QApplication, QLabel

from gui.dialogs.settings_dialog import SettingsDialog


def page_of(widget):
    """The tab page a widget sits on: the widget below the scroll area's viewport."""
    page = widget
    while page.parentWidget() is not None and page.parentWidget().objectName() != "qt_scrollarea_viewport":
        page = page.parentWidget()
    return page


def row_of(widget):
    """The row layout of its group box that holds the widget."""
    box_layout = widget.parentWidget().layout()
    for i in range(box_layout.count()):
        row = box_layout.itemAt(i).layout()
        if row is not None and row.indexOf(widget) >= 0:
            return row
    return None


class SettingsWrapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.dlg = SettingsDialog({"app_mode": "both"}, None)
        self.addCleanup(self.dlg.deleteLater)

    # ===== Acceptance criteria =====
    def test_every_label_on_paths_and_the_library_wraps(self):
        for widget in (self.dlg.save_edit, self.dlg.lib_edit):
            page = page_of(widget)
            stiff = [lbl.text()[:40] for lbl in page.findChildren(QLabel)
                     if not lbl.wordWrap()]
            with self.subTest(page=widget.objectName() or type(widget).__name__):
                self.assertEqual(stiff, [])

    def test_the_crossfade_has_a_row_of_its_own_in_every_set(self):
        for which, w in self.dlg.set_widgets.items():
            with self.subTest(set=which):
                self.assertIs(row_of(w["length"]), row_of(w["fade"]))
                self.assertIsNot(row_of(w["xfade_on"]), row_of(w["fade"]))
                self.assertIs(row_of(w["xfade_on"]), row_of(w["xfade"]))


if __name__ == "__main__":
    unittest.main()
