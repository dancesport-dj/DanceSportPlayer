"""💬 What the app asks or tells the person at the screen, and its file pickers.

One place between the app and Qt's static boxes and pickers. A caller asks a
yes/no question and gets a bool, names a file and gets a path ("" when the
picker was cancelled); it never handles Qt's button flags or the
(path, filter) pairs. Tests replace these functions (`mock.patch.object(ask,
"confirm", return_value=False)`) instead of patching Qt.

Each call looks the Qt class, its statics and its buttons up when it runs,
not at import: the German catalog (planner.i18n) and the plain-text guard
(shared.plain_text) patch those statics at start, and both must still see
every box. tests/app/test_ask_owner.py keeps every other module off them.
"""
from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget


def confirm(parent: QWidget | None, title: str, text: str, *, default: bool = True) -> bool:
    """Yes or No; True for Yes. `default` is the answer Enter gives (Escape is No).

    Qt's own question already offers Yes and No with Yes as the default."""
    button = QMessageBox.StandardButton
    if default:
        return QMessageBox.question(parent, title, text) == button.Yes
    return QMessageBox.question(parent, title, text, button.Yes | button.No,
                                button.No) == button.Yes


def decide(parent: QWidget | None, title: str, text: str, *,
           default: bool = True) -> bool | None:
    """Yes, No or Cancel: True, False, or None when the person backed out."""
    button = QMessageBox.StandardButton
    answer = QMessageBox.question(parent, title, text,
                                  button.Yes | button.No | button.Cancel,
                                  button.Yes if default else button.No)
    if answer == button.Yes:
        return True
    if answer == button.No:
        return False
    return None


def inform(parent: QWidget | None, title: str, text: str) -> None:
    QMessageBox.information(parent, title, text)


def warn(parent: QWidget | None, title: str, text: str) -> None:
    QMessageBox.warning(parent, title, text)


def error(parent: QWidget | None, title: str, text: str) -> None:
    QMessageBox.critical(parent, title, text)


def open_file(parent: QWidget | None, title: str, start: str = "", filters: str = "") -> str:
    """One existing file, or "" when the picker was cancelled."""
    path, _ = QFileDialog.getOpenFileName(parent, title, start, filters)
    return path


def open_files(parent: QWidget | None, title: str, start: str = "",
               filters: str = "") -> list[str]:
    """Existing files, or [] when the picker was cancelled."""
    paths, _ = QFileDialog.getOpenFileNames(parent, title, start, filters)
    return paths


def save_file(parent: QWidget | None, title: str, start: str = "", filters: str = "") -> str:
    """Where to save, or "" when the picker was cancelled."""
    path, _ = QFileDialog.getSaveFileName(parent, title, start, filters)
    return path


def pick_folder(parent: QWidget | None, title: str, start: str = "") -> str:
    """A folder, or "" when the picker was cancelled."""
    return QFileDialog.getExistingDirectory(parent, title, start)
