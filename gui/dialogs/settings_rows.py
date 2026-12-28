"""Rows the tabs of the Settings dialog build the same way."""
from PySide6.QtWidgets import QCheckBox, QLabel, QStyle, QVBoxLayout


def add_check_with_note(lyt: QVBoxLayout, check: QCheckBox, note: str) -> None:
    """`check` with a grey note under it that wraps, its text in line with the
    checkbox's text. A QCheckBox never wraps, so a long explanation in its
    own text made the whole tab scroll sideways (German, Russian)."""
    label = QLabel(note)
    label.setWordWrap(True)
    label.setStyleSheet("color:#666; font-size:11px;")
    style = check.style()
    label.setContentsMargins(
        style.pixelMetric(QStyle.PixelMetric.PM_IndicatorWidth)
        + style.pixelMetric(QStyle.PixelMetric.PM_CheckBoxLabelSpacing), 0, 0, 0)
    pair = QVBoxLayout()
    pair.setSpacing(2)
    pair.addWidget(check)
    pair.addWidget(label)
    lyt.addLayout(pair)
