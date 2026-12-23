"""💾 Save all's window, answered without showing it: for the tests of what
Save all writes, which are not about the question it asks first."""
from PySide6.QtWidgets import QDialog


class EverythingToThePlaylistFolder:
    """Every list ticked, into the playlist folder: what Save all did before
    it asked (gui.dialogs.export_dialogs.SaveAllDialog)."""

    def __init__(self, parent, names, root, last_dir):
        self.names = names

    def exec(self):
        return QDialog.DialogCode.Accepted

    def deleteLater(self):
        pass

    def picks(self) -> list[int]:
        return list(range(len(self.names)))

    def folder(self):
        return None
