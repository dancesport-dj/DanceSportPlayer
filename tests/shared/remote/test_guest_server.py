"""📨 Guest requests: the small web server guests' phones ask for titles through."""
import http.client
import json
import socket
import time
import types
import unittest
from unittest import mock

from shared.remote import guest_server as gs
from shared.remote import remote_server as rs
from shared.remote.guest_page import (
    GUEST_CODE_HEADER,
    GUEST_DEVICE_HEADER,
    MAX_WISH,
    POLL_SECS,
    guest_page_html,
)
from tests.http_support import HANG_GUARD_S, LocalConnection

SONGS = [("a1b2c3d4", "Moon River", "Andy Williams", "Slow Waltz"),
         ("0f0f0f0f", "Senorita", "Shawn Mendes", "Samba")]


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.events = []
        self.srv = gs.GuestServer(on_request=self.requests.append, host="127.0.0.1", port=0,
                                  labels={"send": "Senden"}, code="ABC234",
                                  on_event=lambda k, g, d: self.events.append((k, g, d)))
        self.srv.set_catalog(SONGS)
        self.srv.start()
        self.addCleanup(self.srv.stop)

    def test_a_second_start_keeps_the_running_server(self):
        """Review 2026-11-29: a second start bound a new server and dropped
        the first, which kept serving with nothing left to stop it."""
        first = self.srv.httpd
        self.srv.start()
        self.assertIs(self.srv.httpd, first)

    def _req(self, method, path, body=None, code: str | None = "ABC234", headers=None):
        conn = LocalConnection(self.srv.port)
        h = dict(headers or {})
        if code is not None:
            h[GUEST_CODE_HEADER] = code
        data = json.dumps(body).encode() if isinstance(body, dict) else body
        if data is not None:
            h["Content-Type"] = "application/json"
        conn.request(method, path, body=data, headers=h)
        resp = conn.getresponse()
        out = resp.status, dict(resp.getheaders()), resp.read()
        conn.close()
        return out

    def test_reloading_the_page_is_one_event_a_minute(self):
        """Review 2026-11-29: the page costs no budget, so anyone holding the
        public link could loop GET / and push the real wishes out of the
        desk's log."""
        for _ in range(5):
            self._req("GET", "/", code=None)
        self.assertEqual([e for e in self.events if e[0] == "page"],
                         [("page", "127.0.0.1", "")])

    def test_made_up_phone_ids_do_not_add_page_events(self):
        for phone in range(5):
            self._req("GET", "/", code=None, headers={GUEST_DEVICE_HEADER: f"{phone:032x}"})
        self.assertEqual(self._events("page"), [("page", "127.0.0.1", "")])

    def _events(self, kind: str) -> list:
        return [e for e in self.events if e[0] == kind]

    def test_repeated_refusals_are_one_event_a_minute(self):
        """Review 2026-12-22 SEC4: a loop of them pushed the useful lines out
        of the desk's log. A page load before does not hide the refusal."""
        self._req("GET", "/", code=None)
        for _ in range(5):
            self.assertEqual(self._req("GET", "/", code=None, headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self._events("refused"), [("refused", "127.0.0.1", "")])

    def test_a_refusal_after_the_minute_is_an_event_again(self):
        with mock.patch.object(rs, "NOTE_SECS", 0):
            for _ in range(2):
                self._req("GET", "/", code=None, headers={"Host": "evil.example"})
        self.assertEqual(len(self._events("refused")), 2)

    def test_a_spent_budget_is_one_event_a_minute(self):
        self.srv.budget = gs.Budget(per_guest=0)
        self.srv.reads = gs.Budget(per_guest=0)
        for _ in range(3):
            self.assertEqual(self.srv.take("10.0.0.9", {"text": "a wish"}), 429)
            self.assertEqual(self.srv.withdraw("10.0.0.9", {"text": "a wish"}), 429)
        self.srv.take("10.0.0.10", {"text": "a wish"})
        self.assertEqual(self._events("too_many"),
                         [("too_many", "10.0.0.9", ""), ("too_many", "10.0.0.10", "")])

    def test_a_204_carries_no_content_length(self):
        status, headers, _ = self._req("POST", "/api/request", {"song": "a1b2c3d4"})
        self.assertEqual(status, 204)
        self.assertNotIn("Content-Length", headers)

    def test_the_page_needs_no_code_and_carries_the_labels(self):
        status, headers, body = self._req("GET", "/", code=None)
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn("connect-src 'self'", headers["Content-Security-Policy"])
        self.assertIn(b'"send": "Senden"', body)
        self.assertNotIn(b"ABC234", body)

    def test_no_other_page_may_frame_it(self):
        """R8: a page of any site could show this one in a frame and lure taps."""
        _s, headers, _b = self._req("GET", "/", code=None)
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Frame-Options"], "DENY")

    def test_the_title_list_needs_the_code(self):
        self.assertEqual(self._req("GET", "/api/catalog", code=None)[0], 403)
        self.assertEqual(self._req("GET", "/api/catalog", code="ZZZZZZ")[0], 403)
        status, _h, body = self._req("GET", "/api/catalog")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["songs"][1],
                         ["0f0f0f0f", "Senorita", "Shawn Mendes", "Samba"])

    def test_now_playing_is_shared(self):
        self.srv.publish_now({"title": "Moon River", "dance": "Slow Waltz"})
        status, _h, body = self._req("GET", "/api/now")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"title": "Moon River", "dance": "Slow Waltz"})

    def test_the_seconds_left_count_down_between_publishes(self):
        """📨 The page reads again when the title ends: the server tells the
        seconds left as of the read, not as of the desk's last publish."""
        clock = [1000.0]
        with mock.patch.object(gs.time, "monotonic", lambda: clock[0]):
            self.srv.publish_now({"title": "Moon River", "left": 30.0})
            self.assertEqual(self.srv.now_for("127.0.0.1")["left"], 30.0)
            clock[0] += 12
            self.assertEqual(self.srv.now_for("127.0.0.1")["left"], 18.0)
            clock[0] += 60
            self.assertEqual(self.srv.now_for("127.0.0.1")["left"], 0.0)
            self.srv.publish_now({"title": "Moon River"})
            self.assertNotIn("left", self.srv.now_for("127.0.0.1"))

    def test_a_library_title_reaches_the_desk(self):
        self.assertEqual(self._req("POST", "/api/request", {"song": "a1b2c3d4"})[0], 204)
        self.assertEqual(self.requests, [{"song": "a1b2c3d4", "guest": "127.0.0.1"}])
        self.assertIn(("request", "127.0.0.1", "a1b2c3d4"), self.events)

    def test_a_wish_arrives_cleaned(self):
        wish = "  Dancing\x00 Queen\n\tplease " + "x" * 300
        self.assertEqual(self._req("POST", "/api/request", {"text": wish})[0], 204)
        self.assertEqual(len(self.requests), 1)
        text = self.requests[0]["text"]
        self.assertTrue(text.startswith("Dancing Queen please x"))
        self.assertEqual(len(text), MAX_WISH)

    def test_a_guest_name_comes_along_cleaned_and_names_the_guest_in_the_log(self):
        """Owner's request, 2026-12-20: a guest may give a name, so the DJ
        knows who asked better than by an address."""
        name = " Anna\n " + "x" * 100
        self.assertEqual(self._req("POST", "/api/request",
                                   {"song": "a1b2c3d4", "name": name})[0], 204)
        sent = self.requests[0]["name"]
        self.assertTrue(sent.startswith("Anna x"))
        self.assertEqual(len(sent), gs.MAX_NAME)
        self.assertIn(("request", f"{sent} (127.0.0.1)", "a1b2c3d4"), self.events)

    def test_no_name_or_a_wrong_one_sends_none(self):
        for name in (None, "  ", 5, ["Anna"]):
            self.requests.clear()
            body = {"text": "Dancing Queen"} if name is None else {"text": "Dancing Queen", "name": name}
            self.assertEqual(self._req("POST", "/api/request", body)[0], 204, name)
            self.assertNotIn("name", self.requests[0], name)

    def test_bad_requests_are_refused(self):
        for body in ({"song": "nothere"}, {"text": "  \n "}, {"song": 5},
                     {"song": "a1b2c3d4", "text": "both"}, {}, b"[1]", b"{nope"):
            self.assertEqual(self._req("POST", "/api/request", body)[0], 400, body)
        self.assertEqual(self.requests, [])

    def test_a_request_needs_the_code(self):
        self.assertEqual(self._req("POST", "/api/request", {"song": "a1b2c3d4"},
                                   code="ZZZZZZ")[0], 403)
        self.assertEqual(self.requests, [])

    def test_a_large_body_is_refused(self):
        big = json.dumps({"text": "x" * 2000}).encode()
        self.assertEqual(self._req("POST", "/api/request", big)[0], 413)
        self.assertEqual(self.requests, [])

    def test_a_guest_has_a_budget(self):
        for _ in range(gs.PER_GUEST):
            self.assertEqual(self._req("POST", "/api/request", {"text": "one more"})[0], 204)
        self.assertEqual(self._req("POST", "/api/request", {"text": "one more"})[0], 429)
        self.assertEqual(len(self.requests), gs.PER_GUEST)
        self.assertIn(("too_many", "127.0.0.1", ""), self.events)

    def _own_server(self, **limits):
        """A server started under `limits` (module constants patched)."""
        with mock.patch.multiple(gs, **limits):
            srv = gs.GuestServer(on_request=self.requests.append, host="127.0.0.1",
                                 port=0, code="ABC234")
            srv.start()
        self.addCleanup(srv.stop)
        self.srv = srv

    def test_reading_has_a_budget_of_its_own(self):
        """R5: with the right code the title list and what is playing could be
        asked for without end."""
        self._own_server(READS_PER_GUEST=3)
        for path in ("/api/catalog", "/api/now", "/api/catalog"):
            self.assertEqual(self._req("GET", path)[0], 200, path)
        self.assertEqual(self._req("GET", "/api/now")[0], 429)
        self.assertEqual(self._req("POST", "/api/request", {"text": "hi"})[0], 204)

    def test_connections_past_the_cap_get_no_thread(self):
        """R5: every connection started a thread, however many were open."""
        self._own_server(MAX_CONNECTIONS=1)
        idle = socket.create_connection(("127.0.0.1", self.srv.port), timeout=HANG_GUARD_S)
        self.addCleanup(idle.close)
        time.sleep(0.3)                       # accepted, its thread waits for a line
        with self.assertRaises((ConnectionError, http.client.HTTPException)):
            self._req("GET", "/api/now")
        idle.close()
        for _ in range(30):                   # its thread sees the close and ends
            try:
                status = self._req("GET", "/api/now")[0]
                break
            except (ConnectionError, http.client.HTTPException):
                time.sleep(0.1)
        self.assertEqual(status, 200)

    def test_guests_behind_the_tunnel_each_have_their_own(self):
        self.srv.set_tunnel("https://quiet-river-1234.trycloudflare.com")
        for guest in ("203.0.113.7", "198.51.100.9"):
            hdr = {"CF-Connecting-IP": guest}
            for _ in range(gs.PER_GUEST):
                self.assertEqual(self._req("POST", "/api/request", {"text": "hi"},
                                           headers=hdr)[0], 204)
            self.assertEqual(self._req("POST", "/api/request", {"text": "hi"},
                                       headers=hdr)[0], 429)

    def _hall(self, phones, per_phone, send):
        """`phones` pages on one Wi-Fi, all behind the hall's one address."""
        self.srv.set_tunnel("https://quiet-river-1234.trycloudflare.com")
        return [send({**self._phone(n), "CF-Connecting-IP": "203.0.113.7"}, n, i)
                for n in range(phones) for i in range(per_phone)]

    def test_a_hall_behind_the_tunnel_keeps_reading(self):
        """Review 2026-12-22 (RT2): from the 7th phone on one Wi-Fi the page
        froze: the address had three phones' reads, for polls 10 s apart."""
        self.srv.set_tunnel("https://quiet-river-1234.trycloudflare.com")
        polls = gs.WINDOW_SECS // POLL_SECS
        self.assertTrue(all(self.srv.spend_read(gs.guest_id("203.0.113.7", f"{n:032x}"))
                            for n in range(60) for _poll in range(polls)))

    def test_a_hall_behind_the_tunnel_asks_for_more_than_three_phones_titles(self):
        """Review 2026-12-22 (RT2): the fourth guest on one Wi-Fi got nothing."""
        self.srv.set_catalog([(f"id{i}", f"Song {i}", "", "Samba") for i in range(150)])
        self.srv.set_title_cap(5)
        self.assertEqual(self._hall(30, 5, lambda hdr, n, i: self._req(
            "POST", "/api/request", {"song": f"id{n * 5 + i}"}, headers=hdr)[0]), [204] * 150)

    def test_one_address_behind_the_tunnel_never_has_it_all(self):
        """An ID costs nothing to make: the rest of the guests keep a share of
        every budget all of them draw on."""
        for phones, each, everyone in (
                (gs.TUNNEL_REQUEST_PHONES, gs.PER_GUEST, gs.ALL_GUESTS),
                (gs.TUNNEL_READ_PHONES, gs.READS_PER_GUEST, gs.ALL_READS)):
            self.assertLessEqual(phones * each, 0.75 * everyone)

    def test_the_tunnels_end_brings_three_phones_an_address_back(self):
        self.srv.set_catalog([(f"id{i}", f"Song {i}", "", "Samba") for i in range(9)])
        self.srv.set_title_cap(1)
        self._hall(4, 1, lambda hdr, n, i: self._req(
            "POST", "/api/request", {"song": f"id{n}"}, headers=hdr))
        self.srv.set_tunnel("")
        self.assertEqual([self._req("POST", "/api/request", {"song": f"id{n}"},
                                    headers=self._phone(n))[0] for n in range(4)],
                         [204, 204, 204, 409])

    def test_guessing_the_code_runs_out(self):
        for _ in range(gs.PER_GUEST):
            self.assertEqual(self._req("GET", "/api/catalog", code="WRONG1")[0], 403)
        self.assertEqual(self._req("GET", "/api/catalog", code="WRONG1")[0], 429)
        self.assertEqual(sum(1 for e in self.events if e[0] == "bad_code"), gs.PER_GUEST)

    def test_a_refused_code_is_told_apart_from_a_spent_budget(self):
        """Review 2026-12-22 (RT11): both came as a bare 429, and the page
        told the guest to wait where only a new scan helps."""
        self._own_server(READS_PER_GUEST=1)
        self.srv.wrong = gs.Budget(per_guest=1)
        for status in (403, 429):
            got, _h, body = self._req("GET", "/api/now", code="WRONG1")
            self.assertEqual((got, json.loads(body)), (status, {"by": "code"}))
        self._req("GET", "/api/now")
        got, _h, body = self._req("GET", "/api/now")
        self.assertEqual((got, body), (429, b""))

    def test_a_new_code_turns_the_old_link_away(self):
        self.srv.set_code("NEW567")
        self.assertEqual(self._req("GET", "/api/catalog")[0], 403)
        self.assertEqual(self._req("GET", "/api/catalog", code="NEW567")[0], 200)

    def test_no_code_means_closed(self):
        self.srv.set_code("")
        self.assertEqual(self._req("GET", "/api/catalog", code="")[0], 410)
        self.assertEqual(self._req("POST", "/api/request", {"text": "hi"}, code="")[0], 410)
        self.assertEqual(self.requests, [])

    def test_no_other_website_may_call_it(self):
        self.assertEqual(self._req("OPTIONS", "/api/request")[0], 405)
        _s, headers, _b = self._req("GET", "/api/catalog")
        self.assertNotIn("Access-Control-Allow-Origin", headers)

    def test_unknown_paths_are_404(self):
        self.assertEqual(self._req("GET", "/api/state")[0], 404)
        self.assertEqual(self._req("POST", "/api/cmd", {"cmd": "next"})[0], 404)

    def test_a_post_to_an_unknown_path_is_answered_not_reset(self):
        # Closing on an unread body resets the connection on Windows, and a
        # client that reads a moment later sees that instead of the 404.
        conn = LocalConnection(self.srv.port)
        self.addCleanup(conn.close)
        conn.request("POST", "/api/cmd", body=b"x" * 60_000, headers={GUEST_CODE_HEADER: "ABC234"})
        time.sleep(0.3)
        self.assertEqual(conn.getresponse().status, 404)

    def _head_only(self, code):
        sock = socket.create_connection(("127.0.0.1", self.srv.port), timeout=HANG_GUARD_S)
        self.addCleanup(sock.close)
        sock.sendall((f"POST /api/request HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                      f"{GUEST_CODE_HEADER}: {code}\r\nContent-Length: 100\r\n\r\n")
                     .encode())
        return sock

    def test_a_wrong_code_is_answered_without_waiting_for_the_body(self):
        """S7: the code is checked before the body is read."""
        self.assertTrue(self._head_only("WRONG1").recv(64).startswith(b"HTTP/1.0 403"))

    def test_a_body_that_never_comes_is_given_up(self):
        with mock.patch.object(gs, "BODY_SECS", 0.3):
            self.assertEqual(self._head_only("ABC234").recv(64), b"")
        self.assertEqual(self.requests, [])

    def test_with_a_cap_a_guest_asks_for_so_many_titles_an_evening(self):
        """📨 Auto mode: five titles per guest; the sixth gets its own answer."""
        self.srv.set_catalog([(f"id{i}", f"Song {i}", "", "Samba") for i in range(7)])
        self.srv.set_title_cap(5)
        for i in range(5):
            self.assertEqual(self._req("POST", "/api/request", {"song": f"id{i}"})[0], 204)
        self.assertEqual(self._req("POST", "/api/request", {"song": "id5"})[0], 409)
        self.assertEqual(len(self.requests), 5)
        self.assertIn(("title_cap", "127.0.0.1", ""), self.events)

    def test_over_the_cap_the_answer_says_whose_cap_and_how_many(self):
        """Owner's request, 2026-12-19: the guest should read why, not only
        that it is all."""
        self.srv.set_catalog([(f"id{i}", f"Song {i}", "", "Samba") for i in range(17)])
        self.srv.set_title_cap(5)
        for i in range(5):
            self._req("POST", "/api/request", {"song": f"id{i}"}, headers=self._phone(1))
        status, _h, body = self._req("POST", "/api/request", {"song": "id5"},
                                     headers=self._phone(1))
        self.assertEqual((status, json.loads(body)), (409, {"cap": 5, "by": "phone"}))
        for phone, first in ((2, 5), (3, 10)):
            for i in range(first, first + 5):
                self._req("POST", "/api/request", {"song": f"id{i}"}, headers=self._phone(phone))
        status, _h, body = self._req("POST", "/api/request", {"song": "id15"},
                                     headers=self._phone(4))
        self.assertEqual((status, json.loads(body)), (409, {"cap": 5, "by": "address"}))

    def _withdrawing_server(self):
        self.withdrawn = []
        self.srv.on_withdraw = self.withdrawn.append
        return "127.0.0.1#" + "%032x" % 1

    def test_a_guest_takes_back_a_title_that_waits(self):
        """Owner's request, 2026-12-19: a guest may take a wish back."""
        me = self._withdrawing_server()
        self.srv.publish_wishes({me: [{"title": "Moon River", "song": "a1b2c3d4", "state": "waiting"}]})
        status = self._req("POST", "/api/withdraw", {"song": "a1b2c3d4"}, headers=self._phone(1))[0]
        self.assertEqual((status, self.withdrawn), (204, [{"song": "a1b2c3d4", "guest": me}]))

    def test_a_written_wish_is_taken_back_by_its_words(self):
        me = self._withdrawing_server()
        self.srv.publish_wishes({me: [{"title": "Happy Birthday", "state": "inbox"}]})
        status = self._req("POST", "/api/withdraw", {"text": "happy birthday"},
                           headers=self._phone(1))[0]
        self.assertEqual((status, self.withdrawn), (204, [{"text": "happy birthday", "guest": me}]))

    def test_a_placed_title_or_another_phones_title_cannot_be_taken_back(self):
        me = self._withdrawing_server()
        self.srv.publish_wishes({me: [{"title": "Moon River", "song": "a1b2c3d4", "state": "queued"}],
                                 "127.0.0.1#" + "%032x" % 2: [
                                     {"title": "Senorita", "song": "0f0f0f0f", "state": "inbox"}]})
        for song in ("a1b2c3d4", "0f0f0f0f"):
            self.assertEqual(self._req("POST", "/api/withdraw", {"song": song},
                                       headers=self._phone(1))[0], 409, song)
        self.assertEqual(self.withdrawn, [])

    def test_a_withdrawal_names_one_thing(self):
        self._withdrawing_server()
        for body in ({}, {"song": "a1b2c3d4", "text": "x"}, {"song": 5}):
            self.assertEqual(self._req("POST", "/api/withdraw", body,
                                       headers=self._phone(1))[0], 400, body)

    def test_a_guest_out_of_requests_can_still_take_one_back(self):
        """Marcel 2026-12-20: too many requests may slow asking down, never
        taking back."""
        me = self._withdrawing_server()
        for _ in range(gs.PER_GUEST):
            self._req("POST", "/api/request", {"text": "one more"}, headers=self._phone(1))
        self.assertEqual(self._req("POST", "/api/request", {"text": "one more"},
                                   headers=self._phone(1))[0], 429)
        self.srv.publish_wishes({me: [{"title": "Happy Birthday", "state": "inbox"}]})
        self.assertEqual(self._req("POST", "/api/withdraw", {"text": "happy birthday"},
                                   headers=self._phone(1))[0], 204)

    def test_a_withdrawal_spends_the_read_budget(self):
        self._own_server(READS_PER_GUEST=2)
        self._withdrawing_server()
        for _ in range(2):
            self._req("POST", "/api/withdraw", {"text": "x"}, headers=self._phone(1))
        self.assertEqual(self._req("POST", "/api/withdraw", {"text": "x"},
                                   headers=self._phone(1))[0], 429)

    def test_a_released_title_no_longer_counts_against_the_cap(self):
        self.srv.set_catalog([(f"id{i}", f"Song {i}", "", "Samba") for i in range(7)])
        self.srv.set_title_cap(5)
        for i in range(5):
            self._req("POST", "/api/request", {"song": f"id{i}"}, headers=self._phone(1))
        self.srv.release("127.0.0.1#" + "%032x" % 1, "id0")
        self.assertEqual(self._req("POST", "/api/request", {"song": "id5"},
                                   headers=self._phone(1))[0], 204)
        self.assertEqual(self._req("POST", "/api/request", {"song": "id6"},
                                   headers=self._phone(1))[0], 409)

    def test_the_address_keeps_a_title_another_phone_there_asked_for(self):
        self.srv.set_title_cap(5)
        for phone in (1, 2):
            self._req("POST", "/api/request", {"song": "a1b2c3d4"}, headers=self._phone(phone))
        self.srv.release("127.0.0.1#" + "%032x" % 1, "a1b2c3d4")
        self.assertIn("a1b2c3d4", self.srv.asked_here["127.0.0.1"])
        self.srv.release("127.0.0.1#" + "%032x" % 2, "a1b2c3d4")
        self.assertNotIn("a1b2c3d4", self.srv.asked_here["127.0.0.1"])

    def test_the_title_cap_leaves_free_text_alone(self):
        self.srv.set_title_cap(1)
        self.assertEqual(self._req("POST", "/api/request", {"song": "a1b2c3d4"})[0], 204)
        self.assertEqual(self._req("POST", "/api/request", {"text": "more salsa"})[0], 204)

    def test_one_guest_cannot_ask_for_the_same_title_twice(self):
        """Owner's request, 2026-12-20: one guest asks for a title once. The
        second ask is refused and says why; nothing reaches the desk."""
        for cap in (0, 5):            # with or without the auto mode's cap
            with self.subTest(cap=cap):
                self.srv.reset_counts()
                self.srv.set_title_cap(cap)
                self.requests.clear()
                self.assertEqual(self._req("POST", "/api/request", {"song": "a1b2c3d4"},
                                           headers=self._phone(1))[0], 204)
                status, _headers, body = self._req("POST", "/api/request", {"song": "a1b2c3d4"},
                                                   headers=self._phone(1))
                self.assertEqual(status, 409)
                self.assertEqual(json.loads(body)["by"], "same")
                self.assertEqual(len(self.requests), 1)

    def test_another_guest_may_ask_for_the_same_title(self):
        for phone in (1, 2):
            self.assertEqual(self._req("POST", "/api/request", {"song": "a1b2c3d4"},
                                       headers=self._phone(phone))[0], 204)

    def test_a_title_taken_back_may_be_asked_for_again(self):
        self._req("POST", "/api/request", {"song": "a1b2c3d4"}, headers=self._phone(1))
        self.srv.release("127.0.0.1#" + "%032x" % 1, "a1b2c3d4")
        self.assertEqual(self._req("POST", "/api/request", {"song": "a1b2c3d4"},
                                   headers=self._phone(1))[0], 204)

    def test_a_new_code_starts_a_new_evening_for_the_cap(self):
        self.srv.set_title_cap(1)
        self._req("POST", "/api/request", {"song": "a1b2c3d4"})
        self.srv.set_code("NEW567")
        self.assertEqual(self._req("POST", "/api/request", {"song": "0f0f0f0f"},
                                   code="NEW567")[0], 204)

    def test_a_reset_gives_every_guest_their_titles_and_requests_back(self):
        """Marcel, 2026-12-18: a button that resets the counter — without
        the new code that turns every QR photo away."""
        self.srv.set_title_cap(1)
        self._req("POST", "/api/request", {"song": "a1b2c3d4"})
        for _ in range(gs.PER_GUEST - 1):
            self._req("POST", "/api/request", {"text": "hi"})
        self.srv.reset_counts()
        self.assertEqual(self._req("POST", "/api/request", {"song": "0f0f0f0f"})[0], 204)
        self.assertEqual(self.srv.code, "ABC234")

    def test_without_a_cap_titles_are_not_counted(self):
        self.srv.set_catalog([(f"id{i}", f"Song {i}", "", "Samba") for i in range(7)])
        for i in range(7):
            self.assertEqual(self._req("POST", "/api/request", {"song": f"id{i}"})[0], 204)

    def _phone(self, n: int) -> dict:
        """The headers of the n-th phone's page: its own 📱 ID."""
        return {GUEST_DEVICE_HEADER: f"{n:032x}"}

    def test_phones_behind_one_address_each_have_their_own_titles(self):
        """Marcel, 2026-12-18: guests on mobile data share their carrier's
        address; the page's ID tells them apart."""
        self.srv.set_catalog([(f"id{i}", f"Song {i}", "", "Samba") for i in range(12)])
        self.srv.set_title_cap(5)
        for phone, first in ((1, 0), (2, 5)):
            for i in range(first, first + 5):
                self.assertEqual(self._req("POST", "/api/request", {"song": f"id{i}"},
                                           headers=self._phone(phone))[0], 204)
            self.assertEqual(self._req("POST", "/api/request", {"song": "id10"},
                                       headers=self._phone(phone))[0], 409)

    def test_phones_behind_one_address_each_have_their_own_requests(self):
        for phone in (1, 2):
            for _ in range(gs.PER_GUEST):
                self.assertEqual(self._req("POST", "/api/request", {"text": "hi"},
                                           headers=self._phone(phone))[0], 204)
            self.assertEqual(self._req("POST", "/api/request", {"text": "hi"},
                                       headers=self._phone(phone))[0], 429)

    def test_phones_behind_one_address_each_have_their_own_reads(self):
        """Each page polls every 20 s: four phones on one carrier address
        used up that address's reads."""
        self._own_server(READS_PER_GUEST=2)
        for _ in range(2):
            self.assertEqual(self._req("GET", "/api/now", headers=self._phone(1))[0], 200)
        self.assertEqual(self._req("GET", "/api/now", headers=self._phone(1))[0], 429)
        self.assertEqual(self._req("GET", "/api/now", headers=self._phone(2))[0], 200)

    def test_one_address_stops_at_three_phones_worth_of_titles(self):
        """A new ID costs nothing to make: the address keeps a cap of its own."""
        self.srv.set_catalog([(f"id{i}", f"Song {i}", "", "Samba") for i in range(5)])
        self.srv.set_title_cap(1)
        for phone in range(gs.PHONES_PER_ADDRESS):
            self.assertEqual(self._req("POST", "/api/request", {"song": f"id{phone}"},
                                       headers=self._phone(phone))[0], 204)
        self.assertEqual(self._req("POST", "/api/request", {"song": "id4"},
                                   headers=self._phone(99))[0], 409)

    def test_a_malformed_id_counts_as_the_address(self):
        self.srv.set_title_cap(1)
        self._req("POST", "/api/request", {"song": "a1b2c3d4"},
                  headers={GUEST_DEVICE_HEADER: "not-an-id"})
        self.assertEqual(self._req("POST", "/api/request", {"song": "0f0f0f0f"},
                                   headers={GUEST_DEVICE_HEADER: "other"})[0], 409)
        self.assertEqual(self.requests[0]["guest"], "127.0.0.1")

    def test_a_request_names_the_phone_it_came_from(self):
        self._req("POST", "/api/request", {"song": "a1b2c3d4"}, headers=self._phone(7))
        self.assertEqual(self.requests[0]["guest"], "127.0.0.1#" + f"{7:032x}")

    def test_each_phone_hears_where_its_own_titles_are(self):
        mine = [{"title": "Senorita", "state": "queued", "in": 4}]
        self.srv.publish_wishes({"127.0.0.1#" + f"{7:032x}": mine})
        _s, _h, body = self._req("GET", "/api/now", headers=self._phone(7))
        self.assertEqual(json.loads(body)["mine"], mine)
        _s, _h, body = self._req("GET", "/api/now", headers=self._phone(8))
        self.assertNotIn("mine", json.loads(body))

    def test_each_guest_hears_where_their_own_titles_are(self):
        self.srv.publish_now({"title": "Moon River"})
        self.srv.publish_wishes({"127.0.0.1": [{"title": "Senorita", "state": "queued", "in": 4}],
                                 "10.0.0.9": [{"title": "Other", "state": "waiting"}]})
        _s, _h, body = self._req("GET", "/api/now")
        self.assertEqual(json.loads(body), {
            "title": "Moon River",
            "mine": [{"title": "Senorita", "state": "queued", "in": 4}]})

    def test_a_failing_desk_never_breaks_a_request(self):
        def boom(_request):
            raise RuntimeError("desk gone")
        self.srv.on_request = boom
        self.assertEqual(self._req("POST", "/api/request", {"song": "a1b2c3d4"})[0], 204)

    def test_stop_frees_the_port(self):
        self.assertEqual(self._req("GET", "/api/now")[0], 200)   # a guest was here
        port = self.srv.port
        self.srv.stop()
        self.assertFalse(self.srv.running)
        again = gs.GuestServer(on_request=lambda r: None, host="127.0.0.1", port=port)
        again.start()
        again.stop()

    def test_a_taken_port_is_refused(self):
        other = gs.GuestServer(on_request=lambda r: None, host="127.0.0.1", port=self.srv.port)
        with self.assertRaises(OSError):
            other.start()
        other.stop()


class GuestAddressTest(unittest.TestCase):
    """Behind the tunnel the header names the guest; elsewhere nobody can choose."""

    def _guest(self, peer, forwarded, tunnel="quiet-river-1234.trycloudflare.com"):
        fake = types.SimpleNamespace(client_address=(peer, 1234),
                                     headers={"CF-Connecting-IP": forwarded},
                                     app=types.SimpleNamespace(tunnel_host=tunnel))
        return gs._Handler._guest(fake)  # type: ignore[arg-type]

    def test_the_tunnel_names_the_guest(self):
        self.assertEqual(self._guest("127.0.0.1", "203.0.113.7"), "203.0.113.7")
        self.assertEqual(self._guest("::1", "203.0.113.7"), "203.0.113.7")

    def test_a_phone_on_the_wifi_cannot_pick_one(self):
        self.assertEqual(self._guest("192.168.1.5", "203.0.113.7"), "192.168.1.5")

    def test_without_a_tunnel_nobody_can_pick_one(self):
        """S6: no tunnel, so a loopback request is the PC itself (or a page
        rebound onto it), never a guest from outside."""
        self.assertEqual(self._guest("127.0.0.1", "203.0.113.7", tunnel=""), "127.0.0.1")

    def test_a_foreign_host_is_turned_away(self):
        srv = gs.GuestServer(on_request=lambda r: None, host="127.0.0.1", port=0,
                             code="ABC234")
        srv.start()
        self.addCleanup(srv.stop)
        conn = LocalConnection(srv.port)
        conn.request("GET", "/", headers={"Host": "evil.example"})
        self.assertEqual(conn.getresponse().status, 403)
        conn.close()


class BudgetTest(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.budget = gs.Budget(per_guest=2, all_guests=3, window=60, clock=lambda: self.now)

    def test_each_guest_and_all_together(self):
        self.assertTrue(self.budget.spend("a"))
        self.assertTrue(self.budget.spend("a"))
        self.assertFalse(self.budget.spend("a"))
        self.assertTrue(self.budget.spend("b"))
        self.assertFalse(self.budget.spend("c"))   # all three spent

    def test_the_budget_comes_back_with_the_window(self):
        self.budget.spend("a")
        self.budget.spend("a")
        self.now = 61.0
        self.assertTrue(self.budget.spend("a"))

    def test_one_ipv6_network_is_one_guest(self):
        """A phone holds a whole /64 and may pick a new address per request:
        each new one must not bring a fresh budget, and drain everyone's."""
        self.assertTrue(self.budget.spend("2001:db8:1:2::a"))
        self.assertTrue(self.budget.spend("2001:db8:1:2:ffff::b"))
        self.assertFalse(self.budget.spend("2001:db8:1:2::c"))
        self.assertTrue(self.budget.spend("2001:db8:1:3::a"))     # the next /64: another guest

    def test_phones_on_one_address_each_have_their_own(self):
        budget = gs.Budget(per_guest=2, all_guests=99, window=60, clock=lambda: 0.0)
        self.assertTrue(budget.spend("192.168.1.20#a"))
        self.assertTrue(budget.spend("192.168.1.20#a"))
        self.assertFalse(budget.spend("192.168.1.20#a"))
        self.assertTrue(budget.spend("192.168.1.20#b"))

    def test_one_address_gets_three_phones_worth(self):
        """A new ID costs nothing to make."""
        budget = gs.Budget(per_guest=1, all_guests=99, window=60, clock=lambda: 0.0)
        for phone in "abc"[:gs.PHONES_PER_ADDRESS]:
            self.assertTrue(budget.spend(f"192.168.1.20#{phone}"))
        self.assertFalse(budget.spend("192.168.1.20#z"))
        self.assertTrue(budget.spend("192.168.1.21#z"))

    def test_ipv4_guests_stay_one_per_address(self):
        budget = gs.Budget(per_guest=1, all_guests=9, window=60, clock=lambda: 0.0)
        self.assertTrue(budget.spend("192.168.1.20"))
        self.assertTrue(budget.spend("192.168.1.21"))
        self.assertFalse(budget.spend("::ffff:192.168.1.20"))     # the same, mapped


class ReadCapacityTest(unittest.TestCase):
    def test_every_phone_the_server_holds_can_keep_polling_for_a_window(self):
        """#9: the shared read budget ran dry at about 100 phones, and then
        every guest got 429 until the window rolled over."""
        polls = gs.WINDOW_SECS // POLL_SECS + 2   # the page's polls, plus its first loads
        self.assertGreaterEqual(gs.ALL_READS, gs.MAX_CONNECTIONS * polls)

    def test_one_phone_can_poll_a_whole_window_with_room_to_spare(self):
        """Owner's request, 2026-12-20: guests waited up to 20 s for news.
        The page polls every 10 s now; its own budget still leaves room for
        the extra reads (a tab switch, a request's answer, coming back)."""
        self.assertLessEqual(POLL_SECS, 10)
        self.assertGreaterEqual(gs.READS_PER_GUEST, 1.5 * gs.WINDOW_SECS // POLL_SECS)


class CodeTest(unittest.TestCase):
    def test_a_code_is_easy_to_read_off(self):
        codes = {gs.new_code() for _ in range(50)}
        self.assertGreater(len(codes), 40)
        for code in codes:
            self.assertEqual(len(code), gs.CODE_LENGTH)
            self.assertTrue(set(code) <= set(gs.CODE_ALPHABET))
        self.assertFalse(set("01IO") & set(gs.CODE_ALPHABET))

    def test_a_wish_is_cleaned(self):
        self.assertEqual(gs.clean_wish(" a​\x07b  \r\nc "), "a b c")
        self.assertEqual(gs.clean_wish(None), "")
        self.assertEqual(gs.clean_wish(5), "")


class PageTest(unittest.TestCase):
    def test_the_page_speaks_the_desks_language(self):
        """A guest's screen reader reads German words with a German voice."""
        self.assertIn('<html lang="de">', guest_page_html({"lang": "de"}))
        self.assertIn('<html lang="en">', guest_page_html({}))

    def test_a_language_that_is_no_code_falls_back_to_english(self):
        html = guest_page_html({"lang": '"><script>x'})
        self.assertIn('<html lang="en">', html)
        self.assertNotIn("<script>x", html)

    def test_the_code_is_taken_from_the_address(self):
        html = guest_page_html({})
        self.assertIn('hash.get("e")', html)
        self.assertIn(f'"{GUEST_CODE_HEADER}": code', html)
        self.assertIn(f'maxlength="{MAX_WISH}"', html)

    def test_the_page_sends_an_id_it_keeps_on_the_phone(self):
        html = guest_page_html({})
        self.assertIn(f'"{GUEST_DEVICE_HEADER}": device', html)
        self.assertIn('localStorage.setItem("guest-device", device)', html)
        # randomUUID exists only on https pages; the Wi-Fi page is plain http.
        self.assertIn("crypto.getRandomValues", html)
        self.assertNotIn("randomUUID", html)

    def test_every_address_is_relative(self):
        html = guest_page_html({})
        for path in ("api/catalog", "api/now", "api/request"):
            self.assertIn(f'"{path}"', html)
        self.assertNotIn('"/api/', html)

    def test_a_translation_cannot_break_out(self):
        html = guest_page_html({"title": "</script><b>", "send": "</script>x"})
        self.assertNotIn("</script><b>", html)
        self.assertIn("<title>&lt;/script&gt;&lt;b&gt;</title>", html)
        self.assertEqual(html.count("</script>"), 1)

    def test_server_text_goes_onto_the_page_as_text(self):
        self.assertNotIn("innerHTML", guest_page_html({}))

    def test_up_next_is_a_tab_beside_the_requests(self):
        html = guest_page_html({"tab_request": "Wünschen", "tab_next": "Gleich danach"})
        self.assertIn('id="tab_request"', html)
        self.assertIn('id="tab_next"', html)
        self.assertIn('"tab_next": "Gleich danach"', html)
        # The list rides on the same poll as "Now playing", not a call of its own.
        self.assertIn("now.next", html)

    def test_a_screen_reader_hears_the_fields_tabs_and_answers(self):
        """Impeccable audit 2026-12-18: unnamed inputs, plain-button tabs and a
        silent thank-you line."""
        html = guest_page_html({})
        self.assertIn('<label id="wishh" class="dim" for="wish">', html)
        self.assertIn('$("q").setAttribute("aria-label", L.search)', html)
        self.assertIn('role="tablist"', html)
        self.assertIn('setAttribute("aria-selected", String(next))', html)
        self.assertIn('<div id="msg" role="status" aria-live="polite">', html)

    def test_text_on_the_accent_blue_is_dark(self):
        """White on #5aa0ff reads 2.7:1; the dark ink reads 6.9:1 (WCAG AA 4.5)."""
        html = guest_page_html({})
        self.assertIn("--on-accent:#0b1424", html)
        self.assertNotIn("color:#fff; background:var(--accent)", html)


    def test_one_title_past_the_cap_has_an_answer_of_its_own(self):
        html = guest_page_html({"cap_reached": "Genug für heute"})
        self.assertIn("status === 409) return L.cap_reached", html)
        self.assertIn('"cap_reached": "Genug für heute"', html)

    def test_a_guest_sees_where_their_titles_are(self):
        html = guest_page_html({})
        self.assertIn('id="minecard"', html)
        # On the same poll as "Now playing", worded on the page.
        self.assertIn("renderMine(now.mine || [])", html)
        for state in ("queued", "planned", "waiting", "inbox", "playing", "played"):
            self.assertIn(f'"state_{state}"', html)

if __name__ == "__main__":
    unittest.main()
