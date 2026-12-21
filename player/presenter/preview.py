"""🖥 A small picture of the presenter screen in a look, for ⚙ Settings →
🖥 Presenter: the real window, filled with a sample heat and drawn off screen.
"""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPixmap

from planner import i18n
from planner.terms import dance_name, hall_language
from player.presenter.presenter import PresenterWindow

# Drawn at a beamer's size, then scaled down: the fitting pass sizes the type
# to the window, so a small window would show different proportions.
DRAWN_AT = QSize(1280, 720)


def _dance(code: str) -> str:
    return dance_name(code, code)


def sample_state() -> tuple:
    """A heat as the screen shows it: dance, title, times, next and last."""
    title = i18n.translate("Title", hall_language())
    return (_dance("LW"), title, ("▶  01:12", "−  00:38", False, 0.65),
            [(_dance("TG"), title), (_dance("WW"), title), (_dance("SF"), title)],
            (_dance("QS"), title))


class PreviewWindow(PresenterWindow):
    """The presenter window, filled once and never put on a screen."""

    def fill(self):
        self._refresh()


def presenter_preview(key: str, picture: str, style: dict, size: QSize) -> QPixmap:
    """The presenter screen in palette `key` (with `picture` and the AI's
    `style` for it), scaled to fit `size`."""
    window = PreviewWindow(sample_state)
    window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    try:
        window.resize(DRAWN_AT)
        window.set_theme(key, picture, style)
        window.show()
        window.fill()
        shot = window.grab()
    finally:
        window.close()
        window.deleteLater()
    return shot.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                       Qt.TransformationMode.SmoothTransformation)
