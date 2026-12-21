"""🎛 Hardware controller, desk side: connecting, retrying, and what each
binding does to the desk."""
import os
import threading
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from planner.playing import cartwall as pc
from planner.playing import controller as pctl
from player.window import main_controller
from player.window.main_controller import ControllerMixin

# The actions that run a button of the player card.
CARD_ACTIONS = ("seek_start", "seek_back", "seek_fwd", "to_pause", "extend_pause",
                "loop", "tso", "tempo_pin")


class _FakeMidi:
    present = {"nanoKONTROL2"}
    opened = []

    def __init__(self, name, on_message):
        if name not in self.present:
            raise OSError(f"MIDI input not found: {name}")
        self.name = name
        self.on_message = on_message
        self.closed = False
        _FakeMidi.opened.append(self)

    def close(self):
        self.closed = True


class _Desk(QObject, ControllerMixin):
    def __init__(self, settings=None):
        super().__init__()
        self._settings = dict(settings or {})
        self._on_remote_command = mock.Mock()
        self._set_base_volume = mock.Mock()
        self._set_cart_volume = mock.Mock()
        self._set_desk_duck = mock.Mock()
        self._mix = mock.Mock(desk=1.0, cart=0.5)
        self.cartwall = None
        self._big_player = mock.Mock()
        self._focus_list = mock.Mock()
        self.play_panel = mock.Mock()

    def _acting_desk(self):
        return self   # the window and its one desk in one fake


class ControllerMixinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        _FakeMidi.opened = []
        _FakeMidi.present = {"nanoKONTROL2"}
        for target, value in (("midi_input.MidiInput", _FakeMidi),
                              ("midi_input.list_inputs", lambda: sorted(_FakeMidi.present)),
                              ("save_settings", mock.Mock())):
            patcher = mock.patch.object(
                main_controller if "." not in target else main_controller.midi_input,
                target.split(".")[-1], value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _desk(self, bindings=None, device="nanoKONTROL2"):
        desk = _Desk({"controller": {"kind": "midi", "device": device,
                                     "bindings": bindings or {}}})
        desk._init_controller()
        self.addCleanup(desk._controller_shutdown)
        return desk

    def _press(self, desk, cc, value=127):
        desk._emit_midi(desk.controller_hub(), 0xB0, cc, value)

    def _tick(self, desk):
        """One retry/watch tick, and its look at the device list finished."""
        desk.ctl_retry.timeout.emit()
        probe = desk.controller_hub().probe
        if probe is not None:
            probe.join(2.0)
        QApplication.processEvents()

    def test_no_device_chosen_nothing_opens(self):
        desk = _Desk()
        desk._init_controller()
        self.assertEqual(desk.controller_config(),
                         {"kind": "", "device": "", "profile": "", "bindings": {}})
        self.assertEqual(_FakeMidi.opened, [])
        self.assertFalse(desk.controller_status()[0])
        self.assertFalse(desk.ctl_retry.isActive())

    def test_the_chosen_device_opens_at_launch(self):
        desk = self._desk()
        self.assertEqual([m.name for m in _FakeMidi.opened], ["nanoKONTROL2"])
        self.assertEqual(desk.controller_status(), (True, "nanoKONTROL2"))

    def test_a_missing_device_is_retried_until_it_turns_up(self):
        _FakeMidi.present = set()
        desk = self._desk()
        connected, why = desk.controller_status()
        self.assertFalse(connected)
        self.assertIn("not found", why)
        self.assertTrue(desk.ctl_retry.isActive())
        _FakeMidi.present = {"nanoKONTROL2"}
        self._tick(desk)
        self.assertTrue(desk.controller_status()[0])
        self.assertTrue(desk.ctl_retry.isActive())     # now watching for an unplug

    def test_an_unplugged_device_is_noticed_and_comes_back(self):
        # Marcel: "why is unplugg not detected, can we not detect it" — no
        # backend reports a USB unplug, so the tick looks for it in the list.
        desk = self._desk()
        first = _FakeMidi.opened[0]
        self.assertTrue(desk.ctl_retry.isActive())
        news = mock.Mock()
        desk.controller_hub().changed.connect(news)
        _FakeMidi.present = set()
        self._tick(desk)
        connected, why = desk.controller_status()
        self.assertFalse(connected)
        self.assertIn("not found", why)
        self.assertTrue(first.closed)
        news.assert_called()
        self.assertTrue(desk.ctl_retry.isActive())
        _FakeMidi.present = {"nanoKONTROL2"}
        self._tick(desk)
        self.assertTrue(desk.controller_status()[0])
        self.assertEqual(len(_FakeMidi.opened), 2)

    def test_a_device_still_plugged_in_is_left_alone(self):
        desk = self._desk()
        self._tick(desk)
        self._tick(desk)
        self.assertEqual(len(_FakeMidi.opened), 1)
        self.assertFalse(_FakeMidi.opened[0].closed)
        self.assertTrue(desk.controller_status()[0])

    def test_an_unplugged_hid_device_is_noticed_too(self):
        # Its reader thread ends on the read error an unplug brings, so the
        # tick never runs the HID enumeration (about 250 ms on the GUI thread).
        hid_dev = mock.Mock(alive=True)
        hid_dev.name = "17cc:1500"
        plugged = [True]

        def open_hid(ident, on_report):
            if not plugged[0]:
                raise OSError(f"HID device not found: {ident}")
            return hid_dev

        enumerate_hid = mock.Mock(side_effect=AssertionError("enumerated on the tick"))
        with (mock.patch.object(main_controller.hid_input, "HidInput", open_hid),
              mock.patch.object(main_controller.hid_input, "list_devices", enumerate_hid)):
            desk = _Desk({"controller": {"kind": "hid", "device": "17cc:1500",
                                         "bindings": {}}})
            desk._init_controller()
            self.addCleanup(desk._controller_shutdown)
            self._tick(desk)
            hid_dev.close.assert_not_called()
            self.assertTrue(desk.controller_status()[0])
            hid_dev.alive = False
            plugged[0] = False
            self._tick(desk)
            hid_dev.close.assert_called_once_with()
            self.assertFalse(desk.controller_status()[0])

    def _hid_desk(self, plugged, opened):
        """A HID desk whose device is in the list while `plugged[0]`; every
        open is recorded in `opened` as (thread, device)."""

        def open_hid(ident, on_report):
            if not plugged[0]:
                raise OSError(f"HID device not found: {ident}")
            dev = mock.Mock(alive=True)
            dev.name = ident
            opened.append((threading.current_thread(), dev))
            return dev

        for name, value in (("HidInput", open_hid),
                            ("list_devices", lambda all_hid=False:
                             [("17cc:1500", "Traktor")] if plugged[0] else [])):
            patcher = mock.patch.object(main_controller.hid_input, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        desk = _Desk({"controller": {"kind": "hid", "device": "17cc:1500",
                                     "bindings": {}}})
        desk._init_controller()
        self.addCleanup(desk._controller_shutdown)
        return desk

    def test_a_replugged_hid_device_is_opened_off_the_gui_thread(self):
        # Opening a HID device enumerates and opens it, about 250 ms — on a
        # re-plug that is the probe thread's work, not the music's thread.
        plugged, opened = [False], []
        desk = self._hid_desk(plugged, opened)
        self.assertFalse(desk.controller_status()[0])
        plugged[0] = True
        self._tick(desk)
        self.assertEqual(desk.controller_status(), (True, "17cc:1500"))
        self.assertEqual(len(opened), 1)
        self.assertIsNot(opened[0][0], threading.main_thread())

    def test_a_late_open_for_a_device_no_longer_chosen_is_closed(self):
        plugged, opened = [False], []
        desk = self._hid_desk(plugged, opened)
        plugged[0] = True
        desk.ctl_retry.timeout.emit()
        desk.controller_hub().probe.join(2.0)
        desk._settings["controller"] = {"kind": "", "device": "", "bindings": {}}
        QApplication.processEvents()
        self.assertFalse(desk.controller_status()[0])
        opened[0][1].close.assert_called_once_with()

    def test_the_device_list_is_read_off_the_gui_thread(self):
        # Marcel: "can the check be not on the gui thread? we must make sure
        # that music playback is not interruppted"
        readers = []

        def list_inputs():
            readers.append(threading.current_thread())
            return sorted(_FakeMidi.present)

        desk = self._desk()
        with mock.patch.object(main_controller.midi_input, "list_inputs", list_inputs):
            self._tick(desk)
        self.assertTrue(readers)
        self.assertNotIn(threading.main_thread(), readers)

    def test_a_late_answer_for_another_device_is_ignored(self):
        desk = self._desk()
        desk.controller_hub().found.emit("someOtherDevice", False)
        QApplication.processEvents()
        self.assertTrue(desk.controller_status()[0])

    def test_a_new_mapping_is_saved_and_keeps_the_open_device(self):
        # #64: a mapping edit on the same device must not drop the connection.
        desk = self._desk()
        first = _FakeMidi.opened[0]
        desk.set_controller_config({"kind": "midi", "device": "nanoKONTROL2",
                                    "profile": "Mine", "bindings": {"next": "cc:0:44"}})
        self.assertFalse(first.closed)
        self.assertEqual(len(_FakeMidi.opened), 1)
        main_controller.save_settings.assert_called()
        self.assertEqual(desk._settings["controller"]["profile"], "Mine")
        self._press(desk, 44)
        desk._on_remote_command.assert_called_once_with("next", None)

    def test_the_nano_preset_drives_the_transport_once_per_press(self):
        desk = self._desk(pctl.PRESETS["Korg nanoKONTROL2"]["bindings"])
        self._press(desk, 41)           # PLAY
        self._press(desk, 41, 0)        # its release
        self._press(desk, 44)           # ▶▶
        self._press(desk, 42)           # STOP
        self.assertEqual(desk._on_remote_command.call_args_list,
                         [mock.call("toggle", None), mock.call("next", None),
                          mock.call("fade", None)])

    def test_the_fader_sets_the_music_volume(self):
        desk = self._desk({"volume": "cc:0:0"})
        self._press(desk, 0, 0)
        self._press(desk, 0, 127)
        self.assertEqual(desk._set_base_volume.call_args_list,
                         [mock.call(0.0), mock.call(1.0)])

    def test_nano_fader_2_sets_the_cartwall_volume(self):
        desk = self._desk(pctl.PRESETS["Korg nanoKONTROL2"]["bindings"])
        self._press(desk, 1, 0)
        self._press(desk, 1, 127)
        self.assertEqual(desk._set_cart_volume.call_args_list,
                         [mock.call(0.0), mock.call(1.0)])
        desk._set_base_volume.assert_not_called()

    def test_cartwall_volume_buttons_step_it(self):
        desk = self._desk({"cart_vol_up": "cc:0:64", "cart_vol_down": "cc:0:65"})
        self._press(desk, 64)
        self._press(desk, 65)
        self.assertEqual(desk._set_cart_volume.call_args_list,
                         [mock.call(0.5 + pctl.VOLUME_STEP),
                          mock.call(0.5 - pctl.VOLUME_STEP)])

    def test_the_nano_knob_above_fader_1_moves_the_tempo(self):
        desk = self._desk(pctl.PRESETS["Korg nanoKONTROL2"]["bindings"])
        self._press(desk, 16, 0)
        self._press(desk, 16, 127)
        self._press(desk, 16, 64)
        self.assertEqual(desk._big_player.set_tempo_from_knob.call_args_list,
                         [mock.call(-1.0), mock.call(1.0), mock.call(0.0)])

    def test_tempo_buttons_step_and_reset(self):
        desk = self._desk({"tempo_up": "cc:0:64", "tempo_down": "cc:0:65",
                           "tempo_reset": "cc:0:66"})
        for cc in (64, 65, 66):
            self._press(desk, cc)
        player = desk._big_player
        self.assertEqual(player.step_tempo.call_args_list,
                         [mock.call(True), mock.call(False)])
        player.reset_tempo.assert_called_once_with()

    def test_tempo_without_a_player_does_nothing(self):
        desk = self._desk({"tempo": "cc:0:16", "tempo_up": "cc:0:64"})
        desk._big_player = None
        self._press(desk, 16, 100)
        self._press(desk, 64)
        desk._on_remote_command.assert_not_called()

    def test_duck_steps_through_the_cards_three_states(self):
        """Marcel 2026-12-04: the desk's duck key goes full → duck → mute →
        full like the card's button, not on / off."""
        desk = self._desk({"duck": "cc:0:58"})
        desk._cycle_desk_duck = mock.Mock()
        self._press(desk, 58)
        self._press(desk, 58, 0)
        self._press(desk, 58)
        self.assertEqual(desk._cycle_desk_duck.call_count, 2)
        desk._set_desk_duck.assert_not_called()

    def test_crossfade_now_starts_the_crossfade(self):
        desk = self._desk({"xfade_now": "cc:0:59"})
        desk._crossfade_now = mock.Mock()
        self._press(desk, 59)
        desk._crossfade_now.assert_called_once_with()

    def test_crossfade_now_has_a_desk_key_and_no_controller_default(self):
        """Marcel: the controller's default layout stays as it is."""
        self.assertEqual(pctl.KEY_DEFAULTS["xfade_now"], "Ctrl+Shift+W")
        self.assertIn("xfade_now", pctl.KEY_ACTIONS)

    def test_a_pad_is_the_nth_cell_of_the_page_on_screen(self):
        desk = self._desk({"pad:2": "cc:0:33", "pad:3": "cc:0:34"})
        wall = mock.Mock()
        wall.grid.return_value = (2, 8)
        wall.current_page.return_value = 1
        wall.pages.return_value = [pc.Page(name="A", pads={}),
                                   pc.Page(name="B", pads={(0, 1): pc.CartPad(path="x.mp3")})]
        desk.cartwall = wall
        self._press(desk, 33)
        wall.play_pad.assert_called_once_with((1, 0, 1))
        self._press(desk, 34)           # (1, 0): an empty cell stays a hole
        wall.play_pad.assert_called_once()

    def test_a_focus_button_brings_its_list_in_front(self):
        desk = self._desk({"deck:2": "cc:0:41", "wish:3": "cc:0:42"})
        self._press(desk, 41)
        desk._focus_list.assert_called_once_with("deck", 2)
        self._press(desk, 42)
        desk._focus_list.assert_called_with("wish", 3)
        desk._on_remote_command.assert_not_called()

    def test_a_listener_takes_the_readings_instead_of_the_desk(self):
        desk = self._desk({"next": "cc:0:44"})
        heard = []
        desk.set_controller_listener(lambda c, v: heard.append((c, v)))
        self._press(desk, 44)
        self.assertEqual(heard, [("cc:0:44", 1.0)])
        desk._on_remote_command.assert_not_called()
        desk.set_controller_listener(None)
        self._press(desk, 44, 0)
        self._press(desk, 44)
        desk._on_remote_command.assert_called_once_with("next", None)

    def test_hid_the_first_report_is_the_resting_state(self):
        desk = self._desk({"next": "hid:1:2:0"}, device="")
        on_report = desk._hid_report_handler()
        on_report(bytes([1, 0, 1]))       # already held: baseline
        desk._on_remote_command.assert_not_called()
        on_report(bytes([1, 0, 0]))
        on_report(bytes([1, 0, 1]))
        desk._on_remote_command.assert_called_once_with("next", None)

    def test_hid_a_late_report_of_the_old_reader_is_no_baseline_for_the_new(self):
        """Each reader runs on its own thread. The last-report map was the
        window's, shared by every open: a report the old reader still
        delivered after a re-open became the new device's resting state, and
        the new device's first report fired a button nobody pressed."""
        handlers = []

        def open_hid(ident, on_report):
            handlers.append(on_report)
            dev = mock.Mock(alive=True)
            dev.name = ident
            return dev

        with mock.patch.object(main_controller.hid_input, "HidInput", open_hid):
            desk = _Desk({"controller": {"kind": "hid", "device": "17cc:1500",
                                         "bindings": {"next": "hid:1:2:0"}}})
            desk._init_controller()
            self.addCleanup(desk._controller_shutdown)
            desk._disconnect_controller()
            desk._connect_controller()
        old, new = handlers
        old(bytes([1, 0, 0]))       # the old reader, a moment late
        new(bytes([1, 0, 1]))       # the new device at rest, button held
        desk._on_remote_command.assert_not_called()



class ControllerActionTest(unittest.TestCase):
    """`_run_controller_action` called directly: the bound action, whatever
    control sent it. Pinned before the if-chain becomes a lookup table."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _desk(self):
        desk = _Desk()
        desk.cartwall = mock.Mock()
        return desk

    # ===== Acceptance criteria =====

    def test_the_card_transport_buttons_run_on_the_card(self):
        desk = self._desk()
        desk._run_controller_action("seek_start", 1.0)
        desk._run_controller_action("seek_back", 1.0)
        desk._run_controller_action("seek_fwd", 1.0)
        card = desk._big_player
        card.seek_to_start.assert_called_once_with()
        self.assertEqual(card.skip.call_args_list,
                         [mock.call(-10_000), mock.call(10_000)])
        desk._on_remote_command.assert_not_called()

    def test_the_card_pause_buttons_run_on_the_card(self):
        desk = self._desk()
        desk._run_controller_action("to_pause", 1.0)
        desk._run_controller_action("extend_pause", 1.0)
        desk._big_player.jump_to_pause.assert_called_once_with()
        desk._big_player.extend_pause.assert_called_once_with()
        desk._on_remote_command.assert_not_called()

    def test_the_loop_toggle_runs_on_the_card(self):
        desk = self._desk()
        desk._run_controller_action("loop", 1.0)
        desk._big_player.toggle_loop.assert_called_once_with()
        desk._on_remote_command.assert_not_called()

    def test_the_tempo_toggles_run_on_the_card(self):
        desk = self._desk()
        desk._run_controller_action("tso", 1.0)
        desk._run_controller_action("tempo_pin", 1.0)
        desk._big_player.toggle_tso.assert_called_once_with()
        desk._big_player.toggle_tempo_pin.assert_called_once_with()
        desk._on_remote_command.assert_not_called()

    def test_the_play_length_steps_click_the_panel_buttons(self):
        desk = self._desk()
        desk._run_controller_action("len_down", 1.0)
        desk._run_controller_action("len_up", 1.0)
        desk.play_panel.len_minus.click.assert_called_once_with()
        desk.play_panel.len_plus.click.assert_called_once_with()

    def test_auto_manual_is_the_phone_remote_switch(self):
        desk = self._desk()
        desk._run_controller_action("advance", 1.0)
        desk._on_remote_command.assert_called_once_with("advance", None)

    # ===== Core behavior =====

    def test_cart_page_buttons_turn_the_wall_page(self):
        desk = self._desk()
        desk._run_controller_action("cart_page_next", 1.0)
        desk._run_controller_action("cart_page_prev", 1.0)
        self.assertEqual(desk.cartwall.step_page.call_args_list,
                         [mock.call(1), mock.call(-1)])

    def test_a_page_key_shows_that_wall_page(self):
        desk = self._desk()
        desk._run_controller_action("cart_page:3", 1.0)
        desk.cartwall.show_page.assert_called_once_with(2)

    def test_volume_steps_move_from_the_current_level(self):
        desk = self._desk()
        desk._mix.base, desk._mix.cart = 0.5, 0.5
        desk._run_controller_action("vol_down", 1.0)
        desk._run_controller_action("cart_vol_up", 1.0)
        desk._set_base_volume.assert_called_once_with(0.5 - pctl.VOLUME_STEP)
        desk._set_cart_volume.assert_called_once_with(0.5 + pctl.VOLUME_STEP)

    def test_tempo_down_steps_the_tempo_down(self):
        desk = self._desk()
        desk._run_controller_action("tempo_down", 1.0)
        desk._big_player.step_tempo.assert_called_once_with(False)

    # ===== Coverage and null checks =====

    def test_cart_page_buttons_without_a_wall_do_nothing(self):
        desk = _Desk()
        desk._run_controller_action("cart_page_next", 1.0)   # no wall: no error

    def test_card_actions_without_a_card_do_nothing(self):
        desk = self._desk()
        desk._big_player = None
        for action in CARD_ACTIONS:
            with self.subTest(action=action):
                desk._run_controller_action(action, 1.0)   # no card: no error
        desk._on_remote_command.assert_not_called()

    def test_an_unknown_action_does_nothing(self):
        desk = self._desk()
        desk._run_controller_action("warp_drive", 1.0)
        desk._set_base_volume.assert_not_called()
        desk.cartwall.step_page.assert_not_called()


class HidInputAliveTest(unittest.TestCase):
    """The reader thread ends on a read error, the way hidapi reports an
    unplug, and `alive` says so."""

    def test_a_read_error_ends_the_reader(self):
        from shared.controllers import hid_input

        class _Dev:
            def open_path(self, path):
                pass

            def read(self, size, timeout):
                raise OSError("read error")

            def close(self):
                pass

        fake_hid = mock.Mock()
        fake_hid.enumerate.return_value = [
            {"vendor_id": 0x17CC, "product_id": 0x1500, "path": b"p", "usage_page": 0xFF01}]
        fake_hid.device = _Dev
        with mock.patch.object(hid_input, "hid", fake_hid):
            dev = hid_input.HidInput("17cc:1500", lambda report: None)
            dev._thread.join(timeout=2.0)
            self.assertFalse(dev.alive)
            dev.close()


if __name__ == "__main__":
    unittest.main()
