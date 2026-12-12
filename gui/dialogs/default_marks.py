"""⚙ Settings: which widget shows which setting's default.

One record per widget whose setting has a fixed default, the value already
in the widget's own unit (seconds for a *_ms key, the combo's item data).
↺ Reset puts its records back, so the defaults are not spelled a second time,
and ChangedMarks shows orange what differs from them.
"""
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import shiboken6
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QAbstractButton,
    QComboBox,
    QDoubleSpinBox,
    QSpinBox,
    QTimeEdit,
    QWidget,
)

from planner import i18n
from shared.appearance import theme
from shared.appearance.icons import ACCENT


@dataclass(frozen=True)
class Default:
    widget: QWidget
    value: Any  # bool, number, combo item data or QTime, by widget
    # What the widget holds, when its item data does not say it: an editable
    # combo keeps its index under a typed text (🎛 Playsets' lengths).
    read: Callable[[], Any] | None = None


def shown_value(widget: QWidget) -> Any:
    """What the widget holds, in the unit its Default is written in."""
    if isinstance(widget, QAbstractButton):
        return widget.isChecked()
    if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
        return widget.value()
    if isinstance(widget, QComboBox):
        return widget.currentData()
    if isinstance(widget, QTimeEdit):
        return widget.time()
    raise TypeError(f"no default for a {type(widget).__name__}")


def at_default(default: Default) -> bool:
    shown = default.read() if default.read else shown_value(default.widget)
    if isinstance(default.widget, QDoubleSpinBox):
        # 300 ms read as 0.3 s and 0.3 typed in must count as the same.
        places = default.widget.decimals()
        return round(shown, places) == round(float(default.value), places)
    return shown == default.value


def put(default: Default) -> None:
    """Show the default in its widget."""
    widget = default.widget
    if isinstance(widget, QAbstractButton):
        widget.setChecked(bool(default.value))
    elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
        widget.setValue(default.value)
    elif isinstance(widget, QComboBox):
        widget.setCurrentIndex(max(0, widget.findData(default.value)))
    elif isinstance(widget, QTimeEdit):
        widget.setTime(default.value)


def default_text(default: Default) -> str:
    """The default as its widget would show it: On/Off, the combo's item,
    the spin's number with its unit."""
    widget = default.widget
    if isinstance(widget, QAbstractButton):
        return i18n.t("On") if default.value else i18n.t("Off")
    if isinstance(widget, QComboBox):
        return i18n.t(widget.itemText(max(0, widget.findData(default.value))))
    if isinstance(widget, QTimeEdit):
        return default.value.toString(widget.displayFormat())
    if not isinstance(widget, (QSpinBox, QDoubleSpinBox)):
        raise TypeError(f"no default for a {type(widget).__name__}")
    if widget.specialValueText() and default.value == widget.minimum():
        return i18n.t(widget.specialValueText())  # "Off", as the spin shows it
    return widget.prefix() + widget.textFromValue(default.value) + widget.suffix()


def changed_signal(widget: QWidget):
    if isinstance(widget, QAbstractButton):
        return widget.toggled
    if isinstance(widget, QComboBox):
        return widget.currentIndexChanged
    if isinstance(widget, QTimeEdit):
        return widget.timeChanged
    if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
        return widget.valueChanged
    raise TypeError(f"no default for a {type(widget).__name__}")


class ChangedMarks:
    """A setting off its default shows its text in the app's blue, and its tooltip
    names the default. The palette, not a stylesheet: one would switch a
    spin or a combo off the native look and fight 🔎 Find's flash."""

    # The app's blue (icons.ACCENT): orange read as red, the red of DANGER.
    CHANGED_INK = ACCENT   # 5.8:1 on white; theme.qcolor keeps dark looks AA
    # A check box draws its text in WindowText, a spin or an editable combo
    # in Text, a plain combo under Fusion in ButtonText.
    ROLES = (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
             QPalette.ColorRole.ButtonText)

    def __init__(self, defaults: list[Default]):
        self.defaults: list[Default] = []
        self.own_palettes: dict[int, QPalette] = {}
        self.watch(defaults)

    def watch(self, defaults: list[Default]) -> None:
        """Watch the widgets not watched yet. ↺ on 🎛 Playsets builds its
        tab anew: its old widgets are gone, its new ones join here."""
        self.defaults = [d for d in self.defaults if shiboken6.isValid(d.widget)]
        self.own_palettes = {id(d.widget): self.own_palettes[id(d.widget)]
                             for d in self.defaults}
        watched = {id(d.widget) for d in self.defaults}
        for default in defaults:
            if id(default.widget) in watched:
                continue
            self._name_the_default(default)
            self.own_palettes[id(default.widget)] = QPalette(default.widget.palette())
            changed_signal(default.widget).connect(
                lambda *_, default=default: self._mark(default))
            widget = default.widget
            if isinstance(widget, QComboBox) and widget.isEditable():
                widget.editTextChanged.connect(
                    lambda *_, default=default: self._mark(default))
            self._mark(default)
            self.defaults.append(default)

    @staticmethod
    def _name_the_default(default: Default) -> None:
        named = i18n.t("Default: %s") % default_text(default)
        tip = default.widget.toolTip()
        default.widget.setToolTip(f"{tip}\n\n{named}" if tip else named)

    def _mark(self, default: Default) -> None:
        palette = QPalette(self.own_palettes[id(default.widget)])
        if not at_default(default):
            ink = theme.qcolor(self.CHANGED_INK, "ink")
            for role in self.ROLES:
                palette.setColor(role, ink)
        default.widget.setPalette(palette)
