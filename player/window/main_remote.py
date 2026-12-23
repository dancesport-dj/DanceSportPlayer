"""📱 Phone remote, desk side: start / stop the server, feed it, obey it.

The server itself (shared/remote/remote_server.py) knows nothing of Qt. This mixin
pushes it a snapshot of the desk twice a second while it runs, and takes the
phone's commands on the GUI thread — the server's thread hands them over
through a signal — to the very methods the big player's, the presenter's and
the taskbar's buttons call. What the server reports goes into a short log the
📱 window shows, so "the phone can't reach it" has an answer on the desk.

Away from the Wi-Fi, the phone gets in through a Cloudflare quick tunnel
(shared/remote/tunnel.py), as guests do: a public https address, new on every
start, and a PIN of TUNNEL_PIN_DIGITS — the QR code types it.
"""
import logging
import time
import zlib
from collections import deque
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import QPushButton

from planner import i18n
from planner.playing import cartwall as pc
from shared.remote import remote_server as rs
from shared.remote import tunnel as tn
from shared.remote.remote_page import DEFAULT_LABELS
from shared.stores import save_settings

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.remote")


def command_log_line(cmd: str, arg) -> str:
    """The log line of a phone command. The argument may carry a phone's own
    text, so it is shown as its repr: no newline can start a fake line."""
    return f"📱 Remote: {cmd}" + ("" if arg is None else f" {arg!r}")


def shown_pads(wall) -> list[tuple[tuple[int, int, int], pc.CartPad]]:
    """The pads of the wall page that is up, in grid order, each with its
    (page, row, column); none without a wall."""
    if wall is None:
        return []
    page, pages = wall.current_page(), wall.pages()
    if not 0 <= page < len(pages):
        return []
    return [((page, row, col), pad) for (row, col), pad in sorted(pages[page].pads.items())]


def pad_id(key: tuple[int, int, int], pad: pc.CartPad) -> str:
    """What the phone calls a pad: its place on the wall and its sound, so a
    tap never means another pad that has moved into that place."""
    return ".".join(map(str, key)) + f".{zlib.crc32(str(pad.path).encode('utf-8', 'replace')):x}"


PUBLISH_MS = 500
LOG_LINES = 300

# How the phone reaches the desk: on this PC's networks only, or through a
# Cloudflare quick tunnel from anywhere.
MODES = ("wifi", "tunnel")

# What each server event reads like in the 📱 window's log.
EVENT_TEXT = {
    "start": "▶ Server started on port %(detail)s",
    "stop": "■ Server stopped",
    "page": "%(ip)s opened the page",
    "login": "✔ %(ip)s logged in with the PIN",
    "wrong_pin": "✖ %(ip)s sent a wrong PIN",
    "locked": "⛔ %(ip)s locked out for %(detail)s s — too many wrong PINs",
    "locked_all": "⛔ New phones refused until a new PIN — too many wrong PINs from the network",
    "refused": "⛔ %(ip)s refused — not on the local network",
    "cmd": "%(ip)s → %(detail)s",
    "failed": "⚠ Could not start: %(detail)s",
    "tunnel_wait": "🌐 Connecting to Cloudflare…",
    "tunnel_up": "🌐 Public address: %(detail)s",
    "tunnel_down": "⚠ The tunnel ended (exit code %(detail)s) — the phone reaches the desk on the Wi-Fi only",
    "no_tunnel": "⚠ cloudflared not found — the phone reaches the desk on the Wi-Fi only",
    "tunnel_failed": "⚠ The tunnel could not start: %(detail)s",
}


class RemoteHub(QObject):
    """Lives as long as the window: carries the server's commands and events
    from its thread onto the GUI thread, and tells the 📱 window news."""

    command = Signal(str, object)
    remote_event = Signal(str, str, str)  # kind, ip, detail (server thread → GUI)
    line = Signal(str)                  # a new log line, formatted
    changed = Signal()                  # started, stopped or a new PIN
    tunnel_url = Signal(object, str)    # tunnel, its address (reader thread → GUI)
    tunnel_ended = Signal(object, int)  # tunnel, exit code (reader thread → GUI)

    def __init__(self):
        super().__init__()
        self.log: deque[str] = deque(maxlen=LOG_LINES)
        self.tunnel: tn.Tunnel | None = None
        self.public_url = ""


class RemoteMixin(MainWindowHost):
    """📱 The phone remote — off unless switched on."""

    def remote_hub(self) -> RemoteHub:
        hub = getattr(self, "remote_bridge", None)
        if hub is None:
            hub = RemoteHub()
            hub.command.connect(lambda cmd, arg: self._on_remote_command(cmd, arg))
            hub.remote_event.connect(self._on_remote_event)
            hub.tunnel_url.connect(lambda t, url: self._on_remote_tunnel_url(t, url))
            hub.tunnel_ended.connect(lambda t, code: self._on_remote_tunnel_ended(t, code))
            self.remote_bridge = hub
        return hub

    def remote_log(self) -> list[str]:
        return list(self.remote_hub().log)

    def _on_remote_event(self, kind: str, ip: str, detail: str):
        text = i18n.t(EVENT_TEXT.get(kind, "%(ip)s %(detail)s")) % {
            "ip": ip, "detail": detail}
        line = f"{time.strftime('%H:%M:%S')}  {text}"
        hub = self.remote_hub()
        hub.log.append(line)
        hub.line.emit(line)

    def remote_status(self) -> dict:
        """What the 📱 window shows: running or not, where, with which PIN."""
        srv = self.remote
        port = srv.port if srv is not None else int(
            self._settings.get("remote_port", rs.DEFAULT_PORT))
        hub = self.remote_hub()
        public = [hub.public_url] if hub.public_url else []
        return {"running": srv is not None, "port": port,
                "pin": str(self._settings.get("remote_pin") or ""),
                "mode": self.remote_mode(), "public": hub.public_url,
                # Connecting: the address may not work yet, so no code.
                "waiting": hub.tunnel is not None and not hub.public_url,
                "urls": public + remote_urls(port)}

    def remote_mode(self) -> str:
        mode = self._settings.get("remote_mode")
        return mode if mode in MODES else MODES[0]

    def set_remote_mode(self, mode: str):
        """Remembered across runs; a running server restarts the new way."""
        if mode not in MODES or mode == self.remote_mode():
            return
        self._settings["remote_mode"] = mode
        save_settings(self._settings)
        self._apply_remote(restart=True)

    def set_remote_running(self, on: bool):
        """The 📱 window's Start / Stop — for this run of the app only: closing
        it stops the server, and the next launch starts without one."""
        self.remote_wanted = bool(on)
        self._apply_remote()

    def new_remote_pin(self):
        """A new PIN at once — a running server takes it without a restart."""
        pin = rs.new_pin(self._remote_pin_digits())
        self._settings["remote_pin"] = pin
        save_settings(self._settings)
        if self.remote is not None:
            self.remote.set_pin(pin)
        self.remote_hub().changed.emit()

    def _apply_remote(self, restart: bool = False):
        """Start or stop the server to match the 📱 window's Start / Stop."""
        want = bool(getattr(self, "remote_wanted", False))
        if self.remote is not None and (restart or not want):
            self._stop_remote()
        if want and self.remote is None:
            self._start_remote()
        self._sync_remote_badge()
        self.remote_hub().changed.emit()

    def _sync_remote_badge(self):
        """📱 A green Remote pill at the right of the status bar while the
        server runs — on either side of the desk, so it is never forgotten."""
        badge = getattr(self, "remote_badge", None)
        if badge is None:
            # "Remote", not "LIVE": the 🎛 controller badge sits next to it.
            badge = QPushButton(i18n.t("📱 Remote"))
            badge.setToolTip("The phone remote's server is running — "
                             "click to open or close its window.")
            badge.setStyleSheet("background:#2e7d32; color:white; font-weight:bold; "
                                "border:none; border-radius:8px; padding:1px 8px; "
                                "margin:2px 4px;")
            badge.setCursor(Qt.CursorShape.PointingHandCursor)
            badge.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            badge.clicked.connect(self._toggle_remote_window)
            # First of the permanent widgets: the ⛶ clock keeps the far right.
            self.statusBar().insertPermanentWidget(0, badge)
            self.remote_badge = badge
        badge.setVisible(self.remote is not None)

    def _remote_pin_digits(self) -> int:
        return rs.TUNNEL_PIN_DIGITS if self.remote_mode() == "tunnel" else rs.PIN_DIGITS

    def _start_remote(self):
        pin = str(self._settings.get("remote_pin") or "")
        digits = self._remote_pin_digits()
        if len(pin) < digits:     # none yet, or a Wi-Fi PIN too short for the internet
            pin = rs.new_pin(digits)
            self._settings["remote_pin"] = pin
            save_settings(self._settings)
        hub = self.remote_hub()
        srv = rs.RemoteServer(
            pin, hub.command.emit,
            port=int(self._settings.get("remote_port", rs.DEFAULT_PORT)),
            labels={**{k: i18n.t(v) for k, v in DEFAULT_LABELS.items()},
                    "lang": i18n.active_language()},
            on_event=hub.remote_event.emit)
        try:
            srv.start()
        except OSError as exc:
            log.error("📱 Phone remote could not start\n"
                      "port: %s\n"
                      "error: %s", srv.port, exc)
            self._on_remote_event("failed", "", str(exc))
            self.statusBar().showMessage(
                i18n.t("📱 The phone remote could not start: %s") % exc)
            return
        self.remote = srv
        self.remote_timer = QTimer(self)
        self.remote_timer.setInterval(PUBLISH_MS)
        self.remote_timer.timeout.connect(self._publish_remote)
        self.remote_timer.start()
        self._publish_remote()
        if self.remote_mode() == "tunnel":
            self._start_remote_tunnel(srv.port)
        urls = remote_urls(srv.port)
        # i18n: data — the address and the PIN go in as they are
        self.statusBar().showMessage(
            i18n.t("📱 Phone remote on — open %s on the phone, PIN %s")
            % (urls[0] if urls else f"port {srv.port}", pin))

    def _stop_remote(self):
        if self.remote_timer is not None:
            self.remote_timer.stop()
            self.remote_timer.deleteLater()   # a child of the window
            self.remote_timer = None
        hub = self.remote_hub()
        t, hub.tunnel = hub.tunnel, None
        hub.public_url = ""
        if t is not None:
            t.stop()
        srv, self.remote = self.remote, None
        if srv is not None:
            srv.stop()

    def _start_remote_tunnel(self, port: int):
        hub = self.remote_hub()
        binary = tn.find_cloudflared()
        if binary is None:
            self._on_remote_event("no_tunnel", "", "")
            return
        t = tn.Tunnel(binary, port,
                      on_url=lambda url: hub.tunnel_url.emit(t, url),
                      on_line=lambda text: log.debug("🌐 %s", text),
                      on_exit=lambda code: hub.tunnel_ended.emit(t, code))
        try:
            t.start()
        except OSError as exc:
            self._on_remote_event("tunnel_failed", "", str(exc))
            return
        hub.tunnel = t
        self._on_remote_event("tunnel_wait", "", "")

    def _on_remote_tunnel_url(self, t, url: str):
        hub = self.remote_hub()
        if t is hub.tunnel:
            hub.public_url = url
            if self.remote is not None:
                self.remote.set_tunnel(url)
            self._on_remote_event("tunnel_up", "", url)
            hub.changed.emit()

    def _on_remote_tunnel_ended(self, t, code: int):
        """cloudflared gave up on its own — after a stop the tunnel is gone already."""
        hub = self.remote_hub()
        if t is hub.tunnel:
            hub.tunnel = None
            hub.public_url = ""
            if self.remote is not None:
                self.remote.set_tunnel("")
            self._on_remote_event("tunnel_down", "", str(code))
            hub.changed.emit()

    def start_remote_server(self, over=None):
        """⚙ Settings' 📱 Start Server: the server on, its window on top."""
        if self.remote is None:
            self.set_remote_running(True)
        return self._open_remote_window(over)

    def _toggle_remote_window(self):
        """📱 The badge: opens the server's window, or closes it while open."""
        dlg = getattr(self, "remote_dlg", None)
        if dlg is not None and dlg.isVisible():
            dlg.close()
            return
        self._open_remote_window()

    def _open_remote_window(self, over=None):
        """📱 The server's window: Start / Stop, the QR code, the log.

        `over` is a modal dialog it is opened from (⚙ Settings): the window is
        then that dialog's own, or the modal one would keep every click from
        it — and it goes when that dialog does."""
        from player.dialogs.remote_dialog import RemoteDialog
        if over is not None:
            dlg = RemoteDialog(self, parent=over)
            dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dlg.show()
            return dlg
        dlg = getattr(self, "remote_dlg", None)
        if dlg is None:
            dlg = RemoteDialog(self, parent=self)
            self.remote_dlg = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        return dlg

    def _publish_remote(self):
        if self.remote is not None:
            self.remote.publish(self._remote_state())

    def _remote_state(self) -> dict:
        """What the phone shows: the presenter's view of the desk, plus the
        pads of the cartwall page that is up."""
        desk = self._acting_desk()
        dance, title, times, upcoming, _last = self.presenter_state()
        played, left, ending, fraction = times
        voices = self.cart_voices
        pads = [{"id": pad_id(key, pad),
                 "label": pad.label or pc.default_label(pad.path),
                 "colour": pad.colour,
                 "live": bool(voices is not None and voices.is_playing(key))}
                for key, pad in shown_pads(self.cartwall)]
        return {"dance": dance, "title": title, "played": played, "left": left,
                "ending": bool(ending), "fraction": float(fraction),
                "next": [list(x) for x in upcoming],
                "playing": not desk._is_player_stopped(),
                "announce": self._remote_announce(),
                "advance": bool(desk._playing_advance()),
                "volume": float(self._mix.base),
                "xfade": self._remote_xfade(),
                "pads": pads}

    def _list_off_the_panel(self):
        """The list that plays while the panel shows another one: the phone
        reads and switches that list's own values. None when it is on the
        panel, whose switches then do it."""
        playing = self._engine_list()
        return None if playing is self._panel_list() else playing

    def _remote_announce(self) -> bool:
        """🔈 of the list that plays."""
        desk = self._acting_desk()
        playing = self._list_off_the_panel()
        return bool(desk.play_panel.announce_next() if playing is None
                    else desk._list_vals(playing)["announce"])

    def _remote_switch_announce(self):
        """🔈 from the phone, on the list that plays, as `_remote_switch_advance`.
        On the panel it is the panel's own switch: remembered, and its options
        follow, exactly as when it is flipped on the desk."""
        desk = self._acting_desk()
        playing = self._list_off_the_panel()
        if playing is None:
            desk.play_panel.announce_check.click()
        else:
            vals = desk._list_vals(playing)
            vals.set("announce", not vals["announce"])
            self._autosave_playlist()

    def _remote_xfade(self) -> bool | None:
        """🔀 of the list that plays; None where its titles cannot cross (✋,
        or a pause between them): the desk hides the row then."""
        desk = self._acting_desk()
        playing = self._list_off_the_panel()
        vals = (desk.play_panel.play_set() if playing is None
                else desk._list_vals(playing))
        if not desk._playing_advance() or not vals["pause_off"]:
            return None
        return bool(vals["xfade_on"])

    def _remote_switch_xfade(self):
        """🔀 from the phone, on the list that plays, as `_remote_switch_advance`."""
        desk = self._acting_desk()
        playing = self._list_off_the_panel()
        if playing is None:
            desk.play_panel.xfade_check.click()
        else:
            vals = desk._list_vals(playing)
            vals.set("xfade_on", not vals["xfade_on"])
            self._autosave_playlist()

    def _remote_switch_advance(self):
        """⏭/✋ from the phone switches the list that plays: the phone runs
        the evening and cannot see which list the desk has selected. Shown
        on the panel, it is the panel's click (✋ Manual takes the
        announcement along); otherwise that list's own corner switch, and the
        desk's panel stays on the list selected there."""
        desk = self._acting_desk()
        playing = self._list_off_the_panel()
        if playing is None:
            desk.play_panel.advance_check.click()
        else:
            desk._set_deck_advance(playing, not desk._deck_advance(playing))

    def _on_remote_command(self, cmd: str, arg):
        """A button on the phone — the same action as on the desk."""
        log.info("%s", command_log_line(cmd, arg))
        run = self._remote_actions(arg).get(cmd)
        if run is not None:
            run()
        self._publish_remote()

    def _remote_actions(self, arg) -> dict:
        """Every phone button by its command, ready to run with what it sent."""
        desk = self._acting_desk()
        return {
            "toggle": self._presenter_play_pause,
            "next": desk._on_player_next,
            "prev": lambda: desk._preview_skip(-1),
            "fade": desk._fade_out_now,
            "hold": desk._fade_and_hold,
            "announce": self._remote_switch_announce,
            "advance": self._remote_switch_advance,
            "xfade": self._remote_switch_xfade,
            "jump": lambda: self._remote_jump(arg),
            "seek": lambda: self._remote_seek(arg),
            "volume": lambda: self._remote_volume(arg),
            "stop_pads": self._on_cart_stop_all,
            "pad": lambda: self._remote_pad(arg),
        }

    def _remote_jump(self, arg):
        if isinstance(arg, tuple):    # (index, title)
            self._play_upcoming(*arg)

    def _remote_seek(self, arg):
        if isinstance(arg, (int, float)):    # the server sends a float
            self._seek_fraction(arg)

    def _remote_volume(self, arg):
        desk = self._acting_desk()
        if isinstance(arg, (int, float)):    # the server sends a float
            desk._set_base_volume(float(arg))

    def _remote_pad(self, arg):
        # What the phone shows may be seconds old: a page turned or a pad
        # changed since must not fire another one.
        for key, pad in shown_pads(self.cartwall):
            if pad_id(key, pad) == arg:
                self.cartwall.play_pad(key)
                return

    def _play_upcoming(self, index: int, title: str):
        """📱 A title tapped in the phone's "next" list, and confirmed there:
        it plays now while the running one fades out. Found again by its place
        and checked by its name — a list that moved on starts nothing."""
        desk = self._acting_desk()
        rows = self._upcoming_rows(index + 1) if index >= 0 else []
        if not 0 <= index < len(rows) or rows[index][2].stem != title:
            # The phone's own text: no line breaks of its own into the log.
            shown = "".join(ch if ch.isprintable() else " " for ch in title)
            log.info("📱 Remote: the tapped title is no longer next\n"
                     "title: %s", shown)
            return
        table, row, path = rows[index]
        desk.announcer.stop()   # it was about the title that was next
        if desk._crossfade_jump(table, row, path):
            return
        # Nothing running to fade out — stopped, or the pause between dances:
        # as a click on its ▶.
        table.on_play_click(row, path)
        table.scroll_row_into_play_view(row)


def remote_urls(port: int) -> list[str]:
    """What to type on the phone, one per network this PC is on."""
    return [f"http://{a}:{port}" for a in rs.lan_addresses()]


def qr_url(url: str, pin: str) -> str:
    """The address the QR code holds: the page, logged in with the PIN.
    After the "#", so the browser keeps it to itself (see remote_page)."""
    return f"{url}/#pin={pin}"
