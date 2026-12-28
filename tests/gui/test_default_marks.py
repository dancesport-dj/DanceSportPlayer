"""⚙ Settings: one list says which widget shows which default, and ↺ Reset
on 🔊 Sound puts back exactly that list.

Run:  py -m unittest tests.gui.test_default_marks -v
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_default_marks_"))

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QAbstractButton, QApplication, QComboBox, QTimeEdit

from gui.dialogs.default_marks import ChangedMarks, at_default
from gui.dialogs.settings_dialog import SettingsDialog
from planner import i18n
from shared.appearance import theme
from tests.qt_test_support import reap_widget

# Every number of the ↺ scope, stored off its default.
OFF_DEFAULT = {
    "duck_pct": 40, "fade_in_secs": 3, "resume_fade_secs": 5,
    "hand_fade_secs": 4, "hard_end_fade_secs": 7, "desk_fade_ms": 1200,
    "duck_down_ms": 500, "duck_up_ms": 4000, "pre_roll_secs": 2,
    "player_layout": "wide",
}


class SoundDefaultsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, settings):
        dlg = SettingsDialog(settings, None)
        self.addCleanup(reap_widget, dlg)
        return dlg

    # ===== Core behavior =====
    def test_a_fresh_dialog_shows_every_default(self):
        for default in self.dialog({})._sound_defaults():
            with self.subTest(widget=default.widget.objectName() or type(default.widget).__name__):
                self.assertTrue(at_default(default))

    def test_reset_puts_every_default_back(self):
        dlg = self.dialog(OFF_DEFAULT)
        off = [d for d in dlg._sound_defaults() if not at_default(d)]
        self.assertEqual(len(off), len(OFF_DEFAULT))
        dlg._reset_sound_numbers()
        for default in dlg._sound_defaults():
            with self.subTest(value=default.value):
                self.assertTrue(at_default(default))



def blue(widget) -> bool:
    ink = theme.qcolor(ChangedMarks.CHANGED_INK, "ink")
    return widget.palette().color(QPalette.ColorRole.Text) == ink


def nudge(widget) -> None:
    """Move a widget one step off what it shows."""
    if isinstance(widget, QAbstractButton):
        widget.toggle()
    elif isinstance(widget, QComboBox):
        widget.setCurrentIndex((widget.currentIndex() + 1) % widget.count())
    elif isinstance(widget, QTimeEdit):
        widget.setTime(widget.time().addSecs(10))
    else:
        widget.stepBy(1)


class ChangedMarksTest(unittest.TestCase):
    """A value off its default is blue; its tooltip names the default."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, settings):
        dlg = SettingsDialog(settings, None)
        self.addCleanup(reap_widget, dlg)
        return dlg

    # ===== Acceptance criteria =====
    def test_a_changed_value_turns_blue_and_back(self):
        dlg = self.dialog({})
        self.assertFalse(blue(dlg.duck_spin))
        dlg.duck_spin.setValue(40)
        self.assertTrue(blue(dlg.duck_spin))
        dlg.duck_spin.setValue(10)
        self.assertFalse(blue(dlg.duck_spin))

    def test_the_other_tabs_mark_their_settings_too(self):
        dlg = self.dialog({})
        for name in ("global_chk", "update_check_chk", "m3u_format_combo",
                     "german_terms_chk", "font_scale_combo", "screen_mode_combo",
                     "fullscreen_clock_combo", "loudness_target_combo",
                     "backend_combo", "tempo_engine_combo", "time_format_combo",
                     "waveform_kind_combo",
                     "dblclick_combo", "cart_fade_spin", "cart_cross_spin",
                     "cart_bg_combo", "cart_bg_pd_check", "noise_spin", "min_time",
                     "max_time"):
            widget = getattr(dlg, name)
            with self.subTest(widget=name):
                self.assertFalse(blue(widget))
                nudge(widget)
                self.assertTrue(blue(widget))
                self.assertIn("Default: ", widget.toolTip())

    def test_the_play_sets_mark_every_box(self):
        dlg = self.dialog({})
        for which, w in dlg.set_widgets.items():
            stop, n, delay = w["pd"]
            widgets = [w["length"], w["fade"], w["xfade"], w["xfade_on"], stop, n,
                       delay, *w["boxes"].values()]
            if "pause" in w:
                widgets.append(w["pause"])
            for widget in widgets:
                with self.subTest(set=which, widget=type(widget).__name__):
                    self.assertFalse(blue(widget))
                    nudge(widget)
                    self.assertTrue(blue(widget))
                    self.assertIn("Default: ", widget.toolTip())

    def test_the_per_dance_inputs_are_marked_too(self):
        dlg = self.dialog({})
        widgets = [dlg.dance_len_combos["TG"][0], dlg.round_len_combos[("final", "TG")][0],
                   dlg.round_pd_combos["final"], dlg.band_combos["TG"],
                   dlg.gem_spins["JI"]]
        for widget in widgets:
            with self.subTest(widget=type(widget).__name__):
                self.assertFalse(blue(widget))
                nudge(widget)
                self.assertTrue(blue(widget))
                self.assertIn("Default: ", widget.toolTip())

    def test_a_stored_value_off_its_default_opens_blue(self):
        dlg = self.dialog({"announce_voice": "male", "preview_player": False,
                           "desk_fade_ms": 900})
        for widget in (dlg.voice_combo, dlg.preview_chk, dlg.desk_fade_spin):
            with self.subTest(widget=type(widget).__name__):
                self.assertTrue(blue(widget))

    def test_a_fresh_dialog_marks_nothing(self):
        dlg = self.dialog({})
        marked = [d.value for d in dlg.marks.defaults if blue(d.widget)]
        self.assertEqual(marked, [])

    def test_the_tooltip_names_the_default_and_keeps_its_text(self):
        dlg = self.dialog({})
        spin = dlg.desk_fade_spin
        # The number as the spin writes it: 0.30 or 0,30 by the PC's locale.
        named = f"\n\nDefault: {spin.textFromValue(0.3)} s"
        tip = spin.toolTip()
        self.assertTrue(tip.endswith(named), tip[-40:])
        self.assertGreater(len(tip), len(named))
        self.assertTrue(dlg.voice_combo.toolTip().endswith("Default: Mixed"))
        self.assertTrue(dlg.preview_chk.toolTip().endswith("Default: On"))

    # ===== Core behavior =====
    def test_a_default_at_the_minimum_reads_as_the_spin_shows_it(self):
        spin = self.dialog({}).fade_in_spin
        self.assertTrue(spin.specialValueText())
        self.assertTrue(spin.toolTip().endswith(f"Default: {spin.specialValueText()}"))

    def test_reset_unmarks_only_its_own_scope(self):
        dlg = self.dialog({"duck_pct": 40, "announce_voice": "male"})
        dlg._reset_sound_numbers()
        self.assertFalse(blue(dlg.duck_spin))
        self.assertTrue(blue(dlg.voice_combo))

    def test_reset_of_the_cartwall_unmarks_its_values(self):
        dlg = self.dialog({"cart_fade_ms": 2500, "cart_bg_mode": "pause"})
        self.assertTrue(blue(dlg.cart_fade_spin))
        dlg._reset_cartwall_values()
        self.assertFalse(blue(dlg.cart_fade_spin))
        self.assertFalse(blue(dlg.cart_bg_combo))

    def test_a_length_field_names_its_default_as_m_ss(self):
        tip = self.dialog({}).min_time.toolTip()
        self.assertTrue(tip.endswith("Default: 1:45"), tip[-40:])

    def test_reset_of_the_play_sets_keeps_marking_its_new_widgets(self):
        """↺ on 🎛 Playsets builds the tab anew: its new widgets are watched."""
        dlg = self.dialog({})
        dlg._confirm_reset = lambda: True
        dlg._reset_play_sets()
        dlg.celebrate_mode.setCurrentIndex(2)
        self.assertTrue(blue(dlg.celebrate_mode))
        self.assertIn("Default: ", dlg.celebrate_mode.toolTip())

    def test_a_typed_length_is_read_as_typed(self):
        """An editable combo's index stays put under a typed text."""
        dlg = self.dialog({})
        length = dlg.set_widgets["tournament"]["length"]
        shipped = length.currentText()
        length.setEditText("1:37")
        self.assertTrue(blue(length))
        length.setEditText(shipped)
        self.assertFalse(blue(length))
        tango = dlg.dance_len_combos["TG"][0]
        tango.setEditText("1:52")   # 1:37 is what a Tango ships with
        self.assertTrue(blue(tango))

    def test_the_german_tooltip_says_standard(self):
        i18n.set_active("de")
        self.addCleanup(i18n.set_active, i18n.DEFAULT_LANGUAGE)
        tip = self.dialog({}).preview_chk.toolTip()
        self.assertTrue(tip.endswith("Standard: An"), tip[-40:])


if __name__ == "__main__":
    unittest.main()
