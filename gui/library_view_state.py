"""🔁 The library's view as it was left: filters, sort, 📁 folder, selection.

MainWindow saves `view_state()` whenever it changes and hands it back to
`apply_view_state()` at the next start. The settings are applied before the
library has its titles, so the selected titles and the folder wait for them,
and a state saved in between still names them. The 🌐 whole library is not
part of it: the app starts on the favorites as before (Marcel, 2026-12-02).
"""
from typing import TYPE_CHECKING, Any, TypeGuard

from PySide6.QtCore import QSignalBlocker, Qt, QTimer
from PySide6.QtWidgets import QAbstractItemView, QComboBox

if TYPE_CHECKING:
    from pathlib import Path

    from PySide6.QtWidgets import QWidget as WidgetHost

    from gui.library_folders import FolderTree
    from gui.library_parts import LibTable
else:
    WidgetHost = object

SAVE_AFTER_MS = 500
# A selection above this many rows is not kept: Ctrl+A over the whole library
# sorted and saved 54 000 paths on every change.
SELECTED_MAX = 1000
ORDERS = {"asc": Qt.SortOrder.AscendingOrder, "desc": Qt.SortOrder.DescendingOrder}


def _is_text_list(value) -> TypeGuard[list[str]]:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


class LibraryViewStateMixin(WidgetHost):
    """Part of LibraryBrowser; `viewStateChanged` is declared there."""

    wanted_paths: set[str]
    state_timer: QTimer
    table: LibTable
    folders: FolderTree
    entries: list

    if TYPE_CHECKING:
        def row_path(self, row: int) -> Path | None: ...
        def _refilter(self) -> None: ...
        def _on_selection_changed(self, *_) -> None: ...
        def __getattr__(self, name: str) -> Any: ...

    def _combos(self) -> dict[str, QComboBox]:
        return {"dance": self.dance_combo, "vocal": self.vocal_combo,
                "category": self.cat_combo, "plays": self.plays_combo,
                "added": self.added_combo, "language": self.lang_combo}

    def _checks(self) -> dict:
        return {"unplanned": self.unplanned_chk, "class_only": self.class_only_chk,
                "lyrics": self.lyrics_btn}

    def _watch_view_state(self):
        """Report the view a moment after it last changed, not per keystroke."""
        self.wanted_paths = set()
        self.reported_state = None
        self.state_timer = QTimer(self)
        self.state_timer.setSingleShot(True)
        self.state_timer.setInterval(SAVE_AFTER_MS)
        self.state_timer.timeout.connect(self._report_view_state)
        self.table.selectionModel().selectionChanged.connect(self.state_timer.start)
        self.table.selectionModel().selectionChanged.connect(self._on_selection_changed)
        self.table.horizontalHeader().sortIndicatorChanged.connect(self.state_timer.start)

    def _report_view_state(self):
        """Every refilter restarts the timer; a state the same as the one
        reported last would only rewrite the settings file."""
        state = self.view_state()
        if state != self.reported_state:
            self.reported_state = state
            self.viewStateChanged.emit(state)

    def _selected_to_keep(self) -> list[str]:
        if self.wanted_paths:
            return sorted(self.wanted_paths)
        picked = self.table.selectionModel().selection()
        if sum(picked.at(i).height() for i in range(picked.count())) > SELECTED_MAX:
            return []
        return sorted(str(self.row_path(i.row()))
                      for i in self.table.selectionModel().selectedRows())

    def view_state(self) -> dict:
        state: dict[str, Any] = {"text": self.filter_edit.text()}
        for key, combo in self._combos().items():
            state[key] = combo.currentData() or ""
        state["classes"] = self.class_combo.classes()
        state["kids"] = self.kid_combo.ticked()
        for key, check in self._checks().items():
            state[key] = check.isChecked()
        state["folder"] = self.folders.wanted or self.folders.folder()
        hh = self.table.horizontalHeader()
        col = hh.sortIndicatorSection()
        state["sort"] = ([col, "desc" if hh.sortIndicatorOrder() == Qt.SortOrder.DescendingOrder
                          else "asc"] if 0 <= col < self.table.columnCount() else None)
        state["selected"] = self._selected_to_keep()
        return state

    def apply_view_state(self, state):
        """Put a saved view back; a value that does not fit is skipped."""
        if not isinstance(state, dict):
            return
        self._apply_filters(state)
        if isinstance(folder := state.get("folder"), str):
            self.folders.want(folder)
        self._apply_sort(state.get("sort"))
        if _is_text_list(selected := state.get("selected")):
            self.wanted_paths = set(selected)
        if state.get("unplanned") is True:
            self.unplannedToggled.emit(True)   # the planned set, for the filter
        self._refilter()

    def _apply_filters(self, state: dict):
        if isinstance(text := state.get("text"), str):
            # Not behind a QSignalBlocker: the field shows its ✖ clear button
            # from its own textChanged. The debounce that textChanged starts is
            # stopped; apply_view_state filters once at its end.
            self.filter_edit.setText(text)
            self.filter_timer.stop()
        for key, combo in self._combos().items():
            value = state.get(key)
            if not isinstance(value, str):
                continue
            idx = combo.findData(value) if value else 0
            if idx >= 0:
                with QSignalBlocker(combo):
                    combo.setCurrentIndex(idx)
        if _is_text_list(classes := state.get("classes")):
            with QSignalBlocker(self.class_combo):
                self.class_combo.set_classes(classes)
        if _is_text_list(kids := state.get("kids")):
            with QSignalBlocker(self.kid_combo):
                self.kid_combo.set_ticked(kids)
        for key, check in self._checks().items():
            if isinstance(on := state.get(key), bool):
                with QSignalBlocker(check):
                    check.setChecked(on)

    def _apply_sort(self, sort):
        if not (isinstance(sort, list) and len(sort) == 2):
            return
        col, order = sort
        if (type(col) is not int or not 0 <= col < self.table.columnCount()
                or order not in ORDERS):
            return
        hh = self.table.horizontalHeader()
        with QSignalBlocker(hh):
            hh.setSortIndicator(col, ORDERS[order])

    def _wanted_rows_arrived(self):
        """After a fill: once the library has its titles, the wanted selection
        has been put back as far as they still exist, and is shown."""
        if not (self.wanted_paths and self.entries):
            return
        self.wanted_paths = set()
        rows = self.table.selectionModel().selectedRows()
        if rows:
            # The scroll range is set in Qt's delayed layout pass, after this.
            self.table.updateGeometries()
            self.table.scrollTo(min(rows, key=lambda i: i.row()),
                                QAbstractItemView.ScrollHint.PositionAtCenter)

