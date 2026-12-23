"""🎚 One source's equalizer as controls: the 🎚 EQ card (player) and
⚙ Settings → 🔊 Sound (gui) both show it, one per source.

On / Bypass, a preset (💾 / 🗑 the operator's own), the four gains as vertical sliders (a double-click
sets one back to 0 dB; each readout a double-click-to-type field), the low cut on or off, and behind "Advanced"
every band's frequency, width and on/off. The model is
planner.playing.equalizer; the panel holds a working copy (`cfg()`) and says
`changed` on every edit. What it is written into, and when it is heard, is
the caller's.

Switching the MUSIC's EQ on asks first (`confirm_on`, see
shared.audio.eq_question); a No puts the box back without a second ask.
"""
from collections.abc import Callable

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QSlider,
    QStyle,
    QStyleOptionButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from planner.playing import equalizer as eqs
from shared import ask
from shared.widgets import TypedValue, name_by_tip

# What each of the five bands is called, in their fixed order.
BAND_CAPTIONS = ("Low cut", "Bass", "Low mid", "Presence", "Treble")
# One tab per source, in this order; the UI calls the announcer the voice.
EQ_TABS = (("music", "🎵 Music"), ("announcer", "🔈 Voice"), ("cue", "🎧 Cue"))
STEPS_PER_DB = round(1 / eqs.GAIN_STEP_DB)    # the sliders move in 0.5 dB


class _GainSlider(QSlider):
    """A band's gain: a double-click sets it back to 0 dB."""

    def mouseDoubleClickEvent(self, event):
        self.setValue(0)
        event.accept()


class _BandSwitch(QCheckBox):
    """A band's on/off box with no text: only as wide as its indicator, with
    the same margin either side. A plain QCheckBox draws the box at its left
    and leaves room for text, so centred over the slider it sat a few pixels
    left of the groove (most on the player card's 12 px box)."""

    def sizeHint(self) -> QSize:
        opt = QStyleOptionButton()
        self.initStyleOption(opt)
        box = self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, opt, self)
        return QSize(2 * box.left() + box.width(), super().sizeHint().height())

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()


def freq_text(freq: float) -> str:
    return f"{freq / 1000:g} kHz" if freq >= 1000 else f"{freq:g} Hz"


def _whole(freq: float) -> float | int:
    """80.0 as 80: one key for a list item, whether stored as int or float."""
    return int(freq) if float(freq).is_integer() else freq


def _fade(label: QWidget, off: bool) -> None:
    """Greyed and faded. The theme's disabled colour alone is no help: on a
    light look it is darker than the frequencies' own grey."""
    label.setEnabled(not off)
    if off and label.graphicsEffect() is None:
        effect = QGraphicsOpacityEffect(label)
        effect.setOpacity(0.35)
        label.setGraphicsEffect(effect)
    elif not off and label.graphicsEffect() is not None:
        label.setGraphicsEffect(None)  # pyright: ignore[reportArgumentType]  # None removes it (Qt docs)


class EqPanel(QWidget):

    changed = Signal()
    # 💾 / 🗑 an own preset: (name, four gains) or (name, None) to delete. The
    # owner stores it (eqs.with_user_preset) and calls refill_presets() on
    # every panel; the presets are shared by all sources.
    presetSaved = Signal(str, object)

    def __init__(self, source: str, cfg: dict,
                 settings: Callable[[], dict] = dict,
                 confirm_on: Callable[[], bool] | None = None, parent=None):
        super().__init__(parent)
        self.source = source
        self._settings = settings       # for the operator's own presets
        self.confirm_on = confirm_on
        self.on_refused = False     # a slider asked "switch on?" and heard No
        self._cfg = cfg
        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(0, 0, 0, 0)
        lyt.addLayout(self._build_head())
        lyt.addLayout(self._build_bands())
        self.advanced = QCheckBox(i18n.t("⚙ Advanced: frequencies and widths"))
        self.advanced.toggled.connect(self._on_advanced)
        lyt.addWidget(self.advanced)
        self.set_cfg(cfg)

    # ── Building ──

    def _build_head(self):
        row = QHBoxLayout()
        self.on = QCheckBox(i18n.t("On"))
        self.on.setToolTip(i18n.t(
            "Off: the player plays as without an EQ. On and off are heard at\n"
            "once, after a short gap; Bypass compares without one."))
        self.on.toggled.connect(self._on_switched)
        row.addWidget(self.on)
        self.bypass = QCheckBox(i18n.t("Bypass"))
        self.bypass.setToolTip(i18n.t("Hear it without the EQ for a moment, at once."))
        self.bypass.toggled.connect(self._on_bypass)
        row.addWidget(self.bypass)
        row.addStretch(1)
        self.preset = QComboBox()
        self.preset.setToolTip(i18n.t("A starting point for a room; the sliders fine-tune it."))
        self.preset.activated.connect(self._on_preset)
        row.addWidget(self.preset)
        self.save_btn = QToolButton()
        self.save_btn.setText("💾")
        self.save_btn.setToolTip(i18n.t(
            "Keep these four gains as a preset of your own, for every tab."))
        name_by_tip(self.save_btn)
        self.save_btn.clicked.connect(self._on_save_preset)
        row.addWidget(self.save_btn)
        self.delete_btn = QToolButton()
        self.delete_btn.setText("🗑")
        self.delete_btn.setToolTip(i18n.t("Delete this preset of your own."))
        name_by_tip(self.delete_btn)
        self.delete_btn.clicked.connect(self._on_delete_preset)
        row.addWidget(self.delete_btn)
        return row

    def _build_bands(self):
        grid = QGridLayout()
        self.sliders: list[QSlider | None] = []
        self.readouts: list[TypedValue | None] = []
        self.freq_lbls, self.freq_spins, self.q_spins, self.band_on = [], [], [], []
        self.heads: list[QLabel] = []
        for col, caption in enumerate(BAND_CAPTIONS):
            head = QLabel(i18n.t(caption))
            head.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(head, 0, col)
            self.heads.append(head)
            freq = QLabel("")
            freq.setAlignment(Qt.AlignmentFlag.AlignCenter)
            freq.setStyleSheet("color:#888; font-size:11px;")
            grid.addWidget(freq, 1, col)
            self.freq_lbls.append(freq)
            on = _BandSwitch()
            on.setToolTip(i18n.t("This band on or off"))
            name_by_tip(on)
            on.toggled.connect(lambda checked, i=col: self._on_band_on(i, checked))
            grid.addWidget(on, 2, col, Qt.AlignmentFlag.AlignHCenter)
            self.band_on.append(on)
            if col == 0:
                # The low cut has no gain: it is off or on at a cut-off, picked
                # here without "Advanced" (there: the switch and the field).
                self.low_cut = QComboBox()
                self.low_cut.setToolTip(i18n.t(
                    "Takes away everything below this frequency: rumble, stage\n"
                    "thumps, hum. Off lets the deepest bass through."))
                self.low_cut.currentIndexChanged.connect(self._on_low_cut)
                grid.addWidget(self.low_cut, 1, col, 2, 1, Qt.AlignmentFlag.AlignTop)
                self.sliders.append(None)
                self.readouts.append(None)
            else:
                slider = _GainSlider(Qt.Orientation.Vertical)
                slider.setToolTip(i18n.t("Double-click: back to 0 dB"))
                slider.setRange(-int(eqs.MAX_GAIN_DB * STEPS_PER_DB),
                                int(eqs.MAX_GAIN_DB * STEPS_PER_DB))
                slider.setMinimumHeight(110)
                slider.valueChanged.connect(lambda v, i=col: self._on_gain(i, v))
                grid.addWidget(slider, 3, col, Qt.AlignmentFlag.AlignHCenter)
                readout = TypedValue(slider, STEPS_PER_DB)
                readout.setAlignment(Qt.AlignmentFlag.AlignCenter)
                readout.setMinimumWidth(56)
                grid.addWidget(readout, 4, col)
                self.sliders.append(slider)
                self.readouts.append(readout)
            fspin = QDoubleSpinBox()
            fspin.setRange(20.0, 20000.0)
            fspin.setDecimals(0)
            fspin.setSuffix(" Hz")
            fspin.valueChanged.connect(lambda v, i=col: self._on_freq(i, v))
            grid.addWidget(fspin, 5, col)
            self.freq_spins.append(fspin)
            qspin = QDoubleSpinBox()
            qspin.setRange(0.3, 6.0)
            qspin.setSingleStep(0.1)
            qspin.setDecimals(2)
            qspin.setPrefix("Q ")
            qspin.valueChanged.connect(lambda v, i=col: self._on_q(i, v))
            grid.addWidget(qspin, 6, col)
            self.q_spins.append(qspin)
        return grid

    # ── The working copy ──

    def cfg(self) -> dict:
        return {**self._cfg, "bands": [dict(b) for b in self._cfg["bands"]]}

    def set_cfg(self, cfg: dict) -> None:
        """Show `cfg` (eq_of's shape), without saying `changed`."""
        self._cfg = {**cfg, "bands": [dict(b) for b in cfg["bands"]]}
        for w in self._all_inputs():
            w.blockSignals(True)
        self.on.setChecked(self._cfg["on"])
        self.bypass.setChecked(self._cfg["bypass"])
        self.advanced.setChecked(self._cfg["advanced"])
        self._fill_presets()
        self._fill_low_cut()
        for i, band in enumerate(self._cfg["bands"]):
            self.band_on[i].setChecked(band["on"])
            self.freq_spins[i].setValue(band["freq"])
            self.q_spins[i].setValue(band["q"])
            slider = self.sliders[i]
            if slider is not None:
                slider.setValue(round(band["gain"] * STEPS_PER_DB))
        for w in self._all_inputs():
            w.blockSignals(False)
        self._refresh()

    def _all_inputs(self):
        return [self.on, self.bypass, self.advanced, self.preset, self.low_cut,
                *self.band_on,
                *self.freq_spins, *self.q_spins, *(s for s in self.sliders if s)]

    def _fill_presets(self):
        self.preset.clear()
        for key in eqs.PRESETS:
            self.preset.addItem(i18n.t(eqs.PRESET_CAPTIONS[key]), key)
        for name in eqs.user_presets(self._settings() or {}):
            self.preset.addItem(name, name)
        found = self.preset.findData(self._cfg["preset"]) if self._cfg["preset"] else -1
        if found < 0:
            self.preset.addItem(i18n.t("Custom"), "")
            found = self.preset.count() - 1
        self.preset.setCurrentIndex(found)
        self.delete_btn.setEnabled(self._own_preset() is not None)

    def _fill_low_cut(self):
        """Off and LOW_CUT_CHOICES, plus a cut-off typed under "Advanced"."""
        cut = self._cfg["bands"][0]
        freq = _whole(cut["freq"])
        choices = list(eqs.LOW_CUT_CHOICES)
        if freq not in choices:
            choices = sorted([*choices, freq])
        self.low_cut.clear()
        self.low_cut.addItem(i18n.t("Off"), 0)
        for choice in choices:
            self.low_cut.addItem(freq_text(choice), choice)
        self.low_cut.setCurrentIndex(self.low_cut.findData(freq) if cut["on"] else 0)

    def refill_presets(self) -> None:
        """The preset list again, after an own preset was saved or deleted
        (on any tab: they are shared)."""
        self.preset.blockSignals(True)
        self._fill_presets()
        self.preset.blockSignals(False)

    def _own_preset(self) -> str | None:
        name = self._cfg["preset"]
        return name if name and name in eqs.user_presets(self._settings() or {}) else None

    def _refresh(self):
        """What follows from the copy: readouts, what can be touched."""
        advanced = self._cfg["advanced"]
        self.bypass.setEnabled(self._cfg["on"])
        for i, band in enumerate(self._cfg["bands"]):
            self.freq_lbls[i].setText(freq_text(band["freq"]))
            # The low cut's list says its cut-off; "Advanced" has switch and field.
            self.freq_lbls[i].setVisible(not advanced and i > 0)
            self.band_on[i].setVisible(advanced)
            self.freq_spins[i].setVisible(advanced)
            # A shelf's slope is fixed; the low cut and the peaks have a width.
            self.q_spins[i].setVisible(advanced and band["kind"] in ("lowcut", "peak"))
            # A band switched off fades its whole column, not just the slider.
            slider, readout = self.sliders[i], self.readouts[i]
            for label in (self.heads[i], self.freq_lbls[i], readout):
                if label is not None:
                    _fade(label, not band["on"])
            if slider is not None:
                slider.setEnabled(band["on"])
                if readout is not None:
                    readout.setText(f"{band['gain']:+.1f} dB")
        self.low_cut.setVisible(not advanced)

    def _edited(self):
        self._refresh()
        self.changed.emit()

    # ── Edits ──

    def _may_switch_on(self) -> bool:
        return self.confirm_on is None or self.confirm_on()

    def _switch_on_for_a_slider(self):
        """A gain moved on an EQ that is off switches it on: asked once, as the
        ☑ On is. After a No the drag goes on without asking again."""
        if self._cfg["on"] or self.on_refused:
            return
        if not self._may_switch_on():
            self.on_refused = True
            return
        self._cfg["on"] = True
        self.on.blockSignals(True)     # the gain's own edit reports it once
        self.on.setChecked(True)
        self.on.blockSignals(False)

    def _on_switched(self, on: bool):
        if on and not self._may_switch_on():
            self.on.blockSignals(True)
            self.on.setChecked(False)
            self.on.blockSignals(False)
            return
        self._cfg["on"] = on
        if not on and self._cfg["bypass"]:
            # Greyed but still ticked, it read as if it were on (Marcel, 2026-12-21).
            self._cfg["bypass"] = False
            self.bypass.blockSignals(True)     # one edit, the switch's own
            self.bypass.setChecked(False)
            self.bypass.blockSignals(False)
        self._edited()

    def _on_bypass(self, on: bool):
        self._cfg["bypass"] = on
        self._edited()

    def _on_advanced(self, on: bool):
        self._cfg["advanced"] = on
        # On: the fields and switches show what the low cut's list set. Off:
        # what the model does without it, back to the default frequencies,
        # widths and switches. Either way the panel shows what is heard.
        self.set_cfg(self._cfg if on else
                     eqs.eq_of({"equalizer": {self.source: self._cfg}}, self.source))
        self._edited()

    def _on_preset(self, index: int):
        key = self.preset.itemData(index)
        if not key:
            return
        self.set_cfg(eqs.apply_preset(self._cfg, key, self._settings() or {}))
        self.changed.emit()

    def _on_gain(self, i: int, value: int):
        self._cfg["bands"][i]["gain"] = value / STEPS_PER_DB
        if self._cfg["preset"]:
            # The gains are the operator's own now: the combo says so.
            self._cfg["preset"] = ""
            self.refill_presets()
        self._switch_on_for_a_slider()
        self._edited()

    def _on_save_preset(self):
        """💾 The four gains under a name: refused for a built-in preset's
        name, asked before an own one is replaced."""
        # The window, not the panel: in the 🎚 card a child takes its dark style.
        name, ok = QInputDialog.getText(
            self.window(), i18n.t("Save preset"), i18n.t("Name of the preset:"),
            text=self._own_preset() or "")
        name = name.strip()
        if not ok or not name:
            return
        built_in = {k.casefold() for k in eqs.PRESETS}
        for caption in eqs.PRESET_CAPTIONS.values():
            built_in |= {caption.casefold(), i18n.t(caption).casefold()}
        if name.casefold() in built_in:
            ask.warn(self.window(), i18n.t("Save preset"), i18n.t(
                "A built-in preset has that name. Please choose another one."))
            return
        if name in eqs.user_presets(self._settings() or {}) and not ask.confirm(self.window(), i18n.t("Save preset"),
                i18n.t("Replace your preset \"%s\"?") % name):
            return
        self.presetSaved.emit(name, tuple(b["gain"] for b in self._cfg["bands"][1:]))
        self._cfg["preset"] = name
        self.refill_presets()
        self.changed.emit()

    def _on_delete_preset(self):
        name = self._own_preset()
        if name is None or not ask.confirm(self.window(), i18n.t("Delete preset"),
                i18n.t("Delete your preset \"%s\"?") % name):
            return
        self.presetSaved.emit(name, None)
        self._cfg["preset"] = ""
        self.refill_presets()
        self.changed.emit()

    def _on_low_cut(self, index: int):
        freq = self.low_cut.itemData(index)
        if freq is None:
            return
        cut = self._cfg["bands"][0]
        cut["on"] = bool(freq)
        if freq:
            cut["freq"] = freq
        self._edited()

    def _on_band_on(self, i: int, on: bool):
        self._cfg["bands"][i]["on"] = on
        self._edited()

    def _on_freq(self, i: int, value: float):
        self._cfg["bands"][i]["freq"] = value
        self._edited()

    def _on_q(self, i: int, value: float):
        self._cfg["bands"][i]["q"] = value
        self._edited()
