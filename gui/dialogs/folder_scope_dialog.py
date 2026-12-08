"""📁 Which folders of the Favorites library ⚡ Generate draws from."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)

from gui.select_all_box import select_all_box
from planner import i18n
from planner.music.folder_scope import library_folders


def ask_library_folders(parent, root, entries, chosen=()) -> list[str] | None:
    """The folders ticked in a list of the library's folders, or None when the
    dialog is cancelled. Each folder stands for the titles directly in it."""
    dlg = QDialog(parent)
    dlg.setWindowTitle(i18n.t("Draw from these folders"))
    lay = QVBoxLayout(dlg)
    lay.addWidget(QLabel(i18n.t(
        "Each folder counts for the titles directly in it,\n"
        "not for the folders below it.")))
    lst = QListWidget()
    picked = {str(f).lower() for f in chosen}
    for name, count in library_folders(entries, root):
        shown = name or i18n.t("(main folder)")
        item = QListWidgetItem(i18n.t("📁 %s — %d titles") % (shown, count))
        item.setData(Qt.ItemDataRole.UserRole, name)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Checked if name in picked
                           else Qt.CheckState.Unchecked)
        lst.addItem(item)
    lay.addWidget(select_all_box(lst))
    lay.addWidget(lst)

    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                           | QDialogButtonBox.StandardButton.Cancel)
    box.accepted.connect(dlg.accept)
    box.rejected.connect(dlg.reject)
    lay.addWidget(box)
    try:
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return None
        return [lst.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(lst.count())
                if lst.item(i).checkState() == Qt.CheckState.Checked]
    finally:
        dlg.deleteLater()      # a child of the window: kept, every ask adds one
