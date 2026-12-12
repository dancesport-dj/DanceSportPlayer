"""The questions a machine's first start asks: which app mode (planning
desk or tournament player), where the music library is, whether to send
error reports and whether to look for updates.

Split off gui.dialogs (the package's __init__).
"""
import logging
import os

from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QRadioButton,
    QVBoxLayout,
)

import planner.config
from gui import screen_mode
from gui.dialogs import (
    APP_MODE_CHOICES,
    APP_MODES,
    ASK_LIBRARY_DIR,
    DEFAULT_APP_MODE,
    PLAYER_FIRST_START,
    default_library_dir,
    load_settings,
)
from gui.dialogs.ffmpeg_dialog import warn_if_ffmpeg_missing
from planner import i18n
from shared import ask, error_reports, update_check
from shared.stores import save_settings
from shared.widgets import hsep

log = logging.getLogger("dancesport.gui")


class AppModeDialog(QDialog):
    """First start: is this machine the planning desk, the tournament player,
    or both? The answer only hides UI — nothing is uninstalled by it, and
    ⚙ Settings changes it again at any time."""

    def __init__(self, mode: str = DEFAULT_APP_MODE, parent=None,
                 free_height: int | None = None):
        super().__init__(parent)
        self.setWindowTitle("Welcome to DanceSport Planner & Player")
        self.setMinimumWidth(480)
        lyt = QVBoxLayout(self)
        lyt.setSpacing(8)

        head = QLabel("<b>What do you want to use this app for?</b>")
        lyt.addWidget(head)
        # Plain text, so the & must NOT be escaped — a QLabel only reads markup
        # when the string actually contains a tag, and this one does not.
        note = QLabel("You can change this later under ⚙ Settings → "
                      "⚙ General.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#666; font-size:11px;")
        lyt.addWidget(note)
        lyt.addWidget(hsep())

        self.group = QButtonGroup(self)
        self.radios = {}
        for key, caption, blurb in APP_MODE_CHOICES:
            rb = QRadioButton(caption)
            rb.setChecked(key == mode)
            self.group.addButton(rb)
            self.radios[key] = rb
            lyt.addWidget(rb)
            desc = QLabel(blurb)
            desc.setWordWrap(True)
            desc.setStyleSheet("color:#666; font-size:11px; margin-left:22px;")
            lyt.addWidget(desc)

        lyt.addWidget(hsep())
        self._add_screen_row(lyt, free_height)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        bb.accepted.connect(self.accept)
        lyt.addWidget(bb)

    def _add_screen_row(self, lyt, free_height):
        """📐 Screen, preset to Auto. A small laptop learns about Compact here
        instead of finding it in ⚙ Look later; Auto stays the preset, so a
        laptop docked to a big monitor later still gets the normal layout."""
        if free_height is None:
            screen = QApplication.primaryScreen()
            free_height = screen.availableGeometry().height() if screen else 1080
        row = QHBoxLayout()
        row.addWidget(QLabel("📐  Screen:"))
        self.screen_combo = QComboBox()
        for key, label in screen_mode.SCREEN_MODE_CHOICES:
            self.screen_combo.addItem(label, key)
        # Separate literal captions, so each one reaches the catalogue.
        if screen_mode.is_compact({}, free_height):
            self.screen_combo.setItemText(0, i18n.t("Auto (Compact on this screen)"))
        else:
            self.screen_combo.setItemText(0, i18n.t("Auto (Normal on this screen)"))
        row.addWidget(self.screen_combo)
        row.addStretch(1)
        lyt.addLayout(row)
        desc = QLabel("Compact fits more rows on a 12-13″ laptop. "
                      "⚙ Settings → 🎨 Look changes it later.")
        desc.setWordWrap(True)
        desc.setStyleSheet("color:#666; font-size:11px;")
        lyt.addWidget(desc)

    def mode(self) -> str:
        for key, rb in self.radios.items():
            if rb.isChecked():
                return key
        return DEFAULT_APP_MODE

    def screen_mode(self) -> str:
        return self.screen_combo.currentData()


def ensure_app_mode() -> str:
    """Read the app mode, asking once on the very first start.

    Called from run_gui() before the main window exists — deliberately not from
    MainWindow.__init__, where a modal dialog would block the headless tests
    that construct the window against an empty settings folder."""
    settings = load_settings()
    # A player-only build has nothing to choose between — the question would
    # have one answer. The first start still gets the venue layout and the
    # ffmpeg check, exactly as if the mode had been picked here.
    if planner.config.player_build():
        if settings.get("app_mode") == "player":
            return "player"
        settings["app_mode"] = "player"
        settings[PLAYER_FIRST_START] = True
        settings[ASK_LIBRARY_DIR] = True
        save_settings(settings)
        log.info("🎚️ Player-only build — app mode fixed: player")
        warn_if_ffmpeg_missing()
        return "player"
    if settings.get("app_mode") in APP_MODES:
        return settings["app_mode"]
    dlg = AppModeDialog()
    dlg.exec()
    mode = dlg.mode()
    settings["app_mode"] = mode
    settings["screen_mode"] = dlg.screen_mode()
    if mode == "player":
        # A player-only install opens on the venue layout instead of an empty
        # tournament grid. Flagged rather than written out here: the deck view,
        # the 🎉 party set and the panes need the live widgets, so MainWindow
        # applies them once and consumes the flag.
        settings[PLAYER_FIRST_START] = True
    settings[ASK_LIBRARY_DIR] = True
    save_settings(settings)
    log.info("🎚️ App mode chosen on first start\n"
             "mode: %s", mode)
    # Straight after the welcome question: the machine is being set up right
    # now, which is the one moment a missing ffmpeg is cheap to fix.
    warn_if_ffmpeg_missing()
    return mode


class LibraryDirQuestion(QMessageBox):
    """📂 The first start's question where the music is, with the guessed
    folder preselected: closing the box keeps it."""

    def __init__(self, guess: str, parent=None):
        super().__init__(parent)
        self.guess = guess
        self.setWindowTitle("Music folder")
        self.setIcon(QMessageBox.Icon.Question)
        self.setText("Where is your dance music?")
        self.setInformativeText(i18n.t(
            "Every start reads the MP3 files in this folder and in all\n"
            "folders below it. The first start reads each file once,\n"
            "which takes long on a whole drive or an external disk,\n"
            "so pick the folder that holds your dance music.\n\n"
            "Found: %s\n\n"
            "You can change it at any time under ⚙ Settings → 📚 Library.") % guess)
        self.keep_btn = self.addButton("Use this folder",
                                       QMessageBox.ButtonRole.AcceptRole)
        self.pick_btn = self.addButton("Choose another folder…",
                                       QMessageBox.ButtonRole.ActionRole)
        self.setDefaultButton(self.keep_btn)
        self.setEscapeButton(self.keep_btn)

    def ask(self) -> str:
        self.exec()
        if self.clickedButton() is self.pick_btn:
            folder = ask.pick_folder(self, "Music folder", self.guess)
            if folder:
                return os.path.normpath(folder)
        return self.guess


def ensure_library_dir() -> str:
    """The favorites library folder, asked once on the very first start.

    Otherwise it is guessed, and a guess can land on a whole external drive: a
    tester's first start sat at 17,500 of 34,000 files before the window
    opened. Only the start ensure_app_mode() armed asks; an install that
    already has a folder keeps it. Called from run_gui() right after
    ensure_app_mode()."""
    settings = load_settings()
    guess = settings.get("library_dir") or str(default_library_dir())
    if not settings.pop(ASK_LIBRARY_DIR, False):
        return guess
    folder = LibraryDirQuestion(guess).ask()
    settings["library_dir"] = folder
    save_settings(settings)
    log.info("📂 Music folder chosen on first start\n"
             "folder: %s", folder)
    return folder


# The 🔔 update check's opt-in: a question of its own, not tied to the error
# reports one — each is the user's call.
UPDATE_CHECK_TIP = (
    "Once per start, the app asks GitHub (api.github.com) for the latest\n"
    "release. The request carries nothing about you or your music; GitHub\n"
    "sees the IP address it comes from. A newer version is announced once,\n"
    "with a link to its download page. Nothing is downloaded or installed unless you ask.\n\n"
    "You can change this at any time under ⚙ Settings → ⚙ General.")


class ErrorReportsQuestion(QMessageBox):
    """🐞 The one-time question whether error reports may go out. Not sending
    is the default, and what Esc or closing the box answers."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Error reports")
        self.setIcon(QMessageBox.Icon.Question)
        self.setText("Send error reports to the developer?")
        self.setInformativeText(
            "When the app hits an error, it can send the technical details\n"
            "to the developer's GlitchTip project (app.glitchtip.com),\n"
            "so the error gets fixed. GlitchTip also sees the IP address\n"
            "a report comes from.\n\n"
            "Responsible: marcelkb, the developer. Questions about your data\n"
            "or deleting reports: github.com/dancesport-dj/DanceSportPlayer/issues\n\n"
            "Sent: the error and where in the program it happened, the last\n"
            "log lines before it (they can name the title that was playing),\n"
            "the operating system and the app version.\n\n"
            "Not sent: your music, your playlists, your computer's name.\n"
            "Your user folder is cut out of every path.\n\n"
            "You can change this at any time under ⚙ Settings → "
            "⚙ General.")
        self.send_btn = self.addButton("Send reports",
                                       QMessageBox.ButtonRole.YesRole)
        self.keep_btn = self.addButton("Don't send",
                                       QMessageBox.ButtonRole.NoRole)
        self.setDefaultButton(self.keep_btn)
        self.setEscapeButton(self.keep_btn)

    def ask(self) -> bool:
        self.exec()
        return self.clickedButton() is self.send_btn


def ensure_error_reports_choice() -> bool:
    """Whether error reports are on, asking once on the first start that can
    send them. The answer is kept either way, so it is never asked again;
    ⚙ Settings changes it from then on. Called from run_gui() after
    ensure_app_mode(), for the same reason that one is."""
    if not error_reports.available():
        return False
    settings = load_settings()
    if "error_reports" in settings:
        return bool(settings["error_reports"])
    on = ErrorReportsQuestion().ask()
    settings["error_reports"] = on
    save_settings(settings)
    log.info("🐞 Error reports chosen on first start\n"
             "on: %s", on)
    return on


class UpdateCheckQuestion(QMessageBox):
    """🔔 The one-time question whether to check for new versions, asked on
    its own after the error reports one. Not checking is the default, and what
    Esc or closing the box answers."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("New versions")
        self.setIcon(QMessageBox.Icon.Question)
        self.setText("Tell you when a new version is out?")
        self.setInformativeText(UPDATE_CHECK_TIP)
        self.check_btn = self.addButton("Check for new versions",
                                        QMessageBox.ButtonRole.YesRole)
        self.keep_btn = self.addButton("Don't check",
                                       QMessageBox.ButtonRole.NoRole)
        self.setDefaultButton(self.keep_btn)
        self.setEscapeButton(self.keep_btn)

    def ask(self) -> bool:
        self.exec()
        return self.clickedButton() is self.check_btn


def ensure_update_check_choice() -> bool:
    """Whether the 🔔 update check is on, asking once when it was not answered
    yet: on the first start, whatever was answered about the error reports, and
    in a build without them. A source run has no release to compare and asks
    nothing. Called from run_gui() right after ensure_error_reports_choice()."""
    settings = load_settings()
    if update_check.SETTING in settings:
        return bool(settings[update_check.SETTING])
    if not update_check.available():
        return False
    on = UpdateCheckQuestion().ask()
    settings[update_check.SETTING] = on
    save_settings(settings)
    log.info("🔔 Update check chosen\n"
             "on: %s", on)
    return on
