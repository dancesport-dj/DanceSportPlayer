#!/usr/bin/env python3
"""🔀 The last bit of a tapped title is heard, whoever ends it.

Run:  .venv/Scripts/python.exe -m unittest tests.player.audio.test_tapped_endings -v

A tapped player (a channel pair, the 🎚 EQ) is heard ~200 ms after its own
position. The cartwall, the deck and the announcer act on the player's end, and
their handlers are connected before the route's: what they do there must not
cost the hall the end of the sound. The real CartVoices, DanceAnnouncer and
PairRoute run here over a stub player, a stub card and a stub sink.
"""
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PySide6.QtCore import QUrl, Signal
from PySide6.QtMultimedia import QMediaPlayer, QtAudio

from planner.playing import cartwall as pc
from player.audio import announce
from player.audio.announce import DanceAnnouncer
from player.audio.cart_voices import CartVoices
from player.audio.pair_route import PairRoute
from tests.player.audio.test_pair_route import (
    PIECE,
    _Out,
    _piece,
    _Player,
    _RouteCase,
    _Sink,
    _us,
)

ENDING = 0.9       # the left channel of the last piece of a sound
KEY = (0, 0, 0)
SOUND = Path("C:/samples/tusch.mp3")
State, Status = QMediaPlayer.PlaybackState, QMediaPlayer.MediaStatus


class _LivePlayer(_Player):
    """The stub player, reporting what Qt's FFmpeg backend was measured to."""

    errorOccurred = Signal(object, str)

    def __init__(self):
        super().__init__()
        self.url = QUrl()

    def source(self):
        return self.url

    def setSource(self, url):
        self.url = url
        if self.state != State.StoppedState:
            self.go(State.StoppedState)
        self.pos = 0
        for status in (Status.LoadingMedia, Status.LoadedMedia):
            self.status = status
            self.mediaStatusChanged.emit(status)

    def play(self):
        if self.state != State.PlayingState:
            self.go(State.PlayingState)

    def pause(self):
        if self.state == State.StoppedState:
            self.pos = 0
        self.go(State.PausedState)

    def stop(self):
        if self.state != State.StoppedState:
            self.go(State.StoppedState)

    def run_out(self):
        self.go(State.StoppedState, Status.EndOfMedia)


class _EndingCase(_RouteCase):

    def tap(self, route):
        """Onto channels 3/4, once its owner's own handlers are connected."""
        self.route = route
        route.set_device(self.card, 1)

    def play_to_the_ending(self, pieces: int = 2):
        """The player hands over a sound whose last piece is the ENDING."""
        self.feed(pieces - 1)
        self.route.pump.on_buffer(_piece((pieces - 1) * _us(PIECE), left=ENDING))

    def assert_ending_heard(self, sink=None):
        sink = sink or self.sink
        self.assertFalse(sink.stopped, "the ending was thrown away")
        self.assertEqual(sink.status, QtAudio.State.ActiveState)
        self.assertGreater(sink.vol, 0.0)
        np.testing.assert_allclose(sink.frames()[-PIECE:, 2], ENDING)

    def let_it_play_out(self):
        self.sink.data.clear()
        self.sink.status = QtAudio.State.IdleState
        self.route.pump._flush()


class PadEndingTest(_EndingCase):

    def setUp(self):
        super().setUp()
        self.voices = CartVoices(voices=1, factory=lambda: (_LivePlayer(), _Out()))
        self.addCleanup(self.voices.shutdown)
        self.player = self.voices.pool[0].player
        self.tap(self.voices.pool[0].route)

    def fire(self, **options):
        self.voices.fire(KEY, pc.CartPad(path=str(SOUND), volume=1.0, **options))

    def test_a_pad_that_runs_out_is_heard_to_its_end(self):
        self.fire()
        self.play_to_the_ending()
        self.player.run_out()
        self.settle()
        self.assert_ending_heard()
        self.let_it_play_out()
        self.assertTrue(self.sink.stopped, "played out: the card is let go")

    def test_the_next_tap_starts_with_the_pad_not_with_the_old_ending(self):
        self.fire()
        self.play_to_the_ending()
        self.player.run_out()
        self.settle()
        self.let_it_play_out()
        self.fire()
        self.settle()
        self.feed(2)
        self.assertEqual(len(_Sink.made), 2)
        self.assertEqual(self.sink.status, QtAudio.State.ActiveState)
        self.assertAlmostEqual(self.sink.vol, 1.0)
        np.testing.assert_allclose(self.sink.frames()[:, 2], 0.5)

    def test_a_pad_that_skips_its_silence_is_heard_to_the_end_of_its_music(self):
        self.voices.set_edges(str(SOUND), [(1.5, 10.0)])
        self.fire(skip_silence=True)
        self.play_to_the_ending()
        self.player.pos = 1600          # past the music, in the silent tail
        self.voices._emit_tick()
        self.settle()
        self.assertFalse(self.voices.pool[0].busy)
        self.assert_ending_heard()

    def test_a_pad_running_out_as_another_takes_its_voice_gets_no_louder(self):
        """The new pad's level must not lift what the card still holds of the
        old one, faded down by then."""
        self.fire()
        self.play_to_the_ending()
        self.voices.fire((0, 0, 1), pc.CartPad(path="C:/samples/gong.mp3", volume=1.0))
        self.voices._step_fades()
        self.voices._step_fades()
        old, faded = self.sink, self.sink.vol
        self.assertLess(faded, 1.0)
        self.player.run_out()           # before the fade is through
        self.settle()
        self.assertTrue(self.voices.is_playing((0, 0, 1)))
        self.assertTrue(old.stopped or old.vol <= faded,
                        f"the old ending went from {faded} to {old.vol}")
        self.feed(2)
        self.assertAlmostEqual(self.sink.vol, 1.0)
        np.testing.assert_allclose(self.sink.frames()[:, 2], 0.5)

    def test_a_hard_loop_is_heard_to_the_end_of_every_round(self):
        self.voices.set_loop_mode("hard")
        self.fire(loop=True)
        self.play_to_the_ending()
        self.player.run_out()
        self.settle()
        self.assert_ending_heard()
        self.feed(1)                    # the next round follows on
        self.assertEqual(len(_Sink.made), 1)

    def test_a_loop_stopped_by_hand_in_its_next_round_is_silent_at_once(self):
        self.voices.set_loop_mode("hard")
        self.fire(loop=True, fade_ms=0)
        self.play_to_the_ending()
        self.player.run_out()
        self.settle()
        self.feed(1)
        self.player.pos = 500
        self.voices.stop_all()
        self.settle()
        self.assertTrue(self.sink.stopped)

    def test_a_loop_that_skips_its_silence_is_heard_to_the_end_of_its_music(self):
        self.voices.set_loop_mode("hard")
        self.voices.set_edges(str(SOUND), [(1.5, 10.0)])
        self.fire(loop=True, skip_silence=True)
        self.play_to_the_ending()
        self.player.pos = 1600
        self.voices._emit_tick()
        self.route.pump.on_buffer(_piece(0))    # from the top again
        self.assertFalse(self.sink.stopped)
        self.assertEqual(len(_Sink.made), 1)


class DeckEndingTest(_EndingCase):

    def test_a_title_that_runs_out_into_an_armed_advance_is_heard_to_its_end(self):
        """The deck's handler loads the next title inside EndOfMedia, before
        the route has heard of the end."""
        self.player = _LivePlayer()
        self.player.mediaStatusChanged.connect(self._preload)
        self.tap(PairRoute(self.player, self.out))
        self.player.play()
        self.play_to_the_ending()
        self.player.run_out()
        self.settle()
        self.assert_ending_heard()

    def _preload(self, status):
        if status == Status.EndOfMedia:
            self.player.setSource(QUrl.fromLocalFile("C:/music/next.mp3"))
            self.player.stop()


class AnnouncementEndingTest(_EndingCase):
    """Trimmed clips: the announcer stops each one where its word ends."""

    def setUp(self):
        super().setUp()
        self.clips = [Path(f"C:/clips/{name}.mp3") for name in ("next", "LW", "3")]
        bounds = mock.patch.dict(announce.BOUNDS,
                                 {str(clip): (0, 1530) for clip in self.clips},
                                 clear=True)
        bounds.start()
        self.addCleanup(bounds.stop)
        self.later: list = []           # (ms, call), run by hand
        self.ducks: list[bool] = []
        self.a = DanceAnnouncer(on_speaking=self.ducks.append)
        later = mock.patch.object(self.a, "_later",
                                  lambda ms, call: self.later.append((ms, call)))
        later.start()
        self.addCleanup(later.stop)
        self.player = _LivePlayer()
        self.a.clip_player = self.player
        self.a.clip_end = Status.EndOfMedia
        self.a.clip_loaded = Status.LoadedMedia
        self.a.clip_ready = (Status.LoadedMedia, Status.BufferedMedia)
        self.player.mediaStatusChanged.connect(self.a._on_clip_status)
        self.a.clip_route = PairRoute(self.player, self.out)

    def end_the_word(self):
        self.player.pos = 1530
        self.a._cut_tail(self.a.token, retried=True)

    def test_every_word_is_heard_to_its_end(self):
        self.tap(self.a.clip_route)
        self.a._play_clips(self.clips)
        for _clip in self.clips:
            self.play_to_the_ending()
            self.end_the_word()
            self.settle()
            if self.a.clip_queue:
                self.later.pop()[1]()   # the breath is over: the next word
                self.settle()
            self.assert_ending_heard()
            self.sink.data.clear()      # heard by now

    def test_the_music_comes_back_once_the_last_word_is_heard(self):
        self.tap(self.a.clip_route)
        self.a._play_clips(self.clips[:1])
        self.play_to_the_ending()
        self.end_the_word()
        self.assertEqual(self.ducks, [True])
        ms, call = self.later[-1]
        self.assertEqual(ms, self.a.clip_route.lag_ms)
        call()
        self.assertEqual(self.ducks, [True, False])

    def test_an_announcement_stopped_by_hand_is_silent_at_once(self):
        self.tap(self.a.clip_route)
        self.a._play_clips(self.clips)
        self.play_to_the_ending()
        self.a.stop()
        self.settle()
        self.assertTrue(self.sink.stopped)
        self.assertEqual(self.ducks, [True, False])

    def test_an_untapped_announcement_brings_the_music_back_at_once(self):
        self.a._play_clips(self.clips[:1])
        self.end_the_word()
        self.assertEqual(self.ducks, [True, False])


if __name__ == "__main__":
    unittest.main()
