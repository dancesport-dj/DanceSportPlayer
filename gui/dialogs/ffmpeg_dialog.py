"""ffmpeg: whether it is there, and if not, how to get it on this platform,
shown as copyable command rows.

Split off gui.dialogs (the package's __init__).
"""
import logging
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

# shared.audio.audio_probes pulls in nothing but the planner and QtCore, so no cycle here.
from shared.audio.audio_probes import find_ffmpeg
from shared.widgets import hsep, name_by_tip

log = logging.getLogger("dancesport.gui")


# ─────────────────────────────────────────────────────────────────────────────
# ffmpeg — present, or how to get it
# ─────────────────────────────────────────────────────────────────────────────
# How to install ffmpeg, per platform: (caption, command) rows plus a closing
# note. Only the running platform's block is ever shown — a Windows user reading
# three package managers learns nothing. Commands are kept as bare strings, not
# baked into a sentence, so each can go into its own copyable field.
# Homebrew's own bootstrap. Shown under any `brew install` line, because that
# command is no use on a machine that has no brew yet. The same script serves
# macOS and Linux.
BREW_BOOTSTRAP = ("…no Homebrew yet? That line first:",
                   '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/'
                   'Homebrew/install/HEAD/install.sh)"')


FFMPEG_HINTS = {
    "windows": (
        (("In a terminal:", "winget install Gyan.FFmpeg"),),
        "…or download a build from <a href='https://www.gyan.dev/ffmpeg/"
        "builds/'>gyan.dev/ffmpeg/builds</a> and drop <code>ffmpeg.exe</code> "
        "into this app's folder.",
    ),
    "macos": (
        (("In a terminal:", "brew install ffmpeg"), BREW_BOOTSTRAP),
        "",
    ),
    "linux": (
        (("Debian / Ubuntu:", "sudo apt install ffmpeg"),
         ("Fedora:", "sudo dnf install ffmpeg"),
         ("Arch:", "sudo pacman -S ffmpeg"),
         # Homebrew runs on Linux too, and needs no root — the way out when the
         # distro's ffmpeg is too old or there is no sudo on this machine.
         ("…or with Homebrew, on any distro:", "brew install ffmpeg"),
         BREW_BOOTSTRAP),
        "",
    ),
}


def ffmpeg_platform(platform: str = sys.platform) -> str:
    """'windows' / 'macos' / 'linux' for a `sys.platform` string. Anything else
    Python runs on (BSD, Solaris) installs ffmpeg from a package manager too, so
    it gets the Linux hint rather than nothing."""
    if platform.startswith("win"):
        return "windows"
    if platform == "darwin":
        return "macos"
    return "linux"


def ffmpeg_install_steps(platform: str = sys.platform) -> tuple:
    """((caption, command), …) for the platform the app is running on."""
    return FFMPEG_HINTS[ffmpeg_platform(platform)][0]


def ffmpeg_install_note(platform: str = sys.platform) -> str:
    """The closing sentence under the commands, or "" when there is none."""
    return FFMPEG_HINTS[ffmpeg_platform(platform)][1]


class _CopyRow(QWidget):
    """A command with a ⧉ button that puts it on the clipboard.

    A shell command that has to be retyped off a dialog is a command that gets
    typed wrong — and the Homebrew bootstrap line is 90 characters of URL. The
    field is a read-only QLineEdit rather than a label so the text can also be
    selected by hand and scrolls instead of stretching the dialog."""

    COPIED_MS = 1200

    def __init__(self, command: str, parent=None):
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.field = QLineEdit(command)
        self.field.setReadOnly(True)
        self.field.setStyleSheet("font-family: Consolas, Menlo, monospace;")
        self.field.setCursorPosition(0)
        row.addWidget(self.field)
        self.btn = QPushButton("⧉")
        self.btn.setToolTip("Copy to clipboard")
        name_by_tip(self.btn)
        self.btn.setFixedWidth(34)
        self.btn.clicked.connect(self.copy)
        row.addWidget(self.btn)

    def copy(self):
        """Copy the command and say so on the button itself — a clipboard write
        is invisible otherwise, and the user re-clicks wondering if it took."""
        QApplication.clipboard().setText(self.field.text())
        self.btn.setText("✓")
        # The button as context: closed within the delay, the timer goes with it.
        QTimer.singleShot(self.COPIED_MS, self.btn, lambda: self.btn.setText("⧉"))


class FfmpegMissingDialog(QDialog):
    """ffmpeg is not installed: what that costs, and the command to fix it."""

    def __init__(self, platform: str = sys.platform, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ffmpeg not found")
        self.setMinimumWidth(560)
        lyt = QVBoxLayout(self)
        lyt.setSpacing(8)

        head = QLabel("⚠️  <b>ffmpeg is not installed on this computer.</b>")
        lyt.addWidget(head)
        lost = QLabel(
            "Playlists still build and play without it. These need it and stay "
            "unavailable:<ul>"
            "<li>analysing the library — tempo, similar tracks</li>"
            "<li>🔊 loudness levelling (EBU R128)</li>"
            "<li>🔇 silence detection at the start and end of a track</li></ul>")
        lost.setWordWrap(True)
        lyt.addWidget(lost)
        lyt.addWidget(hsep())

        self.rows = []
        for caption, command in ffmpeg_install_steps(platform):
            cap = QLabel(caption)
            cap.setStyleSheet("color:#666; font-size:11px;")
            lyt.addWidget(cap)
            row = _CopyRow(command)
            self.rows.append(row)
            lyt.addWidget(row)

        note = ffmpeg_install_note(platform)
        if note:
            nl = QLabel(note)
            nl.setWordWrap(True)
            nl.setOpenExternalLinks(True)      # the note links a download page
            nl.setStyleSheet("color:#666; font-size:11px;")
            lyt.addWidget(nl)

        tail = QLabel("Then restart the app — nothing else to configure.")
        tail.setWordWrap(True)
        lyt.addWidget(tail)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        bb.accepted.connect(self.accept)
        lyt.addWidget(bb)


def warn_if_ffmpeg_missing(parent=None) -> bool:
    """Say once that ffmpeg is missing, and how to install it here. Returns
    whether the warning was shown.

    Nothing about this is fatal — playlists still build and play. What is gone
    without ffmpeg is everything that decodes audio: the library analysis
    (tempo, similar tracks), the R128 loudness levelling and the silence
    detection. Better said at the setup moment than discovered as three broken
    features later."""
    exe = find_ffmpeg()
    if exe:
        log.info("🎬 ffmpeg found\n"
                 "path: %s", exe)
        return False
    log.warning("🎬 ffmpeg not found — audio analysis, loudness levelling "
                "and silence detection stay unavailable")
    FfmpegMissingDialog(parent=parent).exec()
    return True
