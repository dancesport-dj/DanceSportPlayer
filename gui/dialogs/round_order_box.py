"""The party's round order: presets plus a row of rounds to drag around.

Its own block under the social-dance ticks: which rounds follow each other
and how many titles each holds. A hidden line like "S3 M1 L3 M1" is the
truth, saved with the dialog; the preset fills it, the blocks show it and
write it back, and it selects the preset it matches, or Custom.
"""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gui.dialogs.round_blocks import RoundBlocksRow
from planner import i18n
from planner.generate.round_pattern import (
    PATTERN_TOKEN,
    ROUND_PATTERN_DEFAULT,
    ROUND_PATTERN_PRESETS,
    SOCIAL_TITLES_MIXED,
    RoundPatternError,
    parse_round_pattern,
)

GREYED_WHEN_DISABLED = ("QPushButton:disabled { background: palette(midlight);"
                        " color: palette(mid); border-color: palette(midlight); }")
SECTION_WORDS = {"S": "Standard %s", "L": "Latin %s", "M": "Social %s"}


def _titles_text(titles: str) -> str:
    return "1–2" if titles == SOCIAL_TITLES_MIXED else titles


COUNT_WORDS = {"S": "%s Standard", "L": "%s Latin", "M": "%s social"}


def _count_words(section: str, titles: str) -> str:
    # One social title has its own key: German says "1 Modetanz", "2 Modetänze".
    if section == "M" and titles == "1":
        return i18n.t("1 social")
    return i18n.t(COUNT_WORDS[section]) % _titles_text(titles)


def preset_label(pattern: str) -> str:
    """"L5 S5 M2" → "5 Latin, 5 Standard, 2 social": the order in words."""
    return ", ".join(_count_words(b.section, b.titles)
                     for b in parse_round_pattern(pattern))


def spelled_out(pattern: str, socials: bool) -> str:
    """The order in words, the social rounds left out while they are off."""
    blocks = [b for b in parse_round_pattern(pattern)
              if socials or b.section != "M"]
    words = [i18n.t(SECTION_WORDS[b.section]) % _titles_text(b.titles)
             for b in blocks]
    return " → ".join(words) + " → " + i18n.t("again from the start")


def rounds_in(text: str) -> list[tuple[str, str]]:
    """(section, titles) of each block-shaped word of a pattern line, also
    of one that breaks a rule: the blocks show what the line says."""
    rounds = []
    for word in text.split():
        m = PATTERN_TOKEN.fullmatch(word)
        if m:
            titles = m.group(2) + ("-" + m.group(3) if m.group(3) else "")
            rounds.append((m.group(1).upper(), titles))
    return rounds


def own_presets(saved) -> list[str]:
    """The user's saved presets that still read, once each, written the way
    the line writes them, and none that is a ready-made one."""
    own = []
    for pattern in saved if isinstance(saved, (list, tuple)) else ():
        try:
            blocks = parse_round_pattern(pattern) if isinstance(pattern, str) else None
        except RoundPatternError:
            continue
        canonical = blocks and " ".join(b.section + b.titles for b in blocks)
        if canonical and canonical not in own and canonical not in ROUND_PATTERN_PRESETS:
            own.append(canonical)
    return own


def migrated_pattern(fields: dict) -> str | None:
    """The round order the three old switches of a saved dialog stand for,
    or None when there is nothing to migrate."""
    old = ("party_social_between", "party_social_titles", "party_latfirst")
    if "party_round_pattern" in fields or not any(k in fields for k in old):
        return None
    titles = fields.get("party_social_titles")
    titles = titles if titles in ("1", "2", SOCIAL_TITLES_MIXED) else SOCIAL_TITLES_MIXED
    first, second = ("L", "S") if fields.get("party_latfirst") is True else ("S", "L")
    if fields.get("party_social_between") is True:
        return f"{first}3 M{titles} {second}3 M{titles}"
    return f"{first}3 {second}3 M{titles}"


class RoundOrderBox(QWidget):
    """Preset combo with Save and Delete, the rounds as blocks, the order
    spelled out (or the error in red). `pattern` is the last readable line.

    `saved` are the user's own presets; `on_saved(list)` gets them after a
    Save or Delete, so they outlast a cancelled dialog."""

    changed = Signal()

    def __init__(self, socials_on, saved=(), on_saved=None, parent=None):
        super().__init__(parent)
        self.socials_on = socials_on
        self.on_saved = on_saved or (lambda _saved: None)
        self.pattern = ROUND_PATTERN_DEFAULT
        self.saved = own_presets(saved)
        lyt = QVBoxLayout(self)
        lyt.setContentsMargins(0, 6, 0, 6)
        lyt.setSpacing(2)
        row = QHBoxLayout()
        row.addWidget(QLabel("Round order:"))
        self.presets = QComboBox()
        self.presets.setToolTip(
            "A ready-made order; it sets the rounds below.")
        self._fill_presets()
        row.addWidget(self.presets)
        self.save = QPushButton("Save as preset")
        self.save.setToolTip("Keep the rounds below in the list.")
        row.addWidget(self.save)
        self.delete = QPushButton("Delete preset")
        self.delete.setToolTip("Take your own preset out of the list.")
        row.addWidget(self.delete)
        # The look only dims a disabled button's text, too little to tell
        # Save and Delete apart; as in the Outputs settings, plainly greyed.
        for button in (self.save, self.delete):
            button.setStyleSheet(GREYED_WHEN_DISABLED)
        row.addStretch(1)
        lyt.addLayout(row)
        self.line = QLineEdit(ROUND_PATTERN_DEFAULT)
        self.line.setObjectName("party_round_pattern")
        self.line.hide()
        lyt.addWidget(self.line)
        lyt.addWidget(QLabel("The rounds, repeated to the end of the list "
                             "(drag a round to move it):"))
        self.rounds = RoundBlocksRow()
        lyt.addWidget(self.rounds)
        self.preview = QLabel()
        self.preview.setWordWrap(True)
        lyt.addWidget(self.preview)
        self.presets.currentIndexChanged.connect(self._on_preset)
        self.line.textChanged.connect(self._on_text)
        self.rounds.changed.connect(self._on_rounds)
        self.save.clicked.connect(self._save_preset)
        self.delete.clicked.connect(self._delete_preset)
        self._on_text(self.line.text())

    def error(self) -> str | None:
        """The translated reason the line is unreadable, or None."""
        try:
            parse_round_pattern(self.line.text())
        except RoundPatternError as err:
            return i18n.t(err.template) % err.values
        return None

    def refresh(self) -> None:
        """Spell the order out again, e.g. after the social rounds were
        switched on or off."""
        message = self.error()
        if message is None:
            self.preview.setStyleSheet("")
            self.preview.setText(spelled_out(self.pattern, self.socials_on()))
        else:
            self.preview.setStyleSheet("color: #c0392b;")
            self.preview.setText(message)

    def _on_preset(self, index: int) -> None:
        pattern = self.presets.itemData(index)
        if pattern:
            self.line.setText(pattern)

    def _on_rounds(self) -> None:
        self.line.blockSignals(True)
        self.line.setText(self.rounds.text())
        self.line.blockSignals(False)
        self._on_line(self.line.text())

    def _on_text(self, text: str) -> None:
        self.rounds.set_blocks(rounds_in(text))
        self._on_line(text)

    def _on_line(self, text: str) -> None:
        canonical = " ".join(text.split()).upper()
        self._select_preset(canonical)
        readable = self.error() is None
        if readable:
            self.pattern = canonical
            self.changed.emit()
        custom = self.presets.currentData() == ""
        self.save.setEnabled(readable and custom)
        self.delete.setEnabled(self.presets.currentData() in self.saved)
        self.refresh()

    def _select_preset(self, canonical: str) -> None:
        index = self.presets.findData(canonical)
        self.presets.blockSignals(True)
        self.presets.setCurrentIndex(index if index >= 0 else self.presets.count() - 1)
        self.presets.blockSignals(False)

    def _fill_presets(self) -> None:
        self.presets.blockSignals(True)
        self.presets.clear()
        for pattern in (*ROUND_PATTERN_PRESETS, *self.saved):
            self.presets.addItem(preset_label(pattern), pattern)
        self.presets.addItem("Custom", "")
        self.presets.blockSignals(False)

    def _save_preset(self) -> None:
        self.saved.append(self.pattern)
        self._presets_changed()

    def _delete_preset(self) -> None:
        self.saved.remove(self.presets.currentData())
        self._presets_changed()

    def _presets_changed(self) -> None:
        self._fill_presets()
        self._on_line(self.line.text())
        self.on_saved(list(self.saved))
