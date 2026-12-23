#!/usr/bin/env python3
"""🚦 Ready? — the event pre-flight dialog.

Run:  py -m unittest tests.gui.dialogs.test_readiness_dialog -v

The 🚦 Check menu's first entry grades what will be played (every deck that
holds titles and the Eintanzen list) and shows one traffic light per check.
Each yellow or red line has a button that runs the existing fix — 🧭 Fix paths,
the 📊 / 🔇 / 🐂 library passes, 🔁 Check duplicates, 🎵 the music report — and
↻ grades again afterwards. The files / duplicates / music headings open their
full tool even when the line is green.
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_ready_"))

from planner.event import readiness
from planner.event.readiness import FAIL, OK, WARN
from planner.generate.suggester import PlaylistSuggester
from planner.lyrics import kids
from planner.lyrics.kids import for_kids
from planner.models import MusicEntry, RoundConfig
from planner.music.library import MusicLibrary
from tests.qt_test_support import reap_widget, stub_window_startup


class _ReadyBase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        cls.settings_dir = tempfile.mkdtemp(prefix="dp_ready_qs_")
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,
                          QSettings.Scope.UserScope, cls.settings_dir)
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)
        self.dir = Path(tempfile.mkdtemp(prefix="dp_ready_music_"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.win.library.cache = None   # no measurements known: only files + duplicates
        # This machine's battery is not part of these evenings; the line has
        # its own tests in tests.player.audio.test_power_status.
        patcher = mock.patch("gui.window.main_music.power_status", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)
        # A machine with several outputs and no pre-listen card chosen would
        # make every evening yellow here; the line has its own test below.
        shared = mock.patch.object(self.win.audio_device, "cue_shares_music",
                                   return_value=False)
        shared.start()
        self.addCleanup(shared.stop)

    def entry(self, name, dance="LW", exists=True) -> MusicEntry:
        path = self.dir / f"{name}.mp3"
        if exists:
            path.write_bytes(b"ID3")
        return MusicEntry(path=path, title=name, dance=dance, popularity=3)

    def load(self, *entries):
        lib = MusicLibrary()
        lib.entries.extend(entries)
        self.win.library.lib = lib
        self.win._deckset.tableB.load(
            {"Finale": [[e] for e in entries]}, ["LW"],
            [RoundConfig(name="Finale", heats=len(entries), tier="final")], "S",
            play_cb=self.win._play_on_desk, suggester=PlaylistSuggester(lib),
            use_timbre=False, style="Standard")

    def open_dialog(self):
        self.win._check_readiness()
        dlg = self.win.ready_dlg
        self.assertIsNotNone(dlg)
        return dlg


class ReadinessDialogTest(_ReadyBase):

    def test_a_missing_file_turns_the_light_red(self):
        self.load(self.entry("Valse"), self.entry("Gone", exists=False))
        dlg = self.open_dialog()
        self.assertEqual(dlg.level, FAIL)
        self.assertIn("paths", dlg.fix_buttons)

    def test_the_fix_button_runs_the_path_fixer(self):
        self.load(self.entry("Gone", exists=False))
        dlg = self.open_dialog()
        with mock.patch.object(self.win, "_fix_deck_paths") as fix:
            dlg.fix_buttons["paths"].click()
        fix.assert_called_once()

    def test_a_clean_evening_is_green_without_fix_buttons(self):
        self.load(self.entry("Valse"), self.entry("Quickstep"))
        dlg = self.open_dialog()
        self.assertEqual((dlg.level, dlg.fix_buttons), (OK, {}))

    def test_an_empty_desk_is_yellow(self):
        self.assertEqual(self.open_dialog().level, WARN)

    def test_check_again_grades_anew(self):
        gone = self.entry("Gone", exists=False)
        self.load(gone)
        dlg = self.open_dialog()
        gone.path.write_bytes(b"ID3")
        dlg.recheck_btn.click()
        self.assertEqual(dlg.level, OK)

    def test_a_second_click_reuses_the_open_dialog(self):
        self.load(self.entry("Valse"))
        first = self.open_dialog()
        self.assertIs(self.open_dialog(), first)

    def test_a_green_heading_still_opens_its_tool(self):
        self.load(self.entry("Valse"))
        dlg = self.open_dialog()
        self.assertEqual(set(dlg.tool_links), {"files", "duplicates", "music"})
        with mock.patch.object(self.win, "_fix_deck_paths") as fix, \
                mock.patch.object(self.win, "_check_music") as music:
            dlg.tool_links["files"].linkActivated.emit("#")
            dlg.tool_links["music"].linkActivated.emit("#")
        fix.assert_called_once()
        music.assert_called_once()

    def test_fix_paths_stands_in_the_button_column_even_when_green(self):
        """Marcel: "align fix button also right" - with the other fix buttons."""
        self.load(self.entry("Valse"))
        dlg = self.open_dialog()
        btn = dlg.paths_btn
        _row, column, _rs, _cs = dlg.grid.getItemPosition(dlg.grid.indexOf(btn))
        self.assertEqual(column, 2)
        with mock.patch.object(self.win, "_fix_deck_paths") as fix:
            btn.click()
        fix.assert_called_once()

    def test_a_red_files_line_has_one_fix_paths_button(self):
        self.load(self.entry("Gone", exists=False))
        dlg = self.open_dialog()
        self.assertIs(dlg.fix_buttons["paths"], dlg.paths_btn)
        from PySide6.QtWidgets import QPushButton
        caption = dlg.paths_btn.text()
        self.assertEqual(
            [b for b in dlg.findChildren(QPushButton) if b.text() == caption],
            [dlg.paths_btn])

    def test_a_music_suspect_is_yellow_with_the_report_one_click_away(self):
        valse = self.entry("Valse")
        self.load(valse)
        found = ([(valse, 3, 0.0, 60, ["⏱ too short"], ["Finale"])], 1, 0, [], True)
        with mock.patch.object(self.win, "_compute_music_suspects", return_value=found):
            dlg = self.open_dialog()
        self.assertEqual(dlg.level, WARN)
        self.assertIn("music", dlg.fix_buttons)
        with mock.patch.object(self.win, "_check_music") as music:
            dlg.fix_buttons["music"].click()
        music.assert_called_once()

    def test_a_cancelled_music_check_leaves_its_line_out(self):
        self.load(self.entry("Valse"))
        with mock.patch.object(self.win, "_music_suspects_with_progress",
                               return_value=None):
            dlg = self.open_dialog()
        self.assertNotIn("music", dlg.tool_links)
        self.assertEqual(dlg.level, OK)


class DeskLinesTest(_ReadyBase):
    """🔈 outputs, 🎛 controller and ☀ keep-awake beside the music checks."""

    def keys(self):
        return [f.key for f in self.win._readiness_findings()]

    def test_the_outputs_and_keep_awake_are_always_graded(self):
        self.load(self.entry("Valse"))
        self.assertEqual(self.keys()[-2:], ["outputs", "awake"])

    def test_an_unplugged_music_card_is_red_with_its_own_headline(self):
        self.load(self.entry("Valse"))
        with mock.patch.object(self.win.audio_device, "unplugged",
                               return_value=[("music", "Out 1/2 (USB)")]):
            dlg = self.open_dialog()
        self.assertEqual(dlg.level, FAIL)
        self.assertIn("output", dlg.headline.text())
        with mock.patch.object(self.win, "_open_settings") as settings:
            dlg.fix_buttons["outputs"].click()
        settings.assert_called_once()

    def test_pre_listen_sharing_the_music_output_is_only_yellow(self):
        self.load(self.entry("Valse"))
        with mock.patch.object(self.win.audio_device, "cue_shares_music",
                               return_value=True):
            dlg = self.open_dialog()
        self.assertEqual(dlg.level, WARN)
        self.assertIn("outputs", dlg.fix_buttons)

    def test_choosing_the_outputs_opens_settings_on_the_sound_tab(self):
        """The outputs are picked on 🔊 Sound & player — the fix lands there,
        not on ⚙ General, where nothing about them can be changed."""
        from PySide6.QtWidgets import QTabWidget

        from gui.dialogs.settings_dialog import SettingsDialog

        self.load(self.entry("Valse"))
        with mock.patch.object(self.win.audio_device, "unplugged",
                               return_value=[("music", "Out 1/2 (USB)")]):
            dlg = self.open_dialog()
        shown = []

        def look(settings_dlg):
            tabs = settings_dlg.findChild(QTabWidget)
            shown.append(tabs.tabText(tabs.currentIndex()))
            return 0    # Cancel: nothing to apply

        with mock.patch.object(SettingsDialog, "exec", look):
            dlg.fix_buttons["outputs"].click()
        self.assertEqual(shown, ["🔊 Sound"])

    def test_a_controller_left_at_home_is_only_yellow(self):
        self.load(self.entry("Valse"))
        self.win._settings["controller"] = {"kind": "midi", "device": "nanoKONTROL2"}
        self.assertEqual(self.win.controller_status()[0], False)
        dlg = self.open_dialog()
        self.assertEqual(dlg.level, WARN)
        with mock.patch.object(self.win, "open_controller_window") as window:
            dlg.fix_buttons["controller"].click()
        window.assert_called_once()

    def test_no_controller_set_up_has_no_line(self):
        self.load(self.entry("Valse"))
        self.win._settings.pop("controller", None)
        self.assertNotIn("controller", self.keys())

    def test_keep_awake_off_is_yellow_and_its_fix_turns_it_on(self):
        self.load(self.entry("Valse"))
        self.win.desks[0].play_panel.awake_check.setChecked(False)
        dlg = self.open_dialog()
        self.assertEqual(dlg.level, WARN)
        dlg.fix_buttons["awake"].click()
        self.assertTrue(self.win.desks[0].play_panel.keep_awake())
        self.assertEqual(dlg.level, OK)


class KidsLineTest(_ReadyBase):
    """🧒 A deck for Kinder or Junioren is checked for titles not for kids."""

    def setUp(self):
        super().setUp()
        self.win.library.cache = mock.Mock()
        # Nothing measured yet: loading a title asks for these.
        for name in ("get_silences", "get_lufs", "get_tp", "get_waveform"):
            getattr(self.win.library.cache, name).return_value = None

    def kids_line(self, age, found=([], [])):
        with mock.patch.object(self.win, "_deck_meta", return_value={"age": age}), \
                mock.patch("gui.window.main_kids_check.kid_check", return_value=found) as check:
            return self.win._kids_finding(), check

    # ===== Acceptance criteria =====
    def test_a_flagged_title_on_a_kids_deck_is_yellow(self):
        rude, fine = self.entry("Rude"), self.entry("Fine")
        self.load(rude, fine)
        line, check = self.kids_line("Junioren", ([rude.path], []))
        self.assertEqual((line.key, line.level), ("kids", WARN))
        self.assertEqual(check.call_args.args,
                         ([rude.path, fine.path], self.win.library.cache.recorded_fingerprint))

    def test_the_maybes_get_a_sentence_of_their_own(self):
        rude, mild = self.entry("Rude"), self.entry("Mild")
        self.load(rude, mild)
        with mock.patch("gui.window.main_kids_check.kid_maybe", return_value=[mild.path]):
            line, _check = self.kids_line("Junioren", ([rude.path, mild.path], []))
        self.assertIn("maybe not for kids", line.detail)

    def test_a_green_kids_line_still_opens_the_table_of_its_titles(self):
        """Marcel 2026-12-06: "the kids round check should have a button open
        a dialog which shows a table where we can see which title markes how"."""
        green = readiness.kids_finding(1, [], [])
        self.assertEqual(green.level, OK)
        with mock.patch.object(self.win, "_readiness_findings", return_value=[green]):
            dlg = self.open_dialog()
        with mock.patch("gui.window.main_kids_check.KidTitlesDialog") as table:
            dlg.fix_buttons["kids"].click()
        table.assert_called_once()
        self.assertEqual(table.call_args.kwargs["parent"], dlg)
        table.return_value.exec.assert_called_once()

    def test_the_line_is_graded_again_once_the_kids_table_is_closed(self):
        """REVIEW 2026-12-22 (DB4): the lyrics of a title graded the ready
        check at once, which destroyed the button whose click was running."""
        green = readiness.kids_finding(1, [], [])
        with mock.patch.object(self.win, "_readiness_findings", return_value=[green]) as grade:
            dlg = self.open_dialog()
            button = dlg.fix_buttons["kids"]
            with mock.patch("gui.window.main_kids_check.KidTitlesDialog") as table:
                def exec_():
                    table.call_args.kwargs["changed"]()
                    self.assertIs(dlg.fix_buttons["kids"], button)
                table.return_value.exec.side_effect = exec_
                graded = grade.call_count
                button.click()
            self.assertEqual(grade.call_count, graded + 1)
        self.assertIsNot(dlg.fix_buttons["kids"], button)

    def test_the_table_lists_each_title_with_its_mark_and_decks(self):
        rude, fine = self.entry("Rude"), self.entry("Fine")
        self.load(rude, fine)
        self.win.set_deck_name(self.win._deckset.tableB, "Kids STD")
        cache = self.win.library.cache
        cache.recorded_fingerprint.side_effect = lambda p: p.stem
        kinds = {rude.path: kids.NOT_FOR_KIDS, fine.path: kids.FINE}
        with mock.patch("gui.window.main_kids_check.kid_kinds", return_value=kinds) as split, \
                mock.patch("gui.window.main_kids_check.kid_marks", return_value={"Rude": "🚫 ✋"}):
            rows = self.win._kid_title_rows(for_kids)
        self.assertEqual([(r.path, r.kind, r.mark, r.decks) for r in rows],
                         [(rude.path, kids.NOT_FOR_KIDS, "🚫 ✋", "Kids STD"),
                          (fine.path, kids.FINE, "", "Kids STD")])
        self.assertEqual(split.call_args.args, ([rude.path, fine.path], cache.recorded_fingerprint))

    def test_a_jugend_deck_gets_its_own_line_and_no_kids_line(self):
        rude = self.entry("Rude")
        self.load(rude)
        with mock.patch.object(self.win, "_deck_meta", return_value={"age": "Jugend"}), \
                mock.patch("gui.window.main_kids_check.kid_check", return_value=([rude.path], [])):
            kids_line, youth_line = self.win._kids_finding(), self.win._youth_finding()
        self.assertIsNone(kids_line)
        self.assertEqual((youth_line.key, youth_line.level), ("youth", WARN))

    def test_a_deck_named_for_kids_is_checked_whatever_its_age(self):
        """Marcel 2026-12-06: "the ready check is not showing that titles with
        maybe are in at least one playlist with title kid or teen in it". His
        decks "Bambini_Kids_Teens_STD_final" carried the generator's
        Hauptgruppe."""
        maybe = self.entry("Maybe")
        self.load(maybe)
        for name in ("Bambini_Kids_Teens_STD_final", "Kid Latin"):
            with self.subTest(name=name):
                self.win.set_deck_name(self.win._deckset.tableB, name)
                line, _check = self.kids_line("Hauptgruppe", ([maybe.path], []))
                self.assertEqual((line.key, line.level), ("kids", WARN))

    def test_a_deck_named_for_teens_gets_the_jugend_line(self):
        rude = self.entry("Rude")
        self.load(rude)
        self.win.set_deck_name(self.win._deckset.tableB, "Teens Latin")
        with mock.patch.object(self.win, "_deck_meta", return_value={"age": "Hauptgruppe"}), \
                mock.patch("gui.window.main_kids_check.kid_check", return_value=([rude.path], [])):
            kids_line, youth_line = self.win._kids_finding(), self.win._youth_finding()
        self.assertIsNone(kids_line)
        self.assertEqual(youth_line.key, "youth")

    def test_an_adult_deck_gets_no_kids_line(self):
        self.load(self.entry("Valse"))
        line, check = self.kids_line("Hauptgruppe")
        self.assertIsNone(line)
        check.assert_not_called()

    # ===== Coverage and null checks =====
    def test_without_a_cache_nothing_can_be_checked(self):
        self.load(self.entry("Valse"))
        self.win.library.cache = None
        line, _check = self.kids_line("Kinder")
        self.assertIsNone(line)


if __name__ == "__main__":
    unittest.main(verbosity=2)
