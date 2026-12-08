"""The music check's report dialog."""

from PySide6.QtCore import (
    Qt,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QLabel,
    QVBoxLayout,
)

from gui.dialogs.drop_check import FileDropCheckPanel


class MusicReportDialog(QDialog):
    """The kept 🎵 Music check window, with the parts a re-run fills in again."""
    play_state: dict[str, int]
    info: QLabel
    long_chk: QCheckBox
    noise_chk: QCheckBox
    body_lyt: QVBoxLayout
    music_panel: FileDropCheckPanel

    def reset_play_marker(self):
        """An all-clear report has no ▶ to reset; a suspects table replaces this."""
        self.play_state["row"] = -1

    def done(self, result: int):
        # Close and Escape both end here. The window deletes itself on close, and a
        # close delivered by a drop check's progress tick would take the panel away
        # under the running pass (9.B): stop the pass, close once it has ended.
        panel = getattr(self, "music_panel", None)
        if panel is not None and panel.busy():
            panel.cancel()
            if not getattr(self, "close_pending", False):
                self.close_pending = True
                panel.resultsReady.connect(lambda *_: self.done(result),
                                           Qt.ConnectionType.SingleShotConnection)
            return
        super().done(result)
