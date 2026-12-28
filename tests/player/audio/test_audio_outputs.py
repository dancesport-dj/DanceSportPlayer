#!/usr/bin/env python3
"""🔊 One output device per source: music, cartwall, announcements.

Run:  .venv/Scripts/python.exe -m unittest tests.player.audio.test_audio_outputs -v

A tester runs the evening through an external sound card with more than one
output pair. Every output the operating system lists as a device of its own
(Windows, macOS and Linux alike) can be chosen per source in ⚙ Settings →
🔊 Sound & player. Nothing chosen keeps the old behaviour: the music follows
the system default, and the other sources follow the music.
"""
import logging
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_outputs_"))

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from planner.playing import equalizer
from player.audio import eq, stretch_engines
from player.audio.audio_device import SYSTEM_DEFAULT, AudioDevice
from player.audio.mix import OutputMix
from player.audio.system_sounds import SystemSoundGuard
from shared.audio import profiles

log = logging.getLogger("dancesport.gui.audio")


class _Dev:
    """Stands in for a QAudioDevice."""

    def __init__(self, key: str, name: str):
        self._id = key.encode()
        self.name = name
        self.channels = 4   # as many as Windows lists the card with

    def preferredFormat(self):
        return mock.Mock(channelCount=lambda: self.channels)

    def id(self):
        return self._id

    def description(self):
        return self.name

    def isNull(self):
        return False

    @property
    def hex(self):
        return self._id.hex()


class _Devices:
    """Stands in for QMediaDevices: the list and which one is the default."""

    def __init__(self, *devs):
        self.outputs = list(devs)
        self.default = devs[0]

    def defaultAudioOutput(self):
        return self.default

    def audioOutputs(self):
        return list(self.outputs)


class _Out:
    """A QAudioOutput: where it plays and how often it was moved."""

    def __init__(self, dev):
        self.dev = dev
        self.moves = 0

    def setDevice(self, dev):
        self.dev = dev
        self.moves += 1

    def device(self):
        return self.dev


class _Sink:
    """The cart voice pool / the announcer: anything with set_device."""

    def __init__(self):
        self.dev = None
        self.pair = 0
        self.moves = 0

    def set_device(self, dev, pair=0):
        self.dev, self.pair = dev, pair
        self.moves += 1


class _Player:
    """A QMediaPlayer: the output it is attached to."""

    def __init__(self, out=None):
        self.out = out

    def setAudioOutput(self, out):
        self.out = out


class _Route(_Sink):
    """A PairRoute: its player, and whether it let go of the card."""

    def __init__(self, player, out):
        super().__init__()
        self.player, self.out = player, out
        self.released = False
        self.eq = None

    def set_eq(self, bands):
        self.eq = bands

    def release(self):
        self.released = True

    def restore(self):
        self.released = False


SPEAKERS = _Dev("spk", "Speakers (Realtek)")
USB12 = _Dev("usb12", "Out 1/2 (USB interface)")
USB34 = _Dev("usb34", "Out 3/4 (USB interface)")


class _Desk:

    def __init__(self, outputs=None, voices=True, announcer=True):
        self.devices = _Devices(SPEAKERS, USB12, USB34)
        self.settings = {"audio_outputs": dict(outputs or {})}
        self.music = _Out(SPEAKERS)
        self.deck = _Player(self.music)
        self.spare = (None, None)
        self.routes = []
        self.voices = _Sink() if voices else None
        self.announcer = _Sink() if announcer else None
        self.warnings = []
        self.device = AudioDevice(
            self.deck, self.music,
            mix=OutputMix(0.9),
            settings=lambda: self.settings,
            cart_voices=lambda: self.voices,
            is_playing_mode=lambda: False,
            apply_volume=lambda: None,
            system_sounds=SystemSoundGuard(),
            announcer=lambda: self.announcer,
            devices=self.devices,
            warn=self.warnings.append,
            spare_deck=lambda: self.spare,
            make_route=self._route)

    def _route(self, player, out):
        route = _Route(player, out)
        self.routes.append(route)
        return route

    def choose(self, source, dev):
        self.settings["audio_outputs"][source] = (
            {"id": dev} if dev == SYSTEM_DEFAULT
            else {"id": dev.hex, "name": dev.description()})

    def where(self) -> dict:
        return {"music": self.music.dev,
                "cartwall": self.voices.dev, "announcer": self.announcer.dev}


class _Test(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])


class DefaultsTest(_Test):

    def test_nothing_chosen_plays_everything_on_the_system_default(self):
        desk = _Desk()
        self.assertEqual(set(desk.where().values()), {SPEAKERS})

    def test_nothing_chosen_does_not_reopen_the_music(self):
        """The outputs were built on the default — moving them there again
        would re-open the card for nothing."""
        desk = _Desk()
        desk.device.sync()
        self.assertEqual(desk.music.moves, 0)

    def test_a_default_switch_moves_everything_that_follows_it(self):
        desk = _Desk()
        desk.devices.default = USB12
        desk.device.watch_default()
        self.assertEqual(set(desk.where().values()), {USB12})


class ChoiceTest(_Test):

    def test_the_music_card_takes_the_other_sources_along(self):
        desk = _Desk({})
        desk.choose("music", USB12)
        desk.device.sync()
        self.assertEqual(set(desk.where().values()), {USB12})

    def test_the_music_is_applied_when_the_desk_starts(self):
        desk = _Desk({"music": {"id": USB12.hex, "name": "x"}})
        self.assertIs(desk.music.dev, USB12)

    def test_every_source_on_its_own_output(self):
        desk = _Desk()
        desk.choose("music", USB12)
        desk.choose("cartwall", USB34)
        desk.choose("announcer", SYSTEM_DEFAULT)
        desk.device.sync()
        self.assertEqual(desk.where(), {"music": USB12,
                                        "cartwall": USB34, "announcer": SPEAKERS})

    def test_a_pinned_source_stays_when_the_default_switches(self):
        desk = _Desk()
        desk.choose("cartwall", USB34)
        desk.device.sync()
        desk.devices.default = USB12
        desk.device.watch_default()
        self.assertEqual(desk.where(), {"music": USB12,
                                        "cartwall": USB34, "announcer": USB12})

    def test_the_tick_picks_up_a_changed_setting(self):
        desk = _Desk()
        desk.choose("music", USB34)
        desk.device.watch_default()
        self.assertIs(desk.music.dev, USB34)

    def test_an_unchanged_choice_is_not_applied_again(self):
        desk = _Desk()
        desk.choose("music", USB12)
        desk.device.sync()
        desk.device.sync()
        desk.device.watch_default()
        self.assertEqual(desk.music.moves, 1)

    def test_a_wall_built_later_still_gets_its_output(self):
        desk = _Desk(voices=False)
        desk.choose("cartwall", USB34)
        desk.device.sync()
        desk.voices = _Sink()
        desk.device.sync()
        self.assertIs(desk.voices.dev, USB34)


class MissingDeviceTest(_Test):

    def setUp(self):
        self.desk = _Desk()
        self.desk.choose("music", USB12)
        self.desk.devices.outputs.remove(USB12)

    def test_it_plays_on_the_system_default_and_says_so_once(self):
        with self.assertLogs("dancesport.gui.audio", level="WARNING"):
            self.desk.device.sync()
            self.desk.device.sync()
        self.assertIs(self.desk.music.dev, SPEAKERS)
        self.assertEqual(len(self.desk.warnings), 1)
        self.assertIn("Out 1/2 (USB interface)", self.desk.warnings[0])

    def test_the_card_coming_back_takes_the_music_back(self):
        with self.assertLogs("dancesport.gui.audio", level="WARNING"):
            self.desk.device.sync()
        self.desk.devices.outputs.append(USB12)
        self.desk.device.on_outputs_changed()
        self.assertIs(self.desk.music.dev, USB12)

    def test_unplugged_again_it_says_so_again(self):
        with self.assertLogs("dancesport.gui.audio", level="WARNING"):
            self.desk.device.sync()
            self.desk.devices.outputs.append(USB12)
            self.desk.device.sync()
            self.desk.devices.outputs.remove(USB12)
            self.desk.device.sync()
        self.assertEqual(len(self.desk.warnings), 2)


class PulledCardTest(_Test):
    """🔈 The music's card comes loose: the window hears it once,
    before the music moves to the system default."""

    def setUp(self):
        self.desk = _Desk()
        self.desk.choose("music", USB12)
        self.desk.device.sync()
        self.told = []
        self.stops = True
        self.desk.device.on_card_pulled = self.pulled

    def pulled(self, card):
        self.told.append((card, self.desk.music.dev))
        return self.stops

    def pull(self):
        self.desk.devices.outputs.remove(USB12)
        self.desk.device.on_outputs_changed()

    def test_the_window_is_told_before_the_music_moves(self):
        self.pull()
        self.desk.device.on_outputs_changed()
        self.desk.device.watch_default()
        self.assertEqual(self.told, [("Out 1/2 (USB interface)", USB12)])
        self.assertIs(self.desk.music.dev, SPEAKERS)
        self.assertEqual(self.desk.warnings, [], "the window has said it already")

    def test_with_nothing_playing_the_default_is_announced(self):
        self.stops = False
        with self.assertLogs("dancesport.gui.audio", level="WARNING"):
            self.pull()
        self.assertEqual(len(self.desk.warnings), 1)

    def test_a_card_missing_at_the_start_was_not_pulled(self):
        desk = _Desk({"music": {"id": "gone", "name": "Gone"}})
        desk.device.on_card_pulled = self.pulled
        desk.device.on_outputs_changed()
        self.assertEqual(self.told, [])

    def test_pulled_a_second_time_it_is_told_again(self):
        self.pull()
        self.desk.devices.outputs.append(USB12)
        self.desk.device.on_outputs_changed()
        self.pull()
        self.assertEqual(len(self.told), 2)

    def test_music_on_the_system_default_has_no_card_to_lose(self):
        self.desk.choose("music", SYSTEM_DEFAULT)
        self.desk.device.sync()
        self.pull()
        self.assertEqual(self.told, [])


class RenumberedCardTest(_Test):
    """🔊 Windows numbers a USB card's instance — "(2- ESI Audio Device …)" —
    and hands it a new endpoint id, and the next number, when it enumerates
    it afresh: another USB port, a driver reload. Marcel's MAYA44USB came back
    as "(3- …)" and played on the system default, marked not connected."""

    OLD = {"id": "old", "name": "MAYA44USB Ch12 (2- ESI Audio Device (WDM) - MAYA44USB)"}
    NEW = _Dev("new", "MAYA44USB Ch12 (3- ESI Audio Device (WDM) - MAYA44USB)")

    def _desk(self, *extra):
        desk = _Desk()
        desk.devices.outputs += [self.NEW, *extra]
        desk.settings["audio_outputs"]["music"] = dict(self.OLD)
        return desk

    def test_it_plays_on_the_card_under_its_new_number(self):
        desk = self._desk()
        desk.device.sync()
        self.assertIs(desk.music.dev, self.NEW)
        self.assertEqual(desk.warnings, [])

    def test_ready_does_not_call_it_unplugged(self):
        self.assertEqual(self._desk().device.unplugged(), [])

    def test_two_cards_of_that_name_are_no_answer(self):
        """Two MAYA44s plugged in: which one was chosen cannot be told from
        the name, so it is missing, as before."""
        twin = _Dev("twin", "MAYA44USB Ch12 (4- ESI Audio Device (WDM) - MAYA44USB)")
        desk = self._desk(twin)
        with self.assertLogs("dancesport.gui.audio", level="WARNING"):
            desk.device.sync()
        self.assertIs(desk.music.dev, SPEAKERS)

    def test_another_output_of_the_card_is_not_it(self):
        desk = _Desk()
        desk.devices.outputs.append(
            _Dev("ch34", "MAYA44USB Ch34 (3- ESI Audio Device (WDM) - MAYA44USB)"))
        desk.settings["audio_outputs"]["music"] = dict(self.OLD)
        self.assertEqual(desk.device.unplugged(),
                         [("music", self.OLD["name"])])


class MusicCardTest(_Test):
    """🔊 What the status bar's green badge names: the card chosen for the
    music, while it is plugged in."""

    def test_nothing_chosen_names_nothing(self):
        self.assertIsNone(_Desk().device.music_card())

    def test_the_system_default_is_no_card(self):
        desk = _Desk()
        desk.choose("music", SYSTEM_DEFAULT)
        self.assertIsNone(desk.device.music_card())

    def test_a_plugged_in_card_is_named(self):
        desk = _Desk()
        desk.choose("music", USB12)
        self.assertEqual(desk.device.music_card(), "Out 1/2 (USB interface)")

    def test_an_unplugged_card_is_not(self):
        desk = _Desk()
        desk.choose("music", USB12)
        desk.devices.outputs.remove(USB12)
        self.assertIsNone(desk.device.music_card())
        self.assertEqual(desk.warnings, [], "a look, not a warning")


class ReadinessLookTest(_Test):
    """🚦 Ready? asks which chosen cards are missing and whether a preview
    would be refused — a look that warns nothing and moves nothing."""

    def test_nothing_chosen_has_nothing_unplugged(self):
        desk = _Desk()
        self.assertEqual(desk.device.unplugged(), [])
        self.assertFalse(desk.device.cue_on_music())

    def test_an_unplugged_choice_is_named_without_a_warning(self):
        desk = _Desk()
        desk.choose("music", USB12)
        desk.choose("cue", USB34)
        desk.device.sync()
        desk.devices.outputs.remove(USB12)
        desk.devices.outputs.remove(USB34)
        self.assertEqual(desk.device.unplugged(),
                         [("music", "Out 1/2 (USB interface)"),
                          ("cue", "Out 3/4 (USB interface)")])
        self.assertEqual(desk.warnings, [])

    def test_the_system_default_is_never_unplugged(self):
        desk = _Desk()
        desk.choose("cartwall", SYSTEM_DEFAULT)
        self.assertEqual(desk.device.unplugged(), [])

    def test_pre_listen_on_the_music_card_would_be_refused(self):
        desk = _Desk()
        desk.choose("music", USB12)
        desk.choose("cue", USB12)
        self.assertTrue(desk.device.cue_on_music())

    def test_pre_listen_on_its_own_card_is_fine(self):
        desk = _Desk()
        desk.choose("music", USB12)
        desk.choose("cue", USB34)
        self.assertFalse(desk.device.cue_on_music())

    def test_a_missing_pre_listen_card_falls_back_onto_the_music(self):
        """Its fallback is the system default — which is the music's card when
        nothing else is chosen for the music."""
        desk = _Desk()
        desk.choose("cue", USB34)
        desk.devices.outputs.remove(USB34)
        self.assertTrue(desk.device.cue_on_music())
        self.assertEqual(desk.warnings, [])

    def test_pre_listen_same_as_the_music_is_off_not_refused(self):
        desk = _Desk()
        self.assertFalse(desk.device.cue_on_music())

    def test_pre_listen_same_as_the_music_shares_its_output(self):
        """Marcel: "ready check should warn when pre player is same output
        as main". Nothing chosen: 📚 and 🏆 previews play on the music's
        output, the other panes on the deck's player."""
        desk = _Desk()
        self.assertTrue(desk.device.cue_shares_music())
        desk.choose("cue", USB34)
        self.assertFalse(desk.device.cue_shares_music())
        self.assertEqual(desk.warnings, [])

    def _profile(self, desk, name):
        """Name the outputs chosen so far as profile `name` and make it active."""
        profiles.save_profile(desk.settings, name, dict(desk.settings["audio_outputs"]))

    def _rehearsal(self, desk):
        self._profile(desk, "Rehearsal")

    def test_a_rehearsal_profile_may_share_the_music_output(self):
        """Marcel: on Rehearsal everything is on the headphones, so pre-listen
        and music on one output is fine — on Main it is still warned about."""
        desk = _Desk()
        desk.choose("music", USB12)
        desk.choose("cue", USB12)
        self.assertTrue(desk.device.cue_on_music())
        self._rehearsal(desk)
        self.assertFalse(desk.device.cue_on_music())

    def test_a_rehearsal_profile_may_leave_pre_listen_on_the_music(self):
        desk = _Desk()
        self.assertTrue(desk.device.cue_shares_music())
        self._rehearsal(desk)
        self.assertFalse(desk.device.cue_shares_music())

    def test_main_still_warns_about_a_shared_output(self):
        desk = _Desk()
        self._profile(desk, "Main")
        self.assertTrue(desk.device.cue_shares_music())

    def test_main_still_warns_about_pre_listen_on_the_music_card(self):
        desk = _Desk()
        desk.choose("music", USB12)
        desk.choose("cue", USB12)
        self._profile(desk, "Main")
        self.assertTrue(desk.device.cue_on_music())

    def test_with_one_output_sharing_it_is_no_warning(self):
        desk = _Desk()
        desk.devices.outputs[:] = [SPEAKERS]
        self.assertFalse(desk.device.cue_shares_music())

    def test_with_one_output_there_is_nothing_to_refuse(self):
        """A laptop with only its speakers: there is no other card to
        choose, so pre-listen plays there and Ready? has nothing to say."""
        desk = _Desk()
        desk.devices.outputs[:] = [SPEAKERS]
        desk.choose("cue", SYSTEM_DEFAULT)
        self.assertTrue(desk.device.single_output())
        self.assertFalse(desk.device.cue_on_music())

    def test_several_outputs_are_not_one(self):
        self.assertFalse(_Desk().device.single_output())


class AnnouncerDeviceTest(_Test):
    """The recorded announcements' player is built on first use."""

    def setUp(self):
        from PySide6.QtMultimedia import QMediaDevices

        from player.audio.announce import DanceAnnouncer
        default = bytes(QMediaDevices.defaultAudioOutput().id())
        others = [d for d in QMediaDevices.audioOutputs()
                  if bytes(d.id()) != default]
        if not others:
            self.skipTest("needs a second audio output on this machine")
        self.dev = others[0]
        self.ann = DanceAnnouncer()

    def test_a_device_set_before_the_player_exists_is_used(self):
        self.ann.set_device(self.dev)
        self.ann._clip_engine()
        self.assertEqual(bytes(self.ann.clip_out.device().id()),
                         bytes(self.dev.id()))

    def test_a_device_set_afterwards_moves_it(self):
        self.ann._clip_engine()
        self.ann.set_device(self.dev)
        self.assertEqual(bytes(self.ann.clip_out.device().id()),
                         bytes(self.dev.id()))


class ChannelPairTest(_Test):
    """🔀 A source on Out 3/4 of one multichannel card."""

    def choose_pair(self, desk, source, dev, pair):
        desk.choose(source, dev)
        desk.settings["audio_outputs"][source]["pair"] = pair

    def test_the_wall_gets_its_pair(self):
        desk = _Desk()
        self.choose_pair(desk, "cartwall", USB12, 1)
        desk.device.sync()
        self.assertEqual((desk.voices.dev, desk.voices.pair), (USB12, 1))
        self.assertEqual(desk.device.pair("cartwall"), 1)

    def test_the_music_takes_its_pair_through_a_route(self):
        desk = _Desk()
        self.choose_pair(desk, "music", USB12, 1)
        desk.device.sync()
        [route] = desk.routes
        self.assertEqual((route.player, route.out), (desk.deck, desk.music))
        self.assertEqual((route.dev, route.pair), (USB12, 1))
        self.assertEqual(desk.music.moves, 0, "the route moves the output")
        self.assertEqual(desk.device.pair("music"), 1)

    def test_music_on_a_whole_device_builds_no_route(self):
        """Qt's own path, untouched, as long as no pair was ever chosen."""
        desk = _Desk()
        desk.choose("music", USB12)
        desk.device.sync()
        self.assertEqual(desk.routes, [])
        self.assertIs(desk.music.dev, USB12)

    def test_back_to_the_whole_device_goes_through_the_route(self):
        desk = _Desk()
        self.choose_pair(desk, "music", USB12, 1)
        desk.device.sync()
        desk.settings["audio_outputs"]["music"].pop("pair")
        desk.device.sync()
        [route] = desk.routes
        self.assertEqual((route.dev, route.pair), (USB12, 0))

    def test_the_sources_following_the_music_follow_its_pair(self):
        desk = _Desk()
        self.choose_pair(desk, "music", USB12, 1)
        desk.choose("announcer", USB34)
        desk.device.sync()
        self.assertEqual((desk.voices.dev, desk.voices.pair), (USB12, 1))
        self.assertEqual((desk.announcer.dev, desk.announcer.pair), (USB34, 0))

    def test_a_crossfade_puts_the_other_deck_on_the_pair(self):
        desk = _Desk()
        self.choose_pair(desk, "music", USB12, 1)
        desk.device.sync()
        other, other_out = _Player(), _Out(SPEAKERS)
        desk.device.swap_deck(other, other_out)
        self.assertEqual(len(desk.routes), 2)
        self.assertEqual((desk.routes[1].player, desk.routes[1].pair), (other, 1))
        desk.device.swap_deck(desk.deck, desk.music)
        self.assertEqual(len(desk.routes), 2, "each player keeps its route")

    def test_handing_the_card_back_goes_through_the_routes(self):
        desk = _Desk(voices=False, announcer=False)
        self.choose_pair(desk, "music", USB12, 1)
        desk.device.sync()
        spare, spare_out = _Player(), _Out(SPEAKERS)
        desk.device.swap_deck(spare, spare_out)
        desk.spare = (desk.deck, desk.music)   # the old deck is the tail now
        desk.device.release()
        self.assertTrue(all(r.released for r in desk.routes))
        desk.device.ensure()
        self.assertFalse(any(r.released for r in desk.routes))
        self.assertIsNone(spare.out, "a routed player never gets its output back")

    def test_pre_listen_on_the_music_pair_is_refused(self):
        desk = _Desk()
        self.choose_pair(desk, "music", USB12, 1)
        self.choose_pair(desk, "cue", USB12, 1)
        self.assertTrue(desk.device.cue_on_music())
        desk.settings["audio_outputs"]["cue"].pop("pair")
        self.assertFalse(desk.device.cue_on_music(), "Out 1/2 is not the music's")

    def test_pre_listen_on_a_pair_the_card_lacks_is_refused(self):
        """Review 2026-12-25 B6: Windows lists the music's card with two
        channels again. Out 3/4 is gone, the preview would play on the whole
        card, over the music."""
        desk = _Desk()
        desk.choose("music", USB12)
        self.choose_pair(desk, "cue", USB12, 1)
        with mock.patch.object(USB12, "channels", 2):
            self.assertTrue(desk.device.cue_on_music())
        self.assertFalse(desk.device.cue_on_music(), "Out 3/4 is back")

    def pre_listening(self, music_pair, cue_pair):
        """The music and a running pre-listen on two pairs of one card."""
        desk = _Desk()
        self.choose_pair(desk, "music", USB12, music_pair)
        self.choose_pair(desk, "cue", USB12, cue_pair)
        desk.device.sync()
        desk.device.cue = mock.Mock(path=Path("preview.mp3"), place=(USB12, cue_pair))
        return desk

    def test_a_running_pre_listen_stops_when_the_card_loses_the_pairs(self):
        for music_pair, cue_pair in ((0, 1), (1, 0)):
            with self.subTest(music=music_pair, cue=cue_pair):
                desk = self.pre_listening(music_pair, cue_pair)
                desk.device.on_outputs_changed()
                desk.device.cue.stop.assert_not_called()
                with mock.patch.object(USB12, "channels", 2):
                    desk.device.on_outputs_changed()
                desk.device.cue.stop.assert_called_once()
                self.assertIn("🎧", desk.warnings[-1])

    def test_a_pre_listen_whose_pair_is_refused_does_not_join_the_music(self):
        """The card is still listed with its pairs but does not open them:
        the preview would go on on the whole card, every time."""
        desk = self.pre_listening(0, 1)
        desk.device.cue.place = (USB12, 0)
        for _attempt in range(2):
            desk.device.cue.stop.reset_mock()
            desk.device._on_output_lost("cue")
            desk.device.cue.stop.assert_called_once()

    def test_a_refused_pre_listen_gets_its_eq_back(self):
        """The route dropped the EQ along with the pair."""
        desk = self.pre_listening(0, 1)
        desk.device.eq_sent["cue"] = ("band",)
        desk.device.cue.place = (USB12, 0)
        desk.device._on_output_lost("cue")
        self.assertNotIn("cue", desk.device.eq_sent)

    def test_music_whose_pair_is_refused_silences_the_pre_listen_there(self):
        """The mirror case: the music falls back onto the preview's Out 1/2,
        and a new preview would be under it too."""
        desk = self.pre_listening(1, 0)
        self.assertFalse(desk.device.cue_on_music())
        desk.routes[-1].pair = 0
        desk.device._on_output_lost("music")
        desk.device.cue.stop.assert_called_once()
        self.assertTrue(desk.device.cue_on_music())

    def test_a_running_pre_listen_counts_where_it_is_not_where_the_next_goes(self):
        desk = _Desk()
        desk.choose("music", USB34)
        desk.choose("cue", USB12)
        desk.device.sync()
        desk.device.cue = mock.Mock(path=Path("preview.mp3"), place=(USB12, 0))
        desk.choose("cue", USB34)
        desk.device.sync()
        desk.device.cue.stop.assert_not_called()
        desk.choose("music", USB12)
        desk.device.sync()
        desk.device.cue.stop.assert_called_once()

    def test_that_the_music_stopped_is_said_after_the_pre_listen(self):
        """The window has one toast: the last message is the one read."""
        desk = _Desk()
        desk.choose("music", USB12)
        desk.choose("cue", SPEAKERS)
        desk.device.sync()
        desk.device.cue = mock.Mock(path=Path("preview.mp3"), place=(SPEAKERS, 0))
        desk.device.cue.stop.side_effect = lambda: setattr(desk.device.cue, "path", None)
        desk.device.on_card_pulled = lambda card: desk.warnings.append("stopped") or True
        desk.devices.outputs.remove(USB12)
        desk.device.on_outputs_changed()
        self.assertEqual(desk.warnings[-1], "stopped")
        self.assertIn("🎧", desk.warnings[0])

    def test_a_pre_listen_whose_card_was_pulled_says_so(self):
        desk = _Desk()
        desk.choose("cue", USB12)
        desk.device.cue = mock.Mock(path=Path("preview.mp3"), place=(USB12, 0))
        desk.devices.outputs.remove(USB12)
        desk.device.on_outputs_changed()
        desk.device.cue.stop.assert_called_once()
        self.assertIn("not connected", desk.warnings[-1])

    def test_a_refused_pre_listen_beside_the_music_goes_on(self):
        """The music is on Out 3/4: the whole card's Out 1/2 is not its."""
        desk = self.pre_listening(1, 0)
        desk.device._on_output_lost("cue")
        desk.device.cue.stop.assert_not_called()

    def test_a_pair_that_comes_back_is_taken_again(self):
        desk = _Desk()
        self.choose_pair(desk, "cartwall", USB12, 1)
        with mock.patch.object(USB12, "channels", 2):
            desk.device.sync()
            self.assertEqual((desk.voices.dev, desk.voices.pair), (USB12, 0))
        desk.device.sync()
        self.assertEqual((desk.voices.dev, desk.voices.pair), (USB12, 1))

    def test_a_missing_card_is_no_pair(self):
        """The default it falls back to is another card: all of it."""
        desk = _Desk()
        self.choose_pair(desk, "announcer", USB34, 1)
        desk.devices.outputs.remove(USB34)
        desk.device.sync()
        self.assertEqual((desk.announcer.dev, desk.announcer.pair), (SPEAKERS, 0))

    def test_a_pair_change_on_the_same_card_is_applied(self):
        desk = _Desk()
        desk.choose("cartwall", USB12)
        desk.device.sync()
        before = desk.voices.moves
        self.choose_pair(desk, "cartwall", USB12, 1)
        desk.device.sync()
        desk.device.sync()
        self.assertEqual((desk.voices.pair, desk.voices.moves - before), (1, 1))

    def test_a_pre_listen_pair_is_not_on_the_music(self):
        desk = _Desk()
        desk.choose("music", USB12)
        self.choose_pair(desk, "cue", USB12, 1)
        self.assertFalse(desk.device.cue_on_music())
        desk.settings["audio_outputs"]["cue"].pop("pair")
        self.assertTrue(desk.device.cue_on_music())


class OutputBurstTest(_Test):
    """A sound card waking up says so a dozen times in three seconds: in a
    real session those lines were more than half of the log. The first one
    stands where it happened, the rest are counted; what the sources do
    does not change."""

    def setUp(self):
        self.desk = _Desk()
        self.device = self.desk.device

    def changes(self, n):
        with self.assertLogs("dancesport.gui.audio", level="INFO") as seen:
            log.info("-")   # assertLogs insists on one line, folded or not
            for _ in range(n):
                self.device.on_outputs_changed()
        return [r.getMessage() for r in seen.records if "🔊" in r.getMessage()]

    def closed(self):
        with self.assertLogs("dancesport.gui.audio", level="INFO") as seen:
            log.info("-")
            self.device._close_output_burst()
        return [r.getMessage() for r in seen.records if "🔊" in r.getMessage()]

    def test_a_burst_writes_its_first_line_only(self):
        self.assertEqual(len(self.changes(5)), 1)

    def test_its_end_says_how_many_were_folded(self):
        self.changes(5)
        lines = self.closed()
        self.assertEqual(len(lines), 1)
        self.assertIn("times: 4", lines[0])

    def test_a_single_change_needs_no_closing_line(self):
        self.changes(1)
        self.assertEqual(self.closed(), [])

    def test_the_next_burst_writes_again(self):
        self.changes(3)
        self.closed()
        self.assertEqual(len(self.changes(3)), 1)

    def test_the_timer_ends_the_burst(self):
        self.device.burst_timer.setInterval(1)
        self.changes(2)
        with self.assertLogs("dancesport.gui.audio", level="INFO") as seen:
            QTest.qWait(50)
        self.assertIn("times: 1", seen.records[0].getMessage())

    def test_a_burst_ends_after_its_window_even_if_it_goes_on(self):
        self.changes(1)
        self.assertEqual(self.device.burst_timer.interval(), 5000)
        self.assertTrue(self.device.burst_timer.isSingleShot())
        remaining = self.device.burst_timer.remainingTime()
        QTest.qWait(30)
        self.changes(1)
        self.assertLess(self.device.burst_timer.remainingTime(), remaining)

    def test_the_default_changing_is_never_folded(self):
        self.changes(1)
        self.desk.devices.default = USB12
        said = "\n".join(self.changes(1))
        self.assertIn("Default audio device changed", said)
        self.assertNotIn("Audio outputs changed", said)

    def test_every_change_still_moves_the_sources(self):
        with mock.patch.object(self.device, "sync") as sync:
            self.changes(4)
        self.assertEqual(sync.call_count, 4)

    def test_every_change_still_mutes_a_new_device(self):
        self.device.system_sounds = mock.Mock(active=True)
        with mock.patch.object(self.device, "hold_system_sounds") as hold:
            self.changes(4)
        self.assertEqual(hold.call_count, 4)


class MusicEqTest(_Test):
    """🎚 The EQ from the settings reaches the music on both decks, the
    announcer and the pre-listen, each through its own route."""

    def setUp(self):
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("QT_MEDIA_BACKEND", None)
        self.desk = _Desk()
        self.desk.announcer.set_eq = mock.Mock()
        self.spare_out = _Out(SPEAKERS)
        self.spare = _Player(self.spare_out)
        self.desk.spare = (self.spare, self.spare_out)

    def turn_on(self, source, gain=-6.0):
        cfg = equalizer.eq_of(self.desk.settings, source)
        cfg["on"] = True
        cfg["bands"][1]["gain"] = gain
        self.desk.settings = equalizer.with_eq(self.desk.settings, source, cfg)

    def bands(self, source):
        """What the route is given: every band, the low shelf as turned."""
        bands = eq.bands_for(self.desk.settings, source)
        shelf = next(b for b in bands if b.kind == "lowshelf")
        self.assertEqual(shelf.gain, equalizer.eq_of(self.desk.settings, source)["bands"][1]["gain"])
        self.assertNotEqual(shelf.gain, 0.0)
        return bands

    def route_of(self, player):
        return next(r for r in self.desk.routes if r.player is player)

    # ===== Acceptance criteria =====

    def test_the_music_eq_reaches_the_deck_and_the_spare(self):
        self.turn_on("music")
        self.desk.device.sync()
        self.assertEqual(self.route_of(self.desk.deck).eq, self.bands("music"))
        self.assertEqual(self.route_of(self.spare).eq, self.bands("music"))

    def test_the_announcer_and_the_cue_get_their_own_eq(self):
        self.desk.device.cue = mock.Mock(path=None)
        self.turn_on("announcer", -3.0)
        self.desk.device.sync()
        self.desk.announcer.set_eq.assert_called_once_with(
            self.bands("announcer"))
        self.desk.device.cue.set_eq.assert_not_called()   # still off: nothing to send

    def test_off_builds_no_route_for_the_music(self):
        self.desk.device.sync()
        self.assertEqual(self.desk.routes, [])
        self.desk.announcer.set_eq.assert_not_called()

    def test_an_apps_own_tempo_engine_takes_the_music_with_the_eq_off(self):
        """Marcel: the tempo engine for every music stream. The EQ path as it
        is (the bypass), so the app makes the tempo."""
        self.desk.settings["tapped_tempo_engine"] = "signalsmith"
        self.desk.device.sync()
        self.assertEqual(self.route_of(self.desk.deck).eq, ())
        self.assertEqual(self.route_of(self.spare).eq, ())

    # ===== Core behavior =====

    def test_a_crossfade_puts_the_eq_on_the_new_deck(self):
        self.turn_on("music")
        self.desk.device.sync()
        other_out = _Out(SPEAKERS)
        other = _Player(other_out)
        self.desk.device.swap_deck(other, other_out)
        self.assertEqual(self.route_of(other).eq, self.bands("music"))

    def test_turning_the_music_eq_off_hands_back_to_qt(self):
        self.turn_on("music")
        self.desk.device.sync()
        cfg = equalizer.eq_of(self.desk.settings, "music")
        cfg["on"] = False
        self.desk.settings = equalizer.with_eq(self.desk.settings, "music", cfg)
        self.desk.device.sync()
        self.assertIsNone(self.route_of(self.desk.deck).eq)

    def test_an_unchanged_eq_is_not_sent_again(self):
        self.turn_on("announcer")
        self.desk.device.sync()
        self.desk.device.sync()
        self.assertEqual(self.desk.announcer.set_eq.call_count, 1)

    def test_back_to_qt_hands_the_music_back(self):
        self.desk.settings["tapped_tempo_engine"] = "rubberband"
        self.desk.device.sync()
        self.desk.settings["tapped_tempo_engine"] = "qt"
        self.desk.device.sync()
        self.assertIsNone(self.route_of(self.desk.deck).eq)

    def test_the_eq_on_keeps_its_bands_under_an_apps_engine(self):
        self.desk.settings["tapped_tempo_engine"] = "signalsmith"
        self.turn_on("music")
        self.desk.device.sync()
        self.assertEqual(self.route_of(self.desk.deck).eq, self.bands("music"))

    def test_a_native_backend_has_no_eq(self):
        os.environ["QT_MEDIA_BACKEND"] = "windows"
        self.turn_on("music")
        self.desk.device.sync()
        self.assertEqual(self.desk.routes, [])

    # ===== Coverage and null checks =====

    def test_no_announcer_yet_is_skipped(self):
        self.desk.announcer = None
        self.turn_on("announcer")
        self.desk.device.sync()    # no error


class TempoEngineSyncTest(_Test):
    """The setting reaches the stretch engines on every sync."""

    def tearDown(self):
        stretch_engines.set_engine(stretch_engines.DEFAULT)

    # ===== Acceptance criteria =====

    def test_rubber_band_chosen_in_the_settings_is_used(self):
        desk = _Desk()
        desk.settings["tapped_tempo_engine"] = "rubberband"
        desk.device.sync()
        self.assertEqual(stretch_engines.chosen(), "rubberband")

    def test_qt_is_used_when_nothing_is_set(self):
        stretch_engines.set_engine("rubberband")
        _Desk().device.sync()
        self.assertEqual(stretch_engines.chosen(), "qt")


class RefusedCardTest(_Test):
    """A card refuses the EQ or the channel pair: PairRoute falls back to the
    whole device, and the next output event puts the source back."""

    def setUp(self):
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("QT_MEDIA_BACKEND", None)
        self.desk = _Desk()
        cfg = equalizer.eq_of(self.desk.settings, "music")
        cfg["on"] = True
        self.desk.settings = equalizer.with_eq(self.desk.settings, "music", cfg)
        self.desk.device.sync()
        self.now = 1000.0
        clock = mock.patch("player.audio.audio_device.time.monotonic", lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)

    def refuse(self, route):
        route.eq, route.pair = None, 0      # as PairRoute leaves itself
        route.on_gave_up()

    # ===== Acceptance criteria =====

    def test_the_music_eq_comes_back_with_the_next_output_change(self):
        route = self.desk.routes[0]
        self.assertIsNotNone(route.eq)
        self.refuse(route)
        self.assertEqual(len(self.desk.warnings), 1)
        self.assertIn(SPEAKERS.name, self.desk.warnings[0])
        self.desk.device.on_outputs_changed()
        self.assertIsNotNone(route.eq)

    def test_the_cartwalls_pair_comes_back_and_is_said_once_for_all_voices(self):
        self.desk.choose("cartwall", USB34)
        self.desk.settings["audio_outputs"]["cartwall"]["pair"] = 1
        self.desk.device.sync()
        moves = self.desk.voices.moves
        for _voice in range(8):
            self.desk.voices.on_output_lost()
        self.assertEqual(len(self.desk.warnings), 1)
        self.desk.device.sync()
        self.assertEqual(self.desk.voices.moves, moves + 1)
        self.assertEqual(self.desk.voices.pair, 1)

    # ===== Edge cases =====

    def test_a_card_that_refuses_again_at_once_is_left_alone(self):
        """A waking card reports a change every second, and off Windows a
        timer looks every two: each try is a gap in the music."""
        route = self.desk.routes[0]
        self.refuse(route)
        self.desk.device.sync()
        self.now += 1
        self.refuse(route)
        self.desk.device.sync()
        self.assertIsNone(route.eq)
        self.assertEqual(len(self.desk.warnings), 1)

    def test_a_card_that_refuses_again_much_later_is_tried_again(self):
        route = self.desk.routes[0]
        self.refuse(route)
        self.desk.device.sync()
        self.now += 3600
        self.refuse(route)
        self.desk.device.sync()
        self.assertIsNotNone(route.eq)
        self.assertEqual(len(self.desk.warnings), 2)

    # ===== The players that own their route =====

    def test_every_owner_passes_its_routes_refusal_on(self):
        from PySide6.QtWidgets import QWidget

        from player.audio.announce import DanceAnnouncer
        from player.audio.cart_voices import CartVoices
        from player.audio.cue_player import CuePlayer
        window = QWidget()
        self.addCleanup(window.deleteLater)
        voices, cue = CartVoices(window, voices=1), CuePlayer(window)
        announcer = DanceAnnouncer(window)
        announcer._clip_engine()
        for owner, route in ((voices, voices.pool[0].route), (cue, cue.route),
                             (announcer, announcer.clip_route)):
            with self.subTest(owner=type(owner).__name__):
                told = []
                owner.on_output_lost = lambda told=told: told.append(True)
                route._on_gave_up(route.asked_fmt, "the card did not open")
                self.assertEqual(told, [True])


if __name__ == "__main__":
    unittest.main(verbosity=2)
