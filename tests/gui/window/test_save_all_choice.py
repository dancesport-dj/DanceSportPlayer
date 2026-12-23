#!/usr/bin/env python3
"""💾 Save all asks what to save and where.

Run:  py -m unittest tests.gui.window.test_save_all_choice -v

"save all playlist should ask if we want a specific folder (last remembered
one like for single export) or if it should be under root path like current"
and "like on usb export it would be nice to get a list where we can select
what we want to export and where" (Marcel, 2026-12-04). One tick per list,
all ticked; the playlist folder as before, or a folder of your own that
starts at the one the single save last used, and is remembered for it.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_save_all_choice_"))

from PySide6.QtWidgets import QDialog

from gui.common import BusyDialog
from gui.dialogs.export_dialogs import SaveAllDialog
from planner.models import MusicEntry
from planner.music.library import MusicLibrary
from planner.playlist.m3u import m3u_suffix
from tests.qt_test_support import reap_widget, stub_window_startup

TMP = Path(tempfile.mkdtemp(prefix="dp_save_all_choice_files_"))


def _entry(name, dance="CC"):
    return MusicEntry(path=TMP / f"{name}.mp3", title=name, dance=dance, duration=180)


class _Answer:
    """The window, answered: `picks` ticked, into `folder` (None: the playlist
    folder), or Cancel. Keeps the names it was shown."""

    picks_given: list[int] | None = None
    folder_given: Path | None = None
    accepted = True
    shown: list[str] = []
    last_dir = ""

    def __init__(self, parent, names, root, last_dir):
        _Answer.shown = list(names)
        _Answer.last_dir = last_dir

    def deleteLater(self):
        pass

    def exec(self):
        return (QDialog.DialogCode.Accepted if self.accepted
                else QDialog.DialogCode.Rejected)

    def picks(self):
        return (list(range(len(self.shown))) if self.picks_given is None
                else self.picks_given)

    def folder(self):
        return self.folder_given


class SaveAllChoiceTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        from gui.window import main_export
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.root = Path(tempfile.mkdtemp(prefix="root_", dir=TMP))
        self.own = Path(tempfile.mkdtemp(prefix="own_", dir=TMP))
        self.win._settings["save_dir"] = str(TMP / "last")
        tracks = [_entry("a1"), _entry("b1"), _entry("w1")]
        for t in tracks:
            t.path.touch()
        self.win.library.lib = MusicLibrary()
        self.win.library.lib.entries = tracks
        self.win._deckset.tableA.load_player_list(tracks[:1], "Friday", play_cb=None)
        self.win._deckset.tableB.load_player_list(tracks[1:2], "Saturday", play_cb=None)
        _Answer.picks_given, _Answer.folder_given, _Answer.accepted = None, None, True
        box = mock.MagicMock()
        box.clickedButton.return_value = None
        for patcher in (mock.patch.object(main_export, "OUTPUT_DIR", self.root),
                        mock.patch("planner.playlist.m3u.OUTPUT_DIR", self.root),
                        mock.patch.object(main_export, "QMessageBox", return_value=box),
                        mock.patch.object(main_export, "save_settings"),
                        mock.patch.object(main_export, "SaveAllDialog", _Answer)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def written(self, folder: Path) -> list[str]:
        return sorted(p.name for p in folder.rglob("*.m3u*"))

    # ===== Acceptance criteria =====

    def test_only_the_ticked_lists_are_saved(self):
        self.win._save_all_playlists()
        self.assertEqual(len(_Answer.shown), 2)
        _Answer.picks_given = [1]
        for p in self.root.rglob("*.m3u*"):
            p.unlink()
        self.win._save_all_playlists()
        self.assertEqual(len(self.written(self.root)), 1)
        self.assertIn("Playlist_2", self.written(self.root)[0])

    def test_a_folder_of_your_own_gets_the_files_and_is_remembered(self):
        _Answer.folder_given = self.own
        self.win._save_all_playlists()
        self.assertEqual(len(self.written(self.own)), 2)
        self.assertEqual(self.written(self.root), [])
        self.assertEqual(self.win._settings["save_dir"], str(self.own))

    def test_in_a_folder_of_your_own_the_files_carry_the_list_name_only(self):
        """Marcel 2026-12-06: "the save all in a specific folder of my own
        should not containt date and hour only playlist name in m3u
        filename". The wishlists in it too."""
        self.win._deckset.wishlists[0].load_wishlist([_entry("w1")], play_cb=None,
                                                     suggester=None)
        _Answer.folder_given = self.own
        self.win._save_all_playlists()
        names = self.written(self.own)
        self.assertEqual(len(names), 3)
        for name in names:
            self.assertNotRegex(name, r"^\d{8}_\d{4}_")
        self.assertIn("Playlist_1" + m3u_suffix(), names)

    def test_the_playlist_folder_keeps_its_dated_names(self):
        self.win._save_all_playlists()
        for name in self.written(self.root):
            self.assertRegex(name, r"^\d{8}_\d{4}_")

    def test_the_window_starts_at_the_folder_the_single_save_last_used(self):
        self.win._save_all_playlists()
        self.assertEqual(_Answer.last_dir, str(TMP / "last"))

    def test_the_window_ticks_every_list_and_the_playlist_folder(self):
        dlg = SaveAllDialog(None, ["🅰 Friday", "🅱 Saturday"], self.root, str(self.own))
        self.addCleanup(reap_widget, dlg)
        self.assertEqual(dlg.picks(), [0, 1])
        self.assertIsNone(dlg.folder())
        self.assertEqual(dlg.own_dir.text(), str(self.own))
        dlg.rb_own.setChecked(True)
        self.assertEqual(dlg.folder(), self.own)

    def own_files_there(self) -> list[Path]:
        """Both decks' files already in the folder of your own, saying "old"."""
        _Answer.folder_given = self.own
        self.win._save_all_playlists()
        files = sorted(self.own.glob("*.m3u*"))
        for p in files:
            p.write_text("old", encoding="utf-8")
        return files

    def test_a_file_already_there_is_kept_unless_replace_is_picked(self):
        """Marcel 2026-12-07: "the save dialogs should aks if a file with the
        name already exits if it should overwrite, currently save all does
        not ask". Keep is the answer Enter and Escape give."""
        files = self.own_files_there()
        with mock.patch.object(self.win, "_ask_replace_file",
                               return_value="keep") as ask_it:
            self.win._save_all_playlists()
        self.assertEqual(ask_it.call_count, 2)
        self.assertEqual([p.read_text(encoding="utf-8") for p in files], ["old", "old"])

    def test_the_question_stands_above_the_progress_bar(self):
        """Marcel 2026-12-07: "the save all exits override ask dialog is shown
        behind the progress bar". The bar shows 250 ms in, also while the
        question waits, and is modal: the question is its child, so Windows
        keeps it on top."""
        self.own_files_there()
        with mock.patch.object(self.win, "_ask_replace_file",
                               return_value="keep") as ask_it:
            self.win._save_all_playlists()
        self.assertIsInstance(ask_it.call_args.kwargs["parent"], BusyDialog)

    def test_replace_writes_over_the_file(self):
        files = self.own_files_there()
        with mock.patch.object(self.win, "_ask_replace_file", return_value="replace"):
            self.win._save_all_playlists()
        for p in files:
            self.assertIn("#EXTM3U", p.read_text(encoding="utf-8"))

    def test_replace_all_asks_once_for_the_whole_save(self):
        files = self.own_files_there()
        with mock.patch.object(self.win, "_ask_replace_file",
                               return_value="all") as ask_it:
            self.win._save_all_playlists()
        self.assertEqual(ask_it.call_count, 1)
        for p in files:
            self.assertIn("#EXTM3U", p.read_text(encoding="utf-8"))

    def test_keep_all_asks_once_and_keeps_every_file(self):
        """Marcel 2026-12-07: "add in ask dialog a keep all option"."""
        files = self.own_files_there()
        with mock.patch.object(self.win, "_ask_replace_file",
                               return_value="keep_all") as ask_it:
            self.win._save_all_playlists()
        self.assertEqual(ask_it.call_count, 1)
        self.assertEqual([p.read_text(encoding="utf-8") for p in files], ["old", "old"])

    def test_a_wishlist_file_already_there_is_asked_about_too(self):
        wish = self.win._deckset.wishlists[0]
        wish.load_wishlist([_entry("w1")], play_cb=None, suggester=None)
        _Answer.picks_given = [2]
        _Answer.folder_given = self.own
        self.win._save_all_playlists()
        (wish_file,) = (self.own / "wishlists").glob("*.m3u*")
        wish_file.write_text("old", encoding="utf-8")
        with mock.patch.object(self.win, "_ask_replace_file", return_value="keep"):
            self.win._save_all_playlists()
        self.assertEqual(wish_file.read_text(encoding="utf-8"), "old")

    # ===== Core behavior =====

    def test_cancel_saves_nothing(self):
        _Answer.accepted = False
        self.win._save_all_playlists()
        self.assertEqual(self.written(self.root), [])

    def test_wishlists_go_into_their_folder_inside_your_own(self):
        wish = self.win._deckset.wishlists[0]
        wish.load_wishlist([_entry("w1")], play_cb=None, suggester=None)
        _Answer.folder_given = self.own
        self.win._save_all_playlists()
        self.assertEqual(wish.m3u_path.parent, self.own / "wishlists")

    def test_nothing_ticked_cannot_be_saved(self):
        dlg = SaveAllDialog(None, ["🅰 Friday"], self.root, "")
        self.addCleanup(reap_widget, dlg)
        dlg.ticks[0].setChecked(False)
        self.assertFalse(dlg.ok.isEnabled())

    def test_a_name_that_starts_with_its_badge_shows_it_once(self):
        # Marcel, 2026-12-04: "it shows double icons, if we have same icons
        # only show it single".
        wish = self.win._deckset.wishlists[0]
        wish.load_wishlist([_entry("w1")], play_cb=None, suggester=None)
        self.win.deck(wish).name = "⭐ Requests"
        self.win._save_all_playlists()
        self.assertIn("⭐ Requests", _Answer.shown)
        self.assertNotIn("⭐ ⭐ Requests", _Answer.shown)

    # ===== Coverage and null checks =====

    def test_an_own_folder_left_empty_cannot_be_saved_to(self):
        dlg = SaveAllDialog(None, ["🅰 Friday"], self.root, "")
        self.addCleanup(reap_widget, dlg)
        dlg.rb_own.setChecked(True)
        self.assertFalse(dlg.ok.isEnabled())


if __name__ == "__main__":
    unittest.main()
