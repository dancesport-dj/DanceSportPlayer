"""⚙ Settings → Analysis offers the dated user-data backups for a restore."""
import datetime as dt
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtWidgets import QApplication

import planner.music.db as pdb
import planner.music.db_upkeep as upkeep
from gui.dialogs.settings_dialog import SettingsCallbacks, SettingsDialog
from gui.window import main_global
from shared import ask
from tests.db_support import use_scratch_db


class RestoreUserDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_restore_ui_"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        use_scratch_db(self, self.dir / "scratch.db")
        conn = pdb.db()
        conn.execute("INSERT INTO tag_edits (fp, rating) VALUES ('fp1', 4)")
        self.backup = upkeep.backup_user_data(today=dt.date(2026, 10, 9))
        conn.execute("DELETE FROM tag_edits")

    def test_settings_has_the_restore_button(self):
        cb = mock.Mock()
        dlg = SettingsDialog({}, None, callbacks=SettingsCallbacks(backup_restore_cb=cb))
        self.addCleanup(dlg.deleteLater)
        self.assertTrue(dlg.backup_restore_btn.isEnabled())
        dlg.backup_restore_btn.click()
        cb.assert_called_once()

    def test_restore_opens_in_the_backup_folder_and_merges(self):
        host = mock.Mock()
        with mock.patch.object(ask, "open_file",
                               return_value=str(self.backup)) as picker, \
                mock.patch.object(ask, "inform") as info:
            main_global.GlobalIndexMixin._restore_user_data(host)
        self.assertEqual(Path(picker.call_args.args[2]), self.backup.parent)
        self.assertEqual(pdb.db().execute("SELECT fp, rating FROM tag_edits").fetchall(),
                         [("fp1", 4)])
        info.assert_called_once()

    def test_a_wrong_file_is_refused(self):
        bad = self.dir / "bad.db"
        bad.write_text("nope")
        with mock.patch.object(ask, "open_file",
                               return_value=str(bad)), \
                mock.patch.object(ask, "warn") as warn:
            main_global.GlobalIndexMixin._restore_user_data(mock.Mock())
        warn.assert_called_once()

    def test_a_locked_database_is_reported_not_raised(self):
        # Review 5.B: only ValueError was caught, so a busy database left a
        # traceback and no word to the user.
        import sqlite3
        with mock.patch.object(ask, "open_file",
                               return_value=str(self.backup)), \
                mock.patch.object(upkeep, "restore_user_data",
                                  side_effect=sqlite3.OperationalError("database is locked")), \
                mock.patch.object(ask, "warn") as warn:
            main_global.GlobalIndexMixin._restore_user_data(mock.Mock())
        warn.assert_called_once()
        self.assertIn("database is locked", warn.call_args.args[2])


class MergeDatabaseTest(unittest.TestCase):
    """🔀 Settings → Analysis merges another PC's analysis in (Marcel: "usefull
    if we use mac for audio anaylsis and want it on windows too")."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    # ===== Acceptance criteria =====
    def test_settings_has_the_merge_button(self):
        cb = mock.Mock()
        dlg = SettingsDialog({}, None, callbacks=SettingsCallbacks(merge_db_cb=cb))
        self.addCleanup(dlg.deleteLater)
        self.assertTrue(dlg.merge_db_btn.isEnabled())
        dlg.merge_db_btn.click()
        cb.assert_called_once()

    def test_the_ticked_parts_of_the_chosen_file_are_read_off_the_ui_thread(self):
        host = mock.Mock()
        with mock.patch.object(ask, "open_file", return_value="C:/mac/audio_features.db"), \
                mock.patch("gui.window.main_upkeep.busy_slot_taken", return_value=False), \
                mock.patch("gui.window.main_upkeep.BusyDialog"), \
                mock.patch("gui.window.main_upkeep.inspect_database") as stats, \
                mock.patch("gui.window.main_upkeep.ask_merge_parts",
                           return_value={"kid_flags"}) as parts, \
                mock.patch("gui.window.main_upkeep.DbMergePlanWorker") as worker:
            self.assertTrue(main_global.GlobalIndexMixin._merge_database(host))
        stats.assert_called_once_with(Path("C:/mac/audio_features.db"))
        self.assertIs(parts.call_args.args[2], stats.return_value)   # the stats are shown
        self.assertEqual(worker.call_args.args[:2],
                         (Path("C:/mac/audio_features.db"), {"kid_flags"}))
        worker.return_value.start.assert_called_once()

    def test_the_conflict_answers_go_to_the_write(self):
        host = mock.Mock()
        plan = mock.Mock(conflicts=["c"])
        with mock.patch("gui.window.main_upkeep.ask_conflicts",
                        return_value={("kid_flags", "fp")}) as asked, \
                mock.patch("gui.window.main_upkeep.BusyDialog"), \
                mock.patch("gui.window.main_upkeep.DbMergeWorker") as worker:
            main_global.GlobalIndexMixin._on_merge_planned(host, plan)
        asked.assert_called_once_with(host, ["c"])
        self.assertEqual(worker.call_args.args[:2], (plan, {("kid_flags", "fp")}))
        worker.return_value.start.assert_called_once()

    def test_added_rows_offer_the_restart(self):
        host = mock.Mock()
        main_global.GlobalIndexMixin._on_merge_done(host, {"features": 3, "loudness": 0})
        host._offer_restart.assert_called_once()
        self.assertIn("3", host._offer_restart.call_args.args[1])

    # ===== Core behavior =====
    def test_what_an_older_database_could_not_give_is_named(self):
        """Review B20: a part the other database is too old for is left out
        (MergePlan.skipped) and the closing message says which."""
        host = mock.Mock()
        plan = mock.Mock(conflicts=[], skipped=["pd_highlights (hand-set marks): no column"])
        with mock.patch("gui.window.main_upkeep.ask_conflicts", return_value=set()), \
                mock.patch("gui.window.main_upkeep.BusyDialog"), \
                mock.patch("gui.window.main_upkeep.DbMergeWorker") as worker:
            main_global.GlobalIndexMixin._on_merge_planned(host, plan)
        worker.return_value.done.connect.call_args.args[0]({"features": 3})
        host._on_merge_done.assert_called_once_with(
            {"features": 3}, ["pd_highlights (hand-set marks): no column"])
        for added in ({"features": 3}, {"features": 0}):
            host = mock.Mock()
            with mock.patch.object(ask, "inform") as info:
                main_global.GlobalIndexMixin._on_merge_done(
                    host, added, ["pd_highlights (hand-set marks): no column"])
            shown = (host._offer_restart.call_args or info.call_args).args
            self.assertIn("pd_highlights (hand-set marks)", " ".join(map(str, shown)))

    def test_nothing_added_says_so_without_a_restart(self):
        host = mock.Mock()
        with mock.patch.object(ask, "inform") as info:
            main_global.GlobalIndexMixin._on_merge_done(host, {"features": 0})
        info.assert_called_once()
        host._offer_restart.assert_not_called()

    def test_a_failed_merge_is_reported(self):
        host = mock.Mock()
        with mock.patch.object(ask, "warn") as warn:
            main_global.GlobalIndexMixin._on_merge_error(host, "no database")
        self.assertIn("no database", warn.call_args.args[2])

    def test_a_stopped_conflict_question_writes_nothing(self):
        with mock.patch("gui.window.main_upkeep.ask_conflicts", return_value=None), \
                mock.patch("gui.window.main_upkeep.DbMergeWorker") as worker:
            main_global.GlobalIndexMixin._on_merge_planned(mock.Mock(), mock.Mock(conflicts=[]))
        worker.assert_not_called()

    def test_a_file_that_is_no_database_is_reported_before_any_dialog(self):
        from planner.music.db_merge import MergeError
        host = mock.Mock()
        with mock.patch.object(ask, "open_file", return_value="C:/x.db"), \
                mock.patch("gui.window.main_upkeep.busy_slot_taken", return_value=False), \
                mock.patch("gui.window.main_upkeep.inspect_database",
                           side_effect=MergeError("no database")), \
                mock.patch("gui.window.main_upkeep.ask_merge_parts") as parts:
            self.assertFalse(main_global.GlobalIndexMixin._merge_database(host))
        parts.assert_not_called()
        host._on_merge_error.assert_called_once_with("no database")

    # ===== Coverage and null checks =====
    def test_a_cancelled_file_choice_does_nothing(self):
        with mock.patch.object(ask, "open_file", return_value=""), \
                mock.patch("gui.window.main_upkeep.DbMergePlanWorker") as worker:
            self.assertFalse(main_global.GlobalIndexMixin._merge_database(mock.Mock()))
        worker.assert_not_called()

    def test_a_cancelled_parts_dialog_does_nothing(self):
        with mock.patch.object(ask, "open_file", return_value="C:/x.db"), \
                mock.patch("gui.window.main_upkeep.busy_slot_taken", return_value=False), \
                mock.patch("gui.window.main_upkeep.inspect_database"), \
                mock.patch("gui.window.main_upkeep.ask_merge_parts", return_value=None), \
                mock.patch("gui.window.main_upkeep.DbMergePlanWorker") as worker:
            self.assertFalse(main_global.GlobalIndexMixin._merge_database(mock.Mock()))
        worker.assert_not_called()


class ExportDatabaseUiTest(unittest.TestCase):
    """📤 Settings → Analysis writes the whole database to a file of the
    user's choice, for 🔀 Merge on another PC."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    # ===== Acceptance criteria =====
    def test_settings_has_the_export_button_beside_merge(self):
        cb = mock.Mock()
        dlg = SettingsDialog({}, None, callbacks=SettingsCallbacks(export_db_cb=cb))
        self.addCleanup(dlg.deleteLater)
        self.assertTrue(dlg.export_db_btn.isEnabled())
        dlg.export_db_btn.click()
        cb.assert_called_once()

    def test_the_export_runs_off_the_ui_thread_to_the_chosen_file(self):
        host = mock.Mock()
        with mock.patch.object(ask, "save_file", return_value="E:/exports/dp.db"), \
                mock.patch("gui.window.main_upkeep.busy_slot_taken", return_value=False), \
                mock.patch("gui.window.main_upkeep.BusyDialog"), \
                mock.patch("gui.window.main_upkeep.DbExportWorker") as worker:
            self.assertTrue(main_global.GlobalIndexMixin._export_database(host))
        self.assertEqual(worker.call_args.args[0], Path("E:/exports/dp.db"))
        worker.return_value.start.assert_called_once()

    def test_a_finished_export_names_the_file(self):
        host = mock.Mock()
        with mock.patch.object(ask, "inform") as info:
            main_global.GlobalIndexMixin._on_export_done(host, "E:/exports/dp.db")
        self.assertIn("E:/exports/dp.db", info.call_args.args[2])

    # ===== Core behavior =====
    def test_a_failed_export_is_reported(self):
        host = mock.Mock()
        with mock.patch.object(ask, "warn") as warn:
            main_global.GlobalIndexMixin._on_export_error(host, "disk full")
        self.assertIn("disk full", warn.call_args.args[2])

    # ===== Coverage and null checks =====
    def test_a_cancelled_file_choice_does_nothing(self):
        with mock.patch.object(ask, "save_file", return_value=""), \
                mock.patch("gui.window.main_upkeep.DbExportWorker") as worker:
            self.assertFalse(main_global.GlobalIndexMixin._export_database(mock.Mock()))
        worker.assert_not_called()


class LockedTagWritesTest(unittest.TestCase):
    """Review 5.A: a tag edit, a rating or the Custom mapping that meets a
    locked database is reported in a toast, not left as a traceback."""

    def _host(self):
        import sqlite3
        host = mock.Mock()
        host.library.lib.edit_tags.side_effect = sqlite3.OperationalError("database is locked")
        host.custom_reader = None
        return host

    def test_a_rating_is_reported(self):
        from gui.window import main_tags
        with mock.patch.object(main_tags, "show_toast") as toast:
            main_tags.TagEditMixin._set_entry_rating(self._host(), mock.Mock(path="a.mp3"), 4)
        self.assertIn("database is locked", toast.call_args.args[1])

    def test_the_custom_mapping_is_reported_and_left_unmapped(self):
        import sqlite3

        from gui.window import main_tags
        with mock.patch.object(main_tags, "show_toast") as toast, \
                mock.patch.object(main_tags.custom_field, "set_source",
                                  side_effect=sqlite3.OperationalError("database is locked")):
            self.assertFalse(main_tags.TagEditMixin._set_custom_source(self._host(), "TXXX", "x"))
        self.assertIn("database is locked", toast.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
