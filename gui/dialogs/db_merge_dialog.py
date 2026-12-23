"""🔀 Merge another database: its stats and the parts to take, then one
question per value both databases hold differently, the way Windows asks
about a file that is already there."""

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from gui.common import fmt_track_secs
from planner import i18n
from planner.music.db_merge import PARTS, Conflict, DbStats
from shared.plain_text import plain_label

TITLE = "🔀 Merge database"

PART_LABELS = {
    "analysis": "⚗ Analysis (tempo, loudness, AI embeddings, lyrics …)",
    "pd_marks": "🐂 Paso Doble highlights set by hand",
    "kid_flags": "🧒 Kid flags set by hand",
    "tag_edits": "🏷 Tag edits",
    "play_log": "📜 Play log",
}

# What a conflict question calls the value, per part.
CONFLICT_LABELS = {
    "pd_marks": "Paso Doble highlights",
    "kid_flags": "kid flag",
    "tag_edits": "tag edits",
}

TAG_FIELDS = {
    "rating": "★ Rating", "classes_ok": "Classes", "is_instrumental": "Instrumental",
    "comment_tags": "Comment tags", "custom": "Custom", "title": "Title",
    "tag_artist": "Artist", "tag_album": "Album", "year": "Year", "genre": "Genre",
    "tag_comment": "Comment",
}


class MergeDbDialog(QDialog):
    """The other database's size and tables, and a tick per part it offers;
    OK needs at least one."""

    def __init__(self, parent, name: str, stats: DbStats):
        super().__init__(parent)
        self.setWindowTitle(i18n.t(TITLE))
        lay = QVBoxLayout(self)
        lay.addWidget(plain_label(i18n.t("%s — %s MB, %s tables") % (
            name, f"{stats.size / 1_000_000:,.1f}", len(stats.tables))))
        lay.addWidget(self._table(stats))
        lay.addWidget(QLabel(i18n.t("What should come into this database?")))
        self.ticks: dict[str, QCheckBox] = {}
        for part in PARTS:
            rows = stats.parts.get(part, 0)
            count = (i18n.t("(%s titles, %s rows)") % (f"{stats.analysis_titles:,}", f"{rows:,}")
                     if part == "analysis" else i18n.t("(%s rows)") % f"{rows:,}")
            chk = QCheckBox(f"{i18n.t(PART_LABELS[part])}  {count}")
            chk.setChecked(rows > 0)
            chk.setEnabled(rows > 0)
            chk.toggled.connect(self._sync)
            lay.addWidget(chk)
            self.ticks[part] = chk
        self.box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                    | QDialogButtonBox.StandardButton.Cancel)
        self.box.accepted.connect(self.accept)
        self.box.rejected.connect(self.reject)
        lay.addWidget(self.box)
        self._sync()

    @staticmethod
    def _table(stats: DbStats) -> QTableWidget:
        table = QTableWidget(len(stats.tables), 3)
        table.setHorizontalHeaderLabels([i18n.t("Table"), i18n.t("Columns"), i18n.t("Rows")])
        table.verticalHeader().hide()
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        for r, t in enumerate(stats.tables):
            rows = "?" if t.rows is None else f"{t.rows:,}"
            for c, text in enumerate((t.name, str(t.columns), rows)):
                table.setItem(r, c, QTableWidgetItem(text))
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        return table

    def _sync(self, _on=False):
        self.box.button(QDialogButtonBox.StandardButton.Ok).setEnabled(bool(self.chosen()))

    def chosen(self) -> set[str]:
        return {p for p, chk in self.ticks.items() if chk.isChecked()}


def ask_merge_parts(parent, name: str, stats: DbStats) -> set[str] | None:
    """The parts ticked, or None when the dialog is cancelled."""
    dlg = MergeDbDialog(parent, name, stats)
    answer = dlg.exec()
    dlg.deleteLater()   # else one hidden dialog per question stays on the parent
    if answer != QDialog.DialogCode.Accepted:
        return None
    return dlg.chosen()


class ConflictDialog(QDialog):
    """One value both databases hold differently: take the other one, keep
    this PC's, or stop the merge. The tick answers the rest of the same kind
    alike."""

    def __init__(self, parent, conflict: Conflict, same_kind_left: int):
        super().__init__(parent)
        self.setWindowTitle(i18n.t(TITLE))
        self.take = False
        lay = QVBoxLayout(self)
        lay.addWidget(plain_label(
            i18n.t("Both databases hold different %s for “%s”.")
            % (i18n.t(CONFLICT_LABELS[conflict.part]), conflict.name)))
        lay.addWidget(plain_label(i18n.t("This PC: %s") % shown(conflict.part, conflict.mine)))
        lay.addWidget(plain_label(i18n.t("The other database: %s")
                             % shown(conflict.part, conflict.theirs)))
        self.for_all = QCheckBox(i18n.t("Do this for the next %d of the same kind")
                                 % same_kind_left)
        self.for_all.setVisible(same_kind_left > 0)
        lay.addWidget(self.for_all)
        self.take_btn = QPushButton(i18n.t("Take the other database's"))
        self.keep_btn = QPushButton(i18n.t("Keep this PC's"))
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        box.addButton(self.take_btn, QDialogButtonBox.ButtonRole.AcceptRole)
        box.addButton(self.keep_btn, QDialogButtonBox.ButtonRole.AcceptRole)
        self.take_btn.clicked.connect(lambda: self._answer(True))
        self.keep_btn.clicked.connect(lambda: self._answer(False))
        box.rejected.connect(self.reject)
        lay.addWidget(box)

    def _answer(self, take: bool):
        self.take = take
        self.accept()


def shown(part: str, value) -> str:
    """A conflict's value in the operator's words."""
    if part == "pd_marks":
        return " · ".join("–" if t is None else fmt_track_secs(t) for t in value)
    if part == "kid_flags":
        return i18n.t("🚫 Not for kids") if value else i18n.t("✅ Fine for kids")
    return ", ".join(f"{i18n.t(TAG_FIELDS.get(c, c))}: {v}" for c, v in value.items())


def ask_conflicts(parent, conflicts: list[Conflict]) -> set[tuple[str, str]] | None:
    """The keys of the conflicts that take the other database's value, or
    None when the operator stopped the merge."""
    replace, settled = set(), {}
    for i, c in enumerate(conflicts):
        if c.part not in settled:
            left = sum(1 for later in conflicts[i + 1:] if later.part == c.part)
            dlg = ConflictDialog(parent, c, left)
            answer = dlg.exec()
            dlg.deleteLater()
            if answer != QDialog.DialogCode.Accepted:
                return None
            if dlg.for_all.isChecked():
                settled[c.part] = dlg.take
            take = dlg.take
        else:
            take = settled[c.part]
        if take:
            replace.add(c.key)
    return replace
