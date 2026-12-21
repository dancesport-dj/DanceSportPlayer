"""Several titles dropped onto a list that holds them already: decide before anything is added.

One row per dropped title, laid out like the Check duplicates dialog: the two
files on the left, a Skip / Replace / Keep both choice on the right. Nothing has
been added yet, so Cancel leaves the list as it was.
"""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from gui.dialogs.row_keys import RowKeys
from planner import i18n

REPLACE, ADD, SKIP = "replace", "add", "skip"
KEYS = {Qt.Key.Key_S: SKIP, Qt.Key.Key_R: REPLACE, Qt.Key.Key_E: ADD, Qt.Key.Key_B: ADD}
# After the add (LateTwinsDialog): which of the two goes again.
REMOVE_NEW, REMOVE_HELD = "remove new", "remove held"
LATE_KEYS = {Qt.Key.Key_K: ADD, Qt.Key.Key_N: REMOVE_NEW, Qt.Key.Key_L: REMOVE_HELD}


def _entry_name(entry) -> str:
    path = getattr(entry, "path", None)
    return Path(str(path)).name if path else (getattr(entry, "title", "") or "?")


def _html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;")


class DropDuplicatesDialog(QDialog):
    """`pairs`: [(dropped entry, entry already in the list, same_audio), …]."""

    title = "Already in this list"
    head = "These dropped titles are in the list already. What should happen to each?"
    hint = "Tab moves through the titles · S = skip · R = replace · E / B = keep both"
    # (label, answer) in the order the choice lists them; the first is the default.
    items = (("⏭  ", "Skip", SKIP), ("🔁  ", "Replace", REPLACE), ("➕  ", "Keep both", ADD))
    row_keys = KEYS
    choice_width = 150

    def __init__(self, parent, pairs: list):
        super().__init__(parent)
        self.setWindowTitle(i18n.t(self.title))
        self.setMinimumWidth(640)
        self.pairs = pairs
        self.keys = RowKeys(self, self.row_keys)
        self.combos: list[QComboBox] = []
        outer = QVBoxLayout(self)
        head = QLabel(i18n.t(self.head))
        head.setWordWrap(True)
        outer.addWidget(head)
        hint = QLabel(i18n.t(self.hint))
        hint.setStyleSheet("color:#666; font-size:11px;")
        outer.addWidget(hint)
        body = QWidget()
        lyt = QVBoxLayout(body)
        for dropped, held, same_audio in pairs:
            lyt.addWidget(self._row(dropped, held, same_audio))
        lyt.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)
        if self.combos:
            self.combos[0].setFocus()

    def _row(self, dropped, held, same_audio: bool) -> QFrame:
        box = QFrame()
        box.setFrameShape(QFrame.Shape.StyledPanel)
        row = QHBoxLayout(box)
        kind = (i18n.t("🟰  Same audio") if same_audio
                else i18n.t("≈  Same title or recording"))
        info = QLabel(f"<b>{kind}</b><br>"
                      + i18n.t("In the list: %s") % _html(_entry_name(held))
                      + "<br>"
                      + i18n.t("Dropped: %s") % _html(_entry_name(dropped)))
        info.setWordWrap(True)
        info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        info.setStyleSheet("font-size:11px;")
        row.addWidget(info, stretch=2)
        combo = QComboBox()
        for icon, label, answer in self.items:
            combo.addItem(icon + i18n.t(label), answer)
        combo.setFixedWidth(self.choice_width)
        row.addWidget(combo, 0, Qt.AlignmentFlag.AlignVCenter)
        self.keys.add(combo, box)
        self.combos.append(combo)
        return box

    def choices(self) -> list[str]:
        """One of REPLACE / ADD / SKIP per pair, in the order given."""
        return [c.currentData() for c in self.combos]


class LateTwinsDialog(DropDuplicatesDialog):
    """The titles a drop added before their Chromaprints were read, which
    turned out to be a recording the list held already. They are in the list
    by now: keeping both is the default, Cancel keeps both too."""

    title = "Same recording found"
    head = ("These titles you just added are the same recording as titles "
            "already in the list. What should happen to each?")
    hint = ("Tab moves through the titles · K = keep both · N = remove the new one"
            " · L = remove the one in the list")
    items = (("➕  ", "Keep both", ADD), ("🗑  ", "Remove the new one", REMOVE_NEW),
             ("🗑  ", "Remove the one in the list", REMOVE_HELD))
    row_keys = LATE_KEYS
    choice_width = 230
