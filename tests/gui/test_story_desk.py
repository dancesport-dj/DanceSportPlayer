#!/usr/bin/env python3
"""User stories: the ways to the desk that are not its mouse, and the screen
the hall looks at.

Guards, on the real MainWindow:
- a key of a macro keypad taught to ⏭ in the ⌨ Keys window works, the old key
  no more, and a key that is taken says so;
- a MIDI controller: chosen, taught by pressing its controls, unplugged in the
  evening and plugged in again (🎛 hardware controller);
- the phone reaches the desk through the 🌐 Cloudflare tunnel, and on the
  Wi-Fi alone once the tunnel ends;
- the 🕒 running order on the presenter screen: typed, seen while typed,
  saved, on a clock that runs late;
- a presenter theme tried on the open screen, taken back, and one's own;
- the guests' QR code on the presenter screen follows the event code.
"""

import os
import subprocess
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from PySide6.QtCore import Qt, QTime
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QPushButton,
    QTableWidgetItem,
)

from player.dialogs.controller_dialog import ControllerDialog
from player.dialogs.remote_dialog import qr_pixmap
from player.presenter import presenter_widgets, timetable, timetable_dialog
from player.window import main_guest, main_presenter
from player.window.main_guest import guest_qr_url
from shared.controllers import midi_input
from shared.remote import tunnel
from shared.remote.remote_server import PIN_HEADER
from tests.gui.monkey_support import needs_audio_device

# story_support before the app modules: it points the app's state files at a
# temp folder first.
from tests.gui.story_support import Phone, StoryDesk, clock_at

KORG = "nanoKONTROL2"
PUBLIC = "https://quiet-waltz.trycloudflare.com"


class UsbPort:
    """A USB port with a MIDI controller to plug in: `plugged` is what the
    system lists, `send` what the controller's keys say."""

    def __init__(self):
        self.plugged = [KORG]
        self.open: list = []

    def connect(self, name, on_message):
        if name not in self.plugged:
            raise OSError(f"MIDI input not found: {name}")
        device = SimpleNamespace(name=name, on_message=on_message)
        device.close = lambda: self.open.remove(device)
        self.open.append(device)
        return device

    def send(self, *message):
        for device in list(self.open):
            device.on_message(*message)

    def press(self, note: int):
        self.send(0x90, note, 100)
        self.send(0x80, note, 0)

    def move_fader(self, number: int, *values):
        for value in values:
            self.send(0xB0, number, value)


class Cloudflared:
    """The cloudflared process, without the program and the internet: `says`
    is a line it prints, `ends` its end."""

    def __init__(self, argv, **_kw):
        self.argv = argv
        out, self.pipe = os.pipe()
        self.stdout = os.fdopen(out, "rb")
        self.over = threading.Event()
        self.code = None

    def says(self, line: str):
        os.write(self.pipe, line.encode("utf-8") + b"\n")

    def ends(self, code: int):
        if self.code is None:
            self.code = code
            self.over.set()
            os.close(self.pipe)

    def poll(self):
        return self.code

    def wait(self, _timeout=None):
        self.over.wait()
        return self.code

    def terminate(self):
        self.ends(1)

    kill = terminate


class DeskStoryTest(StoryDesk):
    """Keys, controller, phone and the hall's screen."""

    def presenter(self):
        self.click(self.panel.presenter_btn)
        self.assertTrue(self.win.presenter.isVisible())
        return self.win.presenter

    def in_settings(self, op, act):
        """📝 Planning, ⚙ Settings, `act(dlg)`, OK, and back to ▶ Playing."""
        self.click(self.win.mode_plan_btn)
        self.edit_settings(op, act)
        self.click(self.win.mode_play_btn)

    def press(self, dlg, text: str):
        """The dialog's button that reads `text`."""
        self.click(next(b for b in dlg.findChildren(QPushButton) if b.text() == text))

    # ===== Acceptance criteria =====

    @needs_audio_device
    def test_a_key_of_my_keypad_moves_the_evening_on(self):
        """As a DJ I teach ⏭ a key of my macro keypad: a key another action
        has is named at once, mine works and the one it had is free."""
        def teach(dlg):
            picker, = dlg.desk.pickers["next"]
            warning, = dlg.desk.warnings["next"]
            self.click(picker.learn)
            self.key(Qt.Key.Key_P, Qt.KeyboardModifier.ControlModifier
                     | Qt.KeyboardModifier.ShiftModifier, widget=picker.edit)
            self.assertNotEqual(warning.text(), "", "⏯ has that key: nobody said so")
            self.click(picker.learn)
            self.key(Qt.Key.Key_F14, widget=picker.edit)
            self.assertEqual(warning.text(), "")
            self.press(dlg, "OK")

        def settings(dlg):
            op.answer(self.titled("⌨  Keys"), teach)
            self.press(dlg, "⌨  Keys…")

        with self.clicking() as op:
            first, second, third = self.open_evening()[:3]
            self.auto(False)
            self.in_settings(op, settings)
            self.start(first)
            self.at_the_keyboard()
            self.key(Qt.Key.Key_F14, widget=self.win)
            self.heard(second)
            self.key(Qt.Key.Key_Right, Qt.KeyboardModifier.ControlModifier
                     | Qt.KeyboardModifier.ShiftModifier, widget=self.win)
            self.key(Qt.Key.Key_F14, widget=self.win)
            self.heard(third)

    @needs_audio_device
    def test_the_controller_runs_the_desk_and_comes_back_after_a_pulled_plug(self):
        """As a DJ I plug in a MIDI controller, choose it and teach it: this
        button is ⏭, this fader the volume. Its plug is pulled: the window
        says so, and plugged in again it works as before."""
        usb = UsbPort()

        def teach(settings):
            self.press(settings, "🎛  Set up…")
            dlg = settings.findChild(ControllerDialog)
            dlg.device.setCurrentIndex(dlg.device.findText(KORG))
            dlg.device.activated.emit(dlg.device.currentIndex())
            self.assertIn(f"● Connected — {KORG}", dlg.status.text())
            self.click(dlg.learn_btns["next"])
            usb.press(58)
            self.until(lambda: dlg.learning is None, "⏭ learned nothing")
            self.click(dlg.learn_btns["volume"])
            usb.move_fader(7, 0, 40, 127)
            self.until(lambda: dlg.learning is None, "the volume learned nothing")
            self.press(dlg, "Close")

        with self.clicking() as op, \
                mock.patch.object(midi_input, "list_inputs", lambda: list(usb.plugged)), \
                mock.patch.object(midi_input, "MidiInput", usb.connect):
            first, second, third = self.open_evening()[:3]
            self.auto(False)
            self.in_settings(op, teach)
            badge = self.win.controller_hub().badge
            self.assertTrue(badge.isVisible())
            self.start(first)
            usb.press(58)
            self.heard(second)
            usb.move_fader(7, 64, 32)
            self.until(lambda: abs(self.level() - 32 / 127) < 0.01,
                       lambda: f"the fader is at a quarter, the music at {self.level()}")

            usb.plugged = []
            self.win.ctl_retry.timeout.emit()     # its look at the USB list, every 3 s
            self.until(lambda: not badge.isVisible(), "an unplugged controller shows as there")
            self.assertEqual(usb.open, [])
            self.assertTrue(self.running(self.desk.player), "the plug stopped the music")
            usb.plugged = [KORG]
            self.win.ctl_retry.timeout.emit()
            self.until(badge.isVisible, "the controller did not come back")
            usb.press(58)
            self.heard(third)

    @needs_audio_device
    def test_the_phone_reaches_the_desk_over_mobile_data(self):
        """As a DJ whose phone gets no Wi-Fi I switch the 📱 remote to the
        tunnel: the window waits for the address, then shows it, and the phone
        runs the desk through it, with the longer PIN. When the tunnel ends,
        the window says so and shows the Wi-Fi address again."""
        started: list[Cloudflared] = []

        def popen(argv, **kw):
            started.append(Cloudflared(argv, **kw))
            return started[-1]
        programs = SimpleNamespace(
            Popen=popen, PIPE=subprocess.PIPE, DEVNULL=subprocess.DEVNULL,
            STDOUT=subprocess.STDOUT, TimeoutExpired=subprocess.TimeoutExpired)
        with self.clicking(), self.servers_on_loopback(), \
                mock.patch.object(tunnel, "subprocess", programs), \
                mock.patch.object(tunnel, "_tie_to_app", lambda _proc: None), \
                mock.patch.object(tunnel, "find_cloudflared", lambda: self.out / "cloudflared"), \
                mock.patch.object(tunnel, "_address_of", side_effect=TimeoutError):
            first, second = self.open_evening()[:2]
            self.start(first)
            self.win.set_remote_running(True)
            self.click(self.win.remote_badge)
            dlg = self.win.remote_dlg
            self.assertTrue(dlg.isVisible())
            dlg.mode.setCurrentIndex(dlg.mode.findData("tunnel"))
            self.assertIn("waiting for Cloudflare", dlg.status.text())
            self.assertIn("Connecting", dlg.qr.text())
            server = self.win.remote
            process, = started
            self.assertIn(f"http://127.0.0.1:{server.port}", process.argv)
            pin = self.win._settings["remote_pin"]
            self.assertEqual(len(pin), 8)
            phone = Phone(server.port, {"Host": PUBLIC.split("//")[1], PIN_HEADER: pin,
                                        "CF-Connecting-IP": "203.0.113.9"})
            self.assertEqual(phone.call("GET", "/api/state")[0], 403)

            process.says(f"INF |  {PUBLIC}  |")
            self.until(lambda: PUBLIC in dlg.link.text(), "the address never came")
            self.assertFalse(dlg.qr.pixmap().isNull(), "no code to scan")
            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "next"})[0], 204)
            self.heard(second)

            process.ends(3)
            self.until(lambda: PUBLIC not in dlg.link.text(), "a dead address on show")
            self.assertIn("The tunnel ended (exit code 3)", dlg.log.toPlainText())
            self.assertEqual(phone.call("GET", "/api/state")[0], 403)
            self.assertEqual(Phone(server.port, {PIN_HEADER: pin}).json("/api/state")[0], 200)
            dlg.mode.setCurrentIndex(dlg.mode.findData("wifi"))
            dlg.close()

    def test_the_running_order_stands_on_the_hall_screen(self):
        """As a DJ I type the evening's programme: the open screen shows it
        while I type, Cancel takes it off, Save keeps it. T brings it up, the
        line the clock is at stands out, and when the evening runs late I set
        the clock back."""
        programme = [("19:20", "Reception"), ("20:00", "Dinner"), ("21:50", "Opening dance")]

        def type_it(dlg):
            while dlg.table.rowCount():
                self.press(dlg, "✖  Remove")
            for row, (at, what) in enumerate(programme):
                self.press(dlg, "➕  Add")
                dlg.table.setItem(row, 0, QTableWidgetItem(at))
                dlg.table.setItem(row, 2, QTableWidgetItem(what))
            self.assertEqual(self.on_the_programme(), [what for _at, what in programme],
                             "the screen does not follow the typing")

        def typed_and_dropped(dlg):
            type_it(dlg)
            self.press(dlg, "Cancel")

        def typed_and_kept(dlg):
            type_it(dlg)
            self.press(dlg, "Save")

        def running_late(dlg):
            self.tick(dlg.now_check)
            dlg.now_time.setTime(QTime(19, 40))
            self.press(dlg, "Save")

        def edit(act):
            op.answer(self.titled("🕒 Timetable"), act)
            self.click(self.panel.timetable_btn)
            self.until(lambda: not op.script, "🕒 never opened")

        for module in (presenter_widgets, timetable, timetable_dialog, main_presenter):
            p = mock.patch.object(module, "datetime", clock_at(20, 20))
            p.start()
            self.addCleanup(p.stop)
        with self.clicking() as op:
            self.open_evening()
            screen = self.presenter()
            edit(typed_and_dropped)
            self.assertEqual(self.on_the_programme(), [], "a cancelled draft stays up")
            edit(typed_and_kept)
            QTest.keyClick(screen, Qt.Key.Key_T)
            page = screen.time_page
            self.until(lambda: screen.stack.currentWidget() is page, "T brought nothing up")
            self.assertEqual(self.on_the_programme(), [what for _at, what in programme])
            self.assertEqual(self.stands_out(), "Dinner")

            edit(running_late)
            self.assertEqual(self.stands_out(), "Reception")
            QTest.keyClick(screen, Qt.Key.Key_T)
            self.until(lambda: screen.stack.currentWidget() is not page,
                       "T did not go back to the music")

            # Closed for the speech and opened again, it still runs late.
            self.click(self.panel.presenter_btn)
            self.until(lambda: self.win.presenter is None, "the hall screen stays open")
            screen = self.presenter()
            QTest.keyClick(screen, Qt.Key.Key_T)
            self.until(lambda: screen.stack.currentWidget() is screen.time_page,
                       "T brought nothing up the second time")
            self.assertEqual(self.stands_out(), "Reception", "the late clock is forgotten")

    def on_the_programme(self) -> list[str]:
        """The lines of the running order on the screen."""
        return [what.full_text() for row, _t, what, _n in self.win.presenter.time_page.rows
                if not row.isHidden()]

    def stands_out(self) -> str:
        """The line in the accent colour, "" for none."""
        page = self.win.presenter.time_page
        return next((what.full_text() for _r, time, what, _n in page.rows
                     if page.theme.up in time.styleSheet()), "")

    # ===== Core behavior =====

    def test_the_hall_screen_wears_the_theme_i_pick(self):
        """As a DJ at a wedding I try the light theme on the open screen:
        Cancel puts the black one back, OK keeps the light one. I save it as
        my own under a name, and a screen opened later wears it."""
        def pick(key):
            def act(dlg):
                combo = dlg.presenter_theme_combo
                combo.setCurrentIndex(combo.findData(key))
                self.assertEqual(self.ground(), "#f2f0e6", "the open screen does not show it")
            return act

        def cancelled(dlg):
            pick("light")(dlg)
            self.press(dlg, "Cancel")

        def my_own(dlg):
            def name_it(editor):
                self.type_name(editor.name, "Anna and Ben")
                self.press(editor, "Save")
            op.answer(self.titled("🖥  Presenter theme"), name_it)
            self.click(dlg.presenter_theme_new)
            self.assertEqual(dlg.presenter_theme_combo.currentText(), "Anna and Ben")

        with self.clicking() as op:
            self.open_evening()
            screen = self.presenter()
            self.assertEqual(self.ground(), "#000000")
            self.click(self.win.mode_plan_btn)
            self.edit_settings(op, cancelled, ok=False)
            self.assertEqual(self.ground(), "#000000", "Cancel left the light theme up")
            self.edit_settings(op, pick("light"))
            self.assertEqual(self.ground(), "#f2f0e6")
            self.edit_settings(op, my_own)
            QTest.keyClick(screen, Qt.Key.Key_Escape)
            self.until(lambda: self.win.presenter is None, "Esc left the screen up")
            self.click(self.win.mode_play_btn)
            self.assertEqual(self.presenter().theme.label, "Anna and Ben")
            self.assertEqual(self.ground(), "#f2f0e6")

    def ground(self) -> str:
        """The colour the presenter screen is painted on."""
        screen = self.win.presenter
        return screen.grab().toImage().pixelColor(2, screen.height() // 2).name()

    def type_name(self, field, text: str):
        field.setFocus()
        field.selectAll()
        QTest.keyClicks(field, text)

    def test_the_guests_scan_the_code_from_the_hall_screen(self):
        """As a DJ I open the guest requests: the hall screen shows the code
        that leads to the page. A new event code changes it, the switch takes
        it off, and so does Stop."""
        def code_for(link):
            return qr_pixmap(link, 1).toImage()

        def on_screen():
            screen = self.win.presenter
            return None if screen.qr_card.isHidden() else screen.qr_modules.toImage()

        with self.clicking(), self.servers_on_loopback(), \
                mock.patch.object(main_guest, "remote_urls",
                                  lambda port: [f"http://127.0.0.1:{port}"]):
            self.open_evening()
            self.presenter()
            self.assertIsNone(on_screen())
            desk = self.win.guest_desk()

            dlg = self.win.open_guest_window()
            self.click(dlg.toggle_btn)
            server = desk.server
            address = f"http://127.0.0.1:{server.port}"
            old = server.code
            self.assertEqual(on_screen(), code_for(guest_qr_url(address, old)))
            self.click(dlg.new_code_btn)
            self.assertNotEqual(server.code, old)
            self.assertEqual(on_screen(), code_for(guest_qr_url(address, server.code)),
                             "the hall scans the old code")
            self.tick(dlg.on_presenter)
            self.assertIsNone(on_screen())
            self.tick(dlg.on_presenter)
            self.assertIsNotNone(on_screen())
            self.click(dlg.toggle_btn)
            self.assertIsNone(on_screen(), "a code for a page that is gone")
            dlg.close()


if __name__ == "__main__":
    unittest.main()
