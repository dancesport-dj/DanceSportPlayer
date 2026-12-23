"""🎛 Hardware controller, desk side: open the device, read it, obey it.

A MIDI controller (Korg nanoKONTROL2, a Traktor in MIDI mode, …) or a HID one
(a Traktor in its native mode) drives the very actions the 📱 phone remote
does, through the same `_on_remote_command`, plus the music and cartwall
volumes. Which
knob does what is the profile in the settings (planner.playing.controller); the
🎛 Controller window picks the device, loads a profile and learns bindings.

Reading happens on the MIDI backend's or the HID reader's thread; every
reading crosses to the GUI thread through `_ControllerHub.control` before
anything is done with it. A device that is not plugged in at launch is looked for every few
seconds, so the controller can come out of the bag after the app is up.
"""
import contextlib
import logging
import threading
from functools import partial
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QMimeData, QObject, QPointF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDropEvent, QKeyEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QDialog, QPushButton

from planner import i18n
from planner.playing import cartwall as pc
from planner.playing import controller as pctl
from planner.playing import equalizer as eqs
from player.widgets.eq_card import EqCardController
from player.widgets.player_parts import SKIP_MS
from shared.audio.playback import eq_available
from shared.controllers import hid_input, midi_input
from shared.stores import save_settings
from shared.widgets import show_toast

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.controller")

RETRY_MS = 3000
# The desk keys that repeat while held: a level or tempo step is a glide.
GLIDING = ("vol_up", "vol_down", "cart_vol_up", "cart_vol_down",
            "tempo_up", "tempo_down")


class ControllerHub(QObject):
    """Carries readings from the input thread onto the GUI thread, and tells
    the 🎛 window news."""

    control = Signal(str, float)        # control, value 0…1
    changed = Signal()                  # connected, disconnected, new profile
    found = Signal(str, bool)           # the tick's look: device, in the list?
    opened = Signal(str, object, str)   # a HID re-plug: device, HidInput or None, why
    badge: QPushButton | None = None    # the status bar's 🎛 pill (MainWindow)
    probe: threading.Thread | None = None  # the thread taking that look


def _look_for(hub, kind: str, device: str, on_report=None):
    """The probe thread: is `device` in the system's list? A slow driver
    holds up only this thread, never the GUI thread the fades and cuts of
    the music run on. A HID device that is back is opened here too, with
    `on_report` — enumerating and opening it takes about 250 ms."""
    if kind == "hid":
        found = any(ident == device for ident, _name in hid_input.list_devices(True))
        if found and on_report is not None:
            try:
                dev, why = hid_input.HidInput(device, on_report), ""
            except OSError as exc:
                dev, why = None, str(exc)
            try:
                hub.opened.emit(device, dev, why)
            except RuntimeError:    # the window closed while it opened
                if dev is not None:
                    dev.close()
            return
    else:
        found = device in midi_input.list_inputs()
    with contextlib.suppress(RuntimeError):    # the window closed while it looked
        hub.found.emit(device, found)


def controller_devices(all_hid: bool = False) -> list[tuple[str, str, str]]:
    """(kind, id, name) for every input plugged in now — MIDI first."""
    out = [("midi", name, name) for name in midi_input.list_inputs() if name]
    out += [("hid", ident, f"{name} (HID)")
            for ident, name in hid_input.list_devices(all_hid)]
    return out


class ControllerMixin(MainWindowHost):
    """🎛 A hardware controller — none unless one is chosen."""

    def _init_controller(self):
        self.ctl_hub = ControllerHub()
        self.ctl_hub.control.connect(self._on_controller_control)
        self.ctl_hub.found.connect(self._on_controller_found)
        self.ctl_hub.opened.connect(self._on_controller_opened)
        self.ctl_input = None
        self.ctl_error = ""
        self.ctl_listener = None
        cfg = self.controller_config()
        self.ctl_map = pctl.ControllerMap(cfg["bindings"])
        # Ticks while a device is chosen: retries it while it is missing,
        # watches for an unplug while it is connected.
        self.ctl_retry = QTimer(self)
        self.ctl_retry.setInterval(RETRY_MS)
        self.ctl_retry.timeout.connect(self._controller_tick)
        self._connect_controller()

    def controller_hub(self) -> ControllerHub:
        return self.ctl_hub

    def controller_config(self) -> dict:
        """The saved choice: {"kind", "device", "profile", "bindings"}."""
        raw = self._settings.get("controller")
        raw = raw if isinstance(raw, dict) else {}
        return {"kind": raw.get("kind") if raw.get("kind") in ("midi", "hid") else "",
                "device": str(raw.get("device") or ""),
                "profile": str(raw.get("profile") or ""),
                "bindings": pctl.clean_bindings(raw.get("bindings"))}

    def set_controller_config(self, cfg: dict):
        """Save a new choice and reconnect to it."""
        cfg = {"kind": cfg.get("kind", ""), "device": cfg.get("device", ""),
               "profile": cfg.get("profile", ""),
               "bindings": pctl.clean_bindings(cfg.get("bindings"))}
        old = self.controller_config()
        self._settings["controller"] = cfg
        save_settings(self._settings)
        self.ctl_map = pctl.ControllerMap(cfg["bindings"])
        if (self.ctl_input is not None
                and (old["kind"], old["device"]) == (cfg["kind"], cfg["device"])):
            return   # a mapping edit: the open device stays open (#64)
        self._disconnect_controller()
        self._connect_controller()

    def controller_status(self) -> tuple[bool, str]:
        """(connected, what to show) for the 🎛 window."""
        if self.ctl_input is not None:
            return True, self.controller_config()["device"]
        return False, self.ctl_error

    def open_controller_window(self, over=None):
        """🎛 The controller's window: device, profile, learn.

        `over` is a modal dialog it is opened from (⚙ Settings): the window is
        then that dialog's own, as with the 📱 remote's window."""
        from player.dialogs.controller_dialog import ControllerDialog
        if over is not None:
            dlg = ControllerDialog(self, parent=over)
            dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dlg.show()
            return dlg
        dlg = getattr(self, "controller_dlg", None)
        if dlg is None:
            dlg = ControllerDialog(self, parent=self)
            self.controller_dlg = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        return dlg

    def _sync_controller_badge(self):
        """🎛 A green pill at the right of the status bar while the
        controller is connected — like the 📱 Remote one, so the desk sees the
        nanoKONTROL2 is there to be used. A click opens its window."""
        hub = self.ctl_hub
        if hub.badge is None:
            badge = QPushButton()
            badge.setToolTip("The hardware controller is connected — "
                             "click for its window.")
            badge.setStyleSheet("background:#2e7d32; color:white; font-weight:bold; "
                                "border:none; border-radius:8px; padding:1px 8px; "
                                "margin:2px 4px;")
            badge.setCursor(Qt.CursorShape.PointingHandCursor)
            badge.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            badge.clicked.connect(lambda: self.open_controller_window())
            # First of the permanent widgets: the ⛶ clock keeps the far right.
            self.statusBar().insertPermanentWidget(0, badge)
            hub.badge = badge
        connected, device = self.controller_status()
        # i18n: data — the device's own name
        hub.badge.setText(f"🎛 {device}")
        hub.badge.setAccessibleName(f"{i18n.t('🎛  Controller')} {device}")
        hub.badge.setVisible(connected)

    def set_controller_listener(self, listener):
        """Learn: every reading goes to `listener(control, value)` instead of
        the desk while one is set. None hands them back to the desk."""
        self.ctl_listener = listener

    def _connect_controller(self):
        cfg = self.controller_config()
        if not cfg["device"]:
            self.ctl_retry.stop()
            return
        if self.ctl_input is not None:
            return
        hub = self.ctl_hub
        try:
            if cfg["kind"] == "hid":
                dev = hid_input.HidInput(cfg["device"], self._hid_report_handler())
            else:
                dev = midi_input.MidiInput(
                    cfg["device"],
                    lambda s, a, b: self._emit_midi(hub, s, a, b))
        except OSError as exc:
            self._controller_failed(cfg["device"], str(exc))
            return
        self._controller_adopt(dev)

    def _controller_failed(self, device: str, why: str):
        if self.ctl_error != why:
            log.info("🎛 Controller not connected\n"
                     "device: %s\n"
                     "reason: %s", device, why)
        self.ctl_error = why
        if not self.ctl_retry.isActive():
            self.ctl_retry.start()
        self.ctl_hub.changed.emit()

    def _controller_adopt(self, dev):
        cfg = self.controller_config()
        self.ctl_input = dev
        self.ctl_error = ""
        self.ctl_retry.start()
        log.info("🎛 Controller connected\n"
                 "device: %s\n"
                 "profile: %s\n"
                 "bindings: %d", cfg["device"], cfg["profile"] or "-",
                 len(cfg["bindings"]))
        self.ctl_hub.changed.emit()

    def _on_controller_opened(self, device: str, dev, why: str):
        """A HID device the probe thread opened on its re-plug (dev None:
        it is in the list but would not open, `why`)."""
        cfg = self.controller_config()
        if (device != cfg["device"] or not self.ctl_retry.isActive()
                or self.ctl_input is not None):
            if dev is not None:     # another device chosen meanwhile, or shut down
                dev.close()
            return
        if dev is None:
            self._controller_failed(device, why)
        else:
            self._controller_adopt(dev)

    def _controller_tick(self):
        """No backend tells of a USB unplug (winmm only reports data), so
        the system's device list is read: a connected device that has left
        it is let go, a missing one is opened once it is back. The list is
        read on a thread of its own, which also opens a HID device that is
        back; the GUI thread opens only a MIDI one, and closes."""
        hub = self.ctl_hub
        if hub.probe is not None and hub.probe.is_alive():
            return
        cfg = self.controller_config()
        if cfg["kind"] == "hid" and self.ctl_input is not None:
            # Its reader ends on the read error an unplug brings: free to ask.
            # (Only a HidInput has `alive`; the kind says this is one.)
            self._on_controller_found(cfg["device"], getattr(self.ctl_input, "alive", True))
            return
        on_report = None
        if cfg["kind"] == "hid":
            # Missing: the probe opens it once it is back, with a reader
            # that starts from a clean slate.
            on_report = self._hid_report_handler()
        hub.probe = threading.Thread(target=_look_for, name="controller-probe",
                                     args=(hub, cfg["kind"], cfg["device"], on_report),
                                     daemon=True)
        hub.probe.start()

    def _on_controller_found(self, device: str, found: bool):
        cfg = self.controller_config()
        if device != cfg["device"] or not self.ctl_retry.isActive():
            return      # another device chosen meanwhile, or shut down
        if found:
            self._connect_controller()
            return
        if self.ctl_input is not None:
            log.info("🎛 Controller unplugged\n"
                     "device: %s", device)
            self._disconnect_controller()
            self.ctl_retry.start()
        if not self.ctl_error:     # keep the reason the last open gave
            self.ctl_error = f"Controller not found: {device}"
            self.ctl_hub.changed.emit()

    def _disconnect_controller(self):
        dev, self.ctl_input = self.ctl_input, None
        if dev is not None:
            dev.close()
            log.info("🎛 Controller disconnected\n"
                     "device: %s", dev.name)
        self.ctl_retry.stop()
        self.ctl_hub.changed.emit()

    def _controller_shutdown(self):
        self.ctl_listener = None
        self._disconnect_controller()

    @staticmethod
    def _emit_midi(hub, status, data1, data2):
        """The MIDI backend's thread: name the control and cross to the GUI thread."""
        hit = pctl.midi_control(status, data1, data2)
        if hit is not None:
            hub.control.emit(*hit)

    def _hid_report_handler(self):
        """The `on_report` of one HID open, run on its reader's thread: diffs
        each report against the last one of that id. The last reports are
        this open's own: a map shared by every open took a report the old
        reader still delivered as the new device's resting state, and the GUI
        thread swapped it under a reader mid-report."""
        last: dict[int, bytes] = {}
        hub = self.ctl_hub

        def on_report(report: bytes):
            if not report:
                return
            prev = last.get(report[0])
            last[report[0]] = report
            if prev is None:        # the first report is the resting state
                return
            for control, value in pctl.hid_controls(prev, report):
                hub.control.emit(control, value)
        return on_report

    def _on_controller_control(self, control: str, value: float):
        if self.ctl_listener is not None:
            self.ctl_listener(control, value)
            return
        for action, val in self.ctl_map.feed(control, value):
            log.info("🎛 Controller: %s\n"
                     "control: %s", action, control)
            self._run_controller_action(action, val)

    def _run_controller_action(self, action: str, value: float):
        """One bound action — the phone remote's switch wherever it has one."""
        run = self._controller_actions(value).get(action)
        if run is None:
            run = self._controller_family_action(action, value)
        run()

    def _controller_actions(self, value: float) -> dict:
        """The actions bound by their whole name, ready to run with the
        control's value."""
        desk = self._acting_desk()
        step = pctl.VOLUME_STEP
        return {
            "volume": lambda: desk._set_base_volume(value),
            "vol_up": lambda: desk._set_base_volume(self._mix.base + step),
            "vol_down": lambda: desk._set_base_volume(self._mix.base - step),
            "cart_volume": lambda: self._set_cart_volume(value),
            "cart_vol_up": lambda: self._set_cart_volume(self._mix.cart + step),
            "cart_vol_down": lambda: self._set_cart_volume(self._mix.cart - step),
            "cart_page_prev": lambda: self._step_cart_page(-1),
            "cart_page_next": lambda: self._step_cart_page(1),
            "seek_start": lambda: self._on_big_player(lambda p: p.seek_to_start()),
            "seek_back": lambda: self._on_big_player(lambda p: p.skip(-SKIP_MS)),
            "seek_fwd": lambda: self._on_big_player(lambda p: p.skip(SKIP_MS)),
            "loop": lambda: self._on_big_player(lambda p: p.toggle_loop()),
            "to_pause": lambda: self._on_big_player(lambda p: p.jump_to_pause()),
            "extend_pause": lambda: self._on_big_player(lambda p: p.extend_pause()),
            "tempo": lambda: self._on_big_player(
                lambda p: p.set_tempo_from_knob(pctl.knob_offset(value))),
            "tempo_reset": lambda: self._on_big_player(lambda p: p.reset_tempo()),
            "tempo_up": lambda: self._on_big_player(lambda p: p.step_tempo(True)),
            "tempo_down": lambda: self._on_big_player(lambda p: p.step_tempo(False)),
            "tempo_pin": lambda: self._on_big_player(lambda p: p.toggle_tempo_pin()),
            "tso": lambda: self._on_big_player(lambda p: p.toggle_tso()),
            "gemuetlich": lambda: self._on_big_player(lambda p: p.toggle_gemuetlich()),
            # The panel's − / +: the length is saved and the running title's
            # limit moves, as for a click.
            "len_down": lambda: desk.play_panel.len_minus.click(),
            "len_up": lambda: desk.play_panel.len_plus.click(),
            # Full → duck → mute → full, like the card's button.
            "duck": lambda: desk._cycle_desk_duck(),
            "xfade_now": lambda: desk._crossfade_now(),
            "stop_all": lambda: self._stop_all_sound(),
            "lib": lambda: self._focus_library(),
            **{band: (lambda n=n: self._eq_from_knob(n, value))
               for band, n in pctl.EQ_BANDS.items()},
        }

    def _controller_family_action(self, action: str, value: float):
        """The actions bound by a family name with a number or a direction
        after it; anything else is a phone button."""
        if action.startswith(("cart_browse", "cart_pick")):
            return lambda: self._cart_pick_action(action, value)
        if action.startswith("pad:"):
            return lambda: self._fire_controller_pad(int(action[4:]) - 1)
        if action.startswith("cart_page:"):
            return lambda: self._show_cart_page(int(action[10:]) - 1)
        if action.startswith(("deck:", "wish:")):
            kind, n = action.split(":")
            return lambda: self._focus_list(kind, int(n))
        if action.startswith(("browse", "pick_")):
            return lambda: self._browse_action(action, value)
        return lambda: self._on_remote_command(action, None)

    def _step_cart_page(self, step: int):
        if self.cartwall is not None:
            self.cartwall.step_page(step)

    def _show_cart_page(self, index: int):
        if self.cartwall is not None:
            self.cartwall.show_page(index)

    def _on_big_player(self, do):
        """`do(player)` when the big player is open; nothing otherwise."""
        desk = self._acting_desk()
        if desk._big_player is not None:
            do(desk._big_player)

    # ── ⌨ Desk keys ──────────────────────────────────────────────────────────

    def _init_desk_keys(self):
        """One shortcut per KEY_ACTION, on all its keys, from anywhere in the window: the
        keyboard's way into what the 📱 phone and the 🎛 controller run, and
        so a Stream Deck's or a macro keypad's.

        Auto-repeat OFF, which QShortcut has ON by default: held a moment too
        long, a key repeats at the system rate and every repeat of ⏭ throws
        another title away. Only the volume and tempo steps are meant to glide."""
        self.desk_keys = {}
        for action in pctl.KEY_ACTIONS:
            sc = QShortcut(self)
            sc.setAutoRepeat(action in GLIDING)
            if action == "stop_all":
                # The emergency key works from the floating 🎛 wall and the
                # presenter too, as the pad keys do: the wrong pad has
                # just been fired there.
                sc.setContext(Qt.ShortcutContext.ApplicationShortcut)
            sc.activated.connect(partial(self._on_desk_key, action))
            self.desk_keys[action] = sc
        self._apply_desk_keys()

    def _apply_desk_keys(self):
        for action, keys in pctl.desk_keys(self._settings.get("desk_keys")).items():
            self.desk_keys[action].setKeys([QKeySequence(k) for k in keys])
        gemuetlich = " / ".join(
            pctl.key_text(k) for k in
            pctl.desk_keys(self._settings.get("desk_keys"))["gemuetlich"])
        for desk in self.desks:   # 🛋 each card's tooltip names the key it has now
            if desk._big_player is not None:
                desk._big_player.set_gemuetlich_key(gemuetlich)

    def _set_desk_keys(self, keys: dict):
        """Save new desk keys (only those off the defaults) and put them on."""
        keys = pctl.desk_keys(keys)
        self._settings["desk_keys"] = {
            a: k for a, k in keys.items() if k != [pctl.KEY_DEFAULTS.get(a, "")]}
        save_settings(self._settings)
        self._apply_desk_keys()
        log.info("⌨ Desk keys saved\n"
                 "bound: %d", sum(len(k) for k in keys.values()))

    def open_desk_keys_window(self, over=None, tab=0):
        """⌨ The Keys window — desk keys and the 🎛 wall's in one — modal over
        ⚙ Settings, the F1 sheet or the wall. `tab` 1 opens on the wall's."""
        from player.dialogs.desk_keys_dialog import KeysDialog
        wall = self.cartwall
        dlg = KeysDialog(pctl.desk_keys(self._settings.get("desk_keys")),
                         (wall.grid(), wall.pages(), wall.slot_keys()),
                         parent=over if over is not None else self, tab=tab)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._set_desk_keys(dlg.desk_keys())
            wall.apply_keys(dlg.pad_keys(), dlg.slot_keys())
        dlg.deleteLater()

    def _on_desk_key(self, action: str):
        log.info("⌨ Desk key: %s", action)
        self._run_controller_action(action, 1.0)

    def _fire_controller_pad(self, slot: int):
        """Pad n is the n-th cell of the cartwall page on screen, row by row —
        the same place Ctrl+n fires, so a hole on the page stays a hole."""
        wall = self.cartwall
        if wall is None:
            return
        cells = list(pc.cells_in_order(wall.grid()))
        page = wall.current_page()
        pages = wall.pages()
        if not (0 <= slot < len(cells) and 0 <= page < len(pages)):
            return
        if cells[slot] in pages[page].pads:
            wall.play_pad((page, *cells[slot]))

    def _eq_from_knob(self, band: int, value: float):
        """🎚 A knob on one gain of the music's EQ: heard at once, saved once
        the knob rests, the open 🎚 card following it. Only while the EQ is
        on: switching it on may ask about the tempo (shared.audio.eq_question),
        and a question is no thing to pop up under a knob mid-heat."""
        ctl = self.findChild(EqCardController)
        if ctl is None:
            return
        cfg = eqs.eq_of(self._settings, "music")
        if not (eq_available() and eqs.tapped(cfg)):
            show_toast(self, i18n.t("🎚  The music EQ is off: switch it on in "
                                    "the 🎚 card first."), 3000, error=True)
            return
        gain = pctl.eq_gain(value)
        if cfg["bands"][band]["gain"] == gain:
            return
        cfg = eqs.with_gain(cfg, band, gain)
        ctl.apply({"equalizer": eqs.with_eq(self._settings, "music", cfg)["equalizer"]})
        if ctl.card is not None and ctl.card.isVisible():
            ctl.card.panels["music"].set_cfg(cfg)
        dlg = getattr(self, "settings_dlg", None)
        if dlg is not None:
            dlg.follow_eq_gain("music", band, gain)

    def _cart_pick_action(self, action: str, value: float):
        """🔄 The cartwall cursor: the endless knob or ◀ ▶ move it from pad
        to pad, the push plays the pad under it."""
        wall = self.cartwall
        if wall is None:
            return
        if action == "cart_pick":
            wall.play_pick()
            return
        steps = (pctl.encoder_steps(value) if action == "cart_browse"
                 else -1 if action == "cart_browse_prev" else 1)
        if steps:
            wall.move_pick(steps)

    # ── 🔄 Browsing a list ───────────────────────────────────────────────────

    def _browse_action(self, action: str, value: float):
        """⬆ ⬇ and the endless knob move the selection and ▶ plays it: the
        arrow keys and Enter, sent to the list, so each list does what the
        keyboard does there. Not Space: in Playing mode the window keeps it
        for play / pause in the list playing. ➕ and ⭐ put the selected title
        at the end of the active playlist or the wishlist, as if it were
        dragged there."""
        t = self._browse_list()
        if action == "pick_play":
            self._send_key(t, Qt.Key.Key_Return)
        elif action.startswith("pick_"):
            self._pick_to(t, wish=action == "pick_wish")
        else:
            steps = (pctl.encoder_steps(value) if action == "browse"
                     else -1 if action == "browse_up" else 1)
            key = Qt.Key.Key_Down if steps > 0 else Qt.Key.Key_Up
            for _ in range(abs(steps)):
                self._send_key(t, key)

    def _browse_list(self):
        """The list holding the keyboard (a deck, a wishlist, the 📚 library),
        else the active one, which takes the keyboard now."""
        w = self.focusWidget()
        if w is self.lib_browser.table or w in self._deckset.all_tables:
            return w
        t = self.focused_table
        t.setFocus(Qt.FocusReason.ShortcutFocusReason)
        return t

    @staticmethod
    def _send_key(widget, key):
        QApplication.sendEvent(widget, QKeyEvent(QEvent.Type.KeyPress, key,
                                                 Qt.KeyboardModifier.NoModifier))

    def _pick_to(self, source, wish: bool):
        """The title selected in `source` dropped at the end of the active
        playlist, or of the wishlist focused last (the first if none was)."""
        if source is self.lib_browser.table:
            path = self.lib_browser.row_path(source.currentRow())
        else:
            _row, path = source.selected_song_row()
        if path is None:
            return
        if wish:
            last = self.focused_table
            target = last if last in self._deckset.wishlists else self._deckset.wishlists[0]
            self._show_wishlist(target)
        else:
            target = self._deckset.table
        if target is source:
            return
        log.info("🎛 Picked title\n"
                 "title: %s\n"
                 "to: %s", path, self.deck(target).default_name)
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(path))])
        # Below the last row: the end of the list.
        drop = QDropEvent(QPointF(5, target.viewport().height() + 10_000),
                          Qt.DropAction.CopyAction, mime,
                          Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
        target.dropEvent(drop)
        if not drop.isAccepted():
            # A planned draw takes a title only into a slot of its dance.
            show_toast(self, i18n.t("➕  This playlist takes a title only "
                                     "dragged onto a slot."), 3000, error=True)
