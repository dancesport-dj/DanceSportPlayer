"""🧹 A modal dialog is deleted once it has been answered.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.dialogs.test_modal_dialogs_deleted -v

These dialogs are built per use as children of the window and were never
deleted (REVIEW 2026-12-07): each About, F1 sheet or venue-pack question
added one more hidden dialog to the window for the rest of the session.
"""
import os
import tempfile
import unittest
from importlib import import_module
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_modal_deleted_"))

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QWidget

from gui.dialogs.about import show_about
from gui.dialogs.clear_dialog import ask_clear
from gui.dialogs.db_merge_dialog import ask_conflicts, ask_merge_parts
from gui.dialogs.folder_scope_dialog import ask_library_folders
from gui.dialogs.party_shuffle_dialog import ask_party_shuffle
from gui.dialogs.shortcuts import show_shortcuts
from gui.dialogs.venue_parts_dialog import ask_pack_parts
from gui.table.table_remove import TableRemoveMixin
from planner.models import MusicEntry
from planner.music.db_merge import Conflict, DbStats
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])

ENTRIES = [MusicEntry(path=Path("C:/fav/vlt/a.mp3"), title="a", dance="SA", bpm=51)]


def _ask_which_duplicates(parent):
    parent.play_cb = None
    parent.host = mock.Mock()
    return TableRemoveMixin._ask_which_duplicates(parent, [], [])


DIALOGS = {
    "folder scope": lambda parent: ask_library_folders(parent, "C:/fav", ENTRIES),
    "clear": lambda parent: ask_clear(parent, {"decks": ["Saturday"], "day": [],
                                               "wishes": [], "party": []}),
    "venue parts": lambda parent: ask_pack_parts(parent, ["gui_settings.json"]),
    "party shuffle": lambda parent: ask_party_shuffle(parent, 40, {}),
    "about": lambda parent: show_about(parent, "DanceSport Player"),
    "shortcuts": show_shortcuts,
    "merge parts": lambda parent: ask_merge_parts(
        parent, "mac.db", DbStats(size=0, tables=[], parts={"kid_flags": 1}, analysis_titles=0)),
    "merge conflict": lambda parent: ask_conflicts(
        parent, [Conflict("kid_flags", "fp", "a.mp3", False, True)]),
    "duplicate titles": _ask_which_duplicates,
}


# (module, dialog class, owner of the method, method, what it is called with)
OPENED_BY_THE_WINDOW = [
    ("gui.table.table_regen", "PromoteSwapDialog", "TableRegenMixin", "_swap_from_above", (0,)),
    ("gui.table.table_dupes", "DropDuplicatesDialog", "TableDupesMixin",
     "_ask_drop_duplicates", ([(ENTRIES[0], ENTRIES[0])] * 2,)),
    ("gui.window.main_print", "PrintExportDialog", "PrintMixin", "_print_running_order", ()),
    ("gui.window.main_bundle", "UsbExportDialog", "BundleExportMixin", "_export_bundle", ()),
    ("gui.window.main_bundle", "UsbBundleFolderDialog", "BundleExportMixin",
     "_pick_bundle_dir", ("Gala",)),
    ("gui.window.main_export", "SaveAllDialog", "ExportMixin", "_ask_save_all", ([],)),
    ("gui.window.main_generate", "LibraryGapsDialog", "GenerateMixin", "_show_library_gaps", ()),
    ("gui.window.main_music", "MusicSpeedDialog", "MusicCheckMixin", "_check_track_speed",
     (ENTRIES[0],)),
    ("gui.window.main_kids_check", "KidTitlesDialog", "KidsCheckMixin", "_show_kid_titles",
     (None, "🧒")),
    ("gui.window.main_day_plan", "TournamentDayDialog", "DayPlanMixin", "_plan_day_decks", ()),
    ("gui.window.main_dupes", "SimilarTracksDialog", "DuplicateCheckMixin",
     "_pick_replacement", (ENTRIES[0],)),
    ("gui.window.main_global", "SimilarTracksDialog", "GlobalIndexMixin",
     "_on_similar_ready", (ENTRIES[0], [(0.9, ENTRIES[0])])),
    ("gui.window.main_paths", "FixPathsDialog", "PathFixMixin", "_fix_deck_paths", ()),
    ("gui.window.main_tags", "TagEditDialog", "TagEditMixin", "_edit_entry_tags", (ENTRIES,)),
    ("gui.window.main_tags", "CustomSourceDialog", "TagEditMixin", "_ask_custom_source", ()),
    ("gui.window.main_upkeep", "ResetDatabaseDialog", "LibraryUpkeepMixin", "_reset_database", ()),
]


def _window():
    """A window whose lists are empty: enough to get to the dialog."""
    win = mock.MagicMock()
    win._library_still_loading.return_value = False
    win.BEATS_PER_BAR = {}
    win._run_behind_busy.side_effect = OSError("not measured here")
    win._settings = {}
    win.library.lib.entries = [ENTRIES[0]]
    win.cfg.get_config.return_value = ("", "", "", [], [], False)
    win._promote_candidates.return_value = [0]
    win.row_meta.song_rows.return_value = [0]
    return win


class ModalDialogDeletedTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_a_cancelled_dialog_leaves_nothing_on_the_window(self):
        for name, ask in DIALOGS.items():
            with self.subTest(dialog=name):
                parent = QWidget()
                self.addCleanup(reap_widget, parent)
                QTimer.singleShot(0, lambda p=parent: p.findChild(QDialog).reject())
                ask(parent)
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                self.assertEqual(parent.findChildren(QDialog), [])

    def test_a_dialog_the_window_opens_is_deleted_after_its_answer(self):
        for module, dialog, owner, method, args in OPENED_BY_THE_WINDOW:
            with self.subTest(dialog=dialog):
                opened = []

                class Dialog(QDialog):
                    jump_to = chosen = None

                    def __init__(self, *_args, **_kwargs):
                        super().__init__()
                        opened.append(self)

                    def exec(self):
                        return QDialog.DialogCode.Rejected

                home = import_module(module)
                with mock.patch.object(home, dialog, Dialog), \
                        mock.patch("shared.ask.pick_folder", return_value="C:/stick"), \
                        mock.patch("planner.music.id3_frames.sample_custom", return_value=[]):
                    getattr(getattr(home, owner), method)(_window(), *args)
                self.assertEqual(len(opened), 1)
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                self.assertFalse(shiboken6.isValid(opened[0]), "the dialog stayed alive")


if __name__ == "__main__":
    unittest.main()
