"""🎛 Several pads set in one go, the way the tag dialog edits several tracks.

Marcel 2026-12-06: "add the possibilit to multi select pads to adjust
settings in batch similiar to who the mp3 edit dialog works". The dialog
used to show only the right-clicked pad, so a box it had ticked looked ticked
for all, and a value it already had could never be handed to the others.
Now an option the pads disagree on starts half-ticked, a colour or level on
"< keep >", and only what is set to a value reaches every pad.
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pad_batch_"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QDialog

from planner.playing import cartwall as pc
from player.dialogs import cart_pad_dialog as cpd
from player.widgets import cartwall as gc
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)

CHECKED = Qt.CheckState.Checked
HALF = Qt.CheckState.PartiallyChecked
RED, BLUE = list(pc.PAD_COLOURS.values())[1:3]


class _WallCase(unittest.TestCase):

    def setUp(self):
        self.w = gc.CartwallWidget()
        self.addCleanup(reap_widget, self.w)
        self.w.set_wall(pc.DEFAULT_GRID, [pc.Page(pads={
            (0, 0): pc.CartPad(path="a.mp3", loop=True, colour=RED, volume=0.5,
                               label="A", duck=False),
            (0, 1): pc.CartPad(path="b.mp3", colour=BLUE, volume=0.8, label="B"),
            (0, 2): pc.CartPad(path="c.mp3", colour=BLUE, volume=0.8, label="C")})])
        self.w._set_edit(True)
        for key in ((0, 0, 0), (0, 0, 1), (0, 0, 2)):
            self.w._on_select(key, True)

    def edit(self, change=lambda dlg: None):
        """Right-click ⚙ on the first pad; `change` is what the user does."""
        def run(dlg):
            change(dlg)
            return QDialog.DialogCode.Accepted
        with mock.patch.object(cpd.CartPadDialog, "exec", run):
            self.w._on_edit((0, 0, 0))

    def pads(self):
        return [self.w.pad_at((0, 0, c)) for c in range(3)]


class BatchEditWallTest(_WallCase):

    # ===== Acceptance criteria =====

    def test_a_value_the_clicked_pad_already_has_reaches_all(self):
        """🔁 on the first pad only: half-ticked; ticked, all three loop."""
        self.edit(lambda dlg: dlg.loop.setCheckState(CHECKED))
        self.assertEqual([p.loop for p in self.pads()], [True, True, True])

    def test_what_is_left_on_keep_stays_each_pads_own(self):
        self.edit()
        a, b, c = self.pads()
        self.assertEqual((a.loop, a.colour, a.volume), (True, RED, 0.5))
        self.assertEqual((b.loop, b.colour, b.volume), (False, BLUE, 0.8))
        self.assertEqual(c.colour, BLUE)

    def test_a_colour_and_a_level_picked_reach_all(self):
        def change(dlg):
            dlg.colour.setCurrentIndex(dlg.colour.findData(BLUE))
            dlg.vol.setValue(30)
        self.edit(change)
        self.assertEqual({p.colour for p in self.pads()}, {BLUE})
        self.assertEqual({p.volume for p in self.pads()}, {0.3})

    # ===== Core behavior =====

    def test_label_and_shortcut_stay_with_the_clicked_pad(self):
        self.edit(lambda dlg: dlg.label.setText("Fanfare"))
        self.assertEqual([p.label for p in self.pads()], ["Fanfare", "B", "C"])

    def test_ticking_the_loop_unticks_the_duck_on_all(self):
        """4.A: a bed that pulls the music down for twenty minutes is never
        wanted, so 🔁 unticks 🔈, on every pad of the edit."""
        self.edit(lambda dlg: dlg.loop.setCheckState(CHECKED))
        self.assertEqual([p.duck for p in self.pads()], [False, False, False])


class BatchEditDialogTest(unittest.TestCase):

    def dlg(self, pad, *others):
        dlg = cpd.CartPadDialog(pad, others=list(others))
        self.addCleanup(reap_widget, dlg)
        return dlg

    # ===== Acceptance criteria =====

    def test_an_option_the_pads_disagree_on_starts_half_ticked(self):
        dlg = self.dlg(pc.CartPad(path="a.mp3", loop=True), pc.CartPad(path="b.mp3"))
        self.assertEqual(dlg.loop.checkState(), HALF)
        self.assertNotIn("loop", dlg.batch())

    def test_a_colour_and_level_they_disagree_on_start_on_keep(self):
        dlg = self.dlg(pc.CartPad(path="a.mp3", colour=RED, volume=0.5),
                       pc.CartPad(path="b.mp3", colour=BLUE, volume=0.8))
        self.assertEqual(dlg.colour.currentText(), "< keep >")
        self.assertEqual(dlg.vol_lbl.text(), "< keep >")
        self.assertNotIn("colour", dlg.batch())
        self.assertNotIn("volume", dlg.batch())

    # ===== Core behavior =====

    def test_a_half_ticked_background_leaves_the_duck_alone(self):
        """Half-ticked reads as on to Qt (isChecked): it must not untick and
        grey out 🔈 as a ticked 🎶 does."""
        dlg = self.dlg(pc.CartPad(path="a.mp3", background=True),
                       pc.CartPad(path="b.mp3", duck=True))
        self.assertEqual(dlg.background.checkState(), HALF)
        self.assertTrue(dlg.duck.isEnabled())
        self.assertEqual(dlg.duck.checkState(), CHECKED)   # both pads pull it down

    def test_an_own_fade_they_disagree_on_starts_half_ticked(self):
        dlg = self.dlg(pc.CartPad(path="a.mp3", fade_ms=500), pc.CartPad(path="b.mp3"))
        self.assertEqual(dlg.fade_own.checkState(), HALF)
        self.assertFalse(dlg.fade.isEnabled())
        self.assertNotIn("fade_ms", dlg.batch())
        dlg.fade_own.setCheckState(CHECKED)
        self.assertEqual(dlg.batch()["fade_ms"], 500)

    def test_the_clicked_pad_keeps_its_own_where_the_dialog_says_keep(self):
        pad = pc.CartPad(path="a.mp3", loop=True, colour=RED, volume=0.5, fade_ms=500)
        dlg = self.dlg(pad, pc.CartPad(path="b.mp3", colour=BLUE, volume=0.8))
        self.assertEqual(dlg.pad(), pad)

    # ===== Coverage and null checks =====

    def test_one_pad_has_no_half_ticked_box_and_no_keep(self):
        dlg = self.dlg(pc.CartPad(path="a.mp3", loop=True))
        self.assertFalse(dlg.loop.isTristate())
        self.assertEqual(dlg.colour.findText("< keep >"), -1)


class SelectionHintTest(unittest.TestCase):

    def test_the_edit_banner_says_how_to_pick_several(self):
        w = gc.CartwallWidget()
        self.addCleanup(reap_widget, w)
        self.assertIn("Ctrl+click", w.edit_lbl.text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
