"""The small preview player that floats over the playlist (PreviewOverlay)."""
from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QPoint,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QSizePolicy,
    QTableView,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from player.audio.mix import DESK_DUCK_PCT
from player.widgets.player_parts import (
    OVERLAY_INK,
    ClickSlider,
    duck_icon,
    fmt_ms,
    heard_percent,
)
from shared.appearance.icons import (
    button as icon_button,
)
from shared.appearance.icons import (
    icon,
)
from shared.widgets import name_by_tip

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
else:
    try:
        from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
    except ImportError:
        QAudioOutput = QMediaPlayer = None


class PreviewOverlay(QFrame):
    """Small floating player shown right below the row whose ▶ was clicked:
    title, seek bar, restart / ±10 s skip, elapsed + remaining time and a
    volume slider. Drag anywhere on its background to move it — the chosen
    spot is reused the next time it pops up. The ⚙ menu can disable the
    overlay (re-enable in ⚙ Settings → 'Preview player')."""

    closeRequested = Signal()    # ✕ clicked → MainWindow stops playback
    disableRequested = Signal()  # ⚙ → Disable → MainWindow persists the setting
    prevRequested = Signal()     # ⏮ → MainWindow plays the previous song row
    nextRequested = Signal()     # ⏭ → MainWindow plays the next song row
    duckPressed = Signal()   # 🔉 → MainWindow: full → duck → mute → full
    duckLifted = Signal()    # 🔉 a hand on the slider ended a duck or a mute
    eqRequested = Signal(object, str)   # 🎚 → MainWindow opens the EQ card (anchor, tab)

    def __init__(self, player: QMediaPlayer, audio_out: QAudioOutput,
                 get_vol: Callable[[], float] | None = None,
                 set_vol: Callable[[float], None] | None = None,
                 duck: bool = True):
        super().__init__(None)   # reparented into a deck's viewport on show_for()
        self.player = player
        self.audio_out = audio_out
        # MainWindow routes the slider through its base-volume factor so the
        # fade-out / loudness gains stay multiplied in; without callables the
        # slider drives the audio output directly (standalone use).
        self.get_vol = get_vol or audio_out.volume
        self.set_vol = set_vol or audio_out.setVolume
        self.dragging = False
        self.drag_void = False   # another title came under the held handle
        self.full_title = ""
        self.ducked = False
        self._muted = False   # 🔇 the duck button's third state
        self.pull = 1.0      # 🎛 a pad's or a voice's pull on the music, 1 = none
        self.drag_off: QPoint | None = None   # press point while moving the overlay
        self.user_pos: QPoint | None = None   # sticky position after a manual drag
        self._anchor: QPoint | None = None     # where it must stay while shown
        self.primary_btns: list[tuple[QToolButton, int]] = []  # 🔘 and their px
        self.setObjectName("PreviewOverlay")
        # Light card in the app's palette (row blue-gray + undo-button blues).
        self.setStyleSheet(
            "#PreviewOverlay { background:#f3f6fc;"
            " border:1px solid #9aa6c0; border-radius:6px; }"
            "QLabel { color:#333; font-size:10px; background:transparent; }"
            "QToolButton { color:#1565c0; background:transparent; border:none;"
            " font-size:11px; font-weight:bold; padding:0px 3px; border-radius:3px; }"
            "QToolButton:hover { background:#d6e6fa; }"
            "QSlider::groove:horizontal { height:5px; border-radius:2px;"
            " background:#dde4f0; }"
            "QSlider::sub-page:horizontal { background:#4a82d2; border-radius:2px; }"
            "QSlider::handle:horizontal { width:9px; margin:-3px 0;"
            " border-radius:4px; background:#1565c0; }"
            # Seek bar: same slim look as the volume slider, but the widget is
            # taller — the whole 18 px strip is click/drag-sensitive.
            "QSlider#seek { min-height:18px; }"
        )

        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(6, 3, 6, 4)
        lyt.setSpacing(1)

        self._build_title_row(lyt)

        self._build_seek_row(lyt, duck)
        for w, name in ((self.slider, i18n.t("Position in the title")),
                        (self.duck_btn, i18n.t("Duck the music")),
                        (self.vol, i18n.t("Volume"))):
            w.setAccessibleName(name)

        # The decks own Space / Ctrl+←→ shortcuts — never steal keyboard focus.
        for w in self.findChildren(QWidget):
            w.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        player.durationChanged.connect(self._on_duration)
        player.positionChanged.connect(self._on_position)
        player.sourceChanged.connect(self._void_drag)

    def _build_title_row(self, lyt):
        """Row 1: ✕, the title (the drag handle) and ⚙."""
        # ── Row 1: ✕ | title | ⚙ ──
        top = QHBoxLayout()
        top.setSpacing(4)
        close_btn = QToolButton()
        icon_button(close_btn, "close", 11, OVERLAY_INK)
        close_btn.setToolTip("Close the preview and stop playback  (Ctrl+X / Esc)")
        name_by_tip(close_btn)
        close_btn.clicked.connect(self.closeRequested.emit)
        top.addWidget(close_btn)
        self.primary_btns.append((close_btn, 11))   # ✕ is the mini player's stop
        self._title = QLabel("")
        # A title comes from an ID3 tag or an .m3u line, i.e. from whoever made
        # the file. Under the AutoText default Qt would parse markup in it and
        # its resource loader would fetch an <img src>, including over UNC.
        self._title.setTextFormat(Qt.TextFormat.PlainText)
        self._title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._title.setStyleSheet("font-weight:bold; color:#2c3e60;")
        self._title.setToolTip("Drag here to move the preview player")
        self._title.setCursor(Qt.CursorShape.OpenHandCursor)
        top.addWidget(self._title, stretch=1)
        eq_btn = QToolButton()
        eq_btn.setObjectName("eq")
        # Drawn like the ⚙ beside it: an emoji sat on the font's baseline, wider
        # and off the gear's centre line.
        icon_button(eq_btn, "sliders", 12, OVERLAY_INK)
        eq_btn.setToolTip(i18n.t("🎚 The pre-listen's equalizer"))
        name_by_tip(eq_btn)
        eq_btn.clicked.connect(lambda: self.eqRequested.emit(eq_btn, "cue"))
        top.addWidget(eq_btn)
        gear_btn = QToolButton()
        gear_btn.setObjectName("gear")
        icon_button(gear_btn, "gear", 12, OVERLAY_INK)
        gear_btn.setToolTip("Preview-player options")
        name_by_tip(gear_btn)
        gear_btn.clicked.connect(lambda: self._gear_menu(gear_btn))
        top.addWidget(gear_btn)
        lyt.addLayout(top)

    def _build_seek_row(self, lyt, duck):
        """Row 2: the seek bar, the transport, the times and the volume."""
        # ── Row 2: seek slider | ⏮ ◀◀ ▶▶ | times | 🔊 volume ──
        bot = QHBoxLayout()
        bot.setSpacing(4)
        self.slider = ClickSlider(Qt.Orientation.Horizontal)
        self.slider.setObjectName("seek")
        self.slider.setRange(0, 0)
        self.slider.sliderPressed.connect(self._on_slider_pressed)
        self.slider.sliderMoved.connect(self._on_slider_moved)
        self.slider.sliderReleased.connect(self._on_slider_released)
        # Click = seek, on whichever player the overlay follows by then.
        self.slider.clickJumped.connect(lambda ms: self.player.setPosition(ms))
        bot.addWidget(self.slider, stretch=1)

        for name, tip, cb in (
                ("prev", "Previous title", self.prevRequested.emit),
                ("rewind", "Back 10 s", lambda: self._skip(-10_000)),
                ("forward", "Forward 10 s", lambda: self._skip(+10_000)),
                ("next", "Next title", self.nextRequested.emit)):
            b = QToolButton()
            icon_button(b, name, 12, OVERLAY_INK)
            b.setToolTip(tip)
            name_by_tip(b)
            b.clicked.connect(cb)
            bot.addWidget(b)
            if name in ("prev", "next"):
                self.primary_btns.append((b, 12))

        self.time_lbl = QLabel("00:00  -00:00")
        self.time_lbl.setStyleSheet(
            "font-family:Consolas,monospace; font-size:10px; color:#555;")
        bot.addWidget(self.time_lbl)

        self.duck_btn = QToolButton()
        icon_button(self.duck_btn, "volume", 12, OVERLAY_INK)
        self.duck_btn.setCheckable(True)   # stays pressed while ducked
        self.set_duck_level(DESK_DUCK_PCT)   # until ⚙ Settings says otherwise
        self.duck_btn.clicked.connect(self._toggle_duck)
        bot.addWidget(self.duck_btn)
        # 🎧 The pre-listen's mini player has none: 🔉 ducks the hall.
        if not duck:
            self.duck_btn.hide()
        self.vol = ClickSlider(Qt.Orientation.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.setFixedWidth(50)
        self.vol.setToolTip("Volume")
        self.vol.valueChanged.connect(self._on_vol_changed)
        bot.addWidget(self.vol)
        lyt.addLayout(bot)

    def set_button_scale(self, pct: int):
        """🔘 ✕ ⏮ ⏭ at the button size from ⚙ Settings → Look."""
        for b, px in self.primary_btns:
            size = round(px * pct / 100)
            b.setIconSize(QSize(size, size))
        self.adjustSize()

    def set_player(self, player: QMediaPlayer):
        """Follow another QMediaPlayer — a 🔀 crossfade makes the second
        player the deck, and this overlay drives the deck."""
        if player is self.player:
            return
        old = self.player
        old.durationChanged.disconnect(self._on_duration)
        old.positionChanged.disconnect(self._on_position)
        old.sourceChanged.disconnect(self._void_drag)
        self.player = player
        player.durationChanged.connect(self._on_duration)
        player.positionChanged.connect(self._on_position)
        player.sourceChanged.connect(self._void_drag)
        self._void_drag()
        self._on_duration(player.duration())
        self._on_position(player.position())

    # ── Placement ──

    def show_for(self, table: QTableView, row: int, title: str):
        """Float the overlay inside `table`'s viewport, just below `row`
        (above it when the row sits at the bottom edge). After the user has
        dragged it somewhere, that spot is reused instead."""
        vp = table.viewport()
        if self.parentWidget() is not vp:
            self.setParent(vp)
        self.full_title = title
        self.resize(min(380, max(260, vp.width() - 12)), self.sizeHint().height())
        self._elide_title()
        self.set_ducked(self.ducked, self._muted)
        # No anchor while it is placed: on a visible overlay move() delivers its
        # moveEvent at once, which would put it straight back at the old spot.
        self._anchor = None
        if self.user_pos is not None:
            self.move(self._clamped(self.user_pos))
        else:
            y = table.rowViewportPosition(row) + table.rowHeight(row) + 2
            if y + self.height() > vp.height() - 2:
                y = table.rowViewportPosition(row) - self.height() - 2
            self.move(self._clamped(QPoint(6, y)))
        self._anchor = self.pos()
        self.show()
        self.raise_()

    def _clamped(self, p: QPoint) -> QPoint:
        """Keep the overlay fully inside its parent viewport."""
        vp = self.parentWidget()
        if not vp:
            return p
        return QPoint(
            max(2, min(p.x(), max(2, vp.width() - self.width() - 2))),
            max(2, min(p.y(), max(2, vp.height() - self.height() - 2))))

    # ── Drag-to-move (also swallows clicks so they don't hit the table below) ──
    # Only the TITLE BAR starts a move — the slider row is left alone so a
    # slightly-missed seek can never fling the overlay around.

    def mousePressEvent(self, event):
        pos = event.position().toPoint()
        if (event.button() == Qt.MouseButton.LeftButton
                and pos.y() <= self._title.geometry().bottom() + 2):
            self.drag_off = pos
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_off is not None:
            self.move(self._clamped(
                self.pos() + event.position().toPoint() - self.drag_off))
        event.accept()

    def mouseReleaseEvent(self, event):
        if self.drag_off is not None:
            self.drag_off = None
            self.user_pos = self._anchor = self.pos()   # spot for the next show
            self.unsetCursor()
        event.accept()

    def moveEvent(self, event):
        """Stay where it was put when the list scrolls underneath.

        A scroll area scrolls by MOVING its viewport's children, so one turn of
        the wheel over a long library list used to carry the overlay off the top
        edge — it looked like the player had vanished mid-song. Only a drag may
        move it; anything else is put straight back."""
        super().moveEvent(event)
        if (self.drag_off is None and self._anchor is not None
                and self.pos() != self._anchor):
            self.move(self._anchor)

    def mouseDoubleClickEvent(self, event):
        event.accept()   # don't let double-clicks reach the table either

    def title(self) -> str:
        """The full title it shows — not the elided caption."""
        return self.full_title

    def _elide_title(self):
        fm = self._title.fontMetrics()
        avail = max(40, self.width() - 90)
        self._title.setText(fm.elidedText(self.full_title, Qt.TextElideMode.ElideRight, avail))

    # ── Player feedback ──

    def _on_duration(self, dur: int):
        self.slider.setRange(0, max(0, dur))
        self._update_time(self.player.position())

    def _on_position(self, pos: int):
        if not self.dragging:
            self.slider.blockSignals(True)
            self.slider.setValue(pos)
            self.slider.blockSignals(False)
            self._update_time(pos)

    def _update_time(self, pos: int):
        dur = self.slider.maximum()   # kept in sync by durationChanged
        self.time_lbl.setText(f"{fmt_ms(pos)}  -{fmt_ms(dur - pos)}")

    # ── Controls ──

    def _void_drag(self):
        """Another title is on: a handle held over the old one seeks nothing
        when it lets go, as on the big card."""
        self.drag_void = True

    def _on_slider_pressed(self):
        self.dragging = True
        self.drag_void = False

    def _on_slider_moved(self, value: int):
        self._update_time(value)   # live readout while scrubbing

    def _on_slider_released(self):
        self.dragging = False
        if not self.drag_void and self.slider.release_seeks():
            self.player.setPosition(self.slider.value())

    def _skip(self, delta_ms: int):
        dur = self.player.duration()
        pos = max(0, self.player.position() + delta_ms)
        if dur > 0:
            pos = min(pos, dur)
        self.player.setPosition(pos)

    def _toggle_duck(self):
        """🔉 Down for a word over the music, then mute, then back. MainWindow
        owns the factor, so this overlay and the big card always agree — and
        the button follows that answer, not the click, so the two never drift
        apart."""
        self.duckPressed.emit()
        self.duck_btn.setChecked(self.ducked)

    def set_ducked(self, on: bool, muted: bool = False):
        self.ducked = bool(on)
        self._muted = bool(muted)
        self.duck_btn.setIcon(icon(duck_icon(self.ducked, self._muted),
                                    12, OVERLAY_INK))
        self.duck_btn.setChecked(self.ducked)
        self.vol.blockSignals(True)
        self.vol.setValue(heard_percent(self.get_vol() * self.pull, self.ducked,
                                         self._muted, self.duck_pct))
        self.vol.blockSignals(False)

    def set_volume_value(self, vol: float):
        """Show a master volume set elsewhere (the big player's slider, the
        controller) without echoing it back through _set_vol."""
        self.vol.blockSignals(True)
        self.vol.setValue(heard_percent(vol * self.pull, self.ducked, self._muted,
                                         self.duck_pct))
        self.vol.blockSignals(False)

    def set_pull(self, factor: float):
        """🎛 The slider shows what is heard, so a pad pulling the music down
        moves it too."""
        self.pull = factor
        self.set_volume_value(self.get_vol())

    def set_duck_level(self, pct: int):
        """🔉 The level from ⚙ Settings, named on the button."""
        self.duck_pct = pct
        self.duck_btn.setToolTip(i18n.t("Duck to %d %%, again to mute, again back to full") % pct)

    def _on_vol_changed(self, v: int):
        """The slider shows what is heard, so a hand on it sets that: the
        master goes there and a duck or a mute is over, and so is a pad's pull
        on the music: `v` is what is heard."""
        pulled = self.pull < 1.0
        self.pull = 1.0
        self.set_vol(v / 100.0)
        if self.ducked or pulled:
            self.duckLifted.emit()

    def _gear_menu(self, anchor: QToolButton):
        menu = QMenu(self)
        act = menu.addAction(icon("blocked"),
                             "Disable preview player  (re-enable in Settings)")
        act.triggered.connect(self.disableRequested.emit)
        menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        menu.deleteLater()      # built per click: kept, the overlay collects them
