"""🌳 The ⚙ Settings tabs as a list on the left, as IntelliJ's settings do.

While 🔎 Find a setting has hits, the list keeps only the tabs that hold
one, each with its count; a click goes to that tab's first hit.
"""
from collections import Counter
from collections.abc import Iterator

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtWidgets import (
    QHeaderView,
    QScrollArea,
    QStackedWidget,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

TAB_FONT_SCALE = 1.15   # rows a click can hit easily, as in mockup S1
TAB_INDEX = Qt.ItemDataRole.UserRole
FIRST_HIT = Qt.ItemDataRole.UserRole + 1  # while filtered: where a click goes


def tabs_holding(widget: QWidget) -> QTabWidget | None:
    """The QTabWidget the widget is a page of, hidden only while another tab
    is on; None when it is no tab's page."""
    stack = widget.parentWidget()
    tabs = stack.parentWidget() if isinstance(stack, QStackedWidget) else None
    return tabs if isinstance(tabs, QTabWidget) else None


def page_of(tabs: QTabWidget, index: int) -> QWidget:
    area = tabs.widget(index)
    page = area.widget() if isinstance(area, QScrollArea) else area
    if page is None:
        raise IndexError(f"no settings page at tab {index}")
    return page


def can_be_shown(widget: QWidget, page: QWidget, folds: dict) -> bool:
    """Hidden only behind another tab or a fold: a widget the dialog hid
    for good (a note that does not apply, a row of another build) is not."""
    w = widget
    while w is not page:
        parent = w.parentWidget()
        if parent is None:
            return False  # not on the page at all
        if not w.isVisibleTo(parent) and w not in folds and tabs_holding(w) is None:
            return False
        w = parent
    return True


def unfold_to(widget: QWidget, folds: dict) -> None:
    """Open every fold that hides the widget; the tab stays as it is."""
    w = widget
    while w is not None:
        parent = w.parentWidget()
        if w in folds and parent is not None and not w.isVisibleTo(parent):
            folds[w].setChecked(True)
        w = parent


def open_to(widget: QWidget, folds: dict) -> None:
    """Switch every tab and open every fold that hides the widget."""
    unfold_to(widget, folds)
    w = widget
    while w is not None:
        if (tabs := tabs_holding(w)) is not None:
            tabs.setCurrentIndex(tabs.indexOf(w))
        w = w.parentWidget()


class SettingsTree(QTreeWidget):
    """One row per tab; picking one opens it."""

    def __init__(self, tabs: QTabWidget, folds: dict, parent: QWidget | None = None):
        """`folds`: a part folded away → the button that opens it."""
        super().__init__(parent)
        self.tabs = tabs
        self.folds = folds
        self.following = False
        self.setHeaderHidden(True)
        self.setRootIsDecorated(False)
        self.setColumnCount(2)
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        # Rows a click can hit easily: mockup S1's 4 px above and below.
        self.setStyleSheet("QTreeView::item { padding: 4px 0px; }")
        self.currentItemChanged.connect(self._open)
        tabs.currentChanged.connect(self._follow_tab)
        self.rebuild()

    def rebuild(self) -> None:
        """One item per tab the app mode shows."""
        self.following = True
        self.clear()
        for i in range(self.tabs.count()):
            if not self.tabs.isTabVisible(i):
                continue
            item = QTreeWidgetItem(self, [self.tabs.tabText(i)])
            font = item.font(0)
            font.setPointSizeF(font.pointSizeF() * TAB_FONT_SCALE)
            item.setFont(0, font)
            item.setData(0, TAB_INDEX, i)
        self.following = False
        self._follow_tab(self.tabs.currentIndex())

    def tab_item(self, index: int) -> QTreeWidgetItem | None:
        return next((item for item in self.items() if item.data(0, TAB_INDEX) == index), None)

    def items(self) -> Iterator[QTreeWidgetItem]:
        for n in range(self.topLevelItemCount()):
            if (item := self.topLevelItem(n)) is not None:
                yield item

    def tab_of(self, widget: QWidget) -> int:
        """The index of the tab a widget is on, -1 when on none."""
        return next((i for i in range(self.tabs.count())
                     if page_of(self.tabs, i).isAncestorOf(widget)), -1)

    def filter_to(self, hits: list[QWidget]) -> None:
        """Keep the tabs with a hit, each with its count."""
        tabs_of_hits = [self.tab_of(hit) for hit in hits]
        count = Counter(tabs_of_hits)
        first = {}
        for hit, index in zip(hits, tabs_of_hits, strict=True):
            first.setdefault(index, hit)
        for item in self.items():
            index = item.data(0, TAB_INDEX)
            item.setHidden(not count[index])
            item.setText(1, str(count[index]) if count[index] else "")
            item.setData(0, FIRST_HIT, first.get(index))

    def clear_filter(self) -> None:
        """Every tab back, without counts."""
        for item in self.items():
            item.setHidden(False)
            item.setText(1, "")
            item.setData(0, FIRST_HIT, None)
        self._follow_tab(self.tabs.currentIndex())

    def _follow_tab(self, index: int) -> None:
        """The open tab is the one picked."""
        if self.following:
            return
        if (item := self.tab_item(index)) is None:
            return  # a tab the list does not show
        self.following = True
        self.setCurrentItem(item)
        self.following = False

    def _open(self, item: QTreeWidgetItem | None, _previous=None) -> None:
        if item is None or self.following:
            return
        self.tabs.setCurrentIndex(item.data(0, TAB_INDEX))
        if (hit := item.data(0, FIRST_HIT)) is not None:
            self._scroll_to(hit)

    def _scroll_to(self, widget: QWidget) -> None:
        """Open what hides the widget and scroll it to the top of its page."""
        open_to(widget, self.folds)
        area = self.tabs.currentWidget()
        if isinstance(area, QScrollArea) and (page := area.widget()) is not None:
            # After the switch and the unfold have been laid out.
            QTimer.singleShot(0, self, lambda: area.verticalScrollBar().setValue(
                widget.mapTo(page, QPoint(0, 0)).y()))
