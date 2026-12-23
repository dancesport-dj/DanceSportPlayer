#!/usr/bin/env python3
"""Tests for the 🔀 dialog on the party list: random, or a refresh of the
proven start with titles from further down.

Run:  py -m unittest tests.gui.test_party_shuffle_dialog -v
"""

import datetime as dt
import os
import random
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pshuffle_dlg_"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QLabel, QWidget

import gui.dialogs.party_shuffle_dialog as dialog_mod
import gui.window.main_warmup as warmup_mod
from gui.decks.deck_set import DeckSet
from gui.dialogs.party_shuffle_dialog import (
    PartyShuffleDialog,
    PastEvening,
    ShuffleChoice,
    ask_party_shuffle,
)
from gui.table.playlist_table import PlaylistTable
from gui.window.main_generate import GenerateMixin
from planner.generate.warmup import warmup_code
from planner.models import MusicEntry
from planner.playing.play_log import Evening
from planner.playlist.planned import path_key
from tests.qt_test_support import reap_widget

DANCES = ("LW", "TG", "WW", "SF", "QS", "SA", "CC", "RB", "PD", "JI")
LAKESIDE = Evening(dt.datetime(2030, 10, 31, 20), dt.datetime(2030, 11, 1, 1), 57)
RIVERSIDE = Evening(dt.datetime(2030, 11, 7, 20), dt.datetime(2030, 11, 8, 0), 44)
PAST = (PastEvening(LAKESIDE, "31.10.2030  ·  57 titles  ·  Autumn Ball Lakeside", True),
         PastEvening(RIVERSIDE, "07.11.2030  ·  44 titles  ·  Dance Night Riverside", False))


def _e(dance, n):
    return MusicEntry(path=Path(f"/music/{dance}{n}.mp3"), title=f"{dance} {n}",
                      dance=dance, duration=150)


class _Win(QWidget):
    def __init__(self):
        super().__init__()
        self._settings = {"app_mode": "both"}


class PartyShuffleDialogTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        random.seed(3)

    def window(self):
        host = _Win()
        self.addCleanup(reap_widget, host)
        t = PlaylistTable()
        t.setParent(host)
        entries = [_e(d, n) for n in range(1, 7) for d in DANCES]
        t.load_warmup(entries, "ETDS Party", "", "S", True, lambda _p: None, None)
        w = SimpleNamespace(_deckset=DeckSet(), warmup_opts={}, _settings={},
                            statusBar=mock.Mock())
        w._deckset.warmup_table = t
        w._shuffle_warmup = mock.Mock()
        w._refresh_warmup = lambda choice: GenerateMixin._refresh_warmup(w, choice)
        return w, t

    def evening_dialog(self):
        dlg = PartyShuffleDialog(None, 60, ShuffleChoice(refresh=True), PAST)
        self.addCleanup(reap_widget, dlg)
        return dlg

    def entries(self, t):
        return t.row_meta.entries()

    def ask(self, w, choice):
        with mock.patch.object(warmup_mod, "ask_party_shuffle", return_value=choice):
            GenerateMixin._ask_and_shuffle_warmup(w)

    # ===== Acceptance criteria =====

    def test_random_is_the_default(self):
        dlg = PartyShuffleDialog(None, 60, ShuffleChoice())
        self.addCleanup(reap_widget, dlg)
        self.assertFalse(dlg.choice().refresh)

    def test_refresh_in_order_brings_titles_from_below_into_the_start(self):
        w, t = self.window()
        before = self.entries(t)
        self.ask(w, ShuffleChoice(refresh=True, head=30, keep_percent=30))
        after = self.entries(t)
        start_ids = {id(e) for e in before[:30]}
        self.assertEqual(sum(id(e) not in start_ids for e in after[:30]), 21)
        self.assertEqual([warmup_code(e) for e in after[:30]],
                         [warmup_code(e) for e in before[:30]])
        self.assertEqual(sorted(map(id, after)), sorted(map(id, before)))

    def test_refresh_without_order_keeps_the_titles_below_the_start(self):
        w, t = self.window()
        before = self.entries(t)
        self.ask(w, ShuffleChoice(refresh=True, head=30, keep_percent=30,
                                  keep_order=False))
        after = self.entries(t)
        self.assertEqual(sorted(map(id, after)), sorted(map(id, before)))
        self.assertIn("21 of the first 30", w.statusBar().showMessage.call_args.args[0])

    def test_status_counts_the_newcomers_not_heard_on_the_ticked_evenings(self):
        w, t = self.window()
        heard = {path_key(e.path): dt.datetime(2030, 11, 20)
                 for e in self.entries(t)[30:] if warmup_code(e) == "LW"}
        with mock.patch.object(warmup_mod.play_log, "last_heard", return_value=heard):
            self.ask(w, ShuffleChoice(refresh=True, head=30, keep_percent=0))
        status = w.statusBar().showMessage.call_args.args[0]
        self.assertIn("30 of the first 30", status)
        self.assertIn("27 of them not played on the ticked evenings", status)

    def test_only_the_ticked_evenings_count_as_heard(self):
        w, _t = self.window()
        with mock.patch.object(warmup_mod.play_log, "last_heard",
                               return_value={}) as last_heard:
            self.ask(w, ShuffleChoice(refresh=True, head=30, heard_in=(LAKESIDE,)))
        last_heard.assert_called_once_with([LAKESIDE])

    def test_an_evening_at_the_same_place_is_pre_ticked(self):
        _w, t = self.window()
        t.m3u_path = Path("/events/31.10.2031 Autumn Ball Lakeside/Party.m3u")
        folders = {LAKESIDE: "/events/31.10.2030 Autumn Ball Lakeside",
                   RIVERSIDE: "/events/07.11.2030 Dance Night Riverside"}

        def plays(evening):
            return [SimpleNamespace(list_name="🤸  Party", list_folder=folders[evening])]
        with mock.patch.object(warmup_mod.play_log, "evenings",
                               return_value=[RIVERSIDE, LAKESIDE]), \
                mock.patch.object(warmup_mod.play_log, "plays", side_effect=plays):
            got = warmup_mod._past_evenings(t)
        self.assertEqual([(p.evening, p.ticked) for p in got],
                         [(RIVERSIDE, False), (LAKESIDE, True)])
        self.assertIn("Autumn Ball Lakeside", got[1].text)

    def test_the_evenings_come_pre_ticked(self):
        dlg = PartyShuffleDialog(None, 60, ShuffleChoice(refresh=True), PAST)
        self.addCleanup(reap_widget, dlg)
        self.assertEqual(dlg.choice().heard_in, (LAKESIDE,))

    def test_random_choice_runs_the_plain_shuffle(self):
        w, _t = self.window()
        self.ask(w, ShuffleChoice())
        w._shuffle_warmup.assert_called_once()

    def test_select_all_ticks_every_evening(self):
        dlg = self.evening_dialog()
        dlg.findChild(QCheckBox, "select_all").click()
        self.assertEqual(dlg.choice().heard_in, (LAKESIDE, RIVERSIDE))

    def test_select_all_again_clears_every_evening(self):
        dlg = self.evening_dialog()
        select_all = dlg.findChild(QCheckBox, "select_all")
        select_all.click()
        select_all.click()
        self.assertEqual(dlg.choice().heard_in, ())

    # ===== Core behavior =====

    def test_select_all_shows_some_evenings_ticked(self):
        dlg = self.evening_dialog()
        self.assertEqual(dlg.findChild(QCheckBox, "select_all").checkState(),
                         Qt.CheckState.PartiallyChecked)

    def test_cancel_changes_nothing(self):
        w, t = self.window()
        before = self.entries(t)
        self.ask(w, None)
        self.assertEqual(self.entries(t), before)
        w._shuffle_warmup.assert_not_called()

    def test_the_answer_is_remembered_for_next_time(self):
        memory = {}
        with mock.patch.object(PartyShuffleDialog, "exec",
                               return_value=QDialog.DialogCode.Accepted), \
                mock.patch.object(dialog_mod, "save_settings") as save:
            first = ask_party_shuffle(None, 120, memory)
        self.assertEqual(first, ShuffleChoice())
        memory[dialog_mod.STATE_KEY]["refresh"] = True
        dlg = PartyShuffleDialog(None, 120, ShuffleChoice(**memory[dialog_mod.STATE_KEY]))
        self.addCleanup(reap_widget, dlg)
        self.assertTrue(dlg.choice().refresh)
        save.assert_called_once_with(memory)

    def test_unticking_an_evening_leaves_it_out(self):
        dlg = PartyShuffleDialog(None, 60, ShuffleChoice(refresh=True), PAST)
        self.addCleanup(reap_widget, dlg)
        dlg.evening_list.item(0).setCheckState(Qt.CheckState.Unchecked)
        self.assertEqual(dlg.choice().heard_in, ())

    def test_the_ticked_evenings_are_not_remembered(self):
        memory = {}
        with mock.patch.object(PartyShuffleDialog, "exec",
                               return_value=QDialog.DialogCode.Accepted), \
                mock.patch.object(dialog_mod, "save_settings"):
            choice = ask_party_shuffle(None, 120, memory, PAST)
        self.assertEqual(choice.heard_in, (LAKESIDE,))
        self.assertNotIn("heard_in", memory[dialog_mod.STATE_KEY])

    def test_a_short_list_does_not_shorten_the_remembered_start(self):
        """REVIEW 2026-12-22 (DB6): OK on a list of 40 titles saved 40 over a
        remembered start of 100, also for Random."""
        for refresh in (False, True):
            with self.subTest(refresh=refresh):
                memory = {dialog_mod.STATE_KEY: {"refresh": refresh, "head": 100}}
                with mock.patch.object(PartyShuffleDialog, "exec",
                                       return_value=QDialog.DialogCode.Accepted), \
                        mock.patch.object(dialog_mod, "save_settings"):
                    choice = ask_party_shuffle(None, 40, memory)
                self.assertEqual(choice.head, 40)
                self.assertEqual(memory[dialog_mod.STATE_KEY]["head"], 100)

    def test_a_start_the_operator_types_is_remembered(self):
        def answer(dlg):
            dlg.head_spin.setValue(25)
            return QDialog.DialogCode.Accepted
        memory = {dialog_mod.STATE_KEY: {"refresh": True, "head": 100}}
        with mock.patch.object(PartyShuffleDialog, "exec", answer), \
                mock.patch.object(dialog_mod, "save_settings"):
            ask_party_shuffle(None, 40, memory)
        self.assertEqual(memory[dialog_mod.STATE_KEY]["head"], 25)

    def test_summary_names_how_many_come_from_below(self):
        dlg = PartyShuffleDialog(None, 200, ShuffleChoice(refresh=True, head=120))
        self.addCleanup(reap_widget, dlg)
        self.assertIn("84 of the first 120", dlg.summary_lbl.text())

    # ===== Coverage and null checks =====

    def test_start_is_clamped_to_the_list_length(self):
        dlg = PartyShuffleDialog(None, 40, ShuffleChoice(head=100))
        self.addCleanup(reap_widget, dlg)
        self.assertEqual(dlg.choice().head, 40)

    def test_refresh_options_are_greyed_out_for_random(self):
        dlg = PartyShuffleDialog(None, 60, ShuffleChoice())
        self.addCleanup(reap_widget, dlg)
        self.assertFalse(dlg.refresh_box.isEnabled())
        dlg.refresh_btn.setChecked(True)
        self.assertTrue(dlg.refresh_box.isEnabled())

    def test_a_stale_saved_answer_falls_back_to_the_default(self):
        memory = {dialog_mod.STATE_KEY: {"unknown": 1}}
        with mock.patch.object(PartyShuffleDialog, "exec",
                               return_value=QDialog.DialogCode.Accepted), \
                mock.patch.object(dialog_mod, "save_settings"):
            self.assertEqual(ask_party_shuffle(None, 200, memory), ShuffleChoice())

    def test_without_evenings_every_title_counts_as_fresh(self):
        dlg = PartyShuffleDialog(None, 60, ShuffleChoice(refresh=True))
        self.addCleanup(reap_widget, dlg)
        self.assertEqual(dlg.choice().heard_in, ())
        self.assertTrue(any("No evening in the play log yet" in lbl.text()
                            for lbl in dlg.findChildren(QLabel)))
        self.assertIsNone(dlg.findChild(QCheckBox, "select_all"))


if __name__ == "__main__":
    unittest.main()
