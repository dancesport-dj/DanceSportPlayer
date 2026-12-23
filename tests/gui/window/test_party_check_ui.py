#!/usr/bin/env python3
"""Tests for ✓ Party check in the 🤸 Eintanzen header.

Run:  py -m unittest tests.gui.window.test_party_check_ui -v

`planner/playlist/party_check.py` has the rules and its own tests. What is checked here
is the part only the GUI can get wrong:

* the button shows on the same lists 🔀 does and nowhere else;
* the two late gates come from the options the list was built with, not from
  the engine's defaults — checking against a gate the operator turned off
  would be inventing a rule they declined;
* a finding's row number is an index into the TITLES, while the panel also
  holds ═══ section headers, so the jump has to go through `song_rows()`.
  Off-by-one here lands the operator on the wrong song, which is worse than
  no link at all.
"""

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pcheck_"))

import shiboken6
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QToolButton,
    QWidget,
)

from gui.decks.deck_set import DeckSet
from gui.table.playlist_table import PlaylistTable
from gui.window.main_generate import GenerateMixin
from gui.window.main_music import MusicCheckMixin
from planner.models import MusicEntry
from planner.playlist import party_check as pc
from tests.qt_test_support import reap_widget

TAKT = {'LW': 29, 'TG': 32, 'WW': 59, 'SF': 29, 'QS': 51,
         'CC': 31, 'SA': 51, 'RB': 25, 'PD': 59, 'JI': 42}

BEATS_PER_BAR = {"LW": 3, "TG": 2, "WW": 3, "SF": 4, "QS": 4,
                  "SA": 2, "CC": 4, "RB": 4, "PD": 2, "JI": 4}


def _e(dance, n, **kw):
    return MusicEntry(path=Path(rf"C:\music\{dance}{n}.mp3"),
                      title=kw.pop("title", f"{dance} {n}"), dance=dance,
                      bpm=TAKT[dance], duration=150, **kw)


class _Win(MusicCheckMixin, QWidget):
    """Enough MainWindow to run the real mixin.

    Deriving from it rather than copying its pieces is the point: a harness
    that restated `_PARTY_GROUPS` would keep passing after the production one
    changed. Only the jump out of the report is stubbed — it reaches for the
    deck machinery a bare QWidget has none of, and what matters here is which
    row it was handed."""

    BEATS_PER_BAR = BEATS_PER_BAR

    def __init__(self):
        super().__init__()
        self._settings = {"app_mode": "both"}
        self._deckset = DeckSet()
        self.warmup_opts = {}
        self.party_dlg = None
        self.warmup_closed = False
        self.warmup_folded = False
        self.jumped = []

    def _reveal_warmup_row(self, row):
        self.jumped.append(row)


class PartyCheckUiTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def table(self, codes, style="", host=None):
        """A party panel holding exactly `codes`, in that order."""
        host = host or _Win()
        self.addCleanup(reap_widget, host)
        t = PlaylistTable()
        t.setParent(host)
        t.load_warmup([_e(d, i) for i, d in enumerate(codes)], "ETDS Party",
                      style, "S", True, lambda _p: None, None)
        host._deckset.warmup_table = t
        return host, t

    # ── the button ───────────────────────────────────────────────────────────

    def buttons(self, style=""):
        host, t = self.table(('LW', 'TG', 'QS', 'CC', 'RB', 'JI'), style=style)
        shuffle_btn, check_btn = QToolButton(host), QToolButton(host)
        w = SimpleNamespace(_deckset=DeckSet(), warmup_shuffle_btn=shuffle_btn,
                            warmup_check_btn=check_btn)
        w._deckset.warmup_table = t
        return w, t, check_btn

    def test_the_check_button_shows_on_a_party_list(self):
        w, _t, btn = self.buttons()
        GenerateMixin._sync_warmup_shuffle_btn(w)
        self.assertFalse(btn.isHidden())

    def test_the_check_button_is_hidden_on_a_class_warmup(self):
        """A per-class Eintanzen list has a style and follows none of these
        rules — it is one section, round-robin."""
        w, _t, btn = self.buttons(style="Latin")
        GenerateMixin._sync_warmup_shuffle_btn(w)
        self.assertTrue(btn.isHidden())

    def test_the_check_button_is_hidden_on_an_empty_panel(self):
        w, t, btn = self.buttons()
        t.setRowCount(0)
        t.row_meta.clear()
        GenerateMixin._sync_warmup_shuffle_btn(w)
        self.assertTrue(btn.isHidden())

    # ── the switches the list was built under ────────────────────────────────

    def test_the_late_gates_come_from_the_build_options(self):
        codes = ('LW', 'TG', 'QS', 'CC', 'RB', 'JI', 'WW', 'SF', 'LW')
        host, _t = self.table(codes)
        found = host._party_findings()
        self.assertTrue(any("late WW" in f.text for f in found),
                        [f.text for f in found])

        host.warmup_opts = {"etds": {"late_ww": False, "late_pd": True}}
        self.assertEqual(
            [f.text for f in host._party_findings()
             if f.category == pc.SPACING], [])

    def test_the_openers_come_from_the_dances_it_was_built_from(self):
        codes = ('LW', 'TG', 'SF', 'CC', 'RB', 'JI')
        host, _t = self.table(codes)
        host.warmup_opts = {"dances": {'LW', 'TG', 'SF', 'CC', 'RB', 'JI'}}
        self.assertEqual(
            [f.text for f in host._party_findings()
             if "opens the section" in f.text], [])

    def test_a_clean_list_reports_nothing(self):
        host, _t = self.table(('LW', 'TG', 'QS', 'CC', 'RB', 'JI',
                               'TG', 'SF', 'LW', 'SA', 'RB', 'CC'))
        self.assertEqual(host._party_findings(), [])

    # ── the jump ─────────────────────────────────────────────────────────────

    def report(self, host):
        host._show_party_report(
            host._party_findings(),
            len(host._deckset.warmup_table.row_meta.song_rows()))
        dlg = host.party_dlg
        self.addCleanup(reap_widget, dlg)
        return dlg

    def test_a_row_link_jumps_past_the_section_headers(self):
        """The Latin section opens on Samba instead of Rumba, so the finding
        points at title 4 — which is table row 5, the ═══ headers counted."""
        host, t = self.table(('LW', 'TG', 'QS', 'CC', 'SA', 'JI'))
        dlg = self.report(host)
        song_rows = t.row_meta.song_rows()
        self.assertNotEqual(song_rows, list(range(len(song_rows))),
                            "the panel grew no section headers to jump past")

        labels = [w for w in dlg.findChildren(QLabel) if "<a href=" in w.text()]
        self.assertTrue(labels, "no finding carried a jump link")
        labels[0].linkActivated.emit("0")
        self.assertEqual(len(host.jumped), 1)
        self.assertIn(host.jumped[0], song_rows)
        self.assertEqual(host.jumped[0], song_rows[3],
                         "the link jumped to the wrong title")

    def test_a_row_link_follows_its_title_through_an_edit(self):
        """The report stays open to fix the list by: after a title above went,
        every link further down pointed one row too low."""
        host, t = self.table(('LW', 'TG', 'QS', 'CC', 'SA', 'JI'))
        dlg = self.report(host)
        label = next(w for w in dlg.findChildren(QLabel) if "<a href=" in w.text())
        named = t.row_meta[t.row_meta.song_rows()[3]].entry
        t.drop_running_order_rows({t.row_meta.song_rows()[0]})
        label.linkActivated.emit("0")
        self.assertIs(t.row_meta[host.jumped[0]].entry, named)
        t.drop_running_order_rows({host.jumped[0]})
        label.linkActivated.emit("0")
        self.assertEqual(len(host.jumped), 1, "the link of a removed title jumped")

    def test_a_clean_list_still_opens_a_report(self):
        """It says so rather than doing nothing — a button that sometimes does
        nothing reads as broken."""
        host, _t = self.table(('LW', 'TG', 'QS', 'CC', 'RB', 'JI',
                               'TG', 'SF', 'LW', 'SA', 'RB', 'CC'))
        dlg = self.report(host)
        texts = " ".join(w.text() for w in dlg.findChildren(QLabel))
        self.assertIn("Nothing to report", texts)

    def test_a_second_check_after_the_report_was_closed_opens_a_new_one(self):
        """The report deletes itself on close; 🩺 asked the dead dialog
        whether it was still showing (the monkey found it, seed 20261024)."""
        host, _t = self.table(('LW', 'TG', 'QS', 'CC', 'RB', 'JI'))
        first = self.report(host)
        shiboken6.delete(first)      # what WA_DeleteOnClose does once closed
        second = self.report(host)
        self.assertTrue(second.isVisible())

    def test_every_group_with_a_finding_gets_its_own_panel(self):
        host, _t = self.table(('LW', 'SF', 'QS',                 # not LW TG QS
                               'CC', 'RB', 'JI',
                               'WW', 'TG', 'LW'))       # WW on title 7 of 12
        host._deckset.warmup_table.row_meta.entries()[0].duration = 400
        dlg = self.report(host)
        texts = " ".join(w.text() for w in dlg.findChildren(QLabel))
        self.assertIn("🔁 Rounds", texts)
        self.assertIn("⏳ Spacing", texts)
        self.assertIn("⏱ Length", texts)
        self.assertNotIn("👯 Duplicates", texts)

    def test_a_long_report_scrolls_and_keeps_its_buttons_on_screen(self):
        """Marcel, 2026-11-13: "party check shows in its dialog a long list
        which is not scrollable, also the buttons at bottom are not visible
        because dialog is too long". The panels scroll; the head and the
        buttons stay put, and the dialog fits the screen."""
        from PySide6.QtWidgets import QPushButton, QScrollArea
        host, _t = self.table(('LW', 'TG', 'QS'))
        findings = [pc._finding(pc.SPACING, (f"WW too early, row {i}.", 0))
                    for i in range(300)]
        host._show_party_report(findings, 400)
        dlg = host.party_dlg
        self.addCleanup(reap_widget, dlg)
        QApplication.processEvents()
        screen = dlg.screen().availableGeometry()
        self.assertLessEqual(dlg.frameGeometry().height(), screen.height())
        area = dlg.findChild(QScrollArea)
        self.assertIsNotNone(area, "the panels are not in a scroll area")
        panels = [w for w in area.widget().findChildren(QLabel) if "<a href=" in w.text()]
        self.assertTrue(panels, "the finding panels are outside the scroll area")
        for button in dlg.findChildren(QPushButton):
            self.assertTrue(dlg.rect().contains(button.geometry()),
                            "%s is cut off" % button.text())

    def test_checking_an_empty_panel_opens_nothing(self):
        host, t = self.table(('LW', 'TG', 'QS'))
        t.setRowCount(0)
        t.row_meta.clear()
        host.statusBar = mock.Mock()
        host._check_party_list()
        self.assertIsNone(host.party_dlg)


if __name__ == "__main__":
    unittest.main()
