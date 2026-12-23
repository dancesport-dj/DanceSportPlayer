"""🎛 One cartwall pad: drop a file on it, tap it, right-click to set it up.

Split off player.widgets.cartwall, which holds the page the pads sit on
(CartwallWidget). Here are the pad's looks (colours, the ⟳ and held marks, the
running band and the fade pulse) and the cache of pad lengths it shows.

Every Qt event handler of a pad lives in CartPadButton, never in the
MainWindow mixin: QMainWindow comes first in MainWindow's bases, so a mixin's
dropEvent would be shadowed and silently never run.
"""
import functools
import html
import math
import os
import time
from pathlib import Path

from PySide6.QtCore import (
    QBuffer,
    QByteArray,
    QIODevice,
    QMimeData,
    QPoint,
    QPointF,
    QRectF,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QDrag,
    QFont,
    QIcon,
    QImage,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QSizePolicy,
    QStyle,
    QStyleOption,
    QToolButton,
    QVBoxLayout,
)

from planner import i18n
from planner.music.parsing import read_duration
from planner.music.paths import is_foreign_network
from planner.playing import cartwall as pc
from player.dialogs.cart_pad_dialog import PAD_COLOURS
from player.widgets.player_parts import fmt_ms
from shared import ask
from shared.audio.audio_files import AUDIO_EXTS, music_browse_dir, remember_browse_dir
from shared.plain_text import plain_tip
from shared.widgets import name_by_tip

PAD_MIME = "application/x-dancesport-cartpad"

IDLE_BG = "#eceff4"
IDLE_BORDER = "#d4d9e0"
LIGHT_BORDER = "#b9c0cc"    # a white pad needs a darker edge to exist at all
PLAY_BG = "#bcd4f7"         # running: light blue, so the deep band reads on it
PLAY_BORDER = "#7ba4e8"
GONE_BG = "#dfe1e5"
SEL_BORDER = "#3f4653"      # ✏ multi-select on an amber pad, where amber can't show
# ✏ edit mode. Amber, and not one of the pad colours: it frames the whole wall
# and has to read as "this is a mode", not as "somebody painted a pad".
EDIT_ACCENT = "#c8871a"
# ▶ A pad in the queue. Navy, in the blue family of "running" but deeper than its
# edge and band, so it reads as part of playing — never as ✏'s amber, which an
# orange edge came too close to. Only ever shown with ✏ off.
QUEUE_ACCENT = "#1e3a8a"
# 🎛 The controller's cartwall cursor: green, a colour no other state of a pad
# wears. The push on the knob plays the pad under it, but not within this
# long of the cursor's last move: a knob pressed while it still turns would
# fire the pad it slipped onto.
PICK_ACCENT = "#1b9e4b"
# 🎶 A background pad that started by itself on a page not shown blinks in
# this cyan once the wall has turned there: no other state of a pad wears it.
FLASH_ACCENT = "#00b8d4"
PICK_GUARD_S = 0.3
# A pad mark the ▶ queue overrides (its 🔁: the run plays every pad once) is
# crossed out in this red, so the pad no longer promises what it won't do.
OVERRIDDEN = "#e53935"
# A bold ✕ on the 🔁, not <s>: Qt draws a strike-through one pixel thin, and
# on a coloured pad that was barely there. Rich text cannot stack two glyphs,
# so the 🔁 and its ✕ are painted into one picture (see loop_overridden_html).
LOOP_MARK_PX = 16
# ⏸ A 🎶 pad paused under a title: as tall as the badge's ▶, and as tall as the
# digits of the big time it stands in front of outside the queue. The time
# itself goes grey there: the pause is the news, how much
# is left of the bed the detail.
HELD_BADGE_PX = 6
HELD_BADGE_DROP = 1
HELD_TIME_PX = 12
HELD_TIME_DROP = 2
HELD_TIME_GREY = "#626a78"


@functools.cache
def loop_overridden_image() -> QImage:
    """🔁 with a bold red ✕ painted over it, at twice the mark's size so it
    stays sharp on a high-DPI screen."""
    side = 2 * LOOP_MARK_PX
    img = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    font = QFont()
    font.setPixelSize(int(side * 0.8))
    p.setFont(font)
    p.drawText(img.rect(), Qt.AlignmentFlag.AlignCenter, "🔁")
    pen = QPen(QColor(OVERRIDDEN), side * 0.14)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    m = side * 0.18
    p.drawLine(QPointF(m, m), QPointF(side - m, side - m))
    p.drawLine(QPointF(side - m, m), QPointF(m, side - m))
    p.end()
    return img


@functools.cache
def held_image(colour: str, height: int) -> QImage:
    """⏸ The pause mark, two bars `height` px tall in `colour`. Painted, not
    ⏸ (Windows draws that as a blue emoji tile) and not ❚❚ (two glyphs, too
    far apart). Twice the size, for a high-DPI screen."""
    width = round(height * 0.8)
    img = QImage(2 * width, 2 * height, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(colour))
    bar = img.width() * 0.4   # whole pixels at 6 and 13 px: no blurred edge
    p.drawRoundedRect(QRectF(0, 0, bar, img.height()), 1.0, 1.0)
    p.drawRoundedRect(QRectF(img.width() - bar, 0, bar, img.height()), 1.0, 1.0)
    p.end()
    return img


@functools.cache
def held_html(colour: str, height: int, drop: int = 0) -> str:
    """⏸ The pause mark as an inline picture, for a rich-text label."""
    return _inline_mark(held_image(colour, height), height, drop)


@functools.cache
def queue_mark_html(kind: str, colour: str = "#ffffff") -> str:
    """▶ / ≡ in the queue badge as a picture, level with the rank's digits.
    The glyphs sat a pixel low beside them (Marcel: "play and queue icon of
    the cartwall queue also need a bit up to be centered"), and rich text has
    no way to lift a glyph, so they are painted like the ⏸."""
    height = HELD_BADGE_PX
    if kind == "≡":
        width = height
        img = QImage(2 * width, 2 * height, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(colour))
        for y in (0, 5, 10):   # three 1 px lines, 2 px apart, at twice the size
            p.drawRect(QRectF(0, y, img.width(), 2))
        p.end()
    else:
        width = round(height * 0.8)
        img = QImage(2 * width, 2 * height, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(colour))
        p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(img.width(), img.height() / 2),
                                 QPointF(0, img.height())]))
        p.end()
    return _inline_mark(img, height, HELD_BADGE_DROP)


def _inline_mark(bars: QImage, height: int, drop: int) -> str:
    """A painted mark (at twice its size) as an inline picture for rich text."""
    width = bars.width() // 2
    # vertical-align:middle centres the picture a pixel above the digit beside
    # which it stands, so the mark sits under a clear top margin.
    height += drop
    img = QImage(bars.width(), 2 * height, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.drawImage(0, 2 * drop, bars)
    p.end()
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")  # pyright: ignore[reportCallIssue, reportArgumentType]  # the stub wants bytes, PySide6 only takes str
    uri = "data:image/png;base64," + bytes(data.toBase64().data()).decode("ascii")
    return (f"<img src='{uri}' width='{width}' height='{height}'"
            " style='vertical-align:middle'>")


@functools.cache
def loop_overridden_html() -> str:
    """The crossed-out 🔁 as an inline picture for a pad's rich-text title."""
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    loop_overridden_image().save(buf, "PNG")  # pyright: ignore[reportCallIssue, reportArgumentType]  # the stub wants bytes, PySide6 only takes str
    uri = "data:image/png;base64," + bytes(data.toBase64().data()).decode("ascii")
    return (f"<img src='{uri}' width='{LOOP_MARK_PX}'"
            f" height='{LOOP_MARK_PX}' style='vertical-align:middle'>")
# Deep blue, filling left to right over the light-blue running pad. Translucent
# on purpose: solid enough to read as the darker blue, open enough that the pad's
# own dark caption still survives on top of it.
PLAYED_BAND = (45, 108, 223, 120)
# A fading pad breathes its own colour in and out twice a second, in 25 ms
# steps: a hard 160 ms flip read as flicker, a whole second as too slow, and
# 250 ms as too hectic.
PULSE_MS = 500
PULSE_STEP_MS = 25
PULSE_MAX = 200   # never fully opaque, so the caption stays legible

SWATCH = 14             # edge of the colour square in the 🎨 menus
PAD_MIN_W = 32


def _luma(colour: str) -> float:
    """Rec. 709 luma 0–255, or -1 for anything unparseable."""
    if not (len(colour) == 7 and colour.startswith("#")):
        return -1.0
    try:
        r, g, b = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
    except ValueError:
        return -1.0
    # Weighted, not a plain average: a saturated green reads far brighter than a
    # blue with the same RGB sum, and averaging puts white text on olive.
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _text_on(colour: str) -> str:
    """Dark or light text — whichever the pad colour can actually carry."""
    return "#2b3038" if _luma(colour) > 145 else "#ffffff"


DURATIONS: dict[str, int] = {}      # path → whole seconds, 0 = unknown
# path → when an unreadable file may be asked again (time.monotonic). A share
# that is down answers only after its network timeout, and the wall restyles
# every pad several times — asking each time froze the window.
UNKNOWN_UNTIL: dict[str, float] = {}
RETRY_UNKNOWN_SECS = 30.0


def learn_duration(path: str) -> bool:
    """Read the sample's length into the cache; True when one was learned.

    Runs on the wall's file-check worker, never where the pads paint: a
    sleeping NAS answers a header read only after its timeout. Cached per
    path, so a page turn reads nothing twice. A path on someone else's share
    is never opened: that offers the Windows login to the host and hangs on a
    dead one (see planner.music.paths)."""
    if is_foreign_network(path) or path in DURATIONS:
        return False
    if time.monotonic() < UNKNOWN_UNTIL.get(path, 0.0):
        return False
    secs = read_duration(Path(path))
    if secs:
        # A real length is remembered for good. A 0 means the file was
        # missing or unreadable: it is asked again after a while, so a stick
        # that comes back shows its lengths again.
        DURATIONS[path] = secs
        UNKNOWN_UNTIL.pop(path, None)
        return True
    UNKNOWN_UNTIL[path] = time.monotonic() + RETRY_UNKNOWN_SECS
    return False


def _drag_text(key: tuple[int, int, int]) -> str:
    """The pad a drag carries, as "page,row,col": the wall may turn to another
    page before the drop."""
    return f"{key[0]},{pc.cell_key(key[1:])}"


def _dragged_key(text: str) -> tuple[int, int, int] | None:
    """The key _drag_text wrote. Anything else is no pad: None."""
    page, _comma, cell_text = text.partition(",")
    cell = pc.parse_cell(cell_text)
    return (int(page), *cell) if page.isdecimal() and cell else None


def _duration_text(path: str) -> str:
    """The sample's length, the way a PlayIt cart shows it while idle — as far
    as the file check has read it yet; no disk is touched here."""
    secs = DURATIONS.get(path, 0)
    return fmt_ms(secs * 1000) if secs > 0 else "--:--"


def pad_option_lines(pad: pc.CartPad) -> str:
    """The tooltip's lines for the options ticked on `pad`, each with what it
    does on air, one line each, every line led by a newline.

    Marcel 2026-12-06: "the cartpads tooltip should state the checked
    options and what it means for playback". The face only has marks."""
    lines = []
    if pad.loop:
        lines.append(i18n.t("🔁 Endless repeat: plays over and over until tapped again or ⏹"))
        if pad.cross_ms is not None:
            lines.append(i18n.t("🔁 Own crossover: %s s") % f"{pad.cross_ms / 1000:g}")
    if pad.background:
        lines.append(i18n.t("🎶 Background: steps aside while a title plays, "
                            "back in the pauses"))
    else:
        # `duck` stays stored on a 🎶 pad but does nothing there (no ↓ either).
        if pad.duck:
            lines.append(i18n.t("↓ Pulls the main music down while it plays"))
        if pad.duck_pads:
            lines.append(i18n.t("↓ Pulls the other pads down while it plays"))
    if pad.stops_others:
        lines.append(i18n.t("🅂 Stops the other pads when it starts"))
    if pad.skip_silence:
        lines.append(i18n.t("🔇 Starts where the music does and ends where it stops"))
    if pad.volume < 1.0:
        lines.append(i18n.t("🔉 Plays at %d %% of its level") % round(pad.volume * 100))
    if pad.fade_ms is not None:
        lines.append(i18n.t("⏱ Own fade-out: hard cut") if pad.fade_ms <= 0
                     else i18n.t("⏱ Own fade-out: %s s") % f"{pad.fade_ms / 1000:g}")
    return "".join("\n" + line for line in lines)


def _colour_icon(colour: str) -> QIcon:
    """A filled swatch for a colour menu. Reading nine colour NAMES to find the
    green one is slower than looking at nine squares."""
    pix = QPixmap(SWATCH, SWATCH)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(colour) if _luma(colour) >= 0 else QColor(IDLE_BG))
    painter.setPen(QColor(LIGHT_BORDER))
    painter.drawRoundedRect(1, 1, SWATCH - 3, SWATCH - 3, 3, 3)
    painter.end()
    return QIcon(pix)


# ─────────────────────────────────────────────────────────────────────────────
# One pad
# ─────────────────────────────────────────────────────────────────────────────
class CartPadButton(QFrame):
    """A single pad. Empty it is a drop target; filled it is a button."""

    tapped = Signal(object)              # key
    assigned = Signal(object, list)      # key, [path, …] — a library multi-select
    dropped_pad = Signal(object, object)  # the dragged pad's key, this key
    edit_requested = Signal(object)
    clear_requested = Signal(object)
    clear_one_requested = Signal(object)   # the ✕: this pad only, never the selection
    colour_requested = Signal(object, str)
    move_requested = Signal(object, int)  # key, the page it goes to
    shortcuts_requested = Signal()       # the ⌨ Keys window, on the wall's tab
    wall_settings_requested = Signal()   # ⚙ Settings, on its 🎛 Cartwall tab
    selected_requested = Signal(object, bool)   # key, add to the selection
    queue_toggled = Signal(object)       # key — Ctrl+click with ✏ off
    seek_requested = Signal(object, float)  # key, 0…1 — dragged across, ✏ off

    def __init__(self, key, parent=None):
        super().__init__(parent)
        self._key = key                  # (page, row, col)
        self._pad: pc.CartPad | None = None
        self.playing = False
        self._missing = False
        self.press: QPoint | None = None
        self.frac = 0.0                 # how much of the sample has played
        self.scrub: float | None = None  # where a drag across it would seek
        self.shortcut = ""              # the key that fires it, shown on the face
        self.default_bg = IDLE_BG
        self.editable = False           # ✏ off = a pad can only be FIRED
        self.selected = False           # part of a multi-pad edit
        self.sel_count = 0              # how many pads that edit would hit
        self.picked = False              # 🎛 under the controller's cursor
        self.flashing = False            # 🎶 blinking: it just started off-screen
        self.page_names: list[str] = []  # the wall's pages, for 📄 Move to page
        self.queue_rank = 0             # ▶ place in the wall's queue, 0 = none
        self.queue_running = False      # the pad the queue's run fired last
        self.queue_alone = False        # nothing else is queued
        self.held = False               # ⏸ a 🎶 pad paused under a title
        self.wall_muted = False         # 🔇 the wall is silent: no sound, no duck
        self.time_text = ""             # the big middle line, without its ⏸
        self.fg = _text_on(PLAY_BG)    # the pad's text colour, for the ⏸
        self.fading = False
        self.pulse_t = 0                # ms into the current breath
        self.sheet: str | None = None   # the style sheet last set
        self.blink = QTimer(self)
        self.blink.setInterval(PULSE_STEP_MS)
        self.blink.timeout.connect(self._flash)
        # Small enough that a whole 8-wide wall still fits a side dock the user
        # can narrow; the size policy is what makes pads big on a wide wall.
        self.setMinimumSize(PAD_MIN_W, 46)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Expanding)
        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(6, 4, 6, 4)
        lyt.setSpacing(0)
        self._title = QLabel("")
        self._title.setWordWrap(True)
        # Rich text for the 🅂 mark's own size; _restyle escapes the title.
        self._title.setTextFormat(Qt.TextFormat.RichText)
        self._title.setAlignment(Qt.AlignmentFlag.AlignHCenter
                                 | Qt.AlignmentFlag.AlignTop)
        # Big and dead centre: the running time is what the operator reads from
        # two metres away with a microphone in the other hand.
        self.time = QLabel("")
        self.time.setObjectName("cartTime")
        self.time.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.key_lbl = QLabel("")
        self.key_lbl.setObjectName("cartKey")     # styled separately: light grey
        self.key_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft
                                   | Qt.AlignmentFlag.AlignBottom)
        # Ignored, not Preferred: otherwise the widest caption sets a floor under
        # the whole wall and a side dock can never be narrowed. Text clips instead.
        for label in (self._title, self.time, self.key_lbl):
            label.setSizePolicy(QSizePolicy.Policy.Ignored,
                                label.sizePolicy().verticalPolicy())
        # ✏ only: emptying a pad without going through the right-click menu.
        # Bottom right, because that corner is the one nothing else uses and it
        # is the furthest point from where a tap lands.
        self.del_btn = QToolButton(self)
        self.del_btn.setObjectName("cartDel")
        self.del_btn.setText("✕")
        self.del_btn.setToolTip("Clear this pad")
        name_by_tip(self.del_btn)
        self.del_btn.setAutoRaise(True)
        self.del_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.del_btn.setFixedSize(16, 16)
        self.del_btn.clicked.connect(
            lambda: self.clear_one_requested.emit(self._key))
        self.del_btn.hide()
        # ▶ "≡ 2": second in the queue, "▶ 2" while the run plays it. In the
        # corner ✕ takes with ✏ on — the badge only shows with ✏ off.
        self.queue_lbl = QLabel("")
        self.queue_lbl.setObjectName("cartQueue")
        self.queue_lbl.setTextFormat(Qt.TextFormat.RichText)   # for the ⏸ mark
        self.queue_lbl.hide()
        # Title on top, time filling the middle, slot key in the bottom corner.
        # The stretch goes to the TIME, so it stays centred as the pad grows.
        lyt.addWidget(self._title)
        lyt.addWidget(self.time, 1)
        foot = QHBoxLayout()
        foot.setContentsMargins(0, 0, 0, 0)
        foot.setSpacing(2)
        # Stretch on the LABEL, never a spacer: the key label is Ignored-policy
        # and a spacer beside one squeezes it to nothing.
        foot.addWidget(self.key_lbl, 1)
        foot.addWidget(self.queue_lbl, 0, Qt.AlignmentFlag.AlignBottom)
        foot.addWidget(self.del_btn, 0, Qt.AlignmentFlag.AlignBottom)
        lyt.addLayout(foot)
        self._restyle()

    def key(self):
        return self._key

    def pad(self) -> pc.CartPad | None:
        return self._pad

    def set_pad(self, pad: pc.CartPad | None, missing: bool = False) -> None:
        self._pad = pad
        self._missing = missing
        if pad is None:
            self.playing = False
            self.held, self.frac, self.scrub = False, 0.0, None   # #129
            self.set_fading(False)
        self._restyle()

    def show_pad(self, key, pad: pc.CartPad | None, missing: bool,
                 playing: bool, held: bool) -> None:
        """A page turn: this cell now shows another page's pad. Nothing of the
        pad before carries over, and the look is worked out once."""
        self._key = key
        self._pad = pad
        self._missing = missing
        self.playing = playing and pad is not None
        self.held = held and pad is not None
        self.press = None
        self.frac, self.scrub = 0.0, None
        self.time_text = ""
        self.set_fading(False)
        self._restyle()

    def set_default_colour(self, colour: str) -> None:
        self.default_bg = colour or IDLE_BG
        self._restyle()

    def set_shortcut(self, text: str) -> None:
        if text == self.shortcut:
            return
        self.shortcut = text
        self._restyle()

    def set_editable(self, editable: bool) -> None:
        """✏ off is the tournament state: pads fire, and nothing else. No drops,
        no drags, no right-click, no browse dialog on an empty pad — a wall you
        can rearrange by accident with a running heat is a hazard."""
        self.editable = bool(editable)
        self.scrub = None          # a scrub cannot carry over into edit (#129)
        self.setAcceptDrops(self.editable)
        self._restyle()

    def set_selected(self, selected: bool, count: int = 0) -> None:
        """Part of a multi-pad edit — recolour six pads in one go instead of six
        right-clicks. `count` is only there so the menu can say how many."""
        selected = bool(selected)
        if (selected, count) == (self.selected, self.sel_count):
            return
        self.selected = selected
        self.sel_count = count
        self._restyle()

    def set_picked(self, picked: bool) -> None:
        """🎛 Under the controller's cartwall cursor: the pad its push plays."""
        if bool(picked) != self.picked:
            self.picked = bool(picked)
            self._restyle()

    def set_flash(self, on: bool) -> None:
        """🎶 One beat of the blink that shows where a pad started (see
        CartwallWidget.reveal)."""
        if bool(on) != self.flashing:
            self.flashing = bool(on)
            self._restyle()

    def set_queue(self, rank: int, running: bool, alone: bool = False) -> None:
        """▶ Where the pad stands in the wall's queue (0 = not in it), whether
        it is the one the queue's run fired last, and whether it is the only one
        queued: then it follows itself, so its 🔁 still holds."""
        state = (rank, running, alone)
        if state == (self.queue_rank, self.queue_running, self.queue_alone):
            return
        self.queue_rank, self.queue_running, self.queue_alone = state
        self._restyle()

    def set_wall_muted(self, muted: bool) -> None:
        """🔇 The wall is muted: the tooltip says why the pad is not heard."""
        if muted == self.wall_muted:
            return
        self.wall_muted = muted
        self._restyle()

    def set_held(self, held: bool) -> None:
        """⏸ The pad is a 🎶 background pad paused while a title plays."""
        if held != self.held:
            self.held = held
            self._restyle()

    def set_playing(self, playing: bool) -> None:
        if playing != self.playing:
            self.playing = playing
            if not playing:
                self.frac = 0.0
                self.held = False
                self.set_fading(False)
                self._set_time(
                    _duration_text(self._pad.path) if self._pad else "")
            self._restyle()

    def set_fading(self, fading: bool) -> None:
        """Pulse while a pad fades out, so a 1 s tail is still visibly a pad
        on its way out rather than one that ignored the tap."""
        if fading == self.fading:
            return
        self.fading = fading
        self.pulse_t = 0
        if fading:
            self.blink.start()
        else:
            self.blink.stop()
        self.update()

    def _flash(self) -> None:
        # Only a repaint: a restyle per step would relayout the pad.
        self.pulse_t = (self.pulse_t + PULSE_STEP_MS) % PULSE_MS
        self.update()

    def _pulse_alpha(self) -> int:
        """How strongly the pad's own colour shows over the running blue right
        now: 0 at the start of a breath, PULSE_MAX at its middle."""
        if not self.fading:
            return 0
        swell = (1 - math.cos(2 * math.pi * self.pulse_t / PULSE_MS)) / 2
        return int(round(PULSE_MAX * swell))

    def set_remaining(self, ms_left: int, frac: float) -> None:
        if self._pad is None:
            return
        if self.scrub is None:       # mid-drag the band shows the mouse
            self.frac = max(0.0, min(1.0, frac))
        # Inside the ▶ queue's run the pad plays once, so it counts down.
        if self._pad.loop and (not self.queue_running or self.queue_alone):
            self._set_time("∞")
        elif ms_left < 0:
            self._set_time("--:--")
        else:
            self._set_time(fmt_ms(ms_left))
        self.update()      # repaint the progress band

    def _set_time(self, text: str) -> None:
        """The big middle line."""
        self.time_text = text
        if self._held_in_middle():
            text = (f"{held_html(self.fg, HELD_TIME_PX, HELD_TIME_DROP)}"
                    f" <span style='color:{HELD_TIME_GREY}'>{text}</span>")
        self.time.setText(text)

    def _held_in_middle(self) -> bool:
        """⏸ A held pad outside the queue: the pause mark takes the time's
        place, the time follows it in grey (Marcel: "when a pad is paused
        show the length in grey, remove the ()"). In the queue the badge
        says it."""
        return (not self.editable and self._pad is not None
                and self.playing and self.held and self.queue_rank == 0)

    # ── looks ────────────────────────────────────────────────────────────────
    def _restyle(self) -> None:
        # There is nothing to clear on an empty pad, and nothing to clear at all
        # while the wall is locked.
        self.del_btn.setVisible(self.editable and self._pad is not None)
        # ✏ shows the queue too (Marcel 2026-12-06: "if we are in edit mode of
        # cartwall we need to also see background badges/queue icons").
        queued = self._pad is not None and self.queue_rank > 0
        # ⏸ A bed paused under the title: in the queue its ▶ turns into the
        # pause mark; outside it the mark takes the time's place (_set_time).
        self.queue_lbl.setVisible(queued)
        if queued and self.playing and self.held:
            self.queue_lbl.setText(
                f"{held_html('#ffffff', HELD_BADGE_PX, HELD_BADGE_DROP)}"
                f" {self.queue_rank}")
        elif queued:
            mark = "▶" if self.queue_running and self.playing else "≡"
            self.queue_lbl.setText(f"{queue_mark_html(mark)} {self.queue_rank}")
        if self._pad is None:
            self._title.setText("＋" if self.editable else "")
            self._set_time("")
            self.key_lbl.setText("")
            self.setToolTip(
                "Drop one or more audio files here, or click to browse"
                if self.editable else "Empty — switch ✏ Edit on to fill it")
            self._set_sheet(
                "QFrame { border: 1px dashed #b9c0cc; border-radius: 6px;"
                " background: transparent; }"
                "QLabel { border: 0; color: #9aa3b2; background: transparent; }")
            return

        title = pc.pad_title(self._pad)
        marks = ""
        if self._pad.loop and queued and not self.queue_alone:
            # Every tap on a queued pad starts the run, and the run never loops.
            marks += f" {loop_overridden_html()}"
        elif self._pad.loop:
            marks += " 🔁"
        if not self._pad.background and (self._pad.duck or self._pad.duck_pads):
            # Not 🔈: Windows draws that as a pale grey emoji, lost on a
            # coloured pad. The arrow takes the pad's text colour, like ♫.
            # One pull (the main music or the other pads) is the plain arrow,
            # both pulls the double-lined ⇓ (U+21D3): the line under the arrow
            # (⤓) was too small to tell apart, bold does nothing to the plain
            # glyph (Segoe UI has no bold form of it), and ↓↓ and ⇊ read as
            # two marks (all rendered and compared).
            if self._pad.duck and self._pad.duck_pads:
                marks += " ⇓"
            else:
                marks += " ↓"
        if self._pad.background:
            # The plain note, not the purple 🎶 emoji: it takes the pad's text
            # colour and so reads on every pad colour.
            marks += " ♫"
        if self._pad.stops_others:
            # A boxed S, not ■ (reads as the pad's own stop button) and not a
            # bare S (reads as part of the title). At the title's 11 px the
            # box's S is too small to read; 16 px stood out, 14 px is the size
            # asked for.
            marks += " <span style='font-size:14px'>\U0001F142</span>"
        if self._pad.volume < 1.0:
            marks += f" {int(round(self._pad.volume * 100))}%"
        self._title.setText(("⚠ " if self._missing else "")
                            + html.escape(title, quote=False) + marks)
        if not self.playing:
            # Idle pads show how long the sample IS; a running one counts down.
            self.time_text = _duration_text(self._pad.path)
        self.key_lbl.setText(self.shortcut)
        # As typed: Qt shows a tooltip that looks like markup as markup (#130).
        self.setToolTip(plain_tip(
            f"{title}\n{self._pad.path}"
            + pad_option_lines(self._pad)
            + (i18n.t("\nKey: %s") % self.shortcut if self.shortcut else "")
            + (i18n.t("\n⚠️ File not found") if self._missing else "")
            + self._muted_hint()
            + self._queue_hint(queued)))

        if self._missing:
            bg, border = GONE_BG, "#c9ced6"
            fg = "#8a8f98"
        elif self.playing:
            # Light blue for "this one is up", so the deep-blue progress band
            # painted over it in paintEvent stays legible against it.
            bg, border = PLAY_BG, PLAY_BORDER
            fg = _text_on(PLAY_BG)
        else:
            bg = self._pad.colour or self.default_bg
            border = LIGHT_BORDER if _luma(bg) > 225 else IDLE_BORDER
            fg = _text_on(bg)
        self.fg = fg   # the ⏸ in front of the time takes it
        self._set_time(self.time_text)
        # The slot key is a hint, not information the operator reads mid-heat —
        # light grey, so it never competes with the title next to it.
        key_fg = "#8f96a3" if fg == "#2b3038" else "#dfe3ea"
        # A selected pad is outlined, never filled: a fill would collide with the
        # blues that mean "running", and with the pad's own colour. The outline
        # is ✏'s amber, so it reads as part of the edit — but an amber pad
        # would swallow it, so that one gets the dark edge.
        sel = SEL_BORDER if bg.lower() == EDIT_ACCENT else EDIT_ACCENT
        if self.flashing:
            edge = f"3px solid {FLASH_ACCENT}"
        elif self.selected:
            edge = f"3px solid {sel}"
        elif self.picked and not self.editable:
            # Over the queue's edge: the cursor is what the push plays, and
            # the queue keeps its badge.
            edge = f"3px solid {PICK_ACCENT}"
        elif queued:
            edge = f"2px solid {QUEUE_ACCENT}"
        else:
            edge = f"1px solid {border}"
        self._set_sheet(
            f"QFrame {{ border: {edge}; border-radius: 6px;"
            f" background: {bg}; }}"
            f"QLabel {{ border: 0; background: transparent; color: {fg};"
            " font-size: 11px; }"
            f"QLabel#cartKey {{ color: {key_fg}; }}"
            "QLabel#cartTime { font-size: 17px; font-weight: 600; }"
            # White on navy: it has to read on every pad colour.
            f"QLabel#cartQueue {{ background: {QUEUE_ACCENT}; color: #ffffff;"
            " border-radius: 3px; padding: 0 3px; font-weight: 700; }"
            f"QToolButton#cartDel {{ border: 0; padding: 0; background:"
            f" transparent; color: {key_fg}; font-size: 11px; }}"
            f"QToolButton#cartDel:hover {{ color: {fg};"
            " background: rgba(0, 0, 0, 0.12); border-radius: 3px; }")

    def _set_sheet(self, sheet: str) -> None:
        # Setting a style sheet re-polishes the pad and its labels even when
        # nothing in it changed; a page turn restyles every pad.
        if sheet != self.sheet:
            self.sheet = sheet
            self.setStyleSheet(sheet)

    def _muted_hint(self) -> str:
        """🔇 The tooltip's line on a muted wall; a ducking pad adds that it
        leaves the music alone then."""
        if not self.wall_muted:
            return ""
        return (i18n.t("\n🔇 Cartwall is muted: this pad is not heard")
                + (i18n.t("\n↓ Muted, so it does not duck the music")
                   if self._pad is not None and self._pad.duck
                   and not self._pad.background else ""))

    def _queue_hint(self, queued: bool) -> str:
        """The tooltip's ▶ queue line — only while the wall is being played,
        since that is the only time Ctrl+click means the queue."""
        if self.editable:
            return ""
        if queued:
            return (i18n.t("\n▶ Queue: place %d — Ctrl+click takes it out")
                    % self.queue_rank
                    + (i18n.t("\n🔁 Loop is off in the queue: it plays once")
                       if self._pad is not None and self._pad.loop
                       and not self.queue_alone else ""))
        if self._pad is None or not self._pad.background:
            return ""        # only 🎶 pads may join (pc.toggle_queue)
        return i18n.t("\nCtrl+click: into the ▶ queue")

    def paintEvent(self, e):
        """Draw the stylesheet background first, then a fading pad's pulse,
        then wash the played part of the sample over it left to right."""
        opt = QStyleOption()
        opt.initFrom(self)
        painter = QPainter(self)
        self.style().drawPrimitive(
            QStyle.PrimitiveElement.PE_Widget, opt, painter, self)
        alpha = self._pulse_alpha()
        if alpha and self._pad is not None:
            # The pad's own colour again, so the eye reads "this one is
            # letting go", not "this one changed".
            own = QColor(self._pad.colour or self.default_bg)
            own.setAlpha(alpha)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(own)
            painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 5, 5)
        width = int(round(self.width() * self.frac)) if self.playing else 0
        if width > 0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(*PLAYED_BAND))
            painter.drawRect(0, 0, width, self.height())

    # ── mouse ────────────────────────────────────────────────────────────────
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.press = e.position().toPoint()
        elif e.button() == Qt.MouseButton.RightButton:
            self._context_menu(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        if self.press is None or self._pad is None:
            return
        moved = (e.position().toPoint() - self.press).manhattanLength()
        if not self.editable:
            # Playing the wall, a drag across a running pad picks the spot to
            # jump to: the played band follows the mouse until it lets go.
            if self.scrub is not None or (
                    self.playing and moved >= QApplication.startDragDistance()):
                width = max(1, self.width())
                self.scrub = max(0.0, min(1.0, e.position().x() / width))
                self.frac = self.scrub
                self.update()
            return
        if moved < QApplication.startDragDistance():
            return
        self.press = None
        mime = QMimeData()
        mime.setData(PAD_MIME, _drag_text(self._key).encode())
        mime.setUrls([QUrl.fromLocalFile(str(self._pad.path))])
        drag = QDrag(self)
        drag.setMimeData(mime)
        # Copy only: a Move dropped on Explorer or a mail window took the
        # sample off the disk and every pad using it went red (#121). The
        # wall's own drop accepts whatever action is proposed.
        drag.exec(Qt.DropAction.CopyAction)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton or self.press is None:
            return
        self.press = None
        frac, self.scrub = self.scrub, None
        # Ctrl on the release is still the ▶ queue's toggle; the next tick
        # puts the band back where the pad really is.
        if frac is not None and not e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.seek_requested.emit(self._key, frac)
            return
        if not self.rect().contains(e.position().toPoint()):
            return      # pressed here, let go elsewhere: not a tap (#125)
        if self._pad is None:
            if self.editable:
                self._browse()
        elif self.editable:
            # While ✏ is on a click SELECTS instead of firing: building a wall
            # must not set off every pad you touch. Ctrl or Shift adds to the
            # selection, so one right-click can then recolour all of them.
            self.selected_requested.emit(
                self._key,
                bool(e.modifiers() & (Qt.KeyboardModifier.ControlModifier
                                      | Qt.KeyboardModifier.ShiftModifier)))
        elif e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            # Playing the wall, Ctrl+click puts the pad into the ▶ queue or
            # takes it out again — and never fires it.
            self.queue_toggled.emit(self._key)
        else:
            self.tapped.emit(self._key)

    def _context_menu(self, pos) -> None:
        if not self.editable:
            # Playing the wall: nothing here may change a pad, but the wall's
            # own settings and keys are one right-click away — ✏'s ⌨ button
            # is hidden until then.
            menu = QMenu(self)
            menu.addAction(i18n.t("⚙  Cartwall settings…"),
                           self.wall_settings_requested.emit)
            menu.addAction("⌨  Shortcuts…", self.shortcuts_requested.emit)
            menu.exec(pos)
            menu.deleteLater()      # built per click: kept, the pad collects them
            return
        if self._pad is not None and not self.selected:
            # Right-clicking outside the selection works on THAT pad, the way
            # every file manager behaves — the old selection is dropped.
            self.selected_requested.emit(self._key, False)
        menu = QMenu(self)
        # How many pads the actions below will hit, so nothing is recoloured by
        # surprise.
        many = (i18n.t("  (%s pads)") % self.sel_count
                if self.sel_count > 1 else "")
        if self._pad is None:
            menu.addAction("📂  Assign files…", self._browse)
        else:
            menu.addAction(i18n.t("⚙  Settings…") + many,
                           lambda: self.edit_requested.emit(self._key))
            # Colour straight from the right-click: recolouring a wall one pad at
            # a time through the settings dialog is four clicks per pad.
            colours = menu.addMenu(i18n.t("🎨  Colour") + many)
            for name, value in PAD_COLOURS.items():
                act = colours.addAction(
                    _colour_icon(value or self.default_bg), name,
                    lambda v=value: self.colour_requested.emit(self._key, v))
                act.setCheckable(True)
                act.setChecked(self._pad.colour == value)
            # 📄 Onto another page of the wall, without dragging it across.
            move = menu.addMenu(i18n.t("📄  Move to page") + many)
            for index, name in enumerate(self.page_names):
                if index != self._key[0]:
                    move.addAction(name, lambda i=index: self.move_requested.emit(
                        self._key, i))
            move.setEnabled(len(self.page_names) > 1)
            menu.addAction(i18n.t("🗑  Clear pad") + many,
                           lambda: self.clear_requested.emit(self._key))
        # No ⌨ here: building the wall, the menu is about this pad, and ⌨
        # sits in the toolbar next to ✏.
        menu.exec(pos)
        menu.deleteLater()

    def set_page_names(self, names: list[str]) -> None:
        """The wall's pages as the page label names them."""
        self.page_names = list(names)

    def _browse(self) -> None:
        exts = " ".join(f"*{x}" for x in AUDIO_EXTS)
        paths = ask.open_files(
            self, "Choose samples — the first lands here, the rest fill up",
            music_browse_dir(), f"Audio files ({exts});;All files (*)")
        if paths:
            remember_browse_dir(paths[0])
            self.assigned.emit(self._key, [os.path.normpath(p) for p in paths])

    # ── drag & drop ──────────────────────────────────────────────────────────
    @staticmethod
    def _audio_urls(mime) -> list[str]:
        """Every audio file in the drop, in the order it was dragged — a library
        multi-select arrives as one drop and fills the free slots after this one."""
        return [
            # toLocalFile() hands back forward slashes even on Windows; the
            # stored path is shown in tooltips and compared with library
            # paths, so normalise it to what the rest of the app writes.
            os.path.normpath(url.toLocalFile())
            for url in mime.urls()
            if url.isLocalFile() and url.toLocalFile().lower().endswith(AUDIO_EXTS)
        ]

    def _welcomes(self, mime) -> bool:
        """setAcceptDrops(False) already turns real drags away while ✏ is off;
        this is the same rule where the handlers can be reached directly."""
        return self.editable and bool(mime.hasFormat(PAD_MIME)
                                       or self._audio_urls(mime))

    def dragEnterEvent(self, e):
        if self._welcomes(e.mimeData()):
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        if self._welcomes(e.mimeData()):
            e.acceptProposedAction()
        else:
            e.ignore()

    def dropEvent(self, e):
        if not self.editable:
            e.ignore()
            return
        mime = e.mimeData()
        if mime.hasFormat(PAD_MIME):
            src = _dragged_key(bytes(mime.data(PAD_MIME)).decode())
            if src is not None and src != self._key:
                self.dropped_pad.emit(src, self._key)
            e.acceptProposedAction()
            return
        paths = self._audio_urls(mime)
        if paths:
            # A track dragged out of a deck offers Copy | Move | Link — take the
            # copy, or the deck would lose the row we just borrowed.
            e.setDropAction(Qt.DropAction.CopyAction)
            e.accept()
            self.assigned.emit(self._key, paths)
            return
        e.ignore()
