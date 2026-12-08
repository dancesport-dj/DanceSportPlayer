#!/usr/bin/env python3
"""⚙ Settings: the 🧠 index, 🧩 gaps and 🐂 PD export / import buttons reach their jobs.

Run:  py -m unittest tests.gui.test_settings_callback_wiring -v

`SettingsDialog.__init__` takes 26 callbacks; 22 had a test naming them.
The clean-code audit (item 1) is to bundle them into one parameter object,
so the four left are pinned here on both sides: the dialog's button calls its
callback (closing the dialog or not, as it does today), and the window hands
each one the right job.
"""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_settings_wiring_"))

from PySide6.QtWidgets import QApplication, QDialog

import planner.config
from gui.dialogs.settings_dialog import SettingsCallbacks, SettingsDialog
from tests.gui.test_settings_apply_merge import _Dialog, _SettingsCase
from tests.qt_test_support import reap_widget


class DialogButtonTest(unittest.TestCase):
    """The dialog side: a click runs the callback it was given."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, **callbacks):
        with mock.patch.object(planner.config, "build_flavor", return_value="dev"):
            dlg = SettingsDialog({}, callbacks=SettingsCallbacks(**callbacks))
        self.addCleanup(reap_widget, dlg)
        self.accepted = []
        dlg.accepted.connect(lambda: self.accepted.append(1))
        return dlg

    # ===== Acceptance criteria =====

    def test_pd_export_and_import_close_the_dialog_and_run(self):
        for name, button in (("pd_export_cb", "pd_export_btn"),
                             ("pd_import_cb", "pd_import_btn")):
            with self.subTest(name):
                ran = []
                dlg = self.dialog(**{name: lambda ran=ran: ran.append(1)})
                getattr(dlg, button).click()
                self.assertEqual((ran, self.accepted), ([1], [1]))

    def test_the_gaps_report_opens_with_settings_still_open(self):
        ran = []
        dlg = self.dialog(gaps_cb=lambda: ran.append(1))
        dlg.gaps_btn.click()
        self.assertEqual((ran, self.accepted), ([1], []))

    def test_the_index_build_gets_the_settings_and_the_chosen_model(self):
        got = []
        dlg = self.dialog(embed_cb=lambda vals, model: got.append((vals, model)))
        self.assertIsNotNone(dlg.embed_btn, "a dev install shows the index box")
        dlg.embed_btn.setEnabled(True)

        dlg.embed_btn.click()

        [(vals, model)] = got
        self.assertEqual(model, dlg.embed_combo.currentData())
        self.assertIsInstance(vals, dict)
        self.assertEqual(self.accepted, [1])

    # ===== Coverage and null checks =====

    def test_a_button_without_a_callback_is_disabled(self):
        dlg = self.dialog()
        for button in ("pd_export_btn", "pd_import_btn", "gaps_btn", "embed_btn"):
            with self.subTest(button):
                self.assertFalse(getattr(dlg, button).isEnabled())


class _PressDialog(_Dialog):
    """⚙ Settings that presses one button from inside exec(), as the real one does."""

    BUTTON = ""
    ARGS: tuple = ()

    def __init__(self, settings, parent, **kw):
        super().__init__(settings, parent)
        self.kw = vars(kw["callbacks"])

    def exec(self):
        super().exec()
        self.kw[self.BUTTON](*self.ARGS)
        return QDialog.DialogCode.Accepted


class WindowWiringTest(_SettingsCase):
    """The window side: `_open_settings` hands each button its job."""

    def press(self, button: str, job: str, *args):
        _PressDialog.BUTTON, _PressDialog.ARGS = button, args
        with mock.patch("gui.window.main_global.SettingsDialog", _PressDialog), \
                mock.patch.object(self.win, job) as run:
            self.win._open_settings()
        return run

    # ===== Acceptance criteria =====

    def test_each_button_runs_its_job(self):
        for button, job in (("pd_export_cb", "_export_manual_pd"),
                            ("pd_import_cb", "_import_manual_pd"),
                            ("gaps_cb", "_show_library_gaps")):
            with self.subTest(button):
                self.press(button, job).assert_called_once_with()

    def test_the_index_build_runs_with_the_settings_and_model_it_was_given(self):
        vals = {"global_search": True}
        run = self.press("embed_cb", "_build_embedding_index", vals, "mert")
        run.assert_called_once_with(vals, "mert")


if __name__ == "__main__":
    unittest.main(verbosity=2)
