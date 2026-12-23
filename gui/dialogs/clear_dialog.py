"""🧹 What the Clear button empties: every list that has titles, ticked.

A checklist like the 🧳 USB export's: one tick per kind of list, and under a
kind with more than one list a tick per list. Marcel, 2026-12-02: "rename to
clear, than choose in dialog all lists where are items, default all selected
for clearing similar to our export checklists".
"""

from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QLabel, QVBoxLayout

from planner import i18n

KINDS = ("decks", "day", "wishes", "party")


def _kind_label(kind: str, count: int) -> str:
    return {
        "decks": i18n.t("🎚  Playlists (%d)"),
        "day": i18n.t("📅  Tournament day (%d)"),
        "wishes": i18n.t("⭐  Wishlists (%d)"),
        "party": i18n.t("🤸  Party / competition list (%d titles)"),
    }[kind] % count


class ClearDialog(QDialog):
    """`names` maps a kind ("decks", "day", "wishes", "party") to the names of
    its lists with titles; a kind with none gets no tick. For the party list,
    the count in its label is `party_titles`, its titles."""

    def __init__(self, parent, names: dict[str, list[str]], party_titles: int = 0):
        super().__init__(parent)
        self.setWindowTitle(i18n.t("Clear"))
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(i18n.t("Which lists should be emptied? This can't be undone.")))
        self.kind_ticks: dict[str, QCheckBox] = {}
        self.list_ticks: dict[str, list[QCheckBox]] = {}
        for kind in KINDS:
            lists = names.get(kind) or []
            if lists:
                count = party_titles if kind == "party" else len(lists)
                self._add_kind(lay, kind, _kind_label(kind, count), lists)
        self.box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                    | QDialogButtonBox.StandardButton.Cancel)
        self.box.accepted.connect(self.accept)
        self.box.rejected.connect(self.reject)
        lay.addWidget(self.box)
        self._sync_ok()

    def _add_kind(self, lay, kind: str, label: str, lists: list[str]):
        owner = QCheckBox(label)
        owner.setChecked(True)
        owner.toggled.connect(self._sync_ok)
        lay.addWidget(owner)
        self.kind_ticks[kind] = owner
        self.list_ticks[kind] = []
        if len(lists) < 2:
            return
        for name in lists:
            tick = QCheckBox(name.replace("&", "&&"))   # not a mnemonic
            tick.setChecked(True)
            tick.setStyleSheet("margin-left:24px;")
            tick.toggled.connect(self._sync_ok)
            owner.toggled.connect(tick.setEnabled)
            lay.addWidget(tick)
            self.list_ticks[kind].append(tick)

    def _sync_ok(self, *_):
        """Nothing ticked, nothing to confirm."""
        self.box.button(QDialogButtonBox.StandardButton.Ok).setEnabled(
            any(self.choice().values()))

    def choice(self) -> dict[str, list[int]]:
        """Per kind, the positions of the ticked lists among its names."""
        picks = {}
        for kind, owner in self.kind_ticks.items():
            ticks = self.list_ticks[kind]
            if not owner.isChecked():
                picks[kind] = []
            elif ticks:
                picks[kind] = [i for i, t in enumerate(ticks) if t.isChecked()]
            else:
                picks[kind] = [0]
        return picks


def ask_clear(parent, names: dict[str, list[str]], party_titles: int = 0):
    """The ticked positions per kind, or None when cancelled."""
    dlg = ClearDialog(parent, names, party_titles)
    try:
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return None
        return dlg.choice()
    finally:
        dlg.deleteLater()      # a child of the window: kept, every ask adds one
