"""🔀 How the party list is shuffled: all of it at random, or a refresh.

A refresh is for a second evening with the same list: the first titles are
proven, so most of the evening stays, but part of them makes room for titles
from further down, so the guests don't hear the same list again.
"""
from dataclasses import asdict, dataclass, replace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
)

from gui.select_all_box import select_all_box
from planner import i18n
from planner.playing.play_log import Evening
from shared.stores import save_settings

STATE_KEY = "party_shuffle_dialog"


@dataclass(frozen=True)
class PastEvening:
    """One evening of the 📜 play log as the dialog lists it, ticked when its
    guests are taken for this list's guests (see play_log.same_event)."""
    evening: Evening
    text: str
    ticked: bool


@dataclass(frozen=True)
class ShuffleChoice:
    """What the 🔀 dialog was answered with. `head`, `keep_percent` and
    `heard_in` only count for a refresh. `heard_in`, the evenings whose plays
    the guests know, is asked anew each time and never saved."""
    refresh: bool = False
    head: int = 100
    keep_percent: int = 30
    keep_order: bool = True
    heard_in: tuple[Evening, ...] = ()

    @property
    def fresh(self) -> int:
        """How many of the first `head` titles make room for one from below."""
        return self.head - round(self.head * self.keep_percent / 100)


class PartyShuffleDialog(QDialog):
    """🎲 random or ♻ refresh, with the refresh's start length, share kept and
    whether the order stays."""

    def __init__(self, parent, list_length: int, last: ShuffleChoice,
                 evenings: tuple[PastEvening, ...] = ()):
        super().__init__(parent)
        self.evenings = evenings
        self.setWindowTitle("🔀  Shuffle the party list")
        lyt = QVBoxLayout(self)
        self.random_btn = QRadioButton("🎲  Random — the whole list in a fresh order")
        self.refresh_btn = QRadioButton(
            "♻  Refresh — keep the proven start, bring in titles from below")
        lyt.addWidget(self.random_btn)
        lyt.addWidget(self.refresh_btn)
        lyt.addWidget(self._build_refresh_box(list_length))
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                              | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lyt.addWidget(bb)
        self._restore(last, list_length)
        self.refresh_btn.toggled.connect(self._sync)
        self.head_spin.valueChanged.connect(self._sync)
        self.keep_spin.valueChanged.connect(self._sync)
        self._sync()

    def _build_refresh_box(self, list_length):
        self.refresh_box = QGroupBox("Refresh")
        box = QVBoxLayout(self.refresh_box)
        row = QHBoxLayout()
        row.addWidget(QLabel("Proven start: the first"))
        self.head_spin = QSpinBox()
        self.head_spin.setRange(1, max(1, list_length))
        row.addWidget(self.head_spin)
        row.addWidget(QLabel("titles, of them keep"))
        self.keep_spin = QSpinBox()
        self.keep_spin.setRange(0, 100)
        self.keep_spin.setSingleStep(10)
        self.keep_spin.setSuffix(" %")
        row.addWidget(self.keep_spin)
        row.addStretch(1)
        box.addLayout(row)
        self.keep_order_chk = QCheckBox(
            "Keep the order — a title makes room for one of the same dance\n"
            "in its place (otherwise the start is shuffled again)")
        box.addWidget(self.keep_order_chk)
        self.summary_lbl = QLabel()
        box.addWidget(self.summary_lbl)
        box.addWidget(self._build_evening_list())
        return self.refresh_box

    def _build_evening_list(self):
        """The 📜 evenings whose plays count as known to these guests."""
        self.evening_list = QListWidget()
        self.evening_list.setMaximumHeight(140)
        for past in self.evenings:
            item = QListWidgetItem(past.text)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if past.ticked
                               else Qt.CheckState.Unchecked)
            self.evening_list.addItem(item)
        page = QGroupBox("Heard by these guests on (📜 play log)")
        lyt = QVBoxLayout(page)
        if self.evenings:
            lyt.addWidget(select_all_box(self.evening_list))
            lyt.addWidget(self.evening_list)
        else:
            lyt.addWidget(QLabel("No evening in the play log yet — every title counts as fresh."))
        return page

    def _restore(self, last, list_length):
        (self.refresh_btn if last.refresh else self.random_btn).setChecked(True)
        self.head_spin.setValue(min(last.head, list_length))
        self.keep_spin.setValue(last.keep_percent)
        self.keep_order_chk.setChecked(last.keep_order)

    def _sync(self, *_):
        self.refresh_box.setEnabled(self.refresh_btn.isChecked())
        choice = self.choice()
        self.summary_lbl.setText(
            i18n.t("→ %d of the first %d titles come from further down the list,\n"
                   "the never played first, then the longest unheard")
            % (choice.fresh, choice.head))

    def choice(self) -> ShuffleChoice:
        return ShuffleChoice(refresh=self.refresh_btn.isChecked(),
                             head=self.head_spin.value(),
                             keep_percent=self.keep_spin.value(),
                             keep_order=self.keep_order_chk.isChecked(),
                             heard_in=self._ticked_evenings())

    def _ticked_evenings(self) -> tuple[Evening, ...]:
        return tuple(past.evening for i, past in enumerate(self.evenings)
                     if self.evening_list.item(i).checkState() == Qt.CheckState.Checked)


def ask_party_shuffle(parent, list_length: int, memory: dict,
                      evenings: tuple[PastEvening, ...] = ()) -> ShuffleChoice | None:
    """The 🔀 dialog, opened on the last answer. None when cancelled. The
    answer goes into `memory`, the window's settings, and is saved — all but
    the ticked evenings, which `evenings` pre-ticks anew each time."""
    try:
        last = ShuffleChoice(**memory.get(STATE_KEY, {}))
    except TypeError:
        last = ShuffleChoice()
    dlg = PartyShuffleDialog(parent, list_length, last, evenings)
    try:
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return None
        choice = dlg.choice()
    finally:
        dlg.deleteLater()      # a child of the window: kept, every ask adds one
    kept = replace(choice, heard_in=())
    if not choice.refresh or choice.head == min(last.head, list_length):
        # Not asked for: a short list's limit is not the operator's length.
        kept = replace(kept, head=last.head)
    memory[STATE_KEY] = asdict(kept)
    del memory[STATE_KEY]["heard_in"]
    save_settings(memory)
    return choice
