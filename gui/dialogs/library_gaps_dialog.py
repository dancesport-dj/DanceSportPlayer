"""Where the library is thin: the Library gaps dialog and its
number-sorting table item.

Split off gui.dialogs (the package's __init__).
"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from planner import i18n
from planner.music.gaps import GAP_MIN_POOL, GAP_MIN_PROVEN, gap_stats, shopping_list
from planner.terms import dance_name
from shared.widgets import app_icon

SORT_ROLE = Qt.ItemDataRole.UserRole + 1


class _NumberSortItem(QTableWidgetItem):
    """A cell that shows text ("100 %  (10/10)") but sorts by the number kept
    under `SORT_ROLE`, so 50 % comes before 100 %."""

    def __lt__(self, other):
        mine, theirs = self.data(SORT_ROLE), other.data(SORT_ROLE)
        if mine is None or theirs is None:
            return super().__lt__(other)
        return mine < theirs


class LibraryGapsDialog(QDialog):
    """📊 Library gaps: one stats row per dance × start class — pool size,
    tempo compliance, proven/fresh split and staleness — with red/orange marks
    on the thin spots. Opened from the Settings dialog's 🎵 Checks tab."""

    HDRS = ["Style", "Class", "Dance", "TPM", "Pool", "Tempo OK",
             "Proven", "Fresh", "Never played", "Stale"]
    C_BAD = QColor("#ffcdd2")   # red — the pool can't fill a competition
    C_WARN = QColor("#ffe0b2")  # orange — worth a look

    def __init__(self, lib, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📊 Library gaps")
        self.setWindowIcon(app_icon())
        self.resize(860, 560)
        self.lib = lib
        self.rows = gap_stats(lib)
        # (dance, class) the caller should open the 📚 library on — set when a
        # row is double-clicked / 📚 pressed, read after exec().
        self.jump_to: tuple[str, str] | None = None

        lay = QVBoxLayout(self)
        hint = QLabel(
            i18n.t("Red: the pool can't carry a competition (pool < %d or proven < %d — a 6-3-2-1 "
                   "needs 12 per dance).  Orange: < 80 %% of the takt-labelled tracks are tournament "
                   "tempo, or over half the pool is stale (no dateable playlist in ≥ 3 years; "
                   "'never played' always counts as stale).  Double-click a row to browse its "
                   "never-played tracks in 📚 the library.") % (GAP_MIN_POOL, GAP_MIN_PROVEN))
        hint.setWordWrap(True)
        lay.addWidget(hint)

        t = QTableWidget(len(self.rows), len(self.HDRS))
        t.setHorizontalHeaderLabels(self.HDRS)
        t.verticalHeader().setVisible(False)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        for i, r in enumerate(self.rows):
            tempo_pct = (100.0 * r["tempo_ok"] / r["tempo_known"]
                         if r["tempo_known"] else None)
            stale_pct = 100.0 * r["stale"] / r["pool"] if r["pool"] else 0.0
            cells = [
                (r["style"], None),
                (r["cls"], None),
                (f"{dance_name(r['dance'], r['dance'])} ({r['dance']})", None),
                (f"{r['lo']}–{r['hi']}", None),
                (r["pool"], self.C_BAD if r["pool"] < GAP_MIN_POOL else None),
                (f"{tempo_pct:.0f} %  ({r['tempo_ok']}/{r['tempo_known']})"
                 if tempo_pct is not None else "—",
                 self.C_WARN if tempo_pct is not None and tempo_pct < 80 else None),
                (r["proven"],
                 self.C_BAD if r["proven"] < GAP_MIN_PROVEN else None),
                (r["fresh"], None),
                (r["never"], None),
                (f"{stale_pct:.0f} %  ({r['stale']}/{r['pool']})",
                 self.C_WARN if stale_pct > 50 else None),
            ]
            # The percentage columns sort by their number, not their text;
            # "no tempo known" ranks below every real percentage.
            numbers = {5: -1.0 if tempo_pct is None else tempo_pct, 9: stale_pct}
            for c, (val, color) in enumerate(cells):
                it = _NumberSortItem() if c in numbers else QTableWidgetItem()
                if c in numbers:
                    it.setData(SORT_ROLE, numbers[c])
                if isinstance(val, int):
                    it.setData(Qt.ItemDataRole.EditRole, val)
                else:
                    it.setText(str(val))
                if color is not None:
                    it.setBackground(color)
                    it.setForeground(QColor("#000000"))
                if c == 0:
                    it.setData(Qt.ItemDataRole.UserRole, i)   # row-dict index
                t.setItem(i, c, it)
        t.setSortingEnabled(True)
        t.resizeColumnsToContents()
        t.cellDoubleClicked.connect(lambda row, _col: self._jump(row))
        lay.addWidget(t, stretch=1)
        self.table = t

        gaps = shopping_list(self.rows)
        btns = QHBoxLayout()
        summary = QLabel(i18n.t("⚠️ %d gap(s) found") % len(gaps) if gaps
                         else "✅ No gaps — every dance × class pool is healthy")
        btns.addWidget(summary)
        btns.addStretch(1)
        show_btn = QPushButton("📚  Show never-played tracks")
        show_btn.setToolTip(
            "Close this and filter the library pane to the selected\n"
            "row's dance + class, showing only tracks you have never played.")
        show_btn.clicked.connect(lambda: self._jump(self.table.currentRow()))
        btns.addWidget(show_btn)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        btns.addWidget(close)
        lay.addLayout(btns)

    def _jump(self, row: int):
        """Remember which dance × class to browse, and close — the caller opens
        the 📚 library pane on it (the dialog can't reach past ⚙ Settings)."""
        it = self.table.item(row, 0) if row >= 0 else None
        idx = it.data(Qt.ItemDataRole.UserRole) if it is not None else None
        if idx is None:
            return
        stats = self.rows[int(idx)]
        self.jump_to = (stats["dance"], stats["cls"])
        self.accept()
