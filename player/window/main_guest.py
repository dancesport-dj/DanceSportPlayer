"""📨 Guest requests, desk side: the guest server, its inbox and its window.

The server (shared/remote/guest_server.py) knows nothing of Qt. GuestDesk owns
it for the window — one object, one attribute on the window — hands it the
library's titles as it starts, tells it what is playing, and gathers what the
guests ask for into an inbox. A request moves nothing by itself: from the 📨
window the DJ puts a title on the ⭐ wishlist, or drops it.

Unless the DJ switched on auto mode there (Marcel, 2026-12-17): then a library
title a guest asks for replaces a planned one in the party list on the 🤸
panel, and the planned one moves to the list's end (where:
planner/playlist/guest_queue.py), at most TITLES_PER_GUEST per
guest an evening, and the guest's page tells where it is. Free text, and a
title the list has no place for, still land in the inbox.
"""
import hashlib
import logging
import threading
import time
from collections import deque
from typing import TYPE_CHECKING, Any, cast

from PySide6.QtCore import QObject, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QFontMetrics, QGuiApplication, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QPushButton

from planner import config, i18n
from planner.generate.warmup import warmup_rounds
from planner.models import DANCE_NAMES
from planner.playlist.guest_queue import GuestQueue
from planner.settings_defaults import setting
from planner.terms import dance_name
from player.window.main_pause import live_target
from player.window.main_remote import remote_urls
from shared.remote import guest_server as gs
from shared.remote import tunnel as tn
from shared.remote.guest_page import DEFAULT_LABELS
from shared.stores import save_settings
from shared.widgets import show_toast

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
    from player.dialogs.guest_dialog import GuestDialog
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.guests")

NOW_MS = 2000
FLASH_MS = 500
LOG_LINES = 300
# 📨 Distinct requests the inbox holds: far beyond an evening's real wishes,
# short of a phone typing new words in a loop.
INBOX_MAX = 200
UP_NEXT = 5  # titles on the guest page's "Up next" tab
TITLES_PER_GUEST = 5   # 🎉 auto mode: titles one guest may ask for an evening (Marcel)

# The 📨 pill: calm blue, and the orange it flashes to while a request waits unseen.
BADGE_PAD_Y = 1 + 2   # padding + margin above (and below) the pill's text
BADGE_STYLE = ("background:%s; color:white; font-weight:bold; "
                "border:none; border-radius:8px; padding:1px 8px; margin:2px 4px;")
BADGE_CALM = "#1565c0"
BADGE_LIT = "#ff9800"

# How guests reach the page: on this PC's networks only, or through a
# Cloudflare quick tunnel from anywhere (shared/remote/tunnel.py).
MODES = ("wifi", "tunnel")

# What each server event reads like in the 📨 window's log.
EVENT_TEXT = {
    "start": "▶ Guest requests open on port %(detail)s",
    "stop": "■ Guest requests closed",
    "page": "%(ip)s opened the page",
    "request": "📨 %(ip)s asks for %(detail)s",
    "wish": "📨 %(ip)s wishes: %(detail)s",
    "withdrawn": "↩ %(ip)s took back %(detail)s",
    "bad_code": "✖ %(ip)s came with an old code",
    "too_many": "⛔ %(ip)s sent too many requests",
    "title_cap": "⛔ %(ip)s asked for more titles than one guest may tonight",
    "asked_again": "⛔ %(ip)s asked a second time for the same title",
    "reset": "↺ Every guest's count starts again",
    "auto_queued": "🎉 %(detail)s — into the party list",
    "auto_planned": "🎉 %(detail)s — in the party list already",
    "auto_waiting": "🎉 %(detail)s — waits for a free round",
    "refused": "⛔ %(ip)s refused — not on the local network",
    "failed": "⚠ Could not start: %(detail)s",
    "tunnel_wait": "🌐 Connecting to Cloudflare…",
    "tunnel_up": "🌐 Public address: %(detail)s",
    "tunnel_down": "⚠ The tunnel ended (exit code %(detail)s) — guests on mobile data are cut off",
    "no_tunnel": "⚠ cloudflared not found — guests reach the page on the Wi-Fi only",
    "tunnel_failed": "⚠ The tunnel could not start: %(detail)s",
}


def guest_qr_url(url: str, code: str) -> str:
    """The address the QR code holds: the page, with the event code."""
    return f"{url}/#e={code}"


def song_id(entry) -> str:
    """A title's id on the guest page: the same file, the same id."""
    return path_id(entry.path)


def path_id(path) -> str:
    """The guest page's id of the title in the file `path`."""
    return hashlib.sha1(str(path).encode("utf-8"), usedforsecurity=False).hexdigest()[:10]


def song_label(entry) -> str:
    """How a requested title reads in the inbox: the dance, then artist – title
    — the three things the guest picked it by."""
    dance = dance_name(entry.dance, entry.other_genre or entry.dance
                       or entry.tag_genre or "")
    artist = entry.tag_artist or ""
    song = f"{artist} – {entry.title}" if artist else entry.title
    return f"{dance} — {song}" if dance else song


# A social dance read only from its genre ('df' -> "Discofox") back to its code.
CODE_OF_NAME = {name: code for code, name in DANCE_NAMES.items()}


def guest_dance(entry) -> str:
    """The dance a guest can filter a title by: only the dances the library's
    dance filter lists (DANCE_NAMES), never background, a fanfare or a stray
    tag genre; "" for those."""
    code = entry.dance if entry.dance in DANCE_NAMES else CODE_OF_NAME.get(entry.other_genre or "", "")
    return dance_name(code, code) if code else ""


def _centred_mark(font: QFont) -> tuple[QIcon, QSize]:
    """📨 as the pill's icon, cut to what the emoji really draws: as text it
    sits on the baseline, small and low in its line (owner's report,
    2026-12-20), while an icon the button centres. Same glyph, same size."""
    scr = QGuiApplication.primaryScreen()
    dpr = scr.devicePixelRatio() if scr is not None else 1.0
    side = round(QFontMetrics(font).height() * 2 * dpr)
    img = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    scaled = QFont(font)
    scaled.setPointSizeF(font.pointSizeF() * dpr)
    p.setFont(scaled)
    p.drawText(QRect(0, 0, side, side), Qt.AlignmentFlag.AlignCenter, "📨")
    p.end()
    ink = _ink_box(img)
    if ink.isEmpty():
        ink = img.rect()
    pm = QPixmap.fromImage(img.copy(ink))
    pm.setDevicePixelRatio(dpr)
    return QIcon(pm), QSize(round(ink.width() / dpr), round(ink.height() / dpr))


def _ink_box(img: QImage) -> QRect:
    """The smallest rectangle holding every pixel that is not see-through."""
    left, top, right, bottom = img.width(), img.height(), -1, -1
    for y in range(img.height()):
        for x in range(img.width()):
            if img.pixelColor(x, y).alpha():
                left, right = min(left, x), max(right, x)
                top, bottom = min(top, y), max(bottom, y)
    if right < 0:
        return QRect()
    return QRect(QPoint(left, top), QPoint(right, bottom))


class GuestDesk(QObject):
    """📨 The guest server and its inbox, for as long as the window lives.

    The inbox holds one row per requested title (asked again: its count goes
    up) and one per wish (the same words again: likewise). Start / Stop holds
    for this run of the app only, as the phone remote's does."""

    arrived = Signal(object)            # a guest's request (server thread → GUI)
    withdrawn = Signal(object)          # a guest takes one back (server thread → GUI)
    guest_event = Signal(str, str, str)  # kind, guest, detail (server thread → GUI)
    line = Signal(str)                  # a new log line, formatted
    changed = Signal()                  # started, stopped, a new code, the inbox
    tunnel_url = Signal(object, str)    # tunnel, its address (reader thread → GUI)
    tunnel_ended = Signal(object, int)  # tunnel, exit code (reader thread → GUI)
    fetch_progress = Signal(int, int)   # cloudflared download: done, total bytes
    fetch_done = Signal(str, str)       # its path, or "" and the error

    def __init__(self, window: MainWindowHost):
        # A child of the window: its timers end with it, not tick on into a
        # deleted 📨 badge.
        super().__init__(cast(QObject, window))
        self.win = window
        self.server: gs.GuestServer | None = None
        self.tunnel: tn.Tunnel | None = None
        self.public_url = ""
        self.fetching = False   # a cloudflared download is running
        self.picked = ""   # the address the 📨 window shows, for the presenter too
        self.inbox: list[dict] = []
        # 📨 Inbox items the DJ took or dropped: their guests still see them
        # on the page, until New code or ↺ Reset counts.
        self.answered: list[dict] = []
        self.queue = GuestQueue()   # 🎉 what the auto mode put into the party list
        # A loaded running order's round of each title moved to its end, kept
        # to give back when the title returns to its slot (None: it had none).
        self.aside_rounds: dict[str, str | None] = {}
        self.swap_rounds: dict[str, str | None] = {}    # by path: its own round
        self.log: deque[str] = deque(maxlen=LOG_LINES)
        self.dialog: GuestDialog | None = None
        self.songs: dict = {}
        self.badge: QPushButton | None = None
        self.timer = QTimer(self)
        self.timer.setInterval(NOW_MS)
        self.timer.timeout.connect(self._publish_now)
        self.flash = QTimer(self)
        self.flash.setInterval(FLASH_MS)
        self.flash.timeout.connect(self._on_flash)
        self.lit = False
        # 📨 The inbox is full and that was logged; room again clears it.
        self.full_said = False
        self.wish_icons: dict = {}   # (size, colour) → the list's 📨 letter icon
        self.arrived.connect(self._on_arrived)
        # Told at once, not at the next tick: the guest's page reads it right after.
        self.arrived.connect(lambda _request: self._publish_now())
        self.withdrawn.connect(self._on_withdrawn)
        self.withdrawn.connect(lambda _request: self._publish_now())
        self.guest_event.connect(self._on_event)
        self.tunnel_url.connect(self._on_tunnel_url)
        self.tunnel_ended.connect(self._on_tunnel_ended)
        self.changed.connect(self.sync_presenter)
        self.changed.connect(self.sync_wish_marks)

    def status(self) -> dict:
        """What the 📨 window shows: running or not, where, with which code."""
        srv = self.server
        port = srv.port if srv is not None else int(
            self.win._settings.get("guest_port", gs.DEFAULT_PORT))
        public = [self.public_url] if self.public_url else []
        return {"running": srv is not None, "port": port,
                "code": srv.code if srv is not None else "",
                "mode": self.mode(), "public": self.public_url,
                # Connecting: no code to show yet, the address may not work.
                "waiting": self.tunnel is not None and not self.public_url,
                "urls": public + remote_urls(port)}

    def mode(self) -> str:
        mode = self.win._settings.get("guest_mode")
        return mode if mode in MODES else MODES[0]

    def set_mode(self, mode: str):
        """Remembered across runs; a running server restarts the new way."""
        if mode not in MODES or mode == self.mode():
            return
        self.win._settings["guest_mode"] = mode
        save_settings(self.win._settings)
        if self.server is not None:
            self.stop()
            self._start()
        self._sync_badge()
        self.changed.emit()

    def auto_on(self) -> bool:
        return bool(setting(self.win._settings, "guest_auto_queue"))

    def set_auto(self, on: bool):
        """🎉 Guests' titles into the party list by themselves, or not:
        remembered across runs. Off, the titles still waiting go to the inbox."""
        self.win._settings["guest_auto_queue"] = bool(on)
        save_settings(self.win._settings)
        if self.server is not None:
            self.server.set_title_cap(TITLES_PER_GUEST if on else 0)
        if not on:
            self.queue.give_up_waiting()
            for entry in self.queue.take_inbox():
                self._into_inbox(entry, "")
        self.changed.emit()

    def presenter_qr_on(self) -> bool:
        return bool(setting(self.win._settings, "guest_qr_presenter"))

    def set_presenter_qr(self, on: bool):
        """🖥 The code on the presenter screen, or not: remembered across runs."""
        self.win._settings["guest_qr_presenter"] = bool(on)
        save_settings(self.win._settings)
        self.sync_presenter()

    def pick_address(self, url: str):
        """The 📨 window shows `url`: the presenter screen shows the same one."""
        if url != self.picked:
            self.picked = url
            self.sync_presenter()

    def _presenter_link(self) -> str:
        """What the presenter screen's QR code holds; "" for no code."""
        srv = self.server
        if srv is None or not self.presenter_qr_on():
            return ""
        st = self.status()
        urls = st["urls"]
        if not urls or st["waiting"]:
            return ""
        url = self.picked if self.picked in urls else urls[0]
        return guest_qr_url(url, srv.code)

    def sync_presenter(self):
        """Hand an open presenter screen the code it should show."""
        screen = getattr(self.win, "presenter", None)
        if screen is None:
            return
        from player.dialogs.remote_dialog import qr_pixmap
        link = self._presenter_link()
        screen.set_guest_qr(qr_pixmap(link, 1) if link else None)  # one pixel per module

    def set_running(self, on: bool):
        if on and self.server is None:
            self._start()
        elif not on:
            self.stop()
        self._sync_badge()
        self.changed.emit()

    def new_code(self):
        """A new event code at once: every older link and QR photo is turned away."""
        if self.server is not None:
            self.server.set_code(gs.new_code())
        self.queue.new_evening()
        self.answered = []
        self.changed.emit()

    def reset_counts(self):
        """↺ Every guest may ask again, under the same code: the QR photos
        stay good."""
        if self.server is not None:
            self.server.reset_counts()
        self.answered = []
        self._on_event("reset", "", "")
        self.changed.emit()

    def _start(self):
        srv = gs.GuestServer(
            self.arrived.emit,
            port=int(self.win._settings.get("guest_port", gs.DEFAULT_PORT)),
            labels={**{k: i18n.t(v) for k, v in DEFAULT_LABELS.items()},
                    "lang": i18n.active_language()},
            on_event=self.guest_event.emit, on_withdraw=self.withdrawn.emit)
        srv.set_catalog(self._catalog())
        srv.set_title_cap(TITLES_PER_GUEST if self.auto_on() else 0)
        try:
            srv.start()
        except OSError as exc:
            log.error("📨 Guest requests could not start\n"
                      "port: %s\n"
                      "error: %s", srv.port, exc)
            self._on_event("failed", "", str(exc))
            self.win.statusBar().showMessage(
                i18n.t("📨 Guest requests could not start: %s") % exc)
            return
        self.server = srv
        self._publish_now()
        self.timer.start()
        if self.mode() == "tunnel":
            self._start_tunnel(srv.port)

    def _start_tunnel(self, port: int):
        binary = tn.find_cloudflared()
        if binary is None:
            self._on_event("no_tunnel", "", "")
            return
        t = tn.Tunnel(binary, port,
                      on_url=lambda url: self.tunnel_url.emit(t, url),
                      on_line=lambda text: log.debug("🌐 %s", text),
                      on_exit=lambda code: self.tunnel_ended.emit(t, code))
        try:
            t.start()
        except OSError as exc:
            self._on_event("tunnel_failed", "", str(exc))
            return
        self.tunnel = t
        self._on_event("tunnel_wait", "", "")

    def _on_tunnel_url(self, t, url: str):
        if t is self.tunnel:
            self.public_url = url
            if self.server is not None:
                self.server.set_tunnel(url)
            self.picked = ""   # the public address goes first, as in the window
            self._on_event("tunnel_up", "", url)
            self.changed.emit()

    def _on_tunnel_ended(self, t, code: int):
        """cloudflared gave up on its own — after stop() the tunnel is gone already."""
        if t is self.tunnel:
            self.tunnel = None
            self.public_url = ""
            if self.server is not None:
                self.server.set_tunnel("")
            self._on_event("tunnel_down", "", str(code))
            self.changed.emit()

    def stop(self):
        self.timer.stop()
        t, self.tunnel = self.tunnel, None
        self.public_url = ""
        if t is not None:
            t.stop()
        srv, self.server = self.server, None
        if srv is not None:
            srv.stop()

    def fetch_cloudflared(self):
        """Download cloudflared into the data folder, off the GUI thread;
        `fetch_done` tells how it went. The 📱 and the 📨 window both fetch
        through here: while one download runs, a second ask starts none and
        hears the running one's `fetch_done` (both write the same file)."""
        if self.fetching:
            return
        self.fetching = True

        def run():
            try:
                path = tn.download(config.APP_DIR, progress=self.fetch_progress.emit)
            # Not only OSError/ValueError: a cut-off response is an
            # http.client.IncompleteRead, a broken .tgz a tarfile error, and a
            # fetch that never reports leaves every later ask waiting on it.
            except Exception as exc:
                log.warning("🌐 cloudflared download failed\n"
                            "error: %s", exc, exc_info=True)
                self.fetching = False
                self.fetch_done.emit("", str(exc) or type(exc).__name__)
                return
            self.fetching = False
            self.fetch_done.emit(str(path), "")
        threading.Thread(target=run, daemon=True, name="cloudflared-download").start()

    def refresh_catalog(self):
        """The library changed: a running server offers its titles now (3.E)."""
        if self.server is not None:
            self.server.set_catalog(self._catalog())

    def _catalog(self) -> list[tuple[str, str, str, str]]:
        """The library's titles for the guest page, each under its id."""
        lib = self.win.library.lib
        self.songs = {song_id(e): e for e in (lib.entries if lib is not None else [])}
        return [(i, e.title, e.tag_artist or "", guest_dance(e))
                for i, e in self.songs.items()]

    def _publish_now(self):
        if self.server is not None:
            dance, title, *_rest = self.win.presenter_state()
            now = {
                "dance": dance, "title": title,
                # The id lets the page mark a title this phone asked for.
                "next": [[dance, title, path_id(path)] for dance, title, path
                         in self.win.upcoming_songs(UP_NEXT)]}
            left = self.win._presenter_secs_left()
            if left is not None:
                now["left"] = left    # the page reads again just after the end
            self.server.publish_now(now)
            self.server.publish_wishes(self.wish_feedback())

    def _on_event(self, kind: str, guest: str, detail: str):
        if kind == "request" and detail in self.songs:
            detail = song_label(self.songs[detail])
        text = i18n.t(EVENT_TEXT.get(kind, "%(ip)s %(detail)s")) % {
            "ip": guest, "detail": detail}
        line = f"{time.strftime('%H:%M:%S')}  {text}"
        self.log.append(line)
        self.line.emit(line)

    def _on_arrived(self, request: dict):
        """One request: with auto mode on, a title into the party list;
        otherwise, and whatever has no place there, into the inbox."""
        entry = self.songs.get(request.get("song", ""))
        text = request.get("text", "")
        if entry is None and not text:
            return
        if entry is not None and self.auto_on() and self._auto_place(entry, request.get("guest", "")):
            return
        self._into_inbox(entry, text, request.get("guest", ""), request.get("name", ""))

    def _party_table(self):
        """The 🤸 panel while it holds a party list the auto mode can place
        titles in (rounds to read: cut from its dances, or a loaded running
        order's own); otherwise None."""
        table = self.win._deckset.warmup_table
        if not table.warmup or table.heat_plan:
            return None
        if table.player_list:
            names = self._sections(table)
            return table if names and len(set(names)) >= 2 else None
        if not warmup_rounds(table.row_meta.entries(), min_rounds=2):
            return None
        return table

    @staticmethod
    def _sections(table) -> list[str] | None:
        """Each row's round in a loaded running order that names its own, or
        None where the rounds are cut from the dances."""
        if not (table.player_list and table.player_sections):
            return None
        return table.player_section_labels([m.entry for _r, m in table.row_meta.numbered()])

    def _party_state(self, table) -> tuple[list, list, int, set]:
        """The panel's song rows, their titles, the index of the one on air
        (-1: none) and the paths played tonight. Between two titles the one
        the pause leads to counts as the next, and so does one only cued."""
        metas = [m for _r, m in table.row_meta.numbered()]

        def index_of(row: int) -> int:
            return next((i for i, m in enumerate(metas) if table.row_meta.at(row) is m), -1)

        desk = self.win._acting_desk()
        playing = index_of(table.current_play_row)
        if playing >= 0 and desk.cued:
            playing -= 1      # ⏯ starts it: nothing of this list is on air yet
        nxt = live_target(desk._between.pending)
        if playing < 0 and nxt is not None and nxt[0] is table and index_of(nxt[1]) >= 0:
            playing = index_of(nxt[1]) - 1
        played = {p for t in self.win._deckset.all_tables for p in t.played_paths}
        return metas, [m.entry for m in metas], playing, played

    def _auto_place(self, entry, guest: str) -> bool:
        """🎉 `entry` into the party list: False when it has no place there."""
        table = self._party_table()
        if table is None:
            return False
        wish = self.queue.add(entry, guest)
        self._replan(table)
        for other in self.queue.take_inbox():
            if other is not entry:
                self._into_inbox(other, "")
        if wish.state not in ("queued", "planned", "waiting"):
            return False
        label = song_label(entry)
        self._on_event("auto_" + wish.state, guest, label)
        self.changed.emit()
        if self.dialog is None or not self.dialog.isVisible():
            show_toast(self.win, i18n.t("🎉 Guest request into the party list: %s") % label, 4000)
        return True

    def _replan(self, table):
        """Every wish where it belongs now, in the party list `table`."""
        _metas, entries, playing, played = self._party_state(table)
        new = self.queue.replan(entries, playing, played, self._sections(table))
        if new is not None:      # one rebuild: one autosave, one ↶ Undo step
            self._label_aside(table)
            table.reload_warmup(new)

    def _label_aside(self, table):
        """A title moved to the end of a loaded running order leaves its round
        for a strip of its own: counted in its old round, it made that round
        hold its dance twice, and the presenter called the wish "Heat 1"."""
        if not (table.player_list and table.player_sections):
            return
        sections = table.player_sections
        aside = {str(e.path) for e in self.queue.aside}
        for path in [p for p in self.aside_rounds if p not in aside]:
            old = self.aside_rounds.pop(path)
            if old is None:
                sections.pop(path, None)
            else:
                sections[path] = old
        self._label_swaps(sections)      # first: a swapped-out title may be put aside later
        for path in aside:
            if path not in self.aside_rounds:
                self.aside_rounds[path] = sections.get(path)
            sections[path] = i18n.t("Set aside for guest requests")

    def _label_swaps(self, sections: dict):
        """A title brought nearer and the one that took its place swap their
        rounds too (a running order keeps the round by title); a swap undone
        gives each its own back."""
        pairs = [(str(a.path), str(b.path)) for a, b in self.queue.swaps]
        wanted = {p for pair in pairs for p in pair}
        for path in [p for p in self.swap_rounds if p not in wanted]:
            old = self.swap_rounds.pop(path)
            if old is None:
                sections.pop(path, None)
            else:
                sections[path] = old
        for path in wanted:
            self.swap_rounds.setdefault(path, sections.get(path))
        for a, b in pairs:
            sections[a], sections[b] = self.swap_rounds[b], self.swap_rounds[a]

    def _on_withdrawn(self, request: dict):
        """A guest takes back a title or wish of theirs that still waits or
        sits in the inbox; one the DJ placed or answered meanwhile stays."""
        guest = request.get("guest", "")
        entry = self.songs.get(request.get("song", ""))
        text = request.get("text", "")
        wish = self.queue.withdraw(entry, guest) if entry is not None else None
        gone = wish is not None and wish not in self.queue.wishes
        # The inbox copy: this guest's, or (the wish gone) the one the auto
        # mode handed over without a guest.
        item = next((i for i in self.inbox
                     if ((entry is not None and i.get("entry") is entry)
                         or (text and i.get("text", "").casefold() == text.casefold()))
                     and (guest in i.get("guests", ()) or (gone and not i.get("guests")))),
                    None)
        if wish is None and item is None:
            return
        if item is not None:
            if guest in item.get("guests", ()):
                item["guests"].remove(guest)
            if item.get("guests"):
                item["count"] = max(item["count"] - 1, 1)
            else:
                self._forget(item)
        table = self._party_table() if wish is not None and wish.state == "waiting" else None
        if table is not None:
            self._replan(table)    # a freed round can move another wish up
            for other in self.queue.take_inbox():
                self._into_inbox(other, "")
        if entry is not None and self.server is not None:
            self.server.release(guest, song_id(entry))
        self._on_event("withdrawn", gs.address_of(guest),
                       song_label(entry) if entry is not None else text)
        self._sync_badge()
        self.changed.emit()

    def _forget(self, item: dict | None):
        """An inbox item no guest asks for any more: out, unanswered."""
        if item is not None:
            self.inbox = [i for i in self.inbox if i is not item]
            self.full_said = False

    def asked_paths(self) -> set[str]:
        """The files guests asked for that the DJ did not turn down: in the
        inbox, answered, or placed by the auto mode. The presenter marks them."""
        out = {str(item["entry"].path) for item in self.inbox + self.answered
               if item.get("entry") is not None and item.get("state") != "dropped"}
        return out | {str(q.wish.entry.path) for q in self.queue.wishes}

    def sync_wish_marks(self):
        """📨 The presenter's letter icon beside every listed title a guest
        asked for (owner's request, 2026-12-20), in each list's text colour."""
        from player.widgets.sf_icons import envelope_heart
        paths = self.asked_paths()
        for table in self.win._deckset.all_tables:
            px = QFontMetrics(table.font()).height()
            color = table.palette().text().color().name()
            icon = self.wish_icons.get((px, color))
            if icon is None:
                icon = self.wish_icons[(px, color)] = QIcon(envelope_heart(px, color))
            table.set_wish_marks(paths, icon)

    def wish_feedback(self) -> dict[str, list[dict]]:
        """What each guest's page says about their titles, by guest: the auto
        mode's first, then what went to the inbox."""
        told = self._auto_feedback()
        asked = [item for item in self.inbox + self.answered if item.get("guests")]
        if not asked:
            return told
        # A title the auto mode found no place for is in the inbox too: told
        # once, with the DJ's answer (owner's report, 2026-12-20: twice).
        handed = {song_id(item["entry"]) for item in asked if item.get("entry") is not None}
        told = {guest: kept for guest, items in told.items()
                if (kept := [w for w in items if w.get("song") not in handed])}
        played = {p for t in self.win._deckset.all_tables for p in t.played_paths}
        for item in asked:
            entry = item.get("entry")
            state = item.get("state", "inbox")
            if entry is not None and str(entry.path) in played:
                state = "played"
            said = {"title": entry.title if entry is not None else item["text"],
                    "state": state}
            if entry is not None:
                said["song"] = song_id(entry)
                if state == "taken":
                    said.update(self._scheduled(entry) or {})
            if state == "dropped" and item.get("reason"):
                said["reason"] = item["reason"]
                if item.get("note"):
                    said["note"] = item["note"]
            for guest in item["guests"]:
                told.setdefault(guest, []).append(said)
        return told

    def _scheduled(self, entry) -> dict | None:
        """⭐ A title taken onto the wishlist that the DJ then put into a list
        that is no wishlist: "scheduled", its round as `where`, and how many
        titles come before it (`in`): from the one on air, or with nothing on
        air yet from the list's start; "playing" while it is on air. None while
        it is on the wishlist alone. A list on air is asked first; a place it
        already passed counts as no place."""
        decks = self.win._deckset
        wishlists = [id(t) for t in decks.wishlists]
        tables = sorted((t for t in decks.all_tables if id(t) not in wishlists),
                        key=lambda t: t.current_play_row < 0)
        path = str(entry.path)
        for table in tables:
            rows = table.row_meta.numbered()
            at = next((i for i, (_r, m) in enumerate(rows)
                       if m.entry is not None and str(m.entry.path) == path), None)
            if at is None:
                continue
            on_air = next((i for i, (r, _m) in enumerate(rows)
                           if r == table.current_play_row), None)
            if on_air is not None and at == on_air:
                return {"state": "playing"}
            said: dict[str, Any] = {"state": "scheduled"}
            if on_air is not None:
                if at < on_air:
                    continue
                said["in"] = at - on_air
            else:
                said["in"] = at     # loaded, not started: the titles before it
            minutes = self._minutes_to(table, [m for _r, m in rows],
                                       -1 if on_air is None else on_air, at)
            if minutes:
                said["min"] = minutes
            if rows[at][1].round_name:
                said["where"] = rows[at][1].round_name
            return said
        return None

    def _auto_feedback(self) -> dict[str, list[dict]]:
        if not self.queue.wishes:    # asked every NOW_MS: nothing to work out
            return {}
        table = self._party_table()
        if table is None:
            return self.queue.feedback([], -1, ident=song_id)
        metas, entries, playing, played = self._party_state(table)
        told = self.queue.feedback(entries, playing, played, ident=song_id)
        for items in told.values():
            for item in items:
                if "in" in item:
                    minutes = self._minutes_to(table, metas, playing,
                                               max(playing, 0) + item["in"])
                    if minutes:
                        item["min"] = minutes
        return told

    def _minutes_to(self, table, metas, on_air: int, at: int) -> int:
        """About how many minutes until the title at `metas[at]` starts: what
        is left of the one on air (`on_air`, -1 for none), then each title
        between at its play length — the list's length for its dance and
        round where that is shorter than the file. 0 when nothing comes
        before it or a title between has no known length. Pauses between
        titles are not counted."""
        secs = 0.0
        if 0 <= on_air < len(metas):
            span = self.win._presenter_span()
            if span is not None:
                secs += span[2]
        limit_of = getattr(table, "short_secs_cb", None)
        for meta in metas[max(0, on_air + 1):at]:
            if meta is None or meta.entry is None or getattr(meta, "backup", False):
                continue    # an empty slot or a final's spare is not played
            length = float(getattr(meta.entry, "duration", 0) or 0)
            limit = limit_of(meta.dance, meta.round_name) if limit_of else 0
            if limit and (not length or limit < length):
                length = float(limit)
            if length <= 0:
                return 0
            secs += length
        return max(1, round(secs / 60)) if secs > 0 else 0

    def _into_inbox(self, entry, text: str, guest: str = "", name: str = ""):
        """One request into the inbox: a title or words asked before count up.
        `guest` (when known) sees it under "Your requests" on the page; `name`,
        the one the guest gave, goes on the row."""
        same: dict[str, Any] | None = next(
            (item for item in self.inbox
             if (entry is not None and item.get("entry") is entry)
             or (text and item.get("text", "").casefold() == text.casefold())),
            None)
        if same is None:
            if len(self.inbox) >= INBOX_MAX:
                # Full: what came first stays, a new wish is turned away.
                if self.full_said:
                    return
                self.full_said = True
                log.warning("📨 Guest inbox full — request dropped\n"
                            "held: %d", len(self.inbox))
                return
            same = {"entry": entry} if entry is not None else {"text": text}
            same["count"] = 0
            self.inbox.append(same)
        same["count"] += 1
        same["at"] = time.strftime("%H:%M")
        if guest and guest not in same.setdefault("guests", []):
            same["guests"].append(guest)
        names = same.setdefault("names", [])
        if name and name.casefold() not in (n.casefold() for n in names):
            names.append(name)
        self._sync_badge()
        self.changed.emit()
        if self.dialog is None or not self.dialog.isVisible():
            # Out of sight: the pill flashes until the 📨 window is opened.
            self.flash.start()
            show_toast(self.win, (i18n.t("📨 Guest request: %s") % song_label(entry)
                                    if entry is not None
                                    else i18n.t("📨 Guest wish: %s") % text), 4000)

    def seen(self):
        """The 📨 window is up: the pill stops flashing."""
        self.flash.stop()
        self.lit = False
        if self.badge is not None:
            self.badge.setStyleSheet(BADGE_STYLE % BADGE_CALM)

    def _on_flash(self):
        self.lit = not self.lit
        if self.badge is not None:
            self.badge.setStyleSheet(BADGE_STYLE % (BADGE_LIT if self.lit else BADGE_CALM))

    def take(self, item: dict) -> bool:
        """⭐ A requested title onto the first wishlist, and out of the inbox.
        False when it was on the wishlist already."""
        entry = item.get("entry")
        if entry is None:
            return False
        table = self.win._deckset.wishlists[0]
        before = table.rowCount()
        table.append_entry(entry)
        self._settle(item, "taken")
        added = table.rowCount() > before
        self.win.statusBar().showMessage(
            (i18n.t("⭐ On the wishlist: %s") if added
             else i18n.t("⭐ Already on the wishlist: %s")) % song_label(entry), 4000)
        return added

    def drop(self, item: dict, reason: str = "", note: str = ""):
        """✕ Out of the inbox. `reason`, a `DROP_REASONS` code or "other" with
        `note` in words, is what the guests who asked read on their page."""
        note = gs.clean_wish(note)
        if reason == "other" and not note:
            reason = ""
        if reason:
            item["reason"] = reason
            if note:
                item["note"] = note
        self._settle(item, "dropped")

    def _settle(self, item: dict, state: str):
        """Out of the inbox; its guests are told `state` on their page."""
        self.inbox = [i for i in self.inbox if i is not item]
        if item.get("guests"):
            item["state"] = state
            self.answered.append(item)
        self.full_said = False
        self._sync_badge()
        self.changed.emit()

    def toggle_window(self):
        """📨 The badge: opens the window, or closes it while open."""
        if self.dialog is not None and self.dialog.isVisible():
            self.dialog.close()
            return
        self.win.open_guest_window()

    def _sync_badge(self):
        """📨 A pill at the right of the status bar while guests can ask, or
        while requests wait: how many, and a click opens the window."""
        badge = self.badge
        if badge is None:
            badge = QPushButton()
            icon, size = _centred_mark(badge.font())
            badge.setIcon(icon)
            badge.setIconSize(size)
            # As tall as with the emoji as text: an icon alone sets no line.
            badge.setMinimumHeight(badge.fontMetrics().height() + 2 * BADGE_PAD_Y)
            badge.setToolTip("Guest requests — click to open or close the inbox.")
            badge.setStyleSheet(BADGE_STYLE % BADGE_CALM)
            badge.setCursor(Qt.CursorShape.PointingHandCursor)
            badge.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            badge.clicked.connect(self.toggle_window)
            self.win.statusBar().insertPermanentWidget(0, badge)
            self.badge = badge
        waiting = sum(item["count"] for item in self.inbox)
        badge.setText(f" {waiting}" if waiting else "")  # i18n: data — a count
        badge.setAccessibleName(f"{i18n.t('Guest requests')} {waiting or ''}".strip())
        badge.setVisible(self.server is not None or waiting > 0)
        if not waiting:
            self.seen()


class GuestMixin(MainWindowHost):
    """📨 Guest requests — off unless switched on in their window."""

    def guest_desk(self) -> GuestDesk:
        desk = getattr(self, "guests", None)
        if desk is None:
            desk = GuestDesk(self)
            self.guests = desk
        return desk

    def open_guest_window(self, over=None):
        """📨 The window: Start / Stop, the QR code, the inbox, the log.

        `over` is a modal dialog it is opened from (⚙ Settings), as for the
        phone remote's window: then it is that dialog's own, and goes with it."""
        from player.dialogs.guest_dialog import GuestDialog
        desk = self.guest_desk()
        desk.seen()
        if over is not None:
            dlg = GuestDialog(desk, parent=over)
            dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dlg.show()
            return dlg
        dlg = desk.dialog
        if dlg is None:
            dlg = GuestDialog(desk, parent=self)
            desk.dialog = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        return dlg

    def _guest_library_changed(self, *_):
        """The library scan landed. The guest catalogue was taken when the
        server started, maybe before the scan was done (3.E)."""
        desk = getattr(self, "guests", None)
        if desk is not None:
            desk.refresh_catalog()

    def _guest_shutdown(self):
        desk = getattr(self, "guests", None)
        if desk is not None:
            desk.stop()
