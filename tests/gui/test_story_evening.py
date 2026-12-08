#!/usr/bin/env python3
"""User stories: one evening, told across several chapters of the manual.

Run:  py -m unittest tests.gui.test_story_evening -v

The click-through chapters (tests/gui/test_click_*.py) each walk one chapter.
These stories follow one person through a task that crosses chapters, on a
real MainWindow (see tests/gui/monkey_support.py), and where a phone is part
of the story, over real HTTP on the loopback address:

- the DJ hands the evening to a phone: PIN, ⏭, ✋ (04 Playing, 📱 remote);
- a guest asks for a title from their phone and the DJ puts it on the
  ⭐ wishlist (📨 guest requests);
- a mistake mid-evening: the deck is emptied while it plays and Ctrl+Z
  brings it back, with the music still running (02 Planning, 05 Playing).
"""

import http.client  # noqa: I001 - monkey_support must be imported before any app module
import json
import unittest
from contextlib import contextmanager
from unittest import mock

from PySide6.QtCore import Qt

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.monkey_support import ClickThrough

from shared.remote import guest_server, remote_server
from shared.remote.guest_page import GUEST_CODE_HEADER
from shared.remote.remote_server import PIN_HEADER, LimitedService


def _loopback_start(server: LimitedService) -> None:
    """The real start, on 127.0.0.1 and a free port: the sandbox refuses
    every socket but the loopback ones, and the app binds all interfaces."""
    server.host, server.want_port = "127.0.0.1", 0
    LimitedService.start(server)


class Phone:
    """A phone's browser, as far as the stories need one: plain HTTP to the
    desk, the way the served page talks to it."""

    def __init__(self, port: int, headers: dict | None = None):
        self.port = port
        self.headers = headers or {}

    def call(self, method: str, path: str, body: dict | None = None,
             headers: dict | None = None) -> tuple[int, bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            sent = {**self.headers, **(headers or {})}
            payload = None
            if body is not None:
                payload = json.dumps(body).encode("utf-8")
                sent["Content-Type"] = "application/json"
            conn.request(method, path, body=payload, headers=sent)
            resp = conn.getresponse()
            return resp.status, resp.read()
        finally:
            conn.close()

    def json(self, path: str, headers: dict | None = None):
        status, raw = self.call("GET", path, headers=headers)
        return status, (json.loads(raw) if status == 200 else None)


class EveningStoryTest(ClickThrough):
    """Stories of one evening at the desk."""

    @contextmanager
    def servers_on_loopback(self):
        with mock.patch.object(remote_server.RemoteServer, "start", _loopback_start), \
                mock.patch.object(guest_server.GuestServer, "start", _loopback_start):
            try:
                yield
            finally:
                self.win.set_remote_running(False)
                self.win.guest_desk().set_running(False)

    def playing_stem(self) -> str:
        table = self.win._deckset.table
        return self.entry_at(table.current_play_row).path.stem

    # ===== Acceptance criteria =====

    def test_a_phone_with_the_pin_runs_the_evening(self):
        """As a DJ I hand the evening to my phone: it needs the PIN, then shows
        what plays, and its ⏭ and ✋ work the desk."""
        with self.clicking(), self.servers_on_loopback():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            table = self.win._deckset.table
            first, second = self.song_rows()[:2]
            self.play_row(first)

            self.win.set_remote_running(True)
            self.assertIsNotNone(self.win.remote, "the 📱 server did not start")
            pin = self.win._settings["remote_pin"]
            phone = Phone(self.win.remote.port)

            # The page itself is open; everything behind it wants the PIN.
            status, page = phone.call("GET", "/")
            self.assertEqual(status, 200)
            self.assertIn(b"<html", page.lower())
            self.assertEqual(phone.json("/api/state")[0], 401)
            wrong = str((int(pin) + 1) % 10 ** len(pin)).zfill(len(pin))
            self.assertEqual(phone.json("/api/state", {PIN_HEADER: wrong})[0], 401)
            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "next"},
                                        {PIN_HEADER: wrong})[0], 401)
            self.assertEqual(table.current_play_row, first,
                             "a wrong PIN moved the desk")

            phone.headers[PIN_HEADER] = pin
            status, state = phone.json("/api/state")
            self.assertEqual(status, 200)
            # What plays and what follows, as the presenter screen shows them.
            # (Not state["playing"]: the sandbox's player loads but never runs.)
            self.assertEqual(state["title"], self.playing_stem())
            self.assertEqual(state["next"][0][1], self.entry_at(second).path.stem)

            # ⏭ on the phone: the desk moves on, and the phone sees it.
            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "next"})[0], 204)
            self.assertTrue(self.wait_until(lambda: table.current_play_row == second),
                            f"playing row {table.current_play_row}, not {second}")
            self.assertTrue(self.wait_until(
                lambda: phone.json("/api/state")[1]["title"] == self.playing_stem()),
                "the phone still shows the title before")

            # ✋ on the phone switches the desk to manual, and back: the panel's
            # own switch flips, and the phone reads the new setting.
            advancing = phone.json("/api/state")[1]["advance"]
            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "advance"})[0], 204)
            self.assertTrue(self.wait_until(
                lambda: phone.json("/api/state")[1]["advance"] is not advancing),
                "✋ on the phone did not switch the desk")
            self.assertEqual(self.win.play_panel.advance_check.isChecked(), not advancing)
            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "advance"})[0], 204)
            self.assertTrue(self.wait_until(
                lambda: phone.json("/api/state")[1]["advance"] is advancing))
            self.assertEqual(table.current_play_row, second,
                             "switching the advance moved the desk")

            # A command the desk does not know is refused and changes nothing.
            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "shutdown"})[0], 400)
            self.assertEqual(table.current_play_row, second)

    def test_a_guests_request_lands_on_the_wishlist(self):
        """As a guest I search the library on my phone and ask for a title; as
        the DJ I see it in the 📨 inbox and put it on the ⭐ wishlist."""
        with self.clicking(), self.servers_on_loopback():
            desk = self.win.guest_desk()
            desk.set_running(True)
            self.assertIsNotNone(desk.server, "the 📨 server did not start")
            guest = Phone(desk.server.port, {GUEST_CODE_HEADER: desk.server.code})

            status, catalog = guest.json("/api/catalog")
            self.assertEqual(status, 200)
            self.assertEqual(len(catalog["songs"]), len(self.win.library.lib.entries))
            song_id, title, _artist, _dance = catalog["songs"][0]

            self.assertEqual(guest.call("POST", "/api/request", {"song": song_id})[0], 204)
            self.assertTrue(self.wait_until(lambda: len(desk.inbox) == 1),
                            "the request never reached the inbox")
            self.assertEqual(desk.inbox[0]["entry"].title, title)
            self.assertEqual(desk.badge.text(), "📨 1")

            # The DJ opens the 📨 window, picks the request and puts it on the wishlist.
            wishlist = self.win._deckset.wishlists[0]
            before = wishlist.rowCount()
            dlg = self.win.open_guest_window()
            self.assertTrue(self.wait_until(lambda: dlg.inbox.count() == 1))
            dlg.inbox.setCurrentRow(0)
            self.click(dlg.take_btn)
            self.assertEqual(wishlist.rowCount(), before + 1)
            self.assertIn(title, self.titles(wishlist))
            self.assertEqual(desk.inbox, [])
            dlg.close()

    def test_an_emptied_deck_comes_back_with_ctrl_z_and_plays_on(self):
        """As a DJ I empty the playing deck by mistake mid-evening (the
        confirm stops its title, as the clear is meant to); Ctrl+Z puts every
        title back, and the evening goes on from the next one."""
        with self.clicking():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            table = self.win._deckset.table
            titles = self.titles()
            first, second = self.song_rows()[:2]
            self.play_row(first)

            self.key(Qt.Key.Key_Delete, Qt.KeyboardModifier.ControlModifier
                     | Qt.KeyboardModifier.ShiftModifier)
            self.assertEqual(self.song_rows(), [])
            self.assertTrue(self.wait_until(lambda: table.current_play_row < 0),
                            "the emptied deck still marks a title as playing")

            self.key(Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
            self.assertTrue(self.wait_until(lambda: self.titles() == titles),
                            "Ctrl+Z did not bring the titles back")
            self.play_row(second)
            self.assertEqual(self.playing_stem(), self.entry_at(second).path.stem)

    # ===== Core behavior =====

    def test_a_guest_with_an_old_code_is_turned_away_and_a_wish_still_arrives(self):
        """A photo of yesterday's QR code asks nothing; a few words of free
        text land in the inbox beside the title requests."""
        with self.clicking(), self.servers_on_loopback():
            desk = self.win.guest_desk()
            desk.set_running(True)
            old_code = desk.server.code
            desk.new_code()
            stale = Phone(desk.server.port, {GUEST_CODE_HEADER: old_code})
            self.assertEqual(stale.call("POST", "/api/request",
                                        {"text": "Despacito please"})[0], 403)
            fresh = Phone(desk.server.port, {GUEST_CODE_HEADER: desk.server.code})
            self.assertEqual(fresh.call("POST", "/api/request",
                                        {"text": "Despacito please"})[0], 204)
            self.assertTrue(self.wait_until(lambda: len(desk.inbox) == 1))
            self.assertEqual(desk.inbox[0]["text"], "Despacito please")


if __name__ == "__main__":
    unittest.main()
