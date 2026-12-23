#!/usr/bin/env python3
"""A grid edit writes the autosave once the edits settle, not per edit.

Run:  py -m unittest tests.gui.window.test_autosave_debounce -v

Every grid edit ran the whole autosave synchronously: snapshot, atomic write
and backup rotation — a 40-track drop wrote the file 40 times (review P1). The
disk write now waits for the edits to settle; each edit still is its own ↶ Undo
step, and a write still pending goes to disk before quit and before a restore.
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_autosave_debounce_"))

from PySide6.QtWidgets import QApplication

import dancesport_gui as gui
from gui.window import main_persist
from tests.qt_test_support import reap_widget


class AutosaveDebounceTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        patcher = mock.patch.object(gui, "load_settings",
                                    lambda *a, **kw: {"app_mode": "both"})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.win = gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.real_env = gui.MainWindow._build_env(self.win)
        # Something worth saving, a new snapshot per edit.
        self.n = 0
        self.win._build_env = self._next_env
        self.written = []
        p = mock.patch.object(main_persist, "save_autosave", self._write)
        p.start()
        self.addCleanup(p.stop)

    def _next_env(self):
        self.n += 1
        return {"version": 4, "day_tab_keep": "x", "edit": self.n}

    def _write(self, env):
        self.written.append(env.get("edit"))
        return True

    def edit(self, times=1):
        for _ in range(times):
            self.win._deckset.table.notify_changed()

    # ===== Acceptance criteria =====
    def test_three_edits_write_the_file_once_with_the_last_state(self):
        self.edit(3)
        self.assertEqual(self.written, [])
        self.assertTrue(self.win.autosave.timer.isActive())
        self.win.autosave.timer.timeout.emit()
        self.assertEqual(self.written, [3])

    def test_every_edit_is_still_its_own_undo_step(self):
        with mock.patch.object(self.win, "_push_undo") as push:
            self.edit(3)
        self.assertEqual([c.args[0]["edit"] for c in push.call_args_list], [1, 2, 3])

    def test_edits_that_never_settle_still_write_within_the_ceiling(self):
        # The debounce restarted on every edit: edits under 800 ms apart
        # postponed the write for as long as they came, and a crash lost them.
        now = [100.0]
        with mock.patch.object(main_persist, "monotonic", lambda: now[0]):
            for _ in range(10):         # one edit every 0.7 s, for 6.3 s
                self.edit()
                now[0] += 0.7
        self.assertEqual(self.written, [9], "the edit at 5.6 s past the first writes")
        self.assertTrue(self.win.autosave.timer.isActive(), "edit 10 waits again")

    # ===== Core behavior =====
    def test_a_snapshot_not_worth_writing_drops_the_pending_one(self):
        self.edit()
        self.win._build_env = lambda: {"version": 4}
        self.assertTrue(self.win._autosave_playlist())
        self.assertIsNone(self.win.autosave.env)
        self.assertFalse(self.win.autosave.timer.isActive())

    def test_an_edit_not_worth_writing_drops_the_pending_one(self):
        self.edit()
        self.win._build_env = lambda: {"version": 4}
        self.edit()
        self.assertIsNone(self.win.autosave.env)
        self.assertFalse(self.win.autosave.timer.isActive())

    def test_a_quit_writes_the_pending_state(self):
        self.edit()
        self.assertTrue(self.win._save_on_quit())
        self.assertEqual(self.written, [2])   # the quit's own, newer snapshot
        self.assertFalse(self.win.autosave.timer.isActive())

    def test_a_quit_whose_snapshot_fails_still_writes_the_pending_state(self):
        self.edit()
        self.win._build_env = lambda: None
        self.win._save_on_quit()
        self.assertEqual(self.written, [1])

    def test_a_restore_writes_the_pending_state_before_its_own(self):
        self.edit()
        self.win._apply_env(self.real_env)
        self.assertEqual(self.written, [1, None], "the restored state has no edit number")
        self.assertFalse(self.win.autosave.timer.isActive())
        self.win.autosave.timer.timeout.emit()
        self.assertEqual(self.written.count(1), 1, "the old state came back over the restore")

    def test_a_restore_writes_the_play_values_the_lists_have_now(self):
        """An undo leaves them alone, but its file brought the old ones back at
        the next start."""
        table = self.win._deckset.tableA
        vals = self.win._acting_desk()._list_vals(table)
        vals.set("advance", True)
        old = main_persist.PersistenceMixin._build_env(self.win)
        vals.set("advance", False)
        with mock.patch.object(main_persist, "save_autosave") as save:
            self.win._apply_env(old)
        self.assertIs(save.call_args.args[0]["list_play"]["deck_a"]["advance"], False)
        self.assertIs(old["list_play"]["deck_a"]["advance"], True, "the undo step changed")

    def test_an_explicit_save_takes_the_pending_write_along(self):
        self.edit()
        self.win._autosave_playlist()
        self.assertEqual(self.written, [2])
        self.win.autosave.timer.timeout.emit()
        self.assertEqual(self.written, [2])


if __name__ == "__main__":
    unittest.main()
