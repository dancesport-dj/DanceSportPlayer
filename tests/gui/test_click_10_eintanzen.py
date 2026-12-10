#!/usr/bin/env python3
"""Click-through, chapter 10: Eintanzen and party lists.

Run:  py -m unittest tests.gui.test_click_10_eintanzen -v

The operator's paths through the manual, clicked in order on a real
MainWindow (see tests/gui/monkey_support.py):

    docs/manual-planner/10-eintanzen-party.md
"""

import itertools
import random
import unittest
from pathlib import Path

from PySide6.QtCore import QPointF
from PySide6.QtWidgets import (
    QDialogButtonBox,
    QLabel,
    QPushButton,
    QRadioButton,
    QSpinBox,
)

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.monkey_support import ClickThrough, DropFrom, printable


class EintanzenClickTest(ClickThrough):
    """10 Eintanzen and party lists."""

    def build_practice(self, op, party: bool, max_tracks: int | None = None):
        """🤸 Practice / Party: pick the kind, cap the list, Generate. Returns
        the dance-order line the class page showed."""
        shown = []

        def fill(dlg):
            def find(kind, start):
                return next(w for w in dlg.findChildren(kind)
                            if w.text().startswith(start))
            shown.append(find(QLabel, "Dances (").text())
            if party:
                self.click(find(QRadioButton, "🎉"))
            if max_tracks is not None:
                # the pages not shown are hidden: the first spin on show is the cap
                next(w for w in dlg.findChildren(QSpinBox)
                     if w.isVisibleTo(dlg)).setValue(max_tracks)
            self.click(find(QPushButton, "Generate"))
        op.answer(self.titled("🤸  Practice / party playlist"), fill)
        self.click(self.win.warmup_gen_btn)
        self.assertTrue(self.wait_until(
            lambda: self.song_rows(self.win._deckset.warmup_table), 10000),
            "🤸 built no list")
        return shown[0]

    def shuffle_at_random(self, dlg):
        self.tick(dlg.random_btn)
        self.click(dlg.findChild(QDialogButtonBox).button(
            QDialogButtonBox.StandardButton.Ok))

    def dances(self, table) -> list[str]:
        from planner.generate.warmup import warmup_code
        return [warmup_code(m.entry) for m in table.row_meta if m and m.entry]

    def test_eintanzen_for_a_class_runs_its_dances_round_robin(self):
        win = self.win
        panel = win._deckset.warmup_table
        with self.clicking() as op:
            order = self.build_practice(op, party=False, max_tracks=8)
            self.assertIn("SA → CC → RB → PD → JI", order)
            dances = self.dances(panel)
            self.assertLessEqual(len(dances), 8, "Max tracks was not the limit")
            self.assertTrue(set(dances) <= {"SA", "CC", "RB", "PD", "JI"},
                            f"not Latin S: {dances}")
            cycle = [d for d in ("SA", "CC", "RB", "PD", "JI") if d in dances]
            self.assertEqual(dances, (cycle * 8)[:len(dances)],
                             "the class's dances do not take turns")
            self.assertFalse(win.grid.warmup_box.isHidden(), "the panel stayed shut")
            self.assertIn("Latin S", panel.warmup_label)
            self.assertTrue(win.warmup_toggle_btn.isChecked())
            # 🔀 and 🩺 belong to a party list only.
            self.assertTrue(win.warmup_shuffle_btn.isHidden())
            self.assertTrue(win.warmup_check_btn.isHidden())
            self.assertEqual(self.dances(win._deckset.table), [], "a deck was overwritten")

    def test_a_party_list_shuffles_and_the_party_check_reads_it(self):
        win = self.win
        panel = win._deckset.warmup_table
        with self.clicking() as op:
            self.build_practice(op, party=True)
            dances = self.dances(panel)
            self.assertTrue({"LW", "TG", "QS"} & set(dances), f"no Standard: {dances}")
            self.assertTrue({"CC", "RB", "JI"} & set(dances), f"no Latin: {dances}")
            self.assertNotIn("WW", dances[:12], "a Viennese Waltz came early")
            hint = win.hints_lbl.text()
            self.assertEqual(hint.count("🤸"), 1, f"the logo is doubled: {hint}")
            # Late Paso Doble: none in the first 40 titles. This library has
            # only 30, so the Pasos are what is left when every other Latin
            # title has played: the floor never goes silent. A last Samba may
            # still follow, held back a round by its own spacing.
            latin = [i for i, d in enumerate(dances) if d in ("CC", "RB", "JI")]
            self.assertTrue(all(i > latin[-1] for i, d in enumerate(dances) if d == "PD"),
                            f"a Paso Doble came early: {dances}")
            self.assertIn("Party", panel.warmup_label)
            self.assertFalse(win.warmup_shuffle_btn.isHidden(), "no 🔀")
            self.assertFalse(win.warmup_check_btn.isHidden(), "no 🩺")

            # 🔀 asks how; 🎲 Random puts the same titles in a fresh order.
            # The seed makes the fresh order the same on every run.
            built = self.titles(panel)
            op.answer(self.titled("🔀  Shuffle the party list"), self.shuffle_at_random)
            self.addCleanup(random.setstate, random.getstate())
            random.seed(20261210)
            self.click(win.warmup_shuffle_btn)
            self.assertEqual(op.script, [], "🔀 asked nothing")
            shuffled = self.titles(panel)
            self.assertEqual(sorted(shuffled), sorted(built), "🔀 changed the titles")
            self.assertNotEqual(shuffled, built, "🔀 kept the order")
            self.assertIn("shuffled", win.statusBar().currentMessage())

            # 🩺 changes nothing and reports the list as it stands.
            listed = self.titles(panel)
            self.click(win.warmup_check_btn)
            report = win.party_dlg
            self.assertTrue(report.isVisible(), "no 🎉 Party check window")
            self.assertTrue(report.windowTitle().startswith("🎉  Party check"))
            head = report.findChildren(QLabel)[0].text()
            self.assertIn(f"{len(listed)} titles", head)
            self.assertEqual(self.titles(panel), listed, "🩺 changed the list")
            again = next(b for b in report.findChildren(QPushButton)
                         if b.text().startswith("↻"))
            self.click(again)
            self.assertTrue(self.wait_until(lambda: win.party_dlg is not report
                                            and win.party_dlg.isVisible()),
                            "↻ Check again opened no fresh report")
            win.party_dlg.close()

    def test_a_built_round_order_is_saved_as_a_preset_and_played(self):
        """🎉 Round order: a preset, ✕ on a round, + Add round → Social,
        Save as preset, Generate. The list runs the built order, and the
        next 🤸 offers the saved preset again."""
        from gui.dialogs.round_order_box import RoundOrderBox
        win = self.win
        panel = win._deckset.warmup_table
        offered = []

        def build(dlg):
            self.click(next(w for w in dlg.findChildren(QRadioButton)
                            if w.text().startswith("🎉")))
            box = dlg.findChild(RoundOrderBox)
            box.presets.setCurrentIndex(box.presets.findData("L5 S5 M2"))
            self.click(box.rounds.blocks[-1].remove)
            self.assertEqual(box.line.text(), "L5 S5")
            op.pick("Social")
            self.click(box.rounds.add)
            self.assertTrue(self.wait_until(lambda: box.line.text() == "L5 S5 M1"),
                            "+ Add round → Social added no social round of 1 title")
            self.assertTrue(box.save.isEnabled(), "a built order cannot be saved")
            self.click(box.save)
            self.assertEqual(box.presets.currentData(), "L5 S5 M1")
            self.assertFalse(box.save.isEnabled(), "a saved preset can be saved twice")
            self.click(next(w for w in dlg.findChildren(QPushButton)
                            if w.text().startswith("Generate")))

        def look(dlg):
            box = dlg.findChild(RoundOrderBox)
            offered.append([box.presets.itemText(i) for i in range(box.presets.count())])
            dlg.reject()
        with self.clicking() as op:
            op.answer(self.titled("🤸  Practice / party playlist"), build)
            self.click(win.warmup_gen_btn)
            self.assertTrue(self.wait_until(lambda: self.song_rows(panel), 10000),
                            "🤸 built no list")
            # Rounds of up to 5, Latin first. A round can hold fewer: the party
            # keeps the Paso Doble and the Viennese Waltz back at the start.
            dances = self.dances(panel)
            runs = [(section, len(list(run))) for section, run in itertools.groupby(
                "L" if d in {"SA", "CC", "RB", "PD", "JI"} else "S" for d in dances)]
            self.assertEqual([s for s, _n in runs[:4]], ["L", "S", "L", "S"], dances)
            self.assertTrue(all(n <= 5 for _s, n in runs[:4]), dances)
            op.answer(self.titled("🤸  Practice / party playlist"), look)
            self.click(win.warmup_gen_btn)
            self.assertTrue(self.wait_until(lambda: offered), "🤸 did not open again")
            self.assertIn("5 Latin, 5 Standard, 1 social", offered[0])

    def test_an_m3u_dropped_on_the_practice_panel_loads_as_a_flat_list(self):
        from PySide6.QtCore import QMimeData, QUrl
        win = self.win
        panel = win._deckset.warmup_table
        music = sorted(Path(self.settings["library_dir"], "LateinCD").glob("*.mp3"))[:4]
        m3u = self.out / "Freitag Training.m3u"
        m3u.write_text("\n".join(["#EXTM3U", *map(str, music)]) + "\n",
                       encoding="utf-8")
        with self.clicking():
            # 🤸 ▾ opens an empty panel ready for the drop.
            self.click(win.warmup_toggle_btn)
            self.assertFalse(win.grid.warmup_box.isHidden(), "🤸 ▾ showed no panel")
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(m3u))])
            panel.dropEvent(DropFrom(QPointF(20, 20), mime, None))
            self.assertTrue(self.wait_until(lambda: len(self.titles(panel)) == 4),
                            f"loaded {printable(self.titles(panel))}")
            self.assertEqual([Path(m.entry.path).name
                              for m in panel.row_meta if m and m.entry],
                             [p.name for p in music], "the file's order was lost")
            self.assertIn("Freitag Training", panel.warmup_label,
                          "the panel is not named after the file")
            self.assertEqual(self.dances(win._deckset.table), [], "a deck was overwritten")


if __name__ == "__main__":
    unittest.main()
