#!/usr/bin/env python3
"""💬 shared.ask turns Qt's boxes and pickers into plain answers.

Run:  py -m unittest tests.shared.test_ask -v

Callers get a bool for a question and a path for a picker; Qt's button flags
and (path, filter) pairs stay inside shared.ask. Each call looks the Qt
static up when it runs, so the German catalog and the plain-text guard, which
patch those statics at start, still see every box.
"""
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from shared import ask

app = QApplication.instance() or QApplication([])
SB = QMessageBox.StandardButton


class _Base(unittest.TestCase):

    def patch(self, target, name, **kw):
        patcher = mock.patch.object(target, name, **kw)
        found = patcher.start()
        self.addCleanup(patcher.stop)
        return found


# ===== Acceptance criteria =====

class QuestionTest(_Base):

    def test_yes_is_true_and_no_is_false(self):
        question = self.patch(QMessageBox, "question", return_value=SB.Yes)
        self.assertIs(ask.confirm(None, "T", "Go?"), True)
        question.return_value = SB.No
        self.assertIs(ask.confirm(None, "T", "Go?"), False)

    def test_yes_no_or_cancel(self):
        question = self.patch(QMessageBox, "question")
        answers = {SB.Yes: True, SB.No: False, SB.Cancel: None, SB.Escape: None}
        for button, expected in answers.items():
            question.return_value = button
            self.assertIs(ask.decide(None, "T", "Pack the music?"), expected)
        self.assertEqual(question.call_args.args[3], SB.Yes | SB.No | SB.Cancel)

    def test_a_picker_gives_the_path_or_nothing(self):
        self.patch(QFileDialog, "getSaveFileName", return_value=("C:/a.m3u", "M3U (*.m3u)"))
        self.assertEqual(ask.save_file(None, "Save", "C:/", "M3U (*.m3u)"), "C:/a.m3u")
        self.patch(QFileDialog, "getOpenFileName", return_value=("", ""))
        self.assertEqual(ask.open_file(None, "Open"), "")
        self.patch(QFileDialog, "getOpenFileNames", return_value=(["C:/a", "C:/b"], ""))
        self.assertEqual(ask.open_files(None, "Open"), ["C:/a", "C:/b"])
        self.patch(QFileDialog, "getExistingDirectory", return_value="C:/music")
        self.assertEqual(ask.pick_folder(None, "Folder", "C:/"), "C:/music")


# ===== Core behavior =====

class DefaultTest(_Base):

    def test_yes_is_qts_own_default(self):
        question = self.patch(QMessageBox, "question", return_value=SB.Yes)
        ask.confirm(None, "T", "Go?")
        question.assert_called_once_with(None, "T", "Go?")

    def test_no_can_be_the_default(self):
        question = self.patch(QMessageBox, "question", return_value=SB.No)
        ask.confirm(None, "T", "Delete?", default=False)
        question.assert_called_once_with(None, "T", "Delete?", SB.Yes | SB.No, SB.No)
        ask.decide(None, "T", "Pack?", default=False)
        self.assertEqual(question.call_args.args[4], SB.No)


class NoticeTest(_Base):

    def test_each_notice_opens_its_kind_of_box(self):
        for name, qt_name in (("inform", "information"), ("warn", "warning"),
                              ("error", "critical")):
            box = self.patch(QMessageBox, qt_name)
            getattr(ask, name)(None, "T", "Text")
            box.assert_called_once_with(None, "T", "Text")

    def test_the_qt_static_is_looked_up_when_asked(self):
        """The catalog and the plain-text guard patch the statics after import."""
        seen = []
        self.patch(QMessageBox, "warning", new=staticmethod(lambda *a: seen.append(a)))
        ask.warn(None, "T", "Text")
        self.assertEqual(seen, [(None, "T", "Text")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
