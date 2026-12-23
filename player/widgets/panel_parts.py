"""The Playing-mode panel's small parts: a row as a movable widget, a column
of rows, a wrapping flow layout, the on/off switch and the Esc-aware inline
editor.

Split off player/widgets/play_mode_panel.py, which keeps the panel itself.
"""
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QEvent,
    QPoint,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

# The Qt methods _ClickWheel calls, known to the type checker only: at run
# time it must stay a plain class listed before the Qt one.
WheelBase = QWidget if TYPE_CHECKING else object


def row_box(lyt) -> QWidget:
    """A row of controls as one widget.

    A layout cannot be handed from one parent to another; a widget can. The
    panel's groups have to be movable — down a side column, or dealt across
    the wide strip — so every row that would sit loose in the panel's layout
    is wrapped here first. Margins back to nothing: on a widget of its own a
    layout would otherwise take the style's padding and the row would drift
    away from the ones above and below it."""
    w = QWidget()
    lyt.setContentsMargins(0, 0, 0, 0)
    w.setLayout(lyt)
    return w


def move_to_layout(w: QWidget, lyt) -> None:
    """Add `w` to `lyt`, out of the layout it stands in now.

    A widget tells only its first layout item when its height changes. Added
    to a second layout while the first item still lives, it gets an item
    there that keeps the old height for good (Marcel 2026-12-07: the orange
    note under the digits). removeWidget deletes the old item first."""
    parent = w.parentWidget()
    old = parent.layout() if parent is not None else None
    if old is not None:
        old.removeWidget(w)
    lyt.addWidget(w)


def drop_body(body: QWidget) -> None:
    """Take a replaced body off the screen for good.

    A body laid out a moment ago may still have Qt's queued show coming.
    Without a parent it would come up as a window of its own then, and take
    the keyboard from the main window. An explicit hide() cancels that show."""
    body.hide()
    body.setParent(None)
    body.deleteLater()


class Rows(QWidget):
    """A group of rows that stands as a column or lies down as a line.

    Down the side panel a group is a little stack; in the strip over the decks
    the same group has to be one line high — the strip is worth having only as
    long as it is no deeper than the player beside it. A widget keeps one
    layout for life, so the rows live in an inner body that is thrown away and
    re-laid instead."""

    def __init__(self, rows=(), parent=None):
        super().__init__(parent)
        outer = self.outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.rows = []
        self.wide = False
        self.body = QWidget(self)
        outer.addWidget(self.body)
        self._build()

    def add(self, w: QWidget):
        self.rows.append(w)
        self._build()

    def set_wide(self, on: bool):
        on = bool(on)
        if on != self.wide:
            self.wide = on
            self._build()

    def _build(self):
        body = QWidget(self)
        lyt = QHBoxLayout(body) if self.wide else QVBoxLayout(body)
        lyt.setContentsMargins(0, 0, 0, 0)
        lyt.setSpacing(8 if self.wide else 6)
        for w in self.rows:
            move_to_layout(w, lyt)
        old, self.body = self.body, body
        self.outer.replaceWidget(old, body)
        # A widget built parentless starts hidden, and a group already on
        # screen has no show() left to come and reveal it.
        body.show()
        drop_body(old)


class FlowLayout(QLayout):
    """Controls set like words in a paragraph: along the line until the edge,
    then on to the next one.

    What the strip has plenty of is width and nothing at all of height, and
    how much of either the panel needs depends on how wide the window is
    opened. Columns have to be dealt in advance and are wrong at every other
    size; a flow finds its own breaks — three lines on a laptop, two across a
    desk monitor — and asks for exactly the height that takes."""

    def __init__(self, parent=None, hspace=18, vspace=6):
        super().__init__(parent)
        self.items = []
        self.h = hspace
        self.v = vspace

    # ── the plumbing QLayout requires ────────────────────────────────────
    def addItem(self, item):
        self.items.append(item)

    def count(self) -> int:
        return len(self.items)

    def itemAt(self, i):
        return self.items[i] if 0 <= i < len(self.items) else None

    def takeAt(self, i):
        return self.items.pop(i) if 0 <= i < len(self.items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    # ── how tall it comes out at a given width ───────────────────────────
    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._lay(QRect(0, 0, width, 0), place=False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._lay(rect, place=True)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self.items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        return size + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _lay(self, rect: QRect, place: bool) -> int:
        m = self.contentsMargins()
        eff = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line = eff.x(), eff.y(), 0
        for item in self.items:
            if item.isEmpty():          # a group the settings switched off
                continue
            hint = item.sizeHint()
            # Nothing is ever laid wider than the strip it is in: a row that
            # asks for more than the whole width would otherwise be drawn off
            # the right edge and its last control simply cut in half.
            wide = min(hint.width(), eff.width())
            if x + wide > eff.right() + 1 and line > 0:
                x = eff.x()
                y += line + self.v
                line = 0
            if place:
                item.setGeometry(QRect(QPoint(x, y), QSize(wide, hint.height())))
            x += wide + self.h
            line = max(line, hint.height())
        return y + line - rect.y() + m.bottom()


class Toggle(QAbstractButton):
    """A sliding on/off switch, the kind a phone uses.

    The desk is read at a glance, from a metre away, between two heats, and a
    tick box is four pixels of state. A filled button was worse: on shouted and
    off did not look like a switch at all. A pill with a knob says which of two
    positions it is in even with the colour ignored — the colour is a fraction
    of the area, so a column of them does not compete with the player.

    Same API as the tick box it replaces: isChecked / setChecked / toggled.
    """

    TRACK_W = 36
    TRACK_H = 20
    GAP = 8                        # pill to caption
    SLIDE_MS = 130

    OFF_TRACK = QColor("#ccd1d8")
    ON_TRACK = QColor("#5f9e72")   # muted, not a traffic light
    RIM = QColor(0, 0, 0, 38)
    KNOB = QColor("#ffffff")
    KNOB_OFF_RIM = QColor(0, 0, 0, 46)
    DISABLED_TEXT = QColor("#a6abb2")

    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self.setText(text)
        self.setCheckable(True)
        # Space on a focused switch would toggle it — the desk's space bar
        # belongs to the transport, not to whatever was clicked last.
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._slide = 0.0           # 0 = knob left/off, 1 = knob right/on
        self.ink = None            # caption colour; None = the palette's
        self.anim = QPropertyAnimation(self, b"slide", self)
        self.anim.setDuration(self.SLIDE_MS)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.toggled.connect(self._slide_to)

    # ── the knob's position, animated ────────────────────────────────────────
    def getSlide(self) -> float:
        return self._slide

    def setSlide(self, value: float):
        self._slide = float(value)
        self.update()

    slide = Property(float, getSlide, setSlide)

    def _slide_to(self, on: bool):
        if not self.isVisible():
            # Stored settings are applied while the panel is still being built.
            # There is nothing to watch slide there, and a switch that animates
            # itself on the way onto the screen looks like someone flipped it.
            self._settle()
            return
        self.anim.stop()
        self.anim.setStartValue(self._slide)
        self.anim.setEndValue(1.0 if on else 0.0)
        self.anim.start()

    def set_ink(self, color: QColor | None):
        """Paint the caption in this colour from now on.

        The caption is painted, not styled, so a dark skin cannot reach it
        through a style sheet — and a palette set by hand is thrown away again
        the next time one is applied to an ancestor."""
        self.ink = color
        self.update()

    def set_scale(self, pct: int):
        """🔘 The pill at the button size from ⚙ Settings → Look."""
        self.TRACK_W = round(type(self).TRACK_W * pct / 100)
        self.TRACK_H = round(type(self).TRACK_H * pct / 100)
        self.updateGeometry()
        self.update()

    def _settle(self):
        """Put the knob where the state says, with no slide."""
        self.anim.stop()
        self.setSlide(1.0 if self.isChecked() else 0.0)

    # ── drawing ──────────────────────────────────────────────────────────────
    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self.font())
        return QSize(self._text_left() + fm.horizontalAdvance(self.text()) + 4,
                     max(self.TRACK_H, fm.height()) + 8)

    def minimumSizeHint(self) -> QSize:
        # The pill must never be squeezed away -- the caption elides instead.
        fm = QFontMetrics(self.font())
        return QSize(self._text_left() + fm.averageCharWidth() * 6,
                     max(self.TRACK_H, fm.height()) + 8)

    def _text_left(self) -> int:
        return self.TRACK_W + self.GAP

    def word_left(self) -> int:
        """Where the caption's first word starts, past its leading icon."""
        text = self.text()
        lead = next((i for i, ch in enumerate(text) if ch.isalnum()), 0)
        return self._text_left() + QFontMetrics(self.font()).horizontalAdvance(text[:lead])

    def paintEvent(self, _event):
        pt = QPainter(self)
        pt.setRenderHint(QPainter.RenderHint.Antialiasing)
        live = self.isEnabled()
        top = (self.height() - self.TRACK_H) / 2

        track_col = QColor(self.ON_TRACK if self.isChecked() else self.OFF_TRACK)
        if not live:
            track_col.setAlpha(105)
        pt.setPen(QPen(self.RIM))
        pt.setBrush(track_col)
        pt.drawRoundedRect(QRectF(0.5, top + 0.5, self.TRACK_W - 1,
                                  self.TRACK_H - 1),
                           (self.TRACK_H - 1) / 2, (self.TRACK_H - 1) / 2)

        d = self.TRACK_H - 6
        x = 3 + self._slide * (self.TRACK_W - d - 6)
        pt.setPen(QPen(self.KNOB_OFF_RIM))
        pt.setBrush(self.KNOB if live else QColor("#eef0f2"))
        pt.drawEllipse(QRectF(x, top + 3, d, d))

        pt.setPen((self.ink or self.palette().windowText().color()) if live
                  else self.DISABLED_TEXT)
        room = max(0, self.width() - self._text_left())
        fm = QFontMetrics(self.font())
        pt.drawText(QRectF(self._text_left(), 0, room, self.height()),
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                    fm.elidedText(self.text(), Qt.TextElideMode.ElideRight, room))


class FitLabel(QLabel):
    """A one-line label that never wraps. It fits its text in three steps:
    1. at the normal size, indented under its switch (`setIndent`);
    2. else at the normal size over the whole width, centred;
    3. else over the whole width, centred, the font shrinking in 0.5 pt
       steps (down to MIN_PT)."""

    MIN_PT = 6.0

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.base_pt = self.font().pointSizeF()
        self._indent = 0
        self.setWordWrap(False)
        # Never ask the column for more width than it has: the text yields.
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def setIndent(self, px: int) -> None:
        self._indent = int(px)
        self._fit()

    def setText(self, text: str) -> None:
        super().setText(text)
        self._fit()

    def minimumSizeHint(self) -> QSize:
        return QSize(0, super().minimumSizeHint().height())

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        self._fit()

    def _need(self, pt: float) -> int:
        m = QFont(self.font())
        m.setPointSizeF(pt)
        m.setBold(True)   # the caption's stylesheet is bold: measure that
        return QFontMetrics(m).horizontalAdvance(self.text())

    def _fit(self) -> None:
        if self.base_pt <= 0 or self.width() <= 0:
            return
        full = self.width()
        pt = self.base_pt
        if self._need(pt) <= full - self._indent:
            indent, align = self._indent, Qt.AlignmentFlag.AlignLeft
        else:
            indent, align = 0, Qt.AlignmentFlag.AlignHCenter
            while self._need(pt) > full and pt > self.MIN_PT:
                pt -= 0.5
        align |= Qt.AlignmentFlag.AlignVCenter
        if self.contentsMargins().left() != indent:
            self.setContentsMargins(indent, 0, 0, 0)
        if self.alignment() != align:
            self.setAlignment(align)
        f = self.font()
        if f.pointSizeF() != pt:
            f.setPointSizeF(pt)
            self.setFont(f)


class _ClickWheel(WheelBase):
    """A spin box or pick list that only takes the wheel once it has been
    clicked into.

    Qt steps such a box on any wheel notch over it, focus or not, so a
    two-finger scroll over the playing column that happens to pass one
    changes a setting nobody meant to touch. Strong focus keeps the wheel from
    handing out focus; an unfocused box ignores the event, which passes the
    scroll on to the scroll area above it.

    Listed before the Qt class, or Qt never calls its wheelEvent."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, event):
        if not self.hasFocus():
            event.ignore()
            return
        super().wheelEvent(event)


class ClickWheelSpinBox(_ClickWheel, QSpinBox):
    """`_ClickWheel` for whole numbers."""


class ClickWheelDoubleSpinBox(_ClickWheel, QDoubleSpinBox):
    """`_ClickWheel` for decimals."""


class ClickWheelComboBox(_ClickWheel, QComboBox):
    """`_ClickWheel` for a pick list."""


class RefreshingCombo(ClickWheelComboBox):
    """A combo that says when its list is about to open, so that the list can
    be brought up to date first. A double click on its text opens it for
    typing a value that is not on the list; Enter or leaving it says `typed`."""

    opening = Signal()
    typed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        edit = self.lineEdit()
        assert edit is not None
        edit.setReadOnly(True)          # a plain pick-list until double-clicked
        edit.installEventFilter(self)
        edit.editingFinished.connect(self._endTyping)

    def eventFilter(self, obj, event):
        if obj is self.lineEdit() and event.type() == QEvent.Type.MouseButtonDblClick:
            self.beginTyping()
            return True
        return super().eventFilter(obj, event)

    def beginTyping(self):
        edit = self.lineEdit()
        assert edit is not None
        edit.setReadOnly(False)
        edit.setFocus()
        edit.selectAll()

    def _endTyping(self):
        edit = self.lineEdit()
        assert edit is not None
        if edit.isReadOnly():
            return          # editingFinished comes again on the focus-out
        edit.setReadOnly(True)
        self.typed.emit(edit.text())

    def showPopup(self):
        self.opening.emit()
        super().showPopup()


class InlineEdit(QLineEdit):
    """A field that sits over the play-length readout while it is being typed.

    Only exists for Esc: a QLineEdit swallows it silently, and abandoning a
    half-typed length has to be possible without committing something."""

    escaped = Signal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.escaped.emit()
            return
        super().keyPressEvent(event)
