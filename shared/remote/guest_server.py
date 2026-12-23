"""📨 Guest requests: guests search the library on their phones and ask for a title.

A second, smaller door than the phone remote's, and a different kind: no PIN,
nothing that moves the desk. A guest can read the title list and what is
playing, and leave a request — a library title or a few words of free text —
that lands in the desk's 📨 inbox for the DJ to take or drop. Nothing a guest
sends is played on its own, unless the DJ switched on the 📨 window's auto
mode: then a library title takes the place of a planned one in the party
list (planner/playlist/guest_queue.py), at most `title_cap` per guest.

How a guest gets here:

- On the same Wi-Fi (or the DJ's phone hotspot): straight to this server.
- On mobile data: through a Cloudflare quick tunnel (shared/remote/tunnel.py),
  which runs on this PC and hands every request in from 127.0.0.1.

Kept small on purpose:

- Only answers addresses of the local network, as the remote does; the
  tunnel arrives from loopback. Behind the tunnel the guest's own address is
  the `CF-Connecting-IP` header — believed only from loopback and only while
  the tunnel is up, so a phone on the Wi-Fi cannot pick a new one per
  request. A Host that is not this desk's own name is turned away, as there.
- Every API call carries the event code from the QR code. A new code (each
  start, or "New code") turns every old link and photo of the QR away.
- Each guest (a phone by the page's ID, else an address, an IPv6 one by its
  /64) has a request budget, its address PHONES_PER_ADDRESS guests' worth
  (more while the tunnel is up), and all guests together another one;
  wrong codes count against the guest's budget too. Reading the title list
  and what is playing has a larger budget of its own.
- At most MAX_CONNECTIONS connections are served at once; one more is closed
  before it gets a thread.
- A request body is at most 1 KB, a wish at most MAX_WISH characters.

Runs on daemon threads like the remote (http.server, no Qt); requests come
back through `on_request` on the server's thread.
"""
import json
import logging
import re
import secrets
import sys
import threading
import time
import unicodedata
from collections import deque
from typing import cast

from shared.remote.guest_page import (
    DEVICE_ID_HEX,
    GUEST_CODE_HEADER,
    GUEST_DEVICE_HEADER,
    MAX_NAME,
    MAX_WISH,
    POLL_SECS,
    guest_page_html,
)
from shared.remote.remote_server import (
    LimitedHandler,
    LimitedServer,
    LimitedService,
    desk_host,
    forwarded_client,
    guest_key,
    lan_client,
    read_body,
)

log = logging.getLogger("dancesport.guests")

DEFAULT_PORT = 8766
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O, 1/I: read off a screen  # pragma: allowlist secret
CODE_LENGTH = 6
PER_GUEST = 20                # requests (and wrong codes) one guest may send…
ALL_GUESTS = 240              # …and all guests together…
WINDOW_SECS = 600            # …within this long
# Title list and now playing: a window's polls (POLL_SECS apart) and as many
# again for tab switches, a request's answer and coming back to the page.
READS_PER_GUEST = 120
MAX_CONNECTIONS = 200        # open at once, each holding a thread
# …and every one of those phones may poll for a whole window (plus the first
# loads), so the shared read budget never runs dry before they do.
ALL_READS = MAX_CONNECTIONS * (WINDOW_SECS // POLL_SECS + 2)
IDLE_SECS = 60
MAX_BODY = 1024
BODY_SECS = 5                # the whole body, not each read of it
# 📱 One address may be several phones (a carrier's shared IP), each with the
# page's own ID; a new ID costs nothing to make, so the address as a whole gets
# this many phones' worth and no more.
PHONES_PER_ADDRESS = 3
# …and while the tunnel is up, when a hall's whole Wi-Fi comes from one address,
# at most about three quarters of what everyone shares: of ALL_READS, of the
# desk's inbox (200, at five titles a phone), of ALL_GUESTS.
TUNNEL_READ_PHONES = 75
TUNNEL_TITLE_PHONES = 30
TUNNEL_REQUEST_PHONES = 9
DEVICE_ID = re.compile(f"[0-9a-f]{{{DEVICE_ID_HEX}}}")


def new_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def clean_wish(text) -> str:
    """A guest's free text as the inbox may show it: no control characters,
    one space between words, at most MAX_WISH characters."""
    if not isinstance(text, str):
        return ""
    kept = "".join(" " if unicodedata.category(ch).startswith("C") else ch for ch in text)
    return " ".join(kept.split())[:MAX_WISH].strip()


def guest_id(addr: str, device: str) -> str:
    """Who a request is from: the address (`guest_key`) and, when the page sent
    a well-formed 📱 ID, that phone on it as "address#id"."""
    key = guest_key(addr)
    return f"{key}#{device}" if DEVICE_ID.fullmatch(device or "") else key


def address_of(guest: str) -> str:
    """The address part of a `guest_id`."""
    return guest.split("#", 1)[0]


class Budget:
    """How many requests each guest, its address, and all guests together have
    left. A guest is a `guest_id`: one phone, or an address without one; the
    address gets some guests' worth together, as a new ID costs nothing."""

    def __init__(self, per_guest: int = PER_GUEST, all_guests: int = ALL_GUESTS,
                 window: float = WINDOW_SECS, clock=time.monotonic):
        self.per_guest = per_guest
        self.all = all_guests
        self.window = window
        self.clock = clock
        self.lock = threading.Lock()
        self.guests: dict[str, deque[float]] = {}
        self.addresses: dict[str, deque[float]] = {}
        self.every: deque[float] = deque()

    def spend(self, guest: str, phones: int = PHONES_PER_ADDRESS) -> bool:
        """One request from `guest`: True while all three budgets allow it, its
        address having `phones` guests' worth."""
        address = guest_key(address_of(guest))
        phone = guest.partition("#")[2]
        guest = f"{address}#{phone}" if phone else address
        now = self.clock()
        cut = now - self.window
        with self.lock:
            mine = self._bucket(self.guests, guest, cut)
            here = self._bucket(self.addresses, address, cut)
            while self.every and self.every[0] <= cut:
                self.every.popleft()
            if (len(mine) >= self.per_guest
                    or len(here) >= self.per_guest * phones
                    or len(self.every) >= self.all):
                return False
            for times in (mine, here, self.every):
                times.append(now)
            return True

    def clear(self) -> None:
        """Every guest and address starts afresh; all together keep theirs."""
        with self.lock:
            self.guests.clear()
            self.addresses.clear()

    @staticmethod
    def _bucket(buckets: dict[str, deque[float]], key: str, cut: float) -> deque[float]:
        """`key`'s times inside the window; buckets gone quiet are dropped."""
        for old in [k for k, times in buckets.items() if not times or times[-1] <= cut]:
            del buckets[old]
        times = buckets.setdefault(key, deque())
        while times and times[0] <= cut:
            times.popleft()
        return times


class _Server(LimitedServer):
    """The HTTP server, holding the GuestServer its handlers answer to."""
    guests: GuestServer
    allow_reuse_address = sys.platform != "win32"   # as the remote: never share a port

    def tunnelled(self) -> bool:
        return bool(self.guests.tunnel_host)


class _Handler(LimitedHandler):
    server_version = "DanceSportPlayerGuests"
    sys_version = ""
    timeout = IDLE_SECS

    def log_message(self, format, *args):  # the console is not the log
        log.debug("📨 %s %s", self.client_address[0], format % args)

    @property
    def app(self) -> GuestServer:
        return cast(_Server, self.server).guests

    def _guest(self) -> str:
        """Who is asking (`guest_id`): the address, or behind the tunnel the
        guest's own, with the phone's 📱 ID where the page sent one."""
        addr = forwarded_client(self.client_address[0], self.headers,
                                self.app.tunnel_host)
        return guest_id(addr, self.headers.get(GUEST_DEVICE_HEADER, ""))

    def _gate(self) -> str | None:
        """The guest, when the request may go on; otherwise None, refusal sent."""
        if (not lan_client(self.client_address[0])
                or not desk_host(self.headers.get("Host"), self.app.tunnel_host)):
            self.app.note_once_a_minute("refused", self.client_address[0])
            self.send_reply(403)
            return None
        return self._guest()

    def _api_gate(self) -> str | None:
        """As `_gate`, and the event code must be the current one."""
        guest = self._gate()
        if guest is None:
            return None
        verdict = self.app.check_code(guest, self.headers.get(GUEST_CODE_HEADER, ""))
        if verdict != 200:
            # Told apart from a spent budget: only a new scan helps the page here.
            self.send_reply(verdict, b'{"by": "code"}' if verdict in (403, 429) else b"")
            return None
        return guest

    def _read_gate(self) -> str | None:
        """As `_api_gate`, for a read: it spends the guest's read budget."""
        guest = self._api_gate()
        if guest is None:
            return None
        if not self.app.spend_read(guest):
            self.send_reply(429)
            return None
        return guest

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            guest = self._gate()
            if guest is not None:
                self.app.note_once_a_minute("page", address_of(guest))
                self.send_reply(200, self.app.page, "text/html; charset=utf-8")
        elif path == "/api/catalog":
            if self._read_gate() is not None:
                self.send_reply(200, self.app.catalog_json())
        elif path == "/api/now":
            guest = self._read_gate()
            if guest is not None:
                self.send_reply(200, json.dumps(self.app.now_for(guest),
                                                ensure_ascii=False).encode("utf-8"))
        else:
            self.send_reply(404)

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        known = path in ("/api/request", "/api/withdraw")
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if not known or size < 0 or size > MAX_BODY:
            # As the remote: closing on unread bytes resets the connection.
            if 0 < size <= 64 * MAX_BODY:
                read_body(self, size, BODY_SECS)
            self.send_reply(413 if known else 404)
            self.close_connection = True
            return
        # As the remote: the gate before the body, the body read away after.
        guest = self._api_gate()
        if guest is None:
            read_body(self, size, BODY_SECS)
            self.close_connection = True
            return
        raw = read_body(self, size, BODY_SECS)
        if raw is None:
            return
        try:
            msg = json.loads(raw.decode("utf-8"))
        except ValueError:
            self.send_reply(400)
            return
        if path == "/api/withdraw":
            self.send_reply(self.app.withdraw(guest, msg))
            return
        status = self.app.take(guest, msg)
        # Over the cap: the page says which one and how many titles it allows.
        song = msg.get("song") if isinstance(msg, dict) else None
        self.send_reply(status, self.app.cap_reply(guest, song if isinstance(song, str) else "")
                        if status == 409 else b"")

    def do_OPTIONS(self):
        # A CORS preflight. Never granted: only the page served here may call in.
        self.send_reply(405)


class GuestServer(LimitedService):
    """The guest server and what it shares with the desk: the code, the
    title list, what is playing.

    `on_request(request)` gets each accepted request as a dict, on the
    server's thread: {"song": id} for a library title, {"text": wish} for
    free text, each with "guest": who asked (`guest_key`).
    `on_withdraw(request)` gets a guest's taking back of one of their own
    titles or wishes, the same shape, while the page still showed it waiting
    or in the inbox; the desk decides and, for a title, gives it back with
    `release`.
    `on_event(kind, guest, detail)` hears start, stop, page, request, wish,
    bad_code, too_many, title_cap, refused — for the guest window's log.

    With a title cap set (📨 auto mode) each guest may ask for that many
    different titles until the next code: the evening (Marcel, 2026-12-17).
    A guest is a phone, told apart by the page's 📱 ID (`guest_id`); one
    address gets PHONES_PER_ADDRESS phones' worth of titles in all
    (TUNNEL_TITLE_PHONES while the tunnel is up).
    What the desk did with a guest's titles comes back to that guest only,
    in the answer to the page's poll (`publish_wishes`)."""
    SERVER = _Server
    HANDLER = _Handler
    OWNER_ATTR = "guests"
    THREAD_NAME = "guest-requests"
    ICON = "📨"
    NAME = "Guest requests"
    LOG = log

    def __init__(self, on_request, host: str = "0.0.0.0",  # nosec B104: guests on the LAN or via the tunnel
                 port: int = DEFAULT_PORT, labels: dict | None = None,
                 on_event=None, code: str = "", on_withdraw=None):
        super().__init__(host, port, on_event)
        self.on_request = on_request
        self.on_withdraw = on_withdraw
        self.page = guest_page_html(labels or {}).encode("utf-8")
        self.lock = threading.Lock()
        self._code = code or new_code()
        self.ids: frozenset[str] = frozenset()
        self.catalog = b'{"songs":[]}'
        self._now: dict = {}
        self._now_end: float | None = None   # when the title on air ends
        self.budget = Budget()
        self.wrong = Budget()
        self.reads = Budget(per_guest=READS_PER_GUEST, all_guests=ALL_READS)
        self.title_cap = 0                       # 0: no cap
        self.asked: dict[str, set[str]] = {}     # guest → titles asked for tonight
        self.asked_here: dict[str, set[str]] = {}   # address → the same, all its phones
        self.wishes: dict[str, list] = {}        # guest → where their titles are

    @property
    def code(self) -> str:
        with self.lock:
            return self._code

    def set_code(self, code: str) -> None:
        """A new event code at once: every older link is turned away."""
        with self.lock:
            self._code = str(code)
            self.asked = {}   # a new evening: every guest may ask again
            self.asked_here = {}

    def _max_connections(self) -> int:
        return MAX_CONNECTIONS

    def set_catalog(self, songs) -> None:
        """The titles guests can search: (id, title, artist, dance) each."""
        rows = [[str(i), str(t), str(a), str(d)] for i, t, a, d in songs]
        blob = json.dumps({"songs": rows}, ensure_ascii=False,
                          separators=(",", ":")).encode("utf-8")
        with self.lock:
            self.ids = frozenset(r[0] for r in rows)
            self.catalog = blob

    def catalog_json(self) -> bytes:
        with self.lock:
            return self.catalog

    def publish_now(self, now: dict) -> None:
        """What plays; its "left" (seconds to the title's end) is kept as a
        moment, so each read hears the seconds left then, not at the publish."""
        now = dict(now)
        left = now.pop("left", None)
        with self.lock:
            self._now = now
            self._now_end = None if left is None else time.monotonic() + float(left)

    def now(self) -> dict:
        with self.lock:
            return self._now

    def set_title_cap(self, cap: int) -> None:
        """At most `cap` titles per guest until the next code; 0 for no cap."""
        with self.lock:
            self.title_cap = max(0, int(cap))

    def reset_counts(self) -> None:
        """Every guest's titles and requests start again, under the same code:
        the DJ's ↺ (Marcel, 2026-12-18). Wrong codes keep counting."""
        with self.lock:
            self.asked = {}
            self.asked_here = {}
        self.budget.clear()
        self.reads.clear()

    def publish_wishes(self, by_guest: dict) -> None:
        """Where each guest's titles are, by `guest_key`: told to that guest only."""
        with self.lock:
            self.wishes = {str(k): list(v) for k, v in by_guest.items()}

    def now_for(self, guest: str) -> dict:
        """What is playing, and where this guest's own titles are."""
        with self.lock:
            mine = self.wishes.get(guest)
            now = {**self._now, "mine": mine} if mine else self._now
            if self._now_end is not None:
                now = {**now, "left": round(max(0.0, self._now_end - time.monotonic()), 1)}
            return now

    def _phones(self, in_tunnel: int) -> int:
        """How many phones' worth one address gets: `in_tunnel` while it is up."""
        return in_tunnel if self.tunnel_host else PHONES_PER_ADDRESS

    def _over_cap(self, guest: str, song: str) -> bool:
        """True when `song` would be one title too many for `guest`, or for its
        address (`_phones` phones' worth); otherwise it counts (asked
        again, it counts once)."""
        with self.lock:
            mine = self.asked.setdefault(guest, set())
            here = self.asked_here.setdefault(address_of(guest), set())
            if self.title_cap and song not in mine and (
                    len(mine) >= self.title_cap
                    or (song not in here
                        and len(here) >= self.title_cap * self._phones(TUNNEL_TITLE_PHONES))):
                return True
            mine.add(song)
            here.add(song)
            return False

    def asked_already(self, guest: str, song: str) -> bool:
        """`guest` asked for `song` since the last code or reset, and did not
        take it back (owner, 2026-12-20: one guest asks for a title once)."""
        with self.lock:
            return song in self.asked.get(guest, ())

    def cap_reply(self, guest: str, song: str = "") -> bytes:
        """Why `guest` got a 409: the title asked for already ("same"), or
        over the title cap with its own titles ("phone") or those of every
        phone behind its address ("address"), and the cap."""
        with self.lock:
            mine = self.asked.get(guest, set())
            cap = self.title_cap
        by = ("same" if song and song in mine
              else "phone" if len(mine) >= cap else "address")
        return json.dumps({"cap": cap, "by": by}).encode("utf-8")

    def release(self, guest: str, song: str) -> None:
        """`guest` took `song` back: it no longer counts against the cap, for
        the address only when no other phone there asked for it too."""
        with self.lock:
            self.asked.get(guest, set()).discard(song)
            addr = address_of(guest)
            if not any(song in titles for g, titles in self.asked.items()
                       if address_of(g) == addr):
                self.asked_here.get(addr, set()).discard(song)

    def check_code(self, guest: str, given: str) -> int:
        """200 for the current code; 410 while requests are closed (no code);
        403 for another one (and it costs the guest one request); 429 once
        the guest's budget is spent."""
        with self.lock:
            code = self._code
        if not code:
            return 410
        if secrets.compare_digest(given.encode("utf-8"), code.encode("utf-8")):
            return 200
        if not self.wrong.spend(address_of(guest)):    # its own buckets: strangers guessing
            return 429                      # must not spend the guests' requests
        self.note("bad_code", address_of(guest))
        return 403

    def spend_read(self, guest: str) -> bool:
        """One read of the title list or what is playing: True while allowed."""
        return self.reads.spend(guest, self._phones(TUNNEL_READ_PHONES))

    def take(self, guest: str, msg) -> int:
        """One request from `guest`: 204 taken, 400 malformed, 429 over budget,
        409 one title more than the cap allows."""
        if not isinstance(msg, dict):
            return 400
        song = msg.get("song")
        song = song if isinstance(song, str) else ""
        text = clean_wish(msg.get("text"))
        with self.lock:
            known = song in self.ids
        if known == bool(text):     # exactly one of the two, and a valid one
            return 400
        if not self.budget.spend(guest, self._phones(TUNNEL_REQUEST_PHONES)):
            self.note_once_a_minute("too_many", address_of(guest))
            return 429
        if known and self.asked_already(guest, song):   # one guest, one ask a title
            self.note("asked_again", address_of(guest))
            return 409
        if known and self._over_cap(guest, song):
            self.note("title_cap", address_of(guest))
            return 409
        request = {"song": song} if known else {"text": text}
        request["guest"] = guest
        # The name a guest may give: shown to the DJ, never counted by.
        name = clean_wish(msg.get("name"))[:MAX_NAME].strip()
        who = address_of(guest)
        if name:
            request["name"] = name
            who = f"{name} ({who})"
        self.note("request" if known else "wish", who, song if known else text)
        try:
            self.on_request(request)
        except Exception as exc:
            log.warning("📨 A guest request was lost\n"
                        "error: %s", exc)
        return 204

    def withdraw(self, guest: str, msg) -> int:
        """`guest` takes one of their titles ({"song": id}) or wishes
        ({"text": words}) back: 204 handed to the desk, 400 malformed, 429
        over the read budget, 409 when their list shows it neither waiting nor
        in the inbox (placed, taken, answered, or not theirs). It spends the
        larger read budget, not the requests': a guest who asked too often may
        still take one back (Marcel 2026-12-20)."""
        if not isinstance(msg, dict):
            return 400
        song = msg.get("song")
        song = song if isinstance(song, str) else ""
        text = clean_wish(msg.get("text"))
        if bool(song) == bool(text):
            return 400
        if not self.spend_read(guest):
            self.note_once_a_minute("too_many", address_of(guest))
            return 429
        with self.lock:
            mine = list(self.wishes.get(guest, ()))
        if not any(w.get("state") in ("waiting", "inbox")
                   and (w.get("song") == song if song
                        else not w.get("song") and str(w.get("title", "")).casefold() == text.casefold())
                   for w in mine):
            return 409
        request = {"song": song} if song else {"text": text}
        request["guest"] = guest
        if self.on_withdraw is not None:
            try:
                self.on_withdraw(request)
            except Exception as exc:
                log.warning("📨 A guest's withdrawal was lost\n"
                            "error: %s", exc)
        return 204
