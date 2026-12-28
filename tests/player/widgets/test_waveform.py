#!/usr/bin/env python3
"""〰 The waveform strip under the player card's seek bar.

Run:  py -m unittest tests.player.widgets.test_waveform -v

The peaks are pure numpy; the strip draws them with what the desk needs to
see at a glance — what has played, the dead air the player skips, the 🐂
highlights and where the ⏳ fade starts — and a click on it seeks.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_wave_"))

import numpy as np
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QHelpEvent, QMouseEvent
from PySide6.QtWidgets import QApplication, QToolTip

from planner.music.outline import Outline
from shared.audio.audio_probes import waveform_outline, waveform_peaks
from tests.qt_test_support import qapp, reap_widget


def both(levels):
    """An outline whose two kinds look the same."""
    return Outline(levels, levels)


class PaintCounter(QObject):
    count = 0

    def eventFilter(self, watched, event):
        self.count += event.type() == QEvent.Type.Paint
        return False


def _mouse(kind, x, button, buttons=True):
    held = Qt.MouseButton.LeftButton if buttons else Qt.MouseButton.NoButton
    return QMouseEvent(kind, QPointF(x, 10), QPointF(x, 10), button, held,
                       Qt.KeyboardModifier.NoModifier)


class PeaksTest(unittest.TestCase):

    def test_one_peak_per_bin_scaled_to_the_loudest(self):
        x = np.array([0.1, -0.2, 0.4, -0.8, 0.2, 0.0], dtype=np.float32)
        self.assertEqual(waveform_peaks(x, 3), [0.25, 1.0, 0.25])

    def test_fewer_samples_than_bins_gives_one_bin_each(self):
        self.assertEqual(waveform_peaks(np.array([0.5, -1.0]), 10), [0.5, 1.0])

    def test_no_samples_no_peaks(self):
        self.assertEqual(waveform_peaks(np.empty(0, dtype=np.float32), 100), [])

    def test_digital_silence_is_flat_not_a_division_by_zero(self):
        self.assertEqual(waveform_peaks(np.zeros(8), 4), [0.0] * 4)


class OutlineTest(unittest.TestCase):
    """One decode gives both outlines the strip can draw."""

    def test_the_average_is_the_rms_of_each_slice_scaled_to_the_loudest(self):
        # A single click in a quiet slice: the peak says loud, the average quiet.
        x = np.array([0.8, 0.0, 0.0, 0.0, 0.8, -0.8, 0.8, -0.8], dtype=np.float32)
        self.assertEqual(waveform_outline(x, 2),
                         Outline(average=[0.5, 1.0], peaks=[1.0, 1.0]))

    def test_nothing_decoded_has_no_outline(self):
        self.assertIsNone(waveform_outline(np.empty(0, dtype=np.float32), 100))

    def test_digital_silence_is_flat(self):
        self.assertEqual(waveform_outline(np.zeros(8), 4),
                         Outline([0.0] * 4, [0.0] * 4))


class StripTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def strip(self):
        from player.widgets.waveform import WaveformStrip
        w = WaveformStrip()
        self.addCleanup(reap_widget, w)
        w.resize(400, 34)
        w.set_span(200_000, 240_000)
        return w

    def click(self, w, x):
        self.press(w, x)
        self.release(w, x)

    def press(self, w, x):
        w.mousePressEvent(_mouse(QMouseEvent.Type.MouseButtonPress, x,
                                 Qt.MouseButton.LeftButton))

    def drag(self, w, x):
        w.mouseMoveEvent(_mouse(QMouseEvent.Type.MouseMove, x,
                                Qt.MouseButton.NoButton))

    def release(self, w, x):
        w.mouseReleaseEvent(_mouse(QMouseEvent.Type.MouseButtonRelease, x,
                                   Qt.MouseButton.LeftButton, buttons=False))

    def test_a_click_seeks_to_that_spot_of_the_bar(self):
        w = self.strip()
        seen = []
        w.seekRequested.connect(seen.append)
        self.click(w, 100)
        self.assertEqual(seen, [50_000])

    def test_scrubbing_past_the_start_lands_on_zero_like_the_seek_bar(self):
        """Marcel: "waveform scrath to beginning is not wokring so good as
        with normal seekbar"."""
        w = self.strip()
        w.set_position(150_000)
        seen, scrubbed = [], []
        w.seekRequested.connect(seen.append)
        w.scrubbed.connect(scrubbed.append)
        self.press(w, 300)
        self.drag(w, 120)
        self.drag(w, -40)               # past the left edge
        self.assertEqual(seen, [])      # the seek waits for the release
        self.assertEqual(scrubbed, [150_000, 60_000, 0])
        self.assertEqual(w._x_for(w._pos), 0)   # the playhead follows the mouse
        w.set_position(151_000)         # playback ticks do not pull it back
        self.assertEqual(w._pos, 0)
        self.release(w, -40)
        self.assertEqual(seen, [0])
        w.set_position(1_000)
        self.assertEqual(w._pos, 1_000)

    def test_a_move_without_a_press_does_not_scrub(self):
        w = self.strip()
        scrubbed = []
        w.scrubbed.connect(scrubbed.append)
        self.drag(w, 100)
        self.assertEqual(scrubbed, [])

    def test_an_empty_bar_does_not_seek(self):
        w = self.strip()
        w.set_span(0, 0)
        seen = []
        w.seekRequested.connect(seen.append)
        self.click(w, 100)
        self.assertEqual(seen, [])

    def test_a_lost_grab_ends_the_scrub_without_a_seek(self):
        """A dialog popping up mid-scrub takes the mouse: no release ever
        comes. The next move without the button held ends the scrub, and
        playback has the playhead again."""
        w = self.strip()
        seen, ended = [], []
        w.seekRequested.connect(seen.append)
        w.scrubCancelled.connect(lambda: ended.append(True))
        self.press(w, 300)
        w.mouseMoveEvent(_mouse(QMouseEvent.Type.MouseMove, 120,
                                Qt.MouseButton.NoButton, buttons=False))
        self.assertEqual(ended, [True])
        self.assertEqual(seen, [])
        w.set_position(1_000)
        self.assertEqual(w._pos, 1_000)

    def test_hiding_the_strip_mid_scrub_ends_it(self):
        w = self.strip()
        w.show()
        ended = []
        w.scrubCancelled.connect(lambda: ended.append(True))
        self.press(w, 300)
        w.hide()
        self.assertEqual(ended, [True])

    def test_the_bar_runs_to_the_actual_end_like_the_seek_bar(self):
        w = self.strip()
        self.assertEqual(w._x_for(200_000), 400)
        self.assertEqual(w._x_for(100_000), 200)

    def test_it_paints_everything_it_is_given(self):
        w = self.strip()
        w.set_outline(both([0.2, 1.0, 0.5] * 100))
        w.set_position(60_000)
        w.set_silences([(0.0, 1.5), (230.0, 240.0)])
        w.set_marks([90_000, 150_000], 150_000)
        w.set_fade_start(190_000)
        img = w.grab().toImage()
        self.assertFalse(img.isNull())
        # Played and still-to-play are told apart by colour.
        self.assertNotEqual(img.pixelColor(50, 17), img.pixelColor(350, 17))

    def test_it_paints_before_the_peaks_arrive(self):
        w = self.strip()
        self.assertFalse(w.grab().toImage().isNull())

    def test_the_bars_are_as_high_as_the_chosen_kind(self):
        w = self.strip()
        w.set_outline(Outline(average=[0.2] * 300, peaks=[1.0] * 300))
        w.set_position(200_000)
        near_the_top = (50, 6)
        average = w.grab().toImage().pixelColor(*near_the_top)
        w.set_kind("peaks")
        self.assertNotEqual(w.grab().toImage().pixelColor(*near_the_top), average)
        w.set_kind("average")
        self.assertEqual(w.grab().toImage().pixelColor(*near_the_top), average)

    def test_another_kind_is_drawn_at_once(self):
        """The title is paused, so nothing else asks for a repaint."""
        w = self.strip()
        w.set_outline(Outline(average=[0.2] * 300, peaks=[1.0] * 300))
        w.show()
        QApplication.processEvents()
        paints = PaintCounter()
        w.installEventFilter(paints)
        w.set_kind("peaks")
        QApplication.processEvents()
        self.assertGreater(paints.count, 0)

    def test_the_final_seconds_turn_it_red(self):
        w = self.strip()
        w.set_outline(both([1.0] * 300))
        w.set_position(100_000)
        blue = w.grab().toImage().pixelColor(50, 17)
        w.set_ending(True)
        red = w.grab().toImage().pixelColor(50, 17)
        self.assertGreater(red.red(), red.blue())
        self.assertGreater(blue.blue(), blue.red())
        w.set_ending(False)
        self.assertEqual(w.grab().toImage().pixelColor(50, 17), blue)

    def test_the_start_is_a_green_line_and_the_fade_in_a_gold_tint(self):
        """Marcel: the 🌅 fade-in and the ⏩ start get a marker like the
        fade-out's. The head the title skips is dimmed, the fade-in tinted
        from the start until it is through."""
        w = self.strip()
        w.set_outline(both([1.0] * 300))
        w.set_position(200_000)         # the head out of the way, at x = 400
        plain = w.grab().toImage()
        w.set_start(30_000, 50_000)     # x = 60, fade-in through at x = 100
        img = w.grab().toImage()
        line = img.pixelColor(60, 17)
        self.assertGreater(line.green(), line.red())
        self.assertGreater(line.green(), line.blue())
        self.assertLess(img.pixelColor(30, 17).lightness(),
                        plain.pixelColor(30, 17).lightness())
        self.assertGreater(img.pixelColor(64, 17).red(),
                           plain.pixelColor(64, 17).red())
        self.assertEqual(img.pixelColor(150, 17), plain.pixelColor(150, 17))

    def test_the_celebration_is_a_golden_line_where_it_faded_out(self):
        """Marcel: once a final's title plays on and the whole waveform is
        shown, a golden line (the cup) marks where it faded out into the celebration."""
        w = self.strip()
        w.set_outline(both([1.0] * 300))
        w.set_position(200_000)
        plain = w.grab().toImage()
        w.set_celebrate_mark(90_000)    # x = 180
        img = w.grab().toImage()
        line = img.pixelColor(180, 17)
        self.assertGreater(line.red(), line.blue() + 100)     # gold, not green
        self.assertGreater(line.green(), line.blue() + 100)
        self.assertGreater(line.red(), line.green())
        self.assertEqual(img.pixelColor(100, 17), plain.pixelColor(100, 17))
        w.set_celebrate_mark(None)
        self.assertEqual(w.grab().toImage(), plain)

    def test_a_title_from_the_top_has_no_start_line(self):
        w = self.strip()
        w.set_outline(both([1.0] * 300))
        w.set_position(200_000)
        plain = w.grab().toImage()
        w.set_start(0, None)
        self.assertEqual(w.grab().toImage(), plain)

    # Marcel's list, 5.7: "The waveform tooltip shows the timestamp under the
    # mouse, so the user can see where a click would jump to before clicking."

    def shown(self):
        w = self.strip()
        w.show()
        QApplication.processEvents()
        return w

    def test_the_mouse_is_followed_without_a_button_held(self):
        self.assertTrue(self.strip().hasMouseTracking())

    def test_hovering_shows_the_time_a_click_would_jump_to(self):
        w = self.shown()
        self.drag(w, 200)       # half of 200 s
        self.assertEqual(QToolTip.text(), "01:40")
        self.drag(w, 300)
        self.assertEqual(QToolTip.text(), "02:30")

    def test_the_time_shown_is_where_the_click_lands(self):
        w = self.shown()
        got = []
        w.seekRequested.connect(got.append)
        self.drag(w, 123)
        self.click(w, 123)
        self.assertEqual(QToolTip.text(), "01:01")
        self.assertEqual(got[0] // 1000, 61)

    def test_hovering_seeks_nothing_and_leaves_the_playhead(self):
        w = self.shown()
        got = []
        w.seekRequested.connect(got.append)
        w.scrubbed.connect(got.append)
        w.set_position(5_000)
        self.drag(w, 200)
        self.assertEqual(got, [])
        self.assertEqual(w._pos, 5_000)

    def test_scrubbing_shows_the_time_too(self):
        w = self.shown()
        self.press(w, 50)
        self.drag(w, 100)
        self.assertEqual(QToolTip.text(), "00:50")

    def test_resting_on_it_keeps_the_explanation_below_the_time(self):
        w = self.shown()
        spot = QPoint(200, 10)
        w.event(QHelpEvent(QEvent.Type.ToolTip, spot, w.mapToGlobal(spot)))
        self.assertTrue(QToolTip.text().startswith("01:40\n"), QToolTip.text())
        self.assertIn("Click to jump there.", QToolTip.text())

    def test_without_a_title_there_is_no_time(self):
        w = self.shown()
        w.set_span(0, 0)
        QToolTip.showText(QPoint(0, 0), "before", w)
        self.drag(w, 200)
        self.assertEqual(QToolTip.text(), "before")

    def test_the_playhead_is_a_slim_orange_line_with_caps(self):
        w = self.strip()
        w.set_outline(both([1.0] * 300))
        w.set_position(100_000)         # x = 200
        img = w.grab().toImage()
        orange = (0xff, 0x98, 0x00)

        def rgb(x, y):
            c = img.pixelColor(x, y)
            return (c.red(), c.green(), c.blue())
        self.assertEqual(rgb(200, 17), orange)
        # Slim: one pixel of orange, the dark outline right beside it.
        self.assertNotEqual(rgb(199, 17), orange)
        self.assertNotEqual(rgb(201, 17), orange)
        # Capped: the top edge is orange wider than the line itself.
        self.assertEqual(rgb(197, 1), orange)


class GrowingStripTest(unittest.TestCase):
    """A part of the outline reaches as far as it was measured."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def strip(self):
        from player.widgets.waveform import WaveformStrip
        strip = WaveformStrip()
        self.addCleanup(reap_widget, strip)
        strip.resize(100, 34)
        strip.set_span(100_000, 100_000)
        return strip

    def test_a_part_covers_its_own_stretch_and_the_rest_is_flat(self):
        strip = self.strip()
        strip.set_outline(both([1.0, 0.5]), covers_ms=40_000)
        self.assertEqual(strip._column_heights(), [1.0] * 20 + [0.5] * 20 + [0.0] * 60)

    def test_the_whole_outline_spans_the_title_again(self):
        strip = self.strip()
        strip.set_outline(both([1.0]), covers_ms=40_000)
        strip.set_outline(both([1.0, 0.5]))
        self.assertEqual(strip._column_heights(), [1.0] * 50 + [0.5] * 50)


class CardTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def setUp(self):
        from PySide6.QtMultimedia import QMediaPlayer

        from player.widgets.player import BigPlayerWidget
        self.card = BigPlayerWidget(QMediaPlayer())
        self.addCleanup(reap_widget, self.card)
        self.card.show()
        self.track = Path(tempfile.mkdtemp(prefix="dp_wave_card_")) / "LW1.mp3"
        self.track.write_bytes(b"not really an mp3")

    def test_the_strip_is_on_by_default_and_can_be_switched_off(self):
        self.assertTrue(self.card.wave.isVisible())
        self.card.set_waveform_enabled(False)
        self.assertFalse(self.card.wave.isVisible())

    def test_switched_off_it_decodes_nothing(self):
        self.card.set_waveform_enabled(False)
        asked = []
        self.card.wave_loader.request = lambda path: asked.append(path)
        self.card.set_waveform_track(self.track)
        self.assertEqual(asked, [])

    def test_the_next_title_is_measured_ahead_only_while_the_strip_is_on(self):
        asked = []
        self.card.wave_loader.prepare = asked.append
        self.card.prepare_waveform(self.track)
        self.card.set_waveform_enabled(False)
        self.card.prepare_waveform(self.track)
        self.assertEqual(asked, [self.track])

    def test_a_title_measured_ahead_does_not_draw_over_the_running_one(self):
        self.card.wave_loader.request = lambda path: Outline([0.5, 1.0], [0.9, 1.0])
        self.card.set_waveform_track(self.track)
        self.card.wave_loader.prepare = lambda path: None
        self.card.prepare_waveform(self.track.with_name("next.mp3"))
        self.card._on_wave_ready(str(self.track.with_name("next.mp3")),
                                 Outline([1.0], [1.0]))
        self.assertEqual(self.card.wave.levels, [0.5, 1.0])

    def test_switching_it_on_loads_the_track_already_playing(self):
        self.card.set_waveform_enabled(False)
        self.card.set_waveform_track(self.track)
        self.card.wave_loader.request = lambda path: Outline([0.5, 1.0], [0.9, 1.0])
        self.card.set_waveform_enabled(True)
        self.assertEqual(self.card.wave.levels, [0.5, 1.0])

    def test_the_average_level_is_drawn_unless_the_peaks_are_chosen(self):
        self.card.wave_loader.request = lambda path: Outline([0.5, 1.0], [0.9, 1.0])
        self.card.set_waveform_track(self.track)
        self.assertEqual(self.card.wave.levels, [0.5, 1.0])
        self.card.wave.set_kind("peaks")     # the title keeps playing
        self.assertEqual(self.card.wave.levels, [0.9, 1.0])
        self.card.wave.set_kind("average")
        self.assertEqual(self.card.wave.levels, [0.5, 1.0])

    def test_an_unknown_choice_draws_the_average(self):
        self.card.wave.set_kind("weird")
        self.card.wave_loader.request = lambda path: Outline([0.5, 1.0], [0.9, 1.0])
        self.card.set_waveform_track(self.track)
        self.assertEqual(self.card.wave.levels, [0.5, 1.0])

    def test_late_peaks_land_only_on_their_own_track(self):
        self.card.wave_loader.request = lambda path: None
        self.card.set_waveform_track(self.track)
        self.card._on_wave_ready(str(self.track.with_name("other.mp3")),
                                 Outline([1.0], [1.0]))
        self.assertIsNone(self.card.wave.levels)
        self.card._on_wave_ready(str(self.track), Outline([0.3, 1.0], [1.0, 1.0]))
        self.assertEqual(self.card.wave.levels, [0.3, 1.0])

    def test_the_part_measured_so_far_is_drawn_on_its_own_track_only(self):
        self.card.wave_loader.request = lambda path: None
        self.card.set_waveform_track(self.track)
        self.card.wave_loader.part.emit(str(self.track.with_name("other.mp3")), both([1.0]), 5_000)
        self.assertIsNone(self.card.wave.levels)
        self.card.wave_loader.part.emit(str(self.track), both([1.0]), 5_000)
        self.assertEqual(self.card.wave.levels, [1.0])

    def test_a_failed_decode_leaves_the_hairline(self):
        self.card.wave_loader.request = lambda path: None
        self.card.set_waveform_track(self.track)
        self.card._on_wave_ready(str(self.track), None)
        self.assertIsNone(self.card.wave.levels)

    def test_the_highlights_and_the_cut_reach_the_strip(self):
        self.card.dur = 240_000
        self.card.set_limit(180_000)
        self.card.set_pd_marks([90.0, 150.0], 150.0)
        self.assertEqual(self.card.wave.span, 180_000)
        self.assertEqual(self.card.wave.marks, [90_000, 150_000])
        self.assertEqual(self.card.wave.armed, 150_000)

    def test_stopping_clears_the_strip(self):
        self.card.wave_loader.request = lambda path: Outline([1.0], [1.0])
        self.card.set_waveform_track(self.track)
        self.card.set_wave_overlay([(0.0, 2.0)], 170_000, 5_000, 9_000)
        self.assertEqual(self.card.wave.start_at, 5_000)
        self.assertEqual(self.card.wave.fade_in_end, 9_000)
        self.card.set_now("")
        self.assertIsNone(self.card.wave.levels)
        self.assertEqual(self.card.wave.silences, [])
        self.assertIsNone(self.card.wave.fade_at)
        self.assertEqual(self.card.wave.start_at, 0)
        self.assertIsNone(self.card.wave.fade_in_end)

    def test_the_strip_sits_above_the_seek_bar(self):
        self.assertLess(self.card.wave.geometry().top(),
                        self.card.slider.geometry().top())
        self.card.set_wide(True)
        self.assertLess(self.card.wave.geometry().top(),
                        self.card.slider.geometry().top())

    def test_the_strip_or_the_seek_bar_never_both(self):
        """The strip seeks on a click over the same stretch, so the seek bar
        under it says nothing new; without it the seek bar is the timeline."""
        self.card.set_waveform_enabled(True)
        self.assertFalse(self.card.slider.isVisible())
        self.assertTrue(self.card.wave.isVisible())
        self.card.set_waveform_enabled(False)
        self.assertTrue(self.card.slider.isVisible())
        self.assertFalse(self.card.wave.isVisible())
        self.assertFalse(hasattr(self.card, "set_seek_bar_hidden"))

    def test_scrubbing_the_strip_moves_the_seek_bar_and_seeks_on_release(self):
        self.card.slider.setRange(0, 200_000)
        self.card.wave.set_span(200_000, 200_000)
        sought = []
        self.card.player.setPosition = sought.append
        self.card.wave.scrubbed.emit(30_000)
        self.assertEqual(self.card.slider.value(), 30_000)
        from player.widgets.player_parts import fmt_ms
        self.assertEqual(self.card.elapsed.text(), fmt_ms(30_000))
        self.card._on_position(90_000)              # a playback tick mid-drag
        self.assertEqual(self.card.slider.value(), 30_000)
        self.card.wave.seekRequested.emit(0)
        self.assertEqual(sought, [0])
        self.card._on_position(1_000)
        self.assertEqual(self.card.slider.value(), 1_000)

    def test_a_lost_strip_grab_lets_the_seek_bar_follow_playback_again(self):
        self.card.slider.setRange(0, 200_000)
        wave = self.card.wave
        wave.resize(400, 34)
        wave.set_span(200_000, 200_000)
        wave.mousePressEvent(_mouse(QMouseEvent.Type.MouseButtonPress, 100,
                                    Qt.MouseButton.LeftButton))
        wave.mouseMoveEvent(_mouse(QMouseEvent.Type.MouseMove, 120,
                                   Qt.MouseButton.NoButton, buttons=False))
        self.card._on_position(90_000)
        self.assertEqual(self.card.slider.value(), 90_000)

    def test_a_title_change_mid_scrub_does_not_seek_the_new_title(self):
        self.card.slider.setRange(0, 200_000)
        wave = self.card.wave
        wave.resize(400, 34)
        wave.set_span(200_000, 200_000)
        sought = []
        self.card.player.setPosition = sought.append
        wave.mousePressEvent(_mouse(QMouseEvent.Type.MouseButtonPress, 100,
                                    Qt.MouseButton.LeftButton))
        self.card.set_waveform_track(self.track)    # the next title loads
        wave.mouseReleaseEvent(_mouse(QMouseEvent.Type.MouseButtonRelease, 300,
                                      Qt.MouseButton.LeftButton, buttons=False))
        self.assertEqual(sought, [])
        self.card._on_position(1_000)
        self.assertEqual(self.card.slider.value(), 1_000)

    def test_a_title_change_mid_drag_does_not_seek_the_new_title(self):
        self.card.slider.setRange(0, 200_000)
        sought = []
        self.card.player.setPosition = sought.append
        self.card.slider.sliderPressed.emit()
        self.card.slider.setValue(150_000)
        self.card.set_waveform_track(self.track)    # the next title loads
        self.card.slider.sliderReleased.emit()
        self.assertEqual(sought, [])

    def test_the_end_warning_turns_the_strip_red_with_the_seek_bar(self):
        from PySide6.QtMultimedia import QMediaPlayer
        playing = QMediaPlayer.PlaybackState.PlayingState
        self.card.player.playbackState = lambda: playing
        self.card._update_end_flash(5_000, 180_000)
        self.assertTrue(self.card.wave.ending)
        self.card._stop_end_flash()
        self.assertFalse(self.card.wave.ending)


class LoaderTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def test_peaks_come_back_through_the_signal_and_are_kept(self):
        from PySide6.QtCore import QEventLoop, QTimer

        from player.widgets import waveform
        loader = waveform.WaveformLoader(compute=lambda path, _part: [0.1, 1.0])
        got = []
        loop = QEventLoop()
        loader.ready.connect(lambda key, peaks: (got.append((key, peaks)), loop.quit()))
        QTimer.singleShot(5000, loop.quit)
        self.assertIsNone(loader.request(Path("C:/m/a.mp3")))
        loop.exec()
        self.assertEqual(got, [(str(Path("C:/m/a.mp3")), [0.1, 1.0])])
        self.assertEqual(loader.request(Path("C:/m/a.mp3")), [0.1, 1.0])


class _Store:
    """An AudioCache stand-in: get/put_waveform only."""

    def __init__(self, known=None):
        self.known = dict(known or {})
        self.put = []

    def get_waveform(self, path):
        return self.known.get(str(path))

    def put_waveform(self, path, peaks):
        self.put.append((str(path), peaks))


class GrowingLoaderTest(unittest.TestCase):
    """The strip grows while its title is decoded."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def test_the_parts_come_before_the_whole_and_are_not_kept(self):
        from PySide6.QtCore import QEventLoop, QTimer

        from player.widgets import waveform

        def compute(_path, part):
            part(both([1.0]), 10_000)
            part(both([1.0, 0.5]), 20_000)
            return both([1.0, 0.5, 0.2])
        store = _Store()
        loader = waveform.WaveformLoader(compute=compute, cache_of=lambda: store)
        got = []
        loop = QEventLoop()
        loader.part.connect(lambda key, outline, ms: got.append(
            (key, outline.average, ms, dict(loader.cache))))
        loader.ready.connect(lambda key, outline: (got.append((key, outline.average)),
                                                   loop.quit()))
        QTimer.singleShot(5000, loop.quit)
        loader.request(Path("a"))
        loop.exec()
        self.assertEqual(got, [("a", [1.0], 10_000, {}), ("a", [1.0, 0.5], 20_000, {}),
                               ("a", [1.0, 0.5, 0.2])])
        self.assertEqual(store.put, [("a", both([1.0, 0.5, 0.2]))])

    def test_a_part_has_the_slices_the_whole_title_would_give_it(self):
        """60 s of 200: about the same width per slice, and its length named."""
        from unittest import mock

        from player.widgets import waveform
        sr = waveform.DECODE_SR

        def decode(_path, _sr, on_part=None):
            on_part(np.ones(60 * sr, dtype=np.float32))
            return np.ones(200 * sr, dtype=np.float32)
        parts = []
        with mock.patch("shared.audio.audio_probes.decode_pcm_mono", decode):
            whole = waveform.compute_outline(Path("a"), lambda o, ms: parts.append((o, ms)))
        self.assertEqual(len(whole.average), waveform.BINS)
        [(outline, ms)] = parts
        self.assertEqual(ms, 60_000)
        self.assertEqual(len(outline.average), 200)


class StoredLoaderTest(unittest.TestCase):
    """Marcel: "cache it in databse, currently it feels liek a second till
    wave comes" — a title decoded in an earlier session draws at once."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def _decoded(self, loader, path):
        from PySide6.QtCore import QEventLoop, QTimer
        loop = QEventLoop()
        loader.ready.connect(lambda *_a: loop.quit())
        QTimer.singleShot(5000, loop.quit)
        self.assertIsNone(loader.request(path))
        loop.exec()

    def test_a_stored_outline_comes_back_without_decoding(self):
        from player.widgets import waveform
        song = Path("C:/m/a.mp3")
        store = _Store({str(song): [0.2, 1.0]})
        decoded = []
        loader = waveform.WaveformLoader(
            compute=lambda p, _part: decoded.append(p) or [0.9], cache_of=lambda: store)
        self._decoded(loader, song)
        self.assertEqual(loader.request(song), [0.2, 1.0])
        self.assertEqual(decoded, [])

    def test_a_fresh_decode_is_stored(self):
        from player.widgets import waveform
        store = _Store()
        loader = waveform.WaveformLoader(compute=lambda p, _part: [0.1, 1.0],
                                         cache_of=lambda: store)
        self._decoded(loader, Path("C:/m/b.mp3"))
        self.assertEqual(store.put, [(str(Path("C:/m/b.mp3")), [0.1, 1.0])])

    def test_a_failed_decode_is_not_stored(self):
        # No ffmpeg today is no reason never to try again.
        from player.widgets import waveform
        store = _Store()
        loader = waveform.WaveformLoader(compute=lambda p, _part: None, cache_of=lambda: store)
        self._decoded(loader, Path("C:/m/c.mp3"))
        self.assertEqual(store.put, [])

    def test_a_failed_decode_is_tried_again_when_the_title_comes_back(self):
        """Review 2026-11-29: the [] went into the session cache, so a file
        busy on a stick drew a flat line until 64 other titles pushed it out."""
        from player.widgets import waveform
        results = [None, [0.4, 1.0]]
        loader = waveform.WaveformLoader(compute=lambda p, _part: results.pop(0))
        song = Path("C:/m/e.mp3")
        self._decoded(loader, song)
        self._decoded(loader, song)
        self.assertEqual(loader.request(song), [0.4, 1.0])

    def test_no_library_loaded_yet_still_decodes(self):
        from player.widgets import waveform
        loader = waveform.WaveformLoader(compute=lambda p, _part: [1.0], cache_of=lambda: None)
        self._decoded(loader, Path("C:/m/d.mp3"))
        self.assertEqual(loader.request(Path("C:/m/d.mp3")), [1.0])


class LoaderThreadTest(unittest.TestCase):
    """Skipping through a list asks for one outline per title: one decode at
    a time, the newest title first, and the database never on the GUI thread."""

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def _wait_for(self, loader, count):
        from PySide6.QtCore import QEventLoop, QTimer
        got = []
        loop = QEventLoop()

        def landed(key, _peaks):
            got.append(key)
            if len(got) == count:
                loop.quit()
        loader.ready.connect(landed)
        QTimer.singleShot(5000, loop.quit)
        return got, loop

    def test_a_burst_of_titles_decodes_one_at_a_time(self):
        import threading

        from player.widgets import waveform
        gate = threading.Event()
        decoder = threading.Lock()
        overlaps = []

        def compute(path, _part):
            if not decoder.acquire(blocking=False):
                overlaps.append(path)
                return [1.0]
            gate.wait(5)
            decoder.release()
            return [1.0]
        loader = waveform.WaveformLoader(compute=compute)
        got, loop = self._wait_for(loader, 20)
        for i in range(20):
            loader.request(Path(f"C:/m/{i}.mp3"))
        gate.set()
        loop.exec()
        self.assertEqual(len(got), 20)
        self.assertEqual(overlaps, [])

    def test_the_newest_title_is_decoded_next(self):
        import threading

        from player.widgets import waveform
        gate, started = threading.Event(), threading.Event()

        def compute(_path, _part):
            started.set()
            gate.wait(5)
            return [1.0]
        loader = waveform.WaveformLoader(compute=compute)
        got, loop = self._wait_for(loader, 3)
        loader.request(Path("a"))
        self.assertTrue(started.wait(5))
        loader.request(Path("b"))
        loader.request(Path("c"))
        gate.set()
        loop.exec()
        self.assertEqual(got, ["a", "c", "b"])

    def _order_of(self, count, *steps):
        """The order the titles land in, when `steps` run on the loader while
        the title "busy" holds its one thread."""
        import threading

        from player.widgets import waveform
        gate, started = threading.Event(), threading.Event()

        def compute(_path, _part):
            started.set()
            gate.wait(5)
            return [1.0]
        loader = waveform.WaveformLoader(compute=compute)
        got, loop = self._wait_for(loader, count + 1)
        loader.request(Path("busy"))
        self.assertTrue(started.wait(5))
        for step in steps:
            step(loader)
        gate.set()
        loop.exec()
        return got[1:]

    def test_the_title_measured_ahead_waits_for_the_requested_ones(self):
        self.assertEqual(self._order_of(
            2, lambda ld: ld.request(Path("running")),
            lambda ld: ld.prepare(Path("next"))), ["running", "next"])

    def test_a_title_measured_ahead_goes_first_once_it_is_requested(self):
        """Skipped on before its turn came: it is the running title now."""
        self.assertEqual(self._order_of(
            2, lambda ld: ld.request(Path("passed")),
            lambda ld: ld.prepare(Path("next")),
            lambda ld: ld.request(Path("next"))), ["next", "passed"])

    def test_the_newest_title_measured_ahead_goes_before_the_older_ones(self):
        """After a few jumps only the last one's follower comes next."""
        self.assertEqual(self._order_of(
            2, lambda ld: ld.prepare(Path("follower of a passed title")),
            lambda ld: ld.prepare(Path("next"))),
            ["next", "follower of a passed title"])

    def test_a_stored_title_does_not_wait_for_a_running_decode(self):
        import threading

        from player.widgets import waveform
        for ask in (waveform.WaveformLoader.request, waveform.WaveformLoader.prepare):
            with self.subTest(ask=ask.__name__):
                gate, started = threading.Event(), threading.Event()

                def compute(_path, _part, gate=gate, started=started):
                    started.set()
                    gate.wait(10)
                    return [1.0]
                loader = waveform.WaveformLoader(
                    compute=compute, cache_of=lambda: _Store({"stored": [0.5, 1.0]}))
                got, loop = self._wait_for(loader, 1)
                loader.request(Path("decoding"))
                self.assertTrue(started.wait(5))
                ask(loader, Path("stored"))
                loop.exec()
                before_the_decode = list(got)
                self._let_land(loader, gate)
                self.assertEqual(before_the_decode, ["stored"])

    def _let_land(self, loader, gate):
        """Open `gate` and wait until nothing is on its way: a thread that
        outlives its test would destroy the loader from there."""
        _got, loop = self._wait_for(loader, len(loader.pending))
        gate.set()
        loop.exec()
        self.assertEqual(loader.pending, set())

    def _slow_lookups(self, *slow):
        """A loader whose database answers for the titles `slow` only once the
        gate is open, the gate, and the titles in the order they were looked up."""
        import threading

        from player.widgets import waveform
        gate, asked = threading.Event(), []

        class Store(_Store):
            def get_waveform(self, path):
                asked.append(str(path))
                if str(path) in slow:
                    gate.wait(10)
                return super().get_waveform(path)
        store = Store()
        self.addCleanup(gate.set)
        return waveform.WaveformLoader(compute=lambda p, _part: [1.0],
                                       cache_of=lambda: store), gate, asked

    def test_a_slow_lookup_of_the_next_title_does_not_hold_the_running_one(self):
        """Its drive sleeps, or a scan holds the database."""
        loader, gate, _asked = self._slow_lookups("next")
        got, loop = self._wait_for(loader, 1)
        loader.request(Path("running"))
        loader.prepare(Path("next"))
        loop.exec()
        before_the_answer = list(got)
        self._let_land(loader, gate)
        self.assertEqual(before_the_answer, ["running"])

    def test_the_newest_title_is_looked_up_next(self):
        loader, gate, asked = self._slow_lookups("a")
        loader.request(Path("a"))
        loader.prepare(Path("next"))
        loader.request(Path("b"))
        loader.request(Path("c"))
        self._let_land(loader, gate)
        self.assertEqual(asked, ["a", "c", "b", "next"])

    def test_the_decodes_keep_their_order_when_the_lookups_are_slow(self):
        """All three are asked for before the first lookup answers."""
        import threading

        from player.widgets import waveform
        gate = threading.Event()

        class Store(_Store):
            def get_waveform(self, path):
                gate.wait(5)
                return super().get_waveform(path)
        store = Store()
        loader = waveform.WaveformLoader(compute=lambda p, _part: [1.0],
                                         cache_of=lambda: store)
        got, loop = self._wait_for(loader, 3)
        loader.request(Path("passed"))
        loader.prepare(Path("next"))
        loader.request(Path("running"))
        gate.set()
        loop.exec()
        self.assertEqual(got, ["running", "passed", "next"])

    def test_a_title_measured_ahead_is_there_at_once(self):
        from player.widgets import waveform
        loader = waveform.WaveformLoader(compute=lambda p, _part: [0.5, 1.0])
        got, loop = self._wait_for(loader, 1)
        loader.prepare(Path("next"))
        loop.exec()
        self.assertEqual(got, ["next"])
        self.assertEqual(loader.request(Path("next")), [0.5, 1.0])

    def test_a_known_title_is_not_measured_ahead_again(self):
        from player.widgets import waveform
        loader = waveform.WaveformLoader(compute=lambda p, _part: [1.0])
        loader.store("next", [1.0])
        loader.prepare(Path("next"))
        self.assertEqual(loader.pending, set())

    def test_the_database_is_read_and_written_off_the_gui_thread(self):
        import threading

        from player.widgets import waveform
        threads = []

        class Store(_Store):
            def get_waveform(self, path):
                threads.append(threading.current_thread())
                return super().get_waveform(path)

            def put_waveform(self, path, peaks):
                threads.append(threading.current_thread())
                super().put_waveform(path, peaks)
        store = Store()
        loader = waveform.WaveformLoader(compute=lambda p, _part: [0.5, 1.0],
                                         cache_of=lambda: store)
        got, loop = self._wait_for(loader, 1)
        loader.request(Path("C:/m/e.mp3"))
        loop.exec()
        self.assertEqual(len(threads), 2)
        self.assertNotIn(threading.main_thread(), threads)


class PanelToggleTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def panel(self, **settings):
        from player.widgets.play_mode_panel import PlayModePanel
        p = PlayModePanel(settings)
        self.addCleanup(reap_widget, p)
        return p

    def test_there_is_no_seek_bar_option_any_more(self):
        """Marcel: "we have either the waveform or the seekbar never both" -
        a saved choice to keep both does not bring the option back."""
        p = self.panel(show_waveform=True, replace_seek_bar=False)
        for name in ("hide_seek_check", "waveform_sub_box", "hide_seek_bar",
                     "seekBarHiddenToggled"):
            self.assertFalse(hasattr(p, name), name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
