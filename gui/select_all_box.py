"""☑ One tri-state tick above a list of ticks, like "(Select All)" in a filter:
ticked = every row, partly ticked = some, clear = none."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QListWidget

from planner import i18n


def select_all_box(lst: QListWidget) -> QCheckBox:
    """A "Select all" box that ticks or clears every row of `lst` and follows
    the rows' own ticks. The caller puts it above the list."""
    all_chk = QCheckBox(i18n.t("Select all"))
    all_chk.setObjectName("select_all")

    def sync_all():
        states = {lst.item(i).checkState() for i in range(lst.count())}
        all_chk.blockSignals(True)
        all_chk.setCheckState(
            Qt.CheckState.Checked if states == {Qt.CheckState.Checked}
            else Qt.CheckState.Unchecked if Qt.CheckState.Checked not in states
            else Qt.CheckState.PartiallyChecked)
        all_chk.blockSignals(False)

    def tick_all(_checked=False):
        # Decided by the rows, not by the state Qt moved the box on to: once
        # the box was shown partly ticked, Qt makes it tri-state, and a click
        # on a clear box then lands on "partly" (BUG: Select all cleared).
        every = all(lst.item(i).checkState() == Qt.CheckState.Checked
                    for i in range(lst.count()))
        state = Qt.CheckState.Unchecked if every else Qt.CheckState.Checked
        lst.blockSignals(True)
        for i in range(lst.count()):
            lst.item(i).setCheckState(state)
        lst.blockSignals(False)
        sync_all()
    all_chk.setTristate(False)
    all_chk.clicked.connect(tick_all)
    lst.itemChanged.connect(lambda _item: sync_all())
    sync_all()
    return all_chk
