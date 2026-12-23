"""🖥 The presenter theme editor: every colour of a presenter theme of your own,
picked by hand, and the font of the dance line.

Marcel, 2026-12-18: "for the other themes i would like to have an editor to
change colors by hand similiar to the normal theme colors above in settings".
So it is built like the look editor (gui/dialogs/look_editor.py): a swatch
per colour, the font, and a contrast check that warns rather than refuses.
It works on the theme's dict form (shared/appearance/presenter_themes.py)
and builds the theme from it through the check a stored entry goes through.

A theme with a picture has no ground to pick (the picture is the ground);
its lines are measured against the veiled picture at its least favourable.
"""
from functools import partial

from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QFontComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from planner import i18n
from shared.appearance import presenter_picture, presenter_themes, theme
from shared.appearance.presenter_theme import Theme, qcolor

# The colours in the order the screen reads: (field, caption, what it colours).
FIELDS = (
    ("bg", "Ground", "The whole screen."),
    ("hero", "Dance now", "The running dance, and the queue rows behind the next."),
    ("sub", "Titles", "Song titles, headers and the elapsed time."),
    ("up", "Next dance", "The dance that comes next: the accent."),
    ("left", "Time left", "The remaining time."),
    ("end", "Last seconds", "The time left blinks in this over the last seconds."),
    ("past", "Played", "The title the evening has already spent."),
    ("div", "Hairlines", "The lines between the queue rows, and the foot hint."),
    ("track", "Bar track", "The part of the progress bar still to come."),
    ("fill", "Bar fill", "The part of the progress bar already played."),
)
# These may be see-through: a hairline or a track that lets the ground show.
SEE_THROUGH = ("div", "track")

# What the editor warns about: (ink, floor, what). The dance and the time as
# text (WCAG AA), the rest as the large type and bars they are on a hall
# screen. "Played" is meant to be faint and is not checked.
CONTRAST_CHECKS = (
    ("hero", 4.5, "The dance"),
    ("left", 4.5, "Time left"),
    ("sub", 3.0, "Titles"),
    ("up", 3.0, "Next dance"),
    ("end", 3.0, "Last seconds"),
)


def ground_of(data: dict) -> str:
    """What the lines of a theme in its dict form read against, as #rrggbb."""
    if data["picture"]:
        return presenter_picture.veiled_ground(data["veil"])
    return data["colours"]["bg"]


def contrast_warnings(shown: Theme) -> list[str]:
    """One line per colour that reads too faintly on its ground."""
    ground = ground_of(presenter_themes.to_dict(shown))
    out = []
    for field, floor, what in CONTRAST_CHECKS:
        ratio = theme.contrast_ratio(getattr(shown, field), ground)
        if ratio < floor:
            out.append(i18n.t("%s: %.1f : 1, should be at least %.1f")
                       % (i18n.t(what), ratio, floor))
    return out


def css_of(colour: QColor) -> str:
    """A picked colour in the form a theme keeps: #rrggbb, or rgba() with the
    alpha as a fraction when it lets the ground show."""
    if colour.alpha() == 255:
        return colour.name()
    return f"rgba({colour.red()},{colour.green()},{colour.blue()},{colour.alphaF():.2f})"


def shown_on(colour: str, ground: str) -> QColor:
    """`colour` laid over `ground`: how a see-through colour looks on the screen."""
    top, under = qcolor(colour), qcolor(ground)
    alpha = top.alphaF()
    return QColor.fromRgbF(*(alpha * t + (1 - alpha) * u for t, u in (
        (top.redF(), under.redF()), (top.greenF(), under.greenF()),
        (top.blueF(), under.blueF()))))


def paint_swatch(button: QPushButton, colour: str, ground: str) -> None:
    """A button showing `colour` as it looks on `ground`, with its value
    readable on it. Past the theme hook: the swatch is the content."""
    face = shown_on(colour, ground)
    ink = "#ffffff" if face.lightnessF() < 0.55 else "#141414"
    theme.set_stylesheet_unthemed(
        button, f"background:{face.name()}; color:{ink}; border:1px solid #888;"
                f" border-radius:3px; padding:3px 10px; font-family:monospace;")
    button.setText(colour)


class PresenterThemeEditor(QDialog):
    """Edit one presenter theme of your own. `theme()` is the result once accepted."""

    def __init__(self, source: Theme, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🖥  Presenter theme")
        self.data = presenter_themes.to_dict(source)
        self.swatches: dict[str, QPushButton] = {}
        self.captions: dict[str, str] = {}
        lay = QVBoxLayout(self)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Name:"))
        self.name = QLineEdit(source.label)
        self.name.textChanged.connect(self._on_name)
        name_row.addWidget(self.name, stretch=1)
        lay.addLayout(name_row)

        grid = QGridLayout()
        grid.setColumnStretch(0, 1)
        for row, (field, caption, tip) in enumerate(FIELDS):
            label = QLabel(caption)
            label.setToolTip(tip)
            swatch = QPushButton()
            swatch.setToolTip(tip)
            swatch.setAccessibleName(i18n.t(caption))
            swatch.setMinimumWidth(190)
            swatch.clicked.connect(partial(self._pick, field))
            grid.addWidget(label, row, 0)
            grid.addWidget(swatch, row, 1)
            self.swatches[field] = swatch
            self.captions[field] = caption
            if field == "bg" and source.picture:
                # Hidden only: shown before the dialog is, a widget opens as a window.
                label.hide()
                swatch.hide()
        lay.addLayout(grid)

        font_row = QHBoxLayout()
        font_row.addWidget(QLabel("Font of the dance:"))
        self.font_combo = QFontComboBox()
        if self.data["font"]:
            self.font_combo.setCurrentFont(QFont(self.data["font"][0]))
        self.font_combo.currentFontChanged.connect(self._on_font)
        font_row.addWidget(self.font_combo, stretch=1)
        lay.addLayout(font_row)

        self.warnings = QLabel()
        self.warnings.setWordWrap(True)
        lay.addWidget(self.warnings)
        note = QLabel("Saved themes are kept on this computer. An open presenter "
                      "screen takes the change when ⚙ Settings is saved.")
        note.setWordWrap(True)
        lay.addWidget(note)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Save
                               | QDialogButtonBox.StandardButton.Cancel)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        self.save = box.button(QDialogButtonBox.StandardButton.Save)
        lay.addWidget(box)
        self._paint_swatches()
        self._refresh()

    # ── Changes ───────────────────────────────────────────────────────────────
    def _on_name(self, text: str) -> None:
        self.data["name"] = text.strip()
        self._refresh()

    def _on_font(self, chosen: QFont) -> None:
        family = chosen.family()
        rest = [f for f in self.data["font"] if f != family]
        self.data["font"] = [family] + rest[:2]
        self._refresh()

    def _pick(self, field: str) -> None:
        options = (QColorDialog.ColorDialogOption.ShowAlphaChannel
                   if field in SEE_THROUGH else QColorDialog.ColorDialogOption(0))
        # Not a patched static: the title is translated here.
        chosen = QColorDialog.getColor(qcolor(self.data["colours"][field]), self,
                                       i18n.t(self.captions[field]), options)
        if not chosen.isValid():
            return
        if field not in SEE_THROUGH:
            chosen.setAlpha(255)
        self.data["colours"][field] = css_of(chosen)
        # Every swatch: a new ground changes how the see-through ones look.
        self._paint_swatches()
        self._refresh()

    def _paint_swatches(self) -> None:
        ground = ground_of(self.data)
        for field, swatch in self.swatches.items():
            paint_swatch(swatch, self.data["colours"][field], ground)

    def _refresh(self) -> None:
        try:
            shown = presenter_themes.from_dict(self.data)
        except ValueError:
            # Only the name can be wrong here: every colour is picked from
            # what is valid. No name, nothing to save.
            self.save.setEnabled(False)
            return
        self.save.setEnabled(True)
        warnings = contrast_warnings(shown)
        self.warnings.setText(
            i18n.t("⚠ Hard to read:") + "\n" + "\n".join(warnings) if warnings
            else i18n.t("✓ Every line reads clearly against its ground."))

    def theme(self) -> Theme:
        return presenter_themes.from_dict(self.data)
