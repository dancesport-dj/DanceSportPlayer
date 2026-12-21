#!/usr/bin/env python3
"""🏆 The tournament set's own play length per dance.

Run:  py -m unittest tests.gui.test_dance_play_secs -v

A heat is timed per dance — a Viennese Waltz cut at 1:30, a Waltz at 1:37 —
so the 🏆 set can give a dance a length of its own, kept in ⚙ Settings. It only
counts while a list stands on the set: nudge that list's length by hand and
its one length is every dance's again. The ▶ Playing panel shows which length
is valid right now, with the dance named under the digits, and its −/+ and a
typed length change that dance's time rather than the list's.
"""

import os
import tempfile
import unittest

# Offscreen BEFORE any QApplication exists, and state files into a temp dir (the
# gui modules resolve those at import time — see test_gui_smoke.py).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_dancesecs_"))

from pathlib import Path

from PySide6.QtWidgets import QApplication

from gui.decks.running_order import Row
from planner.playing.play_sets import DANCE_SECS_KEY, dance_secs_of, play_set_of
from planner.terms import dance_name
from tests.qt_test_support import reap_widget, stub_window_startup


class DanceSecsOfTest(unittest.TestCase):
    """Reading the stored lengths: nothing guessed at."""

    def test_nothing_stored_is_the_shipped_lengths(self):
        """A fresh install, or a hand-edit that is no list of lengths: the
        shipped per-dance lengths (see test_play_set_defaults)."""
        self.assertEqual(dance_secs_of({})["WW"], 90)
        self.assertEqual(dance_secs_of({DANCE_SECS_KEY: "junk"}),
                         dance_secs_of({}))

    def test_a_stored_length_is_read_as_seconds(self):
        self.assertEqual(dance_secs_of({DANCE_SECS_KEY: {"WW": 90, "LW": "97"}}),
                         {"WW": 90, "LW": 97})

    def test_zero_is_full(self):
        self.assertEqual(dance_secs_of({DANCE_SECS_KEY: {"PD": 0}}), {"PD": 0})

    def test_a_length_out_of_bounds_is_pulled_in(self):
        self.assertEqual(dance_secs_of({DANCE_SECS_KEY: {"WW": 2, "LW": 99999}}),
                         {"WW": 5, "LW": 20 * 60})

    def test_an_entry_that_is_no_length_is_dropped(self):
        self.assertEqual(dance_secs_of({DANCE_SECS_KEY: {"WW": "1:30x", "LW": None,
                                                         "TG": 100}}),
                         {"TG": 100})


class _WindowCase(unittest.TestCase):
    """A real MainWindow: the length runs through its panel wiring, its list
    values and its settings save."""

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_dancesecs_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)
        self.win._settings[DANCE_SECS_KEY] = {"WW": 90}
        self.panel = self.win.desks[0].play_panel
        self.b = self.win._deckset.tableB
        self.win._on_table_focused(self.b)   # first use: the 🏆 set

    def play(self, table, dance):
        """A `dance` title of `table` is on the deck."""
        self.win._on_deck_play(table)
        if not len(table.row_meta):
            table.row_meta.append(Row(dance=dance))
        table.current_play_row = 0
        self.win.desks[0]._playback.path = Path("C:/music/title.mp3")
        self.win.desks[0]._playback.dance = dance
        self.win.desks[0]._sync_dance_len()


class PlaybackTest(_WindowCase):
    """The cut obeys the dance's own length — on the set only."""

    def test_a_list_on_the_set_cuts_a_dance_at_its_own_length(self):
        self.play(self.b, "WW")
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 90)

    def test_a_dance_without_its_own_runs_the_sets_length(self):
        self.play(self.b, "LW")
        self.assertEqual(self.win.desks[0]._play_limit_secs(),
                         play_set_of(self.win._settings, "tournament")["secs"])

    def test_a_list_nudged_off_the_set_has_one_length_for_all(self):
        self.win.desks[0]._list_vals(self.b).set("secs", 115)
        self.play(self.b, "WW")
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 115)

    def test_auto_advance_and_the_pause_keep_the_dances_length(self):
        """⏭ and the pause are how a list walks on, not how long a title
        runs. Marcel's Vorrunde on ⏭ Auto cut every dance at the set's 1:45."""
        self.panel.advance_check.setChecked(True)
        self.panel.pause_check.setChecked(True)
        self.assertTrue(self.win.desks[0]._list_vals(self.b)["advance"])
        self.play(self.b, "WW")
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 90)
        self.assertEqual(self.panel.len_lbl.text(), "1:30")

    def test_auto_without_a_pause_runs_every_title_at_the_lists_length(self):
        """Owner's report, 2026-12-20: ⏭ Auto with no pause is non-stop
        practice music, one length for every title, even at the set's 1:45."""
        self.panel.advance_check.setChecked(True)
        self.panel.pause_check.setChecked(False)
        self.play(self.b, "WW")
        secs = play_set_of(self.win._settings, "tournament")["secs"]
        self.assertEqual(self.win.desks[0]._play_limit_secs(), secs)
        self.assertEqual(self.panel.len_lbl.text(), f"{secs // 60}:{secs % 60:02d}")

    def test_without_auto_the_dances_keep_their_length_with_no_pause(self):
        self.panel.advance_check.setChecked(False)
        self.panel.pause_check.setChecked(False)
        self.play(self.b, "WW")
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 90)

    def test_the_short_track_flag_measures_against_the_dance(self):
        self.assertEqual(self.b.short_secs_cb("WW"), 90)
        self.assertEqual(self.b.short_secs_cb("LW"), 105)


class PartyListTest(_WindowCase):
    """🎉 The tournament set's per-dance lengths are a heat's: a party list
    plays its own length, full out of the box, whatever the 🏆 set says."""

    def setUp(self):
        super().setUp()
        self.party = self.win._deckset.warmup_table

    def test_a_party_list_plays_in_full_by_default(self):
        self.assertEqual(self.win.desks[0]._list_vals(self.party)["secs"], 0)
        self.play(self.party, "WW")
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 0)

    def test_a_tournament_set_that_is_also_full_does_not_pass_on_its_dances(self):
        # The 🏆 set at "full" equals the party list's own 0: the list then
        # looked like it stood on the set and was cut at the Waltz's 1:30.
        self.win._settings["tournament_set"] = {"secs": 0}
        self.play(self.party, "WW")
        self.assertIsNone(self.win.desks[0]._dance_secs(self.party, "WW"))
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 0)

    def test_the_sets_length_on_the_party_list_is_one_length_for_every_dance(self):
        tournament_secs = play_set_of(self.win._settings, "tournament")["secs"]
        self.win.desks[0]._list_vals(self.party).set("secs", tournament_secs)
        self.play(self.party, "WW")
        self.assertEqual(self.win.desks[0]._play_limit_secs(), tournament_secs)

    def test_the_panel_does_not_name_a_dance_on_the_party_list(self):
        self.win._settings["tournament_set"] = {"secs": 0}
        self.win._on_table_focused(self.party)
        self.play(self.party, "WW")
        self.assertTrue(self.panel.len_dance_lbl.isHidden())

    def test_a_deck_on_the_set_still_has_its_dances(self):
        self.play(self.b, "WW")
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 90)


class PanelTest(_WindowCase):
    """The panel says which length is valid, and edits that one."""

    def test_the_panel_shows_the_dances_own_length_and_names_it(self):
        self.play(self.b, "WW")
        self.assertEqual(self.panel.len_lbl.text(), "1:30")
        self.assertFalse(self.panel.len_dance_lbl.isHidden())
        self.assertIn(dance_name("WW", "WW"), self.panel.len_dance_lbl.text())
        # No 🏆: on a Mac the wide glyph ran over the −/+ above it.
        self.assertNotIn("🏆", self.panel.len_dance_lbl.text())

    def test_a_dance_without_its_own_shows_the_lists_length(self):
        self.play(self.b, "LW")
        self.assertEqual(self.panel.len_lbl.text(), "1:45")
        self.assertTrue(self.panel.len_dance_lbl.isHidden())

    def test_the_row_picked_in_the_list_decides_before_anything_plays(self):
        self.b.setRowCount(2)
        self.b.row_meta.append(Row(dance="LW"))
        self.b.row_meta.append(Row(dance="WW"))
        self.b.setCurrentCell(1, 0)
        self.assertEqual(self.panel.len_lbl.text(), "1:30")
        self.b.setCurrentCell(0, 0)
        self.assertEqual(self.panel.len_lbl.text(), "1:45")

    def test_plus_moves_the_dances_time_not_the_lists(self):
        self.play(self.b, "WW")
        self.panel._step_len(+1)
        self.assertEqual(self.win._settings[DANCE_SECS_KEY]["WW"], 105)
        self.assertEqual(self.win.desks[0]._list_vals(self.b)["secs"], 105)
        self.assertEqual(self.panel.play_secs(), 105)
        self.assertTrue(self.panel.tournament_btn.isChecked(),
                        "the list still stands on the 🏆 set")
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 105)

    def test_stepping_never_moves_against_the_arrow(self):
        """#92: a typed 5 s went UP to 15 s on "shorter"; a typed 149 s became
        164 s on "longer" instead of reaching full."""
        panel = self.panel
        panel.dance_len = None
        for start, direction, want in ((5, -1, 5), (10, -1, 5), (15, -1, 5),
                                       (20, -1, 5), (149, +1, 0), (150, +1, 0),
                                       (135, +1, 150)):
            with self.subTest(start=start, direction=direction):
                panel._secs = start
                panel._step_len(direction)
                self.assertEqual(panel._secs, want)

    def test_a_fresh_install_nudges_one_dance_and_keeps_the_others(self):
        """Nothing stored yet: the nudged dance is written beside the shipped
        lengths, not instead of them."""
        del self.win._settings[DANCE_SECS_KEY]
        self.play(self.b, "WW")
        self.panel._step_len(+1)
        stored = self.win._settings[DANCE_SECS_KEY]
        self.assertEqual(stored["WW"], 105)
        self.assertEqual(stored["TG"], 97)
        self.assertEqual(stored["LW"], 90)

    def test_a_typed_length_lands_on_the_dance(self):
        self.play(self.b, "WW")
        self.panel._on_len_typed()
        self.panel.len_edit.setText("1:35")
        self.panel._commit_len_typed()
        self.assertEqual(self.win._settings[DANCE_SECS_KEY]["WW"], 95)
        self.assertEqual(self.panel.len_lbl.text(), "1:35")
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 95)

    def test_off_the_set_the_panel_edits_the_lists_length_again(self):
        self.win.desks[0]._list_vals(self.b).set("secs", 115)
        self.win._on_table_focused(self.win._deckset.tableA)
        self.win._on_table_focused(self.b)
        self.play(self.b, "WW")
        self.assertTrue(self.panel.len_dance_lbl.isHidden())
        self.panel._step_len(+1)
        self.assertEqual(self.win._settings[DANCE_SECS_KEY]["WW"], 90)
        self.assertEqual(self.win.desks[0]._list_vals(self.b)["secs"], 130)


class OtherListTest(_WindowCase):
    """Marcel: the panel on a list that is not playing shows that list's
    picked row, and says in orange that it is not what plays now."""

    def pick(self, table, *dances):
        """`table` holds rows of `dances`, and the panel is on it."""
        table.setRowCount(len(dances))
        for dance in dances:
            table.row_meta.append(Row(dance=dance))
        self.win._on_table_focused(table)

    # ===== Acceptance criteria =====
    def test_the_picked_row_of_another_list_decides_while_one_plays(self):
        self.play(self.b, "LW")
        a = self.win._deckset.tableA
        self.pick(a, "LW", "WW")
        a.setCurrentCell(1, 0)
        self.assertEqual(self.panel.len_lbl.text(), "1:30")
        a.setCurrentCell(0, 0)
        self.assertEqual(self.panel.len_lbl.text(), "1:45")

    def test_another_list_while_one_plays_says_so_in_orange(self):
        self.play(self.b, "WW")
        self.pick(self.win._deckset.tableA, "LW")
        self.assertFalse(self.panel.not_playing_lbl.isHidden())
        self.assertIn("#b8860b", self.panel.not_playing_lbl.styleSheet())

    def test_the_wishlist_while_a_list_plays_says_so_too(self):
        self.play(self.b, "WW")
        self.pick(self.win._deckset.wishlist, "LW")
        self.assertFalse(self.panel.not_playing_lbl.isHidden())

    def test_the_note_has_its_two_lines_the_moment_it_shows(self):
        """Marcel 2026-12-06: "when i switch it takes the ui a moment before
        the text is displays correctly in 2 lines with button below". A
        word-wrapped label is laid out at one line first and grows a layout
        pass later; a reserved height then padded a wide panel and crowded a
        narrow one ("title overlay or has too much padding"). The note breaks
        its own line, so its first size is its real one, at any width."""
        self.play(self.b, "WW")
        self.pick(self.win._deckset.tableA, "LW")
        label = self.panel.not_playing_lbl
        self.assertFalse(label.wordWrap())
        self.assertEqual(label.text().count("\n"), 1)
        self.assertEqual(label.minimumHeight(), 0)
        self.assertGreaterEqual(label.sizeHint().height(),
                                2 * label.fontMetrics().height())

    def test_the_note_clears_the_digits_on_the_click_itself(self):
        """Marcel 2026-12-07, a screenshot after clicking another list: the
        note's second line under "1:32", with "Cha-Cha — its own length"
        below. The panel only grew at the scroll area's next layout round, so
        the first frame squeezed the note to one line."""
        self.win.resize(1400, 900)
        self.win.play_scroll.setFixedWidth(300)
        self.win.show()
        self.win.mode_play_btn.click()
        self.app.processEvents()
        self.play(self.b, "LW")
        self.app.processEvents()
        a = self.win._deckset.tableA
        self.pick(a, "WW")
        a.setCurrentCell(0, 0)   # no event round after the click
        note, digits = self.panel.not_playing_lbl, self.panel.len_lbl
        self.assertFalse(self.panel.len_dance_lbl.isHidden())
        self.assertGreaterEqual(note.height(), note.sizeHint().height())
        note_bottom = note.mapTo(self.panel, note.rect().bottomLeft()).y()
        self.assertLess(note_bottom, digits.mapTo(self.panel, digits.rect().topLeft()).y())

    def test_the_note_stays_clear_when_both_dances_have_their_own_length(self):
        """Marcel 2026-12-07, after the fix above: "i still get on playlis2
        the problem" — on Cha-Cha, not on Langsamer Walzer. Both have their
        own length in his set: the dance line came back with the click on the
        row, and the boxes above it kept the height from before, for good."""
        self.win._settings[DANCE_SECS_KEY] = {"LW": 90, "CC": 92}
        self.win.resize(1400, 900)
        self.win.play_scroll.setFixedWidth(260)
        self.win.show()
        self.win.mode_play_btn.click()
        self.app.processEvents()
        self.play(self.b, "LW")
        self.app.processEvents()
        a = self.win._deckset.tableA
        self.pick(a, "CC")
        a.setCurrentCell(0, 0)
        self.assert_the_note_clears_the_digits()   # on the click itself
        for _ in range(3):
            self.app.processEvents()
        self.assert_the_note_clears_the_digits()   # and for good

    def test_the_note_gets_its_room_after_the_playing_lists_own_dance_line(self):
        """Marcel 2026-12-07, a third screenshot: still under the digits on
        list 2, after list 1 — playing, with its own dance line — had been
        on the panel. The panel's first layout items were never deleted, so
        the length box's item in the body kept that height for good."""
        self.win._settings[DANCE_SECS_KEY] = {"LW": 90, "CC": 92}
        self.win.resize(1400, 900)
        self.win.play_scroll.setFixedWidth(400)
        self.win.show()
        self.win.mode_play_btn.click()
        self.app.processEvents()
        a = self.win._deckset.tableA
        self.pick(a, "LW")
        a.setCurrentCell(0, 0)
        self.play(a, "LW")   # the panel on the list playing: digits + dance line
        for _ in range(5):
            self.app.processEvents()
        self.pick(self.b, "CC")
        self.b.setCurrentCell(0, 0)
        for _ in range(5):
            self.app.processEvents()
        self.assert_the_note_clears_the_digits()
        self.assertGreaterEqual(self.panel.len_lbl.height(), self.panel.len_minus.height())

    def assert_the_note_clears_the_digits(self):
        note, digits = self.panel.not_playing_lbl, self.panel.len_lbl
        self.assertGreaterEqual(note.height(), note.sizeHint().height())
        note_bottom = note.mapTo(self.panel, note.rect().bottomLeft()).y()
        self.assertLess(note_bottom, digits.mapTo(self.panel, digits.rect().topLeft()).y())

    # ===== Core behavior =====
    def test_back_on_the_list_playing_the_note_goes(self):
        self.play(self.b, "WW")
        self.pick(self.win._deckset.tableA, "LW")
        self.win._on_table_focused(self.b)
        self.assertTrue(self.panel.not_playing_lbl.isHidden())

    def test_when_the_music_stops_the_note_goes(self):
        self.play(self.b, "WW")
        self.pick(self.win._deckset.tableA, "LW")
        self.b.current_play_row = -1
        self.win.desks[0]._playback.path = None
        self.win.desks[0]._sync_dance_len()
        self.assertTrue(self.panel.not_playing_lbl.isHidden())

    def test_with_nothing_playing_there_is_no_note(self):
        self.pick(self.win._deckset.tableA, "LW")
        self.assertTrue(self.panel.not_playing_lbl.isHidden())

    def test_a_library_audition_is_no_list_playing(self):
        # A pre-listen from the library loads a file with no ▶ row anywhere.
        self.pick(self.win._deckset.tableA, "LW")
        self.win.desks[0]._playback.path = Path("C:/music/title.mp3")
        self.win.desks[0]._sync_dance_len()
        self.assertTrue(self.panel.not_playing_lbl.isHidden())


class OtherTitleTest(_WindowCase):
    """Marcel 2026-12-07: "if i am in a tournament playlist and it is playing
    f.e. a chacha and i select a rumba i would also like to see the settings
    applied for this rumba with a hint that currently another title is
    playing". Elsewhere a list's settings are the same for all its titles."""

    def setUp(self):
        super().setUp()
        self.win._settings[DANCE_SECS_KEY] = {"CC": 92, "RB": 97}
        self.b.setRowCount(2)
        self.b.row_meta.append(Row(dance="CC"))
        self.b.row_meta.append(Row(dance="RB"))
        self.play(self.b, "CC")   # row 0 plays
        self.b.setCurrentCell(0, 0)

    def note(self) -> str:
        label = self.panel.not_playing_lbl
        return "" if label.isHidden() else label.text().replace("\n", " ")

    # ===== Acceptance criteria =====
    def test_a_rumba_picked_while_the_cha_cha_plays_shows_the_rumbas_length(self):
        self.b.setCurrentCell(1, 0)
        self.assertEqual(self.panel.len_lbl.text(), "1:37")
        self.assertIn(dance_name("RB", "RB"), self.panel.len_dance_lbl.text())

    def test_it_says_that_another_title_is_playing(self):
        self.b.setCurrentCell(1, 0)
        self.assertEqual(self.note(),
                         "These settings are for the picked title, not the one playing now")

    # ===== Core behavior =====
    def test_on_the_title_playing_it_shows_that_ones_and_no_note(self):
        self.b.setCurrentCell(1, 0)
        self.b.setCurrentCell(0, 0)
        self.assertEqual(self.panel.len_lbl.text(), "1:32")
        self.assertEqual(self.note(), "")

    def test_plus_moves_the_picked_dances_time(self):
        self.b.setCurrentCell(1, 0)
        self.panel._step_len(+1)
        self.assertEqual(self.win._settings[DANCE_SECS_KEY]["RB"], 97 + 15)
        self.assertEqual(self.win._settings[DANCE_SECS_KEY]["CC"], 92)
        self.assertEqual(self.win.desks[0]._play_limit_secs(), 92, "the Cha-Cha keeps its cut")

    def test_another_cha_cha_picked_has_the_same_settings_and_no_note(self):
        """Marcel 2026-12-07: "it also comes for same dance genre, but if we
        select a chacha it has same setting for all titles in this playlist"."""
        self.b.setRowCount(3)
        self.b.row_meta.append(Row(dance="CC"))
        self.b.setCurrentCell(2, 0)
        self.assertEqual(self.panel.len_lbl.text(), "1:32")
        self.assertEqual(self.note(), "")

    def test_a_list_off_the_set_keeps_the_title_playing_on_the_panel(self):
        """Off the 🏆 set every title of a list has the same settings."""
        self.win.desks[0]._list_vals(self.b).set("secs", 120)
        self.b.setCurrentCell(1, 0)
        self.assertEqual(self.note(), "")


class WishlistPauseNoteTest(_WindowCase):
    """⭐ A wishlist never gets the 🎶 pause music (`_wishlist_on_air`); the
    grey line under the pause says so while the panel shows one."""

    # ===== Acceptance criteria =====
    def test_a_focused_wishlist_says_its_pause_plays_no_music(self):
        """Marcel 2026-12-07: "if we have focus on a whishlist and pause is
        on than the grey text for the pause music is wrong. for whishlists
        it is deactivated so it should say so"."""
        self.win._on_table_focused(self.win._deckset.wishlist)
        self.assertIn("wishlist", self.panel.pause_hint_lbl.text())

    # ===== Core behavior =====
    def test_back_on_a_playlist_the_queue_line_returns(self):
        self.win._on_table_focused(self.win._deckset.wishlist)
        self.win._on_table_focused(self.b)
        self.assertIn("▶", self.panel.pause_hint_lbl.text())
        self.assertNotIn("wishlist", self.panel.pause_hint_lbl.text())


class SettingsGridTest(unittest.TestCase):
    """⚙ Settings → 🎛 Playsets: a length per dance in the 🏆 box."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, settings):
        from gui.dialogs.settings_dialog import SettingsDialog
        dlg = SettingsDialog(settings)
        self.addCleanup(reap_widget, dlg)
        return dlg

    def combo(self, dlg, dance):
        return dlg.dance_len_combos[dance][0]

    def test_untouched_the_shipped_lengths_are_written(self):
        self.assertEqual(self.dialog({}).values()[DANCE_SECS_KEY],
                         dance_secs_of({}))

    def test_a_list_emptied_before_stays_empty(self):
        # …but for the Paso Doble, which has no "set's length" to fall back on.
        self.assertEqual(
            self.dialog({DANCE_SECS_KEY: {}}).values()[DANCE_SECS_KEY],
            {"PD": 0})

    def test_stored_lengths_come_back_as_they_were(self):
        dlg = self.dialog({DANCE_SECS_KEY: {"WW": 90, "LW": 97, "PD": 0}})
        self.assertEqual(self.combo(dlg, "WW").currentText(), "1:30")
        self.assertEqual(self.combo(dlg, "LW").currentText(), "1:37")
        self.assertEqual(dlg.values()[DANCE_SECS_KEY],
                         {"WW": 90, "LW": 97, "PD": 0})

    def test_a_picked_rung_and_a_typed_length_are_saved(self):
        dlg = self.dialog({DANCE_SECS_KEY: {}})
        ww = self.combo(dlg, "WW")
        ww.setCurrentIndex(ww.findData(90))
        self.combo(dlg, "LW").setEditText("1:37")
        self.assertEqual(dlg.values()[DANCE_SECS_KEY],
                         {"WW": 90, "LW": 97, "PD": 0})

    def test_back_to_the_sets_length_drops_the_dance(self):
        dlg = self.dialog({DANCE_SECS_KEY: {"WW": 90}})
        self.combo(dlg, "WW").setCurrentIndex(0)
        self.assertEqual(dlg.values()[DANCE_SECS_KEY], {"PD": 0})

    def test_a_typed_slip_keeps_the_length_it_opened_on(self):
        dlg = self.dialog({DANCE_SECS_KEY: {"WW": 90}})
        self.combo(dlg, "WW").setEditText("1:")
        self.assertEqual(dlg.values()[DANCE_SECS_KEY], {"WW": 90, "PD": 0})


class PasoDobleLengthTest(unittest.TestCase):
    """🐂 Marcel: "paso doble has only full as option i would like to
    configure there the paso doble highlight stop 1,2,3 besides full, other
    values makes no sense. if selected it should fill or disable the pd stop
    after highlight checkbox"."""

    setUpClass = SettingsGridTest.setUpClass
    dialog = SettingsGridTest.dialog
    combo = SettingsGridTest.combo

    def pd(self, dlg):
        return dlg.set_widgets["tournament"]["pd"]

    def test_full_or_one_of_two_highlights(self):
        """Marcel: "full, after highlight 1 and 2, 3 = full"."""
        combo = self.combo(self.dialog({}), "PD")
        self.assertEqual([combo.itemText(i) for i in range(combo.count())],
                         ["full", "after highlight 1", "after highlight 2"])
        self.assertFalse(combo.isEditable())

    def test_a_third_highlight_in_the_set_reads_as_full(self):
        dlg = self.dialog({"tournament_set": {"pd_stop": True, "pd_n": 3}})
        self.assertEqual(self.combo(dlg, "PD").currentText(), "full")

    def test_a_highlight_ticks_the_stop_and_picks_it(self):
        dlg = self.dialog({})
        self.combo(dlg, "PD").setCurrentIndex(2)
        stop, n, _delay = self.pd(dlg)
        self.assertTrue(stop.isChecked())
        self.assertEqual(n.value(), 2)
        vals = dlg.values()
        self.assertEqual(vals["tournament_set"]["pd_stop"], True)
        self.assertEqual(vals["tournament_set"]["pd_n"], 2)
        # The highlight ends it, so the dance itself runs in full.
        self.assertEqual(vals[DANCE_SECS_KEY]["PD"], 0)

    def test_full_unticks_the_stop(self):
        dlg = self.dialog({"tournament_set": {"pd_stop": True, "pd_n": 2}})
        self.combo(dlg, "PD").setCurrentIndex(0)
        self.assertFalse(self.pd(dlg)[0].isChecked())
        self.assertEqual(dlg.values()["tournament_set"]["pd_stop"], False)

    def test_it_opens_on_the_sets_highlight_stop(self):
        # A fresh install stops after the 2nd, like a stored stop does.
        self.assertEqual(self.combo(self.dialog({}), "PD").currentIndex(), 2)
        dlg = self.dialog({"tournament_set": {"pd_stop": False, "pd_n": 2}})
        self.assertEqual(self.combo(dlg, "PD").currentIndex(), 0)

    def test_it_follows_the_checkbox_and_the_number(self):
        dlg = self.dialog({})
        stop, n, _delay = self.pd(dlg)
        stop.setChecked(True)
        n.setValue(1)
        self.assertEqual(self.combo(dlg, "PD").currentIndex(), 1)
        stop.setChecked(False)
        self.assertEqual(self.combo(dlg, "PD").currentIndex(), 0)

    def test_the_party_sets_paso_doble_is_left_alone(self):
        dlg = self.dialog({})
        self.combo(dlg, "PD").setCurrentIndex(2)
        party = dlg.values()["party_set"]
        self.assertEqual((party["pd_stop"], party["pd_n"]), (True, 2))
        dlg.set_widgets["party"]["pd"][0].setChecked(False)
        self.assertEqual(self.combo(dlg, "PD").currentIndex(), 2)

    def test_its_text_is_translated(self):
        from planner.i18n.lang_de import CATALOG
        combo = self.combo(self.dialog({}), "PD")
        for text in ("after highlight %d", combo.toolTip()):
            with self.subTest(text=text[:20]):
                self.assertIn(text, CATALOG)


if __name__ == "__main__":
    unittest.main()
