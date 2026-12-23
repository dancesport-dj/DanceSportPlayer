#!/usr/bin/env python3
"""💾 Save M3U: which file each kind of deck is written to.

Run:  py -m unittest tests.gui.test_save_m3u_branches -v

`ExportMixin._save_m3u` picks the export by what the focused deck holds: a
🎨 Theme list, a 📅 day plan of several competitions (one file each), a list
seeded from a past competition (named after it), a generated playlist (named
after age / class / style). Only the last was covered; these pin the file
names of the others before the export mixin is split up.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_save_m3u_branches_"))

from tests.gui.window.test_deck_file_reveal import _entry
from tests.qt_test_support import reap_widget, stub_window_startup


def _round(name: str, comp: str, paths: list[str]) -> dict:
    """One serialized round of a stacked day-plan deck, one heat."""
    return {"name": name, "heats": 1, "ctx": {"comp": comp},
            "grid": {"0": {str(d): p for d, p in enumerate(paths)}}}


class SaveM3uBranchesTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_save_m3u_branches_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.out_dir = Path(tempfile.mkdtemp(prefix="dp_save_m3u_branches_out_"))
        patcher = mock.patch("planner.playlist.m3u.OUTPUT_DIR", self.out_dir)
        patcher.start()
        self.addCleanup(patcher.stop)
        # The stub window has no library: a saved path comes back as itself,
        # the way the app finds a library title.
        resolver = mock.patch.object(self.win, "_resolve_entry",
                                     side_effect=lambda p: _entry(Path(p).stem))
        resolver.start()
        self.addCleanup(resolver.stop)

    def _saved(self) -> list[Path]:
        return sorted(self.out_dir.glob("*.m3u*"))

    def _names(self) -> list[str]:
        """The saved file names without their date_time prefix."""
        return [p.stem.split("_", 2)[2] for p in self._saved()]

    def _text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8-sig", errors="replace")

    def _generated(self, dances=("SW", "TG"), heat=None):
        """A generated grid on the active deck: context and rows in step."""
        from gui.table.table_load import HeatGrid
        from planner.models import RoundConfig
        win = self.win
        win.age, win.dance_class, win._style = "Hgr", "D", "Standard"
        win.dances = list(dances)
        win.playlist = {"Final": [heat or [_entry(f"song_{d}", d) for d in dances]]}
        win._deckset.table.load(
            win.playlist, list(dances), [RoundConfig(name="Final", heats=1, tier="final")],
            "D", play_cb=win._play_on_desk, suggester=None, use_timbre=False,
            style="Standard", grid=HeatGrid(dynamic=True, capacity=[1]))

    # ===== Acceptance criteria =====

    def test_a_day_plan_saves_one_playlist_per_competition(self):
        self._generated()
        win = self.win
        win._deckset.table.round_ctx = {"Hgr D Std · Final": {"comp": "Hgr D Std"},
                                         "Sen C Std · Final": {"comp": "Sen C Std"}}
        data = {"dances": ["SW", "TG"], "dance_class": "D", "rounds": [
            _round("Hgr D Std · Final", "Hgr D Std", ["a_sw.mp3", "a_tg.mp3"]),
            _round("Sen C Std · Final", "Sen C Std", ["b_sw.mp3", "b_tg.mp3"])]}

        with mock.patch.object(win, "_serialize_playlist_state", return_value=data), \
                mock.patch.object(win, "_resolve_entry",
                                  side_effect=lambda p: _entry(Path(p).stem, "SW")):
            win._save_m3u()

        self.assertEqual(self._names(), ["Hgr_D_Std", "Sen_C_Std"])
        hgr, sen = self._saved()
        self.assertIn("a_sw", self._text(hgr))
        self.assertNotIn("b_sw", self._text(hgr))
        self.assertIn("b_tg", self._text(sen))

    def test_a_theme_list_saves_flat_under_its_theme_name(self):
        win = self.win
        win.mode = "Theme"
        win.theme_label = "Movie Night: 80's!"
        win.theme_entries = [_entry("theme_one"), _entry("theme_two")]
        win._deckset.table.load_theme(win.theme_entries, win.theme_label,
                                      play_cb=win._play_on_desk, suggester=None)

        win._save_m3u()

        self.assertEqual(self._names(), ["Theme_Movie_Night_80_s"])
        text = self._text(self._saved()[0])
        self.assertIn("theme_one", text)
        self.assertIn("theme_two", text)

    def test_a_replayed_competition_is_named_after_its_label(self):
        self._generated()
        self.win.replay_label = "GOC_2026_Final"
        self.win.iteration = 2

        self.win._save_m3u()

        self.assertEqual(self._names(), ["GOC_2026_Final_v2"])

    def _load_grid(self):
        """A generated grid whose TG title is about to be removed."""
        drop = _entry("drop_tg", "TG")
        self._generated(heat=[_entry("keep_sw", "SW"), drop])
        return drop

    def _remove_row_of(self, table, entry):
        row = next(r for r, m in enumerate(table.row_meta)
                   if m and m.entry is not None and m.entry.path == entry.path)
        table.remove_rows([row])

    def test_a_free_order_deck_saves_the_rows_shown(self):
        """Review 12-07 F3: after ✋ free order the panel 💾 wrote the grid
        from before the switch, with every edit since lost."""
        drop = self._load_grid()
        table = self.win._deckset.table
        table.become_player_list()
        self._remove_row_of(table, drop)

        self.win._save_m3u()

        [saved] = self._saved()
        self.assertIn("keep_sw", self._text(saved))
        self.assertNotIn("drop_tg", self._text(saved))

    def test_an_ai_flat_list_saves_the_rows_shown(self):
        """Review 12-07 F4: an AI list comes in free order; the panel 💾 wrote
        the list as loaded, not as edited."""
        win = self.win
        keep, drop = _entry("ai_keep"), _entry("ai_drop")
        win._load_flat_list([keep, drop], "AI pick")
        self._remove_row_of(win._deckset.table, drop)

        win._save_m3u()

        [saved] = self._saved()
        self.assertIn("ai_keep", self._text(saved))
        self.assertNotIn("ai_drop", self._text(saved))

    def test_a_focused_warmup_list_goes_to_its_own_save_dialog(self):
        """Review 12-07 F19: the button is enabled for the 🤸 warm-up list,
        which must save that list, not the deck behind it."""
        win = self.win
        warmup = win._deckset.warmup_table
        win.focused_table = warmup
        with mock.patch.object(win, "_on_table_save_requested") as save_as:
            win._save_m3u()
        save_as.assert_called_once_with(warmup)
        self.assertEqual(self._saved(), [])

    def _stacked(self, *comps):
        """A 📅 day-plan deck on the active deck, one round per competition."""
        self._generated()
        win = self.win
        rounds = [_round(f"{comp} · {name}", comp, [f"{n}_sw.mp3", f"{n}_tg.mp3"])
                  for n, (comp, name) in enumerate(comps)]
        win._deckset.table.round_ctx = {r["name"]: r["ctx"] for r in rounds}
        for name, value in (
                ("_serialize_playlist_state", mock.Mock(return_value={
                    "dances": ["SW", "TG"], "dance_class": "D", "rounds": rounds})),
                ("_resolve_entry", lambda p: _entry(Path(p).stem, "SW"))):
            patcher = mock.patch.object(win, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_a_save_that_cannot_be_written_says_so(self):
        """Review 2026-12-22 WB5: the error went to the log only, so a drive
        that is off looked like a save that worked."""
        win = self.win
        self._generated()
        with mock.patch("gui.window.main_export.export_m3u",
                        side_effect=OSError("drive is off")), \
                mock.patch("gui.window.main_export.ask.error") as error:
            win._save_m3u()
        error.assert_called_once_with(win, "Save Error", "drive is off")

    def test_a_theme_list_that_cannot_be_written_says_so(self):
        win = self.win
        win._load_flat_list([_entry("one")], "AI pick")
        with mock.patch("gui.window.main_export.export_flat_m3u",
                        side_effect=OSError("drive is off")), \
                mock.patch("gui.window.main_export.ask.error") as error:
            win._save_m3u()
        error.assert_called_once_with(win, "Save Error", "drive is off")

    def test_one_competition_that_fails_does_not_stop_the_others(self):
        from gui.window import main_export
        self._stacked(("Hgr D Std", "Final"), ("Sen C Std", "Final"))
        real = main_export.export_m3u

        def write(playlist, dances, name, *args, **kwargs):
            if name == "Hgr_D_Std":
                raise OSError("disk is full")
            return real(playlist, dances, name, *args, **kwargs)

        with mock.patch.object(main_export, "export_m3u", write), \
                mock.patch("gui.window.main_export.ask.error") as error:
            self.win._save_m3u()
        self.assertEqual(self._names(), ["Sen_C_Std"])
        error.assert_called_once_with(self.win, "Save Error", "Hgr D Std: disk is full")

    def test_two_labels_with_one_file_name_make_two_files(self):
        """Review 2026-12-22 WB10: the second competition was written over
        the first, and the toast counted two."""
        self._stacked(("Hgr D/Std", "Final"), ("Hgr D:Std", "Final"))
        self.win._save_m3u()
        self.assertEqual(len(self._saved()), 2)
        first, second = self._saved()
        self.assertIn("0_sw", self._text(first))
        self.assertIn("1_sw", self._text(second))

    def test_save_as_leaves_out_a_dance_hidden_in_every_round(self):
        """Review 2026-12-22 WB11: Ctrl+S wrote the dance with "(no song
        found)" per heat, which the other saves leave out."""
        self._generated()
        table = self.win._deckset.table
        with mock.patch.object(table, "confirm_delete", return_value=True):
            table._remove_dance_everywhere("TG")
        out = self.out_dir / "chosen.m3u"
        with mock.patch("gui.window.main_export.ask.save_file", return_value=str(out)):
            self.win._on_table_save_requested(table)
        text = self._text(out)
        self.assertIn("song_SW", text)
        self.assertNotIn("no song found", text)
        self.assertNotIn("TG", text)

    # ===== Core behavior =====

    def test_a_generated_playlist_is_named_after_age_class_and_style(self):
        self._generated()
        self.win.replay_label = ""
        self.win.iteration = 1

        self.win._save_m3u()

        self.assertEqual(self._names(), ["Hgr_D_Standard"])

    def test_a_focused_wishlist_goes_to_its_own_save_dialog(self):
        win = self.win
        wishlist = win._deckset.wishlists[0]
        win.focused_table = wishlist
        with mock.patch.object(win, "_on_table_save_requested") as save_as:
            win._save_m3u()
        save_as.assert_called_once_with(wishlist)
        self.assertEqual(self._saved(), [])

    # ===== Coverage and null checks =====

    def test_an_empty_theme_list_saves_nothing(self):
        self.win.mode = "Theme"
        self.win.theme_entries = []
        self.win._save_m3u()
        self.assertEqual(self._saved(), [])

    def test_an_empty_deck_saves_nothing(self):
        self.win.playlist = {}
        self.win._save_m3u()
        self.assertEqual(self._saved(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
