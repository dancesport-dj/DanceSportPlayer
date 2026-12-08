"""Practice dialog: a missing input is reported with the dialog still open (#77)."""
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QDialog, QRadioButton, QWidget

from gui.dialogs import M3uDropDialog
from gui.dialogs.warmup_dialog import ask_warmup_options
from shared import ask
from tests.qt_test_support import reap_widget


class WarmupValidationTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_an_empty_m3u_path_keeps_the_dialog_and_its_choices(self):
        store = {}
        calls = []

        def fake_exec(dlg):
            calls.append(1)
            radios = {rb.text(): rb for rb in dlg.findChildren(QRadioButton)}
            if len(calls) == 1:
                radios["An .m3u playlist file"].setChecked(True)   # path left empty
            else:
                radios["⭐  Favorites"].setChecked(True)
            return QDialog.DialogCode.Accepted

        with mock.patch.object(M3uDropDialog, "exec", fake_exec), \
                mock.patch.object(ask, "warn") as warn, \
                mock.patch("gui.dialogs.warmup_dialog.load_settings", lambda: store), \
                mock.patch("gui.dialogs.warmup_dialog.save_settings", store.update):
            opts = ask_warmup_options(None, [], "", ())
        self.assertEqual(len(calls), 2)          # it came back instead of losing the settings
        warn.assert_called_once()
        self.assertEqual(opts["source"], "library")

    def test_chosen_folders_with_none_chosen_keeps_the_dialog(self):
        """OK with "Chosen library folders" and no folder ticked built from
        nothing at all instead of saying what was missing."""
        store = {}
        calls = []

        def fake_exec(dlg):
            calls.append(1)
            if len(calls) == 1:
                dlg.rb_folders.setChecked(True)      # no folder chosen
            else:
                dlg.folders_chosen = ["C:/music/latin"]
            return QDialog.DialogCode.Accepted

        with mock.patch.object(M3uDropDialog, "exec", fake_exec), \
                mock.patch.object(ask, "warn") as warn, \
                mock.patch("gui.dialogs.warmup_dialog.load_settings", lambda: store), \
                mock.patch("gui.dialogs.warmup_dialog.save_settings", store.update):
            opts = ask_warmup_options(None, [], "", ())
        self.assertEqual(len(calls), 2)
        warn.assert_called_once()
        self.assertEqual(opts["source"], "folders")
        self.assertEqual(opts["folders"], ["C:/music/latin"])


class WarmupDialogLifetimeTest(unittest.TestCase):
    """The dialog is a child of the main window and holds the whole library
    list: every opening left one alive for the rest of the session."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.host = QWidget()
        self.addCleanup(reap_widget, self.host)

    def _open(self, code):
        store = {}
        with mock.patch.object(M3uDropDialog, "exec", lambda _dlg: code), \
                mock.patch("gui.dialogs.warmup_dialog.load_settings", lambda: store), \
                mock.patch("gui.dialogs.warmup_dialog.save_settings", store.update):
            opts = ask_warmup_options(self.host, [], "", ())
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        return opts

    # ===== Acceptance criteria =====

    def test_the_dialog_is_deleted_after_ok(self):
        opts = self._open(QDialog.DialogCode.Accepted)
        assert opts is not None
        self.assertEqual(opts["source"], "library")    # still read before the delete
        self.assertEqual(self.host.findChildren(M3uDropDialog), [])

    def test_the_dialog_is_deleted_after_cancel(self):
        self.assertIsNone(self._open(QDialog.DialogCode.Rejected))
        self.assertEqual(self.host.findChildren(M3uDropDialog), [])


if __name__ == "__main__":
    unittest.main()
