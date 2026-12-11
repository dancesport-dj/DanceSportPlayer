"""🎛 The controller's window: device, preset, profile files and learn."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QPushButton

from planner.playing import controller as pctl
from player.dialogs import controller_dialog
from player.dialogs.controller_dialog import ControllerDialog
from player.window.main_controller import ControllerHub
from shared import ask

DEVICES = [("midi", "nanoKONTROL2", "nanoKONTROL2"),
            ("hid", "17cc:1234", "Native Instruments Traktor (HID)")]


class _Host:
    """What the window asks of the main window, and nothing more."""

    def __init__(self, cfg=None):
        self.hub = ControllerHub()
        self.cfg = {"kind": "", "device": "", "profile": "", "bindings": {}, **(cfg or {})}
        self.listener = None
        self.saves = 0

    def controller_hub(self):
        return self.hub

    def controller_config(self):
        return {**self.cfg, "bindings": dict(self.cfg["bindings"])}

    def set_controller_config(self, cfg):
        self.cfg = {**cfg, "bindings": pctl.clean_bindings(cfg["bindings"])}
        self.saves += 1
        self.hub.changed.emit()

    def controller_status(self):
        return bool(self.cfg["device"]), self.cfg["device"] or "nothing chosen"

    def set_controller_listener(self, fn):
        self.listener = fn


class ControllerDialogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        patcher = mock.patch.object(controller_dialog, "controller_devices",
                                    return_value=list(DEVICES))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.dir = Path(tempfile.mkdtemp())
        patcher = mock.patch.object(controller_dialog, "profile_dir", return_value=self.dir)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _dlg(self, host):
        dlg = ControllerDialog(host)
        self.addCleanup(dlg.deleteLater)
        return dlg

    def _row(self, action):
        return pctl.ACTION_IDS.index(action)

    def _control_text(self, dlg, action):
        return dlg.table.item(self._row(action), 1).text()

    def test_every_action_has_a_row(self):
        dlg = self._dlg(_Host())
        self.assertEqual(dlg.table.rowCount(), len(pctl.ACTIONS))
        self.assertEqual(dlg.table.item(self._row("pad:16"), 0).text(),
                         "🎛  Cartwall pad 16")
        self.assertEqual(dlg.table.item(self._row("deck:3"), 0).text(),
                         "🎯  Focus playlist 3")
        self.assertEqual(dlg.table.item(self._row("wish:2"), 0).text(),
                         "🎯  Focus wishlist 2")

    def test_the_tso_row_names_the_rule_book_of_the_screen(self):
        """English dance terms say WDSF CR, as the card's own button does."""
        from planner import terms
        with mock.patch.object(terms, "english_terms", True):
            label = controller_dialog.action_label("tso")
        self.assertIn("WDSF CR", label)
        self.assertNotIn("TSO", label)
        self.assertIn("TSO", controller_dialog.action_label("tso"))

    def test_choosing_a_device_applies_it(self):
        host = _Host()
        dlg = self._dlg(host)
        dlg._on_device_chosen(2)        # 0 is "— none —"
        self.assertEqual((host.cfg["kind"], host.cfg["device"]), ("hid", "17cc:1234"))
        self.assertIn("Connected", dlg.status.text())

    def test_a_chosen_device_not_plugged_in_is_still_listed(self):
        dlg = self._dlg(_Host({"kind": "midi", "device": "Old box"}))
        self.assertIn("Old box", dlg.device.currentText())
        self.assertIn("not plugged in", dlg.device.currentText())

    def test_the_nano_preset_binds_and_picks_its_device(self):
        host = _Host()
        dlg = self._dlg(host)
        dlg._apply_preset("Korg nanoKONTROL2")
        self.assertEqual(host.cfg["profile"], "Korg nanoKONTROL2")
        self.assertEqual(host.cfg["device"], "nanoKONTROL2")
        self.assertEqual(host.cfg["bindings"]["toggle"], "cc:0:41")
        self.assertEqual(self._control_text(dlg, "toggle"), "CC 41 · ch 1")
        self.assertEqual(dlg.device.currentText(), "nanoKONTROL2")

    def test_learn_waits_for_the_press_then_binds(self):
        host = _Host({"bindings": {"toggle": "cc:0:41"}, "profile": "Korg nanoKONTROL2"})
        dlg = self._dlg(host)
        dlg.learn_btns["next"].click()
        self.assertIsNotNone(host.listener)
        self.assertIn("Press", self._control_text(dlg, "next"))
        host.listener("cc:0:44", 0.0)               # a release: not yet
        self.assertNotIn("next", host.cfg["bindings"])
        host.listener("cc:0:44", 1.0)
        self.assertEqual(host.cfg["bindings"]["next"], "cc:0:44")
        self.assertEqual(host.cfg["profile"], "")   # edited: no longer the preset
        self.assertFalse(dlg.learn_btns["next"].isChecked())
        host.listener("cc:0:44", 0.0)   # let go: no Shift pair, Learn is done
        self.assertIsNone(host.listener)

    def test_a_second_key_while_the_first_is_held_learns_the_pair(self):
        """Xone K3, 2026-12-11: "Ich will nicht die Shift Taste anlernen,
        sondern die Kombination z.B. Shift + Note 55"."""
        host = _Host({"bindings": {"toggle": "note:14:15"}})
        dlg = self._dlg(host)
        dlg.learn_btns["stop_all"].click()
        host.listener("note:14:15", 1.0)    # Shift down
        host.listener("note:14:55", 1.0)    # the key
        self.assertEqual(host.cfg["bindings"],
                         {"toggle": "note:14:15",       # Shift keeps its own
                          "stop_all": "note:14:15+note:14:55"})
        self.assertIsNone(host.listener)
        self.assertEqual(self._control_text(dlg, "stop_all"),
                         "Note 15 · ch 15 + Note 55 · ch 15")
        self.assertEqual(self._control_text(dlg, "toggle"), "Note 15 · ch 15")

    def test_a_fader_row_learns_no_pair(self):
        host = _Host()
        dlg = self._dlg(host)
        dlg.learn_btns["volume"].click()
        host.listener("cc:0:0", 0.3)
        self.assertEqual(host.cfg["bindings"], {"volume": "cc:0:0"})
        self.assertIsNone(host.listener)

    def test_learning_a_taken_control_moves_it(self):
        host = _Host({"bindings": {"toggle": "cc:0:41"}})
        dlg = self._dlg(host)
        dlg.learn_btns["fade"].click()
        host.listener("cc:0:41", 1.0)
        self.assertEqual(host.cfg["bindings"], {"fade": "cc:0:41"})
        # Said, not silent: the row that lost the control names who has it.
        self.assertEqual(self._control_text(dlg, "toggle"),
                         "⚠ moved to 🔉↓  Fade out now")

    def test_the_moved_note_goes_when_its_row_learns_again(self):
        host = _Host({"bindings": {"toggle": "cc:0:41"}})
        dlg = self._dlg(host)
        dlg.learn_btns["fade"].click()
        host.listener("cc:0:41", 1.0)
        dlg.learn_btns["toggle"].click()
        host.listener("cc:0:42", 1.0)
        self.assertEqual(self._control_text(dlg, "toggle"), "CC 42 · ch 1")

    def test_a_fader_learns_even_from_its_bottom(self):
        host = _Host()
        dlg = self._dlg(host)
        dlg.learn_btns["volume"].click()
        host.listener("cc:0:0", 0.1)
        self.assertEqual(host.cfg["bindings"], {"volume": "cc:0:0"})

    def test_a_knob_turned_for_a_button_is_not_learned(self):
        host = _Host()
        dlg = self._dlg(host)
        dlg.learn_btns["next"].click()
        for step in range(60, 128, 4):
            host.listener("cc:0:16", step / 127)
        host.listener("cc:0:16", 1.0)
        self.assertEqual(host.cfg["bindings"], {})
        host.listener("cc:0:44", 1.0)
        self.assertEqual(host.cfg["bindings"], {"next": "cc:0:44"})

    def test_a_button_pressed_for_the_volume_is_not_learned(self):
        host = _Host()
        dlg = self._dlg(host)
        dlg.learn_btns["volume"].click()
        host.listener("cc:0:41", 1.0)
        host.listener("cc:0:41", 0.0)
        self.assertEqual(host.cfg["bindings"], {})
        host.listener("cc:0:0", 0.3)
        self.assertEqual(host.cfg["bindings"], {"volume": "cc:0:0"})

    def test_hid_a_button_learns_a_bit_not_the_byte(self):
        host = _Host()
        dlg = self._dlg(host)
        dlg.learn_btns["next"].click()
        host.listener("hid:1:4", 1.0)
        self.assertEqual(host.cfg["bindings"], {})
        host.listener("hid:1:4:3", 1.0)
        self.assertEqual(host.cfg["bindings"], {"next": "hid:1:4:3"})

    def test_learn_again_or_closing_cancels(self):
        host = _Host()
        dlg = self._dlg(host)
        dlg.learn_btns["next"].click()
        dlg.learn_btns["next"].click()
        self.assertIsNone(host.listener)
        dlg.learn_btns["prev"].click()
        dlg.reject()
        self.assertIsNone(host.listener)
        self.assertEqual(host.cfg["bindings"], {})

    def test_a_window_that_goes_with_settings_stops_learning(self):
        """Full review 2026-11-11 #5: opened from ⚙ Settings, the window is
        deleted along with it, never closed. Learn kept every reading of the
        desk for a window that was gone, so no button worked any more."""
        from PySide6.QtCore import QEvent
        from PySide6.QtWidgets import QDialog
        host = _Host()
        settings = QDialog()
        dlg = ControllerDialog(host, parent=settings)
        dlg.show()
        dlg.learn_btns["next"].click()
        self.assertIsNotNone(host.listener)
        settings.deleteLater()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertIsNone(host.listener)

    def test_clear_unbinds(self):
        host = _Host({"bindings": {"toggle": "cc:0:41", "next": "cc:0:44"}})
        dlg = self._dlg(host)
        dlg._clear("toggle")
        self.assertEqual(host.cfg["bindings"], {"next": "cc:0:44"})

    def test_save_then_load_a_profile(self):
        host = _Host({"device": "nanoKONTROL2", "kind": "midi",
                      "bindings": {"toggle": "cc:0:41"}})
        dlg = self._dlg(host)
        path = str(self.dir / "Evening.json")
        with mock.patch.object(ask, "save_file",
                               return_value=path):
            dlg._save_profile()
        self.assertEqual(host.cfg["profile"], "Evening")
        dlg._clear("toggle")
        with mock.patch.object(ask, "open_file",
                               return_value=path):
            dlg._load_profile()
        self.assertEqual(host.cfg["bindings"], {"toggle": "cc:0:41"})
        self.assertEqual(host.cfg["profile"], "Evening")

    def test_the_suggested_file_name_is_one_windows_can_save(self):
        """Review 2026-11-29: a HID name like "Pult: MIDI" went into the
        suggested name, and Windows writes "a:b.json" into a hidden stream
        of a file "a" instead."""
        host = _Host({"device": 'DJ Pult: MIDI 1/2 "rot"?', "kind": "midi",
                      "bindings": {}})
        dlg = self._dlg(host)
        with mock.patch.object(ask, "save_file", return_value="") as asked:
            dlg._save_profile()
        self.assertEqual(Path(asked.call_args.args[2]).name,
                         "DJ Pult_ MIDI 1_2 _rot__.json")

    def test_a_broken_profile_file_is_refused_with_a_message(self):
        host = _Host({"bindings": {"toggle": "cc:0:41"}})
        dlg = self._dlg(host)
        bad = self.dir / "bad.json"
        bad.write_text("nope", encoding="utf-8")
        with mock.patch.object(ask, "open_file",
                               return_value=str(bad)), \
             mock.patch.object(ask, "warn") as warn:
            dlg._load_profile()
        warn.assert_called_once()
        self.assertEqual(host.cfg["bindings"], {"toggle": "cc:0:41"})

    def test_the_last_reading_names_its_action(self):
        host = _Host({"bindings": {"next": "cc:0:44"}})
        dlg = self._dlg(host)
        host.hub.control.emit("cc:0:44", 1.0)
        self.assertIn("Next title", dlg.last.text())
        host.hub.control.emit("cc:0:9", 0.5)
        self.assertIn("not bound", dlg.last.text())

    def test_the_last_reading_with_shift_held_names_the_pair(self):
        """2026-12-11: with a Shift pair learned, the line named only the
        bare key, as if the pair did nothing."""
        host = _Host({"bindings": {"stop_all": "note:14:15+note:14:55",
                                   "next": "note:14:55", "prev": "note:14:56",
                                   "volume": "cc:14:0"}})
        dlg = self._dlg(host)
        host.hub.control.emit("note:14:15", 1.0)   # Shift held
        host.hub.control.emit("note:14:55", 1.0)
        self.assertIn("Note 15 · ch 15 + Note 55 · ch 15", dlg.last.text())
        self.assertIn("Stop all music", dlg.last.text())
        host.hub.control.emit("note:14:56", 1.0)   # no pair: nothing runs
        self.assertIn("not bound", dlg.last.text())
        host.hub.control.emit("cc:14:0", 0.4)      # a fader moves as ever
        self.assertIn("Music volume", dlg.last.text())
        host.hub.control.emit("note:14:15", 0.0)   # Shift let go
        host.hub.control.emit("note:14:55", 1.0)
        self.assertIn("Next title", dlg.last.text())


    def test_a_reopened_window_hears_the_desk_again(self):
        """#33: closing it disconnected the hub, and the main window only ever
        calls show() on the same instance, so it stayed deaf after the first
        close: a frozen status and a last reading that never moved."""
        host = _Host({"bindings": {"next": "cc:0:44"}})
        dlg = self._dlg(host)
        dlg.show()
        dlg.close()
        dlg.show()
        host.hub.control.emit("cc:0:44", 1.0)
        self.assertIn("Next title", dlg.last.text())
        host.cfg["device"] = "nanoKONTROL2"
        host.hub.changed.emit()
        self.assertIn("Connected", dlg.status.text())

    def test_a_closed_window_listens_to_nothing(self):
        host = _Host({"bindings": {"next": "cc:0:44"}})
        dlg = self._dlg(host)
        dlg.show()
        dlg.close()
        host.hub.control.emit("cc:0:44", 1.0)
        self.assertNotIn("Next title", dlg.last.text())

    def test_a_learning_button_says_how_to_stop(self):
        dlg = self._dlg(_Host())
        btn = dlg.learn_btns["next"]
        btn.click()
        self.assertEqual(btn.text(), "Cancel")
        btn.click()
        self.assertEqual(btn.text(), "Learn")

    def test_x_while_learning_stops_it_and_keeps_the_binding(self):
        host = _Host({"bindings": {"next": "cc:0:44"}})
        dlg = self._dlg(host)
        dlg.learn_btns["next"].click()
        dlg.clear_btns["next"].click()
        self.assertIsNone(host.listener)
        self.assertFalse(dlg.learn_btns["next"].isChecked())
        self.assertEqual(host.cfg["bindings"], {"next": "cc:0:44"})
        self.assertEqual(self._control_text(dlg, "next"), "CC 44 · ch 1")

    def test_x_on_another_row_stops_learning_too(self):
        host = _Host({"bindings": {"toggle": "cc:0:41"}})
        dlg = self._dlg(host)
        dlg.learn_btns["next"].click()
        dlg.clear_btns["toggle"].click()
        self.assertIsNone(host.listener)
        self.assertEqual(host.cfg["bindings"], {})

    def test_the_volume_steps_show_the_fader_does_their_job(self):
        """The nano preset puts the volume on fader 1 and no button on 🔼/🔽:
        an empty cell would read as if nothing set the volume."""
        host = _Host()
        dlg = self._dlg(host)
        dlg._apply_preset("Korg nanoKONTROL2")
        for action in ("vol_up", "vol_down"):
            with self.subTest(action=action):
                text = self._control_text(dlg, action)
                self.assertIn("fader", text)
                self.assertIn("CC 0 · ch 1", text)
        self.assertNotIn("vol_up", host.cfg["bindings"], "only shown, not bound")

    def test_a_volume_step_of_its_own_shows_its_own_control(self):
        dlg = self._dlg(_Host({"bindings": {"volume": "cc:0:0",
                                            "vol_up": "cc:0:20"}}))
        self.assertEqual(self._control_text(dlg, "vol_up"), "CC 20 · ch 1")
        self.assertIn("fader", self._control_text(dlg, "vol_down"))

    def test_without_a_fader_the_steps_stay_empty(self):
        dlg = self._dlg(_Host())
        self.assertEqual(self._control_text(dlg, "vol_up"), "")

    def test_presets_shows_one_arrow_not_two(self):
        # Marcel: "why has presets two errors down" — the caption's ▾ and
        # the menu indicator Qt draws for setMenu() sat side by side.
        dlg = self._dlg(_Host())
        btn = next(b for b in dlg.findChildren(QPushButton)
                   if b.text().startswith("Presets"))
        self.assertTrue(btn.text().endswith("▾"))
        self.assertIn("::menu-indicator", btn.styleSheet())
        self.assertIn("image: none", btn.styleSheet())

if __name__ == "__main__":
    unittest.main()
