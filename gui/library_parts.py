"""The library pane's widget parts: its table and sortable items (which the
🏆 tournament tree's table uses too), the column-header button, the start-class
filter combo, the loading overlay and the filter combo's width cap.

Split off gui.library_browser, which holds the pane itself (LibraryBrowser).
"""
from collections.abc import Callable
from typing import TYPE_CHECKING, cast

from PySide6.QtCore import (
    QEvent,
    QMimeData,
    QSize,
    Qt,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QDrag,
    QStandardItemModel,
)
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QLabel,
    QProgressBar,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionComboBox,
    QStylePainter,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QToolTip,
    QVBoxLayout,
)

from gui.table.number_gutter import NumberGutter
from planner import i18n


class LibSortItem(QTableWidgetItem):
    """Sorts by the numeric UserRole payload (text comparison as fallback)."""

    def __lt__(self, other):
        a = self.data(Qt.ItemDataRole.UserRole)
        b = other.data(Qt.ItemDataRole.UserRole)
        if a is not None and b is not None:
            return a < b
        return super().__lt__(other)


class LibPlayItem(QTableWidgetItem):
    """▶/■ cell: sorts by its track path, NOT the marker text — so flipping
    the marker while the table is sorted by this column never reorders rows."""

    def __lt__(self, other):
        a = self.data(Qt.ItemDataRole.UserRole)
        b = other.data(Qt.ItemDataRole.UserRole)
        return str(a or "") < str(b or "")


if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget as WidgetHost
else:
    WidgetHost = object


class PreviewColumnMixin(WidgetHost):
    """The ▶ column of the library and the tournament tree: a click on it
    plays that row's title as a preview, or stops it while it shows ■.

    The class it is mixed into has the `table`, a `playRequested(path, row)`
    signal and `_start_row(row)`, which knows where its rows keep the path."""
    table: QTableWidget
    if TYPE_CHECKING:
        # Declared for the type checker only: at run time a stub here would
        # shadow the host's own `_start_row` further along the MRO.
        playRequested: Signal
        def _start_row(self, row: int) -> object: ...

    def _on_cell_clicked(self, row: int, col: int):
        """A click on the ▶ column toggles preview playback of that row."""
        if col != 0:
            return
        it = self.table.item(row, 0)
        if it is None:
            return
        if it.text() == "■":
            self.on_playback_stopped()
            self.playRequested.emit(None, -1)
            return
        self._start_row(row)

    def on_playback_stopped(self):
        """Reset the ▶/■ marker — playback ended or started somewhere else."""
        model = self.table.model()
        if model.rowCount() == 0:
            return
        # Qt's own search: a Python item() per row is 0.14 s over 54 000 rows.
        for hit in model.match(model.index(0, 0), Qt.ItemDataRole.DisplayRole, "■", -1,
                               Qt.MatchFlag.MatchExactly):
            model.setData(hit, "▶")


class LoadOverlay(QFrame):
    """What the browser is loading, on top of its table.

    While the whole library loads it covers the table: the favorites under it
    are not what was asked for. While the rows are written it is a strip at
    the table's foot, and clicks go through to the rows above. Either way the
    rest of the window keeps working."""

    def __init__(self, table: QTableWidget):
        super().__init__(table)
        self.view = table
        self.setObjectName("LibLoadOverlay")
        self.setAutoFillBackground(True)
        self.setStyleSheet("QFrame#LibLoadOverlay { background: palette(base);"
                           " border-top: 1px solid palette(mid); }")
        self.label = QLabel(self)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bar = QProgressBar(self)
        self.bar.setTextVisible(False)
        self.bar.setMaximumHeight(12)
        # The stretches centre the two in the cover and take no room in the strip.
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 4, 12, 6)
        lay.addStretch(1)
        lay.addWidget(self.label)
        lay.addWidget(self.bar, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addStretch(1)
        self.covering = False
        self.hide()

    def show_loading(self, text: str):
        """Cover the table, with a busy bar: the loader tells no count."""
        self.covering = True
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self.label.setText(text)
        self.bar.setRange(0, 0)
        self.bar.setFixedWidth(260)
        self.place()
        self.show()
        self.raise_()

    def show_progress(self, text: str, done: int, total: int):
        """The strip at the foot, unless the table is covered."""
        if self.covering:
            return
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.label.setText(text)
        self.bar.setRange(0, total)
        self.bar.setValue(done)
        self.place()
        self.show()
        self.raise_()

    def finish(self, covering: bool):
        """Hide the cover (`covering`) or the strip, whichever is up."""
        if covering == self.covering:
            self.covering = False
            self.hide()

    def place(self):
        vp = self.view.viewport().geometry()
        if self.covering:
            self.setGeometry(vp)
            return
        self.bar.setFixedWidth(max(60, vp.width() - 24))
        h = self.sizeHint().height()
        self.setGeometry(vp.x(), vp.y() + vp.height() - h, vp.width(), h)


class HdrButton(QToolButton):
    """A header button as wide as its text plus the QSS padding: QToolButton's
    own size hint adds ~12 px of air on top, too wide next to the title."""

    def sizeHint(self):
        # 4 px padding + 1 px border per side, +1 so a glyph's overhang isn't clipped
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 11,
                     super().sizeHint().height())

    def minimumSizeHint(self):
        return self.sizeHint()


class TickFilterCombo(QComboBox):
    """A filter that takes several choices at once: a click on a choice ticks
    it and leaves the list open for the next, the first line ("all") clears
    the ticks.

    The current index stays on the first line; the box paints `summary()`
    instead. Wheel and arrow keys still step through the choices one by
    one, each step picking just that choice, as a plain combo does."""

    ticksChanged = Signal()

    def __init__(self, everything: str, choices, parent=None):
        """`everything` is the first line, `choices` the (label, value) pairs."""
        super().__init__(parent)
        self.addItem(everything, "")
        for label, value in choices:
            self.addItem(label, value)
            self._item(self.count() - 1).setCheckState(Qt.CheckState.Unchecked)
        # The combo's menu delegate draws a tick as a ~20 px menu check box;
        # an item-view one draws the style's own, as tall as the text. The rows
        # keep the menu's height, or they shrink to the text and are fiddly.
        self.setItemDelegate(QStyledItemDelegate(self))
        row_h = self.fontMetrics().height() + 8
        for i in range(self.count()):
            self._item(i).setSizeHint(QSize(0, row_h))
        self.pressed_in_list = False
        self.view().viewport().installEventFilter(self)
        self.currentIndexChanged.connect(self._on_index_changed)

    def _item(self, i: int):
        """Row i of the combo's own model, a QStandardItemModel: its items
        carry the ticks."""
        return cast(QStandardItemModel, self.model()).item(i)

    def ticked(self) -> list[str]:
        """The ticked values, in the list's order."""
        return [self.itemData(i) for i in range(1, self.count())
                if self._item(i).checkState() == Qt.CheckState.Checked]

    def set_ticked(self, values):
        for i in range(1, self.count()):
            self._item(i).setCheckState(
                Qt.CheckState.Checked if self.itemData(i) in values
                else Qt.CheckState.Unchecked)
        self.update()
        self.ticksChanged.emit()

    def summary(self) -> str:
        """What the box shows: the first line while nothing is ticked."""
        return self.itemText(0)

    def showPopup(self):
        self.pressed_in_list = False
        super().showPopup()

    def eventFilter(self, obj, ev):
        # Runs before the popup's own filter, which would close the list.
        if ev.type() == QEvent.Type.MouseButtonPress:
            self.pressed_in_list = True
        elif ev.type() == QEvent.Type.MouseButtonRelease:
            row = self.view().indexAt(ev.position().toPoint()).row()
            # Fusion lays the list over the box, the first line under the
            # mouse: the release of the click that opened it lands there.
            if row == 0 and not self.pressed_in_list:
                return True
            if row > 0:
                value = self.itemData(row)
                picked = self.ticked()
                if value in picked:
                    self.set_ticked([v for v in picked if v != value])
                    return True
                self.set_ticked(picked + [value])
                if not self.ticked():
                    # The last tick ticked them all, which is the first line:
                    # the list shuts rather than flicker its ticks away under the mouse.
                    self.hidePopup()
                return True
            if row == 0:
                self.hidePopup()
                self.set_ticked(())
                return True
        return super().eventFilter(obj, ev)

    def _on_index_changed(self, index):
        if index > 0:
            value = self.itemData(index)
            self.blockSignals(True)
            self.setCurrentIndex(0)
            self.blockSignals(False)
            self.set_ticked([value])

    def paintEvent(self, _ev):
        p = QStylePainter(self)
        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)
        opt.currentText = self.fontMetrics().elidedText(
            self.summary(), Qt.TextElideMode.ElideRight,
            self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, opt,
                                        QStyle.SubControl.SC_ComboBoxEditField,
                                        self).width())
        p.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, opt)
        p.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, opt)


class ClassFilterCombo(TickFilterCombo):
    """The class filter, several classes at once. Every class ticked is
    "All classes", which shows the untagged titles too."""

    def __init__(self, parent=None):
        super().__init__("All classes", [(i18n.t("Class %s") % cls, cls)
                                         for cls in ("D", "C", "B", "A", "S")], parent)

    def classes(self) -> list[str]:
        """The ticked classes, D to S."""
        return self.ticked()

    def set_classes(self, classes):
        self.set_ticked(classes)

    def set_ticked(self, values):
        if all(self.itemData(i) in values for i in range(1, self.count())):
            values = ()    # every class ticked is "All classes"
        super().set_ticked(values)

    def summary(self) -> str:
        picked = self.classes()
        return i18n.t("Class %s") % " + ".join(picked) if picked else super().summary()


class KidFilterCombo(TickFilterCombo):
    """🧒 The kid filter, several verdicts at once (Marcel 2026-12-01: "so i can
    select maybe and fine"). Every verdict ticked is not "Kids: all": a
    title nobody analysed has no verdict, and only "Kids: all" shows it."""

    def __init__(self, parent=None):
        super().__init__("🧒 Kids: all", [("✅ Fine for kids", "fine"),
                                         ("🟡 Maybe for kids", "maybe"),
                                         ("🚫 Not for kids", "unsuitable")], parent)

    def summary(self) -> str:
        """The ticked verdicts by their glyphs: 🧒 ✅ + 🟡."""
        glyphs = [self.itemText(self.findData(v)).split()[0] for v in self.ticked()]
        return "🧒 " + " + ".join(glyphs) if glyphs else super().summary()


class LibTable(QTableWidget):
    """Read-only library list whose rows drag out as file URLs — dropping one
    on a deck/wishlist behaves exactly like a file dragged in from Explorer."""

    space_cb: Callable[[int], None] | None = None   # set by LibraryBrowser
    seek_cb: Callable[[int], None] | None = None    # set by MainWindow
    lyrics_cb: Callable[[int], None] | None = None  # set by LibraryBrowser
    tags_cb: Callable[[], None] | None = None       # set by LibraryBrowser
    context_menu_cb: Callable | None = None         # set by LibraryBrowser
    resize_cb: Callable | None = None               # set by LibraryBrowser
    tooltip_cb: Callable[[int, int], str] | None = None   # set by LibraryBrowser
    gutter: NumberGutter | None = None                    # 🔢 set by LibraryBrowser

    def updateGeometries(self):
        if self.gutter is None:      # still being built
            super().updateGeometries()
            return
        self.gutter.fit_header()
        super().updateGeometries()
        self.gutter.place()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.resize_cb is not None:
            self.resize_cb()

    def viewportEvent(self, event):
        # A cell's hover text is built when the mouse rests on it, not stored on
        # every item at fill time: that was ~9 s of a 54 000-title fill. A cell
        # without one falls through to Qt, which shows the table's own help.
        if event.type() == QEvent.Type.ToolTip and self.tooltip_cb is not None:
            index = self.indexAt(event.pos())
            text = self.tooltip_cb(index.row(), index.column()) if index.isValid() else ""
            if text:
                QToolTip.showText(event.globalPos(), text, self.viewport(),
                                  self.visualRect(index))
                return True
        return super().viewportEvent(event)

    def contextMenuEvent(self, event):
        # Override the widget event directly — a viewport
        # customContextMenuRequested connection never fired here, so the
        # right-click menu silently did nothing.
        if self.context_menu_cb is not None:
            self.context_menu_cb(event)
        else:
            super().contextMenuEvent(event)

    def keyPressEvent(self, event):
        """Space / Enter: play/stop the selected library row; Ctrl+←/→: seek
        ∓30 s — same shortcuts as in the decks. Ctrl+L: 📝 its lyrics.
        Ctrl+T: 🏷 the tags of the selected titles."""
        key = event.key()
        if (key == Qt.Key.Key_T
                and event.modifiers() == Qt.KeyboardModifier.ControlModifier
                and self.tags_cb is not None):
            self.tags_cb()
            event.accept()
            return
        if (key == Qt.Key.Key_L
                and event.modifiers() == Qt.KeyboardModifier.ControlModifier
                and self.lyrics_cb is not None and self.currentRow() >= 0):
            self.lyrics_cb(self.currentRow())
            event.accept()
            return
        if (key in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter)
                and event.modifiers() in (Qt.KeyboardModifier.NoModifier,
                                          Qt.KeyboardModifier.KeypadModifier)
                and self.space_cb is not None):
            row = self.currentRow()
            if row >= 0:
                self.space_cb(row)
                event.accept()
                return
        if (key in (Qt.Key.Key_Left, Qt.Key.Key_Right)
                and event.modifiers() & Qt.KeyboardModifier.ControlModifier
                and self.seek_cb is not None):
            self.seek_cb(-30000 if key == Qt.Key.Key_Left else 30000)
            event.accept()
            return
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            # A library row is never removed; left unaccepted, the key went on
            # to the 🏆 pane, which removed the entry picked in its tree.
            event.accept()
            return
        super().keyPressEvent(event)

    def shown_selected_rows(self) -> list[int]:
        """The selected rows a filter has not hidden, top to bottom. From the
        ranges: selectedIndexes() makes an index per cell, 2 s after a Ctrl+A
        over 50,000 titles."""
        picked = self.selectionModel().selection()
        ranges = [picked.at(i) for i in range(picked.count())]
        rows = {r for span in ranges for r in range(span.top(), span.bottom() + 1)}
        return sorted(r for r in rows if not self.isRowHidden(r))

    def startDrag(self, _actions):
        paths = [it.data(Qt.ItemDataRole.UserRole)
                 for r in self.shown_selected_rows() if (it := self.item(r, 0))]
        paths = [p for p in paths if p]
        if not paths:
            return
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(p)) for p in paths])
        mime.setText("\n".join(str(p) for p in paths))
        drag = QDrag(self)
        drag.setMimeData(mime)
        # No Move: the shell would take the MP3 out of the library.
        drag.exec(Qt.DropAction.CopyAction | Qt.DropAction.LinkAction,
                  Qt.DropAction.CopyAction)


def fill_track_columns(table, fixed=None, artist_col=2, title_col=3):
    """Stretch a ▶/Dance/Artist/Title/BPM/⏱/Pop/Class list so it exactly fills
    its viewport — the narrow columns keep a fixed size, Artist and Title share
    the rest. Shared with the 🏆 tournament pane so the same track reads the
    same width in both lists; that pane carries an extra Round column and hands
    in its own `fixed` widths and Artist/Title positions."""
    vp_w = table.viewport().width()
    if vp_w < 80:
        return
    fixed = fixed if fixed is not None else {0: 30, 1: 90, 4: 52, 5: 52, 6: 52, 7: 70}
    # A column ticked away in the header menu claims no width, and the room it
    # used to take belongs to Artist and Title like the rest of the leftover.
    shown = {c: w for c, w in fixed.items() if not table.isColumnHidden(c)}
    rest = vp_w - sum(shown.values())
    hh = table.horizontalHeader()
    hh.blockSignals(True)
    for col, w in shown.items():
        table.setColumnWidth(col, w)
    if table.isColumnHidden(artist_col):
        table.setColumnWidth(title_col, max(120, rest))
    else:
        title_w = max(120, int(rest * 0.6))
        table.setColumnWidth(artist_col, max(80, rest - title_w))   # Artist sits LEFT
        table.setColumnWidth(title_col, title_w)
    hh.blockSignals(False)


# Roughly the resting label of every filter combo ("All categories" is the
# longest of them). Anything a user PICKS may be longer and is elided.
FILTER_CHARS = 14


def cap_filter_combo(combo: QComboBox, chars: int = FILTER_CHARS) -> QComboBox:
    """Let the resting label decide a filter's width, not its longest entry.

    A QComboBox asks for the width of its widest entry and refuses to shrink
    below it, so one wordy category label made the library pane that wide —
    and squeezed the 🔍 search box beside it down to a sliver. Capped, a long
    pick elides in the box while the list still opens at its full width.
    """
    combo.setSizeAdjustPolicy(
        QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(chars)
    combo.setMaximumWidth(combo.sizeHint().width())
    combo.view().setMinimumWidth(combo.view().sizeHintForColumn(0) + 24)
    return combo
