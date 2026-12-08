"""The party's round-order block: its words and the migration of the old
switches. The widget's wiring is clicked in test_warmup_dialog."""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_round_order_"))

from PySide6.QtCore import QMimeData, QPointF, Qt
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication

from gui.dialogs.round_blocks import BLOCK_MIME, RoundBlock
from gui.dialogs.round_order_box import (
    RoundOrderBox,
    migrated_pattern,
    preset_label,
    spelled_out,
)
from planner.generate.round_pattern import ROUND_PATTERN_PRESETS
from shared.appearance import looks


class RoundOrderWordsTest(unittest.TestCase):

    # ===== Core behavior =====
    def test_the_order_is_spelled_out(self):
        self.assertEqual(spelled_out("S3 M1 L3 M1-2", socials=True),
                         "Standard 3 → Social 1 → Latin 3 → Social 1–2 "
                         "→ again from the start")

    def test_switched_off_social_rounds_are_left_out(self):
        self.assertEqual(spelled_out("S3 M1 L3 M1", socials=False),
                         "Standard 3 → Latin 3 → again from the start")

    def test_a_preset_is_named_in_words(self):
        self.assertEqual(preset_label("S3 L3 M1-2"),
                         "3 Standard, 3 Latin, 1–2 social")
        self.assertEqual(preset_label("L5 S5 M2"), "5 Latin, 5 Standard, 2 social")
        self.assertEqual(preset_label("S3 M1 L3 M1"),
                         "3 Standard, 1 social, 3 Latin, 1 social")

    def test_german_counts_one_modetanz_and_several_modetaenze(self):
        """Marcel 2026-12-01: "2 Modetänze"."""
        from planner import i18n
        i18n.set_active("de")
        self.addCleanup(i18n.set_active, i18n.DEFAULT_LANGUAGE)
        self.assertEqual(preset_label("S3 M1 L3 M2"),
                         "3 Standard, 1 Modetanz, 3 Latein, 2 Modetänze")
        self.assertEqual(preset_label("S3 L3 M1-2"), "3 Standard, 3 Latein, 1–2 Modetänze")

    def test_russian_counts_social_dances_in_the_genitive_plural(self):
        """2-4 and 5+ both take the genitive plural: "2 социальных", not "2 социальные"."""
        from planner import i18n
        i18n.set_active("ru")
        self.addCleanup(i18n.set_active, i18n.DEFAULT_LANGUAGE)
        self.assertEqual(preset_label("S3 M1 L3 M2"),
                         "3 стандарт, 1 социальный, 3 латина, 2 социальных")
        self.assertEqual(preset_label("S3 L3 M1-2"), "3 стандарт, 3 латина, 1–2 социальных")

    def test_five_five_two_comes_latin_first_too(self):
        self.assertIn("L5 S5 M2", ROUND_PATTERN_PRESETS)

    def test_the_old_switches_become_a_round_order(self):
        cases = [
            ({"party_social_between": False, "party_social_titles": "1-2",
              "party_latfirst": False}, "S3 L3 M1-2"),
            ({"party_social_between": True, "party_social_titles": "2"},
             "S3 M2 L3 M2"),
            ({"party_latfirst": True, "party_social_titles": "1"}, "L3 S3 M1"),
        ]
        for fields, pattern in cases:
            with self.subTest(fields=fields):
                self.assertEqual(migrated_pattern(fields), pattern)

    # ===== Coverage and null checks =====
    def test_nothing_to_migrate(self):
        self.assertIsNone(migrated_pattern({}))
        self.assertIsNone(migrated_pattern({"party_round_pattern": "S3 L3 M1",
                                            "party_latfirst": True}))

    def test_a_broken_title_count_migrates_to_the_default(self):
        self.assertEqual(migrated_pattern({"party_social_titles": 7}), "S3 L3 M1-2")


def rounds_of(box):
    return [(b.section, b.count.currentData()) for b in box.rounds.blocks]


class RoundOrderBoxTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def box(self, pattern):
        box = RoundOrderBox(lambda: True)
        self.addCleanup(box.deleteLater)
        box.line.setText(pattern)
        return box

    # ===== Core behavior =====
    def test_the_blocks_show_the_order(self):
        box = self.box("L5 S5 M2")
        self.assertEqual(rounds_of(box), [("L", "5"), ("S", "5"), ("M", "2")])
        self.assertTrue(box.line.isHidden())

    def test_moving_a_block_rewrites_the_order(self):
        box = self.box("L5 S5 M2")
        box.rounds.move_block(0, 1)
        self.assertEqual((box.line.text(), box.pattern), ("S5 L5 M2", "S5 L5 M2"))
        self.assertEqual(rounds_of(box), [("S", "5"), ("L", "5"), ("M", "2")])

    def test_a_block_dropped_behind_the_last_one_moves_to_the_end(self):
        box = self.box("L5 S5 M2")
        box.resize(700, 120)
        box.show()
        self.app.processEvents()
        last = box.rounds.blocks[-1].geometry()
        mime = QMimeData()
        mime.setData(BLOCK_MIME, b"0")
        box.rounds.dropEvent(QDropEvent(
            QPointF(last.right() + 4, last.center().y()), Qt.DropAction.MoveAction,
            mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
        self.assertEqual(box.line.text(), "S5 M2 L5")

    def test_a_count_changes_its_round(self):
        box = self.box("S3 L3 M1-2")
        social = box.rounds.blocks[2]
        social.count.setCurrentIndex(social.count.findData("2"))
        self.assertEqual(box.pattern, "S3 L3 M2")

    def test_a_removed_round_leaves_the_order(self):
        box = self.box("S3 M1 L3 M1")
        box.rounds.blocks[1].remove.click()
        self.assertEqual(box.pattern, "S3 L3 M1")
        self.assertEqual(len(box.rounds.blocks), 3)

    def test_an_added_round_goes_to_the_end_with_its_sections_count(self):
        """A social round starts at one title, whatever the others hold
        (Marcel 2026-12-01: the social count is not copied)."""
        box = self.box("S5 L5 M2")
        box.rounds.add_block("M")
        self.assertEqual(box.pattern, "S5 L5 M2 M1")
        box.rounds.add_block("L")
        self.assertEqual(rounds_of(box)[-1], ("L", "5"))

    def test_two_standard_rounds_in_a_row_show_the_error(self):
        box = self.box("S5 L5 M2")
        box.rounds.move_block(1, 2)
        box.rounds.add_block("S")
        self.assertEqual(box.line.text(), "S5 M2 L5 S5")
        self.assertEqual(box.pattern, "S5 M2 L5")
        self.assertIn("take turns", box.error())
        self.assertIn("take turns", box.preview.text())

    def test_replaced_blocks_vanish_at_once(self):
        box = self.box("S3 M1-2 L3 M1-2")
        box.show()
        shown = [b for b in box.rounds.findChildren(RoundBlock) if b.isVisible()]
        self.assertEqual(shown, box.rounds.blocks)

    def test_only_a_social_round_offers_one_or_two(self):
        box = self.box("S3 L3 M1-2")
        standard, _, social = box.rounds.blocks
        self.assertEqual(standard.count.findData("1-2"), -1)
        self.assertGreaterEqual(social.count.findData("1-2"), 0)

    def test_an_unreadable_line_keeps_the_last_readable_pattern(self):
        box = RoundOrderBox(lambda: True)
        box.line.setText("S3 M1 L3 M1")
        self.assertIsNone(box.error())
        box.line.setText("S9")
        self.assertEqual(box.pattern, "S3 M1 L3 M1")
        self.assertIn("S9", box.error())
        self.assertIn("S9", box.preview.text())
        box.deleteLater()


def face_of(button):
    """The colour of a button's face, beside its text."""
    image = button.grab().toImage()
    color = image.pixelColor(4, image.height() // 2)
    return color.red(), color.green(), color.blue()


class SavedPresetsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def box(self, saved=(), pattern=None):
        self.stored = []
        box = RoundOrderBox(lambda: True, saved, self.stored.append)
        self.addCleanup(box.deleteLater)
        if pattern:
            box.line.setText(pattern)
        return box

    # ===== Core behavior =====
    def test_a_built_order_is_saved_as_a_preset(self):
        box = self.box(pattern="L4 S4 M1")
        self.assertTrue(box.save.isEnabled())
        box.save.click()
        self.assertEqual(self.stored, [["L4 S4 M1"]])
        self.assertEqual(box.presets.currentData(), "L4 S4 M1")
        self.assertEqual(box.presets.currentText(), "4 Latin, 4 Standard, 1 social")
        self.assertFalse(box.save.isEnabled())
        self.assertTrue(box.delete.isEnabled())

    def test_a_saved_preset_comes_back_and_can_be_deleted(self):
        box = self.box(saved=["L4 S4 M1"], pattern="L4 S4 M1")
        self.assertEqual(box.presets.currentData(), "L4 S4 M1")
        box.delete.click()
        self.assertEqual(self.stored, [[]])
        self.assertEqual(box.presets.findData("L4 S4 M1"), -1)
        self.assertEqual(box.presets.currentData(), "")
        self.assertEqual(box.pattern, "L4 S4 M1")

    def test_a_ready_made_preset_stays(self):
        box = self.box(pattern="S3 L3 M1-2")
        self.assertFalse(box.save.isEnabled())
        self.assertFalse(box.delete.isEnabled())

    def test_a_greyed_out_button_looks_greyed_out_in_every_look(self):
        box = self.box(pattern="L4 S4 M1")
        box.show()
        self.addCleanup(self.app.setStyleSheet, "")
        for look in looks.LOOKS.values():
            with self.subTest(look=look.key):
                self.app.setStyleSheet(looks.stylesheet(look))
                self.app.processEvents()
                on, off = (face_of(b) for b in (box.save, box.delete))
                self.assertGreaterEqual(
                    sum(abs(a - b) for a, b in zip(on, off, strict=True)), 40)

    # ===== Coverage and null checks =====
    def test_a_broken_order_is_not_saved(self):
        box = self.box(pattern="S3 S3 L3")
        self.assertFalse(box.save.isEnabled())

    def test_unreadable_and_repeated_saved_presets_are_left_out(self):
        box = self.box(saved=["X9", "L4 S4 M1", "l4  s4 m1", "S3 L3 M1-2", 7])
        self.assertEqual(box.saved, ["L4 S4 M1"])


if __name__ == "__main__":
    unittest.main()
