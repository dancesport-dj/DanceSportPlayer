#!/usr/bin/env python3
"""User stories: one evening, told across several chapters of the manual.

Run:  py -m unittest tests.gui.test_story_evening -v

The click-through chapters (tests/gui/test_click_*.py) each walk one chapter.
These stories follow one person through a task that crosses chapters, on a
real MainWindow (see tests/gui/monkey_support.py), and where a phone is part
of the story, over real HTTP on the loopback address:

- the DJ hands the evening to a phone: PIN, ⏭, ✋ (04 Playing, 📱 remote);
- from the phone the DJ plays a title under Next at once, flips 🔈 and 🔀,
  and sets the volume, which follows the desk back (📱 remote);
- a stranger guesses the PIN and is locked out; New PIN in the 📱 window
  lets the DJ's phone in again and the old PIN no more (📱 remote);
- a guest asks for a title from their phone and the DJ puts it on the
  ⭐ wishlist (📨 guest requests);
- a guest gives a name, then takes the request back (📨 guest requests);
- a guest's title coming up is marked on their phone and on the presenter
  screen (📨 guest requests, 🖥 presenter);
- the DJ opens the 🖥 presenter: it shows what plays and what comes, a
  guest's wish wears the letter icon until the DJ turns it down, the screen
  follows the desk to the next title, and Esc closes it (05 Playing);
- with 🎉 auto mode a guest's title goes into the party list by itself, a
  phone gets five titles, and ↺ Reset counts lets it ask again (📨 guest
  requests, 10 Eintanzen and party);
- a mistake mid-evening: the deck is emptied while it plays and Ctrl+Z
  brings it back, with the music still running (02 Planning, 05 Playing).
"""

import http.client  # noqa: I001 - monkey_support must be imported before any app module
import hashlib
import json
import unittest
from contextlib import contextmanager
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QPushButton, QRadioButton, QSpinBox

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.monkey_support import ClickThrough

from shared.remote import guest_server, remote_server
from player.window.main_guest import TITLES_PER_GUEST, song_id
from shared.remote.guest_page import DEVICE_ID_HEX, GUEST_CODE_HEADER, GUEST_DEVICE_HEADER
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

    def guest_phone(self, device: str) -> Phone:
        """A guest's phone on the 📨 page: the event code from the QR code,
        and the random number the page keeps on the phone (hex, as the page
        makes it; a phone without one counts as its address). All test
        phones share the loopback address, as guests behind one router do."""
        server = self.win.guest_desk().server
        number = hashlib.sha256(device.encode()).hexdigest()[:DEVICE_ID_HEX]
        return Phone(server.port, {GUEST_CODE_HEADER: server.code,
                                   GUEST_DEVICE_HEADER: number})

    def mine(self, phone: Phone) -> list[dict]:
        """What the phone's "Your requests" lists."""
        return phone.json("/api/now")[1].get("mine", [])

    def build_party(self, op):
        """🤸 Practice / Party → 🎉 party list of 14 titles, Generate: the
        library's other titles are left for the guests."""
        def fill(dlg):
            def find(kind, start):
                return next(w for w in dlg.findChildren(kind) if w.text().startswith(start))
            self.assertTrue(find(QLabel, "Dances ("))
            self.click(find(QRadioButton, "🎉"))
            # the pages not shown are hidden: the first spin on show is the cap
            next(w for w in dlg.findChildren(QSpinBox) if w.isVisibleTo(dlg)).setValue(14)
            self.click(find(QPushButton, "Generate"))
        op.answer(self.titled("🤸  Practice / party playlist"), fill)
        self.click(self.win.warmup_gen_btn)
        panel = self.win._deckset.warmup_table
        self.assertTrue(self.wait_until(lambda: self.song_rows(panel), 10000),
                        "🤸 built no list")
        return panel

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
            self.assertEqual(self.win.desks[0].play_panel.advance_check.isChecked(), not advancing)
            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "advance"})[0], 204)
            self.assertTrue(self.wait_until(
                lambda: phone.json("/api/state")[1]["advance"] is advancing))
            self.assertEqual(table.current_play_row, second,
                             "switching the advance moved the desk")

            # A command the desk does not know is refused and changes nothing.
            self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": "shutdown"})[0], 400)
            self.assertEqual(table.current_play_row, second)

    def test_the_phone_picks_the_next_title_and_works_the_panel(self):
        """As a DJ away from the desk I tap a title under Next on my phone and
        it plays now; my phone's 🔈 and 🔀 are the panel's own switches, and
        the volume slider moves the desk's volume and follows it back."""
        with self.clicking(), self.servers_on_loopback():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            table = self.win._deckset.table
            first, second, third = self.song_rows()[:3]
            self.play_row(first)
            self.win.set_remote_running(True)
            badge = self.win.remote_badge
            self.assertFalse(badge.isHidden(), "no 📱 Remote badge while it runs")
            phone = Phone(self.win.remote.port,
                          {PIN_HEADER: self.win._settings["remote_pin"]})
            state = phone.json("/api/state")[1]
            self.assertEqual([row[1] for row in state["next"][:2]],
                             [self.entry_at(second).path.stem,
                              self.entry_at(third).path.stem])

            # A tap on the second title under Next, with a name that no longer
            # matches: the list moved on, nothing starts.
            self.assertEqual(phone.call("POST", "/api/cmd",
                                        {"cmd": "jump", "to": 1, "title": "Not this one"})[0], 204)
            self.app.processEvents()
            self.assertEqual(table.current_play_row, first)
            # The real tap: that title plays now, skipping the one between.
            self.assertEqual(phone.call("POST", "/api/cmd",
                                        {"cmd": "jump", "to": 1,
                                         "title": self.entry_at(third).path.stem})[0], 204)
            self.assertTrue(self.wait_until(lambda: table.current_play_row == third),
                            f"playing row {table.current_play_row}, not {third}")

            # 🔈 and 🔀 on the phone flip the panel's own switches.
            panel = self.win.desks[0].play_panel
            for cmd, check in (("announce", panel.announce_check),
                               ("xfade", panel.xfade_check)):
                before = check.isChecked()
                self.assertEqual(phone.call("POST", "/api/cmd", {"cmd": cmd})[0], 204)
                self.assertTrue(self.wait_until(lambda: check.isChecked() is not before),
                                f"{cmd} on the phone did not flip the panel")
                self.assertTrue(self.wait_until(
                    lambda: phone.json("/api/state")[1]["announce" if cmd == "announce"
                                                         else "xfade"] is not before),
                    f"the phone does not read {cmd} back")

            # The phone's volume slider sets the desk; a change at the desk
            # reaches the phone.
            self.assertEqual(phone.call("POST", "/api/cmd",
                                        {"cmd": "volume", "level": 0.4})[0], 204)
            self.assertTrue(self.wait_until(lambda: abs(self.win._mix.base - 0.4) < 1e-6),
                            f"desk volume {self.win._mix.base}")
            self.win.desks[0]._set_base_volume(0.7)
            self.assertTrue(self.wait_until(
                lambda: abs(phone.json("/api/state")[1]["volume"] - 0.7) < 1e-6),
                "the phone does not follow the desk's volume")
            # A volume out of the slider's range is refused.
            self.assertEqual(phone.call("POST", "/api/cmd",
                                        {"cmd": "volume", "level": 5})[0], 400)

            self.win.set_remote_running(False)
            self.assertTrue(badge.isHidden(), "the 📱 badge outlived the server")

    def test_a_pin_guesser_is_locked_out_and_a_new_pin_lets_the_dj_in(self):
        """As a DJ on a venue Wi-Fi: a stranger guessing the PIN is locked
        out (and so is the address behind them); New PIN in the 📱 window lets
        my phone in again with the new one, and the old one opens nothing."""
        with self.clicking(), self.servers_on_loopback():
            self.win.set_remote_running(True)
            old_pin = self.win._settings["remote_pin"]
            wrong = str((int(old_pin) + 1) % 10 ** len(old_pin)).zfill(len(old_pin))
            stranger = Phone(self.win.remote.port, {PIN_HEADER: wrong})
            for _ in range(remote_server.MAX_FAILS):
                self.assertEqual(stranger.json("/api/state")[0], 401)
            self.assertEqual(stranger.json("/api/state")[0], 429)
            dj = Phone(self.win.remote.port, {PIN_HEADER: old_pin})
            self.assertEqual(dj.json("/api/state")[0], 429,
                             "the locked address got in with the right PIN")

            # 📱 badge → the window → New PIN.
            self.click(self.win.remote_badge)
            dlg = self.win.remote_dlg
            self.assertTrue(dlg.isVisible())
            self.click(dlg.new_pin_btn)
            new_pin = self.win._settings["remote_pin"]
            self.assertNotEqual(new_pin, old_pin)
            self.assertTrue(self.wait_until(lambda: new_pin in dlg.pin.text()),
                            f"the window shows {dlg.pin.text()!r}")
            self.assertEqual(dj.json("/api/state")[0], 401, "the old PIN still opens it")
            dj.headers[PIN_HEADER] = new_pin
            self.assertEqual(dj.json("/api/state")[0], 200)
            # The badge again closes the window.
            self.click(self.win.remote_badge)
            self.assertTrue(self.wait_until(lambda: not dlg.isVisible()))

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
            self.assertEqual(desk.badge.text().strip(), "1")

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

    def test_a_named_guest_takes_a_request_back(self):
        """As a guest I give my name with a request, and the DJ sees it in the
        📨 inbox; then I change my mind and take it back with ✕: it leaves
        the inbox and my "Your requests"."""
        with self.clicking(), self.servers_on_loopback():
            desk = self.win.guest_desk()
            desk.set_running(True)
            anna = self.guest_phone("phone-anna")
            song, title, _artist, _dance = anna.json("/api/catalog")[1]["songs"][0]

            self.assertEqual(anna.call("POST", "/api/request",
                                       {"song": song, "name": "Anna"})[0], 204)
            dlg = self.win.open_guest_window()
            self.assertTrue(self.wait_until(lambda: dlg.inbox.count() == 1),
                            "the request never reached the inbox")
            self.assertIn(title, dlg.inbox.item(0).text())
            self.assertIn("👤 Anna", dlg.inbox.item(0).text())
            self.assertTrue(self.wait_until(lambda: [(m.get("song"), m["state"])
                                                     for m in self.mine(anna)] == [(song, "inbox")]),
                            f"Your requests: {self.mine(anna)}")

            # ✕ on the phone: the request goes; another phone cannot take it back.
            other = self.guest_phone("phone-ben")
            other.call("POST", "/api/withdraw", {"song": song})
            self.assertFalse(self.wait_until(lambda: len(desk.inbox) != 1, 500),
                             "another phone took Anna's request back")
            self.assertEqual(anna.call("POST", "/api/withdraw", {"song": song})[0], 204)
            self.assertTrue(self.wait_until(lambda: dlg.inbox.count() == 0),
                            "the request stayed in the inbox")
            self.assertEqual(desk.inbox, [])
            self.assertTrue(self.wait_until(lambda: not any(
                m["state"] in ("inbox", "waiting") for m in self.mine(anna))),
                f"Your requests still waits: {self.mine(anna)}")
            dlg.close()

    def test_a_guests_title_coming_up_is_marked_on_the_phone_and_the_presenter(self):
        """As a guest I ask for a title the DJ has coming up anyway: my phone
        marks it under Up next, and the presenter screen puts the letter icon
        beside its dance."""
        with self.clicking(), self.servers_on_loopback():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            first, second = self.song_rows()[:2]
            self.play_row(first)
            coming = self.entry_at(second)
            desk = self.win.guest_desk()
            desk.set_running(True)
            guest = self.guest_phone("phone-carla")
            self.assertFalse(any(len(row) > 2 for row in self.win.presenter_upcoming(3)),
                             "a title is marked before anyone asked")

            self.assertEqual(guest.call("POST", "/api/request",
                                        {"song": song_id(coming)})[0], 204)
            self.assertTrue(self.wait_until(lambda: len(desk.inbox) == 1))
            # The phone: Up next carries the title's id, so the page can mark it.
            self.assertTrue(self.wait_until(lambda: [row[2] for row in
                                                     guest.json("/api/now")[1]["next"]][:1]
                                            == [song_id(coming)]),
                            f"Up next: {guest.json('/api/now')[1]['next']}")
            # The presenter: the next row says it is a guest's wish.
            upcoming = self.win.presenter_upcoming(3)
            self.assertEqual(upcoming[0], (upcoming[0][0], coming.path.stem, True))
            self.assertTrue(all(len(row) == 2 for row in upcoming[1:]))

    def test_the_presenter_shows_the_evening_and_a_guests_wish(self):
        """As a DJ I put the 🖥 presenter on the hall's screen: it shows the
        title on air and the ones coming, a guest's wish among them wears the
        letter icon until I turn it down, it moves on with the desk, and Esc
        takes it off again."""
        with self.clicking(), self.servers_on_loopback():
            self.generate(rounds="1")
            self.click(self.win.mode_play_btn)
            first, second, third = self.song_rows()[:3]
            self.play_row(first)
            panel = self.win.desks[0].play_panel
            self.click(panel.presenter_btn)
            screen = self.win.presenter
            self.assertIsNotNone(screen, "the 🖥 presenter did not open")
            self.assertTrue(screen.isVisible())
            self.assertTrue(panel.presenter_btn.isChecked())

            # What plays, its dance on the hero line, and what comes next.
            self.assertTrue(self.wait_until(
                lambda: screen.title_lbl.full_text() == self.playing_stem()),
                f"hero title {screen.title_lbl.full_text()!r}")
            self.assertTrue(screen.dance_lbl.full_text().strip("—"))
            self.assertEqual(screen.next_sub_lbls[0].full_text(),
                             self.entry_at(second).path.stem)
            self.assertEqual(screen.next_sub_lbls[1].full_text(),
                             self.entry_at(third).path.stem)
            self.assertFalse(any(lbl.badge_on for lbl in screen.next_sub_lbls),
                             "a row is marked before anyone asked")

            # A guest asks for the title coming next: its row wears the icon,
            # beside its title alone.
            desk = self.win.guest_desk()
            desk.set_running(True)
            guest = self.guest_phone("phone-dora")
            self.assertEqual(guest.call("POST", "/api/request",
                                        {"song": song_id(self.entry_at(second))})[0], 204)
            self.assertTrue(self.wait_until(lambda: len(desk.inbox) == 1))
            self.assertTrue(self.wait_until(lambda: screen.next_sub_lbls[0].badge_on),
                            "the guest's wish is not marked on the screen")
            self.assertIsNotNone(screen.next_sub_lbls[0].badge)
            self.assertNotIn("💌", screen.next_sub_lbls[0].full_text())
            self.assertFalse(screen.next_sub_lbls[1].badge_on)

            # Turned down in the 📨 inbox: the mark goes.
            desk.drop(desk.inbox[0])
            self.assertTrue(self.wait_until(lambda: not screen.next_sub_lbls[0].badge_on),
                            "a turned-down wish is still marked")

            # The desk moves on: so does the screen.
            self.play_row(second)
            self.assertTrue(self.wait_until(
                lambda: screen.title_lbl.full_text() == self.entry_at(second).path.stem),
                "the screen still shows the title before")
            self.assertEqual(screen.next_sub_lbls[0].full_text(),
                             self.entry_at(third).path.stem)

            # Esc takes it off the wall and un-presses the button.
            QTest.keyClick(screen, Qt.Key.Key_Escape)
            self.assertTrue(self.wait_until(lambda: self.win.presenter is None))
            self.assertFalse(panel.presenter_btn.isChecked())

    def test_auto_mode_puts_a_guests_title_into_the_party_list(self):
        """As a DJ at a party I tick 🎉: a title a guest asks for goes into the
        party list by itself, and the guest's page says it is coming. Each
        phone gets five titles an evening; ↺ Reset counts lets it ask again,
        with the same code."""
        with self.clicking() as op, self.servers_on_loopback():
            panel = self.build_party(op)
            listed = {str(self.entry_at(r, panel).path) for r in self.song_rows(panel)}
            desk = self.win.guest_desk()
            desk.set_running(True)
            dlg = self.win.open_guest_window()
            self.tick(dlg.auto)
            self.assertTrue(desk.auto_on())

            guest = self.guest_phone("phone-dora")
            songs = guest.json("/api/catalog")[1]["songs"]
            by_id = {song_id(e): e for e in self.win.library.lib.entries}
            fresh = [s for s in songs if str(by_id[s[0]].path) not in listed]
            self.assertTrue(fresh, "every library title is in the party list already")
            placed, sent = None, []
            for song in fresh:
                self.assertEqual(guest.call("POST", "/api/request", {"song": song[0]})[0], 204)
                sent.append(song[0])
                if self.wait_until(lambda s=song: s[1] in self.titles(panel), 2000):
                    placed = song
                    break
            self.assertIsNotNone(placed, "no guest title found a place in the party list")
            self.assertTrue(self.wait_until(lambda: any(
                m.get("song") == placed[0] and m["state"] in ("queued", "planned")
                for m in self.mine(guest))), f"Your requests: {self.mine(guest)}")

            # Five titles a phone: new ones are taken until the cap, then turned away.
            refused = None
            for song in songs:
                if song[0] in sent:
                    continue
                status, _ = guest.call("POST", "/api/request", {"song": song[0]})
                if status == 409:
                    refused = song
                    break
                self.assertEqual(status, 204)
                sent.append(song[0])
            self.assertIsNotNone(refused, "the phone was never told it had asked enough")
            self.assertEqual(len(sent), TITLES_PER_GUEST)
            # Asking again for one of its own titles is turned away as asked already.
            status, body = guest.call("POST", "/api/request", {"song": sent[0]})
            self.assertEqual((status, json.loads(body).get("by")), (409, "same"))
            # Another phone still may.
            self.assertEqual(self.guest_phone("phone-emil").call(
                "POST", "/api/request", {"song": refused[0]})[0], 204)

            code = desk.server.code
            self.click(dlg.reset_btn)
            self.assertEqual(desk.server.code, code, "Reset counts changed the code")
            self.assertEqual(guest.call("POST", "/api/request", {"song": refused[0]})[0], 204)
            dlg.close()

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
