#!/usr/bin/env python3
"""Tests for WHEN the next dance is called into the pause.

Run:  py -m unittest tests.player.audio.test_announce_timing -v

The announcement used to start a fixed 5 s before the pause ended, but it is
assembled from clips whose total varies — "Nächster Tanz: West Coast Swing,
Heat 5" runs over six seconds and the music came in on the last word. So the
lead is measured from the clips that will actually play, and the advance is
held back while the voice is still going, with a beat of quiet after it.
"""

import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from gui.decks.running_order import Row, RunningOrder
from planner import i18n, terms
from player.audio import announce
from player.audio.announce import announce_secs, clip_secs
from player.audio.between_dances import BetweenDances
from player.window import main_pause
from player.window.main_pause import (
    ANNOUNCE_LEAD,
    ANNOUNCE_TAIL,
    PauseMusicMixin,
    PauseMusicWindowMixin,
)


def _measure(path: Path, start_ms: int, end_ms: int):
    """Pretend the ffmpeg trim probe measured this clip."""
    announce.BOUNDS[str(path)] = (start_ms, end_ms)


class _PauseHost(PauseMusicMixin, PauseMusicWindowMixin):
    """Both halves of the pause on one fake: the desk is its own window."""

    win = property(lambda self: self)


class _ClipRoot(unittest.TestCase):
    """A recorded voice made of files whose length the test decides."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="dp_lead_"))
        for gender in ("female", "male"):
            folder = self.root / "german" / gender
            folder.mkdir(parents=True)
            for name in ("next_dance", "LW", "WCS", "heat", "1", "5"):
                (folder / f"{name}.mp3").write_bytes(b"")
        self.real_dir = announce.CLIP_DIR
        announce.CLIP_DIR = self.root
        self.addCleanup(setattr, announce, "CLIP_DIR", self.real_dir)
        self.real_bounds = dict(announce.BOUNDS)
        self.addCleanup(self._restore_bounds)
        # The clips are German; an English screen would ask for English ones.
        real_lang, real_terms = i18n.active_language(), terms.english_terms
        self.addCleanup(i18n.set_active, real_lang)
        self.addCleanup(setattr, terms, "english_terms", real_terms)
        self.addCleanup(setattr, terms, "german_kept", terms.german_kept)
        i18n.set_active("de")
        terms.apply_settings({})

    def _restore_bounds(self):
        announce.BOUNDS.clear()
        announce.BOUNDS.update(self.real_bounds)

    def clip(self, gender, name):
        return self.root / "german" / gender / f"{name}.mp3"


class ClipSecsTest(_ClipRoot):
    """How long the queued fragments take to speak."""

    def test_the_measured_words_and_the_breaths_between_them(self):
        # Two clips of 1.0 s each, plus the one gap between them.
        for name in ("next_dance", "LW"):
            _measure(self.clip("female", name), 200, 1200)
        self.assertAlmostEqual(
            clip_secs([self.clip("female", "next_dance"),
                       self.clip("female", "LW")]),
            2.0 + announce.CLIP_GAP_MS / 1000.0)

    def test_only_the_spoken_span_counts_not_the_studio_silence(self):
        # The clip is 2 s long on disk but the word is the middle second —
        # playback seeks past the head and cuts at the tail.
        _measure(self.clip("female", "LW"), 500, 1500)
        self.assertAlmostEqual(clip_secs([self.clip("female", "LW")]), 1.0)

    def test_a_single_fragment_has_no_gap_to_pay_for(self):
        _measure(self.clip("female", "LW"), 0, 1000)
        self.assertAlmostEqual(clip_secs([self.clip("female", "LW")]), 1.0)

    def test_a_clip_nobody_measured_counts_as_the_longest_one_recorded(self):
        """The first announcement of a session plays its clips whole, and on a
        machine without ffmpeg every one of them does. Guessing short would put
        the music back over the voice — the very thing the lead is for."""
        self.assertAlmostEqual(clip_secs([self.clip("female", "LW")]),
                               announce.CLIP_ASSUMED_MS / 1000.0)

    def test_nothing_queued_takes_no_time(self):
        self.assertEqual(clip_secs([]), 0.0)


class AnnounceSecsTest(_ClipRoot):
    """The length of the whole announcement, as far as it can be known."""

    def test_the_heat_makes_the_announcement_longer(self):
        for name in ("next_dance", "WCS", "heat", "5"):
            _measure(self.clip("female", name), 0, 1000)
            _measure(self.clip("male", name), 0, 1000)
        plain = announce_secs("WCS", root=self.root)
        with_heat = announce_secs("WCS", heat=5, root=self.root)
        self.assertAlmostEqual(with_heat - plain,
                               2.0 + 2 * announce.CLIP_GAP_MS / 1000.0)

    def test_the_longer_voice_decides(self):
        """A mixed evening only picks the voice when it speaks, so the lead has
        to cover either of them."""
        for name in ("next_dance", "LW"):
            _measure(self.clip("female", name), 0, 800)
            _measure(self.clip("male", name), 0, 1400)
        self.assertAlmostEqual(announce_secs("LW", root=self.root),
                               2.8 + announce.CLIP_GAP_MS / 1000.0)

    def test_over_the_music_there_is_no_lead_in_to_pay_for(self):
        for gender in ("female", "male"):
            for name in ("next_dance", "LW"):
                _measure(self.clip(gender, name), 0, 1000)
        self.assertAlmostEqual(announce_secs("LW", now=True, root=self.root), 1.0)

    def test_a_dance_never_recorded_is_not_ours_to_time_either(self):
        self.assertEqual(announce_secs("QS", root=self.root), 0.0)

    def test_no_voice_installed_at_all(self):
        self.assertEqual(announce_secs("LW", root=self.root / "nope"), 0.0)


class _Panel:
    def __init__(self, heat=True, lead=True, heat_only=False):
        self._heat = heat
        self.lead = lead
        self.heat_only = heat_only

    def announce_heat(self):
        return self._heat

    def announce_lead(self):
        return self.lead

    def announce_heat_only(self):
        return self.heat_only


class _Entry:
    def __init__(self, bpm=None):
        self.bpm = bpm
        self.path = "x.mp3"   # what the armed advances below name


class _Deck:
    def __init__(self, dance, bpm=None):
        self.row_meta = RunningOrder([Row(dance=dance, entry=_Entry(bpm))])
        self.row_round_hdr = {}
        self.current_play_row = -1


class AnnounceLeadTest(_ClipRoot):
    """How far before the end of the pause the voice starts."""

    def setUp(self):
        super().setUp()
        self.win = _PauseHost()
        self.win.play_panel = _Panel()
        self.win._between = BetweenDances()
        self.win._between.pending = (_Deck("LW"), 0, "x.mp3")

    def test_a_short_call_keeps_the_settled_five_seconds(self):
        """Late enough that the couples are already on the floor — that timing
        was chosen, and a two-second call must not drag it forward."""
        for gender in ("female", "male"):
            for name in ("next_dance", "LW", "heat", "1"):
                _measure(self.clip(gender, name), 0, 500)
        self.assertLess(announce_secs("LW", heat=1, root=self.root),
                        ANNOUNCE_LEAD)
        self.assertAlmostEqual(self.win._announce_lead(), ANNOUNCE_LEAD)

    def test_a_long_call_starts_early_enough_to_finish(self):
        # 4 × 1.5 s of words: the announcement outlasts the old fixed lead.
        self.win._between.pending = (_Deck("WCS"), 0, "x.mp3")
        for gender in ("female", "male"):
            for name in ("next_dance", "WCS", "heat", "1"):
                _measure(self.clip(gender, name), 0, 1500)
        spoken = announce_secs("WCS", heat=1, root=self.root)
        self.assertGreater(spoken, ANNOUNCE_LEAD)
        self.assertAlmostEqual(self.win._announce_lead(), spoken + ANNOUNCE_TAIL)

    def test_the_hall_gets_a_beat_of_quiet_before_the_music(self):
        self.win._between.pending = (_Deck("WCS"), 0, "x.mp3")
        for gender in ("female", "male"):
            for name in ("next_dance", "WCS", "heat", "1"):
                _measure(self.clip(gender, name), 0, 1500)
        self.assertGreaterEqual(
            self.win._announce_lead() - announce_secs("WCS", heat=1,
                                                      root=self.root),
            ANNOUNCE_TAIL)

    def test_an_unmeasurable_announcement_falls_back_to_the_fixed_lead(self):
        # A dance never recorded has no clip to time — the settled lead is all
        # there is to go on.
        self.win._between.pending = (_Deck("QS"), 0, "x.mp3")
        self.assertAlmostEqual(self.win._announce_lead(), ANNOUNCE_LEAD)

    def test_nothing_queued_still_answers(self):
        self.win._between.pending = None
        self.assertAlmostEqual(self.win._announce_lead(), ANNOUNCE_LEAD)

    def test_the_clips_are_looked_up_once_per_pause(self):
        """The pause tick asks for the lead 5× a second; each answer used to
        walk the voice folders and clip files again."""
        with mock.patch.object(main_pause, "announce_secs",
                               wraps=announce_secs) as timed:
            for _ in range(5):
                self.win._announce_lead()
            self.assertEqual(timed.call_count, 1)
            self.win._between.pending = (_Deck("WCS"), 0, "x.mp3")   # retargeted
            self.win._announce_lead()
            self.assertEqual(timed.call_count, 2)
            self.win.play_panel = _Panel(lead=False)   # ⚙ changed mid-pause
            self.win._announce_lead()
            self.assertEqual(timed.call_count, 3)

    def test_a_clip_measured_mid_pause_is_timed_anew(self):
        """R4: the trim probe measures the clips in the background. A lead
        kept from before counted them at CLIP_ASSUMED_MS for the whole pause."""
        assumed = self.win._announce_lead()
        for gender in ("female", "male"):
            for name in ("next_dance", "LW"):
                _measure(self.clip(gender, name), 0, 4000)
        self.assertGreater(self.win._announce_lead(), assumed)

    def test_the_next_pause_times_its_call_anew(self):
        with mock.patch.object(main_pause, "announce_secs",
                               wraps=announce_secs) as timed:
            self.win._announce_lead()
            self.win._between.arm(self.win._between.pending, 10.0, time.monotonic())
            self.win._announce_lead()
            self.assertEqual(timed.call_count, 2)

    def test_a_new_spoken_language_times_its_call_anew(self):
        with mock.patch.object(main_pause, "announce_secs",
                               wraps=announce_secs) as timed:
            self.win._announce_lead()
            with mock.patch.object(main_pause, "clip_language",
                                   return_value="english"), \
                    mock.patch.object(announce, "clip_language",
                                      return_value="english"):
                self.win._announce_lead()
            self.assertEqual(timed.call_count, 2)

    def test_the_dance_alone_is_timed_without_the_lead_in(self):
        """⚙ "Say Next dance" off: the pause calls just "Rumba", and the lead
        is timed from what is actually said."""
        self.win._between.pending = (_Deck("WCS"), 0, "x.mp3")
        self.win.play_panel = _Panel(heat=False, lead=False)
        for gender in ("female", "male"):
            for name in ("next_dance", "WCS"):
                _measure(self.clip(gender, name), 0, 5000)
        self.assertAlmostEqual(self.win._announce_lead(),
                               5.0 + ANNOUNCE_TAIL)

    def test_the_heat_alone_is_timed_without_the_dance(self):
        """🔢 Heat only: "Gruppe 1" is all that is said, so it is all that
        is timed."""
        self.win._between.pending = (_Deck("WCS"), 0, "x.mp3")
        self.win.play_panel = _Panel(heat=False, heat_only=True)
        for gender in ("female", "male"):
            for name in ("next_dance", "WCS"):
                _measure(self.clip(gender, name), 0, 5000)
            for name in ("heat", "1"):
                _measure(self.clip(gender, name), 0, 4000)
        self.assertAlmostEqual(self.win._announce_lead(),
                               8.0 + announce.CLIP_GAP_MS / 1000.0
                               + ANNOUNCE_TAIL)


class _Speaker:
    speaking = False

    def __init__(self):
        self.said = []

    def speak(self, code, now=False, heat=None, heat_only=False):
        self.said.append((code, now, heat) + (("heat only",) if heat_only else ()))
        return True


class AnnounceNextLeadInTest(unittest.TestCase):
    """What the pause call says: "Nächster Tanz: Rumba", or "Rumba" alone."""

    def win(self, lead, heat_only=False):
        win = _PauseHost()
        win.play_panel = _Panel(heat=False, lead=lead, heat_only=heat_only)
        win._between = BetweenDances()
        win._between.pending = (_Deck("RB"), 0, "x.mp3")
        win.announcer = _Speaker()
        win._list_vals = lambda deck: {"announce": True}
        win._deck_advance = lambda deck: True
        win._maybe_announce_next()
        return win

    def test_with_the_lead_in(self):
        self.assertEqual(self.win(lead=True).announcer.said,
                         [("RB", False, None)])

    def test_the_dance_name_alone(self):
        self.assertEqual(self.win(lead=False).announcer.said,
                         [("RB", True, None)])

    def test_the_heat_alone_for_practice(self):
        """🔢 The heat is counted even with …with heat off: it is all there
        is to say."""
        self.assertEqual(self.win(lead=True, heat_only=True).announcer.said,
                         [("RB", False, 1, "heat only")])


class _Announcer:
    def __init__(self, speaking=False):
        self.speaking = speaking


class AnnounceHoldTest(unittest.TestCase):
    """The pause is over but the voice is not — the measurement behind the
    estimate. A clip that ran long, or a synthesiser nobody can time, must not
    have the next title come in over its last word."""

    def setUp(self):
        self.win = _PauseHost()
        self.win._between = BetweenDances()
        self.win._between.pending = (_Deck("LW"), 0, "x.mp3")
        self.win.announcer = _Announcer()
        self.win._between.quiet_until = 0.0
        self.win.countdown = ""
        self.win._set_countdown = lambda text: setattr(self.win, "countdown",
                                                       text)

    def test_the_music_waits_while_the_voice_is_still_going(self):
        self.win.announcer.speaking = True
        self.assertTrue(self.win._hold_for_announcement())

    def test_the_hall_says_what_it_is_waiting_for(self):
        self.win.announcer.speaking = True
        self.win._hold_for_announcement()
        self.assertIn("🔈", self.win.countdown)

    def test_it_still_waits_a_beat_after_the_last_word(self):
        self.win.announcer.speaking = True
        self.win._hold_for_announcement()
        self.win.announcer.speaking = False      # the voice stopped just now
        self.assertTrue(self.win._hold_for_announcement())

    def test_and_then_lets_the_music_in(self):
        self.win.announcer.speaking = True
        self.win._hold_for_announcement()
        self.win.announcer.speaking = False
        self.win._between.quiet_until = time.monotonic() - 0.01
        self.assertFalse(self.win._hold_for_announcement())

    def test_a_silent_announcer_at_the_deadline_holds_nothing(self):
        self.assertFalse(self.win._hold_for_announcement())

    def test_no_pause_running_means_nothing_to_hold(self):
        self.win._between.pending = None
        self.win.announcer.speaking = True
        self.assertFalse(self.win._hold_for_announcement())


if __name__ == "__main__":
    unittest.main()
