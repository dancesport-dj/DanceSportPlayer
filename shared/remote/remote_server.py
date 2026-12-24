"""📱 Phone remote: the desk's transport on any phone on the same network.

No app to install. The app serves one web page itself; the phone's browser
opens it, asks for the PIN once, and from then on shows what is playing and
what comes next, and sends ⏯ ⏭ ⏮, the fade-outs and the 🎛 cartwall pads back.

Kept small on purpose, because it is a door into the desk:

- Off unless switched on in ⚙ Settings.
- Only answers addresses of the local network (private, link-local, loopback):
  a router that forwards the port by accident still exposes nothing. From
  outside, the only way in is a Cloudflare quick tunnel the desk starts
  (shared/remote/tunnel.py): it hands requests in from 127.0.0.1, with the
  phone's own address in `CF-Connecting-IP` — believed only from loopback
  and only while the tunnel is up, so the lockouts below still count per
  phone. The desk then wants a longer PIN (TUNNEL_PIN_DIGITS).
- Only answers to its own names: an address of the local network,
  localhost, or the tunnel's. A website whose name was re-pointed at this PC
  (DNS rebinding) sends its own name as the Host and is turned away.
- Everything but the page itself needs the PIN in a header. A page of another
  website cannot send that header without a CORS preflight, and nothing here
  answers one, so no website the operator browses can call the desk either.
- Guessing the PIN locks that address out, longer each time. Wrong PINs from
  the whole network share one budget too, so changing addresses does not
  buy more guesses: once it is spent, only phones already in get through,
  until the operator makes up a new PIN.
- A connection that sends nothing is dropped after ten minutes.
- Commands are a fixed list; a request body is at most 1 KB.

The server runs on plain daemon threads (http.server), not QThreads — see
player/widgets/waveform.py for why. Commands come back through `on_command` on the
server's thread; the caller hands them to the GUI thread (a Qt signal does).
The state the page shows is pushed in by the app with `publish()`, so a request
never reaches into Qt.
"""
import contextlib
import hmac
import http.cookies
import ipaddress
import json
import logging
import secrets
import socket
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import cast
from urllib.parse import urlsplit

from shared.remote.remote_page import page_html

log = logging.getLogger("dancesport.remote")

DEFAULT_PORT = 8765
PIN_HEADER = "X-Remote-Pin"
# The right PIN hands the phone a session (Marcel, 2026-12-04): while new
# logins are frozen, a phone holding one keeps working, whatever its address.
SESSION_COOKIE = "dp_session"
COMMANDS = frozenset({"toggle", "next", "prev", "fade", "hold", "pad", "stop_pads",
                      "announce", "seek", "xfade", "advance", "jump", "volume"})
MAX_FAILS = 5
LOCK_SECS = 60
GLOBAL_MAX_FAILS = 30          # wrong PINs from all addresses together…
GLOBAL_WINDOW_SECS = 600      # …within this long freeze new logins until a new PIN
MAX_CONNECTIONS = 200          # open at once, each holding a thread
HEADER_SECS = 15              # a stranger: the request line and the headers
HEADER_TOTAL_SECS = 20         # …all of them together, however they trickle in
MAX_PER_ADDRESS = 30           # open at once from one address
MAX_TUNNEL_CONNECTIONS = 150   # the tunnel's share: the rest stays for the LAN
MAX_TRACKED = 1000             # addresses the lockout table remembers
NOTE_SECS = 60                 # what costs a stranger nothing is an event this often per address
IDLE_SECS = 600               # a phone that has shown the right PIN
MAX_BODY = 1024
MAX_PAD_ID = 64
BODY_SECS = 5                 # the whole body, not each read of it
PIN_DIGITS = 4
TUNNEL_PIN_DIGITS = 8   # on a public address: 30 guesses in ten minutes find no 8-digit PIN
# Carrier-grade NAT: venue and hotel Wi-Fi (and Tailscale) use it; ipaddress
# calls it neither private nor global.
CGNAT = ipaddress.ip_network("100.64.0.0/10")


def _bar_point(value) -> bool:
    """A point on the phone's progress bar: a number from 0 to 1 (NaN fails)."""
    return type(value) in (int, float) and 0 <= value <= 1


def _next_pick(value) -> bool:
    """A title tapped in the "next" list: its place there and its name."""
    to, title = value
    return type(to) is int and to >= 0 and type(title) is str and bool(title)


def new_pin(digits: int = PIN_DIGITS) -> str:
    return str(secrets.randbelow(10 ** digits)).zfill(digits)


def lan_client(addr: str) -> bool:
    """Whether a request from `addr` comes from the local network."""
    try:
        ip = ipaddress.ip_address(addr.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return (ip.is_private or ip.is_loopback or ip.is_link_local
            or (ip.version == 4 and ip in CGNAT))


def desk_host(host: str | None, tunnel_host: str) -> bool:
    """Whether a request's Host names this desk: an address of the local
    network, localhost, or `tunnel_host` (the tunnel's name, "" when none)."""
    name = (host or "").strip().lower()
    if name.startswith("["):                    # [IPv6]:port
        name = name[1:].partition("]")[0]
    elif name.count(":") == 1:                  # name:port
        name = name.partition(":")[0]
    if name == "localhost" or (tunnel_host and name == tunnel_host.lower()):
        return True
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return False
    return lan_client(name)


def forwarded_client(peer: str, headers, tunnel_host: str) -> str:
    """Who is asking: the peer's address, or behind the tunnel (loopback, and
    only while one is up) the phone's own from `CF-Connecting-IP`."""
    forwarded = (headers.get("CF-Connecting-IP") or "").strip()
    if (tunnel_host and forwarded
            and ipaddress.ip_address(peer.split("%", 1)[0]).is_loopback):
        # Parsed, so the lockouts and budgets keyed on it never see a value that
        # is no address, nor one address under two spellings.
        try:
            return str(ipaddress.ip_address(forwarded))
        except ValueError:
            return peer
    return peer


def read_body(handler: BaseHTTPRequestHandler, size: int, secs: float) -> bytes | None:
    """The request's `size` body bytes, all within `secs` seconds together.
    None, and the connection closed, when they don't all come in time: the
    handler's own timeout is per read, so one byte a minute would keep it."""
    deadline = time.monotonic() + secs
    sock = handler.connection
    chunks = []
    try:
        while size > 0:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError
            sock.settimeout(left)
            chunk = handler.rfile.read1(size)
            if not chunk:
                raise ConnectionError
            chunks.append(chunk)
            size -= len(chunk)
    except OSError:
        handler.close_connection = True
        return None
    finally:
        sock.settimeout(handler.timeout)
    return b"".join(chunks)


LAN_TTL = 5.0                  # seconds an answer is reused
LAN_CACHE: dict = {}           # {"at": monotonic time, "addrs": [...]}


def lan_addresses() -> list[str]:
    """This PC's IPv4 addresses on the local network — what the phone types in.
    The route-to-the-internet one first: that is the Wi-Fi the phone is on.
    Kept for a few seconds: the window asks at every guest event, and the host
    name lookup can take a while on a bad resolver."""
    if LAN_CACHE and time.monotonic() - LAN_CACHE["at"] < LAN_TTL:
        return list(LAN_CACHE["addrs"])
    found = []
    with contextlib.suppress(OSError):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))     # TEST-NET: picks a route, sends nothing
            found.append(s.getsockname()[0])
    with contextlib.suppress(OSError):
        found.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    out = []
    for a in found:
        if a not in out and lan_client(a) and not a.startswith("127."):
            out.append(a)
    LAN_CACHE.update(at=time.monotonic(), addrs=out)    # from its end: the look may be slow
    return list(out)


def guest_key(addr: str) -> str:
    """Whose budget a request spends: an IPv4 address as it is, an IPv6 one
    by its /64 — a phone holds the whole network and may pick a new address
    per request."""
    try:
        ip = ipaddress.ip_address(addr.split("%", 1)[0])
    except ValueError:
        return addr
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return str(ip.ipv4_mapped)
        return str(ipaddress.IPv6Network((ip, 64), strict=False))
    return str(ip)


class LimitedServer(ThreadingHTTPServer):
    """A threaded server that caps the open connections, and those of one
    address (a stranger opening sockets must not take every slot). The
    tunnel's connections all come from the loopback address, so while a
    tunnel is up that address has the larger MAX_TUNNEL_CONNECTIONS."""
    slots: threading.BoundedSemaphore

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.per_addr: dict[str, int] = {}
        self.per_addr_lock = threading.Lock()

    def tunnelled(self) -> bool:
        return False

    def _cap(self, ip: str) -> int:
        """How many connections `ip` may hold open. Behind a tunnel every
        guest arrives from loopback, so that address gets the tunnel's share,
        still below MAX_CONNECTIONS so the phones on the LAN keep a slot."""
        if self.tunnelled() and ip in ("127.0.0.1", "::1"):
            return MAX_TUNNEL_CONNECTIONS
        return MAX_PER_ADDRESS

    def _take(self, ip: str) -> bool:
        with self.per_addr_lock:
            if self.per_addr.get(ip, 0) >= self._cap(ip):
                return False
            self.per_addr[ip] = self.per_addr.get(ip, 0) + 1
            return True

    def _give(self, ip: str) -> None:
        with self.per_addr_lock:
            left = self.per_addr.get(ip, 0) - 1
            if left > 0:
                self.per_addr[ip] = left
            else:
                self.per_addr.pop(ip, None)

    def process_request(self, request, client_address):
        ip = client_address[0]
        if not self._take(ip):
            self.shutdown_request(request)      # one address past its share
            return
        if not self.slots.acquire(blocking=False):
            self._give(ip)
            self.shutdown_request(request)      # past the cap: no thread
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            self._give(ip)
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()
            self._give(client_address[0])


class LimitedHandler(BaseHTTPRequestHandler):
    """The request line and headers must be in within HEADER_TOTAL_SECS in
    all: the handler's own timeout is per read, so a byte every few seconds
    would hold the thread for ever."""

    def setup(self):
        super().setup()
        self.header_timer = threading.Timer(HEADER_TOTAL_SECS, self._cut_off)
        self.header_timer.daemon = True
        self.header_timer.start()

    def _cut_off(self):
        with contextlib.suppress(OSError):
            self.connection.shutdown(socket.SHUT_RDWR)

    def parse_request(self):
        try:
            return super().parse_request()
        finally:
            self.header_timer.cancel()

    def finish(self):
        self.header_timer.cancel()
        super().finish()

    def send_reply(self, status: int, body: bytes = b"", ctype: str = "application/json"):
        """One whole answer with the headers every reply carries."""
        self.send_response(status)
        if body:
            self.send_header("Content-Type", ctype)
        if status != 204:   # no body, so no length either
            self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")   # no other page may frame it
        if ctype.startswith("text/html"):
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; "
                             "frame-ancestors 'none'")
        try:
            self.end_headers()
            if body:
                self.wfile.write(body)
        except OSError:      # the phone left before the answer: nobody to tell
            self.close_connection = True


class LimitedService:
    """What the 📱 phone remote and the 📨 guest server share: their
    LimitedServer on a thread of its own, started at most once, and the
    events they hand to `on_event`. A subclass names its server and
    handler, the attribute its handlers find it under, and its log words."""
    SERVER: type[LimitedServer]
    HANDLER: type[LimitedHandler]
    OWNER_ATTR: str          # the attribute of the server its handlers read
    THREAD_NAME: str
    ICON: str
    NAME: str                # "Phone remote", in the on / off log lines
    LOG: logging.Logger

    def __init__(self, host: str, port: int, on_event):
        self.on_event = on_event
        self.host = host
        self.want_port = int(port)
        self.tunnel_host = ""            # the tunnel's name while it is up
        self.httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.noted: dict[str, dict[str, float]] = {}   # event kind → address → last noted
        self.noted_lock = threading.Lock()

    @property
    def port(self) -> int:
        return self.httpd.server_address[1] if self.httpd else self.want_port

    @property
    def running(self) -> bool:
        return self.httpd is not None

    def set_tunnel(self, url: str) -> None:
        """The tunnel's public address once it is up; "" when it is gone."""
        self.tunnel_host = urlsplit(url).hostname or ""

    def start(self) -> None:
        """Bind and serve. Raises OSError when the port is taken. A server
        already running stays as it is: a second one would orphan it."""
        if self.running:
            return
        httpd = self.SERVER((self.host, self.want_port), self.HANDLER)
        httpd.daemon_threads = True
        setattr(httpd, self.OWNER_ATTR, self)
        self.noted = {}
        httpd.slots = threading.BoundedSemaphore(self._max_connections())
        self.httpd = httpd
        self._thread = threading.Thread(target=httpd.serve_forever, args=(0.1,), daemon=True,
                                        name=self.THREAD_NAME)
        self._thread.start()
        self.LOG.info("%s %s on\n"
                      "port: %d", self.ICON, self.NAME, self.port)
        self.note("start", "", str(self.port))

    def stop(self) -> None:
        httpd, self.httpd = self.httpd, None
        if httpd is None:
            return
        httpd.shutdown()
        httpd.server_close()
        self._forget_visitors()
        self.LOG.info("%s %s off", self.ICON, self.NAME)
        self.note("stop", "")

    def _max_connections(self) -> int:
        """Connections served at once. Read at each start, from the
        subclass's own module."""
        return MAX_CONNECTIONS

    def _forget_visitors(self) -> None:
        """What a stopped server must not remember for the next start."""

    def note(self, kind: str, who: str, detail: str = "") -> None:
        """Hand one event to `on_event`; a failing listener never stops a request."""
        if self.on_event is None:
            return
        try:
            self.on_event(kind, who, detail)
        except Exception as exc:
            self.LOG.debug("%s Event listener failed: %s", self.ICON, exc)

    def note_once_a_minute(self, kind: str, address: str) -> None:
        """`note` for what may be repeated without end (a page load, a refusal):
        only the first of each kind and address in NOTE_SECS, or a loop would
        push the useful lines out of the desk's log."""
        if self._first_in_a_while(kind, guest_key(address)):
            self.note(kind, address)

    def _first_in_a_while(self, kind: str, key: str) -> bool:
        """Record `key` for `kind` unless it was within NOTE_SECS. One step under
        the lock, so two at once make one event. A kind whose table is full of
        addresses still within their minute takes nobody new."""
        now = time.monotonic()
        with self.noted_lock:
            seen = self.noted.setdefault(kind, {})
            last = seen.get(key)
            if last is not None and now - last < NOTE_SECS:
                return False
            if len(seen) >= MAX_TRACKED:
                seen = self.noted[kind] = {k: t for k, t in seen.items() if now - t < NOTE_SECS}
                if len(seen) >= MAX_TRACKED:
                    return False
            seen[key] = now
            return True


class _Server(LimitedServer):
    """The HTTP server, holding the RemoteServer its handlers answer to."""
    remote: RemoteServer
    # On Windows SO_REUSEADDR lets a second socket share a port that is
    # still listening, splitting the phones between the two, instead of
    # the "port taken" error. Elsewhere it only skips TIME_WAIT.
    allow_reuse_address = sys.platform != "win32"

    def tunnelled(self) -> bool:
        return bool(self.remote.tunnel_host)


class _Handler(LimitedHandler):
    server_version = "DanceSportPlayerRemote"
    sys_version = ""
    timeout = HEADER_SECS      # a client that never speaks frees its thread
    new_cookie = ""            # a Set-Cookie for the answer being sent

    def log_message(self, format, *args):  # the console is not the log
        log.debug("📱 %s %s", self.client_address[0], format % args)

    @property
    def app(self) -> RemoteServer:
        return cast(_Server, self.server).remote   # start() serves with a _Server

    def _phone(self) -> str:
        """Who is asking: the address, or behind the tunnel the phone's own."""
        return forwarded_client(self.client_address[0], self.headers,
                                self.app.tunnel_host)

    def _gate(self, need_pin: bool) -> bool:
        """True when the request may go on; otherwise the refusal is sent."""
        if (not lan_client(self.client_address[0])
                or not desk_host(self.headers.get("Host"), self.app.tunnel_host)):
            self.app.note_once_a_minute("refused", self.client_address[0])
            self.send_reply(403)
            return False
        if not need_pin:
            return True
        phone = self._phone()
        via_tunnel = phone != self.client_address[0]
        session = self._session()
        verdict = self.app.check_pin(phone, self.headers.get(PIN_HEADER, ""),
                                     via_tunnel=via_tunnel, session=session)
        if verdict != 200:
            self.send_reply(verdict)
            return False
        if not self.app.has_session(session):
            self.new_cookie = (f"{SESSION_COOKIE}={self.app.open_session()}; "
                               "Path=/api; HttpOnly; SameSite=Strict"
                               + ("; Secure" if via_tunnel else ""))  # the tunnel is https
        self.connection.settimeout(IDLE_SECS)   # the PIN was right: a phone may idle
        return True

    def _session(self) -> str:
        """The session the phone's cookie names; "" for none."""
        try:
            morsel = http.cookies.SimpleCookie(self.headers.get("Cookie", "")).get(
                SESSION_COOKIE)
        except http.cookies.CookieError:
            return ""
        return morsel.value if morsel else ""

    def end_headers(self):
        if self.new_cookie:
            self.send_header("Set-Cookie", self.new_cookie)
            self.new_cookie = ""    # once: the connection may carry more requests
        super().end_headers()

    def do_GET(self):
        path = self.path.split("?", 1)[0]   # a scanner may append "?utm_..."
        if path in ("/", "/index.html"):
            if self._gate(need_pin=False):
                self.app.note_once_a_minute("page", self._phone())
                self.send_reply(200, self.app.page, "text/html; charset=utf-8")
        elif path == "/api/state":
            if self._gate(need_pin=True):
                self.app.logged_in(self._phone())
                self.send_reply(200, json.dumps(self.app.state(), ensure_ascii=False)
                           .encode("utf-8"))
        else:
            self.send_reply(404)

    def do_POST(self):
        known = self.path.split("?", 1)[0] == "/api/cmd"
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if not known or size < 0 or size > MAX_BODY:
            # Read a modest one away first: closing on unread bytes resets the
            # connection, and the phone would see "no connection" instead.
            if 0 < size <= 64 * MAX_BODY:
                read_body(self, size, BODY_SECS)
            self.send_reply(413 if known else 404)
            self.close_connection = True
            return
        # The gate before the body: a wrong PIN costs no wait for its bytes.
        # They are still read away after the answer, for the reason above.
        if not self._gate(need_pin=True):
            read_body(self, size, BODY_SECS)
            self.close_connection = True
            return
        self.app.logged_in(self._phone())     # a right PIN, whichever call brought it
        raw = read_body(self, size, BODY_SECS)
        if raw is None:
            return
        try:
            msg = json.loads(raw.decode("utf-8"))
            cmd = msg["cmd"]
            arg = (msg.get("pad") if cmd == "pad" else msg.get("to") if cmd == "seek"
                   else msg.get("level") if cmd == "volume"
                   else (msg.get("to"), msg.get("title")) if cmd == "jump" else None)
        except (ValueError, KeyError, TypeError, AttributeError):
            self.send_reply(400)
            return
        if (not isinstance(cmd, str) or cmd not in COMMANDS
                or (cmd == "pad" and (type(arg) is not str or not 0 < len(arg) <= MAX_PAD_ID))
                or (cmd in ("seek", "volume") and not _bar_point(arg))
                or (cmd == "jump" and not _next_pick(arg))):
            self.send_reply(400)
            return
        if cmd in ("seek", "volume") and isinstance(arg, (int, float)):   # _bar_point checked it
            arg = float(arg)
        self.app.note("cmd", self._phone(), cmd if arg is None else f"{cmd} {arg}")
        self.app.on_command(cmd, arg)
        self.send_reply(204)

    def do_OPTIONS(self):
        # A CORS preflight. Never granted: only the page this server serves
        # itself may call it.
        self.send_reply(405)


class RemoteServer(LimitedService):
    """The HTTP server and what it shares with the app: the PIN, the state.

    `on_event(kind, ip, detail)` hears what happens, on the server's thread,
    for the desk's log: start, stop, page (opened), login (the first right
    PIN from an address), wrong_pin, locked, refused (not the local network)
    and cmd. The state polls a phone sends every second are not events."""
    SERVER = _Server
    HANDLER = _Handler
    OWNER_ATTR = "remote"
    THREAD_NAME = "phone-remote"
    ICON = "📱"
    NAME = "Phone remote"
    LOG = log

    def __init__(self, pin: str, on_command, host: str = "0.0.0.0",  # nosec B104: phones on the LAN, PIN-gated
                 port: int = DEFAULT_PORT, labels: dict | None = None,
                 on_event=None):
        super().__init__(host, port, on_event)
        self.pin = str(pin)
        self.on_command = on_command
        self.seen: set[str] = set()     # addresses logged in with this PIN: the "login" events
        self.sessions: dict[str, None] = {}   # handed out with this PIN, oldest first
        self.page = page_html(labels or {}).encode("utf-8")
        self._state: dict = {}
        self.lock = threading.Lock()
        self.fails: dict[str, tuple[int, float, int]] = {}
        # Every wrong PIN, any address; the tunnel's apart, so the internet
        # cannot pause logins on the venue's own network.
        self.recent_fails: dict[bool, deque[float]] = {False: deque(), True: deque()}
        self.frozen = {False: False, True: False}  # new logins refused until a new PIN

    def _forget_visitors(self) -> None:
        with self.lock:
            self.seen.clear()

    def logged_in(self, ip: str) -> None:
        """A right PIN from `ip`: an event the first time only."""
        with self.lock:
            key = guest_key(ip)
            first = key not in self.seen
            self.seen.add(key)
        if first:
            self.note("login", ip)

    def open_session(self) -> str:
        """A new session for a phone that has shown the right PIN."""
        token = secrets.token_urlsafe(32)
        with self.lock:
            self.sessions[token] = None
            while len(self.sessions) > MAX_TRACKED:
                del self.sessions[next(iter(self.sessions))]
        return token

    def has_session(self, token: str) -> bool:
        with self.lock:
            return token in self.sessions

    def set_pin(self, pin: str) -> None:
        """A new PIN at once; phones that knew the old one must log in again.
        Wrong guesses at the old PIN say nothing about the new one, so every
        lockout and pause they caused is lifted with it."""
        with self.lock:
            self.pin = str(pin)
            self.seen.clear()
            self.sessions.clear()
            self.fails.clear()
            for recent in self.recent_fails.values():
                recent.clear()
            self.frozen = {False: False, True: False}

    def publish(self, state: dict) -> None:
        with self.lock:
            self._state = state

    def state(self) -> dict:
        with self.lock:
            return self._state

    def check_pin(self, ip: str, given: str, via_tunnel: bool = False,
                  session: str = "") -> int:
        """200 for the right PIN; 401 for a wrong one; 429 while `ip` is locked
        out — after MAX_FAILS wrong ones, for a minute, doubling every time —
        and, for a phone holding no `session` yet, once the network has sent
        GLOBAL_MAX_FAILS wrong PINs within GLOBAL_WINDOW_SECS: from then on,
        until set_pin(), even the right PIN, since a 4-digit PIN cannot stand
        a guess every few seconds all evening. The tunnel and the local
        network each count their own. No PIN at all is a 401 that
        counts as no guess: the page never asks without one."""
        now = time.monotonic()
        paused_all = False
        lock_secs = 0
        ip = guest_key(ip)      # a phone may take a new IPv6 address per guess
        with self.lock:
            fails, until, rounds = self.fails.get(ip, (0, 0.0, 0))
            if now < until:
                return 429
            recent = self.recent_fails[via_tunnel]
            while recent and recent[0] <= now - GLOBAL_WINDOW_SECS:
                recent.popleft()
            if self.frozen[via_tunnel] and session not in self.sessions:
                return 429
            if not given:
                return 401
            if hmac.compare_digest(given.encode("utf-8"), self.pin.encode("utf-8")):
                self.fails.pop(ip, None)
                return 200
            fails += 1
            recent.append(now)
            paused_all = not self.frozen[via_tunnel] and len(recent) >= GLOBAL_MAX_FAILS
            if paused_all:
                self.frozen[via_tunnel] = True
                log.warning("📱 Phone remote: %d wrong PINs from the network\n"
                            "new logins frozen until: a new PIN", GLOBAL_MAX_FAILS)
            if fails >= MAX_FAILS:
                rounds += 1
                lock_secs = LOCK_SECS * 2 ** (rounds - 1)
                until = now + lock_secs
                fails = 0
                log.warning("📱 Phone remote: wrong PIN %d times\n"
                            "from: %s\n"
                            "locked for: %ds", MAX_FAILS, ip, lock_secs)
            self.fails[ip] = (fails, until, rounds)
            if len(self.fails) > MAX_TRACKED:     # the lockouts that have run out
                # An address locked out before keeps its round, so its next
                # lockout is longer. Few do: the network freezes after
                # GLOBAL_MAX_FAILS wrong PINs.
                self.fails = {k: v for k, v in self.fails.items() if v[1] > now or v[2]}
        # Outside the lock: the listener may take its time.
        if paused_all:
            self.note("locked_all", "")
        if lock_secs:
            self.note("locked", ip, str(lock_secs))
        else:
            self.note("wrong_pin", ip)
        return 401
