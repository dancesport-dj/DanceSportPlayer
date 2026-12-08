"""The toolbar's Check and Help menus, the shortcut sheet and About.

Extracted from dancesport_gui.py as a MainWindow mixin."""

from typing import TYPE_CHECKING

from PySide6.QtWidgets import QApplication, QMenu

from gui.dialogs import (  # auto-resolved
    app_mode_of,
    app_title,
)
from gui.dialogs.about import manual_pdf, open_manual, show_about
from gui.dialogs.log_export import export_log
from gui.dialogs.shortcuts import show_shortcuts

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


def _without_gutter(menu: QMenu) -> QMenu:
    """Entries start at the left edge: Fusion keeps a check/icon column even
    when no entry has either. A look's own stylesheet already lays its menus
    out, so it is left alone."""
    app = QApplication.instance()
    if isinstance(app, QApplication) and not app.styleSheet():
        menu.setStyleSheet(
            "QMenu::item { padding: 4px 24px 4px 8px; }"
            "QMenu::item:selected { background: palette(highlight);"
            " color: palette(highlighted-text); }")
    return menu


class MenusMixin(MainWindowHost):
    """The toolbar's Check and Help menus, the shortcut sheet and About."""

    def _show_shortcuts(self):
        """F1 / ❔: the cheat sheet — see `gui.dialogs.shortcuts`."""
        show_shortcuts(self)

    def _check_menu(self) -> QMenu:
        """🚦 Check: Ready? and, for the planning side, the tools it sums up."""
        menu = _without_gutter(QMenu(self))
        menu.setToolTipsVisible(True)
        menu.addAction("🚦  Ready?", self._check_readiness).setToolTip(
            "Pre-flight before the event, one traffic light per check — over every\n"
            "deck that holds titles and the Practice list, each with its fix.\n"
            "A heading in the report opens its full tool.")
        if app_mode_of(self._settings) in ("planner", "both"):
            menu.addSeparator()
            menu.addAction("🔁  Check duplicates", self._check_duplicates).setToolTip(
                "Scan the visible playlist deck(s) for songs that appear more than once,\n"
                "then resolve each: keep the ones you want and replace the rest with a\n"
                "similar track (chosen from the Similar-Tracks picker).")
            menu.addAction("🎵  Check music", self._check_music).setToolTip(
                "Check every deck track for tournament problems:\n"
                "• Tempo: filename label (T51 = takt/bars per minute, via the dance's\n"
                "  meter) vs the tempo librosa measured — catches mislabeled files.\n"
                "• TSO range: is the tempo inside the official per-dance takt range.\n"
                "• Length: warns when a song is shorter than the 1:30–1:45 play time\n"
                "  or longer than 4:00.\n"
                "• Round structure: uneven dance counts in a round and final/semifinal\n"
                "  heat-count deviations.\n"
                "Suspects can be listened to, removed or replaced from the report.\n"
                "Tempo/range checks need 🔬 Audio Analysis for the measured tempo.")
            menu.addAction("🧭  Fix paths", self._fix_deck_paths).setToolTip(
                "Relocate broken track references in the visible deck(s) to matching\n"
                "real files in the library — fixes moved folders / changed drive\n"
                "letters after an import. Anything still unresolved is reported.")
        return menu

    def _show_check_menu(self):
        btn = self.check_btn
        menu = self._check_menu()
        menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))
        menu.deleteLater()      # built per click: kept, the window collects them

    def _help_menu(self) -> QMenu:
        menu = _without_gutter(QMenu(self))
        menu.addAction("⌨  Keyboard shortcuts  (F1)", self._show_shortcuts)
        pdf = manual_pdf()
        if pdf:
            menu.addAction("📖  Manual", lambda: open_manual(pdf))
        menu.addAction("📜  Played titles…", self._show_play_log)
        menu.addAction("⛶  Exit Fullscreen  (F11)" if self.isFullScreen()
                       else "⛶  Fullscreen  (F11)",
                       lambda: self.set_fullscreen(not self.isFullScreen()))
        menu.addAction("📝  Export log…", lambda: export_log(self))
        menu.addAction("⚙  Settings…  (F12 / Ctrl+Alt+S)", lambda: self._open_settings())
        menu.addAction("ℹ  About…", self._show_about)
        return menu

    def _show_help_menu(self):
        """❔: the shortcuts (F1 opens them directly), ⚙ Settings (F12),
        📖 the manual and ℹ About."""
        btn = self.help_btn
        menu = self._help_menu()
        menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))
        menu.deleteLater()

    def _show_about(self):
        """ℹ About — see `gui.dialogs.about`."""
        show_about(self, app_title(app_mode_of(self._settings)))
