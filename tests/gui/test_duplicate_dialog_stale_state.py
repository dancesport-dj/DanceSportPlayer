"""Check-duplicates dialog: stale preview button and stale compare (#73, #74)."""
import os
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import shiboken6
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication, QLabel

from gui.dialogs.duplicate_dialog import DuplicateResolveDialog
from tests.qt_test_support import reap_widget


class _Worker(QObject):
    progress = Signal(int, int)
    done = Signal(dict)
    failed = Signal(str)
    finished = Signal()

    def start(self):
        pass


class DuplicateDialogStaleStateTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self, **kw):
        self.played = []
        dlg = DuplicateResolveDialog({"within": [], "cross": []}, None,
                                     lambda e: None, play_cb=self.played.append, **kw)
        self.addCleanup(reap_widget, dlg)
        return dlg

    def test_a_preview_whose_button_was_deleted_still_stops(self):
        """#73: setText on the dead button raised, so the music kept playing."""
        dlg = self.make()
        btn = dlg._make_play_btn("x.mp3")
        dlg._toggle_play("x.mp3", btn)
        shiboken6.delete(btn)
        dlg._stop_preview()
        self.assertEqual(self.played, [Path("x.mp3"), None])

    def test_choosing_a_replacement_stops_the_title_being_previewed(self):
        """Tier 1 #4: the old title kept playing under the picker and its ■ stayed,
        so the new title needed two clicks."""
        self.played = []
        seen = []
        dlg = DuplicateResolveDialog({"within": [], "cross": []}, None,
                                     lambda e: seen.append(list(self.played)),
                                     play_cb=self.played.append)
        self.addCleanup(reap_widget, dlg)
        btn = dlg._make_play_btn("old.mp3")
        dlg._toggle_play("old.mp3", btn)
        label = QLabel()
        dlg._choose_replacement({"occ": {"entry": None}, "replacement": None,
                                 "repl_lbl": label, "combo": None})
        self.assertEqual(self.played, [Path("old.mp3"), None])
        self.assertEqual(btn.text(), "▶")
        self.assertEqual(seen, [[Path("old.mp3"), None]])

    def test_a_result_of_an_older_comparison_is_ignored(self):
        """#74: it showed a result for a reference that was swapped meanwhile."""
        workers = []

        def factory(ref, tour):
            workers.append(_Worker())
            return workers[-1]

        dlg = self.make(ref_clean_factory=factory)
        dlg.ref_path = Path("ref.m3u")
        dlg.ref_tour_files.paths = lambda: ["t.m3u"]
        dlg._on_ref_compare()
        dlg.ref_path = Path("other.m3u")
        dlg._on_ref_inputs_changed()
        workers[0].done.emit({"removed": [], "kept_blocks": [], "ref_total": 1})
        self.assertIsNone(dlg.ref_result)


class DroppedFilesCheckClosedTest(unittest.TestCase):
    """REVIEW 2026-12-07: the check of dragged-in files keeps the window
    alive with processEvents, so the dialog can be closed under it, and the
    check then read every remaining file for a dialog that was gone."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_closing_the_dialog_stops_the_check(self):
        read = []

        def check(paths, progress_cb=None):
            for i, _p in enumerate(paths, 1):
                read.append(i)
                if i == 5:
                    dlg.reject()   # the operator closes it while the bar runs
                progress_cb(i, len(paths))
            return {"within": [], "cross": []}

        dlg = DuplicateResolveDialog({"within": [], "cross": []}, None, lambda e: None,
                                     drop_check_fn=check)
        self.addCleanup(reap_widget, dlg)
        dlg.show()
        dlg.drop_tab_w.files.add_paths([f"C:/m/list{i}.m3u" for i in range(40)])

        self.assertEqual(read, [1, 2, 3, 4, 5])
        self.assertFalse(dlg.drop_tab_w.busy())
        self.assertFalse(dlg.drop_tab_w.pbar.isVisible())

    def test_a_check_that_fails_does_not_leave_the_old_result_up(self):
        """The file dropped last looked checked and clean (DA6)."""
        dlg = DuplicateResolveDialog({"within": [], "cross": []}, None, lambda e: None,
                                     drop_check_fn=lambda ps, progress_cb=None:
                                     {"within": [], "cross": []})
        self.addCleanup(reap_widget, dlg)
        dlg.drop_tab_w.files.add_paths(["C:/m/a.m3u"])

        def broken(paths, progress_cb=None):
            raise OSError("share went away")

        dlg.drop_check_fn = broken
        with self.assertLogs("dancesport.gui", "ERROR"):
            dlg.drop_tab_w.files.add_paths(["C:/m/b.m3u"])
        self.assertEqual(dlg.drop_tab_w.results.widget().text(),
                         "Check failed — share went away")
        self.assertFalse(dlg.drop_tab_w.busy())

    def test_a_reopened_check_runs_to_its_end(self):
        read = []

        def check(paths, progress_cb=None):
            for i, _p in enumerate(paths, 1):
                read.append(i)
                progress_cb(i, len(paths))
            return {"within": [], "cross": []}

        dlg = DuplicateResolveDialog({"within": [], "cross": []}, None, lambda e: None,
                                     drop_check_fn=check)
        self.addCleanup(reap_widget, dlg)
        dlg.show()
        dlg.reject()
        dlg.show()
        dlg.drop_tab_w.files.add_paths([f"C:/m/list{i}.m3u" for i in range(20)])

        self.assertEqual(len(read), 20)


if __name__ == "__main__":
    unittest.main()
