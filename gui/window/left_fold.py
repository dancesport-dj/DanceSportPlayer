"""◂/▸ The fold of the 📝/▶ panel on the left: the button and the state it
stands for, so the window keeps one name for it (tests.app.test_mainwindow_budget).

The window does the folding itself (FoldMixin._toggle_left_fold), since that
moves its splitter and its other widgets.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QToolButton

from planner import i18n


class LeftFold(QToolButton):
    """The arrow at the left end of the bar under the playlists."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.folded = False
        # The main divider as it stood before the fold, for the way back.
        self.sizes: list[int] = []
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.refresh()

    def refresh(self):
        """The arrow points where the panel goes when clicked."""
        self.setText("▸" if self.folded else "◂")
        self.setAccessibleName(
            i18n.t("Show the panel on the left again") if self.folded
            else i18n.t("Fold the panel on the left away"))
        if self.folded:
            self.setToolTip("Show the panel on the left again")
        else:
            self.setToolTip("Fold the panel on the left away,\n"
                            "for more room for the playlists")
