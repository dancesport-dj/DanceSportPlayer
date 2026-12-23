"""🖥 Presenter screen: the running dance with its title and the next three,
big enough to read from across the hall, on any monitor.

Laid out after the iPad app's "Now dancing" view — black, the dance name as the
hero, the title small and grey under it, a capsule progress bar with elapsed
and remaining time, and the up-next list as numbered rows.
"""
import logging
from collections.abc import Callable
from typing import cast

from PySide6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QFontMetrics,
    QGuiApplication,
    QIcon,
    QPixmap,
)
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsEffect,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLayout,
    QSizePolicy,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from planner import i18n, terms
from player.presenter import fill_screen
from player.presenter.presenter_widgets import (  # noqa: F401 (moved; kept importable here)
    Label,
    PictureGround,
    ProgressBar,
    ScrollLabel,
    TimetableView,
    _qcolor,
    baseline_pads,
)
from player.widgets.sf_icons import (
    backward,
    envelope_heart,
    forward,
    pause,
    pause_circle,
    play_circle,
    sliders,
    speaker,
    speaker_low,
    speaker_mute,
    xmark_circle,
)
from shared.appearance.icons import pixmap as icon_pixmap
from shared.appearance.presenter_picture import chosen_theme
from shared.appearance.presenter_theme import DEFAULT_KEY, theme_for
from shared.widgets import name_by_tip

log = logging.getLogger("dancesport.gui.presenter")

# The clock is read off this poll, so the poll IS the clock's resolution: at
# 400 ms the displayed second changed 0.8 s after one boundary and 1.2 s after
# the next, which reads as a stopwatch running unevenly next to the player's
# own. 100 ms keeps the step within a tenth. The tick itself stays cheap —
# a refresh that changes nothing but the time skips the fitting pass.
REFRESH_MS = 100
NEXT_COUNT = 3
# How much of the running order stands on the screen at once: the line the
# evening is on, the one behind it and the next two. A programme on a wall is
# not read end to end — the hall looks up to see where it is and what comes
# next, and four lines it can read from the back are worth more than twelve it
# cannot. One line behind rather than two puts the evening near the top of the
# block, where the eye goes first.
TT_PAST = 1
TT_NEXT = 2
TT_ROWS = TT_PAST + 1 + TT_NEXT
# A line of type stands this much taller than its pixel size (Segoe UI at 33 px
# fills 44). The running order divides the screen up in these before it knows
# what size it is setting, so it has to be a number rather than a measurement.
LINE = 1.35
# The dance is the hero line; it may shrink to this fraction of its size to fit.
# Every other line keeps its size and scrolls instead.
MIN_SCALE = 0.4
# …and everything together may step down to this fraction to stay inside a
# short screen. Below it the screen is too small for what it is asked to show.
MIN_FIT = 0.6
# The colours live in shared.appearance.presenter_theme now — the screen is built in the
# default theme and repainted by `set_theme`.
BLINK_MS = 450
# How long one page takes to fade out, and the next one in.
FADE_MS = 550
# The hero line the desk sends for the between-songs break. No emoji in it: it
# would be the one glyph on the screen coming out of somebody else's font, next
# to a foot row of hand-painted icons. The painted ⏸ that replaced it is off for
# now — the word alone is what the hall gets; flip PAUSE_MARK to bring it back.
PAUSE_TEXT = "Pause"
PAUSE_MARK = False
# The face the running order sets its times in: a column of times only lines up
# under itself in a mono one.
MONO = ("Consolas", "monospace")
# The centre column, as a fraction of the window width (the iPad caps it too —
# a queue running the full width of a beamer is unreadable).
COL_FRAC = 0.62
# 📨 The guest QR code: at most this fraction of the window height, and this
# far clear of the centre column.
QR_FRAC = 0.26
QR_GAP = 16


def _hall(text: str) -> str:
    """A label or tooltip of this screen in the hall's language: German when
    the German dance terms are kept, so the names it shows and the frame
    around them agree (planner.terms.hall_language)."""
    return i18n.translate(text, terms.hall_language())



class PresenterWindow(QWidget):
    """Audience-facing display, driven by a state callback.

    `state_cb()` returns (dance, title, (played, left, ending, fraction),
    [(dance, title[, asked]), …], (dance, title)) — what plays now, how far it is in,
    what is queued behind it and what was played before it. Polled rather than pushed: this is a pure display, and the
    playback state it mirrors changes from a dozen places."""

    closed = Signal()
    controlsToggled = Signal(bool)   # 🎛 transport shown / hidden (persisted)
    lastToggled = Signal(bool)       # 🕘 last-played line shown / hidden
    timetableRequested = Signal()    # 🕒 open the timetable editor
    prevRequested = Signal()         # ⏮ previous title
    playPauseRequested = Signal()    # ⏯ play / pause
    nextRequested = Signal()         # ⏭ next title
    breakRequested = Signal()        # ☕ over to the break music
    duckPressed = Signal()           # 🔉 full → duck → mute → full

    def __init__(self, state_cb, parent=None):
        # An own top-level window, but owned by the main window: it then closes
        # with the app instead of keeping it alive on a second monitor.
        super().__init__(parent, Qt.WindowType.Window)
        self.state_cb = state_cb
        self.last_state = None
        self.font_h = None   # what the fonts were last sized for
        self.last_shown = False   # …is the 🕘 block really on the screen?
        self.rows_shown = 0       # …and how many queue rows stand under it
        self.base_px = {}   # label → its font size for the current height
        # Set by MainWindow: music running (the ⏯ glyph), a 📨 wish on air (its letter).
        self.playing_cb: Callable[[], bool] | None = None
        self.now_asked_cb: Callable[[], bool] | None = None
        self.controls_on = False
        self.last_on = False
        self.has_upcoming = False
        self.upcoming = []        # the queue as last handed over
        self.play_shown = None   # the state the ⏯ icon currently shows
        self.ducked = False
        self._muted = False   # 🔇 the duck button's third state
        self.btn_px = 24
        self.pause_mark = None   # the ⏸ of the break, at the current size
        self.timetable = None    # 🕒 the evening's running order, once handed over
        self.fade_target = None  # the page a running fade is on its way to
        self.anim = None
        # The palette everything below is built in. Two registries record which
        # theme colour each widget wears, so a theme change repaints them all
        # from one place instead of restating the mapping a second time.
        self.theme = theme_for(DEFAULT_KEY)
        self.ground = PictureGround()   # 🖼 a picture theme's picture
        # What the hero line falls back to when a theme names no face of its own.
        self.base_family = self.font().family()
        self.styled = []   # (_ScrollLabel, theme field, css)
        self.plain = []    # (widget, theme field, css template with {c})
        self.setWindowTitle("🖥  Presenter — DanceSport Player")
        # An explicit minimum, small: without one the window inherits the
        # layout's, and a block switched on could then force it wider than the
        # monitor it is shown on. The sizing pass below keeps the content
        # inside instead.
        self.setMinimumSize(320, 240)
        self.setStyleSheet(f"background:{self.theme.bg};")

        self.outer = outer = QVBoxLayout(self)
        outer.setContentsMargins(48, 36, 48, 26)
        outer.setSpacing(10)
        # 🎵 ⇄ 🕒 Two pages under one foot row: what is playing, and the
        # evening's running order. Stacked rather than swapped in and out, so
        # the fade between them has both of them to fade.
        self.stack = QStackedWidget()
        self.music_page = QWidget()
        self.time_page = TimetableView()
        # The running order does not get a vote on the fitting pass. A stack is
        # as tall as its tallest page, so without this the programme's own
        # height would size the music page's fonts — and the running order has
        # no minimum worth defending: it sets itself to whatever height it is
        # given, which is exactly the height the music page needs.
        self.time_page.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        self.stack.addWidget(self.music_page)
        self.stack.addWidget(self.time_page)
        outer.addWidget(self.stack, 1)

        lyt = QVBoxLayout(self.music_page)
        lyt.setContentsMargins(0, 0, 0, 0)
        lyt.setSpacing(10)
        lyt.addStretch(1)

        self._build_now(lyt)

        lyt.addStretch(1)

        self._build_queue(lyt)

        self.lines = (self.dance_lbl, self.title_lbl, self.played_lbl,
                       self.left_lbl, self.last_lbl, self.last_sub_lbl,
                       *self.next_lbls, *self.next_sub_lbls)

        foot = self._build_foot()
        outer.addSpacing(10)
        outer.addLayout(foot)

        self._build_guest_qr()

        self._scale_fonts()   # base sizes for a first _refresh before any resize

        self._make_timers()

    def _build_now(self, lyt):
        """🎵 The running dance and its title, big, over the progress and times."""
        # ── The running dance, big, with its title under it ──────────────────
        self.dance_lbl = self._line("hero", "font-weight:800;")
        self.dance_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_lbl = self._line("sub")
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_lbl.badge_color_of = self.dance_lbl   # 📨 in its dance's colour, as up next
        lyt.addWidget(self.dance_lbl)
        lyt.addWidget(self.title_lbl)

        # ── Progress: bar, elapsed left, remaining right ─────────────────────
        self.bar = ProgressBar()
        lyt.addSpacing(6)
        lyt.addWidget(self.bar)
        time_row = QHBoxLayout()
        self.played_lbl = self._line("sub", "font-family:Consolas,monospace;")
        self.left_lbl = self._line("left", "font-family:Consolas,monospace;")
        self.left_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        time_row.addWidget(self.played_lbl, 1)
        time_row.addWidget(self.left_lbl, 1)
        lyt.addLayout(time_row)

    def _build_queue(self, lyt):
        """🕘 The last-played line and the numbered queue, in one centred column."""
        # ── Up next, as numbered rows in a centred column ────────────────────
        self.next_box = QWidget()
        box = QVBoxLayout(self.next_box)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        # ── 🕘 What was played before this, at the head of the same column ──
        # Same width, same indent, the same two lines as a queue row — only
        # greyer, and with no number: it is not step 0 of the running order,
        # it is what the running order has already spent.
        self.last_wrap = QWidget()
        lb = QVBoxLayout(self.last_wrap)
        lb.setContentsMargins(0, 0, 0, 0)
        lb.setSpacing(0)
        self.last_hdr = Label(_hall("Last"))
        self._tint(self.last_hdr, "sub", "color:{c};font-weight:600;")
        lb.addWidget(self.last_hdr)
        lb.addSpacing(6)
        last_row = QWidget()
        lrl = QHBoxLayout(last_row)
        lrl.setContentsMargins(0, 7, 0, 7)
        lrl.setSpacing(14)
        self.last_num = Label("")     # blank, but as wide as the queue's "1"
        lcol = QVBoxLayout()
        lcol.setContentsMargins(0, 0, 0, 0)
        lcol.setSpacing(0)
        self.last_lbl = self._line("sub", "font-weight:700;")
        self.last_sub_lbl = self._line("past")
        lcol.addWidget(self.last_lbl)
        lcol.addWidget(self.last_sub_lbl)
        lrl.addWidget(self.last_num)
        lrl.addLayout(lcol, 1)
        lb.addWidget(last_row)
        lb.addSpacing(18)
        self.last_wrap.setVisible(False)
        box.addWidget(self.last_wrap)

        self.next_hdr = Label(_hall("Next dances"))
        self._tint(self.next_hdr, "sub", "color:{c};font-weight:600;")
        box.addWidget(self.next_hdr)
        box.addSpacing(6)

        self.next_lbls = []        # the dance of each queued title
        self.next_sub_lbls = []    # …and the title itself, small and grey
        self.next_num_lbls = []
        self.next_rows = []       # (row widget, divider above it or None)
        for i in range(NEXT_COUNT):
            div = None
            if i:
                div = QFrame()
                div.setFrameShape(QFrame.Shape.HLine)
                div.setFixedHeight(1)
                self._tint(div, "div", "background:{c};border:none;")
                box.addWidget(div, 0, Qt.AlignmentFlag.AlignLeft)   # width: _fit
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 7, 0, 7)
            rl.setSpacing(14)
            num = Label(str(i + 1))
            self._tint(num, "sub", "color:{c};font-family:Consolas,monospace;")
            num.setAlignment(Qt.AlignmentFlag.AlignRight
                             | Qt.AlignmentFlag.AlignVCenter)
            col = QVBoxLayout()
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(0)
            # The one coming up next is the orange one — the same accent the
            # iPad app puts on the head of its queue.
            dance = self._line("up" if i == 0 else "hero",
                               "font-weight:700;" if i == 0 else "")
            sub = self._line("sub")
            col.addWidget(dance)
            col.addWidget(sub)
            rl.addWidget(num)
            rl.addLayout(col, 1)
            box.addWidget(row)
            sub.badge_color_of = dance   # 📨 the wish icon wears its dance's colour
            self.next_lbls.append(dance)
            self.next_sub_lbls.append(sub)
            self.next_num_lbls.append(num)
            self.next_rows.append((row, div))
        centred = QHBoxLayout()
        centred.addStretch(1)
        centred.addWidget(self.next_box)
        centred.addStretch(1)
        lyt.addLayout(centred)

    def _build_foot(self):
        """The foot row: the switches, the transport, the dismiss."""
        # ── Foot: the switches, the transport and the dismiss ────────────────
        # Three equal columns rather than stretches: the transport belongs in
        # the middle of the *screen*, and the switches on the left are wider
        # than the ✕ on the right.
        foot = QGridLayout()
        foot.setContentsMargins(0, 0, 0, 0)
        self.ctl_btn = self._foot_btn("Show the transport on this screen")
        self.ctl_btn.clicked.connect(self._toggle_controls)
        self.last_btn = self._foot_btn("Show the title played before this one")
        self.last_btn.clicked.connect(self._toggle_last)
        # 🕒 …and the page with the evening's running order on it. Hidden while
        # no timetable has been typed — a button onto an empty screen is worse
        # than no button.
        self.time_btn = self._foot_btn("Show the timetable  ·  T\nRight-click to edit it")
        self.time_btn.clicked.connect(self._toggle_timetable)
        self.time_btn.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu)
        self.time_btn.customContextMenuRequested.connect(
            lambda _p: self.timetableRequested.emit())
        self.time_btn.setVisible(False)
        self.close_btn = self._foot_btn("Close the presenter screen")
        self.close_btn.clicked.connect(self.close)
        switches = QHBoxLayout()
        switches.addWidget(self.ctl_btn)
        switches.addWidget(self.last_btn)
        switches.addWidget(self.time_btn)
        switches.addStretch(1)
        foot.addLayout(switches, 0, 0)
        foot.addWidget(self._build_controls(), 0, 1,
                       Qt.AlignmentFlag.AlignHCenter)
        foot.addWidget(self.close_btn, 0, 2, Qt.AlignmentFlag.AlignRight)
        for col in range(3):
            foot.setColumnStretch(col, 1)
        return foot

    def _build_guest_qr(self):
        """📨 The guest requests' QR code, in the right-hand margin above the
        foot. Outside the layout on purpose: it stands in the room the centre
        column leaves free, so the fitting pass never has to make space for it,
        and it is the same card over both pages."""
        self.qr_modules = None   # the code at one pixel per module, or None
        self.qr_card = QWidget(self)
        card = QVBoxLayout(self.qr_card)
        card.setContentsMargins(0, 0, 0, 0)
        card.setSpacing(6)
        self.qr_caption = Label(_hall("Song request?"))
        self.qr_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_caption.setWordWrap(True)   # a 4:3 beamer leaves a narrow margin
        self._tint(self.qr_caption, "sub", "color:{c};font-weight:600;")
        self.qr_lbl = Label()
        self.qr_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.addWidget(self.qr_caption)
        card.addWidget(self.qr_lbl)
        self.qr_card.setVisible(False)

    def set_guest_qr(self, modules: QPixmap | None):
        """Show the guest page's QR code (one pixel per module, quiet zone
        included), or take it away with None."""
        self.qr_modules = modules
        self.qr_card.setVisible(modules is not None)
        self._place_qr()

    def _place_qr(self):
        """Size the code to the margin beside the centre column, in whole
        pixels per module — a code scaled by a fraction blurs at its module
        edges — and stand it at the bottom of that margin."""
        modules = self.qr_modules
        if modules is None:
            return
        self.outer.activate()
        h = max(240, self.height())
        margins = self.outer.contentsMargins()
        room = (self.width() - self.next_box.width()) // 2 - margins.right() - QR_GAP
        cells = modules.width()
        side = cells * max(1, min(room, int(h * QR_FRAC)) // cells)
        self.qr_lbl.setPixmap(modules.scaled(side, side, Qt.AspectRatioMode.IgnoreAspectRatio,
                                             Qt.TransformationMode.FastTransformation))
        font = self.qr_caption.font()
        font.setPixelSize(max(9, int(h * 0.024)))
        self.qr_caption.setFont(font)
        self.qr_caption.setFixedWidth(max(side, room))
        self.qr_caption.setFixedHeight(self.qr_caption.heightForWidth(max(side, room)))
        self.qr_card.adjustSize()
        stack = self.stack.geometry()
        self.qr_card.move(self.width() - margins.right() - self.qr_card.width(),
                          stack.bottom() + 1 - self.qr_card.height())
        self.qr_card.raise_()

    def _make_timers(self):
        """⏱ The blink of the last seconds, the page rotation and the refresh."""
        self.blink_on = False
        self.blink = QTimer(self)
        self.blink.setInterval(BLINK_MS)
        self.blink.timeout.connect(self._blink_left)

        # 🕒 ⇄ 🎵 The optional rotation between the two pages.
        self.rotate = QTimer(self)
        self.rotate.timeout.connect(self._rotate_view)

        self.timer = QTimer(self)
        self.timer.setInterval(REFRESH_MS)
        self.timer.timeout.connect(self._refresh)

    def _line(self, field: str, css: str = "") -> ScrollLabel:
        """A scrolling line wearing the theme colour `field`, registered so a
        theme change finds it again."""
        lbl = ScrollLabel(getattr(self.theme, field), css)
        self.styled.append((lbl, field, css))
        return lbl

    def _tint(self, widget, field: str, css: str):
        """Same for a plain widget: `css` is a template with one `{c}` in it."""
        widget.setStyleSheet(css.format(c=getattr(self.theme, field)))
        self.plain.append((widget, field, css))
        return widget

    def _foot_btn(self, tip: str) -> QToolButton:
        """A chrome-less icon button for the foot row."""
        b = QToolButton()
        b.setToolTip(_hall(tip))
        name_by_tip(b)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setStyleSheet("QToolButton{background:transparent;border:none;}")
        return b

    def _build_controls(self) -> QWidget:
        """The minimal transport, for halls where the machine driving the
        presenter screen is also the console. Off by default: a presentation
        screen has no buttons on it."""
        self.ctl_box = QWidget()
        self.ctl_row = row = QHBoxLayout(self.ctl_box)
        row.setContentsMargins(0, 0, 0, 0)
        # The duck sits left of the transport: the one control needed WHILE a
        # title runs (someone has to be heard over the music).
        self.duck_btn = self._foot_btn("")   # named by set_duck_level
        self.duck_btn.setCheckable(True)   # stays pressed while ducked
        self.duck_btn.clicked.connect(self._toggle_duck)
        self.prev_btn = self._foot_btn("Previous title")
        self.prev_btn.clicked.connect(self.prevRequested)
        self.play_btn = self._foot_btn("Play / pause")
        self.play_btn.clicked.connect(self.playPauseRequested)
        self.next_btn = self._foot_btn("Next title")
        self.next_btn.clicked.connect(self.nextRequested)
        self.break_btn = self._foot_btn("Over to the break music")
        self.break_btn.clicked.connect(self.breakRequested)
        for b in (self.duck_btn, self.prev_btn, self.play_btn, self.next_btn,
                  self.break_btn):
            row.addWidget(b)
        self.ctl_box.setVisible(False)
        return self.ctl_box

    # ── 🕒 The timetable page ────────────────────────────────────────────────
    def set_timetable(self, table):
        """Hand the screen the evening's running order — also how the saved one is restored when
        it opens. An empty programme takes the 🕒 button away again and stops any rotation."""
        self.timetable = table
        self.time_page.set_timetable(table)
        empty = table is None or table.is_empty()
        self.time_btn.setVisible(not empty)
        # Wanted, not shown: cleared during the fade towards it, the screen is
        # not on the timetable yet and would land on an empty page (4.D).
        if empty and self._timetable_wanted():
            self._show_timetable(False)
        self.font_h = None
        self._scale_fonts()
        self._fit()   # the new fonts put the dance line back at full size
        self._sync_rotation()
        self._paint_buttons()

    def set_now_offset(self, offset):
        """Run the running order on a clock `offset` away from the machine's —
        what the timetable dialog sets when the evening is behind."""
        self.time_page.set_now_offset(offset)

    def _timetable_shown(self) -> bool:
        return self.stack.currentWidget() is self.time_page

    def _timetable_wanted(self) -> bool:
        """The page the screen is on — or the one it is on its way to.

        The swap happens when the fade *finishes*, so for half a second
        `timetable_shown()` still answers for the page being left. Anything
        that shows which page you are looking at has to ask this instead, or
        it lights up for the page you just left."""
        if self.fade_target is not None:
            return self.fade_target is self.time_page
        return self._timetable_shown()

    def _show_timetable(self, on: bool, fade: bool = True):
        """Switch the page. Nothing to switch to while the programme is empty."""
        on = bool(on) and not (self.timetable is None
                               or self.timetable.is_empty())
        if on == self._timetable_wanted():
            return
        self._fade_to(self.time_page if on else self.music_page, fade)
        self._sync_controls()
        self._paint_buttons()

    def _toggle_timetable(self):
        """The 🕒 button and the T key. A hand on the screen also re-starts the
        rotation clock: whoever just picked a page means to look at it, not to
        have it fade out half a second later."""
        self._show_timetable(not self._timetable_wanted())
        self._sync_rotation()

    def _fade_to(self, page, fade: bool = True):
        """Cross to `page` — out, switch, in. Sequential rather than a true cross-fade: one opacity
        effect at a time, so the two pages never share the screen half-transparent on top of each other.

        Asked again while the old page is still fading out: for that same page it is already on its
        way; for the page being left, the fade turns round and brings it back from wherever it had got to."""
        current = self.stack.currentWidget()
        if self.fade_target is not None:
            if page is not current:
                self.fade_target = page
                return
            self.fade_target = None
            if self.anim is not None:
                self.anim.stop()      # its end would still swap the pages
                self.anim = None      # stopped is deleted (DeleteWhenStopped)
            if not fade or not self.isVisible():
                if current is not None:
                    # None drops the effect; the stubs only take an effect.
                    current.setGraphicsEffect(cast(QGraphicsEffect, None))
                return
            self._run_fade(current, self._opacity(current), 1.0, None)
            return
        if page is current:
            return
        if not fade or not self.isVisible():
            self.stack.setCurrentWidget(page)
            return
        self.fade_target = page
        self._run_fade(current, self._opacity(current), 0.0, self._fade_in)

    @staticmethod
    def _opacity(page) -> float:
        """How far a page is faded in: a fade cut short leaves it part way."""
        effect = page.graphicsEffect()
        return effect.opacity() if effect is not None else 1.0

    def _fade_in(self):
        page, self.fade_target = self.fade_target, None
        if page is None:
            return
        self.stack.setCurrentWidget(page)
        self._run_fade(page, 0.0, 1.0, None)

    def _run_fade(self, page, start: float, end: float, done):
        if self.anim is not None:
            self.anim.stop()   # a fade-in still running: this one takes over
        effect = QGraphicsOpacityEffect(page)
        page.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(FADE_MS)
        anim.setStartValue(start)
        anim.setEndValue(end)
        anim.setEasingCurve(QEasingCurve.Type.InOutQuad)

        def _finish():
            # Drop the effect again: a widget kept behind one repaints through an offscreen
            # pixmap for the rest of its life, and the scrolling title lines redraw ten times a second.
            page.setGraphicsEffect(None)
            if self.anim is anim:
                self.anim = None   # DeleteWhenStopped: no fade of the evening stays behind
            if done is not None:
                done()

        anim.finished.connect(_finish)
        self.anim = anim       # a QPropertyAnimation that isn't held is collected
        anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    def _sync_rotation(self):
        """Run (or stop) the timer that fades between the two pages."""
        t = self.timetable
        if t is not None and t.rotate and not t.is_empty():
            self.rotate.setInterval(max(1, int(t.rotate_secs)) * 1000)
            self.rotate.start()
        else:
            self.rotate.stop()

    def _rotate_view(self):
        self._show_timetable(not self._timetable_wanted())
        self._paint_buttons()

    def set_theme(self, key: str, picture: str = "", style: dict | None = None):
        """Wear the named palette — also how the saved setting is restored when
        the screen opens. An unknown name falls back to the default one, and
        so does the picture theme without a readable `picture`. `style` is the
        AI's colours and font for the picture."""
        theme = chosen_theme(key, picture, style)
        if theme == self.theme:
            return
        self.theme = theme
        self.ground.load(theme.picture)
        self._apply_theme()

    def _apply_theme(self):
        """Repaint every registered widget in the current theme, then re-size:
        the hero font family is the theme's too, so the fitting pass has to run
        again on a switch between a serif and the system font."""
        t = self.theme
        self.setStyleSheet(f"background:{t.bg};")
        for lbl, field, css in self.styled:
            lbl.restyle(getattr(t, field), css)
        for widget, field, css in self.plain:
            widget.setStyleSheet(css.format(c=getattr(t, field)))
        self.time_page.apply_theme(t)
        self.bar.set_colors(t.track, t.fill)
        self.ground.fit(self.size(), self.devicePixelRatioF())
        self.update()
        self.font_h = None       # …so _scale_fonts really runs
        self._scale_fonts()       # which repaints the foot icons as well
        self._fit()

    def set_controls_shown(self, on: bool):
        """Show or hide the transport — also how the saved setting is restored
        when the screen opens."""
        self.controls_on = bool(on)
        self._sync_controls()
        self._paint_buttons()

    def _sync_controls(self):
        """The transport belongs to the music page.

        Under a printed running order a row of play buttons is the one thing
        that stops the screen looking like a programme, so the running order
        gets the foot to itself. The setting is not touched — the transport
        comes back with the music."""
        self.ctl_box.setVisible(self.controls_on
                                and not self._timetable_wanted())

    def set_last_played_shown(self, on: bool):
        """Show or hide the 🕘 last-played block — also how the saved setting is
        restored when the screen opens."""
        self.last_on = bool(on)
        self._sync_last()
        self._fit()
        self._paint_buttons()

    def _sync_last(self):
        """The 🕘 block shows when it is switched on and has something to name —
        and it opens the column by itself, so the last dance of an evening is
        still readable with nothing queued behind it.

        It takes the last queue row's place rather than standing on top of it:
        the column then holds the same number of rows either way, and the whole
        screen keeps the height — and with it the font sizes — it had before
        the history was switched on."""
        shown = self.last_on and bool(self.last_lbl.full_text()
                                       or self.last_sub_lbl.full_text())
        self.last_wrap.setVisible(shown)
        room = len(self.next_rows) - (1 if shown else 0)
        self.rows_shown = min(len(self.upcoming), room)
        for i, (row, div) in enumerate(self.next_rows):
            on = i < self.rows_shown
            row.setVisible(on)
            if div is not None:
                div.setVisible(on)
        self.has_upcoming = self.rows_shown > 0
        self.next_hdr.setVisible(self.has_upcoming)
        self.next_box.setVisible(shown or self.has_upcoming)
        self.last_shown = shown
        self._scale_fonts()   # one block traded for another, or one less

    def _toggle_last(self):
        self.set_last_played_shown(not self.last_on)
        self.lastToggled.emit(self.last_on)

    def _toggle_controls(self):
        self.set_controls_shown(not self.controls_on)
        self.controlsToggled.emit(self.controls_on)

    def _toggle_duck(self):
        """Ask for the duck; the answer comes back through `set_ducked`, so the
        button follows the desk even when it was ducked from the player card."""
        self.duck_btn.setChecked(self.ducked)
        self.duckPressed.emit()

    def set_duck_level(self, pct: int):
        """🔉 The level from ⚙ Settings, named on the button."""
        self.duck_btn.setToolTip(_hall("Duck to %d %%, again to mute, again back to full") % pct)
        self.duck_btn.setAccessibleName(_hall("Duck the music"))

    def set_ducked(self, on: bool, muted: bool = False):
        """The desk's duck state, mirrored onto this screen's button."""
        self.ducked = bool(on)
        self._muted = bool(muted)
        self.duck_btn.setChecked(self.ducked)
        px = self.btn_px
        t = self.theme
        paint = (speaker_mute if self._muted else speaker_low if self.ducked
                 else speaker)
        self.duck_btn.setIcon(QIcon(paint(px, t.up if self.ducked else t.hero)))
        self.duck_btn.setIconSize(QSize(px, px))

    def _playing(self) -> bool:
        return bool(self.playing_cb and self.playing_cb())

    def _paint_buttons(self):
        """(Re)paint the foot icons for the current size and state."""
        px = self.btn_px
        t = self.theme
        for btn, pm in ((self.close_btn, xmark_circle(px, t.hero)),
                        (self.ctl_btn, sliders(
                            px, t.hero if self.controls_on else t.sub)),
                        (self.last_btn, icon_pixmap(
                            "history", px,
                            t.hero if self.last_on else t.sub)),
                        (self.time_btn, icon_pixmap(
                            "calendar", px,
                            t.up if self._timetable_wanted() else t.sub)),
                        (self.prev_btn, backward(px, t.hero)),
                        (self.next_btn, forward(px, t.hero)),
                        # ☕ break: the drawn cup of the new set, which reads at
                        # this size where the hand-painted one turned to mush.
                        (self.break_btn, icon_pixmap("break_music", px, t.hero))):
            btn.setIcon(QIcon(pm))
            btn.setIconSize(QSize(px, px))
        self.set_ducked(self.ducked, self._muted)
        self.play_shown = None   # force the ⏯ glyph to be painted too
        self._sync_transport()

    def _sync_transport(self):
        """▶ ⇄ ⏸ on the big middle button. Polled rather than driven by the
        state tuple: that one stands still while the music is paused."""
        if not self.controls_on:
            return
        playing = self._playing()
        if playing == self.play_shown:
            return
        self.play_shown = playing
        big = int(self.btn_px * 1.5)
        hero = self.theme.hero
        self.play_btn.setIcon(QIcon(pause_circle(big, hero) if playing
                                    else play_circle(big, hero)))
        self.play_btn.setIconSize(QSize(big, big))

    def show_on_screen(self, index: int):
        """Fill the monitor with the given index (clamped to what's connected)."""
        screens = QGuiApplication.screens()
        area = None
        if screens:
            area = screens[max(0, min(len(screens) - 1, int(index)))].geometry()
            fill_screen.place(self, area)
        fill_screen.enter(self, area)   # a Mac: no native full screen, see fill_screen
        self.raise_()
        self._refresh()
        self.timer.start()
        log.info("🖥 Presenter screen opened\n"
                 "screen: %s", index + 1)

    def _refresh(self):
        self._sync_transport()
        self.time_page.sync_now()
        state = self.state_cb()
        if state == self.last_state:
            return
        prev, self.last_state = self.last_state, state
        dance, title, times, upcoming, last = state
        played, left, ending, frac = times
        self._set_ending(ending)
        self.bar.set_fraction(frac)
        self.dance_lbl.set_icon(self.pause_mark if PAUSE_MARK and dance == PAUSE_TEXT else None)
        self.dance_lbl.set_full_text(dance or "—")
        self.title_lbl.show_badge(bool(self.now_asked_cb and self.now_asked_cb()))
        self.title_lbl.set_full_text(title)
        self.last_lbl.set_full_text(last[0])
        self.last_sub_lbl.set_full_text(last[1])
        self.played_lbl.set_full_text(played)
        self.left_lbl.set_full_text(left)
        for i in range(len(self.next_rows)):
            d, t, *asked = upcoming[i] if i < len(upcoming) else ("", "")
            self.next_sub_lbls[i].show_badge(bool(asked and asked[0]))   # 📨 a guest's wish
            self.next_lbls[i].set_full_text(d)
            self.next_sub_lbls[i].set_full_text(t)
        self.upcoming = list(upcoming)
        self._sync_last()   # …which decides how many of those rows are shown
        # Only the measured lines need the fitting pass. The clock moves on
        # every tick and its width is fixed, so re-fitting for it would be the
        # entire cost of the fast refresh — ten times a second, for nothing.
        if prev is None or ((dance, title, upcoming, last)
                            != (prev[0], prev[1], prev[3], prev[4])):
            self._fit()

    def _set_ending(self, ending: bool):
        """Blink the remaining time red over the last seconds of a title."""
        if ending == self.blink.isActive():
            return
        if ending:
            self.blink.start()
        else:
            self.blink.stop()
            self.left_lbl.set_color(self.theme.left)

    def _blink_left(self):
        self.blink_on = not self.blink_on
        self.left_lbl.set_color(self.theme.end if self.blink_on
                                else self.theme.left)

    def _fit(self):
        """The dance is the one line that may shrink (down to MIN_SCALE) to
        stay readable in one piece; everything else keeps the size of its block
        and scrolls when a title is too long."""
        # New fonts and newly shown rows only reach the widgets on the next
        # layout pass — and every decision below measures against their width.
        self.outer.activate()
        lbl = self.dance_lbl
        base = self.base_px.get(lbl, 12)
        font = lbl.font()
        size, floor = base, max(9, int(base * MIN_SCALE))
        room = lbl.width() - lbl.icon_width()
        while size > floor:
            font.setPixelSize(size)
            if QFontMetrics(font).horizontalAdvance(lbl.full_text()) <= room:
                break
            size -= 2
        font.setPixelSize(size)
        lbl.setFont(font)
        for line in self.lines:
            line.sync_scroll()
        # ➖ The hairlines end where the widest queue line shown ends.
        shown = [*self.next_lbls[:self.rows_shown], *self.next_sub_lbls[:self.rows_shown]]
        reach = max((ln.mapTo(self.next_box, ln.rect().topLeft()).x() + ln.drawn_width()
                     for ln in shown), default=0)
        for _row, div in self.next_rows[1:]:
            div.setFixedWidth(max(1, min(reach, self.next_box.width())))

    def _scale_fonts(self):
        """Size everything off the window height, so the same screen works on a
        13\" laptop panel and on a hall beamer."""
        h = max(240, self.height())
        # Keyed on what the screen is actually showing, not on what is switched
        # on: the 🕘 block costs nothing until it has a title to name, so the
        # first one to reach it is exactly when the column grows — and the
        # queue's own rows come and go with the end of a round.
        key = (h, self.last_shown, self.rows_shown)
        if key == self.font_h:
            return
        self.font_h = key
        # What is switched on has to fit the screen it stands on: the 🕘 block
        # costs a queue row, and on a short panel that is more than the height
        # has to give. Step everything down a notch at a time until the column
        # stands inside the window — never let the window grow instead, a
        # presenter screen bigger than its monitor loses its foot to the
        # taskbar and drops out of full screen.
        scale = 1.0
        while True:
            self._apply_fonts(h, scale)
            self._size_column()
            if scale <= MIN_FIT or self._measure_h() <= h:
                break
            scale -= 0.05

    def _measure_h(self) -> int:
        """The height the screen needs at the sizes just set.

        Every cached hint in the window is dropped first, and that is the whole
        point. A font change reaches the outer layout only through a posted
        LayoutRequest, which is never delivered inside a synchronous loop — so
        `activate()` alone re-runs the pass against the *first* guess, hands
        back the same number every time, and the fitting loop shrinks the
        screen to its floor without ever seeing that it already fits. Widgets
        as well as layouts: a page in the stack caches its own minimum hint,
        and invalidating the layouts under it does not touch that.
        """
        for lyt in self.findChildren(QLayout):
            lyt.invalidate()
        for child in self.findChildren(QWidget):
            child.updateGeometry()
        self.outer.invalidate()
        self.outer.activate()
        return self.outer.minimumSize().height()

    def _apply_fonts(self, h: int, scale: float):
        """One sizing pass, at `scale` of the nominal fractions of `h`."""
        for lbl, frac in ((self.dance_lbl, 0.135), (self.title_lbl, 0.045),
                          (self.played_lbl, 0.052), (self.left_lbl, 0.052),
                          (self.next_hdr, 0.030),
                          (self.last_hdr, 0.030), (self.last_lbl, 0.048),
                          (self.last_sub_lbl, 0.030), (self.last_num, 0.040),
                          *((lbl, 0.048) for lbl in self.next_lbls),
                          *((lbl, 0.030) for lbl in self.next_sub_lbls),
                          *((lbl, 0.040) for lbl in self.next_num_lbls)):
            px = max(9, int(h * frac * scale))
            self.base_px[lbl] = px
            f = lbl.font()
            f.setPixelSize(px)
            # The hero carries the theme's own face (the Light one is a
            # serif). Set on the font rather than in the stylesheet: every
            # width below is measured with QFontMetrics(lbl.font()), and a
            # family that only reaches the widget through a stylesheet polish
            # is not in that font yet when the fitting pass measures it.
            if lbl is self.dance_lbl:
                f.setFamilies(list(self.theme.hero_families) or [self.base_family])
            lbl.setFont(f)
        for num in (*self.next_num_lbls, self.last_num):
            num.setFixedWidth(int(self.base_px[num] * 1.4))
        self.time_page.apply_fonts(h, scale)
        self.bar.setFixedHeight(max(4, int(h * 0.010)))
        # The ⏸ sits IN the hero line: sized off that font, not off the window,
        # so its bars come out as tall as the letters beside them (the glyph
        # fills about 0.6 of its own square — see _BOX in player.widgets.sf_icons).
        self.pause_mark = pause(int(self.base_px[self.dance_lbl] * 1.15), self.theme.hero)
        mark = envelope_heart(int(self.base_px[self.next_sub_lbls[0]] * 1.15), self.theme.up)
        for lbl in self.next_sub_lbls:   # 📨 after the title, at its size
            lbl.set_badge(mark)
        self.title_lbl.set_badge(envelope_heart(int(self.base_px[self.title_lbl] * 1.15), self.theme.up))
        self.btn_px = max(16, int(h * 0.040 * scale))
        self._paint_buttons()
        # The transport spaces itself off its own buttons, so it stays a row
        # and not a huddle when the screen is a beamer.
        self.ctl_row.setSpacing(int(self.btn_px * 1.1))

    def _size_column(self):
        """Pin the up-next column to its share of the width. Fixed, not maximal:
        its lines are Ignored-width scrollers, so a free layout would let the
        centring stretches squeeze the whole block to nothing."""
        width = max(360, int(self.width() * COL_FRAC))
        self.next_box.setFixedWidth(width)
        self.time_page.set_column_width(width)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.ground.fit(self.size(), self.devicePixelRatioF())
        self._scale_fonts()
        self._size_column()
        self._fit()
        self._place_qr()

    def paintEvent(self, event):
        """🖼 The picture theme's picture under its veil; the lines over it are
        transparent. Any other theme is the stylesheet's plain ground."""
        if not self.ground.paint(self, self.theme.veil):
            super().paintEvent(event)

    def mouseDoubleClickEvent(self, event):
        """Full screen ⇄ window — so the screen can be dragged to another
        monitor by hand when the combo's guess isn't the wanted one."""
        fill_screen.toggle(self)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            return
        if event.key() == Qt.Key.Key_T:
            self._toggle_timetable()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self.timer.stop()
        self.blink.stop()
        self.rotate.stop()
        self.closed.emit()
        super().closeEvent(event)
