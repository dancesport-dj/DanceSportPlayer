"""Retyping the same rounds text after a bad one still rebuilds (#76)."""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_rounds_retype_"))

from PySide6.QtWidgets import QApplication


class RoundsRetypeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_a_bad_text_is_not_remembered_as_parsed(self):
        from gui.config_panel import ConfigPanel
        panel = ConfigPanel()
        self.addCleanup(panel.deleteLater)
        panel.rounds_edit.setText("3")
        panel.parse_rounds()
        good = list(panel.round_cfgs)
        panel.rounds_edit.setText("x-nonsense")
        panel.parse_rounds()
        self.assertEqual(panel.round_cfgs, good)       # kept, nothing to rebuild from
        self.assertEqual(panel.last_parsed_rounds, "3")   # the last GOOD text

    def test_a_bad_text_is_flagged_and_a_good_one_clears_it(self):
        from gui.config_panel import ConfigPanel
        panel = ConfigPanel()
        self.addCleanup(panel.deleteLater)
        panel.rounds_edit.setText("3")
        panel.parse_rounds()
        self.assertTrue(panel.rounds_valid)
        panel.rounds_edit.setText("x-nonsense")
        panel.parse_rounds()
        self.assertFalse(panel.rounds_valid)           # generate must not use the old rounds
        self.assertTrue(panel.rounds_edit.toolTip())   # and the field says why
        self.assertTrue(panel.rounds_edit.styleSheet())
        panel.rounds_edit.setText("3")
        panel.parse_rounds()
        self.assertTrue(panel.rounds_valid)
        self.assertEqual(panel.rounds_edit.styleSheet(), "")


class RoundsLivePreviewTest(unittest.TestCase):
    """Critique 2026-12-11: the rounds rebuild as they are typed, no Parse
    button; a typed pattern keeps the strategy picked for a round it still has."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _panel(self):
        from gui.config_panel import ConfigPanel
        panel = ConfigPanel()
        self.addCleanup(panel.deleteLater)
        return panel

    def _type(self, panel, text):
        from PySide6.QtTest import QTest
        panel.rounds_edit.selectAll()
        QTest.keyClicks(panel.rounds_edit, text)

    # ===== Acceptance criteria =====
    def test_typing_a_pattern_rebuilds_the_rounds(self):
        panel = self._panel()
        self._type(panel, "3-2-1")
        self.assertEqual([rc.heats for rc in panel.round_cfgs], [3, 2, 1])
        self.assertEqual(len(panel.strategy_combos), 3)

    def test_there_is_no_parse_button(self):
        from PySide6.QtWidgets import QPushButton
        panel = self._panel()
        self.assertFalse([b for b in panel.findChildren(QPushButton)
                          if b.text() == "Parse"])

    # ===== Core behavior =====
    def test_a_picked_strategy_survives_retyping(self):
        from planner.generate.scoring import Strategy
        panel = self._panel()
        self._type(panel, "6-3-2-1")
        final = panel.strategy_combos["Finale"]
        final.setCurrentIndex(final.findData(Strategy.FRESH))
        self._type(panel, "6-3-2")
        self._type(panel, "6-3-2-1")
        self.assertEqual(panel.strategy_combos["Finale"].currentData(), Strategy.FRESH)

    def test_retyping_does_not_reroll(self):
        panel = self._panel()
        seen = []
        panel.round_strategy_changed.connect(lambda *a: seen.append(a))
        self._type(panel, "6-3-2")
        self._type(panel, "6-3-2-1")
        self.assertEqual(seen, [])

    def test_a_half_typed_pattern_is_not_flagged(self):
        panel = self._panel()
        self._type(panel, "x")
        self.assertEqual(panel.rounds_edit.styleSheet(), "")


if __name__ == "__main__":
    unittest.main()
