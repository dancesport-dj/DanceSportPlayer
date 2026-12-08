"""🎚 The EQ floating card (player.widgets.eq_card) and the window's side of it
(EqCardController: the one card behind both buttons, its debounced save).

Run:  .venv/Scripts/python.exe -m unittest tests.player.widgets.test_eq_card -v
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_eq_card_"))

from PySide6.QtCore import QSize
from PySide6.QtGui import QImage
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication,
    QInputDialog,
    QMessageBox,
    QStyle,
    QStyleOptionButton,
    QStyleOptionSlider,
    QToolButton,
    QWidget,
)

from planner.playing import equalizer as eqs
from player.widgets import eq_card
from player.widgets.eq_card import EqCard, EqCardController, headroom_of
from player.widgets.floating_card import INK as MENU_INK
from player.widgets.player import BigPlayerWidget, PreviewOverlay
from player.window.main_audio import AudioLevelMixin
from shared import ask
from shared.appearance.icons import glyph_pixmap
from shared.audio.eq_question import MusicEqQuestion
from tests.qt_test_support import reap_widget


def inked_width(pm) -> int:
    """How many pixel columns of `pm` hold any ink."""
    img = pm.toImage()
    return sum(any(img.pixelColor(x, y).alpha() for y in range(img.height()))
               for x in range(img.width()))


class _Test(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def window(self):
        win = QWidget()
        win.resize(900, 600)
        anchor = QWidget(win)
        anchor.setGeometry(20, 20, 30, 20)
        win.show()
        self.addCleanup(reap_widget, win)
        return anchor


class EqCardTest(_Test):

    def setUp(self):
        # A music slider moved on an EQ that is off asks "switch on?":
        # No, so these tests keep the EQ as it was.
        refuse = mock.patch.object(MusicEqQuestion, "ask", return_value=(False, False))
        refuse.start()
        self.addCleanup(refuse.stop)
        self.settings = {}
        self.cue = True
        self.card = EqCard(lambda: self.settings, lambda: self.cue)
        self.addCleanup(reap_widget, self.card)
        self.sent = []
        self.card.settingsChanged.connect(self.sent.append)

    def cue_tab(self) -> int:
        return 2

    # ===== Acceptance criteria =====

    def test_a_slider_sends_the_new_equalizer(self):
        self.card.panels["music"].sliders[1].setValue(4)
        self.assertEqual(len(self.sent), 1)
        music = eqs.eq_of(self.sent[0], "music")
        self.assertEqual(music["bands"][1]["gain"], 2.0)

    def test_each_source_has_its_tab(self):
        self.card.panels["announcer"].sliders[3].setValue(-2)
        self.assertEqual(eqs.eq_of(self.sent[0], "announcer")["bands"][3]["gain"], -1.0)
        self.assertEqual(eqs.eq_of(self.sent[0], "music")["bands"][3]["gain"], 0.0)

    def test_the_cue_tab_is_greyed_while_it_plays_with_the_music(self):
        self.cue = False
        self.card.refresh()
        self.assertFalse(self.card.tabs.isTabEnabled(self.cue_tab()))
        self.cue = True
        self.card.refresh()
        self.assertTrue(self.card.tabs.isTabEnabled(self.cue_tab()))

    def test_switching_the_music_on_asks_and_remembers(self):
        with mock.patch.object(MusicEqQuestion, "ask", return_value=(True, True)):
            self.card.panels["music"].on.setChecked(True)
        self.assertIs(self.settings[eqs.PITCH_OK_KEY], True)
        self.assertTrue(eqs.eq_of(self.sent[-1], "music")["on"])

    def test_the_question_does_not_take_the_cards_dark_style(self):
        """Marcel: the question was light text on a light box. A child of the
        card inherits its stylesheet, so the window is its parent."""
        anchor = self.window()
        self.card.show_for(anchor)
        with mock.patch.object(eq_card, "confirm_music_eq", return_value=False) as asked:
            self.card.panels["music"].on.setChecked(True)
        parent = asked.call_args.args[1]
        self.assertIs(parent, anchor.window())
        self.assertFalse(self.card.isAncestorOf(parent))

    def test_the_preset_dialogs_do_not_take_the_cards_dark_style(self):
        """Marcel: the 💾 name box was unreadable too; so would the refusal
        and the delete question be."""
        anchor = self.window()
        self.card.show_for(anchor)
        music = self.card.panels["music"]
        with mock.patch.object(QInputDialog, "getText", return_value=("Flat", True)) as asked, \
                mock.patch.object(ask, "warn") as warn:
            music.save_btn.click()
        self.settings = eqs.with_user_preset({}, "Mine", (1.0, 0.0, 0.0, 0.0))
        music.set_cfg({**music.cfg(), "preset": "Mine"})
        with mock.patch.object(QMessageBox, "question",
                               return_value=QMessageBox.StandardButton.No) as confirm:
            music.delete_btn.click()
        for call in (asked, warn, confirm):
            self.assertIs(call.call_args.args[0], anchor.window())

    def test_the_voice_is_switched_on_without_a_question(self):
        with mock.patch.object(MusicEqQuestion, "ask") as asked:
            self.card.panels["announcer"].on.setChecked(True)
        asked.assert_not_called()

    def test_it_opens_on_the_tab_of_the_button_that_opened_it(self):
        self.card.show_for(self.window(), "cue")
        self.assertEqual(self.card.tabs.currentIndex(), self.cue_tab())
        self.assertTrue(self.card.isVisible())

    def test_advanced_makes_room_instead_of_overlapping_the_sliders(self):
        """The frequency and width fields came on top of the sliders: the
        card kept the size it opened with."""
        anchor = self.window()
        anchor.window().resize(1200, 800)
        self.card.show_for(anchor, "music")
        self.card.panels["music"].advanced.setChecked(True)
        QApplication.processEvents()   # the rows count once the layout has run
        need = self.card.minimumSizeHint()
        self.assertGreater(need.height(), 330)
        self.assertGreaterEqual(self.card.width(), need.width())
        self.assertGreaterEqual(self.card.height(), need.height())

    def test_each_bands_switch_sits_over_its_slider(self):
        """The card's 12 px indicator is drawn at the left of its checkbox:
        centring the checkbox put the box ~4 px left of the groove."""
        anchor = self.window()
        anchor.window().resize(1200, 800)
        self.card.show_for(anchor, "music")
        panel = self.card.panels["music"]
        panel.advanced.setChecked(True)
        QApplication.processEvents()
        for on, slider in zip(panel.band_on[1:], panel.sliders[1:], strict=True):
            opt = QStyleOptionButton()
            on.initStyleOption(opt)
            box = on.style().subElementRect(
                QStyle.SubElement.SE_CheckBoxIndicator, opt, on)
            sopt = QStyleOptionSlider()
            slider.initStyleOption(sopt)
            groove = slider.style().subControlRect(
                QStyle.ComplexControl.CC_Slider, sopt,
                QStyle.SubControl.SC_SliderGroove, slider)
            box_x = on.mapTo(panel, box.center()).x()
            groove_x = slider.mapTo(panel, groove.center()).x()
            self.assertLessEqual(abs(box_x - groove_x), 1, (box_x, groove_x))

    def test_the_title_wears_the_players_drawn_sliders(self):
        """Marcel: "the equalizer overlay window still has the old equalizer
        icon". The drawn 🎚 of the players' menus, on the title's line."""
        self.card.show_for(self.window(), "music")
        QApplication.processEvents()
        self.assertEqual(self.card._title.text(), "Equalizer")
        icon = self.card.title_icon
        self.assertFalse(icon.pixmap().isNull())
        self.assertLess(icon.geometry().right(), self.card._title.geometry().left())
        self.assertLessEqual(abs(icon.geometry().center().y()
                                 - self.card._title.geometry().center().y()), 1)

    # ===== Core behavior =====

    def test_it_shows_the_settings_as_they_are_when_opened(self):
        """⚙ Settings may have changed them while the card was closed."""
        self.settings = eqs.with_eq({}, "music", {**eqs.default_eq("music"), "on": True})
        self.card.show_for(self.window())
        self.assertTrue(self.card.panels["music"].on.isChecked())

    def test_greyed_where_the_backend_has_no_eq(self):
        with mock.patch.object(eq_card, "eq_available", return_value=False):
            self.card.refresh()
        self.assertFalse(self.card.tabs.isEnabled())
        self.assertIn("FFmpeg", self.card.note.text())

    def test_a_cue_tab_not_offered_does_not_open(self):
        self.cue = False
        self.card.show_for(self.window(), "cue")
        self.assertEqual(self.card.tabs.currentIndex(), 0)

    def test_the_headroom_counts_a_boost(self):
        cfg = eqs.apply_preset(eqs.default_eq("music"), "weak_speakers", {})
        self.assertGreater(headroom_of(cfg), 1.0)
        self.assertEqual(headroom_of(eqs.default_eq("music")), 0.0)

    # ===== Coverage and null checks =====

    def test_no_note_where_the_backend_has_the_eq(self):
        self.card.refresh()
        self.assertTrue(self.card.note.isHidden())


class _Device:

    def __init__(self):
        self.synced = 0

    def sync_eq(self):
        self.synced += 1

    def cue_device(self):
        return None


class ControllerTest(_Test):

    def setUp(self):
        # A music slider moved on an EQ that is off asks "switch on?":
        # No, so these tests keep the EQ as it was.
        refuse = mock.patch.object(MusicEqQuestion, "ask", return_value=(False, False))
        refuse.start()
        self.addCleanup(refuse.stop)
        self.settings = {"master_volume": 0.8}
        self.device = _Device()
        win = QWidget()
        win.resize(900, 600)
        win.show()
        self.addCleanup(reap_widget, win)
        self.ctl = EqCardController(win, self.device, lambda: self.settings)
        self.addCleanup(lambda: self.ctl.card and reap_widget(self.ctl.card))
        self.anchor = QWidget(win)
        self.anchor.setGeometry(20, 20, 30, 20)
        self.anchor.show()
        saver = mock.patch.object(eq_card, "save_settings")
        self.saved = saver.start()
        self.addCleanup(saver.stop)

    # ===== Acceptance criteria =====

    def test_an_edit_is_heard_at_once_and_saved_once_it_rests(self):
        self.ctl.toggle(self.anchor)
        self.ctl.card.panels["music"].sliders[1].setValue(2)
        self.ctl.card.panels["music"].sliders[1].setValue(4)
        self.assertEqual(self.device.synced, 2)
        self.assertIn("equalizer", self.settings)
        self.assertEqual(self.settings["master_volume"], 0.8)   # merged, not replaced
        self.saved.assert_not_called()
        self.ctl.save_timer.timeout.emit()
        self.saved.assert_called_once_with(self.settings)

    def test_the_same_button_again_closes_it(self):
        self.ctl.toggle(self.anchor)
        self.assertTrue(self.ctl.card.isVisible())
        self.ctl.toggle(self.anchor)
        self.assertFalse(self.ctl.card.isVisible())

    # ===== Core behavior =====

    def test_closing_writes_what_was_still_waiting(self):
        self.ctl.toggle(self.anchor)
        self.ctl.card.panels["cue"].sliders[1].setValue(2)
        self.ctl.card.closeRequested.emit()
        self.saved.assert_called_once()
        self.assertFalse(self.ctl.card.isVisible())

    def test_closing_with_its_button_writes_what_was_still_waiting(self):
        """The same button again hides the card without closeRequested:
        a quit right after must not lose the edit to the save timer."""
        self.ctl.toggle(self.anchor)
        self.ctl.card.panels["cue"].sliders[1].setValue(2)
        self.ctl.toggle(self.anchor)
        self.saved.assert_called_once()
        self.assertFalse(self.ctl.save_timer.isActive())

    def test_an_own_preset_is_saved_and_offered_on_every_tab(self):
        self.ctl.toggle(self.anchor)
        music = self.ctl.card.panels["music"]
        music.sliders[1].setValue(4)
        with mock.patch.object(QInputDialog, "getText", return_value=("My hall", True)):
            music.save_btn.click()
        self.assertEqual(eqs.user_presets(self.settings)["My hall"], (2.0, 0.0, 0.0, 0.0))
        self.assertEqual(eqs.eq_of(self.settings, "music")["preset"], "My hall")
        self.assertGreaterEqual(self.ctl.card.panels["cue"].preset.findData("My hall"), 0)
        self.ctl.card.closeRequested.emit()
        self.saved.assert_called_once_with(self.settings)

    def test_the_window_holds_no_eq_state(self):
        """tests/app/test_mainwindow_budget.py: the controller owns it."""
        self.assertFalse(any(n.startswith("_eq") for n in vars(AudioLevelMixin)))


class ButtonsTest(_Test):

    # ===== Acceptance criteria =====

    def test_the_player_card_has_a_button_for_the_music(self):
        w = BigPlayerWidget(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, w)
        got = []
        w.eqRequested.connect(lambda anchor, source: got.append((anchor, source)))
        w.eq_act.trigger()
        self.assertEqual(got, [(w.tools_btn, "music")])

    def test_tempo_check_and_equalizer_share_one_button(self):
        """One click on the button, then pick: the row under the fader had
        no room for two (the tempo readout was cut off)."""
        w = BigPlayerWidget(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, w)
        self.assertEqual(w.tools_menu.actions(), [w.takt_act, w.eq_act])
        with mock.patch.object(w.tools_menu, "popup") as popup:
            w.tools_btn.click()
        popup.assert_called_once()

    def test_the_button_again_closes_the_open_tempo_check_and_offers_the_menu(self):
        w = BigPlayerWidget(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, w)
        w.resize(900, 500)
        w.show()
        w.takt_act.setChecked(True)
        with mock.patch.object(w.tools_menu, "popup") as popup:
            w.tools_btn.click()
        popup.assert_called_once()
        self.assertFalse(w.takt_act.isChecked())
        self.assertFalse(w.takt_overlay.isVisible())

    def test_the_button_again_closes_the_open_equalizer_and_offers_the_menu(self):
        w = BigPlayerWidget(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, w)
        w.resize(900, 500)
        w.show()
        settings = {}
        ctl = EqCardController(w, _Device(), lambda: settings)
        w.eqRequested.connect(ctl.toggle)
        w.eq_act.trigger()
        self.assertTrue(ctl.card.isVisible())
        with mock.patch.object(w.tools_menu, "popup") as popup:
            w.tools_btn.click()
        popup.assert_called_once()
        self.assertFalse(ctl.card.isVisible())

    def test_the_shared_button_shows_only_the_note(self):
        w = BigPlayerWidget(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, w)
        self.assertEqual(w.tools_btn.text(), "♪")

    def test_the_menu_draws_its_symbols_as_the_mini_players_icons(self):
        """Marcel: "can you use the new icon for main player too?" The 🎚 of
        the mini player, and the ♪ beside it so both sit in one column;
        "a bit smaller" than the menu's 16 px slot."""
        w = BigPlayerWidget(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, w)
        for act, text in ((w.takt_act, "Tempo check"), (w.eq_act, "Equalizer")):
            self.assertEqual(act.text(), text)
            self.assertLessEqual(inked_width(act.icon().pixmap(QSize(16, 16))), 12, text)

    def test_the_menu_keeps_the_note_it_had(self):
        """Marcel: "i would like to keep the old music note icon", at the
        "same size as the button which calls the menu"."""
        w = BigPlayerWidget(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, w)
        argb = QImage.Format.Format_ARGB32
        font_px = w.tools_btn.font().pixelSize()
        self.assertGreater(font_px, 0, "the button's ♪ size is not set in pixels")
        note = glyph_pixmap("♪", font_px, MENU_INK).toImage().convertToFormat(argb)
        drawn = w.takt_act.icon().pixmap(QSize(16, 16)).toImage().convertToFormat(argb)
        inset = (16 - font_px) // 2
        self.assertEqual(drawn.copy(inset, inset, font_px, font_px), note)

    def test_the_menu_wears_the_cards_look_without_a_checkbox(self):
        """The open tempo check is marked by its colour, not a white box."""
        w = BigPlayerWidget(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, w)
        qss = w.tools_menu.styleSheet()
        self.assertIn("#2c3752", qss)          # the cards' background
        self.assertIn("QMenu::indicator", qss)
        self.assertIn("QMenu::item:checked", qss)

    def test_the_prelisten_mini_player_has_one_for_the_cue(self):
        ov = PreviewOverlay(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, ov)
        got = []
        ov.eqRequested.connect(lambda anchor, source: got.append(source))
        ov.findChild(QToolButton, "eq").click()
        self.assertEqual(got, ["cue"])

    def test_the_mini_players_eq_lines_up_with_its_gear(self):
        """Marcel: "the icon of equalizer and settings are not visually align in
        height". An emoji sits on the font's baseline, a drawn icon in its box."""
        ov = PreviewOverlay(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, ov)
        ov.show()
        self.app.processEvents()
        eq = ov.findChild(QToolButton, "eq")
        gear = ov.findChild(QToolButton, "gear")
        self.assertEqual(eq.text(), "", "the 🎚 is an emoji, not the drawn icon")
        self.assertEqual(eq.iconSize(), gear.iconSize())
        self.assertEqual(eq.geometry().height(), gear.geometry().height())
        self.assertEqual(eq.geometry().center().y(), gear.geometry().center().y())


if __name__ == "__main__":
    unittest.main(verbosity=2)
