"""🔢 The Nb. column: a gutter in front of a table's rows that numbers them.

Drawn as the table's vertical header, with an "Nb." caption laid over the
corner button above it and a grip on its right edge to drag its width. Used by
the playlist's 🔢 Numbers view and by the library; the table says what each
row's number is and how many there are, the gutter does the rest.
"""
from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QHeaderView,
    QLabel,
    QStyle,
    QStyleOptionHeader,
    QTableWidget,
    QWidget,
)

# The Nb. gutter among the saved widths, only once the user has set one.
NB_COL = -1
NB_MIN_WIDTH = 16
NB_MAX_WIDTH = 120


class NumberHeader(QHeaderView):
    """The gutter itself, drawn as the table's vertical header: every row
    carries the text `label_of` gives it, header and empty rows stay blank. The
    text is asked for at paint time, so a swap, drop, removal or filter
    renumbers without anyone having to tell the header.

    Painted flat, like an editor's line-number gutter: Fusion would draw every
    row as a raised grey button and bold the current one."""

    BG = QColor(243, 245, 249)
    FG = QColor(120, 128, 140)
    LINE = QColor(214, 219, 228)

    def __init__(self, table: QTableWidget, label_of: Callable[[int], str]):
        super().__init__(Qt.Orientation.Vertical, table)
        self.label_of = label_of

    def paintSection(self, painter, rect, logical_index):
        if not rect.isValid():
            return
        painter.save()
        painter.fillRect(rect, self.BG)
        painter.setPen(self.LINE)
        painter.drawLine(rect.topRight(), rect.bottomRight())
        text = self.label_of(logical_index)
        if text:
            painter.setPen(self.FG)
            painter.drawText(rect.adjusted(0, 0, -7, 0),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             text)
        painter.restore()


class NumberCaption(QLabel):
    """ "Nb." over the corner button, painted as one more column caption: the
    style draws it the way it draws the captions beside it, separator line on
    the right included. The corner button draws none, so a plain label ran
    "Nb." into the first column's caption."""

    def __init__(self, text: str, table: QTableWidget):
        super().__init__(text, table)
        self.header = table.horizontalHeader()

    def paintEvent(self, _event):
        opt = QStyleOptionHeader()
        opt.initFrom(self.header)
        opt.rect = self.rect()
        opt.text = self.text()
        opt.textAlignment = Qt.AlignmentFlag.AlignCenter
        opt.orientation = Qt.Orientation.Horizontal
        opt.position = QStyleOptionHeader.SectionPosition.Beginning
        painter = QPainter(self)
        painter.setFont(self.font())
        self.header.style().drawControl(
            QStyle.ControlElement.CE_Header, opt, painter, self.header)


class NumberGrip(QWidget):
    """The handle on the gutter's right edge, which a vertical header does not
    have of its own. Drag: the user's width. Double-click: the automatic one."""

    def __init__(self, gutter: NumberGutter):
        super().__init__(gutter.table)
        self.gutter = gutter
        self.grabbed = None   # the width less the mouse's x, while dragging
        self.setCursor(Qt.CursorShape.SplitHCursor)
        self.setToolTip("Drag to change the width. Double-click for the automatic width.")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.grabbed = self.gutter.width() - event.globalPosition().x()

    def mouseMoveEvent(self, event):
        if self.grabbed is not None:
            self.gutter.set_width(round(self.grabbed + event.globalPosition().x()))

    def mouseReleaseEvent(self, _event):
        if self.grabbed is not None:
            self.grabbed = None
            self.gutter.width_set()

    def mouseDoubleClickEvent(self, _event):
        self.grabbed = None
        self.gutter.set_width(None)
        self.gutter.width_set()


class NumberGutter:
    """The Nb. column of one table: its header, caption, grip and width.

    The table calls `fit_header()` before and `place()` after Qt's own
    updateGeometries pass. `count_of()` is the highest number shown, which
    sizes the automatic width; `width_set()` is called when the user has
    dragged the width or handed it back, to save it."""

    def __init__(self, table: QTableWidget, label_of: Callable[[int], str],
                 count_of: Callable[[], int], width_set: Callable[[], None]):
        self.table = table
        self.count_of = count_of
        self.width_set = width_set
        self.user_width: int | None = None   # None: the automatic width
        table.setVerticalHeader(NumberHeader(table, label_of))
        table.verticalHeader().setVisible(False)
        self.label = NumberCaption("Nb.", table)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Same face as the column captions beside it.
        self.label.setFont(table.horizontalHeader().font())
        self.label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.label.hide()
        self.grip = NumberGrip(self)
        self.grip.hide()

    def shown(self) -> bool:
        return self.table.verticalHeader().isVisibleTo(self.table)

    def set_shown(self, on: bool):
        self.table.verticalHeader().setVisible(on)
        self.label.setVisible(on)
        self.grip.setVisible(on)
        self.table.updateGeometries()

    def width(self) -> int:
        """The user's width, or what "Nb." and the highest number need."""
        if self.user_width is not None:
            return self.user_width
        fm = self.label.fontMetrics()
        digits = "9" * len(str(self.count_of()))
        return max(fm.horizontalAdvance("Nb."), fm.horizontalAdvance(digits)) + 14

    def set_width(self, width: int | None):
        """The user's width; None hands it back to the automatic one."""
        self.user_width = (None if width is None
                           else min(max(width, NB_MIN_WIDTH), NB_MAX_WIDTH))
        self.table.updateGeometries()

    def fit_header(self):
        """Before Qt's own pass, which leaves the header's width to the viewport."""
        if self.shown():
            self.table.verticalHeader().setFixedWidth(self.width())

    def place(self):
        """After Qt's pass: the caption over the corner, the grip on the edge."""
        t = self.table
        f = t.frameWidth()
        top = t.horizontalHeader().height()
        gutter = t.verticalHeader().width()
        self.label.setGeometry(f, f, gutter, top)
        self.grip.setGeometry(f + gutter - 5, f, 5, top + t.viewport().height())
