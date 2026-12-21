"""Background pads on the cart wall (moved out of test_cartwall_voices.py)."""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_background_pad_"))

from planner.playing import cartwall as pc
from tests.player.test_cartwall_voices import _pad, _VoiceCase


class BackgroundPadTest(_VoiceCase):
    """🎶 A background pad dips under the running title instead of pulling the
    title down — the reverse of the 🔈 duck."""

    def _drain_background(self, steps=200):
        levels = []
        for _ in range(steps):
            if not self.v.bg_ramp.isActive():
                return levels
            self.v._step_background()
            levels.append(self._voice((0, 0, 0)).out.volume())
        self.fail("the background ramp never settled")

    def test_it_dips_while_the_music_plays(self):
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True, volume=0.5))
        self.v.set_music_playing(True)
        levels = self._drain_background()
        self.assertGreater(len(levels), 2, "a dip is a ramp, never a jump")
        self.assertTrue(all(b <= a for a, b in zip(levels, levels[1:], strict=False)))
        # All the way down: under a title the bed is silent, not quieter.
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.0)

    def test_an_ordinary_pad_is_left_alone(self):
        self.v.fire((0, 0, 0), _pad("tusch.mp3", volume=0.5))
        self.v.set_music_playing(True)
        self._drain_background()
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.5)

    def test_a_looping_pad_outlives_every_main_player_action(self):
        """⏯ pause, ▶ start, ⏹ stop and the hold running out are the deck's
        doing; an endless pad is stopped by the operator or by nothing."""
        self.v.fire((0, 0, 0), _pad("loop.mp3", volume=0.5, loop=True))
        for playing in (True, False, True, False):
            self.v.set_music_playing(playing)
        self.v._lift_background()
        self._drain_background()
        voice = self._voice((0, 0, 0))
        self.assertTrue(voice.busy)
        self.assertFalse(voice.held)
        self.assertAlmostEqual(voice.out.volume(), 0.5)
        self.assertEqual(self.v.playing_keys(), [(0, 0, 0)])

    def test_fired_under_a_running_title_it_starts_low(self):
        self.v.set_music_playing(True)
        while self.v.bg_ramp.isActive():
            self.v._step_background()
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.0)

    def test_a_tap_during_a_pause_brings_the_bed_up(self):
        """Marcel: 'the pad is not giving sound when the main player is stopped
        and i tap the cartwall pad, it is tagged as background'. A pause keeps
        the beds down (a title is waiting), but a pad the operator taps is
        wanted: it sounds."""
        self.v.set_music_playing(True, paused=True)
        while self.v.bg_ramp.isActive():
            self.v._step_background()
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True, volume=0.5))
        self._rise_levels()
        self._drain_background()
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.5)

    def test_a_pad_the_queue_starts_during_a_pause_stays_down(self):
        self.v.set_music_playing(True, paused=True)
        while self.v.bg_ramp.isActive():
            self.v._step_background()
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True), tapped=False)
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.0)

    def test_a_tap_under_a_playing_title_still_starts_low(self):
        self.v.set_music_playing(True)
        while self.v.bg_ramp.isActive():
            self.v._step_background()
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.0)

    def test_it_comes_back_only_after_a_hold(self):
        """The deck stops for a moment at every title switch; the bed must not
        swell up in that gap."""
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self._rise_levels()                     # the fire fade-in lands first
        self.v.set_music_playing(True)
        self._drain_background()
        self.v.set_music_playing(False)
        self.assertTrue(self.v.bg_hold.isActive())
        self.assertFalse(self.v.bg_ramp.isActive(), "nothing moves during the hold")
        self.v.set_music_playing(True)          # the next title is already on
        self.assertFalse(self.v.bg_hold.isActive())
        self.v.set_music_playing(False)
        self.v._lift_background()               # the hold ran out
        levels = self._drain_background()
        self.assertTrue(all(b >= a for a, b in zip(levels, levels[1:], strict=False)))
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 1.0)

    def test_it_fades_in_soon_after_the_music_stops(self):
        """'lags the restart after a music finished playing. i want a fadein
        after music stop playing': a short hold, then a fade of seconds."""
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_music_playing(True)
        self._drain_background()
        self.v.set_music_playing(False)
        self.assertLessEqual(self.v.bg_hold.interval(), 400)
        self.v._lift_background()
        fade_ms = len(self._drain_background()) * self.v.bg_ramp.interval()
        self.assertGreaterEqual(fade_ms, 1500)

    def test_coming_back_is_slower_than_going_down(self):
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_music_playing(True)
        down = len(self._drain_background())
        self.v.set_music_playing(False)
        self.v._lift_background()
        up = len(self._drain_background())
        self.assertGreater(up, down)

    def test_every_dip_and_rise_is_logged_once_with_its_reason(self):
        """Marcel 2026-12-04: the bed sometimes stays silent while its pad
        runs on. The log says why it went down and when it came back, once
        per change, not per call or per ramp step."""
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        with self.assertLogs("dancesport.gui.cartwall", "INFO") as logs:
            self.v.set_music_playing(True, reason="Paso Doble next")
            self.v.set_music_playing(True, reason="Paso Doble next")
            self._drain_background()
            self.v.set_music_playing(False, reason="music stopped")
            self.v._lift_background()
            self._drain_background()
        lines = [line.split("\n") for line in logs.output]
        heads = [line[0].split(":", 2)[-1] for line in lines]
        self.assertEqual(heads, ["🎶⬇ Background pads go down",
                                 "🎶 Background pads arrived",
                                 f"🎶⏳ Background pads come back in {self.v.bg_hold.interval()} ms",
                                 "🎶⬆ Background pads come back (held ones resumed: 0)",
                                 "🎶 Background pads arrived"])
        self.assertIn("reason: Paso Doble next", lines[0])
        self.assertIn("level: 0% (aim 0%)", lines[1])
        self.assertIn("reason: music stopped", lines[2])
        self.assertIn("level: 100% (aim 100%)", lines[4])

    def _fade_back_in_ms(self):
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self._rise_levels()                     # the fire fade-in lands first
        self.v.set_music_playing(True)
        self._drain_background()
        self.v.set_music_playing(False)
        self.v._lift_background()
        return len(self._drain_background(400)) * self.v.bg_ramp.interval()

    def test_the_fade_back_in_follows_the_setting(self):
        """'make the fade-in for cartwall also configurable … use current std
        value as default': 2 s until ⚙ Settings says otherwise."""
        # Within a tick: the float steps may need one more to land.
        self.assertAlmostEqual(self._fade_back_in_ms(), pc.DEFAULT_BG_FADE_IN_MS,
                               delta=self.v.bg_ramp.interval())

    def test_a_longer_fade_back_in_takes_longer(self):
        self.v.set_background_fade_in(5000)
        self.assertAlmostEqual(self._fade_back_in_ms(), 5000,
                               delta=self.v.bg_ramp.interval())

    def test_no_fade_back_in_brings_it_back_at_once(self):
        self.v.set_background_fade_in(0)
        self.assertEqual(self._fade_back_in_ms(), self.v.bg_ramp.interval(),
                         "one tick, no division by zero")
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 1.0)

    def _dip_ms(self):
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_music_playing(True)
        return len(self._drain_background(400)) * self.v.bg_ramp.interval()

    def test_the_dip_is_0_5_s_by_default(self):
        """'set to 0.2 instead of 0.18', then 'for fading out over use
        0.5s' while the fired fade-in keeps its 0.2 s."""
        self.assertEqual(pc.DEFAULT_BG_FADE_OUT_MS, 500)

    def test_the_dip_follows_the_setting(self):
        """'make also both fade in and fade out configurable': the dip keeps
        its standard 0.5 s until ⚙ Settings says otherwise."""
        self.assertAlmostEqual(self._dip_ms(), pc.DEFAULT_BG_FADE_OUT_MS,
                               delta=self.v.bg_ramp.interval())

    def test_a_longer_dip_takes_longer(self):
        self.v.set_background_fade_out(3000)
        self.assertAlmostEqual(self._dip_ms(), 3000,
                               delta=self.v.bg_ramp.interval())
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.0)

    def test_no_dip_cuts_it_at_once(self):
        self.v.set_background_fade_out(0)
        self.assertEqual(self._dip_ms(), self.v.bg_ramp.interval())
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.0)

    def test_the_wait_before_it_comes_back_follows_the_setting(self):
        """'i want everything changeable nothing fixed': the 0.3 s wait too."""
        self.assertEqual(self.v.bg_hold.interval(), pc.DEFAULT_BG_HOLD_MS)
        self.v.set_background_hold(1200)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_music_playing(True)
        self._drain_background()
        self.v.set_music_playing(False)
        self.assertTrue(self.v.bg_hold.isActive())
        self.assertEqual(self.v.bg_hold.interval(), 1200)

    def _rise_levels(self, key=(0, 0, 0), steps=400):
        levels = []
        for _ in range(steps):
            if not self.v.ramp.isActive():
                return levels
            self.v._step_fades()
            levels.append(self._voice(key).out.volume())
        self.fail("the fade-in never finished")

    def test_by_default_a_fired_bed_fades_in_over_0_2_s(self):
        """'fade in and fade out should be per default both 0.2'."""
        self.assertEqual(pc.DEFAULT_BG_FIRE_FADE_MS, 200)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True, volume=0.5))
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.0)
        levels = self._rise_levels()
        self.assertAlmostEqual(len(levels) * self.v.ramp.interval(), 200,
                               delta=self.v.ramp.interval())
        self.assertAlmostEqual(levels[-1], 0.5)

    def test_no_fire_fade_in_starts_it_at_full_volume(self):
        self.v.set_background_fire_fade(0)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True, volume=0.5))
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.5)
        self.assertFalse(self.v.ramp.isActive())

    def test_a_fired_bed_fades_in_over_the_setting(self):
        """'add a fade in': fired, a 🎶 pad comes up from silence."""
        self.v.set_background_fire_fade(1000)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True, volume=0.5))
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.0)
        levels = self._rise_levels()
        self.assertAlmostEqual(len(levels) * self.v.ramp.interval(), 1000,
                               delta=self.v.ramp.interval())
        self.assertTrue(all(b >= a for a, b in zip(levels, levels[1:], strict=False)))
        self.assertAlmostEqual(levels[-1], 0.5)

    def test_an_ordinary_pad_ignores_the_fade_in(self):
        self.v.set_background_fire_fade(1000)
        self.v.fire((0, 0, 0), _pad("tusch.mp3", volume=0.5))
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.5)

    def test_tapped_while_fading_in_it_fades_out_from_where_it_got(self):
        self.v.set_background_fire_fade(2000)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        for _ in range(20):
            self.v._step_fades()
        reached = self._voice((0, 0, 0)).out.volume()
        self.assertLess(reached, 1.0)
        self.v.stop((0, 0, 0))
        self.v._step_fades()
        self.assertLess(self._voice((0, 0, 0)).out.volume(), reached,
                        "it never swells up on its way out")
        self._drain_fades()
        self.assertEqual(self.v.playing_keys(), [])
        self.assertAlmostEqual(self._pool()[0].rise, 1.0, msg="reset for the next pad")

    def test_it_never_pulls_the_music_down(self):
        seen = []
        self.v.duckChanged.connect(seen.append)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True, duck=True))
        self.assertEqual(seen, [])

    def test_mute_still_wins(self):
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_muted(True)
        self.v.set_music_playing(True)
        self._drain_background()
        self.assertEqual(self._voice((0, 0, 0)).out.volume(), 0.0)

    def test_by_default_it_keeps_running_under_the_title(self):
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_music_playing(True)
        self._drain_fades()
        self.assertEqual(self.v.playing_keys(), [(0, 0, 0)])

    def test_set_to_pause_a_starting_title_holds_it_once_silent(self):
        """'the pad option stop is wrong it should be pause, it should continue
        playing when music in main player stops'."""
        stopped = []
        self.v.padStopped.connect(stopped.append)
        self.v.set_background_pauses(True)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.fire((0, 0, 1), _pad("tusch.mp3"))
        self.v.set_music_playing(True)
        self._drain_background()
        self.assertEqual(self._voice((0, 0, 0)).player.state, "paused")
        self.assertEqual(self._voice((0, 0, 1)).player.state, "playing",
                         "only background pads pause, a one-shot plays on")
        self.assertEqual(stopped, [])
        self.assertIn((0, 0, 0), self.v.playing_keys(), "it keeps its voice")

    def test_set_to_pause_it_carries_on_from_where_it_was(self):
        self.v.set_background_pauses(True)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self._rise_levels()                     # the fire fade-in lands first
        voice = self._voice((0, 0, 0))
        voice.player._pos = 4200                # 4.2 s into the bed
        self.v.set_music_playing(True)
        self._drain_background()
        self.v.set_music_playing(False)
        self.v._lift_background()               # the hold ran out
        self.assertEqual(voice.player.state, "playing")
        self.assertEqual(voice.player.position(), 4200)
        levels = self._drain_background()
        self.assertTrue(all(b >= a for a, b in zip(levels, levels[1:], strict=False)),
                        "it fades back in, it does not jump")
        self.assertAlmostEqual(voice.out.volume(), 1.0)

    def test_set_to_pause_a_bed_fired_under_a_title_waits(self):
        self.v.set_background_pauses(True)
        self.v.set_music_playing(True)
        while self.v.bg_ramp.isActive():       # no pad yet for _drain_background
            self.v._step_background()
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        voice = self._voice((0, 0, 0))
        self.assertEqual(voice.player.state, "paused")
        self.v.set_music_playing(False)
        self.v._lift_background()
        self.assertEqual(voice.player.state, "playing")

    def test_a_bed_held_mid_dip_lets_the_fade_timer_rest(self):
        """Review F4: a held voice with its loop dip running kept the 25 ms
        fade timer alive for the whole hold, doing nothing."""
        self.v.set_loop_mode("fade")
        self.v.set_background_pauses(True)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True, loop=True, duck=False))
        self._rise_levels()
        voice = self._voice((0, 0, 0))
        voice.player.setPosition(voice.player.duration() - 900)
        self.v._emit_tick()
        self.assertGreater(voice.dip_step, 0, "the loop dip runs")
        self.v.set_music_playing(True)
        self._drain_background()
        self.assertTrue(voice.held)
        self.v._step_fades()
        self.assertFalse(self.v.ramp.isActive(), "nothing moves while held")
        dip = voice.dip
        self.v.set_music_playing(False)
        self.v._lift_background()
        self.assertTrue(self.v.ramp.isActive(), "the dip carries on")
        self.v._step_fades()
        self.assertLess(voice.dip, dip)

    def test_a_title_starting_again_in_the_hold_keeps_it_paused(self):
        self.v.set_background_pauses(True)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_music_playing(True)
        self._drain_background()
        self.v.set_music_playing(False)         # the gap between two titles
        self.v.set_music_playing(True)
        self.assertFalse(self.v.bg_hold.isActive())
        self.assertEqual(self._voice((0, 0, 0)).player.state, "paused")

    def test_the_spoken_call_pulls_the_bed_down(self):
        """The ⏸ pause music the 🎶 pads now are takes the duck the filler
        took: the announcer speaks over it, not against it."""
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.fire((0, 0, 1), _pad("tusch.mp3"))
        self._rise_levels()
        self.v.set_bed_duck(0.3)
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 0.3)
        self.assertAlmostEqual(self._voice((0, 0, 1)).out.volume(), 1.0,
                               msg="a one-shot pad is no bed")
        self.v.set_bed_duck(1.0)
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(), 1.0)

    def test_the_window_hands_the_music_duck_to_the_bed(self):
        from types import SimpleNamespace

        from player.audio.mix import ANNOUNCE_DUCK, OutputMix
        from player.window.main_audio import AudioLevelMixin
        desk = SimpleNamespace(player=None, audio_out=None,
                               cart_voices=self.v, _mix=OutputMix(),
                               _cue_player=lambda: None)
        desk.win = desk
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self._rise_levels()
        desk._mix.duck = ANNOUNCE_DUCK      # the ramp under the call landed
        AudioLevelMixin._apply_volume(desk)
        self.assertAlmostEqual(self._voice((0, 0, 0)).out.volume(),
                               ANNOUNCE_DUCK)

    def test_holding_and_lifting_tell_the_wall(self):
        """Marcel: "when a pad is pause while main player runs can you show a
        pasue mark in it?" — the wall hears when a bed holds and goes on."""
        seen = []
        self.v.padHeld.connect(lambda key, on: seen.append((key, on)))
        self.v.set_background_pauses(True)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_music_playing(True)
        self._drain_background()
        self.assertEqual(seen, [((0, 0, 0), True)])
        self.v.set_music_playing(False)
        self.v._lift_background()
        self.assertEqual(seen, [((0, 0, 0), True), ((0, 0, 0), False)])

    def test_the_hold_running_out_names_the_beds_that_come_back(self):
        """Marcel 2026-12-06: the wall turned to the 🎶 pad only on the first
        pause; later the bed came back by itself on a page not shown. Held
        or only dipped, each one coming back is named."""
        for pauses in (True, False):
            with self.subTest(pauses=pauses):
                seen = []
                self.v.bedsBack.connect(seen.append)
                self.v.set_background_pauses(pauses)
                self.v.fire((0, 0, 0), _pad("bed.mp3", background=True), tapped=False)
                self.v.set_music_playing(True)
                self._drain_background()
                self.v.set_music_playing(False)
                self.v.bg_hold.timeout.emit()
                self.assertEqual(seen, [[(0, 0, 0)]])
                self.v.bedsBack.disconnect()
                self.v.stop_all()
                self._drain_fades()

    def test_a_held_bed_that_stops_is_no_longer_held(self):
        seen = []
        self.v.padHeld.connect(lambda key, on: seen.append((key, on)))
        self.v.set_background_pauses(True)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_music_playing(True)
        self._drain_background()
        self.v.stop_all()
        self._drain_fades()
        self.assertEqual(seen[-1], ((0, 0, 0), False))

    def test_a_paused_bed_can_still_be_stopped(self):
        stopped = []
        self.v.padStopped.connect(stopped.append)
        self.v.set_background_pauses(True)
        self.v.fire((0, 0, 0), _pad("bed.mp3", background=True))
        self.v.set_music_playing(True)
        self._drain_background()
        self.v.stop_all()
        self._drain_fades()
        self.assertEqual(stopped, [(0, 0, 0)])
        self.assertEqual(self.v.playing_keys(), [])

    def test_the_setting_reads_pause_only_when_it_says_so(self):
        self.assertFalse(pc.background_pauses({}))
        self.assertFalse(pc.background_pauses({"cart_bg_mode": "mute"}))
        self.assertFalse(pc.background_pauses({"cart_bg_mode": 7}))
        self.assertTrue(pc.background_pauses({"cart_bg_mode": "pause"}))
        # What the old option saved: it was meant as pause all along.
        self.assertTrue(pc.background_pauses({"cart_bg_mode": "stop"}))

    def test_the_fade_back_in_setting_is_bounded(self):
        self.assertEqual(pc.background_fade_in_ms({}), pc.DEFAULT_BG_FADE_IN_MS)
        self.assertEqual(pc.background_fade_in_ms({"cart_bg_fade_in_ms": 3500}), 3500)
        self.assertEqual(pc.background_fade_in_ms({"cart_bg_fade_in_ms": 0}), 0)
        self.assertEqual(pc.background_fade_in_ms({"cart_bg_fade_in_ms": -5}), 0)
        self.assertEqual(pc.background_fade_in_ms({"cart_bg_fade_in_ms": 99_000}),
                         pc.MAX_FADE_MS)
        self.assertEqual(pc.background_fade_in_ms({"cart_bg_fade_in_ms": "x"}),
                         pc.DEFAULT_BG_FADE_IN_MS)

    def test_the_dip_setting_is_bounded(self):
        self.assertEqual(pc.background_fade_out_ms({}), pc.DEFAULT_BG_FADE_OUT_MS)
        self.assertEqual(pc.background_fade_out_ms({"cart_bg_fade_out_ms": 900}), 900)
        self.assertEqual(pc.background_fade_out_ms({"cart_bg_fade_out_ms": -1}), 0)
        self.assertEqual(pc.background_fade_out_ms({"cart_bg_fade_out_ms": 99_000}),
                         pc.MAX_FADE_MS)
        self.assertEqual(pc.background_fade_out_ms({"cart_bg_fade_out_ms": None}),
                         pc.DEFAULT_BG_FADE_OUT_MS)

    def test_the_fire_fade_in_setting_is_bounded(self):
        self.assertEqual(pc.background_fire_fade_ms({}), pc.DEFAULT_BG_FIRE_FADE_MS)
        self.assertEqual(pc.background_fire_fade_ms({"cart_bg_fire_fade_ms": 0}), 0)
        self.assertEqual(pc.background_fire_fade_ms({"cart_bg_fire_fade_ms": 1500}), 1500)
        self.assertEqual(pc.background_fire_fade_ms({"cart_bg_fire_fade_ms": 99_000}),
                         pc.MAX_FADE_MS)
        self.assertEqual(pc.background_fire_fade_ms({"cart_bg_fire_fade_ms": "x"}),
                         pc.DEFAULT_BG_FIRE_FADE_MS)

    def test_the_wait_setting_is_bounded(self):
        self.assertEqual(pc.background_hold_ms({}), pc.DEFAULT_BG_HOLD_MS)
        self.assertEqual(pc.background_hold_ms({"cart_bg_hold_ms": 0}), 0)
        self.assertEqual(pc.background_hold_ms({"cart_bg_hold_ms": 99_000}),
                         pc.MAX_FADE_MS)


if __name__ == '__main__':
    unittest.main()
