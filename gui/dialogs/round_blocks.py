"""The round builder: one coloured block per round of the party's round
order, dragged into place, each with its title count and a ×.

Marcel, 2026-12-01: "i must be able to drag and drop the boxes so we can
rearange latin and standard". The row only holds the blocks; the round
order box turns them into the pattern line and checks it.
"""
from PySide6.QtCore import QByteArray, QMimeData, Qt, Signal
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QSizePolicy,
    QToolButton,
    QWidget,
)

from planner import i18n
from planner.generate.round_pattern import (
    MAX_ROUND_TITLES,
    MAX_SOCIAL_TITLES,
    SOCIAL_TITLES_MIXED,
)
from shared.plain_text import plain_label
from shared.widgets import name_by_tip

BLOCK_MIME = "application/x-danceplaylist-round-block"
SECTION_NAMES = {"S": "Standard", "L": "Latin", "M": "Social"}
# Background, border and text of a block, as in the mock Marcel chose.
SECTION_COLORS = {"S": ("#dde8fb", "#93b4ec", "#123f8a"),
                  "L": ("#fde8d4", "#f0b37a", "#7a3a00"),
                  "M": ("#d9f0ea", "#7fc4b2", "#0b5345")}


def count_choices(section: str) -> list[tuple[str, str]]:
    """(shown, titles) a block of `section` may hold."""
    top = MAX_SOCIAL_TITLES if section == "M" else MAX_ROUND_TITLES
    choices = [(str(n), str(n)) for n in range(1, top + 1)]
    if section == "M":
        choices.append(("1–2", SOCIAL_TITLES_MIXED))
    return choices


class RoundBlock(QFrame):
    """One round: a drag handle, its section, its title count and a ×."""

    def __init__(self, section: str, titles: str, row: RoundBlocksRow):
        super().__init__()
        self.section = section
        self.press_at = None
        back, border, ink = SECTION_COLORS[section]
        self.setObjectName("round_block")
        self.setStyleSheet(
            f"#round_block {{ background: {back}; border: 1px solid {border};"
            f" border-radius: 6px; }} QLabel {{ color: {ink}; }}")
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setToolTip("Drag to move this round.")
        lyt = QHBoxLayout(self)
        lyt.setContentsMargins(6, 4, 4, 4)
        lyt.setSpacing(4)
        lyt.addWidget(QLabel("⠿"))
        name = plain_label(i18n.t(SECTION_NAMES[section]))
        name.setStyleSheet("font-weight: 600;")
        lyt.addWidget(name)
        self.count = QComboBox()
        self.count.setToolTip("Titles in this round.")
        for shown, value in count_choices(section):
            self.count.addItem(shown, value)
        if self.count.findData(titles) < 0:   # a hand-typed count the combo lacks
            self.count.addItem(titles, titles)
        self.count.setCurrentIndex(self.count.findData(titles))
        lyt.addWidget(self.count)
        self.remove = QToolButton()
        self.remove.setText("×")
        self.remove.setAutoRaise(True)
        self.remove.setToolTip("Remove this round.")
        name_by_tip(self.remove)
        lyt.addWidget(self.remove)
        self.count.currentIndexChanged.connect(lambda *_: row.changed.emit())
        self.remove.clicked.connect(lambda: row.remove_block(self))
        self.row = row

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.press_at = e.position().toPoint()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self.press_at is None or (
                (e.position().toPoint() - self.press_at).manhattanLength()
                < QApplication.startDragDistance()):
            return
        self.press_at = None
        mime = QMimeData()
        mime.setData(BLOCK_MIME, QByteArray(
            str(self.row.blocks.index(self)).encode()))
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.setPixmap(self.grab())
        drag.exec(Qt.DropAction.MoveAction)

    def mouseReleaseEvent(self, e):
        self.press_at = None
        super().mouseReleaseEvent(e)


class RoundBlocksRow(QWidget):
    """The blocks in their order and an "Add round" button. `changed` fires
    when the user moved, added, removed or recounted a block."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.blocks: list[RoundBlock] = []
        self.lyt = QHBoxLayout(self)
        self.lyt.setContentsMargins(0, 0, 0, 0)
        self.lyt.setSpacing(6)
        self.add = QToolButton()
        self.add.setText("+ Add round")
        self.add.setToolTip("Add a round at the end; drag it where it belongs.")
        self.add.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.add)
        for section in "SLM":
            menu.addAction(i18n.t(SECTION_NAMES[section]),
                           lambda s=section: self.add_block(s))
        self.add.setMenu(menu)
        self.lyt.addWidget(self.add)
        self.lyt.addStretch(1)

    def text(self) -> str:
        """The blocks as a pattern line, e.g. "L5 S5 M2"."""
        return " ".join(b.section + b.count.currentData() for b in self.blocks)

    def set_blocks(self, rounds: list[tuple[str, str]]) -> None:
        """Show `rounds`, (section, titles) each, in place of the blocks."""
        for b in self.blocks:
            self._drop(b)
        self.blocks = []
        for section, titles in rounds:
            self._append(section, titles)

    def move_block(self, src: int, dst: int) -> None:
        """Move the block at `src` so it ends up at `dst`."""
        self.blocks.insert(dst, self.blocks.pop(src))
        for i, b in enumerate(self.blocks):
            self.lyt.removeWidget(b)
            self.lyt.insertWidget(i, b)
        self.changed.emit()

    def remove_block(self, block: RoundBlock) -> None:
        self.blocks.remove(block)
        self._drop(block)
        self.changed.emit()

    def add_block(self, section: str) -> None:
        """A new round at the end, holding as many titles as the section's
        other rounds: all Standard rounds must hold the same, and so must all
        Latin ones. A social round starts at one title, whatever the others
        hold: those may differ."""
        if section == "M":
            titles = "1"
        else:
            titles = next((b.count.currentData() for b in self.blocks
                           if b.section == section), "3")
        self._append(section, titles)
        self.changed.emit()

    def drop_index(self, x: float) -> int:
        """Where a block dropped at `x` goes in, before the block whose
        middle lies right of it."""
        return next((i for i, b in enumerate(self.blocks)
                     if x < b.geometry().center().x()), len(self.blocks))

    def dragEnterEvent(self, e):
        if e.mimeData().hasFormat(BLOCK_MIME):
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        if e.mimeData().hasFormat(BLOCK_MIME):
            e.acceptProposedAction()

    def dropEvent(self, e):
        if not e.mimeData().hasFormat(BLOCK_MIME):
            e.ignore()
            return
        src = int(bytes(e.mimeData().data(BLOCK_MIME)).decode())
        slot = self.drop_index(e.position().x())
        dst = slot if slot <= src else slot - 1
        e.acceptProposedAction()
        if dst != src:
            self.move_block(src, dst)

    def _drop(self, block: RoundBlock) -> None:
        # Hidden at once: deleteLater waits for the event loop, and until
        # then the old block would still cover the row.
        self.lyt.removeWidget(block)
        block.hide()
        block.deleteLater()

    def _append(self, section: str, titles: str) -> None:
        block = RoundBlock(section, titles, self)
        self.lyt.insertWidget(len(self.blocks), block)
        self.blocks.append(block)
