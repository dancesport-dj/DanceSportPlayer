"""📨 Guest requests: guests search the library on their phones and ask for a title.

A second, smaller door than the phone remote's, and a different kind: no PIN,
nothing that moves the desk. A guest can read the title list and what is
playing, and leave a request — a library title or a few words of free text —
that lands in the desk's 📨 inbox for the DJ to take or drop. Nothing a guest
sends is ever played on its own.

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
- Each guest (an IPv6 one by its /64) has a request budget, and all guests
  together another one;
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
import secrets
import sys
import threading
import time
import unicodedata
from collections import deque
from typing import cast

from shared.remote.guest_page import GUEST_CODE_HEADER, MAX_WISH, guest_page_html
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
PER_GUEST = 10                # requests (and wrong codes) one guest may send…
ALL_GUESTS = 120              # …and all guests together…
WINDOW_SECS = 600            # …within this long
READS_PER_GUEST = 120        # title list and now playing: the page polls every 20 s
MAX_CONNECTIONS = 200        # open at once, each holding a thread
# …and every one of those phones may poll for a whole window (20 s apart, plus
# the first loads), so the shared read budget never runs dry before they do.
ALL_READS = MAX_CONNECTIONS * (WINDOW_SECS // 20 + 2)
IDLE_SECS = 60
MAX_BODY = 1024
BODY_SECS = 5                # the whole body, not each read of it


def new_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def clean_wish(text) -> str:
    """A guest's free text as the inbox may show it: no control characters,
    one space between words, at most MAX_WISH characters."""
    if not isinstance(text, str):
        return ""
    kept = "".join(" " if unicodedata.category(ch).startswith("C") else ch for ch in text)
    return " ".join(kept.split())[:MAX_WISH].strip()


class Budget:
    """How many requests each guest, and all of them together, have left."""

    def __init__(self, per_guest: int = PER_GUEST, all_guests: int = ALL_GUESTS,
                 window: float = WINDOW_SECS, clock=time.monotonic):
        self.per_guest = per_guest
        self.all = all_guests
        self.window = window
        self.clock = clock
        self.lock = threading.Lock()
        self.guests: dict[str, deque[float]] = {}
        self.every: deque[float] = deque()

    def spend(self, guest: str) -> bool:
        """One request from `guest`: True while both budgets allow it."""
        guest = guest_key(guest)
        now = self.clock()
        cut = now - self.window
        with self.lock:
            for old in [g for g, times in self.guests.items() if not times or times[-1] <= cut]:
                del self.guests[old]
            mine = self.guests.setdefault(guest, deque())
            for times in (mine, self.every):
                while times and times[0] <= cut:
                    times.popleft()
            if len(mine) >= self.per_guest or len(self.every) >= self.all:
                return False
            mine.append(now)
            self.every.append(now)
            return True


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
        """Who is asking: the address, or behind the tunnel the guest's own."""
        return forwarded_client(self.client_address[0], self.headers,
                                self.app.tunnel_host)

    def _gate(self) -> str | None:
        """The guest, when the request may go on; otherwise None, refusal sent."""
        if (not lan_client(self.client_address[0])
                or not desk_host(self.headers.get("Host"), self.app.tunnel_host)):
            self.app.note("refused", self.client_address[0])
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
            self.send_reply(verdict)
            return None
        return guest

    def _read_gate(self) -> bool:
        """As `_api_gate`, for a read: it spends the guest's read budget."""
        guest = self._api_gate()
        if guest is None:
            return False
        if not self.app.spend_read(guest):
            self.send_reply(429)
            return False
        return True

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            guest = self._gate()
            if guest is not None:
                if cast(_Server, self.server).note_page_view(guest):
                    self.app.note("page", guest)
                self.send_reply(200, self.app.page, "text/html; charset=utf-8")
        elif path == "/api/catalog":
            if self._read_gate():
                self.send_reply(200, self.app.catalog_json())
        elif path == "/api/now":
            if self._read_gate():
                self.send_reply(200, json.dumps(self.app.now(), ensure_ascii=False).encode("utf-8"))
        else:
            self.send_reply(404)

    def do_POST(self):
        known = self.path.split("?", 1)[0] == "/api/request"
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
        self.send_reply(self.app.take(guest, msg))

    def do_OPTIONS(self):
        # A CORS preflight. Never granted: only the page served here may call in.
        self.send_reply(405)


class GuestServer(LimitedService):
    """The guest server and what it shares with the desk: the code, the
    title list, what is playing.

    `on_request(request)` gets each accepted request as a dict, on the
    server's thread: {"song": id} for a library title, {"text": wish} for
    free text. `on_event(kind, guest, detail)` hears start, stop, page,
    request, wish, bad_code, too_many, refused — for the guest window's log."""
    SERVER = _Server
    HANDLER = _Handler
    OWNER_ATTR = "guests"
    THREAD_NAME = "guest-requests"
    ICON = "📨"
    NAME = "Guest requests"
    LOG = log

    def __init__(self, on_request, host: str = "0.0.0.0",  # nosec B104: guests on the LAN or via the tunnel
                 port: int = DEFAULT_PORT, labels: dict | None = None,
                 on_event=None, code: str = ""):
        super().__init__(host, port, on_event)
        self.on_request = on_request
        self.page = guest_page_html(labels or {}).encode("utf-8")
        self.lock = threading.Lock()
        self._code = code or new_code()
        self.ids: frozenset[str] = frozenset()
        self.catalog = b'{"songs":[]}'
        self._now: dict = {}
        self.budget = Budget()
        self.wrong = Budget()
        self.reads = Budget(per_guest=READS_PER_GUEST, all_guests=ALL_READS)
    @property
    def code(self) -> str:
        with self.lock:
            return self._code

    def set_code(self, code: str) -> None:
        """A new event code at once: every older link is turned away."""
        with self.lock:
            self._code = str(code)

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
        with self.lock:
            self._now = dict(now)

    def now(self) -> dict:
        with self.lock:
            return self._now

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
        if not self.wrong.spend(guest):    # its own buckets: strangers guessing
            return 429                      # must not spend the guests' requests
        self.note("bad_code", guest)
        return 403

    def spend_read(self, guest: str) -> bool:
        """One read of the title list or what is playing: True while allowed."""
        return self.reads.spend(guest)

    def take(self, guest: str, msg) -> int:
        """One request from `guest`: 204 taken, 400 malformed, 429 over budget."""
        if not isinstance(msg, dict):
            return 400
        song = msg.get("song")
        song = song if isinstance(song, str) else ""
        text = clean_wish(msg.get("text"))
        with self.lock:
            known = song in self.ids
        if known == bool(text):     # exactly one of the two, and a valid one
            return 400
        if not self.budget.spend(guest):
            self.note("too_many", guest)
            return 429
        request = {"song": song} if known else {"text": text}
        self.note("request" if known else "wish", guest, song if known else text)
        try:
            self.on_request(request)
        except Exception as exc:
            log.warning("📨 A guest request was lost\n"
                        "error: %s", exc)
        return 204
