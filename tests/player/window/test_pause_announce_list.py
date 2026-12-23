#!/usr/bin/env python3
"""⏸ The pause follows the list the next title comes from: call, ⏱➕ and ⏭/✋.

Run:  py -m unittest tests.player.window.test_pause_announce_list -v

No row is marked ▶ during the pause, so the play values fell back to the
list the panel shows. With two decks set differently, a click on the other
deck's tab during the pause decided whether the coming dance was called.
It is the armed advance's own list (`_between.pending[0]`) that counts.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_pause_announce_list_"))

from planner.playing.play_sets import PlayValues
from player.audio.between_dances import BetweenDances
from player.window.main_pause import PauseMusicMixin, PauseMusicWindowMixin
from player.window.main_play_values import PlayValuesMixin, PlayValuesWindowMixin
from player.window.main_remote import RemoteMixin


def _deck(announce: bool, pause_off: bool = False):
    return SimpleNamespace(current_play_row=-1, refresh_advance_toggle=mock.Mock(),
                           vals=PlayValues({"announce": announce, "advance": True,
                                            "pause_off": pause_off}))


class _Desk:
    _maybe_announce_next = PauseMusicMixin._maybe_announce_next
    _skip_to_call = PauseMusicMixin._skip_to_call
    _pending_announces = PauseMusicMixin._pending_announces
    _pv = PlayValuesMixin._pv
    _engine_list = PlayValuesWindowMixin._engine_list
    _deck_advance = PlayValuesMixin._deck_advance
    _playing_row = PauseMusicWindowMixin._playing_row
    _engine_pause_secs = PlayValuesMixin._engine_pause_secs
    _extend_pause = PauseMusicMixin._extend_pause
    _playing_advance = PlayValuesMixin._playing_advance
    _set_deck_advance = PlayValuesMixin._set_deck_advance
    _remote_switch_advance = RemoteMixin._remote_switch_advance
    _remote_switch_xfade = RemoteMixin._remote_switch_xfade
    _remote_xfade = RemoteMixin._remote_xfade
    _remote_announce = RemoteMixin._remote_announce
    _remote_switch_announce = RemoteMixin._remote_switch_announce
    _list_off_the_panel = RemoteMixin._list_off_the_panel
    win = property(lambda self: self)   # the desk's own window: the fake plays both

    def __init__(self, armed, shown):
        self._deckset = SimpleNamespace(all_tables=[armed, shown])
        self.panel_table = shown          # the tab the operator clicked
        self._between = BetweenDances()
        self._between.pending = (armed, 4, Path(r"C:\music\TG.mp3"))
        self._between.advance_at = time.monotonic() + 60.0
        self.announcer = mock.Mock()
        self.play_panel = mock.Mock()
        self.play_panel.announce_lead.return_value = True
        self.play_panel.announce_heat_only.return_value = False

    def _panel_list(self):
        return self.panel_table

    def _list_vals(self, table):
        return table.vals

    def _acting_desk(self):
        return self

    def _set_countdown(self, _text):
        pass

    def statusBar(self):
        return mock.Mock()

    def _autosave_playlist(self):
        pass

    def _announce_dance_of(self, nxt):
        return "TG", 1

    def _announce_lead(self):
        return 3.0


class PauseAnnounceListTest(unittest.TestCase):

    def test_the_armed_list_calls_though_the_shown_one_is_silent(self):
        desk = _Desk(armed=_deck(True), shown=_deck(False))
        desk._maybe_announce_next()
        desk.announcer.speak.assert_called_once()
        self.assertTrue(_Desk(armed=_deck(True), shown=_deck(False))._skip_to_call())

    def test_a_silent_armed_list_stays_silent(self):
        desk = _Desk(armed=_deck(False), shown=_deck(True))
        desk._maybe_announce_next()
        desk.announcer.speak.assert_not_called()
        self.assertFalse(_Desk(armed=_deck(False), shown=_deck(True))._skip_to_call())

    def test_the_phone_switches_the_list_in_its_pause(self):
        armed, shown = _deck(True), _deck(True)
        desk = _Desk(armed, shown)
        desk._remote_switch_advance()        # ✋ on the phone
        self.assertFalse(armed.vals["advance"])
        self.assertTrue(shown.vals["advance"])
        self.assertFalse(desk._playing_advance())   # what the phone then shows

    def test_the_phone_crossfades_the_list_that_plays(self):
        """Followup F13: it showed and flipped the 🔀 of the list selected."""
        armed, shown = _deck(True, pause_off=True), _deck(True, pause_off=True)
        armed.vals.set("xfade_on", True)
        shown.vals.set("xfade_on", False)
        desk = _Desk(armed, shown)
        self.assertIs(desk._remote_xfade(), True)
        desk._remote_switch_xfade()
        self.assertFalse(armed.vals["xfade_on"])
        self.assertFalse(shown.vals["xfade_on"])
        self.assertIs(desk._remote_xfade(), False)
        desk.play_panel.xfade_check.click.assert_not_called()

    def test_the_phone_silences_the_call_of_the_list_that_plays(self):
        armed, shown = _deck(True), _deck(True)
        desk = _Desk(armed, shown)
        self.assertIs(desk._remote_announce(), True)
        desk._remote_switch_announce()
        self.assertFalse(armed.vals["announce"])
        self.assertTrue(shown.vals["announce"])
        self.assertIs(desk._remote_announce(), False)
        desk.play_panel.announce_check.click.assert_not_called()

    def test_no_crossfade_button_while_the_playing_list_pauses(self):
        armed, shown = _deck(True, pause_off=False), _deck(True, pause_off=True)
        self.assertIsNone(_Desk(armed, shown)._remote_xfade())

    def test_a_longer_pause_grows_by_the_length_of_the_list_in_it(self):
        desk = _Desk(armed=_deck(True), shown=_deck(True, pause_off=True))
        desk.play_panel.pause_setting_secs.return_value = 20
        before = desk._between.advance_at
        desk._extend_pause()
        self.assertEqual(desk._between.advance_at - before, 20)

    def test_a_playing_row_comes_before_the_armed_list(self):
        armed, playing = _deck(True), _deck(True)
        playing.current_play_row = 2
        self.assertIs(_Desk(armed, playing)._engine_list(), playing)


if __name__ == "__main__":
    unittest.main()
