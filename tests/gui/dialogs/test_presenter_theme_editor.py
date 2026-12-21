#!/usr/bin/env python3
"""🖥 The presenter theme editor, and the own themes on ⚙ Settings → 🖥 Presenter.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.dialogs.test_presenter_theme_editor -v

Marcel, 2026-12-18: "make sure we can save a presenter theme"; "for the other
themes i would like to have an editor to change colors by hand similiar to the
normal theme colors above in settings".
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_presenter_editor_"))

from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from gui.dialogs.presenter_theme_editor import PresenterThemeEditor
from gui.dialogs.settings_dialog import SettingsDialog
from shared.appearance import presenter_picture, presenter_themes
from shared.appearance.presenter_theme import DEFAULT_KEY, OWN, PICTURE_KEY, THEMES
from tests.qt_test_support import reap_widget

ACCEPTED = QDialog.DialogCode.Accepted


class _Clean(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.state = tempfile.mkdtemp(prefix="dp_presenter_editor_")
        self.addCleanup(shutil.rmtree, self.state, ignore_errors=True)
        self.env = os.environ.get("DANCEPLAYLIST_STATE_DIR")
        os.environ["DANCEPLAYLIST_STATE_DIR"] = self.state
        presenter_themes.load_themes()
        self.addCleanup(self._restore)

    def _restore(self):
        os.environ["DANCEPLAYLIST_STATE_DIR"] = self.env
        presenter_themes.load_themes()

    def editor(self, source=None, name="Halle"):
        editor = PresenterThemeEditor(
            presenter_themes.copy_of(source or THEMES[DEFAULT_KEY], name))
        self.addCleanup(reap_widget, editor)
        return editor

    def picture(self, colour="#7fb3e0") -> str:
        """A light, clearly blue picture: its own blue is the accent."""
        path = str(Path(self.state) / f"winter-{colour[1:]}.png")
        image = QImage(64, 36, QImage.Format.Format_RGB32)
        image.fill(QColor(colour))
        image.save(path)
        return path

    @staticmethod
    def pick(editor, field, colour: QColor):
        with mock.patch("gui.dialogs.presenter_theme_editor.QColorDialog.getColor",
                        return_value=colour):
            editor.swatches[field].click()


class EditorTest(_Clean):

    # ===== Acceptance criteria =====

    def test_a_colour_picked_by_hand_is_in_the_theme(self):
        editor = self.editor()
        self.pick(editor, "up", QColor("#ffd60a"))
        self.assertEqual(editor.theme().up, "#ffd60a")
        self.assertEqual(editor.swatches["up"].text(), "#ffd60a")

    def test_the_track_keeps_its_see_through(self):
        editor = self.editor()
        self.pick(editor, "track", QColor(255, 255, 255, 51))
        self.assertEqual(editor.theme().track, "rgba(255,255,255,0.20)")

    # ===== Core behavior =====

    def test_faint_text_is_warned_about(self):
        editor = self.editor()
        self.assertIn("✓", editor.warnings.text())
        self.pick(editor, "hero", QColor("#111111"))
        self.assertIn("⚠", editor.warnings.text())

    def test_on_a_picture_the_text_is_measured_against_the_veil(self):
        """A light picture under its white veil: white type would vanish."""
        source = presenter_picture.chosen_theme(PICTURE_KEY, self.picture())
        editor = self.editor(source)
        self.assertIn("✓", editor.warnings.text())
        self.pick(editor, "hero", QColor("#ffffff"))
        self.assertIn("⚠", editor.warnings.text())

    def test_a_see_through_swatch_shows_on_the_ground(self):
        """Light's track is 15 % brown on creme: the swatch is light, its text dark."""
        style = self.editor(THEMES["light"]).swatches["track"].styleSheet()
        self.assertIn("color:#141414", style)
        self.assertNotIn("background:#555555", style)

    def test_a_picture_theme_has_no_ground_to_pick(self):
        source = presenter_picture.chosen_theme(PICTURE_KEY, self.picture())
        editor = self.editor(source)
        self.assertTrue(editor.swatches["bg"].isHidden())
        self.assertEqual(editor.theme().picture, source.picture)

    def test_a_font_picked_leads_the_chain(self):
        """Offscreen Qt lists next to no fonts: the pick arrives as the signal."""
        from PySide6.QtGui import QFont
        editor = self.editor(THEMES["light"])
        editor.font_combo.currentFontChanged.emit(QFont("Georgia"))
        self.assertEqual(editor.theme().hero_families, ("Georgia", "Cantarell"))

    def test_without_a_name_nothing_is_saved(self):
        editor = self.editor()
        editor.name.setText("  ")
        self.assertFalse(editor.save.isEnabled())

    # ===== Coverage and null checks =====

    def test_a_cancelled_colour_changes_nothing(self):
        editor = self.editor()
        self.pick(editor, "up", QColor())
        self.assertEqual(editor.theme().up, THEMES[DEFAULT_KEY].up)


class PresenterTabTest(_Clean):

    def dialog(self, settings):
        dlg = SettingsDialog(settings)
        self.addCleanup(reap_widget, dlg)
        return dlg

    @staticmethod
    def saving(change=None):
        """The editor opened and Save pressed, after `change(editor)`."""
        def exec_(editor):
            if change:
                change(editor)
            return ACCEPTED
        return mock.patch.object(PresenterThemeEditor, "exec", exec_)

    # ===== Acceptance criteria =====

    def test_the_picture_theme_is_saved_under_a_name_and_picked(self):
        picture = self.picture()
        dlg = self.dialog({"presenter_theme": PICTURE_KEY, "presenter_picture": picture})
        with self.saving(lambda e: e.name.setText("Winterwonderland")):
            dlg.presenter_theme_new.click()
        key = dlg.presenter_theme()
        self.assertEqual(OWN[key].label, "Winterwonderland")
        self.assertEqual(OWN[key].picture, picture)
        self.assertEqual(dlg.presenter_theme_combo.currentText(), "Winterwonderland")
        presenter_themes.load_themes()
        self.assertIn(key, OWN)

    def test_an_own_theme_is_edited_in_place(self):
        own = presenter_themes.copy_of(THEMES["light"], "Hochzeit")
        presenter_themes.put(own)
        dlg = self.dialog({"presenter_theme": own.key})
        with self.saving(lambda e: self.pick(e, "up", QColor("#aa3366"))):
            dlg.presenter_theme_edit.click()
        self.assertEqual(OWN[own.key].up, "#aa3366")
        self.assertEqual(len(OWN), 1)
        self.assertEqual(dlg.presenter_theme(), own.key)

    def test_a_deleted_theme_leaves_the_default_picked(self):
        own = presenter_themes.copy_of(THEMES["light"], "Weg")
        presenter_themes.put(own)
        dlg = self.dialog({"presenter_theme": own.key})
        with mock.patch.object(QMessageBox, "exec",
                               return_value=QMessageBox.StandardButton.Yes.value):
            dlg.presenter_theme_delete.click()
        self.assertNotIn(own.key, OWN)
        self.assertEqual(dlg.presenter_theme(), DEFAULT_KEY)
        self.assertEqual(dlg.presenter_theme_combo.findData(own.key), -1)

    def test_a_deleted_theme_keeps_the_picture_the_picture_theme_shows(self):
        with mock.patch.object(presenter_picture, "PICTURE_DIR", Path(self.state) / "kept"):
            kept = presenter_picture.keep_picture(self.picture())
            own = presenter_themes.copy_of(
                presenter_picture.chosen_theme(PICTURE_KEY, kept), "Winter")
            presenter_themes.put(own)
            dlg = self.dialog({"presenter_theme": own.key, "presenter_picture": kept})
            with mock.patch.object(QMessageBox, "exec",
                                   return_value=QMessageBox.StandardButton.Yes.value):
                dlg.presenter_theme_delete.click()
        self.assertNotIn(own.key, OWN)
        self.assertTrue(Path(kept).is_file())

    def test_an_own_theme_is_exported_and_imported_on_the_tab(self):
        own = presenter_themes.copy_of(THEMES["light"], "Hochzeit")
        presenter_themes.put(own)
        file = str(Path(self.state) / "hochzeit.json")
        dlg = self.dialog({"presenter_theme": own.key})
        with mock.patch("gui.dialogs.settings_presenter.ask.save_file", return_value=file):
            dlg.presenter_theme_export.click()
        presenter_themes.remove(own.key)
        with mock.patch("gui.dialogs.settings_presenter.ask.open_file", return_value=file):
            dlg.presenter_theme_import.click()
        self.assertEqual(dlg.presenter_theme_combo.currentText(), "Hochzeit")
        self.assertEqual(OWN[dlg.presenter_theme()].up, own.up)

    # ===== Core behavior =====

    def test_a_built_in_theme_is_neither_edited_nor_deleted(self):
        dlg = self.dialog({"presenter_theme": "light"})
        self.assertFalse(dlg.presenter_theme_edit.isEnabled())
        self.assertFalse(dlg.presenter_theme_delete.isEnabled())
        self.assertFalse(dlg.presenter_theme_export.isEnabled())
        self.assertTrue(dlg.presenter_theme_new.isEnabled())
        self.assertTrue(dlg.presenter_theme_import.isEnabled())

    def test_a_file_that_is_no_theme_is_named_and_nothing_added(self):
        file = Path(self.state) / "other.json"
        file.write_text("{}", encoding="utf-8")
        dlg = self.dialog({})
        with mock.patch("gui.dialogs.settings_presenter.ask.open_file",
                        return_value=str(file)), \
                mock.patch("gui.dialogs.settings_presenter.ask.warn") as warn:
            dlg.presenter_theme_import.click()
        self.assertIn("not an exported presenter theme", warn.call_args.args[2])
        self.assertEqual(OWN, {})

    def test_a_cancelled_editor_saves_nothing(self):
        dlg = self.dialog({"presenter_theme": "light"})
        with mock.patch.object(PresenterThemeEditor, "exec", return_value=0):
            dlg.presenter_theme_new.click()
        self.assertEqual(OWN, {})
        self.assertEqual(dlg.presenter_theme(), "light")


if __name__ == "__main__":
    unittest.main()
