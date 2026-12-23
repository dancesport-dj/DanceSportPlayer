#!/usr/bin/env python3
"""What the user stories (tests/gui/test_story_*.py) share: a desk at the
start of an evening, the ways to say what a person hears, and a phone.

Not a test module itself: nothing here is collected.
"""

import http.client  # noqa: I001 - monkey_support must be imported before any app module
import hashlib
import json
import re
from collections.abc import Callable
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QDialogButtonBox,
    QFileDialog,
    QLabel,
    QPushButton,
    QRadioButton,
    QSpinBox,
)

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.monkey_support import ClickThrough, settle

from planner.playing import cartwall as pc
from planner.store import state_dir
from player.audio.on_air_note import NOTE
from player.widgets import play_mode_panel
from player.window import main_advance, main_play_tick, main_resume
from player.window.main_resume import EVENING
from shared.remote import guest_server, remote_server
from shared.remote.guest_page import DEVICE_ID_HEX, GUEST_CODE_HEADER, GUEST_DEVICE_HEADER
from shared.remote.remote_server import LimitedService


def loopback_start(server: LimitedService) -> None:
    """The real start, on 127.0.0.1 and a free port: the sandbox refuses
    every socket but the loopback ones, and the app binds all interfaces."""
    server.host, server.want_port = "127.0.0.1", 0
    LimitedService.start(server)


def clock_at(hour: int, minute: int):
    """A `datetime` whose now() is that time on the evening of the event; the
    hours before six are the night after it."""
    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 6, 21 if hour < 6 else 20, hour, minute, tzinfo=tz)
    return Frozen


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


class StoryDesk(ClickThrough):
    """A real MainWindow, worked and read the way the person at the desk does."""

    @contextmanager
    def servers_on_loopback(self):
        with mock.patch.object(remote_server.RemoteServer, "start", loopback_start), \
                mock.patch.object(guest_server.GuestServer, "start", loopback_start):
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

    # ── the evening ─────────────────────────────────────────────────────────

    def open_evening(self) -> list[int]:
        """A one-round 🏆 list, ▶ Playing on: the rows of its titles."""
        self.generate(rounds="1")
        self.click(self.win.mode_play_btn)
        return self.song_rows()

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

    @property
    def desk(self):
        return self.win.desks[0]

    @property
    def panel(self):
        return self.desk.play_panel

    @property
    def card(self):
        return self.desk._big_player

    def row_of(self, dance: str) -> int:
        return next(r for r in self.song_rows() if self.entry_at(r).dance == dance)

    def at_the_keyboard(self):
        """The main window in front, so that its shortcuts hear a key: closing
        a dialog gives the focus back on a real screen, not on this one."""
        self.win.activateWindow()
        self.until(self.win.isActiveWindow, "the main window does not come to the front")

    def switch(self, box, on: bool):
        """One of the panel's switches, clicked only when it stands wrong."""
        if box.isChecked() is not on:
            self.click(box)
        self.assertIs(box.isChecked(), on)

    def auto(self, on: bool):
        """⏭ Auto or ✋ Manual, on the list's own switch."""
        table = self.win._deckset.table
        if table.advance_get() is not on:
            self.click(table.advance_btn)
        self.assertIs(table.advance_get(), on)

    def type_length(self, text: str):
        """A double-click on the panel's big digits, and the length typed."""
        QTest.mouseDClick(self.panel.len_lbl, Qt.MouseButton.LeftButton)
        self.type_into(self.panel.len_edit, text)
        self.assertEqual(self.panel.len_lbl.text(), text)

    def stop_rule(self, kind: str):
        """⏹ Stop: never, this, count or time."""
        self.panel.stop_combo.setCurrentIndex(self.panel.stop_combo.findData(kind))

    def at_the_clock(self, hour: int, minute: int):
        """The wall clock the stop rule and the evening go by stands at that time."""
        for module in (play_mode_panel, main_play_tick, main_advance, main_resume):
            p = mock.patch.object(module, "datetime", clock_at(hour, minute))
            p.start()
            self.addCleanup(p.stop)

    # ── the pause between two titles ────────────────────────────────────────

    def pause_left(self) -> int:
        """The seconds the panel counts down, -1 with no pause running."""
        found = re.match(r"⏸  (\d+) s", self.panel.countdown_text)
        return int(found[1]) if found else -1

    def pause_after(self, row: int, secs: int = 30):
        """The list on ⏭ Auto with a pause of `secs`, and `row` has just ended."""
        self.auto(True)
        self.switch(self.panel.pause_check, True)
        self.panel.pause_spin.setValue(secs)
        self.start(row)
        self.click(self.card.topause_btn)
        self.until(lambda: self.pause_left() > 0, "☕ led to no pause")
        self.assertIsNone(self.on_air())

    def run_the_pause_out(self):
        self.desk._between.advance_at = 0.0
        self.desk._on_play_tick()

    # ── the end of the app ──────────────────────────────────────────────────

    def crash(self):
        """The app is gone from one moment to the next: the new start finds
        the files as they were on disk just then, with nothing in them that a
        proper close writes or tidies away."""
        for note in (NOTE, EVENING):
            self.assertTrue(note.flush(10))
        left = {p: p.read_bytes() for p in state_dir().glob("*.json")}

        def as_it_was():
            for p in state_dir().glob("*.json"):
                p.unlink()
            for p, raw in left.items():
                p.write_bytes(raw)
        self.desk.player.stop()   # or the close asks what to do with the title
        self.restart(as_it_was)

    # ── the cartwall ────────────────────────────────────────────────────────

    def load_pads(self, count: int) -> list[tuple]:
        """🎛 open, ✏ on, a click on the first empty pad and `count` samples
        chosen, ✏ off: the keys of the pads they landed on."""
        win, wall = self.win, self.win.cartwall
        if not win.cart_btn.isChecked():
            self.click(win.cart_btn)
        keys = [(wall.current_page(), *cell) for cell in pc.cells_in_order(wall.grid())][:count]
        samples = [str(p) for p in sorted(Path(self.settings["library_dir"]).rglob("*.mp3"))[:count]]
        self.click(wall.edit_btn)
        with mock.patch.object(QFileDialog, "getOpenFileNames", lambda *_a, **_kw: (samples, "")):
            self.click(wall.buttons[keys[0]])
        self.click(wall.edit_btn)
        self.assertEqual([Path(wall.pad_at(k).path).name for k in keys],
                         [Path(s).name for s in samples])
        return keys

    def edit_pad(self, op, key, edit):
        """✏ on, a right-click on the pad, ⚙ Settings…, `edit(dlg)`, OK, ✏ off."""
        wall = self.win.cartwall

        def act(dlg):
            edit(dlg)
            self.click(dlg.findChild(QDialogButtonBox).button(
                QDialogButtonBox.StandardButton.Ok))
        self.click(wall.edit_btn)
        op.answer(self.titled("Pad settings"), act)
        op.pick("⚙  Settings…")
        self.right_click_pad(key)
        self.until(lambda: not op.script, "the pad's settings never opened")
        self.click(wall.edit_btn)

    def right_click_pad(self, key):
        QTest.mouseClick(self.win.cartwall.buttons[key], Qt.MouseButton.RightButton)

    def queue_pad(self, key):
        """Ctrl + click: into the ▶ queue, or out of it."""
        QTest.mouseClick(self.win.cartwall.buttons[key], Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.ControlModifier)

    def tap(self, key):
        self.click(self.win.cartwall.buttons[key])

    def pad_level(self, key) -> float:
        """How loud the pad is on its output, 0 while it is silent."""
        voices = self.win.cart_voices
        voice = voices._voice_for(key)
        return voice.out.volume() if voice and self.running(voice.player) else 0.0

    # ── what the hall hears ─────────────────────────────────────────────────

    def until(self, cond, why: str | Callable[[], str], ms: int = 8000):
        """Waits for `cond` and fails with `why` (a function: read at the end,
        not before the wait). On settle(), which rides out
        a title that reaches its end while this waits (wait_until may not)."""
        for _ in range(ms // 10):
            if cond():
                return
            settle(10)
        self.assertTrue(cond(), why() if callable(why) else why)

    @staticmethod
    def running(player) -> bool:
        from PySide6.QtMultimedia import QMediaPlayer
        return player.playbackState() == QMediaPlayer.PlaybackState.PlayingState

    def on_air(self) -> Path | None:
        """The file the music player runs right now, None while it is silent."""
        player = self.desk.player
        return Path(player.source().toLocalFile()) if self.running(player) else None

    def start(self, row: int):
        """▶ on the row, and the title is heard."""
        self.play_row(row)
        self.heard(row)

    def heard(self, row: int, ms: int = 8000):
        path = Path(self.entry_at(row).path)
        self.until(lambda: self.on_air() == path and self.desk.player.duration() > 0,
                   f"{path.stem} is not playing", ms)

    def play_to(self, secs: float):
        """The playhead at `secs` of the title, as if it had played there."""
        self.desk.player.setPosition(int(secs * 1000))
        self.until(lambda: self.desk.player.position() >= secs * 1000 - 100,
                   f"the title never got to {secs} s")

    def play_out(self, left: float = 1.0):
        """The last `left` seconds of the title."""
        self.play_to(self.desk.player.duration() / 1000 - left)

    def level(self) -> float:
        """How loud the music is on its output, 0 to 1."""
        return self.desk.audio_out.volume()

    def answering(self, op, title: str, button: str, asked: list | None = None):
        """The next question titled `title` gets the button named `button`."""
        def press(box):
            if asked is not None:
                asked.append(box.text())
            self.click(next(b for b in box.buttons()
                            if b.text().replace("&", "") == button))
        op.answer(self.titled(title), press)
