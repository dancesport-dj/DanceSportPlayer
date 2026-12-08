"""ℹ About — which app, which version, whose, under which licence — and
📖 the manual.

Opened from the ❔ button's menu. The version is the one the build baked in
(planner.version), so a screenshot of this dialog names the release a problem
was seen in.
"""
import contextlib
import html
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from gui.dialogs import update_notice
from planner import i18n
from planner.music.embeddings import mert_available
from planner.version import app_version
from shared import update_check
from shared.widgets import app_icon

REPO_URL = "https://github.com/dancesport-dj/DanceSportPlayer"
# 🐞 Bugs and ideas: straight to a new GitHub issue, or by mail without an account.
NEW_ISSUE_URL = f"{REPO_URL}/issues/new"
FEEDBACK_MAIL = "dancesportplayer@t-online.de"
AUTHOR = "marcelkb"
AUTHOR_URL = "https://github.com/marcelkb"
# The app icon is Icons8's "Swing"; the free licence asks for a link to icons8.com in the About section (ICONS-LICENSE.txt).
ICONS8_URL = "https://icons8.com"
# The announcements are ElevenLabs free-plan voices: non-commercial use, with
# the credit "Voices: elevenlabs.io" (speech/LICENSE-AUDIO.md).
ELEVENLABS_URL = "https://elevenlabs.io"
# The FULL build's 🧠 MERT weights are CC BY-NC 4.0: credit, licence named,
# non-commercial use (THIRD_PARTY_LICENSES.md).
MERT_URL = "https://huggingface.co/m-a-p/MERT-v1-95M"
# 📝 The lyrics analysis, in every build: the Whisper small weights (MIT, by
# OpenAI), its engines, PyAV, whose FFmpeg carries libx264/libx265 and so is
# GPL-2.0+, and the LDNOOBW word lists, CC BY 4.0, which want the credit.
LDNOOBW_URL = ("https://github.com/LDNOOBW/"
               "List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words")
# Every bundled library and its licence; the About dialog names the copyleft ones.
THIRD_PARTY_URL = f"{REPO_URL}/blob/main/THIRD_PARTY_LICENSES.md"
# The first line of LICENSE (tests.gui.dialogs.test_about keeps the two in step).
LICENSE_NAME = "MIT License"
COPYRIGHT = "© 2026 marcelkb"
# The repo root from source; in a build, the bundle folder, where the spec
# puts the manual under the same docs/manual path.
ROOT = Path(__file__).resolve().parents[2]


def _link(url: str, text: str | None = None) -> str:
    text = text if text is not None else url.removeprefix("https://")
    return f"<a href='{html.escape(url)}'>{html.escape(text)}</a>"


def about_html(name: str, version: str) -> str:
    """The dialog's text. Its labels are catalog keys; rich text does not go
    through the text hook, so they are translated here."""
    rows = (
        (i18n.t("Version"), html.escape(version)),
        (i18n.t("Project"), _link(REPO_URL)),
        (i18n.t("Author"), f"{html.escape(AUTHOR)} · {_link(AUTHOR_URL)}"),
        (i18n.t("License"), html.escape(LICENSE_NAME)),
        (i18n.t("App icon"), f"Swing · Icons8 · {_link(ICONS8_URL)}"),
        (i18n.t("Icons"), "Bootstrap Icons (MIT) · Twemoji (CC-BY 4.0)"),
        (i18n.t("Voices"), f"{html.escape(i18n.t('AI-generated, non-commercial use'))}"
                           f" · {_link(ELEVENLABS_URL)}"),
        *([(i18n.t("Model"), f"MERT (m-a-p) · CC BY-NC 4.0 · "
                             f"{_link(MERT_URL, 'huggingface.co')}")]
          if mert_available() else []),
        (i18n.t("Lyrics"), "Whisper small (OpenAI) · faster-whisper · whisper.cpp (MIT)<br>"
                           "PyAV with FFmpeg (GPL-2.0+)<br>"
                           + i18n.t("Word lists: %s")
                           % f"{_link(LDNOOBW_URL, 'LDNOOBW')} (Shutterstock, CC BY 4.0)"),
        # Three short lines, so the longest row doesn't widen the dialog.
        (i18n.t("Libraries"), "Qt / PySide6 (LGPL-3.0) · mutagen (GPL-2.0+)<br>"
                              "FFmpeg (LGPL-2.1+, ffmpeg.exe GPL-3.0)<br>"
                              "Chromaprint (LGPL-2.1+, fpcalc for the duplicate check) · "
                              f"{_link(THIRD_PARTY_URL, i18n.t('all licences'))}"),
    )
    body = "".join(f"<tr><td style='padding-right:12px;'><b>{label}</b></td>"
                   f"<td>{value}</td></tr>" for label, value in rows)
    report = (f"<p><b>{html.escape(i18n.t('🐞 Bugs & ideas'))}</b><br>"
              + i18n.t("Report a bug or suggest a feature as a GitHub issue: %s")
              % _link(NEW_ISSUE_URL, i18n.t("open a new issue")) + "<br>"
              + i18n.t("No GitHub account? Write to %s")
              % _link(f"mailto:{FEEDBACK_MAIL}", FEEDBACK_MAIL) + "</p>")
    return (f"<p style='font-size:15pt;'><b>{html.escape(name)}</b></p>"
            f"<table>{body}</table>"
            f"{report}"
            f"<p style='color:#666;'>{html.escape(COPYRIGHT)}</p>")


def about_dialog(parent, name: str) -> QDialog:
    """❔ → ℹ About. The ℹ is the menu entry's; the window title goes without."""
    dlg = QDialog(parent)
    dlg.setWindowTitle("About")
    dlg.setWindowIcon(app_icon())
    lyt = QVBoxLayout(dlg)
    lyt.setContentsMargins(24, 18, 24, 16)
    text = QLabel(about_html(name, app_version()))
    text.setObjectName("aboutText")
    text.setTextFormat(Qt.TextFormat.RichText)
    text.setOpenExternalLinks(True)
    text.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
    lyt.addWidget(text)
    buttons = QHBoxLayout()
    _add_update_check(dlg, buttons)
    close_btn = QPushButton("Close")
    close_btn.clicked.connect(dlg.accept)
    buttons.addWidget(close_btn)
    lyt.addLayout(buttons)
    return dlg


class UpdateAnswer(QObject):
    """Carries the check's answer from its thread to the dialog's."""
    arrived = Signal(object)     # (version, page) or None


def _add_update_check(dlg: QDialog, row: QHBoxLayout) -> None:
    """🔔 Check for updates: asks GitHub now, whatever the start-up setting,
    and says in the line beside it what came back."""
    button = QPushButton("🔔  Check for updates")
    button.setObjectName("aboutUpdateBtn")
    status = QLabel()
    status.setObjectName("aboutUpdateStatus")
    row.addWidget(button)
    row.addWidget(status, 1)
    if not update_check.available():
        button.setEnabled(False)
        button.setToolTip("Only a release build with internet access can check.")
        return
    answer = UpdateAnswer(dlg)
    answer.arrived.connect(
        lambda found: _show_update_answer(dlg, button, status, found))

    def deliver(found):
        # A dialog closed before GitHub answered has taken `answer` with it.
        with contextlib.suppress(RuntimeError):
            answer.arrived.emit(found)

    def ask():
        button.setEnabled(False)
        status.setText(i18n.t("Asking GitHub…"))
        update_check.ask_in_background(deliver)
    button.clicked.connect(ask)


def _show_update_answer(dlg, button, status, found) -> None:
    button.setEnabled(True)
    if found is None:
        status.setText(i18n.t("GitHub could not be reached. Try again later."))
        return
    version, url = found
    if not update_check.is_newer(version, update_check.app_version()):
        status.setText(i18n.t("You have the latest version (%s).") % version)
        return
    status.setText(i18n.t("Version %s is out.") % version)
    update_notice.mark_seen(dlg.parent(), version)
    update_notice.show_new_version(dlg, version, url)


def show_about(parent, name: str):
    dlg = about_dialog(parent, name)
    dlg.exec()
    dlg.deleteLater()      # a child of the window: kept, every open adds one


def manual_pdf(lang: str | None = None) -> Path | None:
    """The manual as a PDF in the app's language, else the English one; None
    without either (a source checkout that never ran tools.docs.build_manual_pdf)."""
    manual = ROOT / "docs" / "manual"
    lang = lang or i18n.active_language()
    return next((pdf for pdf in (manual / lang / "manual.pdf", manual / "manual.pdf")
                 if pdf.is_file()), None)


def open_manual(pdf: Path) -> bool:
    """❔ → 📖 Manual: the PDF in the system's viewer."""
    return QDesktopServices.openUrl(QUrl.fromLocalFile(str(pdf)))
