"""📱 Phone remote: the little web server the phone's browser talks to."""
import http.client
import json
import socket
import time
import types
import unittest
from unittest import mock

from shared.remote import guest_server as gs
from shared.remote import remote_server as rs
from shared.remote.remote_page import page_html
from tests.http_support import HANG_GUARD_S, LocalConnection


class LanClientTest(unittest.TestCase):
    def test_home_networks_are_let_in(self):
        for addr in ("192.168.1.5", "10.0.0.2", "172.16.4.1", "127.0.0.1",
                     "fe80::1", "::1", "::ffff:192.168.0.3"):
            self.assertTrue(rs.lan_client(addr), addr)

    def test_carrier_grade_nat_networks_are_let_in(self):
        """100.64.0.0/10 is neither private nor global to ipaddress, but venue
        and hotel Wi-Fi (and Tailscale) hand it out to the phones."""
        for addr in ("100.64.1.5", "100.127.255.254", "::ffff:100.80.0.9"):
            self.assertTrue(rs.lan_client(addr), addr)

    def test_the_internet_is_not(self):
        for addr in ("8.8.8.8", "2001:4860:4860::8888", "::ffff:8.8.8.8", "junk",
                     "100.63.255.255", "100.128.0.1"):
            self.assertFalse(rs.lan_client(addr), addr)


class LanAddressesCacheTest(unittest.TestCase):
    """#18: the window asks for the addresses at every guest event; each ask
    was a DNS lookup of the host name."""

    def setUp(self):
        rs.LAN_CACHE.clear()
        self.addCleanup(rs.LAN_CACHE.clear)

    def test_a_second_ask_within_seconds_does_not_look_again(self):
        with mock.patch.object(rs.socket, "gethostbyname_ex",
                               return_value=("h", [], ["192.168.1.7"])) as dns:
            first = rs.lan_addresses()
            self.assertEqual(rs.lan_addresses(), first)
        self.assertEqual(dns.call_count, 1)

    def test_a_look_that_took_long_is_kept_from_its_end(self):
        """A slow resolver is what the answer is kept for. Counted from the
        start of the look, one of over 5 s was old at once, and every guest
        event waited for the next (a test red once under load, 2026-12-23)."""
        clock = [100.0]

        def slow_look(_name):
            clock[0] += rs.LAN_TTL + 1
            return ("h", [], ["192.168.1.7"])

        with mock.patch.object(rs.socket, "gethostbyname_ex", side_effect=slow_look) as dns, \
                mock.patch.object(rs.time, "monotonic", side_effect=lambda: clock[0]):
            rs.lan_addresses()
            rs.lan_addresses()
        self.assertEqual(dns.call_count, 1)

    def test_it_looks_again_once_the_cache_is_old(self):
        with mock.patch.object(rs.socket, "gethostbyname_ex",
                               return_value=("h", [], ["192.168.1.7"])) as dns, \
                mock.patch.object(rs.time, "monotonic", return_value=100.0) as clock:
            rs.lan_addresses()
            clock.return_value += rs.LAN_TTL + 1
            rs.lan_addresses()
        self.assertEqual(dns.call_count, 2)


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: self.calls.append((c, a)),
                                   host="127.0.0.1", port=0,
                                   labels={"next": "Next"})
        self.srv.start()
        self.addCleanup(self.srv.stop)

    def test_a_second_start_keeps_the_running_server(self):
        """Review 2026-11-29: a second start bound a new server and dropped
        the first, which kept serving with nothing left to stop it."""
        first = self.srv.httpd
        self.srv.start()
        self.assertIs(self.srv.httpd, first)

    def _req(self, method, path, body=None, pin="4711", headers=None):
        conn = LocalConnection(self.srv.port)
        h = dict(headers or {})
        if pin is not None:
            h[rs.PIN_HEADER] = pin
        data = json.dumps(body).encode() if isinstance(body, dict) else body
        if data is not None:
            h["Content-Type"] = "application/json"
        conn.request(method, path, body=data, headers=h)
        resp = conn.getresponse()
        out = resp.status, dict(resp.getheaders()), resp.read()
        conn.close()
        return out

    def test_a_204_carries_no_content_length(self):
        """HTTP: a 204 has no body, so it names no length either."""
        status, headers, _ = self._req("POST", "/api/cmd", {"cmd": "next"})
        self.assertEqual(status, 204)
        self.assertNotIn("Content-Length", headers)

    def test_the_page_needs_no_pin_and_carries_the_labels(self):
        status, headers, body = self._req("GET", "/", pin=None)
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(b"<html", body)
        self.assertIn(b'"next": "Next"', body)
        self.assertNotIn(b"4711", body)

    def test_no_other_page_may_frame_it(self):
        """R8: a page of any site could show this one in a frame and lure taps."""
        _s, headers, _b = self._req("GET", "/", pin=None)
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Frame-Options"], "DENY")

    def test_a_query_string_does_not_hide_the_page(self):
        """L11: a QR scanner or messenger appending "?utm_…" got a 404."""
        self.assertEqual(self._req("GET", "/?from=qr", pin=None)[0], 200)
        self.assertEqual(self._req("GET", "/api/state?t=1")[0], 200)
        self.assertEqual(self._req("POST", "/api/cmd?t=1", {"cmd": "next"})[0], 204)
        self.assertEqual(self._req("GET", "/nope?x=1", pin=None)[0], 404)

    def test_state_needs_the_pin(self):
        self.srv.publish({"title": "Moon", "dance": "Slow Waltz"})
        self.assertEqual(self._req("GET", "/api/state", pin=None)[0], 401)
        self.assertEqual(self._req("GET", "/api/state", pin="0000")[0], 401)
        status, _h, body = self._req("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"title": "Moon", "dance": "Slow Waltz"})

    def test_a_command_reaches_the_app(self):
        status, _h, _b = self._req("POST", "/api/cmd", {"cmd": "next"})
        self.assertEqual(status, 204)
        self.assertEqual(self.calls, [("next", None)])

    def test_a_pad_is_fired_by_its_id(self):
        self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "pad", "pad": "0.1.2.af"})[0], 204)
        self.assertEqual(self.calls, [("pad", "0.1.2.af")])
        for bad in (3, True, "", None, "x" * 65):
            self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "pad", "pad": bad})[0], 400)
        self.assertEqual(len(self.calls), 1)

    def test_a_seek_carries_a_point_on_the_bar(self):
        self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "seek", "to": 0.5})[0], 204)
        self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "seek", "to": 1})[0], 204)
        self.assertEqual(self.calls, [("seek", 0.5), ("seek", 1.0)])
        for bad in ("x", True, -0.1, 1.5, None):
            self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "seek", "to": bad})[0], 400)
        self.assertEqual(self._req("POST", "/api/cmd", b'{"cmd": "seek", "to": NaN}')[0], 400)
        self.assertEqual(len(self.calls), 2)

    def test_a_volume_carries_a_level_from_zero_to_one(self):
        self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "volume", "level": 0.4})[0], 204)
        self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "volume", "level": 1})[0], 204)
        self.assertEqual(self.calls, [("volume", 0.4), ("volume", 1.0)])
        for bad in ("x", True, -0.1, 1.5, None):
            self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "volume", "level": bad})[0],
                             400)
        self.assertEqual(len(self.calls), 2)

    def test_the_page_has_a_volume_slider_that_sends_its_level(self):
        html = page_html({})
        self.assertIn('id="vol"', html)
        self.assertIn('cmd: "volume"', html)

    def test_a_tapped_next_title_carries_its_place_and_name(self):
        """📱 The name comes along so a list that moved on meanwhile can't
        start a different title from the same place."""
        body = {"cmd": "jump", "to": 1, "title": "Tango One"}
        self.assertEqual(self._req("POST", "/api/cmd", body)[0], 204)
        self.assertEqual(self.calls, [("jump", (1, "Tango One"))])
        for bad in ({"to": "1", "title": "x"}, {"to": True, "title": "x"},
                    {"to": -1, "title": "x"}, {"to": 1}, {"to": 1, "title": 7}):
            self.assertEqual(
                self._req("POST", "/api/cmd", {"cmd": "jump", **bad})[0], 400, bad)
        self.assertEqual(len(self.calls), 1)

    def test_the_page_asks_before_it_jumps(self):
        html = page_html({"jump": "Play %s now?"})
        self.assertIn("confirm(", html)
        self.assertIn('cmd: "jump"', html)
        self.assertIn('"jump": "Play %s now?"', html)

    def test_the_bar_is_a_slider_the_keys_move(self):
        """Without a finger: a keyboard or a screen reader's swipe moves the
        bar 5 % a step, and Home goes back to the start. End is left out: at
        a live evening it would cut the title off."""
        html = page_html({"seek": "Position im Titel"})
        self.assertIn('id="seek" role="slider" tabindex="0"', html)
        self.assertIn('seek.setAttribute("aria-label", L.seek)', html)
        self.assertIn('"seek": "Position im Titel"', html)
        self.assertIn('seek.setAttribute("aria-valuenow"', html)
        for key in ("ArrowRight", "ArrowUp", "ArrowLeft", "ArrowDown", "Home"):
            self.assertIn(f'"{key}"', html)
        self.assertNotIn('"End"', html)
        self.assertIn("SEEK_STEP = 0.05", html)

    def test_the_bar_can_be_dragged(self):
        html = page_html({})
        self.assertIn("pointerdown", html)
        self.assertIn('cmd: "seek"', html)

    def test_unknown_commands_and_bad_bodies_are_refused(self):
        self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "quit"})[0], 400)
        # R2: an unhashable cmd raised TypeError in the handler, not a 400.
        for cmd in (["next"], {"next": 1}):
            self.assertEqual(self._req("POST", "/api/cmd", {"cmd": cmd})[0], 400, cmd)
        self.assertEqual(self._req("POST", "/api/cmd", b"not json")[0], 400)
        self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "next"}, pin="1")[0], 401)
        self.assertEqual(self.calls, [])

    def test_a_large_body_is_refused(self):
        big = json.dumps({"cmd": "next", "x": "y" * 5000}).encode()
        self.assertEqual(self._req("POST", "/api/cmd", big)[0], 413)
        self.assertEqual(self.calls, [])

    def test_guessing_the_pin_locks_the_phone_out(self):
        for _ in range(rs.MAX_FAILS):
            self._req("GET", "/api/state", pin="0000")
        self.assertEqual(self._req("GET", "/api/state")[0], 429)

    def test_no_other_website_may_read_or_call_it(self):
        status, headers, _b = self._req("OPTIONS", "/api/cmd",
                                        headers={"Origin": "http://evil.example"})
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertNotEqual(status, 200)
        _s, headers, _b = self._req("GET", "/api/state")
        self.assertNotIn("Access-Control-Allow-Origin", headers)

    def test_unknown_paths_are_404(self):
        self.assertEqual(self._req("GET", "/etc/passwd")[0], 404)

    def test_a_post_to_an_unknown_path_is_answered_not_reset(self):
        # Closing on an unread body resets the connection on Windows, and a
        # phone that reads a moment later sees that instead of the 404.
        conn = LocalConnection(self.srv.port)
        self.addCleanup(conn.close)
        conn.request("POST", "/api/other", body=b"x" * 60_000, headers={rs.PIN_HEADER: "4711"})
        time.sleep(0.3)
        self.assertEqual(conn.getresponse().status, 404)

    def test_stop_frees_the_port(self):
        self.assertEqual(self._req("GET", "/api/state")[0], 200)   # a phone was here
        port = self.srv.port
        self.srv.stop()
        again = rs.RemoteServer(pin="1", on_command=lambda c, a: None,
                                host="127.0.0.1", port=port)
        again.start()
        again.stop()

    def test_a_taken_port_is_refused(self):
        # Windows lets a second SO_REUSEADDR socket share a listening port and
        # splits the phones' connections between the two — never share it.
        other = rs.RemoteServer(pin="1", on_command=lambda c, a: None,
                                host="127.0.0.1", port=self.srv.port)
        with self.assertRaises(OSError):
            other.start()
        other.stop()


class EventTest(unittest.TestCase):
    """What the desk's 📱 log hears — and what it does not."""

    def setUp(self):
        self.events = []
        self.srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: None,
                                   host="127.0.0.1", port=0,
                                   on_event=lambda *e: self.events.append(e))
        self.srv.start()
        self.addCleanup(self.srv.stop)

    _req = ServerTest._req

    def test_start_page_login_once_command_wrong_pin_stop(self):
        port = self.srv.port
        self._req("GET", "/", pin=None)
        self._req("GET", "/api/state")
        self._req("GET", "/api/state")      # the second poll is no news
        self._req("POST", "/api/cmd", {"cmd": "pad", "pad": "0.0.2.a"})
        self._req("GET", "/api/state", pin="0000")
        self._req("GET", "/api/state", pin="")   # no PIN yet: not a wrong one
        self.srv.stop()
        self.assertEqual(self.events, [
            ("start", "", str(port)), ("page", "127.0.0.1", ""),
            ("login", "127.0.0.1", ""), ("cmd", "127.0.0.1", "pad 0.0.2.a"),
            ("wrong_pin", "127.0.0.1", ""), ("stop", "", "")])

    def test_reloading_the_page_is_one_event_a_minute(self):
        """Review 2026-11-29: the page costs no budget, so every GET / was a
        line in the desk's log; a loop of them pushed the real events out."""
        for _ in range(5):
            self._req("GET", "/", pin=None)
        self.assertEqual([e for e in self.events if e[0] == "page"],
                         [("page", "127.0.0.1", "")])

    def test_repeated_refusals_are_one_event_a_minute(self):
        """Review 2026-12-22 SEC4: each was a line in the desk's log."""
        self._req("GET", "/", pin=None)
        for _ in range(5):
            self.assertEqual(self._req("GET", "/", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual([e for e in self.events if e[0] == "refused"],
                         [("refused", "127.0.0.1", "")])

    def test_a_phone_that_only_sends_commands_is_logged_in_too(self):
        """#16.2: only the state poll called logged_in, so a phone whose first
        right PIN came with a command stayed unknown and lost its immunity to
        the network-wide pause."""
        self._req("POST", "/api/cmd", {"cmd": "pad", "pad": "0.0.2.a"})
        self.assertIn("127.0.0.1", self.srv.seen)
        self.assertEqual([e[0] for e in self.events if e[0] == "login"], ["login"])

    def test_the_lockout_is_reported_with_its_length(self):
        for _ in range(rs.MAX_FAILS):
            self._req("GET", "/api/state", pin="0000")
        kinds = [e[0] for e in self.events]
        self.assertEqual(kinds.count("wrong_pin"), rs.MAX_FAILS - 1)
        self.assertEqual(self.events[-1], ("locked", "127.0.0.1", "60"))

    def test_the_length_is_whole_at_any_uptime(self):
        """68.794 + 60 - 68.794 is a hair under 60, and the desk's log said
        59 seconds (CI, Linux, 2026-12-24)."""
        with mock.patch.object(rs, "time", mock.Mock(monotonic=lambda: 68.794)):
            for _ in range(rs.MAX_FAILS):
                self.srv.check_pin("192.168.0.7", "0000")
        self.assertEqual(self.events[-1], ("locked", "192.168.0.7", "60"))

    def test_a_new_pin_counts_at_once_and_phones_log_in_again(self):
        self._req("GET", "/api/state")
        self.srv.set_pin("1234")
        self.assertEqual(self._req("GET", "/api/state")[0], 401)
        self.assertEqual(self._req("GET", "/api/state", pin="1234")[0], 200)
        self.assertEqual([e[0] for e in self.events].count("login"), 2)

    def test_a_failing_listener_never_breaks_a_request(self):
        self.srv.on_event = mock.Mock(side_effect=RuntimeError("boom"))
        self.assertEqual(self._req("GET", "/", pin=None)[0], 200)


class FailureBudgetTest(unittest.TestCase):
    """The per-address lockout is beaten by changing addresses; a budget for
    the whole network is not. Phones already in keep working through it."""

    def setUp(self):
        self.events = []
        self.srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: None,
                                   on_event=lambda *e: self.events.append(e))
        patcher = mock.patch.multiple(rs, MAX_FAILS=100, GLOBAL_MAX_FAILS=3)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _flood(self):
        for i in range(rs.GLOBAL_MAX_FAILS):
            self.srv.check_pin(f"10.0.0.{i + 1}", "0000")

    def test_a_request_without_a_pin_guesses_nothing_and_costs_nothing(self):
        """R11: a probe with no PIN header spent the budget like a guess, and
        nothing in the log said so. The page itself never asks without one."""
        for i in range(rs.GLOBAL_MAX_FAILS):
            self.assertEqual(self.srv.check_pin(f"10.0.0.{i + 1}", ""), 401)
        self.assertEqual(self.srv.check_pin("10.0.0.99", "4711"), 200)

    def test_wrong_pins_from_many_addresses_pause_new_logins(self):
        self._flood()
        self.assertEqual(self.srv.check_pin("10.0.0.99", "4711"), 429)

    def test_a_phone_already_in_keeps_working(self):
        session = self.srv.open_session()
        self._flood()
        self.assertEqual(self.srv.check_pin("10.0.0.50", "4711", session=session), 200)

    def test_a_phone_already_in_keeps_working_on_a_new_address(self):
        """D4, Marcel 2026-12-04: a phone that walks from one access point to
        the next, or a mobile phone in the tunnel, gets a new address; its
        session, not its address, says it is in."""
        session = self.srv.open_session()
        self.srv.logged_in("10.0.0.50")
        self._flood()
        self.assertEqual(self.srv.check_pin("10.0.0.77", "4711", session=session), 200)

    def test_a_known_address_without_a_session_is_frozen_out(self):
        """Another phone behind the same address (a hotel NAT, the tunnel's
        mobile carrier) is no phone already in."""
        self.srv.logged_in("10.0.0.50")
        self._flood()
        self.assertEqual(self.srv.check_pin("10.0.0.50", "4711"), 429)

    def test_a_made_up_session_is_no_session(self):
        self.srv.open_session()
        self._flood()
        self.assertEqual(self.srv.check_pin("10.0.0.50", "4711", session="x" * 43), 429)

    def test_a_session_does_not_stand_in_for_the_pin(self):
        session = self.srv.open_session()
        self._flood()
        self.assertEqual(self.srv.check_pin("10.0.0.50", "0000", session=session), 401)

    def test_a_new_pin_ends_every_session(self):
        session = self.srv.open_session()
        self.srv.set_pin("2468")
        self._flood()
        self.assertTrue(self.srv.frozen[False])
        self.assertEqual(self.srv.check_pin("10.0.0.50", "2468", session=session), 429)

    def test_the_freeze_outlasts_the_window_and_every_slot(self):
        """A 4-digit PIN with one guess every ten seconds all evening is found
        about one time in five. Once the budget is spent, new logins stay
        frozen, even with the right PIN, until the operator makes up a new one."""
        with mock.patch.object(rs.time, "monotonic", return_value=1000.0):
            self._flood()
        for later in (1011.0, 1000.0 + rs.GLOBAL_WINDOW_SECS + 1, 1000.0 + 5 * 3600):
            with mock.patch.object(rs.time, "monotonic", return_value=later):
                self.assertEqual(self.srv.check_pin("10.0.0.99", "4711"), 429)
                self.assertEqual(self.srv.check_pin("10.0.0.98", "0000"), 429)

    def test_a_new_pin_reopens_logins_after_the_freeze(self):
        with mock.patch.object(rs.time, "monotonic", return_value=1000.0):
            self._flood()
        with mock.patch.object(rs.time, "monotonic", return_value=1000.0 + 3600):
            self.assertEqual(self.srv.check_pin("10.0.0.99", "4711"), 429)
            self.srv.set_pin("4711")
            self.assertEqual(self.srv.check_pin("10.0.0.99", "4711"), 200)

    def test_a_new_pin_starts_from_a_clean_slate(self):
        """The DJ sets a new PIN because the old one was guessed at, or to let a
        new phone in. Wrong guesses at the old PIN must not keep refusing the
        new one: neither the network pause, nor a per-address lockout."""
        self._flood()
        self.assertEqual(self.srv.check_pin("10.0.0.99", "4711"), 429)
        self.srv.set_pin("2468")
        self.assertEqual(self.srv.check_pin("10.0.0.99", "2468"), 200)

    def test_a_new_pin_lifts_a_lockout_of_one_address_too(self):
        with mock.patch.multiple(rs, MAX_FAILS=2):
            self.srv.check_pin("10.0.0.7", "0000")
            self.srv.check_pin("10.0.0.7", "0000")
            self.assertEqual(self.srv.check_pin("10.0.0.7", "4711"), 429)
            self.srv.set_pin("2468")
            self.assertEqual(self.srv.check_pin("10.0.0.7", "2468"), 200)

    def test_the_pause_is_reported_once(self):
        self._flood()
        self.srv.check_pin("10.0.0.98", "0000")
        paused = [e for e in self.events if e[0] == "locked_all"]
        self.assertEqual(paused, [("locked_all", "", "")])

    def test_a_flood_through_the_tunnel_leaves_the_venue_network_in(self):
        """R4: anyone on the internet who knows the URL could keep the
        operator's new phone on the hall's Wi-Fi out for ten minutes."""
        for i in range(rs.GLOBAL_MAX_FAILS):
            self.srv.check_pin(f"203.0.113.{i + 1}", "0000", via_tunnel=True)
        self.assertEqual(self.srv.check_pin("10.0.0.99", "4711"), 200)
        self.assertEqual(self.srv.check_pin("198.51.100.4", "4711", via_tunnel=True),
                         429)


class LockoutKeyTest(unittest.TestCase):
    """#3, #20.3: a phone holds a whole IPv6 /64 and may take a new address per
    guess, so the lockout and the logged-in set are keyed by the network."""

    def setUp(self):
        self.srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: None)

    def test_new_ipv6_addresses_in_one_network_do_not_reset_the_lockout(self):
        for i in range(rs.MAX_FAILS):
            self.assertEqual(self.srv.check_pin(f"2001:db8:1:2::{i + 1}", "0000"), 401)
        self.assertEqual(self.srv.check_pin("2001:db8:1:2::ffff", "4711"), 429)

    def test_another_network_is_not_locked_out(self):
        for i in range(rs.MAX_FAILS):
            self.srv.check_pin(f"2001:db8:1:2::{i + 1}", "0000")
        self.assertEqual(self.srv.check_pin("2001:db8:1:3::1", "4711"), 200)

    def test_the_logged_in_set_is_keyed_the_same_way(self):
        self.srv.logged_in("2001:db8:1:2::1")
        self.srv.logged_in("2001:db8:1:2::2")      # same phone, new address
        self.assertEqual(len(self.srv.seen), 1)

    def test_the_lockout_table_does_not_grow_without_end(self):
        """Expired entries go once the table is large."""
        for i in range(rs.MAX_TRACKED * 2):
            self.srv.fails[f"10.{i // 65536}.{i // 256 % 256}.{i % 256}"] = (1, 0.0, 0)
        self.srv.check_pin("192.168.0.9", "0000")
        self.assertLessEqual(len(self.srv.fails), rs.MAX_TRACKED)

    def test_the_prune_keeps_how_often_an_address_was_locked_out(self):
        # Review 12-07 F79: an expired lockout went with its round, so the
        # next guesses from that address started at one minute again.
        for i in range(rs.MAX_TRACKED * 2):
            self.srv.fails[f"10.{i // 65536}.{i // 256 % 256}.{i % 256}"] = (1, 0.0, 0)
        self.srv.fails["192.168.0.7"] = (0, 0.0, 3)
        self.srv.check_pin("192.168.0.9", "0000")
        self.assertEqual(self.srv.fails["192.168.0.7"], (0, 0.0, 3))


class VanishedPhoneTest(unittest.TestCase):
    """#16.6: a phone that leaves before the answer is written is no error; the
    server printed a traceback for it."""

    def test_a_write_to_a_closed_socket_is_ignored(self):
        for handler in (rs._Handler, gs._Handler):
            with self.subTest(handler=handler.server_version):
                fake = mock.Mock()
                fake.wfile.write.side_effect = BrokenPipeError
                handler.send_reply(fake, 200, b"body")      # must not raise
                self.assertTrue(fake.close_connection)

            with self.subTest(handler=handler.server_version, at="headers"):
                fake = mock.Mock()
                fake.end_headers.side_effect = ConnectionResetError
                handler.send_reply(fake, 200, b"body")
                self.assertTrue(fake.close_connection)


class IdleConnectionTest(unittest.TestCase):
    def test_a_stranger_gets_a_short_deadline_and_a_logged_in_phone_ten_minutes(self):
        """#1: ten minutes before anyone had shown the PIN let a handful of
        silent sockets hold as many threads for that long."""
        self.assertEqual(rs.IDLE_SECS, 600)
        self.assertLess(rs._Handler.timeout, 60)
        seen = {}
        real = rs._Handler.send_reply

        def send(handler, status, *a, **k):
            seen[handler.path] = handler.connection.gettimeout()
            return real(handler, status, *a, **k)

        srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: None,
                              host="127.0.0.1", port=0)
        srv.start()
        self.addCleanup(srv.stop)
        with mock.patch.object(rs._Handler, "send_reply", send):
            for path, pin in (("/", None), ("/api/state", "0000"), ("/api/state", "4711")):
                conn = LocalConnection(srv.port)
                conn.request("GET", path, headers={rs.PIN_HEADER: pin} if pin else {})
                conn.getresponse().read()
                conn.close()
                seen[(path, pin)] = seen.pop(path)
        self.assertEqual(seen[("/", None)], rs._Handler.timeout)
        self.assertEqual(seen[("/api/state", "0000")], rs._Handler.timeout)
        self.assertEqual(seen[("/api/state", "4711")], rs.IDLE_SECS)

    def test_connections_past_the_cap_get_no_thread(self):
        """#1: every connection started a thread, however many were open."""
        srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: None,
                              host="127.0.0.1", port=0)
        with mock.patch.object(rs, "MAX_CONNECTIONS", 1):
            srv.start()
        self.addCleanup(srv.stop)
        idle = socket.create_connection(("127.0.0.1", srv.port), timeout=HANG_GUARD_S)
        self.addCleanup(idle.close)
        time.sleep(0.3)                       # accepted, its thread waits for a line
        with socket.create_connection(("127.0.0.1", srv.port), timeout=HANG_GUARD_S) as extra:
            self.assertEqual(extra.recv(1), b"")      # closed at once, no thread
        idle.close()
        for _ in range(30):                   # its thread sees the close and ends
            try:
                conn = LocalConnection(srv.port)
                conn.request("GET", "/")
                status = conn.getresponse().status
                conn.close()
                break
            except (ConnectionError, http.client.HTTPException):
                time.sleep(0.1)
        self.assertEqual(status, 200)

    def test_a_connection_that_never_speaks_is_dropped(self):
        srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: None,
                              host="127.0.0.1", port=0)
        with mock.patch.object(rs._Handler, "timeout", 0.2):
            srv.start()
            self.addCleanup(srv.stop)
            with socket.create_connection(("127.0.0.1", srv.port), timeout=HANG_GUARD_S) as sock:
                self.assertEqual(sock.recv(1), b"")    # closed by the server


class SlowBodyTest(unittest.TestCase):
    """S7: a POST that never sends its body must not hold a handler thread
    for the ten-minute idle time. The PIN is checked before the body is read,
    and the body has a few seconds in all, not per byte."""

    def setUp(self):
        self.calls = []
        self.srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: self.calls.append(c),
                                   host="127.0.0.1", port=0)
        self.srv.start()
        self.addCleanup(self.srv.stop)

    def _head_only(self, pin, length=100):
        sock = socket.create_connection(("127.0.0.1", self.srv.port), timeout=HANG_GUARD_S)
        self.addCleanup(sock.close)
        sock.sendall((f"POST /api/cmd HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                      f"{rs.PIN_HEADER}: {pin}\r\nContent-Length: {length}\r\n\r\n")
                     .encode())
        return sock

    def test_a_wrong_pin_is_answered_without_waiting_for_the_body(self):
        sock = self._head_only("0000")
        self.assertTrue(sock.recv(64).startswith(b"HTTP/1.0 401"))

    def test_a_body_that_never_comes_is_given_up(self):
        with mock.patch.object(rs, "BODY_SECS", 0.3):
            sock = self._head_only("4711")
            sock.sendall(b'{"cmd"')                  # a start, then nothing
            self.assertEqual(sock.recv(64), b"")     # closed, no answer
        self.assertEqual(self.calls, [])


class PageTest(unittest.TestCase):
    def test_the_page_speaks_the_desks_language(self):
        """A screen reader reads German words with a German voice."""
        self.assertIn('<html lang="de">', page_html({"lang": "de"}))
        self.assertIn('<html lang="en">', page_html({}))

    def test_the_transport_buttons_are_named_in_the_desks_language(self):
        """⏮ ▶ ⏭ are pictures: a screen reader says their names instead."""
        html = page_html({"prev": "Vorheriger Titel", "play_pause": "Wiedergabe / Pause",
                          "next_title": "Nächster Titel"})
        for cmd, key, word in (("prev", "prev", "Vorheriger Titel"),
                               ("toggle", "play_pause", "Wiedergabe / Pause"),
                               ("next", "next_title", "Nächster Titel")):
            self.assertIn(f'"{key}": "{word}"', html)
            self.assertIn(f'button[data-cmd="{cmd}"]\').setAttribute("aria-label", L.{key})',
                          html)
        self.assertNotIn('aria-label="previous"', html)

    def test_a_language_that_is_no_code_falls_back_to_english(self):
        html = page_html({"lang": '"><script>x'})
        self.assertIn('<html lang="en">', html)
        self.assertNotIn("<script>x", html)

    def test_the_qr_codes_pin_is_taken_from_the_address(self):
        # The QR code holds http://…/#pin=1234: the page keeps the PIN and
        # wipes it from the address bar.
        html = page_html({})
        self.assertIn("location.hash", html)
        self.assertIn("history.replaceState", html)

    def test_the_buttons_wear_the_big_players_icons(self):
        """The same artwork as the player card, not the system's emoji."""
        from shared.appearance.iconset import SVG
        html = page_html({})
        for name in ("prev", "play_circle", "pause_circle", "next",
                     "fade_out", "panic", "stop", "speak"):
            self.assertIn(SVG[name][1], html, name)
        for emoji in ("&#x23EE;", "&#x23EF;", "&#x23ED;", "1F509", "1F6D1", "25A0"):
            self.assertNotIn(emoji, html)

    def test_the_lockout_text_points_to_a_new_pin(self):
        """A 429 also answers a phone while new logins are frozen, which only
        a new PIN at the desk lifts: "wait a minute" would wait forever."""
        html = page_html({})
        self.assertNotIn("wait a minute", html)
        self.assertIn("new PIN", html)


class AnnounceTest(unittest.TestCase):
    def test_the_phone_can_switch_the_announcement(self):
        self.assertIn("announce", rs.COMMANDS)
        html = page_html({"announce": "Ansage"})
        self.assertIn('data-cmd="announce"', html)
        self.assertIn('"announce": "Ansage"', html)
        self.assertIn("s.announce", html)        # lit while it is on


class SwitchesTest(unittest.TestCase):
    def test_the_phone_can_switch_crossfade_and_auto_advance(self):
        for cmd in ("xfade", "advance"):
            self.assertIn(cmd, rs.COMMANDS)
            self.assertIn(f'data-cmd="{cmd}"', page_html({}))
        html = page_html({"xfade": "Überblenden", "manual": "Manuell"})
        self.assertIn('"xfade": "Überblenden"', html)
        self.assertIn('"manual": "Manuell"', html)
        self.assertIn('"auto": "Auto"', html)
        self.assertIn("s.xfade", html)           # lit while on, gone when it can't run
        self.assertIn("s.advance", html)         # ⏭ Auto or ✋ Manual

    def test_they_wear_the_desks_icons(self):
        from shared.appearance.iconset import SVG
        html = page_html({})
        for name in ("shuffle", "next", "hand"):
            self.assertIn(SVG[name][1], html, name)


class AccessTest(unittest.TestCase):
    """Impeccable audit 2026-12-18 of the phone remote."""

    def test_fields_and_answers_have_names_a_screen_reader_reads(self):
        html = page_html({})
        self.assertIn('aria-labelledby="l_pin"', html)
        self.assertIn('aria-labelledby="l_volume"', html)
        self.assertIn('<div id="msg" role="status" aria-live="polite">', html)

    def test_a_keyboard_reaches_the_next_titles(self):
        html = page_html({})
        self.assertIn('d.tabIndex = 0; d.setAttribute("role", "button")', html)
        self.assertIn('e.key === "Enter"', html)

    def test_a_pad_label_reads_on_the_colour_the_dj_gave_it(self):
        html = page_html({})
        self.assertIn("b.style.color = inkOn(p.colour)", html)


class PinTest(unittest.TestCase):
    def test_new_pin_is_four_digits(self):
        for _ in range(50):
            p = rs.new_pin()
            self.assertEqual(len(p), 4)
            self.assertTrue(p.isdigit())

    def test_a_tunnel_pin_is_eight_digits(self):
        for _ in range(50):
            p = rs.new_pin(rs.TUNNEL_PIN_DIGITS)
            self.assertEqual(len(p), 8)
            self.assertTrue(p.isdigit())


class DeskHostTest(unittest.TestCase):
    """S6: after a DNS rebind a website's own name points at this PC, and the
    browser then sends that name as the Host. Only names that are this desk
    itself are answered."""

    TUNNEL = "quiet-river-1234.trycloudflare.com"

    def test_addresses_on_the_lan_and_localhost_are_the_desk(self):
        for host in ("192.168.1.5:8765", "10.0.0.2", "127.0.0.1:8765",
                     "[fe80::1]:8765", "[::1]", "localhost:8765", "LOCALHOST"):
            self.assertTrue(rs.desk_host(host, ""), host)

    def test_other_names_are_not(self):
        for host in ("evil.example:8765", "evil.example", "8.8.8.8:8765", "",
                     None, "192.168.1.5.evil.example", self.TUNNEL):
            self.assertFalse(rs.desk_host(host, ""), host)

    def test_the_tunnel_name_while_the_tunnel_is_up(self):
        self.assertTrue(rs.desk_host(self.TUNNEL, self.TUNNEL))
        self.assertTrue(rs.desk_host(self.TUNNEL.upper() + ":443", self.TUNNEL))
        self.assertFalse(rs.desk_host("other-name-9.trycloudflare.com", self.TUNNEL))

    def test_the_server_turns_a_foreign_host_away(self):
        srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: None,
                              host="127.0.0.1", port=0)
        srv.start()
        self.addCleanup(srv.stop)

        def status(host, path="/"):
            conn = LocalConnection(srv.port)
            conn.request("GET", path, headers={"Host": host, rs.PIN_HEADER: "4711"})
            out = conn.getresponse().status
            conn.close()
            return out

        self.assertEqual(status("evil.example:%d" % srv.port), 403)
        self.assertEqual(status("evil.example", "/api/state"), 403)
        self.assertEqual(status(self.TUNNEL), 403)
        self.assertEqual(status("localhost:%d" % srv.port), 200)
        srv.set_tunnel("https://" + self.TUNNEL)
        self.assertEqual(status(self.TUNNEL, "/api/state"), 200)
        srv.set_tunnel("")
        self.assertEqual(status(self.TUNNEL), 403)


def gated(handler_class, app, peer: str):
    """A handler as after the headers of `peer`, with a valid Host and no
    connection behind it; what it answers lands in `replies`."""
    handler = handler_class.__new__(handler_class)
    handler.client_address = (peer, 1)
    handler.headers = {"Host": "localhost"}
    handler.server = types.SimpleNamespace(remote=app, guests=app)
    handler.replies = []
    handler.send_reply = lambda status, *_rest: handler.replies.append(status)
    return handler


class PublicPeerTest(unittest.TestCase):
    """Review 2026-12-22 QB2: a caller from outside the local network is
    turned away though its Host header is right."""

    def setUp(self):
        self.srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: None,
                                   host="127.0.0.1", port=0)

    def test_a_public_address_is_refused(self):
        handler = gated(rs._Handler, self.srv, "8.8.8.8")
        self.assertFalse(handler._gate(need_pin=False))
        self.assertEqual(handler.replies, [403])

    def test_the_guest_server_refuses_it_too(self):
        guests = gs.GuestServer(on_request=lambda r: None, host="127.0.0.1", port=0)
        handler = gated(gs._Handler, guests, "8.8.8.8")
        self.assertIsNone(handler._gate())
        self.assertEqual(handler.replies, [403])

    def test_a_local_address_is_let_in(self):
        handler = gated(rs._Handler, self.srv, "192.168.1.20")
        self.assertTrue(handler._gate(need_pin=False))
        self.assertEqual(handler.replies, [])


class TunnelPhoneTest(unittest.TestCase):
    """Behind the tunnel every request comes from 127.0.0.1: the phone's own
    address (CF-Connecting-IP) is what logs in and what gets locked out."""

    def setUp(self):
        self.events = []
        self.srv = rs.RemoteServer(pin="12345678", on_command=lambda c, a: None,
                                   host="127.0.0.1", port=0,
                                   on_event=lambda *e: self.events.append(e))
        self.srv.start()
        self.addCleanup(self.srv.stop)
        self.srv.set_tunnel("https://quiet-river-1234.trycloudflare.com")

    def _state(self, pin, phone=None):
        conn = LocalConnection(self.srv.port)
        headers = {rs.PIN_HEADER: pin}
        if phone:
            headers["CF-Connecting-IP"] = phone
        conn.request("GET", "/api/state", headers=headers)
        status = conn.getresponse().status
        conn.close()
        return status

    def test_one_phone_locked_out_leaves_the_other_in(self):
        for _ in range(rs.MAX_FAILS):
            self._state("00000000", phone="203.0.113.7")
        self.assertEqual(self._state("12345678", phone="203.0.113.7"), 429)
        self.assertEqual(self._state("12345678", phone="198.51.100.4"), 200)
        self.assertIn(("login", "198.51.100.4", ""), self.events)

    def test_a_flood_through_the_tunnel_pauses_only_the_tunnel(self):
        with mock.patch.multiple(rs, MAX_FAILS=100, GLOBAL_MAX_FAILS=3):
            for i in range(rs.GLOBAL_MAX_FAILS):
                self._state("00000000", phone=f"203.0.113.{i + 1}")
            self.assertEqual(self._state("12345678", phone="198.51.100.4"), 429)
            self.assertEqual(self._state("12345678"), 200)   # the desk's own network

    def test_without_a_tunnel_the_header_is_not_believed(self):
        """S6: with no tunnel running, a loopback request naming a new phone
        per try would get a fresh lockout budget every time."""
        self.srv.set_tunnel("")
        for _ in range(rs.MAX_FAILS):
            self._state("00000000", phone="203.0.113.7")
        self.assertEqual(self._state("12345678", phone="198.51.100.4"), 429)


class SessionCookieTest(unittest.TestCase):
    """D4: the right PIN hands the phone a session in a cookie; while new
    logins are frozen, the phones holding one keep working."""

    def setUp(self):
        self.srv = rs.RemoteServer(pin="4711", on_command=lambda c, a: None,
                                   host="127.0.0.1", port=0)
        self.srv.start()
        self.addCleanup(self.srv.stop)

    def _state(self, pin="4711", cookie=None, phone=None):
        conn = LocalConnection(self.srv.port)
        headers = {rs.PIN_HEADER: pin}
        if cookie:
            headers["Cookie"] = cookie
        if phone:
            headers["CF-Connecting-IP"] = phone
        conn.request("GET", "/api/state", headers=headers)
        resp = conn.getresponse()
        resp.read()
        conn.close()
        return resp.status, resp.getheader("Set-Cookie")

    @staticmethod
    def _session(set_cookie: str) -> str:
        return set_cookie.split(";", 1)[0]       # "dp_session=…"

    # ===== Acceptance criteria =====

    def test_a_phone_with_its_cookie_keeps_working_through_the_freeze(self):
        status, set_cookie = self._state()
        self.assertEqual(status, 200)
        with mock.patch.multiple(rs, MAX_FAILS=100, GLOBAL_MAX_FAILS=3):
            for i in range(rs.GLOBAL_MAX_FAILS):
                self.srv.check_pin(f"10.0.0.{i + 1}", "0000")
            self.assertEqual(self._state(cookie=self._session(set_cookie))[0], 200)
            self.assertEqual(self._state()[0], 429)

    # ===== Core behavior =====

    def test_the_cookie_is_for_the_api_and_hidden_from_scripts(self):
        _status, set_cookie = self._state()
        name, _, token = self._session(set_cookie).partition("=")
        self.assertEqual(name, rs.SESSION_COOKIE)
        self.assertGreaterEqual(len(token), 32)
        attributes = [a.strip().lower() for a in set_cookie.split(";")[1:]]
        self.assertIn("path=/api", attributes)
        self.assertIn("httponly", attributes)
        self.assertIn("samesite=strict", attributes)
        self.assertNotIn("secure", attributes)   # plain http on the venue network

    def test_through_the_tunnel_the_cookie_is_sent_over_https_only(self):
        self.srv.set_pin("12345678")
        self.srv.set_tunnel("https://quiet-river-1234.trycloudflare.com")
        _status, set_cookie = self._state(pin="12345678", phone="198.51.100.4")
        self.assertIn("secure", [a.strip().lower() for a in set_cookie.split(";")])

    def test_a_phone_with_its_cookie_gets_no_new_one(self):
        _status, set_cookie = self._state()
        self.assertIsNone(self._state(cookie=self._session(set_cookie))[1])

    def test_a_wrong_pin_gets_no_cookie(self):
        self.assertEqual(self._state(pin="0000"), (401, None))

    # ===== Coverage and null checks =====

    def test_a_broken_cookie_header_is_no_session(self):
        status, set_cookie = self._state(cookie='dp_session="; ;;=')
        self.assertEqual(status, 200)
        self.assertIsNotNone(set_cookie)

    def test_the_sessions_do_not_grow_without_end(self):
        for _ in range(rs.MAX_TRACKED + 5):
            self.srv.open_session()
        self.assertLessEqual(len(self.srv.sessions), rs.MAX_TRACKED)


if __name__ == "__main__":
    unittest.main()
