"""The Tournament day dialog.

Split off gui.dialogs (the package's __init__).
"""
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from planner.models import DANCE_STYLES, rounds_from_pattern
from shared import ask
from shared.widgets import app_icon, hsep, name_by_tip


class TournamentDayDialog(QDialog):
    """Plan a whole tournament day: one row per competition (style, age, class,
    round pattern). Each competition lands in its own free deck; all of them
    share one "already played today" pool so no song repeats across
    competitions (Paso Doble excepted). Returns the rows via competitions()."""

    AGES = [
        "Kinder", "Junioren", "Jugend",
        "Hauptgruppe", "Senioren I", "Senioren II", "Senioren III",
        "Senioren IV", "Senioren V",
    ]
    CLASSES = ["D", "C", "B", "A", "S"]

    def __init__(self, style="Latin", age="Hauptgruppe", cls="S",
                 pattern="6-3-2-1", parent=None):
        super().__init__(parent)
        self.setWindowTitle("📅 Plan tournament day")
        self.setWindowIcon(app_icon())
        self.setModal(True)
        self.rows = []

        lay = QVBoxLayout(self)
        # One line; the rarer detail sits in its tooltip (critique 2026-12-11:
        # the three-line intro was long for a dialog of four fields).
        self.intro = QLabel(
            "One row per competition, each in its own 📅 day deck. "
            "No title plays twice that day (Paso Doble may).")
        self.intro.setToolTip(
            "More than 8 competitions share decks, with labeled round headers.")
        self.intro.setWordWrap(True)
        lay.addWidget(self.intro)
        lay.addWidget(hsep())

        head = QHBoxLayout()
        for text, stretch in (("Style", 2), ("Age", 2), ("Class", 1), ("Rounds", 2)):
            l = QLabel(text)
            l.setStyleSheet("font-weight:600;")
            head.addWidget(l, stretch)
        head.addSpacing(28)
        lay.addLayout(head)

        self.rows_lyt = QVBoxLayout()
        self.rows_lyt.setSpacing(4)
        lay.addLayout(self.rows_lyt)

        # ✖ acts at once, so each removal can be walked back, newest first.
        self.removed: list[tuple[int, tuple]] = []
        btn_row = QHBoxLayout()
        add_btn = QPushButton("➕ Add competition")
        add_btn.clicked.connect(lambda: self._add_row())
        btn_row.addWidget(add_btn, 1)
        self.undo_btn = QPushButton("↶ Undo remove")
        self.undo_btn.setToolTip("Bring back the competition removed last")
        self.undo_btn.setEnabled(False)
        self.undo_btn.clicked.connect(self._undo_remove)
        btn_row.addWidget(self.undo_btn)
        lay.addLayout(btn_row)
        lay.addWidget(hsep())

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                              | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._on_ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

        self._add_row(style, age, cls, pattern)

    def _add_row(self, style="Latin", age="Hauptgruppe", cls="S", pattern="6-3-2-1"):
        row = QWidget()
        hl = QHBoxLayout(row)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(4)

        style_cb = QComboBox()
        style_cb.addItems(list(DANCE_STYLES))
        style_cb.setCurrentText(style)
        age_cb = QComboBox()
        age_cb.addItems(self.AGES)
        age_cb.setCurrentText(age)
        cls_cb = QComboBox()
        cls_cb.addItems(self.CLASSES)
        cls_cb.setCurrentText(cls)
        pat_ed = QLineEdit(pattern)
        pat_ed.setPlaceholderText("e.g. 6-3-2-1")

        rm = QPushButton("✖")
        rm.setFixedWidth(24)
        rm.setToolTip("Remove this competition")
        name_by_tip(rm)
        rm.clicked.connect(lambda: self._remove_row(row))

        hl.addWidget(style_cb, 2)
        hl.addWidget(age_cb, 2)
        hl.addWidget(cls_cb, 1)
        hl.addWidget(pat_ed, 2)
        hl.addWidget(rm)

        self.rows.append((row, style_cb, age_cb, cls_cb, pat_ed))
        self.rows_lyt.addWidget(row)

    def _remove_row(self, row_widget):
        if len(self.rows) <= 1:
            return   # keep at least one competition
        index = next(i for i, r in enumerate(self.rows) if r[0] is row_widget)
        self.removed.append((index, self.rows.pop(index)))
        self.rows_lyt.removeWidget(row_widget)
        row_widget.hide()
        self.undo_btn.setEnabled(True)

    def _undo_remove(self):
        index, row = self.removed.pop()
        self.rows.insert(index, row)
        self.rows_lyt.insertWidget(index, row[0])
        row[0].show()
        self.undo_btn.setEnabled(bool(self.removed))

    def _on_ok(self):
        for _, style_cb, age_cb, _cls_cb, pat_ed in self.rows:
            if not rounds_from_pattern(pat_ed.text()):
                ask.warn(
                    self, "Invalid rounds",
                    i18n.t("'%s' is not a valid round pattern for %s %s — "
                           "use heat counts like 6-3-2-1.")
                    % (pat_ed.text(), style_cb.currentText(), age_cb.currentText()))
                pat_ed.setFocus()
                return
        self.accept()

    def competitions(self) -> list[dict]:
        return [{
            "style": style_cb.currentText(),
            "age": age_cb.currentText(),
            "cls": cls_cb.currentText(),
            "pattern": pat_ed.text().strip(),
        } for _, style_cb, age_cb, cls_cb, pat_ed in self.rows]
