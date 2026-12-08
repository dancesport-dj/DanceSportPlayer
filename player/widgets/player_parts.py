"""The player cards' small parts: their colours and sizes, the time and takt
formats, the click-to-seek and tempo sliders, and a card row as a movable
widget.

Split off player/widgets/player.py, which keeps the big player card and the
preview overlay.
"""
import math
import time

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QApplication, QSlider, QStyle, QStyleOptionSlider, QWidget

# Edge length of the 🖼 cover on the player card — as tall as the title block
# next to it, so switching it on doesn't grow the card.
ART_PX = 76

# Icon colours. The overlay is a light card in the app's blue, the big player a
# dark one — an icon carries its own colour, so it has to be told which world
# it is in (a QSS `color:` no longer reaches it).
OVERLAY_INK = "#1565c0"
CARD_INK = "#cfe0f5"
CARD_FADE = "#d8a0a0"     # fade this song out
CARD_PAUSE = "#9fc3f0"    # over to the pause music
CARD_EXTEND = "#7fd4a0"   # give the pause more time
CARD_CUE = "#f0c674"      # back to 0:00
CARD_PANIC = "#e58080"    # fade to silence and hold
CARD_DIM = "#8fa3c4"      # the fader's own small marks
CARD_OFF = "#5f6b7d"      # a control that cannot be used now
CARD_GAIN = "#d8b35c"     # the R128 equalization readout

# The card's gold countdown: the pause's own, and the 🐂 wait's, which reads
# on from the 11 px words before it ("PD T60 in 5 s") in their font.
COUNTDOWN_CSS = ("font-size:13px; font-weight:bold; color:#d8b35c;"
                  "font-family:Consolas,monospace;")
WAIT_COUNT_CSS = "font-size:11px; font-weight:bold; color:#d8b35c;"

# One − / + click on the tempo fader, in the slider's own 0.1 % units — the
# finest step the fader has. A takt is hit by tenths, not halves, and the far
# side of the range is reached by holding the button rather than by clicking.
TEMPO_STEP = 1

# How long the rate waits for the next step. A rate change is an audible gap
# Qt cannot do without: it rebuilds its audio converter in its own audio thread.
# A hand manages about three clicks a second, so the wait outlasts that gap
# and a run of clicks lands as one change. The readout follows at once.
TEMPO_SETTLE_MS = 450

# The − / + buttons wait longer: tuning a takt is a click, listen, click again
# at about one a second, and with 450 ms each click was its own change, its own
# gap. The wait now outlasts that pace, so the run is one gap at the end. The
# price is the same wait before a single click is heard.
TEMPO_STEP_SETTLE_MS = 750

# One − / + click on the music volume, in per cent. Held, the buttons glide:
# half to full in under three seconds. A figure already known is typed.
VOL_STEP = 2
# ⏪ / ⏩ on the card and their desk keys: the playhead moves 10 s a press.
SKIP_MS = 10_000


# ⏱ How a title over an hour reads: "hours" → 1:04:00, "minutes" → 64:00.
# ⚙ Settings → 🔊 Sound & player; one switch for every player time label.
time_format = "hours"


def set_time_format(fmt: str | None):
    global time_format
    time_format = "minutes" if fmt == "minutes" else "hours"


def fmt_ms(ms: int) -> str:
    """Milliseconds → mm:ss for the player's time labels — h:mm:ss from an
    hour on, unless ⚙ Settings asks for minutes past 59."""
    s = max(0, int(ms) // 1000)
    if s >= 3600 and time_format == "hours":
        return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"
    return f"{s // 60:02d}:{s % 60:02d}"


def _round_half_up(x: float) -> int:
    """Round half UP, so a takt of 24.5 shows as T25. Python's built-in round()
    uses banker's rounding (round(24.5) == 24), which would read T24 here."""
    return math.floor(x + 0.5)


def takt_text(x: float) -> str:
    """A takt for the readout: whole where the pitch lands whole, one decimal
    where it does not.

    A heat of a T24 and a T25 title is equalized to their mean, 24.5 — and
    printed as a whole takt that read "T25" on both, which is what a Rumba
    pitched to a hard 25 would say too. The half takt is the answer to "what
    is this heat danced at", so it has to be on the label.
    """
    return f"{_round_half_up(x * 10) / 10:g}"


class _NoWheelSlider(QSlider):
    """A slider the mouse wheel cannot touch.

    Qt lets a wheel notch over a slider move it, without a click, without focus
    — so a roll of the wheel meant for the list behind it lands on the volume,
    the tempo or the seek bar of a song playing to a hall. Ignoring the event
    instead of eating it passes the scroll on to whatever is scrollable above
    (the playing column is inside a scroll area); the fader still takes the
    click and the drag it was aimed at."""

    def wheelEvent(self, event):
        event.ignore()


class ClickSlider(_NoWheelSlider):
    """Slider that jumps straight to the clicked spot (no page-stepping). The
    handle lands under the cursor, so the same press continues as a drag."""

    clickJumped = Signal(int)   # value the user clicked to (fires before drag)
    jumped_to: int | None = None   # where this press jumped, if it did

    def release_seeks(self) -> bool:
        """Whether the release of this press still has to seek: not when the
        press jumped to the track and the handle stayed there — clickJumped
        has seeked to it already."""
        return self.jumped_to is None or self.value() != self.jumped_to

    def set_marks(self, marks, armed=None):
        """Positions (slider values) to draw on the groove — the Paso Doble
        highlights. `armed` is the one that will stop the song; it is drawn
        wider and brighter so it stands out from the others."""
        self.marks = [int(m) for m in (marks or [])]
        self.armed_mark = int(armed) if armed else None
        self.update()

    def _x_for(self, value: int) -> int:
        return QStyle.sliderPositionFromValue(
            self.minimum(), self.maximum(), value, max(1, self.width()))

    def paintEvent(self, event):
        super().paintEvent(event)
        marks = getattr(self, "marks", None)
        if not marks or self.maximum() <= self.minimum():
            return
        armed = getattr(self, "armed_mark", None)
        p = QPainter(self)
        p.setPen(Qt.PenStyle.NoPen)
        h = self.height()
        for m in marks or ():
            if not (self.minimum() <= m <= self.maximum()):
                continue
            hot = armed is not None and m == armed
            w = 3 if hot else 2
            p.setBrush(QColor("#ff9800") if hot else QColor("#b0762a"))
            p.drawRoundedRect(self._x_for(m) - w // 2, (h - 10) // 2, w, 10, 1, 1)
        p.end()

    def _on_handle(self, pos) -> bool:
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        handle = self.style().subControlRect(
            QStyle.ComplexControl.CC_Slider, opt,
            QStyle.SubControl.SC_SliderHandle, self)
        return handle.contains(pos)

    def mousePressEvent(self, event):
        # A press on the handle is a grab: Qt's own press below starts the drag
        # from where the handle is. Only a press on the track jumps.
        self.jumped_to = None
        if (event.button() == Qt.MouseButton.LeftButton
                and self.maximum() > self.minimum()
                and not self._on_handle(event.position().toPoint())):
            val = QStyle.sliderValueFromPosition(
                self.minimum(), self.maximum(),
                round(event.position().x()), max(1, self.width()))
            self.setValue(val)
            self.jumped_to = val
            self.clickJumped.emit(val)
        super().mousePressEvent(event)


class TempoSlider(ClickSlider):
    """The ±16 % fader. A click lands the handle on the spot you hit — Qt's own
    page-stepping moves it by exactly 1 %, which turns "put it at +4" into four
    clicks. A double-click anywhere on it snaps back to ±0 % — the same as the
    0 button, but reachable without aiming at a small target while a song
    runs."""

    resetRequested = Signal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.press_at = 0.0

    def mousePressEvent(self, event):
        self.press_at = time.monotonic()
        super().mousePressEvent(event)

    def click_pending(self) -> bool:
        """True while the value change a click just caused could still turn out
        to be the first half of a double-click reset."""
        return ((time.monotonic() - self.press_at) * 1000
                < QApplication.doubleClickInterval())

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.resetRequested.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


def heard_percent(vol: float, ducked: bool, muted: bool, duck_pct: int) -> int:
    """🔉 Where a volume slider stands for master `vol`: at what is heard, so a
    duck or a mute moves it too."""
    factor = 0.0 if muted else duck_pct / 100 if ducked else 1.0
    return max(0, min(100, round(vol * factor * 100)))


def duck_icon(ducked: bool, muted: bool) -> str:
    """The duck button's icon for each of its three states."""
    return "mute" if muted else "volume_low" if ducked else "volume"


def block(layout) -> QWidget:
    """A row of the player card, wrapped in a widget of its own so `set_wide`
    can move it: a layout is re-parented only through a widget."""
    w = QWidget()
    layout.setContentsMargins(0, 0, 0, 0)
    w.setLayout(layout)
    return w
