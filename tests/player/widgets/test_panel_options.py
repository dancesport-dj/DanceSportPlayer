#!/usr/bin/env python3
"""Options on the ▶ Playing panel, under the player.

  * ▶️ 'Double-click starts the title' — a play-set value, so 🏆 and 🎉 switch
    it over with everything else they switch,
  * 🐂 'Start after: x s' — how long a Paso Doble is held back after the call,
    and
  * 🔈 Announce next dance, whose voice controls moved to ⚙ Settings.

Run:  py -m unittest tests.player.widgets.test_panel_options -v

The desk column is the most crowded place in the app and the busiest moment to
read it is mid-round. What is set once and never touched again does not belong
there — but hiding a control must not change what it was set to.
"""

import os
import tempfile
import unittest
from unittest import mock

# Offscreen BEFORE any QApplication exists, and state files into a temp dir (the
# gui modules resolve those at import time — see test_gui_smoke.py).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_panel_opt_"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from planner.playing.announce_style import AnnounceStyle
from planner.playing.play_sets import PlaySet
from player.widgets.panel_parts import Toggle
from player.widgets.play_mode_panel import PlayModePanel
from tests.qt_test_support import reap_widget


class _PanelTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def panel(self, **settings) -> PlayModePanel:
        p = PlayModePanel(settings)
        self.addCleanup(reap_widget, p)
        # Only a shown widget reports its children's visibility; offscreen this
        # costs nothing.
        p.show()
        return p


class DoubleClickOptionTest(_PanelTest):
    """The ▶️ box sits with the other desk toggles, below the player."""

    def test_it_starts_out_cueing(self):
        self.assertFalse(self.panel().dblclick_plays())

    def test_a_settings_file_that_says_so_starts_it_playing(self):
        self.assertTrue(self.panel(dblclick_plays=True).dblclick_plays())

    def test_it_is_part_of_a_play_set(self):
        p = self.panel()
        self.assertIn("dblclick", p.play_set())

    def test_a_set_switches_it_over_and_says_so(self):
        p = self.panel()
        changed = p.apply_play_set(PlaySet(secs=0, advance=True, pause_off=True,
                                   dblclick=True))
        self.assertTrue(p.dblclick_plays())
        self.assertTrue(any("double-click" in c for c in changed))

    def test_a_set_stored_before_it_existed_leaves_it_alone(self):
        p = self.panel(dblclick_plays=True)
        p.apply_play_set(PlaySet(secs=0, advance=True, pause_off=True))
        self.assertTrue(p.dblclick_plays())

    def test_changing_it_is_reported_for_saving(self):
        p = self.panel()
        seen = []
        p.settingsChanged.connect(lambda: seen.append(p.dblclick_plays()))
        p.dblclick_check.setChecked(True)
        self.assertEqual(seen, [True])


class EqualizeLabelTest(_PanelTest):
    """5.4: the switch says what it does, the tooltip how."""

    def test_the_label_leaves_the_norm_out(self):
        self.assertNotIn("R128", self.panel().loudness_check.text())

    def test_the_tooltip_keeps_it(self):
        self.assertIn("R128", self.panel().loudness_check.toolTip())


class NoDoubleClickAskSwitchTest(_PanelTest):
    """❓ 'Ask before a double-click stops the playing title' has no switch on
    the panel: it is set per play set in ⚙ Settings → 🎛 Playsets only."""

    def test_the_panel_has_no_switch_for_it(self):
        self.assertFalse(hasattr(self.panel(), "dblclick_ask_check"))

    def test_it_is_not_a_panel_play_value(self):
        self.assertNotIn("dblclick_ask", self.panel().play_set())


class PdStartDelayTest(_PanelTest):
    """🐂 'Start after: x s', in the Paso Doble block."""

    def test_a_paso_doble_starts_at_once_by_default(self):
        self.assertEqual(self.panel().pd_start_delay(), 0)

    def test_a_settings_file_sets_the_wait(self):
        self.assertEqual(self.panel(pd_start_delay=6).pd_start_delay(), 6)

    def test_who_calls_it_is_not_a_second_switch(self):
        """🔈 Announce next dance already says whether the app speaks."""
        self.assertFalse(hasattr(self.panel(), "pd_call_check"))

    def test_changing_the_wait_is_reported_for_saving(self):
        p = self.panel(pd_start_delay=5)
        seen = []
        p.settingsChanged.connect(lambda: seen.append(p.pd_start_delay()))
        p.pd_delay_spin.setValue(8)
        self.assertEqual(seen, [8])


class VoiceControlsTest(_PanelTest):
    """Voice, '…with heat' and 🔈 Test live in ⚙ Settings now (see
    tests/gui/test_announce_voice_setting.py); the switch itself stays."""

    def test_the_takt_is_never_announced(self):
        """The recordings have no clip for a tempo; asking for one handed the
        whole announcement to the Windows voice. The option is gone."""
        p = self.panel(announce_next=True, announce_takt=True)
        self.assertFalse(hasattr(p, "announce_takt_check"))
        self.assertFalse(hasattr(p, "announce_takt"))

    def test_the_announce_box_itself_stays(self):
        """It is the switch of the round, not fine print."""
        p = self.panel()
        self.assertTrue(p.announce_check.isVisible())

    def test_the_voice_line_shrinks_rather_than_wraps(self):
        """The longest caption, at the panel's narrowest: it stays on one
        row, the font shrinking to fit, instead of breaking onto a second."""
        p = self.panel(announce_next=True, announce_voice="female",
                       announce_heat=True)
        p.resize(250, p.height())
        self.app.processEvents()
        w = p.announce_style_lbl
        self.assertFalse(w.wordWrap())
        self.assertGreaterEqual(w.width(), w.minimumSizeHint().width())


class FoldingSubSettingsTest(_PanelTest):
    """A switch that is off has no settings worth a line.

    The desk column is read mid-round and scrolling it then costs a heat, so
    the fine print of 🐂, the pause and 🔈 folds away with the switch above it
    — and comes back with everything it was set to."""

    def test_the_paso_doble_block_follows_its_switch(self):
        p = self.panel(pd_highlight_stop=True)
        self.assertTrue(p.pd_sub_box.isVisible())
        p.pd_check.setChecked(False)
        self.assertFalse(p.pd_sub_box.isVisible())
        for w in (p.pd_spin, p.pd_learn_btn, p.pd_edit_btn):
            with self.subTest(control=w.objectName() or type(w).__name__):
                self.assertFalse(w.isVisible())

    def test_the_wait_after_the_call_does_not_fold_away(self):
        """It is about how a Paso Doble STARTS, not how it ends: the couples
        walk on when the dance is called whether or not a highlight stops it,
        so folding the stop must not take the only way to set the wait with
        it."""
        p = self.panel(pd_highlight_stop=True, pd_start_delay=7)
        p.pd_check.setChecked(False)
        self.assertTrue(p.pd_delay_spin.isVisible())
        self.assertEqual(p.pd_start_delay(), 7)

    def test_a_folded_paso_doble_starts_folded(self):
        p = self.panel(pd_highlight_stop=False)
        self.assertFalse(p.pd_sub_box.isVisible())
        self.assertTrue(p.pd_delay_spin.isVisible())

    def test_folding_it_away_ends_edit_mode(self):
        """Left running behind a hidden button it would keep the highlight stop
        suspended with nothing on screen saying so."""
        p = self.panel(pd_highlight_stop=True)
        p.pd_edit_btn.setChecked(True)
        p.pd_check.setChecked(False)
        self.assertFalse(p.pd_edit_btn.isChecked())
        self.assertFalse(p.pd_marks_box.isVisible())

    def test_the_settings_survive_the_fold(self):
        p = self.panel(pd_highlight_stop=True, pd_highlight_n=3,
                       pd_start_delay=7)
        p.pd_check.setChecked(False)
        p.pd_check.setChecked(True)
        self.assertTrue(p.pd_sub_box.isVisible())
        self.assertEqual(p.pd_spin.value(), 3)
        self.assertEqual(p.pd_start_delay(), 7)

    def test_the_pause_music_hint_follows_the_pause(self):
        p = self.panel(auto_advance=True, pause_enabled=True)
        self.assertTrue(p.pause_sub_box.isVisible())
        p.pause_check.setChecked(False)
        self.assertFalse(p.pause_sub_box.isVisible())

    def test_no_auto_advance_means_no_pause_block_at_all(self):
        """Without ⏭ every song is started by hand, so there is no gap."""
        p = self.panel(auto_advance=False, pause_enabled=True)
        self.assertFalse(p.pause_sub_box.isVisible())

    def test_the_announcement_block_follows_its_switch(self):
        p = self.panel(announce_next=False)
        self.assertFalse(p.announce_sub_box.isVisible())
        p.announce_check.setChecked(True)
        self.assertTrue(p.announce_sub_box.isVisible())

    def test_folding_saves_the_scroll(self):
        """The point of the exercise: a desk with everything off is shorter.
        (Less than it was: what folds under 🔈 is one line since the
        over/before pair moved to ⚙ Settings.)"""
        wide = self.panel(pd_highlight_stop=True, auto_advance=True,
                          pause_enabled=True, announce_next=True)
        wide.set_pd_loaded(True)    # 🎯 ✖ ✏️ only show with a Paso Doble
        lean = self.panel(pd_highlight_stop=False, auto_advance=True,
                          pause_enabled=False, announce_next=False)
        self.app.processEvents()   # the rows' pending layout requests
        self.assertLess(lean.sizeHint().height(),
                        wide.sizeHint().height() - 60)


class GreySecondsTest(_PanelTest):
    """⏸ / 🔀 switched off: their seconds box stays in place but greys out —
    in the dark player strip too, where a dimmer navy was not visibly off."""

    def _bg(self, spin):
        img = spin.grab().toImage()
        return img.pixelColor(img.width() // 2, 2)

    def _assert_greyed(self, off, on):
        self.assertFalse(off.isEnabled())
        self.assertTrue(on.isEnabled())
        grey, live = self._bg(off), self._bg(on)
        self.assertLess(grey.hsvSaturationF(), 0.2, grey.name())
        self.assertGreater(abs(grey.lightness() - live.lightness()), 12,
                           (grey.name(), live.name()))

    def test_the_pause_seconds_grey_out_with_the_pause(self):  # overconfidence:short-test-ok - asserts in the helper
        for wide in (False, True):
            with self.subTest(wide=wide):
                p = self.panel(auto_advance=True, pause_enabled=False)
                p.set_wide(wide)
                self._assert_greyed(p.pause_spin, p.fade_spin)

    def test_the_crossfade_seconds_grey_out_with_the_crossfade(self):
        for wide in (False, True):
            with self.subTest(wide=wide):
                p = self.panel(auto_advance=True, pause_enabled=False,
                               xfade_on=False)
                p.set_wide(wide)
                self._assert_greyed(p.xfade_spin, p.fade_spin)
                p.xfade_check.setChecked(True)
                self.assertTrue(p.xfade_spin.isEnabled())

    def test_every_look_greys_them_out(self):
        """A 🎨 look restyles the boxes app-wide; off must still look off,
        the crossfade's decimal box included."""
        from shared.appearance import looks
        before = self.app.styleSheet()
        self.addCleanup(self.app.setStyleSheet, before)
        for key, look in looks.LOOKS.items():
            with self.subTest(look=key):
                self.app.setStyleSheet(looks.stylesheet(look))
                p = self.panel(auto_advance=True, pause_enabled=False,
                               xfade_on=False)
                for off in (p.pause_spin, p.xfade_spin):
                    grey, live = self._bg(off), self._bg(p.fade_spin)
                    self.assertGreater(abs(grey.lightness() - live.lightness()), 12,
                                       (grey.name(), live.name()))


class AnnounceLeavesThePauseTest(_PanelTest):
    """Marcel: "when i click announce next dance it deactivates the pause and
    shows crossover but not activated. if i decide to use a pause i dont want
    a crossover activated there or the pause deactivate." The call is made in
    the pause, as a human announcer would: it takes nothing off the panel."""

    def test_switching_the_call_on_keeps_the_pause(self):
        p = self.panel(pause_enabled=True)
        p.announce_check.click()
        self.assertTrue(p.announce_check.isChecked())
        self.assertTrue(p.pause_check.isChecked())

    def test_switching_the_call_off_keeps_it_too(self):
        p = self.panel(pause_enabled=True)
        p.announce_check.click()
        p.announce_check.click()
        self.assertTrue(p.pause_check.isChecked())

    def test_a_pause_that_was_off_stays_off(self):
        p = self.panel(pause_enabled=False)
        p.announce_check.click()
        p.announce_check.click()
        self.assertFalse(p.pause_check.isChecked())

    def test_the_crossover_row_stays_off_the_panel_under_a_pause(self):
        p = self.panel(pause_enabled=True)
        p.announce_check.click()
        self.assertFalse(p.xfade_row_box.isVisibleTo(p))
        self.assertFalse(p.xfade_on())

    def test_the_call_does_not_switch_the_crossover_on(self):
        p = self.panel(pause_enabled=False)
        self.assertFalse(p.xfade_on())
        p.announce_check.click()
        self.assertFalse(p.xfade_on())

    def test_a_set_with_both_on_keeps_both(self):
        p = self.panel(pause_enabled=False, announce_next=False)
        p.apply_play_set(PlaySet(0, True, False, announce=True))
        self.assertTrue(p.pause_check.isChecked())
        self.assertTrue(p.announce_check.isChecked())

    def test_the_pause_switch_never_blames_the_call(self):
        p = self.panel(pause_enabled=False, announce_next=False)
        p.announce_check.click()
        self.assertNotIn("because", p.pause_check.toolTip())


class ToggleButtonTest(_PanelTest):
    """The desk's options are switches, not tick boxes — a trial run, so what
    matters is that the swap changed nothing but the look."""

    NAMES = ("pd_check", "advance_check", "pause_check", "announce_check",
              "loudness_check",
              "dblclick_check")

    def test_every_option_is_a_switch(self):
        p = self.panel()
        for name in self.NAMES:
            w = getattr(p, name)
            self.assertIsInstance(w, Toggle, name)
            self.assertTrue(w.isCheckable(), name)

    def test_a_switch_still_carries_its_setting(self):
        p = self.panel(dblclick_plays=True, loudness_eq=False)
        self.assertTrue(p.dblclick_check.isChecked())
        self.assertFalse(p.loudness_check.isChecked())

    def test_it_still_toggles_and_still_tells(self):
        p = self.panel(loudness_eq=False)
        seen = []
        p.loudness_check.toggled.connect(seen.append)
        p.loudness_check.setChecked(True)
        self.assertEqual(seen, [True])

    def test_the_space_bar_belongs_to_the_transport(self):
        """A focused button would swallow it; the desk plays and pauses with it."""
        p = self.panel()
        self.assertEqual(p.dblclick_check.focusPolicy(),
                         Qt.FocusPolicy.NoFocus)

    def test_the_knob_sits_where_the_state_says(self):
        """Built already-on, the switch must not slide itself on the way in."""
        p = self.panel(loudness_eq=True, dblclick_plays=False)
        self.assertEqual(p.loudness_check.slide, 1.0)
        self.assertEqual(p.dblclick_check.slide, 0.0)

    def test_flipping_it_on_screen_slides_the_knob(self):
        p = self.panel(loudness_eq=False)
        p.loudness_check.setChecked(True)
        self.assertEqual(p.loudness_check.anim.endValue(), 1.0)
        p.loudness_check._settle()
        self.assertEqual(p.loudness_check.slide, 1.0)

    def test_the_pill_survives_a_narrow_column(self):
        """A squeezed desk elides the caption; the switch itself stays whole."""
        p = self.panel()
        w = p.dblclick_check
        self.assertGreater(w.minimumSizeHint().width(), w.TRACK_W)
        w.resize(w.TRACK_W + 12, w.sizeHint().height())
        w.render(w.grab())          # must paint, not divide by a negative width


class FreshInstallDefaultsTest(_PanelTest):
    """What the panel looks like before anyone has saved a setting.

    An install with no gui_settings.json yet is what a new user sees first, so
    these are a decision, not an accident: songs run back to back and the
    levels are pulled together. (The player card's cover is a ⚙ Settings
    row now, tests/gui/test_card_display_setting.py.)
    """

    def test_the_break_between_songs_starts_off(self):
        p = self.panel()
        self.assertFalse(p.pause_check.isChecked())
        self.assertFalse(p.pause_enabled())

    def test_the_configured_break_length_is_still_there(self):
        """Off is not zero — the box keeps a time for switching back on."""
        self.assertEqual(self.panel().pause_spin.value(), 15)

    def test_the_levels_are_equalized(self):
        self.assertTrue(self.panel().loudness_check.isChecked())

    def test_a_saved_setting_still_wins(self):
        p = self.panel(pause_enabled=True, loudness_eq=False)
        self.assertTrue(p.pause_check.isChecked())
        self.assertFalse(p.loudness_check.isChecked())


class KeepAwakeOptionTest(_PanelTest):
    """☀ 'Keep the screen awake', right below the 🖥 presenter row."""

    def test_the_screen_stays_awake_by_default(self):
        """A tournament runs for hours with nobody touching the desk — the
        screensaver blanking the beamer mid-heat is never what was wanted."""
        self.assertTrue(self.panel().keep_awake())

    def test_a_settings_file_can_switch_it_off(self):
        self.assertFalse(self.panel(keep_awake=False).keep_awake())

    def test_it_sits_below_the_presenter_row(self):
        """Next to the button whose screen it mostly protects."""
        p = self.panel()
        # Both live in the same group of the panel — the one the ─── rules cut
        # out around the day's buttons.
        lyt = p.awake_check.parentWidget().layout()
        pres = awake = None
        for i in range(lyt.count()):
            w = lyt.itemAt(i).widget()
            if w is not None and w.isAncestorOf(p.presenter_btn):
                pres = i
            if w is p.awake_check:
                awake = i
        self.assertIsNotNone(pres)
        self.assertIsNotNone(awake)
        self.assertGreater(awake, pres)

    def test_changing_it_is_reported_for_saving(self):
        p = self.panel()
        seen = []
        p.settingsChanged.connect(lambda: seen.append(p.keep_awake()))
        p.awake_check.setChecked(False)
        self.assertEqual(seen, [False])

    def test_it_is_no_part_of_a_play_set(self):
        """The screen behaves the same at a party as in a heat — a play set has
        no business turning the screensaver back on."""
        self.assertNotIn("awake", self.panel().play_set())



class HeatOnlyWarningTest(_PanelTest):
    """Switching the call on while it says only the heat: a practice-evening
    setting nobody remembers at a party, and then no dance is ever named.
    The question has three answers: only the dance, the dance with its heat,
    or keep it at only the heat."""

    ASK = "player.widgets.play_mode_panel.PlayModePanel._ask_heat_choice"

    def panel(self, heat_only=True, **settings):
        p = super().panel(**settings)
        p.set_announce_style(AnnounceStyle(heat_only=heat_only))
        return p

    def test_the_label_names_heat_only(self):
        self.assertIn("heat only", self.panel().announce_style_lbl.text().lower())

    def test_switching_on_with_heat_only_asks(self):
        p = self.panel()
        with mock.patch(self.ASK, return_value="heat") as ask:
            p.announce_check.click()
        ask.assert_called_once()

    def test_keeping_the_heat_keeps_heat_only_and_the_call_on(self):
        p = self.panel()
        seen = []
        p.announceDanceWanted.connect(seen.append)
        with mock.patch(self.ASK, return_value="heat"):
            p.announce_check.click()
        self.assertTrue(p.announce_check.isChecked())
        self.assertTrue(p.announce_heat_only())
        self.assertEqual(seen, [])

    def test_only_the_dance_asks_the_window_for_the_dance_without_heat(self):
        p = self.panel()
        seen = []
        p.announceDanceWanted.connect(seen.append)
        with mock.patch(self.ASK, return_value="dance"):
            p.announce_check.click()
        self.assertEqual(seen, [False])

    def test_the_dance_with_heat_asks_the_window_for_both(self):
        p = self.panel()
        seen = []
        p.announceDanceWanted.connect(seen.append)
        with mock.patch(self.ASK, return_value="dance_heat"):
            p.announce_check.click()
        self.assertEqual(seen, [True])

    def test_the_box_offers_dance_then_dance_with_heat_then_heat(self):
        box, buttons = self.panel()._heat_choice_box()
        self.addCleanup(box.deleteLater)
        self.assertEqual([b.text() for b in box.buttons()],
                         ["Only the dance", "Dance with heat", "Only the heat"])
        self.assertIs(box.defaultButton(), buttons["dance"])
        self.assertIs(box.escapeButton(), buttons["heat"])

    def test_each_button_answers_with_its_own_choice(self):
        for text, choice in (("Only the dance", "dance"),
                             ("Dance with heat", "dance_heat"),
                             ("Only the heat", "heat")):
            p = self.panel()

            def press(box, wanted=text):
                next(b for b in box.buttons() if b.text() == wanted).click()

            with mock.patch.object(QMessageBox, "exec", new=press):
                self.assertEqual(p._ask_heat_choice(), choice, text)

    def test_no_question_without_heat_only(self):
        p = self.panel(heat_only=False)
        with mock.patch(self.ASK) as ask:
            p.announce_check.click()
        ask.assert_not_called()

    def test_no_question_when_switching_off(self):
        p = self.panel(announce_next=True)
        with mock.patch(self.ASK) as ask:
            p.announce_check.click()
        ask.assert_not_called()

    def test_a_programmatic_switch_does_not_ask(self):
        # ✋ Manual and a play set flip the box themselves.
        p = self.panel()
        with mock.patch(self.ASK) as ask:
            p.announce_check.setChecked(True)
        ask.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
