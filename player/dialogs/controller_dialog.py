"""🎛 The hardware controller's window: which device, which profile, and what
each knob or button does — learned by pressing it.

Every change applies at once and is saved; there is nothing to confirm.
While a row is learning, the controller's readings go to this window instead
of the desk, so the press that teaches a button does not also fire it.
"""
import contextlib
import re
from pathlib import Path

from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from planner import i18n
from planner.config import APP_DIR
from planner.playing import controller as pctl
from planner.terms import rules_name
from player.window.main_controller import controller_devices
from shared import ask
from shared.plain_text import plain_label
from shared.widgets import name_by_tip

COL_ACTION, COL_CONTROL, COL_LEARN, COL_CLEAR = range(4)
# What Windows refuses in a file name; a ":" would even write into a
# hidden stream of another file.
NOT_IN_A_FILE_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def action_label(action: str) -> str:
    """An action as the window lists it, in the app's language."""
    if action.startswith("pad:"):
        return i18n.t("🎛  Cartwall pad %d") % int(action[4:])
    return rules_name(i18n.t(dict(pctl.ACTIONS)[action]))


def profile_dir() -> Path:
    """Where profiles are offered to load from and save to by default."""
    path = Path(APP_DIR) / "controllers"
    path.mkdir(parents=True, exist_ok=True)
    return path


class ControllerDialog(QDialog):
    """Non-modal; the main window keeps one and shows it again."""

    def __init__(self, host, parent=None):
        super().__init__(parent)
        self.host = host
        self.learning = None
        self.moved = {}     # action → the action Learn gave its control to
        self.swept = set()  # the CCs seen between 0 and 127: knobs, faders
        # A button just learned and still held: (action, button, the bindings
        # and moved notes before it). A second key meanwhile makes the pair.
        self.chord: tuple[str, str, dict, dict] | None = None
        self.held = {}      # the last reading of each control, for "Last:"
        self.setWindowTitle("🎛  Controller")
        self.setMinimumSize(560, 620)
        lyt = QVBoxLayout(self)

        info = QLabel(
            "Play, skip, fade, set the volume and fire cartwall pads from a USB "
            "MIDI controller (e.g. Korg nanoKONTROL2) or a HID one (e.g. a "
            "Traktor controller in its native mode). Pick the device, load a "
            "profile or click Learn and press the button that should do it.")
        info.setWordWrap(True)
        info.setStyleSheet("color:#666; font-size:11px;")
        lyt.addWidget(info)

        dev_row = QHBoxLayout()
        dev_row.addWidget(QLabel("Device:"))
        self.device = QComboBox()
        self.device.activated.connect(self._on_device_chosen)
        dev_row.addWidget(self.device, stretch=1)
        refresh = QPushButton("↻")
        refresh.setToolTip("Look for devices again")
        name_by_tip(refresh)
        refresh.clicked.connect(self._fill_devices)
        dev_row.addWidget(refresh)
        lyt.addLayout(dev_row)
        self.all_hid = QCheckBox("Show all HID devices, not only DJ controllers")
        self.all_hid.toggled.connect(self._fill_devices)
        lyt.addWidget(self.all_hid)
        self.status = QLabel()
        self.status.setWordWrap(True)
        lyt.addWidget(self.status)

        prof_row = QHBoxLayout()
        self.profile = plain_label()
        prof_row.addWidget(self.profile, stretch=1)
        presets_btn = QPushButton("Presets ▾")
        menu = QMenu(presets_btn)
        for name in pctl.PRESETS:
            menu.addAction(name, lambda n=name: self._apply_preset(n))
        presets_btn.setMenu(menu)
        # The caption's ▾ is the arrow; Qt's own indicator would be a second.
        presets_btn.setStyleSheet("QPushButton::menu-indicator { image: none; width: 0; }")
        prof_row.addWidget(presets_btn)
        load_btn = QPushButton("📂  Load profile…")
        load_btn.clicked.connect(self._load_profile)
        prof_row.addWidget(load_btn)
        save_btn = QPushButton("💾  Save profile…")
        save_btn.clicked.connect(self._save_profile)
        prof_row.addWidget(save_btn)
        lyt.addLayout(prof_row)

        self.table = QTableWidget(len(pctl.ACTIONS), 4)
        self.table.setHorizontalHeaderLabels(["Action", "Control", "", ""])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        head = self.table.horizontalHeader()
        head.setSectionResizeMode(COL_ACTION, QHeaderView.ResizeMode.Stretch)
        head.setSectionResizeMode(COL_CONTROL, QHeaderView.ResizeMode.ResizeToContents)
        head.setSectionResizeMode(COL_LEARN, QHeaderView.ResizeMode.ResizeToContents)
        head.setSectionResizeMode(COL_CLEAR, QHeaderView.ResizeMode.ResizeToContents)
        self.learn_btns = {}
        self.clear_btns = {}
        for row, action in enumerate(pctl.ACTION_IDS):
            self.table.setItem(row, COL_ACTION, QTableWidgetItem(action_label(action)))
            self.table.setItem(row, COL_CONTROL, QTableWidgetItem(""))
            learn = QPushButton("Learn")
            learn.setCheckable(True)
            learn.clicked.connect(lambda _c=False, a=action: self._toggle_learn(a))
            self.table.setCellWidget(row, COL_LEARN, learn)
            self.learn_btns[action] = learn
            clear = QPushButton("✕")
            clear.setToolTip("Unbind this action")
            name_by_tip(clear)
            clear.clicked.connect(lambda _c=False, a=action: self._clear(a))
            self.table.setCellWidget(row, COL_CLEAR, clear)
            self.clear_btns[action] = clear
        lyt.addWidget(self.table, stretch=1)

        self.last = QLabel(" ")
        self.last.setStyleSheet("color:#666;")
        lyt.addWidget(self.last)

        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        box.rejected.connect(self.reject)
        lyt.addWidget(box)

        self.wired = False
        self._wire()
        # Opened from ⚙ Settings, the window is deleted with it and never
        # closed: Learn must not keep the desk's readings after it is gone.
        self.destroyed.connect(lambda *_: self._stop_learning())
        self._fill_devices()
        self._sync_table()

    # ── State ────────────────────────────────────────────────────────────────

    def _cfg(self) -> dict:
        return self.host.controller_config()

    def _store(self, **changes):
        cfg = self._cfg()
        cfg.update(changes)
        self.host.set_controller_config(cfg)
        self._sync_table()

    def _fill_devices(self):
        cfg = self._cfg()
        self.device.clear()
        self.device.addItem(i18n.t("— none —"), ("", ""))
        found = False
        for kind, ident, name in controller_devices(self.all_hid.isChecked()):
            self.device.addItem(name, (kind, ident))
            if (kind, ident) == (cfg["kind"], cfg["device"]):
                self.device.setCurrentIndex(self.device.count() - 1)
                found = True
        if cfg["device"] and not found:
            self.device.addItem(i18n.t("%s — not plugged in") % cfg["device"],
                                 (cfg["kind"], cfg["device"]))
            self.device.setCurrentIndex(self.device.count() - 1)
        self._sync_status()

    def _sync_status(self):
        connected, text = self.host.controller_status()
        if connected:
            self.status.setText(i18n.t("● Connected — %s") % text)
            self.status.setStyleSheet("color:#2e7d32; font-weight:bold;")
        elif self._cfg()["device"]:
            self.status.setText(i18n.t("○ Not connected — %s") % text)
            self.status.setStyleSheet("color:#c62828;")
        else:
            self.status.setText(i18n.t("No controller chosen."))
            self.status.setStyleSheet("color:#666;")

    def _sync_table(self):
        cfg = self._cfg()
        self.profile.setText(i18n.t("Profile: %s") % (cfg["profile"] or i18n.t("own")))
        faders = {"vol_up": "volume", "vol_down": "volume",
                  "cart_vol_up": "cart_volume", "cart_vol_down": "cart_volume"}
        # A row that has a control again needs no note on where its old one went.
        self.moved = {a: b for a, b in self.moved.items()
                       if not cfg["bindings"].get(a)}
        for row, (action, _label) in enumerate(pctl.ACTIONS):
            control = cfg["bindings"].get(action, "")
            text = pctl.control_label(control) if control else ""
            moved = not control and action in self.moved
            if moved:
                text = i18n.t("⚠ moved to %s") % action_label(self.moved[action])
            fader = cfg["bindings"].get(faders.get(action, ""), "")
            covered = not control and fader
            if covered:
                # 🔼/🔽 are the 🔊 fader's job already: an empty cell would
                # read as if nothing set the volume.
                text = i18n.t("on the fader — %s") % pctl.control_label(fader)
            learning = action == self.learning
            if learning:
                text = i18n.t("Press or move a control…")
            item = self.table.item(row, COL_CONTROL)
            if item is not None:
                item.setText(text)
                item.setForeground(QBrush(QColor("#888")) if covered and not learning
                                   else QBrush(QColor("#b26a00")) if moved and not learning
                                   else QBrush())
            btn = self.learn_btns[action]
            btn.setChecked(learning)
            btn.setText(i18n.t("Cancel") if learning else i18n.t("Learn"))

    # ── Device and profile ───────────────────────────────────────────────────

    def _on_device_chosen(self, index: int):
        kind, ident = self.device.itemData(index) or ("", "")
        self._store(kind=kind, device=ident)

    def _pick_device_for(self, hint: str):
        """After a preset or a profile: its device, if it is plugged in and
        none is chosen yet."""
        if self._cfg()["device"] or not hint:
            return
        for kind, ident, name in controller_devices(self.all_hid.isChecked()):
            if hint.lower() in name.lower():
                self._store(kind=kind, device=ident)
                self._fill_devices()
                return

    def _apply_preset(self, name: str):
        self.moved = {}
        preset = pctl.PRESETS[name]
        self._store(profile=name, bindings=dict(preset["bindings"]))
        self._pick_device_for(preset["device"])

    def _load_profile(self):
        path = ask.open_file(
            self, i18n.t("Load controller profile"), str(profile_dir()),
            i18n.t("Controller profiles (*.json)"))
        if not path:
            return
        try:
            prof = pctl.load_profile(path)
        except (OSError, ValueError) as exc:
            ask.warn(self, i18n.t("🎛  Controller"),
                     i18n.t("This file is not a controller profile:\n%s")
                     % exc)
            return
        self.moved = {}
        self._store(profile=prof["name"], bindings=prof["bindings"])
        self._pick_device_for(prof["device"])

    def _save_profile(self):
        cfg = self._cfg()
        name = cfg["profile"] or cfg["device"] or "controller"
        name = NOT_IN_A_FILE_NAME.sub("_", name).strip(" .") or "controller"
        path = ask.save_file(
            self, i18n.t("Save controller profile"),
            str(profile_dir() / f"{name}.json"),
            i18n.t("Controller profiles (*.json)"))
        if not path:
            return
        try:
            pctl.save_controller_profile(path, Path(path).stem, cfg["device"], cfg["bindings"])
        except OSError as exc:
            ask.warn(self, i18n.t("🎛  Controller"),
                     i18n.t("Could not save the profile:\n%s") % exc)
            return
        self._store(profile=Path(path).stem)

    # ── Learn ────────────────────────────────────────────────────────────────

    def _toggle_learn(self, action: str):
        self.chord = None
        self.learning = None if self.learning == action else action
        self.host.set_controller_listener(
            self._on_learn if self.learning else None)
        self._sync_table()

    def _on_learn(self, control: str, value: float):
        if self.chord is not None:
            self._on_chord(self.chord, control, value)
            return
        action = self.learning
        if action is None or not pctl.learn_takes(action, control, value,
                                                  self.swept):
            return
        self.learning = None
        bindings = self._cfg()["bindings"]
        if action in pctl.CONTINUOUS:
            self.host.set_controller_listener(None)
        else:
            # Bound at once, but Learn listens on while the button is held:
            # it may be a Shift key (Xone K3, 2026-12-11).
            self.chord = (action, control, dict(bindings), dict(self.moved))
        self._bind(action, control, bindings)

    def _on_chord(self, chord: tuple[str, str, dict, dict], control: str, value: float):
        """While the learned button is held: its release ends Learn as it
        is, a second key pressed makes the two a Shift pair — and the
        Shift button keeps whatever it did before."""
        action, held, bindings, moved = chord
        if control == held:
            if value < 0.5:
                self._end_chord()
            return
        if value < 0.5 or not pctl.learn_takes(action, control, value, self.swept):
            return
        self._end_chord()
        self.moved = moved
        self._bind(action, pctl.combo(held, control), bindings)

    def _end_chord(self):
        self.chord = None
        self.host.set_controller_listener(None)

    def _bind(self, action: str, control: str, bindings: dict):
        # Learn moves a taken control rather than binding it twice — and says
        # so on the row that lost it, which would otherwise just go blank.
        for other, had in bindings.items():
            if had == control and other != action:
                self.moved[other] = action
        self._store(profile="", bindings=pctl.bind(bindings, action, control))

    def _clear(self, action: str):
        """✕ unbinds — but while a row is learning it stops that first, and
        on the learning row itself does nothing more."""
        if self.chord is not None:
            self._end_chord()
        learning = self.learning
        if learning is not None:
            self._toggle_learn(learning)
            if learning == action:
                return
        bindings = dict(self._cfg()["bindings"])
        if bindings.pop(action, None) is not None:
            self._store(profile="", bindings=bindings)

    def _on_reading(self, control: str, value: float):
        """The last control touched, and what it is bound to — so a button
        that does nothing shows why. With the Shift of a pair held, that is
        the pair: the bare key does not run then (ControllerMap.feed)."""
        by_control = {c: a for a, c in self._cfg()["bindings"].items()}
        shifts = [m for m in {c.split("+")[0] for c in by_control if "+" in c}
                  if m != control and self.held.get(m, 0.0) >= 0.5]
        self.held[control] = value
        if shifts and by_control.get(control) not in pctl.CONTINUOUS:
            pairs = [pctl.combo(m, control) for m in shifts]
            control = next((c for c in pairs if c in by_control), pairs[0])
        bound = by_control.get(control)
        label = action_label(bound) if bound else i18n.t("not bound")
        self.last.setText(i18n.t("Last: %(control)s = %(value)d%% → %(action)s")
                           % {"control": pctl.control_label(control),
                              "value": round(value * 100), "action": label})

    def _wire(self):
        """Listen to the desk. The main window keeps this one instance and only
        shows it again, so a close must be undone by the next show."""
        if self.wired:
            return
        hub = self.host.controller_hub()
        hub.changed.connect(self._sync_status)
        hub.control.connect(self._on_reading)
        self.wired = True

    def showEvent(self, event):
        if not self.wired:
            self._wire()
            self._sync_status()      # what changed while it was closed
            self._sync_table()
        super().showEvent(event)

    def _stop_learning(self):
        if self.learning is not None or self.chord is not None:
            self.learning = self.chord = None
            self.host.set_controller_listener(None)

    def done(self, result):
        self._stop_learning()
        hub = self.host.controller_hub()
        for signal, slot in ((hub.changed, self._sync_status),
                             (hub.control, self._on_reading)):
            with contextlib.suppress(RuntimeError, TypeError):
                signal.disconnect(slot)
        self.wired = False
        super().done(result)
