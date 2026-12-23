"""🔔 "Download and install" from the update notice: the progress while the
setup comes down and is readied (on a Mac the new app is copied out of the
.dmg), the question before the app closes for it.

The download runs on a plain thread (shared/update_install.py) and reports
through the signals here. Installing is the main window's own close with a
different restart (MainWindow.install_update): every save and question of a
normal quit runs first, and backing out of it installs nothing.
"""
import contextlib
import shutil
import tempfile
import threading
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QProgressDialog

from planner import i18n
from shared import ask, update_install


class SetupDownload(QObject):
    """Carries the download's progress and end from its thread."""
    progressed = Signal(int)       # percent
    preparing = Signal()           # downloaded; now readied for the install
    downloaded = Signal(object)    # the checked setup's Path
    failed = Signal(str)           # why; empty when the user cancelled


def download_and_install(parent, version: str, page: str) -> None:
    """Fetch the setup of `version`, then offer to close and install it.
    `page` is the release page, the way out when the download fails."""
    window = main_window_of(parent)
    top = parent.window()
    if top is not window and isinstance(top, QDialog):
        # The ℹ About the check was asked from: it stays on top of a bar
        # parented to it (Marcel: "the progressbar … is shown but behind the
        # about dialog"), and closing it deletes its children.
        top.reject()
    parent = window
    running = window.findChild(QProgressDialog, "updateDownload")
    if running is not None and running.isVisible():
        running.raise_()     # ℹ About asked again while one comes down
        return
    progress = QProgressDialog(i18n.t("Downloading version %s …") % version,
                               "Cancel", 0, 100, parent)
    progress.setObjectName("updateDownload")
    progress.setWindowTitle("New version")
    # Not modal: the desk keeps playing through a download that can take
    # minutes, and a modal QProgressDialog runs the event loop inside
    # setValue, where the queued "downloaded" would open the install
    # question and close the app on top of it.
    progress.setWindowModality(Qt.WindowModality.NonModal)
    progress.setAutoClose(False)
    progress.setMinimumDuration(0)
    progress.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    stop = threading.Event()
    ready: list[Path] = []     # what the thread fetched, until the question takes it
    job = SetupDownload(progress)
    progress.canceled.connect(lambda: _cancelled(stop, ready))
    job.progressed.connect(progress.setValue)
    job.preparing.connect(lambda: _preparing(progress, version))
    job.failed.connect(lambda why: _download_failed(progress, why, page))
    job.downloaded.connect(lambda path: _downloaded(progress, parent, version, path, ready))
    progress.show()
    threading.Thread(target=_fetch, args=(job, version, stop, ready), daemon=True,
                     name="update-download").start()


def _cancelled(stop: threading.Event, ready: list[Path]) -> None:
    """Cancel or ✕ on the bar. The ✕ deletes the bar, and with it the word
    that the download is there, so what is there goes from here."""
    stop.set()
    while ready:
        update_install.discard(ready.pop())


def _fetch(job: SetupDownload, version: str, stop: threading.Event,
           ready: list[Path]) -> None:
    def report(done, total):
        _deliver(job.progressed, done * 100 // total)
    try:
        folder = Path(tempfile.mkdtemp(prefix="dancesport-update-"))
    except OSError as exc:
        _deliver(job.failed, str(exc))
        return
    try:
        setup = update_install.find_setup(version)
        download = update_install.download(setup, folder, report, stop)
        _deliver(job.preparing)
        path = update_install.unpack(download, report, stop)
        ready.append(path)    # before the look at `stop`: _cancelled does it the other way
        if stop.is_set():     # only the Mac's unpack looks at it on its way
            update_install.discard(path)
            raise update_install.DownloadStopped("Install cancelled.")
    except update_install.DownloadStopped:
        shutil.rmtree(folder, ignore_errors=True)
        _deliver(job.failed, "")
    except update_install.UpdateError as exc:
        shutil.rmtree(folder, ignore_errors=True)
        _deliver(job.failed, str(exc))
    else:
        _deliver(job.downloaded, path)


def _deliver(signal, *value) -> None:
    # A progress dialog closed before the thread ends has taken the job with it.
    with contextlib.suppress(RuntimeError):
        signal.emit(*value)


def _preparing(progress: QProgressDialog, version: str) -> None:
    progress.setLabelText(i18n.t("Preparing version %s for the install …") % version)
    progress.setValue(0)


def _download_failed(progress: QProgressDialog, why: str, page: str) -> None:
    parent = progress.parentWidget()
    progress.close()
    if not why:
        return      # cancelled: the user knows
    if ask.confirm(parent, i18n.t("New version"),
                   i18n.t("The update could not be downloaded:\n%s\n\n"
                          "Open the download page instead?") % why):
        QDesktopServices.openUrl(QUrl(page))


def _downloaded(progress: QProgressDialog, parent, version: str, path: Path,
                ready: list[Path]) -> None:
    cancelled = not ready
    ready.clear()                  # before close(), which counts as a cancel too
    progress.close()
    if cancelled or not ask.confirm(
            parent, i18n.t("New version"),
            i18n.t("Version %s is downloaded. The app closes, installs "
                   "it and starts again.\n\nInstall now?") % version):
        update_install.discard(path)
        return
    parent.install_update(update_install.install_command(path))


def main_window_of(widget):
    """The top of `widget`'s parents: the main window the notice belongs to."""
    while widget.parentWidget() is not None:
        widget = widget.parentWidget()
    return widget
