"""🔔 "Download and install" from the update notice.

Run:  py -m unittest tests.gui.dialogs.test_update_download -v

Marcel: "in the version outdate notice give the user the ability to download
and install it automatically incl. restart".
"""
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_update_download_"))

from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QProgressDialog, QPushButton, QWidget

from gui.dialogs import update_download, update_notice
from shared import update_install

VERSION = "2.2.0"
PAGE = "https://github.com/dancesport-dj/DanceSportPlayer/releases/tag/v2.2.0"
SETUP = update_install.Setup("setup.exe", "https://x", 3, "0" * 64)


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.install_update = mock.Mock()


class _Case(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = Window()
        self.addCleanup(self.window.deleteLater)
        self.addCleanup(mock.patch.stopall)

    def pump_until(self, done, seconds=3.0):
        end = time.monotonic() + seconds
        while not done() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)

    def downloads(self, side_effect=None):
        """The setup 'downloads' into the folder it is given."""
        def fake(setup, folder, on_progress, stop):
            path = folder / setup.name
            path.write_bytes(b"MZ!")
            on_progress(3, 3)
            return path
        mock.patch.object(update_install, "find_setup", return_value=SETUP).start()
        return mock.patch.object(update_install, "download",
                                 side_effect=side_effect or fake).start()

    def answer(self, yes):
        return mock.patch.object(update_download.ask, "confirm", return_value=yes).start()

    def no_progress_left(self):
        return not [w for w in self.app.topLevelWidgets()
                    if isinstance(w, QProgressDialog) and w.isVisible()]


class NoticeButtonTest(_Case):

    def notice_buttons(self, can):
        mock.patch.object(update_install, "can_install", return_value=can).start()
        update_notice.show_new_version(self.window, VERSION, PAGE)
        box = self.window.findChildren(QMessageBox)[-1]
        self.addCleanup(box.close)
        return [b.text() for b in box.buttons()]

    # ===== Acceptance criteria =====

    def test_an_installed_player_offers_download_and_install(self):
        self.assertIn("Download and install", self.notice_buttons(True))

    def test_the_button_downloads_that_version(self):
        mock.patch.object(update_install, "can_install", return_value=True).start()
        start = mock.patch.object(update_download, "download_and_install").start()
        update_notice.show_new_version(self.window, VERSION, PAGE)
        box = self.window.findChildren(QMessageBox)[-1]
        install = next(b for b in box.buttons() if b.text() == "Download and install")
        install.click()
        start.assert_called_once_with(self.window, VERSION, PAGE)

    # ===== Core behavior =====

    def test_any_other_copy_keeps_only_the_page(self):
        buttons = self.notice_buttons(False)
        self.assertNotIn("Download and install", buttons)
        self.assertIn("Open download page", buttons)


class DownloadFlowTest(_Case):

    def press_cancel(self):
        """The button: the cancel() slot alone only hides the bar."""
        bar = self.window.findChild(QProgressDialog, "updateDownload")
        bar.findChild(QPushButton).click()

    # ===== Acceptance criteria =====

    def test_yes_closes_the_app_into_the_setup(self):
        self.downloads()
        self.answer(True)
        update_download.download_and_install(self.window, VERSION, PAGE)
        self.pump_until(lambda: self.window.install_update.called)
        program, args = self.window.install_update.call_args[0][0]
        self.assertTrue(Path(program).is_file())
        self.assertIn("/RELAUNCH=1", args)
        self.addCleanup(lambda: Path(program).unlink(missing_ok=True))

    # ===== Core behavior =====

    def test_not_now_installs_nothing_and_drops_the_file(self):
        fetch = self.downloads()
        confirm = self.answer(False)
        update_download.download_and_install(self.window, VERSION, PAGE)
        self.pump_until(lambda: confirm.called)
        self.window.install_update.assert_not_called()
        folder = fetch.call_args[0][1]
        self.assertFalse(folder.exists())

    def test_from_about_the_dialog_closes_first(self):
        self.downloads()
        self.answer(True)
        about = QDialog(self.window)
        self.addCleanup(about.deleteLater)
        about.show()
        update_download.download_and_install(about, VERSION, PAGE)
        self.pump_until(lambda: self.window.install_update.called)
        self.assertFalse(about.isVisible())
        self.window.install_update.assert_called_once()

    def test_from_about_the_bar_is_not_hidden_behind_it(self):
        """Marcel 2026-12-08: "the progressbar for an update is shown but
        behind the about dialog if started from there"."""
        def wait_for_cancel(setup, folder, on_progress, stop):
            stop.wait(2)
            raise update_install.DownloadStopped("cancelled")
        fetch = self.downloads(side_effect=wait_for_cancel)
        self.answer(True)
        about = QDialog(self.window)
        self.addCleanup(about.deleteLater)
        about.show()
        update_download.download_and_install(about, VERSION, PAGE)
        self.pump_until(lambda: fetch.called)
        progress = self.window.findChild(QProgressDialog, "updateDownload")
        self.assertFalse(about.isVisible())
        self.assertIs(progress.parentWidget(), self.window)
        progress.cancel()

    def test_a_failed_download_offers_the_page(self):
        self.downloads(side_effect=update_install.UpdateError("checksum"))
        confirm = self.answer(True)
        opened = mock.patch.object(update_download.QDesktopServices, "openUrl").start()
        update_download.download_and_install(self.window, VERSION, PAGE)
        self.pump_until(lambda: opened.called)
        self.assertIn("checksum", confirm.call_args[0][2])
        self.assertEqual(opened.call_args[0][0].toString(), PAGE)
        self.window.install_update.assert_not_called()

    def test_cancel_asks_nothing_more(self):
        fetch = self.downloads(side_effect=update_install.DownloadStopped("cancelled"))
        confirm = self.answer(True)
        update_download.download_and_install(self.window, VERSION, PAGE)
        self.pump_until(lambda: fetch.called and self.no_progress_left())
        confirm.assert_not_called()
        self.window.install_update.assert_not_called()

    def test_the_desk_stays_usable_while_it_downloads(self):
        def wait_for_cancel(setup, folder, on_progress, stop):
            stop.wait(2)
            raise update_install.DownloadStopped("cancelled")
        fetch = self.downloads(side_effect=wait_for_cancel)
        self.answer(True)
        update_download.download_and_install(self.window, VERSION, PAGE)
        self.pump_until(lambda: fetch.called)
        progress = self.window.findChild(QProgressDialog, "updateDownload")
        self.assertEqual(progress.windowModality(), Qt.WindowModality.NonModal)
        progress.cancel()

    def test_asking_again_from_about_starts_no_second_download(self):
        def wait_for_cancel(setup, folder, on_progress, stop):
            stop.wait(2)
            raise update_install.DownloadStopped("cancelled")
        fetch = self.downloads(side_effect=wait_for_cancel)
        self.answer(True)
        update_download.download_and_install(self.window, VERSION, PAGE)
        self.pump_until(lambda: fetch.called)
        about = QDialog(self.window)
        self.addCleanup(about.deleteLater)
        update_download.download_and_install(about, VERSION, PAGE)
        self.pump_until(lambda: False, 0.1)
        self.assertEqual(fetch.call_count, 1)
        self.window.findChild(QProgressDialog, "updateDownload").cancel()

    def test_the_install_is_readied_behind_its_own_progress(self):
        def readying(download, on_progress, stop):
            on_progress(1, 2)
            stop.wait(2)
            raise update_install.DownloadStopped("cancelled")
        self.downloads()
        mock.patch.object(update_install, "unpack", side_effect=readying).start()
        self.answer(True)
        update_download.download_and_install(self.window, VERSION, PAGE)
        progress = self.window.findChild(QProgressDialog, "updateDownload")
        self.pump_until(lambda: progress.value() == 50)
        self.assertEqual(progress.value(), 50)
        self.assertIn(f"Preparing version {VERSION}", progress.labelText())
        progress.cancel()

    def test_cancel_while_it_is_unpacked_asks_nothing_more(self):
        """REVIEW 2026-12-22 (DC2): the unpacking on Linux never looks at the
        cancel, and the install question came up all the same."""
        def slow(download, on_progress, stop):
            stop.wait(2)
            return download
        fetch = self.downloads()
        unpack = mock.patch.object(update_install, "unpack", side_effect=slow).start()
        confirm = self.answer(True)
        update_download.download_and_install(self.window, VERSION, PAGE)
        self.pump_until(lambda: unpack.called)
        self.press_cancel()
        folder = fetch.call_args[0][1]
        self.pump_until(lambda: confirm.called or not folder.exists())
        self.pump_until(lambda: confirm.called, 0.1)
        confirm.assert_not_called()
        self.assertFalse(folder.exists())

    def test_cancel_after_the_last_byte_asks_nothing_more(self):
        """The end was already on its way to the window."""
        fetch = self.downloads()
        confirm = self.answer(True)
        with mock.patch.object(update_download.threading, "Thread") as thread:
            update_download.download_and_install(self.window, VERSION, PAGE)
        worker = threading.Thread(target=update_download._fetch,
                                  args=thread.call_args.kwargs["args"])
        worker.start()
        worker.join()
        self.press_cancel()
        self.pump_until(lambda: confirm.called, 0.2)
        confirm.assert_not_called()
        self.assertFalse(fetch.call_args[0][1].exists())

    def test_closing_the_bar_as_the_download_ends_leaves_no_file(self):
        """REVIEW 2026-12-22 (DC11): ✕ deletes the bar with the word of the
        end still under way, and the file stayed in the temp folder."""
        fetch = self.downloads()
        confirm = self.answer(True)
        with mock.patch.object(update_download.threading, "Thread") as thread:
            update_download.download_and_install(self.window, VERSION, PAGE)
        worker = threading.Thread(target=update_download._fetch,
                                  args=thread.call_args.kwargs["args"])
        worker.start()
        worker.join()
        self.window.findChild(QProgressDialog, "updateDownload").close()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.pump_until(lambda: confirm.called, 0.2)
        confirm.assert_not_called()
        self.assertFalse(fetch.call_args[0][1].exists())

    def test_a_full_temp_folder_ends_the_download_with_its_reason(self):
        self.downloads()
        confirm = self.answer(False)
        with mock.patch.object(update_download.tempfile, "mkdtemp",
                               side_effect=OSError("disk full")), \
                mock.patch.object(threading, "excepthook"):
            update_download.download_and_install(self.window, VERSION, PAGE)
            self.pump_until(lambda: confirm.called, 1.0)
        confirm.assert_called_once()
        self.assertIn("disk full", confirm.call_args[0][2])
        self.assertTrue(self.no_progress_left())

    def test_cancel_reaches_the_download(self):
        def wait_for_cancel(setup, folder, on_progress, stop):
            stop.wait(2)
            raise update_install.DownloadStopped("cancelled")
        fetch = self.downloads(side_effect=wait_for_cancel)
        self.answer(True)
        update_download.download_and_install(self.window, VERSION, PAGE)
        self.pump_until(lambda: fetch.called)
        progress = self.window.findChildren(QProgressDialog)[-1]
        progress.cancel()
        self.pump_until(lambda: fetch.call_args[0][3].is_set())
        self.assertTrue(fetch.call_args[0][3].is_set())


if __name__ == "__main__":
    unittest.main()
