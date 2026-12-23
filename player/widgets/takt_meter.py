"""Manual tap-tempo measurement: tap along to a track's beat by hand and read
its live tempo back, next to a target and the % it is off by — a TopTurnier-
style cross-check independent of the app's own BPM analysis or its automatic
TSO tempo-pitching.
"""
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

import planner.models
from player.widgets.floating_card import ACCENT, CARD_QSS, DIM, INK, FloatingCard
from player.widgets.panel_parts import ClickWheelDoubleSpinBox
from shared.appearance.icons import button as icon_button
from shared.widgets import name_by_tip

_INK = INK
GOOD = "#7fd4a0"
_ACCENT = ACCENT
GAIN = "#d8b35c"    # same as the tempo fader's own pitch readout
BAD = "#e53935"     # same red as the end-of-track warning

KORREKTUR_WARN_PCT = 2.5
# A gap this many times the running mean interval is a pause in the tapping,
# not a bar: the reading starts over from the tap after it.
PAUSE_FACTOR = 2.5
# With a single tap there is no mean yet: a gap this long (seconds) is already
# slower than any dance (10 Takte a minute), so that tap was a stray one.
MAX_FIRST_GAP = 6.0


class TapTempoMeter:
    """Tracks Takt taps since the last reset and derives one tempo reading
    averaged over the whole tapped span — settles to a stable number rather
    than jittering with every single interval."""

    def __init__(self):
        self.taps: list[float] = []

    def reset(self):
        self.taps = []

    def tap(self, now: float) -> float | None:
        if len(self.taps) == 1 and now - self.taps[0] > MAX_FIRST_GAP:
            self.taps = []
        if len(self.taps) >= 2:
            mean = (self.taps[-1] - self.taps[0]) / (len(self.taps) - 1)
            if now - self.taps[-1] > PAUSE_FACTOR * mean:
                self.taps = []
        self.taps.append(now)
        return self.takte_per_minute()

    def takte_per_minute(self) -> float | None:
        if len(self.taps) < 2:
            return None
        span = self.taps[-1] - self.taps[0]
        return 60.0 * (len(self.taps) - 1) / span if span > 0 else None


def default_sollwert(dance: str | None) -> float | None:
    """Midpoint of the dance's TEMPO_RANGES band, or None if the dance is
    unknown/absent. The class key doesn't matter — every class holds the same
    range (see planner.models.TEMPO_RANGES)."""
    if not dance:
        return None
    rng = planner.models.TEMPO_RANGES.get(dance, {}).get("S")
    if not rng:
        return None
    lo, hi = rng
    return (lo + hi) / 2.0


class TaktMeterOverlay(FloatingCard):
    """Small floating card: Reset / Takt buttons, a live Taktzahl readout, an
    editable Sollwert target and the resulting Notwendige Taktkorrektur — all
    display-only, no effect on playback."""

    applyRequested = Signal(float)   # the Notwendige Taktkorrektur, in percent

    TAP_QSS = (
        f"QPushButton {{ font-weight:bold; background:{_ACCENT};"
        " border:1px solid #6a9de0; }"
        "QPushButton:hover { background:#5a92dc; }")
    TAP_FLASH_QSS = (
        f"QPushButton {{ font-weight:bold; background:{GOOD};"
        f" border:1px solid {GOOD}; color:#10241a; }}")

    def __init__(self):
        super().__init__()
        self.meter = TapTempoMeter()
        self.dance: str | None = None
        self.sollwert_auto = True
        self.pct = 0.0
        self.tap_flash = QTimer(self)
        self.tap_flash.setSingleShot(True)
        self.tap_flash.setInterval(150)
        self.tap_flash.timeout.connect(self._end_tap_flash)
        self.setStyleSheet(CARD_QSS)

        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(8, 6, 8, 8)
        lyt.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(4)
        title = QLabel("♪ Takt meter")
        title.setStyleSheet("font-weight:bold; color:#eef3fb;")
        title.setCursor(Qt.CursorShape.OpenHandCursor)
        title.setToolTip("Drag here to move")
        self._title = title
        top.addWidget(title, stretch=1)
        close_btn = QToolButton()
        icon_button(close_btn, "close", 11, _INK)
        close_btn.setToolTip("Close")
        name_by_tip(close_btn)
        close_btn.clicked.connect(self.closeRequested.emit)
        top.addWidget(close_btn)
        lyt.addLayout(top)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        reset_btn = QPushButton("Reset")
        reset_btn.clicked.connect(self.reset)
        btn_row.addWidget(reset_btn)
        self.tap_btn = QPushButton("♪ Takt")
        self.tap_btn.setStyleSheet(self.TAP_QSS)
        self.tap_btn.clicked.connect(self._on_tap)
        btn_row.addWidget(self.tap_btn, stretch=1)
        lyt.addLayout(btn_row)

        self._build_readings(lyt)

        for w in self.findChildren(QWidget):
            w.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def _build_readings(self, lyt):
        """The rows under the buttons: takt count, target and correction."""
        taktzahl_row = QHBoxLayout()
        taktzahl_row.addWidget(QLabel("Takt count:"))
        self.taktzahl_lbl = QLabel("—")
        self.taktzahl_lbl.setStyleSheet(f"font-weight:bold; color:{_INK};")
        taktzahl_row.addWidget(self.taktzahl_lbl)
        taktzahl_row.addStretch(1)
        lyt.addLayout(taktzahl_row)

        sollwert_row = QHBoxLayout()
        sollwert_row.addWidget(QLabel("Target:"))
        self.sollwert_spin = ClickWheelDoubleSpinBox()
        self.sollwert_spin.setRange(0, 99.9)
        self.sollwert_spin.setDecimals(1)
        self.sollwert_spin.setSuffix(" Takt/min")
        self.sollwert_spin.valueChanged.connect(self._on_sollwert_edited)
        sollwert_row.addWidget(self.sollwert_spin)
        sollwert_row.addStretch(1)
        lyt.addLayout(sollwert_row)

        korrektur_row = QHBoxLayout()
        korrektur_row.addWidget(QLabel("Correction needed:"))
        self.korrektur_lbl = QLabel("0.0%")
        self.korrektur_lbl.setStyleSheet(f"color:{DIM};")
        korrektur_row.addWidget(self.korrektur_lbl)
        korrektur_row.addStretch(1)
        self.apply_btn = QPushButton("Apply")
        self.apply_btn.setToolTip(
            "Apply this correction to the tempo fader.")
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self._on_apply)
        korrektur_row.addWidget(self.apply_btn)
        lyt.addLayout(korrektur_row)

    # ── Tapping ──

    def _on_tap(self):
        self.meter.tap(time.monotonic())
        self._refresh()
        self.tap_btn.setStyleSheet(self.TAP_FLASH_QSS)
        self.tap_flash.start()

    def _end_tap_flash(self):
        self.tap_btn.setStyleSheet(self.TAP_QSS)

    def reset(self):
        """Throw the tapped span away so the next tap starts a fresh reading.

        The Reset button, but also what closing the card and loading a new
        title do: a span of taps only ever describes the title it was tapped
        on, at the fader position it was tapped at."""
        self.meter.reset()
        self._refresh()

    def _refresh(self):
        takt = self.meter.takte_per_minute()
        self.taktzahl_lbl.setText(f"{takt:.1f} Takte / Minute" if takt else "—")  # i18n: data
        sollwert = self.sollwert_spin.value()
        has_correction = bool(takt and sollwert)
        pct = (sollwert / takt - 1.0) * 100.0 if has_correction and takt else 0.0
        self.pct = pct
        significant = abs(pct) >= 0.05
        self.korrektur_lbl.setText(f"{pct:+.1f}%" if significant else "0.0%")
        if significant:
            color = BAD if abs(pct) > KORREKTUR_WARN_PCT else GAIN
            self.korrektur_lbl.setStyleSheet(f"font-weight:bold; color:{color};")
        else:
            self.korrektur_lbl.setStyleSheet(f"color:{DIM};")
        self.apply_btn.setEnabled(has_correction and significant)

    def _on_apply(self):
        self.applyRequested.emit(self.pct)
        # The fader just moved, so the taps just measured describe a rate
        # that no longer plays — keeping them would let a second measurement
        # average itself against a stale span and read wrong.
        self.reset()

    # ── Sollwert ──

    def _on_sollwert_edited(self, _value: float):
        self.sollwert_auto = False
        self._refresh()

    def set_dance(self, dance: str | None):
        self.dance = dance
        if self.sollwert_auto:
            # No target for an untagged or unknown dance: 0 is "none", not the
            # previous dance's band (#93).
            val = default_sollwert(dance) or 0.0
            self.sollwert_spin.blockSignals(True)
            self.sollwert_spin.setValue(val)
            self.sollwert_spin.blockSignals(False)
        self._refresh()

    def hideEvent(self, event):
        # Closing the card ends the measurement — whether by the ✕, the toggle
        # or a click outside. Whatever was tapped belongs to the title that was
        # playing then, so the next open starts from nothing rather than
        # averaging new taps against a span from minutes ago.
        self.reset()
        super().hideEvent(event)
